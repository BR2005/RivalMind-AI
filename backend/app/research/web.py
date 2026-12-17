"""Public-page fetches use a pinned connection with the original hostname for TLS."""

import re
import socket
import ssl
import time
from http.client import HTTPConnection, HTTPException, HTTPSConnection
from ipaddress import ip_address
from urllib.parse import urljoin, urlsplit
from urllib.robotparser import RobotFileParser

from bs4 import BeautifulSoup

from ..core import cfg, digest


class Restricted(ValueError):
    pass


def check_url(url, resolve=True):
    if len(url) > 2048 or re.search(r'[\x00-\x20\\<>"]', url):
        raise ValueError("Invalid public URL.")
    parts = urlsplit(url)
    host = parts.hostname
    if (
        parts.scheme not in ("http", "https")
        or not host
        or parts.username is not None
        or parts.password is not None
        or parts.port not in (None, 443 if parts.scheme == "https" else 80)
        or "%" in host
        or host.rstrip(".").endswith(("localhost", ".internal", ".local"))
    ):
        raise ValueError("Only public HTTP(S) URLs on standard ports are allowed.")
    try:
        ips = [ip_address(host)]
    except ValueError:
        if "." not in host:
            raise ValueError("A public domain is required.") from None
        if not resolve:
            return parts, None
        try:
            ips = [ip_address(x[4][0]) for x in socket.getaddrinfo(host, None, type=socket.SOCK_STREAM)]
        except (OSError, UnicodeError):
            raise ValueError("Domain did not resolve.") from None
    if not ips or any(
        str(i) == "168.63.129.16"
        or not i.is_global
        or i.is_multicast
        or getattr(i, "ipv4_mapped", None)
        or (i.version == 6 and (i.sixtofour or i.teredo or str(i).startswith("64:ff9b:")))
        for i in ips
    ):
        raise ValueError("Private or reserved destination blocked.")
    return parts, str(ips[0])


def request(url):
    parts, ip = check_url(url)
    connection = (HTTPSConnection if parts.scheme == "https" else HTTPConnection)(
        parts.hostname, timeout=cfg.request_timeout
    )
    connection._create_connection = lambda addr, timeout, *a, **kw: socket.create_connection(
        (ip, addr[1]), timeout
    )
    try:
        path = parts.path or "/"
        if parts.query:
            path += "?" + parts.query
        connection.request(
            "GET", path, headers={"User-Agent": "RivalMindResearch/1.0", "Accept-Encoding": "identity"}
        )
        response = connection.getresponse()
        if response.status in (401, 403, 429, 451):
            raise Restricted("Access restricted.")
        if response.status in (301, 302, 303, 307, 308):
            return response.status, response.getheader("Location", "")
        if response.status != 200:
            return response.status, ""
        if not re.search("text/|xml|html", response.getheader("Content-Type", "")):
            raise ValueError("Unsupported media.")
        start = time.monotonic()
        body = bytearray()
        while chunk := response.read1(32768):
            body.extend(chunk)
            if len(body) > 1500000 or time.monotonic() - start > cfg.request_timeout:
                raise ValueError("Page exceeds limits.")
        return 200, body.decode("utf8", "replace")
    except (OSError, ssl.SSLError, HTTPException, UnicodeError) as exc:
        raise ValueError("Page unavailable.") from exc
    finally:
        connection.close()


class Reader:
    def __init__(self):
        self.rules = {}
        self.remaining = cfg.max_pages

    def read(self, url):
        for _ in range(4):
            if self.remaining <= 0:
                raise ValueError("Page budget reached.")
            self.remaining -= 1
            parts, _ = check_url(url)
            origin = parts.scheme + "://" + parts.netloc
            if origin not in self.rules:
                code, body = request(origin + "/robots.txt")
                if code not in (200, 404, 410):
                    raise Restricted("Cannot establish robots permissions.")
                rules = RobotFileParser()
                rules.parse(body.splitlines())
                self.rules[origin] = rules
            if not self.rules[origin].can_fetch("RivalMindResearch", url):
                raise Restricted("Robots exclusion.")
            status, body = request(url)
            if status == 200:
                return url, body
            if not body:
                raise ValueError("Page unavailable.")
            url = urljoin(url, body)
        raise ValueError("Too many redirects.")


def parse_html(body):
    doc = BeautifulSoup(body, "html.parser")
    stamp = doc.select_one(
        'meta[property="article:published_time"],meta[name="datePublished"],[itemprop="datePublished"],article time[datetime]'
    )
    published = (stamp.get("content") or stamp.get("datetime")) if stamp else ""
    title = doc.find("h1") or doc.title
    title_text = title.get_text(" ", strip=True)[:260] if title else ""
    desc = doc.select_one('meta[name="description"]')
    links = [a.get("href") for a in doc.select("a[href],link[type*=rss]")][:250]
    for item in doc.select(
        "script,style,nav,header,footer,noscript,aside,form,dialog,[class*=cookie],[id*=cookie],time"
    ):
        item.decompose()
    root = doc.find("article") or doc.find("main") or doc
    text = " ".join(root.stripped_strings)[:30000]
    content = re.sub(r"\b\d{1,2}:\d{2}(:\d{2})?\b", "", text)
    return dict(
        title=title_text,
        description=(desc.get("content", "")[:400] if desc else ""),
        published=published,
        text=text,
        links=links,
        hash=digest(content),
    )
