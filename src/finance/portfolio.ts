import type {
  HistoricalPoint,
  HistoricalSeries,
  PortfolioResult,
} from '../domain/types'
import {
  calculateAnnualizedReturn,
  calculateCumulativeReturn,
  calculateAnnualReturns,
} from './returns'

export interface PortfolioAsset {
  assetId: string
  weight: number
  series: HistoricalSeries
}

const findClosestPoint = (
  points: HistoricalPoint[],
  targetDate: string,
): HistoricalPoint | undefined => {
  const target = new Date(targetDate).getTime()
  let closest: HistoricalPoint | undefined
  let distance = Number.POSITIVE_INFINITY
  for (const point of points) {
    const currentDistance = Math.abs(
      new Date(point.date).getTime() - target,
    )
    if (currentDistance < distance) {
      closest = point
      distance = currentDistance
    }
  }
  return closest
}

export const simulatePortfolio = (
  assets: PortfolioAsset[],
  rebalanceMode: 'none' | 'annual',
): PortfolioResult => {
  if (assets.length === 0) {
    throw new Error('A simulação precisa de pelo menos um ativo.')
  }

  const totalWeight = assets.reduce((total, asset) => total + asset.weight, 0)
  if (Math.abs(totalWeight - 1) > 1e-6) {
    throw new Error('Os pesos da carteira devem somar 100%.')
  }

  const reference = [...assets[0].series.points].sort((a, b) =>
    a.date.localeCompare(b.date),
  )
  if (reference.length < 2) {
    throw new Error('A série de referência possui histórico insuficiente.')
  }

  const initialValues = new Map<string, number>()
  const previousPoints = new Map<string, HistoricalPoint>()
  const currentValues = new Map<string, number>()
  const rebalanceGains = new Map<string, number>()
  for (const asset of assets) {
    const first = asset.series.points[0]
    if (!first || first.value <= 0) {
      throw new Error(`A série ${asset.assetId} possui valor inicial inválido.`)
    }
    initialValues.set(asset.assetId, first.value)
    previousPoints.set(asset.assetId, first)
    currentValues.set(asset.assetId, asset.weight)
  }

  const evolution: HistoricalPoint[] = []
  let previousYear: number | undefined
  let portfolioValue = 1

  for (const referencePoint of reference) {
    const date = referencePoint.date
    const year = new Date(date).getUTCFullYear()
    if (
      rebalanceMode === 'annual' &&
      previousYear !== undefined &&
      year !== previousYear
    ) {
      for (const item of assets) {
        currentValues.set(item.assetId, portfolioValue * item.weight)
      }
    }

    let value = 0
    for (const asset of assets) {
      const point = findClosestPoint(asset.series.points, date)
      if (!point) {
        throw new Error(`Não foi possível alinhar ${asset.assetId} em ${date}.`)
      }
      const initial = initialValues.get(asset.assetId) ?? 0
      const normalized = point.value / initial
      if (rebalanceMode === 'none') {
        value += asset.weight * normalized
      } else {
        const previous = previousPoints.get(asset.assetId)
        const current = currentValues.get(asset.assetId) ?? asset.weight
        const ratio =
          previous && previous.value > 0 ? point.value / previous.value : 1
        const next = current * ratio
        currentValues.set(asset.assetId, next)
        rebalanceGains.set(asset.assetId, (rebalanceGains.get(asset.assetId) ?? 0) + next - current)
        previousPoints.set(asset.assetId, point)
        value += next
      }
    }
    previousYear = year
    portfolioValue = value
    evolution.push({ date, value: portfolioValue })
  }

  const first = evolution[0]
  const last = evolution[evolution.length - 1]
  const years =
    (new Date(last.date).getTime() - new Date(first.date).getTime()) /
    (365.25 * 24 * 60 * 60 * 1000)

  const annualReturns = calculateAnnualReturns(evolution)
  const contributions = assets.map((asset) => {
    if (rebalanceMode === 'annual') {
      return { assetId: asset.assetId, contribution: rebalanceGains.get(asset.assetId) ?? 0 }
    }
    const initial = initialValues.get(asset.assetId) ?? 0
    const lastPoint = findClosestPoint(asset.series.points, last.date)
    if (!lastPoint) {
      throw new Error(`Não foi possível calcular ${asset.assetId}.`)
    }
    return {
      assetId: asset.assetId,
      contribution:
        asset.weight * calculateCumulativeReturn(initial, lastPoint.value),
    }
  })

  return {
    accumulated: calculateCumulativeReturn(first.value, last.value),
    annualized: calculateAnnualizedReturn(first.value, last.value, years),
    annualReturns,
    contributions,
    evolution,
    rebalanceMode,
  }
}
