"""Petróleo à vista (EIA) e metais em média mensal (Banco Mundial, Pink Sheet)."""
from __future__ import annotations

import os
import re
from datetime import date
from pathlib import Path

from .. import calculo, db
from .comum import ler_xlsx

EIA = ("https://api.eia.gov/v2/petroleum/pri/spt/data/?api_key={k}&frequency=daily&data%5B0%5D=value"
       "&facets%5Bseries%5D%5B%5D={s}&sort%5B0%5D%5Bcolumn%5D=period&sort%5B0%5D%5Bdirection%5D=asc"
       "&offset={o}&length=5000")
PINK_SHEET = ("https://thedocs.worldbank.org/en/doc/74e8be41ceb20fa0da750cda2f6b9e4e-0050012026/"
              "related/CMO-Historical-Data-Monthly.xlsx")
ATIVOS = {"brent": ("commodities-petroleo", "Petróleo Brent (à vista, US$/barril)", "RBRTE"),
          "wti": ("commodities-petroleo", "Petróleo WTI Cushing (à vista, US$/barril)", "RWTC"),
          "ouro": ("commodities-ouro", "Ouro (US$/onça troy)", "Gold"),
          "prata": ("commodities-prata", "Prata (US$/onça troy)", "Silver")}


def gravar(conn, cont, codigo: str, fonte: str, tipo_serie: str, pontos, prioridade: int) -> None:
    categoria, nome, referencia = ATIVOS[codigo]
    ativo = db.gravar_ativo(conn, chave=f"commodity:{codigo}", fonte=fonte, visto_em=cont.visto_em, nome=nome,
                            tipo="commodity", categoria=categoria, moeda="USD",
                            identificadores=[("codigo", referencia)])
    serie = db.gravar_serie(conn, ativo, fonte, tipo_serie, "USD", "preco", prioridade=prioridade)
    cont.ativos += 1
    cont.cotacoes += db.gravar_cotacoes(conn, serie, pontos)


def parse_eia(doc) -> list:
    return [(x["period"], float(x["value"])) for x in doc["response"]["data"] if x.get("value") not in (None, "")]


def carregar_eia(conn, cont, args, cliente) -> None:
    chave = os.environ.get("EIA_API_KEY")
    if not chave:
        raise RuntimeError("defina EIA_API_KEY (chave gratuita em eia.gov/opendata)")
    for codigo in ("brent", "wti"):
        pontos, deslocamento = [], 0
        while True:
            doc = cliente.json(EIA.format(k=chave, s=ATIVOS[codigo][2], o=deslocamento))
            pontos += parse_eia(doc)
            deslocamento += 5000
            if deslocamento >= int(doc["response"].get("total", 0)):
                break
        gravar(conn, cont, codigo, "eia", "spot", pontos, 10)


def parse_pinksheet(linhas: list):
    cab = next((i for i, l in enumerate(linhas)
                if {"Gold", "Silver"} <= {str(c).strip() for c in l}), None)
    if cab is None:
        raise ValueError("colunas 'Gold' e 'Silver' não encontradas na planilha do Banco Mundial")
    nomes = [str(c).strip() for c in linhas[cab]]
    for l in linhas[cab + 1:]:
        m = re.fullmatch(r"(\d{4})M(\d{2})", str(l[0]).strip()) if l else None
        if not m:
            continue
        data = calculo.fim_de_mes(date(int(m[1]), int(m[2]), 1)).isoformat()
        for codigo, coluna_nome in (("ouro", "Gold"), ("prata", "Silver")):
            try:
                yield codigo, data, float(l[nomes.index(coluna_nome)])
            except (ValueError, IndexError):
                continue


def carregar_worldbank(conn, cont, args, cliente) -> None:
    url = os.environ.get("WORLDBANK_XLSX_URL") or PINK_SHEET
    arquivo = Path(args.arquivo) if args.arquivo else cliente.baixar(url)
    pontos = {"ouro": [], "prata": []}
    for codigo, data, valor in parse_pinksheet(ler_xlsx(arquivo, "Monthly Prices")):
        pontos[codigo].append((data, valor))
    for codigo, serie in pontos.items():
        gravar(conn, cont, codigo, "worldbank", "media_mensal", serie, 10)
