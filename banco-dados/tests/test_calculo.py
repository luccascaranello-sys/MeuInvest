"""Testes do cálculo de rentabilidade. Todos os números são fictícios, escolhidos para conferência manual."""
import unittest
from datetime import date

from investdb import calculo as c


class Datas(unittest.TestCase):
    def test_subtrair_anos_preserva_fim_de_mes(self):
        self.assertEqual(c.subtrair_anos(date(2026, 11, 30), 1), date(2025, 11, 30))
        self.assertEqual(c.subtrair_anos(date(2028, 2, 29), 1), date(2027, 2, 28))
        self.assertEqual(c.subtrair_anos(date(2027, 2, 28), 3), date(2024, 2, 29))
        self.assertEqual(c.subtrair_anos(date(2026, 6, 15), 20), date(2006, 6, 15))

    def test_data_base_padrao_e_o_fim_do_mes_anterior(self):
        self.assertEqual(c.data_base_padrao(date(2026, 12, 29)), date(2026, 11, 30))
        self.assertEqual(c.data_base_padrao(date(2027, 1, 5)), date(2026, 12, 31))

    def test_localizar_usa_ultimo_pregao_dentro_da_tolerancia(self):
        serie = [("2025-11-27", 1.0), ("2025-11-28", 2.0), ("2025-12-01", 3.0)]
        self.assertEqual(c.localizar(serie, date(2025, 11, 30)), ("2025-11-28", 2.0))
        self.assertIsNone(c.localizar(serie, date(2025, 11, 1)))   # antes da série
        self.assertIsNone(c.localizar(serie, date(2026, 3, 1)))    # longe demais do último dado


class Retornos(unittest.TestCase):
    def test_somente_preco(self):
        serie = [("2024-11-29", 100.0), ("2025-11-28", 110.0)]
        self.assertAlmostEqual(c.retorno_periodo(serie, [], "2024-11-29", "2025-11-28"), 0.10)

    def test_dividendo_reinvestido_no_preco_da_data_ex(self):
        serie = [("2025-01-02", 100.0), ("2025-06-02", 100.0), ("2025-12-31", 110.0)]
        eventos = [c.Evento("2025-06-02", dinheiro=5.0)]
        r = c.retorno_periodo(serie, eventos, "2025-01-02", "2025-12-31")
        self.assertAlmostEqual(r, 1.05 * 1.10 - 1)

    def test_desdobramento_e_grupamento(self):
        serie = [("2025-01-02", 100.0), ("2025-03-03", 50.0), ("2025-12-31", 55.0)]
        r = c.retorno_periodo(serie, [c.Evento("2025-03-03", fator=2)], "2025-01-02", "2025-12-31")
        self.assertAlmostEqual(r, 0.10)
        serie = [("2025-01-02", 10.0), ("2025-03-03", 100.0), ("2025-12-31", 110.0)]
        r = c.retorno_periodo(serie, [c.Evento("2025-03-03", fator=0.1)], "2025-01-02", "2025-12-31")
        self.assertAlmostEqual(r, 0.10)

    def test_desdobramento_e_dividendo_no_mesmo_dia(self):
        # 1 ação a 100; na data-ex desdobra 1→2 e paga 4 por ação antiga; preço 50.
        serie = [("2025-01-02", 100.0), ("2025-03-03", 50.0)]
        eventos = [c.Evento("2025-03-03", fator=2), c.Evento("2025-03-03", dinheiro=4.0)]
        self.assertAlmostEqual(c.retorno_periodo(serie, eventos, "2025-01-02", "2025-03-03"), 0.04)

    def test_evento_na_data_inicial_nao_conta(self):
        serie = [("2025-01-02", 100.0), ("2025-12-31", 100.0)]
        eventos = [c.Evento("2025-01-02", dinheiro=50.0)]
        self.assertAlmostEqual(c.retorno_periodo(serie, eventos, "2025-01-02", "2025-12-31"), 0.0)

    def test_sem_preco_para_reinvestir_nao_inventa(self):
        serie = [("2025-01-02", 100.0), ("2025-12-31", 100.0)]
        with self.assertRaises(c.SemDados):
            c.retorno_periodo(serie, [c.Evento("2025-06-02", dinheiro=1.0)], "2025-01-02", "2025-12-31")

    def test_preco_nao_positivo_na_ancora(self):
        serie = [("2020-04-20", -37.6), ("2021-04-20", 60.0)]
        with self.assertRaises(c.SemDados):
            c.retorno_periodo(serie, [], "2020-04-20", "2021-04-20")

    def test_anualizada(self):
        self.assertAlmostEqual(c.anualizar(0.21, 2), 0.10)
        self.assertAlmostEqual(c.anualizar(0.21, 1), 0.21)
        self.assertEqual(c.anualizar(-1.0, 5), -1.0)

    def test_conversao_para_reais_e_retorno_real(self):
        self.assertAlmostEqual(c.converter(0.10, 5.0, 5.5), 0.21)
        self.assertAlmostEqual(c.deflacionar(0.21, 100.0, 110.0), 0.10)


class MensaisETaxas(unittest.TestCase):
    def test_compoe_meses_completos(self):
        r = {"2025-01": 0.01, "2025-02": 0.02}
        self.assertAlmostEqual(c.compor_mensais(r, date(2024, 12, 31), date(2025, 2, 28)), 1.01 * 1.02 - 1)

    def test_mes_faltante_deixa_vazio(self):
        with self.assertRaisesRegex(c.SemDados, "2025-02"):
            c.compor_mensais({"2025-01": 0.01, "2025-03": 0.0}, date(2024, 12, 31), date(2025, 3, 31))

    def test_indice_de_taxas_diarias_nao_inclui_a_taxa_do_proprio_dia(self):
        idx = c.indice_de_taxas([("2025-01-02", 1.0), ("2025-01-03", 2.0), ("2025-01-06", 5.0)])
        self.assertEqual([d for d, _ in idx], ["2025-01-02", "2025-01-03", "2025-01-06"])
        for obtido, esperado in zip([v for _, v in idx], [100.0, 101.0, 103.02]):
            self.assertAlmostEqual(obtido, esperado)


class Saltos(unittest.TestCase):
    serie = [("2025-01-02", 100.0), ("2025-01-03", 50.0), ("2025-01-06", 65.0)]

    def test_salto_sem_evento_e_detectado(self):
        self.assertEqual(c.detectar_saltos(self.serie, []), ["2025-01-03"])

    def test_evento_registrado_explica_o_salto(self):
        self.assertEqual(c.detectar_saltos(self.serie, [c.Evento("2025-01-03", fator=2)]), [])


class Cupons(unittest.TestCase):
    def test_datas_semestrais_a_partir_do_vencimento(self):
        datas = c.datas_cupom(date(2030, 11, 15), date(2029, 5, 15), date(2030, 5, 15))
        self.assertEqual(datas, [date(2029, 11, 15), date(2030, 5, 15)])

    def test_vencimento_no_fim_do_mes(self):
        datas = c.datas_cupom(date(2028, 2, 29), date(2027, 1, 1), date(2028, 2, 29))
        self.assertEqual(datas, [date(2027, 2, 28), date(2027, 8, 31), date(2028, 2, 29)])

    def test_juros_acumulados_actual_actual(self):
        venc = date(2030, 11, 15)
        self.assertEqual(c.juros_acumulados(venc, 0.04, date(2029, 11, 15)), 0.0)
        meio = c.juros_acumulados(venc, 0.04, date(2030, 2, 14))  # 91 de 181 dias
        self.assertAlmostEqual(meio, 2.0 * 91 / 181)


if __name__ == "__main__":
    unittest.main()
