import { useEffect, useState } from 'react'
import { Link } from 'react-router-dom'
import { getJSON, sendJSON } from '../api.js'
import { Postmark } from '../components/Decor.jsx'

const money = (n) => `$${Number(n).toFixed(2)}`

export default function TripsPage() {
  const [trips, setTrips] = useState([])
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState(null)
  const [deleteError, setDeleteError] = useState(null)

  // Load every trip from the TripSummary view (GET /api/trips)
  useEffect(() => {
    getJSON('/api/trips')
      .then(setTrips)
      .catch((err) => setError(err.message))
      .finally(() => setLoading(false))
  }, [])

  // DELETE /api/trips/:id — the database cascade removes its itinerary rows
  async function handleDelete(trip) {
    if (!window.confirm(`Delete "${trip.title}"? This also removes its itinerary.`)) return
    setDeleteError(null)
    try {
      await sendJSON('DELETE', `/api/trips/${trip.trip_id}`)
      setTrips((prev) => prev.filter((t) => t.trip_id !== trip.trip_id))
    } catch (err) {
      setDeleteError(`Could not delete "${trip.title}": ${err.message}`)
    }
  }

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

      {deleteError && <p className="error">{deleteError}</p>}

      {trips.length === 0 ? (
        <p>No trips yet.</p>
      ) : (
        <div className="table-wrap">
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
                  <td className="nowrap">
                    <Link to={`/trips/${t.trip_id}/edit`}>Edit</Link>
                    <button className="link-button danger" onClick={() => handleDelete(t)}>
                      Delete
                    </button>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}
    </>
  )
}
