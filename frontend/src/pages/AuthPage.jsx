import { useState } from 'react'
import { sendJSON } from '../api.js'
import { Stamp } from '../components/Decor.jsx'

export default function AuthPage({ onLogin }) {
  const [mode, setMode] = useState('login')
  const [name, setName] = useState('')
  const [email, setEmail] = useState('')
  const [password, setPassword] = useState('')
  const [error, setError] = useState(null)
  const [busy, setBusy] = useState(false)
  const isSignup = mode === 'signup'

  async function handleSubmit(e) {
    e.preventDefault()
    setError(null)
    setBusy(true)
    try {
      const body = isSignup ? { name, email, password } : { email, password }
      onLogin(await sendJSON('POST', `/api/auth/${mode}`, body))
    } catch (err) {
      setError(err.message)
      setBusy(false)
    }
  }

  function switchMode() {
    setMode(isSignup ? 'login' : 'signup')
    setPassword('')
    setError(null)
  }

  return (
    <form className="trip-form auth-form" onSubmit={handleSubmit}>
      <div className="page-header">
        <h1>{isSignup ? 'Create an account' : 'Welcome back'}</h1>
        <Stamp art="plane" value="60¢" label="BON VOYAGE" tilt={5} />
      </div>

      {isSignup && (
        <label>
          Your name
          <input required maxLength={100} autoComplete="name" value={name} onChange={(e) => setName(e.target.value)} />
        </label>
      )}
      <label>
        Email
        <input
          type="email"
          required
          maxLength={150}
          autoComplete="username"
          value={email}
          onChange={(e) => setEmail(e.target.value)}
        />
      </label>
      <label>
        Password{isSignup && ' (at least 10 characters)'}
        <input
          type="password"
          required
          minLength={isSignup ? 10 : undefined}
          maxLength={128}
          autoComplete={isSignup ? 'new-password' : 'current-password'}
          value={password}
          onChange={(e) => setPassword(e.target.value)}
        />
      </label>

      {error && <p className="error form-error">{error}</p>}

      <div className="form-actions">
        <button type="submit" className="button" disabled={busy}>
          {busy ? 'One moment…' : isSignup ? 'Sign up' : 'Log in'}
        </button>
        <button type="button" className="link-button" onClick={switchMode}>
          {isSignup ? 'I already have an account' : 'Create an account'}
        </button>
      </div>
    </form>
  )
}
