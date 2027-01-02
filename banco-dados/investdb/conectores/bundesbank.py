"""Preços limpos mensais de títulos federais alemães, publicados pelo Bundesbank."""
from __future__ import annotations

import math
import re
from collections import Counter
from datetime import date, datetime, timedelta
from pathlib import Path
from urllib.parse import urljoin
from xml.etree import ElementTree as ET
from zipfile import ZipFile

from .. import calculo, db
from .comum import ler_xlsx

FONTE = "bundesbank"
ORIGEM = "https://www.bundesbank.de"
ARQUIVO = ORIGEM + "/action/en/810710/bbksearch?pageNumString={}&query=%2A"
PLANILHA = re.compile(r'href="(/resource/blob/[^"]*/(?:current-prices-yields-)?(\d{4})-(\d{2})-excel-data\.xlsx)"')
TIPOS = {"DBR": "Bund", "OBL": "Bobl", "BKO": "Schatz"}
TIPOS_ANTIGOS = {"Bund": "Bund", "Bobl": "Bobl", "BO": "Bobl", "Schatz": "Schatz", "BSA": "Schatz"}
_EXCEL = date(1899, 12, 30)


def links(html):
    return {date(int(ano), int(mes), 1): urljoin(ORIGEM, href)
            for href, ano, mes in PLANILHA.findall(html)}


def obter_planilhas(cliente, inicio, base):
    encontrados = set()
    for pagina in range(60):
        doc = cliente.obter(ARQUIVO.format(pagina)).decode("utf-8")
        urls = links(doc)
        if not urls:
            if pagina == 0:
                raise RuntimeError("o índice do Bundesbank não devolveu planilhas XLSX")
            return
        for mes, url in sorted(urls.items(), reverse=True):
            if inicio.replace(day=1) <= mes <= base and mes not in encontrados:
                encontrados.add(mes)
                yield cliente.baixar(url, imutavel=calculo.fim_de_mes(mes) < base)
        if min(urls) <= inicio.replace(day=1):
            return


def precos(arquivo, base):
    with ZipFile(arquivo) as planilha:
        livro = ET.fromstring(planilha.read("xl/workbook.xml"))
    datas = {}
    abas = [elemento.get("name", "") for elemento in livro.findall(".//{*}sheet")]
    for aba in abas:
        for formato in ("%d.%m.%Y", "%d.%m.%y"):
            try:
                datas[datetime.strptime(aba, formato).date()] = aba
                break
            except ValueError:
                continue
    if datas:
        # Algumas planilhas têm uma aba isolada com o mês digitado incorretamente.
        competencia = Counter((d.year, d.month) for d in datas).most_common(1)[0][0]
        dia = max((d for d in datas if (d.year, d.month) == competencia and d <= base), default=None)
        if dia is None:
            return
        linhas = ler_xlsx(arquivo, datas[dia])
    elif abas == ["Renditetabelle"]:
        linhas = ler_xlsx(arquivo, abas[0])
        titulo = " ".join(c for linha in linhas[:2] for c in linha)
        data_titulo = re.search(r"\b(\d{2}\.\d{2}\.\d{2})(?!\d)", titulo)
        if not data_titulo:
            raise ValueError("data ausente no título da planilha do Bundesbank")
        dia = datetime.strptime(data_titulo[1], "%d.%m.%y").date()
        if dia > base:
            return
    else:
        raise ValueError("nenhuma aba de data no arquivo do Bundesbank")
    for isin, tipo, cupom, venc, valor in linhas_de_titulos(linhas):
        if not re.fullmatch(r"DE[A-Z0-9]{10}", isin) or not tipo:
            continue
        try:
            vencimento = (datetime.strptime(venc, "%d.%m.%Y").date() if "." in venc
                          else _EXCEL + timedelta(days=int(venc)))
            preco, taxa = float(valor), float(cupom)
        except (ValueError, OverflowError):
            continue
        if dia < vencimento and math.isfinite(preco) and preco > 0 and math.isfinite(taxa):
            yield isin, tipo, vencimento, taxa, dia, preco


def linhas_de_titulos(linhas):
    cabecalhos = [[c.split("\n")[0].strip() for c in linha] for linha in linhas[:5]]
    cab = next((c for c in cabecalhos if {"ISIN", "Coupon", "Description", "Maturity"} <= set(c)), None)
    if cab:
        coluna_preco = next(i for i, nome in enumerate(cab) if re.fullmatch(r"Price(?: \d+\))?", nome))
        colunas = [cab.index(nome) for nome in ("ISIN", "Coupon", "Description", "Maturity")] + [coluna_preco]
        for linha in linhas:
            if len(linha) > max(colunas):
                isin, cupom, descricao, venc, valor = (linha[i] for i in colunas)
                tipo = TIPOS.get(descricao.split(" ", 1)[0])
                if tipo and "I/L" not in descricao:
                    yield isin, tipo, cupom, venc, valor
        return
    antigo = any(len(c) > 8 and c[1].startswith("ISIN ") and c[5] in ("Maturity", "Fälligkeit")
                 for c in cabecalhos)
    preco_antigo = any(len(c) > 8 and c[8].startswith(("Price ", "Kurs ")) for c in cabecalhos)
    if not (antigo and preco_antigo):
        raise ValueError("cabeçalho de preços limpos do Bundesbank não reconhecido")
    for linha in linhas:
        if len(linha) > 8 and re.fullmatch(r"DE[A-Z0-9]{3}", linha[0]):
            descricao = linha[4].strip()
            tipo = TIPOS_ANTIGOS.get(descricao.split(" ", 1)[0])
            if tipo and not re.search(r"infl|I/L|index|\bILB\b", descricao, re.I):
                yield "".join(linha[:3]), tipo, linha[3], linha[5], linha[8]


def carregar(conn, cont, args, cliente):
    base = args.data_base or calculo.data_base_padrao(date.today())
    inicio = calculo.subtrair_anos(base, args.anos_precos or 20)
    if args.arquivo:
        caminho = Path(args.arquivo)
        arquivos = sorted(caminho.glob("*excel-data.xlsx")) if caminho.is_dir() else [caminho]
    else:
        arquivos = obter_planilhas(cliente, inicio, base)
    ativos = {}
    for arquivo in arquivos:
        for isin, tipo, venc, cupom, dia, preco in precos(arquivo, base):
            if isin not in ativos:
                ativo = db.gravar_ativo(
                    conn, chave=f"de:isin:{isin}", fonte=FONTE, visto_em=cont.visto_em, tipo="titulo",
                    nome=f"{tipo} Alemanha {cupom:g}% {venc:%d/%m/%Y}", moeda="EUR", mercado="Frankfurt",
                    categoria="renda-fixa-publica-int", vencimento=venc.isoformat(), cupom=cupom / 100,
                    data_fim=venc.isoformat() if venc <= date.today() else None,
                    inativo_motivo=f"vencido em {venc}" if venc <= date.today() else None,
                    identificadores=[("isin", isin)])
                ativos[isin] = db.gravar_serie(conn, ativo, FONTE, "pu", "EUR", "preco", prioridade=10)
            cont.cotacoes += db.gravar_cotacoes(conn, ativos[isin], [(dia.isoformat(), preco)])
    cont.ativos = len(ativos)
    if not ativos:
        raise RuntimeError("nenhum preço válido de título federal alemão")
