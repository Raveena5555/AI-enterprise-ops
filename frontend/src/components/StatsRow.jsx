import React from 'react'

export default function StatsRow({ stats, loading }) {
  if (loading) return (
    <div className="stats-row">
      {[...Array(5)].map((_, i) => (
        <div key={i} className="stat-card" style={{ opacity: 0.4 }}>
          <div className="label">Loading…</div>
          <div className="value">—</div>
        </div>
      ))}
    </div>
  )

  if (!stats) return null

  return (
    <div className="stats-row">
      <div className="stat-card total">
        <div className="label">Total Incidents</div>
        <div className="value">{stats.total}</div>
        <div className="sub">Last 7 days</div>
      </div>
      <div className="stat-card critical">
        <div className="label">Critical</div>
        <div className="value">{stats.critical}</div>
        <div className="sub">Severity P1</div>
      </div>
      <div className="stat-card high">
        <div className="label">High</div>
        <div className="value">{stats.high}</div>
        <div className="sub">Severity P2</div>
      </div>
      <div className="stat-card open">
        <div className="label">Open / Active</div>
        <div className="value">{stats.open}</div>
        <div className="sub">Need attention</div>
      </div>
      <div className="stat-card services">
        <div className="label">Services Hit</div>
        <div className="value">{stats.services_affected}</div>
        <div className="sub">Distinct services</div>
      </div>
    </div>
  )
}
