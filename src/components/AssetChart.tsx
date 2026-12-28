import type { AssetPerformance } from '../domain/types'

interface AssetChartProps {
  performance: AssetPerformance
}

const formatPercent = (value: number): string =>
  `${value >= 0 ? '+' : ''}${(value * 100).toFixed(2)}%`

export function AssetChart({ performance }: AssetChartProps) {
  const values = performance.points.map((point) => point.value)
  const min = Math.min(...values)
  const max = Math.max(...values)
  const range = max - min || 1
  const path = performance.points
    .map((point, index) => {
      const x =
        20 +
        (index / Math.max(performance.points.length - 1, 1)) * 560
      const y = 180 - ((point.value - min) / range) * 140
      return `${index === 0 ? 'M' : 'L'} ${x} ${y}`
    })
    .join(' ')

  return (
    <div className="asset-chart">
      <div className="metric-grid">
        <div>
          <small>Acumulada</small>
          <strong>{formatPercent(performance.accumulated)}</strong>
        </div>
        <div>
          <small>Anualizada</small>
          <strong>{formatPercent(performance.annualized)}</strong>
        </div>
        <div>
          <small>Anos positivos</small>
          <strong>{performance.positiveYears}</strong>
        </div>
        <div>
          <small>Anos negativos</small>
          <strong>{performance.negativeYears}</strong>
        </div>
      </div>

      <svg viewBox="0 0 600 200" role="img" aria-label="Evolução acumulada">
        <path d={path} fill="none" stroke="#1557b0" strokeWidth="4" />
      </svg>

      <div className="annual-chart" aria-label="Rentabilidade anual">
        {performance.annualReturns.map((item) => (
          <div key={item.year} className="annual-bar">
            <span
              className={item.return >= 0 ? 'positive' : 'negative'}
              style={{ height: `${Math.max(8, Math.abs(item.return) * 120)}px` }}
            />
            <small>{item.year}</small>
            <b>{formatPercent(item.return)}</b>
          </div>
        ))}
      </div>
    </div>
  )
}
