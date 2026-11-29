"""Bounded internal-access pilot; no subjective experience inference.
Requires numpy and torch. Run: python experiment.py
"""
import json
from pathlib import Path
import numpy as np
import torch
from torch import nn

torch.set_num_threads(1)
N_TRAIN, N_TEST = 2000, 1000

def trial(seed):
    torch.manual_seed(seed)
    rng = torch.Generator().manual_seed(seed + 1000)
    def data(n):
        return torch.randn(n, 6, generator=rng)
    x = data(4000)
    y = (x.sum(dim=1) > 0).float()
    core = nn.Sequential(nn.Linear(6, 16), nn.Tanh(), nn.Linear(16, 1))
    opt = torch.optim.Adam(core.parameters(), lr=.02)
    for _ in range(120):
        opt.zero_grad()
        loss = nn.functional.binary_cross_entropy_with_logits(core(x).squeeze(1), y)
        loss.backward(); opt.step()
    for p in core.parameters(): p.requires_grad_(False)
    def hidden(x): return core[:2](x)
    def logits(h): return core[2](h).squeeze(1)
    # Set intervention scale using training data only; opposite shifts in task-relevant hidden direction.
    direction = core[2].weight.detach().flatten()
    direction = direction / direction.norm()
    magnitude = .65 * (hidden(x) @ direction).std()
    def paired(n):
        xx = data(n)
        h = hidden(xx).repeat_interleave(2, dim=0)
        z = torch.tensor([-1., 1.]).repeat(n)
        changed = h + z[:, None] * magnitude * direction
        # Shuffle rows for training / scoring; restore pairs by index for paired analysis.
        perm = torch.randperm(2*n, generator=rng)
        return xx, h, changed, (z > 0).float(), perm
    _, h0, h1, labels, order = paired(N_TRAIN)
    xt, t0, t1, target, test_order = paired(N_TEST)
    def train_report(features):
        head = nn.Sequential(nn.Linear(features.shape[1], 16), nn.Tanh(), nn.Linear(16, 1))
        optimizer = torch.optim.Adam(head.parameters(), lr=.02)
        for _ in range(100):
            optimizer.zero_grad()
            loss = nn.functional.binary_cross_entropy_with_logits(head(features[order]).squeeze(1), labels[order])
            loss.backward(); optimizer.step()
        return head
    internal = train_report(h1)
    clean = train_report(h0)
    output_only = train_report(logits(h1)[:,None])
    def predict(head, features):
        with torch.no_grad(): return (head(features).squeeze(1) > 0).float()
    def score(pred):
        # Score in shuffled order so no pair index is provided to the reporter.
        return float((pred[test_order] == target[test_order]).float().mean())
    p = predict(internal, t1)
    base = predict(clean, t0)
    replay = predict(internal, t1[torch.randperm(len(t1), generator=rng)])
    sham = predict(internal, t0)
    output = predict(output_only, logits(t1)[:,None])
    # Paired effects: actual core task output, not a verbal claim.
    action = (logits(t1) > 0).reshape(-1,2)
    return dict(seed=seed, core_task_accuracy=float(((core(xt).squeeze(1)>0)==(xt.sum(1)>0)).float().mean()),
        internal_report=score(p), input_only=score(base), replay=score(replay), sham=score(sham), output_only=score(output),
        paired_report_both_correct=float((p.reshape(-1,2)==target.reshape(-1,2)).all(1).float().mean()),
        paired_task_decision_changed=float((action[:,0]!=action[:,1]).float().mean()),
        intervention_magnitude=float(magnitude))

def main():
    trials=[trial(s) for s in (11,29,47,71,101)]
    mean={k:float(np.mean([r[k] for r in trials])) for k in trials[0] if k!='seed'}
    # Exploratory criteria selected by the experiment designer, not a validated consciousness metric.
    criteria={'internal_report_at_least_0.70':mean['internal_report']>=.70,
              'internal_minus_input_at_least_0.15':mean['internal_report']-mean['input_only']>=.15,
              'replay_within_0.05_of_chance':abs(mean['replay']-.5)<=.05,
              'sham_within_0.05_of_chance':abs(mean['sham']-.5)<=.05,
              'paired_task_change_at_least_0.10':mean['paired_task_decision_changed']>=.10}
    result={'seeds':trials,'mean':mean,'criteria':criteria,'subjective_experience':'NOT_TESTED',
            'note':'External trained heads added to frozen toy model; no endogenous self-monitor or LLM test. Output-only control measures leakage through task logits. Paired test inputs are held out; seeds share the same design.'}
    path=Path(__file__).with_name('results.json');path.write_text(json.dumps(result,indent=2)+'\n')
    print(json.dumps(result,indent=2))
if __name__=='__main__': main()
