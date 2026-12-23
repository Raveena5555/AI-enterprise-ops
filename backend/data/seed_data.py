from datetime import datetime, timedelta
import random
import uuid

# The sample dates below are relative to this moment. seed_database() shifts
# them to "now" on every startup so the demo tickets stay inside the app's
# 7-day window instead of ageing out a week after the first run.
_DATES_RELATIVE_TO = datetime.utcnow()

SAMPLE_TICKETS = [
    {
        "ticket_id": "INC-1001",
        "title": "Production DB connection pool exhausted",
        "description": "PostgreSQL connection pool hit max limit of 100 connections. Multiple services reporting timeout errors. Users unable to complete checkout flow. DBA team alerted.",
        "severity": "CRITICAL",
        "status": "RESOLVED",
        "assignee": "Priya Sharma",
        "service": "payment-service",
        "environment": "production",
        "root_cause": "Connection leak in payment-service v2.3.1 — connections not released after transaction rollback",
        "resolution": "Deployed hotfix v2.3.2 with proper connection cleanup in finally blocks. Restarted connection pool.",
        "tags": ["database", "connection-pool", "payment"],
        "created_at": datetime.utcnow() - timedelta(days=4),
        "resolved_at": datetime.utcnow() - timedelta(days=4, hours=-3),
    },
    {
        "ticket_id": "INC-1002",
        "title": "Auth service returning 502 Bad Gateway",
        "description": "Auth microservice pods crashing due to OOM kill. JWT validation failing across all services. 15% of login requests failing. Customer support receiving complaints.",
        "severity": "CRITICAL",
        "status": "RESOLVED",
        "assignee": "Rahul Mehta",
        "service": "auth-service",
        "environment": "production",
        "root_cause": "Memory leak introduced in auth-service v1.8.0 — Redis session cache not expiring correctly causing heap overflow",
        "resolution": "Rolled back to v1.7.9. Patched Redis TTL logic. Re-deployed with memory limits increased to 2GB.",
        "tags": ["auth", "kubernetes", "oom", "redis"],
        "created_at": datetime.utcnow() - timedelta(days=5),
        "resolved_at": datetime.utcnow() - timedelta(days=5, hours=-4),
    },
    {
        "ticket_id": "INC-1003",
        "title": "CDN cache poisoning — stale product images",
        "description": "CloudFront serving stale product images after catalog update. Cache invalidation API call failed silently due to rate limiting. 8000 SKUs showing wrong images.",
        "severity": "HIGH",
        "status": "RESOLVED",
        "assignee": "Ananya Patel",
        "service": "catalog-service",
        "environment": "production",
        "root_cause": "CloudFront invalidation API rate limit (3000 paths/minute) exceeded during mass product update. Failures not propagated to caller.",
        "resolution": "Implemented batch invalidation with exponential backoff. Added alerting on invalidation failures.",
        "tags": ["cdn", "cache", "catalog"],
        "created_at": datetime.utcnow() - timedelta(days=3),
        "resolved_at": datetime.utcnow() - timedelta(days=3, hours=-2),
    },
    {
        "ticket_id": "INC-1004",
        "title": "Order processing queue backed up — 12,000 orders delayed",
        "description": "RabbitMQ consumer pods scaled down incorrectly by HPA. Order processing fell 90%. Orders stuck in PENDING state. Revenue impact estimated at $240,000/hour.",
        "severity": "CRITICAL",
        "status": "RESOLVED",
        "assignee": "Kiran Nair",
        "service": "order-service",
        "environment": "production",
        "root_cause": "HPA misconfiguration set maxReplicas=2 instead of 20 after infra ticket INC-0987. Queue depth metric not included in scaling policy.",
        "resolution": "Fixed HPA config to maxReplicas=20. Added queue depth as custom scaling metric. Orders processed within 45 minutes.",
        "tags": ["queue", "rabbitmq", "hpa", "kubernetes", "orders"],
        "created_at": datetime.utcnow() - timedelta(days=6),
        "resolved_at": datetime.utcnow() - timedelta(days=6, hours=-1),
    },
    {
        "ticket_id": "INC-1005",
        "title": "Elasticsearch index corruption — search returning 500s",
        "description": "Search service returning HTTP 500 for all queries. Elasticsearch shard allocation failed after disk full event on node es-prod-03. 100% search traffic affected.",
        "severity": "CRITICAL",
        "status": "RESOLVED",
        "assignee": "Deepak Rao",
        "service": "search-service",
        "environment": "production",
        "root_cause": "Disk watermark breach on es-prod-03 due to uncompressed logs consuming 180GB. Shard relocation triggered cascade failure.",
        "resolution": "Cleared log files. Increased disk to 500GB. Re-indexed from snapshot. Enabled ILM policy for automatic log rotation.",
        "tags": ["elasticsearch", "disk", "search", "index"],
        "created_at": datetime.utcnow() - timedelta(days=2),
        "resolved_at": datetime.utcnow() - timedelta(days=2, hours=-5),
    },
    {
        "ticket_id": "INC-1006",
        "title": "Notification service email delivery rate dropped to 12%",
        "description": "Transactional emails (order confirmations, password resets) delivery rate fell from 98% to 12%. SendGrid API key rotated but env var not updated in all pods.",
        "severity": "HIGH",
        "status": "RESOLVED",
        "assignee": "Sneha Krishnan",
        "service": "notification-service",
        "environment": "production",
        "root_cause": "API key rotation runbook not followed completely — Kubernetes secret updated but pods not restarted to pick up new env vars.",
        "resolution": "Updated K8s secret. Triggered rolling restart. Verified delivery rate back to 98%.",
        "tags": ["email", "sendgrid", "kubernetes", "notification"],
        "created_at": datetime.utcnow() - timedelta(days=4),
        "resolved_at": datetime.utcnow() - timedelta(days=4, hours=-1),
    },
    {
        "ticket_id": "INC-1007",
        "title": "API gateway latency spike — p99 > 8000ms",
        "description": "API gateway p99 latency spiked from 200ms to 8000ms. Traced to downstream inventory-service taking 7s per call due to N+1 query problem introduced in latest release.",
        "severity": "HIGH",
        "status": "RESOLVED",
        "assignee": "Vijay Mohan",
        "service": "inventory-service",
        "environment": "production",
        "root_cause": "N+1 ORM query in /inventory/batch endpoint — fetching each item individually instead of bulk query. Introduced in v3.1.0.",
        "resolution": "Fixed ORM query to use bulk fetch with IN clause. p99 back to 180ms.",
        "tags": ["latency", "orm", "n+1", "api-gateway"],
        "created_at": datetime.utcnow() - timedelta(days=3),
        "resolved_at": datetime.utcnow() - timedelta(days=3, hours=-2),
    },
    {
        "ticket_id": "INC-1008",
        "title": "Kubernetes node group scaling failure —3 nodes unschedulable",
        "description": "EKS node group failed to scale out during peak traffic. 3 new nodes stuck in NotReady state. Pods pending for 22 minutes. Root cause: IAM permission missing for EC2 Auto Scaling.",
        "severity": "HIGH",
        "status": "RESOLVED",
        "assignee": "Arun Venkat",
        "service": "platform-infra",
        "environment": "production",
        "root_cause": "IAM role for EKS node group missing ec2:DescribeLaunchTemplateVersions permission after security audit stripped unused-looking permissions.",
        "resolution": "Added missing IAM permission. Nodes became ready. Documented IAM requirements in runbook.",
        "tags": ["kubernetes", "eks", "iam", "autoscaling"],
        "created_at": datetime.utcnow() - timedelta(days=5),
        "resolved_at": datetime.utcnow() - timedelta(days=5, hours=-1),
    },
    {
        "ticket_id": "INC-1009",
        "title": "Data pipeline job failure — daily analytics report missing",
        "description": "Airflow DAG for daily sales analytics failed at 02:00 UTC. Downstream BI dashboards showing stale data from yesterday. Finance team flagged missing morning report.",
        "severity": "MEDIUM",
        "status": "RESOLVED",
        "assignee": "Meera Iyer",
        "service": "data-pipeline",
        "environment": "production",
        "root_cause": "Snowflake warehouse auto-suspend kicked in during low-traffic window. DAG timeout set too low (10 min) vs warehouse resume time (12 min).",
        "resolution": "Increased DAG timeout to 20 minutes. Added warehouse ping task at start of DAG. Re-ran manually.",
        "tags": ["airflow", "snowflake", "data-pipeline", "analytics"],
        "created_at": datetime.utcnow() - timedelta(days=1),
        "resolved_at": datetime.utcnow() - timedelta(days=1, hours=-2),
    },
    {
        "ticket_id": "INC-1010",
        "title": "Payment service SSL certificate expiry — 503 errors",
        "description": "Payment processing SSL cert expired at midnight. PCI compliance checker triggered alerts. Stripe webhook failing. New certificate not deployed due to missed rotation alert.",
        "severity": "CRITICAL",
        "status": "RESOLVED",
        "assignee": "Priya Sharma",
        "service": "payment-service",
        "environment": "production",
        "root_cause": "Certificate rotation alert in PagerDuty silenced by on-call engineer 30 days ago and never re-enabled. Certificate expired without warning.",
        "resolution": "Renewed and deployed new certificate. Re-enabled and improved rotation alert. Added 60/30/7-day pre-expiry alerts.",
        "tags": ["ssl", "certificate", "payment", "pci"],
        "created_at": datetime.utcnow() - timedelta(days=6),
        "resolved_at": datetime.utcnow() - timedelta(days=6, hours=-0.5),
    },
    {
        "ticket_id": "INC-1011",
        "title": "Microservice mesh — mutual TLS misconfiguration",
        "description": "After Istio upgrade to v1.18, mTLS policy set to STRICT broke internal service-to-service calls for legacy services not enrolled in mesh. 6 services affected.",
        "severity": "HIGH",
        "status": "IN_PROGRESS",
        "assignee": "Rahul Mehta",
        "service": "platform-infra",
        "environment": "production",
        "root_cause": "Istio upgrade changed default mTLS mode from PERMISSIVE to STRICT without migration guide being followed for legacy services.",
        "resolution": "Partial — 4 of 6 services migrated. 2 legacy services still in PERMISSIVE mode pending refactor.",
        "tags": ["istio", "mtls", "kubernetes", "service-mesh"],
        "created_at": datetime.utcnow() - timedelta(days=1),
        "resolved_at": None,
    },
    {
        "ticket_id": "INC-1012",
        "title": "Redis cluster split-brain — inconsistent cart data",
        "description": "Redis Sentinel failover triggered during maintenance window. Two nodes elected as primary simultaneously for 4 minutes. Shopping cart data inconsistent for ~300 users.",
        "severity": "HIGH",
        "status": "RESOLVED",
        "assignee": "Kiran Nair",
        "service": "cart-service",
        "environment": "production",
        "root_cause": "Redis Sentinel quorum set to 1 (should be 2). Network partition during maintenance allowed split-brain scenario.",
        "resolution": "Fixed Sentinel quorum to 2. Implemented cart reconciliation job. Notified affected users.",
        "tags": ["redis", "sentinel", "split-brain", "cart"],
        "created_at": datetime.utcnow() - timedelta(days=2),
        "resolved_at": datetime.utcnow() - timedelta(days=2, hours=-3),
    },
]


