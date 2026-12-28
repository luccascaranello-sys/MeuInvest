import type {
  AssetPerformance,
  HistoricalPoint,
  HistoricalSeries,
} from '../domain/types'

const MS_PER_YEAR = 365.25 * 24 * 60 * 60 * 1000

export const calculateCumulativeReturn = (
  startValue: number,
  endValue: number,
): number => {
  if (startValue <= 0) {
    throw new Error('O valor inicial deve ser maior que zero.')
  }
  return endValue / startValue - 1
}

export const calculateAnnualizedReturn = (
  startValue: number,
  endValue: number,
  years: number,
): number => {
  if (years <= 0) {
    throw new Error('O período deve ser maior que zero.')
  }
  return Math.pow(endValue / startValue, 1 / years) - 1
}

export const calculateAnnualReturns = (
  points: HistoricalPoint[],
): Array<{ year: number; return: number }> => {
  const byYear = new Map<number, HistoricalPoint[]>()
  for (const point of points) {
    const year = new Date(point.date).getUTCFullYear()
    const current = byYear.get(year) ?? []
    current.push(point)
    byYear.set(year, current)
  }

  const years = [...byYear.keys()].sort((a, b) => a - b)
  const results: Array<{ year: number; return: number }> = []
  for (let index = 1; index < years.length; index += 1) {
    const previous = byYear.get(years[index - 1])
    const current = byYear.get(years[index])
    if (!previous?.length || !current?.length) {
      continue
    }
    const start = previous[previous.length - 1].value
    const end = current[current.length - 1].value
    results.push({
      year: years[index],
      return: calculateCumulativeReturn(start, end),
    })
  }
  return results
}

export const calculatePerformance = (
  series: HistoricalSeries,
): AssetPerformance => {
  if (series.points.length < 2) {
    throw new Error(`A série ${series.ticker} possui histórico insuficiente.`)
  }

  const sorted = [...series.points].sort((a, b) =>
    a.date.localeCompare(b.date),
  )
  const first = sorted[0]
  const last = sorted[sorted.length - 1]
  const elapsedYears =
    (new Date(last.date).getTime() - new Date(first.date).getTime()) /
    MS_PER_YEAR
  if (elapsedYears <= 0) {
    throw new Error(`A série ${series.ticker} possui datas inválidas.`)
  }

  const annualReturns = calculateAnnualReturns(sorted)
  return {
    accumulated: calculateCumulativeReturn(first.value, last.value),
    annualized: calculateAnnualizedReturn(
      first.value,
      last.value,
      elapsedYears,
    ),
    positiveYears: annualReturns.filter((item) => item.return > 0).length,
    negativeYears: annualReturns.filter((item) => item.return < 0).length,
    annualReturns,
    startDate: first.date,
    endDate: last.date,
    points: sorted,
  }
}
