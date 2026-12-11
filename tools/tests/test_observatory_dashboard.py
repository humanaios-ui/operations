"""Observatory E0 verification suite: generator, event pipeline guards, status indicator, workflow gating.

Offline and synthetic: no network, no secrets, no GitHub access. Scratch dirs live under build/ in the repo.
Run: python3 -m unittest tools.tests.test_observatory_dashboard -v   (PyYAML required for the workflow tests)
"""
import copy
import hashlib
import importlib.util
import json
import re
import shutil
import tempfile
import unittest
import xml.dom.minidom as md
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parents[2]


def _load(name, rel):
    spec = importlib.util.spec_from_file_location(name, ROOT / rel)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


G = _load("observatory_dashboard", "tools/observatory_dashboard_v1_0.py")
S = _load("observatory_status", "tools/observatory_status_v1_0.py")
SHA = "a" * 40
SHA2 = "b" * 40
GEN = "2026-12-06T12:00:00Z"


def baseline():
    comps = [{"name": n, "label": "native implementation", "path": "x/%d" % i, "present": True, "note": ""}
             for i, n in enumerate(G.COMPONENTS)]
    return {"schema": "humanaios-observatory-observation/v1", "source_repo": "example/repo", "observed_sha": SHA,
            "observed_at": "2026-12-06T11:00:00Z", "head_sha_at_observation": SHA,
            "ci": {"check_runs": [{"name": "unit", "status": "completed", "conclusion": "success", "head_sha": SHA},
                                  {"name": "lint", "status": "completed", "conclusion": "skipped", "head_sha": SHA}],
                   "combined_status": {"state": "success", "head_sha": SHA}},
            "issues_open": 4, "prs_open": 3, "prs_merged_total": 10,
            "review_threads": {"unresolved": 0, "prs_with_unresolved": [], "prs_scanned": 3},
            "authorization": {"revoked": []}, "components": comps,
            "edges": [{"from": "INTENT-OS", "to": "Resource Miner", "evidence_path": "x", "observed": True, "evidence_present": True}],
            "findings_ids": ["F-1", "H-2"], "experiments_dirs": 2, "workflow_files": 5,
            "recent_prs": [{"number": 1, "title": "ok", "state": "OPEN"}]}


def build(obs, gen=GEN, prev=None, affected=None):
    return G.build_outputs(obs, gen, prev, affected)


def cmap(manifest):
    return {c["id"]: c for c in manifest["claims"]}


def changed_claims(a, b):
    ca, cb = cmap(a), cmap(b)
    return {k for k in set(ca) | set(cb) if (ca.get(k) or {}).get("status") != (cb.get(k) or {}).get("status")
            or (ca.get(k) or {}).get("statement") != (cb.get(k) or {}).get("statement")}


class Scratch(unittest.TestCase):
    def setUp(self):
        (ROOT / "build").mkdir(exist_ok=True)
        self.tmp = Path(tempfile.mkdtemp(dir=ROOT / "build", prefix="obs-test-"))
        self.addCleanup(shutil.rmtree, self.tmp, True)


