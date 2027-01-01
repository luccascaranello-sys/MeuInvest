"""Leitura dos formatos oficiais, idempotência e ciclo de vida dos ativos (dados fictícios)."""
import io
import unittest

from investdb import db
from investdb.conectores import cvm, esma, hkex, nasdaq, tesouro_eua
from investdb.conectores.bcb import parse_ptax, parse_sgs

from .apoio import Pasta, banco, contagens, rodar, um


def linha_cotahist(data, bdi, ticker, especi, preco, isin, fator=1, mercado="010"):
    s = [" "] * 245
    def por(i, j, v):
        s[i - 1:j] = list(str(v).ljust(j - i + 1)[:j - i + 1])
    por(1, 2, "01"); por(3, 10, data); por(11, 12, bdi); por(13, 24, ticker); por(25, 27, mercado)
    por(28, 39, "FICTICIA"); por(40, 49, especi); por(109, 121, str(round(preco * 100)).zfill(13))
    por(211, 217, str(fator).zfill(7)); por(231, 242, isin)
    return "".join(s)


class B3(unittest.TestCase):
    def setUp(self):
        self.conn, p = banco(), Pasta()
        self.arquivo = p.zip("c.zip", {"c.txt": "\n".join([
            "00COTAHIST",
            linha_cotahist("20250102", "02", "TSTE3", "ON NM", 10.00, "BRTSTEACNOR1"),
            linha_cotahist("20250103", "02", "TSTE3", "ON NM", 11.00, "BRTSTEACNOR1"),
            linha_cotahist("20250103", "02", "MILT3", "ON", 2500.00, "BRMILTACNOR1", fator=1000),
            linha_cotahist("20250103", "12", "TSTF11", "CI", 100.00, "BRTSTFCTF001"),
            linha_cotahist("20250103", "14", "TSTX11", "CI", 90.00, "BRTSTXCTF001"),
            linha_cotahist("20250103", "78", "TSTEA10", "ON", 1.00, "BRTSTEACNOR1", mercado="070"),
        ])})
        self.pasta = p

    def test_classifica_escala_e_nao_duplica(self):
        rodar(self.conn, "b3", arquivo=self.arquivo)
        antes = contagens(self.conn)
        rodar(self.conn, "b3", arquivo=self.arquivo)
        self.assertEqual(contagens(self.conn), antes)
        self.assertEqual(antes["ativos"], 4)      # a opção (mercado 070) não entra
        cat = lambda t: um(self.conn, "SELECT categoria_id FROM ativos a JOIN identificadores i ON "
                                      "i.ativo_id=a.id WHERE i.tipo='ticker' AND i.valor=?", t)
        self.assertEqual((cat("TSTE3"), cat("TSTF11"), cat("TSTX11")), ("acoes-br", "fiis-br", None))
        self.assertAlmostEqual(um(self.conn, "SELECT valor FROM cotacoes c JOIN series s ON s.id=c.serie_id "
                                             "JOIN ativos a ON a.id=s.ativo_id WHERE a.chave=?",
                                  "b3:isin:BRMILTACNOR1"), 2.5)   # preço por lote de 1000

    def test_etf_so_com_confirmacao(self):
        etfs = self.pasta.arquivo("etfs.csv", "ticker\nTSTX11\n")
        rodar(self.conn, "b3", arquivo=self.arquivo, etfs=etfs)
        self.assertEqual(um(self.conn, "SELECT categoria_id FROM ativos WHERE chave=?",
                            "b3:isin:BRTSTXCTF001"), "etfs-br")


CAB = "Symbol|Security Name|ETF|Test Issue\n"
CAB2 = "ACT Symbol|Security Name|Exchange|ETF|Test Issue\n"


