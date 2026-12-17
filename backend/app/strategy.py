import re
from collections import Counter
from datetime import timedelta

from .core import cfg, today
from .database import (
    BusinessOutcome,
    FounderDecision,
    Recommendation,
    profile,
    put,
    rows,
    view,
)
from .forecasting import QUERY, assess
from .memory import operate
from .services import clean, groq


def summarize(items):
    groups = Counter(x["category"] for x in items if x["verified"])
    return (
        ", ".join(f"{n} × {k.lower()}" for k, n in groups.most_common(4))
        or "No verified activity in this period."
    )


def context(items):
    return [
        {
            "id": e["id"],
            "date": e["published"],
            "category": e["category"],
            "fact": clean(e["title"]),
            "excerpt": clean(next((r["excerpt"] for r in e["sources"] if r["verified"]), "")[:280]),
        }
        for e in items[-30:]
        if e["verified"]
    ]


def advice(s, company, items, analysis, memories):
    if not items:
        return []
    p = profile(s)
    who = p.get("customers") or "target buyers"
    market = p.get("market") or "your market"
    goal = p.get("objectives") or "validate customer demand"
    product = p.get("products") or "your product"
    price = p.get("pricing") or "current pricing"
    budget = p.get("budget") or "existing resources"
    trigger = next(
        (e for e in reversed(items) if e["kind"] in ("price", "yes", "market", "beta")), items[-1]
    )
    critical = trigger["kind"] == "yes" and (
        not p.get("industry")
        or any(
            word in (company.data.get("industry", "") + " " + trigger["title"]).lower()
            for word in p["industry"].lower().split()
            if len(word) > 3
        )
    )
    decisions = rows(s, FounderDecision, company_id=company.id)
    outcomes = rows(s, BusinessOutcome, company_id=company.id)
    last = outcomes[-1].data if outcomes else None
    feedback = next(
        (m for m in memories if "founder decision" in m.lower() or "business outcome" in m.lower()), ""
    )
    if last:
        feedback = f"Last observed {last['metric']}: {last['baseline']:g} to {last['updated']:g}. Check other influences before scaling."
    elif decisions:
        feedback = "Review the earlier decision first: " + decisions[-1].data["reason"]
    action = analysis.get("suggestion") or (
        f"Interview five {who} in {market}. Compare their priorities with {product} and test one differentiator on a landing page."
    )
    if last:
        action = (
            "Repeat the trial with a comparison group before expanding it. "
            if last["updated"] > last["baseline"]
            else "Investigate why the prior metric did not increase before repeating the trial. "
        ) + action
    elif decisions and decisions[-1].data["decision"] == "Rejected":
        action = (
            "Review the rejection and validate a different offer with "
            + who
            + " before revisiting a trial."
        )
    ideas = [
        (
            "Test a focused trial for " + who,
            action,
            "Trial-to-paid conversion",
            "An open-ended trial could increase support costs.",
            "Pilot with existing prospects first.",
        ),
        (
            "Validate pricing before matching " + company.name,
            f"Show {who} two packaging options alongside {price}. Track objections against your goal: {goal}.",
            "Qualified demos per week",
            "A discount could erode margins.",
            "Test a guided demo with unchanged pricing.",
        ),
    ]
    result = []
    for i, (title, action, metric, risk, alternative) in enumerate(ideas):
        fact = next((e for e in reversed(items) if e["kind"] == "price"), trigger) if i else trigger
        data = dict(
            title=title,
            company=company.name,
            justification=f"{company.name}: {fact['title']}. Test relevance to {who} in {market}. Objective: {goal}.",
            impact="High" if critical and not i else "Moderate",
            effort="Low" if not i else "Medium",
            risk=risk,
            alternative=alternative,
            action=action + f" Budget constraint: {budget}.",
            metric=metric,
            review=str(today() + timedelta(days=30)),
            evidence_ids=[fact["id"]],
            feedback=feedback,
            threat=critical and not i,
        )
        existing = rows(s, Recommendation, company_id=company.id)
        rec = next((x for x in existing if x.data == data), None)
        if not rec:
            rec = put(s, Recommendation, company_id=company.id, data=data)
            operate(
                s,
                company.id,
                "retain",
                f"Recommendation for {p.get('name', 'founder')}: {title}. {action}. Measure {metric}.",
                "recommendation-" + rec.id,
                [fact["id"]],
            )
        result.append(view(rec))
    return result


