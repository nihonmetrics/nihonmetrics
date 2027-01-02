"""Default-disabled local publication monitor; synthetic HTTP execution only."""
import argparse
from contextlib import contextmanager
from copy import deepcopy
from datetime import timedelta
import fcntl
import json
import os
from pathlib import Path
import sys
import tempfile

from . import publication_calendar as c, publication_transport as t

CONTRACT = "local-publication-watch-1.0.0"
PIDS = tuple(sorted(c.product_specs()))
MAX_STATE = 16_000_000
LIVE_BLOCKER = "origin_robots_and_html_profile_unverified"


def initial(port=None):
    return dict(contract=CONTRACT, classification=t.PROFILE, profile_sha256=t.PROFILE_SHA,
                calendar_sha256=c.digest(c.calendar()), immutable_releases=c.calendar()["immutable_releases"],
                fixture_port=port, products={pid: c.initial(pid) for pid in PIDS},
                cache={}, in_flight=None, retry_not_before=None, transport_not_before=None, outbox={}, last_run=None)


def validate(state):
    c.fields(state, initial())
    for key in ("contract", "classification", "profile_sha256", "calendar_sha256", "immutable_releases"):
        c.require(state[key] == initial()[key], "Watch contract or immutable release pin mismatch")
    port = state["fixture_port"]
    c.require(port is None or type(port) is int and 1 <= port <= 65535, "Invalid fixture endpoint pin")
    c.fields(state["products"], PIDS)
    expected = set()
    for pid, product in state["products"].items():
        c.require(product["product_id"] == pid, "Swapped product state")
        c.validate_state(product)
        expected.update(product["alerted"])
    c.require(type(state["cache"]) is dict and set(state["cache"]) <= set(PIDS), "Unknown cache binding")
    for pid, entry in state["cache"].items():
        c.fields(entry, ("route", "profile", "etag", "received_at", "section", "record", "body", "terms"))
        product = state["products"][pid]
        c.require(entry["route"] == t.ROUTES["index"] and entry["profile"] == t.PROFILE_SHA and
                  entry["terms"] == c.digest(t.TERMS_TEXT) and c._sha(entry["body"]) and
                  entry["etag"] == product["etag"] and entry["etag"] is not None and
                  not entry["etag"].startswith("W/") and
                  entry["section"] == product["section_sha256"] and entry["record"] == product["last_seen_sha256"] and
                  c.instant(entry["received_at"]) <= c.instant(product["last_success_at"]),
                  "Conditional cache binding mismatch")
    c.require(type(state["outbox"]) is dict and set(state["outbox"]) == expected, "Outbox/dedup history mismatch")
    for key, event in state["outbox"].items():
        c.fields(event, ("id", "product", "reason", "identity", "created_at", "acknowledged_at"))
        c.require(event["product"] in PIDS and key == event["id"] ==
                  c.digest({k: event[k] for k in ("product", "reason", "identity")}) and
                  key in state["products"][event["product"]]["alerted"], "Notification identity mismatch")
        created = c.instant(event["created_at"])
        c.require(created <= c.instant(state["products"][event["product"]]["last_checked_at"]),
                  "Notification time mismatch")
        if event["acknowledged_at"] is not None:
            c.require(c.instant(event["acknowledged_at"]) >= created, "Invalid acknowledgment time")
    for field in ("retry_not_before", "transport_not_before"):
        if state[field] is not None:
            c.instant(state[field])
    if state["in_flight"] is not None:
        attempt = state["in_flight"]
        c.fields(attempt, ("at", "products"))
        c.require(port is not None and attempt["products"] == due(state, attempt["at"]),
                  "Invalid pending attempt")
    if state["last_run"] is not None:
        run = state["last_run"]
        c.fields(run, ("at", "status", "requests", "products", "detail"))
        c.instant(run["at"])
        c.require(run["status"] in ("completed", "blocked", "interrupted_attempt_unknown") and
                  (run["requests"] is None if run["status"] == "interrupted_attempt_unknown" else
                   type(run["requests"]) is int and 0 <= run["requests"] <= len(t.ROUTES)) and
                  type(run["products"]) is dict and set(run["products"]) <= set(PIDS) and
                  (run["detail"] is None or type(run["detail"]) is str and len(run["detail"]) <= 120), "Invalid run receipt")
        for pid, status in run["products"].items():
            c.require(status == state["products"][pid]["status"] and
                      state["products"][pid]["last_checked_at"] == run["at"], "Inconsistent run receipt")
    return state


def due(state, at):
    now = c.instant(at)
    plans = [c.plan(state["products"][pid], at) for pid in PIDS]
    if any(state[field] is not None and now < c.instant(state[field])
           for field in ("retry_not_before", "transport_not_before")):
        return []
    return [plan["product_id"] for plan in plans if plan["due"]]


