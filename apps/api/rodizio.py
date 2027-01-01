"""Rodizio de nichos: antes de cada ciclo, troca as palavras de busca
para o proximo nicho da fila e grava o nicho usado em data/last_keyword.txt.

Assim os posts variam entre as categorias de papelaria (cadernos, canetas, mochilas...).
"""
import json
import sqlite3
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]

NICHOS = {
    "papelaria_fofa": [
        "kit papelaria kawaii", "kit papelaria fofa", "kit papelaria surpresa", "papelaria kawaii", "papelaria fofa",
        "caixa surpresa papelaria", "kit papelaria criativa", "kit papelaria capivara",
    ],
    "estojo_box": [
        "estojo box", "estojo grande capacidade", "estojo box 100 pens", "estojo escolar grande capacidade zíper",
        "estojo kawaii grande capacidade", "estojo duplo grande capacidade", "estojo organizador canetas grande",
    ],
    "canetas_dupla": [
        "canetas ponta dupla", "marcador ponta dupla 48 cores", "marcadores dual brush kit", "canetas dual brush 24 cores",
        "marcador artístico ponta dupla 36 cores", "canetinha ponta dupla pincel", "marcadores coloridos 60 cores",
    ],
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
        "caderno de desenho", "caderno caligrafia", "kit caderno brochura 96 folhas", "kit caderno de desenho",
    ],
    "kit_canetas": [
        "kit caneta", "kit caneta colorida", "kit caneta gel", "kit caneta esferográfica",
        "kit caneta fofa", "caneta caixa 50 unidades",
    ],
    "canetas": [
        "caneta esferográfica", "caneta gel", "caneta apagável", "caneta fofa", "caneta azul preta vermelha",
        "caneta colorida", "caneta caixa 50 azul",
    ],
    "canetinhas": [
        "canetinha hidrográfica", "canetinha 24 cores", "canetinha lavável", "caneta ponta pincel", "caneta dual brush",
    ],
    "marca_texto": [
        "marca texto pastel", "kit marca texto pastel", "marca texto", "marca texto 12 cores", "marca texto stabilo",
    ],
    "giz_cera": [
        "giz de cera", "giz de cera 24 cores", "giz de cera triangular", "gizão de cera", "giz de cera kit",
    ],
    "kit_lapis_cor": [
        "lápis de cor 24 cores", "lápis de cor 12 cores", "lápis de cor 36 cores", "kit lápis de cor",
        "lápis de cor faber castell", "lápis de cor 48 cores",
    ],
    "kit_lapis": [
        "kit lápis de escrever", "kit lápis preto", "kit lápis escolar", "kit lápis grafite hb",
        "lápis preto caixa 12 unidades", "lápis preto caixa 72 unidades", "lápis preto hb caixa 144",
        "lápis faber castell preto kit",
    ],
    "lapis": [
        "lápis de escrever", "lápis grafite hb", "lápis tabuada", "lápis triangular", "lápis preto hb",
        "lápis preto com borracha",
    ],
    "lapiseira": [
        "lapiseira", "lapiseira 0.7", "kit lapiseira grafite", "grafite 0.7",
    ],
    "borracha": [
        "borracha escolar", "kit borracha", "borracha branca escolar", "borracha caixa 40 unidades",
        "borracha mercur caixa", "borracha faber castell", "borracha kawaii kit",
    ],
    "apontador": [
        "apontador", "apontador com depósito", "apontador elétrico", "kit apontador", "apontador caixa unidades",
        "apontador faber castell",
    ],
    "estojo": [
        "estojo escolar", "estojo escolar infantil", "estojo grande lápis",
        "estojo box 100 pens", "estojo escolar 3 divisórias", "estojo escolar kawaii", "estojo escolar 3d",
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
        "régua escolar", "régua 30cm", "kit régua 30cm", "régua 30 cm pacote", "régua 30cm acrílico", "régua flexível 30cm",
        "kit régua geométrica",
    ],
    "geometria": [
        "compasso escolar", "esquadro", "transferidor", "kit geométrico escolar", "kit régua geométrica",
        "kit compasso",
    ],
    "cola": [
        "cola bastão", "cola branca escolar", "cola bastão caixa", "kit cola bastão", "cola branca 1kg escolar",
        "cola colorida glitter escolar",
    ],
    "tesoura": [
        "tesoura escolar", "tesoura sem ponta", "kit tesoura escolar", "tesoura escolar caixa", "tesoura de picotar escolar",
    ],
    "massa_modelar": [
        "massinha de modelar", "massa de modelar 12 cores", "kit massinha de modelar", "massa de modelar acrilex",
    ],
    "tinta_pincel": [
        "tinta guache", "kit pincel escolar", "pincel escolar", "tinta guache 12 cores", "kit pintura infantil guache",
    ],
    "papel": [
        "papel sulfite a4", "papel sulfite colorido", "papel a4 500 folhas", "papel color set", "papel colorido escolar",
        "papel cartão colorido", "kit papel criativo",
    ],
    "pasta": [
        "pasta com elástico", "pasta organizadora escolar", "pasta sanfonada", "pasta catálogo", "pasta aba elástico kit",
        "pasta escolar a4",
    ],
    "post_it": [
        "post it", "post-it", "bloco adesivo", "notas adesivas", "kit notas adesivas", "marcador de página adesivo",
    ],
    "fichario": [
        "fichário", "fichário escolar", "fichário universitário", "fichário a5", "caderno argolado",
    ],
    "calculadora": [
        "calculadora simples", "calculadora escolar", "calculadora de mesa", "calculadora 12 dígitos", "calculadora básica",
    ],
    "kit_escolar": [
        "kit material escolar", "kit escolar completo", "kit papelaria",
    ],
}

