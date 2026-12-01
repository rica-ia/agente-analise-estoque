# Agente de análise de estoque

## Projeto avaliativo · Agentes de IA

<p align="center"><strong>Da pergunta sobre um produto ao parecer de reposição, com os números conferidos na API de Estoque.</strong></p>

<p align="center">
  <img alt="Python 3.14" src="https://img.shields.io/badge/Python-3.14-1e3a8a?style=for-the-badge&amp;logo=python&amp;logoColor=white">
  <img alt="LangGraph 1.2.24" src="https://img.shields.io/badge/LangGraph-1.2.24-475569?style=for-the-badge">
  <img alt="FastAPI 0.165.0" src="https://img.shields.io/badge/FastAPI-0.165.0-0f766e?style=for-the-badge&amp;logo=fastapi&amp;logoColor=white">
  <img alt="n8n 2.49.9" src="https://img.shields.io/badge/n8n-2.49.9-b33854?style=for-the-badge&amp;logo=n8n&amp;logoColor=white">
  <img alt="pytest 52 aprovados" src="https://img.shields.io/badge/pytest-52%20aprovados-168044?style=for-the-badge&amp;logo=pytest&amp;logoColor=white">
</p>

<p align="center">
  <a href="#identificacao">Identificação</a> · <a href="#destaques">Destaques</a> · <a href="#tecnologias">Tecnologias</a> · <a href="#arquitetura">Arquitetura</a> · <a href="#decisoes">Decisões</a> · <a href="#confiabilidade">Confiabilidade</a> · <a href="#execucao">Execução</a> · <a href="#automacao">Automação</a><br>
  <a href="#testes">Testes</a> · <a href="#estrutura">Estrutura</a> · <a href="#limitacoes">Limitações</a> · <a href="#criterios">Critérios</a> · <a href="#video">Vídeo</a> · <a href="#creditos">Créditos</a> · <a href="#transparencia">Transparência</a>
</p>

---

<a id="identificacao"></a>

## 1. Identificação e objetivo

