from dotenv import load_dotenv
load_dotenv()
import os
from sqlalchemy import create_engine, Column, Integer, String, Text, DateTime, Float, JSON
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import sessionmaker
from datetime import datetime

BACKEND_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

# USE_SQLITE=true (the default) stores data in backend/enterprise_ops.db.
# USE_SQLITE=false uses DATABASE_URL (PostgreSQL, or Docker's "db" service).
if os.getenv("USE_SQLITE", "true").strip().lower() == "true":
    DATABASE_URL = "sqlite:///" + os.path.join(BACKEND_DIR, "enterprise_ops.db")
else:
    DATABASE_URL = os.getenv(
        "DATABASE_URL", "postgresql://postgres:postgres@localhost:5432/enterprise_ops"
    )

# FastAPI runs requests in worker threads; SQLite needs this to allow that.
connect_args = {"check_same_thread": False} if DATABASE_URL.startswith("sqlite") else {}
engine = create_engine(DATABASE_URL, connect_args=connect_args)
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
Base = declarative_base()


class Ticket(Base):
    __tablename__ = "tickets"
    id = Column(Integer, primary_key=True, index=True)
    ticket_id = Column(String, unique=True, index=True)
    title = Column(String)
    description = Column(Text)
    severity = Column(String)
    status = Column(String)
    assignee = Column(String)
    service = Column(String)
    environment = Column(String)
    root_cause = Column(String)
    resolution = Column(Text)
    created_at = Column(DateTime, default=datetime.utcnow)
    resolved_at = Column(DateTime, nullable=True)
    tags = Column(JSON, default=list)


class Report(Base):
    __tablename__ = "reports"
    id = Column(Integer, primary_key=True, index=True)
    report_id = Column(String, unique=True, index=True)
    title = Column(String)
    summary = Column(Text)
    root_causes = Column(JSON)
    recommendations = Column(JSON)
    ticket_ids = Column(JSON)
    generated_at = Column(DateTime, default=datetime.utcnow)
    generated_by = Column(String, default="AI Agent")


class AgentRun(Base):
    __tablename__ = "agent_runs"
    id = Column(Integer, primary_key=True, index=True)
    run_id = Column(String, unique=True, index=True)
    user_query = Column(Text)
    planner_output = Column(JSON)
    agents_used = Column(JSON)
    final_response = Column(Text)
    tokens_used = Column(Integer, default=0)
    duration_seconds = Column(Float, default=0.0)
    status = Column(String, default="completed")
    created_at = Column(DateTime, default=datetime.utcnow)


def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


def init_db():
    Base.metadata.create_all(bind=engine)