class Nasdaq(unittest.TestCase):
    def setUp(self):
        self.conn, self.p = banco(), Pasta()

    def carregar(self, nas, outras):
        a = self.p.arquivo("n.txt", CAB + nas + "File Creation Time: 1|||\n")
        b = self.p.arquivo("o.txt", CAB2 + outras)
        return rodar(self.conn, "nasdaq", arquivo=f"{a},{b}")

    def test_classificacao(self):
        casos = {"Alfa Inc. - Common Stock": "acoes-us", "Beta S.A. American Depositary Shares": "acoes-us",
                 "Gama Acquisition Corp - Units": None, "Delta Inc. - Warrant": None,
                 "Epsilon 6.5% Series A Preferred Stock": None, "Zeta Income Fund Common Shares": "fundos-int",
                 "Eta Partners L.P. Common Units": "acoes-us",
                 "Teta Corporation Depositary Shares": None, "Iota S.A. Global Depositary Shares": "acoes-us",
                 "Kapa Mortgage Bonds, 4.875 % Series due 2066": None,
                 "Lambda Municipal Income Trust Common Stock": "fundos-int",
                 "Mi Health Realty Income Trust": "acoes-us", "Ni Property Trust, Inc. Common Stock": "acoes-us"}
        for nome, esperado in casos.items():
            classe = nasdaq.classificar(nome, "N")
            self.assertEqual(classe and classe[0], esperado, nome)
        self.assertEqual(nasdaq.classificar("Qualquer ETF", "Y"), ("etfs-us", "etf"))
        self.assertIsNone(nasdaq.classificar("Banco X ETNs due 2040", "Y"))  # ETN é dívida, não ETF

    def test_sumido_vira_inativo_sem_ser_apagado_e_ticker_reaproveitado_vira_outro_ativo(self):
        linhas = "AAA|Alfa Inc.|N|N\nBBB|Beta Corp.|N|N\nCCC|Gama Co.|N|N\n"
        self.carregar(linhas, "DDD|Delta ETF|P|Y|N\n")
        self.carregar(linhas.replace("CCC|Gama Co.|N|N\n", ""), "DDD|Delta ETF|P|Y|N\n")
        self.assertEqual(um(self.conn, "SELECT ativo FROM ativos WHERE chave='us:ticker:CCC'"), 0)
        self.carregar(linhas.replace("Gama Co.", "Omega Holdings"), "DDD|Delta ETF|P|Y|N\n")
        self.assertEqual(um(self.conn, "SELECT COUNT(*) FROM ativos WHERE chave LIKE 'us:ticker:CCC%'"), 2)
        self.carregar(linhas.replace("Gama Co.", "Omega Holdings"), "DDD|Delta ETF|P|Y|N\n")
        self.assertEqual(um(self.conn, "SELECT COUNT(*) FROM ativos WHERE chave LIKE 'us:ticker:CCC%'"), 2)

    def test_lista_truncada_e_recusada_e_nada_muda(self):
        self.carregar("AAA|A|N|N\nBBB|B|N|N\nCCC|C|N|N\n", "DDD|D|P|N|N\n")
        with self.assertRaisesRegex(RuntimeError, "suspeita"):
            self.carregar("AAA|A|N|N\n", "")
        self.assertEqual(um(self.conn, "SELECT COUNT(*) FROM ativos WHERE ativo=1"), 4)
        self.assertEqual(um(self.conn, "SELECT status FROM execucoes ORDER BY id DESC LIMIT 1"), "erro")


class TesouroDireto(unittest.TestCase):
    def test_cupons_cobertura_e_idempotencia(self):
        conn, p = banco(), Pasta()
        precos = p.arquivo("p.csv", "Tipo Titulo;Data Vencimento;Data Base;PU Base Manha;PU Venda Manha\n"
                           "Tesouro Prefixado com Juros Semestrais;01/01/2031;02/01/2025;1.000,00;1.000,00\n"
                           "Tesouro Prefixado com Juros Semestrais;01/01/2031;30/12/2025;1.010,00;1.010,00\n"
                           "Tesouro Selic;01/03/2031;30/12/2025;;15.000,50\n")
        cupons = p.arquivo("c.csv", "Tipo Titulo;Vencimento do Titulo;Data Resgate;PU;Quantidade;Valor\n"
                           "Tesouro Prefixado com Juros Semestrais;01/01/2031;02/01/2025;48,81;1;48,81\n")
        rodar(conn, "tesouro", arquivo=precos, cupons=cupons)
        antes = contagens(conn)
        rodar(conn, "tesouro", arquivo=precos, cupons=cupons)
        self.assertEqual(contagens(conn), antes)
        self.assertEqual((antes["ativos"], antes["proventos"]), (2, 1))
        self.assertEqual(um(conn, "SELECT base FROM series s JOIN ativos a ON a.id=s.ativo_id "
                                  "WHERE a.nome LIKE 'Tesouro Selic%'"), "total")


