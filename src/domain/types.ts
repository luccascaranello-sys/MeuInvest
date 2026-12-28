export interface PortfolioSlice {
  id: string
  percentage: number
  categoryId: string
  assetId?: string
}

export interface Portfolio {
  id: string
  name: string
  slices: PortfolioSlice[]
}

export interface Category {
  id: string
  name: string
  description: string
  color: string
}

export interface Asset {
  id: string
  name: string
  ticker: string
  categoryId: string
  market: string
  currency: string
  instrumentType: string
  source: string
  minimumInvestment?: string
  costs?: string
  acquisitionConditions?: string
  internationalAccess?: string
}

export interface HistoricalPoint {
  date: string
  value: number
}

export interface HistoricalSeries {
  assetId: string
  ticker: string
  source: string
  currency: string
  points: HistoricalPoint[]
  updatedAt: string
}

export interface AssetPerformance {
  accumulated: number
  annualized: number
  positiveYears: number
  negativeYears: number
  annualReturns: Array<{ year: number; return: number }>
  startDate: string
  endDate: string
  points: HistoricalPoint[]
}

export interface PortfolioResult {
  accumulated: number
  annualized: number
  annualReturns: Array<{ year: number; return: number }>
  contributions: Array<{ assetId: string; contribution: number }>
  evolution: HistoricalPoint[]
  rebalanceMode: 'none' | 'annual'
}

export interface ProviderAdapter {
  id: string
  name: string
  getHistoricalSeries(
    asset: Asset,
    periodYears: number,
  ): Promise<HistoricalSeries>
}

export interface ValidationResult {
  valid: boolean
  errors: string[]
}
