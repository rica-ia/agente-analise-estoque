import pytest
from fastapi.testclient import TestClient

from agente import analisar_saldo, construir_grafo
from consulta_api import ErroConsulta
from modelo import ModeloIndisponivel
from servico import app


@pytest.mark.parametrize("atual,minimo,situacao,faltam", [
    (0, 0, "esgotado", 0), (0, 20, "esgotado", 20), (5, 10, "baixo", 5),
    (10, 10, "no limite mínimo", 0), (15, 10, "acima do mínimo", 0),
])
def test_fronteiras(atual, minimo, situacao, faltam):
    assert analisar_saldo({"quantidade_atual": atual, "estoque_minimo": minimo}) == {
        "situacao": situacao, "faltam": faltam}


@pytest.mark.parametrize("rota,pergunta,esperada", [
    ("conceito", "O que é estoque mínimo?", "conceito"),
    ("consultar", "E o mouse?", "identificar"),
    ("consultar", "Compare PRD-001 e PRD-002", "identificar"),
    ("fora_escopo", "Compare PRD-001 e PRD-002", "identificar"),
    ("consultar", "Consulte PRD-001 ou PRD-0020", "identificar"),
    ("consultar", "Consulte PRD-0010", "identificar"),
    ("fora_escopo", "Compre PRD-001", "fora_escopo"),
])
def test_caminho_sem_ferramenta(rota, pergunta, esperada):
    def proibida(*args, **kwargs):
        pytest.fail("A ferramenta foi chamada.")
    grafo = construir_grafo(lambda _: {"rota": rota, "topico": "minimo"}, proibida)
    r = grafo.invoke({"pergunta": pergunta})
    assert (r["rota"], r["consultas"], r["caminho"]) == (esperada, 0, ["interpretar", "responder"])
    assert "produto" not in r


def test_falha_na_consulta():
    chamadas = []
    def consulta(codigo, **kwargs):
        chamadas.append(codigo)
        raise ErroConsulta("servico_indisponivel", "Indisponível.", 503)
    r = construir_grafo(lambda _: {"rota":"consultar","topico":"minimo"}, consulta).invoke(
        {"pergunta":"Consulte prd-503"})
    assert chamadas == ["PRD-503"]
    assert r["consultas"] == 1 and r["status_http"] == 503
    assert "analise" not in r and "produto" not in r


def test_modelo_indisponivel():
    def falhar(_):
        raise ModeloIndisponivel
    r = construir_grafo(falhar).invoke({"pergunta":"Consulte PRD-001"})
    assert r["erro"] == "modelo_indisponivel" and r["consultas"] == 0


@pytest.mark.parametrize("pergunta", ["", " " * 5, "x" * 501])
def test_entrada(pergunta):
    r = construir_grafo(lambda _: pytest.fail("Modelo acionado")).invoke({"pergunta":pergunta})
    assert r["erro"] == "entrada_invalida"


def test_validacao_http():
    with TestClient(app) as client:
        for body in ({}, {"pergunta": ""}, {"pergunta": "x" * 501}):
            assert client.post("/analisar", json=body).status_code == 422
