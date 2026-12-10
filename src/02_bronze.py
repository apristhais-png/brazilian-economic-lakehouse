# Databricks notebook source
# MAGIC %md
# MAGIC # 02 - Bronze
# MAGIC Lê os JSON do volume `landing` e grava a tabela Delta `bronze.sgs_series` com os dados brutos
# MAGIC (`data` e `valor` como texto, como vieram da API) e metadados de ingestão.

# COMMAND ----------

dbutils.widgets.text("catalog", "economic_lakehouse", "Catálogo")
dbutils.widgets.text("series", "432,433", "Códigos SGS (separados por vírgula)")
catalog = dbutils.widgets.get("catalog")
series = [s.strip() for s in dbutils.widgets.get("series").split(",") if s.strip()]
landing = f"/Volumes/{catalog}/bronze/landing"
tabela = f"{catalog}.bronze.sgs_series"

# COMMAND ----------

from pyspark.sql import functions as F

arquivos = [f"{landing}/sgs_{codigo}.json" for codigo in series]

df = (
    spark.read.option("multiLine", True).schema("data STRING, valor STRING").json(arquivos)
    .withColumn("arquivo_origem", F.col("_metadata.file_path"))
    .withColumn("serie_codigo", F.regexp_extract("arquivo_origem", r"sgs_(\d+)\.json", 1).cast("int"))
    .withColumn("data_ingestao", F.current_timestamp())
)

df.write.mode("overwrite").option("overwriteSchema", True).saveAsTable(tabela)
spark.sql(f"COMMENT ON TABLE {tabela} IS 'Dados brutos das séries SGS do BCB, carregados do volume landing'")

# COMMAND ----------

display(spark.sql(f"SELECT serie_codigo, count(*) AS registros FROM {tabela} GROUP BY serie_codigo ORDER BY 1"))
