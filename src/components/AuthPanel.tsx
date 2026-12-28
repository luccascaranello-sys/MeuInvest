import { useState } from 'react'
import {
  getSupabaseClient,
  resetPasswordWithEmail,
  signInWithEmail,
  signUpWithEmail,
} from '../auth/supabase'

interface AuthPanelProps {
  onClose: () => void
  onAuthenticated: () => void
}

export function AuthPanel({ onClose, onAuthenticated }: AuthPanelProps) {
  const [mode, setMode] = useState<'login' | 'signup' | 'reset'>('login')
  const [email, setEmail] = useState('')
  const [password, setPassword] = useState('')
  const [message, setMessage] = useState('')
  const [loading, setLoading] = useState(false)
  const configured = Boolean(getSupabaseClient())

  const submit = async () => {
    if (!configured) {
      setMessage(
        'Configure VITE_SUPABASE_URL e VITE_SUPABASE_ANON_KEY para habilitar a nuvem.',
      )
      return
    }
    setLoading(true)
    setMessage('')
    try {
      if (mode === 'reset') {
        await resetPasswordWithEmail(email)
        setMessage('E-mail de recuperação enviado.')
        setLoading(false)
        return
      }
      if (mode === 'login') {
        await signInWithEmail(email, password)
      } else {
        await signUpWithEmail(email, password)
      }
      onAuthenticated()
    } catch (error) {
      setMessage(
        error instanceof Error ? error.message : 'Falha na autenticação.',
      )
    } finally {
      setLoading(false)
    }
  }

  return (
    <div className="modal-backdrop" role="presentation">
      <section className="auth-modal" role="dialog" aria-modal="true">
        <header className="modal-header">
          <div>
            <p className="eyebrow">Conta opcional</p>
            <h2>{mode === 'login' ? 'Entrar' : 'Criar conta'}</h2>
          </div>
          <button type="button" className="icon-button" onClick={onClose}>
            Fechar
          </button>
        </header>
        <label>
          E-mail
          <input
            type="email"
            value={email}
            onChange={(event) => setEmail(event.currentTarget.value)}
          />
        </label>
        <label>
          Senha
          <input
            type="password"
            value={password}
            onChange={(event) => setPassword(event.currentTarget.value)}
          />
        </label>
        {message && <p className="error-message">{message}</p>}
        <button
          type="button"
          className="primary-button"
          disabled={
            !email ||
            (mode !== 'reset' && password.length < 6) ||
            loading
          }
          onClick={submit}
        >
          {loading
            ? 'Aguarde...'
            : mode === 'login'
              ? 'Entrar'
              : mode === 'signup'
                ? 'Criar conta'
                : 'Enviar recuperação'}
        </button>
        <button
          type="button"
          className="text-button"
          onClick={() =>
            setMode((current) => (current === 'login' ? 'signup' : 'login'))
          }
        >
          {mode === 'login'
            ? 'Ainda não tenho conta'
            : 'Já tenho uma conta'}
        </button>
        <button
          type="button"
          className="text-button"
          onClick={() => setMode('reset')}
        >
          Esqueci minha senha
        </button>
      </section>
    </div>
  )
}
