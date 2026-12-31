"""Rodizio de nichos: antes de cada ciclo, troca as palavras de busca
para o proximo nicho da fila e grava o nicho usado em data/last_keyword.txt.

Assim os posts variam entre as categorias de papelaria (cadernos, canetas, mochilas...).
"""
import json
import sqlite3
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]

NICHOS = {
    "caderno_materias": [
        "caderno 10 matérias capa dura", "caderno universitário 10 matérias", "caderno 10 matérias feminino",
        "caderno 10 matérias jandaia", "caderno 10 matérias tilibra", "caderno 12 matérias capa dura",
        "caderno 15 matérias capa dura", "caderno 20 matérias capa dura",
    ],
    "caderno_1_feminino": [
        "caderno 1 matéria feminino", "kit cadernos universitários 1 matéria feminino", "caderno 1 matéria stella",
        "kit cadernos 1 matéria 80 folhas", "caderno 1 matéria capa dura feminino", "caderno universitário 1 matéria",
    ],
    "caderno_1_masculino": [
        "caderno 1 matéria masculino", "kit cadernos universitários 1 matéria masculino", "caderno 1 matéria flow",
        "kit cadernos 1 matéria 80 folhas", "caderno 1 matéria capa dura masculino", "caderno universitário 1 matéria",
    ],
    "cadernos": [
        "caderno escolar", "kit caderno escolar", "caderno brochura", "caderno espiral infantil",
        "caderno de desenho", "caderno caligrafia",
    ],
    "kit_canetas": [
        "kit caneta", "kit caneta colorida", "kit caneta gel", "kit caneta esferográfica",
        "kit caneta fofa", "caneta caixa 50 unidades",
    ],
    "canetas": [
        "caneta esferográfica", "caneta gel", "caneta apagável", "caneta fofa",
    ],
    "canetinhas": [
        "canetinha hidrográfica", "marca texto", "kit marca texto pastel",
        "caneta ponta pincel", "giz de cera",
    ],
    "kit_lapis_cor": [
        "lápis de cor 24 cores", "lápis de cor 12 cores", "lápis de cor 36 cores", "kit lápis de cor",
        "lápis de cor faber castell", "lápis de cor 48 cores",
    ],
    "kit_lapis": [
        "kit lápis de escrever", "kit lápis preto", "kit lápis escolar", "kit lápis grafite hb",
        "lápis preto caixa 12 unidades",
    ],
    "lapis": [
        "lápis de escrever", "lápis grafite hb", "lápis tabuada", "lápis triangular",
    ],
    "lapiseira": [
        "lapiseira", "lapiseira 0.7", "kit lapiseira grafite", "grafite 0.7",
    ],
    "borracha_apontador": [
        "borracha escolar", "kit borracha", "apontador", "apontador com depósito",
        "apontador elétrico",
    ],
    "estojo": [
        "estojo escolar", "estojo escolar infantil", "estojo grande lápis",
        "estojo box 100 pens",
    ],
    "mochila_menina": [
        "kit mochila escolar rodinhas feminina 3 peças", "kit mochila rodinhas infantil menina lancheira estojo",
        "kit mochila rodinhas princesas", "kit mochila rodinhas frozen", "kit mochila rodinhas barbie",
        "kit mochila rodinhas stitch", "kit mochila rodinhas unicórnio",
    ],
    "mochila_menino": [
        "kit mochila escolar rodinhas masculina 3 peças", "kit mochila rodinhas infantil menino lancheira estojo",
        "kit mochila rodinhas homem aranha", "kit mochila rodinhas marvel", "kit mochila rodinhas dinossauro",
        "kit mochila rodinhas sonic", "kit mochila rodinhas carros",
    ],
    "agenda": [
        "agenda escolar", "agenda 2027", "planner estudante", "agenda infantil",
    ],
    "regua": [
        "régua escolar", "kit régua geométrica", "régua 30cm", "compasso escolar",
    ],
    "cola_tesoura": [
        "tesoura escolar", "cola bastão", "cola branca escolar", "massinha de modelar",
        "tinta guache",
    ],
    "kit_escolar": [
        "kit material escolar", "kit escolar completo", "kit papelaria",
    ],
}

# Prioridade pedida pelo dono (30/12/2026): cadernos escolares, kit de lapis de
# escrever, kit de lapis de cor, kit de canetas e mochila infantil de menina e de menino saem 4 vezes por volta; as
# demais, 1 vez. Da 7 de cada 10 publicacoes para as prioritarias.
PRIORIDADE = ["caderno_materias", "kit_canetas", "mochila_menina", "kit_lapis_cor", "mochila_menino", "kit_lapis",
              "caderno_1_feminino", "caderno_1_masculino", "cadernos"]
