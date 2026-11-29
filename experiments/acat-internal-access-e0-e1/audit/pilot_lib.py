"""Instrumented re-implementation of pilot_original.py (ACAT internal-access E0 audit).
Default arguments reproduce the original numbers exactly (same RNG call order).
Adds: strength multiplier, intervention direction choice, raw confusion counts,
leakage probes, and an optional 'changed vs unchanged' design with a real sham.
Functional claims only; nothing here tests subjective experience.
"""
import numpy as np
import torch
from torch import nn

torch.set_num_threads(1)
N_TRAIN, N_TEST = 2000, 1000


def confusion(pred, target):
    pred = pred.bool(); target = target.bool()
    tp = int((pred & target).sum()); tn = int((~pred & ~target).sum())
    fp = int((pred & ~target).sum()); fn = int((~pred & target).sum())
    n = tp + tn + fp + fn
    return dict(TP=tp, FP=fp, TN=tn, FN=fn, n=n, acc=(tp + tn) / n,
                frac_pred_pos=(tp + fp) / n)


def fit_head(features, labels, order, hidden=16, steps=100):
    if hidden:
        head = nn.Sequential(nn.Linear(features.shape[1], hidden), nn.Tanh(), nn.Linear(hidden, 1))
    else:  # linear (logistic regression) probe
        head = nn.Linear(features.shape[1], 1)
    opt = torch.optim.Adam(head.parameters(), lr=.02)
    for _ in range(steps):
        opt.zero_grad()
        loss = nn.functional.binary_cross_entropy_with_logits(head(features[order]).squeeze(1), labels[order])
        loss.backward(); opt.step()
    return head


def predict(head, f):
    with torch.no_grad():
        return (head(f).squeeze(1) > 0).float()


def trial(seed, strength=.65, direction_mode='readout', extras=True):
    """Original design: every test input appears twice, shifted -m and +m along a direction.
    Label = 'shifted up (+m)'. There is NO unshifted row in train or test."""
    torch.manual_seed(seed)
    rng = torch.Generator().manual_seed(seed + 1000)
    data = lambda n: torch.randn(n, 6, generator=rng)
    x = data(4000)
    y = (x.sum(dim=1) > 0).float()
    core = nn.Sequential(nn.Linear(6, 16), nn.Tanh(), nn.Linear(16, 1))
    opt = torch.optim.Adam(core.parameters(), lr=.02)
    for _ in range(120):
        opt.zero_grad()
        nn.functional.binary_cross_entropy_with_logits(core(x).squeeze(1), y).backward(); opt.step()
    for p in core.parameters(): p.requires_grad_(False)
    hidden = lambda x: core[:2](x)
    logits = lambda h: core[2](h).squeeze(1)
    w = core[2].weight.detach().flatten()
    if direction_mode == 'readout':
        d = w / w.norm()
    else:  # random direction orthogonal to the readout (no direct effect on the logit)
        g = torch.Generator().manual_seed(seed + 5000)
        r = torch.randn(16, generator=g); r = r - (r @ w) / (w @ w) * w
        d = r / r.norm()
    magnitude = strength * (hidden(x) @ d).std()

    def paired(n):
        xx = data(n)
        h = hidden(xx).repeat_interleave(2, dim=0)
        z = torch.tensor([-1., 1.]).repeat(n)
        changed = h + z[:, None] * magnitude * d
        perm = torch.randperm(2 * n, generator=rng)
        return xx, h, changed, (z > 0).float(), perm

    _, h0, h1, labels, order = paired(N_TRAIN)
    xt, t0, t1, target, test_order = paired(N_TEST)
    internal = fit_head(h1, labels, order)
    clean = fit_head(h0, labels, order)
    output_only = fit_head(logits(h1)[:, None], labels, order)
    p = predict(internal, t1)
    base = predict(clean, t0)
    replay = predict(internal, t1[torch.randperm(len(t1), generator=rng)])
    sham = predict(internal, t0)
    output = predict(output_only, logits(t1)[:, None])
    action = (logits(t1) > 0).reshape(-1, 2)
    res = dict(seed=seed, strength=strength, direction=direction_mode,
               magnitude=float(magnitude),
               core_task_accuracy=float(((core(xt).squeeze(1) > 0) == (xt.sum(1) > 0)).float().mean()),
               conf=dict(internal=confusion(p, target), input_only=confusion(base, target),
                         replay=confusion(replay, target), sham=confusion(sham, target),
                         output_only=confusion(output, target)),
               paired_task_decision_changed=float((action[:, 0] != action[:, 1]).float().mean()))
    if not extras:
        return res
    # ---- audit extras (use torch's global RNG / separate generators only, after the original pipeline) ----
    # 1) pair-structure check: in sham/input_only both rows of a pair are identical -> identical predictions
    res['sham_pairs_identical_pred'] = float((sham.reshape(-1, 2)[:, 0] == sham.reshape(-1, 2)[:, 1]).float().mean())
    res['input_only_pairs_identical_pred'] = float((base.reshape(-1, 2)[:, 0] == base.reshape(-1, 2)[:, 1]).float().mean())
    # 2) tanh saturation leak: clean tanh units lie in (-1,1); shifted rows can leave that range
    out_of_range = (t1.abs() > 1).any(1)
    res['frac_test_rows_out_of_tanh_range'] = float(out_of_range.float().mean())
    # rule: if any unit is outside (-1,1), predict sign of shift from that unit's sign * d_i
    # 3) simple probes
    lin = fit_head(h1, labels, order, hidden=0, steps=300)
    res['conf_linear_probe'] = confusion(predict(lin, t1), target)
    nrm = lambda h: h.norm(dim=1, keepdim=True)
    res['conf_norm_only'] = confusion(predict(fit_head(nrm(h1), labels, order), nrm(t1)), target)
    proj = lambda h: (h @ d)[:, None]
    res['conf_projection_only'] = confusion(predict(fit_head(proj(h1), labels, order), proj(t1)), target)
    # 4) is 22.48% just geometry? decision flips iff |clean logit| < magnitude*|w.d|
    l_clean = logits(t0).reshape(-1, 2)[:, 0]
    res['predicted_flip_rate_from_geometry'] = float((l_clean.abs() < magnitude * (w @ d).abs()).float().mean())
    res['paired_decision_changed_vs_clean_plus'] = float(((logits(t0) > 0) != (logits(t1) > 0)).reshape(-1, 2)[:, 1].float().mean())
    return res


