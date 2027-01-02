"""Bounded, read-only transport pilot. Only the synthetic loopback profile runs.

Official route identities are pinned for review, not permission to contact them.
The rendered PR51 evidence does not establish origin HTML or robots policies.
"""
from dataclasses import dataclass
from datetime import timedelta
from email.utils import parsedate_to_datetime
import http.client
import json
import re
import socket
import time
import threading
from urllib.parse import urlsplit
import xml.etree.ElementTree as ET

from . import publication_calendar as c

PROFILE = "synthetic-transport-fixture-1.0.0"
AGENT = "NihonMetricsMetadataMonitor"
USER_AGENT = AGENT + "/1.0 (+https://github.com/nihonmetrics/nihonmetrics)"
ROUTES = {
    "bureau_robots": "https://www.stat.go.jp/robots.txt",
    "estat_robots": "https://www.e-stat.go.jp/robots.txt",
    "bureau_terms": c.BUREAU_TERMS,
    "estat_terms": c.ESTAT_TERMS,
    "index": c.INDEX,
}
# Exact fixture paths; the fixture never receives official URL credentials,
# follows redirects, dereferences catalog entries, or contacts another host.
PATHS = {k: "/synthetic/" + k for k in ROUTES}
GROUPS = {"monthly": (c.PROVISIONAL, c.FINAL), "annual": (c.ANNUAL, c.BASE),
          "intercensal": (c.REVISION,)}
TERMS_TEXT = {
    "bureau_terms": "SYNTHETIC FIXTURE: Bureau attribution and exception stand-in.",
    "estat_terms": "SYNTHETIC FIXTURE: e-Stat attribution and exception stand-in.",
}
LIMIT = 1_000_000
TIMEOUT = 5.0
CACHE_DAYS = 14
MIN_DELAY = 0.05  # fixture only; reviewed origin profile needs real policy
PROFILE_SHA = c.digest(dict(profile=PROFILE, routes=ROUTES, paths=PATHS,
                            groups=GROUPS, terms=TERMS_TEXT, limit=LIMIT,
                            cache_days=CACHE_DAYS, min_delay_ms=50, timeout_seconds=5, batch_cooldown_seconds=60))


class Block(ValueError):
    def __init__(self, outcome, detail, retry_at=None):
        super().__init__(detail)
        self.outcome, self.detail, self.retry_at = outcome, detail, retry_at


def retry_time(value, now):
    """Never abbreviate a valid Retry-After; unknown or absurd values hold."""
    if value is None:
        return c.stamp(now + timedelta(hours=24))
    try:
        if re.fullmatch(r"[0-9]{1,10}", value):
            target = now + timedelta(seconds=int(value))
        else:
            target = parsedate_to_datetime(value)
            if target.tzinfo is None:
                raise ValueError("timezone required")
        return c.stamp(max(target, now + timedelta(seconds=1)))
    except (ValueError, OverflowError, TypeError):
        # Malformed or unrepresentable server instruction needs manual review;
        # do not turn it into a short retry loop.
        return "9999-12-31T00:00:00+09:00"


@dataclass(frozen=True)
class Response:
    status: int
    body: bytes
    etag: str | None