RODADAS_PRIORIDADE = 4
# O dono pediu mais cadernos de 10 materias capa dura (modelo Jandaia Stella): eles
# saem 4 vezes por volta e os demais cadernos, 2.
# Os de 1 materia (modelo kit Loop feminino, "so que masculino tambem") somam 4: 2 e 2.
RODADAS = {"cadernos": 2, "caderno_1_feminino": 2, "caderno_1_masculino": 2}

OUTROS = ["canetas", "lapis", "canetinhas", "lapiseira", "borracha_apontador", "estojo",
          "agenda", "regua", "cola_tesoura", "kit_escolar"]

# O produto precisa ser da categoria da vez. Sem isso, como o mais barato vem
# primeiro, um estojo de R$ 10 que aparece na busca de mochila tomaria a vaga dela.
#   produto: precisa ter um destes; tambem: e mais um destes;
#   preferir: quem tem um destes passa na frente (os demais so completam);
#   todos: precisa de um termo de cada grupo; ajustes: troca filtros so desta categoria;
#   kit: so conjuntos; nao: barra estes, a menos que tenha um de "salvo"
CRIANCA = ["infantil", "criança", "menina", "menino", "juvenil", "kids", "rodinha"]
MENINA = ["menina", "feminina", "feminino"]
MENINO = ["menino", "masculina", "masculino"]
# Mochila no modelo que o dono mandou (30/12/2026): kit com rodinhas, lancheira e
# estojo, de personagem. Preco nao importa ("quanto maior o preco, maior a
# qualidade"), com teto de R$ 500: sem mais barato primeiro, e com piso para nao sair kit
# simples. Kit bom vende menos unidades, entao o minimo de vendas cai; nota e
# comissao minimas continuam as mesmas.
KIT_MOCHILA = [["rodinha", "carrinho", "rodas"], ["lancheira"], ["estojo"]]
AJUSTES_MOCHILA = {"preco_minimo": 150, "preco_maximo": 500, "priorizar_menor_preco": False,
                   "vendas_minimas": 10}
DE_MENINO = MENINO + ["homem aranha", "homem-aranha", "spider", "dinossauro", "hot wheels", "carros", "sonic", "hulk"]
DE_MENINA = MENINA + ["princesa", "barbie", "frozen", "unicórnio", "sereia", "bailarina", "minnie"]
UMA_MATERIA = [["1 matéria", "1 mat", "uma matéria"]]
FORA_CADERNO_1 = ["música", "inteligente", "disco", "moleskine", "sketchbook", "caligrafia", "caneta"]
CADERNO_FEM = MENINA + ["stella", "stela", "loop", "conto de fada", "barbie", "hello kitty", "hug me"]
CADERNO_MASC = MENINO + ["flow", "futebol", "homem aranha", "homem-aranha", "sonic", "carros"]
# Aparecem na busca de lapis e caderno, mas sao outro produto.
NAO_E_LAPIS = ["bolsinha", "porta lápis", "porta-lápis", "etiqueta", "etiquetas"]