def analyze(s, c, items, stamp, objective):
    items = [e for e in items if e["verified"]]
    recalled = operate(s, c.id, "recall", QUERY)
    memories = recalled["results"]
    summary = summarize(items)
    reflection = operate(
        s,
        c.id,
        "reflect",
        "Which patterns, contradictions, prior mistakes and opportunities matter? Explain uncertainty and distinguish past forecasts from observations.",
        simulation=summary
        + " "
        + (
            "Require corroboration after the earlier miss."
            if any("incorrect" in m.lower() for m in memories)
            else "Watch for independent evidence."
        ),
    )
    result = assess(c.name, items, stamp, memories, not cfg.demo_mode)
    result.update(
        memory=recalled["status"],
        recalled=memories,
        reflection=reflection["results"],
        summary=summary,
        engine="Evidence rules",
    )
    if not cfg.demo_mode and items:
        data = context(items)
        model = groq(
            s,
            "Analyze the objective, competitive risk and product patterns. Give one specific potential product name as hypothesis only if evidence is sufficient. Suggest one tailored founder action.",
            dict(
                company=c.name,
                objective=objective,
                profile=profile(s),
                events=data,
                memories=memories,
                reflection=result["reflection"],
                threshold=result["state"],
            ),
            [e["id"] for e in data],
        )
        if model:
            result.update(
                engine="Groq · " + cfg.groq_model,
                summary=model.analysis,
                suggestion=model.action,
                analysis_ids=model.ids,
            )
            if (
                result["state"] == "Forecast"
                and model.hypothesis
                and len(set(model.ids) & set(result["evidence_ids"])) >= 2
            ):
                result.update(
                    product=model.hypothesis,
                    alternative=model.alternative or result["alternative"],
                    criteria=f"{c.name} publicly releases {model.hypothesis} by {result['deadline']}.",
                )
        elif cfg.groq_api_key:
            result["engine"] = "Evidence rules · Groq unavailable or output rejected"
    return result


def recall_for_question(s, c, question, items):
    if question.start or question.end:
        from .memory import historical_recall

        return historical_recall(
            s,
            c.id,
            str(question.end or today()),
            [e["published"] + " " + e["title"] for e in items],
            question.query,
        )
    return operate(s, c.id, "recall", question.query)


def compare_threats(s, question, portfolios):
    """Compare observable signals without sending one company's data to another bank."""
    context_by_company = []
    references = []
    memories = []
    states = set()
    for company, facts in portfolios:
        retrieved = recall_for_question(s, company, question, facts)
        states.add(retrieved["status"])
        memories.extend(retrieved["results"][:2])
        relevant = [e for e in facts if e["kind"] in ("yes", "market", "price", "beta")]
        if not relevant:
            continue
        lead = max(relevant, key=lambda e: (e["kind"] == "yes", e["published"]))
        references.append(lead)
        context_by_company.append(f"{company.name} — {lead['title']}")
    answer = "Insufficient evidence to compare competitors."
    if len(references) >= 2:
        launches = [
            name.split(" — ")[0]
            for name, e in zip(context_by_company, references, strict=True)
            if e["kind"] == "yes"
        ]
        focus = " and ".join(launches) if launches else "the companies with pricing and beta signals"
        answer = (
            f"Review {focus} first. Public launches take priority over previews. "
            + ". ".join(context_by_company)
            + ". Evidence of customer overlap is needed to rank the threat."
        )
    return dict(
        answer=answer,
        events=references,
        engine="Workspace evidence comparison",
        memory=" / ".join(sorted(states)),
        recalled=memories,
    )


