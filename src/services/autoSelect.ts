import type { Portfolio, PortfolioSlice } from '../domain/types'
import { getAssetsByCategory } from '../data/catalog'
import { calculatePerformance } from '../finance/returns'
import { getProvider } from './providerRegistry'

export interface AutoSelectionResult {
  slices: PortfolioSlice[]
  missingCategories: string[]
  errors: string[]
}

export const selectAssetsAutomatically = async (
  portfolio: Portfolio,
  periodYears: number,
): Promise<AutoSelectionResult> => {
  const grouped = new Map<string, PortfolioSlice[]>()
  for (const slice of portfolio.slices) {
    const group = grouped.get(slice.categoryId) ?? []
    group.push(slice)
    grouped.set(slice.categoryId, group)
  }

  const used = new Set<string>()
  const resultSlices = portfolio.slices.map((slice) => ({ ...slice }))
  const missingCategories: string[] = []
  const errors: string[] = []

  for (const [categoryId, slices] of grouped) {
    const candidates = getAssetsByCategory(categoryId)
    if (candidates.length === 0) {
      missingCategories.push(categoryId)
      continue
    }

    const ranked = await Promise.allSettled(
      candidates.map(async (asset) => {
        const series = await getProvider('yahoo').getHistoricalSeries(
          asset,
          periodYears,
        )
        const performance = calculatePerformance(series)
        return { asset, performance }
      }),
    )

    const eligible = ranked
      .flatMap((item) => (item.status === 'fulfilled' ? [item.value] : []))
      .sort(
        (a, b) =>
          b.performance.accumulated - a.performance.accumulated,
      )

    for (const item of ranked) {
      if (item.status === 'rejected') {
        errors.push(
          item.reason instanceof Error
            ? item.reason.message
            : 'Falha desconhecida ao consultar ativo.',
        )
      }
    }

    for (let index = 0; index < slices.length; index += 1) {
      const candidate = eligible.find(
        (item) => !used.has(item.asset.id),
      )
      if (!candidate) {
        missingCategories.push(categoryId)
        break
      }
      const target = resultSlices.find((slice) => slice.id === slices[index].id)
      if (target) {
        target.assetId = candidate.asset.id
      }
      used.add(candidate.asset.id)
    }
  }

  return { slices: resultSlices, missingCategories, errors }
}
