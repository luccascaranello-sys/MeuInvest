"""Banco Central: PTAX (câmbio) e SGS (CDI, Selic, IPCA)."""
from __future__ import annotations

from datetime import date, timedelta

from .. import calculo, db

MOEDAS = {"USD": ("cambio-usd", "Dólar americano"), "EUR": ("cambio-eur", "Euro"),
          "GBP": ("cambio-gbp", "Libra esterlina"), "CHF": ("cambio-chf", "Franco suíço"),
          "JPY": ("cambio-jpy", "Iene japonês")}
PTAX = ("https://olinda.bcb.gov.br/olinda/servico/PTAX/versao/v1/odata/"
        "CotacaoMoedaPeriodo(moeda=@m,dataInicial=@i,dataFinalCotacao=@f)"
        "?@m='{m}'&@i='{i:%m-%d-%Y}'&@f='{f:%m-%d-%Y}'&$format=json&$top=20000")
SGS = ("https://api.bcb.gov.br/dados/serie/bcdata.sgs.{c}/dados?formato=json"
       "&dataInicial={i:%d/%m/%Y}&dataFinal={f:%d/%m/%Y}")
INDICES = {"cdi": (12, "renda-fixa-privada-br", "CDI (índice de referência)"),
           "selic": (11, "renda-fixa-publica-br", "Selic (índice de referência)"),
           "ipca": (433, None, "IPCA (inflação)")}


def parse_ptax(doc) -> list:
    pontos = {}
    for item in doc["value"]:
        if item.get("tipoBoletim", "").startswith("Fechamento"):
            pontos[item["dataHoraCotacao"][:10]] = float(item["cotacaoVenda"])
    return sorted(pontos.items())


def parse_sgs(doc) -> list:
    return [(f"{x['data'][6:10]}-{x['data'][3:5]}-{x['data'][:2]}", float(x["valor"])) for x in doc if x["valor"]]


def indice_mensal(variacoes) -> list:
    indice, saida = 100.0, []
    for d, v in sorted(variacoes):
        indice *= 1 + v / 100
        saida.append((calculo.fim_de_mes(date.fromisoformat(d)).isoformat(), indice))
    return saida


def gravar_moeda(conn, cont, codigo: str, fonte: str, pontos, prioridade: int) -> None:
    categoria, nome = MOEDAS[codigo]
    ativo = db.gravar_ativo(conn, chave=f"fx:{codigo}", fonte=fonte, visto_em=cont.visto_em, nome=nome,
                            tipo="moeda", categoria=categoria, moeda="BRL",
                            identificadores=[("moeda", codigo), ("ticker", f"{codigo}/BRL")])
    serie = db.gravar_serie(conn, ativo, fonte, "spot", "BRL", "preco", prioridade=prioridade)
    cont.ativos += 1
    cont.cotacoes += db.gravar_cotacoes(conn, serie, pontos)


def carregar_cambio(conn, cont, args, cliente) -> None:
    hoje = args.data_base or calculo.data_base_padrao(date.today())
    for codigo in MOEDAS:
        pontos = []
        for ano in range(args.desde or 2005, hoje.year + 1):
            url = PTAX.format(m=codigo, i=date(ano, 1, 1), f=min(date(ano, 12, 31), hoje))
            pontos += parse_ptax(cliente.json(url))
        if not pontos:
            raise RuntimeError(f"PTAX não devolveu cotações de fechamento para {codigo}")
        gravar_moeda(conn, cont, codigo, "bcb-ptax", pontos, prioridade=10)


def janelas(inicio: date, fim: date, anos: int = 9):
    while inicio <= fim:
        proximo = min(date(inicio.year + anos, 1, 1) - timedelta(days=1), fim)
        yield inicio, proximo
        inicio = proximo + timedelta(days=1)


def carregar_indices(conn, cont, args, cliente) -> None:
    for nome_curto, (codigo, categoria, nome) in INDICES.items():
        # O índice é reconstruído desde 2000 a cada carga: assim a base nunca muda entre atualizações.
        fim = args.data_base or calculo.data_base_padrao(date.today())
        dados = [p for i, f in janelas(date(2000, 1, 1), fim)
                 for p in parse_sgs(cliente.json(SGS.format(c=codigo, i=i, f=f)))]
        inflacao = nome_curto == "ipca"
        ativo = db.gravar_ativo(conn, chave=f"bcb:{nome_curto}", fonte="bcb-sgs", visto_em=cont.visto_em,
                                nome=nome, tipo="inflacao" if inflacao else "indice", categoria=categoria,
                                moeda="BRL", e_indice=True,
                                identificadores=[("codigo", f"SGS {codigo}"), ("ticker", nome_curto.upper())])
        serie = db.gravar_serie(conn, ativo, "bcb-sgs", "indice", "BRL", "total", prioridade=10)
        cont.ativos += 1
        cont.cotacoes += db.gravar_cotacoes(
            conn, serie, indice_mensal(dados) if inflacao else calculo.indice_de_taxas(dados))
