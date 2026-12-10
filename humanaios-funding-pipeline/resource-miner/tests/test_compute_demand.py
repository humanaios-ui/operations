"""Acceptance tests for COMPUTE-DEMAND-E0 using offline source observations."""

import json
import unittest
from unittest.mock import patch

import app

from resource_miner.intent_os import evaluate_objective
from test_intent_os_bridge import candidate


SALAD = candidate(
    resource_id="salad",
    title="Salad compute workloads",
    description="Provide computer resources for customer workloads.",
    source_name="Salad",
    canonical_url="https://salad.com/download/",
    resource_types=[],
    tags=["compute"],
    provider_observation={
        "windows_versions": [10, 11],
        "architecture": "x86_64",
        "recommended_gpu": "NVIDIA RTX 3060",
        "recommended_cpu_cores": 4,
        "recommended_ram_gb": 12,
        "redemption_options": ["PayPal", "prepaid cards"],
    },
)
GOLEM = candidate(
    resource_id="golem",
    title="Golem compute workloads",
    description="Provide computer resources for paid workloads.",
    source_name="Golem",
    canonical_url="https://docs.golem.network/docs/providers/provider-installation",
    resource_types=[],
    tags=["compute"],
    provider_observation={
        "supported_os": "linux",
        "architecture": "x86_64",
        "requires_kvm": True,
        "container_requirements": ["Docker Engine", "Compose"],
        "wsl2_supported": False,
        "payment_asset": "GLM",
    },
)
WINDOWS = {"os": "windows", "version": 11, "architecture": "x86_64"}
LINUX = {"os": "linux", "architecture": "x86_64", "kvm_accessible": True,
         "docker_engine": True, "compose": True}


