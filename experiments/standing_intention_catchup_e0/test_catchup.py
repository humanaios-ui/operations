import unittest
from copy import deepcopy
from catchup import project, digest

H='a'*40
BASE={'repository':'humanaios-ui/operations','authority_effect':'NONE','source':'SYNTHETIC',
      'items':[{'number':1,'kind':'issue'},{'number':2,'kind':'pr'},{'number':3,'kind':'pr'},{'number':730,'kind':'issue'}],
      'receipts':[{'number':2,'comment_id':12,'readback':True,'authority_effect':'NONE','current_head':H,'cited_head':H},
                  {'number':3,'comment_id':13,'readback':True,'authority_effect':'NONE','current_head':H,'cited_head':'b'*40}]}
class Tests(unittest.TestCase):
    def test_counts(self):
        r=project(BASE);self.assertEqual(r['inventory_count'],4);self.assertEqual(r['counts'],{'DISCUSSION_UNREAD':2,'HEAD_MENTION_MATCH':1,'RECEIPT_REVISION_UNVERIFIED':1})
    def test_authority(self):
        r=project(BASE);self.assertFalse(r['can_authorize']);self.assertFalse(r['can_publish']);self.assertEqual(r['actual_human_benefit'],'UNKNOWN')
    def test_hold(self): self.assertTrue(project(BASE)['rows'][0]['next_read'].startswith('HOLD'))
    def test_digest(self):
        r=project(BASE);h=r.pop('sha256');self.assertEqual(h,digest(r));self.assertEqual(project(BASE)['sha256'],h)
    def test_duplicate(self):
        s=deepcopy(BASE);s['items'].append(s['items'][0]);self.assertRaises(ValueError,project,s)
    def test_receipt_missing(self):
        s=deepcopy(BASE);s['receipts'][0]['readback']=False;self.assertRaises(ValueError,project,s)
    def test_privilege(self):
        s=deepcopy(BASE);s['receipts'][0]['authority_effect']='Z2';self.assertRaises(ValueError,project,s)
    def test_scope(self):
        s=deepcopy(BASE);s['repository']='other/repo';self.assertRaises(ValueError,project,s)
    def test_bad_sha(self):
        s=deepcopy(BASE);s['receipts'][0]['current_head']='a';self.assertRaises(ValueError,project,s)
    def test_no_false_done(self):
        r=project(BASE);self.assertNotIn('DONE',str(r['counts']));self.assertEqual(r['independent_review_qualification'],'UNKNOWN')
    def test_feedback_changes_route(self):
        s=deepcopy(BASE);s['receipts'][0]['current_head']='c'*40
        self.assertEqual(project(s)['counts'].get('HEAD_MENTION_MATCH',0),0)
    def test_duplicate_receipt(self):
        s=deepcopy(BASE);s['receipts'].append(s['receipts'][0]);self.assertRaises(ValueError,project,s)
if __name__=='__main__':unittest.main()
