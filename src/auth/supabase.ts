import { createClient, type SupabaseClient } from '@supabase/supabase-js'
import type { Portfolio } from '../domain/types'

let client: SupabaseClient | null | undefined

export const getSupabaseClient = (): SupabaseClient | null => {
  if (client !== undefined) {
    return client
  }
  const url = import.meta.env.VITE_SUPABASE_URL
  const anonKey = import.meta.env.VITE_SUPABASE_ANON_KEY
  client =
    url && anonKey
      ? createClient(url, anonKey, {
          auth: { persistSession: true, autoRefreshToken: true },
        })
      : null
  return client
}

export const getCurrentUser = async () => {
  const supabase = getSupabaseClient()
  if (!supabase) {
    throw new Error('O Supabase não está configurado.')
  }
  const { data, error } = await supabase.auth.getUser()
  if (error) {
    throw error
  }
  return data.user
}

export const signInWithEmail = async (email: string, password: string) => {
  const supabase = getSupabaseClient()
  if (!supabase) {
    throw new Error('O Supabase não está configurado.')
  }
  const { error } = await supabase.auth.signInWithPassword({
    email,
    password,
  })
  if (error) {
    throw error
  }
}

export const signUpWithEmail = async (email: string, password: string) => {
  const supabase = getSupabaseClient()
  if (!supabase) {
    throw new Error('O Supabase não está configurado.')
  }

  const { error } = await supabase.auth.signUp({ email, password })
  if (error) {
    throw error
  }
}

export const resetPasswordWithEmail = async (email: string) => {
  const supabase = getSupabaseClient()
  if (!supabase) {
    throw new Error('O Supabase não está configurado.')
  }
  const { error } = await supabase.auth.resetPasswordForEmail(email)
  if (error) {
    throw error
  }
}

export const signOut = async () => {
  const supabase = getSupabaseClient()
  if (!supabase) {
    throw new Error('O Supabase não está configurado.')
  }
  const { error } = await supabase.auth.signOut()
  if (error) {
    throw error
  }
}

export const saveCloudPortfolio = async (
  portfolio: Portfolio,
): Promise<void> => {
  const supabase = getSupabaseClient()
  if (!supabase) {
    throw new Error('O Supabase não está configurado.')
  }
  const user = await getCurrentUser()
  if (!user) {
    throw new Error('Faça login para salvar na nuvem.')
  }
  const { error } = await supabase.from('portfolios').upsert({
    id: portfolio.id,
    user_id: user.id,
    name: portfolio.name,
    data: portfolio,
    updated_at: new Date().toISOString(),
  })
  if (error) {
    throw error
  }
}
