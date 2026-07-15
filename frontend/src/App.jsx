import { useState } from 'react'
import StatusView from './components/StatusView'
import StatusDevView from './components/StatusDevView'
import RawLogsView from './components/RawLogsView'
import ProcessedView from './components/ProcessedView'
import CatalogView from './components/CatalogView'
import { api } from './api'

const TABS = [
  { key: 'status', label: 'Status', component: StatusView },
  { key: 'status-dev', label: 'Status (dev)', component: StatusDevView },
  { key: 'raw', label: 'Ingested Data (raw)', component: RawLogsView },
  { key: 'processed', label: 'Cleaned Data (processed)', component: ProcessedView },
  { key: 'catalog', label: 'Data Catalog', component: CatalogView },
]

export default function App() {
  const [active, setActive] = useState('status')
  const [resetting, setResetting] = useState(false)
  const ActiveComponent = TABS.find((t) => t.key === active).component

  async function handleReset() {
    const confirmed = window.confirm(
      'Clear ALL ingested, processed, and status data, and start fresh? This cannot be undone.'
    )
    if (!confirmed) return
    setResetting(true)
    try {
      await api.resetAll()
      window.location.reload()
    } catch (e) {
      alert('Reset failed. Is uvicorn running on port 8000?')
      setResetting(false)
    }
  }

  return (
    <div style={{ fontFamily: 'Arial, sans-serif', padding: '2rem', maxWidth: 1000, margin: '0 auto' }}>
      <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'baseline', flexWrap: 'wrap' }}>
        <h1 style={{ marginBottom: 4 }}>DIAB PaaS Sandbox Cockpit</h1>
        <button onClick={handleReset} disabled={resetting} style={resetButtonStyle}>
          {resetting ? 'Resetting...' : 'Reset all data'}
        </button>
      </div>

      <div style={{ display: 'flex', gap: 8, marginBottom: '1.5rem', borderBottom: '1px solid #d0d7de', flexWrap: 'wrap' }}>
        {TABS.map((tab) => (
          <button
            key={tab.key}
            onClick={() => setActive(tab.key)}
            style={{
              padding: '10px 16px',
              border: 'none',
              background: 'none',
              cursor: 'pointer',
              fontSize: 14,
              fontWeight: active === tab.key ? 700 : 400,
              borderBottom: active === tab.key ? '3px solid #1F4E79' : '3px solid transparent',
            }}
          >
            {tab.label}
          </button>
        ))}
      </div>

      <ActiveComponent />
    </div>
  )
}

const resetButtonStyle = {
  padding: '6px 14px',
  cursor: 'pointer',
  background: '#fff',
  color: '#cf222e',
  border: '1px solid #cf222e',
  borderRadius: 6,
  fontSize: 13,
}
