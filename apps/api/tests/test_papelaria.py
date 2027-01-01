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


def test_filtros_altos():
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


def _rodizio():
    spec = importlib.util.spec_from_file_location("rodizio_cat", API / "rodizio.py")
    r = importlib.util.module_from_spec(spec); spec.loader.exec_module(r)
    return r


def test_rodadas_da_lista_de_material():
    r = _rodizio()
    assert set(r.REGRAS) == set(r.NICHOS) == set(r.ORDEM)
    seq = r._sequencia(r._pesos())
    assert all(seq.count(n) == r.RODADAS.get(n, 4) for n in r.PRIORIDADE)
    # "manerar nos cadernos": no maximo 1 em cada 8, e nunca dois seguidos
    caderno = ["caderno" in n for n in seq]
    assert 0 < sum(caderno) / len(seq) <= 0.125
    assert not any(a and b for a, b in zip(caderno, caderno[1:] + caderno[:1]))
    # lapis, borracha e regua saem mais que os cadernos
    assert all(seq.count(n) >= 3 for n in ("kit_lapis_cor", "kit_lapis", "lapis", "borracha", "regua"))
    assert sum(n in r.PRIORIDADE for n in seq) / len(seq) >= 0.55
    volta = seq + seq[:1]
    assert not any(a not in r.PRIORIDADE and b not in r.PRIORIDADE for a, b in zip(volta, volta[1:]))


@pytest.mark.parametrize("nicho,nome,passa", [
    ("cadernos", "Kit 5 Cadernos Escolares Brochura", True),
    ("cadernos", "Estojo Escolar Grande", False),
    ("cadernos", "Caderno Sketchbook para Desenho 21x14", False),
    ("caderno_materias", "Caderno 10 Matérias Jandaia Stella 160 Folhas Capa Dura Grande Feminino Estampas Sortidas", True),
    ("caderno_materias", "Caderno 20 Matérias Universitário Capa Dura Com Preto Rosa Escolar Credeal", True),
    ("caderno_materias", "Kit 2 Cadernos Universitários Capa Dura 1 Matéria Com 80 Folhas", False),
    ("caderno_1_feminino", "Kit 5 Cadernos Universitários 1 Matéria 80 Folhas Loop  Feminino Pauta", True),
    ("caderno_1_masculino", "Kit 5 Cadernos Universitários 1 Matéria 80 Folhas Loop  Feminino Pauta", False),
    ("caderno_1_masculino", "KIT 10 CADERNOS 1 Matéria Espiral Capa Dura 80 Folhas Masculino - Flow", True),
    ("caderno_1_feminino", "KIT 10 CADERNOS 1 Matéria Espiral Capa Dura 80 Folhas Masculino - Flow", False),
    ("caderno_1_masculino", "Kit Cadernos 1 Materia Capa Dura MASCULINO FEMININO", True),
    ("caderno_1_feminino", "Caderno 10 Matérias Feminino Capa Dura", False),
    ("caderno_1_feminino", "Caderno de Música 1 Matéria Feminino", False),
    ("caderno_materias", "Caderno Brochura 48 folhas Capa Dura Escolar Infantil", False),
    ("kit_canetas", "Kit 10 Canetas Gel Coloridas", True),
    ("kit_canetas", "Caneta Esferográfica Azul Caixa 50 Unidades", True),
    ("kit_canetas", "Caneta Gel Preta 0.5", False),
    ("kit_canetas", "Kit 4 Canetas Marcadoras Ponta Longa para Furos Profundos Construção", False),
    ("kit_lapis_cor", "Lápis de Cor 24 Cores Faber-Castell", True),
    ("kit_lapis_cor", "Kit 12 Lápis de Escrever Preto HB", False),
    ("kit_lapis", "Lápis de Cor 24 Cores", False),
    ("kit_lapis", "Kit 12 Lápis de Escrever Preto HB", True),
    ("kit_lapis", "Lápis Infinito Sem Tinta", False),
    ("kit_lapis", "Kit Estojo para Lápis", False),
    ("mochila_menino", "Marvel Kit Mochila de Rodinhas Infantil Homem-Aranha 3 Peças com Lancheira e Estojo Escolar Menino", True),
    ("mochila_menina", "Marvel Kit Mochila de Rodinhas Infantil Homem-Aranha 3 Peças com Lancheira e Estojo Escolar Menino", False),
    ("mochila_menina", "Kit Mochila Escolar Feminina com Rodinhas 3 Peças + Lancheira Térmica + Estojo Infantil", True),
    ("mochila_menino", "Kit Mochila Rodinhas Princesas Disney Lancheira Estojo", False),
    ("mochila_menina", "Kit Mochila Rodinhas Princesas Disney Lancheira Estojo", True),
    ("mochila_menino", "Kit Mochila Escolar Rodinhas Lancheira Estojo Menino e Menina", True),
    ("mochila_menino", "Mochila Infantil Dinossauro Rodinhas", False),
    ("mochila_menino", "Estojo Escolar Infantil Menino", False),
    ("mochila_menina", "Mochila Escolar Feminina Universitária", False),
])
def test_produto_e_da_categoria_da_vez(nicho, nome, passa):
    from modules.pipeline.pipeline import da_categoria
    assert da_categoria(nome, _rodizio().REGRAS[nicho]) is passa


