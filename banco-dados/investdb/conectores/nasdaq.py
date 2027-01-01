"""Nasdaq Trader Symbol Directory: ações, ADRs, ETFs e fundos fechados listados nos EUA."""
from __future__ import annotations

import re
from pathlib import Path

from .. import db
from .comum import coluna, tabela

URLS = ["https://www.nasdaqtrader.com/dynamic/symdir/nasdaqlisted.txt",
        "https://www.nasdaqtrader.com/dynamic/symdir/otherlisted.txt"]
ESPELHOS = ["https://raw.githubusercontent.com/datasets/nasdaq-listings/main/data/nasdaq-listed-symbols.csv",
            "https://raw.githubusercontent.com/datasets/nyse-other-listings/main/data/other-listed.csv"]
BOLSAS = {"Q": "NASDAQ", "N": "NYSE", "A": "NYSE American", "P": "NYSE Arca", "Z": "Cboe BZX", "V": "IEX"}


def classificar(nome: str, etf: str):
    """(categoria, tipo) ou None para o que não é ação nem fundo (warrants, units, preferenciais, dívida)."""
    n = nome.lower()
    if etf == "Y":   # o campo ETF da bolsa também marca ETNs, que são dívida
        return None if re.search(r"\betns?\b|exchange[- ]traded notes?", n) else ("etfs-us", "etf")
    if re.search(r"(?i:(american|global) depositary)|\bADS\b|\bADRs?\b", nome) and not re.search(r"warrant|\bnotes?\b|debenture", n):
        return "acoes-us", "adr"
    if re.search(r"\bwarrants?\b|\brights?\b|- units?\.?$|\bunits?, each consisting", n):
        return None
    if re.search(r"preferred|\bpfd\b|depositary shares|\bnotes?\b|\bbonds?\b|debentures?|\d\s?%|\bdue \d{4}", n):
        return None
    trust_de_renda = (re.search(r"\b(municipal|income|term|yield|dividend)\b.*\btrust\b", n)
                      and not re.search(r"realty|propert|real estate|mortgage", n))
    if re.search(r"closed[- ]end fund|\bfund\b", n) or trust_de_renda:
        return "fundos-int", "cef"
    return "acoes-us", "acao"


def parse_simbolos(dados: bytes):
    leitor = tabela(dados)
    f = leitor.fieldnames
    simbolo, nome = coluna(f, "Symbol", "ACT Symbol"), coluna(f, "Security Name")
    etf, teste = coluna(f, "ETF"), coluna(f, "Test Issue")
    bolsa = coluna(f, "Exchange", obrigatoria=False)
    for linha in leitor:
        s = (linha[simbolo] or "").strip()
        if s and not s.startswith("File Creation") and linha[teste] == "N":
            yield s, linha[nome].strip(), linha[etf], BOLSAS.get(linha[bolsa] if bolsa else "Q", "")


def carregar(conn, cont, args, cliente, fonte: str = "nasdaq") -> None:
    if args.arquivo:
        conteudos = [Path(a).read_bytes() for a in args.arquivo.split(",")]
    else:
        conteudos = [cliente.obter(u) for u in (ESPELHOS if fonte == "espelho-nasdaq" else URLS)]
    for dados in conteudos:
        for simbolo, nome, etf, bolsa in parse_simbolos(dados):
            classe = classificar(nome, etf)
            if classe is None:
                cont.ignorados += 1
                continue
            db.gravar_ativo(conn, chave=f"us:ticker:{simbolo}", fonte=fonte, visto_em=cont.visto_em, nome=nome,
                            categoria=classe[0], tipo=classe[1], moeda="USD", mercado=bolsa,
                            identificadores=[("ticker", simbolo, bolsa)])
            cont.ativos += 1
    if len(conteudos) == 2:   # só desativa ausentes quando as duas listas foram lidas
        db.desativar_ausentes(conn, fonte, cont.visto_em)
