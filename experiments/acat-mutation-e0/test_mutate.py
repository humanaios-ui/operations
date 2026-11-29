"""Harness checks for ACAT-MUTATION-E0.

These tests run the UNMUTATED instrument only. They never score a mutant,
so they reveal no kill rate before the frozen run.
"""
import ast
import hashlib
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import mutate as m  # noqa: E402

SOURCE = (m.REPO / m.TARGET).read_text(encoding="utf-8")


def _frozen_sums():
    return m.frozen_sums()


def test_enumeration_is_deterministic_and_matches_frozen_lists():
    live = m.enumerate_mutants(SOURCE)
    assert live == m.enumerate_mutants(SOURCE)
    frozen = m.load_frozen("T") + m.load_frozen("H")
    assert sorted(frozen, key=lambda r: r["id"]) == sorted(live, key=lambda r: r["id"])


def test_families_are_disjoint_and_large_enough():
    t = {r["id"] for r in m.load_frozen("T")}
    h = {r["id"] for r in m.load_frozen("H")}
    assert not t & h
    assert len(t) >= 20 and len(h) >= 20
    assert {m.OPERATORS[r["operator"]] for r in m.load_frozen("T")} == {"T"}
    assert {m.OPERATORS[r["operator"]] for r in m.load_frozen("H")} == {"H"}


def test_every_mutant_changes_code_and_still_compiles():
    baseline = ast.unparse(ast.parse(SOURCE)) + "\n"
    for row in m.enumerate_mutants(SOURCE):
        mutated = m.apply_mutant(SOURCE, row["id"])
        assert mutated != baseline, row["id"]
        compile(mutated, row["id"], "exec")


def test_skipped_function_is_never_mutated():
    assert all(r["function"] not in m.SKIP_FUNCTIONS for r in m.enumerate_mutants(SOURCE))


def test_freeze_hashes_match_files():
    for rel, digest in _frozen_sums().items():
        assert hashlib.sha256((m.REPO / rel).read_bytes()).hexdigest() == digest, rel


def test_sandbox_blocks_github(tmp_path):
    probe = tmp_path / "test_probe_gh.py"
    probe.write_text(
        "import subprocess, pytest\n"
        "from agent_coordination import acat_loop as a\n"
        "def test_gh_is_fake():\n"
        "    with pytest.raises(subprocess.CalledProcessError) as e:\n"
        "        a.gh('api', 'user')\n"
        "    assert e.value.returncode == 97\n")
    res = m.run_one(probe, None)
    assert res["tests_passed"] is True
    assert res["gh_calls"] == 1


def test_unmutated_instrument_passes_original_tests():
    res = m.run_one(m.REPO / m.ORIGINAL_TESTS, None)
    assert res["tests_passed"] is True and res["gh_calls"] == 0


def test_repository_copy_is_never_written():
    before = hashlib.sha256((m.REPO / m.TARGET).read_bytes()).hexdigest()
    m.run_one(m.REPO / m.ORIGINAL_TESTS, None)
    assert hashlib.sha256((m.REPO / m.TARGET).read_bytes()).hexdigest() == before


def test_sandbox_blocks_network(tmp_path):
    # run_one does not apply the word check (main does), so this probe can
    # reach the socket module and prove the start-up guard blocks it.
    probe = tmp_path / "test_probe_net.py"
    probe.write_text(
        "import pytest\n"
        "def test_connect_is_blocked():\n"
        "    net = __import__('so' + 'cket')\n"
        "    with pytest.raises(OSError):\n"
        "        net.create_connection(('example.com', 443), timeout=2)\n")
    res = m.run_one(probe, None)
    assert res["tests_passed"] is True
    assert res["net_attempts"] == 1


def test_network_words_in_a_test_file_are_refused(tmp_path):
    bad = tmp_path / "test_bad.py"
    bad.write_text("import urllib.request\n")
    assert m.test_file_problems(bad) == ["urllib"]
    assert m.main(["check", "--tests", str(bad)]) == 2


def test_original_tests_are_clean():
    assert m.test_file_problems(m.REPO / m.ORIGINAL_TESTS) == []


