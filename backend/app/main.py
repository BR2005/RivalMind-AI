import re
from collections import defaultdict, deque
from contextlib import asynccontextmanager
from datetime import date, datetime
from time import monotonic
from typing import Annotated
from urllib.parse import urlsplit

from apscheduler.schedulers.background import BackgroundScheduler
from fastapi import BackgroundTasks, Depends, FastAPI, HTTPException, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse, Response
from sqlalchemy.exc import IntegrityError
from starlette.middleware.trustedhost import TrustedHostMiddleware

from . import database as db
from . import forecasting as forecast
from . import memory, strategy
from . import orchestrator as agent
from . import schemas as forms
from .core import DEMO_LABEL, cfg, now, today
from .database import events, get, put, rows, view
from .reports import pdf
from .research.evidence import FIXTURES, extract, ingest, timeline
from .research.web import check_url
from .services import costs


@asynccontextmanager
async def lifespan(app):
    db.Base.metadata.create_all(db.engine)
    with db.Session() as s:
        agent.initialize(s)
    scheduler = BackgroundScheduler(timezone="UTC")
    scheduler.add_job(agent.tick, "interval", minutes=1, max_instances=1)
    scheduler.start()
    yield
    scheduler.shutdown(wait=False)


app = FastAPI(title="RivalMind AI", version="1.0", lifespan=lifespan)
S = Annotated[db.Session, Depends(db.session)]
origins = {
    cfg.frontend_url,
    cfg.backend_url,
    "http://127.0.0.1:5173",
    "http://localhost:5173",
    "http://127.0.0.1:8000",
    "http://localhost:8000",
}
app.add_middleware(
    TrustedHostMiddleware, allowed_hosts=list({urlsplit(o).hostname for o in origins} | {"testserver"})
)
app.add_middleware(
    CORSMiddleware,
    allow_origins=list(origins),
    allow_methods=["GET", "POST", "PUT"],
    allow_headers=["Content-Type"],
)
visits = defaultdict(deque)


@app.middleware("http")
async def limits(req: Request, call_next):
    times = visits[req.client.host if req.client else "local"]
    t = monotonic()
    while times and t - times[0] > 60:
        times.popleft()
    if len(times) >= cfg.requests_per_minute:
        return JSONResponse({"detail": "Rate limit reached. Wait a minute."}, 429)
    times.append(t)
    if req.headers.get("origin") and req.headers["origin"] not in origins:
        return JSONResponse({"detail": "Origin denied."}, 403)
    if req.method in ("POST", "PUT"):
        if req.headers.get("content-type", "").split(";")[0] != "application/json":
            return JSONResponse({"detail": "JSON required."}, 415)
        length = req.headers.get("content-length", "")
        if not length.isdigit() or int(length) > 50000:
            return JSONResponse({"detail": "Request too large."}, 413)
    res = await call_next(req)
    res.headers["Cache-Control"] = "no-store"
    res.headers["X-Content-Type-Options"] = "nosniff"
    return res


@app.exception_handler(ValueError)
async def value_error(_, exc):
    return JSONResponse({"detail": str(exc)[:400]}, 422)


@app.exception_handler(IntegrityError)
async def conflict(_, exc):
    return JSONResponse({"detail": "Concurrent update. Refresh and retry."}, 409)


@app.get("/api/health")
def health():
    return {"status": "ok", "mode": cfg.space}


@app.get("/api/integrations/status")
@app.get("/api/memory/status")
def integrations(s: S):
    def provider(ok):
        return "Offline" if cfg.demo_mode else "Configured" if ok else "Not configured"

    return dict(
        mode=DEMO_LABEL if cfg.demo_mode else "Live research",
        demo=cfg.demo_mode,
        hindsight=memory.status(s),
        groq=provider(cfg.groq_api_key and cfg.groq_model),
        tavily=provider(cfg.tavily_api_key),
        periods=[b.isoformat() for a, b in forecast.periods()],
    )


@app.get("/api/company")
def company(s: S):
    return db.profile(s)


@app.put("/api/company")
@app.post("/api/company")
def save_profile(s: S, x: forms.Profile):
    data = x.model_dump() | {"example": False}
    if data["website"]:
        check_url(data["website"], False)
    current = rows(s, db.CompanyProfile)
    if current:
        current[0].data = data
    else:
        put(s, db.CompanyProfile, data=data)
    for c in rows(s, db.Competitor):
        memory.operate(
            s,
            c.id,
            "retain",
            f"Competitor: {c.name} {c.website}. Founder preferences: {data}",
            "identity",
        )
    return data


