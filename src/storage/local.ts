import type { Portfolio } from '../domain/types'

const STORAGE_KEY = 'meuinvest.portfolio.v1'

export const loadLocalPortfolio = (): Portfolio | null => {
  const raw = window.localStorage.getItem(STORAGE_KEY)
  if (!raw) {
    return null
  }
  const parsed = JSON.parse(raw) as Portfolio
  if (
    !parsed ||
    typeof parsed.id !== 'string' ||
    typeof parsed.name !== 'string' ||
    !Array.isArray(parsed.slices)
  ) {
    throw new Error('A carteira salva localmente possui formato inválido.')
  }
  return parsed
}

export const saveLocalPortfolio = (portfolio: Portfolio): void => {
  window.localStorage.setItem(STORAGE_KEY, JSON.stringify(portfolio))
}