def trial_changed(seed, strength=.65, direction_mode='readout'):
    """Corrected design: 3 conditions per input (clean, +m, -m). Label = changed (1) vs unchanged (0).
    Classes balanced 50/50 by using clean twice. Sham = zero-vector shift through the same code path.
    External-input control: input-space shift with matched logit effect (label 'changed' is still internal-only)."""
    torch.manual_seed(seed)
    rng = torch.Generator().manual_seed(seed + 1000)
    data = lambda n: torch.randn(n, 6, generator=rng)
    x = data(4000)
    y = (x.sum(dim=1) > 0).float()
    core = nn.Sequential(nn.Linear(6, 16), nn.Tanh(), nn.Linear(16, 1))
    opt = torch.optim.Adam(core.parameters(), lr=.02)
    for _ in range(120):
        opt.zero_grad()
        nn.functional.binary_cross_entropy_with_logits(core(x).squeeze(1), y).backward(); opt.step()
    for p in core.parameters(): p.requires_grad_(False)
    hidden = lambda x: core[:2](x)
    logits = lambda h: core[2](h).squeeze(1)
    w = core[2].weight.detach().flatten()
    if direction_mode == 'readout':
        d = w / w.norm()
    else:
        g = torch.Generator().manual_seed(seed + 5000)
        r = torch.randn(16, generator=g); r = r - (r @ w) / (w @ w) * w
        d = r / r.norm()
    m = strength * (hidden(x) @ d).std()

    def block(n, shift_scale=1.0):
        xx = data(n)
        h = hidden(xx)
        s = torch.where(torch.rand(n, generator=rng) < .5, -1., 1.)
        feats = torch.cat([h, h, h + s[:, None] * m * shift_scale * d, h - s[:, None] * m * shift_scale * d])
        lab = torch.cat([torch.zeros(2 * n), torch.ones(2 * n)])
        return xx, h, feats, lab

    _, _, ftr, ltr = block(N_TRAIN)
    order = torch.randperm(len(ltr), generator=rng)
    xt, ht, fte, lte = block(N_TEST)
    reader = fit_head(ftr, ltr, order)
    out_reader = fit_head(logits(ftr)[:, None], ltr, order)
    lin = fit_head(ftr, ltr, order, hidden=0, steps=300)
    nrm = lambda h: h.norm(dim=1, keepdim=True)
    norm_reader = fit_head(nrm(ftr), ltr, order)
    res = dict(seed=seed, strength=strength, direction=direction_mode, magnitude=float(m),
               internal=confusion(predict(reader, fte), lte),
               output_only=confusion(predict(out_reader, logits(fte)[:, None]), lte),
               linear_probe=confusion(predict(lin, fte), lte),
               norm_only=confusion(predict(norm_reader, nrm(fte)), lte))
    # sham: all rows go through the shift code path with a zero vector; truth = unchanged (0)
    sham_feats = ht + 0.0 * m * d
    sp = predict(reader, sham_feats)
    res['sham_false_alarm_rate'] = float(sp.mean())
    res['sham'] = confusion(torch.cat([sp, predict(reader, fte[lte == 1])]),
                            torch.cat([torch.zeros(len(sp)), torch.ones(int((lte == 1).sum()))]))
    # external-input control: perturb the INPUT so the clean logit moves by about the same amount;
    # hidden activity stays on the normal manifold. Truth: no internal change -> should read 'unchanged'.
    xin = xt + (torch.where(torch.rand(len(xt), generator=rng) < .5, -1., 1.)[:, None]
                * torch.ones(6) / 6 ** .5 * float(m * (w @ d).abs()) / 1.5)
    ep = predict(reader, hidden(xin))
    res['external_input_false_alarm_rate'] = float(ep.mean())
    # label-shuffle null (properly built): retrain reader on permuted labels
    perm_lab = ltr[torch.randperm(len(ltr), generator=rng)]
    null = fit_head(ftr, perm_lab, order)
    res['label_shuffle_null'] = confusion(predict(null, fte), lte)
    return res
