"""Tokens visuais (claro/escuro) e layout-base dos gráficos.

Cor segue a ENTIDADE, nunca a posição: etanol é sempre azul, gasolina sempre laranja,
dólar sempre verde-água, em todos os gráficos. Paleta validada para daltonismo
(ΔE CVD >= 12,6 entre os três, nos dois temas).
"""
from __future__ import annotations

from dataclasses import dataclass

import plotly.graph_objects as go

FONTE = 'Inter, system-ui, -apple-system, "Segoe UI", Roboto, sans-serif'


@dataclass(frozen=True)
class Tema:
    nome: str
    surface: str
    fundo: str
    borda: str
    primaria: str
    primaria_suave: str
    texto: str
    texto_sec: str
    grid: str
    eixo: str
    gasolina: str
    etanol: str
    dolar: str
    destaque: str
    contexto: str
    neutro: str
    div_etanol: tuple[str, ...]
    div_gasolina: tuple[str, ...]
    composicao: tuple[str, ...]
    rotulo_em_cor: tuple[str, ...]


CLARO = Tema(
    nome="light", surface="#ffffff", fundo="#f5f6f8", borda="#e3e6eb",
    primaria="#257de0", primaria_suave="rgba(37, 125, 224, 0.08)",
    texto="#191919", texto_sec="#666666",
    grid="#e7e7e7", eixo="#c2c2c2",
    gasolina="#f47230", etanol="#257de0", dolar="#00b894", destaque="#6a4ce2",
    contexto="#a8a8a8", neutro="#e4e4e4",
    div_etanol=("#0f4a96", "#257de0", "#9dc8f7"),
    div_gasolina=("#f9b494", "#f47230", "#a8430f"),
    composicao=("#f47230", "#257de0", "#ee7fac", "#f2a600", "#00b894"),
    rotulo_em_cor=("#ffffff", "#ffffff", "#ffffff", "#0b0b0b", "#ffffff"),
)

ESCURO = Tema(
    nome="dark", surface="#191919", fundo="#111111", borda="#2c2c2c",
    primaria="#338ced", primaria_suave="rgba(51, 140, 237, 0.14)",
    texto="#efefef", texto_sec="#9c9c9c",
    grid="#303030", eixo="#474747",
    gasolina="#e76624", etanol="#338ced", dolar="#00a888", destaque="#9887ef",
    contexto="#6b6b6b", neutro="#383838",
    div_etanol=("#9dc8f7", "#338ced", "#1757ac"),
    div_gasolina=("#a8430f", "#e76624", "#f9b494"),
    composicao=("#e76624", "#338ced", "#e24d8b", "#d28e05", "#00a888"),
    rotulo_em_cor=("#ffffff", "#ffffff", "#ffffff", "#0b0b0b", "#ffffff"),
)


def tema_atual(tipo: str | None) -> Tema:
    return ESCURO if tipo == "dark" else CLARO


def layout_base(t: Tema, altura: int = 380, **extra) -> go.Layout:
    """Cromo recessivo: grid em hairline sólida, sem zero-line, fundo transparente."""
    eixo = dict(showgrid=True, gridcolor=t.grid, gridwidth=1, zeroline=False, automargin=True,
                linecolor=t.eixo, linewidth=1, showline=False, ticks="",
                tickfont=dict(color=t.texto_sec, size=12),
                title=dict(font=dict(color=t.texto_sec, size=12)))
    base = dict(
        height=altura,
        font=dict(family=FONTE, color=t.texto, size=13),
        paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)",
        margin=dict(l=8, r=8, t=36, b=8),
        separators=",.",
        xaxis=dict(eixo, showgrid=False, showline=True),
        yaxis=eixo,
        legend=dict(orientation="h", x=0, xanchor="left", y=1.02, yanchor="bottom",
                    font=dict(color=t.texto_sec, size=12), bgcolor="rgba(0,0,0,0)",
                    itemclick="toggleothers"),
        hoverlabel=dict(bgcolor=t.surface, bordercolor=t.eixo,
                        font=dict(family=FONTE, color=t.texto, size=13)),
        hovermode="closest",
    )
    base.update(extra)
    return go.Layout(**base)


def eixo_tempo(t: Tema) -> dict:
    """Eixo X temporal com crosshair (spike) que acompanha o ponteiro."""
    return dict(tickformat="%Y", dtick="M12", showspikes=True, spikemode="across",
                spikesnap="cursor", spikethickness=1, spikedash="solid", spikecolor=t.eixo)
