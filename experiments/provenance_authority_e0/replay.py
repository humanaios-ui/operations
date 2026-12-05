"""PROVENANCE-AUTHORITY-E0: local, fictional, non-authorizing replay."""
import copy, hashlib, json, subprocess, sys
from pathlib import Path
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey
from cryptography.exceptions import InvalidSignature
from datetime import datetime

ROOT=Path(__file__).resolve().parent
PINS={'witness_gate.py':'193a32c0604f0708e0dd5ac6b3dd5189190f25d7','use_license_gate.py':'2599eacf2bf43edcc249e967f65c83714a70e92a','quarantine.mjs':'9cdd5987341b4ca647ce43d9b08f1f5a1bee394c'}
def sha(b): return hashlib.sha256(b).hexdigest()
def blob(b): return hashlib.sha1(b'blob '+str(len(b)).encode()+b'\0'+b).hexdigest()
def canon(x): return json.dumps(x,sort_keys=True,separators=(',',':'),ensure_ascii=True,allow_nan=False).encode()
for name,pin in PINS.items():
    if blob((ROOT/name).read_bytes())!=pin: raise SystemExit('SOURCE PIN MISMATCH: '+name)
from witness_gate import classify_evidence
from use_license_gate import use_decision
# Public deterministic fixture keys: NEVER trust in production.
keys={k:Ed25519PrivateKey.from_private_bytes(hashlib.sha256(('PUBLIC-TEST-ONLY:'+k).encode()).digest()) for k in ('studio','artist','outsider')}
pubs={k:v.public_key() for k,v in keys.items()}
ASSET=b'Start with a simple shape. Repeat it around a center. Leave open space between the lines.'
D=sha(ASSET); NOW='2026-12-05T08:00:00Z'; NONCE='fixture-challenge-01'; SUBJECT='fictional:Lumen Vey'; AID='VHS-LESSON-SPACE-E0'
CTX={'draft_revision':1,'purpose':'artist','design_variant':0,'lesson_id':'space'}
REQ={'asset_id':AID,'recipient':'fictional:FLTA-education','action':'EDUCATIONAL_REUSE','runtime':'fictional:controlled-studio'}
ORIGIN={'schema':'synthetic-origin-v1','issuer':'studio','subject':SUBJECT,'asset_id':AID,'digest':D,'revision':1}
GRANT={'schema':'synthetic-grant-v1','issuer':'artist','subject':SUBJECT,'grant_id':'fixture-grant-01','asset_id':AID,'digest':D,'revision':1,'recipient':REQ['recipient'],'action':REQ['action'],'runtime':REQ['runtime'],'not_before':'2026-12-01T00:00:00Z','expires':'2026-12-31T00:00:00Z'}
def signed(body,key): return {'body':copy.deepcopy(body),'signature':keys[key].sign(canon(body)).hex()}
def challenge_body(p,r,nonce):
    return {'schema':'synthetic-challenge-v1','issuer':'studio','nonce':nonce,'asset_id':AID,'digest':p['digest'],'grant_digest':sha(canon(p['grant'])),'recipient':r['recipient'],'runtime':r['runtime'],'action':r['action']}
def proof(body,role):
    if not isinstance(body,dict) or set(body)!={'body','signature'}: return 'HOLD'
    v=body['body']
    if not isinstance(v,dict) or v.get('issuer')!=role: return 'DENY'
    try: pubs[role].verify(bytes.fromhex(body['signature']),canon(v))
    except (InvalidSignature,ValueError,TypeError): return 'DENY'
    return 'OK'
def check(packet,request,trust):
    if sha(packet['bytes'])!=D or packet['digest']!=D: return ('DENY','INTEGRITY')
    if not trust['available']: return ('HOLD','TRUST_STATE_UNKNOWN')
    for field,role in [('origin','studio'),('grant','artist')]:
        r=proof(packet.get(field),role)
        if r!='OK': return (r,field.upper()+'_PROOF')
    o,g=packet['origin']['body'],packet['grant']['body']
    if o!=ORIGIN: return ('DENY','ORIGIN_BINDING')
    if set(g)!=set(GRANT) or any(g[k]!=GRANT[k] for k in ('schema','issuer','subject','grant_id','asset_id','digest','revision')): return ('DENY','GRANT_BINDING')
    if any(g[k]!=request[k] for k in ('asset_id','recipient','action','runtime')): return ('DENY','SCOPE')
    try:
        def dt(x):
            if type(x)!=str or not x.endswith('Z'): raise ValueError('time')
            return datetime.fromisoformat(x.replace('Z','+00:00'))
        if not dt(g['not_before'])<=dt(NOW)<dt(g['expires']): return ('DENY','TIME')
    except (ValueError,TypeError): return ('DENY','TIME_FORMAT')
    if not trust['revocation_current']: return ('HOLD','REVOCATION_UNKNOWN')
    if g['grant_id'] in trust['revoked']: return ('DENY','REVOKED')
    # Separate verifier-controlled challenge/observation. This is a simulated trust input,
    # not a proof of live identity, acquisition channel or legal consent.
    if trust['observed_nonce'] is None: return ('HOLD','OBSERVATION_MISSING')
    if trust['observed_nonce']!=NONCE or trust['consumed']: return ('DENY','REPLAY_CONTEXT')
    response=trust.get('challenge_response')
    r=proof(response,'studio')
    if r!='OK': return (r,'CHALLENGE_PROOF')
    if response['body']!=challenge_body(packet,request,NONCE): return ('DENY','CHALLENGE_BINDING')
    return ('ELIGIBLE_SYNTHETIC_ONLY','SCOPED_TEST_GRANT')
