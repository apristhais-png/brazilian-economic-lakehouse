# Evidências de execução

Prints reais da execução no Databricks Free Edition (10/12/2026). Nenhuma imagem desta pasta é gerada ou simulada.

| Arquivo | Conteúdo esperado | Status |
|---|---|---|
| `01_bundle_validate.png` | saída de `databricks bundle validate` | pendente |
| `02_bundle_deploy.png` | saída de `databricks bundle deploy` | pendente |
| `03_job_run.png` | execução do job com as 5 tarefas em *Succeeded* | pendente |
| `04_catalogo.png` | Catalog Explorer: catálogo, schemas bronze/silver/gold e volume landing | ok — e-mail do proprietário recortado |
| `05_extracao_conferencia.png` | saída da conferência da tarefa `extracao` | ok |
| `06_silver_data_quality.png` | tabela de resultado das regras DQ1–DQ3 da tarefa `silver` | ok |
| `07_contagens.png` | resultado da consulta de contagens por camada | pendente |
| `08_gold_anual.png` | resultado de `gold.indicadores_anuais` | pendente |

As imagens publicadas foram recortadas para remover e-mail, nome de usuário, IDs de job/execução e barra do navegador. O conteúdo técnico não foi alterado.

O que as imagens publicadas comprovam:

- `04_catalogo.png`: catálogo `economic_lakehouse`, schemas `bronze`, `silver` e `gold`, volume `bronze.landing` com `sgs_432.json` e `sgs_433.json`.
- `05_extracao_conferencia.png`: tarefa `extracao` — série 432 com 2.192 registros (2020-01-01 a 2025-12-31) e série 433 com 72 registros (2020-01-01 a 2025-12-01).
- `06_silver_data_quality.png`: tarefa `silver` — DQ1, DQ2 e DQ3 com 0 registros com falha (status OK); Silver com SELIC 2.192 e IPCA 72 registros.