REGRAS = {
    "caderno_materias": {"produto": ["caderno"], "todos": [["matéria", "universitário"], ["capa dura"]],
                         "nao": ["1 matéria", "moleskine", "sketchbook", "caligrafia", "refil"]},
    "caderno_1_feminino": {"produto": ["caderno"], "todos": UMA_MATERIA, "nao": CADERNO_MASC, "salvo": CADERNO_FEM,
                           "nunca": FORA_CADERNO_1, "preferir": CADERNO_FEM, "ajustes": {"vendas_minimas": 20}},
    "caderno_1_masculino": {"produto": ["caderno"], "todos": UMA_MATERIA, "nao": CADERNO_FEM, "salvo": CADERNO_MASC,
                            "nunca": FORA_CADERNO_1, "preferir": CADERNO_MASC, "ajustes": {"vendas_minimas": 20}},
    "cadernos": {"produto": ["caderno"], "nao": ["moleskine", "sketchbook", "stencil", "etiqueta", "etiquetas", "adesivos"]},
    "kit_canetas": {"produto": ["caneta"], "kit": True,
                    "nao": ["construção", "furos", "quadro branco", "lousa", "corretiva", "caderno"]},
    "canetas": {"produto": ["caneta"]},
    "kit_lapis_cor": {"produto": ["lápis de cor", "lápis cor"], "kit": True},
    "kit_lapis": {"produto": ["lápis"], "kit": True,
                  "nao": ["lápis de cor", "lápis cor"] + NAO_E_LAPIS, "ajustes": {"vendas_minimas": 20}},
    "lapis": {"produto": ["lápis"], "nao": ["giz de cera"] + NAO_E_LAPIS},
    "mochila_menina": {"produto": ["mochila"], "tambem": CRIANCA, "todos": KIT_MOCHILA,
                       "nao": DE_MENINO, "salvo": DE_MENINA, "ajustes": AJUSTES_MOCHILA},
    "mochila_menino": {"produto": ["mochila"], "tambem": CRIANCA, "todos": KIT_MOCHILA,
                       "nao": DE_MENINA, "salvo": DE_MENINO, "ajustes": AJUSTES_MOCHILA},
    "canetinhas": {"produto": ["canetinha", "marca texto", "marca-texto", "marcador", "caneta", "giz de cera"]},
    "lapiseira": {"produto": ["lapiseira", "grafite"], "nao": NAO_E_LAPIS},
    "borracha_apontador": {"produto": ["borracha", "apontador"]},
    "estojo": {"produto": ["estojo"]},
    "agenda": {"produto": ["agenda", "planner"]},
    "regua": {"produto": ["régua", "esquadro", "transferidor", "compasso"]},
    "cola_tesoura": {"produto": ["tesoura", "cola", "massinha", "massa de modelar", "guache"]},
    "kit_escolar": {"produto": ["kit", "material escolar"]},
}

# Ordem unica (para relatorios e para saber quais nichos existem).
ORDEM = PRIORIDADE + OUTROS


PESO_ARQUIVO = "nichos_peso.json"


def _pesos() -> dict:
    """Rodadas de cada nicho = base (RODADAS_PRIORIDADE ou 1) x multiplicador medido.

    O multiplicador vem de data/nichos_peso.json, escrito pelo checar_visitas.py
    a partir dos cliques (ou, sem cliques recentes, das conversoes) da Shopee.
    O multiplicador so soma rodadas: nicho prioritario nao perde a prioridade
    por ter saido mais vezes.

    Como cada rodada e um numero inteiro, a sobra do arredondamento vai para
    quem tem a maior fracao: um nicho com 1,47x nao perde o ganho por causa do
    round().
    """
    try:
        extra = json.loads((ROOT / "data" / PESO_ARQUIVO).read_text(encoding="utf-8"))
    except (FileNotFoundError, ValueError):
        extra = {}
    bruto = {}
    for nicho in ORDEM:
        base = RODADAS.get(nicho, RODADAS_PRIORIDADE if nicho in PRIORIDADE else 1)
        try:
            mult = float(extra.get(nicho, 1))
        except (TypeError, ValueError):
            mult = 1
        bruto[nicho] = min(8.0, base * max(1.0, mult))
    pesos = {n: max(1, int(v)) for n, v in bruto.items()}
    alvo = max(len(ORDEM), round(sum(bruto.values())))
    sobra = alvo - sum(pesos.values())
    fracao = sorted(ORDEM, key=lambda n: -(bruto[n] - int(bruto[n])))
    for nicho in fracao[:max(0, sobra)]:
        pesos[nicho] = min(8, pesos[nicho] + 1)
    return pesos


