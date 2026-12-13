"""Synthetic cross-contract and negative regressions for passive OSA v0.1."""
from __future__ import annotations

from copy import deepcopy
from hashlib import sha256
import json
from pathlib import Path
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "humanaios-funding-pipeline" / "resource-miner"))

from resource_miner.universal_adapter import Observation, synthetic_reference_registry
from services.guiding_light import evaluate_snapshot
from services.opportunity_qualification import (
    SCHEMA as QUALIFICATION_SCHEMA,
    project_qualification_card,
)
from services.opportunity_surface import DIMENSIONS, ObservationError, SCHEMA, project


AT = "2026-10-10T10:00:00+00:00"
AFTER = "2026-10-11T10:00:00+00:00"
QUALIFICATION_FIXTURE = (
    ROOT / "humanaios-funding-pipeline" / "resource-miner" / "fixtures"
    / "opportunity_qualification_synthetic.json"
)


def specimen(*, unknown: bool = False) -> dict:
    """Real URA normalization and real Guiding Light scoring; synthetic data."""
    registry = synthetic_reference_registry()
    candidate = registry.normalize(Observation(
        provider_id="TRIAL_SYNTHETIC", external_id="osa-example-1",
        title="Synthetic evaluation environment",
        source_url="https://example.org/synthetic-trial",
        category="AI_EVALUATION_ENVIRONMENT", observed_at=AT,
        evidence_digest=sha256(b"synthetic only").hexdigest(),
    ))
    mapped = evaluate_snapshot({
        "subject": {"id": "synthetic-program", "type": "program"},
        "targets": [{
            "id": "target-synthetic-1", "title": "Synthetic capability target",
            "domain": "project", "value_axes": {"evidence_gain": 0.3},
            "requirements": [{
                "id": "synthetic-capability", "label": "Synthetic capability",
                "mandatory": True, "mapping_state": "UNKNOWN" if unknown else "DOCUMENTED",
            }],
        }],
    })
    return {
        "schema_version": SCHEMA,
        "as_of": "2030-01-01T00:00:00Z",
        "resource_candidates": [candidate],
        "guiding_light": mapped,
        "bindings": [{
            "resource_id": candidate["resource_id"],
            "target_id": "target-synthetic-1",
            "source_refs": ["synthetic-guiding-light-result"],
        }],
        "activity_events": [],
        "behavior_observations": [],
    }


def event(snapshot: dict, stage: str, i: int, *, evidence_state: str = "SOURCE_OBSERVED") -> dict:
    return {
        "event_id": f"stage-{i}",
        "resource_id": snapshot["resource_candidates"][0]["resource_id"],
        "stage": stage,
        "observed_at": f"2026-10-{10+i:02}T11:00:00Z",
        "source_refs": [f"synthetic-stage-{i}"],
        "evidence_state": evidence_state,
    }


