"""Linha de comando: python -m investdb <init|carregar|calcular|qualidade|relatorio|exportar|atualizar>."""
from __future__ import annotations

import argparse
import os
import sys
from datetime import date
from pathlib import Path

from . import calculo, db, exportar, qualidade, relatorio, rentabilidades
from .conectores import ATUALIZACAO, CONECTORES, EXIGE_VARIAVEL
from .conectores.comum import argumentos
from .rede import Cliente


def executar(conn, nome: str, opcoes, cliente):
    parametros = " ".join(f"{k}={v}" for k, v in vars(opcoes).items() if v not in (None, False))
    with db.execucao(conn, nome, parametros) as cont:
        CONECTORES[nome](conn, cont, opcoes, cliente)
    print(f"{nome}: {cont.ativos} ativos, {cont.cotacoes} cotações, {cont.proventos} proventos, "
          f"{cont.ignorados} ignorados")


def _publicar(conn, data_base: date, args) -> None:
    print("rentabilidades:", rentabilidades.calcular(conn, data_base))
    print("anomalias:", dict(qualidade.verificar(conn, data_base)))
    Path(args.relatorio).parent.mkdir(parents=True, exist_ok=True)
    Path(args.relatorio).write_text(relatorio.gerar(conn, data_base), encoding="utf-8")
    print("export:", exportar.exportar(conn, data_base, Path(args.destino), args.incluir_nao_comercial))


def main(argv=None) -> int:
    p = argparse.ArgumentParser(prog="investdb")
    p.add_argument("--db", default="dados/investimentos.db")
    p.add_argument("--cache", default=".cache")
    comandos = p.add_subparsers(dest="comando", required=True)
    comandos.add_parser("init")
    carregar = comandos.add_parser("carregar")
    carregar.add_argument("conector", choices=sorted(CONECTORES))
    for nome in ("arquivo", "cadastro", "cupons", "etfs", "tickers", "cobertura-desde", "cobertura-ate"):
        carregar.add_argument(f"--{nome}")
    for nome in ("desde", "anos-precos", "limite"):
        carregar.add_argument(f"--{nome}", type=int)
    carregar.add_argument("--confirmo-licenca", action="store_true")
    carregar.add_argument("--data-base", type=date.fromisoformat)
    for nome in ("calcular", "qualidade", "relatorio", "exportar", "atualizar"):
        c = comandos.add_parser(nome)
        c.add_argument("--data-base", type=date.fromisoformat)
        c.add_argument("--relatorio", default="docs/RELATORIO_COBERTURA.md")
        c.add_argument("--destino", default="export")
        c.add_argument("--incluir-nao-comercial", action="store_true")
        c.add_argument("--completo", action="store_true", help="recarrega o histórico inteiro")
    args = p.parse_args(argv)

    Path(args.db).parent.mkdir(parents=True, exist_ok=True)
    conn = db.conectar(args.db)
    db.inicializar(conn)
    data_base = getattr(args, "data_base", None) or calculo.data_base_padrao(date.today())
    if args.comando == "carregar":
        opcoes = argumentos(**{k: v for k, v in vars(args).items()
                               if k not in ("db", "cache", "comando", "conector")})
        executar(conn, args.conector, opcoes, Cliente(args.cache))
    elif args.comando == "calcular":
        print(rentabilidades.calcular(conn, data_base))
    elif args.comando == "qualidade":
        print(dict(qualidade.verificar(conn, data_base)))
    elif args.comando == "relatorio":
        Path(args.relatorio).write_text(relatorio.gerar(conn, data_base), encoding="utf-8")
    elif args.comando == "exportar":
        print(exportar.exportar(conn, data_base, Path(args.destino), args.incluir_nao_comercial))
    elif args.comando == "atualizar":
        cliente, falhas = Cliente(args.cache), []
        for nome in ATUALIZACAO:
            if nome in EXIGE_VARIAVEL and not os.environ.get(EXIGE_VARIAVEL[nome]):
                print(f"{nome}: pulado (defina {EXIGE_VARIAVEL[nome]})")
                continue
            ja = conn.execute("SELECT 1 FROM execucoes WHERE conector=? AND status='ok'", (nome,)).fetchone()
            curto = bool(ja) and not args.completo
            opcoes = argumentos(desde=date.today().year - 1 if curto else None,
                                anos_precos=1 if curto else None, data_base=data_base)
            try:
                executar(conn, nome, opcoes, cliente)
            except Exception as erro:   # uma fonte fora do ar não impede as demais
                falhas.append(nome)
                print(f"{nome}: ERRO {db.redigir(str(erro))}", file=sys.stderr)
        _publicar(conn, data_base, args)
        if falhas:
            print("falharam:", ", ".join(falhas), file=sys.stderr)
            return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