class GeneratorClaims(unittest.TestCase):
    def test_baseline_valid_and_green_only_in_scope(self):
        text, m = build(baseline())
        self.assertEqual(G.validate_outputs(text, m), [])
        c = cmap(m)
        self.assertEqual(c["CI_HEAD"]["status"], "GREEN")
        for k in ("L_INDEP", "L_HUMAN", "L_DEPLOY", "L_BENEFIT", "L_NET", "L_LOCAL"):
            self.assertEqual(c[k]["status"], "GRAY", k)
        self.assertEqual(m["freshness"]["status"], "FRESH")
        self.assertNotIn("READY:", m["disposition"].replace("NOT RELEASE-READY", ""))

    def test_failed_ci_changes_only_ci_claims(self):
        _, base = build(baseline())
        o = baseline()
        o["ci"]["check_runs"].append({"name": "boom", "status": "completed", "conclusion": "failure", "head_sha": SHA})
        _, m = build(o)
        self.assertEqual(cmap(m)["CI_HEAD"]["status"], "RED")
        self.assertEqual(cmap(m)["L_HOSTED"]["status"], "RED")
        self.assertEqual(changed_claims(base, m), {"CI_HEAD", "L_HOSTED", "CI_CONTRADICTION"})
        self.assertIn("NOT RELEASE-READY", m["disposition"])

    def test_new_unresolved_thread_changes_only_thread_claim(self):
        _, base = build(baseline())
        o = baseline()
        o["review_threads"] = {"unresolved": 2, "prs_with_unresolved": [7], "prs_scanned": 3}
        _, m = build(o)
        self.assertEqual(changed_claims(base, m), {"THREADS"})
        self.assertEqual(cmap(m)["THREADS"]["status"], "AMBER")
        self.assertEqual(cmap(m)["CI_HEAD"]["status"], "GREEN")

    def test_partial_thread_scan_is_lower_bound(self):
        o = baseline()
        o["review_threads"]["prs_scanned"] = 2
        _, m = build(o)
        self.assertIn(">= 0", cmap(m)["THREADS"]["statement"])
        self.assertIn("PARTIAL SCAN", cmap(m)["THREADS"]["statement"])

    def test_outdated_source_revision_is_stale_never_green(self):
        o = baseline()
        o["head_sha_at_observation"] = SHA2
        text, m = build(o)
        self.assertEqual(m["freshness"]["status"], "STALE")
        self.assertNotEqual(cmap(m)["CI_HEAD"]["status"], "GREEN")
        self.assertTrue(cmap(m)["CI_HEAD"]["stale"])
        self.assertEqual(G.validate_outputs(text, m), [])
        self.assertIn("STALE", text["operations-observatory.svg"])

    def test_old_observation_age_is_stale_and_missing_head_unknown(self):
        _, m = build(baseline(), gen="2027-01-30T00:00:00Z")
        self.assertEqual(m["freshness"]["status"], "STALE")
        o = baseline()
        del o["head_sha_at_observation"]
        self.assertEqual(build(o)[1]["freshness"]["status"], "UNKNOWN")

    def test_ci_head_sha_mismatch_is_stale_not_green(self):
        o = baseline()
        for r in o["ci"]["check_runs"]:
            r["head_sha"] = SHA2
        _, m = build(o)
        c = cmap(m)["CI_HEAD"]
        self.assertNotEqual(c["status"], "GREEN")
        self.assertIn("UNKNOWN", c["statement"])
        o2 = baseline()
        o2["ci"]["check_runs"].append({"name": "old", "status": "completed", "conclusion": "success", "head_sha": SHA2})
        _, m2 = build(o2)
        self.assertEqual(cmap(m2)["CI_HEAD"]["status"], "AMBER")
        self.assertIn("EXCLUDED as STALE", cmap(m2)["CI_HEAD"]["statement"])

    def test_pending_ci_is_not_green(self):
        o = baseline()
        o["ci"]["check_runs"].append({"name": "slow", "status": "in_progress", "conclusion": None, "head_sha": SHA})
        self.assertEqual(cmap(build(o)[1])["CI_HEAD"]["status"], "AMBER")

    def test_conflicting_evidence_preserved(self):
        o = baseline()
        o["ci"]["check_runs"].append({"name": "boom", "status": "completed", "conclusion": "failure", "head_sha": SHA})
        o["issues_open"] = [4, 9]
        _, m = build(o)
        c = cmap(m)
        self.assertIn("CI_CONTRADICTION", c)
        self.assertEqual(c["CI_HEAD"]["status"], "RED")
        self.assertEqual(c["CI_CONTRADICTION"]["decision"], "HOLD")
        self.assertEqual(c["ISSUES_OPEN"]["decision"], "HOLD")
        self.assertIn("CONFLICTING", c["ISSUES_OPEN"]["statement"])
        self.assertNotRegex(c["ISSUES_OPEN"]["statement"], r"Open issues: \d")

    def test_unknown_measurement_is_not_zero(self):
        o = baseline()
        o["issues_open"] = None
        del o["review_threads"]
        _, m = build(o)
        c = cmap(m)
        self.assertEqual(c["ISSUES_OPEN"]["status"], "GRAY")
        self.assertIn("UNKNOWN", c["ISSUES_OPEN"]["statement"])
        self.assertEqual(c["THREADS"]["status"], "GRAY")
        self.assertNotIn(" 0 ", c["THREADS"]["statement"])

    def test_revoked_authorization_blocks_and_nothing_promoted(self):
        o = baseline()
        o["authorization"] = {"revoked": ["deploy-grant"]}
        o["outcomes"] = {"authorized_for_deployment": "VERIFIED", "human_accepted": "VERIFIED"}
        text, m = build(o)
        c = cmap(m)
        self.assertEqual(c["AUTH"]["status"], "RED")
        self.assertEqual(c["L_DEPLOY"]["status"], "RED")
        self.assertIn("NOT RELEASE-READY", m["disposition"])
        self.assertEqual(G.validate_outputs(text, m), [])

    def test_ladder_cannot_be_promoted_past_gap(self):
        o = baseline()
        o["outcomes"] = {"human_accepted": "VERIFIED", "human_benefit": "VERIFIED"}
        text, m = build(o)
        c = cmap(m)
        self.assertEqual(c["L_HUMAN"]["status"], "AMBER")
        self.assertEqual(c["L_HUMAN"]["decision"], "HOLD")
        self.assertEqual(c["L_BENEFIT"]["status"], "AMBER")
        self.assertEqual(G.validate_outputs(text, m), [])

    def test_validator_rejects_promoted_ladder(self):
        text, m = build(baseline())
        for c in m["claims"]:
            if c["id"] == "L_HUMAN":
                c["status"] = "GREEN"
        self.assertTrue(any("promoted" in p for p in G.validate_outputs(text, m)))

    def test_missing_dependency_holds_claim(self):
        o = baseline()
        del o["components"]
        _, m = build(o)
        c = cmap(m)
        self.assertEqual(c["COMP_WITNESS"]["decision"], "HOLD")
        self.assertEqual(c["L_IMPLEMENTED"]["status"], "GRAY")
        claims = [{"id": "X", "depends_on": ["NOPE"], "hold_reason": None, "status": "GREEN", "inputs": [], "statement": "s"}]
        G.apply_dependency_holds(claims)
        self.assertEqual(claims[0]["status"], "GRAY")
        self.assertIn("NOPE", claims[0]["hold_reason"])

    def test_missing_component_path_is_gray_not_present(self):
        o = baseline()
        o["components"][4]["present"] = False
        c = cmap(build(o)[1])
        self.assertEqual(c["COMP_TRUTH_MAINTENANCE"]["status"], "GRAY")
        self.assertIn("NOT FOUND", c["COMP_TRUTH_MAINTENANCE"]["statement"])

    def test_restricted_keys_dropped(self):
        o = baseline()
        o["private_notes"] = "ghp_" + "A" * 30
        o["raw_transcript"] = "secret person@example.org"
        text, m = build(o)
        blob = "".join(text.values())
        self.assertNotIn("ghp_", blob)
        self.assertNotIn("person@example.org", blob)
        self.assertEqual(m["restricted_keys_dropped"], 2)

    def test_secret_like_token_in_allowed_field_fails_validation(self):
        o = baseline()
        o["recent_prs"][0]["title"] = "ghp_" + "A" * 30
        text, m = build(o)
        self.assertTrue(any("secret-like" in p for p in G.validate_outputs(text, m)))


