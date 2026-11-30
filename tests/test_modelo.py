import httpx
import pytest

from agente import construir_grafo
from modelo import classificar


@pytest.mark.parametrize("partes", [[None], [{"text": "{"}], [{"text": "[]"}],
                                    [{"text": '{"rota":"alterar","topico":"minimo"}'}]])
def test_resposta_do_provedor_invalida(monkeypatch, partes):
    monkeypatch.setenv("ESTOQUE_LLM_CHAVE", "valor-de-teste")
    monkeypatch.setenv("ESTOQUE_LLM_MODELO", "modelo-de-teste")

    def responder(url, **kwargs):
        return httpx.Response(200, request=httpx.Request("POST", url), json={
            "candidates": [{"content": {"parts": partes}}]})

    monkeypatch.setattr(httpx, "post", responder)
    grafo = construir_grafo(classificar, lambda *a, **kw: pytest.fail("Consulta indevida"))
    r = grafo.invoke({"pergunta": "Consulte PRD-001"})
    assert r["erro"] == "modelo_indisponivel"
    assert r["consultas"] == 0
    assert r["caminho"] == ["interpretar", "responder"]
