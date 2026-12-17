import re
from urllib.parse import urljoin, urlsplit

from defusedxml import ElementTree

from ..core import cfg, month_range
from ..database import WebSnapshot, put, rows
from ..services import clean
from .evidence import channel, fixture_records, normalize, publication
from .web import Reader, Restricted, check_url, parse_html

DOMAINS = {
    "linkedin.com": "LinkedIn",
    "instagram.com": "Instagram",
    "facebook.com": "Facebook",
    "x.com": "X",
    "twitter.com": "X",
    "youtube.com": "YouTube",
    "github.com": "GitHub",
}


def host(url):
    return (urlsplit(url).hostname or "").lower().removeprefix("www.")


def belongs(domain, base):
    return domain == base or domain.endswith("." + base)


def social(domain):
    return next((v for k, v in DOMAINS.items() if belongs(domain, k)), None)


def candidates(name, results):
    scores = {}
    token = normalize(name).replace(" ", "")
    for r in results:
        try:
            check_url(r["url"], False)
        except (ValueError, KeyError):
            continue
        d = host(r["url"])
        if social(d) or d in (
            "wikipedia.org",
            "en.wikipedia.org",
            "crunchbase.com",
            "bloomberg.com",
            "reuters.com",
            "techcrunch.com",
        ):
            continue
        if token not in normalize(r.get("title", "")).replace(" ", "") or token[:5] not in normalize(
            d.split(".")[0]
        ).replace(" ", ""):
            continue
        scores[d] = {
            "name": r["title"][:150],
            "website": "https://" + d,
            "corroborated": any(
                d in x.get("content", "").lower() and host(x.get("url", "")) != d for x in results
            ),
        }
    return sorted(scores.values(), key=lambda x: not x["corroborated"])[:5]


def discover(spec, search):
    if cfg.demo_mode:
        return [
            {
                "website": "https://" + spec.name.lower() + ".example",
                "name": spec.name,
                "corroborated": True,
            }
        ]
    if spec.website:
        check_url(spec.website)
        return [{"website": spec.website, "name": spec.name, "corroborated": False}]
    return candidates(
        spec.name, search.query(spec.name + " official website company products headquarters")
    )


def snapshot(s, cid, url, page):
    previous = rows(s, WebSnapshot, company_id=cid, url=url)
    if previous and previous[-1].content_hash == page["hash"]:
        return None
    text = page["text"]
    delta = None
    if previous:
        old = previous[-1].data["text"]
        pattern = r"[$€₹£]\s*\d+(?:\.\d+)?"
        a, b = re.search(pattern, old), re.search(pattern, text)
        price = a and b and a[0][0] == b[0][0] and a[0] != b[0]
        idx = next(
            (i for i, (x, y) in enumerate(zip(old, text, strict=False)) if x != y),
            min(len(old), len(text)),
        )
        start = max(0, idx - 35)
        before = float(a[0][1:]) if price else 0
        delta = dict(
            previous=a[0] if price else old[start : start + 155],
            current=b[0] if price else text[start : start + 155],
            percentage=round((float(b[0][1:]) - before) * 100 / before, 2) if before else None,
            category="Possible pricing change" if price else "Page content changed",
            significance="Check the same plan and billing period before responding."
            if price
            else "Confirm scope and publication date before relying on this change.",
            url=url,
        )
    put(
        s,
        WebSnapshot,
        company_id=cid,
        url=url,
        content_hash=page["hash"],
        data={"text": text, "change": delta},
    )
    return delta


def rss_records(body, base):
    try:
        root = ElementTree.fromstring(body)
    except Exception:
        return
    for item in (root.findall(".//item") + root.findall(".//{*}entry"))[:80]:
        link = item.find("{*}link")
        url = (link.text or link.get("href", "")).strip() if link is not None else ""
        try:
            check_url(url, False)
        except ValueError:
            continue
        if not belongs(host(url), base):
            continue
        title = item.findtext("{*}title", "")
        stamp = item.findtext("{*}pubDate") or item.findtext("{*}published")
        yield dict(
            url=url,
            title=title,
            published=stamp,
            excerpt=title,
            platform="RSS",
            quality="Official feed",
            verified=True,
        )


