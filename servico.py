"""Interface HTTP para a automação de análise de estoque."""
from pathlib import Path

from fastapi import FastAPI
from fastapi.responses import FileResponse
from pydantic import BaseModel, Field

from agente import executar

app = FastAPI(title="Análise de estoque")


@app.get("/", include_in_schema=False)
def pagina():
    return FileResponse(Path(__file__).with_name("estoque.html"))


class Solicitacao(BaseModel):
    pergunta: str = Field(min_length=1, max_length=500, examples=["Qual é a situação de PRD-001?"])


@app.post("/analisar")
def analisar(entrada: Solicitacao):
    return executar(entrada.pergunta)
