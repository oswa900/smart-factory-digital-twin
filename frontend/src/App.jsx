import { useEffect, useState } from 'react'

export default function App() {
  const [dark, setDark] = useState(true)
  const [hours, setHours] = useState(8)
  const [cncSmed, setCncSmed] = useState(35)
  const [qaBoost, setQaBoost] = useState(25)
  const [data, setData] = useState(null)

  useEffect(() => {
    document.documentElement.setAttribute('data-theme', dark ? 'dark' : 'light')
  }, [dark])

  const runSimulation = async () => {
    const res = await fetch('/api/simulate', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({
        hours,
        cnc_changeover_reduction_pct: cncSmed,
        qa_automation_boost_pct: qaBoost,
      }),
    })
    if (res.ok) {
      setData(await res.json())
    }
  }

  useEffect(() => {
    runSimulation()
  }, [hours, cncSmed, qaBoost])

  const updateOrderStatus = async (orderId, newStatus) => {
    const res = await fetch(`/api/work-orders/${orderId}`, {
      method: 'PATCH',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ status: newStatus }),
    })
    if (res.ok && data) {
      setData({
        ...data,
        work_orders: data.work_orders.map((wo) =>
          wo.id === orderId ? { ...wo, status: newStatus } : wo
        ),
      })
    }
  }

  return (
    <div className="layout">
      <header className="topbar">
        <div>
          <h1>SMART FACTORY DIGITAL TWIN</h1>
          <p>4-Stage Automotive Line · What-If ROI Simulator · Work Order Engine</p>
        </div>
        <button className="btn" onClick={() => setDark(!dark)}>
          {dark ? 'Light Mode' : 'Dark Mode'}
        </button>
      </header>

      <section className="panel">
        <h2>What-If Digitalization Parameters</h2>
        <div className="controls">
          <div className="control">
            <label>Shift Duration: <strong>{hours} hrs</strong></label>
            <input type="range" min="4" max="12" value={hours} onChange={(e) => setHours(+e.target.value)} />
          </div>
          <div className="control">
            <label>CNC SMED Changeover Reduction: <strong>{cncSmed}%</strong></label>
            <input type="range" min="0" max="60" step="5" value={cncSmed} onChange={(e) => setCncSmed(+e.target.value)} />
          </div>
          <div className="control">
            <label>EOL Vision QA Automation: <strong>{qaBoost}%</strong></label>
            <input type="range" min="0" max="50" step="5" value={qaBoost} onChange={(e) => setQaBoost(+e.target.value)} />
          </div>
        </div>
      </section>

      {data && (
        <>
          <section className="grid-4">
            <div className="kpi-card">
              <div className="kpi-label">Baseline Throughput</div>
              <div className="kpi-value">{data.kpis.base_throughput.toLocaleString()} u</div>
              <div className="kpi-sub">{hours}h shift</div>
            </div>
            <div className="kpi-card">
              <div className="kpi-label">Digitalized Throughput</div>
              <div className="kpi-value">{data.kpis.improved_throughput.toLocaleString()} u</div>
              <div className="kpi-sub">+{data.kpis.delta_units_shift} u / shift</div>
            </div>
            <div className="kpi-card">
              <div className="kpi-label">Scrap Savings / Shift</div>
              <div className="kpi-value">${data.kpis.scrap_savings_shift_usd.toFixed(2)}</div>
              <div className="kpi-sub">USD</div>
            </div>
            <div className="kpi-card">
              <div className="kpi-label">Estimated Annual ROI</div>
              <div className="kpi-value">${data.kpis.total_annual_roi_usd.toLocaleString()}</div>
              <div className="kpi-sub">750 shifts / year</div>
            </div>
          </section>

          <section className="panel">
            <h2>Station Utilization & Bottleneck Detection</h2>
            {data.stations.map((s) => (
              <div className="bar-row" key={s.station_id}>
                <div className="bar-header">
                  <span><strong>{s.station_id}</strong> — {s.station_name}</span>
                  <span>
                    Base: {s.avg_util_base.toFixed(1)}% · Digitalized: {s.avg_util_imp.toFixed(1)}% · Max WIP: {s.max_wip} u
                  </span>
                </div>
                <div className="bar-track">
                  <div
                    className={`bar-fill ${s.avg_util_base >= 95 ? 'crit' : ''}`}
                    style={{ width: `${Math.min(100, s.avg_util_imp)}%` }}
                  />
                </div>
              </div>
            ))}
          </section>

          <section className="panel">
            <h2>Automated Work Orders (SQLite)</h2>
            <table>
              <thead>
                <tr>
                  <th>Station</th>
                  <th>Severity</th>
                  <th>Issue</th>
                  <th>Recommended Action</th>
                  <th>Status</th>
                </tr>
              </thead>
              <tbody>
                {data.work_orders.map((wo, idx) => (
                  <tr key={wo.id || idx}>
                    <td><strong>{wo.station_id}</strong></td>
                    <td>{wo.severity}</td>
                    <td>{wo.issue}</td>
                    <td>{wo.recommended_action}</td>
                    <td>
                      <select
                        value={wo.status}
                        onChange={(e) => updateOrderStatus(wo.id || idx + 1, e.target.value)}
                      >
                        <option value="OPEN">OPEN</option>
                        <option value="IN_PROGRESS">IN_PROGRESS</option>
                        <option value="CLOSED">CLOSED</option>
                      </select>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </section>
        </>
      )}
    </div>
  )
}