# Prioridade pedida pelo dono. Em 01/01/2027 ele pediu para maneirar nos cadernos
# (eram 1 em cada 4 publicacoes, agora uns 1 em cada 10) e dar mais espaco a lapis de
# cor, lapis de escrever, borracha e regua, seguindo a lista de material do
# Fundamental 1 e 2. Kits de caneta e mochilas continuam como estavam.
PRIORIDADE = ["papelaria_fofa", "estojo_box", "canetas_dupla", "kit_lapis_cor", "mochila_menina", "kit_lapis", "kit_canetas", "mochila_menino", "borracha", "regua",
              "lapis", "caderno_materias", "cadernos", "caderno_1_feminino", "caderno_1_masculino"]
CADERNOS = ["caderno_materias", "cadernos", "caderno_1_feminino", "caderno_1_masculino"]
DIFERENTES_NICHOS = ["papelaria_fofa", "estojo_box", "canetas_dupla"]
RODADAS_PRIORIDADE = 4
# Rodadas por volta de quem foge do padrao (4 nas prioritarias, 1 nas demais).
RODADAS = {# 01/01/2027: "umas coisinhas mais diferentes", com mais relevancia que as outras
           "papelaria_fofa": 5, "estojo_box": 5, "canetas_dupla": 5,
           "borracha": 3, "regua": 3, "lapis": 3,
           "caderno_materias": 2, "cadernos": 2, "caderno_1_feminino": 1, "caderno_1_masculino": 1,
           # "produtos extras que vendem muito"
           "marca_texto": 2, "post_it": 2, "estojo": 2, "canetas": 2}

OUTROS = ["marca_texto", "post_it", "estojo", "canetas", "fichario", "apontador", "canetinhas", "giz_cera", "cola",
          "tesoura", "massa_modelar", "tinta_pincel", "geometria", "papel", "pasta", "calculadora", "lapiseira",
          "agenda", "kit_escolar"]

# Filtro de nomes que vale junto com o do settings.json. Fica aqui porque o
# settings.json e regravado pelo robo ligado: um commit nele da conflito.
ESCOLA = ["escolar", "escola", "infantil", "criança", "papelaria", "estudante"]
DEVE_EXTRA = ["papelaria kawaii", "papelaria fofa", "papelaria criativa", "papelaria surpresa", "kit de papelaria",
              "papel sulfite", "sulfite", "papel a4", "papel colorido", "papel cartão", "color set", "papel criativo",
              "pasta", "post it", "post-it", "bloco adesivo", "blocos adesivos", "bloco de notas", "notas adesivas",
              "nota adesiva", "marcador de página", "calculadora", "pincel", "pincéis", "gizão", "caderno argolado"]
