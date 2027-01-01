"""Do banco à exportação, com ativos FICTÍCIOS: cálculo, motivos de campo vazio, qualidade e licença."""
import json
import tempfile
import unittest
from datetime import date
from pathlib import Path

from investdb import db, exportar, qualidade, relatorio, rentabilidades

from .apoio import banco, um

BASE = date(2026, 11, 30)


class Fluxo(unittest.TestCase):
    def setUp(self):
        self.conn = banco()

    def ativo(self, chave, categoria, tipo, pontos, fonte="tiingo", serie="fechamento", moeda="BRL",
              base="preco", identificadores=(), **kw):
        a = db.gravar_ativo(self.conn, chave=chave, fonte=fonte, visto_em=db.agora(), nome=chave, tipo=tipo,
                            categoria=categoria, identificadores=identificadores, **kw)
        s = db.gravar_serie(self.conn, a, fonte, serie, moeda, base)
        db.gravar_cotacoes(self.conn, s, pontos)
        return a

    def linha(self, ativo, prazo, moeda="BRL", medida="nominal"):
        rentabilidades.calcular(self.conn, BASE)
        return self.conn.execute("SELECT * FROM rentabilidades WHERE ativo_id=? AND prazo_anos=? AND moeda=? "
                                 "AND medida=?", (ativo, prazo, moeda, medida)).fetchone()

    def test_total_em_dolar_reais_e_real(self):
        self.ativo("fx", "cambio-usd", "moeda", [("2025-11-28", 5.0), ("2026-11-30", 5.5)], fonte="bcb-ptax",
                   serie="spot", identificadores=[("moeda", "USD")])
        self.ativo("bcb:ipca", None, "inflacao", [("2025-11-30", 100.0), ("2026-11-30", 104.0)],
                   fonte="bcb-sgs", serie="indice")
        a = self.ativo("acao", "acoes-us", "acao",
                       [("2025-11-28", 100.0), ("2026-05-04", 100.0), ("2026-11-30", 110.0)], moeda="USD")
        db.substituir_proventos(self.conn, a, "tiingo", "2025-01-01", "2026-12-31",
                                [{"data_ex": "2026-05-04", "tipo": "dividendo", "valor": 2.0}])
        usd = 1.02 * 1.10 - 1
        self.assertAlmostEqual(self.linha(a, 1, "USD")["acumulada"], usd)
        brl = self.linha(a, 1)
        self.assertAlmostEqual(brl["acumulada"], (1 + usd) * 1.1 - 1)
        self.assertEqual((brl["tipo_retorno"], brl["data_inicial"], brl["data_final"]),
                         ("total", "2025-11-28", "2026-11-30"))
        self.assertAlmostEqual(self.linha(a, 1, medida="real_ipca")["acumulada"], (1 + usd) * 1.1 / 1.04 - 1)

    def test_media_mensal_usa_cambio_medio_do_mes(self):
        self.ativo("fx", "cambio-usd", "moeda", [("2025-11-03", 5.0), ("2025-11-28", 6.0), ("2026-11-30", 6.6)],
                   fonte="bcb-ptax", serie="spot", identificadores=[("moeda", "USD")])
        ouro = self.ativo("ouro", "commodities-ouro", "commodity", [("2025-11-30", 100.0), ("2026-11-30", 100.0)],
                          fonte="worldbank", serie="media_mensal", moeda="USD")
        self.assertAlmostEqual(self.linha(ouro, 1)["acumulada"], 6.6 / 5.5 - 1)

    def test_sem_proventos_e_sinalizado_como_preco(self):
        a = self.ativo("p", "acoes-br", "acao", [("2025-11-28", 10.0), ("2026-11-30", 12.0)])
        self.assertEqual(self.linha(a, 1)["tipo_retorno"], "preco")

    def test_campos_vazios_tem_motivo(self):
        curto = self.ativo("btc", "cripto-btc", "cripto", [("2016-11-30", 1.0), ("2026-11-30", 2.0)], moeda="BRL")
        salto = self.ativo("salto", "acoes-br", "acao",
                           [("2025-11-28", 100.0), ("2026-03-02", 10.0), ("2026-11-30", 11.0)])
        morto = self.ativo("morto", "acoes-br", "acao", [("2020-01-02", 5.0), ("2024-05-02", 6.0)],
                           inativo_motivo="saiu da bolsa", data_fim="2024-05-02")
        self.assertIn("histórico insuficiente", self.linha(curto, 20)["motivo_vazio"])
        self.assertAlmostEqual(self.linha(curto, 10)["acumulada"], 1.0)
        self.assertIn("salto", self.linha(salto, 1)["motivo_vazio"])
        self.assertIn("encerrado", self.linha(morto, 1)["motivo_vazio"])
        self.assertEqual(um(self.conn, "SELECT ativo FROM ativos WHERE id=?", morto), 0)

    def test_qualidade_acha_lacuna_valor_invalido_e_serie_parada(self):
        self.ativo("q", "acoes-br", "acao", [("2026-01-05", 10.0), ("2026-01-06", -1.0), ("2026-01-07", 10.0),
                                             ("2026-01-08", 10.0), ("2026-03-02", 10.0)])
        achados = qualidade.verificar(self.conn, BASE)
        self.assertEqual((achados["lacuna"], achados["nao_positivo"], achados["desatualizada"]), (1, 1, 1))

    def test_export_nao_publica_numero_de_fonte_restrita(self):
        self.ativo("r", "acoes-br", "acao", [("2025-11-28", 10.0), ("2026-11-30", 12.0)], fonte="b3-cotahist")
        rentabilidades.calcular(self.conn, BASE)
        with tempfile.TemporaryDirectory() as d:
            resumo = exportar.exportar(self.conn, BASE, Path(d))
            item = json.loads((Path(d) / "ativos" / "acoes-br.json").read_text())["ativos"][0]
        self.assertEqual(resumo["campos_bloqueados_por_licenca"], 1)
        self.assertTrue(all(r["acumulada"] is None for r in item["rentabilidades"]))
        self.assertIn("| Ações brasileiras | 1 | 0 | 1 | 1 |", relatorio.gerar(self.conn, BASE))


if __name__ == "__main__":
    unittest.main()
