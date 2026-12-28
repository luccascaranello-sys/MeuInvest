import { describe, expect, it } from 'vitest'
import { calculateTotalPercentage, validatePortfolio } from './portfolio'
import type { Portfolio } from './types'

const createPortfolio = (
  percentages: number[],
): Portfolio => ({
  id: 'carteira-teste',
  name: 'Carteira teste',
  slices: percentages.map((percentage, index) => ({
    id: `fatia-${index + 1}`,
    percentage,
    categoryId: `categoria-${index + 1}`,
  })),
})

describe('validatePortfolio', () => {
  it('aceita uma composição que soma exatamente 100%', () => {
    const portfolio = createPortfolio([40, 35, 25])

    expect(calculateTotalPercentage(portfolio)).toBe(100)
    expect(validatePortfolio(portfolio)).toEqual({ valid: true, errors: [] })
  })

  it('rejeita percentuais negativos', () => {
    const result = validatePortfolio(createPortfolio([110, -10]))

    expect(result.valid).toBe(false)
    expect(result.errors).toContain(
      'O percentual da fatia "fatia-2" deve ser maior que zero.',
    )
  })

  it('rejeita soma diferente de 100%', () => {
    const result = validatePortfolio(createPortfolio([60, 30]))

    expect(result.valid).toBe(false)
    expect(result.errors.some((error) => error.includes('deve ser 100%'))).toBe(
      true,
    )
  })

  it('rejeita identificadores de fatia repetidos', () => {
    const portfolio = createPortfolio([50, 50])
    portfolio.slices[1].id = portfolio.slices[0].id

    const result = validatePortfolio(portfolio)

    expect(result.valid).toBe(false)
    expect(result.errors.some((error) => error.includes('está repetido'))).toBe(
      true,
    )
  })
})
