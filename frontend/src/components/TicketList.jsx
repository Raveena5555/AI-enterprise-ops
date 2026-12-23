import React, { useState } from 'react'

function Ticket({ ticket }) {
  const [open, setOpen] = useState(false)

  return (
    <div className={`ticket-item ${open ? 'expanded' : ''}`} onClick={() => setOpen(!open)}>
      <div className="ticket-header">
        <span className="ticket-id">{ticket.ticket_id}</span>
        <span className={`badge ${ticket.severity}`}>{ticket.severity}</span>
        <span className={`badge ${ticket.status || ''}`}>{(ticket.status || 'UNKNOWN').replace('_', ' ')}</span>
        <span className="ticket-title">{ticket.title}</span>
        <span className="ticket-assignee">👤 {ticket.assignee}</span>
      </div>

      {open && (
        <div className="ticket-body">
          <div>
            <div className="field-label">Service</div>
            <p>{ticket.service}{ticket.environment ? ` · ${ticket.environment}` : ''}</p>
          </div>
          <div>
            <div className="field-label">Description</div>
            <p>{ticket.description}</p>
          </div>
          {ticket.root_cause && (
            <div>
              <div className="field-label">Root Cause</div>
              <p>{ticket.root_cause}</p>
            </div>
          )}
          {ticket.resolution && (
            <div>
              <div className="field-label">Resolution</div>
              <p>{ticket.resolution}</p>
            </div>
          )}
          <div>
            <div className="field-label">Tags</div>
            <div className="tags">
              {(ticket.tags || []).map(t => <span key={t} className="tag">{t}</span>)}
            </div>
          </div>
          <div>
            <div className="field-label">Created</div>
            <p>{ticket.created_at ? new Date(ticket.created_at).toLocaleString() : '—'}</p>
          </div>
        </div>
      )}
    </div>
  )
}

export default function TicketList({ tickets, loading }) {
  if (loading) return <div style={{ color: 'var(--text3)', fontSize: '0.85rem' }}>Loading tickets…</div>
  if (!tickets || tickets.length === 0) return <div style={{ color: 'var(--text3)', fontSize: '0.85rem' }}>No tickets found.</div>

  return (
    <div className="ticket-list">
      {tickets.map(t => <Ticket key={t.ticket_id} ticket={t} />)}
    </div>
  )
}
