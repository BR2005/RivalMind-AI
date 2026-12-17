import json
import re
from datetime import date
from difflib import SequenceMatcher
from email.utils import parsedate_to_datetime
from pathlib import Path

from ..core import EMPTY, digest, month_range, today
from ..database import Event, EventSource, put, rows
from ..services import INJECTION

FIXTURES = json.loads(
    (Path(__file__).resolve().parents[3] / "data/demo/signals.json").read_text(encoding="utf8")
)
CATEGORIES = {
    "hire": "Hiring",
    "beta": "Product update",
    "price": "Pricing change",
    "campaign": "Marketing campaign",
    "partner": "Partnership",
    "funding": "Funding",
    "acquisition": "Acquisition",
    "tech": "Technology adoption",
    "research": "Research publication",
    "market": "Market expansion",
    "regulatory": "Regulatory development",
    "no": "Product discontinuation",
    "yes": "Product launch",
    "segment": "Customer segment change",
    "update": "Product update",
    "other": "Other",
}
RULES = {
    "no": r"will not launch|launch (?:is )?(?:cancelled|canceled|ruled out)|rules? out .*launch|discontinu",
    "beta": r"private beta|early access|preview program|public beta",
    "price": r"pricing|price (?:cut|increase)|per month|per seat",
    "hire": r"hiring|job opening|open position|recruiting",
    "yes": r"now generally available|now available for purchase|publicly launched|launches? (?:its |the )?new",
    "partner": r"partners? with|partnership",
    "funding": r"funding|raises? \$",
    "acquisition": r"acqui(?:res|sition)",
    "market": r"expands? (?:to|into)|new market",
    "tech": r"integrat(?:ion|es)|adopts?",
    "research": r"research|study|whitepaper",
    "campaign": r"campaign|webinar|livestream",
    "regulatory": r"regulat|compliance",
    "segment": r"now targeting|target audience",
    "update": r"adds |update|release notes|release candidate|\d+\.\d+(?:\.\d+)? (?:maintenance |security )?release\b|introduc",
}
SOCIAL = {"LinkedIn", "Instagram", "Facebook", "X", "YouTube", "GitHub"}


def channel(platform):
    if platform in SOCIAL:
        return "Social"
    if platform in ("News", "RSS"):
        return platform
    return "Official website"


def publication(raw):
    if not raw:
        return None
    try:
        return date.fromisoformat(str(raw)[:10])
    except ValueError:
        try:
            return parsedate_to_datetime(raw).date()
        except (ValueError, TypeError, OverflowError):
            return None


def fixture_records(name):
    for stamp, kind, platform, title in FIXTURES[name]:
        yield dict(
            published="2026-" + stamp,
            title=title,
            excerpt=title,
            platform=platform,
            kind=kind,
            quality="Synthetic",
            verified=True,
            url=f"https://{name.lower()}.example/{platform.lower()}/{stamp}",
            synthetic=True,
        )


def normalize(value):
    return " ".join(re.findall(r"\w+", value.lower()))


def extract(item, start, end):
    when = publication(item.get("published"))
    if not when or not start <= when <= end or (not item.get("synthetic") and when > today()):
        return
    title = item["title"].strip()[:450]
    excerpt = item["excerpt"].strip()[:1600]
    if not title or not excerpt or INJECTION.search(title + " " + excerpt):
        return
    kind = item.get("kind") or next(
        (k for k, r in RULES.items() if re.search(r, title + " " + excerpt[:350], re.IGNORECASE)),
        "other",
    )
    if kind == "other" and not item.get("manual"):
        return
    return {
        **item,
        "title": title,
        "excerpt": excerpt,
        "published": when.isoformat(),
        "kind": kind,
        "category": CATEGORIES[kind] if kind != "no" or "discontinu" in title.lower() else "Other",
    }


def ingest(s, cid, records):
    known = rows(s, Event, company_id=cid)
    ids = set()
    for item in records:
        title, stamp = item["title"], item["published"]
        key = normalize(title)
        signature = digest(stamp + " " + key)

        def same(e, signature=signature, item=item, stamp=stamp, key=key, title=title):
            if e.content_hash == signature:
                return True
            if (
                e.kind != item["kind"]
                or abs((date.fromisoformat(stamp) - date.fromisoformat(e.published)).days) > 7
            ):
                return False
            a, b = set(key.split()), set(normalize(e.title).split())
            return (
                len(a & b) / max(1, len(a | b)) >= 0.8
                or SequenceMatcher(None, key, normalize(e.title)).ratio() > 0.92
            ) and re.findall(r"\d+", title) == re.findall(r"\d+", e.title)

        row = next((e for e in known if same(e)), None)
        if not row:
            row = put(
                s,
                Event,
                company_id=cid,
                published=stamp,
                title=title,
                kind=item["kind"],
                category=item["category"],
                verified=item["verified"],
                content_hash=signature,
                data={"quality": item["quality"]},
            )
            known.append(row)
        elif item["verified"] and not row.verified:
            row.verified = True
            row.title = title
            row.kind = item["kind"]
            row.category = item["category"]
            row.content_hash = signature
            row.published = stamp
            row.data = {"quality": item["quality"]}
        ids.add(row.id)
        fp = digest(item["url"] + stamp + item["quality"])
        if not any(x.fingerprint == fp for x in row.sources):
            put(
                s,
                EventSource,
                event_id=row.id,
                url=item["url"],
                fingerprint=fp,
                data={k: v for k, v in item.items() if k != "url"}
                | {"content_hash": digest(item["excerpt"])},
            )
            s.expire(row, ["sources"])
    return ids


def timeline(items, start, end):
    result = []
    for a, b in month_range(start, end):
        current = [
            e for e in items if a.isoformat() <= e["published"] <= b.isoformat() and e["verified"]
        ]
        result.append(
            dict(
                month=a.isoformat()[:7],
                count=len(current),
                summary=" · ".join(e["title"] for e in current) or EMPTY,
                event_ids=[e["id"] for e in current],
            )
        )
    return result
