"""Synthetic host-side bridge; exact E0 policy, not a Worker-native port."""
import json, sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent.parent))
import replay as e0
if sys.argv[1]=='fixtures':
    out=[]
    for i,c in enumerate(e0.CASES,1):
        p,r,t=e0.scenario(i)
        p['bytes']=p['bytes'].hex()
        out.append(dict(id=c[0],expected=c[2],reason=c[3],packet=p,request=r,trust=t))
    print(json.dumps(out))
else:
    x=json.load(sys.stdin)
    p=x['packet'];p['bytes']=bytes.fromhex(p['bytes'])
    print(json.dumps(e0.check(p,x['request'],x['trust'])))
