import { useEffect, useState } from 'react'
import { getPhoto } from '../api'

/** Photos need the login token, so they are fetched rather than linked. */
export default function ReportPhoto({ reportId }: { reportId: string }) {
  const [url, setUrl] = useState('')

  useEffect(() => {
    let objectUrl = ''
    let cancelled = false
    getPhoto(reportId)
      .then((blob) => {
        if (cancelled) return
        objectUrl = URL.createObjectURL(blob)
        setUrl(objectUrl)
      })
      .catch(() => {})
    return () => {
      cancelled = true
      URL.revokeObjectURL(objectUrl)
    }
  }, [reportId])

  return url ? <img className="photo" src={url} alt="Photo sent with this report" /> : null
}
