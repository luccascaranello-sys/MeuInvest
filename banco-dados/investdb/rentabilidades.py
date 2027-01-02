"""Calcula 1, 5, 10 e 20 anos numa data-base comum. Recalcular uma data-base apaga e regrava as linhas dela."""
from __future__ import annotations

from datetime import date

from . import calculo, catalogo, db
from .calculo import PRAZOS, SemDados

TIPOS_NEGOCIADOS = {"acao", "adr", "bdr", "etf", "fii", "reit", "cef", "cota_listada", "fundo"}
SQL = ("INSERT INTO rentabilidades(ativo_id,data_base,prazo_anos,moeda,medida,perspectiva,acumulada,anualizada,"
       "tipo_retorno,data_inicial,data_final,fonte_id,observacao,motivo_vazio,calculado_em) "
       "VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)")


def _dados(conn, serie_id: int) -> list:
    return [(r[0], r[1]) for r in conn.execute(
        "SELECT data, valor FROM cotacoes WHERE serie_id=? ORDER BY data", (serie_id,))]


def _eventos(conn, ativo_id: int, fontes=None):
    """Usa uma única fonte de proventos (a de maior cobertura) para não contar o mesmo evento duas vezes."""
    c = next((r for r in conn.execute(
        "SELECT * FROM cobertura_proventos WHERE ativo_id=? ORDER BY desde, ate DESC", (ativo_id,)
    ) if fontes is None or r["fonte_id"] in fontes), None)
    if not c:
        return [], None
    linhas = conn.execute("SELECT data_ex, valor, fator FROM proventos WHERE ativo_id=? AND fonte_id=?",
                          (ativo_id, c["fonte_id"]))
    eventos = [calculo.Evento(d, dinheiro=v or 0.0, fator=f or 1.0) for d, v, f in linhas]
    return eventos, (c["desde"], c["ate"])


class _Cambio:
    """Reais por unidade, da série de maior prioridade que cubra as duas datas."""

    def __init__(self, conn, fontes=None):
        self.conn, self.fontes, self.cache, self.medias = conn, fontes, {}, {}

    def _series(self, moeda: str) -> list:
        if moeda not in self.cache:
            a = db.ativo_por(self.conn, "moeda", moeda)
            self.cache[moeda] = [(s[0], _dados(self.conn, s[0])) for s in self.conn.execute(
                "SELECT id, fonte_id FROM series WHERE ativo_id=? ORDER BY prioridade, id", (a["id"],))
                if self.fontes is None or s[1] in self.fontes] if a else []
        return self.cache[moeda]

    def par(self, moeda: str, d0: str, d1: str, media_do_mes: bool = False):
        for serie_id, serie in self._series(moeda):
            a, b = calculo.localizar(serie, date.fromisoformat(d0)), calculo.localizar(serie, date.fromisoformat(d1))
            if a and b:
                if not media_do_mes:
                    return a[1], b[1]
                if serie_id not in self.medias:
                    meses = {}
                    for d, v in serie:
                        meses.setdefault(d[:7], []).append(v)
                    self.medias[serie_id] = {m: sum(v) / len(v) for m, v in meses.items()}
                medias = self.medias[serie_id]
                if d0[:7] in medias and d1[:7] in medias:
                    return medias[d0[:7]], medias[d1[:7]]
        raise SemDados(f"sem câmbio {moeda}/BRL para {d0} e {d1}")


