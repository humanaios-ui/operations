"""Nursery E0 receipt observer. One process, one polling loop."""

import hmac
import json
import os
import re
import sqlite3
import threading
import time
from contextlib import closing, contextmanager
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path

from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PublicKey

from receipts import MAX_BODY, canonical, verified_receipt


class Observer:
    def __init__(self, database, audience, devices, gap_seconds=360, clock=time.time):
        self.database, self.clock = database, clock
        self.gap_seconds = gap_seconds
        with self.transaction() as db:
            db.execute("CREATE TABLE IF NOT EXISTS metadata (name TEXT PRIMARY KEY, value TEXT NOT NULL)")
            db.execute("""CREATE TABLE IF NOT EXISTS devices (
                id TEXT PRIMARY KEY, due_at INTEGER NOT NULL, last_observed_at INTEGER,
                last_received_at INTEGER, gap_open INTEGER NOT NULL DEFAULT 0)""")
            db.execute("""CREATE TABLE IF NOT EXISTS receipts (
                device TEXT NOT NULL, evidence_sha256 TEXT NOT NULL, observed_at INTEGER NOT NULL,
                received_at INTEGER NOT NULL, signature BLOB NOT NULL,
                PRIMARY KEY (device, evidence_sha256))""")
            db.execute("""CREATE TABLE IF NOT EXISTS events (
                device TEXT NOT NULL, due_at INTEGER NOT NULL, kind TEXT NOT NULL,
                recorded_at INTEGER NOT NULL, PRIMARY KEY (device, due_at, kind))""")
            db.execute("""CREATE TABLE IF NOT EXISTS plans (
                device TEXT NOT NULL, starts_at INTEGER NOT NULL, ends_at INTEGER NOT NULL,
                signature BLOB NOT NULL, PRIMARY KEY (device, starts_at))""")
            db.execute("""CREATE TABLE IF NOT EXISTS source_health (
                device TEXT PRIMARY KEY, status TEXT NOT NULL)""")
            pin = canonical([audience, sorted(devices), gap_seconds]).decode()
            db.execute("INSERT OR IGNORE INTO metadata VALUES ('configuration', ?)", (pin,))
            if db.execute("SELECT value FROM metadata WHERE name='configuration'").fetchone()[0] != pin:
                raise ValueError("database monitor configuration mismatch")
            now = self.now(db)
            db.executemany("INSERT OR IGNORE INTO devices (id, due_at) VALUES (?, ?)",
                           [(device, now + gap_seconds) for device in devices])

    @contextmanager
    def transaction(self):
        with closing(sqlite3.connect(self.database, timeout=5)) as db, db:
            db.row_factory = sqlite3.Row
            db.execute("PRAGMA synchronous=FULL")
            db.execute("BEGIN IMMEDIATE")
            yield db

    def now(self, db):
        current = int(self.clock())
        prior = db.execute("SELECT value FROM metadata WHERE name='clock'").fetchone()
        if prior is not None and current < int(prior[0]):
            raise ValueError("observer clock moved backwards")
        if prior is None or current > int(prior[0]):
            db.execute("INSERT OR REPLACE INTO metadata VALUES ('clock', ?)", (str(current),))
        return current

    @staticmethod
    def record_missing(db, now, rows):
        for row in rows:
            if row["due_at"] <= now and not row["gap_open"]:
                db.execute("INSERT INTO events VALUES (?, ?, 'MISSING_RECEIPT', ?)",
                           (row["id"], row["due_at"], now))
                db.execute("UPDATE devices SET gap_open=1 WHERE id=?", (row["id"],))

    def ingest(self, receipt, signature):
        device, observed_at = receipt["device"], receipt["observed_at"]
        with self.transaction() as db:
            now = self.now(db)
            row = db.execute("SELECT * FROM devices WHERE id=?", (device,)).fetchone()
            if row is None:
                raise ValueError("unknown device")
            evidence = receipt["evidence_sha256"]
            prior = db.execute("SELECT observed_at, signature FROM receipts "
                               "WHERE device=? AND evidence_sha256=?", (device, evidence)).fetchone()
            if prior:
                return "DUPLICATE" if tuple(prior) == (observed_at, signature) else "REPLAY"
            if (not now - self.gap_seconds < observed_at <= now + 30
                    or (row["last_observed_at"] is not None and observed_at <= row["last_observed_at"])):
                return "STALE_OR_OUT_OF_ORDER"
            self.record_missing(db, now, [row])
            if row["due_at"] <= now:
                db.execute("INSERT INTO events VALUES (?, ?, 'RECEIPT_RESUMED', ?)",
                           (device, row["due_at"], now))
            db.execute("INSERT INTO receipts VALUES (?, ?, ?, ?, ?)",
                       (device, evidence, observed_at, now, signature))
            db.execute("INSERT OR REPLACE INTO source_health VALUES (?, ?)",
                       (device, receipt.get("source_status", "UNKNOWN")))
            due = min(now, observed_at) + self.gap_seconds
            plan = self.latest_plan(db, device)
            if plan and now < plan["ends_at"]:
                due = max(due, plan["ends_at"] + self.gap_seconds)
            db.execute("UPDATE devices SET due_at=?, last_observed_at=?, last_received_at=?, gap_open=0 "
                       "WHERE id=?", (due, observed_at, now, device))
            return "ACCEPTED"

    @staticmethod
    def latest_plan(db, device):
        return db.execute("SELECT starts_at, ends_at FROM plans WHERE device=? "
                          "ORDER BY starts_at DESC LIMIT 1", (device,)).fetchone()

    def plan(self, receipt, signature):
        device, starts, ends = (receipt[key] for key in ("device", "starts_at", "ends_at"))
        with self.transaction() as db:
            now = self.now(db)
            row = db.execute("SELECT * FROM devices WHERE id=?", (device,)).fetchone()
            if row is None:
                raise ValueError("unknown device")
            old = db.execute("SELECT ends_at, signature FROM plans WHERE device=? AND starts_at=?",
                             (device, starts)).fetchone()
            if old:
                return "DUPLICATE" if tuple(old) == (ends, signature) else "PLAN_CONFLICT"
            previous = self.latest_plan(db, device)
            if (row["last_received_at"] is None or not now <= starts <= row["due_at"]
                    or now >= row["due_at"] or not 0 < ends - starts <= 86400
                    or (previous and previous["ends_at"] > now)):
                return "PLAN_CONFLICT"
            db.execute("INSERT INTO plans VALUES (?, ?, ?, ?)", (device, starts, ends, signature))
            db.execute("UPDATE devices SET due_at=? WHERE id=?",
                       (max(row["due_at"], ends + self.gap_seconds), device))
            return "ACCEPTED"

    def snapshot(self, *, history=True):
        with self.transaction() as db:
            now = self.now(db)
            self.record_missing(db, now, db.execute("SELECT * FROM devices").fetchall())
            devices = []
            for row in db.execute("SELECT devices.*, coalesce(source_health.status, 'UNKNOWN') "
                                  "AS source_status FROM devices LEFT JOIN source_health "
                                  "ON source_health.device=devices.id ORDER BY devices.id"):
                device = dict(row)
                plan = self.latest_plan(db, row["id"])
                if plan:
                    device["planned_inactivity"] = dict(plan)
                if device.pop("gap_open"):
                    device["status"] = "MISSING_RECEIPT"
                elif plan and plan["starts_at"] <= now < plan["ends_at"]:
                    device["status"] = "PLANNED_INACTIVITY"
                elif plan and now >= plan["ends_at"] > row["last_received_at"]:
                    device["status"] = "AWAITING_RESUMPTION"
                else:
                    device["status"] = ("AWAITING_FIRST_RECEIPT" if row["last_received_at"] is None
                                        else "RECEIVING")
                devices.append(device)
            result = {"observed_at": now, "devices": devices, "authority_effect": "NONE"}
            if history:
                result["recent_events"] = [dict(row) for row in db.execute(
                    "SELECT * FROM events ORDER BY rowid DESC LIMIT 100")]
            return result


