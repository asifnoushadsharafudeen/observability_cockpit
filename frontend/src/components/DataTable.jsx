// Generic table -- columns are derived from the first row's keys, so both the
// raw logs view and the processed/KPI view can reuse this without duplicating
// table markup.

export default function DataTable({ rows }) {
  if (!rows || rows.length === 0) return null
  const columns = Object.keys(rows[0])

  return (
    <div style={{ overflowX: 'auto' }}>
      <table style={{ borderCollapse: 'collapse', width: '100%', fontSize: 13 }}>
        <thead>
          <tr>
            {columns.map((col) => (
              <th key={col} style={thStyle}>
                {col}
              </th>
            ))}
          </tr>
        </thead>
        <tbody>
          {rows.map((row, i) => (
            <tr key={row.id ?? i} style={{ background: i % 2 ? '#f6f8fa' : '#fff' }}>
              {columns.map((col) => (
                <td key={col} style={tdStyle}>
                  {String(row[col] ?? '')}
                </td>
              ))}
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  )
}

const thStyle = {
  textAlign: 'left',
  borderBottom: '2px solid #d0d7de',
  padding: '6px 10px',
  whiteSpace: 'nowrap',
}
const tdStyle = {
  borderBottom: '1px solid #eaeef2',
  padding: '6px 10px',
  whiteSpace: 'nowrap',
}
