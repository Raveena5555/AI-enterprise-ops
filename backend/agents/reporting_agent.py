import os
import json
import uuid
import logging
from datetime import datetime
from openai import OpenAI

logger = logging.getLogger(__name__)

client = OpenAI(api_key=os.getenv("OPENAI_API_KEY", "sk-your-key-here"))

REPORTING_SYSTEM_PROMPT = """You are a senior engineering manager writing an executive incident report.
Given ticket data and analysis, write a clear, professional summary.

Include:
1. Executive summary (2-3 sentences)
2. Key findings
3. Root cause analysis
4. Impact assessment
5. Recommendations

Use professional, clear language. Be specific with service names and ticket IDs.
Describe the period exactly as given in "period_and_filters". Format as JSON with keys:
executive_summary, key_findings (list), root_cause_analysis, impact_assessment, recommendations (list)"""


def run(db=None, instruction: str = None, tickets_data: dict = None, analytics_data: dict = None) -> dict:
    """Generate a formatted incident report."""

    tickets = (tickets_data or {}).get("tickets", [])
    analytics = (analytics_data or {}).get("ai_analysis", {})

    if not tickets:
        # Don't ask the AI to write (and then save) a report about nothing.
        return {
            "agent": "reporting_agent",
            "status": "skipped",
            "error": "No tickets in the selected time range, so no report was written.",
            "data": None,
        }

    report_id = f"RPT-{datetime.utcnow().strftime('%Y%m%d')}-{str(uuid.uuid4())[:6].upper()}"
    title = f"Production Incident Report — {datetime.utcnow().strftime('%B %d, %Y')}"

    # Build context for LLM
    context = {
        "period_and_filters": (tickets_data or {}).get("date_range", "Last 7 days"),
        "total_incidents": len(tickets),
        "open_incidents": (analytics_data or {}).get("open_incidents", 0),
        "critical_incidents": (analytics_data or {}).get("critical_incidents", 0),
        "services_affected": list((analytics_data or {}).get("service_breakdown", {}).keys()),
        "ticket_summaries": [
            {"id": t["ticket_id"], "title": t["title"], "severity": t["severity"], "service": t["service"]}
            for t in tickets[:10]
        ],
        "root_cause_analysis": analytics.get("root_cause_categories", []),
        "recommendations": analytics.get("recommendations", []),
    }

    report_content = {}
    try:
        response = client.chat.completions.create(
            model="gpt-4o",
            messages=[
                {"role": "system", "content": REPORTING_SYSTEM_PROMPT},
                {"role": "user", "content": f"Generate incident report for:\n{json.dumps(context, indent=2)}"}
            ],
            temperature=0.3,
            response_format={"type": "json_object"},
            max_tokens=1200
        )
        report_content = json.loads(response.choices[0].message.content)
    except Exception as e:
        # No pre-written report: it would show made-up numbers as if they were real.
        logger.exception("Reporting Agent: OpenAI call failed")
        return {
            "agent": "reporting_agent",
            "status": "error",
            "error": f"The AI could not write the report, so nothing was saved. ({e})",
            "data": None,
        }

    status, error = "success", None

    # Save report to DB if available
    if db:
        try:
            from models.database import Report
            report = Report(
                report_id=report_id,
                title=title,
                summary=report_content.get("executive_summary", ""),
                root_causes=analytics.get("root_cause_categories", []),
                recommendations=report_content.get("recommendations", []),
                ticket_ids=[t["ticket_id"] for t in tickets],
                generated_at=datetime.utcnow(),
            )
            db.add(report)
            db.commit()
        except Exception as e:
            db.rollback()
            logger.exception("Reporting Agent: saving report %s failed", report_id)
            status = "partial"
            error = f"The report was written but could not be saved to the Reports tab. ({e})"

    result = {
        "agent": "reporting_agent",
        "status": status,
        "data": {
            "report_id": report_id,
            "title": title,
            "generated_at": datetime.utcnow().isoformat(),
            "report_content": report_content,
            "tickets_included": len(tickets),
            "services_covered": list((analytics_data or {}).get("service_breakdown", {}).keys()),
        }
    }
    if error:
        result["error"] = error
    return result
