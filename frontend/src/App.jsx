import { useEffect, useState } from 'react'

export default function App() {
  const [dark, setDark] = useState(true)
  const [hours, setHours] = useState(8)
  const [cncSmed, setCncSmed] = useState(35)
  const [qaBoost, setQaBoost] = useState(25)
  const [data, setData] = useState(null)
  const [scenarios, setScenarios] = useState([])
  const [scenarioName, setScenarioName] = useState('')

  const fetchScenarios = async () => {
    const res = await fetch('/api/scenarios')
    if (res.ok) setScenarios(await res.json())
  }

  useEffect(() => {
    fetchScenarios()
  }, [])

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

  const saveScenario = async () => {
    if (!data || !scenarioName.trim()) return
    const res = await fetch('/api/scenarios', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({
        name: scenarioName.trim(),
        hours,
        cnc_changeover_reduction_pct: cncSmed,
        qa_automation_boost_pct: qaBoost,
        improved_throughput: data.kpis.improved_throughput,
        total_annual_roi_usd: data.kpis.total_annual_roi_usd,
      }),
    })
    if (res.ok) {
      setScenarioName('')
      fetchScenarios()
    }
  }

  const exportWorkOrdersCSV = () => {
    if (!data?.work_orders?.length) return
    const headers = Object.keys(data.work_orders[0]).join(',')
    const rows = data.work_orders.map((r) => Object.values(r).map((v) => `"${v}"`).join(','))
    const blob = new Blob([[headers, ...rows].join('\n')], { type: 'text/csv;charset=utf-8;' })
    const url = URL.createObjectURL(blob)
    const a = document.createElement('a')
    a.href = url
    a.download = 'work_orders.csv'
    a.click()
    URL.revokeObjectURL(url)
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
          <div className="control" style={{ display: 'flex', alignItems: 'flex-end', gap: '8px' }}>
            <input
              type="text"
              placeholder="Scenario name..."
              value={scenarioName}
              onChange={(e) => setScenarioName(e.target.value)}
              style={{ flex: 1, padding: '8px 10px', borderRadius: '6px', border: '1px solid var(--border)', background: 'var(--bg)', color: 'var(--text)' }}
            />
            <button className="btn" onClick={saveScenario}>Save Scenario</button>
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

          {scenarios.length > 0 && (
            <section className="panel">
              <h2>Saved Scenarios Comparison</h2>
              <table>
                <thead>
                  <tr>
                    <th>Scenario</th>
                    <th>Shift (h)</th>
                    <th>CNC SMED</th>
                    <th>QA Boost</th>
                    <th>Throughput</th>
                    <th>Annual ROI (USD)</th>
                  </tr>
                </thead>
                <tbody>
                  {scenarios.map((sc) => (
                    <tr key={sc.id}>
                      <td><strong>{sc.name}</strong></td>
                      <td>{sc.hours}h</td>
                      <td>{sc.cnc_smed}%</td>
                      <td>{sc.qa_boost}%</td>
                      <td>{sc.improved_throughput.toLocaleString()} u</td>
                      <td>${sc.annual_roi_usd.toLocaleString()}</td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </section>
          )}

          <section className="panel">
            <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: '12px' }}>
              <h2 style={{ margin: 0 }}>Automated Work Orders (SQLite)</h2>
              <button className="btn" onClick={exportWorkOrdersCSV}>Export CSV</button>
            </div>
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

          {data.hourly && (
            <section className="panel">
              <h2>Hourly Telemetry Breakdown (Throughput & Energy)</h2>
              <table>
                <thead>
                  <tr>
                    <th>Hour</th>
                    <th>Good Units</th>
                    <th>Energy (kWh)</th>
                  </tr>
                </thead>
                <tbody>
                  {data.hourly.map((h) => (
                    <tr key={h.hour}>
                      <td><strong>H{h.hour}</strong></td>
                      <td>{h.good_units.toLocaleString()} u</td>
                      <td>{h.energy_kwh.toFixed(1)} kWh</td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </section>
          )}
        </>
      )}
    </div>
  )
}
