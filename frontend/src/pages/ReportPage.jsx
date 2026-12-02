import { useEffect, useState } from 'react'
import { Link, useLocation, useSearchParams } from 'react-router-dom'
import { getJSON } from '../api.js'
import { Postmark } from '../components/Decor.jsx'

const money = (n) => (n == null ? '—' : `$${Number(n).toFixed(2)}`)
const num = (n, digits = 1) => (n == null ? '—' : Number(n).toFixed(digits))

const SORTS = [
  ['start_date', 'Start date'],
  ['est_total', 'Est. cost (high → low)'],
  ['budget', 'Budget (high → low)'],
  ['num_days', 'Length (long → short)'],
  ['title', 'Title (A → Z)'],
]

// Filters live in the URL (?destination_id=1&category_ids=2...), so after editing a trip
// and coming back, the same report runs again: that's the before/after demo.
function filtersFromParams(params) {
  return {
    destination_id: params.get('destination_id') ?? '',
    traveler: params.get('traveler') ?? '',
    category_ids: params.getAll('category_ids'),
    date_from: params.get('date_from') ?? '',
    date_to: params.get('date_to') ?? '',
    budget_min: params.get('budget_min') ?? '',
    budget_max: params.get('budget_max') ?? '',
    sort: params.get('sort') ?? 'start_date',
  }
}

function paramsFromFilters(f) {
  const params = new URLSearchParams()
  for (const key of ['destination_id', 'traveler', 'date_from', 'date_to', 'budget_min', 'budget_max']) {
    if (f[key] !== '') params.set(key, f[key])
  }
  f.category_ids.forEach((id) => params.append('category_ids', id))
  if (f.sort !== 'start_date') params.set('sort', f.sort)
  return params
}

function FilterForm({ initial, onRun, onClear }) {
  const [f, setF] = useState(initial)
  const [destinations, setDestinations] = useState([])
  const [travelers, setTravelers] = useState([])
  const [categories, setCategories] = useState([])
  const [optionsError, setOptionsError] = useState(null)

  // Every option list comes from the database
  useEffect(() => {
    const onFail = () => setOptionsError('Some filter options could not be loaded. Please reload the page.')
    getJSON('/api/destinations').then(setDestinations).catch(onFail)
    getJSON('/api/travelers').then(setTravelers).catch(onFail)
    getJSON('/api/categories').then(setCategories).catch(onFail)
  }, [])

  const set = (name, value) => setF((prev) => ({ ...prev, [name]: value }))

  function toggleCategory(id) {
    setF((prev) => ({
      ...prev,
      category_ids: prev.category_ids.includes(id)
        ? prev.category_ids.filter((c) => c !== id)
        : [...prev.category_ids, id],
    }))
  }

  return (
    <form
      className="report-filters"
      onSubmit={(e) => {
        e.preventDefault()
        onRun(f)
      }}
    >
      {optionsError && <p className="error form-error">{optionsError}</p>}
      <div className="filter-grid">
        <label>
          Destination
          <select value={f.destination_id} onChange={(e) => set('destination_id', e.target.value)}>
            <option value="">Any destination</option>
            {destinations.map((d) => (
              <option key={d.destination_id} value={d.destination_id}>{d.city}, {d.country}</option>
            ))}
          </select>
        </label>
        <label>
          Travel with
          <select value={f.traveler} onChange={(e) => set('traveler', e.target.value)}>
            <option value="">Any traveler</option>
            {travelers.map((t) => (
              <option key={t.name} value={t.name}>{t.name}</option>
            ))}
          </select>
        </label>
        <label>
          Sort by
          <select value={f.sort} onChange={(e) => set('sort', e.target.value)}>
            {SORTS.map(([value, label]) => (
              <option key={value} value={value}>{label}</option>
            ))}
          </select>
        </label>

        <label>
          Trips overlapping: from
          <input type="date" value={f.date_from} onChange={(e) => set('date_from', e.target.value)} />
        </label>
        <label>
          To
          <input type="date" min={f.date_from || undefined} value={f.date_to} onChange={(e) => set('date_to', e.target.value)} />
        </label>
        <div className="budget-range">
          <label>
            Budget min ($)
            <input type="number" min="0" step="0.01" value={f.budget_min} onChange={(e) => set('budget_min', e.target.value)} />
          </label>
          <label>
            Max ($)
            <input type="number" min="0" step="0.01" value={f.budget_max} onChange={(e) => set('budget_max', e.target.value)} />
          </label>
        </div>
      </div>

      <fieldset className="category-picks">
        <legend>Includes an activity in any of these categories</legend>
        {categories.map((c) => {
          const id = String(c.category_id)
          return (
            <label key={id} className={`chip ${f.category_ids.includes(id) ? 'checked' : ''}`}>
              <input type="checkbox" checked={f.category_ids.includes(id)} onChange={() => toggleCategory(id)} />
              {c.name}
            </label>
          )
        })}
      </fieldset>

      <div className="form-actions">
        <button type="submit" className="button">Run report</button>
        <button type="button" className="link-button" onClick={onClear}>Clear filters</button>
      </div>
    </form>
  )
}

