# Brazilian Economic Lakehouse

[![Abrir dashboard](https://static.streamlit.io/badges/streamlit_badge_black_white.svg)](https://brazilian-economic-lakehouse.streamlit.app/)

![Python](https://img.shields.io/badge/Python-3776AB?logo=python&logoColor=white)
![Databricks](https://img.shields.io/badge/Databricks-FF3621?logo=databricks&logoColor=white)
![PySpark](https://img.shields.io/badge/PySpark-E25A1C?logo=apachespark&logoColor=white)
![Delta Lake](https://img.shields.io/badge/Delta%20Lake-00ADD4?logo=delta&logoColor=white)
![SQL](https://img.shields.io/badge/SQL-4479A1?logo=databricks&logoColor=white)
![Streamlit](https://img.shields.io/badge/Streamlit-FF4B4B?logo=streamlit&logoColor=white)
![Plotly](https://img.shields.io/badge/Plotly-3F4F75?logo=plotly&logoColor=white)

**Dashboard:** https://brazilian-economic-lakehouse.streamlit.app/

Projeto final da formação de Engenharia de Dados Pleno (NTA): um lakehouse em arquitetura Medalhão no Databricks Free Edition com dados públicos de **Selic** e **IPCA** do Banco Central do Brasil.

## Pergunta de negócio

> Como os indicadores de inflação e taxa de juros evoluíram no Brasil e quais tendências podem ser identificadas ao longo do tempo?

## Tecnologias

Python, PySpark, SQL, Databricks Free Edition (serverless), Delta Lake, Unity Catalog, Databricks CLI, Databricks Asset Bundles, Git e GitHub.

## Fonte de dados

API pública SGS do Banco Central do Brasil (sem autenticação):

```
https://api.bcb.gov.br/dados/serie/bcdata.sgs.{codigo}/dados?formato=json&dataInicial=dd/MM/aaaa&dataFinal=dd/MM/aaaa
```

| Série | Indicador | Periodicidade | Unidade |
|---|---|---|---|
| 432 | Selic meta definida pelo Copom | diária | % a.a. |
| 433 | IPCA (variação mensal) | mensal | % a.m. |

Período extraído: **01/01/2020 a 31/12/2025**.

## Arquitetura Medalhão

```mermaid
flowchart LR
    API["API SGS / BCB<br/>séries 432 e 433"] -->|01_extracao| L["Volume<br/>bronze.landing<br/>sgs_*.json"]
    L -->|02_bronze| B["bronze.sgs_series"]
    B -->|03_silver<br/>contrato + DQ| S["silver.indicadores"]
    S -->|04_gold SQL| GM["gold.indicadores_mensais"]
    GM -->|04_gold SQL| GA["gold.indicadores_anuais"]
```

| Objeto (Unity Catalog) | Descrição |
|---|---|
| Catálogo `economic_lakehouse` | catálogo próprio do projeto |
| Volume `bronze.landing` | JSON bruto de cada série (`sgs_<codigo>.json`) |
| `bronze.sgs_series` | dados como vieram da API (`data`, `valor` em texto) + arquivo de origem, código da série e data de ingestão |
| `silver.indicadores` | dados tipados, com contrato (tipos, `NOT NULL`, comentários) e Data Quality |
| `gold.indicadores_mensais` | uma linha por mês: Selic, IPCA do mês, IPCA 12 meses e juro real aproximado |
| `gold.indicadores_anuais` | uma linha por ano: Selic, IPCA acumulado no ano e juro real aproximado |

### Estrutura do repositório

```
databricks.yml               # bundle: variáveis e target dev
resources/lakehouse_job.yml  # job parametrizado com 5 tarefas
src/00_setup.py              # catálogo, schemas e volume
src/01_extracao.py           # extração parametrizada + conferência
src/02_bronze.py             # Bronze (Delta)
src/03_silver.py             # Silver: contrato + 3 regras de Data Quality
src/04_gold.sql              # Gold em SQL, com comentários em tabelas e colunas
docs/contrato_e_qualidade.md # contrato da Silver e regras de DQ
docs/evidencias/             # prints reais da execução
dashboard/                   # visualização (Streamlit) sobre a Gold exportada
```

### Job

Tarefas em sequência: `setup → extracao → bronze → silver → gold`. Sem cluster definido, as tarefas rodam em compute serverless (único disponível no Free Edition).

| Parâmetro | Padrão | Uso |
|---|---|---|
| `catalog` | `economic_lakehouse` | catálogo de destino (todas as tarefas) |
| `series` | `432,433` | códigos SGS extraídos e carregados |
| `data_inicial` | `01/01/2020` | início da extração |
| `data_final` | `31/12/2025` | fim da extração |

A extração confere cada série antes de gravar: resposta HTTP de sucesso, lista não vazia, presença dos campos `data` e `valor` e todas as datas dentro do período solicitado. Qualquer falha interrompe o job.

## Execução realizada

| Item | Resultado | Evidência |
|---|---|---|
| Data | 10/12/2026 | — |
| Ambiente | Databricks Free Edition, serverless | — |
| Autenticação | Databricks CLI via OAuth | informado |
| `databricks bundle validate` | sucesso | [01_bundle_validate.png](docs/evidencias/01_bundle_validate.png) |
| `databricks bundle deploy` | sucesso | [02_bundle_deploy.png](docs/evidencias/02_bundle_deploy.png) |
| Job `brazilian_economic_lakehouse` | **Succeeded**, 1 min 56 s | [03_job_run.png](docs/evidencias/03_job_run.png) |
| Tarefas | `setup`, `extracao`, `bronze`, `silver`, `gold`: todas com sucesso | [03_job_run.png](docs/evidencias/03_job_run.png) |
| Catálogo, schemas e volume | criados | [04_catalogo.png](docs/evidencias/04_catalogo.png) |

Contagens obtidas por consulta SQL no Databricks:

| Tabela | Registros | Evidência |
|---|---:|---|
| `bronze.sgs_series` | 2.264 | [07_contagens.png](docs/evidencias/07_contagens.png) |
| `silver.indicadores` | 2.264 (SELIC 2.192 + IPCA 72) | [07_contagens.png](docs/evidencias/07_contagens.png), [06_silver_data_quality.png](docs/evidencias/06_silver_data_quality.png) |
| `gold.indicadores_mensais` | 72 | [07_contagens.png](docs/evidencias/07_contagens.png) |
| `gold.indicadores_anuais` | 6 | [07_contagens.png](docs/evidencias/07_contagens.png) |

Extração: série 432 (Selic) com 2.192 registros e série 433 (IPCA) com 72, conferidos pela tarefa `extracao` ([05_extracao_conferencia.png](docs/evidencias/05_extracao_conferencia.png)).

Bronze e Silver têm a mesma contagem: nenhum registro foi descartado entre as camadas. A Gold mensal tem uma linha para cada mês com observações da Selic (CTE `selic` agrupada por `date_trunc('MONTH', data_referencia)`), e o IPCA é associado a esses meses por `LEFT JOIN`. Como a série 432 cobre de janeiro de 2020 a dezembro de 2025, o resultado são 72 meses. A Gold anual agrupa esses meses por ano: 6 linhas.

Prints da execução e status de cada evidência: [docs/evidencias](docs/evidencias/).

## Resultados — `gold.indicadores_anuais`

Resultado da consulta à tabela no Databricks: [08_gold_anual.png](docs/evidencias/08_gold_anual.png).

| Ano | Selic média (% a.a.) | Selic final (% a.a.) | IPCA no ano (%) | Juro real aproximado (p.p.) |
|---|---:|---:|---:|---:|
| 2020 | 2,8912 | 2,0000 | 4,5173 | -2,5173 |
| 2021 | 4,5218 | 9,2500 | 10,0611 | -0,8111 |
| 2022 | 12,5375 | 13,7500 | 5,7848 | 7,9652 |
| 2023 | 13,2993 | 11,7500 | 4,6211 | 7,1289 |
| 2024 | 10,9402 | 12,2500 | 4,8313 | 7,4187 |
| 2025 | 14,4116 | 15,0000 | 4,2644 | 10,7356 |

### Leitura dos resultados

- **2020–2021: juro real negativo.** A Selic terminou 2020 em 2,00% a.a., abaixo do IPCA do ano (4,52%). Em 2021 o IPCA chegou a 10,06%, o maior do período, e mesmo com a Selic subindo para 9,25% no fim do ano o juro real ficou negativo (-0,81 p.p.).
- **2021–2022: ciclo de alta.** A Selic de fim de ano saiu de 2,00% (2020) para 13,75% (2022). No mesmo intervalo o IPCA anual caiu de 10,06% (2021) para 5,78% (2022), e o juro real passou a positivo (7,97 p.p.).
- **2023–2024: redução e retomada.** A Selic de fim de ano caiu para 11,75% em 2023 e voltou a 12,25% em 2024, com IPCA anual estável entre 4,6% e 4,8%.
- **2025: maior juro real do período.** Selic de 15,00% no fim do ano e IPCA de 4,26%, o menor da série, resultando no maior juro real aproximado (10,74 p.p.).

**Tendência identificada:** depois do pico inflacionário de 2021, a política monetária manteve a Selic em patamar elevado, e o juro real passou de negativo (2020–2021) para consistentemente acima de 7 p.p. (2022–2025), enquanto o IPCA anual recuou e se manteve entre 4,3% e 5,8%.

Esses números são cálculos descritivos sobre as séries do BCB. Eles não estabelecem relação de causa e efeito entre Selic e IPCA.

## Metodologia de cálculo (`src/04_gold.sql`)

**Selic (série 432, % a.a.)**
- `selic_media_aa` (mensal): média aritmética das observações diárias do mês.
- `selic_fim_mes_aa`: valor da observação mais recente do mês (`max_by(valor, data_referencia)`).
- Anual: `selic_media_aa` é a média das 12 médias mensais (sem ponderação por dias); `selic_fim_ano_aa` é a Selic de fim de mês do último mês do ano.

**IPCA (série 433, % a.m.)**
- `ipca_mes`: variação mensal publicada.
- `ipca_12m`: acumulado composto dos últimos 12 meses, `(exp(Σ ln(1 + ipca_mes/100)) − 1) × 100`. Fica nulo enquanto não houver 12 meses de histórico, ou seja, de janeiro a novembro de 2020.
- `ipca_acumulado_ano`: o mesmo acumulado composto, calculado sobre os meses de cada ano.

**Juro real aproximado (p.p.)**
- Mensal: `selic_fim_mes_aa − ipca_12m`.
- Anual: `selic_fim_ano_aa − ipca_acumulado_ano`.
- É uma diferença simples, não a equação de Fisher `((1 + i) / (1 + π) − 1)`, e compara a taxa nominal vigente com a inflação passada. Serve como indicador de tendência, não como taxa real exata.

## Contrato e Data Quality (`src/03_silver.py`)

A tabela `silver.indicadores` é criada com DDL explícito: tipos (`INT`, `STRING`, `DATE`, `DECIMAL(10,4)`, `TIMESTAMP`), `NOT NULL` e comentários na tabela e em cada coluna. As conversões usam `try_cast` e `try_to_timestamp`, de modo que valores inválidos virem nulo e sejam contados pela regra DQ1, em vez de interromper o job com erro de modo ANSI.

| Regra | O que verifica | Implementação |
|---|---|---|
| DQ1 — Completude | `indicador`, `data_referencia` e `valor` preenchidos após a conversão de tipos | conta linhas com algum desses campos nulo; pega data ou valor inválido e código de série desconhecido |
| DQ2 — Unicidade | uma observação por série e data | conta pares (`serie_codigo`, `data_referencia`) com mais de uma linha |
| DQ3 — Faixa válida | Selic entre 0 e 50 % a.a.; IPCA entre -5 e 5 % a.m. | conta linhas fora da faixa do respectivo indicador |

O notebook exibe uma tabela `regra | registros_com_falha | status`. Se qualquer regra tiver falhas, ele lança `ValueError` antes do `INSERT OVERWRITE`, a tarefa falha e a Silver não é sobrescrita. Há duas evidências diferentes:

- **Execução da tarefa:** na execução de 10/12/2026 a tarefa `silver` terminou com *Succeeded* e a Silver foi carregada com 2.264 registros. Pela lógica do notebook, isso só acontece se nenhuma regra lançar `ValueError`.
- **Resultado de cada regra:** a saída da tarefa `silver` mostra **0 registros com falha** em DQ1, DQ2 e DQ3, todas com status OK ([06_silver_data_quality.png](docs/evidencias/06_silver_data_quality.png)). Também dá para reverificar o resultado a qualquer momento com a consulta de reverificação da seção [Consultas de conferência](#consultas-de-conferência).

Detalhes: [docs/contrato_e_qualidade.md](docs/contrato_e_qualidade.md).

## Dashboard (camada de visualização)

Painel publicado no Streamlit Community Cloud: **https://brazilian-economic-lakehouse.streamlit.app/**

Camada adicional, fora do pipeline, feita com **Streamlit + Plotly**. Os notebooks, o job e o bundle não foram alterados.

### Origem dos dados e atualização

O Streamlit não se conecta ao Databricks. Os dados do painel foram **exportados das tabelas do Databricks em 10/12/2026, às 18:18 UTC** (`dashboard/data/metadados.json`) com `dashboard/exportar_gold.py` e versionados em `dashboard/data/`:

| Arquivo | Origem | Linhas |
|---|---|---:|
| `gold_indicadores_mensais.csv` | `gold.indicadores_mensais` | 72 |
| `gold_indicadores_anuais.csv` | `gold.indicadores_anuais` | 6 |
| `contagens.csv` | contagem de Bronze, Silver e Gold | 4 |
| `qualidade.csv` | reverificação de DQ1–DQ3 em `silver.indicadores` | 3 |

**Os dados não são atualizados em tempo real.** O painel mostra um retrato estático da exportação, com a data exibida no cabeçalho, no menu lateral e na aba Fonte. Para atualizar, execute o pipeline, rode o exportador de novo e faça o push dos novos CSVs.

### Abas

| Aba | Conteúdo |
|---|---|
| Visão geral | Selic de fim de mês, IPCA 12 meses e juro real aproximado no mesmo gráfico, com leitura descritiva |
| Selic | evolução mensal da Selic (média e fim do mês), mínima, máxima e variação no período |
| Inflação | IPCA mensal com IPCA 12 meses e IPCA acumulado por ano |
| Juro real | juro real aproximado mensal e anual, com valores negativos destacados |
| Comparativo anual | Selic de fim de ano, Selic média e IPCA do ano, lado a lado |
| Dados | tabelas interativas mensal e anual, com download em CSV |
| Arquitetura e qualidade | fluxo Medalhão com contagens por camada e resultado das regras DQ1–DQ3 |
| Fonte | séries SGS do Banco Central do Brasil, endpoint e data da exportação |

Os cards do topo (Selic, IPCA 12 meses, juro real e registros na Silver) e todos os gráficos respondem aos filtros de **anos** e **período** (mês inicial e final) do menu lateral.

### Arquivos

| Arquivo | Função |
|---|---|
| `dashboard/app.py` | aplicação Streamlit |
| `dashboard/exportar_gold.py` | exportação reproduzível das tabelas para `dashboard/data/` |
| `dashboard/requirements.txt` | dependências do dashboard (Streamlit, Plotly, pandas) |
| `.streamlit/config.toml` | tema escuro |

### Reproduzir

Exportar os dados (com o Databricks CLI autenticado via OAuth; usa o primeiro SQL Warehouse do workspace ou `--warehouse-id`):

```bash
pip install databricks-sdk
python dashboard/exportar_gold.py
```

Rodar localmente:

```bash
pip install -r dashboard/requirements.txt
streamlit run dashboard/app.py
```

Publicar: em [share.streamlit.io](https://share.streamlit.io), *Create app* → repositório `apristhais-png/brazilian-economic-lakehouse`, branch `main`, arquivo `dashboard/app.py`. Nenhum segredo é necessário.

## Consultas de conferência

```sql
-- Contagem por camada
SELECT 'bronze.sgs_series' AS tabela, count(*) AS registros FROM economic_lakehouse.bronze.sgs_series
UNION ALL SELECT 'silver.indicadores', count(*) FROM economic_lakehouse.silver.indicadores
UNION ALL SELECT 'gold.indicadores_mensais', count(*) FROM economic_lakehouse.gold.indicadores_mensais
UNION ALL SELECT 'gold.indicadores_anuais', count(*) FROM economic_lakehouse.gold.indicadores_anuais;

-- Cobertura por indicador na Silver
SELECT indicador, count(*) AS registros, min(data_referencia) AS inicio, max(data_referencia) AS fim
FROM economic_lakehouse.silver.indicadores
GROUP BY indicador;

-- Reverificação das regras de Data Quality na Silver (esperado: 0 em cada coluna)
SELECT
  count_if(indicador IS NULL OR data_referencia IS NULL OR valor IS NULL) AS dq1_completude,
  count(*) - count(DISTINCT serie_codigo, data_referencia)                AS dq2_unicidade,
  count_if((indicador = 'SELIC' AND valor NOT BETWEEN 0 AND 50)
        OR (indicador = 'IPCA'  AND valor NOT BETWEEN -5 AND 5))          AS dq3_faixa_valida
FROM economic_lakehouse.silver.indicadores;

-- Resultado anual
SELECT * FROM economic_lakehouse.gold.indicadores_anuais ORDER BY ano;

-- Resultado mensal
SELECT * FROM economic_lakehouse.gold.indicadores_mensais ORDER BY mes;
```

## Como reproduzir

**Pré-requisitos**
- Conta no [Databricks Free Edition](https://www.databricks.com/learn/free-edition).
- [Databricks CLI](https://docs.databricks.com/aws/en/dev-tools/cli/install) versão 0.218 ou superior (`databricks --version`).
- Git.

**Passos**

1. Clone o repositório:
   ```bash
   git clone https://github.com/apristhais-png/brazilian-economic-lakehouse.git
   cd brazilian-economic-lakehouse
   ```
2. Abra `databricks.yml` e, em `targets` → `dev` → `workspace` → `host`, substitua a URL do workspace original pela do seu workspace. É a URL que aparece no navegador quando você está logado no Databricks, sem nada depois do domínio:
   ```yaml
   targets:
     dev:
       mode: development
       default: true
       workspace:
         host: https://<seu-workspace>.cloud.databricks.com
   ```
   Use a mesma URL no `databricks auth login` do passo seguinte.
3. Autentique via OAuth. O comando abre o navegador para o login:
   ```bash
   databricks auth login --host https://<seu-workspace>.cloud.databricks.com
   databricks auth describe
   ```
4. Valide, publique e execute:
   ```bash
   databricks bundle validate
   databricks bundle deploy
   databricks bundle run brazilian_economic_lakehouse
   ```
5. Confira os resultados com as [consultas de conferência](#consultas-de-conferência).

Para usar outro período ou outro catálogo, sobrescreva os parâmetros na execução:

```bash
databricks bundle run brazilian_economic_lakehouse --params data_inicial=01/01/2022,data_final=31/12/2023
```

**Observações**
- O target `dev` usa `mode: development`: o job aparece no workspace com o prefixo `[dev <usuario>]`.
- O `00_setup` cria o catálogo com `CREATE CATALOG IF NOT EXISTS`. Se o seu workspace não permitir, crie o catálogo `economic_lakehouse` pelo Catalog Explorer e execute o job de novo.
- A API SGS pode recusar requisições sem cabeçalho `User-Agent`; a extração envia esse cabeçalho.
- A API limita consultas de séries diárias a 10 anos por requisição.
- Nenhuma credencial é versionada. A autenticação fica no perfil local do Databricks CLI, e `.databrickscfg` e `.databricks/` estão no `.gitignore`.
