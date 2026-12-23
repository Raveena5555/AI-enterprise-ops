import asyncio
import os
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from models.database import init_db, SessionLocal
from data.seed_data import seed_database
from data import jira_sync
from routers import query, tickets, reports, health, jira


@asynccontextmanager
async def lifespan(app: FastAPI):
    # Runs once when the server starts, however it is started
    # (start.py, start.sh, uvicorn directly or Docker).
    init_db()
    print(" Database tables ready")

    # Demo tickets are on by default only when no real Jira is configured.
    seed_default = "false" if jira_sync.is_configured() else "true"
    if os.getenv("SEED_SAMPLE_DATA", seed_default).strip().lower() == "true":
        db = SessionLocal()
        try:
            seed_database(db)
        finally:
            db.close()

    # Build/refresh the vector index for the knowledge base (RAG) without
    # blocking startup; search falls back to keywords if this fails.
    async def _index_kb():
        try:
            from rag import store
            stats = await asyncio.to_thread(store.index_documents)
            print(f" Knowledge base indexed: {stats}")
        except Exception as e:
            print(f"  Knowledge base not indexed (keyword fallback active): {e}")
    index_task = asyncio.create_task(_index_kb())

    # Real Jira: sync in the background now and every JIRA_SYNC_MINUTES.
    sync_task = asyncio.create_task(jira_sync.run_periodically()) if jira_sync.is_configured() else None
    yield
    if sync_task:
        sync_task.cancel()


app = FastAPI(
    title="AI Enterprise Operations Agent",
    description="Multi-Agent System for enterprise operations",
    version="1.0.0",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(health.router, prefix="/api", tags=["health"])
app.include_router(query.router, prefix="/api", tags=["query"])
app.include_router(tickets.router, prefix="/api", tags=["tickets"])
app.include_router(reports.router, prefix="/api", tags=["reports"])
app.include_router(jira.router, prefix="/api", tags=["jira"])

@app.get("/")
async def root():
    return {"message": "AI Enterprise Operations Agent API", "status": "running", "version": "1.0.0"}
