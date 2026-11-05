import { useEffect, useState } from 'react'
import { NavLink, Navigate, Route, Routes, useNavigate } from 'react-router-dom'
import './App.css'
import { getJSON, sendJSON } from './api.js'
import { Compass, MapBackdrop, RouteLine, Stamp } from './components/Decor.jsx'
import AuthPage from './pages/AuthPage.jsx'
import JoinPage from './pages/JoinPage.jsx'
import TripsPage from './pages/TripsPage.jsx'
import TripFormPage from './pages/TripFormPage.jsx'
import ReportPage from './pages/ReportPage.jsx'

function App() {
  const [user, setUser] = useState(undefined) // undefined = still checking, null = logged out
  const navigate = useNavigate()

  useEffect(() => {
    getJSON('/api/auth/me')
      .then((data) => setUser(data.user))
      .catch(() => setUser(null))

    const onExpired = () => setUser(null)
    window.addEventListener('session-expired', onExpired)
    return () => window.removeEventListener('session-expired', onExpired)
  }, [])

  async function logOut() {
    await sendJSON('POST', '/api/auth/logout').catch(() => {})
    setUser(null)
    navigate('/trips')
  }

  return (
    <>
      <MapBackdrop />

      <header className="masthead">
        <Stamp art="balloon" value="45¢" label="AIR MAIL" tilt={-6} />
        <div className="brand">
          <span className="brand-name">Trip Planner</span>
          <span className="brand-tagline">Itineraries Made Quick and Cute!</span>
        </div>
        {user && (
          <nav className="nav">
            <NavLink className="tag" to="/trips" end>Trips</NavLink>
            <NavLink className="tag" to="/trips/new">New Trip</NavLink>
            <NavLink className="tag" to="/report">Report</NavLink>
            <NavLink className="tag" to="/join">Join a Trip</NavLink>
          </nav>
        )}
        {user && (
          <div className="user-box">
            <span>Hi, {user.name}</span>
            <button type="button" className="link-button" onClick={logOut}>Log out</button>
          </div>
        )}
      </header>
      <RouteLine />

      <main className="page">
        <Compass className="page-compass" />
        {user === undefined && <p>Loading…</p>}
        {user === null && <AuthPage onLogin={setUser} />}
        {user && (
          <Routes>
            <Route path="/" element={<Navigate to="/trips" replace />} />
            <Route path="/trips" element={<TripsPage />} />
            <Route path="/trips/new" element={<TripFormPage key="new" />} />
            <Route path="/trips/:id/edit" element={<TripFormPage key="edit" />} />
            <Route path="/report" element={<ReportPage />} />
            <Route path="/join" element={<JoinPage />} />
            <Route path="*" element={<h1>Page not found</h1>} />
          </Routes>
        )}
      </main>
    </>
  )
}

export default App
