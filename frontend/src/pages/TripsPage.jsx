import { useEffect, useState } from 'react'
import { Link } from 'react-router-dom'
import { getJSON } from '../api.js'

const money = (n) => `$${Number(n).toFixed(2)}`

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
        <h1>Trips</h1>
        <Link className="button" to="/trips/new">+ New Trip</Link>
      </div>

      {trips.length === 0 ? (
        <p>No trips yet.</p>
      ) : (
        <table className="data-table">
          <thead>
            <tr>
              <th>Title</th>
              <th>Traveler</th>
              <th>City</th>
              <th>Dates</th>
              <th>Days</th>
              <th>Activities</th>
              <th>Est. cost</th>
              <th>Budget</th>
              <th></th>
            </tr>
          </thead>
          <tbody>
            {trips.map((t) => (
              <tr key={t.trip_id} className={t.over_budget ? 'over-budget' : ''}>
                <td>{t.title}</td>
                <td>{t.traveler}</td>
                <td>{t.city}</td>
                <td className="nowrap">{t.start_date} → {t.end_date}</td>
                <td>{t.num_days}</td>
                <td>{t.num_activities}</td>
                <td>
                  {money(t.est_total)}
                  {t.over_budget ? <span className="badge">over budget</span> : null}
                </td>
                <td>{money(t.budget)}</td>
                <td>
                  <Link to={`/trips/${t.trip_id}/edit`}>Edit</Link>
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      )}
    </>
  )
}
