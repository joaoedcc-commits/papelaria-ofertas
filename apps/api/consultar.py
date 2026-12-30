"""Consulta a Shopee sem publicar nada.

  python consultar.py 58275766368                -> dados de um produto pelo ID do anuncio
  python consultar.py "mochila juvenil" "outra"  -> primeiros resultados de cada busca
"""
import sys

from modules.config import load_env

load_env()
from modules.shopee.client import ShopeeClient, ShopeeError  # noqa: E402


def linha(p):
    return (f"R$ {p.get('price')} | com {float(p.get('commissionRate') or 0) * 100:.0f}% | nota {p.get('ratingStar')} | "
            f"{p.get('sales')} vendas | {p.get('shopName')} | {p.get('productName')}")


def main():
    c = ShopeeClient()
    for termo in [a.strip() for arg in sys.argv[1:] for a in arg.split(";") if a.strip()]:
        print(f"\n## {termo}")
        try:
            if termo.isdigit():
                p = c.get_product(termo)
                print(linha(p) + f"\nfoto: {p.get('imageUrl')}" if p else "nao encontrado no programa de afiliados")
            else:
                for p in c.search_page(termo, limit=30)[0]:
                    print(linha(p))
        except ShopeeError as e:
            print("falhou:", e)


if __name__ == "__main__":
    main()
