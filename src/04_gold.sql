-- Databricks notebook source
-- MAGIC %md
-- MAGIC # 04 - Gold (SQL)
-- MAGIC Tabelas analíticas para responder: como Selic e IPCA evoluíram e que tendências aparecem?
-- MAGIC Parâmetro: `catalog`.

-- COMMAND ----------

USE CATALOG IDENTIFIER(:catalog);

-- COMMAND ----------

CREATE OR REPLACE TABLE gold.indicadores_mensais
COMMENT 'Selic e IPCA por mês: Selic média e de fim de mês, IPCA do mês, IPCA acumulado em 12 meses e juro real aproximado'
AS
WITH selic AS (
  SELECT date_trunc('MONTH', data_referencia)::DATE AS mes,
         round(avg(valor), 4)                       AS selic_media_aa,
         max_by(valor, data_referencia)             AS selic_fim_mes_aa
  FROM silver.indicadores
  WHERE indicador = 'SELIC'
  GROUP BY 1
),
ipca AS (
  SELECT date_trunc('MONTH', data_referencia)::DATE AS mes,
         valor                                      AS ipca_mes
  FROM silver.indicadores
  WHERE indicador = 'IPCA'
),
base AS (
  SELECT s.mes, s.selic_media_aa, s.selic_fim_mes_aa, i.ipca_mes,
         CASE WHEN count(i.ipca_mes) OVER w12 = 12
              THEN round((exp(sum(ln(1 + i.ipca_mes / 100)) OVER w12) - 1) * 100, 4) END AS ipca_12m
  FROM selic s
  LEFT JOIN ipca i USING (mes)
  WINDOW w12 AS (ORDER BY s.mes ROWS BETWEEN 11 PRECEDING AND CURRENT ROW)
)
SELECT *, round(selic_fim_mes_aa - ipca_12m, 4) AS juro_real_aprox_aa
FROM base;

-- COMMAND ----------

ALTER TABLE gold.indicadores_mensais ALTER COLUMN mes                COMMENT 'Primeiro dia do mês de referência';
ALTER TABLE gold.indicadores_mensais ALTER COLUMN selic_media_aa     COMMENT 'Média da Selic meta no mês (% a.a.)';
ALTER TABLE gold.indicadores_mensais ALTER COLUMN selic_fim_mes_aa   COMMENT 'Selic meta no último dia do mês (% a.a.)';
ALTER TABLE gold.indicadores_mensais ALTER COLUMN ipca_mes           COMMENT 'IPCA do mês (% a.m.)';
ALTER TABLE gold.indicadores_mensais ALTER COLUMN ipca_12m           COMMENT 'IPCA acumulado nos últimos 12 meses (%); nulo sem 12 meses de histórico';
ALTER TABLE gold.indicadores_mensais ALTER COLUMN juro_real_aprox_aa COMMENT 'Selic de fim de mês menos IPCA 12 meses (p.p., aproximação)';

-- COMMAND ----------

CREATE OR REPLACE TABLE gold.indicadores_anuais
COMMENT 'Resumo anual: Selic média, Selic no fim do ano, IPCA acumulado no ano e juro real aproximado'
AS
SELECT year(mes)                                                     AS ano,
       round(avg(selic_media_aa), 4)                                 AS selic_media_aa,
       max_by(selic_fim_mes_aa, mes)                                 AS selic_fim_ano_aa,
       round((exp(sum(ln(1 + ipca_mes / 100))) - 1) * 100, 4)       AS ipca_acumulado_ano,
       round(max_by(selic_fim_mes_aa, mes) - (exp(sum(ln(1 + ipca_mes / 100))) - 1) * 100, 4) AS juro_real_aprox_aa
FROM gold.indicadores_mensais
GROUP BY year(mes);

-- COMMAND ----------

ALTER TABLE gold.indicadores_anuais ALTER COLUMN ano                COMMENT 'Ano de referência';
ALTER TABLE gold.indicadores_anuais ALTER COLUMN selic_media_aa     COMMENT 'Média anual da Selic meta (% a.a.)';
ALTER TABLE gold.indicadores_anuais ALTER COLUMN selic_fim_ano_aa   COMMENT 'Selic meta no fim do ano (% a.a.)';
ALTER TABLE gold.indicadores_anuais ALTER COLUMN ipca_acumulado_ano COMMENT 'IPCA acumulado no ano (%)';
ALTER TABLE gold.indicadores_anuais ALTER COLUMN juro_real_aprox_aa COMMENT 'Selic de fim de ano menos IPCA do ano (p.p., aproximação)';

-- COMMAND ----------

SELECT * FROM gold.indicadores_anuais ORDER BY ano;
