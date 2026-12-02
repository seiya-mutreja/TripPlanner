import { useEffect, useState } from 'react'
import { useLocation, useNavigate, useParams } from 'react-router-dom'
import { getJSON, sendJSON } from '../api.js'
import { Stamp } from '../components/Decor.jsx'

const money = (n) => `$${Number(n).toFixed(2)}`

const EMPTY_TRIP = {
  title: '',
  destination_id: '',
  start_date: '',
  end_date: '',
  budget: '',
}

// Each itinerary row needs a stable React key, even before it has a database id
let nextKey = 1
const newRow = (fields = {}) => ({
  key: nextKey++,
  activity_id: '',
  day_number: 1,
  start_time: '',
  end_time: '',
  notes: '',
  ...fields,
})

// 'HH:MM' + minutes -> 'HH:MM', or null if it would run past midnight
function addMinutes(hhmm, minutes) {
  const [h, m] = hhmm.split(':').map(Number)
  const total = h * 60 + m + minutes
  if (total >= 24 * 60) return null
  return `${String(Math.floor(total / 60)).padStart(2, '0')}:${String(total % 60).padStart(2, '0')}`
}

function tripLength(start, end) {
  if (!start || !end) return null
  const days = (new Date(end) - new Date(start)) / 86_400_000 + 1
  return days >= 1 ? days : null
}