class SvgSafety(unittest.TestCase):
    def test_malformed_source_content_is_escaped(self):
        o = baseline()
        o["recent_prs"] = [{"number": "1<x>", "title": '<script>alert(1)</script> "q" & \x00\x07 </desc><svg onload=alert(1)>', "state": "OPEN\n"}]
        o["components"][0]["note"] = "<img src=http://evil.example/x>"
        text, m = build(o)
        svg = text["operations-observatory.svg"]
        md.parseString(svg.encode())
        self.assertNotIn("<script", svg.lower())
        self.assertNotIn("<svg onload", svg.lower())
        self.assertNotIn("<img", svg)
        self.assertEqual(G.validate_outputs(text, m), [])

    def test_wellformed_no_remote_refs_deterministic(self):
        t1, m1 = build(baseline())
        t2, m2 = build(baseline())
        self.assertEqual(t1, t2)
        svg = t1["operations-observatory.svg"]
        md.parseString(svg.encode())
        self.assertNotRegex(svg.lower(), r"<(script|foreignobject|iframe|image|style)\b")
        self.assertNotIn("href", svg)
        self.assertNotRegex(svg.replace('xmlns="http://www.w3.org/2000/svg"', ""), r"https?://")
        self.assertIn('viewBox="0 0 1600', svg)
        self.assertIn("<title", svg)
        self.assertIn("<desc", svg)

    def test_every_status_has_text_and_shape(self):
        s = G.Svg()
        for st in G.STATUSES:
            s.icon(0, 0, st)
        self.assertEqual(len(s.o), 5)
        self.assertEqual(len(set(s.o)), 5)  # distinct glyph geometry per status, not just colour
        for st in G.STATUSES:
            self.assertIn(st, G.STATUS_LABEL)

    def test_snapshot_identity_embedded_everywhere(self):
        text, m = build(baseline())
        for f in G.SNAPSHOT_FILES:
            blob = text[f]
            self.assertIn(SHA, blob, f)
            self.assertIn(GEN, blob, f)
            self.assertIn("FRESH", blob, f)
            self.assertIn("2026-12-06T11:00:00Z", blob, f)


