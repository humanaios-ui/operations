import unittest
from adapter import adapt_ibi, replay
from resource_miner.demand import validate_demand_profile

def fixture(state="CONFIRMED_SYNTHETIC", consent="SYNTHETIC_OPT_IN"):
    return {"subject":"SYN-A","environment":"SYNTHETIC_ONLY","consent":consent,
            "needs":[{"code":"G01","state":state,"mode":"REQUIRED"},
                     {"code":"G02","state":"CONFIRMED_SYNTHETIC","mode":"OPTIONAL"},
                     {"code":"G03","state":"OBSERVED","mode":"PREFERRED"}]}

class TestIBI(unittest.TestCase):
    def test_recovered_types_do_not_imply_capability_or_license(self):
        from resource_miner.normalize import normalize_generic
        for category in ("open_source_tool", "external_service"):
            resource = normalize_generic(
                title="Synthetic software resource",
                url="https://example.test/resource",
                source_name="Synthetic",
                discovery_method="synthetic-test",
                source_category=category,
                description="May help with training and funding opportunities",
            )
            self.assertEqual(resource.resource_types, [category])
            self.assertEqual(resource.resource_affordances, [])
            self.assertEqual(resource.eligibility_status, "UNASSESSED")
            self.assertFalse(resource.eligibility_assessed)
            self.assertEqual(resource.resource_state, "CANDIDATE")

    def test_chain(self):
        x=replay(fixture())
        self.assertEqual(len(x["chains"]),2)
        self.assertEqual(x["profile"]["schema"],"humanaios.demand-profile.v1")
        for c in x["chains"]:
            self.assertEqual(c["requirement"]["opportunity_id"],x["opportunity"]["opportunity_id"])
            self.assertEqual(c["assessment"]["requirement_id"],c["requirement"]["requirement_id"])
            self.assertEqual(c["authorization"]["suitability_id"],c["assessment"]["assessment_id"])
            self.assertEqual(c["outcome"]["authorization_id"],c["authorization"]["authorization_id"])
            self.assertEqual(c["outcome"]["resource_id"],c["resource"]["resource_id"])
            self.assertEqual(c["assessment"]["suitability_state"],"ADEQUATE")
            self.assertEqual(c["authorization"]["decision"],"REQUIRE_HUMAN")
            self.assertFalse(c["outcome"]["execution_claimed"])
            self.assertEqual(c["outcome"]["authority_effect"],"NONE")
        self.assertEqual(x["actual_benefit"],"UNKNOWN")
        self.assertIsNone(x["human_minutes"])
    def test_semantics(self):
        o,p,r=adapt_ibi(fixture())
        validate_demand_profile(p)
        self.assertEqual({x.demand_mode for x in r},{"REQUIRED","OPTIONAL"})
        self.assertEqual(len(p.requirements),6)
        self.assertTrue(all(x.semantic_class!="ELIGIBILITY" or not x.brokerable for x in p.requirements))
        self.assertTrue(all(x.mode!="PROHIBITED" or not x.brokerable for x in p.requirements))
        self.assertTrue(all(x.demand_semantic_class=="CAPABILITY" for x in r))
    def test_decline_or_unknown_consent(self):
        for state in ["UNKNOWN","DECLINED","WITHDRAWN"]:
            self.assertEqual(replay(fixture(consent=state))["chains"],[])
    def test_unconfirmed(self):
        for state in ["OBSERVED","DECLINED","FULFILLED","CONFLICT","WITHDRAWN"]:
            x=replay(fixture(state=state))
            self.assertEqual(len(x["chains"]),1)
            self.assertEqual(x["chains"][0]["requirement"]["demand_mode"],"OPTIONAL")
    def test_screen(self):
        for case,expected in [("PARTIAL","INADEQUATE"),("UNKNOWN_SCREEN","UNKNOWN"),("RESTRICTED","INADEQUATE")]:
            x=replay(fixture(),case)
            self.assertTrue(all(c["assessment"]["suitability_state"]==expected and c["authorization"]["decision"]=="DENY" for c in x["chains"]))
    def test_input_boundary(self):
        for key,val in [("subject","real artist"),("environment","LIVE"),("consent",True),("name","private")]:
            x=fixture();x[key]=val
            with self.assertRaises(ValueError): adapt_ibi(x)
        x=fixture();x["needs"].append(x["needs"][0])
        with self.assertRaises(ValueError): adapt_ibi(x)
        x=fixture();x["needs"][0]["code"]="G99"
        with self.assertRaises(ValueError): adapt_ibi(x)
        x=fixture();x["needs"][0]["authority_effect"]="AUTHORIZED"
        with self.assertRaises(ValueError): adapt_ibi(x)
    def test_replay_stability_and_subject_isolation(self):
        a=fixture();b=fixture();b["needs"].reverse()
        self.assertEqual(replay(a),replay(b))
        b["subject"]="SYN-B"
        self.assertNotEqual(replay(a)["opportunity"]["opportunity_id"],replay(b)["opportunity"]["opportunity_id"])
        self.assertNotEqual(replay(a)["profile"]["profile_id"],replay(b)["profile"]["profile_id"])

if __name__=="__main__":
    unittest.main()
