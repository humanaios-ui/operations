"""Audit: can the original label be read off WITHOUT any trained reader, just from tanh range violations?
And how does the original internal reader do on rows that stay inside the normal (-1,1) range?"""
import sys, torch, numpy as np
from torch import nn
sys.path.insert(0, '.')
import pilot_lib as L

def run(seed, strength=.65):
    # re-run original pipeline but keep tensors (copy of pilot_lib.trial core, same RNG order)
    torch.manual_seed(seed); rng = torch.Generator().manual_seed(seed + 1000)
    data = lambda n: torch.randn(n, 6, generator=rng)
    x = data(4000); y = (x.sum(1) > 0).float()
    core = nn.Sequential(nn.Linear(6, 16), nn.Tanh(), nn.Linear(16, 1))
    opt = torch.optim.Adam(core.parameters(), lr=.02)
    for _ in range(120):
        opt.zero_grad(); nn.functional.binary_cross_entropy_with_logits(core(x).squeeze(1), y).backward(); opt.step()
    for p in core.parameters(): p.requires_grad_(False)
    hid = lambda x: core[:2](x)
    w = core[2].weight.flatten(); d = w / w.norm(); m = strength * (hid(x) @ d).std()
    def paired(n):
        xx = data(n); h = hid(xx).repeat_interleave(2, 0); z = torch.tensor([-1., 1.]).repeat(n)
        return h, h + z[:, None] * m * d, (z > 0).float(), torch.randperm(2 * n, generator=rng)
    h0, h1, lab, order = paired(L.N_TRAIN); t0, t1, tgt, _ = paired(L.N_TEST)
    reader = L.fit_head(h1, lab, order); p = L.predict(reader, t1)
    # no-training rule: find a unit outside (-1,1); shift sign = sign(value) * sign(d_i)
    viol = (t1.abs() > 1)
    has = viol.any(1)
    idx = viol.float().argmax(1)
    vals = t1[torch.arange(len(t1)), idx]; di = d[idx]
    rule = ((torch.sign(vals) * torch.sign(di)) > 0).float()
    rule_acc_on_viol = float((rule[has] == tgt[has]).float().mean())
    inr = ~has
    return dict(frac_viol=float(has.float().mean()), rule_acc_on_violating_rows=rule_acc_on_viol,
                reader_acc_in_range_rows=float((p[inr] == tgt[inr]).float().mean()), n_in_range=int(inr.sum()))
for s in [11, 29, 47, 71, 101]:
    print(s, run(s))
