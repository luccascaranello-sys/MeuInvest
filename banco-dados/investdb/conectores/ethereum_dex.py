"""Referência de Ether calculada a partir de negociações em blockchain pública."""
from __future__ import annotations

import csv
import json
import math
from concurrent.futures import ThreadPoolExecutor
from datetime import date, datetime, timedelta, timezone
from pathlib import Path
from statistics import median
from urllib.parse import quote, urlencode
from xml.etree import ElementTree as ET

from .. import calculo, db

FONTE = "ethereum-dex"
POOL = "0x88e6a0c2ddd26feeb64f039a2c41296fcb3f5640"
SWAP = "0xc42079f94a6350d7e6235f29174924f928cc2ac818eb64fed8004e115fbcca67"
ORIGEM = "https://aws-public-blockchain.s3.us-east-2.amazonaws.com"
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


def particao(cliente, dia):
    prefixo = f"v1.0/eth/logs/date={dia}/"
    query = urlencode({"list-type": 2, "prefix": prefixo})
    lista = ET.fromstring(cliente.obter(f"{ORIGEM}/?{query}"))
    if lista.findtext("{*}IsTruncated") != "false":
        raise ValueError(f"listagem incompleta dos eventos de Ethereum em {dia}")
    return [f"{ORIGEM}/{quote(chave, safe='=/')}" for chave in
            (x.text or "" for x in lista.findall(".//{*}Key"))
            if chave.startswith(prefixo) and chave.endswith(".parquet")]


def ponto(conectar, dia, arquivos):
    if not arquivos:
        return None
    fim = datetime.combine(dia + timedelta(days=1), datetime.min.time())
    with conectar() as consulta:
        consulta.execute("LOAD httpfs")
        linhas = consulta.execute(
            "SELECT data, block_number, log_index, transaction_hash, block_timestamp FROM read_parquet(?) "
            "WHERE block_timestamp >= ? AND block_timestamp < ? AND address = ? AND topics[1] = ?",
            [arquivos, fim - timedelta(minutes=30), fim, POOL, SWAP],
        ).fetchall()
    logs = [{"address": POOL, "topics": [SWAP], "data": dados, "blockNumber": hex(bloco),
             "logIndex": hex(indice), "transactionHash": tx,
             "timeStamp": hex(int(momento.replace(tzinfo=timezone.utc).timestamp()))}
            for dados, bloco, indice, tx, momento in linhas]
    return referencia(logs, int(fim.replace(tzinfo=timezone.utc).timestamp()))


def obter_pontos(cliente, desde, base):
    try:
        import duckdb
    except ImportError:
        raise RuntimeError("instale duckdb para consultar o histórico público de Ethereum") from None
    extensoes = Path(cliente.cache, "duckdb").resolve()

    def conectar():
        return duckdb.connect(config={"threads": 1, "extension_directory": str(extensoes)})

    with conectar() as consulta:
        consulta.execute("INSTALL httpfs")
    dias, mes = [], desde
    while mes <= base:
        dias.append(min(calculo.fim_de_mes(mes), base))
        mes = calculo.somar_meses(mes, 1)
    with ThreadPoolExecutor(max_workers=4) as pool:
        consultas = [pool.submit(ponto, conectar, dia, particao(cliente, dia)) for dia in dias]
        for dia, consulta in zip(dias, consultas):
            yield dia, consulta.result()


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
        for dia, preco in obter_pontos(cliente, desde, base):
            if preco is not None:
                pontos.append((dia.isoformat(), preco))
            else:
                cont.ignorados += 1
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