class FixtureTransport:
    """Real GETs to one explicit IPv4 loopback port; no origin activation."""
    def __init__(self, port):
        c.require(type(port) is int and 1 <= port <= 65535, "Invalid fixture port")
        self.port = port
        self.last = None
        self.delay = MIN_DELAY
        self.requests = 0

    def get(self, route, now, etag=None):
        c.require(route in ROUTES, "Route not allowlisted")
        c.require(etag is None or (route == "index" and c._etag(etag)),
                  "Conditional validator not permitted")
        if self.last is not None:
            time.sleep(max(0, self.delay - (time.monotonic() - self.last)))
        self.last = time.monotonic()
        deadline = self.last + TIMEOUT
        self.requests += 1
        con = http.client.HTTPConnection("127.0.0.1", self.port, timeout=TIMEOUT)
        headers = {"User-Agent": USER_AGENT + " synthetic-fixture",
                   "Accept": "text/plain" if route.endswith("robots") else "application/xhtml+xml",
                   "Accept-Encoding": "identity", "Connection": "close"}
        if etag is not None:
            headers["If-None-Match"] = etag
        timer = None
        try:
            con.connect()
            # Bound the total request, including slow-dripped headers. The
            # fixed loopback connect itself also has the socket timeout.
            sock = con.sock
            def expire():
                try:
                    sock.shutdown(socket.SHUT_RDWR)
                except OSError:
                    pass
            timer = threading.Timer(max(0, deadline - time.monotonic()), expire)
            timer.daemon = True
            timer.start()
            con.request("GET", PATHS[route], headers=headers)
            with con.getresponse() as resp:
                def one(name):
                    values = resp.headers.get_all(name, [])
                    if len(values) > 1:
                        raise Block("identity_unverified", "ambiguous response header")
                    return values[0] if values else None
                if resp.status in (401, 403):
                    raise Block("unavailable", "HTTP access denied; manual review required",
                                "9999-12-31T00:00:00+09:00")
                if resp.status in (429, 503):
                    after = resp.headers.get_all("Retry-After", [])
                    value = after[0] if len(after) == 1 else ("ambiguous" if after else None)
                    raise Block("unavailable", "HTTP rate limit or service unavailable",
                                retry_time(value, now))
                if resp.status in (404, 410):
                    raise Block("removed", "HTTP missing route")
                if resp.status not in (200, 304):
                    raise Block("unavailable", "unexpected HTTP status")
                if one("Location") is not None:
                    raise Block("identity_unverified", "redirect/location denied")
                validator = one("ETag")
                if not c._etag(validator):
                    raise Block("identity_unverified", "invalid ETag")
                length = one("Content-Length")
                if one("Transfer-Encoding") is not None or one("Content-Encoding") not in (None, "identity"):
                    raise Block("identity_unverified", "unsupported framing or encoding")
                if resp.status == 304:
                    if etag is None or validator != etag or length not in (None, "0"):
                        raise Block("identity_unverified", "unbound conditional response")
                    if time.monotonic() >= deadline:
                        raise Block("network_error", "time budget exceeded")
                    return Response(304, b"", validator)
                kind = "text/plain" if route.endswith("robots") else "application/xhtml+xml"
                if one("Content-Type") not in (kind, kind + "; charset=utf-8"):
                    raise Block("identity_unverified", "unexpected content type")
                if length is None or not re.fullmatch(r"[0-9]{1,8}", length) or not 0 < int(length) <= LIMIT:
                    raise Block("identity_unverified", "missing or oversized response length")
                body = bytearray()
                # read1 avoids buffering an entire declared body before checking
                # elapsed time. Socket timeout bounds individual blocking reads.
                while len(body) < int(length):
                    if time.monotonic() >= deadline:
                        raise Block("network_error", "time budget exceeded")
                    part = resp.read1(min(16384, int(length) - len(body)))
                    if not part:
                        raise Block("identity_unverified", "truncated response")
                    body.extend(part)
                if time.monotonic() >= deadline:
                    raise Block("network_error", "time budget exceeded")
                return Response(200, bytes(body), validator)
        except (OSError, http.client.HTTPException, socket.timeout) as error:
            raise Block("network_error", "connection or HTTP framing failure") from error
        finally:
            if timer is not None:
                timer.cancel()
            con.close()


