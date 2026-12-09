"""Páginas do painel. Cada função recebe o recorte ativo (filtros) e o tema, e desenha uma página.

Distribuição da informação:
- Visão geral: o retrato do último mês (4 números) e as 3 respostas em uma frase cada,
  com link para a página que aprofunda; dois gráficos de contexto.
- Uma página por pergunta: pergunta -> resposta curta -> gráficos -> dados (recolhidos).
- Complemento (ICMS) e bastidores (dados e método) separados das perguntas.
"""
from __future__ import annotations

from collections.abc import Callable

import pandas as pd
import streamlit as st

from pipeline import config
from . import charts
from .data import COMPOSICAO, FONTES, ICMS_GASOLINA, fmt_brl, fmt_mes, fmt_num, fmt_pct
from .recorte import JANELA_CORR, Recorte
from .theme import Tema
from .ui import (cabecalho, cartao, destaque, grafico, hero, legenda_faixas, lista_partes, secao,
                 tabela)


def _delta_brl(a: float, b: float) -> str:
    d = a - b
    return f"{'+' if d >= 0 else '-'}R$ {fmt_num(abs(d))}"


def _spark(r: Recorte, col: str, n: int = 24) -> list[float]:
    return r.s[col].dropna().tail(n).round(3).tolist()


def _ver_dados(titulo: str):
    return st.expander(f"Ver dados · {titulo}", icon=":material/table:")


def visao_geral(recorte: Callable[[str | None], Recorte], t: Tema, paginas: dict) -> None:
    """A região é escolhida aqui (e só aqui): `recorte(regiao)` monta os números do escopo."""
    topo = st.container()
    rotulo, filtro = st.columns([3, 1], gap="medium", vertical_alignment="bottom")
    with filtro:
        regiao = st.selectbox("Região", ["Brasil", *config.REGIOES], key="regiao",
                              persist_state="session",
                              help="Os números desta página passam a ser a média simples das UFs "
                                   "da região. As outras páginas mostram sempre o Brasil.")
    r = recorte(None if regiao == "Brasil" else regiao)
    b = r.base
    with topo:
        hero(f"ANP · série histórica · {fmt_mes(b.painel['mes'].min())} a "
             f"{fmt_mes(b.painel['mes'].max())}",
             "Gasolina e etanol no Brasil",
             f"{fmt_num(b.meta['linhas_brutas'] / 1e6, 1)} milhões de coletas de preço em postos das "
             f"27 UFs: quando o etanol compensa, quanto a gasolina subiu de verdade e se ela "
             f"acompanha o dólar.")
    with rotulo:
        secao(f"Retrato de {r.fim_txt} · {r.escopo}")
    ant = f"vs {fmt_mes(r.anterior['mes'])}"
    a = r.atual
    k = st.columns(4, gap="small")
    k[0].metric("Gasolina", fmt_brl(a["gasolina"]), _delta_brl(a["gasolina"], r.anterior["gasolina"]),
                delta_color="inverse", delta_description=ant, chart_data=_spark(r, "gasolina"),
                border=True, help=f"Gasolina comum: preço médio do litro ({r.escopo}, média simples das UFs). "
                                  "Minigráfico: últimos 24 meses.")
    k[1].metric("Etanol", fmt_brl(a["etanol"]), _delta_brl(a["etanol"], r.anterior["etanol"]),
                delta_color="inverse", delta_description=ant, chart_data=_spark(r, "etanol"),
                border=True, help=f"Etanol hidratado: preço médio do litro ({r.escopo}). Minigráfico: últimos 24 meses.")
    k[2].metric("Paridade", fmt_num(a["paridade"]),
                "etanol compensa" if a["paridade"] < config.LIMIAR_PARIDADE else "gasolina compensa",
                delta_color="off", delta_arrow="off", chart_data=_spark(r, "paridade"), border=True,
                help="Preço do etanol ÷ preço da gasolina. Abaixo de 0,70 o etanol rende mais por real "
                     "gasto (ele rende ~70% da gasolina).")
    k[3].metric("Etanol compensa em", f"{r.compensa_ref} de {r.n_ufs}",
                fmt_pct(r.compensa_ref / r.n_ufs, 0), delta_color="off", delta_arrow="off",
                delta_description="das UFs", chart_data=_spark(r, "ufs_compensa"), chart_type="bar",
                border=True, help="Minigráfico: número de UFs com paridade abaixo de 0,70, mês a mês.")

    secao(f"O que o período mostra · {r.inicio_txt} a {r.fim_txt} · {r.escopo}")
    c = st.columns(3, gap="small")
    with c[0]:
        destaque("etanol", t.etanol, fmt_pct(r.pct_uf_mes),
                 "das combinações UF × mês tiveram etanol mais vantajoso que a gasolina.",
                 f"Mais vezes em {r.top3}.", paginas["etanol"], "Onde e quando o etanol compensa")
    with c[1]:
        destaque("inflacao", t.destaque, fmt_pct(r.var_real, sinal=True),
                 "foi a alta real da gasolina, já descontada a inflação.",
                 f"Nominal {fmt_pct(r.var_nom, sinal=True)} · IPCA {fmt_pct(r.ipca_acum, sinal=True)}.",
                 paginas["inflacao"], "Gasolina × inflação")
    with c[2]:
        recente = (f" Nos últimos {JANELA_CORR} meses: {fmt_num(r.cm_ultima)}."
                   if r.cm_ultima is not None else "")
        destaque("dolar", t.dolar, fmt_num(r.corr),
                 f"de correlação entre dólar e gasolina ({r.forca} e {r.sentido}).",
                 f"No curto prazo ela oscila.{recente}", paginas["dolar"], "Gasolina × dólar")

    secao("Os preços no período")
    with cartao("precos", f"Preço médio do litro na bomba · {r.escopo}",
                "Média simples das UFs, em reais da época. Clique na legenda para isolar uma série."):
        grafico(charts.precos_no_tempo(r.s, t), "g_precos",
                "Linhas mensais do preço médio da gasolina e do etanol")
        if r.s["gasolina"].isna().any():
            st.caption("A lacuna em 2020 é set/2020, mês sem dados publicados pela ANP.")
    with cartao("halteres", f"Gasolina e etanol por UF · {r.fim_txt}",
                "Cada haste liga o etanol (embaixo) à gasolina (em cima), da gasolina mais cara à mais "
                "barata. Haste curta = preços próximos = a gasolina tende a compensar."):
        grafico(charts.halteres_uf(r.mes_df, t), "g_halteres",
                "Preço da gasolina e do etanol por UF no último mês")