def _old(n, days_ago, title, severity, status, service, assignee, description,
         root_cause, resolution, tags, hours_to_fix=3, environment="production"):
    """One older demo ticket. Open tickets have no root cause/resolution yet."""
    created = datetime.utcnow() - timedelta(days=days_ago)
    open_ = status != "RESOLVED"
    return {
        "ticket_id": f"INC-{n}", "title": title, "description": description,
        "severity": severity, "status": status, "assignee": assignee,
        "service": service, "environment": environment,
        "root_cause": None if status == "OPEN" else root_cause,
        "resolution": None if open_ else resolution,
        "tags": tags, "created_at": created,
        "resolved_at": None if open_ else created + timedelta(hours=hours_to_fix),
    }


# Older incidents (8 to 88 days back) so "last 30 days" / "this quarter"
# questions have something to analyze. The 12 tickets above stay in the last 7 days.
SAMPLE_TICKETS += [
    _old(1013, 8, "Order service latency spike during flash sale", "HIGH", "RESOLVED", "order-service", "Karthik Nair",
         "p99 latency rose from 300ms to 6s for 40 minutes during the flash sale. Checkout abandonment up 18%.",
         "Missing index on orders.customer_id caused full table scans under load",
         "Added the index online and warmed the cache. Added a load test for the sale scenario.", ["database", "latency", "index"], 2),
    _old(1014, 9, "Push notifications delayed by up to 2 hours", "MEDIUM", "RESOLVED", "notification-service", "Meera Das",
         "Order and delivery notifications arrived late. Support tickets increased.",
         "Message queue consumer count was left at 1 after a deploy",
         "Restored 8 consumers and added a queue-depth alert.", ["queue", "alerting"], 5),
    _old(1015, 10, "Payment gateway timeouts for one card network", "CRITICAL", "RESOLVED", "payment-service", "Priya Sharma",
         "About 12% of card payments failed with gateway timeouts for 55 minutes.",
         "Third-party gateway degradation with no timeout or circuit breaker on our side",
         "Switched traffic to the backup gateway. Added a circuit breaker and 3s timeout.", ["payment", "third-party", "timeout"], 1),
    _old(1016, 11, "Search results missing newly added products", "MEDIUM", "RESOLVED", "search-service", "Rahul Mehta",
         "Products added in the last day did not appear in search.",
         "Nightly index job failed silently after a schema change",
         "Re-ran the index job, fixed the mapping, and added a failure alert.", ["search", "indexing", "alerting"], 6),
    _old(1017, 12, "Kubernetes node pool autoscaler stuck", "HIGH", "RESOLVED", "platform-infra", "Ananya Iyer",
         "Pods stayed Pending for 25 minutes because the node pool did not scale up.",
         "Autoscaler hit the cloud account's vCPU quota",
         "Raised the quota and added a quota usage alert at 80%.", ["kubernetes", "capacity", "quota"], 3),
    _old(1018, 13, "Inventory counts out of sync with warehouse", "HIGH", "RESOLVED", "inventory-service", "Karthik Nair",
         "Items showed as in stock but were sold out. 340 orders had to be cancelled.",
         "Race condition in stock reservation under concurrent requests",
         "Added row-level locking on reservation and a nightly reconciliation job.", ["race-condition", "data-integrity"], 8),
    _old(1019, 14, "Login page 500 errors after config change", "CRITICAL", "RESOLVED", "auth-service", "Rahul Mehta",
         "All logins failed for 20 minutes after a configuration rollout.",
         "Wrong OAuth redirect URI in the new production config",
         "Rolled back the config. Added config validation to the deploy pipeline.", ["auth", "config", "deploy"], 1),
    _old(1020, 16, "Data pipeline missed daily sales load", "MEDIUM", "RESOLVED", "data-pipeline", "Meera Das",
         "The daily sales dashboard showed yesterday's data until noon.",
         "Upstream file arrived with a changed column order",
         "Reran the load with a fixed parser and added schema checks.", ["data", "etl", "schema"], 10),
    _old(1021, 18, "Cart items disappearing for logged-in users", "HIGH", "RESOLVED", "cart-service", "Ananya Iyer",
         "Users reported empty carts after refreshing the page.",
         "Redis cache eviction policy removed cart keys under memory pressure",
         "Changed the eviction policy and increased Redis memory.", ["redis", "cache", "memory"], 4),
    _old(1022, 20, "Catalog images returning 403 from CDN", "MEDIUM", "RESOLVED", "catalog-service", "Karthik Nair",
         "Product images failed to load on the website.",
         "Expired signing key for CDN signed URLs",
         "Rotated the key and automated rotation 30 days before expiry.", ["cdn", "certificate", "rotation"], 2),
    _old(1023, 22, "Database failover took 9 minutes", "CRITICAL", "RESOLVED", "payment-service", "Priya Sharma",
         "The primary database failed over, but the application kept connecting to the old primary for 9 minutes.",
         "Connection pool did not refresh DNS after failover",
         "Set a short DNS TTL and connection max lifetime. Added a failover drill to the quarterly plan.", ["database", "failover", "dns"], 1),
    _old(1024, 24, "Slow report downloads for finance team", "LOW", "RESOLVED", "data-pipeline", "Meera Das",
         "Monthly finance export took 40 minutes instead of 5.",
         "N+1 query in the export code after a model change",
         "Replaced it with a single joined query.", ["performance", "n+1", "database"], 12, "staging"),
    _old(1025, 27, "Alerts not reaching on-call engineer", "HIGH", "RESOLVED", "platform-infra", "Ananya Iyer",
         "A disk-full alert fired but nobody was paged for 50 minutes.",
         "On-call schedule had a gap and the escalation policy had no fallback",
         "Fixed the schedule and added a fallback to the engineering manager.", ["alerting", "process", "on-call"], 1),
    _old(1026, 30, "Memory leak in order-service worker", "HIGH", "RESOLVED", "order-service", "Karthik Nair",
         "Workers were OOM-killed every 3 to 4 hours, causing retries and slow orders.",
         "Unclosed file handles in the invoice generator",
         "Closed handles in a finally block and added a memory growth alert.", ["memory-leak", "oom", "kubernetes"], 9),
    _old(1027, 34, "Auth tokens valid longer than intended", "MEDIUM", "RESOLVED", "auth-service", "Rahul Mehta",
         "Security review found tokens valid for 24 hours instead of 1 hour.",
         "Token lifetime setting was ignored after a library upgrade",
         "Pinned the correct setting and added a unit test.", ["auth", "security", "config"], 7),
    _old(1028, 38, "Black Friday checkout outage", "CRITICAL", "RESOLVED", "payment-service", "Priya Sharma",
         "Checkout was unavailable for 70 minutes at peak traffic. Estimated revenue loss $380K.",
         "Connection pool exhaustion: pool size too small for peak traffic",
         "Raised the pool size, added pool saturation monitoring, and load tested at 3x traffic.", ["database", "connection-pool", "peak-traffic"], 1),
    _old(1029, 42, "Elasticsearch cluster yellow after node loss", "HIGH", "RESOLVED", "search-service", "Rahul Mehta",
         "Search was slow and partially unavailable after a data node was lost.",
         "Replica shards were not allocated because disk watermark was reached",
         "Deleted old indices, enabled lifecycle management, and rebalanced shards.", ["elasticsearch", "disk", "capacity"], 5),
    _old(1030, 47, "Duplicate order confirmation emails", "LOW", "RESOLVED", "notification-service", "Meera Das",
         "Some customers received 2 or 3 confirmation emails.",
         "Retry logic re-sent the email when the provider was slow to respond",
         "Added idempotency keys to email sends.", ["email", "retry", "idempotency"], 14, "production"),
    _old(1031, 52, "Terraform change removed a security group rule", "HIGH", "RESOLVED", "platform-infra", "Ananya Iyer",
         "A routine infrastructure change blocked traffic between two services for 30 minutes.",
         "Change was applied without reviewing the plan output",
         "Restored the rule. Made plan review mandatory and added a policy check.", ["terraform", "process", "network"], 1),
    _old(1032, 58, "Cart service crash loop after deploy", "HIGH", "RESOLVED", "cart-service", "Ananya Iyer",
         "Cart pods crashed on startup for 15 minutes after a release.",
         "New version required an environment variable that was not set in production",
         "Added the variable and a startup config check to the pipeline.", ["deploy", "config", "kubernetes"], 1),
    _old(1033, 65, "Wrong tax calculation for one region", "MEDIUM", "RESOLVED", "order-service", "Karthik Nair",
         "Orders from one region were charged 2% too little tax for two days.",
         "Outdated tax rate table not updated after a regulation change",
         "Updated the table and added a quarterly review reminder.", ["data", "process", "tax"], 20),
    _old(1034, 72, "Redis Sentinel split-brain", "CRITICAL", "RESOLVED", "auth-service", "Rahul Mehta",
         "Two Redis masters accepted writes for 12 minutes. Some sessions were lost and users were logged out.",
         "Sentinel quorum was set to 1 on a 3-node setup",
         "Set quorum to 2 and added a quorum check to provisioning.", ["redis", "sentinel", "quorum"], 2),
    _old(1035, 80, "Expired TLS certificate on internal API", "HIGH", "RESOLVED", "platform-infra", "Ananya Iyer",
         "Internal service calls failed with TLS errors for 35 minutes.",
         "Certificate expired; the expiry alert had been silenced",
         "Renewed the certificate and made expiry alerts non-silenceable.", ["certificate", "alerting", "process"], 1),
    _old(1036, 88, "Slow dashboard queries on analytics database", "LOW", "RESOLVED", "data-pipeline", "Meera Das",
         "Executive dashboards took over a minute to load.",
         "Large unpartitioned table scanned for every dashboard load",
         "Partitioned the table by month and added a summary table.", ["performance", "database", "partitioning"], 48),
    # Still active, so "which incidents are still open?" has more than one answer.
    _old(1037, 12, "Intermittent 504s on catalog API", "MEDIUM", "IN_PROGRESS", "catalog-service", "Karthik Nair",
         "About 2% of catalog requests return 504 during peak hours.",
         "Suspected upstream timeout mismatch between the gateway and catalog service",
         None, ["gateway", "timeout", "latency"], 0),
    _old(1038, 20, "Disk usage growing on log storage", "LOW", "OPEN", "platform-infra", "Ananya Iyer",
         "Log storage is at 78% and growing about 2% per week. No retention policy is set.",
         None, None, ["capacity", "logging", "retention"], 0, "production"),
]


