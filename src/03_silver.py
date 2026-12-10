# Databricks notebook source
# MAGIC %md
# MAGIC # 03 - Silver
# MAGIC Aplica o contrato da tabela `silver.indicadores` (schema, tipos e comentários), converte os tipos
# MAGIC e executa as três regras de Data Quality (documentadas em `docs/contrato_e_qualidade.md`).
# MAGIC Se qualquer regra falhar, o notebook falha e a Silver não é sobrescrita.

# COMMAND ----------

dbutils.widgets.text("catalog", "economic_lakehouse", "Catálogo")
catalog = dbutils.widgets.get("catalog")
bronze = f"{catalog}.bronze.sgs_series"
silver = f"{catalog}.silver.indicadores"

# COMMAND ----------

# Contrato da tabela Silver
spark.sql(f"""
CREATE TABLE IF NOT EXISTS {silver} (
  serie_codigo    INT           NOT NULL COMMENT 'Código da série no SGS do BCB (432 = Selic, 433 = IPCA)',
  indicador       STRING        NOT NULL COMMENT 'Nome do indicador: SELIC ou IPCA',
  unidade         STRING        NOT NULL COMMENT 'Unidade do valor: % a.a. (Selic) ou % a.m. (IPCA)',
  data_referencia DATE          NOT NULL COMMENT 'Data de referência da observação',
  valor           DECIMAL(10,4) NOT NULL COMMENT 'Valor do indicador na unidade informada',
  data_ingestao   TIMESTAMP     NOT NULL COMMENT 'Momento da carga na camada Bronze'
)
COMMENT 'Selic meta (série 432, diária) e IPCA (série 433, mensal), tipados e validados'
""")

# COMMAND ----------

from pyspark.sql import functions as F

INDICADORES = {432: ("SELIC", "% a.a."), 433: ("IPCA", "% a.m.")}
mapa = F.create_map(*[x for k, (n, u) in INDICADORES.items() for x in (F.lit(k), F.struct(F.lit(n).alias("n"), F.lit(u).alias("u")))])

df = (
    spark.table(bronze)
    .withColumn("info", mapa[F.col("serie_codigo")])
    .select(
        "serie_codigo",
        F.col("info.n").alias("indicador"),
        F.col("info.u").alias("unidade"),
        # try_* devolve nulo em vez de erro (serverless usa ANSI); nulos são barrados pela DQ1.
        F.expr("to_date(try_to_timestamp(data, 'dd/MM/yyyy'))").alias("data_referencia"),
        F.expr("try_cast(valor AS DECIMAL(10,4))").alias("valor"),
        "data_ingestao",
    )
)

# COMMAND ----------

# MAGIC %md
# MAGIC ## Regras de Data Quality

# COMMAND ----------

regras = {
    # DQ1 - Completude: campos obrigatórios preenchidos após a conversão de tipos
    "DQ1_completude": df.filter(
        F.col("indicador").isNull() | F.col("data_referencia").isNull() | F.col("valor").isNull()
    ).count(),
    # DQ2 - Unicidade: uma observação por série e data
    "DQ2_unicidade": df.groupBy("serie_codigo", "data_referencia").count().filter("count > 1").count(),
    # DQ3 - Faixa válida: Selic entre 0 e 50 % a.a.; IPCA entre -5 e 5 % a.m.
    "DQ3_faixa_valida": df.filter(
        ((F.col("indicador") == "SELIC") & ~F.col("valor").between(0, 50))
        | ((F.col("indicador") == "IPCA") & ~F.col("valor").between(-5, 5))
    ).count(),
}

resultado = [(regra, falhas, "OK" if falhas == 0 else "FALHA") for regra, falhas in regras.items()]
display(spark.createDataFrame(resultado, "regra STRING, registros_com_falha LONG, status STRING"))

falhas = [r for r, n in regras.items() if n > 0]
if falhas:
    raise ValueError(f"Data Quality reprovada: {falhas}")

# COMMAND ----------

df.createOrReplaceTempView("silver_novo")
spark.sql(f"INSERT OVERWRITE TABLE {silver} SELECT * FROM silver_novo")
display(spark.sql(f"SELECT indicador, count(*) registros, min(data_referencia) inicio, max(data_referencia) fim FROM {silver} GROUP BY indicador"))
