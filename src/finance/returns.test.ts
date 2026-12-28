import { describe, expect, it } from 'vitest'
import type { HistoricalSeries } from '../domain/types'
import {
  calculateAnnualizedReturn,
  calculateCumulativeReturn,
  calculatePerformance,
} from './returns'

describe('financial returns', () => {
  it('calcula retorno acumulado', () => {
    expect(calculateCumulativeReturn(100, 125)).toBeCloseTo(0.25)
  })

  it('calcula retorno anualizado', () => {
    expect(calculateAnnualizedReturn(100, 121, 2)).toBeCloseTo(0.1)
  })

  it('calcula desempenho com resultados conhecidos', () => {
    const series: HistoricalSeries = {
      assetId: 'teste',
      ticker: 'TEST',
      source: 'Teste',
      currency: 'BRL',
      updatedAt: '2025-01-01T00:00:00.000Z',
      points: [
        { date: '2023-01-01T00:00:00.000Z', value: 100 },
        { date: '2024-01-01T00:00:00.000Z', value: 110 },
        { date: '2025-01-01T00:00:00.000Z', value: 121 },
      ],
    }

    const performance = calculatePerformance(series)

    expect(performance.accumulated).toBeCloseTo(0.21)
    expect(performance.annualized).toBeCloseTo(0.1)
    expect(performance.positiveYears).toBe(2)
    expect(performance.negativeYears).toBe(0)
  })
})