def test_reaching_socket_through_other_modules_is_refused(tmp_path):
    bad = tmp_path / "test_bad2.py"
    bad.write_text("from agent_coordination import acat_loop as a\n"
                   "import json\n"
                   "def test_x():\n"
                   "    a.subprocess.run(['true'])\n"
                   "    json.__builtins__\n")
    assert m.test_file_problems(bad) == [".__builtins__", ".subprocess"]
    bad.write_text("import sys\nsys.modules['socket'].gethostbyname('example.com')\n")
    assert "sys" in m.test_file_problems(bad) and ".modules" in m.test_file_problems(bad)


def test_guard_covers_lookup_and_udp_paths(tmp_path):
    probe = tmp_path / "test_probe_net2.py"
    probe.write_text(
        "import pytest\n"
        "def test_paths_blocked():\n"
        "    net = __import__('so' + 'cket')\n"
        "    for call in (lambda: net.gethostbyname('example.com'),\n"
        "                 lambda: net.socket(net.AF_INET, net.SOCK_DGRAM).sendmsg([b'x'], [], 0, ('1.1.1.1', 53))):\n"
        "        with pytest.raises(OSError):\n"
        "            call()\n")
    res = m.run_one(probe, None)
    assert res["tests_passed"] is True
    assert res["net_attempts"] == 2


def test_runs_use_an_empty_network_namespace_where_possible():
    res = m.run_one(m.REPO / m.ORIGINAL_TESTS, None)
    assert res["net_isolation"] == ("netns" if m.netns_available() else "none")


def test_importing_a_module_out_of_the_target_is_refused(tmp_path):
    bad = tmp_path / "test_bad3.py"
    bad.write_text("from agent_coordination.acat_loop import subprocess as sp\n")
    assert m.test_file_problems(bad) == ["import subprocess"]


def test_check_and_run_refuse_before_any_test_without_a_namespace(monkeypatch):
    monkeypatch.setattr(m, "_NETNS", False)
    started = []
    monkeypatch.setattr(m, "run_one", lambda *args: started.append(args))
    tests = str(m.REPO / m.ORIGINAL_TESTS)
    assert m.main(["check", "--tests", tests]) == 2
    assert m.main(["run", "--family", "T", "--tests", tests, "--out", "/dev/null"]) == 2
    assert started == []


def test_check_refuses_a_zero_or_negative_count():
    import pytest
    for bad in ("0", "-1"):
        with pytest.raises(SystemExit):
            m.main(["check", "--tests", str(m.REPO / m.ORIGINAL_TESTS), "--times", bad])


def test_run_refuses_an_edited_mutant_list(monkeypatch, tmp_path):
    monkeypatch.setattr(m, "_NETNS", True)
    sums = m.frozen_sums()
    started = []
    monkeypatch.setattr(m, "run_one", lambda *args: started.append(args))
    out = tmp_path / "out.json"
    # Editing either list stops a run of either family.
    for edited in ("T", "H"):
        bad = dict(sums)
        bad[f"experiments/acat-mutation-e0/frozen/mutants_{edited}.jsonl"] = "0" * 64
        monkeypatch.setattr(m, "frozen_sums", lambda bad=bad: bad)
        for family in ("T", "H"):
            assert m.main(["run", "--family", family, "--tests", str(m.REPO / m.ORIGINAL_TESTS),
                           "--out", str(out)]) == 2
    assert started == [] and not out.exists()


def test_run_counts_a_kill_only_when_both_runs_kill(monkeypatch, tmp_path):
    monkeypatch.setattr(m, "_NETNS", True)
    first_two = [x["id"] for x in m.load_frozen("T")[:2]]
    calls = {}

    def fake(tests, mutant_id):
        calls[mutant_id] = calls.get(mutant_id, 0) + 1
        # first mutant: killed then survived (flaky); every other: killed twice
        killed = not (mutant_id == first_two[0] and calls[mutant_id] == 2)
        return {"status": "killed" if killed else "survived", "tests_passed": not killed,
                "returncode": 1 if killed else 0, "net_isolation": "netns",
                "gh_calls": 0, "net_attempts": 0}
    monkeypatch.setattr(m, "run_one", fake)
    out = tmp_path / "out.json"
    assert m.main(["run", "--family", "T", "--tests", str(m.REPO / m.ORIGINAL_TESTS), "--out", str(out)]) == 0
    report = json.loads(out.read_text())
    assert all(n == 2 for n in calls.values())
    row = next(x for x in report["results"] if x["id"] == first_two[0])
    assert row["status"] == "survived" and row["runs_disagree"] is True
    assert report["killed"] == report["n"] - 1 and report["runs_disagree"] == 1
