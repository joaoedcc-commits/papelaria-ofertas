import pytest

from modules.shopee import client


class Resp:
    status_code = 200
    def __init__(self, d): self.d = d
    def json(self): return self.d


ERRO = {"errors": [{"message": "error [10000]: System Error", "extensions": {"code": 10000}}]}


def _cliente(monkeypatch, respostas):
    fila = iter(respostas)
    monkeypatch.setattr(client.httpx, "post", lambda *a, **k: Resp(next(fila)))
    monkeypatch.setattr(client.time, "sleep", lambda s: None)
    return client.ShopeeClient("id", "segredo")


def test_erro_passageiro_tenta_de_novo(monkeypatch):
    assert _cliente(monkeypatch, [ERRO, ERRO, {"data": {"ok": 1}}]).query("q") == {"ok": 1}


def test_erro_que_persiste_vira_falha(monkeypatch):
    with pytest.raises(client.ShopeeError):
        _cliente(monkeypatch, [ERRO] * 3).query("q")


def test_outro_erro_nao_repete(monkeypatch):
    outro = {"errors": [{"message": "invalid sub id", "extensions": {"code": 11001}}]}
    with pytest.raises(client.ShopeeError):
        _cliente(monkeypatch, [outro]).query("q")
