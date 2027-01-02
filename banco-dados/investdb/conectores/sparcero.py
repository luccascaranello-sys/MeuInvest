"""Negócios MiFID II de ações da Xetra e títulos corporativos em Stuttgart."""
from __future__ import annotations

import hashlib
import json
import math
import re
import tarfile
from collections import defaultdict
from datetime import date, datetime, timezone
from pathlib import Path
from statistics import median

from .. import calculo, db

FONTE = "sparcero"
ORIGEM = "https://fileservice.sparcero.com"
ACOES = {
    "DE0007164600": "SAP", "DE0007236101": "Siemens", "DE0008404005": "Allianz",
    "DE0005557508": "Deutsche Telekom", "DE0005190003": "BMW",
    "DE0005140008": "Deutsche Bank", "DE000BASF111": "BASF", "DE0008430026": "Munich Re",
    "DE000A1EWWW0": "Adidas", "DE0007100000": "Mercedes-Benz Group",
    "DE0006048432": "Henkel preferencial", "DE0005810055": "Deutsche Börse",
}
TITULOS = {
    "XS2970728205": ("Südzucker International Finance", 4.125, "2032-01-29"),
    "DE000A3LH6U5": ("Mercedes-Benz International Finance", 3.7, "2031-05-30"),
    "DE000A3LSYG8": ("Mercedes-Benz International Finance", 3, "2027-07-10"),
    "XS2577874782": ("Heidelberg Materials", 3.75, "2032-05-31"),
    "XS2887896574": ("MTU Aero Engines", 3.875, "2031-09-18"),
    "XS2791960664": ("E.ON", 4.125, "2044-03-25"),
    "XS2630111719": ("Bayer", 4.625, "2033-05-26"),
    "XS2615940215": ("Porsche Automobil Holding", 4.5, "2028-09-27"),
    "XS2802892054": ("Porsche Automobil Holding", 4.125, "2032-09-27"),
    "XS2530444624": ("Fresenius Medical Care", 3.875, "2027-09-20"),
    "XS3032045471": ("DHL", 3, "2030-03-24"),
}


def selecionar_arquivos(indice, origem, inicio, base, por_mes):
    info = next(s for s in indice["sources"] if s["source"] == origem)
    meses = defaultdict(list)
    for ficha in info["files"]:
        dia = date.fromisoformat(ficha["date"])
        caminho = f"postTrade/{origem}/{origem}-{dia}.tar.gz"
        if ficha["file"] != caminho or not re.fullmatch(r"[a-f0-9]{64}", ficha["sha256"]):
            raise ValueError("referência inválida no índice de negócios da Sparcero")
        if inicio <= dia <= base:
            meses[dia.year, dia.month].append((dia, ficha))
    for mes in sorted(meses):
        yield from sorted(meses[mes], key=lambda item: item[0], reverse=True)[:por_mes]


def arquivos(indice, cliente, pasta, origem, inicio, base, por_mes=1):
    for dia, ficha in selecionar_arquivos(indice, origem, inicio, base, por_mes):
        if pasta:
            arquivo = pasta / Path(ficha["file"]).name
        else:
            endereco = f"{ORIGEM}/{ficha['file']}"
            arquivo = cliente.baixar(endereco, imutavel=True, max_bytes=50 * 1024**2)
            if hashlib.sha256(arquivo.read_bytes()).hexdigest() != ficha["sha256"]:
                arquivo = cliente.baixar(endereco, max_bytes=50 * 1024**2)
        if arquivo.stat().st_size != ficha["bytes"] or hashlib.sha256(arquivo.read_bytes()).hexdigest() != ficha["sha256"]:
            raise ValueError(f"arquivo de negócios não confere com o índice da Sparcero em {dia}")
        yield dia, arquivo


def negocios(arquivo, dia, mercado):
    prefixo = f"{mercado}/{dia}/"
    with tarfile.open(arquivo, "r|gz") as pacote:
        for membro in pacote:
            if not membro.isfile() or not membro.name.startswith(prefixo) or not membro.name.endswith(".jsonl"):
                continue
            for linha in pacote.extractfile(membro):
                negocio = json.loads(linha)
                if negocio["operatingVenue"] == mercado and not any(
                    negocio.get(flag) for flag in ("offBook", "retail", "duplicate")
                ):
                    yield negocio


