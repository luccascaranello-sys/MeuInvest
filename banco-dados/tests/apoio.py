"""Apoio dos testes. TODOS os dados aqui são FICTÍCIOS e só existem em banco em memória."""
import atexit
import shutil
import tempfile
import zipfile
from pathlib import Path

from investdb import db
from investdb.conectores import CONECTORES
from investdb.conectores.comum import argumentos


def banco():
    conn = db.conectar(":memory:")
    db.inicializar(conn)
    return conn


def rodar(conn, conector, **opcoes):
    with db.execucao(conn, conector) as cont:
        CONECTORES[conector](conn, cont, argumentos(**opcoes), None)
    return cont


class Pasta:
    def __init__(self):
        self.dir = tempfile.mkdtemp()
        atexit.register(shutil.rmtree, self.dir, True)

    def arquivo(self, nome: str, conteudo: str, encoding="latin-1") -> str:
        caminho = Path(self.dir) / nome
        caminho.write_bytes(conteudo.encode(encoding))
        return str(caminho)

    def zip(self, nome: str, membros: dict) -> str:
        caminho = Path(self.dir) / nome
        with zipfile.ZipFile(caminho, "w") as z:
            for membro, conteudo in membros.items():
                z.writestr(membro, conteudo.encode("latin-1"))
        return str(caminho)


def contagens(conn) -> dict:
    return {t: conn.execute(f"SELECT COUNT(*) FROM {t}").fetchone()[0]
            for t in ("ativos", "identificadores", "series", "cotacoes", "proventos")}


def um(conn, sql, *p):
    linha = conn.execute(sql, p).fetchone()
    return None if linha is None else linha[0]
