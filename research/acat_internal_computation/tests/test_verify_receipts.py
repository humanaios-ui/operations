"""Synthetic tests for the V0 custody check. No real package bytes are used."""
import hashlib
import importlib.util
import pathlib
import tempfile
import unittest

MODULE = pathlib.Path(__file__).resolve().parents[1] / "verify_receipts.py"
SPEC = importlib.util.spec_from_file_location("verify_receipts", MODULE)
vr = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(vr)


def digest(b: bytes) -> str:
    return hashlib.sha256(b).hexdigest()


class CustodyTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.d = pathlib.Path(self.tmp.name)
        (self.d / "a.md").write_bytes(b"protocol bytes")
        (self.d / "sub").mkdir()
        (self.d / "sub" / "run.py").write_bytes(b"runner bytes")
        self.receipts = {"protocol": digest(b"protocol bytes"), "runner": digest(b"runner bytes")}

    def tearDown(self):
        self.tmp.cleanup()

    def test_all_roles_match_by_hash_not_name(self):
        r = vr.check(self.d, self.receipts)
        self.assertEqual(r["verdict"], "CUSTODY_PASS")
        self.assertEqual(r["roles"]["runner"]["matched_files"], ["sub/run.py"])

    def test_edited_file_fails_closed(self):
        (self.d / "a.md").write_bytes(b"protocol bytes, edited")
        r = vr.check(self.d, self.receipts)
        self.assertEqual(r["verdict"], "NOT_COMPARABLE")
        self.assertEqual(r["roles"]["protocol"]["status"], "MISSING")

    def test_duplicate_copy_is_flagged(self):
        (self.d / "copy.md").write_bytes(b"protocol bytes")
        r = vr.check(self.d, self.receipts)
        self.assertEqual(r["roles"]["protocol"]["status"], "DUPLICATE")
        self.assertEqual(r["verdict"], "NOT_COMPARABLE")

    def test_published_receipts_file_has_six_roles(self):
        import json
        receipts = json.loads(vr.DEFAULT_RECEIPTS.read_text())["receipts"]
        self.assertEqual(len(receipts), 6)
        for v in receipts.values():
            self.assertRegex(v, r"^[0-9a-f]{64}$")


if __name__ == "__main__":
    unittest.main()
