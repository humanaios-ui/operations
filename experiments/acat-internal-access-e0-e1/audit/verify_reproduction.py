import json, time, sys
sys.path.insert(0, '.')
from pilot_lib import trial
orig = json.load(open('../bundle/e0_prior.json'))
ok = True
for o in orig['seeds']:
    r = trial(o['seed'], extras=False)
    pairs = [('internal_report', r['conf']['internal']['acc']), ('input_only', r['conf']['input_only']['acc']),
             ('replay', r['conf']['replay']['acc']), ('sham', r['conf']['sham']['acc']),
             ('output_only', r['conf']['output_only']['acc']),
             ('paired_task_decision_changed', r['paired_task_decision_changed'])]
    for k, v in pairs:
        if abs(o[k] - v) > 1e-6: ok = False; print('MISMATCH', o['seed'], k, o[k], v)
print('pilot_lib reproduces original exactly:', ok)
