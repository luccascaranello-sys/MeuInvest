"""Referência de Ether calculada a partir de negociações em blockchain pública."""
from __future__ import annotations

import csv
import json
import math
from datetime import date, datetime, timedelta, timezone
from statistics import median

from .. import calculo, db

FONTE = "ethereum-dex"
POOL = "0x88e6a0c2ddd26feeb64f039a2c41296fcb3f5640"
SWAP = "0xc42079f94a6350d7e6235f29174924f928cc2ac818eb64fed8004e115fbcca67"
RPC = "https://eth.drpc.org/"
BLOCOS = "https://coins.llama.fi/block/ethereum/"
INICIO = date(2021, 6, 1)


def rpc(cliente, metodo, parametro):
    pedido = {"jsonrpc": "2.0", "id": 1, "method": metodo, "params": parametro}
    corpo = cliente.obter(RPC, {"Content-Type": "application/json"}, json.dumps(pedido).encode())
    resposta = json.loads(corpo)
    if "result" not in resposta:
        raise RuntimeError(f"consulta à Ethereum recusada: {resposta.get('error', {}).get('code')}")
    return resposta["result"]


def ponto_rpc(cliente, dia):
    corte = int(datetime.combine(dia + timedelta(days=1), datetime.min.time(), tzinfo=timezone.utc).timestamp())
    primeiro = cliente.json(f"{BLOCOS}{corte - 1801}")["height"]
    ultimo = cliente.json(f"{BLOCOS}{corte - 1}")["height"]
    logs, horarios, transacoes = [], {}, set()
    for ate in range(ultimo, primeiro - 1, -100):
        filtro = {"fromBlock": hex(max(primeiro, ate - 99)), "toBlock": hex(ate),
                  "address": POOL, "topics": [SWAP]}
        for evento in rpc(cliente, "eth_getLogs", [filtro]):
            if evento.get("removed"):
                continue
            momento = evento.get("blockTimestamp")
            if not momento:
                numero = evento["blockNumber"]
                if numero not in horarios:
                    horarios[numero] = rpc(cliente, "eth_getBlockByNumber", [numero, False])["timestamp"]
                momento = horarios[numero]
            evento["timeStamp"] = momento
            logs.append(evento)
            if corte - 1800 <= int(momento, 16) < corte:
                transacoes.add(evento["transactionHash"])
        if len(transacoes) >= 5:
            break
    return referencia(logs, corte)


def referencia(logs, corte):
    """Mediana dos preços após até cinco swaps distintos imediatamente antes do corte UTC."""
    ultimos = {}
    for log in logs:
        if log["address"].lower() != POOL or log["topics"][0].lower() != SWAP:
            continue
        momento = int(log["timeStamp"], 16)
        if not corte - 1800 <= momento < corte:
            continue
        ordem = momento, int(log["blockNumber"], 16), int(log["logIndex"], 16)
        dados = log["data"].removeprefix("0x")
        if len(dados) != 320:
            raise ValueError("formato do evento Swap da Uniswap não reconhecido")
        raiz = int(dados[128:192], 16)
        if not 0 < raiz < 2**160:
            raise ValueError("preço do pool fora da faixa de valores do contrato")
        # O preço do contrato é WETH por USDC em unidades mínimas. Invertemos a razão.
        preco = 10**12 * (2**96 / raiz)**2
        tx = log["transactionHash"]
        if tx not in ultimos or ordem > ultimos[tx][0]:
            ultimos[tx] = ordem, preco
    precos = [p for _, p in sorted(ultimos.values(), reverse=True)[:5]]
    if len(precos) < 3 or max(precos) / min(precos) > 1.03:
        return None
    return median(precos)


def ler_pontos(arquivo, inicio, base):
    pontos = {}
    with open(arquivo, newline="", encoding="utf-8-sig") as entrada:
        for d, valor in csv.reader(entrada):
            dia, preco = date.fromisoformat(d), float(valor)
            if (dia > base or dia != calculo.fim_de_mes(dia) or not math.isfinite(preco)
                    or preco <= 0 or dia in pontos):
                raise ValueError(f"data ou preço mensal inválido no arquivo de Ether em {dia}")
            if dia >= inicio:
                pontos[dia] = preco
    return [(dia.isoformat(), preco) for dia, preco in sorted(pontos.items())]


def carregar(conn, cont, args, cliente):
    base = args.data_base or calculo.data_base_padrao(date.today())
    desde = max(INICIO, calculo.subtrair_anos(base, args.anos_precos or 20).replace(day=1))
    if args.arquivo:
        pontos = ler_pontos(args.arquivo, desde, base)
    else:
        pontos = []
        mes = desde
        while mes <= base:
            dia = min(calculo.fim_de_mes(mes), base)
            preco = ponto_rpc(cliente, dia)
            if preco is not None:
                pontos.append((dia.isoformat(), preco))
            else:
                cont.ignorados += 1
            mes = calculo.somar_meses(mes, 1)
    if not pontos:
        raise RuntimeError("nenhuma janela mensal de Ether com negociações concordantes")
    ativo = db.gravar_ativo(
        conn, chave="crypto:ETH", fonte=FONTE, visto_em=cont.visto_em, nome="Ethereum (Ether)",
        tipo="cripto", categoria="cripto-eth", moeda="USD", mercado="Uniswap v3",
        identificadores=[("ticker", "ETH")])
    serie = db.gravar_serie(conn, ativo, FONTE, "fechamento", "USD", "preco", prioridade=20)
    # A janela de cada mês é fixa e pode ser recalculada caso o índice seja corrigido.
    conn.execute("DELETE FROM cotacoes WHERE serie_id=? AND data BETWEEN ? AND ?",
                 (serie, desde.isoformat(), base.isoformat()))
    cont.ativos = 1
    cont.cotacoes = db.gravar_cotacoes(conn, serie, pontos)
