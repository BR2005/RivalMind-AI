# RivalMind AI

**Remember the Past. Anticipate the Competition. Decide Smarter.**

Cyber Devils · Bharath Ram S

Founders can see a hiring announcement and still have no way to tell whether it signals a launch. RivalMind ties a forecast to dated evidence, checks subsequent announcements, remembers mistakes and records the business decisions that follow.

## First run

Use Python 3.11+ and Node 22. From the repository root in Windows PowerShell, install once.

~~~powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r backend\requirements-dev.txt
npm.cmd --prefix frontend ci
~~~

In one terminal start FastAPI.

~~~powershell
.\.venv\Scripts\python.exe -m uvicorn backend.app.main:app --host 127.0.0.1 --port 8000
~~~

In another terminal in the same directory start Vite.

~~~powershell
npm.cmd --prefix frontend run dev -- --host 127.0.0.1 --strictPort
~~~

Open [RivalMind](http://127.0.0.1:5173), [OpenAPI](http://127.0.0.1:8000/docs) or [health](http://127.0.0.1:8000/api/health). No account or keys are required for the offline demo. For other operating systems substitute the virtual environment's bin/python and npm.

## Demonstrate the difference

1. Edit the ISQUARE TECH SOLUTIONS example in Settings. Start six-month CyberNova research and open the saved report.
2. Click **Run Demo**. Pause in March and compare both policies in Evaluation Lab. An earlier hiring-based miss makes the memory-enabled policy wait.
3. Advance to April for the private beta, May for the price preview and June for the launch. Inspect the forecast log. A forecast with inadequate evidence remains unresolved.
4. Review Strategy Advisor. Record a decision, enter a baseline and updated value, then refresh the assessment. Inspect the recommendation, observation and lesson in Memory Explorer.

The demo contains 55 synthetic activities across CyberNova, VelaGate and QuillPeak. It uses a local simulation and reserved .example identifiers. It never calls a live provider. **Reset Demo** requires confirmation and recreates the demo workspace. [The original standalone replay](docs/LEGACY_REPLAY.md) remains available through RivalMind.html and server.py, independently of this app.

## System

~~~mermaid
flowchart LR
  UI[React dashboard] --> API[FastAPI]
  API --> Agent[Research orchestrator]
  Timer[APScheduler] --> Agent
  Agent --> Search[Tavily and public pages]
  Search --> Evidence[Dated observations and references]
  Evidence --> DB[(SQLAlchemy store)]
  DB --> Agent
  Agent <--> Memory[Hindsight retain, recall and reflect]
  Agent --> Rules[Evidence checks and Groq analysis]
  Rules --> DB
  DB --> Replay[Cutoff replay and comparison]
  DB --> Reports[Web, JSON and ReportLab PDF]
  API --> Decisions[Decisions and outcomes]
  Decisions --> DB
  Decisions --> Memory
~~~

The client uses Vite, React, TypeScript, Tailwind, a local shadcn-style Button, Radix, Lucide, Recharts, React Router, TanStack Query, Axios and Motion. The server uses FastAPI, Pydantic, SQLAlchemy, SQLite, HTTPX, BeautifulSoup, defusedxml, APScheduler, ReportLab and the official Python Hindsight client. A PostgreSQL driver is included. The tested store is SQLite.

## Configure live research

Copy .env.example to .env if it does not already exist. Keep it outside version control. Set DEMO_MODE=false and restart the API. The live workspace starts empty. Provide your founder profile, select New Research and supply a company name. Include the official website when discovery is unavailable or ambiguous.

| Capability | Server configuration |
| --- | --- |
| Public site and linked RSS | Supply the official site. Only accessible, dated and classifiable pages become facts. |
| Discovery and monthly search | TAVILY_API_KEY |
| Contextual memory | HINDSIGHT_URL for your Hindsight instance and HINDSIGHT_API_KEY when required |
| Model analysis and chat | GROQ_API_KEY and GROQ_MODEL for a JSON mode compatible model available to your account |
| Limits and estimates | MAX_SEARCH_CREDITS_PER_JOB, MAX_SEARCH_CALLS, MAX_PAGES, SEARCH_CACHE_HOURS, REQUEST_TIMEOUT and optional USD rates |

Connect an existing Hindsight server or cloud project following the [official Python guide](https://hindsight.ai/oss/sdks/python). Run one live job, inspect each operation in Memory Explorer and check that recalled content actually references the company. Read [Hindsight setup](HINDSIGHT_INTEGRATION.md) for the opt-in test. Official [Tavily search](https://docs.tavily.com/documentation/api-reference/endpoint/search) and [Groq structured output](https://console.groq.com/docs/structured-outputs) documentation informed the adapters. The other provider variables are reserved for extensions.

## Verification

~~~powershell
.\.venv\Scripts\python.exe -m pytest -q
.\.venv\Scripts\ruff.exe check backend
npm.cmd --prefix frontend run typecheck
npm.cmd --prefix frontend run lint
npm.cmd --prefix frontend run build
.\.venv\Scripts\python.exe scripts\browser_tests.py
~~~

Browser tests launch temporary localhost servers on 8019 and 5189. They use Chrome on Windows or CHROME_PATH. See [Windows setup](SETUP_WINDOWS.md) for alternatives.

## Boundaries and next steps

This is a local, single-owner MVP with no account system. Keep it on loopback or behind private access controls. A verified observation means a dated official source or an explicit founder check. It does not prove the claim is true. Search snippets are review candidates. Calendar coverage, access restrictions, heuristics and provider recall can limit results. Missing evidence cannot prove absence. Real provider status, unsupported extensions and validation results are listed in [project status](PROJECT_STATUS.md).

Future work includes richer entity matching, authorized social APIs, stronger semantic deduplication, independent forecast calibration and durable workers for multi-user deployments.

## Further reading

[Architecture](ARCHITECTURE.md) · [API reference](API_DOCUMENTATION.md) · [Evaluation](EVALUATION.md) · [Deployment](DEPLOYMENT.md) · [Three-minute script](DEMO_SCRIPT.md) · [Judges’ questions](JUDGES_QA.md) · [Band and submission checklist](CONTENT_GUIDE_CHECKLIST.md) · [Plan](PROJECT_PLAN.md) · [Tasks](TASKS.md)