def test_sete_por_hora_com_uns_oito_minutos():
    from datetime import timedelta
    from modules.scheduler.schedule import next_due_slot
    ritmo = json.loads((API.parents[1] / "data" / "ritmo.json").read_text(encoding="utf-8"))
    cfg = {**CFG, **ritmo}
    t, feitos, envios = datetime(2026, 12, 31, 8, 0), set(), []
    while t < datetime(2026, 12, 31, 23, 59):
        s = next_due_slot(t, cfg, feitos, len(feitos), envios[-1] if envios else None)
        if s:
            feitos.add(s); envios.append(t)
        t += timedelta(minutes=1, seconds=10)
    vaos = [b - a for a, b in zip(envios, envios[1:])]
    assert min(vaos) >= timedelta(minutes=8) and max(vaos) <= timedelta(minutes=11)
    assert 88 <= len(envios) <= 91
    print(len(envios), min(vaos), max(vaos))


def test_fila_so_anda_depois_de_publicar(tmp_path, monkeypatch):
    from modules.db.store import Store
    r = _rodizio()
    monkeypatch.setattr(r, "ROOT", tmp_path)
    (tmp_path / "data").mkdir()
    (tmp_path / "settings.json").write_text(json.dumps({**CFG, "modo": "automatico"}), encoding="utf-8")
    db = Store(tmp_path / "data" / "papelaria.db")
    ler = lambda: (tmp_path / "data" / "last_keyword.txt").read_text(encoding="utf-8")
    seq, saiu = r._sequencia(r._pesos()), []
    for ciclo in range(len(seq) * 2):
        r.main()
        if ciclo % 2 == 0:  # um ciclo publica, o seguinte so espera
            saiu.append(ler())
            db.add(HOJE, "enviado", str(ciclo), {"itemId": str(ciclo), "productName": f"P {ciclo}"})
    assert saiu == seq