def etanol(r: Recorte, t: Tema) -> None:
    cabecalho("Pergunta 1 de 3", "Em quais UFs e meses o etanol compensa?",
              f"Em {r.fim_txt}, o etanol compensa em <b>{r.compensa_ref} de {r.n_ufs} UFs</b>. "
              f"No período, compensou em <b>{fmt_pct(r.pct_uf_mes)}</b> das combinações UF × mês, "
              f"com mais frequência em {r.top3}"
              + (f"; <b>{r.ufs_nunca} UFs</b> nunca tiveram um mês favorável." if r.ufs_nunca else "."))
    st.caption("Regra prática: o etanol rende ~70% da gasolina por litro. Se custar menos de 70% do "
               "preço da gasolina (paridade abaixo de 0,70), compensa abastecer com etanol.")

    c1, c2 = st.columns([1, 1.3], gap="small")
    with c1, cartao("q1-uf", "Paridade por UF", "Abaixo de 0,70, o etanol compensa."):
        vis = st.segmented_control("Visão", ["Último mês", "Período todo"], default="Último mês",
                                   required=True, key="q1_visao", label_visibility="collapsed")
        if vis == "Último mês":
            st.caption(f"Paridade em {r.fim_txt}, a partir da linha de 0,70.")
            grafico(charts.paridade_por_uf(r.mes_df, t), "g_par_uf",
                    "Barras da paridade etanol/gasolina por UF a partir da linha de 0,70")
        else:
            st.caption("% dos meses do período em que a paridade ficou abaixo de 0,70.")
            grafico(charts.ranking_compensa(r.pf, t, n=None), "g_rank",
                    "Ranking das UFs pelo percentual de meses em que o etanol compensou")
    with c2:
        with cartao("q1-tempo", f"Paridade ao longo do tempo · {r.escopo}",
                    "A faixa clara marca a zona em que o etanol compensa. Para ver uma UF "
                    "específica, use o mapa de calor abaixo."):
            grafico(charts.paridade_no_tempo(r.s, t), "g_par_tempo",
                    "Linha mensal da paridade etanol/gasolina com faixa abaixo de 0,70")
        por = "UF" if r.regiao else "região"
        chave = "uf" if r.regiao else "regiao"
        with cartao("q1-resumo", f"Resumo por {por}",
                    f"Preços e paridade de {r.fim_txt}, da menor para a maior paridade."):
            ult = r.mes_df.groupby(chave)[["gasolina", "etanol", "paridade"]].mean()
            hist = r.pf.groupby(chave)["etanol_compensa"].mean().rename("meses_compensa") * 100
            resumo = ult.join(hist).reset_index().sort_values("paridade")
            st.dataframe(
                resumo.style.format({"gasolina": "R$ {:.2f}", "etanol": "R$ {:.2f}",
                                     "paridade": "{:.2f}"}, decimal=",", thousands="."),
                hide_index=True, height=min(38 + 35 * len(resumo), 560),
                column_config={
                    chave: st.column_config.Column(por.capitalize()),
                    "gasolina": st.column_config.Column("Gasolina"),
                    "etanol": st.column_config.Column("Etanol"),
                    "paridade": st.column_config.Column("Paridade"),
                    "meses_compensa": st.column_config.ProgressColumn(
                        "Etanol compensou", format="%.0f%%", min_value=0, max_value=100,
                        help="% dos meses do período com paridade abaixo de 0,70."),
                })

    with cartao("q1-mapa", "Quando cada UF teve etanol vantajoso",
                "Cada célula é uma UF em um mês. Azul: o etanol compensa; laranja: a gasolina "
                "compensa. O tom mostra a margem: quanto mais longe de 0,70, mais forte a cor. "
                "UFs agrupadas por região."):
        legenda_faixas(charts.faixas_paridade(t), [(t.neutro, "sem dados (ex.: set/2020)")])
        grafico(charts.mapa_calor_paridade(r.pf, t), "g_heat",
                "Mapa de calor da paridade por UF e mês em seis faixas: três azuis em que o etanol "
                "compensa e três laranja em que a gasolina compensa")

    with _ver_dados("paridade por UF e mês"):
        tab = r.pf[["mes", "regiao", "uf", "gasolina", "etanol", "paridade", "etanol_compensa"]].copy()
        tab["mes"] = tab["mes"].map(fmt_mes)
        tab["etanol_compensa"] = tab["etanol_compensa"].map({True: "sim", False: "não"})
        tabela(tab, {"gasolina": "R$ {:.2f}", "etanol": "R$ {:.2f}", "paridade": "{:.3f}"},
               {"mes": "Mês", "regiao": "Região", "uf": "UF", "gasolina": "Gasolina",
                "etanol": "Etanol", "paridade": "Paridade", "etanol_compensa": "Etanol compensa?"},
               altura=400)


