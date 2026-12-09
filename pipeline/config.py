"""Configuração central do pipeline: caminhos, fontes e constantes de domínio."""
from __future__ import annotations

from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
RAW_DIR = ROOT / "database"
PROCESSED_DIR = RAW_DIR / "processed"

ANP_MENSAL_UF = PROCESSED_DIR / "anp_mensal_uf.parquet"
IPCA_FILE = PROCESSED_DIR / "ipca_mensal.parquet"
DOLAR_FILE = PROCESSED_DIR / "dolar_mensal.parquet"
QUALIDADE_FILE = PROCESSED_DIR / "qualidade_por_arquivo.parquet"
METADATA_FILE = PROCESSED_DIR / "metadata.json"

INICIO = "2017-01-01"
FIM = "2026-10-01"
PRODUTOS = {"GASOLINA": "gasolina", "ETANOL": "etanol"}
LIMIAR_PARIDADE = 0.70

ANP_BASE = "https://www.gov.br/anp/pt-br/centrais-de-conteudo/dados-abertos/arquivos/shpc/"


def fontes_anp() -> dict[str, str]:
    """Nome do arquivo local -> URL de download (mesma lógica do notebook)."""
    fontes: dict[str, str] = {}
    for ano in range(2017, 2027):
        for sem in (1, 2):
            if ano == 2026 and sem == 2:
                continue
            nome = f"serie-historica-{ano}-{sem}sem.csv"
            if ano <= 2021:
                url = ANP_BASE + f"dsas/ca/ca-{ano}-0{sem}.csv"
            elif ano == 2022 and sem == 1:
                url = ANP_BASE + "dsas/ca/precos-semestrais-ca.zip"
            else:
                url = ANP_BASE + f"dsas/ca/ca-{ano}-0{sem}.zip"
            fontes[nome] = url
    fontes.update({
        "etanol-gasolina-2026-07.csv": ANP_BASE + "dsan/2026/07-dados-abertos-precos-gasolina-etanol.csv",
        "etanol-gasolina-2026-08.csv": ANP_BASE + "dsan/2026/08-dados-abertos-precos-2026-08-gasolina-etanol.csv",
        "etanol-gasolina-2026-09.csv": ANP_BASE + "dsan/2026/09-dados-abertos-precos-2026-09-gasolina-etanol.csv",
        "etanol-gasolina-2026-10.csv": ANP_BASE + "dsan/2026/10-gasolina-etanol.csv",
    })
    return fontes


URL_IPCA = "https://apisidra.ibge.gov.br/values/t/1737/n1/all/v/63/p/last%20130"
URL_DOLAR = ("https://api.bcb.gov.br/dados/serie/bcdata.sgs.10813/dados"
             "?formato=json&dataInicial=01/01/2017&dataFinal=31/10/2026")

HTTP_HEADERS = {"User-Agent": "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 "
                              "(KHTML, like Gecko) Chrome/126.0 Safari/537.36"}

UF_REGIAO = {
    "AC": "Norte", "AM": "Norte", "AP": "Norte", "PA": "Norte", "RO": "Norte", "RR": "Norte", "TO": "Norte",
    "AL": "Nordeste", "BA": "Nordeste", "CE": "Nordeste", "MA": "Nordeste", "PB": "Nordeste",
    "PE": "Nordeste", "PI": "Nordeste", "RN": "Nordeste", "SE": "Nordeste",
    "DF": "Centro-Oeste", "GO": "Centro-Oeste", "MS": "Centro-Oeste", "MT": "Centro-Oeste",
    "ES": "Sudeste", "MG": "Sudeste", "RJ": "Sudeste", "SP": "Sudeste",
    "PR": "Sul", "RS": "Sul", "SC": "Sul",
}
REGIOES = ["Norte", "Nordeste", "Centro-Oeste", "Sudeste", "Sul"]
