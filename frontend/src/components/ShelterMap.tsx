import { useEffect, useRef } from 'react'
import L from 'leaflet'
import 'leaflet/dist/leaflet.css'
import type { Shelter } from '../types'

/** The list below the map holds the same shelters, so nothing is only on the map. */
export default function ShelterMap({ shelters }: { shelters: Shelter[] }) {
  const container = useRef<HTMLDivElement>(null)

  useEffect(() => {
    if (!container.current || shelters.length === 0) return
    const map = L.map(container.current, { scrollWheelZoom: false })
    L.tileLayer('https://tile.openstreetmap.org/{z}/{x}/{y}.png', {
      maxZoom: 19,
      attribution: '&copy; <a href="https://www.openstreetmap.org/copyright">OpenStreetMap</a> contributors',
    }).addTo(map)
    for (const s of shelters) {
      // A text node, so a shelter's name is never treated as HTML.
      const label = document.createElement('span')
      label.textContent = `${s.shelter_name}: ${s.available_capacity} places free`
      L.circleMarker([s.latitude, s.longitude], {
        radius: 9, weight: 2, color: '#fff', fillOpacity: 1,
        fillColor: s.available_capacity > 0 ? '#1d6b3f' : '#a3231c',
      }).bindPopup(label).addTo(map)
    }
    map.fitBounds(L.latLngBounds(shelters.map((s) => [s.latitude, s.longitude])), { padding: [30, 30], maxZoom: 14 })
    return () => { map.remove() }
  }, [shelters])

  if (shelters.length === 0) return null
  return <div ref={container} className="map" role="region" aria-label="Map of shelters" />
}
