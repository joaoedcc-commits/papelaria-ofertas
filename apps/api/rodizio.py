"""Rodizio de nichos: antes de cada ciclo, troca as palavras de busca
para o proximo nicho da fila e grava o nicho usado em data/last_keyword.txt.

Assim os posts variam entre as categorias de papelaria (cadernos, canetas, mochilas...).
"""
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]

NICHOS = {
    "cadernos": [
        "caderno escolar", "caderno universitário", "kit caderno escolar",
        "caderno brochura", "caderno espiral infantil", "caderno de desenho",
        "caderno caligrafia",
    ],
    "canetas": [
        "kit caneta", "caneta esferográfica", "caneta gel", "kit caneta colorida",
        "caneta apagável", "caneta fofa",
    ],
    "canetinhas": [
        "canetinha hidrográfica", "marca texto", "kit marca texto pastel",
        "caneta ponta pincel", "giz de cera",
    ],
    "lapis": [
        "lápis de cor", "lápis de escrever", "kit lápis preto", "lápis grafite hb",
        "kit lápis escolar",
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
    "mochila": [
        "mochila escolar infantil", "mochila infantil", "mochila escolar juvenil",
        "mochila escolar rodinhas", "kit mochila lancheira estojo",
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

# Categorias com prioridade saem o dobro de vezes.
PRIORIDADE = ["cadernos", "canetas", "lapis", "mochila", "estojo"]

# As demais entram entre as de prioridade, uma a uma.
OUTROS = ["canetinhas", "lapiseira", "borracha_apontador", "agenda", "regua",
          "cola_tesoura", "kit_escolar"]

# Ordem unica (para relatorios e para saber quais nichos existem).
ORDEM = PRIORIDADE + OUTROS


PESO_ARQUIVO = "nichos_peso.json"


def _pesos() -> dict:
    """Rodadas de cada nicho = base (2 para prioridade) x multiplicador medido.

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
        base = 2 if nicho in PRIORIDADE else 1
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


def _sequencia(pesos: dict) -> list:
    """Distribui as rodadas sem dois nichos iguais seguidos.

    Entre nichos com a mesma contagem, entra primeiro o que ficou mais tempo
    sem sair: assim as duas rodadas de um nicho nao caem lado a lado no fim.
    """
    fila = []
    for nicho, peso in pesos.items():
        fila += [nicho] * int(peso)
    saida, anterior, ultimo = [], None, {}
    while fila:
        # mais pesado primeiro; no empate, quem saiu ha mais tempo
        fila.sort(key=lambda n: (-fila.count(n), ultimo.get(n, -1)))
        escolha = next((n for n in fila if n != anterior), fila[0])
        saida.append(escolha)
        fila.remove(escolha)
        anterior = escolha
        ultimo[escolha] = len(saida)
    return saida


def main():
    estado = ROOT / "data" / "last_keyword.txt"
    posicao = ROOT / "data" / "posicao_rodizio.txt"
    sequencia = _sequencia(_pesos())
    try:
        anterior = estado.read_text(encoding="utf-8").strip()
    except FileNotFoundError:
        anterior = ""
    try:
        pos = int(posicao.read_text(encoding="utf-8").strip())
    except (FileNotFoundError, ValueError):
        # primeira vez: continua de onde o rodizio antigo parou, se der
        pos = sequencia.index(anterior) if anterior in sequencia else -1

    pos = (pos + 1) % len(sequencia)
    proximo = sequencia[pos]

    cfg_path = ROOT / "settings.json"
    cfg = json.loads(cfg_path.read_text(encoding="utf-8-sig"))
    if cfg.get("modo") != "automatico":
        # desligado: nao avanca a fila nem gera commit de historico a cada 5 minutos
        print("modo teste: rodizio parado")
        return
    cfg["palavras_de_busca"] = NICHOS[proximo]
    cfg_path.write_text(json.dumps(cfg, ensure_ascii=False, indent=4), encoding="utf-8")

    estado.parent.mkdir(parents=True, exist_ok=True)
    estado.write_text(proximo, encoding="utf-8")
    posicao.write_text(str(pos), encoding="utf-8")
    print(f"nicho do ciclo: {proximo} ({pos + 1}/{len(sequencia)})")


if __name__ == "__main__":
    main()
