# Brazilian Economic Lakehouse

Projeto final da formação de Engenharia de Dados Pleno (NTA).

**Pergunta de negócio:** como os indicadores de inflação (IPCA) e taxa de juros (Selic) evoluíram no Brasil e quais tendências podem ser identificadas ao longo do tempo?

## Fonte de dados

API pública SGS do Banco Central do Brasil (sem autenticação):

`https://api.bcb.gov.br/dados/serie/bcdata.sgs.{codigo}/dados?formato=json&dataInicial=dd/MM/aaaa&dataFinal=dd/MM/aaaa`

| Série | Indicador | Periodicidade | Unidade |
|---|---|---|---|
| 432 | Selic meta (Copom) | diária | % a.a. |
| 433 | IPCA | mensal | % a.m. |

Período padrão: 01/01/2020 a 31/12/2025.

## Arquitetura

```
API SGS ─► Volume landing (JSON) ─► bronze.sgs_series ─► silver.indicadores ─► gold.indicadores_mensais
                                                                             └► gold.indicadores_anuais
```

| Objeto (Unity Catalog) | Descrição |
|---|---|
| Catálogo `economic_lakehouse` | catálogo próprio do projeto |
| `bronze.landing` (volume) | JSON bruto de cada série (`sgs_<codigo>.json`) |
| `bronze.sgs_series` | dados brutos (texto) + arquivo de origem + data de ingestão |
| `silver.indicadores` | dados tipados, com contrato e Data Quality |
| `gold.indicadores_mensais` | Selic média/fim de mês, IPCA do mês, IPCA 12 meses, juro real aproximado |
| `gold.indicadores_anuais` | Selic média/fim de ano, IPCA acumulado no ano, juro real aproximado |

Contrato e regras de Data Quality: [docs/contrato_e_qualidade.md](docs/contrato_e_qualidade.md).

## Estrutura

```
databricks.yml              # bundle (variáveis e target)
resources/lakehouse_job.yml # job parametrizado
src/00_setup.py             # catálogo, schemas e volume
src/01_extracao.py          # extração parametrizada + conferência
src/02_bronze.py            # Bronze (Delta)
src/03_silver.py            # Silver: contrato + 3 regras de DQ
src/04_gold.sql             # Gold em SQL, com comentários
docs/contrato_e_qualidade.md
```

## Parâmetros do job

| Parâmetro | Padrão | Uso |
|---|---|---|
| catalog | `economic_lakehouse` | catálogo de destino |
| series | `432,433` | códigos SGS a extrair |
| data_inicial | `01/01/2020` | início da extração |
| data_final | `31/12/2025` | fim da extração |

## Como reproduzir

Pré-requisitos: conta no [Databricks Free Edition](https://www.databricks.com/learn/free-edition), [Databricks CLI](https://docs.databricks.com/dev-tools/cli/install.html) ≥ 0.218 e Git.

1. Clone o repositório:
   ```bash
   git clone https://github.com/apristhais-png/brazilian-economic-lakehouse.git
   cd brazilian-economic-lakehouse
   ```
2. Ajuste `workspace.host` em `databricks.yml` para o seu workspace.
3. Autentique (abre o navegador, OAuth):
   ```bash
   databricks auth login --host https://<seu-workspace>.cloud.databricks.com
   ```
4. Valide, publique e execute:
   ```bash
   databricks bundle validate
   databricks bundle deploy
   databricks bundle run brazilian_economic_lakehouse
   ```
5. Para outro período, sobrescreva os parâmetros:
   ```bash
   databricks bundle run brazilian_economic_lakehouse --params data_inicial=01/01/2022,data_final=31/12/2023
   ```

Nenhuma credencial é versionada (`.databrickscfg` e `.databricks/` estão no `.gitignore`).

## Observações

- Databricks Free Edition só oferece compute serverless; o job não define cluster, então as tarefas rodam em serverless.
- A API SGS pode recusar requisições sem `User-Agent`; a extração envia esse cabeçalho.
- Para séries diárias a API limita cada consulta a 10 anos.
