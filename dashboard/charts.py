"""Construtores de gráficos (Plotly). Cada função recebe dados já recortados + tema.

Convenções aplicadas em todos:
- linhas de 2px, marcadores >= 8px com anel de 2px na cor da superfície;
- grid em hairline sólida, sem eixo duplo (medidas de escalas diferentes -> base 100);
- rótulos diretos só no fim da série / no extremo; o resto fica no tooltip e na tabela;
- texto sempre em tinta de texto, nunca na cor da série.
"""
from __future__ import annotations

import numpy as np
import pandas as pd
import plotly.graph_objects as go

from pipeline.config import LIMIAR_PARIDADE, REGIOES
from .data import fmt_brl, fmt_mes, fmt_num, fmt_pct
from .theme import Tema, eixo_tempo, layout_base

NOMES = {"gasolina": "Gasolina comum", "etanol": "Etanol hidratado"}


def _cor(t: Tema, produto: str) -> str:
    return t.gasolina if produto == "gasolina" else t.etanol


def _ultimo(s: pd.DataFrame, col: str) -> pd.Series:
    return s.loc[s[col].last_valid_index()]


def _rotulo_fim(fig: go.Figure, t: Tema, x, y, texto: str, cor: str, yshift: int = 0) -> None:
    """Ponto final da série (na cor da série) + valor em tinta de texto à direita."""
    fig.add_scatter(x=[x], y=[y], mode="markers", showlegend=False, hoverinfo="skip",
                    marker=dict(size=9, color=cor, line=dict(width=2, color=t.surface)))
    fig.add_annotation(x=x, y=y, text=texto, showarrow=False, xanchor="left", xshift=8,
                       yshift=yshift, font=dict(color=t.texto, size=12))


def _faixa_tempo(fig: go.Figure, meses: pd.Series) -> None:
    fig.update_xaxes(range=[meses.min() - pd.Timedelta(days=10), meses.max() + pd.Timedelta(days=10)])


def _linha_ref(fig: go.Figure, t: Tema, valor: float, texto: str, eixo: str = "y",
               posicao: str = "top left") -> None:
    kw = dict(line=dict(color=t.texto_sec, width=1), annotation_text=texto,
              annotation_position=posicao, annotation_font=dict(color=t.texto_sec, size=11))
    if eixo == "y":
        fig.add_hline(y=valor, **kw)
    else:
        fig.add_vline(x=valor, **kw)


def precos_no_tempo(s: pd.DataFrame, t: Tema) -> go.Figure:
    fig = go.Figure(layout=layout_base(t, 400, hovermode="x unified",
                                       margin=dict(l=8, r=72, t=36, b=8)))
    fig.update_xaxes(**eixo_tempo(t), hoverformat="%m/%Y")
    fig.update_yaxes(title_text="R$ por litro", tickprefix="R$ ", tickformat=".2f")
    for prod in ("gasolina", "etanol"):
        fig.add_scatter(x=s["mes"], y=s[prod], name=NOMES[prod], mode="lines",
                        line=dict(color=_cor(t, prod), width=2, shape="linear"),
                        connectgaps=False, hovertemplate="R$ %{y:.2f}")
        u = _ultimo(s, prod)
        _rotulo_fim(fig, t, u["mes"], u[prod], fmt_brl(u[prod]), _cor(t, prod))
    pico = s.loc[s["gasolina"].idxmax()]
    fig.add_annotation(x=pico["mes"], y=pico["gasolina"], ax=0, ay=-28, showarrow=True,
                       arrowcolor=t.eixo, arrowwidth=1, arrowhead=0,
                       text=f"pico: {fmt_brl(pico['gasolina'])} ({fmt_mes(pico['mes'])})",
                       font=dict(color=t.texto_sec, size=11))
    _faixa_tempo(fig, s["mes"])
    return fig


