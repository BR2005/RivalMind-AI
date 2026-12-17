import re
from collections import Counter
from datetime import date
from time import perf_counter

from dateutil.relativedelta import relativedelta

from .core import cfg, digest, month_range, today
from .database import (
    APIUsage,
    Prediction,
    PredictionEvidence,
    PredictionOutcome,
    events,
    put,
    rows,
    view,
)
from .memory import historical_recall, operate

LESSON = "Hiring alone led to an incorrect forecast. Require two distinct signals, including a beta or pricing preview."
QUERY = "What incorrect forecasts, hiring mistakes, beta signals, founder decisions and business outcomes should influence the next launch assessment?"
PRODUCTS = {
    "CyberNova": "Enterprise AI scanner",
    "VelaGate": "Enterprise identity plan",
    "QuillPeak": "Enterprise compliance dashboard",
}


def due(stamp):
    return (stamp + relativedelta(months=1, day=31)).isoformat()


def assess(name, items, stamp, memories, strict_live=False):
    cutoff = stamp.replace(day=1) - relativedelta(months=2)
    recent = [e for e in items if e["verified"] and cutoff.isoformat() <= e["published"] <= str(stamp)]
    current = [e for e in recent if e["published"][:7] == str(stamp)[:7]]
    prior_miss = any(
        re.search(
            r"incorrect|missed forecast|hiring alone|failed prediction|wrong forecast", m, re.IGNORECASE
        )
        for m in memories
    )
    signals = [
        e
        for e in recent
        if e["kind"] in ("hire", "price", "beta", "research", "tech", "partner")
        and (strict_live or e["kind"] in ("hire", "price", "beta"))
    ]
    kinds = {e["kind"] for e in signals}
    opposed = [e["id"] for e in recent if e["kind"] == "no"]
    yes = any(e["kind"] == "yes" for e in current)
    no = any(e["kind"] == "no" for e in current)
    action = "Monitor release notes and look for independent product or pricing evidence."
    state = "Abstain"
    reason = (
        "Insufficient evidence. Look for a dated beta, plan preview or corroborating product signal."
    )
    if yes and no:
        state, reason = (
            "Requires human review",
            "Conflicting launch and cancellation signals require source review.",
        )
    elif yes:
        state, reason = (
            "Launch observed",
            "Public availability was observed. Check scope before changing your offer.",
        )
        action = "Compare the released capabilities with customer requests."
    elif no:
        state, reason = "Contrary evidence", "A dated announcement challenges the launch assumption."
    elif any(e in current for e in signals):
        threshold = 2 if prior_miss or strict_live else 1
        if strict_live and prior_miss:
            threshold = 3
        if (
            len(kinds) >= threshold
            and (threshold == 1 or kinds & {"beta", "price"})
            and (
                not strict_live
                or len(
                    {src["url"] for x in signals for src in x["sources"] if src.get("verified", True)}
                )
                >= 2
            )
        ):
            state = "Forecast"
            reason = (
                (
                    "The additional evidence meets the revised threshold."
                    if prior_miss
                    else "The available signals meet the initial threshold."
                )
                + " Evidence includes "
                + ", ".join(
                    {
                        "hire": "hiring",
                        "beta": "beta access",
                        "price": "a pricing preview",
                        "tech": "technology changes",
                        "partner": "partnerships",
                    }.get(k, k)
                    for k in sorted(kinds)
                )
                + "."
            )
            action = "Test buyer demand and prepare a comparison. Avoid promising a launch date."
        elif prior_miss:
            reason = (
                "Three distinct signal types and two sources are now required."
                if strict_live
                else "Hiring has resumed, but no beta or pricing preview corroborates a launch."
            )
    title = (
        PRODUCTS.get(name, "New paid product offering")
        if not strict_live
        else "New paid product offering"
    )
    return dict(
        state=state,
        reason=reason,
        action=action,
        lesson=LESSON if prior_miss else "",
        product=title,
        company=name,
        issued=str(stamp),
        deadline=due(stamp),
        criteria=f"{name} announces public availability of {title.lower()} by the deadline.",
        features=[e["title"] for e in signals[-3:]],
        customers="Enterprise buyers" if not strict_live else "Unverified",
        business_model="Possible paid subscription",
        direction="Expansion into managed business accounts"
        if not strict_live
        else "Possible commercial release",
        evidence_ids=[e["id"] for e in signals],
        contradictions=opposed,
        strength=("Strong" if len(kinds) >= 3 else "Moderate" if len(kinds) >= 2 else "Weak")
        if state == "Forecast"
        else "Insufficient",
        alternative="Hiring may support existing services. A beta may remain private.",
        uncertainty="Timing and general availability are unconfirmed.",
    )


