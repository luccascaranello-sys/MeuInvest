import type {
  Asset,
  HistoricalPoint,
  HistoricalSeries,
  ProviderAdapter,
} from '../domain/types'

interface YahooChartResponse {
  chart?: {
    error?: { description?: string }
    result?: Array<{
      timestamp?: number[]
      indicators?: {
        adjclose?: Array<{ adjclose?: Array<number | null> }>
        quote?: Array<{ close?: Array<number | null> }>
      }
    }>
  }
}

const cache = new Map<string, { expiresAt: number; series: HistoricalSeries }>()
const CACHE_DURATION_MS = 15 * 60 * 1000

const fetchWithTimeout = async (url: string): Promise<Response> => {
  const controller = new AbortController()
  const timeout = window.setTimeout(() => controller.abort(), 12_000)

  try {
    return await fetch(url, { signal: controller.signal })
  } finally {
    window.clearTimeout(timeout)
  }
}

export const yahooProvider: ProviderAdapter = {
  id: 'yahoo',
  name: 'Yahoo Finance',
  async getHistoricalSeries(
    asset: Asset,
    periodYears: number,
  ): Promise<HistoricalSeries> {
    const cacheKey = `${asset.ticker}:${periodYears}`
    const cached = cache.get(cacheKey)
    if (cached && cached.expiresAt > Date.now()) {
      return cached.series
    }

    const period2 = Math.floor(Date.now() / 1000)
    const period1 = Math.floor(
      new Date(
        Date.now() - periodYears * 365.25 * 24 * 60 * 60 * 1000,
      ).getTime() / 1000,
    )
    const url =
      `https://query1.finance.yahoo.com/v8/finance/chart/${encodeURIComponent(asset.ticker)}?` +
      `period1=${period1}&period2=${period2}&interval=1mo&events=div%2Csplits`

    let response: Response
    try {
      response = await fetchWithTimeout(url)
    } catch (error) {
      throw new Error(
        `Não foi possível consultar o Yahoo Finance para ${asset.ticker}: ${
          error instanceof Error ? error.message : 'falha de rede'
        }`,
      )
    }

    if (!response.ok) {
      throw new Error(
        `Yahoo Finance respondeu com status ${response.status} para ${asset.ticker}.`,
      )
    }

    const payload = (await response.json()) as YahooChartResponse
    const errorDescription = payload.chart?.error?.description
    if (errorDescription) {
      throw new Error(`Yahoo Finance: ${errorDescription}`)
    }

    const result = payload.chart?.result?.[0]
    const timestamps = result?.timestamp
    const adjusted = result?.indicators?.adjclose?.[0]?.adjclose
    const close = result?.indicators?.quote?.[0]?.close
    const values = adjusted ?? close

    if (!timestamps || !values || timestamps.length !== values.length) {
      throw new Error(
        `Yahoo Finance não retornou uma série comparável para ${asset.ticker}.`,
      )
    }

    const points: HistoricalPoint[] = timestamps.flatMap((timestamp, index) => {
      const value = values[index]
      if (value === null || !Number.isFinite(value)) {
        return []
      }
      return [{ date: new Date(timestamp * 1000).toISOString(), value }]
    })

    if (points.length < 2) {
      throw new Error(
        `Yahoo Finance retornou histórico insuficiente para ${asset.ticker}.`,
      )
    }

    const series: HistoricalSeries = {
      assetId: asset.id,
      ticker: asset.ticker,
      source: 'Yahoo Finance',
      currency: asset.currency,
      points,
      updatedAt: new Date().toISOString(),
    }
    cache.set(cacheKey, {
      expiresAt: Date.now() + CACHE_DURATION_MS,
      series,
    })
    return series
  },
}
