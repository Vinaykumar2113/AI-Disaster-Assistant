import type { Alert } from '../types'

export default function AlertList({ alerts }: { alerts: Alert[] }) {
  if (alerts.length === 0) return <p className="note">No alerts have been sent.</p>
  return (
    <ul>
      {alerts.map((alert) => (
        <li key={alert.id}>
          <strong>{alert.title}</strong>
          <p>{alert.message}</p>
          <small>{new Date(alert.created_at).toLocaleString()}</small>
        </li>
      ))}
    </ul>
  )
}
