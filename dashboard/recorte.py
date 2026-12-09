"""Recorte ativo do painel: aplica os filtros e calcula os números que as páginas compartilham.

O período fica na barra lateral e vale para todas as páginas; a região é escolhida só na
visão geral (as outras páginas usam o Brasil). Cada página só lê os campos daqui, então os
números batem entre elas.
"""
from __future__ import annotations

from dataclasses import dataclass

import pandas as pd

from .data import Base, correlacao_movel, filtrar, fmt_mes, fmt_pct, serie_escopo, variacao

JANELA_CORR = 24


@dataclass
class Recorte:
    base: Base
    pf: pd.DataFrame
    s: pd.DataFrame
    regiao: str | None
    mes_ref: pd.Timestamp
    mes_df: pd.DataFrame
    atual: pd.Series
    anterior: pd.Series
    por_uf: pd.Series
    var_nom: float
    var_real: float
    ipca_acum: float
    var_dolar: float
    corr: float
    cm: pd.Series

    @property
    def escopo(self) -> str:
        return self.regiao or "Brasil"

    @property
    def inicio_txt(self) -> str:
        return fmt_mes(self.s.dropna(subset=["gasolina"])["mes"].iloc[0])

    @property
    def fim_txt(self) -> str:
        return fmt_mes(self.mes_ref)

    @property
    def n_ufs(self) -> int:
        return int(self.mes_df["uf"].nunique())

    @property
    def compensa_ref(self) -> int:
        return int(self.mes_df["etanol_compensa"].sum())

    @property
    def pct_uf_mes(self) -> float:
        return float(self.pf["etanol_compensa"].mean())

    @property
    def ufs_nunca(self) -> int:
        return int((self.por_uf == 0).sum())

    @property
    def top3(self) -> str:
        return ", ".join(f"{u} ({fmt_pct(v, 0)})" for u, v in self.por_uf.head(3).items())

    @property
    def pico(self) -> pd.Series:
        return self.s.loc[self.s["gasolina"].idxmax()]

    @property
    def pico_real(self) -> pd.Series:
        return self.s.loc[self.s["gasolina_real"].idxmax()]

    @property
    def forca(self) -> str:
        c = abs(self.corr)
        return "forte" if c >= 0.7 else "moderada" if c >= 0.4 else "fraca"

    @property
    def sentido(self) -> str:
        return "positiva" if self.corr >= 0 else "negativa"

    @property
    def cm_ultima(self) -> float | None:
        v = self.cm.dropna()
        return float(v.iloc[-1]) if len(v) else None


def montar(base: Base, ini, fim, regiao: str | None) -> Recorte:
    pf = filtrar(base.painel, ini, fim, regiao)
    s = serie_escopo(pf, base.ipca, base.dolar)
    validos = s.dropna(subset=["gasolina"])
    mes_ref = pf["mes"].max()
    return Recorte(
        base=base, pf=pf, s=s,
        regiao=regiao, mes_ref=mes_ref, mes_df=pf[pf["mes"] == mes_ref],
        atual=validos.iloc[-1], anterior=validos.iloc[-2],
        por_uf=pf.groupby("uf")["etanol_compensa"].mean().sort_values(ascending=False),
        var_nom=variacao(s["gasolina"]), var_real=variacao(s["gasolina_real"]),
        ipca_acum=variacao(s["indice"]), var_dolar=variacao(s["dolar"]),
        corr=float(s["dolar"].corr(s["gasolina"])), cm=correlacao_movel(s, JANELA_CORR),
    )
