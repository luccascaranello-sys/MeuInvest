import type { Portfolio } from '../domain/types'
import {
  getCurrentUser,
  getSupabaseClient,
  saveCloudPortfolio,
} from '../auth/supabase'

export const savePortfolioToCloud = async (
  portfolio: Portfolio,
): Promise<void> => saveCloudPortfolio(portfolio)

export interface CloudPortfolio {
  id: string
  name: string
  data: Portfolio
  updatedAt: string
}

export const listCloudPortfolios = async (): Promise<CloudPortfolio[]> => {
  const supabase = getSupabaseClient()
  if (!supabase) {
    throw new Error('O Supabase não está configurado.')
  }
  const user = await getCurrentUser()
  if (!user) {
    throw new Error('Faça login para consultar carteiras na nuvem.')
  }
  const { data, error } = await supabase
    .from('portfolios')
    .select('id,name,data,updated_at')
    .eq('user_id', user.id)
    .order('updated_at', { ascending: false })
  if (error) {
    throw error
  }
  return (data ?? []).map((item) => ({
    id: item.id,
    name: item.name,
    data: item.data as Portfolio,
    updatedAt: item.updated_at,
  }))
}

export const deleteCloudPortfolio = async (id: string): Promise<void> => {
  const supabase = getSupabaseClient()
  if (!supabase) {
    throw new Error('O Supabase não está configurado.')
  }
  const user = await getCurrentUser()
  if (!user) {
    throw new Error('Faça login para excluir carteiras na nuvem.')
  }
  const { error } = await supabase
    .from('portfolios')
    .delete()
    .eq('id', id)
    .eq('user_id', user.id)
  if (error) {
    throw error
  }
}

export const duplicateCloudPortfolio = async (
  portfolio: Portfolio,
): Promise<void> => {
  const duplicate = {
    ...portfolio,
    id: crypto.randomUUID(),
    name: `${portfolio.name} - cópia`,
  }
  await saveCloudPortfolio(duplicate)
}