def halteres_uf(mes_df: pd.DataFrame, t: Tema) -> go.Figure:
    """Gasolina e etanol por UF no mês: um 'haltere' vertical por UF, da gasolina mais cara à mais barata."""
    d = mes_df.sort_values("gasolina", ascending=False)
    fig = go.Figure(layout=layout_base(t, 400, margin=dict(l=8, r=8, t=36, b=8)))
    fig.update_xaxes(showgrid=False, showline=True, tickfont=dict(color=t.texto, size=11),
                     categoryorder="array", categoryarray=d["uf"].tolist())
    fig.update_yaxes(tickprefix="R$ ", tickformat=".2f", title_text="R$ por litro")
    xs, ys = [], []
    for _, r in d.iterrows():
        xs += [r["uf"], r["uf"], None]
        ys += [r["etanol"], r["gasolina"], None]
    fig.add_scatter(x=xs, y=ys, mode="lines", line=dict(color=t.contexto, width=2),
                    hoverinfo="skip", showlegend=False)
    for prod in ("gasolina", "etanol"):
        fig.add_scatter(
            x=d["uf"], y=d[prod], mode="markers", name=NOMES[prod],
            marker=dict(size=11, color=_cor(t, prod), line=dict(width=2, color=t.surface)),
            customdata=np.c_[d["regiao"], d["paridade"]],
            hovertemplate=(f"<b>R$ %{{y:.2f}}</b> · {NOMES[prod]}<br>%{{x}} · %{{customdata[0]}}"
                           "<br>paridade %{customdata[1]:.2f}<extra></extra>"))
    return fig


def paridade_por_uf(mes_df: pd.DataFrame, t: Tema) -> go.Figure:
    """Barras divergentes a partir de 0,70: à esquerda o etanol compensa, à direita a gasolina."""
    d = mes_df.sort_values("paridade", ascending=False)
    altura = 22 * len(d) + 110
    fig = go.Figure(layout=layout_base(t, altura, bargap=0.28, barmode="overlay",
                                       margin=dict(l=8, r=40, t=36, b=28)))
    fig.update_yaxes(showgrid=False, tickfont=dict(color=t.texto, size=12))
    lo = min(d["paridade"].min(), LIMIAR_PARIDADE) - 0.04
    hi = max(d["paridade"].max(), LIMIAR_PARIDADE) + 0.05
    fig.update_xaxes(range=[lo, hi], tickformat=".2f", showgrid=True, side="top")
    for compensa, nome, cor in [(True, "Etanol compensa (< 0,70)", t.etanol),
                                (False, "Gasolina compensa (≥ 0,70)", t.gasolina)]:
        g = d[d["etanol_compensa"] == compensa]
        if g.empty:
            continue
        fig.add_bar(
            y=g["uf"], x=g["paridade"] - LIMIAR_PARIDADE, base=LIMIAR_PARIDADE, orientation="h",
            name=nome, marker=dict(color=cor, cornerradius=4),
            text=g["paridade"].map(lambda v: fmt_num(v, 2)), textposition="outside",
            textfont=dict(color=t.texto_sec, size=11), cliponaxis=False,
            customdata=np.c_[g["regiao"], g["etanol"], g["gasolina"]],
            hovertemplate=("<b>%{text}</b> · %{y} (%{customdata[0]})"
                           "<br>etanol R$ %{customdata[1]:.2f} · gasolina R$ %{customdata[2]:.2f}"
                           "<extra></extra>"))
    fig.update_yaxes(categoryorder="array", categoryarray=d["uf"].tolist())
    _linha_ref(fig, t, LIMIAR_PARIDADE, "0,70", eixo="x", posicao="bottom")
    return fig


