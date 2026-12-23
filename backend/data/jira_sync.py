"""Copy incident issues from a real Jira into the tickets table.

Every other part of the app (agents, Tickets tab, stats) reads the tickets
table, so once issues are synced they work everywhere without other changes.

Configure it in backend/.env (see .env.example), then either:
  - start the server: it syncs on startup and every JIRA_SYNC_MINUTES, or
  - click "Sync from Jira" in the Tickets tab, or
  - run it by hand from the backend folder:  python -m data.jira_sync
"""
import asyncio
import logging
import os
import re
import threading
from datetime import datetime, timezone

import httpx

logger = logging.getLogger(__name__)

PAGE_SIZE = 100
_lock = threading.Lock()

# Result of the most recent sync, shown in the UI (GET /api/jira/status).
LAST_SYNC = None


# ---------------------------------------------------------------- settings

def get_config() -> dict:
    env = lambda name, default="": os.getenv(name, default).strip()
    cfg = {
        "url": env("JIRA_URL").rstrip("/"),
        "type": env("JIRA_TYPE", "cloud").lower(),  # "cloud" or "server"
        "email": env("JIRA_EMAIL"),
        "token": env("JIRA_API_TOKEN"),
        "jql": env("JIRA_JQL"),
        "service_field": env("JIRA_SERVICE_FIELD", "components"),
        "severity_field": env("JIRA_SEVERITY_FIELD", "priority"),
        "environment_field": env("JIRA_ENVIRONMENT_FIELD", "environment"),
        "root_cause_field": env("JIRA_ROOT_CAUSE_FIELD"),
        "resolution_field": env("JIRA_RESOLUTION_FIELD"),
        "sync_minutes": _int(env("JIRA_SYNC_MINUTES"), 15),
        "max_issues": _int(env("JIRA_MAX_ISSUES"), 1000),
    }
    required = ["JIRA_URL", "JIRA_API_TOKEN", "JIRA_JQL"] + (["JIRA_EMAIL"] if cfg["type"] == "cloud" else [])
    cfg["missing"] = [name for name in required if not os.getenv(name, "").strip()]
    return cfg


def is_configured() -> bool:
    return bool(os.getenv("JIRA_URL", "").strip())


def status() -> dict:
    cfg = get_config()
    return {
        "configured": is_configured(),
        "missing_settings": cfg["missing"] if is_configured() else [],
        "jira_url": cfg["url"] or None,
        "sync_minutes": cfg["sync_minutes"],
        "last_sync": LAST_SYNC,
    }


# ---------------------------------------------------------------- fetching

def fetch_issues(cfg: dict):
    """Yield raw Jira issues matching JIRA_JQL, page by page."""
    fields = ",".join(sorted({
        "summary", "description", "status", "assignee", "labels", "created",
        "resolutiondate", "resolution", "priority", "components",
        cfg["service_field"], cfg["severity_field"], cfg["environment_field"],
    } | {f for f in (cfg["root_cause_field"], cfg["resolution_field"]) if f}))

    if cfg["type"] == "cloud":
        auth, headers = (cfg["email"], cfg["token"]), {}
    else:  # Server / Data Center: Personal Access Token
        auth, headers = None, {"Authorization": f"Bearer {cfg['token']}"}
    headers["Accept"] = "application/json"

    with httpx.Client(base_url=cfg["url"], auth=auth, headers=headers, timeout=30) as client:
        count = 0
        if cfg["type"] == "cloud":
            # Jira Cloud removed /rest/api/3/search; /search/jql pages with nextPageToken.
            token = None
            while True:
                params = {"jql": cfg["jql"], "fields": fields, "maxResults": PAGE_SIZE}
                if token:
                    params["nextPageToken"] = token
                page = _get(client, "/rest/api/3/search/jql", params)
                for issue in page.get("issues", []):
                    yield issue
                    count += 1
                    if count >= cfg["max_issues"]:
                        return
                next_token = page.get("nextPageToken")
                if not page.get("issues") or not next_token or next_token == token:
                    return
                token = next_token
        else:
            start = 0
            while True:
                params = {"jql": cfg["jql"], "fields": fields, "maxResults": PAGE_SIZE, "startAt": start}
                page = _get(client, "/rest/api/2/search", params)
                issues = page.get("issues", [])
                for issue in issues:
                    yield issue
                    count += 1
                    if count >= cfg["max_issues"]:
                        return
                start += len(issues)
                if not issues or start >= page.get("total", 0):
                    return