def robots_delay(body, routes):
    """Conservative fixture grammar; reject unsupported robots constructs.

    Supports one wildcard or exact agent group, literal Allow/Disallow prefixes
    and integer Crawl-delay. No guessing wildcard, multiple groups, or rates.
    """
    try:
        lines = [line.split("#", 1)[0].strip() for line in body.decode("utf-8").splitlines()]
        rules = [line.split(":", 1) for line in lines if line]
        c.require(all(len(pair) == 2 for pair in rules), "invalid robots rule")
        rules = [(k.strip().lower(), v.strip()) for k, v in rules]
        c.require(rules and rules[0] in (("user-agent", "*"), ("user-agent", AGENT)),
                  "unknown robots agent group")
        prefixes, delay, seen_delay, seen_rule = [], MIN_DELAY, False, False
        for name, value in rules[1:]:
            if name in ("allow", "disallow"):
                seen_rule = True
                c.require(not value or (value.startswith("/") and
                          not any(ch in value for ch in "*$%?")), "unsupported robots path")
                if value:
                    prefixes.append((name, value))
            elif name == "crawl-delay":
                c.require(re.fullmatch(r"[0-9]{1,3}", value) and not seen_delay,
                          "unknown robots delay")
                seen_delay = True
                delay = max(MIN_DELAY, int(value))
                c.require(delay <= 5, "delay exceeds fixture run budget")
            else:
                raise ValueError("unsupported robots directive")
        c.require(seen_rule, "incomplete robots policy")
        for route in routes:
            path = urlsplit(ROUTES[route]).path
            matching = [(name, p) for name, p in prefixes if path.startswith(p)]
            if matching:
                longest = max(len(p) for _, p in matching)
                c.require(all(name == "allow" for name, p in matching if len(p) == longest),
                          "robots denial")
        return delay
    except (ValueError, UnicodeError) as error:
        raise Block("unavailable", "robots policy missing, unsupported or denies route") from error


def _document(body):
    # Fixture XHTML deliberately has a strict structure. No DTD, entities,
    # namespaces, hidden alternate sections or external document access.
    c.require(b"<!" not in body and b"<?" not in body, "unsupported markup")
    root = ET.fromstring(body.decode("utf-8"))
    c.require(root.tag == "html" and root.attrib == {"data-profile": PROFILE} and
              len(root) == 1 and root[0].tag == "main" and not root[0].attrib,
              "wrong fixture document")
    for node in (root, root[0]):
        c.require(not (node.text or "").strip() and not (node.tail or "").strip(), "unexpected document content")
    return root[0]


def _sections(main, expected):
    c.require([x.attrib.get("id") for x in main] == list(expected), "missing/duplicate/reordered sections")
    for node in main:
        c.require(node.tag == "section" and set(node.attrib) == {"id"} and
                  not (node.text or "").strip() and not (node.tail or "").strip(),
                  "invalid or ambiguous section")


def _pairs(items):
    result = {}
    for k, v in items:
        c.require(k not in result, "duplicate record key")
        result[k] = v
    return result


def terms(body, route):
    try:
        main = _document(body)
        _sections(main, ("terms",))
        section = main[0]
        c.require(len(section) == 1 and section[0].tag == "p" and not section[0].attrib and
                  len(section[0]) == 0 and not (section[0].tail or "").strip() and
                  section[0].text == TERMS_TEXT[route], "changed fixture terms")
    except (ValueError, ET.ParseError, UnicodeError) as error:
        raise Block("terms_unavailable", "fixture terms pin mismatch") from error


def index(body, now):
    """Validate complete sections and all five identities before any transition."""
    try:
        main = _document(body)
        _sections(main, GROUPS)
        result = {}
        for section, (group, ids) in zip(main, GROUPS.items()):
            c.require(len(section) == len(ids), "incomplete section")
            records = []
            for article, pid in zip(section, ids):
                c.require(article.tag == "article" and article.attrib == {"data-product": pid} and
                          len(article) == 1 and article[0].tag == "pre" and not article[0].attrib and
                          not len(article[0]) and not (article.text or "").strip() and
                          not (article.tail or "").strip() and not (article[0].tail or "").strip(),
                          "ambiguous product entry")
                row = json.loads(article[0].text or "", object_pairs_hook=_pairs)
                records.append(c.validate_metadata(pid, row, now))
            fingerprint = c.digest({"fixture_profile": PROFILE_SHA, "group": group, "records": records})
            for pid, row in zip(ids, records):
                result[pid] = (row, fingerprint)
        return result
    except (ValueError, ET.ParseError, UnicodeError, TypeError, KeyError) as error:
        raise Block("identity_unverified", "incomplete or invalid fixture index") from error
