"""Shared ticket filtering, used by the Jira Agent, the Tickets API and the Planner.

A filter set looks like:
    {"days": 30, "severity": ["CRITICAL"], "service": ["payment-service"], "status": None}
None (or an empty list) means "no filter" for that field.
"""
from datetime import datetime, timedelta

from sqlalchemy import func

from models.database import Ticket

SEVERITY_ORDER = ["CRITICAL", "HIGH", "MEDIUM", "LOW"]
STATUS_ORDER = ["OPEN", "IN_PROGRESS", "RESOLVED"]
DEFAULT_DAYS = 7
MAX_DAYS = 365


def get_filter_options(db) -> dict:
    """The services, severities and statuses that exist, for dropdowns and the Planner."""
    services = sorted(s for (s,) in db.query(Ticket.service).distinct() if s)
    severities = _ordered({s for (s,) in db.query(Ticket.severity).distinct() if s} | set(SEVERITY_ORDER), SEVERITY_ORDER)
    statuses = _ordered({s for (s,) in db.query(Ticket.status).distinct() if s} | set(STATUS_ORDER), STATUS_ORDER)
    return {"services": services, "severities": severities, "statuses": statuses}


def normalize_filters(raw, options: dict) -> dict:
    """Clean up filters coming from the AI Planner or the URL.

    Values are matched case-insensitively against what exists in the database.
    A service name that doesn't exist is kept, so the result honestly shows
    0 tickets for it instead of silently falling back to all services.
    """
    raw = raw if isinstance(raw, dict) else {}

    try:
        days = int(raw.get("days") or DEFAULT_DAYS)
    except (TypeError, ValueError):
        days = DEFAULT_DAYS
    days = max(1, min(days, MAX_DAYS))

    def pick(value, known, keep_unknown=False):
        if not value:
            return None
        values = value if isinstance(value, list) else str(value).split(",")
        by_key = {k.lower().replace(" ", "_"): k for k in known}
        out = []
        for v in values:
            v = str(v).strip()
            if not v:
                continue
            match = by_key.get(v.lower().replace(" ", "_"))
            if match:
                out.append(match)
            elif keep_unknown:
                out.append(v)
        return sorted(set(out), key=out.index) or None

    return {
        "days": days,
        "severity": pick(raw.get("severity"), options["severities"]),
        "service": pick(raw.get("service"), options["services"], keep_unknown=True),
        "status": pick(raw.get("status"), options["statuses"]),
    }


def query_tickets(db, filters: dict):
    cutoff = datetime.utcnow() - timedelta(days=filters["days"])
    q = db.query(Ticket).filter(Ticket.created_at >= cutoff)
    if filters.get("severity"):
        q = q.filter(Ticket.severity.in_(filters["severity"]))
    if filters.get("service"):
        q = q.filter(func.lower(Ticket.service).in_([s.lower() for s in filters["service"]]))
    if filters.get("status"):
        q = q.filter(Ticket.status.in_(filters["status"]))
    return q.order_by(Ticket.created_at.desc()).all()


def describe_filters(filters: dict) -> str:
    """Human-readable summary, e.g. 'Last 30 days · CRITICAL · payment-service'."""
    parts = [f"Last {filters['days']} days"]
    for key in ("severity", "service", "status"):
        if filters.get(key):
            parts.append(", ".join(v.replace("_", " ") for v in filters[key]))
    return " · ".join(parts)


def ticket_to_dict(t) -> dict:
    return {
        "ticket_id": t.ticket_id,
        "title": t.title,
        "description": t.description,
        "severity": t.severity,
        "status": t.status,
        "assignee": t.assignee,
        "service": t.service,
        "environment": t.environment,
        "root_cause": t.root_cause,
        "resolution": t.resolution,
        "tags": t.tags or [],
        "created_at": t.created_at.isoformat() if t.created_at else None,
        "resolved_at": t.resolved_at.isoformat() if t.resolved_at else None,
    }


def _ordered(values, preferred):
    return [v for v in preferred if v in values] + sorted(v for v in values if v not in preferred)
