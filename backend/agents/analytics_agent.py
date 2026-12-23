import os
import json
import logging
from openai import OpenAI
from collections import Counter

logger = logging.getLogger(__name__)

client = OpenAI(api_key=os.getenv("OPENAI_API_KEY", "sk-your-key-here"))

ANALYTICS_SYSTEM_PROMPT = """You are an expert Site Reliability Engineer performing root cause analysis.
Analyze the provided production incident tickets. Where a ticket has no recorded
root cause (often the case for open incidents), infer the likely cause from its
description and say it is inferred.

Be concise, technical, and specific. Respond ONLY with a JSON object with exactly these keys:
{
  "root_cause_categories": [{"category": "short name", "count": 2, "examples": ["INC-1001"]}],
  "most_affected_services": [{"service": "name", "count": 2}],
  "patterns": ["key pattern or trend", "..."],
  "risk_assessment": "one paragraph on the risk from open incidents",
  "recommendations": ["actionable recommendation 1", "2", "3"]
}"""

# How many tickets (most severe first) and how much text per ticket to send to the AI.
MAX_TICKETS_FOR_AI = 60
MAX_TEXT_CHARS = 400
SEVERITY_RANK = {"CRITICAL": 0, "HIGH": 1, "MEDIUM": 2, "LOW": 3}


def _clip(text):
    text = (text or "").strip()
    return text if len(text) <= MAX_TEXT_CHARS else text[:MAX_TEXT_CHARS] + "…"


def _normalize_analysis(raw: dict) -> dict:
    """Make sure the keys the UI and the Reporting Agent read are always present."""
    def as_list(v):
        return v if isinstance(v, list) else ([v] if v else [])
    return {
        "root_cause_categories": [c for c in as_list(raw.get("root_cause_categories")) if isinstance(c, (dict, str))],
        "most_affected_services": as_list(raw.get("most_affected_services")),
        "patterns": [str(p) for p in as_list(raw.get("patterns"))],
        "risk_assessment": str(raw.get("risk_assessment") or ""),
        "recommendations": [str(r) for r in as_list(raw.get("recommendations"))],
    }


def run(db=None, instruction: str = None, tickets_data: dict = None) -> dict:
    """Analyze tickets and generate root cause summary using GPT-4o."""
    
    if not tickets_data or not tickets_data.get("tickets"):
        return {
            "agent": "analytics_agent",
            "status": "error",
            "error": "No tickets to analyze in the selected time range.",
            "data": None,
        }

    tickets = tickets_data["tickets"]
    
    # Basic stats without LLM
    severities = [t["severity"] for t in tickets]
    services = [t["service"] for t in tickets]
    statuses = [t["status"] for t in tickets]
    tags_flat = [tag for t in tickets for tag in (t.get("tags") or [])]

    severity_counts = dict(Counter(severities))
    service_counts = dict(Counter(services))
    status_counts = dict(Counter(statuses))
    common_tags = dict(Counter(tags_flat).most_common(8))

    open_incidents = [t for t in tickets if t["status"] in ["OPEN", "IN_PROGRESS"]]
    critical_incidents = [t for t in tickets if t["severity"] == "CRITICAL"]

    # LLM-powered root cause analysis. Send the full ticket text (clipped), most
    # severe first, so open tickets without a recorded root cause can be analyzed too.
    for_ai = sorted(tickets, key=lambda t: SEVERITY_RANK.get(t["severity"], 9))[:MAX_TICKETS_FOR_AI]
    ticket_summary_for_llm = json.dumps([
        {
            "id": t["ticket_id"],
            "title": t["title"],
            "severity": t["severity"],
            "status": t["status"],
            "service": t["service"],
            "description": _clip(t.get("description")),
            "root_cause": _clip(t.get("root_cause")) or "Not recorded",
            "resolution": _clip(t.get("resolution")) or None,
            "tags": t.get("tags", [])
        }
        for t in for_ai
    ], indent=2)
    period = tickets_data.get("date_range") or "the selected period"
    note = f" (the {len(for_ai)} most severe are listed)" if len(for_ai) < len(tickets) else ""

    ai_analysis = {}
    ai_error = None
    try:
        response = client.chat.completions.create(
            model="gpt-4o",
            messages=[
                {"role": "system", "content": ANALYTICS_SYSTEM_PROMPT},
                {"role": "user", "content": f"Analyze these {len(tickets)} production incidents from {period}{note}:\n{ticket_summary_for_llm}"}
            ],
            temperature=0.2,
            response_format={"type": "json_object"},
            max_tokens=1200
        )
        ai_analysis = _normalize_analysis(json.loads(response.choices[0].message.content))
    except Exception as e:
        # No made-up analysis: the counts below are still real, the AI part is missing.
        logger.exception("Analytics Agent: OpenAI call failed")
        ai_error = f"AI root-cause analysis failed; only the ticket counts are shown. ({e})"

    result = {
        "agent": "analytics_agent",
        "status": "partial" if ai_error else "success",
        "data": {
            "total_incidents": len(tickets),
            "open_incidents": len(open_incidents),
            "critical_incidents": len(critical_incidents),
            "severity_breakdown": severity_counts,
            "service_breakdown": service_counts,
            "status_breakdown": status_counts,
            "common_tags": common_tags,
            "ai_analysis": ai_analysis,
            "open_incident_ids": [t["ticket_id"] for t in open_incidents],
        }
    }
    if ai_error:
        result["error"] = ai_error
    return result
