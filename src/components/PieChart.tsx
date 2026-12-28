import type { Category, PortfolioSlice } from '../domain/types'

interface PieChartProps {
  slices: PortfolioSlice[]
  getCategory: (id: string) => Category | undefined
  onSelect: (sliceId: string) => void
}

const polar = (percentage: number): [number, number] => {
  const angle = percentage * Math.PI * 2 - Math.PI / 2
  return [160 + 145 * Math.cos(angle), 160 + 145 * Math.sin(angle)]
}

const describeArc = (
  startPercentage: number,
  endPercentage: number,
): string => {
  const [startX, startY] = polar(startPercentage)
  const [endX, endY] = polar(endPercentage)
  const largeArc = endPercentage - startPercentage > 0.5 ? 1 : 0
  return `M 160 160 L ${startX} ${startY} A 145 145 0 ${largeArc} 1 ${endX} ${endY} Z`
}

export function PieChart({
  slices,
  getCategory,
  onSelect,
}: PieChartProps) {
  const paths = slices.map((slice, index) => {
    const start = slices
      .slice(0, index)
      .reduce((total, item) => total + item.percentage / 100, 0)
    const end = start + slice.percentage / 100
    return {
      slice,
      path: describeArc(start, end),
      category: getCategory(slice.categoryId),
      labelPosition: polar(start + slice.percentage / 200),
    }
  })

  return (
    <div className="pie-layout">
      <svg
        className="pie-chart"
        viewBox="0 0 320 320"
        role="img"
        aria-label="Gráfico de pizza da carteira"
      >
        {paths.map(({ slice, path, category, labelPosition }) => (
          <g key={slice.id}>
            <path
              d={path}
              fill={category?.color ?? '#d9e2ef'}
              role="button"
              tabIndex={0}
              aria-label={`${category?.name ?? 'Categoria'}: ${slice.percentage}%`}
              onClick={() => onSelect(slice.id)}
              onKeyDown={(event) => {
                if (event.key === 'Enter' || event.key === ' ') {
                  event.preventDefault()
                  onSelect(slice.id)
                }
              }}
            />
            {slice.percentage >= 8 && (
              <text
                x={labelPosition[0]}
                y={labelPosition[1]}
                textAnchor="middle"
                dominantBaseline="middle"
                className="pie-label"
              >
                {slice.percentage}%
              </text>
            )}
          </g>
        ))}
      </svg>

      <div className="pie-legend" aria-label="Legenda da carteira">
        {paths.map(({ slice, category }) => (
          <button
            type="button"
            key={slice.id}
            className="legend-item"
            onClick={() => onSelect(slice.id)}
          >
            <span
              className="legend-color"
              style={{ background: category?.color ?? '#d9e2ef' }}
            />
            <span>
              <strong>{category?.name ?? 'Categoria não definida'}</strong>
              <small>{slice.percentage}%</small>
            </span>
          </button>
        ))}
      </div>
    </div>
  )
}
