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
        r = vr.check(self.d, self.receipts, expected_roles=2)
        self.assertEqual(r["verdict"], "CUSTODY_PASS")
        self.assertEqual(r["roles"]["runner"]["matched_files"], ["sub/run.py"])

    def test_edited_file_fails_closed(self):
        (self.d / "a.md").write_bytes(b"protocol bytes, edited")
        r = vr.check(self.d, self.receipts, expected_roles=2)
        self.assertEqual(r["verdict"], "NOT_COMPARABLE")
        self.assertEqual(r["roles"]["protocol"]["status"], "MISSING")

    def test_duplicate_copy_is_flagged(self):
        (self.d / "copy.md").write_bytes(b"protocol bytes")
        r = vr.check(self.d, self.receipts, expected_roles=2)
        self.assertEqual(r["roles"]["protocol"]["status"], "DUPLICATE")
        self.assertEqual(r["verdict"], "NOT_COMPARABLE")

    def test_published_receipts_file_has_six_roles(self):
        import json
        receipts = json.loads(vr.DEFAULT_RECEIPTS.read_text())["receipts"]
        self.assertEqual(len(receipts), 6)
        for v in receipts.values():
            self.assertRegex(v, r"^[0-9a-f]{64}$")

    def test_empty_receipts_is_an_error_not_a_pass(self):
        with self.assertRaises(vr.ReceiptsError):
            vr.check(self.d, {}, expected_roles=None)

    def test_wrong_role_count_is_an_error(self):
        with self.assertRaises(vr.ReceiptsError):
            vr.check(self.d, self.receipts)  # default expects 6 roles

    def test_malformed_digest_is_an_error(self):
        with self.assertRaises(vr.ReceiptsError):
            vr.check(self.d, {"protocol": "abc", "runner": self.receipts["runner"]}, expected_roles=2)

    def test_uppercase_digest_accepted(self):
        up = {k: v.upper() for k, v in self.receipts.items()}
        self.assertEqual(vr.check(self.d, up, expected_roles=2)["verdict"], "CUSTODY_PASS")

    def test_extra_files_listed_as_unreceipted(self):
        (self.d / "helper.py").write_bytes(b"helper bytes")
        r = vr.check(self.d, self.receipts, expected_roles=2)
        self.assertEqual(r["verdict"], "CUSTODY_PASS")
        self.assertEqual(r["unreceipted"], ["helper.py"])

    def test_duplicate_digest_across_roles_is_an_error(self):
        dup = {"protocol": self.receipts["protocol"], "runner": self.receipts["protocol"]}
        with self.assertRaises(vr.ReceiptsError):
            vr.check(self.d, dup, expected_roles=2)

    def test_symlinks_are_listed_not_followed(self):
        import os
        os.symlink(self.d / "a.md", self.d / "link.md")
        r = vr.check(self.d, self.receipts, expected_roles=2)
        self.assertEqual(r["skipped_symlinks"], ["link.md"])
        self.assertEqual(r["roles"]["protocol"]["status"], "MATCH")

    def test_cli_exit_codes(self):
        import json, os
        rp = self.d.parent / (self.d.name + "_receipts.json")
        rp.write_text(json.dumps({"receipts": {}}))
        try:
            self.assertEqual(vr.main(["x", str(self.d), str(rp)]), 2)
            self.assertEqual(vr.main(["x", str(self.d / "nope")]), 2)
        finally:
            os.remove(rp)


if __name__ == "__main__":
    unittest.main()
