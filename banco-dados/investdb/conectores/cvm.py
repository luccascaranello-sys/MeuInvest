"""CVM Dados Abertos: fundos (cota diária, guardada no último dia de cada mês), FII e ofertas."""
from __future__ import annotations

import re
from datetime import date
from pathlib import Path

from .. import calculo, db
from .comum import coluna, digitos, mediana, sem_acentos, tabela, tabelas_do_zip

BASE = "https://dados.cvm.gov.br/dados/"
CAD = BASE + "FI/CAD/DADOS/cad_fi.csv"
REGISTRO = BASE + "FI/CAD/DADOS/registro_fundo_classe.zip"
DIARIO = BASE + "FI/DOC/INF_DIARIO/DADOS/inf_diario_fi_{:%Y%m}.zip"
DIARIO_HIST = BASE + "FI/DOC/INF_DIARIO/DADOS/HIST/inf_diario_fi_{}.zip"
FII = BASE + "FII/DOC/INF_MENSAL/DADOS/inf_mensal_fii_{}.zip"
OFERTAS = BASE + "OFERTA/DISTRIB/DADOS/oferta_distribuicao.zip"
INATIVO = re.compile(r"CANCELAD|ENCERRAD|LIQUIDAD")


def e_etf(nome: str) -> bool:
    """A denominação oficial de fundo de índice traz a expressão (regra da CVM)."""
    return bool(re.search(r"(FUNDO|CLASSE) DE INDICE", sem_acentos(nome).upper()))


def _cadastro(leitores) -> dict:
    cadastro = {}
    for leitor in leitores:
        f = leitor.fieldnames
        cnpj = coluna(f, "CNPJ_Classe", "CNPJ_FUNDO", "CNPJ_Fundo", obrigatoria=False)
        nome = coluna(f, "Denominacao_Social", "DENOM_SOCIAL", obrigatoria=False)
        if not cnpj or not nome:
            continue
        sit = coluna(f, "Situacao", "SIT", obrigatoria=False)
        fim = coluna(f, "DT_CANCEL", "Data_Cancelamento", "Data_Inicio_Situacao", "Data_Situacao", obrigatoria=False)
        for linha in leitor:
            cadastro[digitos(linha[cnpj])] = (linha[nome].strip(), (linha.get(sit) or "").upper(), linha.get(fim) or "")
    return cadastro


def parse_inf_diario(leitor):
    f = leitor.fieldnames
    cnpj = coluna(f, "CNPJ_FUNDO_CLASSE", "CNPJ_FUNDO")
    data, cota = coluna(f, "DT_COMPTC"), coluna(f, "VL_QUOTA")
    sub = coluna(f, "ID_SUBCLASSE", obrigatoria=False)
    for linha in leitor:
        valor = float(linha[cota] or 0)
        if valor > 0:
            yield digitos(linha[cnpj]), (linha.get(sub) or "").strip() if sub else "", linha[data], valor


def cadastro_cvm(cliente):
    cadastro = _cadastro([tabela(cliente.baixar(CAD).read_bytes(), ";")])
    cadastro.update(_cadastro(r for _, r in tabelas_do_zip(cliente.baixar(REGISTRO), r"registro_classe")))
    return cadastro


def _gravar_fundos(conn, cont, fim_de_mes: dict, cadastro: dict, ids: dict) -> None:
    for chave_fundo, meses in fim_de_mes.items():
        cnpj, sub = chave_fundo
        if chave_fundo not in ids:
            nome, situacao, fim = cadastro.get(cnpj, (f"Fundo CNPJ {cnpj}", "", ""))
            encerrado = bool(INATIVO.search(sem_acentos(situacao)))
            etf = e_etf(nome)
            ativo = db.gravar_ativo(
                conn, chave=f"cvm:cnpj:{cnpj}" + (f":{sub}" if sub else ""), fonte="cvm", visto_em=cont.visto_em,
                nome=nome + (f" (subclasse {sub})" if sub else ""), tipo="etf" if etf else "fundo",
                categoria="etfs-br" if etf else "fundos-br", moeda="BRL", data_fim=fim[:10] or None
                if encerrado else None, inativo_motivo=f"situação na CVM: {situacao}" if encerrado else None,
                identificadores=[("cnpj", cnpj)])
            ids[chave_fundo] = db.gravar_serie(conn, ativo, "cvm", "cota", "BRL", "preco", "patrimonial", 20)
            cont.ativos += 1
        serie = ids[chave_fundo]
        aceitos = []
        for mes, (data, valor) in meses.items():
            inicio = mes + "-01"
            fim = calculo.somar_meses(date.fromisoformat(inicio), 1).isoformat()
            ultimo = conn.execute(
                "SELECT data FROM cotacoes WHERE serie_id=? AND data>=? AND data<? ORDER BY data DESC LIMIT 1",
                (serie, inicio, fim),
            ).fetchone()
            if ultimo and ultimo[0] > data:
                continue
            conn.execute("DELETE FROM cotacoes WHERE serie_id=? AND data>=? AND data<?", (serie, inicio, data))
            aceitos.append((data, valor))
        cont.cotacoes += db.gravar_cotacoes(conn, serie, sorted(aceitos))