class PipelineGuards(Scratch):
    def run_p(self, obs, ev, gen=GEN, publish=True, **kw):
        return G.run_pipeline(obs, ev, str(self.tmp / "snap"), str(self.tmp / "out"), gen, publish)

    def files(self):
        return {f: (self.tmp / "snap" / f).read_bytes() for f in G.SNAPSHOT_FILES}

    def test_publish_then_duplicate_event_is_noop(self):
        ev = {"name": "workflow_run"}
        r1 = self.run_p(baseline(), ev)
        self.assertEqual(r1["action"], "PUBLISHED")
        before = self.files()
        r2 = self.run_p(baseline(), ev, gen="2026-12-06T13:00:00Z")
        self.assertEqual(r2["action"], "NOOP_DUPLICATE")
        self.assertEqual(self.files(), before)

    def test_dry_run_does_not_touch_snapshot(self):
        r = self.run_p(baseline(), {"name": "push"}, publish=False)
        self.assertEqual(r["action"], "DRY_RUN_WRITTEN")
        self.assertFalse((self.tmp / "snap").exists())
        self.assertTrue((self.tmp / "out" / "operations-observatory.svg").exists())

    def test_unchanged_content_is_no_commit(self):
        self.run_p(baseline(), {"name": "push"})
        before = self.files()
        o = baseline()
        o["workflow_files"] = 6  # input hash changes, rendered content does not
        r = self.run_p(o, {"name": "push"}, gen="2026-12-06T13:30:00Z")
        self.assertEqual(r["action"], "NOOP_UNCHANGED")
        self.assertEqual(self.files(), before)

    def test_generation_time_excluded_from_change_hash(self):
        a = build(baseline(), "2026-12-06T12:00:00Z")[1]["content_hash"]
        b = build(baseline(), "2026-12-06T12:05:00Z")[1]["content_hash"]
        self.assertEqual(a, b)
        o = baseline()
        o["issues_open"] = 5
        self.assertNotEqual(a, build(o)[1]["content_hash"])

    def test_own_output_events_do_not_retrigger(self):
        for ev in ({"name": "push", "paths": ["docs/observatory/operations-observatory.svg", "docs/observatory/observatory-manifest.json"]},
                   {"name": "push", "actor": "github-actions[bot]", "is_own_output": True},
                   {"name": "push", "message": "refresh observatory [skip ci]"}):
            r = self.run_p(baseline(), ev)
            self.assertEqual(r["action"], "IGNORED_OWN_OUTPUT", ev)
        self.assertFalse((self.tmp / "snap").exists())
        r = self.run_p(baseline(), {"name": "push", "paths": ["docs/observatory/x.svg", "tools/a.py"]})
        self.assertEqual(r["action"], "PUBLISHED")

    def test_malformed_event_payload_holds(self):
        for ev in (None, [], {}, {"name": "evil"}, {"name": "push", "sha": "zz"}, {"name": "push", "paths": "a"}, {"name": 5}):
            self.assertEqual(self.run_p(baseline(), ev)["action"], "HOLD_MALFORMED_EVENT", ev)
        self.assertFalse((self.tmp / "snap").exists())

    def test_event_selects_affected_claims_and_reuses_the_rest(self):
        self.run_p(baseline(), {"name": "push"})
        o = baseline()
        o["issues_open"] = 5
        r = self.run_p(o, {"name": "issues"}, gen="2026-12-06T14:00:00Z")
        self.assertEqual(r["action"], "PUBLISHED")
        self.assertIn("ISSUES_OPEN", r["affected_claims"])
        self.assertNotIn("CI_HEAD", r["affected_claims"])
        self.assertEqual(r["decisions"]["ISSUES_OPEN"], "RECOMPUTE")
        self.assertEqual(r["decisions"]["CI_HEAD"], "VALIDATED_REUSE")
        self.assertEqual(r["decisions"]["COMP_WITNESS"], "VALIDATED_REUSE")

    def test_push_paths_refine_sources(self):
        kind, srcs = G.classify_event({"name": "push", "paths": ["GOVERNANCE.md"]})
        self.assertEqual(kind, "OK")
        self.assertIn("authorization", srcs)
        self.assertNotIn("findings", srcs)

    def test_generator_failure_preserves_last_valid_snapshot_and_status_shows_stale(self):
        self.run_p(baseline(), {"name": "push"})
        before = self.files()
        o = baseline()
        o["issues_open"] = 9
        with mock.patch.object(G, "build_outputs", side_effect=RuntimeError("boom")):
            r = self.run_p(o, {"name": "issues"}, gen="2026-12-06T15:00:00Z")
        self.assertEqual(r["action"], "FAILED_PRESERVED")
        self.assertEqual(r["failure_class"], "GENERATOR")
        self.assertEqual(self.files(), before)
        st = S.compute(json.loads(before["observatory-manifest.json"]), SHA, "GENERATOR", "2026-12-06T15:00:00Z")
        self.assertEqual(st["state"], "STALE")
        self.assertEqual(st["last_valid_source_sha"], SHA)
        self.assertEqual(st["failure_class"], "GENERATOR")
        badge = S.badge(st)
        md.parseString(badge.encode())
        self.assertIn("STALE", badge)
        self.assertIn(SHA[:12], badge)

    def test_validation_failure_preserves_snapshot(self):
        self.run_p(baseline(), {"name": "push"})
        before = self.files()
        o = baseline()
        o["issues_open"] = 9
        with mock.patch.object(G, "validate_outputs", return_value=["forced"]):
            r = self.run_p(o, {"name": "issues"}, gen="2026-12-06T15:00:00Z")
        self.assertEqual((r["action"], r["failure_class"]), ("FAILED_PRESERVED", "VALIDATION"))
        self.assertEqual(self.files(), before)

    def test_stale_previous_snapshot_is_not_duplicate_blocked(self):
        self.run_p(baseline(), {"name": "push"})
        # same inputs much later: the age rule makes the snapshot STALE, so reprocessing is allowed
        r = self.run_p(baseline(), {"name": "schedule"}, gen="2027-01-30T00:00:00Z")
        self.assertIn(r["action"], ("PUBLISHED", "NOOP_UNCHANGED"))
        self.assertNotEqual(r["action"], "NOOP_DUPLICATE")


