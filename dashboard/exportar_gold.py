"""Exporta as tabelas Gold (e as contagens/verificações de qualidade) do Databricks para CSV.

Uso (na raiz do repositório, com o Databricks CLI autenticado via OAuth):

    pip install databricks-sdk
    python dashboard/exportar_gold.py

Opções: --host (padrão: lido de databricks.yml), --profile, --catalog, --warehouse-id.
A autenticação usa o perfil/OAuth do Databricks CLI; nenhuma credencial é gravada.
"""

import argparse
import csv
import json
import re
import time
from datetime import datetime, timezone
from pathlib import Path

from databricks.sdk import WorkspaceClient
from databricks.sdk.service.sql import StatementState

RAIZ = Path(__file__).resolve().parents[1]
DESTINO = Path(__file__).resolve().parent / "data"

CONSULTAS = {
    "gold_indicadores_mensais": "SELECT * FROM {c}.gold.indicadores_mensais ORDER BY mes",
    "gold_indicadores_anuais": "SELECT * FROM {c}.gold.indicadores_anuais ORDER BY ano",
    "contagens": """
        SELECT 'Bronze' AS camada, 'bronze.sgs_series' AS tabela, count(*) AS registros FROM {c}.bronze.sgs_series
        UNION ALL SELECT 'Silver', 'silver.indicadores', count(*) FROM {c}.silver.indicadores
        UNION ALL SELECT 'Gold', 'gold.indicadores_mensais', count(*) FROM {c}.gold.indicadores_mensais
        UNION ALL SELECT 'Gold', 'gold.indicadores_anuais', count(*) FROM {c}.gold.indicadores_anuais""",
    "qualidade": """
        SELECT 'DQ1_completude' AS regra, count_if(indicador IS NULL OR data_referencia IS NULL OR valor IS NULL) AS registros_com_falha
          FROM {c}.silver.indicadores
        UNION ALL SELECT 'DQ2_unicidade', count(*) - count(DISTINCT serie_codigo, data_referencia)
          FROM {c}.silver.indicadores
        UNION ALL SELECT 'DQ3_faixa_valida', count_if((indicador = 'SELIC' AND valor NOT BETWEEN 0 AND 50)
                                                   OR (indicador = 'IPCA' AND valor NOT BETWEEN -5 AND 5))
          FROM {c}.silver.indicadores""",
}


def host_do_bundle() -> str | None:
    texto = (RAIZ / "databricks.yml").read_text(encoding="utf-8")
    achado = re.search(r"host:\s*(\S+)", texto)
    return achado.group(1) if achado else None


def executar(w: WorkspaceClient, warehouse_id: str, sql: str):
    resp = w.statement_execution.execute_statement(warehouse_id=warehouse_id, statement=sql, wait_timeout="50s")
    while resp.status.state in (StatementState.PENDING, StatementState.RUNNING):
        time.sleep(3)
        resp = w.statement_execution.get_statement(resp.statement_id)
    if resp.status.state != StatementState.SUCCEEDED:
        raise RuntimeError(f"Consulta falhou: {resp.status.error.message if resp.status.error else resp.status.state}")
    colunas = [c.name for c in resp.manifest.schema.columns]
    linhas = (resp.result.data_array or []) if resp.result else []
    return colunas, linhas


def main() -> None:
    p = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    p.add_argument("--host", default=host_do_bundle())
    p.add_argument("--profile")
    p.add_argument("--catalog", default="economic_lakehouse")
    p.add_argument("--warehouse-id")
    a = p.parse_args()

    w = WorkspaceClient(profile=a.profile) if a.profile else WorkspaceClient(host=a.host)
    warehouse_id = a.warehouse_id or next(iter(w.warehouses.list())).id

    DESTINO.mkdir(exist_ok=True)
    resumo = {}
    for nome, sql in CONSULTAS.items():
        colunas, linhas = executar(w, warehouse_id, sql.format(c=a.catalog))
        with open(DESTINO / f"{nome}.csv", "w", newline="", encoding="utf-8") as f:
            escritor = csv.writer(f)
            escritor.writerow(colunas)
            escritor.writerows(linhas)
        resumo[nome] = len(linhas)
        print(f"{nome}.csv: {len(linhas)} linhas")

    metadados = {
        "extraido_em_utc": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "origem": f"Databricks Unity Catalog, catálogo {a.catalog}",
        "script": "dashboard/exportar_gold.py",
        "linhas_por_arquivo": resumo,
    }
    (DESTINO / "metadados.json").write_text(json.dumps(metadados, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"Exportação concluída em {metadados['extraido_em_utc']}")


if __name__ == "__main__":
    main()
