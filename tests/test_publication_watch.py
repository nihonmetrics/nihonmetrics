"""Synthetic local HTTP fixture; no official host is contacted."""
from contextlib import contextmanager
from copy import deepcopy
from datetime import timedelta
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import threading
import time
import unittest
from unittest.mock import patch
from xml.etree.ElementTree import Element, SubElement, tostring

from nihonmetrics import publication_calendar as c, publication_transport as t, publication_watch as w

AT = "2027-01-02T22:00:00+09:00"
LATER = "2027-01-09T22:00:00+09:00"


def document():
    root = Element("html", {"data-profile": t.PROFILE})
    return root, SubElement(root, "main")


def fixture_index():
    root, main = document()
    for group, pids in t.GROUPS.items():
        section = SubElement(main, "section", {"id": group})
        for pid in pids:
            article = SubElement(section, "article", {"data-product": pid})
            SubElement(article, "pre").text = json.dumps(c.product_specs()[pid]["baseline"])
    return root


def fixture_terms(route):
    root, main = document()
    SubElement(SubElement(main, "section", {"id": "terms"}), "p").text = t.TERMS_TEXT[route]
    return tostring(root)


class Server:
    def __init__(self):
        self.calls = []
        self.overrides = {}
        self.etag = '"fixture-v1"'
        self.body = tostring(fixture_index())
        self.force_200 = False

    @contextmanager
    def start(self):
        outer = self
        class Handler(BaseHTTPRequestHandler):
            def log_message(self, *_):
                pass
            def do_GET(self):
                route = next((k for k, path in t.PATHS.items() if path == self.path), None)
                outer.calls.append((route, dict(self.headers), time.monotonic()))
                if route in outer.overrides:
                    status, body, headers = outer.overrides[route]
                    if status == "timeout":
                        time.sleep(0.5)
                        return
                elif route.endswith("robots"):
                    status, body, headers = 200, b"User-agent: *\nDisallow:\n", {"Content-Type":"text/plain"}
                elif route in t.TERMS_TEXT:
                    status, body, headers = 200, fixture_terms(route), {"Content-Type":"application/xhtml+xml"}
                elif route == "index":
                    if self.headers.get("If-None-Match") == outer.etag and not outer.force_200:
                        status, body, headers = 304, b"", {"ETag": outer.etag}
                    else:
                        status, body, headers = 200, outer.body, {"Content-Type":"application/xhtml+xml", "ETag":outer.etag}
                else:
                    status, body, headers = 404, b"", {}
                self.send_response(status)
                for k, v in headers.items():
                    self.send_header(k, v)
                if "Content-Length" not in headers:
                    self.send_header("Content-Length", str(len(body)))
                self.end_headers()
                try:
                    self.wfile.write(body)
                except OSError:
                    pass
        server = ThreadingHTTPServer(("127.0.0.1", 0), Handler)
        thread = threading.Thread(target=server.serve_forever, kwargs={"poll_interval":0.01}, daemon=True)
        thread.start()
        try:
            yield server.server_port
        finally:
            server.shutdown()
            server.server_close()
            thread.join()


class WatchTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.store = w.Store(Path(self.temp.name) / "private")
        self.server = Server()

    def execute(self, at=AT):
        with self.server.start() as port:
            # only one server lifetime for repeated checks; use below for replay
            return w.run(self.store, at, port, execute=True)

    def test_dry_run_and_disabled_origin_cli(self):
        report = w.run(self.store, AT)
        self.assertEqual(report["status"], "dry_run")
        self.assertEqual(set(report["due_products"]), set(w.PIDS))
        self.assertFalse(self.store.directory.exists())
        result = subprocess.run([sys.executable,"-m","nihonmetrics.publication_watch","--state-dir",
                                 str(self.store.directory),"--at",AT,"--live"],capture_output=True)
        self.assertEqual(result.returncode, 2)
        self.assertIn(w.LIVE_BLOCKER.encode(), result.stderr)
        self.assertFalse(self.store.directory.exists())

    def test_real_http_200_304_replay_ack_and_pins(self):
        with self.server.start() as port:
            first = w.run(self.store, AT, port, execute=True)
            self.assertEqual(first["requests"], 5)
            self.assertEqual(first["status"], "completed")
            self.assertEqual(len(first["pending"]), 5)
            self.assertEqual(first["immutable_releases"], c.calendar()["immutable_releases"])
            self.assertEqual(len(first["immutable_releases"]), 4)
            self.assertEqual(first["official_origin_requests"], 0)
            self.assertFalse(first["publication"])
            self.assertEqual(set(first["last_run"]["products"]), set(w.PIDS))
            self.assertEqual(set(self.store.read()["cache"]), set(w.PIDS))
            first_bytes = self.store.path.read_bytes()
            replay = w.run(self.store, AT, port, execute=True)
            self.assertEqual(replay["requests"], 0)
            self.assertEqual(self.store.path.read_bytes(), first_bytes)
            later = w.run(self.store, LATER, port, execute=True)
            self.assertEqual(later["requests"], 5)
            self.assertEqual(set(later["last_run"]["products"].values()), {"unchanged"})
            self.assertEqual(len(later["pending"]), 5)
            self.assertEqual(self.server.calls[-1][1]["If-None-Match"], self.server.etag)
            self.assertTrue(all("If-None-Match" not in h for _, h, _ in self.server.calls[:-1]))
            self.assertTrue(all("Authorization" not in h and "Cookie" not in h for _, h, _ in self.server.calls))
            self.assertTrue(all("synthetic-fixture" in h["User-Agent"] for _, h, _ in self.server.calls))
            self.assertTrue(all(b[2]-a[2] >= t.MIN_DELAY-0.012 for a,b in zip(self.server.calls[:4],self.server.calls[1:5])))
            event = later["pending"][0]["id"]
            self.assertEqual(len(w.acknowledge(self.store, event, LATER)["pending"]), 4)
            bytes_after = self.store.path.read_bytes()
            w.acknowledge(self.store, event, LATER)
            self.assertEqual(self.store.path.read_bytes(), bytes_after)

    def test_expired_cache_refetches_after_304(self):
        with self.server.start() as port:
            w.run(self.store, AT, port, execute=True)
            w.run(self.store, LATER, port, execute=True)
            w.run(self.store, "2027-01-20T22:00:00+09:00", port, execute=True)
            self.assertNotIn("If-None-Match", self.server.calls[-1][1])
            self.assertEqual({v["received_at"] for v in self.store.read()["cache"].values()},
                             {"2027-01-20T22:00:00+09:00"})

    def test_changed_terms_blocks_before_index_even_on_conditional(self):
        with self.server.start() as port:
            w.run(self.store, AT, port, execute=True)
            self.server.overrides["bureau_terms"] = (200,b"<html/>",{"Content-Type":"application/xhtml+xml"})
            report = w.run(self.store, LATER, port, execute=True)
            self.assertEqual(report["requests"], 3)
            self.assertEqual(set(report["last_run"]["products"].values()), {"terms_unavailable"})
            self.assertEqual(self.store.read()["cache"], {})
            self.assertEqual(self.server.calls[-1][0], "bureau_terms")

    def test_robots_denied_stops_requests(self):
        self.server.overrides["bureau_robots"] = (200,b"User-agent: *\nDisallow: /data/\n",{"Content-Type":"text/plain"})
        report = self.execute()
        self.assertEqual(report["requests"], 1)
        self.assertEqual(report["status"], "blocked")
        self.assertIn("robots", report["last_run"]["detail"])

    def test_rate_limit_and_retry_after(self):
        self.server.overrides["index"] = (429,b"",{"Retry-After":"86400"})
        with self.server.start() as port:
            report = w.run(self.store, AT, port, execute=True)
            self.assertEqual(report["requests"], 5)
            self.assertEqual(report["retry_not_before"],"2027-01-03T22:00:00+09:00")
            self.assertEqual(w.run(self.store,"2027-01-03T10:00:00+09:00",port,execute=True)["requests"],0)
            self.assertEqual(len(self.server.calls),5)
            self.server.overrides.clear()
            self.assertEqual(w.run(self.store,"2027-01-03T22:00:00+09:00",port,execute=True)["requests"],5)

    def test_retry_after_http_date_and_invalid(self):
        self.assertEqual(t.retry_time("Sun, 03 Jan 2027 13:00:00 GMT", c.instant(AT)),
                         "2027-01-03T22:00:00+09:00")
        self.assertEqual(t.retry_time("invalid",c.instant(AT)), "9999-12-31T00:00:00+09:00")

    def test_invalid_sections_and_identity(self):
        root = fixture_index()
        root[0].remove(root[0][2])
        self.server.body = tostring(root)
        report = self.execute()
        self.assertEqual(report["status"], "blocked")
        self.assertEqual(set(report["last_run"]["products"].values()), {"identity_unverified"})
        self.assertTrue(all(len(p["history"]) == 1 for p in self.store.read()["products"].values()))

    def test_wrong_product_scope_and_duplicate_section(self):
        root = fixture_index()
        root[0][0][0][0].text = root[0][1][0][0].text
        with self.assertRaises(t.Block):
            t.index(tostring(root),c.instant(AT))
        root = fixture_index()
        root[0].append(deepcopy(root[0][0]))
        with self.assertRaises(t.Block):
            t.index(tostring(root),c.instant(AT))

    def test_no_redirect_or_unallowlisted_route(self):
        self.server.overrides["index"] = (302,b"",{"Location":"https://unapproved.invalid/"})
        with self.server.start() as port:
            report = w.run(self.store, AT, port, execute=True)
            self.assertEqual(report["requests"], 5)
            self.assertEqual(report["status"], "blocked")
            with self.assertRaises(ValueError):
                t.FixtureTransport(port).get("https://www.stat.go.jp/data/jinsui/raw.xlsx",c.instant(AT))

    def test_oversize_truncation_and_unbound304(self):
        for status, body, headers in (
            (200,b"",{"Content-Type":"application/xhtml+xml","Content-Length":str(t.LIMIT+1)}),
            (200,b"short",{"Content-Type":"application/xhtml+xml","Content-Length":"25"}),
            (304,b"",{"ETag":'"other"'}),
            (200,b"z",{"Content-Type":"application/octet-stream"}),
        ):
            with self.subTest(status=status,headers=headers):
                self.server.overrides["index"] = (status,body,headers)
                with self.server.start() as port:
                    with self.assertRaises(t.Block):
                        t.FixtureTransport(port).get("index",c.instant(AT))

    def test_timeout_no_retry(self):
        self.server.overrides["bureau_robots"] = ("timeout",b"",{})
        with patch.object(t,"TIMEOUT",0.1):
            report = self.execute()
        self.assertEqual(report["requests"],1)
        self.assertEqual(set(report["last_run"]["products"].values()),{"network_error"})

    def test_changed_bytes_same_etag(self):
        with self.server.start() as port:
            w.run(self.store, AT, port, execute=True)
            self.server.force_200 = True
            self.server.body += b"\n"
            report = w.run(self.store,LATER,port,execute=True)
            self.assertEqual(report["status"],"blocked")
            self.assertIn("ETag reused",report["last_run"]["detail"])

    def test_cache_and_release_tampering(self):
        with self.server.start() as port:
            w.run(self.store,AT,port,execute=True)
        valid = self.store.read()
        for mutate in (
            lambda s: s["immutable_releases"].clear(),
            lambda s: s["cache"][w.PIDS[0]].update(route=t.ROUTES["bureau_terms"]),
            lambda s: s["outbox"].clear(),
            lambda s: s["products"][w.PIDS[0]].update(etag='"tampered"'),
        ):
            corrupt = deepcopy(valid)
            mutate(corrupt)
            with self.assertRaises(ValueError):
                w.validate(corrupt)

    def test_lock_contention_and_atomic_failure_recovery(self):
        with self.server.start() as port:
            with self.store.locked():
                with self.assertRaises(BlockingIOError):
                    w.run(self.store,AT,port,execute=True)
            self.assertEqual(self.server.calls,[])
            # Crash after durable reservation; no retry in recovery invocation.
            with patch.object(t.FixtureTransport,"get",side_effect=RuntimeError("synthetic crash")):
                with self.assertRaises(RuntimeError):
                    w.run(self.store,AT,port,execute=True)
            self.assertIsNotNone(self.store.read()["in_flight"])
            recovered = w.run(self.store,"2027-01-02T22:05:00+09:00",port,execute=True)
            self.assertEqual(recovered["status"],"interrupted_attempt_unknown")
            self.assertIsNone(self.store.read()["in_flight"])
            self.assertEqual(self.server.calls,[])
            self.assertEqual(recovered["retry_not_before"],"2027-01-02T23:05:00+09:00")
            self.assertEqual(w.run(self.store,"2027-01-02T23:00:00+09:00",port,execute=True)["requests"],0)
            old = self.store.path.read_bytes()
            with self.store.locked(), patch.object(w.os,"replace",side_effect=OSError("synthetic crash before rename")):
                with self.assertRaises(OSError):
                    self.store.write(self.store.read())
            self.assertEqual(self.store.path.read_bytes(),old)

    def test_crash_after_http_before_commit(self):
        with self.server.start() as port:
            original = self.store.write
            calls = 0
            def write(state):
                nonlocal calls
                calls += 1
                if calls == 2:
                    raise OSError("synthetic crash before final commit")
                original(state)
            with patch.object(self.store,"write",side_effect=write):
                with self.assertRaises(OSError):
                    w.run(self.store,AT,port,execute=True)
            self.assertEqual(len(self.server.calls),5)
            recovered = w.run(self.store,"2027-01-02T22:01:00+09:00",port,execute=True)
            self.assertEqual(len(self.server.calls),5)
            self.assertEqual(recovered["status"],"interrupted_attempt_unknown")
            self.assertEqual(set(recovered["last_run"]["products"].values()),{"network_error"})

    def test_different_fixture_port_and_time_regression(self):
        with self.server.start() as port:
            w.run(self.store,AT,port,execute=True)
            with self.assertRaises(ValueError):
                w.run(self.store,"2027-01-02T21:00:00+09:00",port,execute=True)
            with self.assertRaises(ValueError):
                w.run(self.store,LATER,port+1 if port<65535 else port-1,execute=True)

    def test_actual_cli_fixture_and_subset_due(self):
        with self.server.start() as port:
            # A real CLI process, including durable state from a later process.
            first = subprocess.run([sys.executable,"-m","nihonmetrics.publication_watch",
                "--state-dir",str(self.store.directory),"--at","2027-01-20T22:00:00+09:00",
                "--execute-fixture",str(port)],capture_output=True,check=True)
            self.assertEqual(json.loads(first.stdout)["requests"],5)
            before = self.store.read()
            report = w.run(self.store,"2027-01-21T00:00:00+09:00",port,execute=True)
            self.assertEqual(report["requests"],5)
            self.assertEqual(set(report["last_run"]["products"]), {c.FINAL,c.PROVISIONAL})
            after = self.store.read()
            for pid in (c.ANNUAL,c.BASE,c.REVISION):
                self.assertEqual(before["products"][pid],after["products"][pid])
            self.assertEqual(self.server.calls[-1][1]["If-None-Match"],self.server.etag)

    def test_http_denial_holds_no_retries(self):
        self.server.overrides["bureau_robots"] = (403,b"",{})
        with self.server.start() as port:
            first = w.run(self.store,AT,port,execute=True)
            self.assertEqual(first["requests"],1)
            self.assertEqual(first["retry_not_before"],"9999-12-31T00:00:00+09:00")
            self.assertEqual(w.run(self.store,LATER,port,execute=True)["requests"],0)

    def test_robots_unsupported_and_explicit_policy(self):
        for value in (b"",b"User-agent: *\n",b"User-agent: *\nDisallow: /*.pdf",
                      b"User-agent: *\nDisallow:\nRequest-rate: 1/10",
                      b"User-agent: *\nDisallow:\nCrawl-delay: 0\nCrawl-delay: 0"):
            with self.subTest(value=value),self.assertRaises(t.Block):
                t.robots_delay(value,("index",))
        self.assertEqual(t.robots_delay(b"User-agent: *\nDisallow: /data/\nAllow: /data/jinsui/2.html\nCrawl-delay: 1",("index",)),1)


if __name__ == "__main__":
    unittest.main()
