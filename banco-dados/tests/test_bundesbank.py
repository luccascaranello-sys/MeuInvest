import unittest
from datetime import date

from investdb.conectores.bundesbank import links, linhas_de_titulos


class BundesbankTest(unittest.TestCase):
    def test_layout_atual_separa_preco_limpo_e_sujo(self):
        linhas = [
            ["ISIN", "Coupon", "Description\n1)", "Maturity", "Price 2)", "Dirty price"],
            ["DE0000000001", "2", "BKO 2 12/10/26", "46366", "99.985", "101.9411"],
            ["DE0000000002", "1", "DBR 1 12/10/26 I/L", "46366", "98", "99"],
        ]
        self.assertEqual(list(linhas_de_titulos(linhas)), [
            ("DE0000000001", "Schatz", "2", "46366", "99.985"),
        ])

    def test_layout_antigo_reune_isin_e_usa_preco_limpo(self):
        linhas = [
            ["", "", "", "", "", "", "Residual", "Issue", "Price 3)"],
            ["", "ISIN 1)", "", "", "Description 2)", "Maturity", "life", "volume", "as of"],
            ["DE000", "000000", "1", "0.25", "Bund 22", "15.08.2032", "5 / 1", "10", "87.92", "1", "88.1"],
            ["DE000", "000000", "2", "1", "Bund infl. 31", "15.08.2031", "4 / 1", "10", "76.02", "2", "77.5"],
        ]
        self.assertEqual(list(linhas_de_titulos(linhas)), [
            ("DE0000000001", "Bund", "0.25", "15.08.2032", "87.92"),
        ])

    def test_links_historicos(self):
        html = ('<a href="/resource/blob/123/hash/current-prices-yields-2016-02-excel-data.xlsx">'
                '<a href="/resource/blob/234/hash/2026-11-excel-data.xlsx">')
        self.assertEqual(set(links(html)), {date(2016, 2, 1), date(2026, 11, 1)})
