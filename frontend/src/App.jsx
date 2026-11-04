import { NavLink, Navigate, Route, Routes } from 'react-router-dom'
import './App.css'
import TripsPage from './pages/TripsPage.jsx'
import TripFormPage from './pages/TripFormPage.jsx'
import ReportPage from './pages/ReportPage.jsx'

function App() {
  return (
    <>
      <nav className="nav">
        <span className="brand">Trip Planner</span>
        <NavLink to="/trips" end>Trips</NavLink>
        <NavLink to="/trips/new">New Trip</NavLink>
        <NavLink to="/report">Report</NavLink>
      </nav>

      <main className="page">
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