def outcome(f, items, asof, live=False):
    later = [
        e
        for e in items
        if e["verified"]
        and f["issued"] < e["published"] <= min(f["deadline"], asof)
        and e["kind"] in ("yes", "no")
    ]
    kinds = {e["kind"] for e in later}
    if len(kinds) > 1:
        status = "Requires human review"
    elif kinds:
        status = "Confirmed" if "yes" in kinds else "Incorrect"
        if live:
            # A generic launch or cancellation is never enough for automatic attribution.
            match = [
                e
                for e in later
                if f["product"].lower() in e["title"].lower()
                and e["quality"] in ("Official page", "Official feed")
            ]
            if not match or (
                status == "Incorrect"
                and not any(
                    re.search(r"cancelled|canceled|will not launch", e["title"], re.IGNORECASE)
                    for e in match
                )
            ):
                status = "Requires human review"
            else:
                later = match
    elif asof >= f["deadline"]:
        status = "Unresolved"
    else:
        return None
    return dict(
        status=status,
        observed=later[0]["published"] if later else f["deadline"],
        event_ids=[e["id"] for e in later],
        lesson=LESSON
        if status == "Incorrect"
        else "No decisive evidence by the deadline."
        if status == "Unresolved"
        else "Check product identity and conflicting sources."
        if status == "Requires human review"
        else "Public launch evidence matched the forecast.",
    )


def metrics(log, items):
    count = Counter(f["status"] for f in log)
    complete = count["Confirmed"] + count["Partially confirmed"] + count["Incorrect"]
    wins = [f for f in log if f["status"] == "Confirmed"]
    lead = [(date.fromisoformat(f["observed"]) - date.fromisoformat(f["issued"])).days for f in wins]
    hits = {i for f in wins for i in f.get("event_ids", [])}
    return dict(
        total=len(log),
        resolved=complete,
        confirmed=len(wins),
        partial=count["Partially confirmed"],
        incorrect=count["Incorrect"],
        pending=count["Pending"],
        unresolved=count["Unresolved"],
        review=count["Requires human review"],
        precision=round(100 * len(wins) / complete, 1) if complete else None,
        resolution=round(100 * complete / len(log), 1) if log else None,
        missed=sum(e["verified"] and e["kind"] == "yes" and e["id"] not in hits for e in items),
        lead=round(sum(lead) / len(lead), 1) if lead else None,
    )


def periods():
    if cfg.demo_mode:
        return list(month_range(date(2026, 1, 1), date(2026, 6, 30)))
    return list(month_range(today().replace(day=1) - relativedelta(months=11), today()))


