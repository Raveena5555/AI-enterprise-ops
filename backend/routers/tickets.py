from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session
from models.database import get_db, Ticket
from data.ticket_query import get_filter_options, normalize_filters, query_tickets, ticket_to_dict
from datetime import datetime, timedelta

router = APIRouter()


@router.get("/tickets")
def get_tickets(
    days: int = Query(7, description="Number of days to look back (max 365)"),
    severity: str = Query(None, description="Severity, or several separated by commas"),
    service: str = Query(None, description="Service, or several separated by commas"),
    status: str = Query(None, description="Status, or several separated by commas"),
    db: Session = Depends(get_db)
):
    filters = normalize_filters(
        {"days": days, "severity": severity, "service": service, "status": status},
        get_filter_options(db),
    )
    return [ticket_to_dict(t) for t in query_tickets(db, filters)]


@router.get("/tickets/options")
def get_ticket_options(db: Session = Depends(get_db)):
    """Services, severities and statuses that exist, for the filter dropdowns."""
    return get_filter_options(db)


@router.get("/tickets/stats")
def get_ticket_stats(db: Session = Depends(get_db)):
    cutoff = datetime.utcnow() - timedelta(days=7)
    tickets = db.query(Ticket).filter(Ticket.created_at >= cutoff).all()
    total = len(tickets)
    critical = sum(1 for t in tickets if t.severity == "CRITICAL")
    high = sum(1 for t in tickets if t.severity == "HIGH")
    open_t = sum(1 for t in tickets if t.status in ["OPEN", "IN_PROGRESS"])
    resolved = sum(1 for t in tickets if t.status == "RESOLVED")
    return {
        "total": total,
        "critical": critical,
        "high": high,
        "open": open_t,
        "resolved": resolved,
        "services_affected": len(set(t.service for t in tickets))
    }
