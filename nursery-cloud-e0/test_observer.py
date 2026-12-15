import json
import tempfile
import unittest
from io import BytesIO
from pathlib import Path

from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey

from observer import Observer, handler_for
from receipts import canonical, message, verified_receipt
from send_receipt import make_receipt


class ObserverTests(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.path = Path(folder.name) / "state.sqlite"
        self.time = 1000
        self.private = {device: Ed25519PrivateKey.generate() for device in ("air", "pro")}
        self.keys = {device: key.public_key() for device, key in self.private.items()}

    def observer(self):
        return Observer(self.path, "trial", self.keys, clock=lambda: self.time)

    def envelope(self, device, evidence, observed_at=None, signer=None):
        receipt = {"audience": "trial", "device": device, "evidence_sha256": evidence * 64,
                   "observed_at": self.time if observed_at is None else observed_at}
        return canonical({"receipt": receipt,
                          "signature": self.private[signer or device].sign(message(receipt)).hex()})

    def send(self, observer, device, evidence, observed_at=None):
        return observer.ingest(*verified_receipt(self.envelope(device, evidence, observed_at),
                                                 "trial", self.keys))

    def test_both_macs_missing_across_observer_restart_then_recover_once(self):
        observer = self.observer()
        self.assertEqual(self.send(observer, "air", "a"), "ACCEPTED")
        self.assertEqual(self.send(observer, "pro", "b"), "ACCEPTED")
        self.time = 1359
        self.assertFalse(observer.snapshot()["recent_events"])
        self.time = 1360
        observer = self.observer()
        snapshot = observer.snapshot()
        self.assertEqual([dev["status"] for dev in snapshot["devices"]], ["MISSING_RECEIPT"] * 2)
        self.assertEqual(len(snapshot["recent_events"]), 2)
        self.time = 3280
        self.assertEqual(self.send(observer, "air", "c"), "ACCEPTED")
        self.assertEqual(self.send(observer, "air", "c"), "DUPLICATE")
        state = self.observer().snapshot()
        self.assertEqual([dev["status"] for dev in state["devices"]], ["RECEIVING", "MISSING_RECEIPT"])
        self.assertEqual(state["recent_events"][0],
                         {"device": "air", "due_at": 1360, "kind": "RECEIPT_RESUMED", "recorded_at": 3280})
        self.assertEqual(len(state["recent_events"]), 3)

    def test_receipt_arriving_between_polls_preserves_the_gap(self):
        observer = self.observer()
        self.time = 1361
        self.assertEqual(self.send(observer, "air", "a"), "ACCEPTED")
        state = observer.snapshot()
        self.assertEqual({row["kind"] for row in state["recent_events"] if row["device"] == "air"},
                         {"MISSING_RECEIPT", "RECEIPT_RESUMED"})
        self.assertEqual([row["due_at"] for row in state["recent_events"]], [1360, 1360, 1360])

    def test_stale_replayed_and_out_of_order_receipts_cannot_extend_window(self):
        observer = self.observer()
        self.assertEqual(self.send(observer, "air", "a"), "ACCEPTED")
        self.time = 1100
        self.assertEqual(self.send(observer, "air", "a"), "REPLAY")
        self.assertEqual(self.send(observer, "air", "b", 999), "STALE_OR_OUT_OF_ORDER")
        self.assertEqual(self.send(observer, "air", "b", 1131), "STALE_OR_OUT_OF_ORDER")
        self.time = 1360
        self.assertEqual(self.send(observer, "air", "b", 1000), "STALE_OR_OUT_OF_ORDER")
        self.assertEqual(observer.snapshot()["devices"][0]["status"], "MISSING_RECEIPT")

    def test_signature_covers_device_audience_and_digest(self):
        with self.assertRaisesRegex(ValueError, "receipt rejected"):
            verified_receipt(self.envelope("air", "a", signer="pro"), "trial", self.keys)
        good = self.envelope("air", "a")
        with self.assertRaisesRegex(ValueError, "receipt rejected"):
            verified_receipt(good, "different-monitor", self.keys)
        changed = json.loads(good)
        changed["receipt"]["evidence_sha256"] = "b" * 64
        with self.assertRaisesRegex(ValueError, "receipt rejected"):
            verified_receipt(canonical(changed), "trial", self.keys)
        with self.assertRaisesRegex(ValueError, "receipt rejected"):
            verified_receipt(good.replace(b'"device":"air"', b'"device":"pro","device":"air"'),
                             "trial", self.keys)

    def test_clock_rollback_and_configuration_drift_are_reported(self):
        observer = self.observer()
        self.time = 1001
        observer.snapshot()
        self.time = 1000
        with self.assertRaisesRegex(ValueError, "clock moved backwards"):
            observer.snapshot()
        with self.assertRaisesRegex(ValueError, "configuration mismatch"):
            Observer(self.path, "different-monitor", self.keys, clock=lambda: 1001)

    def test_signed_inactivity_is_durable_and_expires_into_a_gap(self):
        observer = self.observer()
        self.assertEqual(self.send(observer, "air", "a"), "ACCEPTED")
        self.assertEqual(self.send(observer, "pro", "b"), "ACCEPTED")
        record = {"device": "air", "audience": "trial", "starts_at": 1100, "ends_at": 2000}
        signature = self.private["air"].sign(message(record))
        envelope = canonical({"receipt": record, "signature": signature.hex()})
        self.assertEqual(observer.plan(*verified_receipt(envelope, "trial", self.keys, plan=True)),
                         "ACCEPTED")
        self.assertEqual(observer.plan(record, signature), "DUPLICATE")
        with self.assertRaisesRegex(ValueError, "receipt rejected"):
            verified_receipt(envelope, "trial", self.keys)
        self.time = 1450
        observer = self.observer()
        self.assertEqual([row["status"] for row in observer.snapshot()["devices"]],
                         ["PLANNED_INACTIVITY", "MISSING_RECEIPT"])
        self.time = 2000
        self.assertEqual(observer.snapshot()["devices"][0]["status"], "AWAITING_RESUMPTION")
        self.time = 2360
        self.assertEqual(observer.snapshot()["devices"][0]["status"], "MISSING_RECEIPT")
        self.assertEqual(observer.snapshot()["recent_events"][0]["due_at"], 2360)
        self.assertEqual(self.send(observer, "air", "c"), "ACCEPTED")
        self.assertEqual(observer.snapshot()["devices"][0]["status"], "RECEIVING")

    def test_inactivity_cannot_relabel_an_existing_gap(self):
        observer = self.observer()
        self.assertEqual(self.send(observer, "air", "a"), "ACCEPTED")
        self.time = 1361
        record = {"device": "air", "audience": "trial", "starts_at": 1400, "ends_at": 1500}
        self.assertEqual(observer.plan(record, self.private["air"].sign(message(record))), "PLAN_CONFLICT")
        self.assertEqual(observer.snapshot()["devices"][0]["status"], "MISSING_RECEIPT")

    def test_http_ingest_and_private_status(self):
        observer = self.observer()
        handler = handler_for(observer, "trial", self.keys, "ingest", "status")

        class Connection:
            def __init__(self, request):
                self.input = BytesIO(request)
                self.output = BytesIO()

            def settimeout(self, seconds):
                assert seconds > 0

            def makefile(self, mode, _buffering):
                assert mode == "rb"
                return self.input

            def sendall(self, data):
                self.output.write(data)

        def call(path, token=None, body=None):
            method = "GET" if body is None else "POST"
            headers = [f"{method} {path} HTTP/1.0"]
            if token:
                headers.append(f"Authorization: Bearer {token}")
            if body is not None:
                headers.append(f"Content-Length: {len(body)}")
            connection = Connection(("\r\n".join(headers) + "\r\n\r\n").encode() + (body or b""))
            handler(connection, ("127.0.0.1", 1), None)
            head, result = connection.output.getvalue().split(b"\r\n\r\n", 1)
            return int(head.split(b" ", 2)[1]), json.loads(result)

        self.assertEqual(call("/healthz"), (200, {"status": "ok"}))
        self.assertEqual(call("/v1/status", "ingest")[0], 401)
        evidence = self.path.with_suffix(".json")
        evidence.write_bytes(b'{"status":"complete"}')
        envelope = make_receipt("trial", "air", self.time, evidence, self.private["air"])
        self.assertEqual(call("/v1/receipts", "status", envelope)[0], 401)
        self.assertEqual(call("/v1/receipts", "ingest", self.envelope("air", "a", signer="pro"))[0], 400)
        self.assertEqual(call("/v1/receipts", "ingest", envelope)[0], 201)
        self.assertEqual(call("/v1/receipts", "ingest", envelope)[0], 200)
        self.assertEqual(call("/v1/status", "status")[1]["devices"][0]["status"], "RECEIVING")
