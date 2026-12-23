import { useEffect, useState } from 'react'
import { api, errorText, getPosition } from '../api'
import ShelterMap from './ShelterMap'
import type { Shelter } from '../types'

const mapUrl = ({ latitude, longitude }: Shelter) =>
  `https://www.openstreetmap.org/?mlat=${latitude}&mlon=${longitude}#map=15/${latitude}/${longitude}`

export default function ShelterFinder({ refresh = 0 }: { refresh?: number }) {
  const [shelters, setShelters] = useState<Shelter[]>([])
  const [error, setError] = useState('')

  useEffect(() => {
    api<Shelter[]>('/shelters').then(setShelters).catch((e) => setError(errorText(e)))
  }, [refresh])

  async function findNearby() {
    setError('')
    try {
      const { latitude, longitude } = await getPosition()
      setShelters(await api(`/shelters/nearby?latitude=${latitude}&longitude=${longitude}`))
    } catch (e) {
      setError(errorText(e))
    }
  }

  return (
    <section>
      <div className="row">
        <h2>Shelters</h2>
        <button className="secondary" onClick={findNearby}>Find the nearest</button>
      </div>
      {error && <p className="error" role="alert">{error}</p>}
      {shelters.length === 0 && <p className="note">No shelters are listed.</p>}
      <ShelterMap shelters={shelters} />
      <ul>
        {shelters.map((s) => (
          <li key={s.id}>
            <strong>{s.shelter_name}</strong>
            {s.distance_km !== null && ` · ${s.distance_km} km`}
            <p>{s.address}</p>
            <small>
              {s.available_capacity} of {s.capacity} places free ·{' '}
              <a href={mapUrl(s)} target="_blank" rel="noreferrer">Open map</a>
            </small>
          </li>
        ))}
      </ul>
    </section>
  )
}