def pending(state):
    return [deepcopy(event) for _, event in sorted(state["outbox"].items())
            if event["acknowledged_at"] is None]


class Store:
    """Private POSIX local directory; atomic rename, fsync, nonblocking lock."""

    def __init__(self, directory):
        self.directory = Path(directory)
        self.path = self.directory / "state.json"

    def read(self):
        if not self.directory.exists():
            return initial()
        c.require(self.directory.is_dir() and not self.directory.is_symlink() and
                  self.directory.stat().st_mode & 0o077 == 0, "State directory must be private")
        try:
            fd = os.open(self.path, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK)
        except FileNotFoundError:
            return initial()
        with os.fdopen(fd, "rb") as file:
            import stat
            st = os.fstat(file.fileno())
            c.require(stat.S_ISREG(st.st_mode) and st.st_mode & 0o077 == 0, "State must be private regular file")
            blob = file.read(MAX_STATE + 1)
        c.require(len(blob) <= MAX_STATE, "State size exceeded; manual rollover required")
        def bad(_):
            raise ValueError("Non-finite state constant")
        return validate(json.loads(blob, object_pairs_hook=t._pairs, parse_constant=bad))

    @contextmanager
    def locked(self):
        self.directory.mkdir(mode=0o700, parents=True, exist_ok=True)
        c.require(not self.directory.is_symlink() and self.directory.stat().st_mode & 0o077 == 0,
                  "State directory must be private")
        fd = os.open(self.directory / "watch.lock", os.O_CREAT | os.O_WRONLY | os.O_NOFOLLOW, 0o600)
        try:
            fcntl.flock(fd, fcntl.LOCK_EX | fcntl.LOCK_NB)
            yield
        finally:
            os.close(fd)

    def write(self, state):
        validate(state)
        blob = c.f.json_bytes(state)
        c.require(len(blob) <= MAX_STATE, "State size exceeded; manual rollover required")
        fd, name = tempfile.mkstemp(prefix=".state-", dir=self.directory)
        try:
            with os.fdopen(fd, "wb") as file:
                file.write(blob)
                file.flush()
                os.fsync(file.fileno())
            os.replace(name, self.path)
            fd_dir = os.open(self.directory, os.O_RDONLY | os.O_DIRECTORY)
            try:
                os.fsync(fd_dir)
            finally:
                os.close(fd_dir)
        finally:
            if os.path.exists(name):
                os.unlink(name)


def _report(state, at, status, requests=0):
    return dict(contract=CONTRACT, classification=t.PROFILE, at_jst=at, status=status,
                requests=requests, official_origin_requests=0, official_live_blocker=LIVE_BLOCKER,
                due_products=due(state, at), interrupted_attempt=state["in_flight"] is not None,
                last_run=deepcopy(state["last_run"]), pending=pending(state),
                immutable_releases=deepcopy(state["immutable_releases"]),
                retry_not_before=state["retry_not_before"], transport_not_before=state["transport_not_before"],
                acquisition=False, publication=False)


def _conditional(state, pids, now):
    entries = [state["cache"].get(pid) for pid in pids]
    if any(e is None or now - c.instant(e["received_at"]) > timedelta(days=t.CACHE_DAYS)
           for e in entries):
        return None
    if len({(e["etag"], e["body"]) for e in entries}) == 1:
        return entries[0]["etag"]
    return None


def _commit(state, at, checks, status, requests, *, body_hash=None, retry_at=None, detail=None):
    for pid, check in checks.items():
        result = c.apply(state["products"][pid], check)
        updated = result["state"]
        c.require(result["status"] not in ("not_due", "replayed_check"), "Unexpected replay in reserved attempt")
        state["products"][pid] = updated
        for event in result["alerts"]:
            state["outbox"][event["id"]] = dict(event, product=pid, created_at=at, acknowledged_at=None)
        if check["outcome"] == "ok" and updated["etag"] and not updated["etag"].startswith("W/"):
            state["cache"][pid] = dict(route=t.ROUTES["index"], profile=t.PROFILE_SHA,
                etag=updated["etag"], received_at=at, section=updated["section_sha256"],
                record=updated["last_seen_sha256"], body=body_hash, terms=c.digest(t.TERMS_TEXT))
        elif check["outcome"] != "not_modified" or updated["etag"] is None:
            state["cache"].pop(pid, None)
    if retry_at:
        state["retry_not_before"] = max(retry_at, state["retry_not_before"] or retry_at)
    # Conservative logical-time guard across invocation boundaries. Each
    # fixture batch allows at most five requests, each with five seconds
    # connection/transfer budget and at most five seconds of delay.
    state["transport_not_before"] = c.stamp(c.instant(at) + timedelta(seconds=60))
    state["last_run"] = dict(at=at, status=status, requests=requests, detail=detail,
                            products={p: state["products"][p]["status"] for p in checks})
    state["in_flight"] = None