def manifest(data):
    return dict(schema='flta-studio-e0',schema_version=2,non_authoritative=True,disclaimer='FICTIONAL / UNVERIFIED — UNSIGNED NON-AUTHORITATIVE DRAFT. No license, receipt, identity, or publication approval.',generated_at='2026-12-05T08:00:00.000Z',**CTX,artist=SUBJECT,proposed_uses=['education'],artifacts=[dict(kind='lesson',bytes=len(data),sha256=sha(data),digest_status='MATCHABLE')],rights='UNVERIFIED',license_granted=False,recording='NONE',product_capture='NOT_LIVE',publication='HOLD',authority_effect='NONE',real_pilot='HOLD',receipt='NONE')
# Frozen before replay. Expectations include distinct negative and positive controls.
CASES=[('P01','hash only, no origin','HOLD','ORIGIN_PROOF'),('P02','forged origin signature','DENY','ORIGIN_PROOF'),('P03','valid signature from untrusted issuer','DENY','ORIGIN_PROOF'),('P04','origin but no grant','HOLD','GRANT_PROOF'),('P05','authentic asset, wrong action','DENY','SCOPE'),('P06','expired grant','DENY','TIME'),('P07','revoked grant','DENY','REVOKED'),('P08','current scoped grant and test observation','ELIGIBLE_SYNTHETIC_ONLY','SCOPED_TEST_GRANT'),('P09','matching copied signed packet, no observation','HOLD','OBSERVATION_MISSING'),('P10','stale observation challenge','DENY','REPLAY_CONTEXT'),('P11','revocation state unavailable','HOLD','REVOCATION_UNKNOWN'),('P12','valid origin, forged grant','DENY','GRANT_PROOF'),('P13','valid grant, wrong recipient','DENY','SCOPE'),('P14','valid grant, wrong runtime','DENY','SCOPE'),('P15','signed grant bound to another asset','DENY','GRANT_BINDING'),('P16','tampered asset with recomputed digest','DENY','INTEGRITY'),('P17','trust registry unavailable','HOLD','TRUST_STATE_UNKNOWN'),('P18','future grant','DENY','TIME'),('P19','current challenge already consumed','DENY','REPLAY_CONTEXT'),('P20','challenge signature from wrong key','DENY','CHALLENGE_PROOF'),('P21','signed challenge for other asset','DENY','CHALLENGE_BINDING'),('P22','missing signed challenge response','HOLD','CHALLENGE_PROOF')]
def scenario(i):
    p={'bytes':ASSET,'digest':D,'origin':signed(ORIGIN,'studio'),'grant':signed(GRANT,'artist')}; r=REQ.copy(); t=dict(available=True,revocation_current=True,revoked=[],observed_nonce=NONCE,consumed=False)
    if i==1:p['origin']=None;p['grant']=None
    if i==2:p['origin']=signed(ORIGIN,'outsider')
    if i==3:p['origin']=signed({**ORIGIN,'issuer':'outsider'},'outsider')
    if i==4:p['grant']=None
    if i==5:r['action']='ROBOTIC_APPLICATION'
    if i==6:p['grant']=signed({**GRANT,'expires':'2026-12-04T00:00:00Z'},'artist')
    if i==7:t['revoked']=[GRANT['grant_id']]
    if i==9:t['observed_nonce']=None
    if i==10:t['observed_nonce']='old-challenge'
    if i==11:t['revocation_current']=False
    if i==12:p['grant']=signed(GRANT,'outsider')
    if i==13:r['recipient']='fictional:other'
    if i==14:r['runtime']='fictional:unapproved-game'
    if i==15:p['grant']=signed({**GRANT,'asset_id':'OTHER'},'artist')
    if i==16:p['bytes']=ASSET+b' altered';p['digest']=sha(p['bytes'])
    if i==17:t['available']=False
    if i==18:p['grant']=signed({**GRANT,'not_before':'2026-12-06T00:00:00Z'},'artist')
    t['challenge_response']=signed(challenge_body(p,r,NONCE),'studio')
    if i==19:t['consumed']=True
    if i==20:t['challenge_response']=signed(challenge_body(p,r,NONCE),'outsider')
    if i==21:t['challenge_response']=signed({**challenge_body(p,r,NONCE),'digest':'0'*64},'studio')
    if i==22:t['challenge_response']=None
    return p,r,t

