# Gasolina e etanol no Brasil: 10 anos de preços na bomba (ANP, 2017–2026)

O preço na bomba acompanha a paridade etanol/gasolina, a inflação e o dólar?
Notebook de análise + pipeline de dados + painel interativo em Streamlit.

## Base de dados

- **Principal:** [ANP · Série Histórica de Preços de Combustíveis](https://www.gov.br/anp/pt-br/centrais-de-conteudo/dados-abertos/serie-historica-de-precos-de-combustiveis)
  (23 CSVs, jan/2017 a out/2026, ~1,4 GB, 8,4 milhões de linhas).
- **Apoio:** [IBGE/SIDRA, tabela 1737 (IPCA)](https://sidra.ibge.gov.br/tabela/1737) e
  Banco Central, SGS série 10813 (dólar comercial), lidos por API.
- **Acesso:** a primeira célula de dados do notebook e `python -m pipeline.build --download`
  baixam tudo da ANP para `database/`; não é preciso baixar nada à mão.

## Onde está cada etapa do trabalho

| Etapa (PDF) | Notebook | Painel |
|---|---|---|
| 1 · Escolha dos dados | Etapa 1 (base, link, descrição, objetivo) | Dados e método → A base |
| 2 · ETL | Etapa 2 (importação, verificação de qualidade, limpezas, resumo do ETL) | Dados e método |
| 3 · Três perguntas | Q1, Q2 e Q3 | Etanol × gasolina, Inflação, Dólar |
| 4 · Gráficos e KPIs | 3 KPIs + 4 gráficos (+ composição do preço) | Visão geral e páginas das perguntas |
| 5 · Conclusões | Três descobertas, o que indicam e que decisão sugerem | Conclusões |

## Como rodar

**Com Docker** (não precisa de Python instalado):

```bash
docker compose up --build                          # painel em http://localhost:8501
docker compose --profile etl run --rm pipeline     # opcional: baixa a ANP e reprocessa
```

**Sem Docker:**

```bash
python -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
streamlit run app.py
```

A camada processada (`database/processed/`) já vem no repositório, então o painel abre sem
baixar nada. Para reprocessar a partir dos CSVs brutos da ANP (~1,4 GB):

```bash
python -m pipeline.build --download   # baixa o que faltar em database/ e processa (~15 s)
```

## Estrutura

```
pipeline/            ETL: raw -> camada analítica
  config.py          caminhos, URLs da ANP/IBGE/BCB, recorte e mapa UF -> região
  extract.py         download dos CSVs da ANP, IPCA (SIDRA) e dólar (SGS)
  transform.py       limpeza + agregação mês × UF × produto, arquivo a arquivo
  build.py           orquestra e grava database/processed/*.parquet + metadata.json
dashboard/           camada de apresentação
  data.py            leitura dos parquets, recortes e métricas derivadas
  recorte.py         filtros ativos + números compartilhados entre as páginas
  paginas.py         uma função por página do painel
  ui.py              componentes visuais (cabeçalhos, cartões, destaques) e CSS
  charts.py          gráficos Plotly
  theme.py           paleta (claro/escuro) e layout-base dos gráficos
app.py               navegação (menu no topo), filtros (barra lateral) e roteamento
database/            CSVs brutos (fora do git) e processed/ (no git)
esqueleto-opcao-c-anp-10anos.ipynb   notebook da entrega
```

## Páginas do painel

| Página | Endereço | O que mostra |
|---|---|---|
| Visão geral | `/` | Retrato do último mês, as 3 respostas em uma frase, preço no tempo e por UF |
| Etanol × gasolina | `/etanol` | Q1: em quais UFs e meses o etanol compensa (paridade < 0,70)? |
| Inflação | `/inflacao` | Q2: a gasolina subiu de verdade ou só acompanhou o IPCA? |
| Dólar | `/dolar` | Q3: o preço acompanha o dólar? (base 100, dispersão e correlação móvel) |
| Conclusões | `/conclusoes` | Etapa 5: três descobertas, o que indicam e que decisão ou oportunidade sugerem |
| ICMS | `/icms` | Do que é feito o preço do litro |
| Dados e método | `/dados` | Etapas 1 e 2: a base (com link), verificações de qualidade, funil de registros, cobertura e limites |

O período, na barra lateral, vale para todas as páginas. A região é escolhida na visão geral
e muda só os números dela; as outras páginas mostram sempre o Brasil.
Cada pergunta segue o mesmo roteiro: pergunta, resposta curta, gráficos e, recolhida no fim,
a tabela com os dados.

A fonte Inter é carregada do Google Fonts pelo navegador; sem internet, o painel usa a fonte
padrão do sistema.