def _voltas(pesos: dict) -> list:
    """Distribui as rodadas espalhadas, sem dois nichos iguais seguidos.

    Round-robin ponderado suave: cada nicho acumula seu peso a cada passo e o
    maior saldo sai, pagando o total. Nichos pesados ficam bem espalhados, sem
    sobrar um bloco repetido no fim da volta.
    """
    total = sum(int(v) for v in pesos.values())
    saldo = {n: 0 for n in pesos}
    saida = []
    for _ in range(total):
        for n, v in pesos.items():
            saldo[n] += int(v)
        escolha = max((n for n in pesos if int(pesos[n]) > 0 and n != (saida[-1] if saida else None)),
                      key=lambda n: saldo[n])
        saldo[escolha] -= total
        saida.append(escolha)
    # Fim da volta emenda com o inicio da proxima: troca o ultimo por um
    # item do meio que nao repita vizinho, se os dois pontas forem iguais.
    if len(saida) > 3 and saida[0] == saida[-1]:
        for k in range(len(saida) // 2, len(saida) - 2):
            a, b = saida[k - 1], saida[k + 1]
            if saida[-1] not in (a, b) and saida[k] not in (saida[-2], saida[0]):
                saida[k], saida[-1] = saida[-1], saida[k]
                break
    return saida


def _sequencia(pesos: dict) -> list:
    """Intercala as prioritarias com as demais em proporcao constante.

    Numa volta unica, as categorias de peso 1 saiam todas em bloco e o grupo
    ficava uma hora sem nenhuma prioritaria.
    """
    pri = _voltas({n: v for n, v in pesos.items() if n in PRIORIDADE})
    out = _voltas({n: v for n, v in pesos.items() if n not in PRIORIDADE})
    marcados = [((i + 0.5) / len(pri), n) for i, n in enumerate(pri)]
    marcados += [((i + 0.5) / len(out), n) for i, n in enumerate(out)]
    return [n for _, n in sorted(marcados, key=lambda m: m[0])]


def _ultimo_registro() -> int:
    """ID da ultima tentativa de publicacao (enviada ou nao) no historico."""
    arq = ROOT / "data" / "papelaria.db"
    if not arq.exists():
        return 0
    try:
        db = sqlite3.connect(arq)
        try:
            return int(db.execute("SELECT COALESCE(MAX(id), 0) FROM posts").fetchone()[0])
        finally:
            db.close()
    except sqlite3.Error:
        return 0


def main():
    estado = ROOT / "data" / "last_keyword.txt"
    posicao = ROOT / "data" / "posicao_rodizio.txt"
    sequencia = _sequencia(_pesos())
    try:
        anterior = estado.read_text(encoding="utf-8").strip()
    except FileNotFoundError:
        anterior = ""
    try:
        partes = posicao.read_text(encoding="utf-8").split()
        pos = int(partes[0])
        visto = int(partes[1]) if len(partes) > 1 else -1
    except (FileNotFoundError, ValueError, IndexError):
        visto = -1
        # primeira vez: continua de onde o rodizio antigo parou, se der
        pos = sequencia.index(anterior) if anterior in sequencia else -1

    # So passa para a proxima categoria depois de uma tentativa de publicar. A
    # maioria dos ciclos so espera o horario: se eles tambem avancassem a fila,
    # varias categorias nunca sairiam.
    ultimo = _ultimo_registro()
    if ultimo != visto or pos < 0:
        pos += 1
    pos %= len(sequencia)
    proximo = sequencia[pos]

    cfg_path = ROOT / "settings.json"
    cfg = json.loads(cfg_path.read_text(encoding="utf-8-sig"))
    if cfg.get("modo") != "automatico":
        # desligado: nao avanca a fila nem gera commit de historico a cada 5 minutos
        print("modo teste: rodizio parado")
        return
    cfg["palavras_de_busca"] = NICHOS[proximo]
    cfg["regra_da_categoria"] = REGRAS[proximo]
    # Ritmo pedido pelo dono (30/12/2026): 7 por hora, uns 8 minutos entre ofertas.
    # Mora em data/ritmo.json, como no Bolso Feliz: o settings.json e regravado a
    # cada ciclo e um commit nele pode dar conflito com o robo ligado.
    try:
        ritmo = json.loads((ROOT / "data" / "ritmo.json").read_text(encoding="utf-8"))
    except (FileNotFoundError, ValueError):
        ritmo = {}
    for chave in ("mensagens_por_hora", "intervalo_minimo_minutos", "tolerancia_minutos", "variacao_minutos"):
        if chave in ritmo:
            cfg[chave] = int(ritmo[chave])
    # Comissao acima de 10%, pedida pelo dono em 31/12/2026 (0.101 = maior que 10%).
    # E pelo menos R$ 3 de comissao por venda: a porcentagem sozinha deixava passar
    # item de R$ 11 que rende R$ 1,20.
    for chave in ("comissao_minima", "comissao_minima_reais"):
        if chave in ritmo:
            cfg[chave] = float(ritmo[chave])
    cfg_path.write_text(json.dumps(cfg, ensure_ascii=False, indent=4), encoding="utf-8")

    estado.parent.mkdir(parents=True, exist_ok=True)
    estado.write_text(proximo, encoding="utf-8")
    posicao.write_text(f"{pos} {ultimo}", encoding="utf-8")
    print(f"nicho do ciclo: {proximo} ({pos + 1}/{len(sequencia)})")


if __name__ == "__main__":
    main()