def replay(s, company, month, memory, items=None):
    start = perf_counter()
    calendar = periods()[:month]
    end = calendar[-1][1]
    if items is None:
        items = events(s, company.id, str(calendar[0][0]), str(end))
    log = []
    history = []
    bank_status = "Off"
    baseline = len(rows(s, APIUsage, provider="Hindsight")) if memory and not cfg.demo_mode else 0
    for left, right in calendar:
        visible = []
        for e in items:
            if not e["verified"] or e["published"] > str(right):
                continue
            sources = [
                x
                for x in e["sources"]
                if x["published"] <= str(right)
                and (x.get("synthetic") or x["created"][:10] <= str(right))
                and x["verified"]
            ]
            if sources:
                first = min(sources, key=lambda ref: ref["published"])
                visible.append(
                    {
                        **e,
                        "sources": sources,
                        "title": first["title"],
                        "published": first["published"],
                        "kind": first.get("kind", e["kind"]),
                        "category": first.get("category", e["category"]),
                        "quality": first["quality"],
                    }
                )
        current = [e for e in visible if e["published"] >= str(left)]
        for f in log:
            if f["status"] == "Pending":
                update = outcome(f, visible, str(right), not cfg.demo_mode)
                if update:
                    f.update(update)
                    history.append(
                        f"{f['issued']} {f['product']} forecast: {f['status']}. {f['lesson']}"
                    )
        recalled = []
        if memory:
            if cfg.demo_mode:
                recalled = history.copy()
                bank_status = "Offline simulation"
            elif history:
                result = historical_recall(s, company.id, str(right), history, QUERY)
                bank_status = result["status"]
                recalled = result["results"]
                if not recalled and bank_status == "Live Hindsight":
                    bank_status = "Live Hindsight · empty recall"
            else:
                bank_status = "No earlier records"
        usable = visible if memory and (cfg.demo_mode or recalled) else current
        analysis = assess(company.name, usable, right, recalled, not cfg.demo_mode)
        if analysis["state"] == "Forecast":
            log.append({**analysis, "status": "Pending", "lesson": ""})
            history.append(f"{right} hypothesis: {analysis['product']} by {analysis['deadline']}")
        history.extend(f"{e['published']} {e['title']}" for e in current)
    calls = (
        rows(s, APIUsage, provider="Hindsight")[baseline:]
        if baseline or (memory and not cfg.demo_mode)
        else []
    )
    tokens = (
        sum(r.data["tokens"] for r in calls)
        if all(r.data.get("tokens") is not None for r in calls)
        else None
    )
    estimate = (
        round(len(calls) * cfg.memory_operation_usd, 6)
        if cfg.memory_operation_usd is not None
        else None
        if calls
        else 0
    )
    return {
        "month": len(calendar),
        "asof": str(end),
        "memory": memory,
        "mode": bank_status,
        "items": usable,
        "current": current,
        "analysis": analysis,
        "log": log,
        "recalled": recalled,
        "metrics": metrics(log, visible),
        "ms": round((perf_counter() - start) * 1000, 2),
        "tokens": tokens,
        "usd": estimate,
    }


def forecasts(s, cid):
    result = []
    for f in rows(s, Prediction, company_id=cid):
        changes = [view(x) for x in f.outcomes]
        latest = changes[-1] if changes else {}
        result.append(
            {
                **view(f),
                "status": latest.get("status", "Pending"),
                "observed": latest.get("observed"),
                "event_ids": latest.get("event_ids", []),
                "history": changes,
            }
        )
    return result


def record_outcome(s, f, result):
    item = put(
        s,
        PredictionOutcome,
        company_id=f.company_id,
        prediction_id=f.id,
        status=result["status"],
        observed=result["observed"],
        data={k: v for k, v in result.items() if k not in ("status", "observed")},
    )
    s.expire(f, ["outcomes"])
    operate(
        s,
        f.company_id,
        "retain",
        f"{f.issued} forecast for {f.data['product']} was {item.status} as of {item.observed}. {result['lesson']}",
        "outcome-" + item.id,
        result["event_ids"],
    )
    return view(item)


def verify_pending(s, cid, items, asof):
    for f in rows(s, Prediction, company_id=cid):
        last = f.outcomes[-1] if f.outcomes else None
        if last and last.status not in ("Unresolved", "Requires human review"):
            continue
        result = outcome(view(f), items, asof, not cfg.demo_mode)
        if result and (
            not last or (last.status, last.data["event_ids"]) != (result["status"], result["event_ids"])
        ):
            record_outcome(s, f, result)


def issue(s, cid, analysis):
    if analysis["state"] != "Forecast":
        return
    sig = digest(analysis["issued"] + analysis["product"] + str(analysis["evidence_ids"]))
    if rows(s, Prediction, company_id=cid, signature=sig):
        return
    previous = rows(s, Prediction, company_id=cid)
    f = put(
        s,
        Prediction,
        company_id=cid,
        issued=analysis["issued"],
        deadline=analysis["deadline"],
        signature=sig,
        data={
            k: v for k, v in analysis.items() if k not in ("status", "observed", "event_ids", "lesson")
        }
        | {"revision_of": previous[-1].id if previous else None},
    )
    for eid in set(analysis["evidence_ids"] + analysis["contradictions"]):
        put(
            s,
            PredictionEvidence,
            prediction_id=f.id,
            event_id=eid,
            data={"contradiction": eid in analysis["contradictions"]},
        )
    operate(
        s,
        cid,
        "retain",
        f"Hypothesis issued {f.issued}: {analysis['company']} may release {analysis['product']} by {f.deadline}. {analysis['reason']}",
        "forecast-" + f.id,
        analysis["evidence_ids"],
    )
