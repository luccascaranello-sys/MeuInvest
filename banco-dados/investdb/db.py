"""Acesso ao SQLite. Toda gravação é idempotente e usa consultas parametrizadas."""
from __future__ import annotations

import re
import sqlite3
import unicodedata
from contextlib import contextmanager
from dataclasses import dataclass
from datetime import datetime, timedelta, timezone
from pathlib import Path

from . import catalogo

RAIZ = Path(__file__).resolve().parent.parent


def agora() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="microseconds")


def redigir(texto: str) -> str:
    return re.sub(r"((?:api_key|apikey|token)=)[^&\s]+", r"\1***", texto, flags=re.I)


def conectar(caminho) -> sqlite3.Connection:
    conn = sqlite3.connect(caminho)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    return conn


def inicializar(conn) -> None:
    conn.executescript((RAIZ / "schema.sql").read_text(encoding="utf-8"))
    conn.executemany(
        "INSERT INTO categorias(id, nome, ordem) VALUES (?,?,?) "
        "ON CONFLICT(id) DO UPDATE SET nome=excluded.nome, ordem=excluded.ordem",
        [(i, n, ordem) for ordem, (i, n) in enumerate(catalogo.CATEGORIAS, 1)])
    conn.executemany(
        "INSERT INTO fontes(id,nome,url,tipo,cobertura,historico,custo,limites,licenca,exibicao,verificado_em) "
        "VALUES (?,?,?,?,?,?,?,?,?,?,?) ON CONFLICT(id) DO UPDATE SET nome=excluded.nome, url=excluded.url, "
        "tipo=excluded.tipo, cobertura=excluded.cobertura, historico=excluded.historico, custo=excluded.custo, "
        "limites=excluded.limites, licenca=excluded.licenca, exibicao=excluded.exibicao, "
        "verificado_em=excluded.verificado_em", catalogo.FONTES)
    conn.commit()


def _primeira_palavra(nome: str) -> str:
    limpo = unicodedata.normalize("NFKD", nome).encode("ascii", "ignore").decode().lower()
    achados = re.findall(r"[a-z0-9]+", limpo)
    return achados[0] if achados else ""


def gravar_ativo(conn, *, chave: str, fonte: str, visto_em: str, nome: str, tipo: str, categoria: str | None,
                 identificadores=(), categoria_confirmada: bool = False, inativo_motivo: str | None = None,
                 data_fim: str | None = None, moeda=None, mercado=None, emissor=None, vencimento=None,
                 cupom=None, e_indice: bool = False, data_inicio=None) -> int:
    if chave.startswith("us:ticker:"):
        linha = conn.execute(
            "SELECT * FROM ativos WHERE chave = ? OR (chave >= ? AND chave < ?) "
            "ORDER BY ativo DESC, id DESC LIMIT 1", (chave, chave + "@", chave + "A")).fetchone()
    else:
        linha = conn.execute("SELECT * FROM ativos WHERE chave = ?", (chave,)).fetchone()
    if (linha and not linha["ativo"] and chave.startswith("us:ticker:")
            and _primeira_palavra(linha["nome"]) != _primeira_palavra(nome)):
        chave, linha = f"{chave}@{visto_em[:10]}", None   # ticker reaproveitado: preserva o ativo antigo
    ativo = 0 if inativo_motivo else 1
    if linha is None:
        ativo_id = conn.execute(
            "INSERT INTO ativos(chave,categoria_id,categoria_confirmada,nome,tipo,moeda,mercado,emissor,"
            "vencimento,cupom,e_indice,ativo,data_inicio,data_fim,motivo_inativo,fonte_lista,visto_em,"
            "atualizado_em) VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)",
            (chave, categoria, int(categoria_confirmada), nome, tipo, moeda, mercado, emissor, vencimento, cupom,
             int(e_indice), ativo, data_inicio, data_fim, inativo_motivo, fonte, visto_em, agora())).lastrowid
    else:
        ativo_id = linha["id"]
        if linha["categoria_confirmada"] and not categoria_confirmada:
            categoria, tipo = linha["categoria_id"], linha["tipo"]
        conn.execute(
            "UPDATE ativos SET categoria_id=COALESCE(?,categoria_id), categoria_confirmada=MAX(categoria_confirmada,?),"
            "nome=?, tipo=?, moeda=COALESCE(?,moeda), mercado=COALESCE(?,mercado), emissor=COALESCE(?,emissor),"
            "vencimento=COALESCE(?,vencimento), cupom=COALESCE(?,cupom), ativo=?,"
            "data_inicio=COALESCE(?,data_inicio), data_fim=?, motivo_inativo=?, fonte_lista=?, visto_em=?,"
            "atualizado_em=? WHERE id=?",
            (categoria, int(categoria_confirmada), nome, tipo, moeda, mercado, emissor, vencimento, cupom, ativo,
             data_inicio, data_fim, inativo_motivo, fonte, visto_em, agora(), ativo_id))
    for ident in identificadores:
        gravar_identificador(conn, ativo_id, *ident)
    return ativo_id


def gravar_identificador(conn, ativo_id: int, tipo: str, valor: str, mercado: str = "") -> None:
    if valor:
        conn.execute("INSERT OR IGNORE INTO identificadores(ativo_id,tipo,valor,mercado) VALUES (?,?,?,?)",
                     (ativo_id, tipo, valor, mercado))


