"""Preços e proventos de fontes licenciadas: Tiingo (EUA) ou CSV fornecido por você (B3, Europa etc.)."""
from __future__ import annotations

import os
from collections import defaultdict
from datetime import date
from pathlib import Path

from .. import db
from .comum import tabela

TIINGO = "https://api.tiingo.com/tiingo/daily/{}/prices?startDate={}-01-01&format=json"


def parse_tiingo(doc):
    pontos, eventos = [], []
    for x in doc:
        d = x["date"][:10]
        pontos.append((d, float(x["close"])))          # close sem ajuste; proventos vão à parte
        if float(x.get("divCash") or 0) > 0:
            eventos.append({"data_ex": d, "tipo": "dividendo", "valor": float(x["divCash"])})
        fator = float(x.get("splitFactor") or 1)
        if fator != 1:
            eventos.append({"data_ex": d, "tipo": "desdobramento" if fator > 1 else "grupamento", "fator": fator})
    return sorted(pontos), eventos


def carregar_tiingo(conn, cont, args, cliente) -> None:
    token = os.environ.get("TIINGO_TOKEN")
    if not token or not args.confirmo_licenca:
        raise RuntimeError("defina TIINGO_TOKEN e use --confirmo-licenca (sua licença precisa permitir guardar "
                           "e exibir os dados)")
    tickers = args.tickers.split(",") if args.tickers else [r[0] for r in conn.execute(
        "SELECT i.valor FROM ativos a JOIN identificadores i ON i.ativo_id=a.id AND i.tipo='ticker' "
        "WHERE a.chave LIKE 'us:ticker:%' AND a.ativo=1 ORDER BY i.valor LIMIT ?", (args.limite or -1,))]
    for ticker in tickers:
        a = db.ativo_por(conn, "ticker", ticker)
        try:
            doc = cliente.json(TIINGO.format(ticker.replace(".", "-"), args.desde or 2005),
                               {"Authorization": f"Token {token}"}) if a else []
        except RuntimeError:
            doc = []
        pontos, eventos = parse_tiingo(doc)
        if not pontos:
            cont.ignorados += 1
            continue
        serie = db.gravar_serie(conn, a["id"], "tiingo", "fechamento", "USD", "preco", prioridade=10)
        cont.ativos += 1
        cont.cotacoes += db.gravar_cotacoes(conn, serie, pontos)
        cont.proventos += db.substituir_proventos(conn, a["id"], "tiingo", pontos[0][0], pontos[-1][0], eventos)


def _ativo(conn, linha: dict):
    if linha.get("chave"):
        a = conn.execute("SELECT * FROM ativos WHERE chave=?", (linha["chave"],)).fetchone()
    else:
        tipo = "isin" if linha.get("isin") else "ticker"
        a = db.ativo_por(conn, tipo, linha.get(tipo) or "")
    if a is None:
        raise ValueError(f"ativo do CSV não existe no banco: {linha}")
    return a


def carregar_csv_cotacoes(conn, cont, args, cliente) -> None:
    """Colunas: chave|isin|ticker, data, valor[, moeda, tipo]."""
    grupos = defaultdict(list)
    for linha in tabela(Path(args.arquivo).read_bytes()):
        a = _ativo(conn, linha)
        grupo = (a["id"], linha.get("moeda") or a["moeda"], linha.get("tipo") or "fechamento")
        grupos[grupo].append((date.fromisoformat(linha["data"]).isoformat(), float(linha["valor"])))
    for (ativo_id, moeda, tipo), pontos in grupos.items():
        serie = db.gravar_serie(conn, ativo_id, "csv-manual", tipo, moeda,
                                "total" if tipo == "indice" else "preco", prioridade=5)
        cont.ativos += 1
        cont.cotacoes += db.gravar_cotacoes(conn, serie, sorted(pontos))


def carregar_csv_proventos(conn, cont, args, cliente) -> None:
    """Colunas: chave|isin|ticker, data_ex, tipo, valor, fator. Linha sem data_ex só declara cobertura."""
    if not (args.cobertura_desde and args.cobertura_ate):
        raise RuntimeError("informe --cobertura-desde e --cobertura-ate (período em que o CSV está completo)")
    grupos = defaultdict(list)
    for linha in tabela(Path(args.arquivo).read_bytes()):
        eventos = grupos[_ativo(conn, linha)["id"]]
        if linha.get("data_ex"):
            eventos.append({"data_ex": date.fromisoformat(linha["data_ex"]).isoformat(), "tipo": linha["tipo"],
                            "valor": float(linha["valor"]) if linha.get("valor") else None,
                            "fator": float(linha["fator"]) if linha.get("fator") else None})
    for ativo_id, eventos in grupos.items():
        cont.proventos += db.substituir_proventos(conn, ativo_id, "csv-manual", args.cobertura_desde,
                                                  args.cobertura_ate, eventos)