def inflacao(r: Recorte, t: Tema) -> None:
    pico, pico_real = r.pico, r.pico_real
    picos = (f"O pico, nominal e real, foi em <b>{fmt_mes(pico['mes'])}</b>."
             if pico["mes"] == pico_real["mes"] else
             f"O pico nominal foi em <b>{fmt_mes(pico['mes'])}</b>; o real, em "
             f"<b>{fmt_mes(pico_real['mes'])}</b>.")
    cabecalho("Pergunta 2 de 3", "A gasolina subiu de verdade ou só acompanhou a inflação?",
              f"De {r.inicio_txt} a {r.fim_txt}, a gasolina subiu <b>{fmt_pct(r.var_nom, sinal=True)}</b> "
              f"em reais correntes, com a inflação (IPCA) em {fmt_pct(r.ipca_acum, sinal=True)}. "
              f"Descontada a inflação, a alta real é de <b>{fmt_pct(r.var_real, sinal=True)}</b>. {picos}")

    c1, c2 = st.columns(2, gap="small")
    with c1, cartao("q2-real", f"Preço nominal × real · {r.escopo}",
                    f"Real = corrigido pelo IPCA para reais de {r.fim_txt} (\"quanto custaria hoje\"). "
                    "As linhas se encontram no último mês por definição.", altura="stretch"):
        grafico(charts.nominal_x_real(r.s, t), "g_real", "Preço nominal e real da gasolina")
    with c2, cartao("q2-ipca", "Gasolina × IPCA, mesma base",
                    "As duas séries partem de 100. Gasolina acima do IPCA = subiu mais que a "
                    "inflação até aquele mês.", altura="stretch"):
        grafico(charts.gasolina_x_ipca(r.s, t), "g_ipca", "Índice base 100 da gasolina e do IPCA")
    st.caption("Limite: o IPCA é nacional; não há deflator por UF.")

    with _ver_dados("nominal, real e IPCA por mês"):
        tab = r.s[["mes", "gasolina", "gasolina_real", "indice"]].dropna().copy()
        tab["mes"] = tab["mes"].map(fmt_mes)
        tabela(tab, {"gasolina": "R$ {:.2f}", "gasolina_real": "R$ {:.2f}", "indice": "{:.1f}"},
               {"mes": "Mês", "gasolina": "Nominal", "gasolina_real": f"Real (R$ de {r.fim_txt})",
                "indice": "IPCA (índice)"}, altura=400)


