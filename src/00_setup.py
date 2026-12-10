# Databricks notebook source
# MAGIC %md
# MAGIC # 00 - Setup
# MAGIC Cria o catálogo, os schemas `bronze`, `silver` e `gold` e o volume `landing` (dentro de `bronze`).

# COMMAND ----------

dbutils.widgets.text("catalog", "economic_lakehouse", "Catálogo")
catalog = dbutils.widgets.get("catalog")

# COMMAND ----------

spark.sql(f"CREATE CATALOG IF NOT EXISTS {catalog} COMMENT 'Brazilian Economic Lakehouse - Selic e IPCA (BCB/SGS)'")

camadas = {
    "bronze": "Dados brutos da API SGS do Banco Central, sem tratamento",
    "silver": "Dados tipados, padronizados e validados por regras de Data Quality",
    "gold": "Tabelas analíticas de Selic e IPCA para a pergunta de negócio",
}
for schema, comentario in camadas.items():
    spark.sql(f"CREATE SCHEMA IF NOT EXISTS {catalog}.{schema} COMMENT '{comentario}'")

spark.sql(f"CREATE VOLUME IF NOT EXISTS {catalog}.bronze.landing COMMENT 'Arquivos JSON brutos extraídos da API SGS'")

# COMMAND ----------

display(spark.sql(f"SHOW SCHEMAS IN {catalog}"))
display(spark.sql(f"SHOW VOLUMES IN {catalog}.bronze"))
