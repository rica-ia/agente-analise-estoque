"""Consulta HTTP de leitura à API de estoque do projeto."""

import argparse
import json
import math
import os
import re
from urllib.parse import urlsplit

import httpx

URL_PADRAO = "http://127.0.0.1:8000"
PADRAO_CODIGO = re.compile(r"PRD-[0-9]{3}")


class ErroConsulta(Exception):
    def __init__(self, codigo: str, mensagem: str, status_http: int | None = None):
        super().__init__(mensagem)
        self.codigo = codigo
        self.status_http = status_http


def validar_produto(dados: object) -> dict:
    if not isinstance(dados, dict):
        raise ErroConsulta("resposta_invalida", "A API retornou um produto inválido.")
    textos = ("codigo", "nome", "categoria", "unidade")
    numeros = ("quantidade_atual", "estoque_minimo")
    if any(not isinstance(dados.get(c), str) or not dados[c].strip() for c in textos):
        raise ErroConsulta("resposta_invalida", "Há campos de produto ausentes ou inválidos.")
    if not PADRAO_CODIGO.fullmatch(dados["codigo"]) or dados["codigo"] == "PRD-503":
        raise ErroConsulta("resposta_invalida", "A API retornou um código de produto inválido.")
    if any(type(dados.get(c)) is not int or dados[c] < 0 for c in numeros):
        raise ErroConsulta("resposta_invalida", "As quantidades devem ser inteiros não negativos.")
    return {campo: dados[campo] for campo in (*textos, *numeros)}


def consultar_api(
    codigo: str | None = None,
    *,
    recurso: str = "produto",
    categoria: str | None = None,
    base_url: str = URL_PADRAO,
    timeout: float = 5.0,
    cliente: httpx.Client | None = None,
) -> dict:
    """Obtém produto, catálogo ou categorias, sem modificar a base de dados."""
    if recurso not in {"produto", "produtos", "categorias"}:
        raise ErroConsulta("parametro_invalido", "Recurso de consulta inválido.")
    if recurso == "produto" and (
        not isinstance(codigo, str) or not PADRAO_CODIGO.fullmatch(codigo)
    ):
        raise ErroConsulta("codigo_invalido", "Use um código no formato PRD-XXX (três dígitos).")
    if categoria is not None and (recurso != "produtos" or not categoria.strip()):
        raise ErroConsulta("parametro_invalido", "A categoria exige uma listagem e texto não vazio.")
    try:
        url = urlsplit(base_url)
        porta = url.port
    except ValueError:
        raise ErroConsulta("parametro_invalido", "Endereço da API inválido.") from None
    if (
        url.scheme not in {"http", "https"} or not url.hostname
        or url.username is not None or url.password is not None
        or url.query or url.fragment or (porta is not None and porta == 0)
    ):
        raise ErroConsulta("parametro_invalido", "Use um endereço HTTP sem credenciais, consulta ou fragmento.")
    if not isinstance(timeout, (int, float)) or not math.isfinite(timeout) or not 0 < timeout <= 60:
        raise ErroConsulta("parametro_invalido", "O timeout deve estar entre zero e 60 segundos, sem incluir zero.")
    caminho = f"/produtos/{codigo}" if recurso == "produto" else f"/{recurso}"
    parametros = {"categoria": categoria.strip()} if categoria is not None else None
    try:
        if cliente is None:
            with httpx.Client(trust_env=False, follow_redirects=False) as conexao:
                resposta = conexao.get(base_url.rstrip("/") + caminho, params=parametros, timeout=timeout)
        else:
            resposta = cliente.get(base_url.rstrip("/") + caminho, params=parametros, timeout=timeout)
    except httpx.TimeoutException:
        raise ErroConsulta("timeout", "A API não respondeu dentro do prazo.") from None
    except httpx.RequestError:
        raise ErroConsulta("falha_conexao", "Não foi possível consultar a API de estoque.") from None
    erros = {
        404: ("produto_nao_encontrado", "Produto não encontrado na API."),
        422: ("parametro_invalido", "A API recusou os parâmetros da consulta."),
        503: ("servico_indisponivel", "A API está temporariamente indisponível."),
    }
    if resposta.status_code != 200:
        identificador, mensagem = erros.get(
            resposta.status_code, ("erro_http", "A API retornou uma resposta HTTP inesperada.")
        )
        raise ErroConsulta(identificador, mensagem, resposta.status_code)
    try:
        dados = resposta.json()
    except ValueError:
        raise ErroConsulta("resposta_invalida", "A API não retornou JSON válido.") from None
    if recurso == "produto":
        produto = validar_produto(dados)
        if produto["codigo"] != codigo:
            raise ErroConsulta("resposta_invalida", "O produto retornado difere do solicitado.")
        return produto
    if not isinstance(dados, dict) or type(dados.get("total")) is not int:
        raise ErroConsulta("resposta_invalida", "A API retornou uma listagem inválida.")
    itens = dados.get(recurso)
    if not isinstance(itens, list) or dados["total"] != len(itens):
        raise ErroConsulta("resposta_invalida", "O total não corresponde à listagem recebida.")
    if recurso == "produtos":
        itens = [validar_produto(item) for item in itens]
        if len({p["codigo"] for p in itens}) != len(itens):
            raise ErroConsulta("resposta_invalida", "A listagem contém códigos duplicados.")
    elif any(not isinstance(item, str) or not item.strip() for item in itens):
        raise ErroConsulta("resposta_invalida", "A API retornou categorias inválidas.")
    return {"total": dados["total"], recurso: itens}


def main() -> int:
    parser = argparse.ArgumentParser(description="Consultar os dados da API de estoque (somente leitura).")
    selecao = parser.add_mutually_exclusive_group()
    selecao.add_argument("--codigo", help="Código no formato PRD-XXX. Padrão: PRD-001.")
    selecao.add_argument("--listar", action="store_true", help="Listar os produtos.")
    selecao.add_argument("--categorias", action="store_true", help="Listar as categorias.")
    parser.add_argument("--categoria", help="Filtrar a listagem por categoria.")
    parser.add_argument("--url", default=os.environ.get("ESTOQUE_API_URL", URL_PADRAO))
    parser.add_argument("--timeout", type=float, default=5.0, help="Prazo da consulta em segundos (até 60).")
    args = parser.parse_args()
    recurso = "produtos" if args.listar else "categorias" if args.categorias else "produto"
    try:
        resultado = consultar_api(
            args.codigo or "PRD-001", recurso=recurso, categoria=args.categoria,
            base_url=args.url, timeout=args.timeout,
        )
    except ErroConsulta as erro:
        resultado = {"erro": erro.codigo, "mensagem": str(erro)}
        if erro.status_http is not None:
            resultado["status_http"] = erro.status_http
        print(json.dumps(resultado, ensure_ascii=False, indent=2))
        return 1
    print(json.dumps(resultado, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
