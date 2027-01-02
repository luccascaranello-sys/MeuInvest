"""Cotas patrimoniais de ETFs de Santiago e taxas cambiais de referência do BIS."""
from __future__ import annotations

import csv
import io
import math
import zipfile
from datetime import date, datetime
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import urlencode

from .. import calculo, db

FONTE = "cmf-chile"
CAMBIO = "bis-xru"
CMF = ("https://www.cmfchile.cl/institucional/mercados/entidad.php?control=svs&grupo=&mercado=V"
       "&pestania=7&row=&rut={}&tipoentidad=FIRES&vig=VI")
BIS = "https://data.bis.org/static/bulk/WS_XRU_csv_col.zip"
ATIVOS = {
    "9705": ("CFIETFCC", "Singular Chile Corporativo", None),
    "9706": ("CFIETFGE", "Singular Global Equities", None),
    "10150": ("CFINASDAQ", "Singular Nasdaq 100", None),
    "10218": ("CFISP500", "Singular S&P 500", date(2023, 3, 31)),
    "10640": ("CFIETFLP", "Singular Chile Largo Plazo", None),
    "10748": ("CFIETFIPSA", "Singular MSCI IPSA", None),
}


class _Cotas(HTMLParser):
    def __init__(self):
        super().__init__()
        self.linhas = []
        self.linha = None
        self.celula = None
        self.na_tabela = False

    def handle_comment(self, data):
        marcador = data.strip()
        if marcador == "begin inc/valores_cuota/fondos_inversion.php":
            self.na_tabela = True
        elif marcador == "end inc/valores_cuota/fondos_inversion.php":
            self.na_tabela = False

    def handle_starttag(self, tag, attrs):
        if self.na_tabela and tag == "tr":
            self.linha = []
        elif tag in ("th", "td") and self.linha is not None:
            self.celula = []

    def handle_data(self, data):
        if self.celula is not None:
            self.celula.append(data)

    def handle_endtag(self, tag):
        if tag in ("th", "td") and self.celula is not None:
            self.linha.append("".join(self.celula).strip())
            self.celula = None
        elif tag == "tr" and self.linha is not None:
            self.linhas.append(self.linha)
            self.linha = None


def cotas(dados: bytes, desde: date, base: date) -> dict[str, float]:
    tabela = _Cotas()
    tabela.feed(dados.decode("utf-8"))
    if not tabela.linhas or tabela.linhas[0][:4] != ["Fecha", "Serie", "Moneda", "Valor Libro"]:
        raise RuntimeError("a CMF não devolveu a tabela esperada de valores patrimoniais")
    pontos = {}
    for linha in tabela.linhas[1:]:
        if len(linha) != 10 or linha[1] != "UNICA" or linha[-1] != "CMF":
            continue
        dia = datetime.strptime(linha[0], "%d/%m/%Y").date()
        if not desde <= dia <= base or dia.weekday() >= 5 or not linha[2]:
            continue
        if linha[2] != "$$":
            raise RuntimeError(f"moeda inesperada na tabela de cotas da CMF em {dia}")
        valor = float(linha[3].replace(".", "").replace(",", "."))
        chave = dia.isoformat()
        if not math.isfinite(valor) or valor <= 0 or pontos.get(chave, valor) != valor:
            raise RuntimeError(f"valor patrimonial inválido ou divergente na CMF em {dia}")
        pontos[chave] = valor
    return pontos