def test_mochila_ate_500_sem_menor_preco():
    from modules.db.store import Store
    from modules.pipeline.pipeline import run_cycle
    regra = _rodizio().REGRAS["mochila_menino"]
    itens = [dict(itemId=str(i), productName=f"Kit Mochila Rodinhas Menino Lancheira Estojo M{i}", imageUrl="http://i/x.jpg",
                  price=str(preco), offerLink=f"https://s.shopee.com.br/{i}", ratingStar="4.9", commissionRate="0.13",
                  commission=str(preco * 0.13), sales=40, priceDiscountRate=10)
             for i, preco in enumerate([69, 180, 499, 749], start=1)]

    class Shopee:
        def search_page(self, kw, page=1, limit=50, sort_type=2): return itens, False
        def get_product(self, iid): return next(p for p in itens if p["itemId"] == str(iid))

    class WA:
        def send_image(self, *a): pass

    def ia(system, user): return "Kit completo pra escola!"

    cfg = {**CFG, "usar_link_curto": False, "cache_busca_minutos": 0, "regra_da_categoria": regra}
    db = Store(":memory:")
    r = [run_cycle(cfg, Shopee(), ia, WA(), db, HOJE, True, "g") for _ in range(3)]
    assert {x["product"]["price"] for x in r[:2]} == {"180", "499"}
    assert r[2]["status"] == "sem_produto"


def test_caderno_com_genero_passa_na_frente_do_neutro():
    from modules.pipeline.pipeline import _preferidos_primeiro
    regra = _rodizio().REGRAS["caderno_1_masculino"]
    nomes = ["Caderno 1 Matéria Preto", "Caderno 1 Matéria Masculino", "Caderno 1 Matéria Flow"]
    ordem = [p["productName"] for p in _preferidos_primeiro([{"productName": n} for n in nomes], regra)]
    assert ordem == [nomes[1], nomes[2], nomes[0]]


def test_envio_incerto_tambem_conta_no_intervalo():
    from modules.db.store import Store
    db = Store(":memory:")
    db.add(HOJE, "incerto", "09:00", {"itemId": "1", "productName": "Caderno"})
    assert db.last_sent_at() == HOJE


def test_so_sai_com_comissao_de_dez_por_cento_ou_mais(tmp_path, monkeypatch):
    from modules.db.store import Store
    from modules.pipeline.pipeline import run_cycle
    ritmo = json.loads((API.parents[1] / "data" / "ritmo.json").read_text(encoding="utf-8"))
    r = _rodizio()
    monkeypatch.setattr(r, "ROOT", tmp_path)
    (tmp_path / "data").mkdir()
    (tmp_path / "data" / "ritmo.json").write_text(json.dumps(ritmo), encoding="utf-8")
    (tmp_path / "settings.json").write_text(json.dumps({**CFG, "modo": "automatico"}), encoding="utf-8")
    r.main()
    cfg = json.loads((tmp_path / "settings.json").read_text(encoding="utf-8"))
    cfg.update({"usar_link_curto": False, "cache_busca_minutos": 0, "regra_da_categoria": None})

    def ciclo(itens, agora=None):
        class Shopee:
            def search_page(self, kw, page=1, limit=50, sort_type=2): return itens, False
            def get_product(self, iid): return next(p for p in (agora or itens) if p["itemId"] == str(iid))
        return run_cycle(cfg, Shopee(), lambda s, u: "Olha esse caderno!", None, Store(":memory:"), HOJE, False)

    def prod(i, taxa, preco):
        return dict(itemId=i, productName=f"Caderno Escolar {i}", imageUrl="http://i/x.jpg", price=preco,
                    offerLink=f"https://s.shopee.com.br/{i}", ratingStar="4.9", commissionRate=taxa,
                    commission=str(float(preco) * float(taxa)), sales=900, priceDiscountRate=10)

    # 15% de R$ 12 rende R$ 1,80: fica de fora mesmo com a porcentagem alta
    assert ciclo([prod("1", "0.15", "12"), prod("2", "0.15", "20")])["product"]["itemId"] == "2"
    assert ciclo([prod("1", "0.08", "10"), prod("2", "0.10", "12"), prod("3", "0.11", "30")])["product"]["itemId"] == "3"
    assert ciclo([prod("1", "0.08", "10"), prod("2", "0.10", "12")])["status"] == "sem_produto"
    assert ciclo([prod("1", "0.09", "90"), prod("2", "0.1", "30")])["product"]["itemId"] == "2"
    # a comissao caiu entre a busca e o envio
    assert ciclo([prod("3", "0.11", "30")], [prod("3", "0.05", "30")])["status"] == "sem_produto"
    assert all("comissao_minima" not in (x.get("ajustes") or {}) for x in r.REGRAS.values())