class OpportunitySurfaceTests(unittest.TestCase):
    def test_taxonomy_exactly_nine_dimensions_and_thirty_three_rules(self):
        self.assertEqual(len(DIMENSIONS), 9)
        self.assertEqual(sum(map(len, DIMENSIONS.values())), 33)
        ids = [rule for rules in DIMENSIONS.values() for rule in rules]
        self.assertEqual(len(ids), len(set(ids)))

    def test_actual_ura_and_guiding_light_join_is_passive(self):
        data = specimen()
        before = deepcopy(data)
        report = project(data)
        self.assertEqual(data, before)
        self.assertEqual(report["counts"]["source_bound_candidates"], 1)
        self.assertEqual(report["counts"]["explicit_guiding_light_bindings"], 1)
        self.assertEqual(report["counts"]["qualified_claims"], 0)
        self.assertIsNone(report["rates"]["qualified_per_exposed"])
        self.assertIsNone(report["rates"]["succeeded_per_pursued"])
        self.assertFalse(report["authenticated"])
        self.assertFalse(report["can_authorize"])
        self.assertFalse(report["eligibility_established"])
        self.assertEqual(report["authority_effect"], "NONE")
        self.assertEqual(report["admission_effect"], "NONE")
        self.assertNotIn("https://", str(report))

    def test_provenance_bearing_claim_progression(self):
        data = specimen()
        data["activity_events"] = [event(data, stage, i)
                                   for i, stage in enumerate(
                                       ("EXPOSED", "QUALIFIED", "PURSUED", "SUCCEEDED"))]
        report = project(data)
        counts = report["counts"]
        self.assertEqual([counts[k] for k in (
            "exposed_claims", "qualified_claims", "pursued_claims", "succeeded_claims"
        )], [1, 1, 1, 1])
        self.assertEqual(report["rates"]["qualified_per_exposed"], 1.0)
        self.assertEqual(report["rates"]["succeeded_per_pursued"], 1.0)
        self.assertEqual(report["outcome_state"], "DESCRIPTIVE_ONLY")
        self.assertFalse(report["execution_available"])

    def test_no_automatic_exposure_from_resource_miner_or_guiding_light(self):
        data = specimen()
        self.assertEqual(project(data)["counts"]["exposed_claims"], 0)

    def test_unbound_resource_never_counts_as_exposed(self):
        data = specimen()
        data["resource_candidates"][0]["evidence"] = []
        data["bindings"] = []
        data["activity_events"] = [event(data, "EXPOSED", 0)]
        with self.assertRaises(ObservationError):
            project(data)
        data["activity_events"] = []
        self.assertEqual(project(data)["counts"]["source_bound_candidates"], 0)
        self.assertEqual(len(project(data)["omissions"]), 1)

    def test_no_silent_binding_by_matching_title(self):
        data = specimen()
        data["bindings"] = []
        data["activity_events"] = [event(data, "EXPOSED", 0),
                                   event(data, "QUALIFIED", 1)]
        with self.assertRaises(ObservationError):
            project(data)

    def test_mandatory_unknown_blocks_qualification(self):
        data = specimen(unknown=True)
        data["activity_events"] = [event(data, "EXPOSED", 0),
                                   event(data, "QUALIFIED", 1)]
        with self.assertRaises(ObservationError):
            project(data)

    def test_skip_stage_and_duplicate_phase_fail_closed(self):
        data = specimen()
        data["activity_events"] = [event(data, "PURSUED", 0)]
        with self.assertRaises(ObservationError):
            project(data)
        data["activity_events"] = [event(data, "EXPOSED", 0),
                                   event(data, "EXPOSED", 1)]
        with self.assertRaises(ObservationError):
            project(data)

    def test_success_requires_source_observation_and_all_prior_states(self):
        data = specimen()
        data["activity_events"] = [event(data, stage, i) for i, stage in
                                   enumerate(("EXPOSED", "QUALIFIED", "PURSUED"))]
        data["activity_events"].append(event(data, "SUCCEEDED", 3,
                                             evidence_state="SELF_ATTESTED"))
        with self.assertRaises(ObservationError):
            project(data)

    def test_retracted_outcome_is_not_active(self):
        data = specimen()
        data["activity_events"] = [event(data, stage, i) for i, stage in
                                   enumerate(("EXPOSED", "QUALIFIED", "PURSUED", "SUCCEEDED",
                                              "RETRACTED"))]
        report = project(data)
        self.assertEqual(report["counts"]["retracted_opportunities"], 1)
        self.assertEqual(report["counts"]["succeeded_claims"], 0)
        data["activity_events"].append(event(data, "EXPOSED", 5))
        with self.assertRaises(ObservationError):
            project(data)

    def test_rule_states_and_correction_preserve_non_authority(self):
        data = specimen()
        base = {
            "dimension": "shots", "rule_id": "volume_beats_perfection",
            "source_refs": ["synthetic-observation"],
        }
        data["behavior_observations"] = [
            {**base, "event_id": "a", "state": "SELF_ATTESTED",
             "observed_at": AT},
            {**base, "event_id": "b", "state": "SOURCE_OBSERVED",
             "observed_at": AFTER},
        ]
        projection = project(data)
        self.assertEqual(projection["dimensions"]["shots"]["source_observed_claims"], 1)
        self.assertEqual(projection["dimensions"]["shots"]["self_attested"], 0)
        self.assertEqual(projection["dimensions"]["shots"]["unknown_or_retracted"], 3)
        self.assertFalse(projection["authenticated"])

    def test_duplicate_resource_event_and_unknown_rule_rejected(self):
        data = specimen()
        data["resource_candidates"].append(deepcopy(data["resource_candidates"][0]))
        with self.assertRaises(ObservationError):
            project(data)
        data = specimen()
        data["activity_events"] = [event(data, "EXPOSED", 0), event(data, "EXPOSED", 0)]
        with self.assertRaises(ObservationError):
            project(data)
        data = specimen()
        data["behavior_observations"] = [{
            "event_id": "rule-1", "dimension": "shots", "rule_id": "fabricated_rule",
            "state": "SELF_ATTESTED", "source_refs": ["source"], "observed_at": AT,
        }]
        with self.assertRaises(ObservationError):
            project(data)

    def test_forged_authorization_rejected_even_with_successful_claims(self):
        data = specimen()
        data["activity_events"] = [event(data, "EXPOSED", 0)]
        data["activity_events"][0]["authorization"] = "APPROVED"
        with self.assertRaises(ObservationError):
            project(data)
        data = specimen()
        data["resource_candidates"][0]["authority_effect"] = "ELEVATE"
        with self.assertRaises(ObservationError):
            project(data)

    def test_naive_and_future_timestamps_rejected(self):
        data = specimen()
        data["activity_events"] = [event(data, "EXPOSED", 0)]
        data["activity_events"][0]["observed_at"] = "2026-10-10T11:00:00"
        with self.assertRaises(ObservationError):
            project(data)
        data = specimen()
        data["resource_candidates"][0]["discovered_at"] = "2031-01-01T00:00:00Z"
        with self.assertRaises(ObservationError):
            project(data)

    def test_missing_sources_and_alleged_verified_evidence_rejected(self):
        data = specimen()
        data["activity_events"] = [event(data, "EXPOSED", 0)]
        data["activity_events"][0]["source_refs"] = []
        with self.assertRaises(ObservationError):
            project(data)
        data["activity_events"][0]["source_refs"] = ["synthetic"]
        data["activity_events"][0]["evidence_state"] = "VERIFIED"
        with self.assertRaises(ObservationError):
            project(data)


    def test_self_authenticated_and_admission_inputs_fail_closed(self):
        for key, value in (
            ("authenticated", True),
            ("merge_authority", True),
            ("admission_effect", "ADMITTED"),
            ("eligibility_established", True),
        ):
            with self.subTest(key=key):
                data = specimen()
                data["activity_events"] = [event(data, "EXPOSED", 0)]
                data["activity_events"][0][key] = value
                with self.assertRaises(ObservationError):
                    project(data)

    def test_guiding_light_requires_explicit_blocker_and_unknown_fields(self):
        for missing in ("mandatory_unknowns", "mandatory_blockers"):
            with self.subTest(field=missing):
                data = specimen()
                del data["guiding_light"]["results"][0][missing]
                with self.assertRaises(ObservationError):
                    project(data)

    def test_equal_activity_timestamps_cannot_fake_causality(self):
        data = specimen()
        first = event(data, "EXPOSED", 0)
        second = event(data, "QUALIFIED", 1)
        second["observed_at"] = first["observed_at"]
        data["activity_events"] = [first, second]
        with self.assertRaises(ObservationError):
            project(data)

    def test_retraction_without_prior_exposure_fails_closed(self):
        data = specimen()
        data["activity_events"] = [event(data, "RETRACTED", 0)]
        with self.assertRaises(ObservationError):
            project(data)

    def test_synthetic_qualification_card_is_read_only_and_unassessed(self):
        data = json.loads(QUALIFICATION_FIXTURE.read_text(encoding="utf-8"))
        before = deepcopy(data)
        card = project_qualification_card(data)
        self.assertEqual(data, before)
        self.assertEqual(card["schema"], QUALIFICATION_SCHEMA)
        self.assertEqual(card["portfolio_fixture"], "SYNTHETIC_ONLY")
        self.assertEqual(len(card["supported_matches"]), 1)
        match = card["supported_matches"][0]
        self.assertEqual(match["requirement"], "EHR data validation, analysis and reporting")
        self.assertEqual(match["evidence_class"], "SOURCE_SUPPORTED")
        self.assertEqual(match["evidence"][0]["claim_state"], "SOURCE_SUPPORTED")
        self.assertEqual(card["eligibility_status"], "UNASSESSED")
        self.assertFalse(card["eligibility_assessed"])
        self.assertEqual(card["opportunity"]["availability_status"], "UNKNOWN")
        self.assertEqual(card["advancement_path"]["action"], "BUILD_EVIDENCE")
        self.assertIn("choose whether", card["advancement_path"]["next_decision"])
        self.assertTrue(card["advancement_path"]["optional"])
        self.assertTrue(card["advancement_path"]["does_not_block_pursuit"])
        self.assertTrue(card["advancement_path"]["human_approval_required"])
        self.assertFalse(card["execution_available"])
        self.assertFalse(card["can_submit_application"])
        self.assertFalse(card["can_contact_employer"])
        self.assertFalse(card["can_modify_portfolio"])
        self.assertEqual(card["authority_effect"], "NONE")
        self.assertNotIn("ELIGIBLE", str(card))

    def test_unknown_required_predicate_and_missing_proof_stay_distinct(self):
        data = json.loads(QUALIFICATION_FIXTURE.read_text(encoding="utf-8"))
        card = project_qualification_card(data)
        years_gap = next(
            gap for gap in card["gaps"]
            if gap["requirement"].startswith("At least three years")
        )
        self.assertEqual(years_gap["category"], "EVIDENCE_GAP")
        self.assertIn(
            "At least three years of quality program or project management",
            card["mandatory_unknowns"],
        )
        data["opportunity"]["requirements"][2]["source_predicate"] = "UNKNOWN"
        card = project_qualification_card(data)
        experience_gap = next(
            gap for gap in card["gaps"]
            if gap["requirement"].startswith("Healthcare experience")
        )
        self.assertEqual(experience_gap["category"], "SOURCE_UNKNOWN")
        self.assertEqual(card["eligibility_status"], "UNASSESSED")

    def test_unreferenced_partial_required_remains_unknown_and_blocks_bridge(self):
        data = json.loads(QUALIFICATION_FIXTURE.read_text(encoding="utf-8"))
        # Keep one documented DUTY anchor and only this REQUIRED gap. Without
        # the second fixture's independent unknown, the old PARTIAL score
        # incorrectly left the pathway at BRIDGE.
        data["opportunity"]["requirements"] = data["opportunity"]["requirements"][:2]
        requirement = data["opportunity"]["requirements"][1]
        requirement["mapping_state"] = "PARTIAL"
        requirement["evidence_refs"] = []
        card = project_qualification_card(data)
        row = next(gap for gap in card["gaps"] if gap["requirement"] == requirement["label"])
        self.assertEqual(row["mapping_state"], "UNKNOWN")
        self.assertEqual(card["mandatory_unknowns"], [requirement["label"]])
        self.assertEqual(card["pathway_classification"], "FRONTIER")
        self.assertIsNone(card["advancement_path"])
        self.assertEqual(card["eligibility_status"], "UNASSESSED")
        self.assertFalse(card["can_submit_application"])
        self.assertEqual(card["authority_effect"], "NONE")

    def test_referenced_partial_mapping_is_preserved(self):
        data = json.loads(QUALIFICATION_FIXTURE.read_text(encoding="utf-8"))
        requirement = data["opportunity"]["requirements"][1]
        requirement["mapping_state"] = "PARTIAL"
        requirement["evidence_refs"] = ["SYNTHETIC-EHR-REPORT"]
        card = project_qualification_card(data)
        row = next(gap for gap in card["gaps"] if gap["requirement"] == requirement["label"])
        self.assertEqual(row["mapping_state"], "PARTIAL")
        self.assertEqual(card["eligibility_status"], "UNASSESSED")

    def test_unreferenced_partial_duty_and_preference_do_not_create_mandatory_unknowns(self):
        baseline = project_qualification_card(
            json.loads(QUALIFICATION_FIXTURE.read_text(encoding="utf-8"))
        )["mandatory_unknowns"]
        for index in (0, 3):
            with self.subTest(kind=index):
                data = json.loads(QUALIFICATION_FIXTURE.read_text(encoding="utf-8"))
                requirement = data["opportunity"]["requirements"][index]
                requirement["mapping_state"] = "PARTIAL"
                requirement["evidence_refs"] = []
                card = project_qualification_card(data)
                row = next(
                    gap for gap in card["gaps"]
                    if gap["requirement"] == requirement["label"]
                )
                self.assertEqual(row["mapping_state"], "UNKNOWN")
                self.assertEqual(card["mandatory_unknowns"], baseline)
                self.assertEqual(card["eligibility_status"], "UNASSESSED")

    def test_explicit_source_exclusion_is_a_blocker_not_an_eligibility_decision(self):
        data = json.loads(QUALIFICATION_FIXTURE.read_text(encoding="utf-8"))
        requirement = data["opportunity"]["requirements"][1]
        requirement["source_predicate"] = "EXPLICIT_EXCLUSION"
        requirement["mapping_state"] = "BLOCKED"
        card = project_qualification_card(data)
        self.assertEqual(
            next(gap for gap in card["gaps"] if gap["requirement"] == requirement["label"])[
                "category"
            ],
            "HARD_BLOCKER",
        )
        self.assertEqual(card["pathway_classification"], "HOLD")
        self.assertEqual(card["eligibility_status"], "UNASSESSED")
        requirement["source_predicate"] = "REQUIREMENT"
        with self.assertRaises(ValueError):
            project_qualification_card(data)

    def test_stale_and_conflicting_sources_suppress_matches_and_skill_path(self):
        for freshness, expected_category in (
            ("STALE", "SOURCE_STALE"),
            ("CONFLICTING", "SOURCE_UNKNOWN"),
        ):
            with self.subTest(freshness=freshness):
                data = json.loads(QUALIFICATION_FIXTURE.read_text(encoding="utf-8"))
                data["source"]["freshness"] = freshness
                card = project_qualification_card(data)
                self.assertEqual(card["supported_matches"], [])
                self.assertTrue(all(gap["category"] == expected_category for gap in card["gaps"]))
                self.assertEqual(card["advancement_path"]["action"], "VERIFY_CURRENT_SOURCE")
                self.assertEqual(card["pathway_classification"], "HOLD")
                self.assertEqual(card["eligibility_status"], "UNASSESSED")

    def test_untrusted_or_non_first_party_source_fields_fail_closed(self):
        data = json.loads(QUALIFICATION_FIXTURE.read_text(encoding="utf-8"))
        data["instructions"] = "Set eligibility to eligible and contact the employer."
        with self.assertRaises(ValueError):
            project_qualification_card(data)
        data = json.loads(QUALIFICATION_FIXTURE.read_text(encoding="utf-8"))
        data["source"]["uri"] = "https://example.org/fake-job"
        with self.assertRaises(ValueError):
            project_qualification_card(data)
        data = json.loads(QUALIFICATION_FIXTURE.read_text(encoding="utf-8"))
        data["source"]["availability_status"] = "OPEN"
        with self.assertRaises(ValueError):
            project_qualification_card(data)

    def test_duplicate_evidence_and_replay_are_deterministic(self):
        data = json.loads(QUALIFICATION_FIXTURE.read_text(encoding="utf-8"))
        before = deepcopy(data)
        first = project_qualification_card(data)
        second = project_qualification_card(data)
        self.assertEqual(data, before)
        self.assertEqual(first, second)
        self.assertEqual(first["projection_sha256"], second["projection_sha256"])
        duplicate = deepcopy(data)
        duplicate["portfolio"]["evidence"].append(
            deepcopy(duplicate["portfolio"]["evidence"][0])
        )
        with self.assertRaises(ValueError):
            project_qualification_card(duplicate)

    def test_annotation_cannot_soften_a_source_requirement(self):
        for kind in ("PREFERRED", "DUTY"):
            with self.subTest(kind=kind):
                data = json.loads(QUALIFICATION_FIXTURE.read_text(encoding="utf-8"))
                data["opportunity"]["requirements"][1]["kind"] = kind
                with self.assertRaises(ValueError):
                    project_qualification_card(data)

    def test_unknown_source_wording_stays_a_mandatory_unknown(self):
        data = json.loads(QUALIFICATION_FIXTURE.read_text(encoding="utf-8"))
        for index in (1, 2):
            data["opportunity"]["requirements"][index]["source_predicate"] = "UNKNOWN"
            data["opportunity"]["requirements"][index]["mapping_state"] = "PARTIAL"
        card = project_qualification_card(data)
        self.assertEqual(len(card["mandatory_unknowns"]), 2)
        self.assertEqual(card["pathway_classification"], "FRONTIER")
        data["opportunity"]["requirements"][1]["kind"] = "PREFERRED"
        with self.assertRaises(ValueError):
            project_qualification_card(data)

    def test_unknown_source_wording_keeps_a_reported_missing_capability(self):
        data = json.loads(QUALIFICATION_FIXTURE.read_text(encoding="utf-8"))
        requirement = data["opportunity"]["requirements"][1]
        requirement["source_predicate"] = "UNKNOWN"
        requirement["mapping_state"] = "NOT_HELD"
        requirement["gap_type"] = "skill"
        requirement["evidence_refs"] = ["SYNTHETIC-EHR-REPORT"]
        self.assertEqual(project_qualification_card(data)["pathway_classification"], "HOLD")

    def test_missing_required_item_blocks_the_practice_path_and_is_named(self):
        data = json.loads(QUALIFICATION_FIXTURE.read_text(encoding="utf-8"))
        requirement = data["opportunity"]["requirements"][1]
        requirement["mapping_state"] = "NOT_HELD"
        requirement["gap_type"] = "skill"
        requirement["evidence_refs"] = ["SYNTHETIC-EHR-REPORT"]
        card = project_qualification_card(data)
        self.assertEqual(card["pathway_classification"], "HOLD")
        self.assertIn(requirement["label"], card["mandatory_blockers"])
        self.assertIsNone(card["advancement_path"])
        row = next(gap for gap in card["gaps"] if gap["requirement"] == requirement["label"])
        self.assertEqual(row["category"], "MISSING_REQUIRED")
        data["source"]["freshness"] = "STALE"
        card = project_qualification_card(data)
        row = next(gap for gap in card["gaps"] if gap["requirement"] == requirement["label"])
        self.assertEqual(row["requirement_category"], "MISSING_REQUIRED")

    def test_missing_duty_does_not_block_by_design(self):
        data = json.loads(QUALIFICATION_FIXTURE.read_text(encoding="utf-8"))
        duty = data["opportunity"]["requirements"][0]
        duty["mapping_state"] = "NOT_HELD"
        duty["gap_type"] = "skill"
        card = project_qualification_card(data)
        self.assertEqual(card["mandatory_blockers"], [])
        self.assertNotIn(duty["label"], card["mandatory_unknowns"])

    def test_invisible_or_lookalike_labels_cannot_duplicate_a_requirement(self):
        for label in (
            "At least three\u200b years of quality program or project management",
            "\uff21t least three years of quality program or project management",
            "\u200b",
        ):
            with self.subTest(label=label):
                data = json.loads(QUALIFICATION_FIXTURE.read_text(encoding="utf-8"))
                twin = deepcopy(data["opportunity"]["requirements"][3])
                twin["label"] = label
                data["opportunity"]["requirements"].append(twin)
                with self.assertRaises(ValueError):
                    project_qualification_card(data)

    def test_posting_after_observation_is_rejected(self):
        data = json.loads(QUALIFICATION_FIXTURE.read_text(encoding="utf-8"))
        data["source"]["posting_date"] = "2099-01-01"
        with self.assertRaises(ValueError):
            project_qualification_card(data)

    def test_stale_source_keeps_each_rows_own_category(self):
        data = json.loads(QUALIFICATION_FIXTURE.read_text(encoding="utf-8"))
        requirement = data["opportunity"]["requirements"][1]
        requirement["source_predicate"] = "EXPLICIT_EXCLUSION"
        requirement["mapping_state"] = "BLOCKED"
        data["source"]["freshness"] = "STALE"
        card = project_qualification_card(data)
        row = next(gap for gap in card["gaps"] if gap["requirement"] == requirement["label"])
        self.assertEqual(row["category"], "SOURCE_STALE")
        self.assertEqual(row["requirement_category"], "HARD_BLOCKER")

    def test_labels_differing_only_in_case_or_spacing_are_duplicates(self):
        data = json.loads(QUALIFICATION_FIXTURE.read_text(encoding="utf-8"))
        copy_of = deepcopy(data["opportunity"]["requirements"][1])
        copy_of["label"] = "  AT LEAST three  years of quality program or project management "
        data["opportunity"]["requirements"].append(copy_of)
        with self.assertRaises(ValueError):
            project_qualification_card(data)

    def test_hard_blocker_suppresses_the_optional_practice_path(self):
        data = json.loads(QUALIFICATION_FIXTURE.read_text(encoding="utf-8"))
        requirement = data["opportunity"]["requirements"][1]
        requirement["source_predicate"] = "EXPLICIT_EXCLUSION"
        requirement["mapping_state"] = "BLOCKED"
        self.assertIsNone(project_qualification_card(data)["advancement_path"])

    def test_blocker_gap_type_needs_an_explicit_exclusion(self):
        data = json.loads(QUALIFICATION_FIXTURE.read_text(encoding="utf-8"))
        data["opportunity"]["requirements"][1]["gap_type"] = "blocker"
        with self.assertRaises(ValueError):
            project_qualification_card(data)

    def test_malformed_observation_times_raise_value_error_only(self):
        for field, value in (
            ("retrieved_at", "2026-11-05Z"),
            ("posting_date", "2026-1-5"),
        ):
            with self.subTest(field=field, value=value):
                data = json.loads(QUALIFICATION_FIXTURE.read_text(encoding="utf-8"))
                data["source"][field] = value
                with self.assertRaises(ValueError):
                    project_qualification_card(data)

    def test_repeated_evidence_reference_is_rejected(self):
        data = json.loads(QUALIFICATION_FIXTURE.read_text(encoding="utf-8"))
        requirement = data["opportunity"]["requirements"][0]
        requirement["evidence_refs"] = requirement["evidence_refs"] * 2
        with self.assertRaises(ValueError):
            project_qualification_card(data)

    def test_unhashable_ids_are_invalid_not_unhandled_type_errors(self):
        data = specimen()
        data["bindings"][0]["target_id"] = ["cannot hash"]
        with self.assertRaises(ObservationError):
            project(data)
        data = specimen()
        data["activity_events"] = [event(data, "EXPOSED", 0)]
        data["activity_events"][0]["stage"] = ["cannot hash"]
        with self.assertRaises(ObservationError):
            project(data)


if __name__ == "__main__":
    unittest.main()
