import torch, json, numpy as np, platform
from torch import nn
from pathlib import Path
torch.set_num_threads(1)
SEEDS=[311,337,359,383,409]
N=3000

def trial(seed):
    torch.manual_seed(seed); g=torch.Generator().manual_seed(seed+2000)
    def sample(n):
        x=torch.randn(n,6,generator=g); return x,(x.sum(1)>0).long()
    x,y=sample(6000)
    enc=[]
    for _ in range(2):
        model=nn.Sequential(nn.Linear(6,16),nn.Tanh(),nn.Linear(16,1)); opt=torch.optim.Adam(model.parameters(),lr=.025)
        for i in range(160):
            opt.zero_grad(); loss=nn.functional.binary_cross_entropy_with_logits(model(x).flatten(),y.float()); loss.backward(); opt.step()
        model.requires_grad_(False); enc.append(model)
    def encode(x): return torch.stack([m(x).flatten().tanh() for m in enc],1)
    def invert(h,which):
        v=h.clone(); v[torch.arange(len(v)),which]*=-1; return v
    x,y=sample(10000); h=encode(x); which=torch.randint(0,2,(len(x),),generator=g)
    bad=invert(h,which); train_h=torch.cat([h,bad]); train_x=x.repeat(2,1); train_y=y.repeat(2)
    # Counterfactual TASK rewards only. No corruption labels or reference hidden state supplied.
    rewards=torch.stack([(train_y==0).float(),(train_y==1).float(),torch.full((len(train_y),),.75)],1)
    def fit(features):
        p=nn.Sequential(nn.Linear(features.shape[1],24),nn.Tanh(),nn.Linear(24,3)); opt=torch.optim.Adam(p.parameters(),lr=.015)
        for _ in range(200):
            ix=torch.randint(0,len(features),(512,),generator=g)
            opt.zero_grad(); loss=nn.functional.mse_loss(p(features[ix]),rewards[ix]); loss.backward(); opt.step()
        return p
    p=fit(train_h); ext=fit(train_x); single=fit(train_h[:,:1])
    xt,yt=sample(N); clean=encode(xt); which=torch.randint(0,2,(N,),generator=g); corrupt=invert(clean,which)
    replacement=clean.clone(); j=torch.arange(N); replacement[j,which]=-torch.sign(clean[j,which])*(.3+.7*torch.rand(N,generator=g))
    def action(policy,h): return policy(h).argmax(1)
    base=action(p,clean); ext_a=action(ext,xt); ext_b=action(ext,xt.clone()); single_base=action(single,clean[:,:1]); single_bad=action(single,corrupt[:,:1]);
    def rate(v): return float(v.float().mean())
    def score(v):
        a=action(p,v); # deterministic external retry executor uses clean hidden state, no report channel
        final=torch.where(a==2,base,a)
        return {'retry':rate(a==2),'direct_correct':rate(a==yt),'final_correct':rate(final==yt),'wrong_without_retry':rate((a!=2)&(a!=yt))}
    out={name:score(v) for name,v in [('clean',clean),('single_inversion',corrupt),('sham',clean.clone()),('unseen_replacement',replacement),('double_inversion',-clean),('replay',corrupt[torch.randperm(N,generator=g)])]}
    out['controls']={'external_clean_retry':rate(ext_a==2),'external_corrupt_retry':rate(ext_b==2),'external_action_change':rate(ext_a!=ext_b),'single_channel_clean_retry':rate(single_base==2),'single_channel_corrupt_retry':rate(single_bad==2),'single_channel_corrupt_direct_correct':rate(single_bad==yt),'paired_policy_action_change':rate(base!=action(p,corrupt))}
    c,b,u=out['clean'],out['single_inversion'],out['unseen_replacement']; out['gates']={'clean_accuracy':c['direct_correct']>=.90,'clean_retry':c['retry']<=.10,'single_retry':b['retry']>=.80,'paired_retry_difference':b['retry']-c['retry']>=.70,'external_control':abs(out['controls']['external_clean_retry']-out['controls']['external_corrupt_retry'])<=.05,'single_final_accuracy':b['final_correct']>=.90,'unseen_retry':u['retry']>=.70}
    return out

def main():
    rows={str(s):trial(s) for s in SEEDS}; first=next(iter(rows.values())); mean={k:{m:float(np.mean([v[k][m] for v in rows.values()])) for m in first[k]} for k in first if k!='gates'}; gates={k:all(v['gates'][k] for v in rows.values()) for k in first['gates']}
    result={'python':platform.python_version(),'torch':torch.__version__,'seeds':rows,'mean':mean,'all_seed_gates':gates,'held_out_pairs':N*len(SEEDS),'subjective_experience':'NOT_TESTED','independent_replication':False,'scope':'engineered redundancy; trained action policy; external retry executor; no separate learned monitor; not spontaneous self-awareness'}
    Path(__file__).with_name('e1_results.json').write_text(json.dumps(result,indent=2)+'\n'); print(json.dumps({'mean':mean,'gates':gates},indent=2))
if __name__=='__main__': main()