PROIBIDOS_EXTRA = ["autoclave", "esterilização", "controle de vendas", "térmica para impressora", "etiquetadora",
                   "bisturi", "pokemon", "pokémon", "tcg", "mega hair", "mega-hair", "queratina", "casamento", "daminha",
                   "supermercado", "cortiça", "cirúrgica", "estética", "gestante", "gestantes", "sua logo", "seu logo", "logomarca",
                   "marcenaria", "grampos", "embalagem", "embalagens", "ventosa", "blocagem", "para vendas", "confeitaria", "churrasco", "fotográfico", "sublimação", "sublimático"]
JUNTO_EXTRA = {
    "pasta": ESCOLA + ["elástico", "organizadora", "sanfonada", "catálogo", "a4", "documentos", "polionda"],
    "pincel": ESCOLA + ["pintura", "guache", "artesanato", "aquarela", "desenho"],
    "pincéis": ESCOLA + ["pintura", "guache", "artesanato", "aquarela", "desenho"],
}


def completar(cfg: dict) -> dict:
    """Soma os termos da lista de material escolar aos do settings.json (sem repetir)."""
    for chave, extra in (("nome_deve_conter", DEVE_EXTRA), ("nome_nao_pode_conter", PROIBIDOS_EXTRA)):
        if cfg.get(chave):
            cfg[chave] = list(dict.fromkeys(cfg[chave] + extra))
    cfg["buscar_por_comissao"] = True
    cfg["exige_junto"] = {**(cfg.get("exige_junto") or {}), **JUNTO_EXTRA}
    return cfg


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

# Produto escolar barato so rende R$ 3 em kit ou pacote, que vende menos unidades.
POUCAS_VENDAS = {"vendas_minimas": 20}

# Modelos que o dono mandou em 01/01/2027. Dois dos tres rendem R$ 1,87 e R$ 2,60 por
# venda: nestas categorias o minimo em reais e menor, senao os proprios exemplos cairiam.
#   itens: anuncios do dono, consultados pelo ID e com preferencia sobre os demais
DIFERENTES = {"vendas_minimas": 20, "comissao_minima_reais": 1.5}

