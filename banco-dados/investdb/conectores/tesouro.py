"""Tesouro Direto (Tesouro Transparente): PU diário por título e cupons pagos (desde jul/2012)."""
from __future__ import annotations

import re
from collections import defaultdict
from datetime import date
from pathlib import Path

from .. import db
from .comum import coluna, data_br, numero, sem_acentos, tabela

CKAN = "https://www.tesourotransparente.gov.br/ckan/api/3/action/package_show?id={}"
PRECOS = "df56aa42-484a-4a59-8184-7676580c81e3"
RESGATES = "f30db6e4-6123-416c-b094-be8dfc823601"
CUPONS_DESDE = "2012-07-01"


def url_do_recurso(cliente, conjunto: str, padrao: str) -> str:
    recursos = cliente.json(CKAN.format(conjunto))["result"]["resources"]
    for r in recursos:
        url = r.get("url", "")
        if url.lower().endswith(".csv") and re.search(padrao, sem_acentos(f"{r.get('name', '')} {url}"), re.I):
            return url
    raise ValueError(f"recurso '{padrao}' não encontrado: {[r.get('name') for r in recursos]}")


def parse_precos(dados: bytes):
    leitor = tabela(dados, ";")
    f = leitor.fieldnames
    tipo, venc, base = coluna(f, "Tipo Titulo"), coluna(f, "Data Vencimento"), coluna(f, "Data Base")
    pu_base, pu_venda = coluna(f, "PU Base Manha"), coluna(f, "PU Venda Manha")
    for linha in leitor:
        pu = numero(linha[pu_base], True) or numero(linha[pu_venda], True)
        if pu and pu > 0:
            yield linha[tipo].strip(), data_br(linha[venc]), data_br(linha[base]), pu


def parse_cupons(dados: bytes):
    leitor = tabela(dados, ";")
    f = leitor.fieldnames
    tipo, venc = coluna(f, "Tipo Titulo"), coluna(f, "Vencimento do Titulo", "Data Vencimento")
    data, pu = coluna(f, "Data Resgate"), coluna(f, "PU")
    for linha in leitor:
        valor = numero(linha[pu], True)
        if valor and valor > 0:
            yield linha[tipo].strip(), data_br(linha[venc]), data_br(linha[data]), valor


def carregar(conn, cont, args, cliente) -> None:
    precos = Path(args.arquivo) if args.arquivo else cliente.baixar(url_do_recurso(cliente, PRECOS, "preco|taxa"))
    if args.cupons:
        arquivo_cupons = Path(args.cupons)
    else:
        arquivo_cupons = cliente.baixar(url_do_recurso(cliente, RESGATES, "cupo"))
    series = defaultdict(dict)
    for tipo, venc, data, pu in parse_precos(precos.read_bytes()):
        series[(tipo, venc)][data] = pu
    cupons = defaultdict(dict)
    for tipo, venc, data, valor in parse_cupons(arquivo_cupons.read_bytes()):
        cupons[(tipo, venc)][data] = valor
    ultimo_preco = max(d for s in series.values() for d in s)
    ultimo_cupom = max((d for c in cupons.values() for d in c), default=CUPONS_DESDE)
    # Arquivo de cupons velho demais: só garante completude até o último cupom que ele traz.
    atraso = (date.fromisoformat(ultimo_preco) - date.fromisoformat(ultimo_cupom)).days
    cupons_ate = ultimo_preco if atraso <= 200 else ultimo_cupom
    for (tipo, venc), pontos in series.items():
        vencido = venc < date.today().isoformat()
        slug = re.sub(r"[^a-z0-9+]+", "-", sem_acentos(tipo).lower()).strip("-")
        ativo = db.gravar_ativo(
            conn, chave=f"tesouro:{slug}:{venc}", fonte="tesouro", visto_em=cont.visto_em,
            nome=f"{tipo} {venc[8:]}/{venc[5:7]}/{venc[:4]}", tipo="titulo", categoria="renda-fixa-publica-br",
            moeda="BRL", vencimento=venc, data_inicio=min(pontos), data_fim=venc if vencido else None,
            inativo_motivo=f"vencido em {venc}" if vencido else None)
        com_cupom = "juros semestrais" in sem_acentos(tipo).lower()
        com_amortizacao = bool(re.search(r"renda\+|educa\+", tipo, re.I))
        base = "preco" if com_cupom or com_amortizacao else "total"
        serie = db.gravar_serie(conn, ativo, "tesouro", "pu", "BRL", base, prioridade=10)
        cont.ativos += 1
        cont.cotacoes += db.gravar_cotacoes(conn, serie, sorted(pontos.items()))
        if com_cupom:
            eventos = []
            for data, valor in cupons.get((tipo, venc), {}).items():
                pu = pontos.get(data)
                if pu and not 0.005 < valor / pu < 0.15:
                    raise ValueError(f"cupom implausível ({tipo} {venc} em {data}): conferir a coluna PU")
                eventos.append({"data_ex": data, "tipo": "cupom", "valor": valor})
            cont.proventos += db.substituir_proventos(conn, ativo, "tesouro", CUPONS_DESDE, cupons_ate, eventos)
