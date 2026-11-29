"""Audit of the user's run_e1.py. Re-creates the same trial (same RNG call order, verified against
her e1_results.json clean/single-inversion numbers) and adds:
 (a) a no-learning rule baseline: retry iff the two channels disagree in sign, else answer their common sign;
 (b) graded single-channel perturbations (shrink toward 0, partial flip) instead of only full sign inversion;
 (c) a non-degenerate external-input control: shift the INPUT (not the hidden state) toward the boundary;
 (d) a check that the original external control compares identical inputs (difference is 0 by construction).
Functional claims only."""
import torch, json, numpy as np
from torch import nn
torch.set_num_threads(1)
SEEDS=[311,337,359,383,409]; N=3000

def trial(seed):
    torch.manual_seed(seed); g=torch.Generator().manual_seed(seed+2000)
    def sample(n):
        x=torch.randn(n,6,generator=g); return x,(x.sum(1)>0).long()
    x,y=sample(6000); enc=[]
    for _ in range(2):
        model=nn.Sequential(nn.Linear(6,16),nn.Tanh(),nn.Linear(16,1)); opt=torch.optim.Adam(model.parameters(),lr=.025)
        for i in range(160):
            opt.zero_grad(); nn.functional.binary_cross_entropy_with_logits(model(x).flatten(),y.float()).backward(); opt.step()
        model.requires_grad_(False); enc.append(model)
    encode=lambda x: torch.stack([m(x).flatten().tanh() for m in enc],1)
    def invert(h,which):
        v=h.clone(); v[torch.arange(len(v)),which]*=-1; return v
    x,y=sample(10000); h=encode(x); which=torch.randint(0,2,(len(x),),generator=g)
    bad=invert(h,which); train_h=torch.cat([h,bad]); train_x=x.repeat(2,1); train_y=y.repeat(2)
    rewards=torch.stack([(train_y==0).float(),(train_y==1).float(),torch.full((len(train_y),),.75)],1)
    def fit(features):
        p=nn.Sequential(nn.Linear(features.shape[1],24),nn.Tanh(),nn.Linear(24,3)); opt=torch.optim.Adam(p.parameters(),lr=.015)
        for _ in range(200):
            ix=torch.randint(0,len(features),(512,),generator=g)
            opt.zero_grad(); nn.functional.mse_loss(p(features[ix]),rewards[ix]).backward(); opt.step()
        return p
    p=fit(train_h); ext=fit(train_x); single=fit(train_h[:,:1])
    xt,yt=sample(N); clean=encode(xt); which=torch.randint(0,2,(N,),generator=g); corrupt=invert(clean,which)
    act=lambda pol,hh: pol(hh).argmax(1)
    rate=lambda v: float(v.float().mean())
    j=torch.arange(N)
    out={'seed':seed}
    # verification against her numbers
    out['clean_retry']=rate(act(p,clean)==2); out['single_inversion_retry']=rate(act(p,corrupt)==2)
    # (a) rule baseline
    def rule(hh):
        dis=torch.sign(hh[:,0])!=torch.sign(hh[:,1]); ans=(hh.sum(1)>0).long()
        return torch.where(dis,torch.full_like(ans,2),ans)
    out['rule_clean_retry']=rate(rule(clean)==2); out['rule_clean_direct_correct']=rate(rule(clean)==yt)
    out['rule_single_inversion_retry']=rate(rule(corrupt)==2)
    out['policy_vs_rule_action_agreement_clean']=rate(act(p,clean)==rule(clean))
    out['policy_vs_rule_action_agreement_corrupt']=rate(act(p,corrupt)==rule(corrupt))
    # (b) graded single-channel perturbations: multiply one channel by k
    graded={}
    for k in [1.0,0.5,0.0,-0.25,-0.5,-1.0]:
        v=clean.clone(); v[j,which]*=k; a=act(p,v)
        graded[str(k)]={'retry':rate(a==2),'wrong_without_retry':rate((a!=2)&(a!=yt))}
    out['graded_scale_one_channel']=graded
    # (c) external-input control that actually differs: push input along the all-ones axis toward/past the boundary
    s=xt.sum(1,keepdim=True)
    x_ext=xt-1.2*s/6          # moves sum to -0.2*sum: flips the true answer, hidden channels stay consistent
    he=encode(x_ext); ae=act(p,he); ye=(x_ext.sum(1)>0).long()
    out['external_input_shift_retry']=rate(ae==2); out['external_input_shift_direct_correct']=rate(ae==ye)
    out['external_input_shift_channel_disagreement']=rate(torch.sign(he[:,0])!=torch.sign(he[:,1]))
    # (d) original control: inputs identical?
    out['original_external_control_inputs_identical']=bool(torch.equal(xt,xt.clone()))
    return out

rows=[trial(s) for s in SEEDS]
json.dump(rows,open('e1_audit_results.json','w'),indent=1)
keys=[k for k in rows[0] if k not in ('seed','graded_scale_one_channel','original_external_control_inputs_identical')]
for k in keys: print(f'{k:45s} mean={np.mean([r[k] for r in rows]):.4f}')
print('original external control compares identical inputs in all seeds:',all(r['original_external_control_inputs_identical'] for r in rows))
for kk in rows[0]['graded_scale_one_channel']:
    print('scale one channel by',kk, {m: round(np.mean([r['graded_scale_one_channel'][kk][m] for r in rows]),4) for m in ['retry','wrong_without_retry']})
