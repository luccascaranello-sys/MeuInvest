"""Publica catálogo, métricas e séries mensais para o GitHub Pages."""
from __future__ import annotations

import argparse
import gzip
import hashlib
import json
import math
import os
from collections import defaultdict
from datetime import date
from pathlib import Path

from . import calculo, catalogo, db, exportar, rentabilidades
from .__main__ import executar
from .conectores.comum import argumentos
from .rede import Cliente

PUBLICAS = ("permitida", "com_atribuicao")


def escrever(caminho, conteudo, compactar=False):
    caminho.parent.mkdir(parents=True, exist_ok=True)
    dados = json.dumps(conteudo, ensure_ascii=False, separators=(",", ":"), allow_nan=False).encode("utf-8")
    if compactar and len(dados) > 512 * 1024:
        caminho = caminho.with_suffix(".json.gz")
        dados = gzip.compress(dados, compresslevel=6, mtime=0)
    caminho.write_bytes(dados)
    return caminho.name


def niveis(row, serie, dados, eventos, cambio, base):
    inicio = calculo.subtrair_anos(base, row["prazo_anos"])
    meses = [inicio] + [calculo.somar_meses(inicio, n, ultimo_dia=True)
                        for n in range(1, row["prazo_anos"] * 12 + 1)]
    if serie["tipo"] == "retorno_mensal":
        taxas = {d[:7]: v for d, v in dados}
        valores = [1.0]
        nivel = 1.0
        for mes in meses[1:]:
            taxa = taxas.get(mes.isoformat()[:7])
            if taxa is None or taxa <= -1:
                return []
            nivel *= 1 + taxa
            if serie["moeda"] == "BRL":
                valores.append(nivel)
            else:
                try:
                    cambio0, cambio1 = cambio.par(serie["moeda"], inicio.isoformat(), mes.isoformat())
                except calculo.SemDados:
                    return []
                valores.append(nivel * cambio1 / cambio0)
        return valores

    d0 = row["data_inicial"]
    valores = []
    for i, mes in enumerate(meses):
        ponto = calculo.localizar(dados, mes)
        if not ponto or ponto[1] <= 0:
            return []
        d = d0 if i == 0 else row["data_final"] if i == len(meses) - 1 else ponto[0]
        try:
            retorno = calculo.retorno_periodo(
                dados, eventos if serie["base"] != "total" else [], d0, d,
                com_proventos=row["tipo_retorno"] == "total",
            )
            if serie["moeda"] != "BRL" and i:
                retorno = calculo.converter(retorno, *cambio.par(
                    serie["moeda"], d0, d, serie["tipo"] == "media_mensal",
                ))
        except calculo.SemDados:
            return []
        valores.append(1 + retorno)
    return valores