def _errors(pids, at, outcome):
    return {p: c.envelope(p, at, outcome=outcome) for p in pids}


def run(store, at, port=None, *, execute=False):
    """Dry-run (default) never writes or requests; execute requires loopback."""
    now = c.instant(at)
    if not execute:
        return _report(store.read(), at, "dry_run")
    transport = t.FixtureTransport(port)
    with store.locked():
        state = store.read()
        c.require(state["fixture_port"] in (None, port), "Different fixture endpoint; use a separate state directory")
        state["fixture_port"] = port
        if state["in_flight"]:
            previous = state["in_flight"]
            c.require(now >= c.instant(previous["at"]), "Recovery clock regressed")
            # A crash may have occurred after a GET. Record an unknown outcome,
            # never replay in this invocation or claim the request was delivered.
            _commit(state, previous["at"], _errors(previous["products"], previous["at"], "network_error"),
                    "interrupted_attempt_unknown", None, retry_at=c.stamp(now + timedelta(hours=1)),
                    detail="unknown request outcome; no replay")
            store.write(state)
            return _report(state, at, "interrupted_attempt_unknown")
        pids = due(state, at)
        if not pids:
            return _report(state, at, "not_due_or_backoff")
        state["in_flight"] = dict(at=at, products=pids)
        store.write(state)  # reserve before the first network operation
        body_hash = None
        try:
            for route, targets in (("bureau_robots", ("bureau_terms", "index")),
                                   ("estat_robots", ("estat_terms",))):
                response = transport.get(route, now)
                transport.delay = max(transport.delay, t.robots_delay(response.body, targets))
            for route in t.TERMS_TEXT:
                t.terms(transport.get(route, now).body, route)
            etag = _conditional(state, pids, now)
            response = transport.get("index", now, etag)
            # These are test stand-ins only. Never use this projected value
            # to assert origin terms or use the fixture state as human evidence.
            projection = c.calendar()["terms_projection"]
            if response.status == 304:
                checks = {p: c.envelope(p, at, outcome="not_modified", terms=projection, etag=etag) for p in pids}
            else:
                rows = t.index(response.body, now)
                body_hash = c.f.digest(response.body)
                for entry in state["cache"].values():
                    if response.etag == entry["etag"] and body_hash != entry["body"]:
                        raise t.Block("identity_unverified", "ETag reused for changed bytes")
                strong = response.etag if response.etag and not response.etag.startswith("W/") else None
                checks = {p: c.envelope(p, at, rows[p][0], terms=projection, etag=strong,
                                       section_sha256=rows[p][1]) for p in pids}
            # Preflight every due transition; no partial successful batch if
            # a source identity regresses or the catalog evidence is rejected.
            results = [c.apply(state["products"][p], check) for p, check in checks.items()]
            if any(result["state"]["failures"] for result in results):
                raise t.Block("identity_unverified", "calendar transition rejected")
            _commit(state, at, checks, "completed", transport.requests, body_hash=body_hash)
        except t.Block as error:
            _commit(state, at, _errors(pids, at, error.outcome), "blocked", transport.requests,
                    retry_at=error.retry_at, detail=error.detail)
        store.write(state)
        return _report(state, at, state["last_run"]["status"], transport.requests)


def acknowledge(store, event_id, at):
    moment = c.instant(at)
    with store.locked():
        state = store.read()
        c.require(state["in_flight"] is None, "Recover interrupted attempt before acknowledgment")
        event = state["outbox"].get(event_id)
        c.require(event is not None and moment >= c.instant(event["created_at"]), "Unknown event or invalid time")
        if event["acknowledged_at"] is None:
            event["acknowledged_at"] = at
            store.write(state)
        return _report(state, at, "locally_acknowledged")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--state-dir", required=True)
    parser.add_argument("--at", required=True, help="explicit JST timestamp, for deterministic fixture replay")
    modes = parser.add_mutually_exclusive_group()
    modes.add_argument("--execute-fixture", type=int, metavar="PORT")
    modes.add_argument("--live", action="store_true")
    modes.add_argument("--ack", metavar="EVENT_ID")
    args = parser.parse_args()
    try:
        if args.live:
            parser.exit(2, "Official live transport disabled: " + LIVE_BLOCKER + "\n")
        store = Store(args.state_dir)
        if args.ack:
            result = acknowledge(store, args.ack, args.at)
        else:
            result = run(store, args.at, args.execute_fixture, execute=args.execute_fixture is not None)
        sys.stdout.buffer.write(c.f.json_bytes(result))
    except (ValueError, TypeError, KeyError, OSError, OverflowError) as error:
        parser.exit(1, f"Local watch denied: {error}\n")


if __name__ == "__main__":
    main()
