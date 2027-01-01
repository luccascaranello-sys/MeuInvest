"""Posições internacionais do bloco 7 do CDA, na moeda da declaração (BRL)."""
from __future__ import annotations

from collections import Counter, defaultdict
from datetime import date
from decimal import Decimal, InvalidOperation, ROUND_HALF_UP
from pathlib import Path
import re
from zipfile import ZipFile

from .. import calculo, db
from .comum import coluna, digitos, sem_acentos, tabelas_do_zip
from .cvm_cda import CENTAVO, urls

FONTE = "cvm-cda-ext"
BLOCO = r"(?:^|/)cda_fi_BLC_7_\d{4}(?:\d{2})?\.csv$"
CANDIDATOS = {
    "AAPL": ("Apple", "acoes-us", "NASDAQ", "US"),
    "AMZN": ("Amazon", "acoes-us", "NASDAQ", "US"),
    "GOOG": ("Alphabet Classe C", "acoes-us", "NASDAQ", "US"),
    "GOOGL": ("Alphabet Classe A", "acoes-us", "NASDAQ", "US"),
    "MSFT": ("Microsoft", "acoes-us", "NASDAQ", "US"),
    "NVDA": ("NVIDIA", "acoes-us", "NASDAQ", "US"),
    "QQQ": ("Invesco QQQ Trust", "etfs-us", "NASDAQ", "US"),
    "SPY": ("State Street SPDR S&P 500 ETF Trust", "etfs-us", "NYSE", "US"),
    "CSPX": ("iShares Core S&P 500 UCITS ETF", "etfs-eu", "LONDON", "LN"),
    "IWDA": ("iShares Core MSCI World UCITS ETF", "etfs-eu", "LONDON", "LN"),
    "VWRA": ("Vanguard FTSE All-World UCITS ETF", "etfs-eu", "LONDON", "LN"),
}


def series_do_arquivo(arquivo, base):
    with ZipFile(arquivo) as zipado:
        if not any(re.search(BLOCO, nome, re.I) for nome in zipado.namelist()):
            return
    grupos = defaultdict(lambda: defaultdict(set))
    for _, leitor in tabelas_do_zip(arquivo, BLOCO):
        col = leitor.fieldnames
        fund = coluna(col, "CNPJ_FUNDO_CLASSE", "CNPJ_FUNDO")
        for r in leitor:
            codigo, *sufixos = (r["CD_ATIVO_BV_MERC"] or "").strip().upper().split() or [""]
            ativo = CANDIDATOS.get(codigo)
            if ativo is None or r["DT_COMPTC"] > base.isoformat():
                continue
            _, categoria, bolsa, sufixo = ativo
            mercado = sem_acentos(r["BV_MERC"]).upper()
            pais = sem_acentos(r["PAIS"]).upper()
            if sufixos and sufixos != [sufixo]:
                continue
            if categoria.endswith("-us"):
                if pais != "ESTADOS UNIDOS DA AMERICA" or not (bolsa in mercado or sufixos == [sufixo]):
                    continue
            elif bolsa not in mercado or sufixos != [sufixo]:
                continue
            raiz = digitos(r[fund])[:8]
            try:
                q, v = Decimal(r["QT_POS_FINAL"]), Decimal(r["VL_MERC_POS_FINAL"])
            except (InvalidOperation, TypeError):
                continue
            if len(raiz) == 8 and q.is_finite() and v.is_finite() and q >= 10 and v > 0:
                preco = (v / q).quantize(CENTAVO, rounding=ROUND_HALF_UP)
                if preco > 0:
                    grupos[codigo, r["DT_COMPTC"]][raiz].add(preco)
    for (codigo, dia), fundos in grupos.items():
        votos = Counter(next(iter(precos)) for precos in fundos.values() if len(precos) == 1)
        if not votos:
            continue
        preco, exatos = votos.most_common(1)[0]
        dentro = sum(n for p, n in votos.items() if abs(p / preco - 1) <= Decimal("0.002"))
        if exatos >= 2 and dentro >= 3 and dentro * 5 >= len(fundos) * 4:
            yield codigo, dia, float(preco)


def carregar(conn, cont, args, cliente):
    base = args.data_base or calculo.data_base_padrao(date.today())
    if args.arquivo:
        caminho = Path(args.arquivo)
        arquivos = sorted(caminho.glob("cda-*.zip")) if caminho.is_dir() else [caminho]
    else:
        desde = max(args.desde or base.year - 20, 2007)
        arquivos = (cliente.baixar(url, imutavel=historico) for url, historico in urls(desde, base))
    ids = {}
    for arquivo in arquivos:
        for codigo, dia, preco in series_do_arquivo(arquivo, base):
            if codigo not in ids:
                nome, categoria, bolsa, sufixo = CANDIDATOS[codigo]
                chave = f"us:ticker:{codigo}" if sufixo == "US" else f"lse:ticker:{codigo}"
                ativo = db.gravar_ativo(
                    conn, chave=chave, fonte=FONTE, visto_em=cont.visto_em, nome=nome,
                    tipo="etf" if categoria.startswith("etfs-") else "acao", categoria=categoria,
                    moeda="BRL", mercado=bolsa, categoria_confirmada=True,
                    identificadores=[("ticker", codigo, bolsa)],
                )
                ids[codigo] = db.gravar_serie(conn, ativo, FONTE, "fechamento", "BRL", "preco", prioridade=40)
            cont.cotacoes += db.gravar_cotacoes(conn, ids[codigo], [(dia, preco)])
    cont.ativos = len(ids)
    if not cont.ativos:
        raise RuntimeError("o bloco 7 do CDA não devolveu valores unitários corroborados")