def ranking_compensa(painel_f: pd.DataFrame, t: Tema, n: int | None = 10) -> go.Figure:
    """Barras ranqueadas (uma cor): % dos meses do período em que o etanol compensou."""
    r = (painel_f.groupby(["uf", "regiao"])["etanol_compensa"].mean().reset_index()
                 .sort_values("etanol_compensa", ascending=False))
    if n:
        r = r.head(n)
    fig = go.Figure(layout=layout_base(t, 22 * len(r) + 110, bargap=0.3,
                                       margin=dict(l=8, r=48, t=36, b=28)))
    fig.update_yaxes(showgrid=False, autorange="reversed", tickfont=dict(color=t.texto, size=12))
    fig.update_xaxes(range=[0, 1], tickformat=".0%", showgrid=True, showline=False, side="top")
    fig.add_bar(y=r["uf"], x=r["etanol_compensa"], orientation="h", showlegend=False,
                marker=dict(color=t.etanol, cornerradius=4),
                text=r["etanol_compensa"].map(lambda v: fmt_pct(v, 0)), textposition="outside",
                textfont=dict(color=t.texto_sec, size=11), cliponaxis=False,
                customdata=r["regiao"],
                hovertemplate="<b>%{text}</b> dos meses · %{y} (%{customdata})<extra></extra>")
    return fig


CORTES_PARIDADE = [0.60, 0.65, 0.70, 0.75, 0.80]
ROTULOS_FAIXA = ["abaixo de 0,60", "0,60 a 0,65", "0,65 a 0,70",
                 "0,70 a 0,75", "0,75 a 0,80", "0,80 ou mais"]


def faixas_paridade(t: Tema) -> dict[str, list[tuple[str, str]]]:
    """Cores e rótulos das faixas, para a legenda desenhada fora do gráfico."""
    return {"Etanol compensa": list(zip(t.div_etanol, ROTULOS_FAIXA[:3])),
            "Gasolina compensa": list(zip(t.div_gasolina, ROTULOS_FAIXA[3:]))}


