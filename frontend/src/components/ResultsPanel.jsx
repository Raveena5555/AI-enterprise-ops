import React from 'react'

function JiraPanel({ data }) {
  if (!data) return <div style={{ color: 'var(--text3)' }}>No data</div>
  const { total_count, severity_breakdown, service_breakdown, date_range } = data
  return (
    <div>
      <p><span className="highlight">{total_count}</span> incidents — {date_range}</p>
      <h4>By Severity</h4>
      {Object.entries(severity_breakdown || {}).map(([sev, cnt]) => (
        <div key={sev} className="rc-category">
          <span className={`badge ${sev}`}>{sev}</span>
          <span className="count">{cnt}</span>
        </div>
      ))}
      <h4>By Service</h4>
      {Object.entries(service_breakdown || {}).slice(0, 5).map(([svc, cnt]) => (
        <div key={svc} className="rc-category">
          <span style={{ fontFamily: 'monospace', fontSize: '0.8rem' }}>{svc}</span>
          <span className="count">{cnt}</span>
        </div>
      ))}
    </div>
  )
}

function KnowledgePanel({ data }) {
  if (!data) return <div style={{ color: 'var(--text3)' }}>No data</div>
  return (
    <div>
      <p><span className="highlight">{data.documents_found}</span> relevant documents found</p>
      {(data.documents || []).map(doc => (
        <div key={doc.id} style={{ marginTop: 10, paddingTop: 10, borderTop: '1px solid var(--border)' }}>
          <div style={{ fontWeight: 600, fontSize: '0.82rem', color: 'var(--text)', marginBottom: 4 }}>{doc.title}</div>
          <div style={{ fontSize: '0.78rem', color: 'var(--text3)', marginBottom: 4 }}>
            <span className="badge agent">{doc.category}</span> · {doc.service}
          </div>
          <p style={{ fontSize: '0.8rem' }}>{doc.content.substring(0, 180)}…</p>
        </div>
      ))}
    </div>
  )
}

function AnalyticsPanel({ data }) {
  if (!data) return <div style={{ color: 'var(--text3)' }}>No data</div>
  const analysis = data.ai_analysis || {}
  return (
    <div>
      <div style={{ display: 'flex', gap: 10, marginBottom: 12, flexWrap: 'wrap' }}>
        <div style={{ background: 'var(--bg3)', borderRadius: 6, padding: '6px 12px', textAlign: 'center' }}>
          <div style={{ fontSize: '1.4rem', fontWeight: 700, color: 'var(--red)' }}>{data.critical_incidents}</div>
          <div style={{ fontSize: '0.7rem', color: 'var(--text3)' }}>CRITICAL</div>
        </div>
        <div style={{ background: 'var(--bg3)', borderRadius: 6, padding: '6px 12px', textAlign: 'center' }}>
          <div style={{ fontSize: '1.4rem', fontWeight: 700, color: 'var(--orange)' }}>{data.open_incidents}</div>
          <div style={{ fontSize: '0.7rem', color: 'var(--text3)' }}>OPEN</div>
        </div>
      </div>
      {(analysis.root_cause_categories || []).map((rc, i) => (
        <div key={i} className="rc-category">
          <span>{typeof rc === 'object' ? rc.category : rc}</span>
          <span className="count">{typeof rc === 'object' ? rc.count : '—'}</span>
        </div>
      ))}
      {analysis.risk_assessment && (
        <div style={{ marginTop: 10, padding: 10, background: 'var(--amber-dim)', border: '1px solid var(--amber)', borderRadius: 6, fontSize: '0.8rem', color: 'var(--amber)' }}>
          ⚠️ {analysis.risk_assessment}
        </div>
      )}
    </div>
  )
}

function ReportPanel({ data }) {
  if (!data) return <div style={{ color: 'var(--text3)' }}>No data</div>
  const content = data.report_content || {}
  return (
    <div>
      <div style={{ fontSize: '0.7rem', color: 'var(--text3)', marginBottom: 10, fontFamily: 'monospace' }}>
        {data.report_id} · {data.generated_at ? new Date(data.generated_at).toLocaleString() : ''}
      </div>

      <div className="report-section">
        <h4>📋 Executive Summary</h4>
        <p>{content.executive_summary}</p>
      </div>

      {(content.key_findings || []).length > 0 && (
        <div className="report-section">
          <h4>🔍 Key Findings</h4>
          <ul style={{ paddingLeft: 16 }}>
            {content.key_findings.map((f, i) => <li key={i} style={{ marginBottom: 3 }}>{f}</li>)}
          </ul>
        </div>
      )}

      <div className="report-section">
        <h4>🔬 Root Cause Analysis</h4>
        <p>{content.root_cause_analysis}</p>
      </div>

      <div className="report-section">
        <h4>💡 Recommendations</h4>
        {(content.recommendations || []).map((r, i) => (
          <div key={i} className="recommendation">{r}</div>
        ))}
      </div>
    </div>
  )
}

export default function ResultsPanel({ results }) {
  if (!results) return null

  const panels = [
    { key: 'jira_agent', icon: '🎫', label: 'Jira Agent — Tickets', Component: JiraPanel, dataKey: 'data' },
    { key: 'knowledge_agent', icon: '📚', label: 'Knowledge Agent — Docs', Component: KnowledgePanel, dataKey: 'data' },
    { key: 'analytics_agent', icon: '📊', label: 'Analytics Agent — Root Cause', Component: AnalyticsPanel, dataKey: 'data' },
    { key: 'reporting_agent', icon: '📝', label: 'Reporting Agent — Report', Component: ReportPanel, dataKey: 'data' },
  ].filter(p => results[p.key])

  if (panels.length === 0) return null

  return (
    <div className="results-grid">
      {panels.map(({ key, icon, label, Component, dataKey }) => {
        const result = results[key]
        const ok = !result.status || result.status === 'success'
        const data = result[dataKey]
        return (
          <div key={key} className="result-panel">
            <div className="result-panel-header">
              <span className="icon">{icon}</span>
              <span>{label}</span>
            </div>
            <div className="result-panel-body">
              {!ok && (
                <div className="warning-box">
                  ⚠️ {result.error || `This agent finished with status "${result.status}".`}
                </div>
              )}
              {(ok || data) && <Component data={data} />}
            </div>
          </div>
        )
      })}
    </div>
  )
}
