from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session
from models.database import get_db, Ticket, Report, AgentRun

router = APIRouter()


@router.get("/health")
def health_check(db: Session = Depends(get_db)):
    try:
        ticket_count = db.query(Ticket).count()
        report_count = db.query(Report).count()
        run_count = db.query(AgentRun).count()
        return {
            "status": "healthy",
            "database": "connected",
            "tickets_in_db": ticket_count,
            "reports_in_db": report_count,
            "agent_runs": run_count,
        }
    except Exception as e:
        return {"status": "unhealthy", "error": str(e)}
