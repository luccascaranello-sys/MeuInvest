import type { Portfolio, ValidationResult } from './types'

const PERCENTAGE_TOLERANCE = 1e-6

export function calculateTotalPercentage(portfolio: Portfolio): number {
  return portfolio.slices.reduce((total, slice) => total + slice.percentage, 0)
}

export function validatePortfolio(portfolio: Portfolio): ValidationResult {
  const errors: string[] = []
  const sliceIds = new Set<string>()

  if (portfolio.slices.length === 0) {
    errors.push('A carteira deve possuir pelo menos uma fatia.')
  }

  for (const slice of portfolio.slices) {
    if (!slice.id.trim()) {
      errors.push('Toda fatia deve possuir um identificador.')
    } else if (sliceIds.has(slice.id)) {
      errors.push(`O identificador da fatia "${slice.id}" está repetido.`)
    } else {
      sliceIds.add(slice.id)
    }

    if (!slice.categoryId.trim()) {
      errors.push(`A fatia "${slice.id}" deve possuir uma categoria.`)
    }

    if (!Number.isFinite(slice.percentage)) {
      errors.push(`O percentual da fatia "${slice.id}" deve ser um número válido.`)
    } else if (slice.percentage <= 0) {
      errors.push(`O percentual da fatia "${slice.id}" deve ser maior que zero.`)
    } else if (slice.percentage > 100) {
      errors.push(`O percentual da fatia "${slice.id}" não pode exceder 100%.`)
    }
  }

  const total = calculateTotalPercentage(portfolio)
  if (
    Number.isFinite(total) &&
    Math.abs(total - 100) > PERCENTAGE_TOLERANCE
  ) {
    errors.push(`A soma dos percentuais deve ser 100%; atual: ${total}%.`)
  }

  return { valid: errors.length === 0, errors }
}
