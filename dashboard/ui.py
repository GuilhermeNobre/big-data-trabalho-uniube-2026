"""Componentes visuais do painel: estilo global, cabeçalhos, cartões e destaques.

Hierarquia de cada página: selo (contexto) -> título -> resposta curta -> cartões com gráficos.
Cartões são `st.container(border=True)` com chave `card-*`; o CSS abaixo dá a eles a
superfície do tema, um degrau acima do fundo da página.
"""
from __future__ import annotations

from contextlib import contextmanager

import pandas as pd
import streamlit as st

from .theme import Tema

PLOTLY_CFG = {"displaylogo": False, "responsive": True,
              "modeBarButtonsToRemove": ["select2d", "lasso2d", "autoScale2d", "toggleSpikelines"],
              "toImageButtonOptions": {"format": "png", "scale": 2}}


def aplicar_estilo(t: Tema) -> None:
    st.html(f"""<style>
  .block-container {{ max-width: 1320px; padding: 4.2rem 3rem 4rem; }}
  [data-testid="stCaptionContainer"] {{ line-height: 1.5; }}

  /* cartões e métricas: superfície acima do fundo da página */
  div[class*="st-key-card-"], [data-testid="stMetric"] {{
    background: {t.surface};
    box-shadow: 0 1px 2px rgba(16, 24, 40, {0.05 if t.nome == "light" else 0.25});
  }}
  div[class*="st-key-card-"] {{ padding: 1.1rem 1.25rem 0.9rem; }}
  [data-testid="stMetric"] {{ padding: 1rem 1.15rem 0.6rem; }}
  [data-testid="stExpander"] details {{ background: {t.surface}; }}

  /* selo, títulos e texto de apoio */
  .selo {{ display: inline-block; font-size: .74rem; font-weight: 600; letter-spacing: .07em;
          text-transform: uppercase; color: {t.primaria}; background: {t.primaria_suave};
          padding: .3rem .75rem; border-radius: 999px; }}
  .hero {{ padding: .25rem 0 .75rem; }}
  .hero .titulo {{ font-size: clamp(2.1rem, 3.6vw, 3rem); font-weight: 700; line-height: 1.08;
                  letter-spacing: -.025em; color: {t.texto}; margin: .85rem 0 .7rem; }}
  .hero .lede {{ font-size: 1.12rem; line-height: 1.6; color: {t.texto_sec}; max-width: 70ch; }}
  .cab .titulo {{ font-size: clamp(1.6rem, 2.6vw, 2.15rem); font-weight: 700; line-height: 1.18;
                 letter-spacing: -.02em; color: {t.texto}; margin: .75rem 0 1rem; }}
  .cab .lede {{ font-size: 1.05rem; line-height: 1.6; color: {t.texto_sec}; max-width: 80ch;
               margin-top: -.4rem; }}
  .resposta {{ border-left: 3px solid {t.primaria}; background: {t.primaria_suave};
              border-radius: 0 10px 10px 0; padding: .9rem 1.15rem; font-size: 1.04rem;
              line-height: 1.65; color: {t.texto}; }}
  .resposta .rotulo {{ display: block; font-size: .74rem; font-weight: 600; letter-spacing: .07em;
                      text-transform: uppercase; color: {t.primaria}; margin-bottom: .2rem; }}
  .secao {{ font-size: .76rem; font-weight: 600; letter-spacing: .08em; text-transform: uppercase;
           color: {t.texto_sec}; margin: 1.5rem 0 .15rem; }}

  /* cabeçalho de cartão */
  .card-head .t {{ font-size: 1.06rem; font-weight: 600; color: {t.texto}; line-height: 1.35; }}
  .card-head a {{ color: {t.primaria}; }}
  .card-head .s {{ font-size: .88rem; color: {t.texto_sec}; line-height: 1.5; margin-top: .15rem; }}

  /* destaques (número grande + frase) */
  .story .barra {{ display: block; width: 32px; height: 4px; border-radius: 2px; margin-bottom: .9rem; }}
  .story .num {{ font-size: 2.5rem; font-weight: 700; letter-spacing: -.02em; line-height: 1;
                color: {t.texto}; }}
  .story .txt {{ font-size: 1rem; line-height: 1.5; color: {t.texto}; margin-top: .55rem; }}
  .story .det {{ font-size: .88rem; line-height: 1.5; color: {t.texto_sec}; margin-top: .35rem; }}

  /* lista de partes (legenda + valores ao lado de um gráfico de composição) */
  .partes {{ width: 100%; border-collapse: collapse; font-size: 1rem; }}
  .partes td {{ padding: .72rem .3rem; border-bottom: 1px solid {t.borda}; color: {t.texto}; }}
  .partes td.v, .partes td.p {{ text-align: right; white-space: nowrap;
                               font-variant-numeric: tabular-nums; }}
  .partes td.p {{ color: {t.texto_sec}; width: 4.8rem; }}
  .partes .sw {{ display: inline-block; width: 12px; height: 12px; border-radius: 3px;
                margin-right: .65rem; vertical-align: -1px; }}
  .partes tr.total td {{ border-bottom: none; font-weight: 600; padding-top: .9rem; }}

  /* legenda de faixas (mapa de calor) */
  .legenda {{ display: flex; flex-wrap: wrap; gap: .55rem 1.75rem; align-items: center;
             font-size: .86rem; color: {t.texto_sec}; margin: .35rem 0 .1rem; }}
  .legenda .grupo {{ display: flex; flex-wrap: wrap; gap: .3rem .85rem; align-items: center; }}
  .legenda .nome {{ font-weight: 600; color: {t.texto}; }}
  .legenda .item {{ display: inline-flex; align-items: center; gap: .4rem; white-space: nowrap; }}
  .legenda .sw {{ width: 14px; height: 14px; border-radius: 3px; }}

  /* conclusões */
  .conclusao .rot {{ display: block; font-size: .72rem; font-weight: 600; letter-spacing: .07em;
                    text-transform: uppercase; color: {t.texto_sec}; margin: .9rem 0 .2rem; }}
  .conclusao .rot.decisao {{ color: {t.primaria}; }}
  .conclusao p {{ margin: 0; font-size: .98rem; line-height: 1.55; color: {t.texto}; }}

  /* barra lateral */
  .marca .nome {{ font-size: 1.12rem; font-weight: 700; color: {t.texto}; line-height: 1.3; }}
  .marca .sub {{ font-size: .86rem; color: {t.texto_sec}; margin-top: .15rem; }}
</style>""")


