from sqlalchemy.orm import Session

from data.ticket_query import (
    get_filter_options, normalize_filters, query_tickets, describe_filters, ticket_to_dict,
)


def run(db: Session, instruction: str = None, filters: dict = None) -> dict:
    """Fetch incident tickets matching the Planner's filters (days, severity, service, status)."""

    filters = normalize_filters(filters, get_filter_options(db))
    ticket_list = [ticket_to_dict(t) for t in query_tickets(db, filters)]

    severity_counts = {}
    service_counts = {}
    for t in ticket_list:
        sev = t["severity"]
        svc = t["service"]
        severity_counts[sev] = severity_counts.get(sev, 0) + 1
        service_counts[svc] = service_counts.get(svc, 0) + 1

    return {
        "agent": "jira_agent",
        "status": "success",
        "data": {
            "tickets": ticket_list,
            "total_count": len(ticket_list),
            "severity_breakdown": severity_counts,
            "service_breakdown": service_counts,
            "filters": filters,
            "date_range": describe_filters(filters),
        }
    }
