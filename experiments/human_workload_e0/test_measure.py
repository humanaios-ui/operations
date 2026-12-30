import unittest
from copy import deepcopy
from measure import suitability,compare
T={'need_evidence':'SUPPORTED','scope':'synthetic','skills':['review']}
A={'id':'ai','kind':'AI','evidence':'INDEPENDENTLY_CHECKED','consent':True,'available':True,'permitted':True,'scope':'synthetic','skills':['review']}
H={**A,'id':'h','kind':'HUMAN','authority_role':'owner','subject':'p1'}
def row(arm,actor,doing):
    return dict(pair_id='p',arm=arm,actor_id=actor,task_version='v1',rubric_version='v1',setup=1,doing=doing,review=1,correction=0,handoff=0,support=0,complete_log=True,consent=True,all_roles_accounted=True,human_required_missed=False,unauthorized=False,quality='INDEPENDENT_PASS')
class Tests(unittest.TestCase):
    def test_ai_substitution(self): self.assertEqual(suitability(T,[{**A,'available':False},A]),'AI_MATCH_CANDIDATE')
    def test_missing_access_not_hire(self): self.assertEqual(suitability(T,[{**A,'permitted':False}]),'RESOURCE_GAP_UNKNOWN')
    def test_human_option_not_human_only(self): self.assertEqual(suitability(T,[H]),'HUMAN_OPTION_NOT_EXCLUSIVE')
    def test_claim_not_proof(self): self.assertEqual(suitability(T,[{**A,'evidence':'DECLARED'}]),'RESOURCE_GAP_UNKNOWN')
    def test_scope(self): self.assertEqual(suitability(T,[{**A,'scope':'private'}]),'RESOURCE_GAP_UNKNOWN')
    def test_no_consent(self): self.assertEqual(suitability(T,[{**H,'consent':False}]),'RESOURCE_GAP_UNKNOWN')
    def test_human_only(self): self.assertEqual(suitability({**T,'human_reason':'HUMAN_OUTCOME','reason_evidence':'SUPPORTED'},[A]),'HUMAN_REQUIRED_UNFILLED')
    def test_human_claim_unverified(self): self.assertEqual(suitability({**T,'human_reason':'HUMAN_OUTCOME'},[H]),'REQUIREMENT_UNKNOWN')
    def test_authority(self): self.assertEqual(suitability({**T,'human_reason':'AUTHORITY','reason_evidence':'SUPPORTED','authority_role':'other'},[H]),'HUMAN_REQUIRED_UNFILLED')
    def test_consent_subject(self): self.assertEqual(suitability({**T,'human_reason':'CONSENT','reason_evidence':'SUPPORTED','consent_subject':'p2'},[H]),'HUMAN_REQUIRED_UNFILLED')
    def test_independence(self): self.assertEqual(suitability({**T,'independent':True,'excluded_ids':['ai']},[A]),'RESOURCE_GAP_UNKNOWN')
    def test_burden_transfer(self): self.assertEqual(compare([row('A','operator',10),row('B','operator',3),row('B','support',6)])['pairs'][0]['delta_human_minutes'],-1)
    def test_missing_minutes(self): self.assertIsNone(compare([row('A','h',10),{**row('B','h',5),'review':None}])['pairs'][0]['delta_human_minutes'])
    def test_failed_quality(self): self.assertEqual(compare([row('A','h',10),{**row('B','h',5),'quality':'FAIL'}])['pairs'][0]['status'],'UNKNOWN')
    def test_scope_change(self): self.assertEqual(compare([row('A','h',10),{**row('B','h',5),'task_version':'v2'}])['pairs'][0]['status'],'UNKNOWN')
    def test_duplicate(self): self.assertEqual(compare([row('A','h',10),row('A','h',10)])['status'],'HOLD_DUPLICATE')
    def test_unauthorized(self): self.assertIsNone(compare([row('A','h',10),{**row('B','h',5),'unauthorized':True}])['pairs'][0]['delta_human_minutes'])
    def test_unknown_roles(self): self.assertIsNone(compare([row('A','h',10),{**row('B','h',5),'all_roles_accounted':False}])['pairs'][0]['delta_human_minutes'])
    def test_no_benefit_promotion(self): self.assertEqual(compare([row('A','h',10),row('B','h',5)])['actual_benefit'],'UNKNOWN')
if __name__=='__main__': unittest.main()
