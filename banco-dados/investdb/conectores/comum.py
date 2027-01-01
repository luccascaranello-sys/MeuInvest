"""Leitura de formatos (CSV, ZIP, XLSX, números, datas). Nada é extraído para o disco."""
from __future__ import annotations

import csv
import io
import re
import unicodedata
import zipfile
import xml.etree.ElementTree as ET
from datetime import datetime


def decodificar(dados: bytes) -> str:
    try:
        return dados.decode("utf-8-sig")
    except UnicodeDecodeError:
        return dados.decode("latin-1")


def tabela(dados, delimitador: str | None = None) -> csv.DictReader:
    texto = decodificar(dados) if isinstance(dados, bytes) else dados
    delimitador = delimitador or max(";|\t,", key=texto.split("\n", 1)[0].count)
    return csv.DictReader(io.StringIO(texto, newline=""), delimiter=delimitador)


def tabelas_do_zip(caminho, padrao: str, delimitador: str = ";", encoding: str = "latin-1"):
    with zipfile.ZipFile(caminho) as z:
        nomes = sorted(n for n in z.namelist() if re.search(padrao, n, re.I))
        if not nomes:
            raise ValueError(f"nenhum arquivo '{padrao}' no ZIP; conteúdo: {z.namelist()[:10]}")
        for nome in nomes:
            with z.open(nome) as bruto:
                yield nome, csv.DictReader(io.TextIOWrapper(bruto, encoding=encoding, newline=""),
                                           delimiter=delimitador, quoting=csv.QUOTE_NONE)


def coluna(campos, *nomes, obrigatoria: bool = True):
    mapa = {(c or "").strip().lower(): c for c in campos or []}
    for nome in nomes:
        if nome.lower() in mapa:
            return mapa[nome.lower()]
    if obrigatoria:
        raise ValueError(f"coluna '{' | '.join(nomes)}' ausente; recebidas: {list(campos or [])}")
    return None


def numero(texto, virgula: bool = False):
    t = (texto or "").strip()
    if not t:
        return None
    return float(t.replace(".", "").replace(",", ".") if virgula else t)


def data_br(texto: str) -> str:
    return datetime.strptime(texto.strip(), "%d/%m/%Y").date().isoformat()


def digitos(texto) -> str:
    return re.sub(r"\D", "", texto or "")


def sem_acentos(texto: str) -> str:
    return unicodedata.normalize("NFKD", texto or "").encode("ascii", "ignore").decode()


def mediana(valores) -> float:
    v = sorted(valores)
    return (v[(len(v) - 1) // 2] + v[len(v) // 2]) / 2


_NS = "{http://schemas.openxmlformats.org/spreadsheetml/2006/main}"
_REL = "{http://schemas.openxmlformats.org/officeDocument/2006/relationships}"


def ler_xlsx(caminho, aba: str | None = None) -> list[list[str]]:
    with zipfile.ZipFile(caminho) as z:
        textos = []
        if "xl/sharedStrings.xml" in z.namelist():
            for si in ET.fromstring(z.read("xl/sharedStrings.xml")).iter(_NS + "si"):
                textos.append("".join(t.text or "" for t in si.iter(_NS + "t")))
        folha = "xl/worksheets/sheet1.xml"
        if aba:
            livro = ET.fromstring(z.read("xl/workbook.xml"))
            rid = next((s.get(_REL + "id") for s in livro.iter(_NS + "sheet") if s.get("name") == aba), None)
            if rid is None:
                raise ValueError(f"aba '{aba}' não encontrada")
            rels = ET.fromstring(z.read("xl/_rels/workbook.xml.rels"))
            alvo = next(r.get("Target") for r in rels if r.get("Id") == rid)
            folha = alvo.lstrip("/") if alvo.startswith("/") else "xl/" + alvo
        linhas = []
        for linha in ET.fromstring(z.read(folha)).iter(_NS + "row"):
            celulas = {}
            for c in linha.iter(_NS + "c"):
                indice = 0
                for letra in re.match(r"[A-Z]+", c.get("r")).group():
                    indice = indice * 26 + ord(letra) - 64
                v = c.find(_NS + "v")
                if c.get("t") == "s" and v is not None:
                    valor = textos[int(v.text)]
                elif c.get("t") == "inlineStr":
                    valor = "".join(t.text or "" for t in c.iter(_NS + "t"))
                else:
                    valor = v.text if v is not None else ""
                celulas[indice - 1] = valor
            linhas.append([celulas.get(i, "") for i in range(max(celulas, default=-1) + 1)])
        return linhas


PADRAO = dict(arquivo=None, cadastro=None, cupons=None, etfs=None, desde=None, anos_precos=None, limite=None,
              tickers=None, confirmo_licenca=False, cobertura_desde=None, cobertura_ate=None, data_base=None)


def argumentos(**kw):
    """Opções de um conector (usado pela linha de comando e pelos testes)."""
    from types import SimpleNamespace
    return SimpleNamespace(**{**PADRAO, **kw})
