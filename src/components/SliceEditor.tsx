import { useState } from 'react'
import type {
  Asset,
  AssetPerformance,
  Category,
  PortfolioSlice,
} from '../domain/types'
import { calculatePerformance } from '../finance/returns'
import { getProvider } from '../services/providerRegistry'
import { AssetChart } from './AssetChart'

interface SliceEditorProps {
  slice: PortfolioSlice
  categories: Category[]
  assets: Asset[]
  onSave: (slice: PortfolioSlice) => void
  onDelete: (sliceId: string) => void
  onCancel: () => void
}

export function SliceEditor({
  slice,
  categories,
  assets,
  onSave,
  onDelete,
  onCancel,
}: SliceEditorProps) {
  const [categoryId, setCategoryId] = useState(slice.categoryId)
  const [assetId, setAssetId] = useState(slice.assetId ?? '')
  const [percentage, setPercentage] = useState(slice.percentage)
  const [period, setPeriod] = useState(5)
  const [performance, setPerformance] = useState<AssetPerformance>()
  const [historyError, setHistoryError] = useState('')
  const [loading, setLoading] = useState(false)

  const availableAssets = assets.filter(
    (asset) => asset.categoryId === categoryId,
  )
  const selectedAsset = availableAssets.find((asset) => asset.id === assetId)

  const loadHistory = async () => {
    if (!selectedAsset) {
      setHistoryError('Selecione um ativo para consultar o histórico.')
      return
    }
    setLoading(true)
    setHistoryError('')
    try {
      const series = await getProvider('yahoo').getHistoricalSeries(
        selectedAsset,
        period,
      )
      setPerformance(calculatePerformance(series))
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
                onChange={(event) => {
                  setCategoryId(event.currentTarget.value)
                  setAssetId('')
                }}
              >
                {categories.map((category) => (
                  <option key={category.id} value={category.id}>
                    {category.name}
                  </option>
                ))}
              </select>
            </label>

            <label>
              Ativo
              <select
                value={assetId}
                onChange={(event) => {
                  setAssetId(event.currentTarget.value)
                  setPerformance(undefined)
                  setHistoryError('')
                }}
              >
                <option value="">Selecione um ativo</option>
                {availableAssets.map((asset) => (
                  <option key={asset.id} value={asset.id}>
                    {asset.name} ({asset.ticker})
                  </option>
                ))}
              </select>
            </label>

            {availableAssets.length === 0 && (
              <p className="notice">
                Não há ativos com identificador confirmado nesta categoria.
              </p>
            )}

            {selectedAsset && (
              <div className="asset-details">
                <h3>{selectedAsset.name}</h3>
                <dl>
                  <div>
                    <dt>Ticker</dt>
                    <dd>{selectedAsset.ticker}</dd>
                  </div>
                  <div>
                    <dt>Mercado</dt>
                    <dd>{selectedAsset.market}</dd>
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
                  className={period === years ? 'active' : ''}
                  onClick={() => {
                    setPeriod(years)
                    setPerformance(undefined)
                    setHistoryError('')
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
