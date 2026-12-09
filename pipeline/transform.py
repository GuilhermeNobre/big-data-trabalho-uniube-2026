"""Transformação: limpeza dos CSVs brutos da ANP e agregação mês × UF × produto.

Cada arquivo é processado isoladamente e reduzido a somas/contagens, então a memória
usada não cresce com o tamanho da base (8,4 mi de linhas viram ~6 mil).
"""
from __future__ import annotations

from pathlib import Path

import pandas as pd

from . import config

COLS = ["Estado - Sigla", "CNPJ da Revenda", "Produto", "Data da Coleta", "Valor de Venda"]
CHAVE = ["Estado - Sigla", "Produto", "Data da Coleta", "Valor de Venda"]


def processar_arquivo(caminho: Path) -> tuple[pd.DataFrame, dict]:
    """Limpa um CSV da ANP e devolve (agregado mês×UF×produto, métricas de qualidade).

    As verificações que não encontram problema também são registradas (com zero), para
    documentar que foram feitas.
    """
    colunas = pd.read_csv(caminho, sep=";", encoding="latin-1", nrows=0).shape[1]
    df = pd.read_csv(caminho, sep=";", encoding="latin-1", usecols=COLS, dtype=str)
    q = {"arquivo": caminho.name, "colunas": colunas, "linhas_brutas": len(df)}

    vazias = df.isna().all(axis=1)
    q["vazias"] = int(vazias.sum())
    df = df[~vazias]
    q["nulos"] = int(df[CHAVE].isna().sum().sum())

    produto = df["Produto"].str.strip().str.upper()
    df = df[produto.isin(config.PRODUTOS)].assign(produto=produto.map(config.PRODUTOS))
    q["outros_produtos"] = q["linhas_brutas"] - q["vazias"] - len(df)

    dup = df.duplicated(["CNPJ da Revenda", "produto", "Data da Coleta"])
    q["duplicadas"] = int(dup.sum())
    df = df[~dup]

    preco = (df["Valor de Venda"].str.replace(".", "", regex=False)
                                   .str.replace(",", ".", regex=False))
    df = df.assign(preco=pd.to_numeric(preco, errors="coerce"))
    df = df.assign(data=pd.to_datetime(df["Data da Coleta"], format="%d/%m/%Y", errors="coerce"))
    validos = df["preco"].gt(0) & df["data"].notna()
    q["invalidos"] = int((~validos).sum())
    df = df[validos]

    df = df.assign(mes=df["data"].dt.to_period("M").dt.to_timestamp(),
                   uf=df["Estado - Sigla"].str.strip())
    q["ufs"] = int(df["uf"].nunique())
    agg = (df.groupby(["mes", "uf", "produto"], as_index=False)
             .agg(soma=("preco", "sum"), n_coletas=("preco", "size")))
    q["validas"] = len(df)
    return agg, q


def consolidar(partes: list[pd.DataFrame]) -> pd.DataFrame:
    """Junta os agregados de todos os arquivos e calcula o preço médio mensal por UF."""
    agg = (pd.concat(partes, ignore_index=True)
             .groupby(["mes", "uf", "produto"], as_index=False)[["soma", "n_coletas"]].sum())
    agg = agg[(agg["mes"] >= config.INICIO) & (agg["mes"] <= config.FIM)]
    agg["preco_medio"] = agg["soma"] / agg["n_coletas"]
    agg["regiao"] = agg["uf"].map(config.UF_REGIAO)
    return (agg[["mes", "regiao", "uf", "produto", "preco_medio", "n_coletas"]]
              .sort_values(["mes", "uf", "produto"]).reset_index(drop=True))


def indice_ipca(ipca: pd.DataFrame) -> pd.DataFrame:
    """Converte a variação mensal do IPCA em índice acumulado (base 100 = 1º mês)."""
    ipca = ipca.sort_values("mes").copy()
    ipca["indice"] = (1 + ipca["var_mensal"]).cumprod() * 100
    return ipca