def cambio(dados: bytes, desde: date, base: date) -> dict[str, float]:
    with zipfile.ZipFile(io.BytesIO(dados)) as arquivo:
        with io.TextIOWrapper(arquivo.open("WS_XRU_csv_col.csv"), encoding="utf-8-sig") as csv_bis:
            leitor = csv.reader(csv_bis)
            cabecalho = next(leitor)
            if cabecalho[:7:2] != ["FREQ", "REF_AREA", "CURRENCY", "COLLECTION"]:
                raise RuntimeError("o BIS não devolveu o formato esperado de taxas bilaterais")
            chaves = {("D", "CL", "CLP", "A"), ("D", "BR", "BRL", "A")}
            linhas = {}
            for linha in leitor:
                chave = tuple(linha[:7:2])
                if chave in chaves:
                    if chave[2] in linhas:
                        raise RuntimeError(f"série de câmbio duplicada no BIS para {chave[2]}")
                    linhas[chave[2]] = linha
    if linhas.keys() != {"BRL", "CLP"}:
        raise RuntimeError("faltam as séries diárias de BRL e CLP no BIS")
    brl, clp = linhas["BRL"], linhas["CLP"]
    pontos = {}
    for dia, reais, pesos in zip(cabecalho, brl, clp, strict=True):
        if len(dia) != 10 or not desde.isoformat() <= dia <= base.isoformat():
            continue
        if reais in ("", "NaN") or pesos in ("", "NaN"):
            continue
        reais, pesos = float(reais), float(pesos)
        if not all(math.isfinite(valor) and valor > 0 for valor in (reais, pesos)):
            raise RuntimeError(f"taxa cambial inválida no BIS em {dia}")
        pontos[dia] = reais / pesos
    return pontos


def baixar_cotas(cliente, registro, desde, base):
    campos = {}
    for sufixo, dia in (("1", desde), ("2", base)):
        campos.update({f"dia{sufixo}": dia.strftime("%d"), f"mes{sufixo}": dia.strftime("%m"),
                       f"anio{sufixo}": dia.strftime("%Y")})
    campos.update(sub_consulta_fi="Consultar", enviado="1")
    url = CMF.format(registro)
    return cliente.obter(url, {"Referer": url}, dados=urlencode(campos).encode(), max_bytes=6_000_000)


def carregar(conn, cont, args, cliente):
    base = args.data_base or calculo.data_base_padrao(date.today())
    desde = calculo.subtrair_anos(base, args.anos_precos or 10).replace(day=1)
    pasta = Path(args.arquivo) if args.arquivo else None
    arquivo = (pasta / "bis-clp.zip").read_bytes() if pasta else cliente.obter(BIS, max_bytes=20_000_000)
    taxas = cambio(arquivo, desde, base)
    if not calculo.localizar(sorted(taxas.items()), base):
        raise RuntimeError("sem taxas recentes do BIS para converter CLP em BRL")
    ativo = db.gravar_ativo(conn, chave="fx:CLP", fonte=CAMBIO, visto_em=cont.visto_em,
                           nome="Peso chileno", tipo="moeda", categoria=None, moeda="BRL",
                           identificadores=[("moeda", "CLP")])
    serie = db.gravar_serie(conn, ativo, CAMBIO, "spot", "BRL", "preco", prioridade=10)
    cont.cotacoes += db.gravar_cotacoes(conn, serie, sorted(taxas.items()))
    for registro, (ticker, nome, inicio) in ATIVOS.items():
        inicio = max(desde, inicio) if inicio else desde
        if inicio > base:
            continue
        arquivo = ((pasta / f"cmf-{registro}-cotas.html").read_bytes() if pasta else
                   baixar_cotas(cliente, registro, inicio, base))
        pontos = cotas(arquivo, inicio, base)
        pontos = sorted((dia, pontos[dia]) for dia in pontos.keys() & taxas.keys())
        if not calculo.localizar(pontos, base):
            raise RuntimeError(f"sem cotas confirmadas para {ticker} no intervalo consultado")
        ativo = db.gravar_ativo(
            conn, chave=f"cmf-chile:run:{registro}", fonte=FONTE, visto_em=cont.visto_em, nome=nome,
            tipo="etf", categoria="etfs-int", moeda="CLP", mercado="Bolsa de Santiago",
            identificadores=[("ticker", ticker, "Bolsa de Santiago")], categoria_confirmada=True)
        serie = db.gravar_serie(conn, ativo, FONTE, "cota", "CLP", "preco", prioridade=10,
                               perspectiva="patrimonial")
        cont.cotacoes += db.gravar_cotacoes(conn, serie, pontos)
        cont.ativos += 1
