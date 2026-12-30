import { useState } from 'react'
import type { FormEvent } from 'react'
import { login } from './api'
import type { SessionUser } from './api'
import './Auth.css'

export default function Login({ onLogin }: { onLogin: (user: SessionUser) => void }) {
  const [username, setUsername] = useState('')
  const [password, setPassword] = useState('')
  const [error, setError] = useState('')
  const [busy, setBusy] = useState(false)

  async function submit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault(); setError(''); setBusy(true)
    try {
      const response = await login(username, password)
      if (!response.user) throw new Error('Unable to sign in.')
      setPassword('')
      onLogin(response.user)
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Unable to sign in.')
    } finally { setBusy(false) }
  }

  return <div className="login-shell"><div className="login-brand-panel"><div className="brand"><span className="brand-icon">B</span><span>BizPulse<small>Business workspace</small></span></div><div><p className="login-kicker">YOUR BUSINESS. UNDER CONTROL.</p><h1>Make every sale count.</h1><p>Manage inventory, customers and orders from a single workspace.</p></div><p className="login-caption">Local portfolio development · Phase 4</p></div>
    <main className="login-form-panel"><form className="login-form" onSubmit={submit}><p className="eyebrow">SECURE WORKSPACE</p><h1>Welcome back</h1><p>Sign in with your BizPulse owner or staff account.</p>
      {error && <div className="feedback error" role="alert">{error}</div>}
      <label>Username<input required autoComplete="username" value={username} onChange={(e) => setUsername(e.target.value)} /></label>
      <label>Password<input required type="password" autoComplete="current-password" value={password} onChange={(e) => setPassword(e.target.value)} /></label>
      <button className="button" disabled={busy} type="submit">{busy ? 'Signing in…' : 'Sign in'}</button>
      <small>Accounts are provisioned by the business owner. For first-time setup, create a Django superuser locally.</small>
    </form></main>
  </div>
}

