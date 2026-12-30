import importlib.util
import json
from datetime import datetime
from pathlib import Path

import pytest

from modules.pipeline.pipeline import e_papelaria

API = Path(__file__).resolve().parents[1]
CFG = json.loads((API.parents[1] / "settings.json").read_text(encoding="utf-8"))
HOJE = datetime(2026, 12, 30)


@pytest.mark.parametrize("nome", [
    "Kit 10 Canetas Esferográficas Bic Cristal", "Caneta Gel Apagável Fofa Kawaii Stitch",
    "Caderno Universitário 10 Matérias Capa Dura 160 Folhas", "Kit 5 Cadernos Escolares Brochura 96 Folhas",
    "Agenda Escolar 2027 Infantil Menina", "Agenda Permanente Espiral", "Planner Estudante 2027",
    "Lápis de Cor Faber-Castell 24 Cores", "Kit 12 Lápis de Escrever Preto HB com Borracha",
    "Lapiseira Pentel 0.7mm Técnica", "Kit 6 Borrachas Brancas Mercur Escolar",
    "Estojo Escolar Porta Lápis Grande Capacidade", "Estojo 100 Pens Box Infantil",
    "Régua 30cm Acrílica Transparente", "Kit Régua Geométrica Esquadro Transferidor",
    "Mochila Infantil Escolar Rodinhas Dinossauro", "Kit Mochila Escolar Lancheira e Estojo Princesa",
    "Apontador para Lápis com Depósito", "Canetinha Hidrográfica 24 Cores", "Kit Marca-Texto Pastel 6 Cores",
    "Tesoura Escolar Sem Ponta", "Cola Bastão 40g Escolar", "Giz de Cera 12 Cores", "Kit Material Escolar Completo",
    "Grafite 0.7 HB 12 minas",
    # nao barrar por engano: estampa, material ou item do kit
    "Mochila Infantil 3D Carros Menino", "Mochila Escolar Gato com Chaveiro", "Estojo Escolar de Tecido Grande",
    "Kit Mochila Infantil com Lancheira Térmica", "Apontador Elétrico USB Escolar", "Caderno Capa de Couro Pautado",
])
def test_aceita_material_escolar(nome):
    assert e_papelaria(nome, CFG, HOJE)


@pytest.mark.parametrize("nome", [
    "Lápis de Olho Preto à Prova D'água", "Lápis Para Sobrancelha", "Caneta Delineadora Preta",
    "Caneta Touch para Tablet e Celular", "Caneta Espiã com Câmera", "Caneta Emagrecedora",
    "Caneta Tira Manchas de Roupa", "Caneta Laser Verde", "Caneta 3D Infantil",
    "Régua de Energia 6 Tomadas", "Régua de LED 50cm", "Borracha de Vedação Panela de Pressão",
    "Borracha Porta Geladeira", "Mochila Notebook Executiva Masculina", "Mochila Feminina Casual",
    "Mochila Tática Militar 40L", "Mochila Maternidade Bebê", "Estojo de Maquiagem Profissional",
    "Estojo para Óculos", "Tesoura de Cozinha Inox", "Tesoura de Poda", "Cola Quente Bastão 1kg",
    "Super Cola Instantânea", "Adesivo para Caderno", "Porta Canetas de Mesa Giratório", "Capa para Caderno", "Capa de Caderno Plástica", "Organizador de Lápis Acrílico",
    "Caderneta de Vacinação", "Agenda 2026 Diária", "Planner 2025", "Caderno Digital PDF",
    # titulos reais que o Bolso Feliz ja publicou e nao sao material escolar
    "Mochila 2026 Bolsa Feminina GRANDE Escolar Trabalho Viagem Couro Sintéticos",
    "Kit 5 Organizadores Lápis 3D Lúdico Coloridos Formatura Plasútil",
    "Kit Executivo Caderno Permanente Personalizada + Caneta Metal com Nome Presente Corporativo Brinde",
    "Kit Completo Capa Giratória + Película + Caneta Para Xiaomi Redmi Pad 2 11 Polegadas",
    "Panela Antiaderente", "Air Fryer 4L", "Vestido Feminino Midi",
])
def test_recusa_o_que_nao_e(nome):
    assert not e_papelaria(nome, CFG, HOJE)


def test_ano_da_agenda_acompanha_o_calendario():
    assert e_papelaria("Agenda 2027 Diária", CFG, datetime(2027, 3, 1))
    assert not e_papelaria("Agenda 2027 Diária", CFG, datetime(2027, 11, 5))
    assert e_papelaria("Agenda 2026/2027 Escolar", CFG, HOJE)


