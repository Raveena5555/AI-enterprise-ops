const BASE_URL = '/api'

export async function fetchStats() {
  const res = await fetch(`${BASE_URL}/tickets/stats`)
  if (!res.ok) throw new Error('Failed to fetch stats')
  return res.json()
}

// filters: { days, severity, service, status } — empty values mean "all"
export async function fetchTickets(filters = {}) {
  const params = new URLSearchParams({ days: filters.days || 7 })
  for (const key of ['severity', 'service', 'status']) {
    if (filters[key]) params.set(key, filters[key])
  }
  const res = await fetch(`${BASE_URL}/tickets?${params}`)
  if (!res.ok) throw new Error('Failed to fetch tickets')
  return res.json()
}

export async function fetchTicketOptions() {
  const res = await fetch(`${BASE_URL}/tickets/options`)
  if (!res.ok) throw new Error('Failed to fetch filter options')
  return res.json()
}

export async function fetchJiraStatus() {
  const res = await fetch(`${BASE_URL}/jira/status`)
  if (!res.ok) throw new Error('Failed to fetch Jira status')
  return res.json()
}

export async function syncJira() {
  const res = await fetch(`${BASE_URL}/jira/sync`, { method: 'POST' })
  const body = await res.json().catch(() => ({}))
  if (!res.ok) throw new Error(body.detail || `Jira sync failed (HTTP ${res.status})`)
  return body
}

export async function fetchReports() {
  const res = await fetch(`${BASE_URL}/reports`)
  if (!res.ok) throw new Error('Failed to fetch reports')
  return res.json()
}

export async function fetchRuns() {
  const res = await fetch(`${BASE_URL}/runs`)
  if (!res.ok) throw new Error('Failed to fetch runs')
  return res.json()
}

export async function postQuery(query) {
  const res = await fetch(`${BASE_URL}/query`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ query })
  })
  if (!res.ok) {
    // The body may not be JSON (e.g. the backend is down and the proxy answers).
    const err = await res.json().catch(() => ({}))
    throw new Error(err.detail || `Query failed (HTTP ${res.status})`)
  }
  return res.json()
}

export async function checkHealth() {
  try {
    const res = await fetch(`${BASE_URL}/health`)
    return res.json()
  } catch {
    return { status: 'unreachable' }
  }
}
