"""SEC: CIK, REITs (SIC 6798), classes de fundos e retorno total mensal (formulário N-PORT)."""
from __future__ import annotations

from datetime import date, datetime
from pathlib import Path

from .. import calculo, db
from .comum import coluna, mediana, tabelas_do_zip

BASE = "https://www.sec.gov/files/"
TICKERS = BASE + "company_tickers_exchange.json"
TICKERS_MF = BASE + "company_tickers_mf.json"
FSDS = BASE + "dera/data/financial-statement-data-sets/{}q{}.zip"
NPORT = BASE + "dera/data/form-n-port-data-sets/{}q{}_nport.zip"


def linhas_json(doc):
    return (dict(zip(doc["fields"], linha)) for linha in doc["data"])


def trimestres(desde: date, hoje: date):
    """Trimestres já encerrados, de `desde` até hoje."""
    ano, tri = desde.year, (desde.month - 1) // 3 + 1
    while (ano, tri) < (hoje.year, (hoje.month - 1) // 3 + 1):
        yield ano, tri
        ano, tri = (ano + 1, 1) if tri == 4 else (ano, tri + 1)


def carregar_listas(conn, cont, args, cliente) -> None:
    for x in linhas_json(cliente.json(TICKERS)):
        a = db.ativo_por(conn, "ticker", x["ticker"])
        if a and a["chave"].startswith("us:ticker:"):
            db.gravar_identificador(conn, a["id"], "cik", str(x["cik"]))
    for x in linhas_json(cliente.json(TICKERS_MF)):
        simbolo, classe = x.get("symbol") or "", x["classId"]
        a = db.ativo_por(conn, "class_id", classe) or (db.ativo_por(conn, "ticker", simbolo) if simbolo else None)
        if a is None:
            ativo_id = db.gravar_ativo(conn, chave=f"sec:class:{classe}", fonte="sec", visto_em=cont.visto_em,
                                       nome=f"{simbolo or 'Classe'} ({classe})", tipo="fundo",
                                       categoria="fundos-int", moeda="USD")
            cont.ativos += 1
        else:
            ativo_id = a["id"]
        for tipo, valor in (("class_id", classe), ("series_id", x["seriesId"]), ("ticker", simbolo)):
            db.gravar_identificador(conn, ativo_id, tipo, valor)
    # REITs: SIC 6798 nos últimos quatro trimestres das demonstrações enviadas à SEC.
    reits = set()
    hoje = date.today()
    for ano, tri in list(trimestres(calculo.somar_meses(hoje, -15), hoje))[-4:]:
        for _, leitor in tabelas_do_zip(cliente.baixar(FSDS.format(ano, tri), imutavel=True), r"^sub\.txt$", "\t", "utf-8"):
            cik, sic = coluna(leitor.fieldnames, "cik"), coluna(leitor.fieldnames, "sic")
            reits.update(linha[cik] for linha in leitor if linha[sic] == "6798")
    for cik in reits:
        conn.execute("UPDATE ativos SET categoria_id='reits-int', tipo='reit', categoria_confirmada=1 "
                     "WHERE tipo IN ('acao','reit') AND id IN "
                     "(SELECT ativo_id FROM identificadores WHERE tipo='cik' AND valor=?)", (str(int(cik)),))


def data_sec(texto: str) -> date:
    for formato in ("%Y-%m-%d", "%d-%b-%Y"):
        try:
            return datetime.strptime(texto.strip(), formato).date()
        except ValueError:
            pass
    raise ValueError(f"data não reconhecida no N-PORT: {texto!r}")


def parse_nport(caminho):
    """Gera (class_id, mes, retorno_percentual, data_do_arquivamento, nome_da_serie)."""
    def linhas(nome):
        for _, leitor in tabelas_do_zip(caminho, nome, "\t", "utf-8"):
            yield from leitor
    envios = {x["ACCESSION_NUMBER"]: (data_sec(x["REPORT_DATE"]), data_sec(x["FILING_DATE"]).isoformat())
              for x in linhas(r"^SUBMISSION\.tsv$")}
    nomes = {x["ACCESSION_NUMBER"]: x.get("SERIES_NAME", "") for x in linhas(r"^FUND_REPORTED_INFO\.tsv$")}
    for x in linhas(r"^MONTHLY_TOTAL_RETURN\.tsv$"):
        acc, classe = x["ACCESSION_NUMBER"], (x.get("CLASS_ID") or "").strip()
        if not classe or acc not in envios:
            continue
        relatorio, envio = envios[acc]
        for i, recuo in ((1, 2), (2, 1), (3, 0)):
            valor = (x.get(f"MONTHLY_TOTAL_RETURN{i}") or "").strip()
            if valor:
                mes = calculo.somar_meses(relatorio.replace(day=1), -recuo)
                yield classe, f"{mes:%Y-%m}", float(valor), envio, nomes.get(acc, "")


def carregar_nport(conn, cont, args, cliente) -> None:
    hoje = date.today()
    arquivos = [Path(args.arquivo)] if args.arquivo else (
        cliente.baixar(NPORT.format(a, t), imutavel=True)
        for a, t in trimestres(date(max(args.desde or 2019, 2019), 10 if (args.desde or 2019) <= 2019 else 1, 1), hoje))
    retornos, nomes = {}, {}
    for arquivo in arquivos:
        for classe, mes, valor, envio, nome in parse_nport(arquivo):
            if envio >= retornos.setdefault(classe, {}).get(mes, ("",))[0]:   # retificação mais nova vence
                retornos[classe][mes] = (envio, valor)
            nomes[classe] = nome
        if not args.arquivo:
            arquivo.unlink(missing_ok=True)   # cada trimestre é grande; não acumular em disco
    amostra = [abs(v) for m in retornos.values() for _, v in m.values() if v]
    if not amostra or mediana(amostra) < 0.1:
        raise ValueError("N-PORT vazio ou em escala inesperada (esperado: percentual)")
    for classe, meses in retornos.items():
        a = db.ativo_por(conn, "class_id", classe)
        if a is None:
            ativo_id = db.gravar_ativo(conn, chave=f"sec:class:{classe}", fonte="sec", visto_em=cont.visto_em,
                                       nome=f"{nomes[classe]} ({classe})", tipo="fundo", categoria="fundos-int",
                                       moeda="USD", identificadores=[("class_id", classe)])
        else:
            ativo_id = a["id"]
            if nomes[classe] and a["nome"].endswith(f"({classe})"):
                conn.execute("UPDATE ativos SET nome=? WHERE id=?", (f"{nomes[classe]} ({classe})", ativo_id))
        serie = db.gravar_serie(conn, ativo_id, "sec", "retorno_mensal", "USD", "total", "patrimonial", 10)
        pontos = [(calculo.fim_de_mes(date.fromisoformat(m + "-01")).isoformat(), v / 100) for m, (_, v) in meses.items()]
        cont.ativos += 1
        cont.cotacoes += db.gravar_cotacoes(conn, serie, pontos)
