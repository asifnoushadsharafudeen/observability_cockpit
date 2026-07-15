import { useEffect, useState } from 'react'
import { api } from '../api'

export default function StatusDevView() {
  const [resources, setResources] = useState([])
  const [loading, setLoading] = useState(false)
  const [error, setError] = useState(null)

  async function load() {
    try {
      const data = await api.getStatusDev()
      setResources(data.resources || [])
      setError(null)
    } catch (e) {
      setError('Could not reach the backend. Is uvicorn running on port 8000?')
    }
  }

  async function refresh() {
    setLoading(true)
    try {
      await api.refreshStatusDev()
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
        Work in progress: one card per resource showing every essential field (defined
        in <code>cockpit/config.py</code>'s <code>RESOURCES[...]["fields"]</code>) at the
        latest event -- not just one summary line. Separate from the "Status" tab on
        purpose, so nothing here can break it. Once this looks right, the good parts
        migrate over there.
      </p>

      <button onClick={refresh} disabled={loading} style={buttonStyle}>
        {loading ? 'Refreshing...' : 'Refresh status (dev)'}
      </button>

      {error && <p style={{ color: '#cf222e' }}>{error}</p>}

      <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fill, minmax(320px, 1fr))', gap: '1rem' }}>
        {resources.map((r) => (
          <div key={r.resource_name} style={cardStyle}>
            <div style={{ fontWeight: 600 }}>{r.resource_name}</div>
            <div style={{ color: '#57606a', fontSize: 13, marginBottom: 8 }}>{r.resource_type}</div>
            {r.snapshot ? (
              <table style={{ width: '100%', fontSize: 12, borderCollapse: 'collapse' }}>
                <tbody>
                  {Object.entries(r.snapshot).map(([key, value]) => (
                    <tr key={key}>
                      <td style={keyCellStyle}>{key}</td>
                      <td style={valueCellStyle}>{String(value ?? '—')}</td>
                    </tr>
                  ))}
                </tbody>
              </table>
            ) : (
              <p style={{ color: '#57606a', fontSize: 13 }}>No data yet for this resource.</p>
            )}
            <div style={{ marginTop: 8, fontSize: 12, color: '#57606a' }}>Captured: {r.captured_at}</div>
          </div>
        ))}
      </div>

      {resources.length === 0 && !error && (
        <p style={{ color: '#57606a' }}>No status data yet -- click "Refresh status (dev)".</p>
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
const keyCellStyle = { padding: '3px 6px 3px 0', color: '#57606a', fontWeight: 600, verticalAlign: 'top', whiteSpace: 'nowrap' }
const valueCellStyle = { padding: '3px 0', wordBreak: 'break-word' }
