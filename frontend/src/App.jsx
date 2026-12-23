import React, { useState, useEffect, useCallback, useMemo } from 'react'
import StatsRow from './components/StatsRow.jsx'
import TicketList from './components/TicketList.jsx'
import AgentPipeline from './components/AgentPipeline.jsx'
import ResultsPanel from './components/ResultsPanel.jsx'
import Sidebar from './components/Sidebar.jsx'
import TicketFilters from './components/TicketFilters.jsx'
import Logo from './components/Logo.jsx'
import ThemeControls from './components/ThemeControls.jsx'
import { useTheme } from './utils/theme.js'
import {
  fetchStats, fetchTickets, fetchTicketOptions, fetchReports, fetchRuns, postQuery, checkHealth,
  fetchJiraStatus, syncJira,
} from './utils/api.js'

const PRESETS = [
  'Show all production issues from last week and summarize root causes',
  'Create a Jira incident report for critical services',
  'What are the most common root causes this week?',
  'Analyze payment-service incidents and recommend fixes',
  'Which incidents from the last 30 days are still open?',
]

const DEFAULT_TICKET_FILTERS = { days: 7, severity: '', service: '', status: '' }

const AGENT_SEQUENCE = ['planner', 'jira_agent', 'knowledge_agent', 'analytics_agent', 'reporting_agent']

