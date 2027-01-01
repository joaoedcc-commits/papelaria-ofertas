"""Um ciclo completo: buscar -> filtrar/pontuar -> reconferir -> escrever -> enviar -> registrar."""
import logging
import os
import re
import time
from datetime import datetime
from pathlib import Path

from modules.copywriter.writer import write_message
from modules.db.store import normalizar_nome
from modules.scoring.scorer import Filters, commission_brl, rank
from modules.shopee import cache
from modules.whatsapp.imagem import baixar

log = logging.getLogger("bolsofeliz")
RAIZ = Path(__file__).resolve().parents[4]


def _filters(cfg) -> Filters:
    return Filters(min_commission_rate=cfg["comissao_minima"], min_rating=cfg["nota_minima"],
                   min_sales=cfg["vendas_minimas"], min_price=cfg["preco_minimo"],
                   max_price=cfg["preco_maximo"],
                   min_commission_brl=float(cfg.get("comissao_minima_reais") or 0))


def _alerta(texto: str) -> None:
    """Falha que nao impede o robô de seguir, mas precisa aparecer na revisao diaria.

    Agrupa por causa: uma linha por problema, com contador e primeiro/ultimo
    horario. Sem isso, um erro que se repete a cada ciclo enchia o arquivo e
    empurrava para fora os alertas antigos (que sumiam do historico).
    """
    try:
        pasta = RAIZ / "data"
        pasta.mkdir(parents=True, exist_ok=True)
        arq = pasta / "alertas.txt"
        chave = " ".join(str(texto).split())[:200]
        agora = datetime.now().isoformat(timespec="seconds")
        antigas = arq.read_text(encoding="utf-8").splitlines() if arq.exists() else []
        linhas, achou = [], False
        for linha in antigas:
            partes = linha.split(" | ")
            # formato agregado: "ultimo | xN desde primeiro | causa"
            if len(partes) == 3 and partes[2] == chave:
                try:
                    n = int(partes[1].split(" desde ")[0].lstrip("x")) + 1
                except ValueError:
                    n = 2
                primeiro = partes[1].split(" desde ", 1)[1] if " desde " in partes[1] else agora
                linhas.append(f"{agora} | x{n} desde {primeiro} | {chave}")
                achou = True
            else:
                linhas.append(linha)
        if not achou:
            linhas.append(f"{agora} | x1 desde {agora} | {chave}")
        arq.write_text("\n".join(linhas[-120:]) + "\n", encoding="utf-8")
    except Exception as e:  # nunca derrubar o ciclo por causa do alarme
        log.warning("Nao consegui gravar o alerta: %s", e)


def _sem_acento(texto) -> str:
    import unicodedata
    t = unicodedata.normalize("NFKD", str(texto or "").lower())
    return "".join(c for c in t if not unicodedata.combining(c))


def _tem(termo, texto) -> bool:
    """Palavra inteira, aceitando plural simples: "lapis" nao casa com "lapiseira"."""
    return re.search(r"\b" + re.escape(_sem_acento(termo)) + r"(?:s|es)?\b", texto) is not None


def _ano_vencido(nome, hoje) -> bool:
    """Agenda/planner de ano passado. De novembro em diante, a do ano que esta
    acabando tambem ja nao serve."""
    if not any(_tem(t, nome) for t in ("agenda", "planner", "calendario")):
        return False
    anos = [int(a) for a in re.findall(r"\b20[2-9]\d\b", nome)]
    minimo = hoje.year + (1 if hoje.month >= 11 else 0)
    return bool(anos) and max(anos) < minimo


def _sem_finalidade(n) -> str:
    """Tira o "para caderno", "porta caneta", "capa de caderno": dizem para que o
    produto serve, nao o que ele e."""
    return re.sub(r"\b(?:para|pra|p/|porta|(?:capa|suporte|adesivo|caneca) de|organizador(?:es)?(?: de)?)[ -]?(?:o |a |os |as )?\w+", " ", n)


_KIT = re.compile(r"\b(?:kit|kits|jogo|conjunto|caixa|pacote|combo)\b"
                  r"|\b(?:[2-9]|[1-9]\d{1,2})\s*(?:x|un|und|unid|unidades?|pcs?|pecas?|cores|canetas?|lapis)\b")


