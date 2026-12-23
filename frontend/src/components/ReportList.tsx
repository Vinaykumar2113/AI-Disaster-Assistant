import ReportPhoto from './ReportPhoto'
import type { Report, ReportStatus, User } from '../types'

const NEXT: Partial<Record<ReportStatus, [ReportStatus, string]>> = {
  reported: ['accepted', 'Accept'],
  accepted: ['in_progress', 'Start work'],
  in_progress: ['resolved', 'Mark resolved'],
}

interface Props {
  reports: Report[]
  user: User
  onMove: (report: Report, status: ReportStatus) => void
  onDelete: (report: Report) => void
}

export default function ReportList({ reports, user, onMove, onDelete }: Props) {
  if (reports.length === 0) return <p className="note">No reports yet.</p>
  return (
    <ul>
      {reports.map((report) => {
        const next = NEXT[report.status]
        const canMove =
          user.role === 'admin' ||
          (user.role === 'officer' && (report.status === 'reported' || report.officer_id === user.id))
        const canDelete =
          user.role === 'admin' || (report.user_id === user.id && report.status === 'reported')
        return (
          <li key={report.id}>
            <div className="row">
              <strong className="caps">{report.disaster_type}</strong>
              <span className={`tag ${report.severity}`}>{report.severity}</span>
            </div>
            <p>{report.description}</p>
            {report.has_photo && <ReportPhoto reportId={report.id} />}
            <small>
              <span className="caps">{report.status.replace('_', ' ')}</span> ·{' '}
              {report.latitude}, {report.longitude} · {new Date(report.created_at).toLocaleString()}
            </small>
            <div className="actions">
              {next && canMove && (
                <button className="secondary" onClick={() => onMove(report, next[0])}>{next[1]}</button>
              )}
              {canDelete && <button className="link" onClick={() => onDelete(report)}>Delete</button>}
            </div>
          </li>
        )
      })}
    </ul>
  )
}