def test_categoria_sem_produto_nao_gasta_o_horario():
    from modules.db.store import Store
    db = Store(":memory:")
    db.add(HOJE, "sem_produto", "09:00", error="nenhum produto")
    db.add(HOJE, "erro", "09:08", error="busca falhou")
    assert db.slots_done_today(HOJE) == set()
    db.add(HOJE, "erro", "09:17", {"itemId": "1", "productName": "Caderno"}, error="envio falhou")
    db.add(HOJE, "incerto", "09:25", {"itemId": "2", "productName": "Caderno 2"})
    db.add(HOJE, "enviado", "09:34", {"itemId": "3", "productName": "Caderno 3"})
    assert db.slots_done_today(HOJE) == {"09:17", "09:25", "09:34"}


def test_estojo_e_etiqueta_nao_saem_como_lapis_ou_caderno():
    from modules.pipeline.pipeline import da_categoria
    from rodizio import REGRAS
    for nicho, nome in [
        ("kit_lapis", "KIT 10/20/30 Estojo Multiuso Bolsinha Nylon Papelaria Colorido Porta Lápis"),
        ("lapiseira", "Estojo Escolar Lamimi Rosa com 3 Bolsos Porta Lápis Lapiseiras Menina"),
        ("cadernos", "Kit 150 Etiquetas Personalizadas para Lápis Escolar e Cadernos"),
        ("lapis", "Giz De Cera Plástico Triangular Lápis 6/12/24/36 Cores"),
    ]:
        assert not da_categoria(nome, REGRAS[nicho]), nome
    assert da_categoria("Kit 5 Lápis Grafite Faber-Castell Grip", REGRAS["kit_lapis"])
    assert da_categoria("Kit Lapiseira 0.7 com Grafite", REGRAS["lapiseira"])


@pytest.mark.parametrize("nicho,nome", [
    ("borracha", "Borracha Branca Escolar Mercur Caixa 40 Unidades"), ("apontador", "Apontador com Depósito Faber Castell Kit 12"),
    ("giz_cera", "Giz de Cera 24 Cores Acrilex"), ("canetinhas", "Canetinha Hidrográfica 24 Cores"),
    ("cola", "Cola Bastão 40g Escolar Caixa 12"), ("tesoura", "Kit 10 Tesoura Escolar Sem Ponta"),
    ("regua", "Kit 25 Régua 30cm Acrílica Transparente"), ("geometria", "Kit Esquadro Transferidor e Compasso Escolar"),
    ("papel", "Papel Sulfite A4 500 Folhas Chamex"), ("papel", "Papel Color Set A4 Colorido 50 folhas"),
    ("tinta_pincel", "Tinta Guache 12 Cores Acrilex"), ("tinta_pincel", "Kit 12 Pincéis para Pintura Escolar"),
    ("massa_modelar", "Massa de Modelar 12 Cores Acrilex"), ("pasta", "Kit 10 Pasta Aba Elástico A4"),
    ("marca_texto", "Kit Marca-Texto Pastel 6 Cores"), ("calculadora", "Calculadora de Mesa 12 Dígitos Escolar"),
    ("post_it", "Kit Post-it Notas Adesivas Coloridas"), ("fichario", "Fichário Escolar Universitário 4 Argolas"),
])
def test_itens_da_lista_passam(nicho, nome):
    from modules.pipeline.pipeline import da_categoria
    r = _rodizio()
    cfg = r.completar(json.loads(json.dumps(CFG)))
    assert e_papelaria(nome, cfg, HOJE) and da_categoria(nome, r.REGRAS[nicho])


