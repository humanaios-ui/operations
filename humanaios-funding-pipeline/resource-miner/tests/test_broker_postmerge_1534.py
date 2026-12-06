"""Regression specimens for the merged #1534 review findings. Synthetic only."""
from dataclasses import replace
import unittest
from resource_miner.broker import (
    build_opportunity, build_requirement, screen_resource, assess_suitability,
    authorize_broker_action, record_broker_outcome,
)
from resource_miner.demand import (
    make_demand_requirement, build_demand_profile, compile_broker_requirements,
)
from resource_miner.demand_adapters import (
    adapt_github_issue, adapt_grants_gov, adapt_compliance_demand,
)
from resource_miner.models import EvidenceRef, ResourceCandidate

URL = "https://example.test/fixture"
AT = "2026-12-05T00:00:00Z"
EV = [EvidenceRef(url=URL, kind="synthetic", observed_at=AT)]
SCREEN = dict(provenance_state="VERIFIED", license_state="ALLOWABLE",
    permissions_state="MINIMAL", network_behavior="NONE",
    credential_requirement="NONE", external_state_change=False,
    auditability="ADEQUATE", least_privilege_compatible=True)

class PostMerge1534Tests(unittest.TestCase):
    def setUp(self):
        self.opp = build_opportunity(title="Fixture", source_kind="SECURITY_PROGRAM",
            source_url=URL, sponsor="Synthetic", evidence=EV)
        self.req = build_requirement(opportunity=self.opp, label="Fixture",
            objective="Review", required_affordances=["review", "evidence"],
            allowed_resource_types=["open_source_tool"], method_permission_state="PERMITTED",
            target_scope_state="IN_SCOPE", external_state_change_allowed=False, evidence=EV)
        self.res = ResourceCandidate(resource_id="RES-SYN", title="Fixture", source_name="Synthetic",
            source_url=URL, canonical_url=URL, discovery_method="fixture", discovered_at=AT,
            resource_types=["open_source_tool"], resource_affordances=["review","evidence"], evidence=EV)

    def screen(self, **kw):
        return screen_resource(self.res, **(SCREEN | kw))

    def assess(self, screen):
        return assess_suitability(opportunity=self.opp, requirement=self.req, resource=self.res,
            provider_class="OPEN_SOURCE", screen=screen)

    def authorize(self, assessment, action="EXECUTE_EXTERNAL_TOOL", human=True):
        return authorize_broker_action(opportunity=self.opp, requirement=self.req,
            assessment=assessment, requested_action=action, human_authorized=human)

    def test_permissions_and_auditability_vocabulary(self):
        for name, values in [("permissions_state", ["", "DENIED"]), ("auditability", ["", "INADEQUATE"])]:
            for value in values:
                with self.subTest(name=name, value=value), self.assertRaises(ValueError):
                    self.screen(**{name:value})
        self.assertEqual(self.screen().state, "PASS")

    def test_screen_binds_exact_resource_revision(self):
        screen = self.screen()
        self.res.title = "Changed candidate"
        with self.assertRaisesRegex(ValueError, "resource revision"):
            self.assess(screen)
        self.assertEqual(self.assess(self.screen()).suitability_state,"ADEQUATE")

    def test_partial_or_conditional_screen_cannot_authorize_consequence(self):
        for assessment in [self.assess(self.screen(license_state="TERMS_REVIEW_REQUIRED")),
            replace(self.assess(self.screen()), suitability_state="PARTIAL")]:
            for action in ("INSTALL_LOCAL_RESOURCE", "EXECUTE_EXTERNAL_TOOL", "SUBMIT_FINDING"):
                self.assertEqual(self.authorize(assessment, action).decision,"DENY")
            self.assertEqual(self.authorize(assessment,"REVIEW_RESOURCE_METADATA").decision,"AUTHORIZED_BOUNDED")

    def test_external_mutation_limit_and_submission(self):
        self.assertEqual(self.assess(self.screen(external_state_change=True)).suitability_state,"INADEQUATE")
        self.assertEqual(self.authorize(self.assess(self.screen()), "SUBMIT_FINDING").decision,"DENY")
        self.assertEqual(self.authorize(self.assess(self.screen())).decision,"AUTHORIZED_BOUNDED")

    def test_receipt_claim_consistency(self):
        assessment = self.assess(self.screen())
        auth = self.authorize(assessment)
        with self.assertRaises(ValueError):
            record_broker_outcome(opportunity=self.opp, requirement=self.req, assessment=assessment,
                authorization=auth, outcome_state="EXECUTION_NOT_ATTEMPTED", observation="fiction",
                evidence=EV, execution_claimed=True)

    def test_grants_identity_and_missing_envelope(self):
        def grant(n):
            return adapt_grants_gov({"data":{"id":n,"opportunityTitle":"Same title"}},observed_at=AT)
        a, pa=grant(1); b, pb=grant(2)
        self.assertNotEqual(a.opportunity_id,b.opportunity_id)
        with self.assertRaises(ValueError):
            compile_broker_requirements(profile=pa, opportunity=b)
        for envelope in ({}, {"data":{}}, {"data":None}, {"data":[]}):
            with self.assertRaises(ValueError):
                adapt_grants_gov(envelope,observed_at=AT)

    def test_prohibition_is_not_weighted_work(self):
        for operator in ("MUST NOT","SHALL NOT"):
            with self.assertRaises(ValueError):
                adapt_compliance_demand({"id":"1","requirements":[{"operator":operator,
                    "statement":"No external writes","weight":10}]},observed_at=AT,source_url=URL)
        with self.assertRaises(ValueError):
            make_demand_requirement(label="No",mode="REQUIRED",semantic_class="PROHIBITION",
                statement="No",evidence=EV,required_affordances=["write"],brokerable=True)

    def test_repository_qualified_references_not_collapsed(self):
        _, p=adapt_github_issue({"number":1,"title":"Fixture","body":"Fixes #41\nCloses other/repo#41"},
            repository="owner/repo", observed_at=AT)
        self.assertEqual(p.source_metadata["closing_issue_references"],["41","other/repo#41"])

    def row(self, **kw):
        return make_demand_requirement(**(dict(label="Review",mode="REQUIRED",semantic_class="CAPABILITY",
            statement="Review",required_affordances=["review"],evidence=EV) | kw))

    def profile(self, rows, **kw):
        return build_demand_profile(opportunity=self.opp,source_kind="SECURITY_PROGRAM",
            source_identity="fixture",source_url=URL,objective="Review",requirements=rows,evidence=EV,**kw)

    def test_duplicate_snapshot_and_mutation_detection(self):
        row=self.row(); meta={"nested":{"flag":False}}; criteria=[{"weight":20}]
        p=self.profile([row,row],source_metadata=meta,evaluation_criteria=criteria)
        before=p.to_dict(); meta["nested"]["flag"]=True; criteria[0]["weight"]=30
        row.required_affordances.append("mutation")
        self.assertEqual(p.to_dict(),before)
        self.assertEqual(len(p.requirements),1)
        p.source_metadata["nested"]["flag"]=True
        with self.assertRaisesRegex(ValueError,"digest mismatch"):
            p.to_dict()

    def test_condition_retained_but_not_compiled(self):
        p=self.profile([self.row(), self.row(label="Conditional",mode="CONDITIONAL",condition="risk=HIGH")])
        self.assertEqual(len(p.requirements),2)
        self.assertEqual(len(compile_broker_requirements(profile=p,opportunity=self.opp)),1)
        self.assertEqual(p.requirements[1].condition,"risk=HIGH")

    def test_mutated_requirement_cannot_reuse_assessment(self):
        assessment = self.assess(self.screen())
        auth = self.authorize(assessment)
        self.assertEqual(auth.decision, "AUTHORIZED_BOUNDED")
        self.req.required_affordances.append("additional capability")
        for action in ("EXECUTE_EXTERNAL_TOOL", "INSTALL_LOCAL_RESOURCE",
                       "SUBMIT_FINDING", "REVIEW_RESOURCE_METADATA"):
            self.assertEqual(self.authorize(assessment, action).decision, "DENY")
        with self.assertRaisesRegex(ValueError, "requirement content digest"):
            self.assess(self.screen())
        with self.assertRaisesRegex(ValueError, "requirement content digest"):
            record_broker_outcome(opportunity=self.opp, requirement=self.req,
                assessment=assessment, authorization=auth, outcome_state="EXECUTION_NOT_ATTEMPTED",
                observation="synthetic", evidence=EV)
        rebuilt = build_requirement(opportunity=self.opp, label="Fixture", objective="Review",
            required_affordances=["review", "evidence", "additional capability"],
            allowed_resource_types=["open_source_tool"], method_permission_state="PERMITTED",
            target_scope_state="IN_SCOPE", external_state_change_allowed=False, evidence=EV)
        self.req = rebuilt
        self.assertEqual(self.assess(self.screen()).suitability_state, "PARTIAL")
        self.assertEqual(self.authorize(assessment).decision, "DENY")

    def test_malformed_evidence_fields_rejected(self):
        for evidence in (EvidenceRef(url=None, kind=42, observed_at=[]),
                         EvidenceRef(url=URL, kind="synthetic", observed_at=AT, claim=False),
                         EvidenceRef(url="", kind="synthetic", observed_at=AT)):
            with self.subTest(evidence=evidence):
                with self.assertRaises(ValueError):
                    self.row(evidence=[evidence])
                with self.assertRaises(ValueError):
                    build_demand_profile(opportunity=self.opp, source_kind="SECURITY_PROGRAM",
                        source_identity="fixture", source_url=URL, objective="Review",
                        requirements=[self.row()], evidence=[evidence])
                with self.assertRaises(ValueError):
                    build_opportunity(title="Fixture", source_kind="SECURITY_PROGRAM",
                        source_url=URL, sponsor="Synthetic", evidence=[evidence])

    def test_string_false_rejected(self):
        p=self.profile([self.row()],source_metadata={"external_state_change_allowed":"false"})
        with self.assertRaises(ValueError):
            compile_broker_requirements(profile=p,opportunity=self.opp)

if __name__ == "__main__":
    unittest.main()
