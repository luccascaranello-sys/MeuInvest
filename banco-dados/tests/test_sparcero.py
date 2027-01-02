import unittest
from datetime import date, datetime, timezone

from investdb.conectores.sparcero import fechamentos, precos_titulos


class SparceroTest(unittest.TestCase):
    def setUp(self):
        self.dia = date(2026, 11, 30)
        self.momento = datetime(2026, 11, 30, 16, tzinfo=timezone.utc).timestamp()

    def test_xetra_escolhe_ultimo_negocio_valido_da_sessao(self):
        isin = "DE0007164600"
        base = {"isin": isin, "currency": "EUR", "volume": 100, "venue": "XETA",
                "tradingDateTime": self.momento}
        linhas = [
            {**base, "price": 102, "tradingDateTime": self.momento + 5},
            {**base, "price": 101},
            {**base, "price": 103, "tradingDateTime": self.momento + 8, "venue": "XETB"},
            {**base, "price": 110, "tradingDateTime": self.momento + 86400},
        ]
        self.assertEqual(fechamentos(linhas, self.dia), {isin: 102})

    def test_titulo_usa_mediana_de_negocios_distintos(self):
        isin = "XS2970728205"
        base = {"isin": isin, "currency": "EUR", "volume": 1000, "tradingDateTime": self.momento}
        primeiro = {**base, "tradeId": "1", "price": 98}
        segundo = {**base, "tradeId": "2", "price": 100}
        oferta = {**base, "tradeId": "3", "price": 96, "volume": 0}
        self.assertEqual(list(precos_titulos([primeiro, primeiro, oferta], self.dia)), [])
        self.assertEqual(list(precos_titulos([primeiro, primeiro, segundo, oferta], self.dia)), [(isin, 99)])