def ask(s, c, question, items, log):
    items = [e for e in items if e["verified"]]
    query = question.query
    memory = recall_for_question(s, c, question, items)
    scoped = [
        dict(product=f["product"], issued=f["issued"], status=f["status"], deadline=f["deadline"])
        for f in log[-10:]
    ]
    model = (
        groq(
            s,
            "Answer the user's question using the supplied records. Say when evidence is insufficient.",
            dict(
                question=clean(query),
                events=context(items),
                forecasts=scoped,
                memories=memory["results"],
                profile=profile(s),
            ),
            [e["id"] for e in context(items)],
        )
        if items
        else None
    )
    words = set(re.findall(r"\w{4,}", query.lower()))
    matches = sorted(
        reversed(items),
        key=lambda e: len(
            words & set(re.findall(r"\w{4,}", (e["title"] + " " + e["category"]).lower()))
        ),
        reverse=True,
    )[:4]
    engine = "Local evidence summary"
    answer = "Insufficient evidence for this question."
    if model:
        answer = model.analysis
        matches = [e for e in items if e["id"] in model.ids]
        engine = "Groq"
    elif items:
        answer = (
            summarize(items)
            + ". "
            + " ".join(e["title"] + "." for e in matches[:2])
            + " Internal plans remain unknown."
        )
        if re.search("incorrect|prediction|forecast|launch|planning", query, re.IGNORECASE):
            relevant = (
                [f for f in log if f["status"] == "Incorrect"]
                if "incorrect" in query.lower()
                else log[-2:]
            )
            answer = (
                " ".join(
                    f"{f['issued']} · {f['product']} by {f['deadline']}: {f['status']}. {f['uncertainty']}"
                    for f in relevant
                )
                or "No matching forecasts in this period."
            )
            matches = [
                e for e in items if any(e["id"] in f["evidence_ids"] + f["event_ids"] for f in relevant)
            ]
        elif re.search("decision|outcome", query, re.IGNORECASE):
            low, high = str(question.start or ""), str(question.end or "9999")
            decisions = [
                r for r in rows(s, FounderDecision, company_id=c.id) if low <= r.created[:10] <= high
            ]
            answer = "No decisions recorded in this period."
            if decisions:
                choice = decisions[-1]
                measures = [
                    r.data
                    for r in rows(s, BusinessOutcome, decision_id=choice.id)
                    if low <= r.data["date_observed"] <= high
                ]
                answer = f"{choice.data['title']} was {choice.data['decision'].lower()}. "
                if measures:
                    metric = measures[-1]
                    answer += f"{metric['metric']} changed from {metric['baseline']:g} to {metric['updated']:g}. Other factors may have contributed. {metric['factors']}"
                else:
                    answer += "No measured outcome has been entered."
            matches = []
        elif re.search("opportunit|missing|differentiat", query, re.IGNORECASE):
            audience = profile(s).get("customers") or "target customers"
            answer = f"Ask {audience} which workflows are still underserved. Compare their answers against the capabilities in these announcements. Missing public evidence alone cannot establish a gap."
        elif re.search("why.*hir", query, re.IGNORECASE):
            matches = [e for e in items if e["kind"] == "hire"][-3:]
            answer = (
                "Hiring may reflect expansion or maintenance of existing products. Seek an independent beta or pricing signal before predicting a launch."
                if matches
                else "No verified hiring announcements in this period."
            )
        elif not re.search(
            "chang|summar|activit|histor|happen|recent|update", query, re.IGNORECASE
        ) and not any(words & set(re.findall(r"\w{4,}", e["title"].lower())) for e in matches):
            answer = "Insufficient matching evidence. Try asking about hiring, predictions or recent activity."
            matches = []
    return dict(
        answer=answer,
        events=matches,
        engine=engine,
        memory=memory["status"],
        recalled=memory["results"],
    )


DIMENSIONS = {
    "Product features": "product|dashboard|report",
    "Pricing": "pricing|price|per seat",
    "Free plan": "free plan|free tier",
    "Enterprise plan": "enterprise (plan|tier|identity)",
    "AI capabilities": "\\bai\\b",
    "Security": "security|authentication|audit",
    "Integrations": "connector|integration|slack",
    "Target customers": "smes|small teams|it buyers",
    "Geographic availability": "india|apac|bengaluru",
    "Technical capabilities": "sdk|api|python",
}


def matrix(items):
    result = {}
    for label, pattern in DIMENSIONS.items():
        match = None
        for e in reversed(items):
            if not e["verified"] or not re.search(pattern, e["title"], re.IGNORECASE):
                continue
            if re.search(
                "no longer offers|does not offer|not available|discontinued", e["title"], re.IGNORECASE
            ):
                match = ("Verified unavailable", e)
                break
            if e["kind"] in ("yes", "update", "tech", "market") and re.search(
                "launches|opens for purchase|adds |ships |introduces|now available|expands|publishes",
                e["title"],
                re.IGNORECASE,
            ):
                match = ("Available", e)
                break
        result[label] = dict(state=match[0], id=match[1]["id"]) if match else {"state": "Unknown"}
    return result


def scenario(s, x):
    cases = []
    for label, factor in [("Optimistic", 1.25), ("Expected", 1), ("Pessimistic", 0.75)]:
        churn = min(x.churn * (2 - factor), 100)
        conversion = min(x.conversion * factor, 100)
        customers = round(x.customers * (1 - churn / 100) + x.leads * conversion / 100)
        revenue = round(customers * x.price, 2)
        cases.append(
            dict(
                label=label,
                churn=round(churn, 3),
                conversion=round(conversion, 3),
                customers=customers,
                revenue=revenue,
                net=round(revenue - x.budget - x.costs, 2),
            )
        )
    model = groq(
        s,
        "Explain these precomputed scenarios qualitatively. No numbers or arithmetic.",
        dict(question=x.question, cases=cases),
        [],
    )
    return {
        "cases": cases,
        "explanation": model.analysis
        if model and not re.search(r"\d", model.analysis)
        else "Higher conversion and lower churn increase expected retained customers. Compare net revenue against your operating needs. This illustration assumes one billing period.",
    }
