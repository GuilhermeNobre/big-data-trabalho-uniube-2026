"""Orquestra o pipeline: raw (database/*.csv) -> camada analítica (database/processed/*.parquet).

Uso:
    python -m pipeline.build              # processa os CSVs que já estão em database/
    python -m pipeline.build --download   # baixa da ANP o que faltar antes de processar
"""
from __future__ import annotations

import argparse
import json
import time
from datetime import datetime

import pandas as pd

from . import config, extract, transform


def executar(baixar: bool = False, log=print) -> dict:
    inicio = time.perf_counter()
    config.PROCESSED_DIR.mkdir(parents=True, exist_ok=True)

    if baixar:
        extract.baixar_anp(log=log)
    arquivos = [config.RAW_DIR / nome for nome in config.fontes_anp()]
    faltando = [a.name for a in arquivos if not a.exists()]
    if faltando:
        raise FileNotFoundError(
            f"{len(faltando)} arquivo(s) da ANP ausentes em {config.RAW_DIR} "
            f"(ex.: {faltando[0]}). Rode com --download.")

    partes, qualidade = [], []
    for arquivo in arquivos:
        log(f"processando {arquivo.name} ...")
        agg, q = transform.processar_arquivo(arquivo)
        partes.append(agg)
        qualidade.append(q)

    mensal = transform.consolidar(partes)
    mensal.to_parquet(config.ANP_MENSAL_UF, index=False)
    qual = pd.DataFrame(qualidade)
    qual.to_parquet(config.QUALIDADE_FILE, index=False)

    log("buscando IPCA (IBGE/SIDRA) e dólar (BCB/SGS) ...")
    ipca = transform.indice_ipca(extract.buscar_ipca())
    ipca.to_parquet(config.IPCA_FILE, index=False)
    dolar = extract.buscar_dolar()
    dolar.to_parquet(config.DOLAR_FILE, index=False)

    meta = {
        "gerado_em": datetime.now().isoformat(timespec="seconds"),
        "arquivos": len(arquivos),
        "linhas_brutas": int(qual["linhas_brutas"].sum()),
        "linhas_validas": int(qual["validas"].sum()),
        "mes_inicio": mensal["mes"].min().strftime("%Y-%m"),
        "mes_fim": mensal["mes"].max().strftime("%Y-%m"),
        "ipca_ate": ipca["mes"].max().strftime("%Y-%m"),
        "dolar_ate": dolar["mes"].max().strftime("%Y-%m"),
        "duracao_s": round(time.perf_counter() - inicio, 1),
    }
    config.METADATA_FILE.write_text(json.dumps(meta, indent=2, ensure_ascii=False))
    log(f"pronto em {meta['duracao_s']}s: {meta['linhas_brutas']:,} linhas brutas -> "
        f"{len(mensal):,} linhas agregadas")
    return meta


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawTextHelpFormatter)
    parser.add_argument("--download", action="store_true", help="baixa os CSVs da ANP que faltarem")
    executar(baixar=parser.parse_args().download)


if __name__ == "__main__":
    main()