def meses_a_carregar(desde: int, hoje: date):
    """(url, imutavel): anuais até 2020 e mensais de 2021 em diante."""
    for ano in range(desde, min(2021, hoje.year + 1)):
        yield DIARIO_HIST.format(ano), True
    d = date(max(desde, 2021), 1, 1)
    while d <= hoje:
        yield DIARIO.format(d), (hoje - d).days > 120
        d = calculo.somar_meses(d, 1)


def carregar_fundos(conn, cont, args, cliente) -> None:
    hoje = args.data_base or calculo.data_base_padrao(date.today())
    if args.arquivo:
        arquivos = [Path(args.arquivo)]
        cadastro = _cadastro([tabela(Path(args.cadastro).read_bytes(), ";")]) if args.cadastro else {}
    else:
        cadastro = cadastro_cvm(cliente)
        arquivos = (cliente.baixar(u, imutavel=i) for u, i in meses_a_carregar(args.desde or 2005, hoje))
    ids: dict = {}
    for arquivo in arquivos:
        fim_de_mes: dict = {}
        for _, leitor in tabelas_do_zip(arquivo, r"\.csv$"):
            for cnpj, sub, data, cota in parse_inf_diario(leitor):
                meses = fim_de_mes.setdefault((cnpj, sub), {})
                if data >= meses.get(data[:7], ("",))[0]:
                    meses[data[:7]] = (data, cota)
        _gravar_fundos(conn, cont, fim_de_mes, cadastro, ids)
    if not ids:
        raise RuntimeError("nenhuma cota lida do informe diário")


def parse_fii(caminho) -> tuple[dict, dict]:
    """Devolve ({cnpj: (nome, isin)}, {cnpj: {mes: (versao, rentabilidade, dy)}})."""
    cadastro, meses = {}, {}
    for nome_csv, leitor in tabelas_do_zip(caminho, r"(geral|complemento).*\.csv$"):
        f = leitor.fieldnames
        cnpj = coluna(f, "CNPJ_Fundo_Classe", "CNPJ_Fundo")
        ref, versao = coluna(f, "Data_Referencia"), coluna(f, "Versao", obrigatoria=False)
        if "complemento" in nome_csv.lower():
            rent = coluna(f, "Percentual_Rentabilidade_Efetiva_Mes")
            dy = coluna(f, "Percentual_Dividend_Yield_Mes")
            for linha in leitor:
                if not (linha[rent] or "").strip():
                    continue
                chave, mes = digitos(linha[cnpj]), linha[ref][:7]
                v = int(linha.get(versao) or 0) if versao else 0
                if v >= meses.setdefault(chave, {}).get(mes, (-1,))[0]:
                    meses[chave][mes] = (v, float(linha[rent]), float(linha[dy] or 0))
        else:
            nome = coluna(f, "Nome_Fundo_Classe", "Nome_Fundo")
            isin = coluna(f, "Codigo_ISIN", obrigatoria=False)
            for linha in leitor:
                cadastro[digitos(linha[cnpj])] = (linha[nome].strip(), (linha.get(isin) or "").strip() if isin else "")
    return cadastro, meses


def escala_fii(meses: dict) -> float:
    """O arquivo pode trazer fração (0,008) ou percentual (0,8). Decide pela mediana do dividend yield."""
    dys = [abs(dy) for m in meses.values() for _, _, dy in m.values() if dy]
    if len(dys) < 3:
        raise ValueError("poucos dados de dividend yield para determinar a escala do informe FII")
    return 100.0 if mediana(dys) >= 0.05 else 1.0


