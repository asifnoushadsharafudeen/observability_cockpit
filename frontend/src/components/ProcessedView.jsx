import { useEffect, useState } from 'react'
import { api } from '../api'
import DataTable from './DataTable'

export default function ProcessedView() {
  const [rows, setRows] = useState([])
  const [loading, setLoading] = useState(false)
  const [error, setError] = useState(null)

  async function load() {
    try {
      const data = await api.getProcessed(50)
      setRows(data.rows || [])
      setError(null)
    } catch (e) {
      setError('Could not load processed data. Is uvicorn running on port 8000?')
    }
  }

  async function processThenLoad() {
    setLoading(true)
    try {
      await api.process()
      await load()
    } catch (e) {
      setError('Processing failed. Is uvicorn running on port 8000?')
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
        One row per resource -- a clean current summary, not a growing pile of raw
        counts. Re-running "processing" replaces each resource's row instead of
        adding to it, so this stays readable no matter how many times you run it.
      </p>
      <button onClick={processThenLoad} disabled={loading} style={buttonStyle}>
        {loading ? 'Processing...' : 'Run processing + refresh'}
      </button>
      {error && <p style={{ color: '#cf222e' }}>{error}</p>}
      <DataTable rows={rows} />
      {rows.length === 0 && !error && (
        <p style={{ color: '#57606a' }}>Nothing processed yet -- click "Run processing + refresh".</p>
      )}
    </div>
  )
}

const buttonStyle = {
  padding: '8px 16px',
  marginBottom: '1rem',
  cursor: 'pointer',
  background: '#1F4E79',
  color: 'white',
  border: 'none',
  borderRadius: 6,
}
