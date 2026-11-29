import unittest

from resource_miner.use_license_gate import ASK_FIRST, PROCEED, use_decision


def row(*terms):
    return {"license_files": [{"file": f"F{i}", "terms": t} for i, t in enumerate(terms)]}


class UseLicenseGateTests(unittest.TestCase):
    def check(self, r, use, decision, reason):
        self.assertEqual(use_decision(r, use), {"decision": decision, "reason_code": reason})

    def test_link_is_always_allowed(self):
        self.check(row("ALL_RIGHTS_RESERVED"), "SHOW_LINK", PROCEED, "LINK_ONLY")
        self.check(None, "SHOW_LINK", PROCEED, "LINK_ONLY")

    def test_public_is_not_permission(self):
        self.check({"license_files": []}, "CLONE_AND_RUN", ASK_FIRST, "NO_LICENSE_FILE")
        self.check({}, "COPY_CODE", ASK_FIRST, "NO_LICENSE_FILE")

    def test_all_rights_reserved_asks(self):
        self.check(row("ALL_RIGHTS_RESERVED"), "CLONE_AND_RUN", ASK_FIRST, "ALL_RIGHTS_RESERVED")

    def test_reserved_wins_over_a_permissive_file(self):
        self.check(row("ALL_RIGHTS_RESERVED", "MIT"), "CLONE_AND_RUN", ASK_FIRST, "ALL_RIGHTS_RESERVED")
        self.check(row("Apache-2.0", "ALL_RIGHTS_RESERVED"), "FORK", ASK_FIRST, "ALL_RIGHTS_RESERVED")

    def test_disagreeing_permissive_files_ask(self):
        self.check(row("MIT", "Apache-2.0"), "COPY_CODE", ASK_FIRST, "LICENSE_FILES_DISAGREE")

    def test_unknown_terms_ask(self):
        self.check(row("GPL-3.0"), "COPY_CODE", ASK_FIRST, "TERMS_NOT_ON_ALLOWLIST")
        self.check(row("mit"), "COPY_CODE", ASK_FIRST, "TERMS_NOT_ON_ALLOWLIST")

    def test_matching_permissive_files_proceed(self):
        self.check(row("MIT", "MIT"), "CLONE_AND_RUN", PROCEED, "LICENSE_GRANTS_USE")
        self.check(row("Apache-2.0"), "FORK", PROCEED, "LICENSE_GRANTS_USE")

    def test_unknown_use_and_bad_rows_ask(self):
        self.check(row("MIT"), "DEPLOY", ASK_FIRST, "UNKNOWN_USE")
        self.check(None, "CLONE_AND_RUN", ASK_FIRST, "NO_ROW")
        self.check({"license_files": ["MIT"]}, "CLONE_AND_RUN", ASK_FIRST, "UNREADABLE_LICENSE_FILE")
        self.check({"license_files": [{"file": "LICENSE"}]}, "CLONE_AND_RUN", ASK_FIRST, "UNREADABLE_LICENSE_FILE")
        self.check(row(*["MIT"] * 21), "CLONE_AND_RUN", ASK_FIRST, "TOO_MANY_LICENSE_FILES")

    def test_padded_terms_never_proceed(self):
        for padded in ("MIT ", " MIT", "\tApache-2.0\n", "MIT\u3000", ""):
            self.check(row(padded), "CLONE_AND_RUN", ASK_FIRST, "TERMS_NOT_ON_ALLOWLIST")
        self.check(row("MIT", " MIT"), "COPY_CODE", ASK_FIRST, "LICENSE_FILES_DISAGREE")

    def test_non_list_license_files_ask(self):
        self.check({"license_files": "MIT"}, "CLONE_AND_RUN", ASK_FIRST, "NO_LICENSE_FILE")
        self.check({"license_files": {"terms": "MIT"}}, "FORK", ASK_FIRST, "NO_LICENSE_FILE")

    def test_non_string_use_asks(self):
        self.check(row("MIT"), ["CLONE_AND_RUN"], ASK_FIRST, "UNKNOWN_USE")
        self.check(row("MIT"), None, ASK_FIRST, "UNKNOWN_USE")


if __name__ == "__main__":
    unittest.main()
