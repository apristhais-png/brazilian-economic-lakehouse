"""Brazilian Economic Lakehouse — dashboard de Selic e IPCA.

Lê os CSVs exportados das tabelas Gold do Databricks (dashboard/exportar_gold.py).
Os dados são estáticos: refletem a data da exportação registrada em data/metadados.json.
"""

import json
import os
from pathlib import Path

import pandas as pd
import plotly.graph_objects as go
import streamlit as st

DATA_DIR = Path(os.environ.get("DASHBOARD_DATA_DIR", Path(__file__).parent / "data"))
VERDE, AZUL, VERMELHO, AMARELO, CINZA = "#34d399", "#60a5fa", "#f87171", "#fbbf24", "#94a3b8"
ARQUIVOS = ["gold_indicadores_mensais.csv", "gold_indicadores_anuais.csv", "contagens.csv", "qualidade.csv"]

st.set_page_config(page_title="Brazilian Economic Lakehouse", page_icon="📈", layout="wide")

st.markdown(
    """
<style>
.block-container {padding-top: 2rem; max-width: 1400px;}
.hero {background: linear-gradient(135deg, #0f1b33 0%, #0b1220 60%, #0d2a2a 100%);
       border: 1px solid #1e2a44; border-radius: 16px; padding: 1.4rem 1.8rem; margin-bottom: 1.2rem;}
.hero h1 {font-size: 1.9rem; margin: 0; color: #f8fafc;}
.hero p {color: #94a3b8; margin: .3rem 0 0 0;}
.badge {display:inline-block; font-size:.75rem; padding:.15rem .6rem; border-radius:999px; margin-right:.4rem;
        border:1px solid #1e3a5f; color:#93c5fd; background:#0f1e3a;}
.card {background: #111a2e; border: 1px solid #1e2a44; border-radius: 14px; padding: 1rem 1.2rem; height: 100%;}
.card .rotulo {color: #94a3b8; font-size: .82rem; text-transform: uppercase; letter-spacing: .04em;}
.card .valor {font-size: 2rem; font-weight: 700; margin-top: .2rem;}
.card .nota {color: #64748b; font-size: .8rem; margin-top: .2rem;}
.fluxo {display:flex; flex-wrap:wrap; align-items:center; gap:.5rem; margin:.5rem 0 1rem 0;}
.etapa {background:#111a2e; border:1px solid #1e2a44; border-radius:12px; padding:.8rem 1rem; min-width:170px; flex:1;}
.etapa b {display:block; margin-bottom:.2rem;}
.etapa span {color:#94a3b8; font-size:.8rem;}
.seta {color:#475569; font-size:1.3rem;}
</style>
""",
    unsafe_allow_html=True,
)


def num(valor, casas=2, sufixo=""):
    if pd.isna(valor):
        return "—"
    texto = f"{valor:,.{casas}f}".replace(",", "X").replace(".", ",").replace("X", ".")
    return texto + sufixo


def card(coluna, rotulo, valor, cor, nota=""):
    coluna.markdown(
        f'<div class="card"><div class="rotulo">{rotulo}</div>'
        f'<div class="valor" style="color:{cor}">{valor}</div><div class="nota">{nota}</div></div>',
        unsafe_allow_html=True,
    )


def estilo(fig, titulo, sufixo_y="%"):
    fig.update_layout(
        title=dict(text=titulo, font=dict(size=16)),
        template="plotly_dark",
        paper_bgcolor="rgba(0,0,0,0)",
        plot_bgcolor="rgba(0,0,0,0)",
        hovermode="x unified",
        legend=dict(orientation="h", yanchor="bottom", y=1.02, x=0),
        margin=dict(l=10, r=10, t=70, b=10),
        separators=",.",
        height=420,
    )
    fig.update_yaxes(gridcolor="#1e2a44", ticksuffix=sufixo_y, zerolinecolor="#334155")
    fig.update_xaxes(gridcolor="#1e2a44")
    return fig


@st.cache_data
def carregar():
    mensal = pd.read_csv(DATA_DIR / ARQUIVOS[0], parse_dates=["mes"])
    anual = pd.read_csv(DATA_DIR / ARQUIVOS[1])
    contagens = pd.read_csv(DATA_DIR / ARQUIVOS[2])
    qualidade = pd.read_csv(DATA_DIR / ARQUIVOS[3])
    meta_path = DATA_DIR / "metadados.json"
    meta = json.loads(meta_path.read_text(encoding="utf-8")) if meta_path.exists() else {}
    return mensal.sort_values("mes"), anual.sort_values("ano"), contagens, qualidade, meta


