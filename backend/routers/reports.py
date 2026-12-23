from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session
from models.database import get_db, Report

router = APIRouter()


@router.get("/reports")
def get_reports(db: Session = Depends(get_db)):
    reports = db.query(Report).order_by(Report.generated_at.desc()).limit(10).all()
    return [
        {
            "report_id": r.report_id,
            "title": r.title,
            "summary": r.summary,
            "recommendations": r.recommendations or [],
            "ticket_ids": r.ticket_ids or [],
            "generated_at": r.generated_at.isoformat() if r.generated_at else None,
        }
        for r in reports
    ]