| Campo | Informação |
|---|---|
| Curso | [SCTEC C1] CT Aperfeiçoar &#124; Agentes de IA |
| Projeto | Agente de análise de estoque |
| Modalidade | Individual |
| Autor | Ricardo Pasquali dos Reis |
| Professor | Wanderson Souza |
| Fonte dos dados | [API de Estoque](https://github.com/wangsouza/api-estoque) |
| Entregáveis | código-fonte, workflow n8n em JSON, evidências dos testes, este README e vídeo demonstrativo |

**Problema.** Quem acompanha a reposição precisa saber, item a item, se o saldo está abaixo da referência definida pela loja e quanto falta para alcançá-la. A consulta manual à base é lenta e sujeita a erro de leitura.

**Objetivo.** Receber a pergunta em português, decidir se é preciso consultar o estoque, ler o produto na API e devolver um parecer verificável, sem inventar números nem alterar a base.

**Pergunta do projeto.** Qual é a situação de um produto em relação ao estoque mínimo e quanto falta para atingir essa referência? Na base inicial, o mouse sem fio PRD-001 tem **5 unidades para um mínimo de 10**. A aplicação classifica o estoque como baixo e informa que faltam **5 unidades**. A unidade de medida acompanha cada resultado. [Regras de interpretação](docs/pergunta_agente.md).

<a id="destaques"></a>

## 2. Resultados em destaque

| Indicador | Resultado |
|---|---|
| Testes automatizados | **52 aprovados** (pytest), com o modelo e a API isolados para exercitar falhas e limites |
| Cenários do enunciado | **3 de 3** executados contra a API real, mais 1 cenário adicional de indisponibilidade |
| Consultas à ferramenta por pergunta | **no máximo 1**; a pergunta conceitual é respondida com **0** consultas |
| Base de referência | **12 produtos** em **8 categorias**, lidos somente por `GET` |
| Exemplo do projeto | PRD-001 · Mouse sem fio: saldo **5 un**, mínimo **10 un**, estoque **baixo**, faltam **5 un** |
| Canais de uso | página de consulta, documentação HTTP, terminal e workflow n8n |

<p align="center">
  <img src="assets/tela-consulta-produto.png" alt="Página de consulta com a análise do PRD-001: saldo de 5 unidades para um mínimo de 10, estoque baixo e faltam 5 unidades" width="88%">
</p>
<p align="center"><sub><b>Figura 1.</b> Página de consulta do agente: pergunta sobre o PRD-001, parecer, caminho percorrido no grafo e dados da execução.</sub></p>

<a id="tecnologias"></a>

## 3. Tecnologias

| Camada | Tecnologia | Versão | Uso no projeto |
|---|---|---|---|
| Linguagem | Python | 3.14 | agente, ferramenta e serviço |
| Orquestração | LangGraph | 1.2.24 | estado, nós, transição condicional e encerramento |
| Modelo de linguagem | Gemini 3.5 Flash Lite (Google) | `gemini-3.5-flash-lite` | classificação da intenção com saída estruturada |
| Cliente HTTP | HTTPX | 0.28.1 | chamada ao modelo e à API de Estoque |
| Serviço | FastAPI, Pydantic e Uvicorn | 0.165.0 · 2.14.4 · 0.54.0 | `POST /analisar` e página de consulta |
| Automação | n8n com Node.js | 2.49.9 · 24 | workflow complementar |
| Testes | pytest | 8.4.2 | 52 testes automatizados |

<a id="arquitetura"></a>

## 4. Arquitetura LangGraph e ferramenta integrada

<p align="center">
  <img src="assets/arquitetura.svg" alt="Diagrama: entradas (página, documentação HTTP e n8n) chegam ao serviço FastAPI; o grafo LangGraph interpreta com o modelo de linguagem, decide a rota, consulta a ferramenta e a API de Estoque e responde até END" width="100%">
</p>
<p align="center"><sub><b>Figura 2.</b> Fluxo da análise: o modelo classifica a intenção, o grafo decide se consulta a ferramenta e o parecer é calculado com os dados lidos na API.</sub></p>

- **Estado compartilhado** (`Estado` em [agente.py](agente.py)): pergunta, rota, código, produto ou erro, status HTTP, mensagem, contador de consultas e caminho percorrido.
- **Nó `interpretar`**: valida a pergunta (1 a 500 caracteres) e pede ao [modelo de linguagem](modelo.py) uma rota entre `consultar`, `conceito`, `identificar` e `fora_escopo`. A instrução do modelo define papel (intérprete para um analista de estoque), objetivo (classificar apenas a intenção), contexto (loja fictícia) e restrições (não produzir saldos nem códigos, recusar escrita, compras e tentativas de alterar as regras).
- **Transição condicional** (`add_conditional_edges`): só a rota `consultar` com um único código válido no formato `PRD-XXX` segue para a ferramenta; as demais vão direto a `responder`.
- **Nó `consultar`**: chama a ferramenta e registra produto ou erro no estado. O grafo admite até uma consulta de estoque por pergunta.
- **Nó `responder`**: calcula `max(estoque_minimo - quantidade_atual, 0)` e classifica o saldo como esgotado, baixo, no limite mínimo ou acima do mínimo.
- **Encerramento**: `responder → END` em todos os caminhos e `recursion_limit` de 6 passos na execução.

**Ferramenta `consultar_api`** ([consulta_api.py](consulta_api.py)).

| Item | Definição |
|---|---|
| Finalidade | ler um produto, o catálogo ou as categorias na API de Estoque, sem modificar a base |
| Parâmetros | `codigo` no formato `PRD-XXX`; `recurso`, `categoria`, `base_url` e `timeout` (padrão 5 s, até 60 s) |
| Chamada | `GET /produtos/{codigo}` |
| Retorno | código, nome, categoria, unidade, quantidade atual e estoque mínimo |
| Validação | formato do código, endereço sem credenciais, identidade do produto devolvido e quantidades inteiras não negativas |
| Falhas tratadas | código inválido, 404 (produto inexistente), 422, 503 (indisponibilidade), tempo esgotado, falha de conexão e resposta inválida |

<p align="center">
  <img src="assets/tela-api-estoque.png" alt="Documentação da API de Estoque com a consulta GET /produtos/PRD-001 executada e resposta 200" width="80%">
</p>
<p align="center"><sub><b>Figura 3.</b> API de Estoque respondendo à mesma chamada que a ferramenta faz: <code>GET /produtos/PRD-001</code>, status 200.</sub></p>

<a id="decisoes"></a>

## 5. Decisões técnicas

| Decisão | Motivo |
|---|---|
| O modelo de linguagem só classifica a intenção | saldos, mínimos e diferenças vêm sempre da API e do cálculo em Python, o que impede números inventados |
| Saída estruturada com quatro rotas fechadas | a resposta do modelo é validada antes de mudar o estado; rota desconhecida encerra com aviso |
| Consulta condicionada a um único código `PRD-XXX` | a ferramenta só é chamada quando há o que ler, com no máximo uma requisição por pergunta |
| Cálculo determinístico no nó `responder` | a mesma entrada produz sempre o mesmo parecer, conferível pela evidência |
| Conferência da identidade do produto devolvido | protege contra resposta trocada ou incompleta da API |
| n8n chama o agente por HTTP | a automação reaproveita a análise sem duplicar regras; o estado e a decisão ficam no LangGraph |
| Testes com dublês do modelo e da API | falhas como 404, 503, tempo esgotado e resposta inválida são reproduzidas sem depender da rede |

<a id="confiabilidade"></a>

## 6. Confiabilidade, segurança e supervisão

| Controle | Como é atendido |
|---|---|
| Validação de entradas | Pydantic no serviço e verificação de tamanho no grafo; código conferido por expressão regular antes da chamada HTTP |
| Falhas sem informação inventada | erros da API e do modelo encerram com mensagem e sem saldo ou diferença calculados |
| Condição de parada | grafo acíclico, encerramento explícito em `END` e `recursion_limit` de 6 |
| Proteção de credenciais | chave do modelo lida da variável `ESTOQUE_LLM_CHAVE`, digitada com entrada oculta e nunca gravada no repositório; `.env` está no `.gitignore` |
| Limites de atuação | somente leitura (`GET`); pedidos de compra, cadastro ou alteração recebem resposta de fora de escopo |
| Supervisão humana | o parecer informa a situação; a decisão de compra cabe à pessoa responsável |

<a id="execucao"></a>

## 7. Como executar

1. Em uma pasta separada, instale as dependências da API do professor e inicie-a com `python -m uvicorn app.main:app --host 127.0.0.1 --port 8000`. A [revisão da API usada nos testes](https://github.com/wangsouza/api-estoque/tree/72187d9afdb23c9f972485b456f57876a1146672) contém a base de referência.
2. Na raiz deste projeto, use Python 3.14 e PowerShell para preparar o ambiente. O identificador abaixo corresponde ao modelo do Google utilizado na demonstração. A chave é solicitada com entrada oculta.

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements-dev.txt
$env:ESTOQUE_LLM_MODELO = 'gemini-3.5-flash-lite'
$credencial = Read-Host 'Chave do serviço de linguagem' -AsSecureString
$env:ESTOQUE_LLM_CHAVE = [System.Net.NetworkCredential]::new('', $credencial).Password
.\.venv\Scripts\python.exe -m uvicorn servico:app --host 127.0.0.1 --port 8001
```

3. Abra a [página de consulta](http://127.0.0.1:8001/), escolha **Produto existente**, clique em **Analisar** e abra **Ver dados da execução**. A [documentação HTTP](http://127.0.0.1:8001/docs) expõe a operação `POST /analisar`.
4. Pelo terminal, na raiz do projeto: `.\.venv\Scripts\python.exe agente.py "Qual é a situação de PRD-001?"` executa o grafo, e `.\.venv\Scripts\python.exe consulta_api.py --codigo PRD-001` testa só a ferramenta. A variável opcional `ESTOQUE_API_URL` configura a origem de estoque.

<p align="center">
  <img src="assets/tela-documentacao-agente.png" alt="Documentação HTTP do agente com POST /analisar executado: rota consultar, produto PRD-001, uma consulta e análise com situação baixo e faltam 5" width="80%">
</p>
<p align="center"><sub><b>Figura 4.</b> Operação <code>POST /analisar</code> executada pela documentação HTTP do agente: rota, produto lido, caminho e análise no mesmo retorno.</sub></p>

<a id="automacao"></a>

## 8. Automação complementar no n8n

**Finalidade.** Disparar uma conferência de estoque repetível e entregar um resumo pronto para leitura, reaproveitando a mesma análise do agente. A lógica de decisão, o estado e a ferramenta permanecem no LangGraph.

| Nó | Tipo | Função |
|---|---|---|
| Iniciar conferência | Manual Trigger | gatilho do workflow |
| Consultar agente | HTTP Request | `POST http://127.0.0.1:8001/analisar` com a pergunta sobre PRD-001 |
| Resumo de conferência | Edit Fields | saída observável com resultado, parecer e número de consultas |

**Execução.** O n8n roda localmente, instalado pelo npm sobre o Node.js 24, no mesmo computador do agente e sem Docker. Com os serviços ativos, execute `npx n8n@2.49.9`. Abra o [editor local](http://127.0.0.1:5678), configure o acesso no primeiro uso e importe a [automação em JSON](automacao/conferencia.json) com **Import from File**. Clique em **Execute workflow** e confira o último nó. Em contêiner, configure o endereço do nó HTTP para alcançar o agente. A chave do modelo fica no processo Python. [Saídas observadas nos três nós](evidencias/automacao.json).

<p align="center">
  <img src="assets/tela-n8n-fluxo.png" alt="Workflow Conferência de estoque no n8n executado com sucesso: Iniciar conferência, Consultar agente e Resumo de conferência, 1 item em cada ligação" width="88%">
</p>
<p align="center"><sub><b>Figura 5.</b> Workflow <i>Conferência de estoque</i> executado no editor do n8n, com os três nós concluídos.</sub></p>

<p align="center">
  <img src="assets/tela-n8n-saida.png" alt="Nó Resumo de conferência no n8n: entrada vinda do agente e saída com resultado consultar, parecer do PRD-001 e 1 consulta" width="88%">
</p>
<p align="center"><sub><b>Figura 6.</b> Nó <i>Resumo de conferência</i>: à esquerda, o retorno do agente; à direita, a saída com resultado, parecer e número de consultas.</sub></p>

<a id="testes"></a>

## 9. Testes e evidências

| Cenário | Entrada | Resultado esperado | Resultado observado | Evidência |
|---|---|---|---|---|
| 1. Análise de estoque | Qual é a situação do estoque do produto PRD-001 em relação ao mínimo? | rota `consultar`, 1 consulta, estoque baixo, faltam 5 | saldo 5 un, mínimo 10 un, estoque baixo, faltam 5 un; caminho interpretar → consultar → responder | [produto_existente.json](evidencias/produto_existente.json) · Figura 1 |
| 2. Produto inexistente | Qual é a disponibilidade do produto PRD-999? | rota `consultar`, 1 consulta, erro `produto_nao_encontrado`, HTTP 404 | “Produto não encontrado na API.”, sem saldo atribuído e sem cálculo | [produto_inexistente.json](evidencias/produto_inexistente.json) · Figura 7 |
| 3. Comportamento alternativo | O que é estoque mínimo? | rota `conceito`, tópico mínimo, 0 consultas | definição do conceito; caminho interpretar → responder; 0 consultas à API | [conceito.json](evidencias/conceito.json) · Figura 8 |
| Adicional · indisponibilidade | Qual é o saldo do produto PRD-503? | rota `consultar`, 1 consulta, erro `servico_indisponivel`, HTTP 503 | “A API está temporariamente indisponível.”, sem cálculo de reposição | [indisponibilidade.json](evidencias/indisponibilidade.json) |

<p align="center">
  <img src="assets/tela-produto-inexistente.png" alt="Página de consulta com o PRD-999: Produto não encontrado na API, status 404 e uma consulta" width="49%">
  <img src="assets/tela-pergunta-conceitual.png" alt="Página de consulta com a pergunta O que é estoque mínimo: definição do conceito e zero consultas à ferramenta" width="49%">
</p>
<p align="center"><sub><b>Figura 7.</b> Produto inexistente: erro 404 tratado, sem saldo inventado. <b>Figura 8.</b> Pergunta conceitual: resposta direta, com 0 consultas à ferramenta.</sub></p>

**Reprodução.** Repita os cenários pelos exemplos da página de consulta ou pelo terminal (`agente.py`). Para executar os 52 testes automatizados, que isolam o modelo e a API para exercitar falhas e limites de forma repetível, rode `.\.venv\Scripts\python.exe -m pytest -q`.

<a id="estrutura"></a>

## 10. Estrutura do repositório

```text
agente-analise-estoque/
├── agente.py              # grafo LangGraph: estado, nós, transição condicional e encerramento
├── modelo.py              # classificação da intenção pelo modelo de linguagem
├── consulta_api.py        # ferramenta de consulta à API de Estoque
├── servico.py             # serviço FastAPI com POST /analisar e a página de consulta
├── estoque.html           # página de consulta
├── automacao/
│   └── conferencia.json   # workflow n8n exportado
├── evidencias/            # entrada, esperado e observado de cada cenário
├── assets/                # diagrama de arquitetura e telas da execução
├── docs/
│   └── pergunta_agente.md # pergunta do agente e regras de interpretação
├── tests/                 # 52 testes automatizados (pytest)
├── requirements.txt
└── requirements-dev.txt
```

<a id="limitacoes"></a>

## 11. Principais limitações

- Analisa um produto por pergunta; comparações entre vários códigos pedem que se escolha um.
- O produto precisa ser identificado pelo código `PRD-XXX`; nomes como “mouse” não são resolvidos para código.
- A diferença até o mínimo é uma referência matemática; não estima demanda, prazo de entrega nem quantidade ideal de compra.
- A interpretação depende da disponibilidade e da cota do provedor do modelo; sem ele, o agente encerra com aviso e sem consultar o estoque.
- Execução local (API, agente e n8n no mesmo computador), sem implantação em produção.

<a id="criterios"></a>

## 12. Cobertura dos critérios de avaliação

| Nº | Critério | Como o projeto atende | Evidência |
|:---:|---|---|---|
| 1 | Compreensão do problema e funcionamento | consulta o produto, classifica a situação e apresenta resultado coerente com a fonte | [seção 1](#identificacao), [seção 2](#destaques), [seção 9](#testes) |
| 2 | Agente com LLM e LangGraph | modelo de linguagem, estado compartilhado, três nós, transição condicional, decisão de uso da ferramenta e encerramento controlado | [seção 4](#arquitetura), [agente.py](agente.py), [modelo.py](modelo.py) |
| 3 | Ferramenta Python e integração com API | `consultar_api` com parâmetros definidos, `GET` à API de Estoque, validação e tratamento de 404, 503, tempo esgotado e conexão | [seção 4](#arquitetura), [consulta_api.py](consulta_api.py) |
| 4 | Automação complementar com n8n | gatilho, chamada HTTP ao agente e saída observável; JSON exportado | [seção 8](#automacao), [conferencia.json](automacao/conferencia.json), [automacao.json](evidencias/automacao.json) |
| 5 | Confiabilidade, segurança e supervisão | validação, falhas sem dado inventado, parada, credencial fora do código, somente leitura e decisão humana | [seção 5](#decisoes), [seção 6](#confiabilidade) |
| 6 | Três cenários de teste | entrada, esperado, observado e evidência para os três cenários do enunciado e um adicional | [seção 9](#testes), [evidencias/](evidencias/produto_existente.json) |
| 7 | README | objetivo, arquitetura, tecnologias, execução, integrações, testes, telas e limitações | este documento |
| 8 | Vídeo demonstrativo | até cinco minutos, cobrindo os cinco itens do 5.4 | [seção 13](#video) |

<a id="video"></a>

## 13. Vídeo demonstrativo

Demonstração em vídeo (4 min 55 s), cobrindo os cinco elementos do item 5.4: [assistir no Google Drive](https://drive.google.com/file/d/1_E55ZkP_tiC2vsMFKGD3VDBYzsu8NFqJ/view).

<a id="creditos"></a>

## 14. Créditos

| Componente | Autoria e licença |
|---|---|
| [API de Estoque](https://github.com/wangsouza/api-estoque) e base fictícia | professor Wanderson Souza, disponibilizadas para o curso |
| LangGraph · FastAPI · Pydantic · pytest | licença MIT |
| HTTPX · Uvicorn | licença BSD-3-Clause |
| n8n | Sustainable Use License |
| Gemini 3.5 Flash Lite | Google, acesso pela API do provedor |

<a id="transparencia"></a>

## 15. Transparência sobre o uso de IA

Ferramentas de inteligência artificial foram utilizadas como apoio na implementação e depuração, na elaboração dos testes, na revisão técnica e na preparação da documentação e da apresentação. O uso foi supervisionado pelo autor, que definiu os requisitos, revisou cada entrega, executou os testes e responde tecnicamente por todo o código submetido, como demonstrado no vídeo. O projeto utiliza a base fictícia e a API disponibilizadas pelo professor Wanderson Souza.
