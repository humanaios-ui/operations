"""Run each new regression against one isolated source mutation; no live writes."""
import json, os, pathlib, subprocess, sys, tempfile, shutil
HERE = pathlib.Path(__file__).resolve().parent
src = (HERE/'repaired_adapter.py').read_text()
mutations = {
 'caller_controls_pin': ('test_E2_04_caller_recomputed_pin', [
     ('if caller_pin is not None and (type(caller_pin) is not str or caller_pin != trusted_pin):','if False:'),
     ('FrozenRun(registry, sources, trusted_pin)','FrozenRun(registry, sources, caller_pin or trusted_pin)')]),
 'partial_conflict_hides_receipts': ('test_E2_06_partial_conflict_record', [
     ("if len({e['mechanism'] for e in result['evidence']}) > 1:","if not record and len({e['mechanism'] for e in result['evidence']}) > 1:")]),
 'none_conflict_throws': ('test_E2_07_none_conflicts', [
     ('if type(conflicts) not in (list, tuple) or any(type(x) is not str or not x for x in conflicts):','if False:')]),
 'malformed_text_passes_validation': ('test_E2_08_malformed_text', [
     ('(claim, subject, receipt_id, text)','(claim, subject, receipt_id)')]),
}
results = {}
with tempfile.TemporaryDirectory() as tmp:
    p=pathlib.Path(tmp)
    shutil.copyfile(HERE/'test_repaired_adapter.py',p/'test_repaired_adapter.py')
    env=dict(os.environ, PYTHONPATH=os.pathsep.join(str(pathlib.Path(x).resolve()) for x in os.environ['PYTHONPATH'].split(os.pathsep)))
    def run(test,source):
        (p/'repaired_adapter.py').write_text(source)
        r=subprocess.run([sys.executable,'-B','-m','unittest','-v','test_repaired_adapter.Tests.'+test],cwd=p,env=env,capture_output=True,text=True,timeout=10)
        return {'exit':r.returncode,'stdout':r.stdout,'stderr':r.stderr}
    for name,(test,edits) in mutations.items():
        changed=src
        for before,after in edits:
            assert changed.count(before)==1
            changed=changed.replace(before,after,1)
        baseline,mutant=run(test,src),run(test,changed)
        results[name]={'test':test,'edits':edits,'baseline':baseline,'mutant':mutant,'detected':baseline['exit']==0 and mutant['exit']!=0}
print(json.dumps(results,indent=2))
assert all(v['detected'] for v in results.values())
