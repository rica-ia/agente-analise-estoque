"""Fluxo de análise de estoque e entrada pelo terminal."""
import argparse
import json
import os
import re
from typing import TypedDict

from langgraph.graph import END, START, StateGraph

from consulta_api import ErroConsulta, URL_PADRAO, consultar_api
from modelo import ModeloIndisponivel, classificar


class Estado(TypedDict, total=False):
    pergunta: str
    rota: str
    codigo: str
    topico: str
    produto: dict
    erro: str
    status_http: int
    mensagem: str
    consultas: int
    caminho: list[str]
    analise: dict


CONCEITOS = {
    "minimo": "Estoque mínimo é a quantidade de referência definida para um produto. Um saldo abaixo desse valor indica necessidade de atenção.",
    "reposicao": "Reposição é o processo de recompor o saldo. A diferença até o mínimo indica quanto falta para voltar à referência cadastrada.",
    "esgotado": "Um produto está esgotado quando sua quantidade disponível é zero, inclusive se o mínimo cadastrado também for zero.",
    "disponibilidade": "Disponibilidade é a quantidade atual do produto. Compará-la com o mínimo cadastrado permite identificar situações de atenção.",
}


def analisar_saldo(produto: dict) -> dict:
    atual, minimo = produto["quantidade_atual"], produto["estoque_minimo"]
    if atual == 0:
        situacao = "esgotado"
    elif atual < minimo:
        situacao = "baixo"
    elif atual == minimo:
        situacao = "no limite mínimo"
    else:
        situacao = "acima do mínimo"
    return {"situacao": situacao, "faltam": max(minimo - atual, 0)}


def construir_grafo(decidir=classificar, ferramenta=consultar_api):
    def interpretar(estado: Estado) -> dict:
        pergunta = estado["pergunta"].strip()
        saida = {"caminho": ["interpretar"], "consultas": 0, "rota": "encerrar"}
        if not 1 <= len(pergunta) <= 500:
            return {**saida, "erro": "entrada_invalida", "mensagem": "Informe uma pergunta com até 500 caracteres."}
        try:
            decisao = decidir(pergunta)
        except ModeloIndisponivel:
            return {**saida, "erro": "modelo_indisponivel", "mensagem": "Não foi possível obter uma decisão válida do modelo. Tente novamente."}
        rota = decisao["rota"]
        referencias = set(re.findall(r"(?<![\w-])PRD-[\w-]+", pergunta.upper()))
        if len(referencias) > 1 and rota != "conceito":
            rota = "identificar"
        if rota == "consultar":
            if len(referencias) == 1:
                codigo = next(iter(referencias))
                if re.fullmatch(r"PRD-[0-9]{3}", codigo):
                    return {**saida, "rota": rota, "codigo": codigo}
            rota = "identificar"
        if rota == "conceito":
            return {**saida, "rota": rota, "topico": decisao["topico"], "mensagem": CONCEITOS[decisao["topico"]]}
        mensagem = ("Informe um único código no formato PRD-XXX." if rota == "identificar"
                    else "A análise é de leitura e abrange apenas disponibilidade e níveis de estoque.")
        return {**saida, "rota": rota, "mensagem": mensagem}

    def consultar(estado: Estado) -> dict:
        resultado = {"consultas": 1, "caminho": [*estado["caminho"], "consultar"]}
        try:
            produto = ferramenta(estado["codigo"], base_url=os.getenv("ESTOQUE_API_URL", URL_PADRAO))
            return {**resultado, "produto": produto}
        except ErroConsulta as erro:
            resultado.update(erro=erro.codigo, mensagem=str(erro))
            if erro.status_http is not None:
                resultado["status_http"] = erro.status_http
            return resultado

    def responder(estado: Estado) -> dict:
        resultado = {"caminho": [*estado["caminho"], "responder"]}
        if "produto" in estado:
            p = estado["produto"]
            a = analisar_saldo(p)
            resultado.update(analise=a, mensagem=(
                f"{p['codigo']} · {p['nome']}. Saldo de {p['quantidade_atual']} {p['unidade']} "
                f"para um mínimo de {p['estoque_minimo']} {p['unidade']}. Estoque {a['situacao']}. "
                f"Faltam {a['faltam']} {p['unidade']} para atingir o mínimo."
            ))
        return resultado

    grafo = StateGraph(Estado)
    grafo.add_node("interpretar", interpretar)
    grafo.add_node("consultar", consultar)
    grafo.add_node("responder", responder)
    grafo.add_edge(START, "interpretar")
    grafo.add_conditional_edges("interpretar", lambda e: e["rota"] == "consultar",
                                {True: "consultar", False: "responder"})
    grafo.add_edge("consultar", "responder")
    grafo.add_edge("responder", END)
    return grafo.compile()


grafo = construir_grafo()


def executar(pergunta: str) -> dict:
    return grafo.invoke({"pergunta": pergunta}, {"recursion_limit": 6})


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Análise de estoque por pergunta.")
    parser.add_argument("pergunta")
    resultado = executar(parser.parse_args().pergunta)
    print(json.dumps(resultado, ensure_ascii=False, indent=2))
    raise SystemExit(int("erro" in resultado))
