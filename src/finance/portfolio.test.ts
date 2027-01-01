import { describe, expect, it } from 'vitest'
import type { HistoricalSeries } from '../domain/types'
import { simulatePortfolio } from './portfolio'

const createSeries = (
  assetId: string,
  values: number[],
): HistoricalSeries => ({
  assetId,
  ticker: assetId,
  source: 'Teste',
  currency: 'BRL',
  updatedAt: '2025-01-01T00:00:00.000Z',
  points: values.map((value, index) => ({
    date: `${2020 + index}-01-01T00:00:00.000Z`,
    value,
  })),
})

describe('portfolio simulation', () => {
  it('calcula uma carteira sem rebalanceamento', () => {
    const result = simulatePortfolio(
      [
        { assetId: 'a', weight: 0.5, series: createSeries('a', [100, 200]) },
        { assetId: 'b', weight: 0.5, series: createSeries('b', [100, 50]) },
      ],
      'none',
    )

    expect(result.accumulated).toBeCloseTo(0.25)
  })

  it('calcula uma carteira com rebalanceamento anual', () => {
    const result = simulatePortfolio(
      [
        {
          assetId: 'a',
          weight: 0.5,
          series: createSeries('a', [100, 200, 100]),
        },
        {
          assetId: 'b',
          weight: 0.5,
          series: createSeries('b', [100, 50, 100]),
        },
      ],
      'annual',
    )

    expect(result.accumulated).toBeCloseTo(0.5625)
    expect(result.contributions[0].contribution).toBeCloseTo(0.1875)
    expect(result.contributions[1].contribution).toBeCloseTo(0.375)
  })
})
