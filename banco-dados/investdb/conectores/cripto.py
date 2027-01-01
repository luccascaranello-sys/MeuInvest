"""Bitcoin e Ethereum em US$ (Coin Metrics Community, CC BY-NC 4.0: só uso não comercial)."""
from __future__ import annotations

from .. import db

URL = ("https://community-api.coinmetrics.io/v4/timeseries/asset-metrics?assets=btc,eth&metrics=PriceUSD"
       "&frequency=1d&page_size=10000&start_time=2010-01-01")
ATIVOS = {"btc": ("cripto-btc", "Bitcoin"), "eth": ("cripto-eth", "Ethereum")}


def parse(doc) -> list:
    return [(x["asset"], x["time"][:10], float(x["PriceUSD"])) for x in doc["data"] if x.get("PriceUSD")]


def gravar(conn, cont, codigo: str, fonte: str, pontos, prioridade: int) -> None:
    categoria, nome = ATIVOS[codigo]
    ativo = db.gravar_ativo(conn, chave=f"crypto:{codigo.upper()}", fonte=fonte, visto_em=cont.visto_em,
                            nome=nome, tipo="cripto", categoria=categoria, moeda="USD",
                            identificadores=[("ticker", codigo.upper())])
    serie = db.gravar_serie(conn, ativo, fonte, "spot", "USD", "preco", prioridade=prioridade)
    cont.ativos += 1
    cont.cotacoes += db.gravar_cotacoes(conn, serie, pontos)


def carregar(conn, cont, args, cliente) -> None:
    url, pontos = URL, {c: [] for c in ATIVOS}
    while url:
        doc = cliente.json(url)
        for codigo, data, valor in parse(doc):
            pontos[codigo].append((data, valor))
        url = doc.get("next_page_url")
    for codigo, serie in pontos.items():
        gravar(conn, cont, codigo, "coinmetrics", serie, 10)