def mapa_calor_paridade(painel_f: pd.DataFrame, t: Tema) -> go.Figure:
    """UF × mês em 6 faixas de paridade: azul = etanol compensa, laranja = gasolina compensa."""
    ordem = (painel_f.assign(r=painel_f["regiao"].map({r: i for i, r in enumerate(REGIOES)}))
                     .groupby(["r", "uf"])["paridade"].mean().reset_index()
                     .sort_values(["r", "paridade"], ascending=[True, True]))
    ufs = ordem["uf"].tolist()
    z = painel_f.pivot(index="uf", columns="mes", values="paridade").reindex(ufs)
    meses = pd.date_range(z.columns.min(), z.columns.max(), freq="MS")
    zv = z.reindex(columns=meses).to_numpy(dtype=float)

    faixa = np.where(np.isnan(zv), 6, np.digitize(np.nan_to_num(zv), CORTES_PARIDADE))
    cores = [*t.div_etanol, *t.div_gasolina, t.neutro]
    escala = []
    for i, cor in enumerate(cores):
        escala += [[i / len(cores), cor], [(i + 1) / len(cores), cor]]
    lado = np.where(zv < LIMIAR_PARIDADE, "etanol compensa", "gasolina compensa")
    hover = np.array([[f"{uf} · {fmt_mes(m)}<br>" +
                       ("sem dados" if np.isnan(v) else f"<b>paridade {fmt_num(v)}</b> · {lado[i, j]}")
                       for j, (m, v) in enumerate(zip(meses, zv[i]))]
                      for i, uf in enumerate(ufs)])

    altura = 18 * len(ufs) + 70
    fig = go.Figure(layout=layout_base(t, altura, margin=dict(l=8, r=96, t=10, b=8)))
    fig.add_heatmap(x=meses, y=ufs, z=faixa, colorscale=escala, zmin=-0.5, zmax=len(cores) - 0.5,
                    showscale=False, xgap=1, ygap=1, customdata=hover,
                    hovertemplate="%{customdata}<extra></extra>")
    fig.update_xaxes(**{**eixo_tempo(t), "showspikes": False, "showline": False})
    fig.update_yaxes(showgrid=False, autorange="reversed", tickfont=dict(size=11, color=t.texto))
    pos = 0
    for regiao in REGIOES:
        n = int((ordem["r"] == REGIOES.index(regiao)).sum())
        if n == 0:
            continue
        fig.add_annotation(x=1.0, xref="paper", xanchor="left", xshift=8, y=ufs[pos + n // 2],
                           text=regiao, showarrow=False, font=dict(color=t.texto_sec, size=11))
        if pos > 0:
            fig.add_hline(y=pos - 0.5, line=dict(color=t.surface, width=4))
        pos += n
    return fig


def paridade_no_tempo(s: pd.DataFrame, t: Tema) -> go.Figure:
    fig = go.Figure(layout=layout_base(t, 400, hovermode="x unified",
                                       margin=dict(l=8, r=60, t=36, b=8)))
    fig.update_xaxes(**eixo_tempo(t), hoverformat="%m/%Y")
    fig.update_yaxes(tickformat=".2f", title_text="etanol ÷ gasolina")
    lo = min(s["paridade"].min(), LIMIAR_PARIDADE) - 0.03
    hi = max(s["paridade"].max(), LIMIAR_PARIDADE) + 0.03
    fig.update_yaxes(range=[lo, hi])
    fig.add_hrect(y0=lo, y1=LIMIAR_PARIDADE, fillcolor=t.etanol, opacity=0.08, line_width=0,
                  annotation_text="zona em que o etanol compensa", annotation_position="bottom left",
                  annotation_font=dict(color=t.texto_sec, size=11))
    _linha_ref(fig, t, LIMIAR_PARIDADE, "")
    fig.add_scatter(x=s["mes"], y=s["paridade"], name="Paridade", mode="lines", showlegend=False,
                    line=dict(color=t.destaque, width=2), hovertemplate="paridade %{y:.2f}")
    u = _ultimo(s, "paridade")
    _rotulo_fim(fig, t, u["mes"], u["paridade"], fmt_num(u["paridade"]), t.destaque)
    _faixa_tempo(fig, s["mes"])
    return fig


def nominal_x_real(s: pd.DataFrame, t: Tema) -> go.Figure:
    ref = fmt_mes(s.loc[s["indice"].last_valid_index(), "mes"])
    fig = go.Figure(layout=layout_base(t, 380, hovermode="x unified",
                                       margin=dict(l=8, r=72, t=36, b=8)))
    fig.update_xaxes(**eixo_tempo(t), hoverformat="%m/%Y")
    fig.update_yaxes(title_text="R$ por litro", tickprefix="R$ ", tickformat=".2f")
    series = [("gasolina", "Nominal (R$ da época)", t.contexto),
              ("gasolina_real", f"Real (R$ de {ref})", t.gasolina)]
    for col, nome, cor in series:
        fig.add_scatter(x=s["mes"], y=s[col], name=nome, mode="lines",
                        line=dict(color=cor, width=2), hovertemplate="R$ %{y:.2f}")
    for col, nome, cor in series:
        p = s.loc[s[col].first_valid_index()]
        fig.add_scatter(x=[p["mes"]], y=[p[col]], mode="markers", showlegend=False, hoverinfo="skip",
                        marker=dict(size=9, color=cor, line=dict(width=2, color=t.surface)))
        fig.add_annotation(x=p["mes"], y=p[col], text=fmt_brl(p[col]), showarrow=False,
                           xanchor="left", xshift=8, yshift=14 if col == "gasolina_real" else -12,
                           font=dict(color=t.texto, size=12))
    u = _ultimo(s, "gasolina_real")
    _rotulo_fim(fig, t, u["mes"], u["gasolina_real"], fmt_brl(u["gasolina_real"]), t.gasolina)
    _faixa_tempo(fig, s["mes"])
    return fig


def gasolina_x_ipca(s: pd.DataFrame, t: Tema) -> go.Figure:
    from .data import indice_base100
    d = s.dropna(subset=["indice"]).copy()
    d["gas_idx"] = indice_base100(d["gasolina"])
    d["ipca_idx"] = indice_base100(d["indice"])
    fig = go.Figure(layout=layout_base(t, 380, hovermode="x unified",
                                       margin=dict(l=8, r=72, t=36, b=8)))
    fig.update_xaxes(**eixo_tempo(t), hoverformat="%m/%Y")
    fig.update_yaxes(title_text=f"índice (base 100 = {fmt_mes(d['mes'].iloc[0])})", tickformat=".0f")
    _linha_ref(fig, t, 100, "base 100", posicao="bottom right")
    for col, nome, cor in [("gas_idx", "Gasolina (nominal)", t.gasolina),
                           ("ipca_idx", "IPCA acumulado", t.destaque)]:
        fig.add_scatter(x=d["mes"], y=d[col], name=nome, mode="lines",
                        line=dict(color=cor, width=2), hovertemplate="%{y:.1f}")
        u = d.iloc[-1]
        _rotulo_fim(fig, t, u["mes"], u[col], fmt_pct(u[col] / 100 - 1, 0, sinal=True), cor)
    _faixa_tempo(fig, d["mes"])
    return fig


def gasolina_x_dolar_indice(s: pd.DataFrame, t: Tema) -> go.Figure:
    from .data import indice_base100
    d = s.dropna(subset=["dolar"]).copy()
    d["gas_idx"] = indice_base100(d["gasolina"])
    d["dol_idx"] = indice_base100(d["dolar"])
    fig = go.Figure(layout=layout_base(t, 380, hovermode="x unified",
                                       margin=dict(l=8, r=72, t=36, b=8)))
    fig.update_xaxes(**eixo_tempo(t), hoverformat="%m/%Y")
    fig.update_yaxes(title_text=f"índice (base 100 = {fmt_mes(d['mes'].iloc[0])})", tickformat=".0f")
    _linha_ref(fig, t, 100, "base 100", posicao="bottom right")
    for col, nome, cor in [("gas_idx", "Gasolina", t.gasolina), ("dol_idx", "Dólar", t.dolar)]:
        fig.add_scatter(x=d["mes"], y=d[col], name=nome, mode="lines",
                        line=dict(color=cor, width=2), hovertemplate="%{y:.1f}")
        u = _ultimo(d, col)
        _rotulo_fim(fig, t, u["mes"], u[col], fmt_pct(u[col] / 100 - 1, 0, sinal=True), cor)
    _faixa_tempo(fig, d["mes"])
    return fig


def dispersao_dolar(s: pd.DataFrame, t: Tema) -> go.Figure:
    from .data import tendencia
    d = s.dropna(subset=["dolar", "gasolina"])
    a, b = tendencia(d["dolar"], d["gasolina"])
    fig = go.Figure(layout=layout_base(t, 380, margin=dict(l=8, r=8, t=36, b=8)))
    fig.update_xaxes(title_text="dólar (R$, média do mês)", tickprefix="R$ ", tickformat=".2f",
                     showgrid=True)
    fig.update_yaxes(title_text="gasolina (R$/litro)", tickprefix="R$ ", tickformat=".2f")
    xs = np.linspace(d["dolar"].min(), d["dolar"].max(), 20)
    fig.add_scatter(x=xs, y=a * xs + b, mode="lines", name="Tendência linear",
                    line=dict(color=t.contexto, width=2), hoverinfo="skip")
    anos = d["mes"].dt.year
    escala = [[i / (len(t.div_gasolina) - 1), c] for i, c in enumerate(t.div_gasolina)]
    fig.add_scatter(
        x=d["dolar"], y=d["gasolina"], mode="markers", name="Meses",
        marker=dict(size=10, color=anos, colorscale=escala, line=dict(width=2, color=t.surface),
                    colorbar=dict(title=dict(text="ano", font=dict(color=t.texto_sec, size=11)),
                                  thickness=10, outlinewidth=0, len=0.8,
                                  tickfont=dict(color=t.texto_sec, size=11), tickformat="d")),
        customdata=d["mes_txt"],
        hovertemplate=("<b>%{customdata}</b><br>dólar R$ %{x:.2f}"
                       "<br>gasolina R$ %{y:.2f}<extra></extra>"))
    fig.update_layout(showlegend=False)
    return fig


def correlacao_movel_fig(s: pd.DataFrame, corr: pd.Series, janela: int, t: Tema) -> go.Figure:
    fig = go.Figure(layout=layout_base(t, 300, hovermode="x unified",
                                       margin=dict(l=8, r=60, t=36, b=8)))
    fig.update_xaxes(**eixo_tempo(t), hoverformat="%m/%Y")
    fig.update_yaxes(range=[-1.05, 1.05], tickvals=[-1, -0.5, 0, 0.5, 1], tickformat=".1f",
                     title_text=f"correlação ({janela} meses)")
    _linha_ref(fig, t, 0, "sem correlação", posicao="bottom left")
    fig.add_scatter(x=s["mes"], y=corr, mode="lines", name="Correlação móvel",
                    line=dict(color=t.dolar, width=2), hovertemplate="%{y:.2f}", showlegend=False)
    if corr.notna().any():
        i = corr.last_valid_index()
        _rotulo_fim(fig, t, s.loc[i, "mes"], corr[i], fmt_num(corr[i]), t.dolar)
    _faixa_tempo(fig, s["mes"])
    return fig


def composicao_pizza(comp: pd.DataFrame, t: Tema) -> go.Figure:
    """Pizza do litro: fatias na ordem da cadeia (refino -> tributos), a partir das 12h no
    sentido horário. Os nomes e valores ficam na lista ao lado, então a pizza não tem legenda."""
    cores = list(t.composicao[:len(comp)])
    fig = go.Figure(layout=layout_base(t, 360, margin=dict(l=8, r=8, t=8, b=8), showlegend=False))
    fig.add_pie(
        labels=comp["componente"], values=comp["rs_litro"], sort=False, direction="clockwise",
        marker=dict(colors=cores, line=dict(color=t.surface, width=2)),
        text=[fmt_pct(v, 0) if v >= 0.06 else "" for v in comp["participacao"]],
        textinfo="text", textposition="inside", insidetextorientation="horizontal",
        textfont=dict(size=14, color=list(t.rotulo_em_cor[:len(comp)])),
        customdata=comp["participacao"].map(lambda v: fmt_pct(v)),
        hovertemplate="<b>%{label}</b><br>R$ %{value:.2f} por litro · %{customdata}<extra></extra>")
    return fig


def cobertura_coletas(mensal_f: pd.DataFrame, t: Tema) -> go.Figure:
    c = (mensal_f.groupby(["mes", "produto"])["n_coletas"].sum().unstack("produto"))
    c = c.reindex(pd.date_range(c.index.min(), c.index.max(), freq="MS"))
    fig = go.Figure(layout=layout_base(t, 300, barmode="stack", bargap=0.15,
                                       hovermode="x unified", margin=dict(l=8, r=8, t=36, b=8)))
    fig.update_layout(legend_traceorder="normal")
    fig.update_xaxes(**eixo_tempo(t), hoverformat="%m/%Y")
    fig.update_yaxes(title_text="coletas no mês", tickformat=",d")
    for prod in ("gasolina", "etanol"):
        fig.add_bar(x=c.index, y=c[prod], name=NOMES[prod], marker=dict(color=_cor(t, prod),
                    line=dict(width=0)), hovertemplate="%{y:,d}")
    vazios = c.index[c.isna().all(axis=1)]
    for m in vazios:
        fig.add_annotation(x=m, y=0.55, yref="paper", text=f"sem dados<br>{fmt_mes(m)}",
                           showarrow=False, bgcolor=t.surface, font=dict(color=t.texto_sec, size=10))
    return fig