def periodo(ativo, serie, dados, eventos, cobertura, data_base: date, anos: int):
    """(acumulada, tipo_retorno, data_inicial, data_final) na moeda da série."""
    alvo = calculo.subtrair_anos(data_base, anos)
    if serie["tipo"] == "retorno_mensal":
        mensais = {d[:7]: v for d, v in dados}
        return calculo.compor_mensais(mensais, alvo, data_base), "total", alvo.isoformat(), data_base.isoformat()
    fim = calculo.localizar(dados, data_base)
    if not fim:
        if not ativo["ativo"] and ativo["data_fim"] and ativo["data_fim"] <= data_base.isoformat():
            raise SemDados(f"ativo encerrado em {ativo['data_fim']}; sem preço na data-base")
        if dados[-1][0] < data_base.isoformat():
            raise SemDados(f"série termina em {dados[-1][0]}, antes da data-base")
        raise SemDados("sem cotação próxima da data-base")
    inicio = calculo.localizar(dados, alvo)
    if not inicio:
        if dados[0][0] > alvo.isoformat():
            raise SemDados(f"histórico insuficiente: série começa em {dados[0][0]}")
        raise SemDados(f"lacuna na série perto de {alvo.isoformat()}")
    d0, d1 = inicio[0], fim[0]
    motivos_lacuna = {"cvm-cda": "sem marcação concordante no CDA", "cvm-cda-ext": "sem marcação concordante no CDA",
                      "bundesbank": "sem preço de referência do Bundesbank",
                      "ethereum-dex": "sem negociações concordantes na Uniswap",
                      "bisq": "sem negociações concordantes na Bisq",
                      "cmf-chile": "sem valor patrimonial da CMF e câmbio do BIS na mesma data",
                      "sparcero": "sem observação mensal elegível no arquivo da Sparcero"}
    if serie["fonte_id"] in motivos_lacuna:
        meses_com_dados = {d[:7] for d, _ in dados if d0 <= d <= d1}
        meses = [alvo.isoformat()[:7], *calculo.meses_entre(alvo, data_base)]
        faltam = [mes for mes in meses if mes not in meses_com_dados]
        if faltam:
            raise SemDados(f"{motivos_lacuna[serie['fonte_id']]} em {faltam[0]}")
    if serie["base"] == "total":
        return calculo.retorno_periodo(dados, [], d0, d1), "total", d0, d1
    if serie["tipo"] in ("fechamento", "cota") and ativo["tipo"] in TIPOS_NEGOCIADOS:
        saltos = calculo.detectar_saltos(dados, eventos, d0, d1)
        if saltos:
            raise SemDados(f"salto de preço sem evento registrado em {saltos[0]} (possível desdobramento ou grupamento)")
    completo = cobertura is not None and cobertura[0] <= d0 and cobertura[1] >= d1
    r = calculo.retorno_periodo(dados, eventos, d0, d1, com_proventos=completo)
    return r, "total" if completo else "preco", d0, d1


def observacao(ativo, serie, tipo_fonte: str):
    partes = []
    if serie["tipo"] == "media_mensal":
        partes.append("média mensal (não é fechamento); em reais, usa o câmbio médio do mês")
    if ativo["tipo"] == "moeda":
        partes.append("variação da cotação em reais, sem juros da moeda")
    if ativo["tipo"] == "commodity" and serie["tipo"] == "spot":
        partes.append("preço à vista, sem armazenagem nem rolagem de futuros")
    if ativo["tipo"] == "cripto":
        partes.append("sem staking nem forks")
    if ativo["e_indice"]:
        partes.append("índice de referência, não é título investível")
    if serie["perspectiva"] == "patrimonial":
        partes.append("base patrimonial (cota), não é preço de mercado")
    if serie["tipo"] == "cota" and serie["base"] == "preco":
        partes.append("variação da cota publicada, sem adicionar distribuições em dinheiro")
    if serie["fonte_id"] == "tesouro" and any(t in ativo["nome"].lower() for t in ("renda+", "educa+")):
        partes.append("variação do preço unitário, sem reinvestimento de amortizações")
    if tipo_fonte == "espelho":
        partes.append("carga provisória via espelho")
    if serie["fonte_id"] == "cvm-cda":
        partes.append("valor de mercado por unidade nas carteiras declaradas à CVM; sem ajuste de proventos ou desdobramentos")
    if serie["fonte_id"] == "cvm-cda-ext":
        partes.append("valor de mercado por unidade declarado em reais à CVM; sem ajuste de proventos ou desdobramentos")
    if serie["fonte_id"] == "bundesbank":
        partes.append("preço limpo de referência em Frankfurt, sem juros acumulados nem cupons")
    if serie["fonte_id"] == "ethereum-dex":
        partes.append("referência mensal da Uniswap v3 em USDC, usado como aproximação de 1 USD")
    if serie["fonte_id"] == "bisq":
        partes.append("mediana de negócios em USD na Bisq em um dos últimos três dias do mês")
    if serie["fonte_id"] == "fsc-krx":
        partes.append("fechamento em KRW, sem reinvestir distribuições, com câmbio cruzado do Banco Central Europeu")
    if serie["fonte_id"] == "sparcero":
        partes.append("mediana de negócios em Stuttgart, em percentual do valor nominal, sem adicionar cupons"
                      if ativo["tipo"] == "titulo" else
                      "fechamento mensal da Xetra, sem adicionar dividendos")
    if serie["fonte_id"] == "cmf-chile":
        partes.append("valor contábil por cota da CMF em pesos chilenos; conversão pelo câmbio cruzado do BIS (WS_XRU)")
    return "; ".join(partes) or None