export default function App() {
  const themeState = useTheme()
  const [tab, setTab] = useState('agent')
  const [query, setQuery] = useState('')
  const [loading, setLoading] = useState(false)
  const [results, setResults] = useState(null)
  const [runInfo, setRunInfo] = useState(null) // { status, errors } from the backend
  const [error, setError] = useState(null)
  const [agentsDone, setAgentsDone] = useState([])
  const [agentsNeeded, setAgentsNeeded] = useState(AGENT_SEQUENCE.slice(1))
  const [stats, setStats] = useState(null)
  const [statsLoading, setStatsLoading] = useState(true)
  const [recentTickets, setRecentTickets] = useState([]) // last 7 days, all — for the sidebar
  const [tickets, setTickets] = useState([])             // Tickets tab, with its filters
  const [ticketsLoading, setTicketsLoading] = useState(true)
  const [ticketFilters, setTicketFilters] = useState(DEFAULT_TICKET_FILTERS)
  const [ticketOptions, setTicketOptions] = useState(null)
  const [jira, setJira] = useState(null)
  const [syncing, setSyncing] = useState(false)
  const [syncError, setSyncError] = useState(null)
  const [reports, setReports] = useState([])
  const [runs, setRuns] = useState([])
  const [health, setHealth] = useState(null)

  // Incidents per service, counted from the real tickets for the sidebar.
  const serviceCounts = useMemo(() => {
    const counts = {}
    for (const t of recentTickets) counts[t.service] = (counts[t.service] || 0) + 1
    return Object.entries(counts)
      .map(([name, count]) => ({ name, count }))
      .sort((a, b) => b.count - a.count)
  }, [recentTickets])

  // Everything that depends on the ticket data (reloaded after a Jira sync).
  const loadTicketData = useCallback(() => {
    fetchStats().then(s => { setStats(s); setStatsLoading(false) }).catch(() => setStatsLoading(false))
    fetchTickets().then(setRecentTickets).catch(() => {})
    fetchTicketOptions().then(setTicketOptions).catch(() => {})
    fetchJiraStatus().then(setJira).catch(() => {})
    checkHealth().then(setHealth).catch(() => {})
  }, [])

  useEffect(() => {
    setStatsLoading(true)
    loadTicketData()
    fetchReports().then(setReports).catch(() => {})
    fetchRuns().then(setRuns).catch(() => {})
  }, [loadTicketData])

  // Tickets tab list: load when the tab is opened (a background Jira sync may
  // have brought in new issues) and whenever its filters change.
  useEffect(() => {
    if (tab !== 'tickets') return
    setTicketsLoading(true)
    fetchTickets(ticketFilters)
      .then(t => { setTickets(t); setTicketsLoading(false) })
      .catch(() => setTicketsLoading(false))
    fetchJiraStatus().then(setJira).catch(() => {})
  }, [ticketFilters, tab])

  const runJiraSync = async () => {
    setSyncing(true)
    setSyncError(null)
    try {
      await syncJira()
    } catch (e) {
      setSyncError(e.message)
    } finally {
      setSyncing(false)
      loadTicketData()
      fetchTickets(ticketFilters).then(setTickets).catch(() => {})
    }
  }

  const runQuery = useCallback(async (q) => {
    const queryText = q || query
    if (!queryText.trim()) return
    setLoading(true)
    setError(null)
    setResults(null)
    setRunInfo(null)
    setAgentsDone(['planner'])

    // Simulate progressive agent execution visually
    const animateAgents = async (agents) => {
      for (const agent of agents) {
        await new Promise(r => setTimeout(r, 400))
        setAgentsDone(prev => [...prev, agent])
      }
    }

    try {
      const plan = animateAgents(['jira_agent', 'knowledge_agent', 'analytics_agent', 'reporting_agent'])
      const data = await postQuery(queryText)
      await plan
      setResults(data.results)
      setRunInfo({ status: data.status, errors: data.errors || [] })
      setAgentsNeeded(data.agents_executed || AGENT_SEQUENCE.slice(1))

      // Refresh runs, stats and reports (a run may have saved a new report)
      fetchRuns().then(setRuns).catch(() => {})
      fetchStats().then(setStats).catch(() => {})
      fetchReports().then(setReports).catch(() => {})
    } catch (e) {
      setError(e.message)
      setAgentsDone([])
      fetchRuns().then(setRuns).catch(() => {}) // failed runs are recorded too
    } finally {
      setLoading(false)
    }
  }, [query])

  const handleKeyDown = (e) => {
    if (e.key === 'Enter' && (e.ctrlKey || e.metaKey)) runQuery()
  }

  return (
    <div className="app">
      {/* Top bar */}
      <header className="topbar">
        <div className="topbar-logo">
          <div className="dot"><Logo size={20} /></div>
          AI Enterprise Ops Agent
        </div>
        <nav className="topbar-nav">
          <button className={tab === 'agent' ? 'active' : ''} onClick={() => setTab('agent')}>Agent Console</button>
          <button className={tab === 'tickets' ? 'active' : ''} onClick={() => setTab('tickets')}>Tickets</button>
          <button className={tab === 'reports' ? 'active' : ''} onClick={() => setTab('reports')}>Reports</button>
        </nav>
        <ThemeControls {...themeState} />
        <div className="topbar-status">
          <div className={`status-dot`} style={{ background: health?.status === 'healthy' ? 'var(--green)' : 'var(--red)' }}></div>
          {health?.status === 'healthy' ? `API · ${health.tickets_in_db} tickets` : 'API connecting…'}
        </div>
      </header>

      <div className="main-content">
        <Sidebar runs={runs} services={serviceCounts} />

        <main className="page-area">
          {/* Stats always visible */}
          <StatsRow stats={stats} loading={statsLoading} />

          {/* AGENT CONSOLE */}
          {tab === 'agent' && (
            <>
              <div className="query-section">
                <div className="card-title">Multi-Agent Query</div>
                <div className="query-box">
                  <textarea
                    value={query}
                    onChange={e => setQuery(e.target.value)}
                    onKeyDown={handleKeyDown}
                    placeholder="Ask the AI ops agent anything… e.g. Show all production issues from last week and create a Jira report"
                    rows={3}
                  />
                  <div className="query-actions">
                    <button className="btn-primary" onClick={() => runQuery()} disabled={loading || !query.trim()}>
                      {loading ? <><div className="spinner"></div> Running agents…</> : <>▶ Run Agents</>}
                    </button>
                    <button className="btn-ghost" onClick={() => { setQuery(''); setResults(null); setRunInfo(null); setAgentsDone([]); setError(null) }}>Clear</button>
                    <span style={{ marginLeft: 'auto', fontSize: '0.72rem', color: 'var(--text3)' }}>Ctrl+Enter to run</span>
                  </div>
                </div>

                <div className="preset-queries">
                  {PRESETS.map((p, i) => (
                    <button key={i} className="preset" onClick={() => { setQuery(p); runQuery(p) }}>{p}</button>
                  ))}
                </div>
              </div>

              {(loading || agentsDone.length > 0) && (
                <div className="card" style={{ marginBottom: 16 }}>
                  <div className="card-title">Agent Pipeline</div>
                  <AgentPipeline agentsNeeded={agentsNeeded} agentsDone={agentsDone} running={loading} />
                  {loading && <div style={{ fontSize: '0.78rem', color: 'var(--text3)', marginTop: 6 }}>
                    Running {AGENT_SEQUENCE[agentsDone.length] || 'agents'}…
                  </div>}
                  {!loading && results && runInfo?.status === 'completed' && (
                    <div style={{ fontSize: '0.78rem', color: 'var(--green)', marginTop: 6 }}>✓ All agents completed</div>
                  )}
                  {!loading && results && runInfo && runInfo.status !== 'completed' && (
                    <div className="warning-box" style={{ marginTop: 8, marginBottom: 0 }}>
                      <div>⚠️ Finished with problems — see the warnings in the panels below.</div>
                      {runInfo.errors.filter(e => e.agent === 'planner').map((e, i) => (
                        <div key={i} style={{ marginTop: 4 }}>Planner: {e.error}</div>
                      ))}
                    </div>
                  )}
                </div>
              )}

              {error && <div className="error-box">⚠️ {error}</div>}

              {results && <ResultsPanel results={results} />}
            </>
          )}

          {/* TICKETS TAB */}
          {tab === 'tickets' && (
            <>
              <TicketFilters
                filters={ticketFilters}
                options={ticketOptions}
                onChange={setTicketFilters}
                count={tickets.length}
                jira={jira}
                syncing={syncing}
                onSync={runJiraSync}
              />
              {syncError && <div className="error-box" style={{ marginTop: 0, marginBottom: 16 }}>⚠️ {syncError}</div>}
              <TicketList tickets={tickets} loading={ticketsLoading} />
            </>
          )}

          {/* REPORTS TAB */}
          {tab === 'reports' && (
            <>
              <div className="card-title" style={{ marginBottom: 12 }}>Generated Reports</div>
              {reports.length === 0 ? (
                <div style={{ color: 'var(--text3)', fontSize: '0.85rem' }}>
                  No reports yet. Run the agent with a reporting query to generate one.
                </div>
              ) : (
                <div style={{ display: 'flex', flexDirection: 'column', gap: 12 }}>
                  {reports.map(r => (
                    <div key={r.report_id} className="card">
                      <div style={{ display: 'flex', gap: 10, alignItems: 'center', marginBottom: 8 }}>
                        <span style={{ fontFamily: 'monospace', fontSize: '0.78rem', color: 'var(--text3)' }}>{r.report_id}</span>
                        <span style={{ flex: 1, fontWeight: 600, fontSize: '0.9rem' }}>{r.title}</span>
                        <span style={{ fontSize: '0.75rem', color: 'var(--text3)' }}>
                          {r.generated_at ? new Date(r.generated_at).toLocaleString() : ''}
                        </span>
                      </div>
                      <p style={{ fontSize: '0.85rem', color: 'var(--text2)' }}>{r.summary}</p>
                      {(r.recommendations || []).length > 0 && (
                        <div style={{ marginTop: 10 }}>
                          <div className="card-title" style={{ marginBottom: 6 }}>Recommendations</div>
                          {r.recommendations.slice(0, 3).map((rec, i) => (
                            <div key={i} className="recommendation">{rec}</div>
                          ))}
                        </div>
                      )}
                    </div>
                  ))}
                </div>
              )}
            </>
          )}
        </main>
      </div>
    </div>
  )
}
