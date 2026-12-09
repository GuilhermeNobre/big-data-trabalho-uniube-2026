"""Camada de dados do app: leitura da camada analítica e métricas derivadas.

Tudo aqui é pandas puro sobre os parquets gerados por `python -m pipeline.build`;
o app só envolve as funções com cache.
"""
from __future__ import annotations

import json
from dataclasses import dataclass

import numpy as np
import pandas as pd

from pipeline import config

MESES_PT = ["jan", "fev", "mar", "abr", "mai", "jun", "jul", "ago", "set", "out", "nov", "dez"]


def fmt_mes(ts) -> str:
    ts = pd.Timestamp(ts)
    return f"{MESES_PT[ts.month - 1]}/{ts.year}"


def fmt_num(x: float, casas: int = 2) -> str:
    return f"{x:,.{casas}f}".replace(",", "§").replace(".", ",").replace("§", ".")


def fmt_brl(x: float, casas: int = 2) -> str:
    return f"R$ {fmt_num(x, casas)}"


def fmt_pct(x: float, casas: int = 1, sinal: bool = False) -> str:
    s = fmt_num(x * 100, casas) + "%"
    return ("+" + s) if sinal and x > 0 else s


@dataclass
class Base:
    mensal: pd.DataFrame
    painel: pd.DataFrame
    ipca: pd.DataFrame
    dolar: pd.DataFrame
    qualidade: pd.DataFrame
    meta: dict


ARQUIVOS_NECESSARIOS = [config.ANP_MENSAL_UF, config.IPCA_FILE, config.DOLAR_FILE,
                        config.QUALIDADE_FILE, config.METADATA_FILE]


def base_disponivel() -> bool:
    return all(p.exists() for p in ARQUIVOS_NECESSARIOS)


def carregar_base() -> Base:
    mensal = pd.read_parquet(config.ANP_MENSAL_UF)
    return Base(
        mensal=mensal,
        painel=montar_painel(mensal),
        ipca=pd.read_parquet(config.IPCA_FILE),
        dolar=pd.read_parquet(config.DOLAR_FILE),
        qualidade=pd.read_parquet(config.QUALIDADE_FILE),
        meta=json.loads(config.METADATA_FILE.read_text()),
    )


def montar_painel(mensal: pd.DataFrame) -> pd.DataFrame:
    painel = (mensal.pivot_table(index=["mes", "regiao", "uf"], columns="produto",
                                 values="preco_medio")
                    .reset_index().rename_axis(columns=None))
    painel["paridade"] = painel["etanol"] / painel["gasolina"]
    painel["etanol_compensa"] = painel["paridade"] < config.LIMIAR_PARIDADE
    return painel


def filtrar(painel: pd.DataFrame, inicio, fim, regiao: str | None) -> pd.DataFrame:
    f = painel[(painel["mes"] >= inicio) & (painel["mes"] <= fim)]
    if regiao:
        f = f[f["regiao"] == regiao]
    return f


def serie_escopo(painel_f: pd.DataFrame, ipca: pd.DataFrame, dolar: pd.DataFrame) -> pd.DataFrame:
    """Série mensal do recorte: média simples das UFs (cada UF pesa igual, como no notebook).

    Reindexa para todos os meses do intervalo, então meses sem coleta (set/2020)
    viram lacuna explícita no gráfico em vez de uma linha que 'pula' o buraco.
    """
    s = (painel_f.groupby("mes")
                 .agg(gasolina=("gasolina", "mean"), etanol=("etanol", "mean"),
                      ufs=("uf", "nunique"), ufs_compensa=("etanol_compensa", "sum"))
                 .reset_index())
    meses = pd.date_range(s["mes"].min(), s["mes"].max(), freq="MS")
    s = s.set_index("mes").reindex(meses).rename_axis("mes").reset_index()
    s["paridade"] = s["etanol"] / s["gasolina"]
    s = s.merge(ipca[["mes", "indice"]], on="mes", how="left").merge(dolar, on="mes", how="left")
    ultimo_indice = s["indice"].dropna().iloc[-1]
    s["gasolina_real"] = s["gasolina"] * ultimo_indice / s["indice"]
    s["etanol_real"] = s["etanol"] * ultimo_indice / s["indice"]
    s["mes_txt"] = s["mes"].map(fmt_mes)
    return s


def variacao(serie: pd.Series) -> float:
    v = serie.dropna()
    return v.iloc[-1] / v.iloc[0] - 1


def indice_base100(serie: pd.Series) -> pd.Series:
    return serie / serie.dropna().iloc[0] * 100


def correlacao_movel(s: pd.DataFrame, janela: int = 24) -> pd.Series:
    """Correlação dólar × gasolina em janelas móveis (mostra que ela muda no curto prazo)."""
    return s["dolar"].rolling(janela, min_periods=janela - 4).corr(s["gasolina"])


def tendencia(x: pd.Series, y: pd.Series) -> tuple[float, float]:
    ok = x.notna() & y.notna()
    a, b = np.polyfit(x[ok], y[ok], 1)
    return float(a), float(b)


ICMS_GASOLINA = pd.DataFrame({
    "vigencia": ["jun/2023 a jan/2024", "fev/2024 a jan/2025", "fev/2025 a dez/2025",
                 "a partir de jan/2026"],
    "icms_rs_litro": [1.22, 1.37, 1.47, 1.57],
    "norma": ["Convênio ICMS 15/2023", "Convênio ICMS 173/2023", "Convênio ICMS 127/2024",
              "Convênios ICMS 112 e 113/2025"],
})

FONTES = {
    "anp": ("ANP · Série Histórica de Preços de Combustíveis",
            "https://www.gov.br/anp/pt-br/centrais-de-conteudo/dados-abertos/"
            "serie-historica-de-precos-de-combustiveis"),
    "ipca": ("IBGE/SIDRA · tabela 1737 (IPCA)", "https://sidra.ibge.gov.br/tabela/1737"),
    "dolar": ("Banco Central · SGS 10813 (dólar comercial)",
              "https://www3.bcb.gov.br/sgspub/consultarvalores/consultarValoresSeries.do"
              "?method=consultarValores&optSelecionaSerie=10813"),
}

COMPOSICAO = pd.DataFrame({
    "componente": ["Petrobras (gasolina A)", "Etanol anidro", "Tributos federais",
                   "Distribuição e revenda", "ICMS"],
    "rs_litro": [2.08, 1.11, 0.06, 1.66, 1.57],
})
COMPOSICAO["participacao"] = COMPOSICAO["rs_litro"] / COMPOSICAO["rs_litro"].sum()