def handler_for(observer, audience, keys, ingest_token, status_token):
    class Handler(BaseHTTPRequestHandler):
        def setup(self):
            self.request.settimeout(5)
            super().setup()

        def log_message(self, *_args):
            pass

        def reply(self, status, payload):
            body = canonical(payload)
            self.send_response(status)
            self.send_header("Content-Type", "application/json")
            self.send_header("Cache-Control", "no-store")
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)

        def authorized(self, token):
            actual = self.headers.get_all("Authorization") or []
            return len(actual) == 1 and hmac.compare_digest(
                actual[0].encode("utf-8"), ("Bearer " + token).encode("ascii"))

        def do_GET(self):
            health = self.path == "/healthz"
            if not health and self.path != "/v1/status":
                return self.reply(404, {"error": "not found"})
            if not health and not self.authorized(status_token):
                return self.reply(401, {"error": "unauthorized"})
            try:
                state = observer.snapshot(history=not health)
            except (sqlite3.Error, ValueError):
                return self.reply(503, {"error": "observer state unavailable"})
            self.reply(200, {"status": "ok"} if health else state)

        def do_POST(self):
            plan = self.path == "/v1/inactivity"
            if not plan and self.path != "/v1/receipts":
                return self.reply(404, {"error": "not found"})
            if not self.authorized(ingest_token):
                return self.reply(401, {"error": "unauthorized"})
            lengths = self.headers.get_all("Content-Length") or []
            if (len(lengths) != 1 or not re.fullmatch(r"[0-9]{1,4}", lengths[0])
                    or not 0 < int(lengths[0]) <= MAX_BODY or self.headers.get("Transfer-Encoding")):
                return self.reply(400, {"error": "invalid request length"})
            try:
                receipt, signature = verified_receipt(self.rfile.read(int(lengths[0])), audience, keys,
                                                      plan=plan)
            except (ValueError, OSError):
                return self.reply(400, {"error": "receipt rejected"})
            try:
                result = (observer.plan if plan else observer.ingest)(receipt, signature)
            except (sqlite3.Error, ValueError):
                return self.reply(503, {"error": "observer state unavailable"})
            status = {"ACCEPTED": 201, "DUPLICATE": 200}.get(result, 409)
            self.reply(status, {"status": result, "authority_effect": "NONE"})

    return Handler


