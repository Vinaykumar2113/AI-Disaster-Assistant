import { useCallback, useEffect, useState, type FormEvent } from 'react'
import { Link, useNavigate } from 'react-router-dom'
import { api, ApiError, clearToken, errorText } from '../api'
import AdminPanel from '../components/AdminPanel'
import AlertList from '../components/AlertList'
import Assistant from '../components/Assistant'
import LocationFields from '../components/LocationFields'
import ReportList from '../components/ReportList'
import ShelterFinder from '../components/ShelterFinder'
import type { Alert, Analytics, Report, User } from '../types'

interface Data {
  user: User
  reports: Report[]
  alerts: Alert[]
  analytics: Analytics | null
  users: User[]
}

async function load(): Promise<Data> {
  const user = await api<User>('/profile')
  const [reports, alerts, analytics, users] = await Promise.all([
    api<Report[]>('/reports'),
    api<Alert[]>('/notifications'),
    user.role === 'citizen' ? null : api<Analytics>('/analytics'),
    user.role === 'admin' ? api<User[]>('/users') : [],
  ])
  return { user, reports, alerts, analytics, users }
}

export default function DashboardPage() {
  const navigate = useNavigate()
  const [data, setData] = useState<Data | null>(null)
  const [error, setError] = useState('')
  const [version, setVersion] = useState(0)

  const handleError = useCallback(
    (e: unknown) => {
      if (e instanceof ApiError && e.status === 401) {
        clearToken()
        navigate('/login')
      } else setError(errorText(e))
    },
    [navigate],
  )

  useEffect(() => {
    load().then(setData).catch(handleError)
  }, [version, handleError])

  /** Send a change, then reload the page data. Returns whether it worked. */
  async function change(path: string, method: string, body?: object) {
    setError('')
    try {
      await api(path, method, body)
      return true
    } catch (e) {
      handleError(e)
      return false
    } finally {
      setVersion((v) => v + 1)
    }
  }

  async function submit(event: FormEvent<HTMLFormElement>, path: string) {
    event.preventDefault()
    const form = event.currentTarget
    if (await change(path, 'POST', Object.fromEntries(new FormData(form)))) form.reset()
  }

  async function sendReport(event: FormEvent<HTMLFormElement>) {
    event.preventDefault()
    const form = event.currentTarget
    const fields = new FormData(form)
    const photo = fields.get('photo')
    fields.delete('photo')
    setError('')
    try {
      const report = await api<Report>('/reports', 'POST', Object.fromEntries(fields))
      form.reset()
      if (photo instanceof File && photo.size > 0) {
        const upload = new FormData()
        upload.append('file', photo)
        await api(`/reports/${report.id}/photo`, 'PUT', upload).catch((e) => {
          throw new Error(`Your report was sent, but the photo was not. ${errorText(e)}`)
        })
      }
    } catch (e) {
      handleError(e)
    } finally {
      setVersion((v) => v + 1)
    }
  }

  if (!data) return <main className="page">{error ? <p className="error">{error}</p> : <p>Loading…</p>}</main>
  const { user, reports, alerts, analytics, users } = data
  const isStaff = user.role !== 'citizen'

  return (
    <>
      <nav>
        <Link to="/"><strong>Disaster Response Assistant</strong></Link>
        <span>
          <span>{user.full_name} ({user.role})</span>
          <button className="link" onClick={() => { clearToken(); navigate('/') }}>Log out</button>
        </span>
      </nav>
      <p className="emergency">In danger now? Call your local emergency number (112 in India).</p>
      <main className="page">
        {error && <p className="error" role="alert">{error}</p>}
        {analytics && (
          <dl className="stats">
            <div><dt>New</dt><dd>{analytics.by_status.reported ?? 0}</dd></div>
            <div><dt>Accepted</dt><dd>{analytics.by_status.accepted ?? 0}</dd></div>
            <div><dt>In progress</dt><dd>{analytics.by_status.in_progress ?? 0}</dd></div>
            <div><dt>Resolved</dt><dd>{analytics.by_status.resolved ?? 0}</dd></div>
            <div><dt>Free shelter places</dt><dd>{analytics.free_shelter_places}</dd></div>
          </dl>
        )}
        <div className="columns">
          <div>
            <section>
              <h2>{isStaff ? 'All reports' : 'My reports'}</h2>
              <ReportList
                reports={reports}
                user={user}
                onMove={(r, status) => change(`/reports/${r.id}/status`, 'PUT', { status })}
                onDelete={(r) => {
                  if (window.confirm('Delete this report? This cannot be undone.')) change(`/reports/${r.id}`, 'DELETE')
                }}
              />
            </section>
            <section>
              <h2>Report a disaster</h2>
              <form onSubmit={sendReport}>
                <div className="pair">
                  <label>
                    Type
                    <select name="disaster_type">
                      {['flood', 'earthquake', 'cyclone', 'landslide', 'fire', 'other'].map((t) => <option key={t}>{t}</option>)}
                    </select>
                  </label>
                  <label>
                    Severity
                    <select name="severity" defaultValue="medium">
                      {['low', 'medium', 'high', 'critical'].map((s) => <option key={s}>{s}</option>)}
                    </select>
                  </label>
                </div>
                <label>
                  What do you see?
                  <textarea name="description" rows={3} minLength={5} maxLength={2000} required />
                </label>
                <label>
                  Photo (optional)
                  <input name="photo" type="file" accept="image/jpeg,image/png,image/webp" />
                </label>
                <LocationFields />
                <button>Send report</button>
              </form>
            </section>
          </div>
          <div>
            <Assistant />
            <section>
              <h2>Alerts</h2>
              {isStaff && (
                <form onSubmit={(e) => submit(e, '/notifications')}>
                  <label>Title<input name="title" maxLength={150} required /></label>
                  <label>Message<textarea name="message" rows={2} maxLength={2000} required /></label>
                  <button>Send alert to everyone</button>
                </form>
              )}
              <AlertList alerts={alerts} />
            </section>
            <ShelterFinder refresh={version} />
            {user.role === 'admin' && (
              <AdminPanel
                users={users}
                me={user}
                onRole={(u, role) => change(`/users/${u.id}`, 'PUT', { role })}
                onShelter={(e) => submit(e, '/shelters')}
              />
            )}
          </div>
        </div>
      </main>
    </>
  )
}
