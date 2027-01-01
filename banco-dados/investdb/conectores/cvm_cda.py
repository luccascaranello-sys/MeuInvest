"""Valores unitários de ações e ETFs obtidos das posições abertas no CDA da CVM."""
from __future__ import annotations

import re
from collections import Counter, defaultdict
from datetime import date
from decimal import Decimal, InvalidOperation, ROUND_HALF_UP
from functools import lru_cache
from pathlib import Path

from .. import calculo, db
from . import cvm
from .comum import coluna, digitos, sem_acentos, tabelas_do_zip

MENSAL = cvm.BASE + "FI/DOC/CDA/DADOS/cda_fi_{:%Y%m}.zip"
ANUAL = cvm.BASE + "FI/DOC/CDA/DADOS/HIST/cda_fi_{}.zip"
FONT = "cvm-cda"
BLOCOS = r"(?:^|/)cda_fi_BLC_[24]_\d{4}(?:\d{2})?\.csv$"
TIPOS_ACOES = {"ACAO ORDINARIA", "ACAO PREFERENCIAL", "CERTIFICADO DE DEPOSITO DE ACOES"}
CENTAVO = Decimal("0.01")
TICKERS_ETF = {"10406511000161": "BOVA11", "19909560000191": "IVVB11", "10406600000108": "SMAL11"}


@lru_cache(maxsize=64)
def normalizar_tipo(texto: str) -> str:
    return sem_acentos(texto).upper().strip()


def valor_unitario(quantidade: str, valor_mercado: str) -> Decimal | None:
    """Aceita somente posições que reconciliam com um valor unitário em centavos."""
    try:
        q, v = Decimal(quantidade), Decimal(valor_mercado)
    except (InvalidOperation, TypeError):
        return None
    if not q.is_finite() or not v.is_finite() or q < 10 or v <= 0:
        return None
    preco = (v / q).quantize(CENTAVO, rounding=ROUND_HALF_UP)
    return preco if preco > 0 and abs(v - q * preco) <= CENTAVO else None


def observacoes(arquivo):
    for nome, leitor in tabelas_do_zip(arquivo, BLOCOS):
        col = leitor.fieldnames
        fundo = coluna(col, "CNPJ_FUNDO_CLASSE", "CNPJ_FUNDO")
        etf = "BLC_2" in nome.upper()
        cota = coluna(col, "CNPJ_FUNDO_CLASSE_COTA", "CNPJ_FUNDO_COTA") if etf else None
        nome_cota = coluna(col, "NM_FUNDO_CLASSE_SUBCLASSE_COTA", "NM_FUNDO_COTA", obrigatoria=False) if etf else None
        for linha in leitor:
            tipo = normalizar_tipo(linha["TP_ATIVO"])
            if etf:
                if tipo not in {"FUNDO DE INDICE", "FUNDOS DE INDICE"}:
                    continue
                cnpj = digitos(linha[cota])
                if len(cnpj) != 14 or (linha.get("ID_SUBCLASSE") or "").strip():
                    continue
                chave, codigo = f"cvm:cnpj:{cnpj}", cnpj
                descricao = (linha.get(nome_cota) or "").strip()
            else:
                if tipo not in TIPOS_ACOES:
                    continue
                isin = (linha["CD_ISIN"] or "").strip()
                codigo = (linha["CD_ATIVO"] or "").strip()
                if not re.fullmatch(r"BR[A-Z0-9]{9}[0-9]", isin) or not re.fullmatch(r"[A-Z0-9]{4}(?:[3-8]|11)", codigo):
                    continue
                if tipo == "CERTIFICADO DE DEPOSITO DE ACOES" and not codigo.endswith("11"):
                    continue
                chave = f"b3:isin:{isin}"
                descricao = (linha["DS_ATIVO"] or "").strip()
            preco = valor_unitario(linha["QT_POS_FINAL"], linha["VL_MERC_POS_FINAL"])
            raiz = digitos(linha[fundo])[:8]
            if preco is not None and len(raiz) == 8:
                yield chave, linha["DT_COMPTC"], raiz, codigo, "etf" if etf else "acao", descricao, preco