faltando = [a for a in ARQUIVOS if not (DATA_DIR / a).exists()]
if faltando:
    st.error(
        "Os dados exportados das tabelas Gold não foram encontrados em `dashboard/data/`: "
        + ", ".join(faltando)
        + ". Gere-os com `python dashboard/exportar_gold.py` (veja o README)."
    )
    st.stop()

mensal, anual, contagens, qualidade, meta = carregar()
extraido = meta.get("extraido_em_utc", "não informada")

# ---------------------------------------------------------------- filtros
st.sidebar.markdown("## Filtros")
ano_min, ano_max = int(mensal["mes"].dt.year.min()), int(mensal["mes"].dt.year.max())
anos = st.sidebar.slider("Anos", ano_min, ano_max, (ano_min, ano_max))
meses_disp = mensal.loc[mensal["mes"].dt.year.between(*anos), "mes"].dt.strftime("%m/%Y").tolist()
periodo = st.sidebar.select_slider("Período (mês inicial e final)", options=meses_disp, value=(meses_disp[0], meses_disp[-1]))
inicio, fim = (pd.to_datetime(p, format="%m/%Y") for p in periodo)

m = mensal[mensal["mes"].between(inicio, fim)].copy()
a = anual[anual["ano"].between(inicio.year, fim.year)].copy()

st.sidebar.markdown("---")
st.sidebar.markdown(
    f"**Fonte:** Banco Central do Brasil — SGS (séries 432 e 433)  \n"
    f"**Camada:** Gold (Databricks)  \n"
    f"**Exportação dos dados:** {extraido}"
)
st.sidebar.caption("Dados históricos estáticos, exportados das tabelas Gold. Não são atualizados em tempo real.")

# ---------------------------------------------------------------- cabeçalho
st.markdown(
    f"""
<div class="hero">
  <span class="badge">Banco Central do Brasil · SGS</span><span class="badge">Lakehouse Medalhão</span>
  <span class="badge">Exportado em {extraido}</span>
  <h1>Brazilian Economic Lakehouse</h1>
  <p>Evolução da taxa de juros (Selic) e da inflação (IPCA) no Brasil · {inicio:%m/%Y} a {fim:%m/%Y}</p>
</div>
""",
    unsafe_allow_html=True,
)

ultimo = m.iloc[-1]
ipca12_validos = m.dropna(subset=["ipca_12m"])
ult_ipca = ipca12_validos.iloc[-1] if not ipca12_validos.empty else None
silver = contagens.loc[contagens["tabela"] == "silver.indicadores", "registros"]

c1, c2, c3, c4 = st.columns(4)
card(c1, "Selic no fim do período", num(ultimo["selic_fim_mes_aa"], sufixo="%"), VERDE, f"% a.a. · {ultimo['mes']:%m/%Y}")
card(c2, "IPCA em 12 meses", num(ult_ipca["ipca_12m"] if ult_ipca is not None else None, sufixo="%"), AZUL,
     f"acumulado até {ult_ipca['mes']:%m/%Y}" if ult_ipca is not None else "requer 12 meses de histórico")
card(c3, "Juro real aproximado", num(ult_ipca["juro_real_aprox_aa"] if ult_ipca is not None else None, sufixo=" p.p."),
     VERDE if ult_ipca is not None and ult_ipca["juro_real_aprox_aa"] >= 0 else VERMELHO, "Selic fim do mês − IPCA 12 meses")
card(c4, "Registros na Silver", num(silver.iloc[0] if not silver.empty else None, 0), "#f8fafc", "observações de Selic e IPCA")
st.write("")

abas = st.tabs(["Visão geral", "Selic", "Inflação", "Juro real", "Comparativo anual", "Dados", "Arquitetura e qualidade", "Fonte"])

# ---------------------------------------------------------------- visão geral
with abas[0]:
    fig = go.Figure()
    fig.add_scatter(x=m["mes"], y=m["selic_fim_mes_aa"], name="Selic (fim do mês, % a.a.)", line=dict(color=VERDE, width=3))
    fig.add_scatter(x=m["mes"], y=m["ipca_12m"], name="IPCA 12 meses (%)", line=dict(color=AZUL, width=3))
    fig.add_scatter(x=m["mes"], y=m["juro_real_aprox_aa"], name="Juro real aprox. (p.p.)", line=dict(color=AMARELO, width=2, dash="dot"))
    st.plotly_chart(estilo(fig, "Selic, IPCA 12 meses e juro real aproximado"), width="stretch")
    st.markdown(
        "Leitura dos dados: juro real negativo em 2020–2021, pico do IPCA anual em 2021, ciclo de alta da Selic "
        "a partir de 2021 e juro real positivo e elevado de 2022 a 2025. Cálculos descritivos, sem relação de causa e efeito."
    )

