import unittest
from datetime import date

from investdb.conectores.bitcoin_bisq import instante, referencia as referencia_btc
from investdb.conectores.ethereum_dex import POOL, SWAP, referencia as referencia_eth


class ReferenciasCriptoTest(unittest.TestCase):
    def test_median_btc_ignora_preco_extremo_e_negocios_fora_da_janela(self):
        dia = date(2026, 11, 30)
        horario = instante(dia) * 1000
        dados = [{"trade_date": horario, "price": p, "amount": 1}
                 for p in (100, 101, 101, 102, 103, 1_000)]
        dados += [{"trade_date": horario + 86_400_000, "price": 1, "amount": 1}] * 6
        self.assertEqual(referencia_btc(dados, dia, dia), ("2026-11-30", 101.5))
        self.assertIsNone(referencia_btc(dados[:4], dia, dia))

    def test_preco_eth_em_usdc_e_sem_negocios_duplicados(self):
        corte = 1_796_083_200
        raiz = round(2**96 * (10**12 / 2_500)**0.5)

        def evento(tx, momento, indice=0):
            return {"address": POOL, "topics": [SWAP], "timeStamp": hex(momento), "blockNumber": "0x1",
                    "logIndex": hex(indice), "data": "0x" + "0" * 128 + f"{raiz:064x}" + "0" * 128,
                    "transactionHash": tx}

        logs = [evento("a", corte - 5), evento("b", corte - 10), evento("a", corte - 5, 1),
                evento("c", corte), evento("d", corte - 1801)]
        self.assertIsNone(referencia_eth(logs, corte))
        logs.append(evento("e", corte - 100))
        self.assertAlmostEqual(referencia_eth(logs, corte), 2_500)