def serie_do_arquivo(arquivo, ate: date):
    grupos = defaultdict(lambda: defaultdict(set))
    descricoes = defaultdict(Counter)
    for chave, data, fundo, codigo, tipo, nome, preco in observacoes(arquivo):
        if data > ate.isoformat():
            continue
        grupo = chave, data, codigo, tipo
        grupos[grupo][fundo].add(preco)
        if nome:
            descricoes[grupo][nome] += 1
    candidatos = defaultdict(list)
    for (chave, data, codigo, tipo), fundos in grupos.items():
        votos = Counter(next(iter(precos)) for precos in fundos.values() if len(precos) == 1)
        if not votos:
            continue
        preco, concordantes = votos.most_common(1)[0]
        if concordantes < 3 or concordantes * 5 < len(fundos) * 4:
            continue
        nomes = descricoes[chave, data, codigo, tipo]
        candidatos[chave, data].append(
            (concordantes, preco, codigo, tipo, nomes.most_common(1)[0][0] if nomes else codigo))
    for (chave, data), opcoes in candidatos.items():
        if len({item[1] for item in opcoes}) == 1:
            _, preco, codigo, tipo, nome = max(opcoes)
            yield chave, data, codigo, tipo, nome, float(preco)


def urls(desde: int, ate: date):
    for ano in range(desde, min(ate.year + 1, 2023)):
        yield ANUAL.format(ano), True
    inicio = date(max(desde, 2023), 1, 1)
    for mes in calculo.meses_entre(calculo.somar_meses(inicio, -1), ate):
        d = date.fromisoformat(mes + "-01")
        yield MENSAL.format(d), (ate - d).days > 180


def carregar(conn, cont, args, cliente):
    ate = args.data_base or calculo.data_base_padrao(date.today())
    if args.arquivo:
        caminho = Path(args.arquivo)
        arquivos = sorted(caminho.glob("cda-*.zip")) if caminho.is_dir() else [caminho]
    else:
        desde = max(args.desde or ate.year - 20, 2005)
        arquivos = (cliente.baixar(url, imutavel=historico) for url, historico in urls(desde, ate))
    cadastro = cvm.cadastro_cvm(cliente) if not args.arquivo else {}
    ativos = {}
    bloqueados = set()
    for arquivo in arquivos:
        for chave, dia, codigo, tipo, nome, preco in serie_do_arquivo(arquivo, ate):
            if chave in bloqueados:
                continue
            anterior = ativos.get(chave)
            if tipo == "etf" and anterior is None:
                existente = conn.execute("SELECT tipo,categoria_confirmada FROM ativos WHERE chave=?",
                                         (chave,)).fetchone()
                nome_cadastro = cadastro.get(codigo, (nome, "", ""))[0]
                if ((existente and existente["categoria_confirmada"] and existente["tipo"] != "etf")
                        or re.search(r"\bFIAGRO\b", normalizar_tipo(nome_cadastro))):
                    bloqueados.add(chave)
                    cont.ignorados += 1
                    continue
            if anterior is None or anterior[0] < dia:
                nome_cvm, situacao, fim = cadastro.get(codigo, (nome, "", ""))
                encerrado = bool(cvm.INATIVO.search(sem_acentos(situacao)))
                ids = ([("cnpj", codigo), ("ticker", TICKERS_ETF.get(codigo, ""))] if tipo == "etf" else
                       [("ticker", codigo), ("isin", chave.removeprefix("b3:isin:"))])
                ativo = db.gravar_ativo(
                    conn, chave=chave, fonte=FONT, visto_em=cont.visto_em, nome=nome_cvm, tipo=tipo,
                    categoria="etfs-br" if tipo == "etf" else "acoes-br", moeda="BRL", mercado="Brasil",
                    categoria_confirmada=True, identificadores=ids,
                    data_fim=(fim[:10] or None) if encerrado else None,
                    inativo_motivo=f"situação na CVM: {situacao}" if encerrado else None,
                )
                serie = db.gravar_serie(conn, ativo, FONT, "fechamento", "BRL", "preco", prioridade=30)
                ativos[chave] = dia, serie
            cont.cotacoes += db.gravar_cotacoes(conn, ativos[chave][1], [(dia, preco)])
    cont.ativos = len(ativos)
    if not cont.ativos:
        raise RuntimeError("o CDA não devolveu posições com valores unitários concordantes")
