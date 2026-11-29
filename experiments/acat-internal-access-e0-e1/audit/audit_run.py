"""Step 1 (extra seeds) + Step 2 (audit instrumentation). Writes audit_results.json."""
import json, time, sys
import numpy as np
sys.path.insert(0, '.')
from pilot_lib import trial, trial_changed
ORIG = [11, 29, 47, 71, 101]
EXTRA = [1, 2, 3, 7, 13, 202, 303, 404]
t0 = time.time()
out = {'original_seeds': [trial(s) for s in ORIG], 'extra_seeds': [trial(s) for s in EXTRA]}
out['random_direction_original_design'] = [trial(s, direction_mode='random') for s in ORIG]
out['changed_vs_unchanged_design'] = [trial_changed(s) for s in ORIG]
out['runtime_s'] = time.time() - t0
json.dump(out, open('audit_results.json', 'w'), indent=1)

def summ(rows, label):
    acc = lambda k: [r['conf'][k]['acc'] for r in rows]
    print(f'\n== {label} (n seeds={len(rows)}) ==')
    for k in ['internal', 'output_only', 'replay', 'input_only', 'sham']:
        a = acc(k); print(f'{k:12s} mean={np.mean(a):.4f} min={min(a):.4f} max={max(a):.4f}')
    print('decision_changed mean', np.mean([r['paired_task_decision_changed'] for r in rows]))
    tot = lambda k: {c: sum(r['conf'][k][c] for r in rows) for c in ['TP','FP','TN','FN','n']}
    for k in ['internal','output_only','replay','input_only','sham']: print(' pooled', k, tot(k))
    for k in ['conf_linear_probe','conf_norm_only','conf_projection_only']:
        print(f' {k:22s} mean acc={np.mean([r[k]["acc"] for r in rows]):.4f}')
    for k in ['sham_pairs_identical_pred','input_only_pairs_identical_pred','frac_test_rows_out_of_tanh_range',
              'predicted_flip_rate_from_geometry','paired_task_decision_changed','paired_decision_changed_vs_clean_plus']:
        print(f' {k:38s} mean={np.mean([r[k] for r in rows]):.4f}')
summ(out['original_seeds'], 'ORIGINAL SEEDS')
summ(out['extra_seeds'], 'EXTRA SEEDS')
summ(out['random_direction_original_design'], 'RANDOM (non-readout) DIRECTION, original design')
print('\n== CHANGED vs UNCHANGED design ==')
for r in out['changed_vs_unchanged_design']:
    print(r['seed'], {k: round(r[k]['acc'],4) for k in ['internal','output_only','linear_probe','norm_only','sham','label_shuffle_null']},
          'sham_FA', round(r['sham_false_alarm_rate'],4), 'ext_FA', round(r['external_input_false_alarm_rate'],4))
print('runtime_s', out['runtime_s'])
