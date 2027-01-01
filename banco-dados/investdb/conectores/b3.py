"""B3 COTAHIST (layout oficial de 245 posições). Preços sem ajuste por proventos.

Atenção à licença: os dados são da B3 e a distribuição exige autorização; o export não os publica por padrão.
"""
from __future__ import annotations

import io
import re
import zipfile
from datetime import date, timedelta
from pathlib import Path

from .. import db
from .comum import tabela

URL = "https://bvmf.bmfbovespa.com.br/InstDados/SerHist/COTAHIST_A{ano}.ZIP"
BDI_ACOES = {"02", "05", "06", "07", "08", "09", "11"}   # inclui empresas em recuperação/concordata


def classificar(bdi: str, especi: str):
    base = especi.split()[0] if especi.split() else ""
    if bdi == "12":
        return "fiis-br", "fii"
    if base.startswith("DR") or base == "BDR":
        return "acoes-outros", "bdr"
    if bdi in BDI_ACOES and re.fullmatch(r"ON|PN[A-Z]?|UNT", base):
        return "acoes-br", "acao"
    if bdi == "14" and base == "CI":
        return None, "cota_listada"   # ETF, FIP, FI-Infra etc.: só vira ETF se confirmado
    return None


def parse_cotahist(linhas):
    for linha in linhas:
        if linha[:2] != "01" or linha[24:27] != "010":   # só mercado à vista
            continue
        classe = classificar(linha[10:12], linha[39:49])
        if classe is None:
            continue
        fator = int(linha[210:217] or 1) or 1             # FATCOT: preço por lote de N papéis
        yield {"data": f"{linha[2:6]}-{linha[6:8]}-{linha[8:10]}", "ticker": linha[12:24].strip(),
               "nome": f"{linha[27:39].strip()} {linha[39:49].strip()}".strip(), "isin": linha[230:242].strip(),
               "categoria": classe[0], "tipo": classe[1], "preco": int(linha[108:121]) / 100 / fator}


def _linhas(caminho: Path):
    with zipfile.ZipFile(caminho) as z:
        for nome in z.namelist():
            with z.open(nome) as bruto:
                yield from io.TextIOWrapper(bruto, encoding="latin-1")


def carregar(conn, cont, args, cliente) -> None:
    etfs = set()
    if args.etfs:   # lista de tickers confirmados como ETF (exportada do site da B3)
        leitor = tabela(Path(args.etfs).read_bytes())
        etfs = {(linha.get("ticker") or "").strip().upper() for linha in leitor}
    if args.arquivo:
        arquivos = [Path(args.arquivo)]
    else:
        hoje = date.today()
        arquivos = [cliente.baixar(URL.format(ano=a), imutavel=a < hoje.year)
                    for a in range(args.desde or 2005, hoje.year + 1)]
    ultima_data = ""
    for arquivo in arquivos:   # um ano por vez para limitar memória
        ativos: dict = {}
        for r in parse_cotahist(_linhas(arquivo)):
            a = ativos.setdefault(r["isin"] or r["ticker"], {"precos": {}, "ultimo": r, "tickers": set()})
            a["precos"][r["data"]] = r["preco"]
            a["tickers"].add(r["ticker"])
            if r["data"] >= a["ultimo"]["data"]:
                a["ultimo"] = r
        for chave, a in ativos.items():
            r = a["ultimo"]
            categoria, tipo = r["categoria"], r["tipo"]
            if tipo == "cota_listada" and r["ticker"] in etfs:
                categoria, tipo = "etfs-br", "etf"
            ident = [("isin", r["isin"])] + [("ticker", t, "B3") for t in a["tickers"]]
            ativo = db.gravar_ativo(conn, chave=f"b3:isin:{chave}", fonte="b3-cotahist", visto_em=cont.visto_em,
                                    nome=r["nome"], tipo=tipo, categoria=categoria, moeda="BRL", mercado="B3",
                                    identificadores=ident)
            serie = db.gravar_serie(conn, ativo, "b3-cotahist", "fechamento", "BRL", "preco", prioridade=10)
            cont.cotacoes += db.gravar_cotacoes(conn, serie, sorted(a["precos"].items()))
            ultima_data = max(ultima_data, r["data"])
    if not ultima_data:
        raise RuntimeError("nenhum registro reconhecido no COTAHIST")
    cont.ativos += conn.execute("SELECT COUNT(*) FROM series WHERE fonte_id='b3-cotahist'").fetchone()[0]
    # Sem negócios há mais de 90 dias: marca como inativo, mantendo o histórico.
    corte = (date.fromisoformat(ultima_data) - timedelta(days=90)).isoformat()
    ultimos = conn.execute("SELECT s.ativo_id, MAX(c.data) FROM series s JOIN cotacoes c ON c.serie_id=s.id "
                           "WHERE s.fonte_id='b3-cotahist' GROUP BY s.ativo_id").fetchall()
    for ativo_id, ultima in ultimos:
        if ultima < corte:
            conn.execute("UPDATE ativos SET ativo=0, data_fim=?, motivo_inativo=? WHERE id=?",
                         (ultima, f"sem negócios desde {ultima} (possível deslistagem ou troca de código)", ativo_id))
