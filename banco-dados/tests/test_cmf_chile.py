import csv
import io
import unittest
import zipfile
from datetime import date

from investdb.conectores import cmf_chile


class TestCMFChile(unittest.TestCase):
    def test_cota_patrimonial_e_recorte(self):
        def linha(dia, moeda, livro, economico):
            dados = [dia, "UNICA", moeda, livro, economico, "0", "0", "0", "0", "CMF"]
            return "<tr>" + "".join(f"<td>{valor}</td>" for valor in dados) + "</tr>"

        consulta = (
            "<!-- begin inc/valores_cuota/fondos_inversion.php --><table>"
            "<tr><th>Fecha</th><th>Serie</th><th>Moneda</th><th>Valor Libro</th></tr>"
            + linha("26/11/2026", "$$", "1000,00", "1200,00")
            + linha("27/11/2026", "", "0", "0")
            + linha("28/11/2026", "$$", "1300,00", "1200,00")
            + linha("30/11/2026", "$$", "1.310,62", "1200,00")
            + linha("01/12/2026", "$$", "1400,00", "1200,00")
            + "</table><!-- end inc/valores_cuota/fondos_inversion.php -->"
        )
        pontos = cmf_chile.cotas(consulta.encode(), date(2026, 11, 27), date(2026, 11, 30))
        self.assertEqual(pontos, {"2026-11-30": 1310.62})

    def test_taxas_cruzadas_so_em_dias_com_as_duas_observacoes(self):
        texto = io.StringIO()
        escritor = csv.writer(texto)
        escritor.writerow(["FREQ", "Frequency", "REF_AREA", "Reference area", "CURRENCY", "Currency",
                          "COLLECTION", "Collection", "2026-11-27", "2026-11-30"])
        escritor.writerow(["D", "Daily", "CL", "Chile", "CLP", "Chilean peso", "A", "Average", "NaN", 900])
        escritor.writerow(["D", "Daily", "BR", "Brazil", "BRL", "Brazilian real", "A", "Average", 5, 5.4])
        arquivo = io.BytesIO()
        with zipfile.ZipFile(arquivo, "w") as zip_bis:
            zip_bis.writestr("WS_XRU_csv_col.csv", texto.getvalue())
        pontos = cmf_chile.cambio(arquivo.getvalue(), date(2026, 11, 1), date(2026, 11, 30))
        self.assertEqual(pontos, {"2026-11-30": 0.006})
