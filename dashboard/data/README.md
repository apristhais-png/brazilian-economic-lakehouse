# Dados do dashboard

Arquivos gerados por `python dashboard/exportar_gold.py` a partir das tabelas do catálogo `economic_lakehouse` no Databricks:

| Arquivo | Origem |
|---|---|
| `gold_indicadores_mensais.csv` | `gold.indicadores_mensais` |
| `gold_indicadores_anuais.csv` | `gold.indicadores_anuais` |
| `contagens.csv` | contagem de registros de Bronze, Silver e Gold |
| `qualidade.csv` | reverificação das regras DQ1–DQ3 em `silver.indicadores` |
| `metadados.json` | data/hora (UTC) da exportação e linhas por arquivo |

Os dados são um retrato estático do momento da exportação.
