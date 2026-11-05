import { useState } from 'react'
import { useNavigate } from 'react-router-dom'
import { sendJSON } from '../api.js'
import { Stamp } from '../components/Decor.jsx'

export default function JoinPage() {
  const navigate = useNavigate()
  const [code, setCode] = useState('')
  const [error, setError] = useState(null)
  const [busy, setBusy] = useState(false)

  async function handleSubmit(e) {
    e.preventDefault()
    setError(null)
    setBusy(true)
    try {
      const { trip_id } = await sendJSON('POST', '/api/invites/redeem', { code })
      navigate(`/trips/${trip_id}/edit`)
    } catch (err) {
      setError(err.message)
      setBusy(false)
    }
  }

  return (
    <form className="trip-form auth-form" onSubmit={handleSubmit}>
      <div className="page-header">
        <h1>Join a Trip</h1>
        <Stamp art="mountains" value="60¢" label="ALL ABOARD" tilt={5} />
      </div>
      <p className="join-note">Enter the invite code someone sent you to add their trip to your account.</p>
      <label>
        Invite code
        <input
          required
          maxLength={40}
          autoComplete="off"
          spellCheck={false}
          value={code}
          onChange={(e) => setCode(e.target.value)}
        />
      </label>

      {error && <p className="error form-error">{error}</p>}

      <div className="form-actions">
        <button type="submit" className="button" disabled={busy}>
          {busy ? 'One moment…' : 'Join trip'}
        </button>
      </div>
    </form>
  )
}
