# Contrato da Silver e regras de Data Quality

## Contrato — `silver.indicadores`

| Coluna | Tipo | Nulo | Descrição |
|---|---|---|---|
| serie_codigo | INT | não | Código SGS (432 = Selic, 433 = IPCA) |
| indicador | STRING | não | SELIC ou IPCA |
| unidade | STRING | não | `% a.a.` (Selic) ou `% a.m.` (IPCA) |
| data_referencia | DATE | não | Data da observação (origem: `dd/MM/yyyy`) |
| valor | DECIMAL(10,4) | não | Valor do indicador |
| data_ingestao | TIMESTAMP | não | Momento da carga na Bronze |

Grão: uma linha por `serie_codigo` + `data_referencia`. O contrato é aplicado em `src/03_silver.py` (DDL com tipos, `NOT NULL` e comentários).

## Regras de Data Quality

Implementadas em `src/03_silver.py`. Se qualquer regra encontrar registros com falha, o notebook falha e a Silver não é sobrescrita.

| Regra | Descrição | Critério de falha |
|---|---|---|
| DQ1 — Completude | `indicador`, `data_referencia` e `valor` preenchidos após a conversão de tipos | qualquer nulo (inclui data/valor inválidos e série desconhecida) |
| DQ2 — Unicidade | uma observação por série e data | qualquer par (`serie_codigo`, `data_referencia`) repetido |
| DQ3 — Faixa válida | Selic entre 0 e 50 % a.a.; IPCA entre -5 e 5 % a.m. | qualquer valor fora da faixa |