def _get(client, path, params) -> dict:
    response = client.get(path, params=params)
    if response.status_code >= 400:
        raise JiraError(_explain(response))
    return response.json()


class JiraError(Exception):
    pass


def _explain(response) -> str:
    try:
        body = response.json()
        detail = "; ".join(body.get("errorMessages", []) + [f"{k}: {v}" for k, v in (body.get("errors") or {}).items()])
    except ValueError:
        detail = response.text[:200]
    hint = {
        401: "Jira rejected the login. Check JIRA_EMAIL and JIRA_API_TOKEN (and JIRA_TYPE).",
        403: "The Jira account has no permission to search these issues.",
        404: "Jira search endpoint not found. Check JIRA_URL and JIRA_TYPE (cloud or server).",
        400: "Jira rejected the request, usually a JQL error. Check JIRA_JQL.",
    }.get(response.status_code, "Jira returned an error.")
    return f"{hint} (HTTP {response.status_code}{': ' + detail if detail else ''})"


# ---------------------------------------------------------------- mapping

SEVERITY_NAMES = {
    "CRITICAL": {"highest", "blocker", "critical", "urgent", "p0", "p1", "sev0", "sev1", "s0", "s1"},
    "HIGH": {"high", "major", "p2", "sev2", "s2"},
    "MEDIUM": {"medium", "normal", "moderate", "p3", "sev3", "s3"},
    "LOW": {"low", "lowest", "minor", "trivial", "p4", "p5", "sev4", "sev5", "s4", "s5"},
}
STATUS_CATEGORIES = {"new": "OPEN", "indeterminate": "IN_PROGRESS", "done": "RESOLVED"}


def issue_to_ticket(issue: dict, cfg: dict) -> dict:
    f = issue.get("fields") or {}
    resolution = _text(f.get(cfg["resolution_field"])) if cfg["resolution_field"] else None
    return {
        "ticket_id": issue["key"],
        "title": _text(f.get("summary")) or issue["key"],
        "description": _text(f.get("description")),
        "severity": _severity(_first_text(f.get(cfg["severity_field"]))),
        "status": _status(f.get("status")),
        "assignee": _text(f.get("assignee")) or "Unassigned",
        "service": _first_text(f.get(cfg["service_field"])) or "unknown",
        "environment": _text(f.get(cfg["environment_field"])),
        "root_cause": _text(f.get(cfg["root_cause_field"])) if cfg["root_cause_field"] else None,
        "resolution": resolution or _text(f.get("resolution")),
        "tags": f.get("labels") or [],
        "created_at": _time(f.get("created")) or _utcnow(),
        "resolved_at": _time(f.get("resolutiondate")),
    }


def _severity(name):
    if not name:
        return "MEDIUM"
    key = re.sub(r"[^a-z0-9]", "", name.lower())
    for severity, names in SEVERITY_NAMES.items():
        if key in names:
            return severity
    return name.upper()


def _status(value):
    if not isinstance(value, dict):
        return "OPEN"
    category = (value.get("statusCategory") or {}).get("key")
    return STATUS_CATEGORIES.get(category) or (value.get("name") or "OPEN").upper().replace(" ", "_")


def _text(value):
    """Plain text from any Jira field value: string, option, user, list or ADF document."""
    if value is None:
        return None
    if isinstance(value, str):
        return value.strip() or None
    if isinstance(value, (int, float)):
        return str(value)
    if isinstance(value, list):
        return ", ".join(t for t in (_text(v) for v in value) if t) or None
    if isinstance(value, dict):
        if value.get("type") == "doc":  # Atlassian Document Format (Cloud API v3)
            return _adf_text(value).strip() or None
        for key in ("value", "name", "displayName", "key"):
            if value.get(key):
                return str(value[key])
    return None


def _first_text(value):
    return _text(value[0]) if isinstance(value, list) and value else _text(value)