def fechamentos(negociacoes, dia):
    ultimos = {}
    for negocio in negociacoes:
        isin = negocio["isin"]
        if isin not in ACOES or negocio["venue"] != "XETA" or negocio["currency"] != "EUR":
            continue
        momento = float(negocio["tradingDateTime"])
        preco = float(negocio["price"])
        if (math.isfinite(preco) and preco > 0 and float(negocio["volume"]) > 0
                and datetime.fromtimestamp(momento, timezone.utc).date() == dia):
            ordem = (momento, str(negocio.get("tradeId") or ""))
            if isin not in ultimos or ordem > ultimos[isin][0]:
                ultimos[isin] = ordem, preco
    return {isin: preco for isin, (_, preco) in ultimos.items()}


def precos_titulos(negociacoes, dia):
    por_titulo = defaultdict(dict)
    for negocio in negociacoes:
        isin = negocio["isin"]
        if isin not in TITULOS or negocio["currency"] not in ("EUR", ""):
            continue
        momento = datetime.fromtimestamp(float(negocio["tradingDateTime"]), timezone.utc)
        preco, quantidade = float(negocio["price"]), float(negocio["volume"])
        if (momento.date() == dia and negocio.get("tradeId") and math.isfinite(preco) and preco > 0
                and math.isfinite(quantidade) and quantidade >= 1000):
            por_titulo[isin][negocio["tradeId"]] = preco
    for isin, negocios_titulo in por_titulo.items():
        valores = negocios_titulo.values()
        if len(valores) >= 2 and max(valores) / min(valores) <= 1.04:
            yield isin, median(valores)


def carregar(conn, cont, args, cliente):
    base = args.data_base or calculo.data_base_padrao(date.today())
    inicio = calculo.subtrair_anos(base, args.anos_precos or 20).replace(day=1)
    pasta = Path(args.arquivo) if args.arquivo else None
    indice = json.loads((pasta / "index.json").read_bytes()) if pasta else cliente.json(f"{ORIGEM}/index.json")
    series = {}
    for dia, arquivo in arquivos(indice, cliente, pasta, "xetra", inicio, base):
        for isin, preco in fechamentos(negocios(arquivo, dia, "XETR"), dia).items():
            if isin not in series:
                ativo = db.gravar_ativo(
                    conn, chave=f"de:isin:{isin}", fonte=FONTE, visto_em=cont.visto_em, nome=ACOES[isin],
                    tipo="acao", categoria="acoes-eu", moeda="EUR", mercado="Xetra",
                    categoria_confirmada=True, identificadores=[("isin", isin)])
                series[isin] = db.gravar_serie(conn, ativo, FONTE, "fechamento", "EUR", "preco", prioridade=10)
            cont.cotacoes += db.gravar_cotacoes(conn, series[isin], [(dia.isoformat(), preco)])
    if not series:
        raise RuntimeError("nenhum fechamento de ações da Xetra disponível no arquivo da Sparcero")
    precos_mensais = defaultdict(dict)
    for dia, arquivo in arquivos(indice, cliente, pasta, "stuttgart", inicio, base, por_mes=3):
        for isin, preco in precos_titulos(negocios(arquivo, dia, "XSTU"), dia):
            precos_mensais[isin].setdefault((dia.year, dia.month), (dia.isoformat(), preco))
    for isin, cotacoes in precos_mensais.items():
        emissor, cupom, vencimento = TITULOS[isin]
        vencido = vencimento <= date.today().isoformat()
        exibicao = f"{cupom:g}".replace(".", ",")
        ativo = db.gravar_ativo(
            conn, chave=f"de:isin:{isin}", fonte=FONTE, visto_em=cont.visto_em,
            nome=f"{emissor} {exibicao}% {date.fromisoformat(vencimento):%d/%m/%Y}",
            tipo="titulo", categoria="renda-fixa-privada-int", moeda="EUR", mercado="Stuttgart",
            emissor=emissor, vencimento=vencimento, cupom=cupom / 100, categoria_confirmada=True,
            data_fim=vencimento if vencido else None,
            inativo_motivo=f"vencido em {vencimento}" if vencido else None,
            identificadores=[("isin", isin)])
        serie = db.gravar_serie(conn, ativo, FONTE, "pu", "EUR", "preco", prioridade=10)
        cont.cotacoes += db.gravar_cotacoes(conn, serie, sorted(cotacoes.values()))
    cont.ativos = len(series) + len(precos_mensais)