def run():
    audience = os.environ["NURSERY_AUDIENCE"]
    if not re.fullmatch(r"[a-zA-Z0-9_.-]{1,64}", audience):
        raise ValueError("invalid monitor audience")
    pins = json.loads(os.environ["NURSERY_DEVICE_KEYS"])
    if (type(pins) is not dict or len(pins) != 2 or len(set(pins.values())) != 2
            or not all(re.fullmatch(r"[a-zA-Z0-9_.-]{1,40}", device)
                       and re.fullmatch(r"[0-9a-f]{64}", key) for device, key in pins.items())):
        raise ValueError("configure two distinct pinned device keys")
    keys = {device: Ed25519PublicKey.from_public_bytes(bytes.fromhex(key)) for device, key in pins.items()}
    ingest_token, status_token = (os.environ[name] for name in
                                   ("NURSERY_INGEST_TOKEN", "NURSERY_STATUS_TOKEN"))
    if ingest_token == status_token or not all(re.fullmatch(r"[A-Za-z0-9_-]{32,128}", token)
                                               for token in (ingest_token, status_token)):
        raise ValueError("configure distinct ingestion and status tokens")
    database = Path(os.environ["NURSERY_DB_PATH"]).resolve()
    if "RAILWAY_ENVIRONMENT_ID" in os.environ:
        volume = os.environ.get("RAILWAY_VOLUME_MOUNT_PATH")
        if not volume or not database.is_relative_to(Path(volume).resolve()):
            raise ValueError("observer database must be on its Railway volume")
    observer = Observer(database, audience, keys)
    stop = threading.Event()

    def poll():
        while not stop.is_set():
            try:
                observer.snapshot(history=False)
            except (sqlite3.Error, ValueError):
                print("observer state unavailable", flush=True)
            stop.wait(30)

    with HTTPServer(("0.0.0.0", int(os.environ.get("PORT", "8080"))),
                    handler_for(observer, audience, keys, ingest_token, status_token)) as server:
        watcher = threading.Thread(target=poll, daemon=True)
        watcher.start()
        try:
            server.serve_forever()
        finally:
            stop.set()


if __name__ == "__main__":
    run()
