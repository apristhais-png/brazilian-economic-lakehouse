# Databricks notebook source
# MAGIC %md
# MAGIC # 01 - Extração (API SGS do Banco Central)
# MAGIC Baixa as séries informadas para o período informado e salva o JSON bruto no volume `landing`.
# MAGIC Em seguida confere os dados extraídos (status, quantidade, campos e período).
# MAGIC
# MAGIC Endpoint: `https://api.bcb.gov.br/dados/serie/bcdata.sgs.{codigo}/dados?formato=json&dataInicial=dd/MM/aaaa&dataFinal=dd/MM/aaaa`

# COMMAND ----------

dbutils.widgets.text("catalog", "economic_lakehouse", "Catálogo")
dbutils.widgets.text("series", "432,433", "Códigos SGS (separados por vírgula)")
dbutils.widgets.text("data_inicial", "01/01/2020", "Data inicial (dd/MM/aaaa)")
dbutils.widgets.text("data_final", "31/12/2025", "Data final (dd/MM/aaaa)")

catalog = dbutils.widgets.get("catalog")
series = [s.strip() for s in dbutils.widgets.get("series").split(",") if s.strip()]
data_inicial = dbutils.widgets.get("data_inicial")
data_final = dbutils.widgets.get("data_final")
landing = f"/Volumes/{catalog}/bronze/landing"

# COMMAND ----------

import json
from datetime import datetime
import requests

URL = "https://api.bcb.gov.br/dados/serie/bcdata.sgs.{codigo}/dados"
# A API recusa (HTTP 403) algumas requisições sem User-Agent/Accept.
HEADERS = {"User-Agent": "Mozilla/5.0", "Accept": "application/json"}


def extrair(codigo: str) -> list:
    params = {"formato": "json", "dataInicial": data_inicial, "dataFinal": data_final}
    resp = requests.get(URL.format(codigo=codigo), params=params, headers=HEADERS, timeout=60)
    resp.raise_for_status()
    return resp.json()


def conferir(codigo: str, dados: list) -> dict:
    """Conferência dos dados extraídos: falha se algo estiver errado."""
    assert isinstance(dados, list) and len(dados) > 0, f"Série {codigo}: nenhum registro retornado"
    assert all({"data", "valor"} <= set(r) for r in dados), f"Série {codigo}: registro sem 'data' ou 'valor'"
    datas = [datetime.strptime(r["data"], "%d/%m/%Y") for r in dados]
    ini, fim = datetime.strptime(data_inicial, "%d/%m/%Y"), datetime.strptime(data_final, "%d/%m/%Y")
    assert ini <= min(datas) and max(datas) <= fim, f"Série {codigo}: datas fora do período solicitado"
    return {"serie": codigo, "registros": len(dados),
            "primeira_data": min(datas).date().isoformat(), "ultima_data": max(datas).date().isoformat()}

# COMMAND ----------

conferencia = []
for codigo in series:
    dados = extrair(codigo)
    conferencia.append(conferir(codigo, dados))
    caminho = f"{landing}/sgs_{codigo}.json"
    with open(caminho, "w") as f:
        json.dump(dados, f)
    print(f"Série {codigo}: {len(dados)} registros salvos em {caminho}")

display(spark.createDataFrame(conferencia))
