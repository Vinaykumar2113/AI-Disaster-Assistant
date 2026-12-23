import { useRef, useState } from 'react'
import { errorText, getPosition } from '../api'

/** The inputs hold their own values, so resetting the form around them clears them. */
export default function LocationFields() {
  const latitudeInput = useRef<HTMLInputElement>(null)
  const longitudeInput = useRef<HTMLInputElement>(null)
  const [error, setError] = useState('')

  async function locate() {
    setError('')
    try {
      const { latitude, longitude } = await getPosition()
      if (latitudeInput.current) latitudeInput.current.value = latitude.toFixed(5)
      if (longitudeInput.current) longitudeInput.current.value = longitude.toFixed(5)
    } catch (e) {
      setError(errorText(e))
    }
  }

  return (
    <>
      <div className="pair">
        <label>
          Latitude
          <input ref={latitudeInput} name="latitude" type="number" step="any" min={-90} max={90} required />
        </label>
        <label>
          Longitude
          <input ref={longitudeInput} name="longitude" type="number" step="any" min={-180} max={180} required />
        </label>
      </div>
      <button type="button" className="secondary" onClick={locate}>Use my location</button>
      {error && <p className="error" role="alert">{error}</p>}
    </>
  )
}