def publicar(conn, base, destino):
    fontes = {r["id"]: dict(r) for r in conn.execute(
        "SELECT id,nome,url,licenca FROM fontes WHERE exibicao IN (?,?)", PUBLICAS)}
    cambio = rentabilidades._Cambio(conn, fontes)
    categorias, series_publicas = defaultdict(list), defaultdict(dict)
    for ativo in conn.execute(
        "SELECT a.*, (SELECT valor FROM identificadores i WHERE i.ativo_id=a.id "
        "ORDER BY CASE i.tipo WHEN 'ticker' THEN 0 WHEN 'cnpj' THEN 1 ELSE 2 END, i.tipo, i.valor LIMIT 1) AS ticker "
        "FROM ativos a WHERE categoria_id IS NOT NULL ORDER BY ativo DESC, nome, chave",
    ):
        identificador = ativo["chave"]
        ticker = ativo["ticker"]
        if identificador.startswith("ust:cusip:"):
            identificador = "ust:" + hashlib.sha256(identificador.encode()).hexdigest()[:24]
            ticker = None
        fontes_series = {}
        linhas = conn.execute(
            "SELECT * FROM rentabilidades WHERE ativo_id=? AND data_base=? "
            "ORDER BY perspectiva='mercado' DESC, prazo_anos DESC, medida='nominal' DESC",
            (ativo["id"], base.isoformat()),
        ).fetchall()
        if ativo["fonte_lista"] not in fontes and not any(
            row["fonte_id"] in fontes and row["acumulada"] is not None for row in linhas
        ):
            continue
        arquivo = hashlib.sha256(identificador.encode()).hexdigest()[:2]
        item = {"id": identificador, "name": ativo["nome"], "ticker": ticker or "",
                "currency": ativo["moeda"] or "", "type": ativo["tipo"], "market": ativo["mercado"] or "",
                "source": ativo["fonte_lista"] if ativo["fonte_lista"] in fontes else None,
                "active": bool(ativo["ativo"]), "index": bool(ativo["e_indice"]), "returns": {}}
        historicos = {}
        for row in linhas:
            ano = str(row["prazo_anos"])
            if row["moeda"] != "BRL" or row["medida"] != "nominal" or ano in item["returns"]:
                continue
            if row["fonte_id"] not in fontes or row["acumulada"] is None:
                continue
            fonte, perspectiva = row["fonte_id"], row["perspectiva"]
            real = next((r for r in linhas if r["medida"] == "real_ipca" and r["acumulada"] is not None and
                         r["prazo_anos"] == row["prazo_anos"] and r["perspectiva"] == perspectiva), None)
            original = next((r for r in linhas if r["medida"] == "nominal" and r["moeda"] != "BRL" and
                             r["fonte_id"] == fonte and r["acumulada"] is not None and
                             r["prazo_anos"] == row["prazo_anos"] and r["perspectiva"] == perspectiva), None)
            item["returns"][ano] = {
                "value": round(row["acumulada"], 8), "annualized": round(row["anualizada"], 8),
                "real": round(real["acumulada"], 8) if real else None,
                "realAnnualized": round(real["anualizada"], 8) if real else None,
                "from": row["data_inicial"], "to": row["data_final"], "source": fonte,
                "basis": row["tipo_retorno"], "view": perspectiva, "note": row["observacao"],
            }
            if original:
                item["returns"][ano]["original"] = {
                    "currency": original["moeda"], "value": round(original["acumulada"], 8),
                    "annualized": round(original["anualizada"], 8),
                }
            chave = (fonte, perspectiva, row["tipo_retorno"])
            if chave not in fontes_series:
                serie = conn.execute(
                    "SELECT * FROM series WHERE ativo_id=? AND fonte_id=? AND perspectiva=? "
                    "ORDER BY prioridade,id LIMIT 1", (ativo["id"], fonte, perspectiva),
                ).fetchone()
                eventos, _ = rentabilidades._eventos(conn, ativo["id"], fontes)
                fontes_series[chave] = serie, rentabilidades._dados(conn, serie["id"]), eventos
            anterior = historicos.get(chave)
            if anterior is None:
                valores = niveis(row, *fontes_series[chave], cambio, base)
                if valores and math.isclose(valores[-1] - 1, row["acumulada"], abs_tol=1e-9, rel_tol=1e-9):
                    anterior = str(len(series_publicas[arquivo].get(identificador, {})))
                    series_publicas[arquivo].setdefault(identificador, {})[anterior] = [
                        float(f"{v:.10g}") for v in valores]
                    historicos[chave] = anterior
            if anterior is not None:
                valores = series_publicas[arquivo][identificador][anterior]
                if math.isclose(valores[-1] / valores[-1 - row["prazo_anos"] * 12] - 1,
                                row["acumulada"], abs_tol=1e-8, rel_tol=1e-8):
                    item["returns"][ano]["series"] = anterior
        if identificador in series_publicas.get(arquivo, {}):
            item["file"] = arquivo
        if not item["returns"] and linhas:
            item["missing"] = next((r["motivo_vazio"] for r in linhas if r["motivo_vazio"]),
                                   "Fonte sem autorização de exibição pública.")
        elif linhas:
            motivos = {str(r["prazo_anos"]): r["motivo_vazio"] for r in linhas if
                       r["medida"] == "nominal" and r["moeda"] == "BRL" and r["motivo_vazio"]
                       and str(r["prazo_anos"]) not in item["returns"]}
            if motivos:
                item["missingPeriods"] = motivos
        categorias[ativo["categoria_id"]].append(item)

    for pasta in ("catalogo", "series"):
        for caminho in (destino / pasta).glob("*.json*"):
            caminho.unlink()
    cobertura = {}
    for categoria, itens in categorias.items():
        arquivo = escrever(destino / "catalogo" / f"{categoria}.json", itens, compactar=True)
        cobertura[categoria] = {
            "file": arquivo,
            "assets": len(itens),
            "withReturns": sum(bool(a["returns"]) for a in itens),
            "periods": {str(n): sum(str(n) in a["returns"] for a in itens) for n in calculo.PRAZOS},
            "sources": sorted({s for a in itens for s in [a["source"], *(r["source"] for r in a["returns"].values())] if s}),
        }
    for arquivo, series in series_publicas.items():
        escrever(destino / "series" / f"{arquivo}.json", series)
    escrever(destino / "manifesto.json", {"date": base.isoformat(), "sources": fontes,
                                         "coverage": cobertura, "notice": exportar.AVISO})
    relatorio = [f"# Cobertura pública do MeuInvest em {base.isoformat()}", "",
                 "As colunas de prazo contam ativos com retorno nominal em reais. Incluem referências e ativos inativos "
                 "quando há histórico no intervalo.", "",
                 "| Categoria | Listados | 1 ano | 5 anos | 10 anos | 20 anos | Fontes publicadas |",
                 "|---|---:|---:|---:|---:|---:|---|"]
    for id_categoria, nome in catalogo.CATEGORIAS:
        linha = cobertura.get(id_categoria, {})
        prazos = " | ".join(str(linha.get("periods", {}).get(str(n), 0)) for n in calculo.PRAZOS)
        origem = ", ".join(fontes[f]["nome"] for f in linha.get("sources", [])) or "—"
        relatorio.append(f"| {nome} | {linha.get('assets', 0)} | {prazos} | {origem} |")
    relatorio.extend(("", "Consulte o [mapa de fontes](../../banco-dados/docs/FONTES.md) para as lacunas e licenças.",
                      "", exportar.AVISO, ""))
    (destino / "COBERTURA.md").write_text("\n".join(relatorio), encoding="utf-8")
    return cobertura


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--db", default="dados/investimentos.db")
    parser.add_argument("--destino", default="../public/dados")
    parser.add_argument("--data-base", type=date.fromisoformat)
    parser.add_argument("--atualizar", action="store_true", help="atualiza as fontes da publicação")
    args = parser.parse_args()
    if args.data_base is None:
        hoje = date.today()
        args.data_base = calculo.data_base_padrao(hoje)
        if args.atualizar and hoje.day < 20:
            args.data_base = calculo.data_base_padrao(args.data_base)
    if args.data_base != calculo.fim_de_mes(args.data_base):
        parser.error("--data-base deve ser o último dia de um mês")
    with db.conectar(args.db) as conn:
        db.inicializar(conn)
        if args.atualizar:
            fontes = ["bcb-cambio", "bcb-indices", "tesouro", "cvm-fii", "cvm-fundos", "cvm-ofertas", "cvm-cda",
                      "cvm-cda-exterior", "worldbank", "espelho-petroleo", "bundesbank", "bitcoin-bisq",
                      "ethereum-dex", "krx", "sparcero", "cmf-chile"]
            if os.environ.get("EIA_API_KEY"):
                fontes.append("eia")
            if os.environ.get("SEC_USER_AGENT"):
                fontes.extend(("sec-listas", "sec-nport"))
            cliente, falhas = Cliente(), []
            for nome in fontes:
                ja_carregado = conn.execute(
                    "SELECT 1 FROM execucoes WHERE conector=? AND status='ok'", (nome,)
                ).fetchone()
                desde = args.data_base.year - 1 if ja_carregado else None
                try:
                    janela_recente = 1 if ja_carregado and nome in (
                        "bundesbank", "bitcoin-bisq", "ethereum-dex", "sparcero", "cmf-chile",
                    ) else None
                    executar(conn, nome, argumentos(desde=desde, anos_precos=janela_recente,
                                                     data_base=args.data_base), cliente)
                except Exception as erro:
                    falhas.append(f"{nome}: {db.redigir(str(erro))}")
            if falhas:
                raise SystemExit("\n".join(falhas))
        print(rentabilidades.calcular(conn, args.data_base, somente_publicas=True), flush=True)
        print(publicar(conn, args.data_base, Path(args.destino)), flush=True)


if __name__ == "__main__":
    main()
