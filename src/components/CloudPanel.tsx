import { useState } from 'react'
import type { Portfolio } from '../domain/types'
import {
  deleteCloudPortfolio,
  duplicateCloudPortfolio,
  listCloudPortfolios,
  type CloudPortfolio,
} from '../storage/cloud'

interface CloudPanelProps {
  onClose: () => void
  onLoad: (portfolio: Portfolio) => void
}

export function CloudPanel({ onClose, onLoad }: CloudPanelProps) {
  const [items, setItems] = useState<CloudPortfolio[]>([])
  const [error, setError] = useState('')
  const [loading, setLoading] = useState(false)

  const refresh = async () => {
    setLoading(true)
    setError('')
    try {
      setItems(await listCloudPortfolios())
    } catch (caught) {
      setError(
        caught instanceof Error
          ? caught.message
          : 'Não foi possível consultar a nuvem.',
      )
    } finally {
      setLoading(false)
    }
  }

  const remove = async (id: string) => {
    try {
      await deleteCloudPortfolio(id)
      setItems((current) => current.filter((item) => item.id !== id))
    } catch (caught) {
      setError(
        caught instanceof Error
          ? caught.message
          : 'Não foi possível excluir a carteira.',
      )
    }
  }

  const duplicate = async (portfolio: Portfolio) => {
    try {
      await duplicateCloudPortfolio(portfolio)
      await refresh()
    } catch (caught) {
      setError(
        caught instanceof Error
          ? caught.message
          : 'Não foi possível duplicar a carteira.',
      )
    }
  }

  return (
    <div className="modal-backdrop" role="presentation">
      <section className="cloud-modal" role="dialog" aria-modal="true">
        <header className="modal-header">
          <div>
            <p className="eyebrow">Carteiras na nuvem</p>
            <h2>Sincronização</h2>
          </div>
          <button type="button" className="icon-button" onClick={onClose}>
            Fechar
          </button>
        </header>
        <button
          type="button"
          className="secondary-button"
          disabled={loading}
          onClick={refresh}
        >
          {loading ? 'Consultando...' : 'Atualizar lista'}
        </button>
        {error && <p className="error-message">{error}</p>}
        <div className="cloud-list">
          {items.map((item) => (
            <article key={item.id}>
              <div>
                <strong>{item.name}</strong>
                <small>{new Date(item.updatedAt).toLocaleString('pt-BR')}</small>
              </div>
              <div>
                <button type="button" onClick={() => onLoad(item.data)}>
                  Abrir
                </button>
                <button type="button" onClick={() => duplicate(item.data)}>
                  Duplicar
                </button>
                <button type="button" onClick={() => remove(item.id)}>
                  Excluir
                </button>
              </div>
            </article>
          ))}
        </div>
      </section>
    </div>
  )
}
