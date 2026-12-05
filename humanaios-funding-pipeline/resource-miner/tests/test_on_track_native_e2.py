"""E2: bounded native contract replay, test only, authority_effect NONE.

Related #641, #640, #928 and #943. No network or production writes by this test.
The FLTA fixture is a minimal connector snapshot, not a signed GitHub attestation.
The candidate module is exact source from #943, exercised with base dependencies,
not a merge of that branch. Existing scope restrictions must remain in force.
"""
from __future__ import annotations

import copy
import hashlib
import json
from pathlib import Path
import runpy
import types
import unittest
from resource_miner import on_track_reflex as reflex
from resource_miner import on_track_progress as progress

ROOT = Path(__file__).resolve().parents[3]
BASE = "d540f0c8b2776e56c72c1eff3d2b0bb61d08664d"
CANDIDATE = "#!/usr/bin/env python3\n\"\"\"Join declared GitHub work with a separate live HTTP test into a non-authorizing view.\n\nBuilder v1.7 compliant. The receipt is UNSIGNED; digest checks detect accidental\nchanges, not forgery. Tested local HTTP never means a human achieved the goal.\n\"\"\"\nfrom __future__ import annotations\n\nimport argparse\nimport hashlib\nimport json\nimport re\nfrom pathlib import Path\nfrom resource_miner.on_track_execution import digest as digest_execution\n\nTOOL_NAME = \"on_track_progress\"\nTOOL_VERSION = \"0.2.0\"\nTOOL_CATEGORY = \"reporting_tool\"\nTOOL_SESSION = \"S-101826-on-track-join\"\nTOOL_ZONE = 1\n\nREF_URL = re.compile(r\"^https://github\\.com/humanaios-ui/operations/(issues|pull)/[0-9]+$\")\nMAX_REPORT = 1048576\nMAX_ITEMS = 500\n\n\ndef digest(value: dict) -> str:\n    return hashlib.sha256(json.dumps(value, sort_keys=True, separators=(\",\", \":\"),\n                                     ensure_ascii=True).encode(\"utf-8\")).hexdigest()\n\n\ndef projection(report: dict, receipt: dict | None) -> dict:\n    if report.get(\"schema\") != \"humanaios.on_track_reflex/v0.1\" or report.get(\"overall\") != \"UNVERIFIED\":\n        raise ValueError(\"Reflex schema or state refused\")\n    if report.get(\"authority_effect\") != \"NONE\" or report.get(\"merge_authority\") is not False:\n        raise ValueError(\"Reflex may not authorize\")\n    saved = report.get(\"snapshot_sha256\")\n    unsigned = {k: v for k, v in report.items() if k != \"snapshot_sha256\"}\n    if not isinstance(saved, str) or digest(unsigned) != saved:\n        raise ValueError(\"Observer snapshot digest mismatch (not cryptographic attestation)\")\n    scope = report.get(\"scope\")\n    if not isinstance(scope, dict) or scope.get(\"repository\") != \"humanaios-ui/operations\":\n        raise ValueError(\"Unexpected work scope\")\n    counts = report.get(\"counts\")\n    if not isinstance(counts, dict) or counts.get(\"verified_user_outcomes\") != 0:\n        raise ValueError(\"Unexpected claimed human outcome\")\n    items = report.get(\"items\")\n    if not isinstance(items, list) or len(items) > MAX_ITEMS:\n        raise ValueError(\"Invalid work collection\")\n    shown = []\n    for row in items:\n        if not isinstance(row, dict):\n            raise ValueError(\"Invalid work row\")\n        if row.get(\"goal_mapping\") not in (\"DECLARED_ANCHOR\", \"DECLARED_BY_AUTHOR\"):\n            continue\n        if row.get(\"authority_effect\") != \"NONE\" or row.get(\"operator_outcome\") != \"UNVERIFIED\":\n            raise ValueError(\"Unverified claim elevated\")\n        if row.get(\"landing_state\", \"UNVERIFIED\") not in (\"UNVERIFIED\", \"AT_RISK\"):\n            raise ValueError(\"Unsupported landing state\")\n        url = row.get(\"url\")\n        if not isinstance(url, str) or not REF_URL.fullmatch(url):\n            raise ValueError(\"Unsafe work link\")\n        shown.append({\n            \"url\": url,\n            \"ref\": str(row.get(\"ref\", \"\"))[:90],\n            \"title\": str(row.get(\"title\", \"\"))[:160],\n            \"goal_mapping\": row[\"goal_mapping\"],\n            \"landing_state\": row.get(\"landing_state\", \"UNVERIFIED\"),\n            \"next_action\": str(row.get(\"next_action\", \"\"))[:220],\n        })\n    technical = {\"state\": \"UNVERIFIED\", \"environment\": \"NOT_TESTED\",\n                 \"candidate_count\": 0, \"receipt_digest\": None,\n                 \"provenance\": \"NO_EXECUTION_RECEIPT\"}\n    if receipt is not None:\n        if (not isinstance(receipt, dict)\n                or receipt.get(\"schema\") != \"humanaios.on_track_execution/v0.2\"\n                or receipt.get(\"environment\") != \"LOCAL_LOOPBACK_HTTP\"\n                or receipt.get(\"technical_state\") != \"TESTED_LOCAL_HTTP\"\n                or receipt.get(\"user_outcome\") != \"UNVERIFIED\"\n                or receipt.get(\"production_deployment\") != \"UNVERIFIED\"\n                or receipt.get(\"authority_effect\") != \"NONE\"\n                or receipt.get(\"attestation\") != \"UNSIGNED_WORKFLOW_ARTIFACT\"):\n            raise ValueError(\"Execution report cannot grant user success\")\n        receipt_hash = receipt.get(\"sha256\")\n        if not isinstance(receipt_hash, str) or digest_execution(\n            {k: v for k, v in receipt.items() if k != \"sha256\"}\n        ) != receipt_hash:\n            raise ValueError(\"Execution digest mismatch\")\n        checks = receipt.get(\"checks\")\n        if not isinstance(checks, list) or checks != [\n            \"GET /intent-os:200\",\n            \"GET /on-track:200\",\n            \"POST /api/intent snapshot:matching public candidates\",\n            \"POST /api/intent unrelated goal:abstains\",\n        ]:\n            raise ValueError(\"Incomplete HTTP checks\")\n        count = receipt.get(\"candidate_count\")\n        if isinstance(count, bool) or not isinstance(count, int) or not 1 <= count <= 10:\n            raise ValueError(\"Invalid candidate count\")\n        technical = {\"state\": \"TESTED_LOCAL_HTTP\", \"environment\": \"LOCAL_LOOPBACK_HTTP\",\n                     \"candidate_count\": count, \"receipt_digest\": receipt_hash,\n                     \"provenance\": \"UNSIGNED_WORKFLOW_ARTIFACT_NOT_INDEPENDENT_ATTESTATION\"}\n    payload = {\n        \"schema\": \"humanaios.on_track_progress/v0.2\",\n        \"question\": \"What actually moves us toward a usable INTENT-OS and Resource Miner?\",\n        \"overall\": \"UNVERIFIED\",\n        \"technical_execution\": technical,\n        \"human_user_outcome\": \"UNVERIFIED\",\n        \"production_deployment\": \"UNVERIFIED\",\n        \"observed_scope\": {\n            \"repository\": scope[\"repository\"],\n            \"inspected\": scope.get(\"items_examined\", 0),\n            \"mapped_declarations\": len(shown),\n            \"unmapped\": counts.get(\"unmapped\", 0),\n            \"partial_sample\": bool(scope.get(\"sampling_truncated\") or scope.get(\"may_omit_closed_work\")\n                                   or not scope.get(\"cross_repository_coverage\")),\n            \"source_digest\": saved,\n        },\n        \"linked_work\": shown[:30],\n        \"next_milestone\": \"Verify public deployment and human objective-to-resource decision with independent receipt.\",\n        \"limitations\": (\"The HTTP probe ran against local service + stored snapshot only. \"\n                        \"It did not check live funding, deployed commit, user interaction, \"\n                        \"eligibility or third-party source reachability. Unmapped does not mean off-track.\"),\n        \"authority_effect\": \"NONE\",\n        \"merge_authority\": False,\n        \"deployment_authority\": False,\n    }\n    payload[\"sha256\"] = digest(payload)\n    return payload\n\n\ndef embed(template: str, payload: dict) -> str:\n    marker = \"<!--@@EMBED_SNAPSHOT@@-->\"\n    if template.count(marker) != 1:\n        raise ValueError(\"Progress HTML template marker missing or repeated\")\n    raw = json.dumps(payload, ensure_ascii=True, separators=(\",\", \":\"))\n    safe = raw.replace(\"<\", \"\\\\u003c\").replace(\">\", \"\\\\u003e\").replace(\"&\", \"\\\\u0026\")\n    return template.replace(marker, '<script id=\"embedded-progress\" type=\"application/json\">' + safe + '</script>')\n\n\ndef read_json(path: Path) -> dict:\n    if path.stat().st_size > MAX_REPORT:\n        raise ValueError(\"Report size exceeds bound\")\n    value = json.loads(path.read_text(encoding=\"utf-8\"))\n    if not isinstance(value, dict):\n        raise ValueError(\"Expected JSON object\")\n    return value\n\n\ndef smoke_test():\n    assert REF_URL.fullmatch(\"https://github.com/humanaios-ui/operations/pull/822\")\n    assert not REF_URL.fullmatch(\"https://evil.example/pull/822\")\n    assert \"\\\\u003c\" in embed(\"<!--@@EMBED_SNAPSHOT@@-->\", {\"x\": \"</script><b>\"})\n    print(\"on-track progress smoke test: PASS\")\n\n\ndef main() -> int:\n    p = argparse.ArgumentParser(description=__doc__)\n    p.add_argument(\"--report\", type=Path)\n    p.add_argument(\"--receipt\", type=Path)\n    p.add_argument(\"--template\", type=Path)\n    p.add_argument(\"--json-out\", type=Path)\n    p.add_argument(\"--html-out\", type=Path)\n    p.add_argument(\"--smoke-test\", action=\"store_true\")\n    args = p.parse_args()\n    try:\n        if args.smoke_test:\n            smoke_test()\n            return 0\n        if not args.report or not args.json_out or not args.template or not args.html_out:\n            raise ValueError(\"--report, --template, --json-out, and --html-out required\")\n        r = projection(read_json(args.report), read_json(args.receipt) if args.receipt else None)\n        args.json_out.parent.mkdir(parents=True, exist_ok=True)\n        args.html_out.parent.mkdir(parents=True, exist_ok=True)\n        args.json_out.write_text(json.dumps(r, indent=2) + \"\\n\", encoding=\"utf-8\")\n        args.html_out.write_text(embed(args.template.read_text(encoding=\"utf-8\"), r), encoding=\"utf-8\")\n        print(\"On-track progress:\", r[\"overall\"], r[\"technical_execution\"][\"state\"],\n              \"mapped:\", r[\"observed_scope\"][\"mapped_declarations\"], \"digest:\", r[\"sha256\"])\n        return 0\n    except (ValueError, OSError, KeyError, TypeError, json.JSONDecodeError) as e:\n        print(\"On-track progress UNVERIFIED: \" + type(e).__name__ + \": \" + str(e))\n        return 2\n\n\nif __name__ == \"__main__\":\n    raise SystemExit(main())\n"
CANDIDATE_BLOB = "77820b9bbacd1ed0c5c841ac082a3e9c51405663"
FLTA = json.loads("[{\"number\":24,\"title\":\"FLTA IBI persistence E0.2 — private field desk candidate\",\"state\":\"open\",\"head_sha\":\"340af10379fdc663931ea410c2187f86a8efb59d\",\"draft\":false,\"unresolved\":0,\"runs\":[{\"id\":47581124077,\"conclusion\":\"success\",\"status\":\"completed\"},{\"id\":47581124103,\"conclusion\":\"success\",\"status\":\"completed\"},{\"id\":47581124152,\"conclusion\":\"success\",\"status\":\"completed\"},{\"id\":47581118691,\"conclusion\":\"success\",\"status\":\"completed\"}],\"pull_request\":{\"url\":\"https://github.com/humanaios-ui/findlocaltattooartists/pull/24\"},\"body\":\"\"},{\"number\":26,\"title\":\"Z1 E0: DRIP Tattoo Heritage Band chest-pulse versus plain-link comparison\",\"state\":\"open\",\"head_sha\":\"3f61578d354445795825f61d586f479d2667a3c1\",\"draft\":false,\"unresolved\":0,\"runs\":[{\"id\":47580988766,\"conclusion\":\"success\",\"status\":\"completed\"},{\"id\":47580988785,\"conclusion\":\"success\",\"status\":\"completed\"},{\"id\":47580988694,\"conclusion\":\"success\",\"status\":\"completed\"},{\"id\":47580988647,\"conclusion\":\"success\",\"status\":\"completed\"},{\"id\":47580988700,\"conclusion\":\"success\",\"status\":\"completed\"},{\"id\":47580988628,\"conclusion\":\"success\",\"status\":\"completed\"},{\"id\":47580988688,\"conclusion\":\"success\",\"status\":\"completed\"},{\"id\":47580988640,\"conclusion\":\"success\",\"status\":\"completed\"}],\"pull_request\":{\"url\":\"https://github.com/humanaios-ui/findlocaltattooartists/pull/26\"},\"body\":\"\"},{\"number\":18,\"title\":\"FLTA-MARKETING-STACK-E0 — draft marketing stack, ten concepts and foundation review\",\"state\":\"open\",\"head_sha\":\"30d8df7b75dca650acd7c77d443a44d0cb3a0e28\",\"draft\":false,\"unresolved\":1,\"runs\":[{\"id\":47581029737,\"conclusion\":\"success\",\"status\":\"completed\"},{\"id\":47581029775,\"conclusion\":\"success\",\"status\":\"completed\"},{\"id\":47581029684,\"conclusion\":\"failure\",\"status\":\"completed\"},{\"id\":47581029741,\"conclusion\":\"success\",\"status\":\"completed\"}],\"pull_request\":{\"url\":\"https://github.com/humanaios-ui/findlocaltattooartists/pull/18\"},\"body\":\"\"}]")

