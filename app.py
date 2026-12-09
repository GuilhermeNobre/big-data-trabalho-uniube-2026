"""Painel: Gasolina e etanol no Brasil — 10 anos de preços na bomba (ANP, 2017–2026).

Rodar:  streamlit run app.py
Dados:  python -m pipeline.build  (gera database/processed/ a partir de database/*.csv)

Estrutura: este arquivo monta a navegação (menu no topo), os filtros (barra lateral) e o
recorte ativo; cada página está em dashboard/paginas.py.
"""
from __future__ import annotations

import streamlit as st

from dashboard import paginas
from dashboard.data import FONTES, base_disponivel, carregar_base, fmt_mes
from dashboard.recorte import montar
from dashboard.theme import tema_atual
from dashboard.ui import aplicar_estilo, marca
from pipeline import config

st.set_page_config(page_icon="⛽", layout="wide", initial_sidebar_state="expanded")
t = tema_atual(st.context.theme.type)
aplicar_estilo(t)


@st.cache_data(show_spinner="Carregando a camada analítica…")
def base_em_cache():
    return carregar_base()


if not base_disponivel():
    st.title("Gasolina e etanol no Brasil")
    st.info("A camada analítica (`database/processed/`) ainda não foi gerada. "
            "Ela resume os ~1,4 GB de CSVs da ANP em alguns parquets de poucos KB.",
            icon=":material/database:")
    brutos = [config.RAW_DIR / n for n in config.fontes_anp()]
    if all(p.exists() for p in brutos):
        if st.button("Processar base agora (~15 s)", type="primary", icon=":material/play_arrow:"):
            from pipeline.build import executar
            with st.status("Processando os CSVs da ANP…", expanded=True) as status:
                executar(log=st.write)
                status.update(label="Base processada", state="complete")
            st.cache_data.clear()
            st.rerun()
    else:
        st.markdown("Os CSVs brutos não estão em `database/`. Baixe e processe pelo terminal:")
        st.code("python -m pipeline.build --download", language="bash")
    st.stop()

base = base_em_cache()


def _recorte(regiao: str | None = None): return montar(base, ini, fim, regiao)
def _visao_geral(): paginas.visao_geral(_recorte, t, PAGINAS)
def _etanol(): paginas.etanol(_recorte(), t)
def _inflacao(): paginas.inflacao(_recorte(), t)
def _dolar(): paginas.dolar(_recorte(), t)
def _conclusoes(): paginas.conclusoes(_recorte(), t)
def _icms(): paginas.icms(_recorte(), t)
def _dados(): paginas.dados(_recorte(), t)


PAGINAS = {
    "geral": st.Page(_visao_geral, title="Visão geral", icon=":material/dashboard:",
                     url_path="visao-geral", default=True),
    "etanol": st.Page(_etanol, title="Etanol × gasolina", icon=":material/local_gas_station:",
                      url_path="etanol"),
    "inflacao": st.Page(_inflacao, title="Inflação", icon=":material/trending_up:",
                        url_path="inflacao"),
    "dolar": st.Page(_dolar, title="Dólar", icon=":material/currency_exchange:", url_path="dolar"),
    "conclusoes": st.Page(_conclusoes, title="Conclusões", icon=":material/lightbulb:",
                          url_path="conclusoes"),
    "icms": st.Page(_icms, title="ICMS", icon=":material/receipt_long:", url_path="icms"),
    "dados": st.Page(_dados, title="Dados e método", icon=":material/dataset:", url_path="dados"),
}
pagina = st.navigation(list(PAGINAS.values()), position="top")
st.set_page_config(page_title=f"{pagina.title} · Gasolina e etanol no Brasil")

meses = sorted(base.painel["mes"].unique())
with st.sidebar:
    marca("⛽ Preços na bomba", f"ANP · {fmt_mes(meses[0])} a {fmt_mes(meses[-1])}")
    st.space("small")
    ini, fim = st.select_slider("Período", options=meses, value=(meses[0], meses[-1]),
                                format_func=fmt_mes, key="periodo")
    st.caption("O período vale para todas as páginas.")
    st.divider()
    st.caption("**Fontes** · " + " · ".join(f"[{nome}]({url})" for nome, url in FONTES.values())
               + " · Petrobras (composição do preço).")

if len({m for m in meses if ini <= m <= fim}) < 6:
    st.warning("Escolha um período de pelo menos 6 meses para as comparações fazerem sentido.",
               icon=":material/date_range:")
    st.stop()

pagina.run()
