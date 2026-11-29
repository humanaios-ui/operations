"""Sentry error reporting stays off without SENTRY_DSN and sends no private data when on."""
from __future__ import annotations

import importlib
import os
import unittest
from unittest import mock

from resource_miner import sentry_watch

try:
    import sentry_sdk
except ImportError:  # CI may run without it; the off-path tests still run
    sentry_sdk = None


class SentryWatchOff(unittest.TestCase):
    def setUp(self):
        importlib.reload(sentry_watch)

    def test_no_dsn_means_off(self):
        with mock.patch.dict(os.environ, {"SENTRY_DSN": ""}):
            self.assertFalse(sentry_watch.init("resource-miner"))
        sentry_watch.report(RuntimeError("ignored"))  # off: returns quietly

    def test_dsn_without_sdk_stays_off(self):
        with mock.patch.dict(os.environ, {"SENTRY_DSN": "https://public@example.invalid/1"}), \
             mock.patch.dict("sys.modules", {"sentry_sdk": None}):
            self.assertFalse(sentry_watch.init("resource-miner"))


@unittest.skipIf(sentry_sdk is None, "sentry-sdk not installed")
class SentryWatchOn(unittest.TestCase):
    def setUp(self):
        importlib.reload(sentry_watch)

    def tearDown(self):
        sentry_sdk.init(dsn=None)

    def test_reports_fault_without_locals(self):
        sent = []

        class Capture(sentry_sdk.transport.Transport):
            def capture_envelope(self, envelope):
                sent.append(envelope)

        with mock.patch.dict(os.environ, {"SENTRY_DSN": "https://public@example.invalid/1"}):
            self.assertTrue(sentry_watch.init("resource-miner"))
        sentry_sdk.get_client().transport = Capture(sentry_sdk.get_client().options)
        secret_local = "-".join(["local", "value", "kept", "home"])  # noqa: F841 - built at run time; must not be sent
        try:
            raise RuntimeError("boom")
        except RuntimeError as exc:
            sentry_watch.report(exc)
        sentry_sdk.flush()
        events = [item.payload.json for env in sent for item in env.items if item.type == "event"]
        self.assertEqual(len(events), 1)
        event = events[0]
        self.assertEqual(event["tags"]["service"], "resource-miner")
        self.assertNotIn("local-value-kept-home", repr(event))
        self.assertNotIn("request", event)


if __name__ == "__main__":
    unittest.main()
