// api.js - the ONLY place that knows the backend's base URL and endpoint shapes.
// Components should call these functions, never fetch() directly, so a backend
// URL or route change only has to happen in one place.

const API_BASE = 'http://127.0.0.1:8000'

async function getJSON(path) {
  const res = await fetch(`${API_BASE}${path}`)
  if (!res.ok) throw new Error(`GET ${path} failed: ${res.status}`)
  return res.json()
}

async function postJSON(path) {
  const res = await fetch(`${API_BASE}${path}`, { method: 'POST' })
  if (!res.ok) throw new Error(`POST ${path} failed: ${res.status}`)
  return res.json()
}

export const api = {
  getStatus: () => getJSON('/status'),
  refreshStatus: () => postJSON('/refresh-status'),
  getStatusDev: () => getJSON('/status-dev'),
  refreshStatusDev: () => postJSON('/refresh-status-dev'),
  getRawLogs: (limit = 50, resource = null) =>
    getJSON(`/raw-logs?limit=${limit}${resource ? `&resource=${encodeURIComponent(resource)}` : ''}`),
  pull: () => postJSON('/pull'),
  getProcessed: (limit = 50) => getJSON(`/processed?limit=${limit}`),
  process: () => postJSON('/process'),
  getCatalog: () => getJSON('/catalog'),
  resetAll: () => postJSON('/reset'),
}
