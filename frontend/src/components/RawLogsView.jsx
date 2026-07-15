import { useEffect, useState } from 'react'
import { api } from '../api'

// Colors keyed by resource TYPE (from the catalog), so the tag is visually
// consistent even if you add more resources of the same kind later.
const RESOURCE_COLORS = {
  Storage: { bg: '#e6f1fb', color: '#0c447c' },
  KeyVault: { bg: '#eeedfe', color: '#3c3489' },
  Databricks: { bg: '#faece7', color: '#712b13' },
}

function tagStyle(resourceType) {
  const c = RESOURCE_COLORS[resourceType] || { bg: '#f0f1f2', color: '#57606a' }
  return {
    display: 'inline-block',
    padding: '2px 10px',
    borderRadius: 999,
    background: c.bg,
    color: c.color,
    fontSize: 12,
    fontWeight: 700,
    whiteSpace: 'nowrap',
  }
}

function formatJson(raw) {
  try {
    return JSON.stringify(JSON.parse(raw), null, 2)
  } catch (e) {
    return raw
  }
}

export default function RawLogsView() {
  const [rows, setRows] = useState([])
  const [resources, setResources] = useState([])
  const [filter, setFilter] = useState('')
  const [loading, setLoading] = useState(false)
  const [error, setError] = useState(null)

  async function loadCatalog() {
    try {
      const data = await api.getCatalog()
      setResources(data.resources || [])
    } catch (e) {
      // non-fatal -- the filter dropdown just won't populate
    }
  }

  async function load(currentFilter) {
    try {
      const data = await api.getRawLogs(100, currentFilter || null)
      setRows(data.rows || [])
      setError(null)
    } catch (e) {
      setError('Could not load raw logs. Is uvicorn running on port 8000?')
    }
  }

  async function pullThenLoad() {
    setLoading(true)
    try {
      await api.pull()
      await load(filter)
    } catch (e) {
      setError('Pull failed. Is uvicorn running on port 8000?')
    } finally {
      setLoading(false)
    }
  }

  useEffect(() => {
    loadCatalog()
    load('')
  }, [])

  function onFilterChange(e) {
    const value = e.target.value
    setFilter(value)
    load(value)
  }

  function typeFor(resourceName) {
    const match = resources.find((r) => r.name === resourceName)
    return match ? match.type : resourceName
  }

  return (
    <div>
      <p style={{ color: '#57606a' }}>
        Exactly what's landed in the raw table, tagged by which resource it came from.
        Only rows newer than the last pull are fetched each time (a per-resource
        watermark), so repeated pulls don't pile up duplicates.
      </p>

      <div style={{ display: 'flex', gap: 10, alignItems: 'center', marginBottom: '1rem', flexWrap: 'wrap' }}>
        <button onClick={pullThenLoad} disabled={loading} style={buttonStyle}>
          {loading ? 'Pulling...' : 'Pull + refresh'}
        </button>
        <select value={filter} onChange={onFilterChange} style={selectStyle}>
          <option value="">All resources</option>
          {resources.map((r) => (
            <option key={r.name} value={r.name}>
              {r.name}
            </option>
          ))}
        </select>
      </div>

      {error && <p style={{ color: '#cf222e' }}>{error}</p>}

      <div style={{ overflowX: 'auto' }}>
        <table style={{ borderCollapse: 'collapse', width: '100%', fontSize: 13 }}>
          <thead>
            <tr>
              <th style={thStyle}>Resource</th>
              <th style={thStyle}>Time</th>
              <th style={thStyle}>Detail</th>
              <th style={thStyle}>Raw</th>
            </tr>
          </thead>
          <tbody>
            {rows.map((row) => (
              <tr key={row.id} style={{ background: '#fff' }}>
                <td style={tdStyle}>
                  <span style={tagStyle(typeFor(row.resource_tag))}>{row.resource_tag}</span>
                </td>
                <td style={tdStyle}>{row.time_generated}</td>
                <td style={tdStyle}>{row.detail ?? '—'}</td>
                <td style={tdStyle}>
                  <details>
                    <summary style={{ cursor: 'pointer', color: '#1F4E79' }}>view</summary>
                    <pre style={preStyle}>{formatJson(row.raw_json)}</pre>
                  </details>
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>

      {rows.length === 0 && !error && <p style={{ color: '#57606a' }}>No raw rows yet -- click "Pull + refresh".</p>}
    </div>
  )
}

const buttonStyle = {
  padding: '8px 16px',
  cursor: 'pointer',
  background: '#1F4E79',
  color: 'white',
  border: 'none',
  borderRadius: 6,
}
const selectStyle = { padding: '7px 10px', borderRadius: 6, border: '1px solid #d0d7de' }
const thStyle = { textAlign: 'left', borderBottom: '2px solid #d0d7de', padding: '6px 10px', whiteSpace: 'nowrap' }
const tdStyle = { borderBottom: '1px solid #eaeef2', padding: '6px 10px', verticalAlign: 'top' }
const preStyle = { background: '#f6f8fa', padding: '8px', borderRadius: 6, fontSize: 12, maxWidth: 400, overflowX: 'auto' }
