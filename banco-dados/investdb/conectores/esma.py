"""ESMA FIRDS: lista oficial de ações e ETFs negociados em plataformas da UE (sem preços)."""
from __future__ import annotations

import io
import xml.etree.ElementTree as ET
import zipfile
from datetime import date, timedelta
from pathlib import Path

from .. import db

INDICE = ("https://registers.esma.europa.eu/solr/esma_registers_firds_files/select?q=*"
          "&fq=publication_date:%5B{}T00:00:00Z+TO+{}T23:59:59Z%5D&wt=json&rows=500")
EUROPA = frozenset("AT BE BG CH CY CZ DE DK EE ES FI FO FR GB GG GI GR HR HU IE IM IS IT JE LI LT LU LV MC MT "
                   "NL NO PL PT RO SE SI SK".split())


def classificar(isin: str, cfi: str):
    pais = isin[:2]
    if pais in ("US", "BR"):          # cobertos pelas fontes nativas
        return None
    if cfi.startswith("ES"):
        return ("acoes-eu" if pais in EUROPA else "acoes-outros"), "acao"
    if cfi.startswith("CE"):
        return ("etfs-eu" if pais in EUROPA else "etfs-int"), "etf"
    return None


def _filho(el, nome):
    return None if el is None else next((c for c in el if c.tag.rsplit("}", 1)[-1] == nome), None)


def _texto(el, nome) -> str:
    achado = _filho(el, nome)
    return (achado.text or "").strip() if achado is not None else ""


def parse_firds(fluxo):
    for _, el in ET.iterparse(fluxo):
        if el.tag.rsplit("}", 1)[-1] != "RefData":
            continue
        geral, praca = _filho(el, "FinInstrmGnlAttrbts"), _filho(el, "TradgVnRltdAttrbts")
        yield {"isin": _texto(geral, "Id"), "nome": _texto(geral, "FullNm"), "cfi": _texto(geral, "ClssfctnTp"),
               "moeda": _texto(geral, "NtnlCcy"), "mic": _texto(praca, "Id"), "fim": _texto(praca, "TermntnDt")[:10]}
        el.clear()


def _arquivos(cliente):
    hoje = date.today()
    docs = cliente.json(INDICE.format(hoje - timedelta(days=13), hoje))["response"]["docs"]
    for prefixo in ("FULINS_E_", "FULINS_C_"):
        grupo = [d for d in docs if d["file_name"].startswith(prefixo)]
        if not grupo:
            raise RuntimeError(f"FIRDS sem arquivo {prefixo} nas últimas duas semanas")
        ultima = max(d["file_name"].split("_")[2] for d in grupo)
        for d in grupo:
            if d["file_name"].split("_")[2] == ultima:
                yield cliente.baixar(d["download_link"], imutavel=True)


def carregar(conn, cont, args, cliente) -> None:
    arquivos = [Path(a) for a in args.arquivo.split(",")] if args.arquivo else _arquivos(cliente)
    hoje, ativos = date.today().isoformat(), {}
    for arquivo in arquivos:
        with zipfile.ZipFile(arquivo) as z:
            for membro in z.namelist():
                with z.open(membro) as xml:
                    for r in parse_firds(io.BufferedReader(xml)):
                        classe = classificar(r["isin"], r["cfi"])
                        if classe is None:
                            continue
                        a = ativos.setdefault(r["isin"], {**r, "classe": classe, "vivo": False, "fim_max": ""})
                        a["vivo"] = a["vivo"] or not r["fim"] or r["fim"] >= hoje
                        a["fim_max"] = max(a["fim_max"], r["fim"])
    for isin, a in ativos.items():
        db.gravar_ativo(conn, chave=f"firds:isin:{isin}", fonte="esma", visto_em=cont.visto_em, nome=a["nome"],
                        categoria=a["classe"][0], tipo=a["classe"][1], moeda=a["moeda"] or None, mercado=a["mic"],
                        inativo_motivo=None if a["vivo"] else "negociação encerrada em todas as praças da UE",
                        data_fim=None if a["vivo"] else a["fim_max"], identificadores=[("isin", isin)])
        cont.ativos += 1
    if not args.arquivo:
        db.desativar_ausentes(conn, "esma", cont.visto_em)