@pytest.mark.parametrize("nome", [
    "Kit Etiqueta Dupla Autoclave Rdc1002 + Caneta Esterilização", "Mini Agenda para Controle de Vendas - Caderno",
    "Pincel de Maquiagem Kit 12", "Pasta Térmica para Processador", "Pasta de Dente Infantil",
    "Pincel de Silicone Culinário",
])
def test_nao_escolar_continua_de_fora(nome):
    assert not e_papelaria(nome, _rodizio().completar(json.loads(json.dumps(CFG))), HOJE)


def test_categoria_vazia_e_pulada_por_duas_horas(tmp_path, monkeypatch):
    from modules.db.store import Store
    r = _rodizio()
    (tmp_path / "data").mkdir()
    (tmp_path / "settings.json").write_text(json.dumps({**CFG, "modo": "automatico"}), encoding="utf-8")
    monkeypatch.setattr(r, "ROOT", tmp_path)
    estado = tmp_path / "data" / "last_keyword.txt"
    db = Store(str(tmp_path / "data" / "papelaria.db"))
    r.main()
    primeiro = estado.read_text()
    db.add(HOJE, "sem_produto", "09:00", error="nenhum")
    saiu = []
    for i in range(len(r._sequencia(r._pesos()))):
        r.main()
        saiu.append(estado.read_text())
        db.add(HOJE, "enviado", None, {"itemId": str(i), "productName": "x"})
    assert primeiro not in saiu and len(set(saiu)) == len(r.ORDEM) - 1
    velho = {primeiro: 0}
    (tmp_path / "data" / "vazios.json").write_text(json.dumps(velho))
    assert r._vazios(tmp_path / "data" / "vazios.json") == set()


def test_busca_tambem_por_maior_comissao():
    from modules.pipeline.pipeline import collect_candidates
    pedidos = []

    class Shopee:
        def search_page(self, kw, page=1, limit=50, sort_type=2):
            pedidos.append((sort_type, page))
            return [{"itemId": f"{sort_type}-{page}"}], True

    cfg = {**CFG, "palavras_de_busca": ["régua"], "cache_busca_minutos": 0}
    achados, _ = collect_candidates({**cfg, "buscar_por_comissao": True}, Shopee())
    assert {o for o, _ in pedidos} == {2, 5} and len(pedidos) <= 4
    assert len(achados) == len(set(pedidos))


@pytest.mark.parametrize("status,esperado,envios", [
    (["Failed"], "base64", 2), (["Delivered"], "url", 1), (["Failed", "Sent"], "url", 1), ([], "base64", 2),
    (["Pending"], "incerto", 1),
])
def test_envio_sem_resposta_e_conferido_no_grupo(monkeypatch, status, esperado, envios):
    import time
    from modules.pipeline import pipeline as p
    from modules.whatsapp.uazapi import UazapiSemResposta
    monkeypatch.setattr(p, "ESPERA_CONFERIR", 0)
    monkeypatch.setattr(p, "baixar", lambda url: ("eA==", "image/jpeg"))
    feitos = []

    class WA:
        def send_image(self, *a):
            feitos.append("url")
            raise UazapiSemResposta("ReadTimeout")
        def send_image_bytes(self, *a): feitos.append("base64")
        def messages(self, gid, limit):
            velha = {"ts": time.time() - 9000, "minha": True, "status": "Delivered", "texto": "*Régua* oferta"}
            return [{"ts": time.time(), "minha": True, "status": s, "texto": "*Régua* oferta"} for s in status] + [velha]

    assert p._enviar_com_foto(WA(), "g", {"imageUrl": "http://i/x.jpg"}, "*Régua*\noferta") == esperado
    assert len(feitos) == envios


MODELOS = [  # os tres links que o dono mandou em 01/01/2027
    ("papelaria_fofa", "58051734934", "29.9", "0.15", 110, "Kit Papelaria Kawaii Surpresa 12 ou 15 Itens Fofos Escolar Presente Criativo"),
    ("estojo_box", "18099270195", "16.99", "0.11", 57, "Estojo De Lápis De Grande Capacidade Com Zíper/Estojo Box/Estojo Escolar/Papelaria"),
    ("canetas_dupla", "58206255931", "19.99", "0.13", 787, "Conjunto de artigos de papelaria exclusivo: Canetas de ponta dupla, 36/48/60/72 cores, Marcador profissional"),
]


