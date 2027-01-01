"""Detecta lacunas, valores não positivos, saltos sem evento, séries paradas e identificadores duplicados."""
from __future__ import annotations

from collections import Counter
from datetime import date

from . import calculo
from .calculo import mediana_dos_intervalos


def verificar(conn, data_base: date) -> Counter:
    conn.execute("DELETE FROM anomalias")
    achados: list = []
    series = conn.execute("SELECT s.id, s.tipo, s.base, a.id AS ativo_id, a.tipo AS classe, a.ativo "
                          "FROM series s JOIN ativos a ON a.id=s.ativo_id").fetchall()
    for s in series:
        dados = conn.execute("SELECT data, valor FROM cotacoes WHERE serie_id=? ORDER BY data", (s["id"],)).fetchall()
        dados = [(d, v) for d, v in dados]
        if not dados:
            continue
        datas = [date.fromisoformat(d) for d, _ in dados]
        mensal = s["tipo"] in ("retorno_mensal", "media_mensal") or mediana_dos_intervalos(datas) > 20
        limite = 45 if mensal else 3 if s["classe"] == "cripto" else 10
        if s["tipo"] != "retorno_mensal":
            achados += [(s["ativo_id"], d, "nao_positivo", f"valor {v}") for d, v in dados if v <= 0]
        achados += [(s["ativo_id"], b.isoformat(), "lacuna", f"{(b - a).days} dias sem dados desde {a}")
                    for a, b in zip(datas, datas[1:]) if (b - a).days > limite]
        if s["base"] == "preco" and s["tipo"] in ("fechamento", "cota"):
            eventos = [calculo.Evento(d, dinheiro=v or 0.0, fator=f or 1.0) for d, v, f in conn.execute(
                "SELECT data_ex, valor, fator FROM proventos WHERE ativo_id=?", (s["ativo_id"],))]
            achados += [(s["ativo_id"], d, "salto", "variação sem evento corporativo registrado")
                        for d in calculo.detectar_saltos(dados, eventos)]
        atrasada = (data_base - datas[-1]).days > (31 if mensal else 10)
        if s["ativo"] and atrasada:
            achados.append((s["ativo_id"], dados[-1][0], "desatualizada", "sem dados até a data-base"))
    achados += [(r["ativo_id"], data_base.isoformat(), "identificador_duplicado", f"ISIN {r['valor']}")
                for r in conn.execute(
                    "SELECT i.ativo_id, i.valor FROM identificadores i JOIN ativos a ON a.id=i.ativo_id "
                    "WHERE i.tipo='isin' AND a.ativo=1 AND i.valor IN (SELECT i2.valor FROM identificadores i2 "
                    "JOIN ativos a2 ON a2.id=i2.ativo_id WHERE i2.tipo='isin' AND a2.ativo=1 "
                    "GROUP BY i2.valor HAVING COUNT(DISTINCT i2.ativo_id) > 1)")]
    conn.executemany("INSERT OR IGNORE INTO anomalias(ativo_id,data,tipo,detalhe) VALUES (?,?,?,?)", achados)
    conn.commit()
    return Counter(a[2] for a in achados)
