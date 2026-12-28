import type { HistoricalPoint, HistoricalSeries } from '../domain/types'

const findClosest = (
  points: HistoricalPoint[],
  date: string,
): HistoricalPoint | undefined => {
  const target = new Date(date).getTime()
  let result: HistoricalPoint | undefined
  let distance = Number.POSITIVE_INFINITY
  for (const point of points) {
    const current = Math.abs(new Date(point.date).getTime() - target)
    if (current < distance) {
      result = point
      distance = current
    }
  }
  return result
}

export const convertSeries = (
  series: HistoricalSeries,
  fxSeries: HistoricalSeries,
): HistoricalSeries => ({
  ...series,
  currency: fxSeries.currency,
  points: series.points.map((point) => {
    const rate = findClosest(fxSeries.points, point.date)
    if (!rate) {
      throw new Error(
        `Não há taxa cambial disponível para ${point.date}.`,
      )
    }
    return { date: point.date, value: point.value * rate.value }
  }),
})
