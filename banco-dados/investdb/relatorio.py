"""Relatório de cobertura por categoria, gerado somente a partir do que está no banco."""
from __future__ import annotations

import re
from collections import Counter
from datetime import date

from . import catalogo, db
from .calculo import PRAZOS


def _normalizar(motivo: str) -> str:
    return re.sub(r"\d{4}-\d{2}(-\d{2})?", "(data)", re.sub(r"\d+ de \d+ meses", "N meses", motivo))


def _pct(x) -> str:
    return "—" if x is None else f"{x * 100:,.2f}%".replace(",", "X").replace(".", ",").replace("X", ".")


def gerar(conn, data_base: date) -> str:
    base = data_base.isoformat()
    um = lambda sql, *p: conn.execute(sql, p).fetchone()[0]
    avisos = []
    if um("SELECT COUNT(*) FROM series s JOIN fontes f ON f.id=s.fonte_id WHERE f.tipo='espelho'"):
        avisos += ["**Carga provisória:** há números de espelhos no GitHub (fontes `espelho-*`), não das fontes "
                   "oficiais. Refazer com os conectores oficiais antes de publicar.", ""]
    if not um("SELECT COUNT(*) FROM ativos WHERE chave='bcb:ipca'"):
        avisos += ["Retornos reais (IPCA) estão vazios: o IPCA ainda não foi carregado.", ""]
    saida = ["# Relatório de cobertura", "",
             f"Data-base: **{base}**. Gerado em {db.agora()[:16].replace('T', ' ')} UTC.", "",
             *avisos,
             "As colunas 1, 5, 10 e 20 anos contam ativos com rentabilidade **nominal em reais** preenchida.", "",
             "| Categoria | Ativos | Inativos | Com série | 1 ano | 5 anos | 10 anos | 20 anos |",
             "|---|---:|---:|---:|---:|---:|---:|---:|"]
    detalhes = ["", "## Fontes e pendências por categoria", ""]
    for c in conn.execute("SELECT * FROM categorias ORDER BY ordem").fetchall():
        cid = c["id"]
        total = um("SELECT COUNT(*) FROM ativos WHERE categoria_id=?", cid)
        inativos = um("SELECT COUNT(*) FROM ativos WHERE categoria_id=? AND ativo=0", cid)
        com_serie = um("SELECT COUNT(DISTINCT a.id) FROM ativos a JOIN series s ON s.ativo_id=a.id "
                       "WHERE a.categoria_id=?", cid)
        prazos = [um("SELECT COUNT(DISTINCT a.id) FROM ativos a JOIN rentabilidades r ON r.ativo_id=a.id "
                     "WHERE a.categoria_id=? AND r.data_base=? AND r.prazo_anos=? AND r.moeda='BRL' "
                     "AND r.medida='nominal' AND r.acumulada IS NOT NULL", cid, base, n) for n in PRAZOS]
        saida.append(f"| {c['nome']} | {total} | {inativos} | {com_serie} | " + " | ".join(map(str, prazos)) + " |")
        fontes = sorted({r[0] for r in conn.execute(
            "SELECT fonte_lista FROM ativos WHERE categoria_id=? UNION SELECT s.fonte_id FROM series s "
            "JOIN ativos a ON a.id=s.ativo_id WHERE a.categoria_id=?", (cid, cid))})
        conector = catalogo.CONECTOR_POR_CATEGORIA[cid]
        if not total:
            detalhes.append(f"- **{c['nome']}**: nada carregado. Conector: `{conector}`.")
            continue
        motivos = Counter()
        for motivo, n in conn.execute(
                "SELECT r.motivo_vazio, COUNT(*) FROM rentabilidades r JOIN ativos a ON a.id=r.ativo_id "
                "WHERE a.categoria_id=? AND r.data_base=? AND r.moeda='BRL' AND r.medida='nominal' "
                "AND r.acumulada IS NULL GROUP BY r.motivo_vazio", (cid, base)):
            motivos[_normalizar(motivo)] += n
        pendencias = "; ".join(f"{m} ({n} campos)" for m, n in motivos.most_common(2)) or "nenhum campo vazio"
        detalhes.append(f"- **{c['nome']}**: fontes {', '.join(fontes)}. Vazios: {pendencias}.")
    valores = conn.execute(
        "SELECT a.id, a.nome, a.moeda AS moeda_ativo, r.* FROM rentabilidades r JOIN ativos a ON a.id=r.ativo_id "
        "WHERE r.data_base=? AND r.moeda='BRL' AND r.medida='nominal' AND r.acumulada IS NOT NULL "
        "ORDER BY a.categoria_id, a.nome, r.perspectiva, r.prazo_anos", (base,)).fetchall()
    resultados = []
    if 0 < len({v["id"] for v in valores}) <= 30:   # carga pequena: mostra os números
        resultados = ["", "## Rentabilidades calculadas (nominais)", "",
                      "| Ativo | Prazo | Acumulada R$ | Anual R$ | Acumulada moeda original | Tipo | Janela | Fonte |",
                      "|---|---:|---:|---:|---:|---|---|---|"]
        for v in valores:
            original = conn.execute(
                "SELECT moeda, acumulada FROM rentabilidades WHERE ativo_id=? AND data_base=? AND prazo_anos=? "
                "AND perspectiva=? AND moeda<>'BRL'", (v["id"], base, v["prazo_anos"], v["perspectiva"])).fetchone()
            resultados.append(
                f"| {v['nome']} | {v['prazo_anos']} | {_pct(v['acumulada'])} | {_pct(v['anualizada'])} | "
                f"{(_pct(original['acumulada']) + ' ' + original['moeda']) if original else '—'} | "
                f"{v['tipo_retorno']} | {v['data_inicial']} a {v['data_final']} | {v['fonte_id']} |")
    anomalias = conn.execute("SELECT tipo, COUNT(*) FROM anomalias GROUP BY tipo ORDER BY tipo").fetchall()
    execucoes = ["", "## Última execução de cada conector", "", "| Conector | Status | Ativos | Cotações | Quando (UTC) |",
                 "|---|---|---:|---:|---|"]
    for e in conn.execute("SELECT * FROM execucoes WHERE id IN (SELECT MAX(id) FROM execucoes GROUP BY conector) "
                          "ORDER BY conector"):
        execucoes.append(f"| {e['conector']} | {e['status']}{': ' + e['erro'][:80] if e['erro'] else ''} | "
                         f"{e['ativos']} | {e['cotacoes']} | {e['iniciado_em'][:16].replace('T', ' ')} |")
    qualidade = ["", "## Anomalias detectadas", "",
                 ", ".join(f"{t}: {n}" for t, n in anomalias) or "Nenhuma (ou verificação não executada)."]
    return "\n".join(saida + detalhes + resultados + qualidade + execucoes) + "\n"