def test_comeca_desligado_e_com_filtros_altos():
    assert CFG["modo"] == "teste"
    assert CFG["nota_minima"] >= 4.7 and CFG["vendas_minimas"] >= 100


def test_rodizio_passa_por_todas_sem_repetir_seguida():
    spec = importlib.util.spec_from_file_location("rodizio_pap", API / "rodizio.py")
    r = importlib.util.module_from_spec(spec); spec.loader.exec_module(r)
    assert set(r.ORDEM) == set(r.NICHOS)
    seq = r._sequencia(r._pesos())
    assert set(seq) == set(r.NICHOS)
    assert all(a != b for a, b in zip(seq, seq[1:]))
    assert seq[0] != seq[-1]


def test_ciclo_completo_so_monta_papelaria():
    """Ciclo inteiro com o settings.json real, sem rede e sem enviar nada."""
    from modules.copywriter.writer import BRAND
    from modules.db.store import Store
    from modules.pipeline.pipeline import run_cycle

    def prod(i, nome, preco="29.90"):
        return dict(itemId=i, productName=nome, imageUrl="http://i/x.jpg", price=preco,
                    offerLink=f"https://s.shopee.com.br/{i}", commissionRate="0.10", commission="2.9",
                    sales=2000, ratingStar="4.9", priceDiscountRate=30)

    itens = [prod("1", "Lápis de Olho Preto"), prod("2", "Régua de Energia 6 Tomadas"),
             prod("3", "Kit 5 Cadernos Escolares Brochura"), prod("4", "Mochila Notebook Executiva")]

    class Shopee:
        def search_page(self, kw, page=1, limit=50, sort_type=2): return itens, False
        def get_product(self, iid): return next(p for p in itens if p["itemId"] == str(iid))

    def ia(system, user): return "Material novo pra volta às aulas! ✏️"

    cfg = {**CFG, "usar_link_curto": False, "cache_busca_minutos": 0}
    r = run_cycle(cfg, Shopee(), ia, None, Store(":memory:"), HOJE, send=False)
    assert r["status"] == "simulado" and r["product"]["itemId"] == "3"
    assert BRAND in r["msg"]["text"]
    print(r["msg"]["text"])


def test_mochila_ate_500_reais():
    from modules.pipeline.pipeline import _filters
    from modules.scoring.scorer import is_eligible
    def ok(preco):
        return is_eligible(dict(productName="Mochila Escolar", imageUrl="x", offerLink="x", price=preco,
                                commissionRate="0.10", sales=500, ratingStar="4.9"), _filters(CFG))[0]
    assert ok("349.90") and ok("500") and not ok("500.01")


def test_prioriza_os_menores_precos():
    from modules.db.store import Store
    from modules.pipeline.pipeline import run_cycle
    # os caros tem mais comissao, desconto e vendas: sem a regra, ganhariam
    itens = [dict(itemId=str(i), productName=f"Mochila Escolar Infantil Modelo {i}", imageUrl="http://i/x.jpg",
                  price=str(preco), offerLink=f"https://s.shopee.com.br/{i}", ratingStar="4.9",
                  commissionRate="0.20" if preco > 100 else "0.08", commission=str(preco * 0.1),
                  sales=9000 if preco > 100 else 300, priceDiscountRate=50 if preco > 100 else 10)
             for i, preco in enumerate([349, 45, 280, 52, 199, 60, 150, 90, 120], start=1)]

    class Shopee:
        def search_page(self, kw, page=1, limit=50, sort_type=2): return itens, False
        def get_product(self, iid): return next(p for p in itens if p["itemId"] == str(iid))

    def ia(system, user): return "Achadinho pra escola!"

    db, saiu = Store(":memory:"), []
    base = {**CFG, "usar_link_curto": False, "cache_busca_minutos": 0}

    class WA:
        def send_image(self, *a): pass

    for _ in itens:
        r = run_cycle(base, Shopee(), ia, WA(), db, HOJE, True, "g", None)
        saiu.append(float(r["product"]["price"]))
    assert saiu == sorted(saiu) and len(set(saiu)) == len(itens)
    print(saiu)
    r = run_cycle({**base, "priorizar_menor_preco": False}, Shopee(), ia, None, Store(":memory:"), HOJE, False)
    assert float(r["product"]["price"]) > 100
