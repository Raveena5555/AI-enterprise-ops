from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from models.database import get_db
from data import jira_sync

router = APIRouter()


@router.get("/jira/status")
def get_jira_status():
    """Whether Jira is configured, and the result of the last sync."""
    return jira_sync.status()


@router.post("/jira/sync")
def run_jira_sync(db: Session = Depends(get_db)):
    """Sync from Jira now (the "Sync from Jira" button in the Tickets tab)."""
    if not jira_sync.is_configured():
        raise HTTPException(status_code=400, detail="Jira is not configured. Set JIRA_URL and the other JIRA_ settings in backend/.env.")
    result = jira_sync.sync(db)
    if not result.get("ok"):
        raise HTTPException(status_code=502, detail=result.get("error"))
    return result