def ativo_por(conn, tipo: str, valor: str):
    return conn.execute("SELECT a.* FROM ativos a JOIN identificadores i ON i.ativo_id=a.id "
                        "WHERE i.tipo=? AND i.valor=? ORDER BY a.ativo DESC, a.id DESC LIMIT 1",
                        (tipo, valor)).fetchone()


def gravar_serie(conn, ativo_id: int, fonte: str, tipo: str, moeda: str, base: str,
                 perspectiva: str = "mercado", prioridade: int = 100) -> int:
    conn.execute(
        "INSERT INTO series(ativo_id,fonte_id,tipo,moeda,base,perspectiva,prioridade) VALUES (?,?,?,?,?,?,?) "
        "ON CONFLICT(ativo_id,fonte_id,tipo) DO UPDATE SET moeda=excluded.moeda, base=excluded.base, "
        "perspectiva=excluded.perspectiva, prioridade=excluded.prioridade",
        (ativo_id, fonte, tipo, moeda, base, perspectiva, prioridade))
    return conn.execute("SELECT id FROM series WHERE ativo_id=? AND fonte_id=? AND tipo=?",
                        (ativo_id, fonte, tipo)).fetchone()[0]


def gravar_cotacoes(conn, serie_id: int, pontos) -> int:
    linhas = [(serie_id, d, v) for d, v in pontos]
    conn.executemany("INSERT INTO cotacoes(serie_id,data,valor) VALUES (?,?,?) "
                     "ON CONFLICT(serie_id,data) DO UPDATE SET valor=excluded.valor", linhas)
    return len(linhas)


def substituir_proventos(conn, ativo_id: int, fonte: str, desde: str, ate: str, eventos) -> int:
    """Troca os proventos da fonte no intervalo e registra que o intervalo está completo.

    eventos: dicts com data_ex, tipo e (valor ou fator); data_pagamento opcional.
    """
    conn.execute("DELETE FROM proventos WHERE ativo_id=? AND fonte_id=? AND data_ex BETWEEN ? AND ?",
                 (ativo_id, fonte, desde, ate))
    linhas = [(ativo_id, fonte, e["data_ex"], e["tipo"], e.get("valor"), e.get("fator"), e.get("data_pagamento"))
              for e in eventos if desde <= e["data_ex"] <= ate]
    conn.executemany("INSERT INTO proventos(ativo_id,fonte_id,data_ex,tipo,valor,fator,data_pagamento) "
                     "VALUES (?,?,?,?,?,?,?)", linhas)
    conn.execute("INSERT INTO cobertura_proventos(ativo_id,fonte_id,desde,ate) VALUES (?,?,?,?) "
                 "ON CONFLICT(ativo_id,fonte_id) DO UPDATE SET desde=MIN(desde,excluded.desde), "
                 "ate=MAX(ate,excluded.ate)", (ativo_id, fonte, desde, ate))
    return len(linhas)


def desativar_ausentes(conn, fonte: str, visto_em: str) -> int:
    """Marca como inativo (sem apagar) o que sumiu de uma lista COMPLETA da fonte."""
    antigos = conn.execute("SELECT COUNT(*) FROM ativos WHERE fonte_lista=? AND ativo=1 AND visto_em<?",
                           (fonte, visto_em)).fetchone()[0]
    vistos = conn.execute("SELECT COUNT(*) FROM ativos WHERE fonte_lista=? AND visto_em=?",
                          (fonte, visto_em)).fetchone()[0]
    if antigos and antigos > vistos:
        raise RuntimeError(f"lista de {fonte} suspeita: {vistos} vistos e {antigos} sumiriam; nada foi alterado")
    conn.execute("UPDATE ativos SET ativo=0, data_fim=?, motivo_inativo=? "
                 "WHERE fonte_lista=? AND ativo=1 AND visto_em<?",
                 (visto_em[:10], f"ausente da lista de {fonte}", fonte, visto_em))
    return antigos


@dataclass
class Contadores:
    visto_em: str
    ativos: int = 0
    cotacoes: int = 0
    proventos: int = 0
    ignorados: int = 0


@contextmanager
def execucao(conn, conector: str, parametros: str = ""):
    """Registra a carga em `execucoes`; em caso de erro desfaz tudo o que ela gravou."""
    momento = agora()
    anterior = conn.execute("SELECT iniciado_em FROM execucoes ORDER BY id DESC LIMIT 1").fetchone()
    if anterior and momento <= anterior[0]:
        momento = (datetime.fromisoformat(anterior[0]) + timedelta(microseconds=1)).isoformat(
            timespec="microseconds")
    ident = conn.execute("INSERT INTO execucoes(conector,parametros,iniciado_em) VALUES (?,?,?)",
                         (conector, redigir(parametros), momento)).lastrowid
    conn.commit()
    cont = Contadores(visto_em=momento)
    try:
        yield cont
    except BaseException as erro:
        conn.rollback()
        conn.execute("UPDATE execucoes SET status='erro', terminado_em=?, erro=? WHERE id=?",
                     (agora(), redigir(f"{type(erro).__name__}: {erro}")[:500], ident))
        conn.commit()
        raise
    conn.execute("UPDATE execucoes SET status='ok', terminado_em=?, ativos=?, cotacoes=?, proventos=?, "
                 "ignorados=? WHERE id=?",
                 (agora(), cont.ativos, cont.cotacoes, cont.proventos, cont.ignorados, ident))
    conn.commit()