export default function TripFormPage() {
  const { id } = useParams() // undefined on /trips/new
  const isEdit = Boolean(id)
  const navigate = useNavigate()
  // Pages like the report pass where to go back to (with their filters); default is the trips list
  const returnTo = useLocation().state?.returnTo ?? '/trips'

  const [trip, setTrip] = useState(EMPTY_TRIP)
  const [rows, setRows] = useState([])
  const [isOwner, setIsOwner] = useState(true) // a new trip belongs to whoever creates it
  const [ownerName, setOwnerName] = useState('')
  const [companions, setCompanions] = useState([])
  const [invite, setInvite] = useState(null) // only sent to the trip's owner
  const [inviteError, setInviteError] = useState(null)
  const [destinations, setDestinations] = useState([])
  const [activities, setActivities] = useState([])
  const [loading, setLoading] = useState(isEdit)
  const [saving, setSaving] = useState(false)
  const [error, setError] = useState(null)
  const [notice, setNotice] = useState(null)
  const [loadError, setLoadError] = useState(null)

  // Dropdown options come from the database (GET /api/destinations)
  useEffect(() => {
    getJSON('/api/destinations').then(setDestinations).catch((err) => setError(err.message))
  }, [])

  // Edit mode: load the trip and its itinerary (GET /api/trips/:id)
  useEffect(() => {
    if (!isEdit) return
    getJSON(`/api/trips/${id}`)
      .then((t) => {
        setTrip({
          title: t.title,
          destination_id: String(t.destination_id),
          start_date: t.start_date,
          end_date: t.end_date,
          budget: String(t.budget),
          // Sent back on save; the server refuses it if someone else saved in the meantime
          version: t.version,
        })
        setIsOwner(t.is_owner)
        setInvite(t.invite ?? null)
        setOwnerName(t.travelers.find((x) => x.is_owner)?.name ?? '')
        setCompanions(
          t.travelers
            .filter((x) => !x.is_owner)
            .map((x) => ({
              key: nextKey++,
              id: x.trip_traveler_id,
              name: x.name,
              joined: x.joined,
            })),
        )
        setRows(
          t.itinerary.map((item) =>
            newRow({
              activity_id: String(item.activity_id),
              day_number: item.day_number,
              start_time: item.start_time,
              end_time: item.end_time,
              notes: item.notes ?? '',
            }),
          ),
        )
      })
      .catch((err) => setLoadError(err.message))
      .finally(() => setLoading(false))
  }, [id, isEdit])

  // The Activity dropdowns only list activities in the chosen city
  useEffect(() => {
    if (!trip.destination_id) return
    getJSON(`/api/activities?destination_id=${trip.destination_id}`)
      .then(setActivities)
      .catch((err) => setError(err.message))
  }, [trip.destination_id])

  function setField(name, value) {
    setTrip((prev) => ({ ...prev, [name]: value }))
  }

  function changeDestination(value) {
    // Activities belong to one city, so the old rows' activities no longer apply
    const hadActivities = rows.some((r) => r.activity_id)
    setField('destination_id', value)
    setActivities([])
    setRows((prev) => prev.map((r) => ({ ...r, activity_id: '' })))
    setNotice(hadActivities ? 'Destination changed, so each itinerary row needs a new activity.' : null)
  }

  function updateCompanion(key, changes) {
    setCompanions((prev) => prev.map((c) => (c.key === key ? { ...c, ...changes } : c)))
  }

  // Cancels the current code
  async function refreshInvite() {
    setInviteError(null)
    try {
      setInvite(await sendJSON('POST', `/api/trips/${id}/invite`))
    } catch (err) {
      setInviteError(err.message)
    }
  }

  function updateRow(key, changes) {
    setRows((prev) =>
      prev.map((r) => {
        if (r.key !== key) return r
        const row = { ...r, ...changes }
        // Picking an activity or start time fills in the end time from the activity's duration
        if (('activity_id' in changes || 'start_time' in changes) && row.activity_id && row.start_time) {
          const activity = activities.find((a) => String(a.activity_id) === row.activity_id)
          const end = activity && addMinutes(row.start_time, activity.duration_min)
          if (end) row.end_time = end
        }
        return row
      }),
    )
  }

  async function handleSubmit(e) {
    e.preventDefault()
    setError(null)
    setSaving(true)
    const body = {
      ...trip,
      destination_id: Number(trip.destination_id),
      travelers: isOwner ? companions.map((c) => ({ trip_traveler_id: c.id ?? null, name: c.name })) : [],
      itinerary: rows.map(({ activity_id, day_number, start_time, end_time, notes }) => ({
        activity_id: Number(activity_id),
        day_number: Number(day_number),
        start_time,
        end_time,
        notes: notes.trim() || null,
      })),
    }
    try {
      if (isEdit) await sendJSON('PUT', `/api/trips/${id}`, body)
      else await sendJSON('POST', '/api/trips', body)
      navigate(returnTo)
    } catch (err) {
      setError(err.message)
      setSaving(false)
    }
  }

  // DELETE /api/trips/:id — the database cascade removes its itinerary rows
  async function handleDelete() {
    if (!window.confirm(`Delete "${trip.title}"? This also removes its itinerary.`)) return
    setError(null)
    setSaving(true)
    try {
      await sendJSON('DELETE', `/api/trips/${id}`)
      navigate(returnTo)
    } catch (err) {
      setError(`Could not delete this trip: ${err.message}`)
      setSaving(false)
    }
  }

  if (loading) return <p>Loading trip…</p>
  if (loadError) return <p className="error">{loadError}</p>

  const numDays = tripLength(trip.start_date, trip.end_date)
  const estTotal = rows.reduce((sum, r) => {
    const a = activities.find((x) => String(x.activity_id) === r.activity_id)
    return sum + (a ? Number(a.est_cost) : 0)
  }, 0)
  const overBudget = trip.budget !== '' && estTotal > Number(trip.budget)

  return (
    <form className="trip-form" onSubmit={handleSubmit}>
      <div className="page-header">
        <h1>{isEdit ? 'Edit Trip' : 'New Trip'}</h1>
        <Stamp art={isEdit ? 'mountains' : 'plane'} value="60¢" label={isEdit ? 'POSTCARD' : 'BON VOYAGE'} tilt={5} />
      </div>

      <div className="form-grid">
        <label className="span-2">
          Title
          <input required maxLength={150} value={trip.title} onChange={(e) => setField('title', e.target.value)} />
        </label>

        <label className="span-2">
          Destination
          <select required value={trip.destination_id} onChange={(e) => changeDestination(e.target.value)}>
            <option value="">Choose a destination…</option>
            {destinations.map((d) => (
              <option key={d.destination_id} value={d.destination_id}>{d.city}, {d.country}</option>
            ))}
          </select>
        </label>

        <label>
          Start date
          <input type="date" required value={trip.start_date} onChange={(e) => setField('start_date', e.target.value)} />
        </label>

        <label>
          End date
          <input
            type="date"
            required
            min={trip.start_date || undefined}
            value={trip.end_date}
            onChange={(e) => setField('end_date', e.target.value)}
          />
        </label>

        <label>
          Budget ($)
          <input
            type="number"
            required
            min="0"
            step="0.01"
            value={trip.budget}
            onChange={(e) => setField('budget', e.target.value)}
          />
        </label>

        <p className="trip-length">{numDays ? `${numDays}-day trip` : ''}</p>
      </div>

      <section className="travelers">
        <h2>Travelers</h2>
        {isOwner ? (
          <>
            {isEdit && invite ? (
              <div className="invite-box">
                <span className="invite-label">Invite code for this trip</span>
                <code className="invite-code">{invite.code}</code>
                <button
                  type="button"
                  className="link-button"
                  onClick={() => navigator.clipboard.writeText(invite.code).catch(() => {})}
                >
                  Copy
                </button>
                <button type="button" className="link-button" onClick={refreshInvite}>
                  Get a new code
                </button>
                <p className="invite-hint">
                  Valid until{' '}
                  {new Date(invite.expires_at * 1000).toLocaleString(undefined, {
                    month: 'short',
                    day: 'numeric',
                    hour: 'numeric',
                    minute: '2-digit',
                  })}
                  . Anyone with this code can enter it on the Join a Trip page until then, so it works for a whole
                  group. They'll appear below under their account name, and can view and edit this trip. Only you can
                  see this code. Getting a new code cancels this one straight away.
                </p>
                {inviteError && <p className="error">{inviteError}</p>}
              </div>
            ) : (
              <p className="section-note">Save the trip to get its invite code.</p>
            )}

            <p className="section-note">
              You're on this trip automatically. You can also list someone without an account by name.
            </p>
            {companions.map((c) => (
              <div className="traveler-row" key={c.key}>
                {c.joined ? (
                  <span className="traveler-joined">
                    {c.name} <span className="status-joined">Joined</span>
                  </span>
                ) : (
                  <label>
                    Name
                    <input
                      required
                      maxLength={100}
                      value={c.name}
                      onChange={(e) => updateCompanion(c.key, { name: e.target.value })}
                    />
                  </label>
                )}
                <button
                  type="button"
                  className="link-button danger"
                  onClick={() => setCompanions((prev) => prev.filter((x) => x.key !== c.key))}
                >
                  Remove
                </button>
              </div>
            ))}
            <button
              type="button"
              className="secondary-button"
              onClick={() => setCompanions((prev) => [...prev, { key: nextKey++, name: '' }])}
            >
              + Add a name
            </button>
          </>
        ) : (
          <p className="section-note">
            {[ownerName, ...companions.map((c) => c.name)].join(', ')}. Only {ownerName} can change who's on
            this trip or delete it.
          </p>
        )}
      </section>

      <div className="page-header">
        <h2>Itinerary</h2>
        <p className={overBudget ? 'cost-note error' : 'cost-note'}>
          Est. cost {money(estTotal)}
          {trip.budget !== '' && ` of ${money(trip.budget)} budget`}
          {overBudget && ' — over budget'}
        </p>
      </div>

      {notice && <p className="notice">{notice}</p>}

      {rows.length === 0 ? (
        <p>No activities yet.</p>
      ) : (
        <div className="table-wrap">
          <table className="data-table itinerary">
            <thead>
              <tr>
                <th>Day</th>
                <th>Start</th>
                <th>End</th>
                <th>Activity</th>
                <th>Notes</th>
                <th></th>
              </tr>
            </thead>
            <tbody>
              {rows.map((r) => (
                <tr key={r.key}>
                  <td>
                    <input
                      type="number"
                      required
                      min="1"
                      max={numDays ?? undefined}
                      className="day-input"
                      value={r.day_number}
                      onChange={(e) => updateRow(r.key, { day_number: e.target.value })}
                    />
                  </td>
                  <td>
                    <input type="time" required value={r.start_time} onChange={(e) => updateRow(r.key, { start_time: e.target.value })} />
                  </td>
                  <td>
                    <input type="time" required value={r.end_time} onChange={(e) => updateRow(r.key, { end_time: e.target.value })} />
                  </td>
                  <td>
                    <select
                      required
                      disabled={!trip.destination_id}
                      value={r.activity_id}
                      onChange={(e) => updateRow(r.key, { activity_id: e.target.value })}
                    >
                      <option value="">{trip.destination_id ? 'Choose an activity…' : 'Pick a destination first'}</option>
                      {activities.map((a) => (
                        <option key={a.activity_id} value={a.activity_id}>
                          {a.name} ({money(a.est_cost)}, {a.duration_min} min)
                        </option>
                      ))}
                    </select>
                  </td>
                  <td>
                    <input maxLength={255} value={r.notes} onChange={(e) => updateRow(r.key, { notes: e.target.value })} />
                  </td>
                  <td>
                    <button
                      type="button"
                      className="link-button danger"
                      onClick={() => setRows((prev) => prev.filter((x) => x.key !== r.key))}
                    >
                      Remove
                    </button>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}

      <button type="button" className="secondary-button" onClick={() => setRows((prev) => [...prev, newRow()])}>
        + Add activity
      </button>

      {error && <p className="error form-error">{error}</p>}

      <div className="form-actions">
        <button type="submit" className="button" disabled={saving}>
          {saving ? 'Saving…' : isEdit ? 'Save changes' : 'Create trip'}
        </button>
        <button type="button" className="link-button" onClick={() => navigate(returnTo)}>
          Cancel
        </button>
        {isEdit && isOwner && (
          <button type="button" className="danger-button" disabled={saving} onClick={handleDelete}>
            Delete trip
          </button>
        )}
      </div>
    </form>
  )
}
