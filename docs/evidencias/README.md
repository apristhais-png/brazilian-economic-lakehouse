# Evidências de execução

Prints reais da execução no Databricks Free Edition e do Databricks CLI (10/12/2026). Nenhuma imagem desta pasta foi gerada ou simulada. As imagens foram recortadas ou tarjadas para remover e-mail, nome de usuário, IDs de job/execução, host do workspace e barra do navegador; o conteúdo técnico não foi alterado.

| Arquivo | O que comprova |
|---|---|
| [01_bundle_validate.png](01_bundle_validate.png) | `databricks bundle validate`: bundle `brazilian_economic_lakehouse`, target `dev`, `Validation OK!` |
| [02_bundle_deploy.png](02_bundle_deploy.png) | `databricks bundle deploy`: `Created jobs.brazilian_economic_lakehouse`, `Resources: 1 created` |
| [03_job_run.png](03_job_run.png) | job gerenciado pelo bundle; execução de 10/12/2026 *Succeeded* em 1m56s; tarefas `setup`, `extracao`, `bronze`, `silver` e `gold` concluídas |
| [04_catalogo.png](04_catalogo.png) | catálogo `economic_lakehouse`, schemas `bronze`, `silver` e `gold`, volume `bronze.landing` com `sgs_432.json` e `sgs_433.json` |
| [05_extracao_conferencia.png](05_extracao_conferencia.png) | tarefa `extracao`: série 432 com 2.192 registros (2020-01-01 a 2025-12-31) e série 433 com 72 registros (2020-01-01 a 2025-12-01) |
| [06_silver_data_quality.png](06_silver_data_quality.png) | tarefa `silver`: DQ1, DQ2 e DQ3 com 0 registros com falha (status OK); SELIC 2.192 e IPCA 72 registros |
| [07_contagens.png](07_contagens.png) | consulta SQL: Bronze 2.264, Silver 2.264, Gold Mensal 72, Gold Anual 6 |
| [08_gold_anual.png](08_gold_anual.png) | consulta SQL: 6 linhas de `gold.indicadores_anuais` (2020 a 2025) |
