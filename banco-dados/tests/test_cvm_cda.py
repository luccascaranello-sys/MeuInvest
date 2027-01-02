import unittest
from datetime import date
from decimal import Decimal

from investdb import db
from investdb.conectores.cvm_cda import serie_do_arquivo, valor_unitario
from investdb.conectores.cvm_cda_exterior import identificar, series_do_arquivo
from .apoio import Pasta, banco, rodar


class CDATest(unittest.TestCase):
    def test_fundo_offshore_exige_a_classe_e_o_emissor(self):
        posicao = {"CD_ATIVO_BV_MERC": " bb gl fx cli ", "EMISSOR": "BB GLOBAL FIXED INCOME",
                   "BV_MERC": "IRISH STOCK EXCHANGE", "PAIS": "IRLANDA", "TP_ATIVO": "Fundos Offshore"}
        self.assertEqual(identificar(posicao), "BB GL FX CLI")
        self.assertIsNone(identificar({**posicao, "CD_ATIVO_BV_MERC": "BB GL FX CLII"}))
        self.assertIsNone(identificar({**posicao, "EMISSOR": "OUTRO FUNDO"}))
        self.assertIsNone(identificar({**posicao, "PAIS": "BRASIL"}))

    def test_reconciliacao_em_centavos(self):
        self.assertEqual(valor_unitario("203", "3735.20"), Decimal("18.40"))
        self.assertIsNone(valor_unitario("203", "3736.70"))
        self.assertIsNone(valor_unitario("NaN", "20"))

    def test_cnpjs_distintos_e_desacordo(self):
        header = ("CNPJ_FUNDO_CLASSE;DT_COMPTC;TP_ATIVO;CD_ATIVO;CD_ISIN;DS_ATIVO;"
                  "QT_POS_FINAL;VL_MERC_POS_FINAL\n")

        def row(cnpj, valor, ticker="AAAA3", isin="BRAAAAACNOR0"):
            return f"{cnpj};2026-11-30;Ação ordinária;{ticker};{isin};Companhia;100;{valor}\n"

        dados = header + "".join(row(c, "1840.00") for c in ("11000000000111", "22000000000122", "33000000000133"))
        dados += row("11000000000211", "1840.00", ticker="BBBB3", isin="BRBBBBACNOR0") * 3
        dados += "".join(row(c, v, "CCCC3", "BRCCCCACNOR0") for c, v in (
            ("11000000000111", "1840.00"), ("22000000000122", "1840.00"),
            ("33000000000133", "1840.00"), ("44000000000144", "2000.00"),
        ))
        caminho = Pasta().zip("cda.zip", {"cda_fi_BLC_4_202611.csv": dados})
        resultado = list(serie_do_arquivo(caminho, date(2026, 11, 30)))
        self.assertEqual(resultado, [("b3:isin:BRAAAAACNOR0", "2026-11-30", "AAAA3", "acao", "Companhia", 18.4)])

    def test_exterior_exige_mercado_e_pelo_menos_duas_marcacoes_iguais(self):
        header = ("CNPJ_FUNDO;DT_COMPTC;CD_ATIVO_BV_MERC;BV_MERC;PAIS;"
                  "QT_POS_FINAL;VL_MERC_POS_FINAL\n")
        dados = header + "".join(
            f"{r};2026-11-30;MSFT US;NASDAQ STOCK MARKET;ESTADOS UNIDOS DA AMÉRICA;100;{v}\n"
            for r, v in (("11000000000111", "10000"), ("22000000000122", "10000"),
                         ("33000000000133", "10008"), ("44000000000144", "9999"))
        )
        dados += "44000000000144;2026-11-30;MSFT LN;LONDON STOCK EXCHANGE;REINO UNIDO;100;20000\n"
        caminho = Pasta().zip("cda.zip", {"cda_fi_BLC_7_202611.csv": dados})
        self.assertEqual(list(series_do_arquivo(caminho, date(2026, 11, 30))), [("MSFT", "2026-11-30", 100.0)])

    def test_cda_nao_reclassifica_fii_confirmado_como_etf(self):
        header = ("CNPJ_FUNDO;DT_COMPTC;TP_ATIVO;CNPJ_FUNDO_COTA;NM_FUNDO_COTA;"
                  "QT_POS_FINAL;VL_MERC_POS_FINAL\n")
        dados = header + "".join(
            f"{fundo};2026-11-30;Fundos de Índice;{ativo};Nome declarado;100;10000\n"
            for fundo in ("11000000000111", "22000000000122", "33000000000133")
            for ativo in ("44000000000144", "55000000000155")
        )
        caminho = Pasta().zip("cda.zip", {"cda_fi_BLC_2_202611.csv": dados})
        with banco() as conn:
            db.gravar_ativo(conn, chave="cvm:cnpj:44000000000144", fonte="cvm", visto_em=db.agora(),
                            nome="FII confirmado", tipo="fii", categoria="fiis-br", categoria_confirmada=True)
            conn.commit()
            cont = rodar(conn, "cvm-cda", arquivo=caminho, data_base=date(2026, 11, 30))
            self.assertEqual(cont.ativos, 1)
            self.assertEqual(conn.execute("SELECT categoria_id FROM ativos WHERE chave=?",
                                          ("cvm:cnpj:44000000000144",)).fetchone()[0], "fiis-br")
