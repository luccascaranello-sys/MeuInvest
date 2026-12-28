import { jsPDF } from 'jspdf'
import autoTable from 'jspdf-autotable'
import writeXlsxFile from 'write-excel-file/browser'
import type { Portfolio } from '../domain/types'
import { getAsset, getCategory } from '../data/catalog'

export type ExportFormat = 'csv' | 'xlsx' | 'pdf'

const buildRows = (portfolio: Portfolio) =>
  portfolio.slices.map((slice) => {
    const category = getCategory(slice.categoryId)
    const asset = slice.assetId ? getAsset(slice.assetId) : undefined
    return [
      portfolio.name,
      category?.name ?? slice.categoryId,
      asset?.name ?? 'Não selecionado',
      asset?.ticker ?? 'Não informado',
      slice.percentage,
      asset?.source ?? 'Não informado',
      'Histórico não consultado',
      new Date().toISOString(),
    ]
  })

const downloadBlob = (blob: Blob, fileName: string): void => {
  const url = URL.createObjectURL(blob)
  const link = document.createElement('a')
  link.href = url
  link.download = fileName
  link.click()
  URL.revokeObjectURL(url)
}

const csvEscape = (value: string | number): string =>
  `"${String(value).replaceAll('"', '""')}"`

export const exportPortfolio = async (
  portfolio: Portfolio,
  format: ExportFormat,
): Promise<void> => {
  const rows = buildRows(portfolio)
  const headers = [
    'Carteira',
    'Categoria',
    'Ativo',
    'Ticker',
    'Percentual',
    'Fonte',
    'Rentabilidade',
    'Data de referência',
  ]
  const safeName = portfolio.name.replace(/[^a-zA-Z0-9-_]/g, '-')

  if (format === 'csv') {
    const content = [headers, ...rows]
      .map((row) => row.map(csvEscape).join(';'))
      .join('\n')
    downloadBlob(
      new Blob(['\ufeff', content], { type: 'text/csv;charset=utf-8' }),
      `${safeName}.csv`,
    )
    return
  }

  if (format === 'xlsx') {
    const excelRows: Array<Array<string | number>> = [headers, ...rows]
    const workbook = await writeXlsxFile(excelRows)
    await workbook.toFile(`${safeName}.xlsx`)
    return
  }

  const document = new jsPDF()
  document.setFontSize(16)
  document.text(`MeuInvest - ${portfolio.name}`, 14, 18)
  autoTable(document, {
    startY: 26,
    head: [headers],
    body: rows.map((row) => row.map((value) => String(value))),
    styles: { fontSize: 8 },
  })
  document.save(`${safeName}.pdf`)
}