# ---------------------------------------------------------------- selic
with abas[1]:
    fig = go.Figure()
    fig.add_scatter(x=m["mes"], y=m["selic_media_aa"], name="Selic média do mês", line=dict(color=VERDE, width=3),
                    fill="tozeroy", fillcolor="rgba(52,211,153,0.10)")
    fig.add_scatter(x=m["mes"], y=m["selic_fim_mes_aa"], name="Selic no fim do mês", line=dict(color=AZUL, width=2, shape="hv"))
    st.plotly_chart(estilo(fig, "Evolução mensal da Selic meta (% a.a.)"), width="stretch")
    col1, col2, col3 = st.columns(3)
    col1.metric("Mínima no período", num(m["selic_fim_mes_aa"].min(), sufixo="%"))
    col2.metric("Máxima no período", num(m["selic_fim_mes_aa"].max(), sufixo="%"))
    col3.metric("Variação no período", num(m["selic_fim_mes_aa"].iloc[-1] - m["selic_fim_mes_aa"].iloc[0], sufixo=" p.p."))

# ---------------------------------------------------------------- inflação
with abas[2]:
    fig = go.Figure()
    fig.add_bar(x=m["mes"], y=m["ipca_mes"], name="IPCA do mês (% a.m.)",
                marker_color=[VERMELHO if v < 0 else AZUL for v in m["ipca_mes"].fillna(0)])
    fig.add_scatter(x=m["mes"], y=m["ipca_12m"], name="IPCA 12 meses (%)", line=dict(color=AMARELO, width=3), yaxis="y2")
    fig.update_layout(yaxis2=dict(overlaying="y", side="right", ticksuffix="%", showgrid=False))
    st.plotly_chart(estilo(fig, "Inflação mensal e acumulada em 12 meses"), width="stretch")
    fig = go.Figure(go.Bar(x=a["ano"].astype(str), y=a["ipca_acumulado_ano"], marker_color=AZUL,
                           text=[num(v, sufixo="%") for v in a["ipca_acumulado_ano"]], textposition="outside", name="IPCA no ano"))
    st.plotly_chart(estilo(fig, "IPCA acumulado no ano"), width="stretch")

# ---------------------------------------------------------------- juro real
with abas[3]:
    jr = m.dropna(subset=["juro_real_aprox_aa"])
    fig = go.Figure(go.Bar(x=jr["mes"], y=jr["juro_real_aprox_aa"], name="Juro real aprox. (p.p.)",
                           marker_color=[VERDE if v >= 0 else VERMELHO for v in jr["juro_real_aprox_aa"]]))
    st.plotly_chart(estilo(fig, "Juro real aproximado mensal (Selic fim do mês − IPCA 12 meses)", " p.p."), width="stretch")
    fig = go.Figure(go.Bar(x=a["ano"].astype(str), y=a["juro_real_aprox_aa"], name="Juro real anual",
                           marker_color=[VERDE if v >= 0 else VERMELHO for v in a["juro_real_aprox_aa"]],
                           text=[num(v, sufixo=" p.p.") for v in a["juro_real_aprox_aa"]], textposition="outside"))
    st.plotly_chart(estilo(fig, "Juro real aproximado anual (Selic fim do ano − IPCA do ano)", " p.p."), width="stretch")
    st.caption("Diferença simples, não a equação de Fisher. Indicador de tendência, não taxa real exata.")

# ---------------------------------------------------------------- comparativo anual
with abas[4]:
    fig = go.Figure()
    fig.add_bar(x=a["ano"].astype(str), y=a["selic_fim_ano_aa"], name="Selic fim do ano (% a.a.)", marker_color=VERDE)
    fig.add_bar(x=a["ano"].astype(str), y=a["selic_media_aa"], name="Selic média (% a.a.)", marker_color="#0f766e")
    fig.add_bar(x=a["ano"].astype(str), y=a["ipca_acumulado_ano"], name="IPCA no ano (%)", marker_color=AZUL)
    fig.update_layout(barmode="group")
    st.plotly_chart(estilo(fig, "Selic × IPCA por ano"), width="stretch")
    st.caption("Valores anuais da tabela gold.indicadores_anuais (ano completo), filtrados pelo intervalo de anos.")

