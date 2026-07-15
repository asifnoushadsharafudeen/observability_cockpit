import { useEffect, useState } from 'react'
import { api } from '../api'

const STATUS_STYLES = {
  reporting: { label: 'Reporting', color: '#1a7f37', bg: '#e6f4ea' },
  stale: { label: 'Stale', color: '#9a6700', bg: '#fff8e6' },
  no_data: { label: 'No data yet', color: '#6e7781', bg: '#f0f1f2' },
}

function timeAgo(iso) {
  if (!iso) return 'never'
  const then = new Date(iso)
  const mins = Math.round((Date.now() - then.getTime()) / 60000)
  if (mins < 1) return 'just now'
  if (mins < 60) return `${mins} min ago`
  const hours = Math.round(mins / 60)
  if (hours < 24) return `${hours} hr ago`
  return `${Math.round(hours / 24)} day(s) ago`
}

export default function StatusView() {
  const [resources, setResources] = useState([])
  const [loading, setLoading] = useState(false)
  const [error, setError] = useState(null)

  async function load() {
    try {
      const data = await api.getStatus()
      setResources(data.resources || [])
      setError(null)
    } catch (e) {
      setError('Could not reach the backend. Is uvicorn running on port 8000?')
    }
  }

  async function refresh() {
    setLoading(true)
    try {
      await api.refreshStatus()
      await load()
    } catch (e) {
      setError('Refresh failed. Is uvicorn running on port 8000?')
    } finally {
      setLoading(false)
    }
  }

  useEffect(() => {
    load()
  }, [])

  return (
    <div>
      <p style={{ color: '#57606a' }}>
        Status is derived from the last event seen in each resource's own log table --
        not a live health check. A new row is only recorded here when the status or the
        detail actually changes; unchanged checks just update the "checked" time.
      </p>

      <button onClick={refresh} disabled={loading} style={buttonStyle}>
        {loading ? 'Refreshing...' : 'Refresh status'}
      </button>

      {error && <p style={{ color: '#cf222e' }}>{error}</p>}

      <div
        style={{
          display: 'grid',
          gridTemplateColumns: 'repeat(auto-fill, minmax(260px, 1fr))',
          gap: '1rem',
        }}
      >
        {resources.map((r) => {
          const style = STATUS_STYLES[r.status] || STATUS_STYLES.no_data
          return (
            <div key={r.resource_name} style={cardStyle}>
              <div style={{ fontWeight: 600 }}>{r.resource_name}</div>
              <div style={{ color: '#57606a', fontSize: 13, marginBottom: 8 }}>{r.resource_type}</div>
              <span style={{ ...badgeStyle, background: style.bg, color: style.color }}>{style.label}</span>
              <div style={{ marginTop: 10, fontSize: 13, color: '#57606a' }}>
                Last update: <strong>{r.last_detail ?? '—'}</strong>
                <br />
                Last event: {timeAgo(r.last_event_at)}
                <br />
                Events seen: {r.event_count ?? 0}
                <br />
                Checked: {timeAgo(r.last_checked_at)}
              </div>
            </div>
          )
        })}
      </div>

      {resources.length === 0 && !error && (
        <p style={{ color: '#57606a' }}>No status data yet -- click "Refresh status" to pull from the LAW.</p>
      )}
    </div>
  )
}

const buttonStyle = {
  padding: '8px 16px',
  marginBottom: '1.5rem',
  cursor: 'pointer',
  background: '#1F4E79',
  color: 'white',
  border: 'none',
  borderRadius: 6,
}
const cardStyle = { border: '1px solid #d0d7de', borderRadius: 8, padding: '1rem', background: '#fff' }
const badgeStyle = { display: 'inline-block', padding: '2px 10px', borderRadius: 999, fontSize: 13, fontWeight: 600 }