def git_blob(data):
    return hashlib.sha1(b"blob " + str(len(data)).encode() + b"\0" + data).hexdigest()

def rehash(report):
    report["snapshot_sha256"] = reflex._digest(
        {k: v for k, v in report.items() if k != "snapshot_sha256"}
    )
    return report

def native_report():
    return reflex.build_report([
        {"number": 928, "title": "On-Track Reflex", "state": "open", "body": ""},
        {"number": 641, "title": "Signal Router integration", "state": "open", "body": ""},
    ], source="OFFLINE_FIXTURE", execution_sha=BASE)

class NativeE2Tests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        for path, sha in [
            (Path(reflex.__file__), "25bcb7d1be105d4e7869f9b918436eac430e2709"),
            (Path(progress.__file__), "9449dc5a87fc7cb33229b80fe05ab7d13745059f"),
            (ROOT / "tools/ai_context_generator_v0_1.py", "15301a55083c186a41f11b0974b09c1496935f49"),
        ]:
            if git_blob(path.read_bytes()) != sha:
                raise AssertionError("Native source differs from pinned blob: " + path.name)
        if git_blob(CANDIDATE.encode("utf-8")) != CANDIDATE_BLOB:
            raise AssertionError("#943 source does not match pinned blob")
        cls.candidate = types.ModuleType("candidate_943")
        exec(compile(CANDIDATE, "candidate_943.py", "exec"), cls.candidate.__dict__)
        cls.router = runpy.run_path(str(ROOT / "tools/ai_context_generator_v0_1.py"),
                                    run_name="native_e2_router")["AIContextGenerator"]

    def test_01_native_operations_observer_to_consumer(self):
        report = native_report()
        view = progress.projection(report, None)
        self.assertEqual(report["counts"]["mapped_declarations"], 1)
        self.assertEqual(report["counts"]["unmapped"], 1)
        self.assertEqual(view["linked_work"][0]["ref"], "humanaios-ui/operations#928")
        self.assertEqual(view["overall"], "UNVERIFIED")
        self.assertEqual(view["human_user_outcome"], "UNVERIFIED")
        self.assertFalse(view["merge_authority"])
        self.assertFalse(view["deployment_authority"])
        self.assertEqual(report, native_report())

    def test_02_native_flta_scope_refusal(self):
        with self.assertRaisesRegex(ValueError, "allowlisted repo"):
            reflex.build_report(FLTA, repo="humanaios-ui/findlocaltattooartists")
        report = native_report()
        report["scope"]["repository"] = "humanaios-ui/findlocaltattooartists"
        with self.assertRaisesRegex(ValueError, "Unexpected work scope"):
            progress.projection(rehash(report), None)

    def test_03_native_foreign_link_refusal(self):
        report = native_report()
        row = next(r for r in report["items"] if r["goal_mapping"] == "DECLARED_ANCHOR")
        row["url"] = "https://github.com/humanaios-ui/findlocaltattooartists/pull/24"
        with self.assertRaisesRegex(ValueError, "Unsafe work link"):
            progress.projection(rehash(report), None)

    def test_04_native_route_counterexample(self):
        route = self.router._infer_attention_route(None, {"body": "authority_effect: NONE"})
        self.assertEqual(route, "NEEDS_HUMAN")
        print("E2 OBSERVED DEFECT: keyword router misclassifies non-authority prose")

    def test_05_native_false_landing_state_counterexample(self):
        for state in ("ON_TRACK", "OBSERVED"):
            report = native_report()
            row = next(r for r in report["items"] if r["goal_mapping"] == "DECLARED_ANCHOR")
            row["landing_state"] = state
            view = progress.projection(rehash(report), None)
            self.assertEqual(view["linked_work"][0]["landing_state"], state)
            self.assertEqual(view["overall"], "UNVERIFIED")
        print("E2 OBSERVED DEFECT: native projection passes unsupported row states")

    def test_06_exact_943_candidate_refuses_forged_states(self):
        for state in ("ON_TRACK", "OBSERVED", "", None, True, [], {}):
            with self.subTest(state=state):
                report = native_report()
                row = next(r for r in report["items"] if r["goal_mapping"] == "DECLARED_ANCHOR")
                row["landing_state"] = state
                with self.assertRaisesRegex(ValueError, "Unsupported landing state"):
                    self.candidate.projection(rehash(report), None)

    def test_07_exact_943_candidate_preserves_valid_states(self):
        for state in ("UNVERIFIED", "AT_RISK"):
            report = native_report()
            row = next(r for r in report["items"] if r["goal_mapping"] == "DECLARED_ANCHOR")
            row["landing_state"] = state
            view = self.candidate.projection(rehash(report), None)
            self.assertEqual(view["linked_work"][0]["landing_state"], state)
            self.assertEqual(view["human_user_outcome"], "UNVERIFIED")
            self.assertFalse(view["merge_authority"])

    def test_08_native_and_candidate_reject_outcome_escalation(self):
        for module in (progress, self.candidate):
            report = native_report()
            report["counts"]["verified_user_outcomes"] = 1
            with self.assertRaises(ValueError):
                module.projection(rehash(report), None)
            report = native_report()
            report["merge_authority"] = True
            with self.assertRaises(ValueError):
                module.projection(rehash(report), None)

    def test_09_flta_fixture_not_native_authority(self):
        self.assertEqual({x["number"] for x in FLTA}, {18, 24, 26})
        self.assertTrue(all(len(x["head_sha"]) == 40 for x in FLTA))
        self.assertTrue(all(x["state"] == "open" for x in FLTA))
        for x in FLTA:
            self.assertTrue(x["runs"])
        print("E2 FIXTURE", json.dumps(FLTA, sort_keys=True))
        print("E2 native cross-repo integration: HOLD; no foreign IDs relabeled as Operations")

if __name__ == "__main__":
    unittest.main()
