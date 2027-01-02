"""Referência mensal de Bitcoin a partir de negócios BTC/USD na rede Bisq."""
from __future__ import annotations

import math
from collections import defaultdict
from datetime import date, datetime, timedelta, timezone
from statistics import median, quantiles
from urllib.parse import urlencode

from .. import calculo, db
from .cripto import gravar

FONTE = "bisq"
URL = "https://markets.bisq.network/api/trades?"
INICIO = date(2016, 4, 1)


def referencia(negocios, inicio, fim):
    if not isinstance(negocios, list) or len(negocios) >= 2000:
        raise ValueError("resposta incompleta da API Bisq")
    por_dia = defaultdict(list)
    for negocio in negocios:
        dia = datetime.fromtimestamp(int(negocio["trade_date"]) / 1000, timezone.utc).date()
        preco, volume = float(negocio["price"]), float(negocio["amount"])
        if inicio <= dia <= fim and math.isfinite(preco) and preco > 0 and math.isfinite(volume) and volume > 0:
            por_dia[dia].append(preco)
    for dia, precos in sorted(por_dia.items(), reverse=True):
        if len(precos) < 5:
            continue
        primeiro, _, terceiro = quantiles(precos, method="inclusive")
        if terceiro / primeiro <= 1.10:
            return dia.isoformat(), median(precos)
    return None


def instante(dia):
    return int(datetime.combine(dia, datetime.min.time(), tzinfo=timezone.utc).timestamp())


def ponto(cliente, fim):
    inicio = max(fim - timedelta(days=2), fim.replace(day=1))
    params = {"market": "btc_usd", "limit": 2000, "timestamp_from": instante(inicio),
              "timestamp_to": instante(fim + timedelta(days=1)) - 1}
    return referencia(cliente.json(URL + urlencode(params)), inicio, fim)


def carregar(conn, cont, args, cliente):
    base = args.data_base or calculo.data_base_padrao(date.today())
    mes = max(INICIO, calculo.subtrair_anos(base, args.anos_precos or 20).replace(day=1))
    inicio = mes.isoformat()
    pontos = []
    while mes <= base:
        amostra = ponto(cliente, min(calculo.fim_de_mes(mes), base))
        if amostra:
            pontos.append(amostra)
        else:
            cont.ignorados += 1
        mes = calculo.somar_meses(mes, 1)
    if not pontos:
        raise RuntimeError("nenhuma janela mensal de Bitcoin com negociações concordantes")
    conn.execute("DELETE FROM cotacoes WHERE serie_id IN (SELECT s.id FROM series s JOIN ativos a "
                 "ON a.id=s.ativo_id WHERE a.chave='crypto:BTC' AND s.fonte_id=?) AND data BETWEEN ? AND ?",
                 (FONTE, inicio, base.isoformat()))
    gravar(conn, cont, "btc", FONTE, pontos, 20)