REGRAS = {
    "papelaria_fofa": {"produto": ["papelaria", "kawaii", "kit escolar"], "kit": True, "itens": ["58051734934"],
                       "tambem": ["kawaii", "fofo", "fofa", "fofos", "fofas", "surpresa", "criativa", "criativo",
                                  "capivara", "stitch"],
                       "nao": ["mochila", "etiqueta", "caderno inteligente"],
                       # o kit surpresa que o dono mandou tem nota 4,6
                       "ajustes": {**DIFERENTES, "nota_minima": 4.6}},
    "estojo_box": {"produto": ["estojo"], "itens": ["18099270195"],
                   "tambem": ["box", "grande capacidade", "100 pens", "duplo", "grande"],
                   "nao": ["mochila", "lápis de cor", "canetinha", "giz de cera", "lancheira"], "ajustes": DIFERENTES},
    "canetas_dupla": {"produto": ["caneta", "canetinha", "marcador", "marcadores"], "itens": ["58206255931"],
                      "tambem": ["ponta dupla", "pontas duplas", "dupla ponta", "dual brush", "duas pontas", "dual tip",
                                 "2 pontas"],
                      "nao": ["caderno", "tecido", "quadro branco", "etiqueta"], "ajustes": DIFERENTES},
    "caderno_materias": {"produto": ["caderno"], "todos": [["matéria", "universitário"], ["capa dura"]],
                         "nao": ["1 matéria", "moleskine", "sketchbook", "caligrafia", "refil"]},
    "caderno_1_feminino": {"produto": ["caderno"], "todos": UMA_MATERIA, "nao": CADERNO_MASC, "salvo": CADERNO_FEM,
                           "nunca": FORA_CADERNO_1, "preferir": CADERNO_FEM, "ajustes": {"vendas_minimas": 20}},
    "caderno_1_masculino": {"produto": ["caderno"], "todos": UMA_MATERIA, "nao": CADERNO_FEM, "salvo": CADERNO_MASC,
                            "nunca": FORA_CADERNO_1, "preferir": CADERNO_MASC, "ajustes": {"vendas_minimas": 20}},
    "cadernos": {"produto": ["caderno"], "nao": ["moleskine", "sketchbook", "stencil", "etiqueta", "etiquetas", "adesivos"]},
    "kit_canetas": {"produto": ["caneta"], "kit": True,
                    "nao": ["construção", "furos", "quadro branco", "lousa", "corretiva", "caderno", "etiqueta"]},
    "canetas": {"produto": ["caneta"], "nao": ["caderno", "etiqueta", "tecido", "quadro branco"]},
    "kit_lapis_cor": {"produto": ["lápis de cor", "lápis cor"], "kit": True},
    "kit_lapis": {"produto": ["lápis"], "kit": True,
                  "nao": ["lápis de cor", "lápis cor"] + NAO_E_LAPIS, "ajustes": {"vendas_minimas": 20}},
    "lapis": {"produto": ["lápis"], "nao": ["giz de cera", "lápis de cor", "lápis cor", "canetinha"] + NAO_E_LAPIS,
              "ajustes": POUCAS_VENDAS},
    "mochila_menina": {"produto": ["mochila"], "tambem": CRIANCA, "todos": KIT_MOCHILA,
                       "nao": DE_MENINO, "salvo": DE_MENINA, "ajustes": AJUSTES_MOCHILA},
    "mochila_menino": {"produto": ["mochila"], "tambem": CRIANCA, "todos": KIT_MOCHILA,
                       "nao": DE_MENINA, "salvo": DE_MENINO, "ajustes": AJUSTES_MOCHILA},
    "canetinhas": {"produto": ["canetinha", "ponta pincel", "dual brush", "brush"], "nao": ["marca texto", "marca-texto"]},
    "marca_texto": {"produto": ["marca texto", "marca-texto", "marcador de texto"], "preferir": ["pastel", "tons pastéis"]},
    "giz_cera": {"produto": ["giz de cera", "gizão"], "ajustes": POUCAS_VENDAS},
    "lapiseira": {"produto": ["lapiseira", "grafite"], "nao": NAO_E_LAPIS},
    "borracha": {"produto": ["borracha"], "nao": ["lápis", "lapiseira", "caneta", "carimbo", "elástico", "apontador"],
                 "salvo": ["kit borracha", "borracha escolar", "borracha branca"], "ajustes": POUCAS_VENDAS},
    "apontador": {"produto": ["apontador"], "nao": ["lápis jumbo", "kit lápis"], "ajustes": POUCAS_VENDAS},
    "estojo": {"produto": ["estojo"], "nao": ["mochila", "lápis de cor", "canetinha", "giz de cera"]},
    "agenda": {"produto": ["agenda", "planner"]},
    "regua": {"produto": ["régua"], "nao": ["patchwork", "modelagem", "quilting", "caderno", "estojo"],
              "ajustes": POUCAS_VENDAS},
    "geometria": {"produto": ["esquadro", "transferidor", "compasso", "geométrico", "geométrica"],
                  "nao": ["metálico", "metálica", "carpinteiro", "pedreiro", "marceneiro"],
                  "ajustes": POUCAS_VENDAS},
    "cola": {"produto": ["cola"], "nao": ["tesoura", "madeira"], "ajustes": POUCAS_VENDAS},
    "tesoura": {"produto": ["tesoura"], "ajustes": POUCAS_VENDAS},
    "massa_modelar": {"produto": ["massinha", "massa de modelar", "massa modelar"], "ajustes": POUCAS_VENDAS},
    "tinta_pincel": {"produto": ["guache", "pincel", "pincéis"], "nao": ["caneta", "marcador"], "ajustes": POUCAS_VENDAS},
    "papel": {"produto": ["sulfite", "papel a4", "papel colorido", "papel cartão", "color set", "papel criativo"],
              "nao": ["caderno", "pasta", "adesivo", "cartaz", "foto"], "ajustes": POUCAS_VENDAS},
    "pasta": {"produto": ["pasta"], "nao": ["mochila", "notebook"], "ajustes": POUCAS_VENDAS},
    "post_it": {"produto": ["post it", "post-it", "bloco adesivo", "blocos adesivos", "bloco de notas", "notas adesivas",
                            "nota adesiva", "marcador de página"], "nao": ["caneta", "caderno", "chaveiro", "base de corte"], "ajustes": POUCAS_VENDAS},
    "fichario": {"produto": ["fichário", "caderno argolado"], "nao": ["refil", "refis", "divisória", "álbum", "cartas", "fotos", "fichas"],
                 "ajustes": POUCAS_VENDAS},
    "calculadora": {"produto": ["calculadora"], "nao": ["científica", "financeira"], "ajustes": POUCAS_VENDAS},
    "kit_escolar": {"produto": ["kit", "material escolar"], "nao": ["mochila", "etiqueta"]},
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
    # Os tipos de caderno contam como um so na fila, para nao sairem juntos; os
    # "diferentes" tambem, para ficarem espalhados pela hora.
    grupos = {"_caderno": CADERNOS, "_diferente": DIFERENTES_NICHOS}
    pri, filas = {}, {}
    for g, nomes in grupos.items():
        parte = {n: pesos[n] for n in nomes}
        pri[g], filas[g] = sum(parte.values()), iter(_voltas(parte))
    juntos = CADERNOS + DIFERENTES_NICHOS
    pri.update({n: v for n, v in pesos.items() if n in PRIORIDADE and n not in juntos})
    pri = [next(filas[n]) if n in filas else n for n in _voltas(pri)]
    out = _voltas({n: v for n, v in pesos.items() if n not in PRIORIDADE})
    marcados = [((i + 0.5) / len(pri), n) for i, n in enumerate(pri)]
    marcados += [((i + 0.5) / len(out), n) for i, n in enumerate(out)]
    return [n for _, n in sorted(marcados, key=lambda m: m[0])]


HORAS_SEM_PRODUTO = 2


def _vazios(arq: Path, marcar: str = "") -> set:
    """Categorias sem produto aprovado ha menos de 2 horas: a vez delas e pulada.

    Cada tentativa vazia custa uns 2 minutos; varias seguidas atrasavam a oferta
    em mais de 10. O arquivo fica so na maquina do plantao (.gitignore).
    """
    try:
        dados = json.loads(arq.read_text(encoding="utf-8"))
    except (FileNotFoundError, ValueError):
        dados = {}
    agora = time.time()
    if marcar:
        dados[marcar] = agora
    dados = {n: t for n, t in dados.items() if agora - float(t) < HORAS_SEM_PRODUTO * 3600}
    if dados or arq.exists():
        arq.write_text(json.dumps(dados), encoding="utf-8")
    return set(dados)


def _ultimo_status() -> str:
    try:
        db = sqlite3.connect(ROOT / "data" / "papelaria.db")
        try:
            linha = db.execute("SELECT status FROM posts ORDER BY id DESC LIMIT 1").fetchone()
            return linha[0] if linha else ""
        finally:
            db.close()
    except sqlite3.Error:
        return ""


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
    vazia = ""
    if ultimo != visto or pos < 0:
        pos += 1
        if visto >= 0 and ultimo != visto and _ultimo_status() == "sem_produto":
            vazia = anterior
    # Categoria vazia e pulada sempre: quem descobre pode ser a tentativa de publicar ou
    # a preparacao feita enquanto o robo espera o horario (papelaria.py).
    vazios = _vazios(ROOT / "data" / "vazios.json", vazia)
    for _ in sequencia:
        if sequencia[pos % len(sequencia)] not in vazios:
            break
        pos += 1
    pos %= len(sequencia)
    proximo = sequencia[pos]

    cfg_path = ROOT / "settings.json"
    cfg = json.loads(cfg_path.read_text(encoding="utf-8-sig"))
    if cfg.get("modo") != "automatico":
        # desligado: nao avanca a fila nem gera commit de historico a cada 5 minutos
        print("modo teste: rodizio parado")
        return
    completar(cfg)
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
    # Comissao de 10% ou mais (o dono pediu "acima de 10%" em 31/12/2026 e "10% ou mais" em 01/01/2027).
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