def dolar(r: Recorte, t: Tema) -> None:
    cm = r.cm
    faixa = (f" Em janelas de {JANELA_CORR} meses, ela variou de <b>{fmt_num(cm.min())}</b> a "
             f"<b>{fmt_num(cm.max())}</b>: no curto prazo, estoques, política de preços da Petrobras, "
             f"ICMS e margens pesam mais que o câmbio.") if cm.notna().any() else ""
    cabecalho("Pergunta 3 de 3", "O preço na bomba acompanha o dólar?",
              f"No período, a correlação mensal entre dólar e gasolina é <b>{fmt_num(r.corr)}</b> "
              f"({r.forca} e {r.sentido}).{faixa} Correlação não prova causa.")

    with cartao("q3-idx", "Gasolina × dólar, mesma base",
                f"Os dois indexados a 100 em {r.inicio_txt}, em um único eixo: compara a variação "
                "sem inventar escala."):
        grafico(charts.gasolina_x_dolar_indice(r.s, t), "g_dolar_idx",
                "Índice base 100 da gasolina e do dólar")
    c1, c2 = st.columns(2, gap="small")
    with c1, cartao("q3-disp", "Cada ponto é um mês",
                    "A cor indica o ano (escala à direita) · linha cinza = tendência linear.",
                    altura="stretch"):
        grafico(charts.dispersao_dolar(r.s, t), "g_disp", "Dispersão dólar versus gasolina por mês")
    with c2, cartao("q3-corr", f"Correlação móvel de {JANELA_CORR} meses",
                    f"Cada ponto mede a correlação nos {JANELA_CORR} meses anteriores. "
                    "Acima de 0 = dólar e gasolina andaram juntos.", altura="stretch"):
        grafico(charts.correlacao_movel_fig(r.s, cm, JANELA_CORR, t), "g_corr",
                "Linha da correlação móvel entre dólar e gasolina")

    with _ver_dados("dólar e gasolina por mês"):
        tab = r.s[["mes", "gasolina", "dolar"]].assign(corr=cm).dropna(subset=["gasolina"]).copy()
        tab["mes"] = tab["mes"].map(fmt_mes)
        tabela(tab, {"gasolina": "R$ {:.2f}", "dolar": "R$ {:.2f}", "corr": "{:.2f}"},
               {"mes": "Mês", "gasolina": "Gasolina", "dolar": "Dólar",
                "corr": f"Correlação {JANELA_CORR}m"}, altura=400)


