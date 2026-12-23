from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from pydantic import BaseModel
from models.database import get_db, AgentRun
from data.ticket_query import get_filter_options
from agents import planner_agent, jira_agent, knowledge_agent, analytics_agent, reporting_agent
import uuid
import json
import time
import logging
from datetime import datetime

router = APIRouter()
logger = logging.getLogger(__name__)


class QueryRequest(BaseModel):
    query: str


# A plain `def` (not `async def`): the agents make slow, blocking OpenAI and
# database calls. FastAPI runs plain functions in a worker thread, so other
# requests (tickets, stats, health) keep working while a query runs.
@router.post("/query")
def process_query(request: QueryRequest, db: Session = Depends(get_db)):
    """Main endpoint: receives user query and orchestrates all agents."""

    start_time = time.time()
    run_id = str(uuid.uuid4())
    results = {}
    agents_needed = []

    try:
        # Step 1: Planner Agent (told which services/severities/statuses exist)
        plan = planner_agent.plan_query(request.query, get_filter_options(db))
        results["planner"] = plan

        agents_needed = list(plan.get("agents_needed") or ["jira_agent", "analytics_agent", "reporting_agent"])
        instructions = plan.get("instructions") or {}

        # Analytics and Reporting work on the tickets the Jira Agent fetches,
        # so run it whenever either of them is in the plan.
        needs_tickets = {"analytics_agent", "reporting_agent"} & set(agents_needed)
        if needs_tickets and "jira_agent" not in agents_needed:
            agents_needed.insert(0, "jira_agent")

        # Step 2: Jira Agent (always run if in plan)
        jira_result = None
        if "jira_agent" in agents_needed:
            jira_result = jira_agent.run(
                db=db,
                instruction=instructions.get("jira_agent"),
                filters=plan.get("filters"),
            )
            results["jira_agent"] = jira_result

        # Step 3: Knowledge Agent
        if "knowledge_agent" in agents_needed:
            knowledge_result = knowledge_agent.run(
                db=db,
                instruction=instructions.get("knowledge_agent"),
                query_context=request.query
            )
            results["knowledge_agent"] = knowledge_result

        # Step 4: Analytics Agent
        analytics_result = None
        if "analytics_agent" in agents_needed:
            tickets_payload = jira_result.get("data") if jira_result else None
            analytics_result = analytics_agent.run(
                db=db,
                instruction=instructions.get("analytics_agent"),
                tickets_data=tickets_payload
            )
            results["analytics_agent"] = analytics_result

        # Step 5: Reporting Agent
        if "reporting_agent" in agents_needed:
            report_result = reporting_agent.run(
                db=db,
                instruction=instructions.get("reporting_agent"),
                tickets_data=jira_result.get("data") if jira_result else None,
                analytics_data=analytics_result.get("data") if analytics_result else None
            )
            results["reporting_agent"] = report_result

        duration = time.time() - start_time

        # Collect every problem so the UI can show it instead of a silent "success".
        errors = []
        if plan.get("fallback"):
            errors.append({"agent": "planner", "status": "fallback", "error": plan.get("error")})
        for name in agents_needed:
            res = results.get(name) or {}
            if res.get("status", "success") != "success":
                errors.append({"agent": name, "status": res.get("status"), "error": res.get("error")})
        status = "completed_with_errors" if errors else "completed"

        # Save agent run to DB
        agent_run = AgentRun(
            run_id=run_id,
            user_query=request.query,
            planner_output=plan,
            agents_used=agents_needed,
            final_response=json.dumps(results, default=str),
            duration_seconds=round(duration, 2),
            status=status,
            created_at=datetime.utcnow()
        )
        db.add(agent_run)
        db.commit()

        return {
            "run_id": run_id,
            "status": status,
            "errors": errors,
            "query": request.query,
            "plan": plan,
            "results": results,
            "duration_seconds": round(duration, 2),
            "agents_executed": agents_needed
        }

    except Exception as e:
        logger.exception("Agent run %s failed", run_id)
        _save_failed_run(db, run_id, request.query, results, agents_needed, start_time, e)
        raise HTTPException(status_code=500, detail=str(e))


def _save_failed_run(db, run_id, user_query, results, agents_needed, start_time, error):
    """Record a crashed run in the history too, so failures are not invisible."""
    try:
        db.rollback()
        db.add(AgentRun(
            run_id=run_id,
            user_query=user_query,
            planner_output=results.get("planner"),
            agents_used=agents_needed,
            final_response=json.dumps({"error": str(error), "results": results}, default=str),
            duration_seconds=round(time.time() - start_time, 2),
            status="failed",
            created_at=datetime.utcnow(),
        ))
        db.commit()
    except Exception:
        db.rollback()
        logger.exception("Could not save failed run %s", run_id)


@router.get("/runs")
def get_recent_runs(db: Session = Depends(get_db)):
    """Get recent agent run history."""
    runs = db.query(AgentRun).order_by(AgentRun.created_at.desc()).limit(10).all()
    return [
        {
            "run_id": r.run_id,
            "user_query": r.user_query,
            "agents_used": r.agents_used,
            "duration_seconds": r.duration_seconds,
            "status": r.status,
            "created_at": r.created_at.isoformat() if r.created_at else None,
        }
        for r in runs
    ]