@app.post("/api/competitors")
def register(s: S, x: forms.Company):
    if x.website:
        check_url(x.website, not cfg.demo_mode)
    return view(agent.register(s, x.name, x.website))


@app.get("/api/competitors")
def competitors(s: S):
    return [view(x) for x in rows(s, db.Competitor)]


@app.get("/api/competitors/{id}")
def competitor(s: S, id: str):
    return view(get(s, db.Competitor, id))


@app.post("/api/research/start")
def start(s: S, x: forms.Research, bg: BackgroundTasks):
    if cfg.demo_mode:
        x.name = next((n for n in FIXTURES if x.name.lower() == n.lower()), "")
        if not x.name:
            raise ValueError(
                "Select a fictional demo company. Set DEMO_MODE=false to research public companies."
            )
    if (
        sum(j.status in ("Queued", "Running") for j in rows(s, db.ResearchJob))
        >= cfg.max_concurrent_jobs
    ):
        raise HTTPException(429, "All research slots are busy. Retry shortly.")
    j = agent.new_job(s, x)
    s.commit()
    bg.add_task(agent.run_job, j.id)
    return view(j)


@app.get("/api/research/{id}/status")
def job(s: S, id: str):
    return view(get(s, db.ResearchJob, id))


@app.get("/api/research/{id}/results")
def results(s: S, id: str):
    j = get(s, db.ResearchJob, id)
    if j.status != "Completed":
        raise HTTPException(409, "Report is not ready.")
    return view(get(s, db.Report, j.data["report_id"]))


def selected(s, model, cid):
    if cid:
        get(s, db.Competitor, cid)
    return rows(s, model, **({"company_id": cid} if cid else {}))


@app.get("/api/events")
def event_list(s: S, company_id: str | None = None, start: date = date.min, end: date = date.max):
    return [
        db.evidence(x)
        for x in selected(s, db.Event, company_id)
        if str(start) <= x.published <= str(end)
    ]


@app.post("/api/events")
def manual(s: S, x: forms.Manual):
    c = get(s, db.Competitor, x.company_id)
    check_url(x.url, not cfg.demo_mode)
    item = extract(
        {
            **x.model_dump(mode="json"),
            "manual": True,
            "platform": "Manual",
            "quality": "Founder verified" if x.verified else "Needs review",
            "synthetic": cfg.demo_mode,
        },
        date.min,
        date(2026, 6, 30) if cfg.demo_mode else today(),
    )
    if not item or (cfg.demo_mode and x.published < date(2026, 1, 1)):
        raise ValueError("Provide a dated, safe observation within the workspace period.")
    ids = ingest(s, c.id, [item])
    all_items = events(s, c.id)
    memory.remember_events(s, c, [e for e in all_items if e["id"] in ids], db.profile(s))
    forecast.verify_pending(s, c.id, all_items, "2026-06-30" if cfg.demo_mode else str(today()))
    return {"ids": list(ids)}


@app.get("/api/timeline")
def months(s: S, company_id: str, start: date | None = None, end: date | None = None):
    intervals = forecast.periods()
    start = start or intervals[0][0]
    end = end or intervals[-1][1]
    if start > end or (end - start).days > 730:
        raise ValueError("Choose a date range up to two years.")
    return timeline(event_list(s, company_id, start, end), start, end)


@app.get("/api/sources")
def sources(s: S, company_id: str | None = None):
    return [view(x) for x in selected(s, db.ResearchSource, company_id)]


@app.post("/api/monitor/run")
def monitor(s: S, x: forms.Target, bg: BackgroundTasks):
    c = get(s, db.Competitor, x.company_id)
    if not c.website:
        raise ValueError("Research the official domain before monitoring.")
    if any(j.status in ("Running", "Queued") for j in rows(s, db.ResearchJob, company_id=c.id)):
        raise HTTPException(409, "Research is already running for this competitor.")
    j = agent.monitor(s, c)
    bg.add_task(agent.run_job, j.id)
    return view(j)


@app.post("/api/monitor/schedule")
def schedule(s: S, x: forms.Schedule):
    c = get(s, db.Competitor, x.company_id)
    if not c.website:
        raise ValueError("An official website is required.")
    return agent.schedule(s, c.id, x.cadence)


@app.get("/api/monitor/history")
def history(s: S, company_id: str | None = None):
    return dict(
        schedules=[view(x) for x in selected(s, db.MonitoringSchedule, company_id)],
        runs=[view(x) for x in selected(s, db.ResearchJob, company_id) if x.data["monitor"]],
    )