# ---------------------------------------------------------------- dados
with abas[5]:
    st.subheader("gold.indicadores_mensais")
    tabela_m = m.assign(mes=m["mes"].dt.strftime("%Y-%m"))
    st.dataframe(tabela_m, width="stretch", hide_index=True)
    st.download_button("Baixar dados mensais (CSV)", tabela_m.to_csv(index=False).encode("utf-8"),
                       "gold_indicadores_mensais.csv", "text/csv")
    st.subheader("gold.indicadores_anuais")
    st.dataframe(a, width="stretch", hide_index=True)
    st.download_button("Baixar dados anuais (CSV)", a.to_csv(index=False).encode("utf-8"),
                       "gold_indicadores_anuais.csv", "text/csv")

# ---------------------------------------------------------------- arquitetura e qualidade
with abas[6]:
    reg = dict(zip(contagens["tabela"], contagens["registros"]))
    etapas = [
        ("API SGS · BCB", "séries 432 (Selic) e 433 (IPCA)", AZUL),
        ("Landing", "volume bronze.landing · JSON bruto", CINZA),
        ("Bronze", f"bronze.sgs_series · {num(reg.get('bronze.sgs_series'), 0)} registros", "#fb923c"),
        ("Silver", f"silver.indicadores · {num(reg.get('silver.indicadores'), 0)} registros", "#e2e8f0"),
        ("Gold", f"mensal {num(reg.get('gold.indicadores_mensais'), 0)} · anual {num(reg.get('gold.indicadores_anuais'), 0)}", AMARELO),
    ]
    html = '<div class="fluxo">' + '<div class="seta">→</div>'.join(
        f'<div class="etapa"><b style="color:{cor}">{nome}</b><span>{desc}</span></div>' for nome, desc, cor in etapas
    ) + "</div>"
    st.subheader("Arquitetura Medalhão")
    st.markdown(html, unsafe_allow_html=True)
    st.caption("Databricks Free Edition (serverless) · Delta Lake · Unity Catalog · Job orquestrado por Databricks Asset Bundles.")

    st.subheader("Qualidade dos dados (Silver)")
    descricoes = {
        "DQ1_completude": "indicador, data e valor preenchidos",
        "DQ2_unicidade": "uma observação por série e data",
        "DQ3_faixa_valida": "Selic 0–50% a.a.; IPCA −5 a 5% a.m.",
    }
    NOMES_DQ = {"DQ1_completude": "DQ1 · Completude", "DQ2_unicidade": "DQ2 · Unicidade", "DQ3_faixa_valida": "DQ3 · Faixa válida"}
    cols = st.columns(len(qualidade))
    for col, (_, linha) in zip(cols, qualidade.iterrows()):
        falhas = int(linha["registros_com_falha"])
        card(col, NOMES_DQ.get(linha["regra"], linha["regra"]), "Aprovada" if falhas == 0 else "Reprovada",
             VERDE if falhas == 0 else VERMELHO, f"{falhas} registros com falha · {descricoes.get(linha['regra'], '')}")
    st.caption(f"Verificação executada sobre silver.indicadores na exportação de {extraido}.")

# ---------------------------------------------------------------- fonte
with abas[7]:
    st.subheader("Fonte oficial: Banco Central do Brasil")
    st.markdown(
        """
Sistema Gerenciador de Séries Temporais (SGS), API pública do Banco Central do Brasil.

| Série | Indicador | Periodicidade | Unidade |
|---|---|---|---|
| 432 | Selic meta definida pelo Copom | diária | % a.a. |
| 433 | IPCA (variação mensal) | mensal | % a.m. |

Endpoint: `https://api.bcb.gov.br/dados/serie/bcdata.sgs.{codigo}/dados?formato=json`

- Portal: [dadosabertos.bcb.gov.br](https://dadosabertos.bcb.gov.br/)
- Repositório do projeto: [brazilian-economic-lakehouse](https://github.com/apristhais-png/brazilian-economic-lakehouse)
"""
    )
    st.info(
        f"Os dados deste painel foram exportados das tabelas Gold do Databricks em **{extraido}** "
        "com `dashboard/exportar_gold.py`. O painel não consulta a API nem o Databricks em tempo real."
    )
