import type { ProviderAdapter } from '../domain/types'
import { yahooProvider } from './yahoo'

export const providers: ProviderAdapter[] = [yahooProvider]

export const getProvider = (id: string): ProviderAdapter => {
  const provider = providers.find((item) => item.id === id)
  if (!provider) {
    throw new Error(`Provedor "${id}" não está disponível.`)
  }
  return provider
}
