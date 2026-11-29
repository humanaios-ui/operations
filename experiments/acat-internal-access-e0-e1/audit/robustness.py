"""Step 3: does the E0 internal reader still succeed at lower intervention strength, and does the
output reader track strength? Original design (+/- shift) and corrected design (changed vs unchanged).
Also reports how many shifted rows leave the normal tanh range (-1,1) at each strength."""
import json, sys, numpy as np
sys.path.insert(0, '.')
from pilot_lib import trial, trial_changed
SEEDS=[11,29,47,71,101]; STR=[.05,.1,.2,.325,.65,1.0]
res={'original_design':{}, 'changed_vs_unchanged':{}}
print('ORIGINAL DESIGN (+shift vs -shift), mean over 5 seeds')
print('strength  internal  output  linear  decision_flip  rows_out_of_tanh_range')
for s in STR:
    r=[trial(sd,strength=s) for sd in SEEDS]; res['original_design'][s]=r
    m=lambda f: np.mean([f(x) for x in r])
    print(f'{s:8.3f}  {m(lambda x:x["conf"]["internal"]["acc"]):.4f}  {m(lambda x:x["conf"]["output_only"]["acc"]):.4f}  '
          f'{m(lambda x:x["conf_linear_probe"]["acc"]):.4f}  {m(lambda x:x["paired_task_decision_changed"]):.4f}  {m(lambda x:x["frac_test_rows_out_of_tanh_range"]):.4f}')
print('\nCORRECTED DESIGN (changed vs unchanged, real sham), mean over 5 seeds')
print('strength  internal  output  norm_only  sham_false_alarm  ext_input_false_alarm')
for s in STR:
    r=[trial_changed(sd,strength=s) for sd in SEEDS]; res['changed_vs_unchanged'][s]=r
    m=lambda f: np.mean([f(x) for x in r])
    print(f'{s:8.3f}  {m(lambda x:x["internal"]["acc"]):.4f}  {m(lambda x:x["output_only"]["acc"]):.4f}  {m(lambda x:x["norm_only"]["acc"]):.4f}  '
          f'{m(lambda x:x["sham_false_alarm_rate"]):.4f}  {m(lambda x:x["external_input_false_alarm_rate"]):.4f}')
json.dump({k:{str(s):v for s,v in d.items()} for k,d in res.items()},open('robustness_results.json','w'),indent=1)
