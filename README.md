# AI Enterprise Operations Agent (Multi-Agent System)

A production-grade AI platform that uses multiple specialized agents to analyze production incidents, summarize root causes, and generate Jira-style reports — powered by OpenAI GPT-4o.

## Architecture

```
User Query (React UI)
      ↓
FastAPI Gateway (auth · rate limit · WebSocket)
      ↓
Planner Agent (GPT-4o) → Task DAG
      ↓
┌─────────────────────────────────────────────┐
│  Jira Agent  │  Knowledge  │  Analytics     │  Reporting │
│  (DB fetch)  │  (RAG docs) │  (GPT-4o)      │  (GPT-4o)  │
└─────────────────────────────────────────────┘
      ↓
Response Aggregator → React UI
      ↓
SQLite / PostgreSQL + LangSmith Traces
```

---

## ✅ Prerequisites — Install These First

### 1. Python 3.11+
Download: https://www.python.org/downloads/
Verify: `python --version`

### 2. Node.js 20+ (comes with npm)
Download: https://nodejs.org/
Verify: `node --version && npm --version`

### 3. OpenAI API Key
Get one at: https://platform.openai.com/api-keys
You'll need credits. GPT-4o is used.

### 4. Git (optional but recommended)
Download: https://git-scm.com/

---

## 🚀 Quick Start (5 Minutes)

### Step 1 — Backend Setup

Open a terminal in VS Code (`Ctrl+`` ` ``):

```bash
cd backend

# Create virtual environment
python -m venv venv

# Activate it:
# On Windows:
venv\Scripts\activate
# On Mac/Linux:
source venv/bin/activate

# Install dependencies
pip install -r requirements.txt

# Create your .env file
cp .env.example .env
```

Now open `.env` and add your OpenAI API key:
```
OPENAI_API_KEY=sk-your-actual-key-here
USE_SQLITE=true
```

Start the backend:
```bash
python start.py
```

You should see:
```
🌐 Starting FastAPI server on http://localhost:8000
📚 API Docs available at http://localhost:8000/docs
✅ Database tables ready
✅ Seeded 12 sample production incident tickets
```

On later starts you'll see `✅ Moved 12 sample tickets' dates up to today` instead:
the demo tickets are kept inside the app's 7-day window. Set `SEED_SAMPLE_DATA=false`
in `.env` once you load real data.

---

### Step 2 — Frontend Setup

Open a **second terminal** in VS Code:

```bash
cd frontend
npm install
npm run dev
```

You should see:
```
VITE v5.x  ready in 300ms
➜  Local: http://localhost:3000/
```

---

### Step 3 — Open the App

Go to: **http://localhost:3000**

Click one of the preset queries or type your own, then click **Run Agents**.

---

## 📂 Project Structure

```
ai-enterprise-ops/
├── backend/
│   ├── main.py              ← FastAPI app entry point
│   ├── start.py             ← DB init + server start script
│   ├── requirements.txt     ← Python dependencies
│   ├── .env.example         ← Copy to .env and fill in keys
│   ├── agents/
│   │   ├── planner_agent.py     ← GPT-4o query decomposition
│   │   ├── jira_agent.py        ← Fetches tickets from DB
│   │   ├── knowledge_agent.py   ← RAG: semantic search over runbooks
│   │   ├── analytics_agent.py   ← GPT-4o root cause analysis
│   │   └── reporting_agent.py   ← GPT-4o report generation
│   ├── rag/
│   │   ├── store.py         ← Chunking, OpenAI embeddings, Chroma vector search
│   │   ├── documents.json   ← Runbooks / post-mortems (add .md/.txt files in rag/docs/)
│   │   └── ...
│   ├── models/
│   │   └── database.py      ← SQLAlchemy models + DB config
│   ├── routers/
│   │   ├── query.py         ← /api/query  (main orchestration)
│   │   ├── tickets.py       ← /api/tickets
│   │   ├── reports.py       ← /api/reports
│   │   └── health.py        ← /api/health
│   └── data/
│       └── seed_data.py     ← 12 realistic enterprise incidents
│
└── frontend/
    ├── index.html
    ├── vite.config.js
    ├── package.json
    └── src/
        ├── App.jsx              ← Main app + 3-tab UI
        ├── main.jsx
        ├── index.css            ← All styles
        ├── components/
        │   ├── StatsRow.jsx         ← KPI cards
        │   ├── TicketList.jsx       ← Expandable ticket cards
        │   ├── AgentPipeline.jsx    ← Visual agent execution
        │   ├── ResultsPanel.jsx     ← Agent output panels
        │   └── Sidebar.jsx          ← Services + run history
        └── utils/
            └── api.js           ← All fetch calls to backend