class Collector:
    def __init__(self, s, company, spec, search):
        self.s = s
        self.company = company
        self.spec = spec
        self.search = search
        self.base = host(company.website)
        self.reader = Reader()
        self.coverage = {}
        self.raw = []
        self.pages = {}
        self.changes = []
        self.socials = {}
        self.plan = []
        self.warnings = []

    def record(self, platform, url, status, detail=""):
        self.coverage[(platform, url)] = dict(platform=platform, url=url, status=status, detail=detail)

    def page(self, url, home=False):
        if url in self.pages:
            return
        if self.reader.remaining <= 0:
            self.record("Official website", url, "Unavailable", "Page budget reached.")
            return
        self.pages[url] = None
        try:
            dest, body = self.reader.read(url)
            if not belongs(host(dest), self.base):
                raise ValueError("Domain redirect needs confirmation.")
            if re.search(r"<(rss|feed)\b", body[:500], re.IGNORECASE):
                feed = list(rss_records(body, self.base))
                if "RSS" in self.spec.sources:
                    self.raw.extend(feed)
                self.record("RSS", url, "Available" if feed else "No relevant evidence found")
                return
            p = parse_html(body)
            if not p["text"] or re.search(
                "captcha|just a moment|access denied|sign in to continue", p["title"], re.IGNORECASE
            ):
                raise Restricted("Access restricted.")
            if home and normalize(self.company.name).replace(" ", "") not in normalize(
                p["title"] + " " + p["description"] + " " + p["text"][:2000]
            ).replace(" ", ""):
                raise ValueError("Company identity could not be matched on the homepage.")
            self.pages[url] = p
            self.record(
                "Official website",
                dest,
                "Available" if publication(p["published"]) else "Partial",
                "Dated page" if p["published"] else "No explicit publication date.",
            )
            change = snapshot(self.s, self.company.id, dest, p)
            if change:
                self.changes.append(change)
            if "Official website" in self.spec.sources:
                self.raw.append(
                    dict(
                        url=dest,
                        title=p["title"],
                        published=p["published"],
                        excerpt=p["text"][:700],
                        platform="Official website",
                        quality="Official page",
                        verified=True,
                    )
                )
            return p
        except Restricted as e:
            self.record("Official website", url, "Restricted", str(e))
        except ValueError as e:
            self.record("Official website", url, "Unavailable", str(e))

    def verify(self):
        c = self.company
        if cfg.demo_mode:
            return
        p = self.page(c.website, True)
        if not p:
            reason = self.coverage[("Official website", c.website)]["detail"]
            raise ValueError(
                "Cannot verify the official site. "
                + reason
                + " Try a confirmed URL or attach evidence manually."
            )
        links = []
        for href in p["links"]:
            try:
                url = urljoin(c.website, href).split("#")[0]
                check_url(url, False)
            except ValueError:
                continue
            if re.search(r"/comments?(/|$)|[?&]replytocom=", url, re.IGNORECASE):
                continue
            network = social(host(url))
            if network and urlsplit(url).path.strip("/") and not re.search("share|intent", url):
                self.socials.setdefault(network, url)
            elif (
                belongs(host(url), self.base)
                and re.search(
                    r"blog|news|press|docs|career|product|changelog|release|pricing|feed|rss|research",
                    urlsplit(url).path,
                    re.IGNORECASE,
                )
                and url not in links
            ):
                links.append(url)
        text = (p["description"] + " " + p["text"][:800]).lower()
        industry = next(
            (
                k
                for k in [
                    "Cybersecurity",
                    "Financial services",
                    "Healthcare",
                    "Education",
                    "Artificial intelligence",
                    "Software",
                    "E-commerce",
                ]
                if k.lower() in text
            ),
            "Unknown",
        )
        c.data = {
            **c.data,
            "description": clean(p["description"] or p["text"][:220]),
            "industry": industry,
            "socials": self.socials,
            "links": links[:30],
        }
        for url in sorted(links, key=lambda x: 0 if re.search("rss|feed|pricing", x) else 1)[:8]:
            if self.reader.remaining <= 0:
                break
            if ("RSS" if re.search("rss|feed", url) else "Official website") in self.spec.sources:
                self.page(url)
        self.s.commit()

    def collect(self, start, end, progress):
        for left, right in month_range(start, end):
            month = left.isoformat()[:7]
            progress(month)
            terms = {
                "Complete competitive intelligence": "launch product update pricing hiring research partnerships funding acquisitions",
                "Upcoming product prediction": "launch beta roadmap documentation previews releases",
            }.get(self.spec.objective, self.spec.objective)
            query = f'"{self.company.name}" {self.base} {terms} {month}'
            self.plan.append(dict(query=query, start=str(left), end=str(right)))
            if cfg.demo_mode:
                for item in fixture_records(self.company.name):
                    if (
                        channel(item["platform"]) in self.spec.sources
                        and left <= publication(item["published"]) <= right
                    ):
                        self.raw.append(item)
                        self.record(item["platform"], item["url"], "Available")
                continue
            if not cfg.tavily_api_key or self.spec.sources == ["RSS"]:
                continue
            bounds = dict(start_date=str(left), end_date=str(right), filter_by_published_date=True)
            queries = []
            if "Official website" in self.spec.sources:
                queries.append((query, dict(include_domains=[self.base])))
            if "News" in self.spec.sources or "Social" in self.spec.sources:
                queries.append(
                    (query + " news announcements social posts", dict(exclude_domains=[self.base]))
                )
            for q, params in queries:
                try:
                    found = self.search.query(q, **bounds, **params)
                except ValueError as e:
                    if str(e) not in self.warnings:
                        self.warnings.append(str(e))
                    continue
                for item in found:
                    try:
                        check_url(item["url"], False)
                    except (KeyError, ValueError):
                        continue
                    url = item["url"]
                    d = host(url)
                    if belongs(d, self.base):
                        if "Official website" in self.spec.sources and self.reader.remaining:
                            self.page(url)
                        continue
                    platform = social(d) or "News"
                    if channel(platform) not in self.spec.sources:
                        continue
                    content = item.get("content", "")
                    if self.company.name.lower() not in (item.get("title", "") + " " + content).lower():
                        continue
                    linked = platform in self.socials and url.startswith(
                        self.socials[platform].rstrip("/") + "/"
                    )
                    if not linked and self.base not in content.lower():
                        continue
                    self.record(platform, url, "Partial", "Indexed excerpt only. Review before use.")
                    self.raw.append(
                        dict(
                            url=url,
                            platform=platform,
                            excerpt=content,
                            title=item.get("title", ""),
                            published=item.get("published_date"),
                            verified=False,
                            quality="Indexed · needs review",
                        )
                    )
        for label in self.spec.sources:
            platforms = set(DOMAINS.values()) if label == "Social" else [label]
            for platform in platforms:
                if not any(p == platform for p, u in self.coverage):
                    state = (
                        "Not configured"
                        if not cfg.demo_mode and not cfg.tavily_api_key and label in ("Social", "News")
                        else "No relevant evidence found"
                    )
                    self.record(platform, self.socials.get(platform, ""), state)
        if not cfg.demo_mode and self.reader.remaining <= 0:
            self.warnings.append("Page budget reached. Some links were not inspected.")
        if not cfg.demo_mode:
            self.record(
                "Tavily",
                "",
                "Not configured"
                if not cfg.tavily_api_key
                else "Partial"
                if self.warnings
                else "Available"
                if self.search.calls or self.search.seen
                else "No relevant evidence found",
                " ".join(self.warnings),
            )