def hero(selo: str, titulo: str, lede: str) -> None:
    st.html(f'<div class="hero"><span class="selo">{selo}</span>'
            f'<div class="titulo">{titulo}</div><div class="lede">{lede}</div></div>')


def cabecalho(selo: str, titulo: str, resposta: str | None = None, lede: str | None = None) -> None:
    """Topo de página: selo + pergunta + resposta curta (HTML simples, com <b>)."""
    html = f'<div class="cab"><span class="selo">{selo}</span><div class="titulo">{titulo}</div>'
    if lede:
        html += f'<div class="lede">{lede}</div>'
    if resposta:
        html += f'<div class="resposta"><span class="rotulo">Resposta curta</span>{resposta}</div>'
    st.html(html + "</div>")


def secao(texto: str) -> None:
    st.html(f'<div class="secao">{texto}</div>')


def marca(nome: str, sub: str) -> None:
    st.html(f'<div class="marca"><div class="nome">{nome}</div><div class="sub">{sub}</div></div>')


@contextmanager
def cartao(chave: str, titulo: str, sub: str | None = None, altura: str = "content"):
    """Cartão com título e subtítulo; o conteúdo vai dentro do `with`."""
    with st.container(border=True, key=f"card-{chave}", height=altura):
        sub_html = f'<div class="s">{sub}</div>' if sub else ""
        st.html(f'<div class="card-head"><div class="t">{titulo}</div>{sub_html}</div>')
        yield


def destaque(chave: str, cor: str, numero: str, texto: str, detalhe: str,
             pagina, rotulo: str) -> None:
    """Cartão-resumo: número grande, uma frase e um link para a página que aprofunda."""
    with st.container(border=True, key=f"card-story-{chave}", height="stretch"):
        st.html(f'<div class="story"><span class="barra" style="background:{cor}"></span>'
                f'<div class="num">{numero}</div><div class="txt">{texto}</div>'
                f'<div class="det">{detalhe}</div></div>')
        st.space("stretch")
        st.page_link(pagina, label=rotulo, icon=":material/arrow_forward:", icon_position="right")


def lista_partes(itens: list[tuple[str, str, str, str]], total: tuple[str, str, str]) -> None:
    """Lista nome + valor + % com amostra de cor: faz de legenda e de tabela do gráfico ao lado."""
    linhas = "".join(f'<tr><td><span class="sw" style="background:{cor}"></span>{nome}</td>'
                     f'<td class="v">{valor}</td><td class="p">{pct}</td></tr>'
                     for cor, nome, valor, pct in itens)
    nome, valor, pct = total
    linhas += f'<tr class="total"><td>{nome}</td><td class="v">{valor}</td><td class="p">{pct}</td></tr>'
    st.html(f'<table class="partes">{linhas}</table>')


def legenda_faixas(grupos: dict[str, list[tuple[str, str]]], extra: list[tuple[str, str]]) -> None:
    """Legenda em HTML: cada grupo (ex.: "Etanol compensa") com suas faixas de cor."""
    def item(cor: str, rotulo: str) -> str:
        return f'<span class="item"><span class="sw" style="background:{cor}"></span>{rotulo}</span>'
    html = "".join(f'<div class="grupo"><span class="nome">{nome}</span>'
                   + "".join(item(c, r) for c, r in faixas) + "</div>"
                   for nome, faixas in grupos.items())
    html += '<div class="grupo">' + "".join(item(c, r) for c, r in extra) + "</div>"
    st.html(f'<div class="legenda">{html}</div>')


def grafico(fig, chave: str, alt: str) -> None:
    st.plotly_chart(fig, theme=None, config=PLOTLY_CFG, key=chave, alt=alt)


def tabela(df: pd.DataFrame, formatos: dict, rotulos: dict, altura="auto") -> None:
    """Tabela com números no padrão brasileiro (vírgula decimal)."""
    estilo = df.style.format(formatos, decimal=",", thousands=".", na_rep="—")
    st.dataframe(estilo, hide_index=True, height=altura,
                 column_config={k: st.column_config.Column(v) for k, v in rotulos.items()})
