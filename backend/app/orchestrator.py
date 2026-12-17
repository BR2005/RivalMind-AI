from datetime import datetime, timedelta
from threading import BoundedSemaphore, Lock

from .core import cfg, now, period, today
from .database import (
    CompanyProfile,
    Competitor,
    MonitoringSchedule,
    Recommendation,
    ResearchJob,
    ResearchSource,
    Session,
    Workspace,
    events,
    get,
    profile,
    put,
    rows,
    view,
)
from .forecasting import forecasts, issue, replay, verify_pending
from .memory import remember_events
from .reports import build_report
from .research.collect import Collector, discover, host
from .research.evidence import FIXTURES, extract, ingest
from .schemas import SAMPLE, Research
from .services import Search
from .strategy import advice, analyze, summarize

slots = BoundedSemaphore(max(1, cfg.max_concurrent_jobs))
locks = {}
guard = Lock()


def register(s, name, website):
    identity = host(website) if website else name.lower().strip()
    found = rows(s, Competitor, identity=identity)
    if found:
        if found[0].name.casefold() != name.casefold():
            raise ValueError(
                "This domain belongs to another tracked name. Use the registered company name."
            )
        return found[0]
    info = {}
    if cfg.demo_mode:
        if name not in FIXTURES:
            raise ValueError("Choose CyberNova, VelaGate or QuillPeak in the demo.")
        website = "https://" + name.lower() + ".example"
        identity = host(website)
        found = rows(s, Competitor, identity=identity)
        if found:
            return found[0]
        info = {
            "description": {
                "CyberNova": "AI security assessments for enterprise teams.",
                "VelaGate": "Identity and access management for growing companies.",
                "QuillPeak": "Compliance automation and audit workflows.",
            }[name],
            "industry": "Cybersecurity",
            "socials": {},
        }
    return put(s, Competitor, name=name, website=website, identity=identity, data=info)


def stage(s, j, name):
    j.stage = name
    j.data = {**j.data, "steps": [*j.data.get("steps", []), {"name": name, "at": now()}]}
    s.commit()


def new_job(s, spec, monitor=False, cid=None):
    return put(
        s,
        ResearchJob,
        company_id=cid,
        status="Queued",
        stage="Queued",
        data={"spec": spec.model_dump(mode="json"), "monitor": monitor},
    )