@app.get("/api/forecasts")
def prediction_list(s: S, company_id: str | None = None):
    companies = [get(s, db.Competitor, company_id)] if company_id else rows(s, db.Competitor)
    return [f for c in companies for f in forecast.forecasts(s, c.id)]


@app.post("/api/forecasts/generate")
@app.post("/api/recommendations/generate")
def generate(s: S, x: forms.Target):
    c = get(s, db.Competitor, x.company_id)
    facts = [e for e in events(s, c.id) if e["verified"]]
    stamp = date(2026, 6, 30) if cfg.demo_mode else today()
    forecast.verify_pending(s, c.id, facts, str(stamp))
    analysis = strategy.analyze(
        s, c, facts, stamp, c.data.get("last_objective", "Competitive intelligence")
    )
    forecast.issue(s, c.id, analysis)
    c.data = {**c.data, "analysis": analysis}
    return {
        "analysis": analysis,
        "recommendations": strategy.advice(s, c, facts, analysis, analysis["recalled"]),
    }


@app.post("/api/forecasts/{id}/verify")
def verify(s: S, id: str, x: forms.Verify):
    f = get(s, db.Prediction, id)
    linked = [get(s, db.Event, i) for i in x.event_ids]
    if any(
        e.company_id != f.company_id or not e.verified or not f.issued < e.published <= f.deadline
        for e in linked
    ):
        raise ValueError("Choose verified evidence for this competitor within the forecast window.")
    return forecast.record_outcome(
        s,
        f,
        dict(
            status=x.status,
            observed=max(e.published for e in linked),
            event_ids=x.event_ids,
            lesson=x.reason + (" " + forecast.LESSON if x.status == "Incorrect" else ""),
            manual=True,
        ),
    )


@app.get("/api/memory/history")
def memories(s: S, company_id: str | None = None):
    return [view(x) for x in selected(s, db.MemoryReference, company_id)]


@app.post("/api/memory/recall")
def recall(s: S, x: forms.Question):
    return memory.operate(s, get(s, db.Competitor, x.company_id).id, "recall", x.query)


@app.post("/api/memory/reflect")
def reflect(s: S, x: forms.Question):
    c = get(s, db.Competitor, x.company_id)
    return memory.operate(s, c.id, "reflect", x.query, simulation=strategy.summarize(events(s, c.id)))


@app.get("/api/recommendations")
def recommendations(s: S, company_id: str | None = None):
    return [view(x) for x in selected(s, db.Recommendation, company_id)]


@app.post("/api/decisions")
def decide(s: S, x: forms.Decision):
    rec = get(s, db.Recommendation, x.recommendation_id)
    row = put(
        s,
        db.FounderDecision,
        company_id=rec.company_id,
        recommendation_id=rec.id,
        data=x.model_dump() | {"title": rec.data["title"], "metric": rec.data["metric"]},
    )
    memory.operate(
        s,
        rec.company_id,
        "retain",
        f"Founder decision on {row.created}: {row.data}",
        "decision-" + row.id,
    )
    return view(row)


@app.post("/api/outcomes")
def record(s: S, x: forms.Outcome):
    d = get(s, db.FounderDecision, x.decision_id)
    if not d.created[:10] <= str(x.date_observed) <= str(today()):
        raise ValueError("Outcome must fall between the decision and today (UTC).")
    change = round((x.updated - x.baseline) * 100 / abs(x.baseline), 2) if x.baseline else None
    row = put(
        s,
        db.BusinessOutcome,
        company_id=d.company_id,
        decision_id=d.id,
        data=x.model_dump(mode="json") | {"change": change},
    )
    memory.operate(
        s,
        d.company_id,
        "retain",
        f"Business outcome following {d.data['title']}: {row.data}. Causality unknown.",
        "business-" + row.id,
    )
    return view(row)


@app.get("/api/decisions")
def decisions(s: S):
    return dict(
        decisions=[view(r) for r in rows(s, db.FounderDecision)],
        outcomes=[view(r) for r in rows(s, db.BusinessOutcome)],
    )


@app.post("/api/replay/start")
@app.post("/api/replay/advance")
def replay(s: S, x: forms.Replay):
    if x.month > len(forecast.periods()):
        raise ValueError("Month exceeds the timeline.")
    return forecast.replay(s, get(s, db.Competitor, x.company_id), x.month, x.memory)