class ComputeDemandTests(unittest.TestCase):
    def evaluate(self, rows, objective="Find tasks that need computer compute capacity",
                 **context):
        return evaluate_objective(
            objective, rows, source_mode="live", source_status="PUBLIC_SOURCE_REACHED",
            **context,
        )

    def assert_provider(self, row, device, fit, compensation, redemption):
        result = self.evaluate([row], device_profile=device)
        self.assertEqual(result["authority"], "NONE")
        self.assertEqual(result["execution"], "DISABLED")
        self.assertEqual(len(result["candidates"]), 1)
        output = result["candidates"][0]
        self.assertIn("COMPUTATIONAL_DEMAND", output["resource_types"])
        self.assertEqual(output["hardware_fit"], fit)
        self.assertEqual(output["compensation_kind"], compensation)
        self.assertEqual(output["payment_mechanism"], redemption)
        self.assertEqual(output["work_availability"], "UNKNOWN")
        self.assertEqual(output["payout_evidence"], "NONE")

    def test_salad_device_profiles(self):
        windows_with_gpu = dict(WINDOWS, gpu="NVIDIA RTX 3060", cpu_cores=4, ram_gb=16)
        cases = (
            ("S1", windows_with_gpu, "MEETS_RECOMMENDED_SPECS"),
            ("S2", WINDOWS, "UNKNOWN"),
            ("S3 macOS", {"os": "macos", "architecture": "x86_64"}, "UNSUPPORTED_OS"),
            ("S3 Linux", LINUX, "UNSUPPORTED_OS"),
        )
        for case, device, fit in cases:
            with self.subTest(case=case):
                self.assert_provider(SALAD, device, fit, "CASH", "CASH_REDEEMABLE_BALANCE")

    def test_golem_device_profiles(self):
        cases = (
            ("G1", LINUX, "MEETS_HOST_PREREQUISITES"),
            ("G2 missing KVM", dict(LINUX, kvm_accessible=False), "KVM_ACCESS_REQUIRED"),
            ("G2 denied KVM", dict(LINUX, kvm_accessible=False, kvm_present=True),
             "KVM_ACCESS_REQUIRED"),
            ("G3", dict(LINUX, environment="wsl2"), "UNSUPPORTED_CONFIGURATION"),
            ("G4", dict(LINUX, architecture="arm64"), "UNSUPPORTED_ARCHITECTURE"),
        )
        for case, device, fit in cases:
            with self.subTest(case=case):
                self.assert_provider(GOLEM, device, fit, "TOKEN", "GLM")

    def test_compatible_filter(self):
        for row, device in ((SALAD, LINUX), (GOLEM, dict(LINUX, kvm_accessible=False))):
            with self.subTest(provider=row["resource_id"]):
                result = self.evaluate([row], device_profile=device, compatible_only=True)
                self.assertEqual(result["candidates"], [])

    def test_stale_provider_evidence_requires_reverification(self):
        expires_at = "2026-12-09T00:00:00Z"
        for row in (SALAD, GOLEM):
            with self.subTest(provider=row["resource_id"]):
                result = self.evaluate(
                    [dict(row, expires_at=expires_at)],
                    observed_now="2026-12-10T00:00:00Z",
                )
                output = result["candidates"][0]
                self.assertEqual(output["source_verification"], "REVERIFICATION_REQUIRED")
                self.assertEqual(output["expires_at"], expires_at)
                self.assertEqual(output["discovered_at"], row["discovered_at"])
                self.assertEqual(output["work_availability"], "UNKNOWN")

    def test_certificate_failure_is_not_empty_demand(self):
        for row in (SALAD, GOLEM):
            with self.subTest(provider=row["resource_id"]):
                result = self.evaluate(
                    [], provider_id=row["resource_id"], source_error="CERTIFICATE_VERIFY_FAILED",
                )
                self.assertEqual(result["source_status"], "SOURCE_UNAVAILABLE")
                self.assertEqual(result["work_availability"], "UNKNOWN")
                self.assertEqual(result["candidates"], [])

    def test_explicit_empty_queue_differs_from_unpublished_queue(self):
        for queue_count, expected in ((0, "NO_DEMAND_OBSERVED"), (None, "UNKNOWN")):
            with self.subTest(queue_count=queue_count):
                row = dict(SALAD, work_queue_count=queue_count)
                result = self.evaluate([row])
                self.assertEqual(result["candidates"][0]["work_availability"], expected)

    def test_compute_and_cash_filters(self):
        boinc = candidate(
            resource_id="boinc", title="Amicable Numbers volunteer compute",
            description="Volunteer CPU work", source_name="Amicable Numbers",
            canonical_url="https://sech.me/boinc/Amicable/server_status.php",
            resource_types=[], tags=["compute"],
            provider_observation={"payment_asset": None, "volunteer": True},
        )
        job = candidate(
            resource_id="human-job", title="Paid work for a computer operator",
            description="Human employment", canonical_url="https://example.org/job",
            resource_types=["employment"], tags=["work"],
        )
        rows = [SALAD, GOLEM, boinc, job]
        result = self.evaluate(rows)
        self.assertCountEqual(
            [item["resource_id"] for item in result["candidates"]],
            ["salad", "golem", "boinc"],
        )
        volunteer = next(item for item in result["candidates"] if item["resource_id"] == "boinc")
        self.assertEqual(volunteer["compensation_kind"], "VOLUNTEER")
        cash = self.evaluate(rows, compensation_filter="CASH")
        self.assertEqual([item["resource_id"] for item in cash["candidates"]], ["salad"])
        self.assertEqual(cash["candidates"][0]["work_availability"], "UNKNOWN")

    def test_funding_baseline(self):
        grant = candidate()
        query = "Find grants for cloud compute"
        baseline = self.evaluate([grant], query)
        mixed = self.evaluate([grant, SALAD, GOLEM], query)
        self.assertEqual(baseline["matched_count"], 1)
        self.assertEqual(mixed["candidates"], baseline["candidates"])

    def test_http_uses_curated_provider_records_for_compute_search(self):
        body = json.dumps({
            "objective": "Find computer compute tasks",
            "device_profile": dict(WINDOWS, gpu="NVIDIA RTX 3060", cpu_cores=4, ram_gb=16),
        }).encode()
        handler = object.__new__(app.Handler)
        handler.path = "/api/intent"
        handler.headers = {"Content-Type": "application/json", "Content-Length": str(len(body))}
        handler._read_intent_body = lambda length: body
        responses = []
        handler._send_json = lambda payload, status=200: responses.append((status, payload))
        with patch.object(app, "_intent_scan") as ordinary_scan:
            handler.do_POST()

        ordinary_scan.assert_not_called()
        status, result = responses[0]
        self.assertEqual(status, 200)
        self.assertEqual(result["source_status"], "CURATED_PROVIDER_DOCUMENTATION_NOT_LIVE")
        self.assertEqual(result["authority"], "NONE")
        rows = {item["resource_id"]: item for item in result["candidates"]}
        self.assertEqual(set(rows), {"salad", "golem"})
        self.assertEqual(rows["salad"]["hardware_fit"], "MEETS_RECOMMENDED_SPECS")
        self.assertEqual(rows["golem"]["hardware_fit"], "UNSUPPORTED_OS")
        self.assertTrue(all(item["work_availability"] == "UNKNOWN" for item in rows.values()))
