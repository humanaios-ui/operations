import json, hashlib, platform
from pathlib import Path
import numpy as np, torch
from e0_original import trial
p=Path(__file__).parent
prior=json.loads((p/'e0_prior.json').read_text())
keys=list(prior['mean'])
def summarize(seeds):
    rows=[trial(s) for s in seeds]; m={k:float(np.mean([r[k] for r in rows])) for k in keys}
    checks={'internal_report':m['internal_report']>=.70,'advantage':m['internal_report']-m['input_only']>=.15,'replay':abs(m['replay']-.5)<=.05,'sham':abs(m['sham']-.5)<=.05,'task_change':m['paired_task_decision_changed']>=.10}
    return {'rows':rows,'mean':m,'checks':checks}
a=summarize([11,29,47,71,101]); b=summarize([131,151,181,211,241])
r={'original_source_sha256':hashlib.sha256((p/'e0_original.py').read_bytes()).hexdigest(),'python':platform.python_version(),'torch':torch.__version__,'numpy':np.__version__,'same_seeds':a,'fresh_seeds':b,'max_mean_difference_from_prior':max(abs(a['mean'][k]-prior['mean'][k]) for k in keys),'subjective_experience':'NOT_TESTED'}
(p/'e0_results.json').write_text(json.dumps(r,indent=2)+'\n'); print(json.dumps({k:r[k]['mean'] for k in ['same_seeds','fresh_seeds']},indent=2))