```

---

## 🔌 API Endpoints

| Method | Endpoint | Description |
|--------|----------|-------------|
| POST | /api/query | Run all agents on a natural language query |
| GET | /api/tickets | List incidents (filter by days, severity, service, status) |
| GET | /api/tickets/options | Services, severities and statuses for the filter dropdowns |
| GET | /api/tickets/stats | Summary stats for dashboard |
| GET | /api/jira/status | Whether Jira is configured, and the last sync result |
| POST | /api/jira/sync | Sync issues from Jira now |
| GET | /api/reports | List generated reports |
| GET | /api/runs | Recent agent run history |
| GET | /api/health | Health check + DB status |

Interactive API docs: **http://localhost:8000/docs**

---

## 🧠 RAG (Knowledge Agent)

Runbooks and post-mortems are split into chunks, embedded with OpenAI
`text-embedding-3-small` and stored in a persistent Chroma vector DB
(`backend/chroma_db/`). The knowledge agent embeds the query and returns the
nearest documents by cosine similarity. Indexing runs on startup and is
incremental (only new/changed docs are re-embedded). To add knowledge, drop
`.md`/`.txt` files in `backend/rag/docs/` and restart. If embeddings fail
(no key, no network) it falls back to keyword search and says so in
`retrieval_method`. Re-install deps with `pip install -r requirements.txt`.

---

## 🗄️ Database

**Default: SQLite** (no setup needed) — data stored in `backend/enterprise_ops.db`

**For PostgreSQL** (optional):
1. Install PostgreSQL: https://www.postgresql.org/download/
2. Create database: `createdb enterprise_ops`
3. In `.env`: set `USE_SQLITE=false` and fill in `DATABASE_URL`

---

## 🎫 Connect Your Real Jira

Without Jira the app uses 12 demo tickets. To use your real incidents:

1. Fill in the `JIRA_` settings in `backend/.env` (see `.env.example` for each one):
   `JIRA_URL`, `JIRA_TYPE` (`cloud` or `server`), `JIRA_EMAIL` (Cloud only),
   `JIRA_API_TOKEN` and `JIRA_JQL` (which issues to copy, e.g. your incident project).
2. Optional: point `JIRA_SERVICE_FIELD`, `JIRA_SEVERITY_FIELD`, `JIRA_ROOT_CAUSE_FIELD`
   and `JIRA_RESOLUTION_FIELD` at the fields your team uses.
3. Test it from the `backend` folder: `python -m data.jira_sync`
4. Remove the demo tickets: `python -m data.seed_data --remove`
5. Restart the server. It syncs on startup and every `JIRA_SYNC_MINUTES` (default 15),
   and the Tickets tab gets a **Sync from Jira** button.

The agents only read the app's database, so after a sync they work on your Jira issues.
Questions like "critical payment incidents this month" are turned into filters
(days, severity, service, status) by the Planner.

---

## 💡 Sample Queries to Try

- `Show all production issues from last week and summarize root causes`
- `Create a Jira report for all critical incidents`
- `What are the most affected services and what caused the problems?`
- `Analyze payment-service incidents and provide recommendations`
- `Generate an executive summary of this week's production incidents`

---

## 🔧 Troubleshooting

**"CORS error" in browser**: Make sure backend is running on port 8000

**"OpenAI API error"**: Check your API key in `.env`. The agents have fallbacks so you'll still get data.

**"Module not found"**: Run `pip install -r requirements.txt` again with venv activated

**Port 8000 in use**: Change port in `start.py` — `uvicorn.run(..., port=8001)` then update `vite.config.js` proxy target

**Frontend can't connect**: Vite proxies `/api` to `http://localhost:8000`. Both servers must be running.

---

## 🏗️ Tech Stack Summary

| Layer | Technology | Why |
|-------|-----------|-----|
| Frontend | React 18 + Vite 5 | Fast, modern, industry standard |
| Styling | CSS Variables | Dark mode, cross-browser, no extra deps |
| Backend | FastAPI + Uvicorn | Async Python, auto docs, production-ready |
| ORM | SQLAlchemy 2.0 | Works with SQLite and PostgreSQL |
| AI / LLM | OpenAI GPT-4o | Best for structured JSON outputs |
| Agent Framework | Custom (LangGraph-style) | Clear to understand for a POC |
| Database | SQLite → PostgreSQL | Easy dev, production upgrade path |
| Deployment | Docker-ready (see notes) | AWS ECS + RDS for production |
