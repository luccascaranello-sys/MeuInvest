import { useEffect, useState } from 'react'
import type {
  AssetPerformance,
  Category,
  PortfolioSlice,
} from '../domain/types'
import { calculatePerformance } from '../finance/returns'
import { getManifest, getPublishedReturn, loadCategory, loadSeries } from '../services/investdb'
import type { CatalogAsset, PublishedReturn } from '../services/investdb'
import { AssetChart } from './AssetChart'

interface SliceEditorProps {
  slice: PortfolioSlice
  categories: Category[]
  onSave: (slice: PortfolioSlice) => void
  onDelete: (sliceId: string) => void
  onCancel: () => void
}

export function SliceEditor({
  slice,
  categories,
  onSave,
  onDelete,
  onCancel,
}: SliceEditorProps) {
  const [categoryId, setCategoryId] = useState(slice.categoryId)
  const [assetId, setAssetId] = useState(slice.assetId ?? '')
  const [percentage, setPercentage] = useState(slice.percentage)
  const [period, setPeriod] = useState(5)
  const [performance, setPerformance] = useState<AssetPerformance>()
  const [summary, setSummary] = useState<{ result: PublishedReturn; source: string; url: string | null }>()
  const [historyError, setHistoryError] = useState('')
  const [loading, setLoading] = useState(false)
  const [query, setQuery] = useState('')
  const [includeInactive, setIncludeInactive] = useState(false)
  const [catalog, setCatalog] = useState<{ categoryId: string; assets: CatalogAsset[]; error?: string }>()

  useEffect(() => {
    let current = true
    void loadCategory(categoryId).then(
      (assets) => {
        if (current) setCatalog({ categoryId, assets })
      },
      (error: unknown) => {
        if (current) setCatalog({ categoryId, assets: [], error: error instanceof Error
          ? error.message : 'O catálogo está indisponível.' })
      },
    )
    return () => { current = false }
  }, [categoryId])

  const availableAssets = catalog?.categoryId === categoryId ? catalog.assets : []
  const selectedAsset = availableAssets.find((asset) => asset.id === assetId || asset.dataId === assetId)
  const normalize = (value: string) => value.normalize('NFD').replace(/\p{Diacritic}/gu, '').toLowerCase()
  const search = normalize(query.trim())
  const matching = availableAssets.filter((asset) =>
    !asset.legacy && (asset.active || includeInactive) &&
    normalize(`${asset.name} ${asset.ticker}`).includes(search))
  const options = matching.slice(0, 100)
  if (selectedAsset && !options.includes(selectedAsset)) options.unshift(selectedAsset)

  const clearHistory = () => {
    setPerformance(undefined)
    setSummary(undefined)
    setHistoryError('')
  }

  const loadHistory = async () => {
    if (!selectedAsset) {
      setHistoryError('Selecione um ativo para consultar o histórico.')
      return
    }
    setLoading(true)
    clearHistory()
    try {
      const result = getPublishedReturn(selectedAsset, period)
      const source = (await getManifest()).sources[result.source]
      setSummary({ result, source: source.nome, url: source.url })
      if (result.series !== undefined) {
        const series = await loadSeries(selectedAsset, period, result)
        setPerformance({
          ...calculatePerformance(series),
          accumulated: result.value,
          annualized: result.annualized,
        })
      }
    } catch (error) {
      setHistoryError(
        error instanceof Error ? error.message : 'Falha ao consultar o histórico.',
      )
    } finally {
      setLoading(false)
    }
  }

  return (
    <div className="modal-backdrop" role="presentation">
      <section
        className="modal"
        role="dialog"
        aria-modal="true"
        aria-labelledby="slice-editor-title"
      >
        <header className="modal-header">
          <div>
            <p className="eyebrow">Editar fatia</p>
            <h2 id="slice-editor-title">Composição da carteira</h2>
          </div>
          <button type="button" className="icon-button" onClick={onCancel}>
            Fechar
          </button>
        </header>

        <div className="editor-grid">
          <div className="form-column">
            <label>
              Percentual
              <input
                type="number"
                min="0"
                max="100"
                step="0.01"
                value={percentage}
                onChange={(event) =>
                  setPercentage(Number(event.currentTarget.value))
                }
              />
            </label>

            <label>
              Categoria
              <select
                value={categoryId}
                disabled={loading}
                onChange={(event) => {
                  setCategoryId(event.currentTarget.value)
                  setAssetId('')
                  setQuery('')
                  clearHistory()
                }}
              >
                {categories.map((category) => (
                  <option key={category.id} value={category.id}>
                    {category.name}
                  </option>
                ))}
              </select>
            </label>

            {availableAssets.length > 100 && (
              <label>
                Buscar por nome ou código
                <input type="search" value={query} onChange={(event) => setQuery(event.currentTarget.value)} />
              </label>
            )}
            {availableAssets.some((asset) => !asset.active) && (
              <label>
                <span>Incluir encerrados</span>
                <input type="checkbox" checked={includeInactive}
                  onChange={(event) => setIncludeInactive(event.currentTarget.checked)} />
              </label>
            )}
            <label>
              Ativo
              <select
                value={selectedAsset?.id ?? ''}
                disabled={loading || catalog?.categoryId !== categoryId || !!catalog.error}
                onChange={(event) => {
                  setAssetId(event.currentTarget.value)
                  clearHistory()
                }}
              >
                <option value="">Selecione um ativo</option>
                {options.map((asset) => (
                  <option key={asset.id} value={asset.id}>
                    {asset.name}{asset.ticker ? ` (${asset.ticker})` : ''}
                    {asset.index ? ' · referência' : ''}{asset.active ? '' : ' · inativo'}
                  </option>
                ))}
              </select>
            </label>

            {catalog?.categoryId !== categoryId && <p className="notice">Carregando catálogo…</p>}
            {catalog?.categoryId === categoryId && catalog.error && <p className="error-message">{catalog.error}</p>}
            {catalog?.categoryId === categoryId && !catalog.error && matching.length === 0 && (
              <p className="notice">
                {search ? 'Nenhum ativo encontrado.' : 'Nenhum ativo disponível com os filtros atuais.'}
              </p>
            )}
            {matching.length > 100 && <p className="notice">100 de {matching.length} resultados. Use a busca para refinar.</p>}

            {selectedAsset && (
              <div className="asset-details">
                <h3>{selectedAsset.name}</h3>
                {selectedAsset.dataId.startsWith('cvm:oferta:') && (
                  <p className="notice">Registro de oferta na CVM, sem cotação de mercado.</p>
                )}
                {selectedAsset.index && <p className="notice">Índice de referência.</p>}
                <dl>
                  <div>
                    <dt>Ticker</dt>
                    <dd>{selectedAsset.ticker || 'Não informado'}</dd>
                  </div>
                  <div>
                    <dt>Mercado</dt>
                    <dd>{selectedAsset.market || 'Não informado'}</dd>
                  </div>
                  <div>
                    <dt>Moeda</dt>
                    <dd>{selectedAsset.currency}</dd>
                  </div>
                  <div>
                    <dt>Fonte</dt>
                    <dd>{selectedAsset.source}</dd>
                  </div>
                  <div>
                    <dt>Aporte mínimo</dt>
                    <dd>{selectedAsset.minimumInvestment ?? 'Não informado'}</dd>
                  </div>
                  <div>
                    <dt>Custos</dt>
                    <dd>{selectedAsset.costs ?? 'Não informado'}</dd>
                  </div>
                </dl>
              </div>
            )}
          </div>

          <div className="history-column">
            <div className="period-selector" aria-label="Período do histórico">
              {[1, 5, 10, 20].map((years) => (
                <button
                  type="button"
                  key={years}
                  disabled={loading}
                  className={period === years ? 'active' : ''}
                  onClick={() => {
                    setPeriod(years)
                    clearHistory()
                  }}
                >
                  {years} ano{years > 1 ? 's' : ''}
                </button>
              ))}
            </div>
            <button
              type="button"
              className="secondary-button"
              onClick={loadHistory}
              disabled={!selectedAsset || loading}
            >
              {loading ? 'Consultando...' : 'Consultar histórico'}
            </button>
            {historyError && <p className="error-message">{historyError}</p>}
            {summary && (
              <div className="notice">
                <p>{summary.result.from} a {summary.result.to} · BRL · {summary.result.basis === 'total'
                  ? 'retorno total' : 'variação de preço'} · {summary.result.view === 'patrimonial'
                  ? 'base patrimonial' : 'base de mercado'}</p>
                <p>Fonte: {summary.url ? <a href={summary.url}>{summary.source}</a> : summary.source}.</p>
                {summary.result.note && <p>{summary.result.note}</p>}
                {!performance && <p>Acumulada: {(summary.result.value * 100).toFixed(2)}%. Anualizada: {(summary.result.annualized * 100).toFixed(2)}%.</p>}
                {summary.result.real !== null && <p>Descontada do IPCA: {(summary.result.real * 100).toFixed(2)}% acumulados
                  {summary.result.realAnnualized != null && ` e ${(summary.result.realAnnualized * 100).toFixed(2)}% ao ano`}.</p>}
                {summary.result.original && <p>Em {summary.result.original.currency}: {(summary.result.original.value * 100).toFixed(2)}% acumulados e {(summary.result.original.annualized * 100).toFixed(2)}% ao ano.</p>}
                {summary.result.series === undefined && <p>Série mensal incompleta para exibir o gráfico.</p>}
              </div>
            )}
            {performance && <AssetChart performance={performance} />}
          </div>
        </div>

        <footer className="modal-footer">
          <button
            type="button"
            className="danger-button"
            onClick={() => onDelete(slice.id)}
          >
            Excluir fatia
          </button>
          <div>
            <button type="button" className="secondary-button" onClick={onCancel}>
              Cancelar
            </button>
            <button
              type="button"
              className="primary-button"
              disabled={
                !Number.isFinite(percentage) ||
                percentage <= 0 ||
                percentage > 100
              }
              onClick={() =>
                onSave({
                  ...slice,
                  categoryId,
                  assetId: assetId || undefined,
                  percentage,
                })
              }
            >
              Confirmar
            </button>
          </div>
        </footer>
      </section>
    </div>
  )
}
