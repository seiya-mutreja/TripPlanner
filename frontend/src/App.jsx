import { NavLink, Navigate, Route, Routes } from 'react-router-dom'
import './App.css'
import { Compass, MapBackdrop, RouteLine, Stamp } from './components/Decor.jsx'
import TripsPage from './pages/TripsPage.jsx'
import TripFormPage from './pages/TripFormPage.jsx'
import ReportPage from './pages/ReportPage.jsx'

function App() {
  return (
    <>
      <MapBackdrop />

      <header className="masthead">
        <Stamp art="balloon" value="45¢" label="AIR MAIL" tilt={-6} />
        <div className="brand">
          <span className="brand-name">Trip Planner</span>
          <span className="brand-tagline">a scrapbook of journeys</span>
        </div>
        <nav className="nav">
          <NavLink className="tag" to="/trips" end>Trips</NavLink>
          <NavLink className="tag" to="/trips/new">New Trip</NavLink>
          <NavLink className="tag" to="/report">Report</NavLink>
        </nav>
      </header>
      <RouteLine />

      <main className="page">
        <Compass className="page-compass" />
        <Routes>
          <Route path="/" element={<Navigate to="/trips" replace />} />
          <Route path="/trips" element={<TripsPage />} />
          <Route path="/trips/new" element={<TripFormPage key="new" />} />
          <Route path="/trips/:id/edit" element={<TripFormPage key="edit" />} />
          <Route path="/report" element={<ReportPage />} />
          <Route path="*" element={<h1>Page not found</h1>} />
        </Routes>
      </main>
    </>
  )
}

export default App