BLOCK_NODES = {"paragraph", "heading", "blockquote", "codeBlock", "listItem", "panel", "tableRow", "rule"}


def _adf_text(node) -> str:
    if isinstance(node, list):
        return "".join(_adf_text(n) for n in node)
    if not isinstance(node, dict):
        return ""
    kind = node.get("type")
    if kind == "text":
        return node.get("text", "")
    if kind == "hardBreak":
        return "\n"
    if kind in ("mention", "emoji", "date", "status"):
        return (node.get("attrs") or {}).get("text", "")
    if kind == "inlineCard":
        return (node.get("attrs") or {}).get("url", "")
    inner = _adf_text(node.get("content", []))
    if kind == "listItem":
        inner = "- " + inner
    return inner.rstrip("\n") + "\n" if kind in BLOCK_NODES else inner


def _time(value):
    """Jira dates look like 2026-12-01T10:15:30.123+0000. Stored as naive UTC like the rest of the app."""
    if not value:
        return None
    for fmt in ("%Y-%m-%dT%H:%M:%S.%f%z", "%Y-%m-%dT%H:%M:%S%z"):
        try:
            return datetime.strptime(value, fmt).astimezone(timezone.utc).replace(tzinfo=None)
        except ValueError:
            pass
    try:
        parsed = datetime.fromisoformat(value)
        return parsed.astimezone(timezone.utc).replace(tzinfo=None) if parsed.tzinfo else parsed
    except ValueError:
        return None


def _utcnow():
    """Naive UTC, the same as the rest of the app stores."""
    return datetime.now(timezone.utc).replace(tzinfo=None)


def _int(value, default):
    try:
        return int(value)
    except (TypeError, ValueError):
        return default


# ---------------------------------------------------------------- syncing

def sync(db) -> dict:
    """Fetch issues and insert or update them as tickets. Returns a summary."""
    global LAST_SYNC
    if not _lock.acquire(blocking=False):
        return {"ok": False, "error": "A Jira sync is already running."}
    started = _utcnow()
    try:
        from models.database import Ticket

        cfg = get_config()
        if cfg["missing"]:
            raise JiraError(f"Jira is not fully configured. Missing in .env: {', '.join(cfg['missing'])}")

        tickets = [issue_to_ticket(issue, cfg) for issue in fetch_issues(cfg)]
        keys = [t["ticket_id"] for t in tickets]
        existing = {}
        for i in range(0, len(keys), 500):
            for row in db.query(Ticket).filter(Ticket.ticket_id.in_(keys[i:i + 500])):
                existing[row.ticket_id] = row

        added = updated = 0
        for data in tickets:
            row = existing.get(data["ticket_id"])
            if row is None:
                db.add(Ticket(**data))
                added += 1
            else:
                for field, value in data.items():
                    setattr(row, field, value)
                updated += 1
        db.commit()
        result = {"ok": True, "fetched": len(tickets), "added": added, "updated": updated}
    except Exception as e:
        db.rollback()
        logger.exception("Jira sync failed")
        result = {"ok": False, "error": str(e) if isinstance(e, JiraError) else f"Jira sync failed: {e}"}
    finally:
        _lock.release()

    result.update(started_at=started.isoformat(), finished_at=_utcnow().isoformat())
    LAST_SYNC = result
    return result


def sync_now() -> dict:
    """Sync with a database session of its own (background task and command line)."""
    from models.database import SessionLocal
    db = SessionLocal()
    try:
        return sync(db)
    finally:
        db.close()


async def run_periodically():
    """Started by main.py when Jira is configured: sync now, then every JIRA_SYNC_MINUTES."""
    while True:
        result = await asyncio.to_thread(sync_now)
        if result.get("ok"):
            print(f"✅ Jira sync: {result['fetched']} issues ({result['added']} new, {result['updated']} updated)")
        else:
            print(f"⚠️  Jira sync failed: {result.get('error')}")
        minutes = get_config()["sync_minutes"]
        if minutes <= 0:
            return
        await asyncio.sleep(minutes * 60)


if __name__ == "__main__":
    from models.database import init_db
    init_db()
    print(sync_now())
