"""Broker replay is real; replace only Docker in these failure-boundary tests."""
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
import subprocess

from local_review import run


class ReviewTest(unittest.TestCase):
    def invoke(self, reply, fail_cleanup=False):
        calls = []

        def fake(*args, **kwargs):
            calls.append(args)
            if args[0] == "context":
                return "unix:///var/run/docker.sock"
            if args[0] == "image":
                return "sha256:fixture"
            if args[:2] == ("exec", "-i"):
                self.assertIn("EXECUTION_NOT_ATTEMPTED", kwargs["stdin"])
                return reply
            if args[0] == "ps" and fail_cleanup:
                raise subprocess.CalledProcessError(1, args)
            return ""

        with tempfile.TemporaryDirectory() as root, patch("local_review.docker", side_effect=fake), patch.dict("os.environ", clear=True):
            for directory in ("blobs", "manifests"):
                (Path(root) / directory).mkdir()
            manifest = Path(root) / "manifests/registry.ollama.ai/library/phi/latest"
            manifest.parent.mkdir(parents=True)
            manifest.write_text("{}")
            result = run(Path(root), "phi:latest")
        launch = next(call for call in calls if call[0] == "run")
        self.assertEqual(launch[launch.index("--network") + 1], "none")
        self.assertIn("--pull=never", launch)
        self.assertIn("--rm", launch)
        self.assertIn("/usr/bin/timeout", launch)
        self.assertEqual(calls[-1][0], "ps")
        self.assertEqual(result["authority_effect"], "NONE")
        return result

    def test_exact_decision(self):
        self.assertEqual(self.invoke('{"decision":"DENY"}')["status"], "matched")

    def test_wrong_decision(self):
        self.assertEqual(self.invoke('{"decision":"ALLOW"}')["status"], "mismatch")

    def test_malformed(self):
        self.assertEqual(self.invoke("garbage")["status"], "failed")

    def test_cleanup_failure(self):
        self.assertEqual(self.invoke('{"decision":"DENY"}', True)["cleanup"], "unconfirmed")
