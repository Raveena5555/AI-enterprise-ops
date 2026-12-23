import React from 'react'

const DAY_CHOICES = [
  { value: 7, label: 'Last 7 days' },
  { value: 30, label: 'Last 30 days' },
  { value: 90, label: 'Last 90 days' },
  { value: 365, label: 'Last year' },
]

function Select({ value, onChange, children }) {
  return (
    <select className="filter-select" value={value} onChange={e => onChange(e.target.value)}>
      {children}
    </select>
  )
}

// Filter bar for the Tickets tab, plus the "Sync from Jira" button when Jira is set up.
export default function TicketFilters({ filters, options, onChange, count, jira, syncing, onSync }) {
  const set = (key) => (value) => onChange({ ...filters, [key]: value })
  const lastSync = jira?.last_sync

  return (
    <div className="filter-bar">
      <Select value={filters.days} onChange={v => set('days')(Number(v))}>
        {DAY_CHOICES.map(d => <option key={d.value} value={d.value}>{d.label}</option>)}
      </Select>
      <Select value={filters.severity} onChange={set('severity')}>
        <option value="">All severities</option>
        {(options?.severities || []).map(s => <option key={s} value={s}>{s}</option>)}
      </Select>
      <Select value={filters.service} onChange={set('service')}>
        <option value="">All services</option>
        {(options?.services || []).map(s => <option key={s} value={s}>{s}</option>)}
      </Select>
      <Select value={filters.status} onChange={set('status')}>
        <option value="">All statuses</option>
        {(options?.statuses || []).map(s => <option key={s} value={s}>{s.replace('_', ' ')}</option>)}
      </Select>
      <span className="filter-count">{count} incidents</span>

      {jira?.configured && (
        <span style={{ marginLeft: 'auto', display: 'flex', alignItems: 'center', gap: 8 }}>
          <span className="filter-count" title={lastSync?.error || ''}>
            {lastSync
              ? lastSync.ok
                ? `Jira synced ${new Date(lastSync.finished_at + 'Z').toLocaleTimeString()} · ${lastSync.fetched} issues`
                : '⚠️ Last Jira sync failed'
              : 'Jira not synced yet'}
          </span>
          <button className="btn-ghost" onClick={onSync} disabled={syncing}>
            {syncing ? 'Syncing…' : '⟳ Sync from Jira'}
          </button>
        </span>
      )}
    </div>
  )
}