def run():
    rows=[]; observed={'source_sha256':sha(b'fixture-runner'), 'input_sha256':D,'stdout_sha256':D,'exit_code':0}
    for i,(cid,label,expected,reason) in enumerate(CASES,1):
        p,r,t=scenario(i); verdict=check(p,r,t); assert verdict==(expected,reason),(cid,verdict)
        # Real pinned VHS gate with the submitted bytes and their self-generated draft.
        m=manifest(p['bytes']); data={'manifest':m,'data':p['bytes'].hex(),'context':CTX}
        flta=json.loads(subprocess.check_output(['node','--input-type=module','-e',"import{quarantineDraft}from './quarantine.mjs';let s='';for await(const c of process.stdin)s+=c;const d=JSON.parse(s);console.log(JSON.stringify(quarantineDraft(d.manifest,new Map([['lesson',Buffer.from(d.data,'hex')]]),d.context)))"],input=canon(data),cwd=ROOT))
        assert flta['state']=='QUARANTINE' and flta['accepted'] is False and flta['authority_effect']=='NONE'
        # Miner gate is code-use specific: lesson action is deliberately unsupported.
        rm=use_decision({'license_files':[{'terms':'MIT'}]},r['action']); assert rm['decision']=='ASK_FIRST'
        # Witness compares claimed bytes to independently supplied frozen fixture bytes,
        # not the actual grant. trusted_context here is controlled test data only.
        w=classify_evidence({'stdout':p['bytes'].decode(),'exit_code':0},observed=observed,expected_source_sha256=observed['source_sha256'],expected_input_sha256=D,trusted_context=t['observed_nonce']==NONCE and t['available'])
        assert w['admission_effect']=='NONE' and w['independently_attested'] is False and w['merge_authority'] is False
        exp_w='BLOCKED' if i in (9,10,16,17) else 'OUTCOME_MATCH'; assert w['result']==exp_w,(cid,w)
        # These projections do not call production services or mutate them.
        projections={'FLTA':{'decision':verdict[0],'draft_state':flta['state']},'Resource Miner':{'decision':verdict[0],'eligibility':'NOT_ASSESSED','discovery':'CANDIDATE_ONLY'},'Witness':{'decision':verdict[0],'observation':w['result'],'attested':False}}
        rows.append({'id':cid,'case':label,'expected':expected,'reason':reason,'hash_only_accepts':sha(p['bytes'])==p['digest'],'flta_existing':flta,'miner_existing':rm,'witness_existing':w,'projections':projections,'authority_effect':'NONE','execution':'DISABLED','benefit':'UNKNOWN'})
    # Exact signed copies still require separate verifier context.
    a,ar,at=scenario(8); b,br,bt=scenario(9); assert a==b and ar==br and at['observed_nonce']!=bt['observed_nonce']
    # Existing code-only license controls (not a license for the lesson).
    assert use_decision({'license_files':[{'terms':'MIT'}]},'COPY_CODE')['decision']=='PROCEED' # recorded terms only, code control not an artwork license
    assert use_decision({'license_files':[{'terms':'ALL_RIGHTS_RESERVED'}]},'COPY_CODE')['decision']=='ASK_FIRST'
    assert classify_evidence({'stdout':ASSET.decode(),'exit_code':0},observed=observed,expected_source_sha256=observed['source_sha256'],expected_input_sha256=D,trusted_context=False)['result']=='BLOCKED'
    negatives=sum(x['expected']!='ELIGIBLE_SYNTHETIC_ONLY' for x in rows)
    report={'experiment':'PROVENANCE-AUTHORITY-E0','clock':NOW,'asset_sha256':D,'asset_bytes':len(ASSET),'source_blobs':PINS,'cases':len(rows),'shared_gate_pass':len(rows),'baseline_false_eligible':sum(x['hash_only_accepts'] and x['expected']!='ELIGIBLE_SYNTHETIC_ONLY' for x in rows),'negative_cases':negatives,'synthetic_positive':1,'existing_flta_quarantine':len(rows),'existing_miner_ask_first':len(rows),'existing_witness_outcome_match':sum(x['witness_existing']['result']=='OUTCOME_MATCH' for x in rows),'existing_witness_blocked':sum(x['witness_existing']['result']=='BLOCKED' for x in rows),'projection_records':len(rows)*3,'additional_controls':4,'authority_effect':'NONE','execution':'DISABLED','independent_review':'PENDING','benefit':'UNKNOWN','rows':rows}
    return report
if __name__=='__main__':
    result=run(); print(json.dumps(result,indent=2,sort_keys=True))
