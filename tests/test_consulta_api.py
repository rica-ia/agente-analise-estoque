"""Verifica o contrato de consulta HTTP, sem depender de um servidor ativo."""

import httpx
import pytest

from consulta_api import ErroConsulta, consultar_api

PRODUTO = {
    "codigo": "PRD-001", "nome": "Mouse sem fio", "categoria": "Periféricos",
    "quantidade_atual": 5, "estoque_minimo": 10, "unidade": "un",
}


def consultar_resposta(status=200, dados=None, **parametros):
    def responder(request):
        assert request.method == "GET"
        return httpx.Response(status, json=PRODUTO if dados is None else dados)

    with httpx.Client(transport=httpx.MockTransport(responder)) as cliente:
        return consultar_api("PRD-001", cliente=cliente, **parametros)


def test_consulta_preserva_dados_sem_classificar_estoque():
    assert consultar_resposta() == PRODUTO


@pytest.mark.parametrize("status,codigo", [
    (404, "produto_nao_encontrado"), (422, "parametro_invalido"),
    (503, "servico_indisponivel"), (500, "erro_http"), (302, "erro_http"),
])
def test_erros_http_nao_sao_confundidos_com_produto(status, codigo):
    with pytest.raises(ErroConsulta) as erro:
        consultar_resposta(status, {"erro": "falha"})
    assert erro.value.codigo == codigo
    assert erro.value.status_http == status


@pytest.mark.parametrize("codigo", ["ABC-1", "PRD-1", "PRD-001/../002", "", "prd-001"])
def test_codigo_invalido_nao_produz_requisicao(codigo):
    def nao_deve_chamar(request):
        pytest.fail("Uma entrada inválida chegou à rede.")

    with httpx.Client(transport=httpx.MockTransport(nao_deve_chamar)) as cliente:
        with pytest.raises(ErroConsulta, match="formato PRD"):
            consultar_api(codigo, cliente=cliente)


@pytest.mark.parametrize("alteracao", [
    {"quantidade_atual": -1}, {"quantidade_atual": True}, {"estoque_minimo": "10"},
    {"codigo": "PRD-002"}, {"nome": ""}, {"unidade": None},
])
def test_rejeita_dados_incompativeis_com_o_contrato(alteracao):
    with pytest.raises(ErroConsulta) as erro:
        consultar_resposta(dados={**PRODUTO, **alteracao})
    assert erro.value.codigo == "resposta_invalida"


@pytest.mark.parametrize("excecao,codigo", [
    (httpx.ReadTimeout, "timeout"), (httpx.ConnectError, "falha_conexao"),
])
def test_falhas_de_rede_sao_controladas(excecao, codigo):
    def responder(request):
        raise excecao("falha de teste", request=request)

    with httpx.Client(transport=httpx.MockTransport(responder)) as cliente:
        with pytest.raises(ErroConsulta) as erro:
            consultar_api("PRD-001", cliente=cliente)
    assert erro.value.codigo == codigo


def test_categoria_e_codificada_na_url():
    def responder(request):
        assert request.url.params["categoria"] == "Cabos e Adaptadores"
        assert request.url.path == "/produtos"
        return httpx.Response(200, json={"total": 0, "produtos": []})

    with httpx.Client(transport=httpx.MockTransport(responder)) as cliente:
        assert consultar_api(recurso="produtos", categoria="Cabos e Adaptadores", cliente=cliente) == {
            "total": 0, "produtos": [],
        }


def test_total_inconsistente_e_rejeitado():
    with pytest.raises(ErroConsulta):
        consultar_resposta(dados={"total": 2, "produtos": [PRODUTO]}, recurso="produtos")


def test_json_invalido_e_rejeitado():
    with httpx.Client(transport=httpx.MockTransport(lambda request: httpx.Response(200, text="indisponível"))) as cliente:
        with pytest.raises(ErroConsulta) as erro:
            consultar_api("PRD-001", cliente=cliente)
    assert erro.value.codigo == "resposta_invalida"


@pytest.mark.parametrize("timeout", [0, -1, 61, float("nan"), float("inf")])
def test_prazo_de_consulta_e_limitado(timeout):
    with pytest.raises(ErroConsulta):
        consultar_api("PRD-001", timeout=timeout)


@pytest.mark.parametrize("url", ["file:///dados", "http://usuario:senha@localhost", "http://localhost?chave=valor"])
def test_endereco_recusa_credenciais_e_protocolos_invalidos(url):
    with pytest.raises(ErroConsulta):
        consultar_api("PRD-001", base_url=url)