export default function ReportPage() {
  const [searchParams, setSearchParams] = useSearchParams()
  const location = useLocation()
  const query = searchParams.toString()

  // Remember which query each result belongs to, so "loading" is simply "result is for another query"
  const [result, setResult] = useState({ query: null, data: null, error: null })

  useEffect(() => {
    getJSON(`/api/report?${query}`)
      .then((data) => setResult({ query, data, error: null }))
      .catch((err) => setResult({ query, data: null, error: err.message }))
  }, [query])

  const loading = result.query !== query
  const { data, error } = result

  return (
    <div className="report-page">
      <div className="page-header">
        <div className="title-group">
          <h1>Trip Report</h1>
          <Postmark label="TRIP REPORT • PAR AVION • " />
        </div>
      </div>

      <FilterForm
        key={query}
        initial={filtersFromParams(searchParams)}
        onRun={(f) => setSearchParams(paramsFromFilters(f))}
        onClear={() => setSearchParams({})}
      />

      {loading && <p>Running report…</p>}
      {!loading && error && <p className="error form-error">{error}</p>}

      {!loading && data && (
        <>
          <div className="stat-row">
            <div className="stat"><span className="stat-label">Trips</span><span className="stat-value">{data.stats.num_trips}</span></div>
            <div className="stat"><span className="stat-label">Avg. length</span><span className="stat-value">{num(data.stats.avg_days)}{data.stats.avg_days != null && <small> days</small>}</span></div>
            <div className="stat"><span className="stat-label">Avg. est. cost</span><span className="stat-value">{money(data.stats.avg_cost)}</span></div>
            <div className="stat"><span className="stat-label">Activities / day</span><span className="stat-value">{num(data.stats.avg_activities_per_day)}</span></div>
            <div className="stat"><span className="stat-label">Over budget</span><span className="stat-value">{num(data.stats.pct_over_budget, 0)}{data.stats.pct_over_budget == null ? '' : '%'}</span></div>
          </div>

          <h2 className="section-title">Matching trips</h2>
          {data.trips.length === 0 ? (
            <p className="notice">No trips match these filters. Try widening them.</p>
          ) : (
            <div className="table-wrap">
              <table className="data-table">
                <thead>
                  <tr>
                    <th>Title</th>
                    <th>Travelers</th>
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
                  {data.trips.map((t) => (
                    <tr key={t.trip_id} className={t.over_budget ? 'over-budget' : ''}>
                      <td>{t.title}</td>
                      <td>{t.travelers}</td>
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
                        {/* After saving, the form returns here with the same filters */}
                        <Link to={`/trips/${t.trip_id}/edit`} state={{ returnTo: location.pathname + location.search }}>
                          Edit
                        </Link>
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          )}

          {data.by_category.length > 0 && (
            <>
              <h2 className="section-title">By category</h2>
              <p className="section-note">Every activity in the matching trips, grouped by category.</p>
              <div className="table-wrap">
                <table className="data-table category-table">
                  <thead>
                    <tr>
                      <th>Category</th>
                      <th>Activities</th>
                      <th>Est. cost</th>
                    </tr>
                  </thead>
                  <tbody>
                    {data.by_category.map((c) => (
                      <tr key={c.name}>
                        <td>{c.name}</td>
                        <td>{c.num_activities}</td>
                        <td>{money(c.total_cost)}</td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            </>
          )}
        </>
      )}
    </div>
  )
}
