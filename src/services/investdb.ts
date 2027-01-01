import { categories, getAssetsByCategory } from '../data/catalog'
import type { Asset, HistoricalSeries, PortfolioSlice } from '../domain/types'

interface Source {
  nome: string
  url: string | null
  licenca: string
}

export interface PublishedReturn {
  value: number
  annualized: number
  real: number | null
  realAnnualized?: number | null
  source: string
  from: string
  to: string
  basis: 'total' | 'preco'
  view: 'mercado' | 'patrimonial'
  note: string | null
  series?: string
  original?: { currency: string; value: number; annualized: number }
}

interface Manifest {
  date: string
  sources: Record<string, Source>
  coverage: Record<string, { assets: number; withReturns: number; file?: string }>
  notice: string
}

type PublishedAsset = Pick<Asset, 'id' | 'name' | 'ticker' | 'currency' | 'market'> & {
  type: string
  source: string | null
  active: boolean
  index: boolean
  returns: Record<string, PublishedReturn>
  file?: string
  missing?: string
  missingPeriods?: Record<string, string>
}

export type CatalogAsset = Asset & Pick<PublishedAsset, 'active' | 'index' | 'returns' | 'file' | 'missing' | 'missingPeriods'> & {
  dataId: string
  legacy?: boolean
}

const requests = new Map<string, Promise<unknown>>()
const read = <T>(path: string): Promise<T> => {
  const previous = requests.get(path)
  if (previous) return previous as Promise<T>
  const request = fetch(`${import.meta.env.BASE_URL}dados/${path}`)
    .then(async (response) => {
      if (!response.ok) throw new Error(`A base do MeuInvest está indisponível (HTTP ${response.status}).`)
      if (path.endsWith('.gz')) {
        const contents = await response.arrayBuffer()
        const signature = new Uint8Array(contents, 0, Math.min(contents.byteLength, 2))
        // O servidor pode declarar Content-Encoding e deixar o navegador descompactar.
        if (signature[0] === 0x1f && signature[1] === 0x8b) {
          const stream = new Blob([contents]).stream().pipeThrough(new DecompressionStream('gzip'))
          return new Response(stream).json() as Promise<T>
        }
        return new Response(contents).json() as Promise<T>
      }
      return response.json() as Promise<T>
    })
    .catch((error: unknown) => {
      requests.delete(path)
      throw error
    })
  requests.set(path, request)
  return request
}

export const getManifest = () => read<Manifest>('manifesto.json')

const catalogs = new Map<string, Promise<CatalogAsset[]>>()
export function loadCategory(categoryId: string): Promise<CatalogAsset[]> {
  if (!categories.some((category) => category.id === categoryId)) return Promise.resolve([])
  const cached = catalogs.get(categoryId)
  if (cached) return cached

  const request = getManifest().then(async (manifest) => {
    const legacy = getAssetsByCategory(categoryId)
    const coverage = Object.hasOwn(manifest.coverage, categoryId) ? manifest.coverage[categoryId] : undefined
    const published = coverage
      ? await read<PublishedAsset[]>(`catalogo/${coverage.file ?? `${categoryId}.json`}`)
      : []
    const matched = new Set<string>()
    const result: CatalogAsset[] = published.map((item) => {
      const existing = item.active && item.ticker
        ? legacy.find((asset) =>
          !matched.has(asset.id) && (asset.ticker === item.ticker ||
            (item.market === 'Brasil' && asset.ticker.replace(/\.SA$/, '') === item.ticker)))
        : undefined
      if (existing) matched.add(existing.id)
      return {
        ...item,
        dataId: item.id,
        id: existing?.id ?? item.id,
        ticker: item.ticker || existing?.ticker || '',
        categoryId,
        instrumentType: item.type,
        source: (item.source && manifest.sources[item.source]?.nome) || 'Cadastro MeuInvest',
      }
    })
    for (const asset of legacy) {
      if (!matched.has(asset.id)) {
        result.push({
          ...asset, source: 'Cadastro MeuInvest', dataId: asset.id, active: true, legacy: true,
          index: false, returns: {}, missing: 'Sem histórico público integrado para este ativo.',
        })
      }
    }
    return result
  }).catch((error: unknown) => {
    catalogs.delete(categoryId)
    throw error
  })
  catalogs.set(categoryId, request)
  return request
}

export const loadSliceAsset = async (slice: PortfolioSlice) =>
  (await loadCategory(slice.categoryId)).find((asset) =>
    asset.id === slice.assetId || asset.dataId === slice.assetId)

export const getPublishedReturn = (asset: CatalogAsset, period: number): PublishedReturn => {
  const result = asset.returns[String(period)]
  if (result) return result
  throw new Error(asset.missingPeriods?.[period] ?? asset.missing ?? `Sem rentabilidade publicada para ${period} ano(s).`)
}

export async function loadSeries(
  asset: CatalogAsset,
  period: number,
  performance = getPublishedReturn(asset, period),
): Promise<HistoricalSeries> {
  if (!asset.file || performance.series === undefined) {
    throw new Error(`Não há série mensal completa para ${asset.name} no período escolhido.`)
  }
  const [manifest, shard] = await Promise.all([
    getManifest(),
    read<Record<string, Record<string, number[]>>>(`series/${asset.file}.json`),
  ])
  const values = shard[asset.dataId]?.[performance.series]?.slice(-(period * 12 + 1))
  if (!values || values.length !== period * 12 + 1 || values.some((v) => !Number.isFinite(v) || v <= 0)) {
    throw new Error(`A série mensal de ${asset.name} está incompleta.`)
  }

  const [year, month] = manifest.date.split('-').map(Number)
  return {
    assetId: asset.id,
    ticker: asset.ticker,
    source: manifest.sources[performance.source].nome,
    currency: 'BRL',
    updatedAt: manifest.date,
    points: values.map((value, i) => ({
      date: new Date(Date.UTC(year, month - period * 12 + i, 0)).toISOString().slice(0, 10),
      value: value / values[0],
    })),
  }
}
