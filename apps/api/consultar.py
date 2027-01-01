"""Consulta a Shopee sem publicar nada.

  python consultar.py 58275766368                -> dados de um produto pelo ID do anuncio
  python consultar.py "mochila juvenil" "outra"  -> primeiros resultados de cada busca
  python consultar.py nicho:mochila_menina       -> o que seria aprovado nesta categoria
"""
import sys
from collections import Counter

from modules.config import load_env

load_env()
from modules.shopee.client import ShopeeClient, ShopeeError  # noqa: E402


def linha(p):
    return (f"R$ {p.get('price')} | com {float(p.get('commissionRate') or 0) * 100:.0f}% | nota {p.get('ratingStar')} | "
            f"{p.get('sales')} vendas | -{p.get('priceDiscountRate')}% | {p.get('shopName')} | {p.get('productName')}")


def nicho(c, nome):
    import json
    from datetime import datetime
    import rodizio
    from modules.pipeline.pipeline import (POR_COMISSAO, _filters, _mais_baratos_primeiro, _preferidos_primeiro,
                                           da_categoria, e_papelaria, itens_fixos)
    from modules.scoring.scorer import is_eligible, rank
    from modules.settings import load_settings
    regra = rodizio.REGRAS[nome]
    ritmo = json.loads((rodizio.ROOT / "data" / "ritmo.json").read_text(encoding="utf-8"))
    cfg = {**rodizio.completar(load_settings()), **ritmo, **(regra.get("ajustes") or {})}
    vistos, falhas = {str(p["itemId"]): p for p in itens_fixos(c, regra)}, 0
    for kw in rodizio.NICHOS[nome]:
        for ordem in (2, POR_COMISSAO):
            for pagina in (1,):
                try:
                    nos, mais = c.search_page(kw, page=pagina, limit=40, sort_type=ordem)
                except ShopeeError:
                    falhas += 1
                    break
                vistos.update({str(p["itemId"]): p for p in nos})
                if not mais:
                    break
    certos = [p for p in vistos.values() if e_papelaria(p["productName"], cfg, datetime.now())
              and da_categoria(p["productName"], regra)]
    bons = [p for p in rank(certos, _filters(cfg), cfg.get("pesos"), top=999)
            if float(p.get("priceDiscountRate") or 0) <= float(cfg.get("desconto_maximo", 60))
            or str(p.get("itemId")) in (regra.get("itens") or [])]
    motivos = Counter(is_eligible(p, _filters(cfg))[1] or "ok" for p in certos)
    if cfg.get("priorizar_menor_preco"):
        bons = _mais_baratos_primeiro(bons)
    bons = _preferidos_primeiro(bons, regra)
    print(f"{len(vistos)} achados, {len(certos)} da categoria, {len(bons)} aprovados, {falhas} buscas com erro")
    print("motivos:", ", ".join(f"{m} {n}" for m, n in motivos.most_common()))
    for p in bons[:12]:
        print(linha(p))


def main():
    c = ShopeeClient()
    for termo in [a.strip() for arg in sys.argv[1:] for a in arg.split(";") if a.strip()]:
        print(f"\n## {termo}")
        try:
            if termo.startswith("nicho:"):
                nicho(c, termo[6:])
            elif termo.isdigit():
                p = c.get_product(termo)
                print(linha(p) + f"\nfoto: {p.get('imageUrl')}" if p else "nao encontrado no programa de afiliados")
            else:
                for p in c.search_page(termo, limit=30)[0]:
                    print(linha(p))
        except ShopeeError as e:
            print("falhou:", e)


if __name__ == "__main__":
    main()