class StatusIndicator(Scratch):
    def test_states(self):
        _, m = build(baseline())
        self.assertEqual(S.compute(m, SHA, "NONE", GEN)["state"], "FRESH")
        self.assertEqual(S.compute(m, SHA2, "NONE", GEN)["state"], "STALE")
        self.assertEqual(S.compute(m, None, "NONE", GEN)["state"], "UNKNOWN")
        self.assertEqual(S.compute(None, SHA, "NONE", GEN)["state"], "UNKNOWN")
        self.assertEqual(S.compute(m, SHA, "weird", GEN)["failure_class"], "UNKNOWN")

    def test_status_cli_works_without_generator_and_leaves_snapshot_alone(self):
        snap = self.tmp / "snap"
        snap.mkdir()
        _, m = build(baseline())
        (snap / "observatory-manifest.json").write_text(json.dumps(m))
        before = (snap / "observatory-manifest.json").read_bytes()
        S.main(["--snapshot-dir", str(snap), "--out-dir", str(self.tmp / "st"), "--head-sha", SHA2, "--failure-class", "COLLECTION",
                "--checked-at", GEN])
        st = json.loads((self.tmp / "st" / "observatory-status.json").read_text())
        self.assertEqual((st["state"], st["failure_class"]), ("STALE", "COLLECTION"))
        self.assertEqual((snap / "observatory-manifest.json").read_bytes(), before)
        self.assertNotRegex(Path(ROOT / "tools/observatory_status_v1_0.py").read_text(), r"(?m)^\s*(import|from)\s+observatory_dashboard")

    def test_badge_escapes_hostile_manifest(self):
        st = S.compute({"observed_sha": SHA, "generated_at": "<script>x</script>"}, SHA2, "NONE", GEN)
        badge = S.badge(st)
        md.parseString(badge.encode())
        self.assertNotIn("<script", badge)