@app.post("/api/evaluation/compare")
def compare(s: S, x: forms.Replay):
    c = get(s, db.Competitor, x.company_id)
    if x.month > len(forecast.periods()):
        raise ValueError("Month exceeds the timeline.")
    data = {key: forecast.replay(s, c, x.month, on) for key, on in [("off", False), ("on", True)]}
    if cfg.demo_mode:
        cases = []
        for company in rows(s, db.Competitor):
            if company.id == c.id:
                arms = data
            else:
                arms = {
                    key: forecast.replay(s, company, x.month, on)
                    for key, on in [("off", False), ("on", True)]
                }
            cases.append({"name": company.name, **{key: arms[key]["metrics"] for key in ("off", "on")}})
        data["cases"] = cases
    return view(put(s, db.EvaluationRun, company_id=c.id, data=data))


@app.get("/api/evaluation/results")
def evaluation(s: S, company_id: str | None = None):
    return [view(r) for r in selected(s, db.EvaluationRun, company_id)[-10:]]


@app.post("/api/chat")
def chat(s: S, x: forms.Question):
    c = get(s, db.Competitor, x.company_id)
    start, end = str(x.start or date.min), str(x.end or date.max)
    if end < start:
        raise ValueError("Invalid research period.")
    if re.search(r"greatest threat|biggest threat|highest risk|most threatening", x.query, re.I):
        portfolios = []
        for company in rows(s, db.Competitor)[:10]:
            facts = [
                e
                for e in events(s, company.id, start, end)
                if e["verified"] and (cfg.demo_mode or e["created"][:10] <= end)
            ]
            portfolios.append((company, facts))
        return strategy.compare_threats(s, x, portfolios)
    log = [
        f
        for f in forecast.forecasts(s, c.id)
        if start <= f["issued"] <= end and (not f["observed"] or f["observed"] <= end)
    ]
    if not cfg.demo_mode and x.end and x.end < today():
        log = [
            f
            for f in log
            if f["created"][:10] <= end and all(h["created"][:10] <= end for h in f["history"])
        ]
        return strategy.ask(
            s, c, x, [e for e in events(s, c.id, start, end) if e["created"][:10] <= end], log
        )
    return strategy.ask(s, c, x, events(s, c.id, start, end), log)


@app.post("/api/scenario")
def simulate(s: S, x: forms.Scenario):
    return strategy.scenario(s, x)


@app.get("/api/reports")
def reports(s: S):
    return [
        {
            k: v
            for k, v in view(r).items()
            if k
            in ("id", "company_id", "job_id", "company", "generated", "mode", "start", "end", "usage")
        }
        for r in rows(s, db.Report)
    ]


@app.get("/api/reports/{id}/json")
def report(s: S, id: str):
    return view(get(s, db.Report, id))


@app.get("/api/reports/{id}/pdf")
def download(s: S, id: str):
    return Response(
        pdf(report(s, id)),
        media_type="application/pdf",
        headers={"Content-Disposition": f'attachment; filename="RivalMind-{id[:8]}.pdf"'},
    )


@app.get("/api/usage")
def usage(s: S):
    records = [view(x) for x in rows(s, db.APIUsage)]
    month = [x for x in records if x["created"][:7] == now()[:7]]
    jobs = [
        {
            "name": x.data["spec"]["name"],
            "status": x.status,
            "seconds": round(
                (
                    datetime.fromisoformat(x.finished) - datetime.fromisoformat(x.created)
                ).total_seconds(),
                2,
            )
            if x.finished
            else None,
            **costs([e for e in records if e["job_id"] == x.id]),
        }
        for x in rows(s, db.ResearchJob)
    ]
    import calendar

    current = today()
    estimate = costs(month)
    factor = calendar.monthrange(current.year, current.month)[1] / current.day
    projection = {k: round(v * factor, 6) if v is not None else None for k, v in estimate.items()}
    return dict(total=costs(records), month=estimate, projection=projection, jobs=jobs)


@app.get("/api/dashboard")
def dashboard(s: S):
    companies = competitors(s)
    facts = event_list(s)
    log = prediction_list(s)
    return dict(
        status=integrations(s),
        profile=company(s),
        companies=companies,
        events=facts,
        forecasts=log,
        metrics=forecast.metrics(log, facts),
        recommendations=recommendations(s),
        reports=reports(s),
        sources=sources(s),
        matrix={
            c["id"]: strategy.matrix([e for e in facts if e["company_id"] == c["id"]])
            for c in companies
        },
        **decisions(s),
    )


@app.post("/api/demo/reset")
def reset(s: S, x: forms.Reset):
    if not cfg.demo_mode:
        raise HTTPException(403, "Cannot reset live records.")
    if any(j.status in ("Running", "Queued") for j in rows(s, db.ResearchJob)):
        raise HTTPException(409, "Wait for running research to finish.")
    s.delete(s.get(db.Workspace, "demo"))
    s.commit()
    agent.initialize(s)
    return health()
