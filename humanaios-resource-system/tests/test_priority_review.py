import unittest

from resource_system.controller.priority_review import project_priority_review


def case(case_id, score, **overrides):
    value = {
        "case_id": case_id,
        "title": case_id.replace("-", " "),
        "pursuit": "ACTIVE",
        "priority_score": score,
        "human_priority": "NONE",
        "source_attached": True,
        "source_review_state": "UNVERIFIED",
        "portfolio_evidence_count": 0,
        "case_plan_state": "NOT_BUILT",
        "geographic_eligibility": "UNKNOWN",
    }
    value.update(overrides)
    return value


class PriorityReviewTests(unittest.TestCase):
    def test_pushes_only_top_three_existing_active_scores(self):
        rows = [
            case("case-d", 40),
            case("case-c", 60),
            case("case-a", 60, human_priority="PRIORITIZE"),
            case("case-b", 60, human_priority="DEPRIORITIZE"),
            case("held", 60, pursuit="ON_HOLD"),
            case("archived", 60, pursuit="ARCHIVED"),
            case("unranked", None),
            case("zero", 0),
        ]
        result = project_priority_review(rows)
        self.assertEqual([item["case_id"] for item in result["items"]],
                         ["case-a", "case-c", "case-b"])
        self.assertEqual(result["ranked_active_count"], 4)
        self.assertEqual(result["selected_count"], 3)
        self.assertEqual(result["not_selected_count"], 1)
        self.assertEqual(result["excluded_count"], 4)

    def test_exposes_case_gaps_without_claiming_witness_or_eligibility(self):
        row = case(
            "highmark",
            60,
            source_review_state="HUMAN_REPORTED_VERIFIED",
            portfolio_evidence_count=2,
            case_plan_state="BUILT",
            geographic_eligibility="UNKNOWN",
        )
        result = project_priority_review([row])
        item = result["items"][0]
        self.assertEqual(item["source_verification_standing"], "HUMAN_REPORTED_NOT_INDEPENDENT")
        self.assertEqual(item["review_state"], "NEEDS_PREPARATION")
        self.assertIn("GEOGRAPHIC_ELIGIBILITY_UNKNOWN", item["gaps"])
        self.assertIn("EXTERNAL_WITNESS_CHALLENGE_NOT_RUN", item["gaps"])
        self.assertEqual(item["external_witness_state"], "NOT_CALLED")
        self.assertEqual(item["eligibility"], "NOT_ASSESSED")
        self.assertEqual(item["authority_effect"], "NONE")
        self.assertEqual(item["execution"], "DISABLED")

    def test_ready_case_still_waits_for_external_witness_challenge(self):
        row = case(
            "complete",
            55,
            source_review_state="HUMAN_REPORTED_VERIFIED",
            portfolio_evidence_count=3,
            case_plan_state="COMPLETE",
            geographic_eligibility="HUMAN_CONFIRMED_ELIGIBLE",
        )
        item = project_priority_review([row])["items"][0]
        self.assertEqual(item["review_state"], "READY_FOR_EXTERNAL_WITNESS_CHALLENGE")
        self.assertEqual(item["witness_preflight"], "LOCAL_DETERMINISTIC_ONLY")
        self.assertEqual(item["external_witness_state"], "NOT_CALLED")

    def test_conflicts_and_unavailable_sources_remain_visible(self):
        conflict = project_priority_review([
            case("conflict", 50, source_review_state="CONFLICTING")
        ])["items"][0]
        unavailable = project_priority_review([
            case("unavailable", 50, source_review_state="SOURCE_UNAVAILABLE")
        ])["items"][0]
        self.assertIn("SOURCE_CONFLICT", conflict["gaps"])
        self.assertIn("SOURCE_UNAVAILABLE", unavailable["gaps"])
        unrelated = project_priority_review([
            case("unrelated", 50, source_review_state="NOT_RELEVANT")
        ])["items"][0]
        self.assertIn("SOURCE_NOT_RELEVANT", unrelated["gaps"])

    def test_does_not_mutate_input_or_recalculate_scores(self):
        rows = [case("one", 37), case("two", 12)]
        before = [dict(row) for row in rows]
        result = project_priority_review(rows)
        self.assertEqual(rows, before)
        self.assertEqual([item["priority_score"] for item in result["items"]], [37, 12])
        self.assertEqual(result["ranking_basis"], "EXISTING_SCORE_THEN_EXPLICIT_HUMAN_PREFERENCE_NO_NEW_SCORING")

    def test_rejects_duplicate_ids_and_extra_fields(self):
        with self.assertRaises(ValueError):
            project_priority_review([case("same", 10), case("SAME", 20)])
        with self.assertRaises(ValueError):
            project_priority_review([dict(case("one", 10), email="private")])

    def test_rejects_inconsistent_or_invalid_scores_and_source_state(self):
        with self.assertRaises(ValueError):
            project_priority_review([case("bad", True)])
        with self.assertRaises(ValueError):
            project_priority_review([case("bad", 61)])
        with self.assertRaises(ValueError):
            project_priority_review([case("bad", 10, human_priority=["PRIORITIZE"])])
        with self.assertRaises(ValueError):
            project_priority_review([case("bad", 10, source_attached=False,
                                          source_review_state="HUMAN_REPORTED_VERIFIED")])

    def test_bounds_case_count(self):
        with self.assertRaises(ValueError):
            project_priority_review([case(f"case-{i}", 1) for i in range(101)])


if __name__ == "__main__":
    unittest.main()

[executed on device: Carlys-MacBook-Air.local (d52c53f6-e605-49f3-a35f-793f0a709e9b)]