class WorkflowGating(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        try:
            import yaml
        except ImportError:
            raise unittest.SkipTest("PyYAML not installed")
        cls.path = ROOT / ".github/workflows/observatory-update.yml"
        cls.text = cls.path.read_text()
        cls.wf = yaml.safe_load(cls.text)
        cls.on = cls.wf.get("on", cls.wf.get(True))

    def test_schedule_is_commented_out(self):
        self.assertNotIn("schedule", self.on)
        self.assertRegex(self.text, r"(?m)^\s*#\s*schedule:.*EXPLICIT AUTHORIZATION")

    def test_every_job_gated_on_variable_default_unset(self):
        for name, job in self.wf["jobs"].items():
            self.assertIn("vars.OBSERVATORY_ENABLED == 'true'", job["if"], name)
            self.assertIn("github-actions[bot]", job["if"], name)

    def test_event_and_dispatch_triggers_present(self):
        for k in ("push", "pull_request", "workflow_run", "issues", "pull_request_review", "workflow_dispatch"):
            self.assertIn(k, self.on)
        self.assertIn("docs/observatory/**", self.on["push"]["paths-ignore"])
        self.assertIn("docs/observatory/**", self.on["pull_request"]["paths-ignore"])

    def test_least_privilege_no_write(self):
        def perms(d):
            return d.get("permissions", {})
        self.assertTrue(perms(self.wf))
        for scope, val in perms(self.wf).items():
            self.assertEqual(val, "read", scope)
        for job in self.wf["jobs"].values():
            for scope, val in perms(job).items():
                self.assertEqual(val, "read", scope)
        self.assertNotIn("secrets.", self.text)

    def test_no_publish_or_commit_back(self):
        code = "\n".join(l for l in self.text.splitlines() if not l.strip().startswith("#"))
        for bad in ("git push", "git commit", "--publish", "gh pr create", "contents: write", "pull-requests: write"):
            self.assertNotIn(bad, code)
        self.assertEqual(set(self.wf["jobs"]), {"refresh", "status"})

    def test_actions_pinned_by_sha_and_checkout_trusted_ref(self):
        uses = [st["uses"] for j in self.wf["jobs"].values() for st in j["steps"] if "uses" in st]
        self.assertTrue(uses)
        for u in uses:
            self.assertRegex(u, r"@[0-9a-f]{40}$")
        self.assertIn("default_branch", self.text)
        self.assertNotIn("persist-credentials: true", self.text)

    def test_concurrency_group_cancels_stale_runs(self):
        c = self.wf["concurrency"]
        self.assertEqual(c["group"], "observatory-update")
        self.assertTrue(c["cancel-in-progress"])

    def test_status_job_independent_of_refresh_success(self):
        job = self.wf["jobs"]["status"]
        self.assertIn("always()", job["if"])
        self.assertEqual(job["needs"], "refresh")
        self.assertNotIn("observatory_dashboard", json.dumps(job))


class CommittedSnapshot(unittest.TestCase):
    def test_committed_snapshot_bound_to_observed_sha_and_reproducible(self):
        d = ROOT / "docs/observatory"
        if not (d / "observatory-manifest.json").exists():
            self.skipTest("no committed snapshot")
        m = json.loads((d / "observatory-manifest.json").read_text())
        obs = json.loads((d / "observation_input.json").read_text())
        self.assertEqual(m["observed_sha"], obs["observed_sha"])
        text, m2 = G.build_outputs(obs, m["generated_at"])
        for f in G.SNAPSHOT_FILES:
            self.assertEqual((d / f).read_text(), text[f], f)
        self.assertEqual(G.validate_outputs(text, m2), [])
        self.assertIn(m["observed_sha"], (d / "OBSERVATORY_REPORT.md").read_text())


if __name__ == "__main__":
    unittest.main()