def calcular(conn, data_base: date, somente_publicas=False) -> dict:
    base = data_base.isoformat()
    conn.execute("DELETE FROM rentabilidades WHERE data_base=?", (base,))
    publicas = {r[0] for r in conn.execute(
        "SELECT id FROM fontes WHERE exibicao IN ('permitida','com_atribuicao')"
    )} if somente_publicas else None
    cambio, momento = _Cambio(conn, publicas), db.agora()
    ipca = {r[0][:7]: r[1] for r in conn.execute(
        "SELECT c.data, c.valor FROM ativos a JOIN series s ON s.ativo_id=a.id JOIN cotacoes c ON c.serie_id=s.id "
        "WHERE a.chave='bcb:ipca'")}
    tipos_fonte = dict(conn.execute("SELECT id, tipo FROM fontes").fetchall())
    preenchidas = vazias = 0
    linhas: list = []

    def gravar(a, n, moeda, medida, persp="mercado", acum=None, tipo=None, d0=None, d1=None, fonte=None,
               obs=None, motivo=None):
        nonlocal preenchidas, vazias
        preenchidas += acum is not None
        vazias += acum is None
        linhas.append((a["id"], base, n, moeda, medida, persp, acum,
                       None if acum is None else calculo.anualizar(acum, n), tipo, d0, d1, fonte, obs, motivo, momento))

    for a in conn.execute("SELECT * FROM ativos WHERE categoria_id IS NOT NULL ORDER BY id").fetchall():
        escolhidas = {}
        for s in conn.execute("SELECT * FROM series WHERE ativo_id=? ORDER BY prioridade, id", (a["id"],)).fetchall():
            if s["perspectiva"] not in escolhidas and (publicas is None or s["fonte_id"] in publicas):
                dados = _dados(conn, s["id"])
                if dados:
                    escolhidas[s["perspectiva"]] = (s, dados)
        if not escolhidas:
            motivo = catalogo.MOTIVO_SEM_SERIE.get(a["categoria_id"], catalogo.MOTIVO_PADRAO)
            for n in PRAZOS:
                gravar(a, n, "BRL", "nominal", motivo=motivo)
            continue
        eventos, cobertura = _eventos(conn, a["id"], publicas)
        for persp, (s, dados) in escolhidas.items():
            moeda, obs = s["moeda"], observacao(a, s, tipos_fonte[s["fonte_id"]])
            for n in PRAZOS:
                try:
                    acum, tipo, d0, d1 = periodo(a, s, dados, eventos, cobertura, data_base, n)
                except SemDados as erro:
                    for m, medida in {(moeda, "nominal"), ("BRL", "nominal"), ("BRL", "real_ipca")}:
                        gravar(a, n, m, medida, persp, fonte=s["fonte_id"], obs=obs, motivo=str(erro))
                    continue
                comum = dict(persp=persp, tipo=tipo, d0=d0, d1=d1, fonte=s["fonte_id"], obs=obs)
                em_reais, motivo = acum, None
                if moeda != "BRL":
                    gravar(a, n, moeda, "nominal", acum=acum, **comum)
                    try:
                        em_reais = calculo.converter(acum, *cambio.par(moeda, d0, d1, s["tipo"] == "media_mensal"))
                    except SemDados as erro:
                        em_reais, motivo = None, str(erro)
                if em_reais is None:
                    comum["tipo"] = None
                gravar(a, n, "BRL", "nominal", acum=em_reais, motivo=motivo, **comum)
                i0, i1 = ipca.get(d0[:7]), ipca.get(d1[:7])
                if em_reais is not None and i0 and i1:
                    gravar(a, n, "BRL", "real_ipca", acum=calculo.deflacionar(em_reais, i0, i1), **comum)
                else:
                    comum["tipo"] = None
                    gravar(a, n, "BRL", "real_ipca",
                           motivo=motivo or "IPCA não carregado para o período", **comum)
        if len(linhas) > 5000:
            conn.executemany(SQL, linhas)
            linhas.clear()
    conn.executemany(SQL, linhas)
    conn.commit()
    return {"preenchidas": preenchidas, "vazias": vazias}