def seed_database(db):
    """Insert the sample tickets, or move their dates up to today.

    Only tickets whose IDs are in SAMPLE_TICKETS are touched. Set
    SEED_SAMPLE_DATA=false in .env to skip this once you use real data.
    """
    from models.database import Ticket

    shift = datetime.utcnow() - _DATES_RELATIVE_TO
    existing = {
        t.ticket_id: t
        for t in db.query(Ticket).filter(
            Ticket.ticket_id.in_([s["ticket_id"] for s in SAMPLE_TICKETS])
        )
    }

    added = refreshed = 0
    for sample in SAMPLE_TICKETS:
        created_at = sample["created_at"] + shift
        resolved_at = sample["resolved_at"] + shift if sample["resolved_at"] else None
        ticket = existing.get(sample["ticket_id"])
        if ticket is None:
            db.add(Ticket(**{**sample, "created_at": created_at, "resolved_at": resolved_at}))
            added += 1
        else:
            ticket.created_at = created_at
            ticket.resolved_at = resolved_at
            refreshed += 1

    db.commit()
    if added:
        print(f"✅ Seeded {added} sample production incident tickets")
    if refreshed:
        print(f"✅ Moved {refreshed} sample tickets' dates up to today")


def remove_sample_tickets(db) -> int:
    """Delete the 12 demo tickets (by their IDs), e.g. after switching to real Jira data."""
    from models.database import Ticket
    removed = db.query(Ticket).filter(
        Ticket.ticket_id.in_([s["ticket_id"] for s in SAMPLE_TICKETS])
    ).delete(synchronize_session=False)
    db.commit()
    return removed


if __name__ == "__main__":
    # From the backend folder:  python -m data.seed_data --remove
    import sys
    from models.database import SessionLocal
    if "--remove" not in sys.argv:
        sys.exit("Usage: python -m data.seed_data --remove   (deletes the demo tickets INC-1001 to INC-1012)")
    db = SessionLocal()
    try:
        print(f"Removed {remove_sample_tickets(db)} demo tickets. "
              "Also set SEED_SAMPLE_DATA=false in .env, or they come back on the next start.")
    finally:
        db.close()