class CVM(unittest.TestCase):
    def test_fundos_guardam_o_ultimo_dia_do_mes_e_reconhecem_etf(self):
        conn, p = banco(), Pasta()
        diario = p.zip("d.zip", {"inf.csv": "CNPJ_FUNDO_CLASSE;ID_SUBCLASSE;DT_COMPTC;VL_QUOTA\n"
                                 "11.111.111/0001-11;;2025-01-30;1.00\n11.111.111/0001-11;;2025-01-31;1.02\n"
                                 "22.222.222/0001-22;;2025-01-31;50.0\n"})
        cad = p.arquivo("cad.csv", "CNPJ_FUNDO;DENOM_SOCIAL;SIT;DT_CANCEL\n"
                        "11.111.111/0001-11;FICTICIO MULTIMERCADO;CANCELADA;2025-02-10\n"
                        "22.222.222/0001-22;FICTICIO IBOVESPA FUNDO DE \xcdNDICE;EM FUNCIONAMENTO NORMAL;\n")
        rodar(conn, "cvm-fundos", arquivo=diario, cadastro=cad)
        antes = contagens(conn)
        rodar(conn, "cvm-fundos", arquivo=diario, cadastro=cad)
        self.assertEqual(contagens(conn), antes)
        self.assertEqual(antes["cotacoes"], 2)
        self.assertEqual(um(conn, "SELECT categoria_id FROM ativos WHERE chave='cvm:cnpj:22222222000122'"), "etfs-br")
        self.assertEqual(um(conn, "SELECT ativo FROM ativos WHERE chave='cvm:cnpj:11111111000111'"), 0)

    def test_fii_detecta_escala_percentual(self):
        conn, p = banco(), Pasta()
        comp = "CNPJ_Fundo_Classe;Data_Referencia;Versao;Percentual_Rentabilidade_Efetiva_Mes;Percentual_Dividend_Yield_Mes\n"
        comp += "".join(f"33.333.333/0001-33;2025-0{m}-01;1;1.5;0.8\n" for m in (1, 2, 3))
        geral = ("CNPJ_Fundo_Classe;Data_Referencia;Nome_Fundo_Classe;Codigo_ISIN\n"
                 "33.333.333/0001-33;2025-01-01;FII FICTICIO;BRTSTFCTF001\n")
        rodar(conn, "cvm-fii", arquivo=p.zip("f.zip", {"x_complemento_2025.csv": comp, "x_geral_2025.csv": geral}))
        self.assertAlmostEqual(um(conn, "SELECT valor FROM cotacoes LIMIT 1"), 0.015)
        self.assertEqual(um(conn, "SELECT chave FROM ativos"), "b3:isin:BRTSTFCTF001")

    def test_nome_de_etf(self):
        self.assertTrue(cvm.e_etf("X Classe de \xcdndice"))
        self.assertFalse(cvm.e_etf("Fundo Indexado a Precos"))