def _conclusao(chave: str, cor: str, numero: str, descoberta: str, indica: str, decisao: str) -> None:
    with st.container(border=True, key=f"card-conc-{chave}", height="stretch"):
        st.html(f'<div class="story conclusao"><span class="barra" style="background:{cor}"></span>'
                f'<div class="num">{numero}</div><div class="txt">{descoberta}</div>'
                f'<span class="rot">O que indica</span><p>{indica}</p>'
                f'<span class="rot decisao">Decisão ou oportunidade</span><p>{decisao}</p></div>')


def conclusoes(r: Recorte, t: Tema) -> None:
    cabecalho("Etapa 5", "Três descobertas e o que fazer com elas",
              lede=f"O que a análise de {r.inicio_txt} a {r.fim_txt} mostra, o que isso indica e que "
                   f"decisão ou oportunidade sugere. Os números seguem o período da barra lateral.")
    por_reg = r.pf.groupby("regiao")["etanol_compensa"].mean().sort_values(ascending=False)
    alto, baixo = por_reg.index[0], por_reg.index[-1]
    nunca = f" {r.ufs_nunca} UFs nunca tiveram um mês favorável." if r.ufs_nunca else ""
    cm = r.cm.dropna()
    faixa = (f" Em janelas de {JANELA_CORR} meses ela foi de {fmt_num(cm.min())} a "
             f"{fmt_num(cm.max())}." if len(cm) else "")

    c = st.columns(3, gap="small")
    with c[0]:
        _conclusao(
            "etanol", t.etanol, fmt_pct(r.pct_uf_mes),
            f"das combinações UF × mês tiveram etanol mais vantajoso. Lideram {r.top3}.{nunca}",
            f"A vantagem depende mais da UF do que do mês: o etanol compensou em "
            f"{fmt_pct(por_reg[alto], 0)} dos meses no {alto} e em {fmt_pct(por_reg[baixo], 0)} no "
            f"{baixo}. Ela acompanha a produção de cana e o custo do frete.",
            "Consumidores e frotas podem usar a regra dos 70% por UF e conferir a paridade todo mês "
            "nas UFs do topo do ranking; nas demais, a gasolina é a escolha padrão. Postos e "
            "distribuidoras dessas UFs podem concentrar campanhas de etanol nos meses de paridade baixa.")
    with c[1]:
        _conclusao(
            "inflacao", t.destaque, fmt_pct(r.var_real, sinal=True),
            f"foi a alta real da gasolina: {fmt_pct(r.var_nom, sinal=True)} em reais correntes contra "
            f"{fmt_pct(r.ipca_acum, sinal=True)} de IPCA.",
            f"No longo prazo, a gasolina andou perto da inflação. O que pesou no bolso foram os "
            f"choques, como o pico real de {fmt_mes(r.pico_real['mes'])}.",
            "Orçamentos de transporte e frete podem ser corrigidos pelo IPCA no longo prazo, mas "
            "precisam de uma reserva para picos de curto prazo como esse.")
    with c[2]:
        _conclusao(
            "dolar", t.dolar, fmt_num(r.corr),
            f"de correlação mensal entre dólar e gasolina ({r.forca} e {r.sentido}).",
            f"O câmbio acompanha o preço na bomba no longo prazo, mas o repasse não é imediato.{faixa} "
            "Correlação não prova causa.",
            "Usar o dólar como sinal de tendência no planejamento anual de custos com combustível, "
            "e não como previsão do preço do mês seguinte.")


