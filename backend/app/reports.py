from io import BytesIO
from xml.sax.saxutils import escape

from reportlab.graphics.shapes import Drawing, Rect, String
from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import getSampleStyleSheet
from reportlab.platypus import Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle

from .core import DEMO_LABEL, cfg, now
from .database import APIUsage, Report, put, rows, view
from .research.evidence import SOCIAL, timeline
from .services import costs


def build_report(s, job, c, start, end, items, coverage, analysis, recs, log):
    facts = [e for e in items if e["verified"]]
    selected = {e["id"] for e in facts}
    log = [f for f in log if set(f["evidence_ids"]) & selected]

    def insights(kinds):
        return [e["title"] for e in facts if e["kind"] in kinds] or ["Insufficient verified evidence."]

    sections = {
        "Executive summary": [
            f"{len(facts)} verified observations for {c.name}. " + analysis["summary"]
        ],
        "Company profile": [c.data.get("description") or "No verified company description.", c.website],
        "Product intelligence": insights(["yes", "beta", "update", "no"]),
        "Social media intelligence": [
            e["title"] for e in facts if any(x["platform"] in SOCIAL for x in e["sources"])
        ]
        or ["No verified social evidence."],
        "Hiring intelligence": insights(["hire"]),
        "Technology intelligence": insights(["tech", "research"]),
        "Pricing intelligence": insights(["price"]),
        "Strategic observations": [analysis["reason"], *analysis["reflection"]],
        "Potential upcoming products": [
            f"Hypothesis · {f['product']} by {f['deadline']} · {f['status']}"
            for f in log
            if f["status"] == "Pending"
        ]
        or ["No pending hypothesis supported in this window."],
        "Alternative hypotheses": [analysis["alternative"]],
        "Competitive threats": [r["justification"] for r in recs if r["threat"]]
        or ["No high-impact threat established."],
        "Market opportunities": [r["alternative"] for r in recs]
        or ["Investigate customer pain points before inferring a gap."],
        "Personalised recommendations": [r["title"] + " — " + r["action"] for r in recs]
        or ["Collect more verified evidence first."],
        "Forecast verification history": [
            f"{f['issued']} · {f['product']} · {f['status']} "
            + " ".join(h["lesson"] for h in f["history"])
            for f in log
        ]
        or ["No linked forecasts."],
        "Limitations": [
            "Synthetic fixtures and simulated memory only."
            if cfg.demo_mode
            else "Public coverage is incomplete. Undated pages and unverified snippets cannot establish activity. Forecasts are hypotheses.",
            "Missing evidence does not establish inactivity. Outcomes are shown as of report generation.",
        ],
    }
    data = dict(
        company=c.name,
        profile={k: v for k, v in view(c).items() if k != "analysis"},
        generated=now(),
        mode=DEMO_LABEL if cfg.demo_mode else "Live research",
        start=str(start),
        end=str(end),
        timeline=timeline(items, start, end),
        sources=coverage,
        events=items,
        sections=sections,
        analysis=analysis,
        forecasts=log,
        recommendations=recs,
        usage=costs([view(u) for u in rows(s, APIUsage, job_id=job.id)]),
    )
    return put(s, Report, company_id=c.id, job_id=job.id, data=data)


def pdf(report):
    out = BytesIO()
    doc = SimpleDocTemplate(
        out,
        pagesize=A4,
        leftMargin=44,
        rightMargin=44,
        topMargin=58,
        bottomMargin=55,
        title="RivalMind AI · Intelligence report",
    )
    styles = getSampleStyleSheet()
    styles["Heading2"].textColor = colors.HexColor("#4636b2")

    def para(t, style="BodyText"):
        return Paragraph(escape(str(t)), styles[style])

    def table(data, widths):
        result = Table(
            [[para(x, "Normal") for x in row] for row in data],
            colWidths=widths,
            repeatRows=1,
            splitInRow=1,
        )
        result.setStyle(
            TableStyle(
                [
                    ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#ddd9ff")),
                    ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, colors.HexColor("#f3f5fa")]),
                    ("VALIGN", (0, 0), (-1, -1), "TOP"),
                    ("PADDING", (0, 0), (-1, -1), 6),
                ]
            )
        )
        return result

    def footer(canvas, doc):
        canvas.setFont("Helvetica-Bold", 10)
        canvas.setFillColor(colors.HexColor("#4636b2"))
        canvas.drawString(44, 806, "RIVALMIND AI    /    COMPETITIVE INTELLIGENCE")
        canvas.setFont("Helvetica", 9)
        canvas.drawString(44, 30, report["mode"])
        canvas.drawRightString(550, 30, f"Page {doc.page}")

    story = [
        para(report["company"], "Title"),
        para(report["start"] + " to " + report["end"] + "   |   " + report["mode"]),
        para("Generated " + report["generated"]),
        Spacer(1, 10),
    ]
    for label, values in report["sections"].items():
        story.append(para(label, "Heading2"))
        story.extend(para(v) for v in values)
        if label == "Company profile":
            story.extend(
                [
                    para("Source coverage", "Heading2"),
                    table(
                        [["Source", "Status"]]
                        + [
                            list(x)
                            for x in sorted(
                                set((v["platform"], v["status"]) for v in report["sources"])
                            )
                        ],
                        [225, 275],
                    ),
                    para("Monthly activity", "Heading2"),
                ]
            )
            periods = report["timeline"]
            chart = Drawing(500, 100)
            maximum = max(1, max(p["count"] for p in periods))
            step = 490 / len(periods)
            for i, p in enumerate(periods):
                h = p["count"] * 60 / maximum
                chart.add(
                    Rect(
                        i * step + 7,
                        19,
                        step * 0.7,
                        h,
                        fillColor=colors.HexColor("#6c56de"),
                        strokeColor=None,
                    )
                )
                chart.add(String(i * step + 7, 4, p["month"][2:], fontSize=8))
                chart.add(String(i * step + 7, h + 23, str(p["count"]), fontSize=9))
            story.extend(
                [
                    chart,
                    table(
                        [["Month", "Verified observations"]]
                        + [[p["month"], p["summary"]] for p in periods],
                        [80, 420],
                    ),
                ]
            )
    story.append(para("Supporting evidence and references", "Heading2"))
    for e in report["events"]:
        story.append(para(f"{e['published']} · {e['title']} ({e['quality']})", "Heading3"))
        for ref in e["sources"]:
            story.extend([para(ref["excerpt"][:500]), para(ref["platform"] + " · " + ref["url"])])
    doc.build(story, onFirstPage=footer, onLaterPages=footer)
    return out.getvalue()
