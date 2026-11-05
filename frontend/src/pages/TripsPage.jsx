import { useEffect, useState } from 'react'
import { Link } from 'react-router-dom'
import { getJSON } from '../api.js'
import { Postmark, TripScene } from '../components/Decor.jsx'

const money = (n) => `$${Number(n).toFixed(2)}`

// '2026-01-16' -> 'Jan 16'. Built from the parts because new Date('2026-01-16')
// means midnight UTC, which is the day before in US time zones.
function shortDate(iso) {
  const [y, m, d] = iso.split('-').map(Number)
  return new Date(y, m - 1, d).toLocaleDateString('en-US', { month: 'short', day: 'numeric' })
}

function dateRange(start, end) {
  if (start === end) return `${shortDate(start)}, ${start.slice(0, 4)}`
  const startYear = start.slice(0, 4)
  const endYear = end.slice(0, 4)
  if (startYear === endYear) return `${shortDate(start)} – ${shortDate(end)}, ${endYear}`
  return `${shortDate(start)}, ${startYear} – ${shortDate(end)}, ${endYear}`
}

const plural = (n, one, many = `${one}s`) => `${n} ${n === 1 ? one : many}`

function TripStamp({ trip: t }) {
  return (
    <Link className="trip-stamp" to={`/trips/${t.trip_id}/edit`}>
      <div className="trip-stamp-art">
        <TripScene destinationId={t.destination_id} />
        <span className="trip-value">${Number(t.budget).toFixed(0)}</span>
        <span className="trip-city">{t.city}</span>
      </div>
      <div className="trip-stamp-body">
        <span className="trip-title">{t.title}</span>
        <span className="trip-meta">
          <span className="trip-travelers" title={t.travelers}>{t.travelers}</span>
          {dateRange(t.start_date, t.end_date)}
          <br />
          {plural(t.num_days, 'day')} · {plural(t.num_activities, 'activity', 'activities')}
        </span>
        <span className={t.over_budget ? 'trip-cost over' : 'trip-cost'}>
          Est. {money(t.est_total)}
        </span>
        <span className="trip-open">Open trip →</span>
      </div>
      {t.over_budget ? <span className="badge">over budget</span> : null}
    </Link>
  )
}

export default function TripsPage() {
  const [trips, setTrips] = useState([])
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState(null)

  // Load every trip from the TripSummary view (GET /api/trips)
  useEffect(() => {
    getJSON('/api/trips')
      .then(setTrips)
      .catch((err) => setError(err.message))
      .finally(() => setLoading(false))
  }, [])

  if (loading) return <p>Loading trips…</p>
  if (error) return <p className="error">Could not load trips: {error}</p>

  return (
    <>
      <div className="page-header">
        <div className="title-group">
          <h1>Trips</h1>
          <Postmark />
        </div>
        <Link className="button" to="/trips/new">+ New Trip</Link>
      </div>

      {trips.length === 0 ? (
        <p>No trips yet.</p>
      ) : (
        <div className="stamp-grid">
          {trips.map((t) => (
            <TripStamp key={t.trip_id} trip={t} />
          ))}
        </div>
      )}
    </>
  )
}
