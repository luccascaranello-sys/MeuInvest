"""Carga provisória com espelhos no GitHub de dados oficiais, para quando as fontes não estão acessíveis.

Cada espelho tem fonte própria (tipo 'espelho') e perde prioridade para a fonte oficial.
"""
from __future__ import annotations

from collections import defaultdict
from datetime import date
from types import SimpleNamespace

from .. import calculo
from . import bcb, commodities, cripto, nasdaq
from .comum import tabela

RAW = "https://raw.githubusercontent.com/"
URLS = {"h10": RAW + "datasets/exchange-rates/main/data/daily.csv",
        "brent": RAW + "datasets/oil-prices/main/data/brent-daily.csv",
        "wti": RAW + "datasets/oil-prices/main/data/wti-daily.csv",
        "ouro": RAW + "datasets/gold-prices/main/data/monthly.csv",
        "btc": RAW + "coinmetrics/data/master/csv/btc.csv",
        "eth": RAW + "coinmetrics/data/master/csv/eth.csv"}
PAISES = {"EUR": "Euro", "GBP": "United Kingdom", "CHF": "Switzerland", "JPY": "Japan"}


def reais_por_moeda(dados: bytes) -> dict:
    """H.10: unidades da moeda local por US$. Reais por unidade = taxa do real / taxa da moeda."""
    h10 = defaultdict(dict)
    for linha in tabela(dados):
        if (linha.get("Exchange rate") or "").strip():
            h10[linha["Country"]][linha["Date"]] = float(linha["Exchange rate"])
    brl = h10["Brazil"]
    saida = {"USD": sorted(brl.items())}
    for codigo, pais in PAISES.items():
        saida[codigo] = sorted((d, brl[d] / v) for d, v in h10[pais].items() if d in brl and v > 0)
    return saida


def carregar_petroleo(conn, cont, args, cliente) -> None:
    for codigo in ("brent", "wti"):
        pontos = [(l["Date"], float(l["Price"])) for l in tabela(cliente.obter(URLS[codigo])) if l["Price"].strip()]
        commodities.gravar(conn, cont, codigo, "espelho-eia", "spot", pontos, 50)


def carregar(conn, cont, args, cliente) -> None:
    for codigo, pontos in reais_por_moeda(cliente.obter(URLS["h10"])).items():
        bcb.gravar_moeda(conn, cont, codigo, "espelho-h10", pontos, prioridade=50)
    carregar_petroleo(conn, cont, args, cliente)
    ouro = [(calculo.fim_de_mes(date.fromisoformat(l["Date"] + "-01")).isoformat(), float(l["Price"]))
            for l in tabela(cliente.obter(URLS["ouro"])) if l["Date"] >= "1960-01"]
    commodities.gravar(conn, cont, "ouro", "espelho-wb", "media_mensal", ouro, 50)
    for codigo in ("btc", "eth"):
        pontos = [(l["time"][:10], float(l["PriceUSD"]))
                  for l in tabela(cliente.obter(URLS[codigo])) if l.get("PriceUSD")]
        cripto.gravar(conn, cont, codigo, "espelho-coinmetrics", pontos, 50)
    nasdaq.carregar(conn, cont, SimpleNamespace(arquivo=None), cliente, fonte="espelho-nasdaq")
