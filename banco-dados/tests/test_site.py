import json
import tempfile
import unittest
from datetime import date
from pathlib import Path

from investdb import calculo, db, rentabilidades, site
from investdb.conectores.cvm import _gravar_fundos

from .apoio import banco


class PublicacaoTest(unittest.TestCase):
    def test_series_publica_e_fonte_restrita_do_mesmo_ativo(self):
        with banco() as conn, tempfile.TemporaryDirectory() as pasta:
            ativo = db.gravar_ativo(conn, chave="teste", fonte="cvm", visto_em=db.agora(),
                                   nome="Ativo de teste", tipo="fundo", categoria="fundos-br", moeda="BRL")
            base = date(2026, 11, 30)
            for fonte, fator, prioridade in (("cvm", 1, 10), ("b3-cotahist", 10, 1)):
                serie = db.gravar_serie(conn, ativo, fonte, "cota", "BRL", "total", prioridade=prioridade)
                db.gravar_cotacoes(conn, serie, [
                    (calculo.somar_meses(base, i, ultimo_dia=True).isoformat(), 100 + fator * (12 + i))
                    for i in range(-12, 1)
                ])
            rentabilidades.calcular(conn, base, somente_publicas=True)
            site.publicar(conn, base, Path(pasta))
            item, = json.loads((Path(pasta) / "catalogo" / "fundos-br.json").read_text(encoding="utf-8"))
            r = item["returns"]["1"]
            self.assertEqual(r["source"], "cvm")
            self.assertAlmostEqual(r["value"], 0.12)
            self.assertNotIn("5", item["returns"])
            series = json.loads((Path(pasta) / "series" / (item["file"] + ".json")).read_text(encoding="utf-8"))
            self.assertEqual(len(series["teste"][r["series"]]), 13)
            self.assertAlmostEqual(series["teste"][r["series"]][-1], 1.12)

    def test_informe_antigo_nao_substitui_fechamento_mais_recente(self):
        chave = ("11111111000111", "")
        with banco() as conn, db.execucao(conn, "teste", "") as cont:
            ids = {}
            _gravar_fundos(conn, cont, {chave: {"2026-11": ("2026-11-30", 20.0)}}, {}, ids)
            _gravar_fundos(conn, cont, {chave: {"2026-11": ("2026-11-27", 10.0)}}, {}, ids)
            self.assertEqual([tuple(r) for r in conn.execute("SELECT data,valor FROM cotacoes")],
                             [("2026-11-30", 20.0)])
