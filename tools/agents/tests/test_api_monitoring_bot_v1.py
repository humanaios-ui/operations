"""Deterministic, network-free contract tests for API monitor."""
import importlib.util
import io
import json
import tempfile
import unittest
from contextlib import redirect_stdout
from pathlib import Path
from unittest.mock import patch

SCRIPT = Path(__file__).resolve().parents[1] / "api_monitoring_bot_v1.py"
spec = importlib.util.spec_from_file_location("monitor_e0", SCRIPT)
monitor = importlib.util.module_from_spec(spec)
spec.loader.exec_module(monitor)


class APIMonitorTests(unittest.TestCase):
    def test_default_never_calls_live_probes(self):
        with patch.object(monitor, "probe_metaculus", side_effect=AssertionError("network")):
            with patch.object(monitor, "probe_supabase", side_effect=AssertionError("network")):
                result = monitor.collect()
        self.assertTrue(all(v["status"] == "NOT_RUN" for v in result.values()))

    def test_no_false_railway_or_anthropic_health(self):
        with patch.object(monitor, "probe_metaculus", return_value={"status": "PASS", "reason": "mock"}):
            with patch.object(monitor, "probe_supabase", return_value={"status": "PASS", "reason": "mock"}):
                result = monitor.collect(live=True)
        self.assertEqual(result["railway"]["status"], "UNKNOWN")
        self.assertEqual(result["anthropic"]["status"], "NOT_RUN")

    def test_failure_exits_nonzero(self):
        bad = {"status": "FAIL", "reason": "HTTP 403"}
        with patch.object(monitor, "probe_metaculus", return_value=bad):
            with patch.object(monitor, "probe_supabase", return_value={"status": "PASS", "reason": "ok"}):
                with redirect_stdout(io.StringIO()):
                    self.assertEqual(monitor.main(["--live"]), 1)

    def test_incomplete_live_checks_exit_nonzero(self):
        good = {"status": "PASS", "reason": "fixture"}
        with patch.object(monitor, "probe_metaculus", return_value=good):
            with patch.object(monitor, "probe_supabase", return_value=good):
                with redirect_stdout(io.StringIO()):
                    self.assertEqual(monitor.main(["--live"]), 2)

    def test_offline_writes_only_when_out_given(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "receipt.json"
            with redirect_stdout(io.StringIO()):
                self.assertEqual(monitor.main(["--out", str(path)]), 0)
            receipt = json.loads(path.read_text())
            self.assertEqual(receipt["mode"], "OFFLINE")
            self.assertEqual(receipt["authority_effect"], "NONE")
            self.assertEqual(receipt["checks"]["railway"]["status"], "NOT_RUN")

    def test_record_requires_explicit_live(self):
        with redirect_stdout(io.StringIO()):
            with self.assertRaises(SystemExit) as exc:
                monitor.main(["--record"])
        self.assertEqual(exc.exception.code, 2)

    def test_unconfigured_credentials_are_unknown(self):
        with patch.dict("os.environ", {"SUPABASE_URL": "", "SUPABASE_KEY": ""}):
            self.assertEqual(monitor.probe_supabase()["status"], "UNKNOWN")

    def test_metaculus_without_token_does_not_call_network(self):
        with patch.dict("os.environ", {"METACULUS_TOKEN": ""}):
            with patch.object(monitor, "requests", None):
                self.assertEqual(monitor.probe_metaculus()["status"], "UNKNOWN")


if __name__ == "__main__":
    unittest.main()
