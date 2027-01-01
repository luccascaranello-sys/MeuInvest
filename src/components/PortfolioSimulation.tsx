import { useState } from 'react'
import type { Portfolio, PortfolioResult } from '../domain/types'
import { simulatePortfolio } from '../finance/portfolio'
import { loadSeries, loadSliceAsset } from '../services/investdb'

interface PortfolioSimulationProps {
  portfolio: Portfolio
}

const formatPercent = (value: number): string =>
  `${value >= 0 ? '+' : ''}${(value * 100).toFixed(2)}%`

export function PortfolioSimulation({ portfolio }: PortfolioSimulationProps) {
  const [period, setPeriod] = useState(5)
  const [results, setResults] = useState<{
    none: PortfolioResult
    annual: PortfolioResult
    names: Map<string, string>
    date: string
  }>()
  const [error, setError] = useState('')
  const [loading, setLoading] = useState(false)

  const run = async () => {
    setLoading(true)
    setError('')
    setResults(undefined)
    try {
      const selected = portfolio.slices.filter((slice) => slice.assetId)
      if (selected.length !== portfolio.slices.length) {
        throw new Error('Selecione um ativo em todas as fatias.')
      }

      const loaded = await Promise.all(
        selected.map(async (slice) => {
          const asset = await loadSliceAsset(slice)
          if (!asset) {
            throw new Error(`Ativo "${slice.assetId}" não encontrado.`)
          }
          const series = await loadSeries(asset, period)
          return {
            assetId: slice.id,
            name: asset.name,
            weight: slice.percentage / 100,
            series,
          }
        }),
      )

      setResults({
        none: simulatePortfolio(loaded, 'none'),
        annual: simulatePortfolio(loaded, 'annual'),
        names: new Map(loaded.map((asset) => [asset.assetId, asset.name])),
        date: loaded[0].series.updatedAt,
      })
    } catch (caught) {
      setError(
        caught instanceof Error
          ? caught.message
          : 'Não foi possível simular a carteira.',
      )
    } finally {
      setLoading(false)
    }
  }

  const renderResult = (
    title: string,
    result: PortfolioResult,
  ) => {
    const values = result.evolution.map((point) => point.value)
    const min = Math.min(...values)
    const max = Math.max(...values)
    const range = max - min || 1
    const path = result.evolution
      .map((point, index) => {
        const x = 20 + (index / Math.max(values.length - 1, 1)) * 560
        const y = 180 - ((point.value - min) / range) * 140
        return `${index === 0 ? 'M' : 'L'} ${x} ${y}`
      })
      .join(' ')

    return (
      <article className="simulation-result">
        <h3>{title}</h3>
        <div className="metric-grid">
          <div>
            <small>Acumulada</small>
            <strong>{formatPercent(result.accumulated)}</strong>
          </div>
          <div>
            <small>Anualizada</small>
            <strong>{formatPercent(result.annualized)}</strong>
          </div>
        </div>
        <svg viewBox="0 0 600 200" role="img" aria-label={title}>
          <path d={path} fill="none" stroke="#1557b0" strokeWidth="4" />
        </svg>
        <div className="annual-list">
          {result.annualReturns.map((item) => (
            <span key={item.year}>
              {item.year}: {formatPercent(item.return)}
            </span>
          ))}
        </div>
        <div className="contribution-list">
          {result.contributions.map((item) => (
            <span key={item.assetId}>
              {results?.names.get(item.assetId) ?? item.assetId}:{' '}
              {formatPercent(item.contribution)}
            </span>
          ))}
        </div>
      </article>
    )
  }

  return (
    <section className="simulation-section">
      <div className="section-heading">
        <div>
          <p className="eyebrow">Simulação consolidada</p>
          <h2>Compare os resultados</h2>
        </div>
        <div className="auto-select">
          <label>
            Período
            <select
              value={period}
              disabled={loading}
              onChange={(event) => {
                setPeriod(Number(event.currentTarget.value))
                setResults(undefined)
                setError('')
              }}
            >
              {[1, 5, 10, 20].map((years) => (
                <option key={years} value={years}>
                  {years} ano{years > 1 ? 's' : ''}
                </option>
              ))}
            </select>
          </label>
          <button
            type="button"
            className="primary-button"
            disabled={loading}
            onClick={run}
          >
            {loading ? 'Consultando...' : 'Calcular carteira'}
          </button>
        </div>
      </div>
      <p className="notice">
        A simulação alinha séries mensais em reais e usa o tipo de retorno disponível para cada ativo.
        Os valores são brutos de impostos e custos.
        {results && ` Data-base: ${results.date}.`}
      </p>
      {error && <p className="error-message">{error}</p>}
      {results && (
        <div className="simulation-grid">
          {renderResult('Sem rebalanceamento', results.none)}
          {renderResult('Com rebalanceamento anual', results.annual)}
        </div>
      )}
    </section>
  )
}