def run_job(job_id):
    with slots, Session() as s:
        j = get(s, ResearchJob, job_id)
        spec = Research.model_validate(j.data["spec"])
        s.info["job"] = job_id
        search = Search(s)
        collector = None
        try:
            j.status = "Running"
            stage(s, j, "Discovering company")
            choices = discover(spec, search)
            if not choices:
                raise ValueError("No reliable match. Provide the official website.")
            if len(choices) > 1 or (
                not cfg.demo_mode and not spec.website and not choices[0]["corroborated"]
            ):
                j.status = "Select company"
                j.data = {**j.data, "candidates": choices}
                stage(s, j, "Confirm the official domain")
                return
            website = choices[0]["website"]
            with guard:
                lock = locks.setdefault(host(website), Lock())
            with lock:
                c = register(s, spec.name, website)
                j.company_id = c.id
                stage(s, j, "Verifying official sources")
                collector = Collector(s, c, spec, search)
                collector.verify()
                start, end = period(spec)
                collector.collect(
                    start,
                    end,
                    lambda month: stage(s, j, "Researching historical activities · " + month),
                )
                stage(s, j, "Extracting evidence")
                raw = [r for x in collector.raw if (r := extract(x, start, end))]
                stage(s, j, "Removing duplicates")
                before = {e["id"] for e in events(s, c.id)}
                ids = ingest(s, c.id, raw)
                coverage = list(collector.coverage.values())
                for r in coverage:
                    put(
                        s,
                        ResearchSource,
                        company_id=c.id,
                        job_id=j.id,
                        platform=r["platform"],
                        url=r["url"],
                        status=r["status"],
                        data={"detail": r["detail"]},
                    )
                j.data = {
                    **j.data,
                    "plan": collector.plan,
                    "changes": collector.changes,
                    "warnings": collector.warnings,
                    "new_events": len(ids - before),
                }
                stage(
                    s,
                    j,
                    "Storing simulated memories"
                    if cfg.demo_mode
                    else "Storing Hindsight memories"
                    if cfg.hindsight_url
                    else "Hindsight not configured",
                )
                all_items = events(s, c.id)
                items = [
                    e
                    for e in all_items
                    if str(start) <= e["published"] <= str(end)
                    and (e["id"] in ids or any(x.get("manual") for x in e["sources"]))
                ]
                facts = [e for e in items if e["verified"]]
                prior = c.data.get("analysis")
                unchanged = j.data["monitor"] and prior and not (ids - before) and not collector.changes
                if not unchanged:
                    remember_events(s, c, items, profile(s))
                if cfg.demo_mode and not prior:
                    demo = replay(s, c, 6, True, items)
                    for f in demo["log"]:
                        issue(s, c.id, f)
                verify_pending(s, c.id, all_items, str(end if cfg.demo_mode else today()))
                stage(s, j, "Analysing strategic patterns")
                analysis = (
                    {**prior, "summary": summarize(facts), "engine": "Unchanged · prior assessment"}
                    if unchanged
                    else analyze(s, c, items, end if cfg.demo_mode else today(), spec.objective)
                )
                stage(s, j, "Generating product forecasts")
                if not cfg.demo_mode and not unchanged:
                    issue(s, c.id, analysis)
                recs = (
                    [view(r) for r in rows(s, Recommendation, company_id=c.id)[-2:]]
                    if unchanged
                    else advice(s, c, facts, analysis, analysis["recalled"])
                )
                c.data = {
                    **c.data,
                    "analysis": analysis,
                    "last_research": now(),
                    "last_objective": spec.objective,
                }
                if not cfg.demo_mode and not unchanged:
                    s.commit()
                stage(s, j, "Preparing intelligence report")
                report = build_report(
                    s, j, c, start, end, items, coverage, analysis, recs, forecasts(s, c.id)
                )
                j.status = "Completed"
                j.data = {**j.data, "report_id": report.id}
                j.finished = now()
                stage(s, j, "Completed")
        except Exception as exc:
            s.rollback()
            j = get(s, ResearchJob, job_id)
            j.status = "Failed"
            j.finished = now()
            j.error = (
                str(exc)[:450]
                if isinstance(exc, ValueError) and type(exc) is ValueError
                else f"{type(exc).__name__} during {j.stage}. Review provider settings and retry."
            )
            if collector:
                for r in collector.coverage.values():
                    put(
                        s,
                        ResearchSource,
                        company_id=j.company_id,
                        job_id=j.id,
                        platform=r["platform"],
                        url=r["url"],
                        status=r["status"],
                        data={"detail": r["detail"]},
                    )
            s.commit()
            if cfg.demo_mode:
                raise


def initialize(s):
    if s.get(Workspace, cfg.space):
        for job in rows(s, ResearchJob):
            if job.status in ("Running", "Queued"):
                job.status = "Failed"
                job.error = "Server restarted during research. Retry this job."
        s.commit()
        return
    s.add(Workspace(id=cfg.space))
    s.flush()
    pending = []
    if cfg.demo_mode:
        put(s, CompanyProfile, data=SAMPLE)
        pending = [new_job(s, Research(name=name)).id for name in FIXTURES]
    s.commit()
    for job_id in pending:
        run_job(job_id)


def schedule(s, cid, cadence):
    found = rows(s, MonitoringSchedule, company_id=cid)
    row = found[0] if found else put(s, MonitoringSchedule, company_id=cid)
    days = 1 if cadence == "Daily" else 7
    row.data = {
        "cadence": cadence,
        "next": (datetime.fromisoformat(now()) + timedelta(days=days)).isoformat()
        if cadence != "Paused"
        else None,
    }
    return view(row)


def monitor(s, c):
    spec = Research(name=c.name, website=c.website, duration="30d")
    job = new_job(s, spec, True, c.id)
    s.commit()
    return job


def tick():
    with Session() as s:
        for item in rows(s, MonitoringSchedule):
            if item.data["next"] and item.data["next"] <= now():
                schedule(s, item.company_id, item.data["cadence"])
                job = monitor(s, get(s, Competitor, item.company_id))
                run_job(job.id)
