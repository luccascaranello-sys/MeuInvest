"""Cliente HTTP só com a biblioteca padrão: hosts em lista fechada, HTTPS, repetição e limite de taxa."""
from __future__ import annotations

import hashlib
import http.cookiejar
import json
import os
import time
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path

from .db import redigir

HOSTS = frozenset({
    "olinda.bcb.gov.br", "api.bcb.gov.br", "www.tesourotransparente.gov.br", "bvmf.bmfbovespa.com.br",
    "dados.cvm.gov.br", "www.nasdaqtrader.com", "www.sec.gov", "registers.esma.europa.eu",
    "firds.esma.europa.eu", "www.hkex.com.hk", "www.treasurydirect.gov", "api.eia.gov",
    "thedocs.worldbank.org", "community-api.coinmetrics.io", "api.tiingo.com", "raw.githubusercontent.com",
    "www.bundesbank.de", "markets.bisq.network",
    "cashlogy.kr", "data-api.ecb.europa.eu", "eth.drpc.org", "coins.llama.fi", "fileservice.sparcero.com",
    "www.cmfchile.cl", "data.bis.org",
})
INTERVALO = {"www.sec.gov": 0.15, "www.treasurydirect.gov": 0.6, "api.tiingo.com": 1.0,
             "community-api.coinmetrics.io": 0.7, "www.bundesbank.de": 0.5,
             "markets.bisq.network": 0.8, "cashlogy.kr": 0.9, "eth.drpc.org": 0.8, "coins.llama.fi": 0.5,
             "fileservice.sparcero.com": 0.65, "www.cmfchile.cl": 1.0}
MB = 1024 * 1024


def validar(url: str) -> str:
    partes = urllib.parse.urlsplit(url)
    if partes.scheme != "https" or partes.hostname not in HOSTS:
        raise ValueError(f"URL fora das fontes permitidas: {redigir(url)}")
    return partes.hostname


class _Redirecionamento(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        validar(newurl)
        return super().redirect_request(req, fp, code, msg, headers, newurl)


class Cliente:
    def __init__(self, cache: Path | str = ".cache"):
        self.cache = Path(cache)
        self.abridor = urllib.request.build_opener(
            _Redirecionamento(), urllib.request.HTTPCookieProcessor(http.cookiejar.CookieJar()))
        self._ultimo: dict[str, float] = {}

    def _abrir(self, url: str, cabecalhos=None, dados=None, tentativas: int = 4):
        host = validar(url)
        agente = "investdb/1.0"
        if host == "www.sec.gov":
            agente = os.environ.get("SEC_USER_AGENT", "")
            if "@" not in agente:
                raise RuntimeError("defina SEC_USER_AGENT com um e-mail de contato (exigência da SEC)")
        pedido = urllib.request.Request(url, data=dados, headers={"User-Agent": agente, **(cabecalhos or {})})
        for tentativa in range(1, tentativas + 1):
            espera = INTERVALO.get(host, 0.2) - (time.monotonic() - self._ultimo.get(host, 0))
            if espera > 0:
                time.sleep(espera)
            self._ultimo[host] = time.monotonic()
            try:
                return self.abridor.open(pedido, timeout=120)
            except urllib.error.HTTPError as erro:
                if erro.code not in (429, 500, 502, 503, 504) or tentativa == tentativas:
                    raise RuntimeError(f"HTTP {erro.code} em {redigir(url)}") from None
                pausa = erro.headers.get("Retry-After", "")
                time.sleep(min(int(pausa), 60) if pausa.isdigit() else 2 ** tentativa)
            except urllib.error.URLError as erro:
                if tentativa == tentativas:
                    raise RuntimeError(f"falha de rede em {redigir(url)}: {erro.reason}") from None
                time.sleep(2 ** tentativa)

    def obter(self, url: str, cabecalhos=None, dados=None, max_bytes: int = 300 * MB) -> bytes:
        with self._abrir(url, cabecalhos, dados) as resposta:
            corpo = resposta.read(max_bytes + 1)
        if len(corpo) > max_bytes:
            raise RuntimeError(f"resposta acima do limite em {redigir(url)}")
        return corpo

    def json(self, url: str, cabecalhos=None):
        return json.loads(self.obter(url, cabecalhos))

    def baixar(self, url: str, imutavel: bool = False, max_bytes: int = 3000 * MB) -> Path:
        """Grava em disco (arquivos grandes). imutavel=True reaproveita o arquivo já baixado."""
        self.cache.mkdir(parents=True, exist_ok=True)
        nome = Path(urllib.parse.urlsplit(url).path).name or "arquivo"
        destino = self.cache / f"{hashlib.sha256(url.encode()).hexdigest()[:12]}_{nome}"
        if imutavel and destino.exists():
            return destino
        parcial, total = destino.with_suffix(destino.suffix + ".parcial"), 0
        with self._abrir(url) as resposta, parcial.open("wb") as saida:
            while bloco := resposta.read(MB):
                total += len(bloco)
                if total > max_bytes:
                    raise RuntimeError(f"arquivo acima do limite em {redigir(url)}")
                saida.write(bloco)
        parcial.replace(destino)
        return destino
