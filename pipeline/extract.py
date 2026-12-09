"""Extração: download dos CSVs da ANP e das séries de apoio (IPCA/IBGE e dólar/BCB)."""
from __future__ import annotations

import io
import zipfile
from pathlib import Path

import pandas as pd
import requests

from . import config


def baixar_anp(destino: Path = config.RAW_DIR, log=print) -> list[Path]:
    """Baixa os arquivos da ANP que ainda não existem em `destino`. Idempotente."""
    destino.mkdir(parents=True, exist_ok=True)
    caminhos = []
    for nome, url in config.fontes_anp().items():
        arquivo = destino / nome
        caminhos.append(arquivo)
        if arquivo.exists():
            continue
        log(f"baixando {nome} ...")
        dados = _get_com_retry(url)
        if url.endswith(".zip"):
            with zipfile.ZipFile(io.BytesIO(dados)) as z:
                csv_interno = next(n for n in z.namelist() if n.lower().endswith(".csv"))
                arquivo.write_bytes(z.read(csv_interno))
        else:
            arquivo.write_bytes(dados)
    return caminhos


def _get_com_retry(url: str, tentativas: int = 4) -> bytes:
    """A ANP às vezes corta downloads longos; tenta de novo antes de desistir."""
    for tentativa in range(1, tentativas + 1):
        try:
            with requests.get(url, headers=config.HTTP_HEADERS, timeout=600, stream=True) as r:
                r.raise_for_status()
                return b"".join(r.iter_content(1024 * 1024))
        except requests.RequestException:
            if tentativa == tentativas:
                raise
    raise RuntimeError("inalcançável")


def buscar_ipca() -> pd.DataFrame:
    """IPCA mensal (SIDRA t/1737, v/63). O mês vem em D3C (ex.: '202610')."""
    bruto = requests.get(config.URL_IPCA, timeout=60).json()[1:]
    ipca = pd.DataFrame(bruto).rename(columns={"D3C": "mes_ref", "V": "var_mensal_pct"})
    ipca["var_mensal"] = pd.to_numeric(ipca["var_mensal_pct"], errors="coerce") / 100
    ipca["mes"] = pd.to_datetime(ipca["mes_ref"], format="%Y%m")
    ipca = ipca[["mes", "var_mensal"]].dropna().sort_values("mes")
    return ipca[ipca["mes"] >= config.INICIO].reset_index(drop=True)


def buscar_dolar() -> pd.DataFrame:
    """Dólar comercial (venda), BCB/SGS série 10813, agregado para média mensal."""
    dol = pd.DataFrame(requests.get(config.URL_DOLAR, timeout=60).json())
    dol["data"] = pd.to_datetime(dol["data"], format="%d/%m/%Y")
    dol["valor"] = pd.to_numeric(dol["valor"], errors="coerce")
    dol["mes"] = dol["data"].dt.to_period("M").dt.to_timestamp()
    return (dol.groupby("mes", as_index=False)["valor"].mean()
               .rename(columns={"valor": "dolar"}))
