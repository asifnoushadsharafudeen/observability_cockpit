import { useEffect, useState } from 'react'
import { api } from '../api'

export default function CatalogView() {
  const [resources, setResources] = useState([])
  const [error, setError] = useState(null)

  useEffect(() => {
    api
      .getCatalog()
      .then((data) => setResources(data.resources || []))
      .catch(() => setError('Could not load the catalog. Is uvicorn running on port 8000?'))
  }, [])

  return (
    <div>
      <p style={{ color: '#57606a' }}>
        Everything currently configured to be pulled. Add or change a resource in{' '}
        <code>cockpit/config.py</code> and it shows up here automatically -- this page
        reads the exact same query-building code the backend runs, so it can't drift
        out of sync with what's actually executing.
      </p>
      {error && <p style={{ color: '#cf222e' }}>{error}</p>}
      {resources.map((r) => (
        <div key={r.name} style={cardStyle}>
          <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'baseline', flexWrap: 'wrap' }}>
            <strong>{r.name}</strong>
            <span style={{ color: '#57606a', fontSize: 13 }}>
              {r.type} &middot; table: {r.table}
            </span>
          </div>
          <p style={{ color: '#57606a', margin: '6px 0' }}>{r.description}</p>

          <div style={{ fontSize: 12, color: '#57606a', marginBottom: 4 }}>
            Essential fields (only these are pulled, nothing else):
          </div>
          <div style={{ marginBottom: 10 }}>
            {(r.fields || []).map((f) => (
              <span key={f} style={fieldPillStyle}>
                {f}
              </span>
            ))}
          </div>

          <div style={{ fontSize: 12, color: '#57606a', marginBottom: 4 }}>
            Status query (runs on Refresh status):
          </div>
          <pre style={preStyle}>{r.status_query}</pre>

          <div style={{ fontSize: 12, color: '#57606a', margin: '8px 0 4px' }}>
            Detailed status query (runs on Refresh status (dev)):
          </div>
          <pre style={preStyle}>{r.detailed_status_query}</pre>

          <div style={{ fontSize: 12, color: '#57606a', margin: '8px 0 4px' }}>
            Ingestion query shape (runs on Pull -- since_iso is the resource's own watermark):
          </div>
          <pre style={preStyle}>{r.ingestion_query_example}</pre>
        </div>
      ))}
    </div>
  )
}

const cardStyle = {
  border: '1px solid #d0d7de',
  borderRadius: 8,
  padding: '1rem',
  marginBottom: '1rem',
  background: '#fff',
}
const preStyle = {
  background: '#f6f8fa',
  padding: '10px',
  borderRadius: 6,
  overflowX: 'auto',
  fontSize: 12,
  margin: 0,
  whiteSpace: 'pre-wrap',
}
const fieldPillStyle = {
  display: 'inline-block',
  background: '#eef1f4',
  color: '#24292f',
  borderRadius: 999,
  padding: '2px 10px',
  fontSize: 12,
  marginRight: 6,
  marginBottom: 6,
}