def carregar_fii(conn, cont, args, cliente) -> None:
    hoje = args.data_base or calculo.data_base_padrao(date.today())
    arquivos = [Path(args.arquivo)] if args.arquivo else [
        cliente.baixar(FII.format(a), imutavel=a < hoje.year - 1) for a in range(max(args.desde or 2016, 2016), hoje.year + 1)]
    cadastro, meses = {}, {}
    for arquivo in arquivos:
        c, m = parse_fii(arquivo)
        cadastro.update(c)
        for cnpj, valores in m.items():
            meses.setdefault(cnpj, {}).update(valores)
    escala = escala_fii(meses)
    situacoes = cadastro_cvm(cliente) if not args.arquivo else {}
    donos: dict = {}
    for cnpj, (_, isin) in cadastro.items():
        donos.setdefault(isin, []).append(cnpj)
    for cnpj, (nome, isin) in cadastro.items():
        isin_unico = bool(re.fullmatch(r"BR[A-Z0-9]{10}", isin)) and len(donos[isin]) == 1
        _, situacao, fim = situacoes.get(cnpj, ("", "", ""))
        encerrado = bool(INATIVO.search(sem_acentos(situacao)))
        ativo = db.gravar_ativo(
            conn, chave=f"b3:isin:{isin}" if isin_unico else f"cvm:cnpj:{cnpj}", fonte="cvm",
            visto_em=cont.visto_em, nome=nome, tipo="fii", categoria="fiis-br", moeda="BRL",
            categoria_confirmada=True,
            identificadores=[("cnpj", cnpj)] + ([("isin", isin)] if isin_unico else []),
            data_fim=(fim[:10] or None) if encerrado else None,
            inativo_motivo=f"situação na CVM: {situacao}" if encerrado else None)
        cont.ativos += 1
        pontos = []
        for mes, (_, rent, _) in sorted(meses.get(cnpj, {}).items()):
            if abs(rent / escala) > 0.5:
                cont.ignorados += 1     # retorno mensal acima de 50%: não usar sem conferência
                continue
            pontos.append((calculo.fim_de_mes(date.fromisoformat(mes + "-01")).isoformat(), rent / escala))
        if pontos:
            serie = db.gravar_serie(conn, ativo, "cvm", "retorno_mensal", "BRL", "total", "patrimonial", 10)
            cont.cotacoes += db.gravar_cotacoes(conn, serie, pontos)


def parse_ofertas(leitor):
    f = leitor.fieldnames
    tipo = coluna(f, "Nome_Valor_Mobiliario", "Tipo_Ativo", "Valor_Mobiliario", "Tipo_Ativo_Mobiliario")
    emissor, cnpj = coluna(f, "Nome_Emissor"), coluna(f, "CNPJ_Emissor")
    emissao = coluna(f, "Emissao", "Numero_Emissao", obrigatoria=False)
    serie = coluna(f, "Serie", "Numero_Serie", obrigatoria=False)
    id_origem = coluna(f, "ID_Origem", obrigatoria=False)
    sistema = coluna(f, "Sistema_Origem", obrigatoria=False)
    for linha in leitor:
        t = sem_acentos(linha[tipo]).upper().strip()
        if re.search(r"DEBENTURE|\bCRI\b|\bCRA\b|RECEBIVEIS|LETRA FINANCEIRA|NOTAS? (COMERCIA|PROMISS)", t):
            codigo = (linha.get(id_origem) or "").strip()
            origem = (linha.get(sistema) or "").strip()
            yield (digitos(linha[cnpj]), linha[emissor].strip(), t,
                   (linha.get(emissao) or "").strip(), (linha.get(serie) or "").strip(),
                   f"{origem}:{codigo}" if codigo else "")


def carregar_ofertas(conn, cont, args, cliente) -> None:
    arquivo = Path(args.arquivo) if args.arquivo else cliente.baixar(OFERTAS)
    for _, leitor in tabelas_do_zip(arquivo, r"\.csv$"):
        for cnpj, emissor, tipo, emissao, serie, codigo in parse_ofertas(leitor):
            slug = re.sub(r"[^A-Z0-9]+", "-", tipo).strip("-")
            if not codigo and not (cnpj and emissao):
                cont.ignorados += 1
                continue
            chave = codigo or f"{cnpj}:{slug}:{emissao}:{serie}"
            db.gravar_ativo(
                conn, chave=f"cvm:oferta:{chave}", fonte="cvm", visto_em=cont.visto_em,
                nome=f"{tipo.title()} {emissor}" + (f" · {codigo}" if codigo else f" · emissão {emissao}"),
                tipo="titulo", categoria="renda-fixa-privada-br", moeda="BRL", emissor=emissor,
                identificadores=[("cnpj", cnpj)])
            cont.ativos += 1