def icms(r: Recorte, t: Tema) -> None:
    total = COMPOSICAO["rs_litro"].sum()
    icms_part = COMPOSICAO.loc[COMPOSICAO["componente"] == "ICMS", "participacao"].iloc[0]
    cabecalho("Complemento", "Do que é feito o preço da gasolina?",
              f"O ICMS é <b>{fmt_brl(1.57)} por litro</b> desde jan/2026, cerca de "
              f"<b>{fmt_pct(icms_part, 0)}</b> do preço na bomba. Como é um valor fixo por litro "
              f"desde 2023 e mudou poucas vezes, ele explica o <b>nível</b> do preço, não a "
              f"variação mês a mês.")

    with cartao("icms-comp", f"Composição do litro · {fmt_brl(total)}",
                "Preço médio de referência da semana de 08 a 14/11/2026."):
        g, lista = st.columns([1, 1.1], gap="large", vertical_alignment="center")
        with g:
            grafico(charts.composicao_pizza(COMPOSICAO, t), "g_comp",
                    "Gráfico de pizza com a composição do preço da gasolina")
        with lista:
            lista_partes([(t.composicao[i], c.componente, fmt_brl(c.rs_litro), fmt_pct(c.participacao))
                          for i, c in enumerate(COMPOSICAO.itertuples())],
                         ("Preço na bomba", fmt_brl(total), "100%"))
        st.caption("Fonte: Petrobras, com base em dados da ANP e do Cepea/USP. É uma referência de "
                   "nível, não uma série: a ANP não publica a composição por UF ao longo do tempo.")

    c1, c2 = st.columns([1.3, 1], gap="small")
    with c1, cartao("icms-hist", "ICMS da gasolina", "Valor fixo por litro, igual em todo o Brasil.",
                         altura="stretch"):
        tabela(ICMS_GASOLINA, {"icms_rs_litro": "R$ {:.2f}"},
               {"vigencia": "Vigência", "icms_rs_litro": "ICMS (R$/L)", "norma": "Norma"})
    with c2, cartao("icms-regra", "Por que o ICMS não entra como série",
                    "Regime monofásico desde 2023.", altura="stretch"):
        st.markdown(
            "- **Antes de 2023**, o ICMS era um percentual diferente em cada UF.\n"
            "- **Desde jun/2023** (LC 192/2022 e Convênio ICMS 15/2023), é um valor fixo por "
            "litro, igual em todas as UFs, reajustado poucas vezes (tabela ao lado).\n"
            "- Por isso ele explica o **nível** do preço, não a variação mês a mês, e não entra "
            "como uma 4ª pergunta.\n"
            "- Já aprovado: R$ 1,64 a partir de fev/2027 (Convênios ICMS 127 e 128/2026), fora "
            "do recorte.")



