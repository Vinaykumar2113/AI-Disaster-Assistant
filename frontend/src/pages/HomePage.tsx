import { useEffect, useState } from 'react'
import { Link } from 'react-router-dom'
import { api, getToken } from '../api'
import AlertList from '../components/AlertList'
import ShelterFinder from '../components/ShelterFinder'
import type { Alert } from '../types'

export default function HomePage() {
  const [alerts, setAlerts] = useState<Alert[]>([])

  useEffect(() => {
    api<Alert[]>('/notifications').then(setAlerts).catch(() => {})
  }, [])

  return (
    <>
      <nav>
        <strong>Disaster Response Assistant</strong>
        <span>
          {getToken() ? (
            <Link to="/dashboard">Dashboard</Link>
          ) : (
            <>
              <Link to="/login">Log in</Link> <Link to="/register">Register</Link>
            </>
          )}
        </span>
      </nav>
      <p className="emergency">In danger now? Call your local emergency number (112 in India).</p>
      <main className="page">
        <h1>Report a disaster, find shelter, get safety steps</h1>
        <p>You can see alerts and shelters without an account. Log in to send a report or ask the assistant.</p>
        <div className="columns">
          <section>
            <h2>Alerts</h2>
            <AlertList alerts={alerts} />
          </section>
          <ShelterFinder />
        </div>
      </main>
    </>
  )
}