class OutrasFontes(unittest.TestCase):
    def test_nport_meses_e_percentual(self):
        conn, p = banco(), Pasta()
        arquivo = p.zip("n.zip", {
            "SUBMISSION.tsv": "ACCESSION_NUMBER\tREPORT_DATE\tFILING_DATE\nA1\t31-MAR-2025\t25-MAY-2025\n",
            "FUND_REPORTED_INFO.tsv": "ACCESSION_NUMBER\tSERIES_NAME\nA1\tFicticio Fund\n",
            "MONTHLY_TOTAL_RETURN.tsv": "ACCESSION_NUMBER\tCLASS_ID\tMONTHLY_TOTAL_RETURN1\tMONTHLY_TOTAL_RETURN2"
                                        "\tMONTHLY_TOTAL_RETURN3\nA1\tC000000001\t1.0\t-2.0\t3.0\n"})
        rodar(conn, "sec-nport", arquivo=arquivo)
        pontos = [tuple(r) for r in conn.execute("SELECT data, valor FROM cotacoes ORDER BY data")]
        self.assertEqual([d for d, _ in pontos], ["2025-01-31", "2025-02-28", "2025-03-31"])
        self.assertAlmostEqual(pontos[1][1], -0.02)

    def test_firds_xml(self):
        xml = (b'<x xmlns="urn:t"><RefData><FinInstrmGnlAttrbts><Id>DE000TEST001</Id><FullNm>Ficticia AG</FullNm>'
               b'<ClssfctnTp>ESVUFR</ClssfctnTp><NtnlCcy>EUR</NtnlCcy></FinInstrmGnlAttrbts>'
               b'<TradgVnRltdAttrbts><Id>XETR</Id></TradgVnRltdAttrbts></RefData></x>')
        r = next(esma.parse_firds(io.BytesIO(xml)))
        self.assertEqual((r["isin"], r["mic"], esma.classificar(r["isin"], r["cfi"])),
                         ("DE000TEST001", "XETR", ("acoes-eu", "acao")))
        self.assertIsNone(esma.classificar("US0000000001", "ESVUFR"))
        self.assertEqual(esma.classificar("IE00TEST0001", "CEOGEU")[0], "etfs-eu")

    def test_hkex_planilha(self):
        linhas = [["List"], ["Stock Code", "Name of Securities", "Category"], ["5", "TESTE", "Equity"],
                  ["823", "TESTE REIT", "Real Estate Investment Trusts"], ["9", "W", "Derivative Warrants"]]
        self.assertEqual([(c, k[0]) for c, _, k in hkex.parse(linhas)],
                         [("00005", "acoes-outros"), ("00823", "reits-int")])

    def test_fedinvest_html(self):
        html = ("<table><tr><th>CUSIP</th></tr><tr><td>91282TEST</td><td>NOTE</td><td>4.000%</td>"
                "<td>11/15/2030</td><td></td><td>99.5</td><td>99.4</td><td>0.0</td></tr></table>")
        self.assertEqual(tesouro_eua.parse_fedinvest(html), {"91282TEST": 99.4})

    def test_bcb(self):
        doc = {"value": [{"tipoBoletim": "Intermedi\xe1rio", "cotacaoVenda": 9, "dataHoraCotacao": "2025-01-02 10:00"},
                         {"tipoBoletim": "Fechamento PTAX", "cotacaoVenda": 5.5, "dataHoraCotacao": "2025-01-02 13:00"}]}
        self.assertEqual(parse_ptax(doc), [("2025-01-02", 5.5)])
        self.assertEqual(parse_sgs([{"data": "02/01/2025", "valor": "0.05"}]), [("2025-01-02", 0.05)])

    def test_erro_nao_grava_metade_nem_expoe_chave(self):
        conn = banco()
        with self.assertRaises(RuntimeError):
            with db.execucao(conn, "eia") as cont:
                db.gravar_ativo(conn, chave="x", fonte="eia", visto_em=cont.visto_em, nome="x", tipo="commodity",
                                categoria=None)
                raise RuntimeError("falha em https://x?api_key=SEGREDO&a=1")
        self.assertEqual(um(conn, "SELECT COUNT(*) FROM ativos"), 0)
        self.assertNotIn("SEGREDO", um(conn, "SELECT erro FROM execucoes"))


if __name__ == "__main__":
    unittest.main()