@pytest.mark.parametrize("nicho,iid,preco,taxa,vendas,nome", MODELOS)
def test_modelos_do_dono_saem_mesmo_sem_aparecer_na_busca(nicho, iid, preco, taxa, vendas, nome):
    from modules.db.store import Store
    from modules.pipeline.pipeline import run_cycle
    r = _rodizio()
    def prod(i, n, p):
        return dict(itemId=i, productName=n, imageUrl="http://i/x.jpg", price=p, offerLink=f"https://s.shopee.com.br/{i}",
                    ratingStar="4.9", commissionRate=taxa, commission=str(float(p) * float(taxa)), sales=vendas,
                    priceDiscountRate=10)
    nota = "4.6" if nicho == "papelaria_fofa" else "4.7"
    todos = {iid: {**prod(iid, nome, preco), "priceDiscountRate": 75, "ratingStar": nota}, "9": prod("9", nome + " Outro Modelo", "14.5")}

    class Shopee:
        def search_page(self, kw, page=1, limit=50, sort_type=2): return [todos["9"]], False
        def get_product(self, i): return todos[str(i)]
    cfg = {**r.completar(json.loads(json.dumps(CFG))), "comissao_minima": 0.1, "comissao_minima_reais": 3, "nota_minima": 4.7,
           "regra_da_categoria": r.REGRAS[nicho], "usar_link_curto": False, "cache_busca_minutos": 0}
    saiu = run_cycle(cfg, Shopee(), lambda s, u: "Olha que fofura!", None, Store(":memory:"), HOJE, False)
    assert saiu["product"]["itemId"] == iid


def test_diferentes_saem_mais_que_qualquer_outra():
    r = _rodizio()
    seq = r._sequencia(r._pesos())
    novas = {m[0] for m in MODELOS}
    assert min(seq.count(n) for n in novas) > max(seq.count(n) for n in r.ORDEM if n not in novas)
    assert sum(n in novas for n in seq) / len(seq) >= 0.2


def test_preparacao_descobre_categoria_vazia_sem_publicar(tmp_path, monkeypatch):
    monkeypatch.setenv("UAZAPI_INSTANCE_TOKEN", "x")
    import papelaria as app
    import rodizio as r
    from modules.db.store import Store
    monkeypatch.setattr(app, "ROOT", tmp_path)
    monkeypatch.setattr(r, "ROOT", tmp_path)
    dados = tmp_path / "data"
    dados.mkdir()
    (tmp_path / "settings.json").write_text(json.dumps({**CFG, "modo": "automatico"}), encoding="utf-8")
    db, chamadas = Store(str(dados / "papelaria.db")), []
    status = ["sem_produto"]
    def ciclo(cfg, shopee, llm, wa, banco, now, send):
        assert wa is None and send is False
        chamadas.append(1)
        return {"status": status[0]}
    monkeypatch.setattr(app, "run_cycle", ciclo)
    cfg, agora = {**CFG}, HOJE.replace(hour=15)
    r.main()
    primeiro = (dados / "last_keyword.txt").read_text()
    assert app.preparar(cfg, None, db, agora) == "sem_produto"
    r.main()  # sem nenhum registro novo, ja troca de categoria
    segundo = (dados / "last_keyword.txt").read_text()
    assert segundo != primeiro
    status[0] = "simulado"
    assert app.preparar(cfg, None, db, agora) == "simulado"
    r.main()
    assert (dados / "last_keyword.txt").read_text() == segundo
    assert app.preparar(cfg, None, db, agora) is None and len(chamadas) == 2  # nao repete a busca
    assert app.preparar(cfg, None, db, HOJE.replace(hour=23)) is None
    assert db.history() == []
