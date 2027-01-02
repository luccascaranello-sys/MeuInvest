import unittest
from datetime import date

from investdb.conectores.krx import cambio, precos


class KRXTest(unittest.TestCase):
    def test_conversao_usando_as_duas_taxas_na_mesma_data(self):
        taxas = (b"CURRENCY,TIME_PERIOD,OBS_VALUE\n"
                 b"BRL,2026-11-27,5.50\n"
                 b"KRW,2026-11-28,1500\n"
                 b"BRL,2026-11-30,6.00\n"
                 b"KRW,2026-11-30,1500\n"
                 b"BRL,2026-12-01,6.25\n"
                 b"KRW,2026-12-01,1480\n")
        self.assertEqual(cambio(taxas, date(2026, 11, 30)), [("2026-11-30", 0.004)])

    def test_so_usa_fechamentos_com_negociacoes_ate_a_data_base(self):
        dados = (b"date,close,volume\n2026-11-27,100,200\n2026-11-30,100,0\n"
                 b"2026-12-01,110,250\n")
        self.assertEqual(list(precos(dados, date(2026, 11, 30))), [("2026-11-27", 100)])
