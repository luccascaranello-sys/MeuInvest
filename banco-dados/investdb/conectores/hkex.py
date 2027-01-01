"""HKEX List of Securities (XLSX). A URL abaixo não pôde ser conferida: use --arquivo se ela mudar."""
from __future__ import annotations

from pathlib import Path

from .. import db
from .comum import coluna, ler_xlsx

URL = "https://www.hkex.com.hk/eng/services/trading/securities/securitieslists/ListOfSecurities.xlsx"
CATEGORIAS = {"equity": ("acoes-outros", "acao"), "real estate investment trusts": ("reits-int", "reit"),
              "exchange traded products": ("etfs-int", "etf")}


def parse(linhas: list):
    inicio = next((i for i, l in enumerate(linhas) if any(str(c).strip().lower() == "stock code" for c in l)), None)
    if inicio is None:
        raise ValueError("cabeçalho 'Stock Code' não encontrado na planilha da HKEX")
    cabecalho = [str(c).strip() for c in linhas[inicio]]
    colunas = {n: cabecalho.index(coluna(cabecalho, n)) for n in ("Stock Code", "Name of Securities", "Category")}
    for l in linhas[inicio + 1:]:
        l = list(l) + [""] * (len(cabecalho) - len(l))
        codigo, nome = str(l[colunas["Stock Code"]]).strip(), str(l[colunas["Name of Securities"]]).strip()
        classe = CATEGORIAS.get(str(l[colunas["Category"]]).strip().lower())
        if codigo and nome and classe:
            yield codigo.split(".")[0].zfill(5), nome, classe


def carregar(conn, cont, args, cliente) -> None:
    arquivo = Path(args.arquivo) if args.arquivo else cliente.baixar(URL)
    for codigo, nome, (categoria, tipo) in parse(ler_xlsx(arquivo)):
        db.gravar_ativo(conn, chave=f"hkex:code:{codigo}", fonte="hkex", visto_em=cont.visto_em, nome=nome,
                        categoria=categoria, tipo=tipo, moeda="HKD", mercado="XHKG",
                        identificadores=[("ticker", codigo, "XHKG")])
        cont.ativos += 1
    db.desativar_ausentes(conn, "hkex", cont.visto_em)