def dados(r: Recorte, t: Tema) -> None:
    b, q = r.base, r.base.qualidade
    cabecalho("Etapas 1 e 2", "De onde vêm os dados e como foram tratados",
              lede=f"Dos {b.meta['arquivos']} CSVs da ANP (~1,4 GB) a uma camada analítica de poucos "
                   f"KB: o painel abre em segundos e não toca nos arquivos brutos.")

    nome_anp, link_anp = FONTES["anp"]
    c1, c2 = st.columns([1.15, 1], gap="small")
    with c1, cartao("base", "A base", f'<a href="{link_anp}" target="_blank">{nome_anp}</a>',
                    altura="stretch"):
        st.markdown(
            f"Levantamento semanal de preços que a ANP faz em postos de todo o país: cada linha é "
            f"o preço de um produto em um posto numa data, com UF, município, bandeira e CNPJ. "
            f"Usamos {b.meta['arquivos']} arquivos (19 semestrais e 4 mensais), de "
            f"{fmt_mes(b.painel['mes'].min())} a {fmt_mes(b.painel['mes'].max())}.\n\n"
            f"**Apoio para cruzar:** [{FONTES['ipca'][0]}]({FONTES['ipca'][1]}) e "
            f"[{FONTES['dolar'][0]}]({FONTES['dolar'][1]}).\n\n"
            f"**Acesso:** `python -m pipeline.build --download` baixa tudo da ANP e processa; o "
            f"notebook faz o mesmo na primeira célula de dados.")
    with c2, cartao("objetivo", "O que investigamos",
                    "O preço na bomba acompanha a paridade, a inflação e o dólar?", altura="stretch"):
        st.markdown(
            "1. Em quais UFs e meses o **etanol compensa** (paridade abaixo de 0,70)?\n"
            "2. A gasolina **subiu de verdade** ou só acompanhou a inflação (IPCA)?\n"
            "3. O preço na bomba **acompanha o dólar**?")

    etapas = [
        (":material/cloud_download:", "Extração",
         f"{b.meta['arquivos']} CSVs da ANP (16 colunas cada), baixados para a pasta database."),
        (":material/fact_check:", "Verificação",
         "Linhas, colunas, nulos, duplicados, preços, datas e UFs, arquivo a arquivo."),
        (":material/filter_alt:", "Filtro",
         "Fica só gasolina comum e etanol hidratado; saem as linhas vazias."),
        (":material/cleaning_services:", "Limpeza",
         "Preço com vírgula vira número e data vira datetime; sai preço vazio ou zero."),
        (":material/stacks:", "Agregação",
         "Média mensal por UF e produto, em parquets de poucos KB, + IPCA e dólar mensais."),
    ]
    cols = st.columns(len(etapas), gap="small")
    for i, (c, (icone, titulo, texto)) in enumerate(zip(cols, etapas), start=1):
        with c, st.container(border=True, height="stretch", key=f"card-etapa-{i}"):
            st.markdown(f"{icone} **{i} · {titulo}**")
            st.caption(texto)

    secao("Funil dos registros")
    removidos = q["vazias"].sum() + q["outros_produtos"].sum() + q["duplicadas"].sum() + q["invalidos"].sum()
    m = st.columns(4, gap="small")
    m[0].metric("Registros brutos", fmt_num(q["linhas_brutas"].sum(), 0), border=True,
                height="stretch")
    m[1].metric("Removidos", fmt_num(removidos, 0), "vazios e outros produtos", delta_color="off",
                delta_arrow="off", border=True, height="stretch",
                help="Linhas vazias, produtos fora do escopo, duplicados e preços ou datas inválidos. "
                     "O detalhe está na tabela de verificações abaixo.")
    m[2].metric("Usados na análise", fmt_num(q["validas"].sum(), 0),
                fmt_pct(q["validas"].sum() / q["linhas_brutas"].sum(), 0) + " do bruto",
                delta_color="off", delta_arrow="off", border=True, height="stretch")
    m[3].metric("Linhas agregadas", fmt_num(len(b.mensal), 0), "mês × UF × produto",
                delta_color="off", delta_arrow="off", border=True, height="stretch",
                help="Depois da média mensal por UF e produto: é isso que o painel lê.")

    secao("Verificações de qualidade")
    meses_todos = pd.date_range(b.painel["mes"].min(), b.painel["mes"].max(), freq="MS")
    sem_dados = [fmt_mes(m) for m in meses_todos.difference(pd.DatetimeIndex(b.painel["mes"].unique()))]
    colunas = sorted(q["colunas"].unique())
    verif = pd.DataFrame([
        ("Colunas e formato", f"{colunas[0]} colunas em todos os {len(q)} arquivos"
         if len(colunas) == 1 else f"{colunas} colunas (formatos diferentes)",
         "Nenhuma: o formato é o mesmo nos 10 anos"),
        ("Linhas totalmente vazias", f"{fmt_num(q['vazias'].sum(), 0)} linhas",
         "Removidas (estão no arquivo do 1º sem/2025)"),
        ("Nulos nas colunas usadas", f"{fmt_num(q['nulos'].sum(), 0)} fora das linhas vazias",
         "Nenhuma: problema não encontrado"),
        ("Duplicados (posto, produto e data)", f"{fmt_num(q['duplicadas'].sum(), 0)} registros",
         "Nenhuma: problema não encontrado"),
        ("Preço ≤ 0 ou data inválida", f"{fmt_num(q['invalidos'].sum(), 0)} registros",
         "Regra mantida no código para cargas futuras"),
        ("Produtos fora do escopo", f"{fmt_num(q['outros_produtos'].sum(), 0)} registros",
         "Removidos: fica só gasolina comum e etanol hidratado"),
        ("UFs presentes", f"{int(q['ufs'].min())} em todos os arquivos", "Nenhuma: as 27 UFs estão na base"),
        ("Meses sem coleta", ", ".join(sem_dados) or "nenhum",
         "Mantidos como lacuna nos gráficos (sem interpolar)"),
    ], columns=["verificacao", "resultado", "acao"])
    with cartao("verificacoes", "O que foi checado e o que foi feito",
                "Quando o problema não existe, a verificação fica registrada mesmo assim."):
        st.dataframe(verif, hide_index=True, column_config={
            "verificacao": st.column_config.TextColumn("Verificação", width=270),
            "resultado": st.column_config.TextColumn("Resultado", width=260),
            "acao": st.column_config.TextColumn("O que foi feito", width="large")})

    secao("Cobertura e qualidade")
    mensal_f = b.mensal[(b.mensal["mes"] >= r.pf["mes"].min()) & (b.mensal["mes"] <= r.mes_ref)]
    if r.regiao:
        mensal_f = mensal_f[mensal_f["regiao"] == r.regiao]
    with cartao("cobertura", f"Coletas por mês · {r.escopo}",
                "De 2020 em diante a ANP coleta menos postos por mês (~35 mil contra ~45 mil em "
                "2018–2019); a média por UF continua comparável."):
        grafico(charts.cobertura_coletas(mensal_f, t), "g_cob", "Coletas mensais por produto")

    with cartao("qualidade", "Qualidade por arquivo",
                    "Quanto de cada CSV da ANP (semestral ou mensal) foi aproveitado."):
        nome = q["arquivo"].str.replace(r"^(serie-historica|etanol-gasolina)-|\.csv$", "", regex=True)
        st.dataframe(
            q.assign(arquivo=nome, aproveitamento=q["validas"] / q["linhas_brutas"] * 100),
            hide_index=True, height=420,
            column_config={
                "arquivo": st.column_config.TextColumn("Arquivo", width=96),
                "colunas": None, "nulos": None, "ufs": None,
                "linhas_brutas": st.column_config.NumberColumn("Brutas", format="localized"),
                "vazias": st.column_config.NumberColumn("Vazias", format="localized"),
                "outros_produtos": st.column_config.NumberColumn("Outros produtos", format="localized"),
                "duplicadas": st.column_config.NumberColumn("Duplicadas", format="localized"),
                "invalidos": st.column_config.NumberColumn("Inválidos", format="localized"),
                "validas": st.column_config.NumberColumn("Usadas", format="localized"),
                "aproveitamento": st.column_config.ProgressColumn(
                    "Aproveitamento", format="%.0f%%", min_value=0, max_value=100),
            })
    c1, c2 = st.columns([1.2, 1], gap="small")
    with c1:
        with cartao("limites", "Limites a declarar", altura="stretch"):
            st.markdown(
                "- Recorte jan/2017 a out/2026; **set/2020 sem dados** publicados pela ANP.\n"
                "- UF = média simples das coletas; Brasil e regiões = média simples das UFs.\n"
                "- **IPCA nacional** (não há deflator por UF).\n"
                "- Só **gasolina comum**; a aditivada foi excluída.\n"
                "- Correlação **não implica causalidade**.\n"
                "- ICMS e composição são referências, não séries da ANP.")
    with c2:
        with cartao("baixar", "Baixar os dados do recorte",
                    "Paridade por UF e mês, no padrão brasileiro (; e vírgula decimal).",
                    altura="stretch"):
            csv = r.pf.assign(mes=r.pf["mes"].dt.strftime("%Y-%m")).to_csv(
                sep=";", decimal=",", index=False).encode("utf-8-sig")
            st.download_button("Baixar CSV", csv, "anp_paridade_uf_mes.csv", "text/csv",
                               icon=":material/download:", type="primary")
            st.caption(f"Base processada em {b.meta['gerado_em'].replace('T', ' ')} · "
                       f"IPCA até {b.meta['ipca_ate']} · dólar até {b.meta['dolar_ate']}.")
