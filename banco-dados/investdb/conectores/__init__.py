"""Registro dos conectores. Cada um recebe (conn, contadores, args, cliente)."""
from . import (
    b3, bcb, bitcoin_bisq, bundesbank, cmf_chile, commodities, cripto, cvm, cvm_cda, cvm_cda_exterior,
    esma, espelhos, ethereum_dex, hkex, krx, nasdaq, precos, sec, sparcero, tesouro, tesouro_eua,
)

CONECTORES = {
    "bcb-cambio": bcb.carregar_cambio, "bcb-indices": bcb.carregar_indices, "tesouro": tesouro.carregar,
    "treasury": tesouro_eua.carregar, "treasury-lista": tesouro_eua.carregar_lista,
    "bundesbank": bundesbank.carregar,
    "bitcoin-bisq": bitcoin_bisq.carregar,
    "ethereum-dex": ethereum_dex.carregar,
    "krx": krx.carregar,
    "sparcero": sparcero.carregar,
    "cmf-chile": cmf_chile.carregar,
    "b3": b3.carregar, "cvm-fundos": cvm.carregar_fundos,
    "cvm-fii": cvm.carregar_fii, "cvm-ofertas": cvm.carregar_ofertas, "cvm-cda": cvm_cda.carregar, "nasdaq": nasdaq.carregar,
    "cvm-cda-exterior": cvm_cda_exterior.carregar,
    "sec-listas": sec.carregar_listas, "sec-nport": sec.carregar_nport, "esma": esma.carregar,
    "hkex": hkex.carregar, "eia": commodities.carregar_eia, "worldbank": commodities.carregar_worldbank,
    "cripto": cripto.carregar, "tiingo": precos.carregar_tiingo, "csv-cotacoes": precos.carregar_csv_cotacoes,
    "csv-proventos": precos.carregar_csv_proventos, "espelhos": espelhos.carregar,
    "espelho-petroleo": espelhos.carregar_petroleo,
}

# Ordem da atualização automática (ficam fora os que exigem arquivo ou contrato).
ATUALIZACAO = ["bcb-cambio", "bcb-indices", "tesouro", "bundesbank", "b3", "cvm-fii", "cvm-fundos", "cvm-ofertas",
               "nasdaq", "sec-listas", "sec-nport", "esma", "hkex", "eia", "worldbank",
               "bitcoin-bisq", "ethereum-dex", "krx", "sparcero", "cmf-chile", "cripto"]
EXIGE_VARIAVEL = {"sec-listas": "SEC_USER_AGENT", "sec-nport": "SEC_USER_AGENT", "eia": "EIA_API_KEY"}
