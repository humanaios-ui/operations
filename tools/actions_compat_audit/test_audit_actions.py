import copy
import json
from pathlib import Path
import subprocess
import tempfile
import unittest
import yaml
import audit_actions as a

HERE = Path(__file__).resolve().parent
CONTRACTS = json.loads((HERE/'snapshot.json').read_text())['contracts']


def workflow(ref='v7', event='pull_request', permissions=True, inputs=None):
    d = {'on': {event: {}}, 'jobs': {'test': {'runs-on':'ubuntu-latest', 'steps': [
        {'uses': 'actions/checkout@'+ref, 'with': inputs or {'persist-credentials':'false'}}]}}}
    if permissions: d['permissions'] = {'contents':'read'}
    return d


def raw(doc): return yaml.safe_dump(doc,sort_keys=True).encode()


def compare(old,new): return a.inspect_pair('fixture.yml',raw(old),raw(new),CONTRACTS)


class Tests(unittest.TestCase):
    def test_yaml_on(self):
        self.assertEqual(a.events(a.parse(b'on: [pull_request, push]\njobs: {}\n')), ['pull_request','push'])

    def test_duplicate_keys_rejected(self):
        with self.assertRaises(ValueError): a.parse(b'on: pull_request\non: push\njobs: {}\n')

    def test_valid_reference_only(self):
        r = compare(workflow('v4'),workflow())
        self.assertEqual(r['flags'],[])
        self.assertEqual(r['changes'][0]['flags'],['mutable_ref'])

    def test_non_reference_change(self):
        new = workflow(); new['jobs']['test']['steps'].append({'run':'echo changed'})
        self.assertIn('non_reference_semantic_change',compare(workflow('v4'),new)['flags'])

    def test_unknown_contract(self):
        self.assertIn('unknown_contract',compare(workflow('v4'),workflow('v999'))['changes'][0]['flags'])

    def test_removed_input(self):
        old=workflow('v4',inputs={'not-supported':'true'}); new=workflow(inputs={'not-supported':'true'})
        self.assertIn('unsupported_input',compare(old,new)['changes'][0]['flags'])

    def test_missing_required_input(self):
        old=workflow();new=workflow();old['jobs']['test']['steps']=[{'uses':'actions/upload-artifact@v4'}];new['jobs']['test']['steps']=[{'uses':'actions/upload-artifact@v7'}]
        self.assertIn('missing_required_input',compare(old,new)['changes'][0]['flags'])

    def test_privileged_checkout(self):
        r=compare(workflow('v4','pull_request_target'),workflow(event='pull_request_target',inputs={'allow-unsafe-pr-checkout':'true'}))
        self.assertIn('privileged_checkout_review',r['changes'][0]['flags'])
        self.assertIn('unsafe_checkout_opt_in_or_expression',r['changes'][0]['flags'])

    def test_unknown_permissions(self):
        self.assertIn('permissions_unknown',compare(workflow('v4',permissions=False),workflow(permissions=False))['changes'][0]['flags'])

    def test_schedule_guard(self):
        self.assertTrue(a.schedule_only({'if': "${{ always() && github.event_name == 'schedule' && needs.freshness.result == 'failure' }}"}))
        self.assertFalse(a.schedule_only({'if': "github.event_name == 'schedule' || true"}))

    def test_source_tampering(self):
        s=json.loads((HERE/'snapshot.json').read_text());f=s['files'][0]
        data=(HERE/'sources'/Path(f['path']).name).read_bytes()
        with self.assertRaises(ValueError): a.reconstruct(f,data+b'\n')
        bad=copy.deepcopy(f);bad['base_blob_prefix']='000000000'
        with self.assertRaises(ValueError): a.reconstruct(bad,data)

    def test_actual_snapshot(self):
        r=a.snapshot_mode(HERE/'snapshot.json',HERE/'sources')
        self.assertEqual((r['files'],r['edits'],r['privileged_trigger_workflows']),(25,47,0))
        self.assertEqual(r['authority_effect'],'NONE')
        self.assertTrue(r['independent_review_required'])
        self.assertFalse(set(r['flags']) & {'non_reference_semantic_change','unknown_contract','unsupported_input','missing_required_input'})

    def test_local_git_mode(self):
        with tempfile.TemporaryDirectory() as t:
            p=Path(t); f=p/'.github/workflows/test.yml'; f.parent.mkdir(parents=True)
            def git(*args): return subprocess.check_output(['git','-C',str(p),*args],stderr=subprocess.STDOUT)
            git('init','-q');git('config','user.name','Fixture');git('config','user.email','fixture@example.invalid')
            git('config','commit.gpgsign','false');git('config','core.hooksPath',str(p/'no-hooks'))
            f.write_bytes(raw(workflow('v4')));git('add','.');git('commit','-qm','old');base=git('rev-parse','HEAD').decode().strip()
            f.write_bytes(raw(workflow()));git('add','.');git('commit','-qm','new');head=git('rev-parse','HEAD').decode().strip()
            r=a.git_mode(p,base,head,CONTRACTS)
            self.assertEqual((r['files'],r['edits']),(1,1));self.assertEqual(r['mode'],'local_git_objects')
            self.assertEqual(git('status','--porcelain'),b'')

if __name__=='__main__': unittest.main(verbosity=2)
