"""Fechamentos da bolsa coreana e taxas de referência para converter KRW em BRL."""
from __future__ import annotations

import csv
import io
from datetime import date
from pathlib import Path

from .. import calculo, db

FONTE = "fsc-krx"
CAMBIO = "ecb-exr"
CSV = "https://cashlogy.kr/stock-data/{}.csv"
ECB = ("https://data-api.ecb.europa.eu/service/data/EXR/D.BRL+KRW.EUR.SP00.A"
       "?format=csvdata&startPeriod=2019-12-01&endPeriod={}")
ATIVOS = {
    "005930": ("Samsung Electronics", "acao"), "000660": ("SK hynix", "acao"),
    "005380": ("Hyundai Motor", "acao"), "000270": ("Kia", "acao"),
    "373220": ("LG Energy Solution", "acao"), "035420": ("NAVER", "acao"),
    "035720": ("Kakao", "acao"), "259960": ("KRAFTON", "acao"),
    "395400": ("SK REIT", "reit"), "293940": ("Shinhan Alpha REIT", "reit"),
    "330590": ("Lotte REIT", "reit"), "365550": ("ESR Kendall Square REIT", "reit"),
    "448730": ("Samsung FN REIT", "reit"),
}


def ler_csv(dados):
    return csv.DictReader(io.StringIO(dados.decode("utf-8-sig")))


def precos(dados, base):
    for linha in ler_csv(dados):
        dia = date.fromisoformat(linha["date"])
        fechamento = int(linha["close"] or 0)
        if dia <= base and fechamento > 0 and int(linha["volume"] or 0) > 0:
            yield dia.isoformat(), fechamento


def cambio(dados, base):
    taxas = {"BRL": {}, "KRW": {}}
    for linha in ler_csv(dados):
        moeda, dia = linha["CURRENCY"], linha["TIME_PERIOD"]
        if moeda in taxas and dia <= base.isoformat() and linha["OBS_VALUE"]:
            taxa = float(linha["OBS_VALUE"])
            if taxa > 0:
                taxas[moeda][dia] = taxa
    brl, krw = taxas["BRL"], taxas["KRW"]
    return [(dia, brl[dia] / krw[dia]) for dia in sorted(brl.keys() & krw.keys())]


def carregar(conn, cont, args, cliente):
    base = args.data_base or calculo.data_base_padrao(date.today())
    pasta = Path(args.arquivo) if args.arquivo else None
    fx = (pasta / "cambio.csv").read_bytes() if pasta else cliente.obter(ECB.format(base))
    pontos = cambio(fx, base)
    if not pontos:
        raise RuntimeError("o BCE não devolveu taxas compatíveis para converter KRW em BRL")
    ativo = db.gravar_ativo(conn, chave="fx:KRW", fonte=CAMBIO, visto_em=cont.visto_em,
                            nome="Won sul-coreano", tipo="moeda", categoria=None, moeda="BRL",
                            identificadores=[("moeda", "KRW")])
    serie = db.gravar_serie(conn, ativo, CAMBIO, "spot", "BRL", "preco", prioridade=10)
    cont.cotacoes += db.gravar_cotacoes(conn, serie, pontos)
    for ticker, (nome, tipo) in ATIVOS.items():
        dados = (pasta / f"{ticker}.csv").read_bytes() if pasta else cliente.obter(CSV.format(ticker))
        pontos = list(precos(dados, base))
        if not pontos:
            raise RuntimeError(f"a fonte não devolveu preços da KRX para {ticker}")
        ativo = db.gravar_ativo(
            conn, chave=f"krx:ticker:{ticker}", fonte=FONTE, visto_em=cont.visto_em, nome=nome,
            tipo=tipo, categoria="reits-int" if tipo == "reit" else "acoes-outros", moeda="KRW",
            mercado="KRX", identificadores=[("ticker", ticker, "KRX")], categoria_confirmada=True)
        serie = db.gravar_serie(conn, ativo, FONTE, "fechamento", "KRW", "preco", prioridade=10)
        cont.cotacoes += db.gravar_cotacoes(conn, serie, pontos)
        cont.ativos += 1
