import { useEffect, useState } from 'react'
import { AuthPanel } from './components/AuthPanel'
import { CloudPanel } from './components/CloudPanel'
import { PieChart } from './components/PieChart'
import { PortfolioSimulation } from './components/PortfolioSimulation'
import { SliceEditor } from './components/SliceEditor'
import { categories, getCategory } from './data/catalog'
import { validatePortfolio } from './domain/portfolio'
import type { Portfolio, PortfolioSlice } from './domain/types'
import { selectAssetsAutomatically } from './services/autoSelect'
import { getManifest } from './services/investdb'
import { savePortfolioToCloud } from './storage/cloud'
import {
  loadLocalPortfolio,
  saveLocalPortfolio,
} from './storage/local'
import './App.css'

const initialPortfolio: Portfolio = {
  id: 'portfolio-inicial',
  name: 'Minha carteira',
  slices: [
    {
      id: 'fatia-1',
      percentage: 40,
      categoryId: 'renda-fixa-publica-br',
    },
    { id: 'fatia-2', percentage: 35, categoryId: 'acoes-br' },
    { id: 'fatia-3', percentage: 25, categoryId: 'etfs-us' },
  ],
}

function App() {
  const [initialLoad] = useState(() => {
    try {
      return {
        portfolio: loadLocalPortfolio() ?? initialPortfolio,
        error: '',
      }
    } catch (error) {
      return {
        portfolio: initialPortfolio,
        error:
          error instanceof Error
            ? error.message
            : 'Não foi possível carregar a carteira local.',
      }
    }
  })
  const [portfolio, setPortfolio] = useState<Portfolio>(initialLoad.portfolio)
  const [selectedSliceId, setSelectedSliceId] = useState<string>()
  const [pendingSliceId, setPendingSliceId] = useState<string>()
  const [status, setStatus] = useState('')
  const [startupError] = useState(initialLoad.error)
  const [autoPeriod, setAutoPeriod] = useState(5)
  const [selecting, setSelecting] = useState(false)
  const [manifest, setManifest] = useState<Awaited<ReturnType<typeof getManifest>>>()
  const [authOpen, setAuthOpen] = useState(false)
  const [cloudOpen, setCloudOpen] = useState(false)

  useEffect(() => {
    let current = true
    void getManifest().then((data) => { if (current) setManifest(data) }, () => {})
    return () => { current = false }
  }, [])

  const validation = validatePortfolio(portfolio)
  const selectedSlice = portfolio.slices.find(
    (slice) => slice.id === selectedSliceId,
  )

  const saveLocally = () => {
    try {
      saveLocalPortfolio(portfolio)
      setStatus('Carteira salva no navegador.')
    } catch (error) {
      setStatus(
        error instanceof Error
          ? error.message
          : 'Não foi possível salvar localmente.',
      )
    }
  }

  const saveToCloud = async () => {
    try {
      await savePortfolioToCloud(portfolio)
      setStatus('Carteira salva na nuvem.')
    } catch (error) {
      setStatus(
        error instanceof Error
          ? error.message
          : 'Não foi possível salvar na nuvem.',
      )
      setAuthOpen(true)
    }
  }

  const autoSelect = async () => {
    setSelecting(true)
    setStatus('Consultando rentabilidades publicadas…')
    try {
      const result = await selectAssetsAutomatically(portfolio, autoPeriod)
      setPortfolio((current) => ({
        ...current,
        slices: current.slices.map((slice) => {
          const index = portfolio.slices.indexOf(slice)
          return index < 0 ? slice : result.slices[index]
        }),
      }))
      const missing = result.missingCategories
        .map((id) => getCategory(id)?.name ?? id)
        .join(', ')
      const detail = missing
        ? `Sem ativos elegíveis suficientes em: ${missing}.`
        : 'Seleção automática concluída.'
      setStatus(detail)
    } catch (error) {
      setStatus(
        error instanceof Error
          ? error.message
          : 'Falha na seleção automática.',
      )
    } finally {
      setSelecting(false)
    }
  }

  const addSlice = () => {
    const slice: PortfolioSlice = {
      id: crypto.randomUUID(),
      percentage: 0,
      categoryId: categories[0].id,
    }
    setPortfolio({ ...portfolio, slices: [...portfolio.slices, slice] })
    setSelectedSliceId(slice.id)
    setPendingSliceId(slice.id)
  }

  const saveSlice = (slice: PortfolioSlice) => {
    setPortfolio({
      ...portfolio,
      slices: portfolio.slices.map((item) =>
        item.id === slice.id ? slice : item,
      ),
    })
    setSelectedSliceId(undefined)
    setPendingSliceId(undefined)
  }

  const deleteSlice = (sliceId: string) => {
    if (portfolio.slices.length === 1) {
      setStatus('A carteira precisa de pelo menos uma fatia.')
      return
    }
    setPortfolio({
      ...portfolio,
      slices: portfolio.slices.filter((slice) => slice.id !== sliceId),
    })
    setSelectedSliceId(undefined)
    setPendingSliceId(undefined)
  }

  const cancelSliceEdit = () => {
    if (pendingSliceId) {
      setPortfolio((current) => ({
        ...current,
        slices: current.slices.filter((slice) => slice.id !== pendingSliceId),
      }))
      setPendingSliceId(undefined)
    }
    setSelectedSliceId(undefined)
  }

  const exportCurrent = async (format: 'csv' | 'xlsx' | 'pdf') => {
    try {
      const { exportPortfolio } = await import('./exports/exportPortfolio')
      await exportPortfolio(portfolio, format)
      setStatus(`Exportação ${format.toUpperCase()} concluída.`)
    } catch (error) {
      setStatus(
        error instanceof Error
          ? error.message
          : 'Não foi possível exportar a carteira.',
      )
    }
  }

  return (
    <main className="app-shell">
      <header className="topbar">
        <div>
          <p className="eyebrow">MeuInvest</p>
          <input
            className="portfolio-name"
            aria-label="Nome da carteira"
            value={portfolio.name}
            onChange={(event) =>
              setPortfolio({ ...portfolio, name: event.currentTarget.value })
            }
          />
        </div>
        <nav aria-label="Ações da carteira">
          <button type="button" className="secondary-button" onClick={saveLocally}>
            Salvar local
          </button>
          <button type="button" className="secondary-button" onClick={saveToCloud}>
            Salvar nuvem
          </button>
          <button type="button" className="secondary-button" onClick={() => setAuthOpen(true)}>
            Entrar
          </button>
          <button type="button" className="secondary-button" onClick={() => setCloudOpen(true)}>
            Nuvem
          </button>
        </nav>
      </header>

      {startupError && <p className="error-message">{startupError}</p>}

      <section className="portfolio-section">
        <div className="section-heading">
          <div>
            <p className="eyebrow">Carteira</p>
            <h1>Construa sua distribuição</h1>
          </div>
          <div
            className={validation.valid ? 'total-badge valid' : 'total-badge'}
          >
            Soma: {validation.valid ? '100%' : 'incompleta'}
          </div>
        </div>

        <PieChart
          slices={portfolio.slices}
          getCategory={getCategory}
          onSelect={setSelectedSliceId}
        />

        <div className="portfolio-actions">
          <button type="button" className="primary-button" onClick={addSlice}>
            Adicionar fatia
          </button>
          <div className="auto-select">
            <label>
              Seleção automática
              <select
                value={autoPeriod}
                onChange={(event) =>
                  setAutoPeriod(Number(event.currentTarget.value))
                }
              >
                {[1, 5, 10, 20].map((period) => (
                  <option key={period} value={period}>
                    {period} ano{period > 1 ? 's' : ''}
                  </option>
                ))}
              </select>
            </label>
            <button type="button" className="secondary-button" onClick={autoSelect} disabled={selecting}>
              Selecionar por rentabilidade
            </button>
          </div>
        </div>

        <div className="export-actions">
          <span>Exportar:</span>
          <button type="button" onClick={() => exportCurrent('csv')}>
            CSV
          </button>
          <button type="button" onClick={() => exportCurrent('xlsx')}>
            Excel
          </button>
          <button type="button" onClick={() => exportCurrent('pdf')}>
            PDF
          </button>
        </div>

        {status && <p className="status-message" aria-live="polite">{status}</p>}
        {!validation.valid && (
          <p className="error-message">{validation.errors.join(' ')}</p>
        )}
      </section>

      {manifest && (
        <details className="notice">
          <summary>Cobertura dos dados · {manifest.date}</summary>
          <ul>
            {categories.map((category) => (
              <li key={category.id}>{category.name} · {manifest.coverage[category.id]?.withReturns ?? 0} com rentabilidade</li>
            ))}
          </ul>
          <p>{manifest.notice}</p>
          <p><a href={`${import.meta.env.BASE_URL}dados/LICENCAS.md`}>Fontes e licenças dos dados</a></p>
        </details>
      )}
      <PortfolioSimulation key={JSON.stringify(portfolio.slices)} portfolio={portfolio} />

      {selectedSlice && (
        <SliceEditor
          key={selectedSlice.id}
          slice={selectedSlice}
          categories={categories}
          onSave={saveSlice}
          onDelete={deleteSlice}
          onCancel={cancelSliceEdit}
        />
      )}

      {authOpen && (
        <AuthPanel
          onClose={() => setAuthOpen(false)}
          onAuthenticated={() => {
            setAuthOpen(false)
            setStatus('Autenticação concluída.')
          }}
        />
      )}

      {cloudOpen && (
        <CloudPanel
          onClose={() => setCloudOpen(false)}
          onLoad={(saved) => {
            setPortfolio(saved)
            setCloudOpen(false)
            setStatus('Carteira carregada da nuvem.')
          }}
        />
      )}
    </main>
  )
}

export default App
