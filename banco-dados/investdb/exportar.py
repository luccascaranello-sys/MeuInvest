"""JSON estático para o front. Só publica números de fontes cuja licença permite exibição."""
from __future__ import annotations

import json
from datetime import date
from pathlib import Path

from . import db

AVISO = ("Rentabilidade passada não garante rentabilidade futura. Valores brutos de impostos e custos do "
         "investidor; nominais, salvo quando medida = real_ipca.")


def exportar(conn, data_base: date, destino: Path, incluir_nao_comercial: bool = False,
             por_arquivo: int = 4000) -> dict:
    base = data_base.isoformat()
    permitidas = {"permitida", "com_atribuicao"} | ({"nao_comercial"} if incluir_nao_comercial else set())
    fontes = {r["id"]: dict(r) for r in conn.execute("SELECT * FROM fontes")}
    pasta = destino / "ativos"
    pasta.mkdir(parents=True, exist_ok=True)
    for antigo in pasta.glob("*.json"):
        antigo.unlink()
    categorias, usadas, bloqueados = [], set(), 0
    for c in conn.execute("SELECT * FROM categorias ORDER BY ordem").fetchall():
        itens = []
        for a in conn.execute("SELECT a.*, (SELECT valor FROM identificadores i WHERE i.ativo_id=a.id "
                              "AND i.tipo='ticker' LIMIT 1) AS ticker FROM ativos a WHERE categoria_id=? "
                              "ORDER BY ativo DESC, nome", (c["id"],)).fetchall():
            rent = []
            for r in conn.execute("SELECT * FROM rentabilidades WHERE ativo_id=? AND data_base=?", (a["id"], base)):
                linha = {"prazo": r["prazo_anos"], "moeda": r["moeda"], "medida": r["medida"],
                         "perspectiva": r["perspectiva"], "acumulada": r["acumulada"], "anualizada": r["anualizada"],
                         "tipoRetorno": r["tipo_retorno"], "de": r["data_inicial"], "ate": r["data_final"],
                         "fonte": r["fonte_id"], "observacao": r["observacao"], "motivoVazio": r["motivo_vazio"]}
                if r["fonte_id"]:
                    usadas.add(r["fonte_id"])
                    if fontes[r["fonte_id"]]["exibicao"] not in permitidas and r["acumulada"] is not None:
                        bloqueados += 1
                        linha.update(acumulada=None, anualizada=None, tipoRetorno=None,
                                     motivoVazio="licença da fonte não autoriza exibição pública")
                for k in ("acumulada", "anualizada"):
                    if linha[k] is not None:
                        linha[k] = round(linha[k], 6)
                rent.append(linha)
            itens.append({"id": a["id"], "chave": a["chave"], "nome": a["nome"], "ticker": a["ticker"],
                          "tipo": a["tipo"], "moeda": a["moeda"], "ativo": bool(a["ativo"]),
                          "indice": bool(a["e_indice"]), "rentabilidades": rent})
        paginas = [itens[i:i + por_arquivo] for i in range(0, len(itens), por_arquivo)]
        nomes = []
        for n, pagina in enumerate(paginas, 1):
            nome = f"{c['id']}.json" if len(paginas) == 1 else f"{c['id']}-{n}.json"
            nomes.append(f"ativos/{nome}")
            (pasta / nome).write_text(json.dumps({"dataBase": base, "categoria": c["id"], "ativos": pagina},
                                                 ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
        categorias.append({"id": c["id"], "nome": c["nome"], "total": len(itens), "arquivos": nomes,
                           "comRentabilidade": sum(any(r["acumulada"] is not None for r in i["rentabilidades"])
                                                   for i in itens)})
    indice = {"dataBase": base, "geradoEm": db.agora(), "aviso": AVISO, "categorias": categorias,
              "fontes": [{k: fontes[f][k] for k in ("id", "nome", "licenca", "exibicao")} for f in sorted(usadas)]}
    (destino / "categorias.json").write_text(json.dumps(indice, ensure_ascii=False, indent=1), encoding="utf-8")
    return {"ativos": sum(c["total"] for c in categorias), "campos_bloqueados_por_licenca": bloqueados}
