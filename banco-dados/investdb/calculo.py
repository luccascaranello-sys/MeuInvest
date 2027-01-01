"""Matemática de rentabilidade. Funções puras: sem banco, sem rede, sem estimativas.

Quando falta dado, levantam SemDados com o motivo, que vai para rentabilidades.motivo_vazio.
Uma "série" é uma lista [(data_iso, valor)] ordenada por data.
"""
from __future__ import annotations

import bisect
import calendar
from dataclasses import dataclass
from datetime import date, timedelta

PRAZOS = (1, 5, 10, 20)
TOLERANCIA_DIAS = 10


class SemDados(Exception):
    pass


@dataclass(frozen=True)
class Evento:
    data_ex: str
    dinheiro: float = 0.0   # por unidade detida na véspera
    fator: float = 1.0      # unidades novas por antiga


def fim_de_mes(d: date) -> date:
    return d.replace(day=calendar.monthrange(d.year, d.month)[1])


def somar_meses(d: date, n: int, ultimo_dia: bool = False) -> date:
    ano, mes0 = divmod(d.year * 12 + d.month - 1 + n, 12)
    alvo = date(ano, mes0 + 1, 1)
    fim = fim_de_mes(alvo).day
    return alvo.replace(day=fim if ultimo_dia else min(d.day, fim))


def subtrair_anos(d: date, n: int) -> date:
    """Mesma data n anos antes; fim de mês continua fim de mês."""
    return somar_meses(d, -12 * n, ultimo_dia=d == fim_de_mes(d))


def data_base_padrao(hoje: date) -> date:
    return hoje.replace(day=1) - timedelta(days=1)


def localizar(serie, alvo: date, tolerancia: int = TOLERANCIA_DIAS):
    """Última observação em ou antes de `alvo`, a no máximo `tolerancia` dias corridos."""
    i = bisect.bisect_right(serie, (alvo.isoformat(), float("inf"))) - 1
    if i < 0 or (alvo - date.fromisoformat(serie[i][0])).days > tolerancia:
        return None
    return serie[i]


def _valor_exato(serie, d: str) -> float:
    i = bisect.bisect_left(serie, (d,))
    if i < len(serie) and serie[i][0] == d:
        return serie[i][1]
    raise SemDados(f"sem cotação em {d}")


def _agrupar(eventos, d0: str, d1: str, com_dinheiro: bool):
    por_data: dict[str, tuple[float, float]] = {}
    for e in eventos:
        if d0 < e.data_ex <= d1:
            f, caixa = por_data.get(e.data_ex, (1.0, 0.0))
            por_data[e.data_ex] = (f * e.fator, caixa + (e.dinheiro if com_dinheiro else 0.0))
    return sorted(por_data.items())


def multiplicador(serie, eventos, d0: str, d1: str, com_proventos: bool = True) -> float:
    """Unidades detidas em d1 para cada unidade comprada em d0, reinvestindo na data-ex."""
    total = 1.0
    for data_ex, (fator, caixa) in _agrupar(eventos, d0, d1, com_proventos):
        if caixa:
            i = bisect.bisect_left(serie, (data_ex,))
            if i >= len(serie) or serie[i][0] > d1 or serie[i][1] <= 0 or (
                    date.fromisoformat(serie[i][0]) - date.fromisoformat(data_ex)).days > TOLERANCIA_DIAS:
                raise SemDados(f"provento de {data_ex} sem preço para reinvestimento")
            fator += caixa / serie[i][1]
        total *= fator
    return total


def retorno_periodo(serie, eventos, d0: str, d1: str, com_proventos: bool = True) -> float:
    p0, p1 = _valor_exato(serie, d0), _valor_exato(serie, d1)
    if p0 <= 0 or p1 <= 0:
        raise SemDados("preço não positivo em uma das datas-âncora")
    return p1 * multiplicador(serie, eventos, d0, d1, com_proventos) / p0 - 1


def anualizar(acumulada: float, anos: int) -> float:
    return -1.0 if acumulada <= -1 else (1 + acumulada) ** (1 / anos) - 1


def converter(acumulada: float, cambio0: float, cambio1: float) -> float:
    """Retorno em reais de um ativo em moeda estrangeira (câmbio = reais por unidade)."""
    return (1 + acumulada) * cambio1 / cambio0 - 1


def deflacionar(acumulada: float, indice0: float, indice1: float) -> float:
    return (1 + acumulada) / (indice1 / indice0) - 1


def meses_entre(inicio: date, fim: date):
    """Meses 'AAAA-MM' depois de `inicio` até `fim`, inclusive."""
    d = inicio.replace(day=1)
    while (d.year, d.month) < (fim.year, fim.month):
        d = somar_meses(d, 1)
        yield f"{d.year:04d}-{d.month:02d}"


def compor_mensais(retornos: dict, inicio: date, fim: date) -> float:
    meses = list(meses_entre(inicio, fim))
    faltam = [m for m in meses if m not in retornos]
    if faltam:
        raise SemDados(f"faltam {len(faltam)} de {len(meses)} meses de retorno (primeiro: {faltam[0]})")
    total = 1.0
    for m in meses:
        total *= 1 + retornos[m]
    return total - 1


def indice_de_taxas(taxas, base: float = 100.0):
    """Taxas em % ao dia (CDI, Selic) -> índice. O valor na data d não inclui a taxa de d."""
    saida, indice = [], base
    for d, taxa in sorted(taxas):
        saida.append((d, indice))
        indice *= 1 + taxa / 100
    return saida


def detectar_saltos(serie, eventos, d0: str = "", d1: str = "9999", alta: float = 1.8, baixa: float = 0.55):
    """Datas em que o preço salta sem evento corporativo que explique (desdobramento não registrado)."""
    saltos = []
    for (anterior, p0), (d, p1) in zip(serie, serie[1:]):
        if d <= d0 or d > d1 or p0 <= 0 or p1 <= 0:
            continue
        fator, caixa = 1.0, 0.0
        for e in eventos:
            if anterior < e.data_ex <= d:
                fator, caixa = fator * e.fator, caixa + e.dinheiro
        if not baixa <= (p1 * fator + caixa) / p0 <= alta:
            saltos.append(d)
    return saltos


def mediana_dos_intervalos(datas: list) -> float:
    """Dias entre observações (serve para distinguir série diária de mensal)."""
    if len(datas) < 3:
        return 0
    dias = sorted((b - a).days for a, b in zip(datas, datas[1:]))
    return dias[len(dias) // 2]


def datas_cupom(vencimento: date, depois_de: date, ate: date):
    """Datas semestrais de cupom (convenção dos Treasuries): depois_de < data <= ate."""
    ultimo = vencimento == fim_de_mes(vencimento)
    datas, k = [], 0
    while (d := somar_meses(vencimento, -6 * k, ultimo)) > depois_de:
        if d <= ate:
            datas.append(d)
        k += 1
    return sorted(datas)


def juros_acumulados(vencimento: date, cupom_anual: float, ref: date, par: float = 100.0) -> float:
    """Actual/Actual semestral."""
    if ref >= vencimento:
        return 0.0
    ultimo = vencimento == fim_de_mes(vencimento)
    k = 0
    while somar_meses(vencimento, -6 * k, ultimo) > ref:
        k += 1
    anterior = somar_meses(vencimento, -6 * k, ultimo)
    proximo = somar_meses(vencimento, -6 * (k - 1), ultimo)
    return par * cupom_anual / 2 * (ref - anterior).days / (proximo - anterior).days