def da_categoria(nome, regra) -> bool:
    """O produto e mesmo da categoria da vez? (REGRAS no rodizio.py)"""
    if not regra:
        return True
    n = re.sub(r"\s+", " ", _sem_acento(nome))
    produto = _sem_finalidade(n)
    if not any(_tem(x, produto) for x in regra.get("produto") or []):
        return False
    if regra.get("tambem") and not any(_tem(x, n) for x in regra["tambem"]):
        return False
    if not all(any(_tem(x, n) for x in grupo) for grupo in regra.get("todos") or []):
        return False
    if regra.get("kit") and not _KIT.search(n):
        return False
    if any(_tem(x, n) for x in regra.get("nunca") or []):
        return False
    if any(_tem(x, n) for x in regra.get("nao") or []):
        return any(_tem(x, n) for x in regra.get("salvo") or [])
    return True


def e_papelaria(nome, cfg, hoje=None) -> bool:
    """So deixa passar material escolar: a busca da Shopee por "lapis" tambem traz
    lapis de olho, "regua" traz regua de energia e "mochila" traz a de notebook.

    1. nome_deve_conter: precisa ter um destes. Nao vale quando o termo so diz
       para que serve o produto ("adesivo para caderno", "porta caneta").
    2. nome_nao_pode_conter: basta um destes para barrar.
    3. exige_junto: termos ambiguos so valem com um complemento
       ("mochila" precisa de escolar, infantil...).
    """
    n = re.sub(r"\s+", " ", _sem_acento(nome))
    if any(_tem(x, n) for x in cfg.get("nome_nao_pode_conter") or []):
        return False
    if _ano_vencido(n, hoje or datetime.now()):
        return False
    deve = cfg.get("nome_deve_conter") or []
    if not deve:
        return True
    produto = _sem_finalidade(n)
    achados = [x for x in deve if _tem(x, produto)]
    exige = {_sem_acento(k): v for k, v in (cfg.get("exige_junto") or {}).items()}
    for termo in achados:
        junto = exige.get(_sem_acento(termo))
        if junto is None or any(_tem(x, n) for x in junto):
            return True
    return False


