"""Tesouro dos EUA: lista (TreasuryDirect) e preço por data (FedInvest).

Premissa a conferir na 1ª carga: o preço do FedInvest é limpo. Somam-se os juros acumulados (Actual/Actual)
e os cupons do contrato são reinvestidos na data de pagamento. TIPS e FRN entram só na lista.
"""
from __future__ import annotations

import re
from datetime import date, timedelta
from urllib.parse import urlencode

from .. import calculo, db

TITULOS = "https://www.treasurydirect.gov/TA_WS/securities/search?type={}&format=json"
FEDINVEST = "https://www.treasurydirect.gov/GA-FI/FedInvest/selectSecurityPriceDate"
COM_PRECO = {"Bill", "Note", "Bond"}


def parse_titulos(doc) -> dict:
    titulos = {}
    for x in doc:
        cusip, venc = x.get("cusip"), (x.get("maturityDate") or "")[:10]
        emissao = (x.get("issueDate") or "")[:10]
        if not cusip or not venc or (cusip in titulos and titulos[cusip]["emissao"] <= emissao):
            continue
        titulos[cusip] = {"cusip": cusip, "tipo": x.get("type") or x.get("securityType"), "venc": venc,
                          "emissao": emissao, "cupom": float(x.get("interestRate") or 0) / 100}
    return titulos


def token_csrf(html: str) -> str:
    m = (re.search(r'name="_csrf"[^>]*value="([^"]+)"', html)
         or re.search(r'value="([^"]+)"[^>]*name="_csrf"', html))
    if not m:
        raise RuntimeError("FedInvest: token CSRF não encontrado (a página mudou?)")
    return m.group(1)


def parse_fedinvest(html: str) -> dict:
    precos = {}
    for linha in re.findall(r"<tr[^>]*>(.*?)</tr>", html, re.S | re.I):
        c = [re.sub(r"<[^>]+>", "", x).strip().replace(",", "")
             for x in re.findall(r"<td[^>]*>(.*?)</td>", linha, re.S | re.I)]
        if len(c) >= 8 and len(c[0]) == 9:
            preco = float(c[7] or 0) or float(c[6] or 0)
            if preco > 0:
                precos[c[0]] = preco
    return precos


def datas_necessarias(data_base: date, anos: int) -> list:
    """Datas-âncora e dias usuais de cupom (15 e fim do mês) no período."""
    inicio = calculo.subtrair_anos(data_base, anos)
    datas = {calculo.subtrair_anos(data_base, n) for n in calculo.PRAZOS if n <= anos} | {data_base}
    d = inicio.replace(day=1)
    while d <= data_base:
        datas |= {d.replace(day=15), calculo.fim_de_mes(d)}
        d = calculo.somar_meses(d, 1)
    return sorted(x for x in datas if inicio - timedelta(days=10) <= x <= data_base)


def _precos_em(cliente, token: str, d: date):
    for recuo in range(5):
        alvo = d - timedelta(days=recuo)
        if alvo.weekday() >= 5:
            continue
        corpo = urlencode({"priceDate": alvo.isoformat(), "_csrf": token, "submit": "Show Prices"}).encode()
        precos = parse_fedinvest(cliente.obter(
            FEDINVEST, {"Content-Type": "application/x-www-form-urlencoded"}, corpo).decode("utf-8", "replace"))
        if precos:
            return alvo, precos
    return None, {}


def _titulos(cliente):
    titulos = {}
    for tipo in ("Bill", "Note", "Bond", "TIPS", "FRN"):
        titulos.update(parse_titulos(cliente.json(TITULOS.format(tipo))))
    if not titulos:
        raise RuntimeError("TreasuryDirect não devolveu títulos")
    return titulos


def _gravar_titulos(conn, cont, titulos):
    ids = {}
    for cusip, t in titulos.items():
        vencido = t["venc"] < date.today().isoformat()
        ids[cusip] = db.gravar_ativo(
            conn, chave=f"ust:cusip:{cusip}", fonte="treasury", visto_em=cont.visto_em, tipo="titulo",
            nome=f"US Treasury {t['tipo']} {t['cupom'] * 100:.3f}% {t['venc']}", moeda="USD",
            categoria="renda-fixa-publica-int", vencimento=t["venc"], cupom=t["cupom"],
            data_inicio=t["emissao"] or None, data_fim=t["venc"] if vencido else None,
            inativo_motivo=f"vencido em {t['venc']}" if vencido else None, identificadores=[("cusip", cusip)])
        cont.ativos += 1
    return ids


def carregar_lista(conn, cont, args, cliente) -> None:
    _gravar_titulos(conn, cont, _titulos(cliente))


def carregar(conn, cont, args, cliente) -> None:
    titulos = _titulos(cliente)
    ids = _gravar_titulos(conn, cont, titulos)
    data_base = args.data_base or calculo.data_base_padrao(date.today())
    pontos = {}
    token = token_csrf(cliente.obter(FEDINVEST).decode("utf-8", "replace"))
    for d in datas_necessarias(data_base, args.anos_precos or 20):
        dia, precos = _precos_em(cliente, token, d)
        for cusip, preco in precos.items():
            t = titulos.get(cusip)
            if t and t["tipo"] in COM_PRECO:
                juros = calculo.juros_acumulados(date.fromisoformat(t["venc"]), t["cupom"], dia)
                pontos.setdefault(cusip, {})[dia.isoformat()] = preco + juros
    if not pontos:
        raise RuntimeError("FedInvest não devolveu preços")
    for cusip, serie_pontos in pontos.items():
        t = titulos[cusip]
        serie = db.gravar_serie(conn, ids[cusip], "treasury", "pu", "USD", "preco" if t["cupom"] else "total",
                                prioridade=10)
        cont.cotacoes += db.gravar_cotacoes(conn, serie, sorted(serie_pontos.items()))
        if t["cupom"] and t["emissao"]:
            ate = min(data_base.isoformat(), t["venc"])
            eventos = [{"data_ex": d.isoformat(), "tipo": "cupom", "valor": t["cupom"] * 50}
                       for d in calculo.datas_cupom(date.fromisoformat(t["venc"]),
                                                    date.fromisoformat(t["emissao"]), date.fromisoformat(ate))]
            cont.proventos += db.substituir_proventos(conn, ids[cusip], "treasury", t["emissao"],
                                                      data_base.isoformat(), eventos)
