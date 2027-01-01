import type { Portfolio } from '../domain/types'
import { loadCategory } from './investdb'

export const selectAssetsAutomatically = async (portfolio: Portfolio, periodYears: number) => {
  const categoryIds = [...new Set(portfolio.slices.map((slice) => slice.categoryId))]
  const rankings = new Map(await Promise.all(categoryIds.map(async (id) => {
    const assets = await loadCategory(id)
    const ranked = assets.filter((asset) =>
      asset.active && !asset.index && asset.returns[periodYears]?.series !== undefined)
      .sort((a, b) => b.returns[periodYears].value - a.returns[periodYears].value || a.id.localeCompare(b.id))
    return [id, ranked] as const
  })))
  const used = new Set<string>()
  const missingCategories = new Set<string>()
  const slices = portfolio.slices.map((slice) => {
    const candidate = rankings.get(slice.categoryId)?.find((asset) => !used.has(asset.id))
    if (!candidate) {
      missingCategories.add(slice.categoryId)
      return slice
    }
    used.add(candidate.id)
    return { ...slice, assetId: candidate.id }
  })
  const distinct = slices.map((slice, i) => {
    if (slice !== portfolio.slices[i] || !slice.assetId) return slice
    if (used.has(slice.assetId)) return { ...slice, assetId: undefined }
    used.add(slice.assetId)
    return slice
  })
  return { slices: distinct, missingCategories: [...missingCategories] }
}
