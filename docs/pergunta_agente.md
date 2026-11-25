# Definição do problema

## Objetivo

Analisar a disponibilidade de produtos de uma loja fictícia, comparando a quantidade atual com o estoque mínimo informado pela API de Estoque do professor Wanderson Souza.

A análise se destina às pessoas responsáveis por acompanhar a disponibilidade e a necessidade de reposição de produtos. A fonte de dados é a [API de Estoque](https://github.com/wangsouza/api-estoque), indicada na seção 4.3 do enunciado do projeto avaliativo.

## Pergunta principal

**“Qual é a situação do estoque do produto PRD-001 em relação ao estoque mínimo, e quantas unidades faltam para atingir esse mínimo?”**

O código do produto é um parâmetro. A pergunta deve poder ser aplicada a qualquer código cadastrado no formato `PRD-XXX`.

## Informações necessárias à resposta

Código, nome, quantidade atual, estoque mínimo e unidade devem vir da API durante a consulta. A análise deverá informar também a situação do estoque e a diferença até o mínimo.

| Condição, avaliada nesta ordem | Situação definida |
|---|---|
| Quantidade atual igual a zero, inclusive quando o mínimo é zero | Esgotado |
| Quantidade maior que zero e menor que o mínimo | Baixo |
| Quantidade maior que zero e igual ao mínimo | No limite mínimo, requer atenção |
| Quantidade maior que o mínimo | Acima do mínimo |

A diferença para atingir o mínimo é `max(estoque_minimo - quantidade_atual, 0)`, expressa na unidade do produto. Essa referência matemática não estima demanda, prazo de compra ou quantidade ideal de aquisição. Quantidade zero com mínimo zero continua representando estoque esgotado, mesmo com diferença matemática zero.

Na base inicial, `PRD-001` corresponde a Mouse sem fio, com quantidade atual de 5 un e estoque mínimo de 10 un. Para esses dados, a resposta esperada é estoque baixo e diferença de 5 un até o mínimo. Esse é um exemplo de aceitação da análise, cuja implementação pertence à construção do agente.

## Limites de atuação

- Consultar dados e informar a situação do estoque, sem cadastrar, alterar, comprar ou excluir produtos.
- Solicitar o código quando a identificação do produto for ambígua; não adivinhar códigos.
- Informar produto inexistente, falha de conexão ou indisponibilidade sem inventar quantidades.
- Responder perguntas conceituais sobre estoque sem consultas HTTP desnecessárias.
- Tratar solicitações fora do escopo de forma controlada.

## Referências

- Script do projeto avaliativo, atualizado em 19/11/2026, seções 4.1, 4.3 e 5.2.
- [API de Estoque do professor](https://github.com/wangsouza/api-estoque).
- [Material de aula: agents-senai](https://github.com/wangsouza/agents-senai), referência de integração HTTP e construção gradual do agente. A API de pedidos das aulas não substitui a API de estoque exigida pelo projeto.
