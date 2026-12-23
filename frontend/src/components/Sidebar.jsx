// import React from 'react'

// const RUN_STATUS_NOTE = {
//   completed_with_errors: ' · ⚠ with errors',
//   failed: ' · ✗ failed',
// }

// // services: [{ name, count }] counted from the real tickets (see App.jsx)
// export default function Sidebar({ runs = [], services = [] }) {
//   return (
//     <aside className="sidebar">
//       <div>
//         <div className="sidebar-section-title" style={{ marginBottom: 8 }}>Services (7d)</div>
//         {services.length === 0 && <div style={{ fontSize: '0.78rem', color: 'var(--text3)', padding: '4px' }}>No incidents in the last 7 days.</div>}
//         {services.map(s => (
//           <div key={s.name} className="sidebar-item">
//             <span className="svc">{s.name}</span>
//             <span className={`badge ${s.count >= 2 ? 'CRITICAL' : 'HIGH'}`}>{s.count}</span>
//           </div>
//         ))}
//       </div>

//       <div>
//         <div className="sidebar-section-title" style={{ marginBottom: 8 }}>Recent Agent Runs</div>
//         {runs.length === 0 && <div style={{ fontSize: '0.78rem', color: 'var(--text3)', padding: '4px' }}>No runs yet. Submit a query.</div>}
//         {runs.slice(0, 5).map(r => (
//           <div key={r.run_id} className="sidebar-item" style={{ flexDirection: 'column', alignItems: 'flex-start', gap: 3 }}>
//             <span style={{ fontSize: '0.78rem', color: 'var(--text)', overflow: 'hidden', textOverflow: 'ellipsis', whiteSpace: 'nowrap', width: '100%' }}>
//               {r.user_query?.substring(0, 38)}…
//             </span>
//             <span style={{ fontSize: '0.7rem', color: 'var(--text3)' }}>
//               {r.duration_seconds}s · {r.agents_used?.length ?? 0} agents{RUN_STATUS_NOTE[r.status] || ''}
//             </span>
//           </div>
//         ))}
//       </div>

//       <div style={{ marginTop: 'auto' }}>
//         <div style={{ background: 'var(--bg3)', border: '1px solid var(--border)', borderRadius: 8, padding: '10px 12px', fontSize: '0.75rem', color: 'var(--text3)' }}>
//           <div style={{ color: 'var(--text2)', fontWeight: 600, marginBottom: 4 }}>Stack</div>
//           <div>React + Vite</div>
//           <div>FastAPI + SQLAlchemy</div>
//           <div>OpenAI GPT-4o</div>
//           <div>SQLite / PostgreSQL</div>
//         </div>
//       </div>
//     </aside>
//   )
// }









import React from 'react'

const RUN_STATUS_NOTE = {
  completed_with_errors: ' · ⚠ with errors',
  failed: ' · ✗ failed',
}

// services: [{ name, count }] counted from the real tickets (see App.jsx)
export default function Sidebar({ runs = [], services = [] }) {
  return (
    <aside className="sidebar">
      <div>
        <div className="sidebar-section-title" style={{ marginBottom: 8 }}>
          Services (7d)
        </div>

        {services.length === 0 && (
          <div style={{ fontSize: '0.78rem', color: 'var(--text3)', padding: '4px' }}>
            No incidents in the last 7 days.
          </div>
        )}

        {services.map(s => (
          <div key={s.name} className="sidebar-item">
            <span className="svc">{s.name}</span>
            <span className={`badge ${s.count >= 2 ? 'CRITICAL' : 'HIGH'}`}>
              {s.count}
            </span>
          </div>
        ))}
      </div>

      <div>
        <div className="sidebar-section-title" style={{ marginBottom: 8 }}>
          Recent Agent Runs
        </div>

        {runs.length === 0 && (
          <div style={{ fontSize: '0.78rem', color: 'var(--text3)', padding: '4px' }}>
            No runs yet. Submit a query.
          </div>
        )}

        {runs.slice(0, 5).map(r => (
          <div
            key={r.run_id}
            className="sidebar-item"
            style={{
              flexDirection: 'column',
              alignItems: 'flex-start',
              gap: 3
            }}
          >
            <span
              style={{
                fontSize: '0.78rem',
                color: 'var(--text)',
                overflow: 'hidden',
                textOverflow: 'ellipsis',
                whiteSpace: 'nowrap',
                width: '100%'
              }}
            >
              {r.user_query?.substring(0, 38)}…
            </span>

            <span style={{ fontSize: '0.7rem', color: 'var(--text3)' }}>
              {r.duration_seconds}s · {r.agents_used?.length ?? 0} agents
              {RUN_STATUS_NOTE[r.status] || ''}
            </span>
          </div>
        ))}
      </div>
    </aside>
  )
}