def _mais_baratos_primeiro(aprovados) -> list:
    """Pedido do dono (30/12/2026): sempre priorizar os menores precos.

    Ordena do mais barato para o mais caro. A pontuacao (nota, vendas, desconto,
    comissao) so decide entre produtos da mesma faixa de R$ 5, para a comissao
    nunca puxar um item mais caro. Como cada ciclo e de uma categoria, a mochila
    concorre com mochila, nao com lapis.
    """
    return sorted(aprovados, key=lambda p: (int(float(p["price"]) // 5), -p["score"]))


def itens_fixos(shopee, regra) -> list:
    """Anuncios que o dono mandou por link: entram mesmo que a busca nao os traga."""
    achados = []
    for iid in (regra or {}).get("itens") or []:
        try:
            p = shopee.get_product(iid)
        except Exception as e:
            log.warning("Nao consegui consultar o item %s: %s", iid, e)
            continue
        if p:
            achados.append(p)
    return achados


def _preferidos_primeiro(aprovados, regra) -> list:
    """Quem tem um termo de "preferir" vem antes; a ordem dentro de cada grupo nao muda."""
    fixos = (regra or {}).get("itens") or []
    if fixos:
        aprovados = sorted(aprovados, key=lambda p: str(p.get("itemId")) not in fixos)
    termos = (regra or {}).get("preferir") or []
    if not termos:
        return aprovados
    return sorted(aprovados, key=lambda p: not any(_tem(x, _sem_acento(p.get("productName"))) for x in termos))


POR_COMISSAO = 5  # sortType da Shopee: maior comissao primeiro


def collect_candidates(cfg, shopee) -> tuple[list, list]:
    """Varre o nicho inteiro aos poucos: cada ciclo pega uma janela de paginas por
    palavra-chave e guarda em cache, para nao estourar o limite da API.

    Devolve (produtos, falhas). A lista de falhas existe para o ciclo nao
    registrar "sem produto" quando na verdade a busca da Shopee deu erro.
    """
    limite = min(50, int(cfg.get("candidatos_por_busca") or 40))
    total = max(1, int(cfg.get("paginas_por_busca") or 1))
    tamanho = min(3, total)
    ttl = float(cfg.get("cache_busca_minutos") or 0)
    inicio = cache.proxima_janela(total, tamanho, RAIZ / "data" / "pagina_busca.txt")
    # a pagina 1 entra sempre: garante produto mesmo quando o nicho tem menos paginas
    paginas = [1] + [p for p in cache.paginas_da_janela(inicio, tamanho, total) if p != 1]
    # As buscas vem por mais vendidos. Com comissao minima alta, quase tudo ali cai no
    # filtro: por maior comissao (pagina 1 e mais uma, que muda a cada ciclo) vem os que pagam mais.
    buscas = [(kw, 2, paginas) for kw in cfg["palavras_de_busca"]]
    if cfg.get("buscar_por_comissao"):
        # mesmo total de chamadas de antes: a Shopee recusa quando sao muitas
        buscas = [b for kw, o, pg in buscas for b in ((kw, o, pg[:2]),
                                                  (kw, POR_COMISSAO, [1, 2 + (inicio - 1) // tamanho]))]
    seen, out, falhas = set(), [], []
    for kw, ordem, pgs in buscas:
        for page in pgs:
            try:
                nodes, tem_proxima = cache.buscar(shopee, kw, page, ttl, limite, ordem)
            except Exception as e:
                log.warning("Busca '%s' pagina %s falhou: %s", kw, page, e)
                falhas.append(f"{kw} p{page}: {str(e)[:120]}")
                break
            for p in nodes:
                iid = str(p.get("itemId"))
                if iid not in seen:
                    seen.add(iid)
                    out.append(p)
            if not tem_proxima:
                break
    log.info("Busca: %d produtos (paginas %s de %d)", len(out), paginas, total)
    return out, falhas


def _nicho_atual() -> str:
    """Nicho do ciclo, gravado pelo rodizio; vira o subId do link para medir o resultado."""
    try:
        return (RAIZ / "data" / "last_keyword.txt").read_text(encoding="utf-8").strip() or "papelariaofertas"
    except FileNotFoundError:
        return "papelariaofertas"


ESPERA_CONFERIR = 15  # segundos entre as conferencias


def _conferir_no_grupo(wa, group_id, texto) -> str:
    """Depois de um envio sem resposta, pergunta a Uazapi o que houve com a mensagem.

    'saiu', 'falhou' (da para reenviar sem duplicar) ou 'incerto'. Em 01/01/2027 todos
    os envios sem resposta estavam como Failed: nao tinham chegado ao grupo, e o
    robo perdia a vez e o produto.
    """
    if not hasattr(wa, "messages"):
        return "incerto"
    alvo = " ".join(str(texto).split())[:80]
    ausente = 0
    for tentativa in range(6):
        if tentativa:
            time.sleep(ESPERA_CONFERIR)
        try:
            todas = wa.messages(group_id, 15)
            minhas = [m for m in todas
                      if m["minha"] and m["texto"][:80] == alvo and time.time() - m["ts"] < 900]
        except Exception as e:
            log.warning("Nao consegui conferir o envio no grupo: %s", e)
            continue
        status = {m["status"].lower() for m in minhas}
        if status & {"sent", "delivered", "read", "played"}:
            return "saiu"
        # todas as tentativas deste texto precisam ter falhado
        if status and status <= {"failed"}:
            return "falhou"
        ausente += bool(todas and not minhas)
    # a lista respondeu todas as vezes e, mais de 2 minutos depois do pedido, a mensagem
    # nem foi criada: o pedido se perdeu antes de chegar ao WhatsApp
    return "falhou" if ausente == 6 else "incerto"


def _enviar_com_foto(wa, group_id, fresh, texto):
    """Envia a imagem + legenda.

    Devolve 'url', 'base64', 'incerto' (pode ter saido) ou None (nao saiu).
    """
    url = fresh.get("imageUrl") or ""
    try:
        wa.send_image(group_id, url, texto)
        return "url"
    except Exception as e:
        if _sem_resposta(e):
            # pode ter saido sem resposta: repetir embutida duplicaria o post no grupo
            situacao = _conferir_no_grupo(wa, group_id, texto)
            log.warning("Sem resposta ao enviar a foto por URL (%s). No grupo: %s.", e, situacao)
            if situacao != "falhou":
                return "url" if situacao == "saiu" else "incerto"
        log.warning("Foto por URL falhou (%s). Baixando a imagem para enviar embutida.", e)
    try:
        b64, mimetype = baixar(url)
        wa.send_image_bytes(group_id, b64, texto, mimetype)
        log.info("Foto enviada embutida (%s, %d KB)", mimetype, len(b64) * 3 // 4 // 1024)
        return "base64"
    except Exception as e:
        if _sem_resposta(e):
            situacao = _conferir_no_grupo(wa, group_id, texto)
            log.warning("Sem resposta ao enviar a foto embutida (%s). No grupo: %s.", e, situacao)
            if situacao != "falhou":
                return "base64" if situacao == "saiu" else "incerto"
        log.warning("Foto embutida falhou (%s).", e)
        return None


def _sem_resposta(erro) -> bool:
    """True quando o envio pode ter acontecido apesar do erro (timeout/queda de conexao)."""
    from modules.whatsapp.uazapi import UazapiSemResposta
    return isinstance(erro, UazapiSemResposta)


def run_cycle(cfg, shopee, llm, wa, db, now, send, group_id="", slot=None) -> dict:
    nicho = _nicho_atual()
    cfg = {**cfg, **((cfg.get("regra_da_categoria") or {}).get("ajustes") or {})}
    cands, falhas = collect_candidates(cfg, shopee)
    cands = itens_fixos(shopee, cfg.get("regra_da_categoria")) + cands
    log.info("%d produtos candidatos encontrados", len(cands))
    if not cands and falhas:
        # busca quebrada (limite da API, credencial, rede) nao e "sem produto"
        erro = f"busca falhou em {len(falhas)} consulta(s): {falhas[0]}"
        log.error(erro)
        _alerta(erro)
        if send:
            db.add(now, "erro", slot, error=erro[:300])
        return {"status": "erro", "error": erro}

    antes = len(cands)
    cands = [p for p in cands if e_papelaria(p.get("productName"), cfg, now)
             and da_categoria(p.get("productName"), cfg.get("regra_da_categoria"))]
    log.info("%d de %d candidatos sao papelaria da categoria da vez", len(cands), antes)

    def _aprovados(janela_dias):
        sel = [p for p in cands if not db.recently_sent(p.get("itemId"), now, janela_dias)
               and not db.nome_repetido(p.get("productName"), now, janela_dias)]
        # dois anuncios do mesmo produto no mesmo ciclo: fica so um
        unicos, vistos = [], set()
        for p in sel:
            chave = normalizar_nome(p.get("productName"))
            if chave and chave in vistos:
                continue
            vistos.add(chave)
            unicos.append(p)
        cap = float(cfg.get("desconto_maximo", 60))
        # descontos muito altos costumam ser suspeitos; o dono escolheu os itens fixos sabendo do preco
        fixos = (cfg.get("regra_da_categoria") or {}).get("itens") or []
        unicos = [p for p in unicos if float(p.get("priceDiscountRate") or 0) <= cap or str(p.get("itemId")) in fixos]
        aprovados = rank(unicos, _filters(cfg), cfg.get("pesos"), top=len(unicos))
        if cfg.get("priorizar_menor_preco"):
            aprovados = _mais_baratos_primeiro(aprovados)
        return _preferidos_primeiro(aprovados, cfg.get("regra_da_categoria"))[:8]

    ranked = _aprovados(float(cfg["nao_repetir_dias"]))
    horas = float(cfg.get("repetir_apos_horas") or 0)
    if not ranked and horas > 0:
        # acabaram os ineditos: vale repetir produtos que ja sairam ha mais de X horas
        ranked = _aprovados(horas / 24)
        log.info("Sem produtos ineditos: repetindo os enviados ha mais de %g horas (%d opcoes)", horas, len(ranked))
    log.info("%d produtos aprovados nos filtros", len(ranked))

    erro_foto = None
    for p in ranked:
        try:
            fresh = shopee.get_product(p["itemId"])
        except Exception as e:
            log.warning("Reconferência falhou (%s): %s", p.get("productName"), e)
            continue
        if not fresh or not fresh.get("offerLink"):
            log.info("Pulado (indisponível): %s", p.get("productName"))
            continue
        old, new = float(p["price"]), float(fresh["price"])
        if old <= 0 or abs(new - old) / old > float(cfg["tolerancia_mudanca_preco"]):
            log.info("Pulado (preço mudou %.2f -> %.2f): %s", old, new, p.get("productName"))
            continue
        if (float(fresh.get("commissionRate") or 0) < float(cfg["comissao_minima"])
                or commission_brl(fresh) < float(cfg.get("comissao_minima_reais") or 0)):
            log.info("Pulado (comissao caiu para %s): %s", fresh.get("commissionRate"), p.get("productName"))
            continue
        fresh["score"] = p["score"]

        link = fresh["offerLink"]
        # settings.json e reescrito pelo rodizio a cada ciclo, entao a opcao tambem
        # pode vir do ambiente (o workflow liga com USAR_LINK_CURTO=1)
        if cfg.get("usar_link_curto") or os.environ.get("USAR_LINK_CURTO") == "1":
            try:
                # subIds = nicho e ID do anuncio: o primeiro diz de qual nicho e
                # o segundo de qual produto veio o clique (o painel de cliques da
                # Shopee nao tem relatorio por produto; ele so mostra o Sub_id).
                # A Shopee so aceita letras e numeros: "cama_mesa_banho" era
                # recusado (invalid sub id) e o post saia sem medicao nenhuma.
                sub = "".join(c for c in nicho if c.isalnum()) or "papelariaofertas"
                item = str(fresh.get("itemId") or p.get("itemId") or "").strip()
                alvo = fresh.get("productLink") or link
                try:
                    link = shopee.short_link(alvo, [sub, item] if item.isdigit() else [sub])
                except Exception as e:
                    # se a Shopee recusar dois subIds, o link nao pode ficar pior
                    # que ontem: volta para o subId so do nicho antes de desistir
                    if not item.isdigit():
                        raise
                    log.warning("Link curto com item falhou, tentando so o nicho: %s", e)
                    link = shopee.short_link(alvo, [sub])
            except Exception as e:
                # segue com o link da oferta, mas fica o alarme: sem link curto o
                # post nao tem subId e a conversao nao entra no peso do nicho
                log.warning("Link curto falhou, usando o link da oferta: %s", e)
                _alerta(f"link curto falhou ({nicho}): {str(e)[:150]}")
        if not link.startswith("https://"):
            log.info("Pulado (link inválido): %s", p.get("productName"))
            continue

        msg = write_message(fresh, link, llm, recent_styles=db.recent_styles(3),
                            show_old_price=bool(cfg.get("mostrar_preco_de", False)),
                            price_note=bool(cfg.get("aviso_preco", True)))
        result = {"status": "simulado", "product": fresh, "link": link, "msg": msg}
        if not send:
            return result
        # Post sem foto nao vale: se a imagem nao sair, tenta o proximo produto do ranking.
        try:
            foto = _enviar_com_foto(wa, group_id, fresh, msg["text"])
        except Exception as e:
            if _sem_resposta(e):
                incerto = "sem resposta no envio da foto: pode ter saido; nao repito este produto"
                # sem alarme, um WhatsApp pendurado parava o grupo em silencio
                _alerta(f"envio sem resposta no WhatsApp ({nicho}): pode nao estar saindo")
                db.add(now, "incerto", slot, fresh, link, msg, error=incerto, nicho=nicho)
                return {**result, "status": "incerto", "error": incerto}
            db.add(now, "erro", slot, fresh, link, msg, error=str(e)[:300])
            return {**result, "status": "erro", "error": str(e)}
        if foto == "incerto":
            incerto = "sem resposta no envio da foto: pode ter saido; nao repito este produto"
            _alerta(f"envio sem resposta no WhatsApp ({nicho}): pode nao estar saindo")
            db.add(now, "incerto", slot, fresh, link, msg, error=incerto, nicho=nicho)
            return {**result, "status": "incerto", "error": incerto}
        if not foto:
            erro_foto = fresh.get("imageUrl") or "sem imageUrl"
            log.warning("Pulado (sem foto): %s", p.get("productName"))
            continue
        db.add(now, "enviado", slot, fresh, link, msg, foto=foto, nicho=nicho)
        return {**result, "status": "enviado", "foto": foto}

    if send and erro_foto:
        # nada saiu porque a foto nao veio: fica registrado, nao passa como "sem produto"
        erro = f"nenhuma foto pode ser enviada (ultima tentativa: {erro_foto})"
        db.add(now, "erro", slot, error=erro[:300])
        return {"status": "erro", "error": erro}

    if send:
        db.add(now, "sem_produto", slot, error="nenhum produto aprovado neste ciclo")
    return {"status": "sem_produto"}
