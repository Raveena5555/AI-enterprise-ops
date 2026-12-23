import os
import json
import logging
from datetime import date
from openai import OpenAI

logger = logging.getLogger(__name__)

client = OpenAI(api_key=os.getenv("OPENAI_API_KEY", "sk-your-key-here"))

PLANNER_SYSTEM_PROMPT = """You are a Planner Agent for an AI Enterprise Operations platform.
Your job is to analyze a user's query and decide which specialized agents to invoke.

Available agents:
- jira_agent: Fetches production incident tickets, filtered by "filters" below
- knowledge_agent: Searches internal documentation, runbooks, and post-mortems
- analytics_agent: Analyzes ticket data, generates root cause summaries and trend analysis
- reporting_agent: Creates formatted Jira-style reports and summaries

Respond ONLY with a JSON object in this exact format:
{
  "task_summary": "brief description of what the user wants",
  "agents_needed": ["agent1", "agent2"],
  "instructions": {
    "jira_agent": "specific instruction for this agent or null",
    "knowledge_agent": "specific instruction or null",
    "analytics_agent": "specific instruction or null",
    "reporting_agent": "specific instruction or null"
  },
  "priority_order": ["agent1", "agent2"],
  "filters": {
    "days": 7,
    "severity": null,
    "service": null,
    "status": null
  }
}

How to fill "filters" (they decide which tickets jira_agent fetches):
- days: how many days back from today to look. Default 7 ("last week", "this week").
  Examples: "yesterday" = 1, "last month" = 30, "this quarter" = 90, "this year" = 365. Max 365.
- severity: a list of severities the user asked about, or null for all.
- service: a list of service names the user asked about, written exactly as in the
  known services list (e.g. "payments" -> "payment-service"), or null for all.
- status: a list of statuses the user asked about, or null for all. "open", "still open",
  "unresolved", "active" and "ongoing" all mean ["OPEN", "IN_PROGRESS"];
  "resolved", "fixed" and "closed" mean ["RESOLVED"].
Only set a filter when the user's question asks for it."""


def plan_query(user_query: str, options: dict = None) -> dict:
    """Decide which agents to run, and with which ticket filters.

    options: {"services": [...], "severities": [...], "statuses": [...]} that
    exist in the database, so the AI can map "payments" to "payment-service".
    """
    options = options or {}
    known = (
        f"\n\nToday's date: {date.today().isoformat()}"
        f"\nKnown services: {', '.join(options.get('services') or []) or 'none yet'}"
        f"\nKnown severities: {', '.join(options.get('severities') or [])}"
        f"\nKnown statuses: {', '.join(options.get('statuses') or [])}"
    )
    try:
        response = client.chat.completions.create(
            model="gpt-4o",
            messages=[
                {"role": "system", "content": PLANNER_SYSTEM_PROMPT + known},
                {"role": "user", "content": user_query}
            ],
            temperature=0,
            response_format={"type": "json_object"}
        )
        plan = json.loads(response.choices[0].message.content)
        # In plain English "open" means "not resolved yet", which includes
        # IN_PROGRESS. The model sometimes returns only OPEN, so widen it here.
        filters = plan.get("filters")
        if isinstance(filters, dict) and filters.get("status") in (["OPEN"], "OPEN"):
            filters["status"] = ["OPEN", "IN_PROGRESS"]
        return plan
    except Exception as e:
        # Fall back to a default plan, but say so: the UI shows this error.
        logger.exception("Planner Agent: OpenAI call failed, using default plan")
        return {
            "task_summary": user_query,
            "agents_needed": ["jira_agent", "analytics_agent", "reporting_agent"],
            "instructions": {
                "jira_agent": "Fetch all production incidents from the last 7 days",
                "knowledge_agent": None,
                "analytics_agent": "Analyze root causes and generate summary",
                "reporting_agent": "Create a comprehensive incident report"
            },
            "priority_order": ["jira_agent", "analytics_agent", "reporting_agent"],
            "filters": {"days": 7, "severity": None, "service": None, "status": None},
            "fallback": True,
            "error": f"Planner AI call failed, so a default plan was used: {e}",
        }
