// Host runner. Worker executes in workerd, storage in Miniflare's local D1.
// No Cloudflare API/token, live route or real tester. Python only generates frozen inputs before workerd starts.
import assert from 'node:assert/strict';
import {readFileSync, mkdirSync, copyFileSync} from 'node:fs';
import {createHash,randomBytes,createPrivateKey,sign} from 'node:crypto';
import {createRequire} from 'node:module';
import {fileURLToPath,pathToFileURL} from 'node:url';
import path from 'node:path';
import {execFileSync} from 'node:child_process';
const here=path.dirname(fileURLToPath(import.meta.url));
const deps=path.resolve(process.argv[2]||'runtime-deps');
const sha=b=>createHash('sha256').update(b).digest('hex');
const blob=b=>createHash('sha1').update('blob '+b.length+'\0').update(b).digest('hex');
assert.equal(sha(readFileSync(path.join(here,'adapter.mjs'))),'5085cf6a03e798fefc822835596413324cebe0c184a4f4c672a5be031c54571d');
assert.equal(blob(readFileSync(path.join(deps,'package-lock.json'))),'01f7747388a041eb4a5673ff900cfffcb6d46eb5');
for(const [f,h] of [['review/worker.mjs','94ed4b6e0d9b0158dbfa975070235786ee5cb0bb'],['release-desk/guide-agent.mjs','47544eed14d239e0d1b974ddce8a03da1aa39918']]){
 const b=readFileSync(path.join(deps,f));assert.equal(blob(b),h);
 const dest=path.join(here,'frozen-e1',f);mkdirSync(path.dirname(dest),{recursive:true});copyFileSync(path.join(deps,f),dest);
}
const require=createRequire(path.join(deps,'package.json'));
const {Miniflare,convertV4MiniflareOptions}=await import(pathToFileURL(require.resolve('miniflare')).href);
const lock=JSON.parse(readFileSync(path.join(deps,'package-lock.json')));
const miniflare=JSON.parse(readFileSync(path.join(deps,'node_modules/miniflare/package.json'))).version;
const workerd=JSON.parse(readFileSync(path.join(deps,'node_modules/workerd/package.json'))).version;
assert.equal(miniflare,lock.packages['node_modules/miniflare'].version);assert.equal(workerd,lock.packages['node_modules/workerd'].version);
const {schema,identity,bind}=await import('./execution-adapter.mjs');
const {HOST}=await import('./frozen-e1/review/worker.mjs');
const cases=JSON.parse(execFileSync('python3',[path.join(here,'policy_bridge.py'),'fixtures'],{encoding:'utf8',timeout:10000,maxBuffer:1048576}));
const oracle=execFileSync('python3',[path.join(here,'../replay.py')],{encoding:'utf8',timeout:120000,maxBuffer:1048576});
assert.equal(oracle,readFileSync(path.join(here,'../results.json'),'utf8'),'frozen Python replay mismatch');
const frozen=JSON.parse(readFileSync(path.join(here,'../results.json')));
assert.equal(cases.length,22);for(const c of cases){const r=frozen.rows.find(x=>x.id===c.id);assert.equal(c.expected,r.expected);assert.equal(c.reason,r.reason)}
const positive=cases[7];const NOW=Date.parse('2026-12-05T08:00:00Z')/1000;
const key=await crypto.subtle.generateKey({name:'RSASSA-PKCS1-v1_5',modulusLength:2048,publicExponent:new Uint8Array([1,0,1]),hash:'SHA-256'},true,['sign','verify']);
const jwk={...await crypto.subtle.exportKey('jwk',key.publicKey),kid:'test'};
const cfg={REVIEW_MODE:'synthetic-only',ACCESS_ISSUER:'https://test.cloudflareaccess.com',ACCESS_AUD:'test-app',REVIEW_EMAILS:JSON.stringify(['one@example.invalid','two@example.invalid']),EPOCH:1};
const claims={iss:cfg.ACCESS_ISSUER,aud:[cfg.ACCESS_AUD],exp:NOW+3600,sub:'synthetic-one',email:'one@example.invalid'};
async function token(c=claims){const s=Buffer.from(JSON.stringify({alg:'RS256',kid:'test'})).toString('base64url')+'.'+Buffer.from(JSON.stringify(c)).toString('base64url');return s+'.'+Buffer.from(await crypto.subtle.sign('RSASSA-PKCS1-v1_5',key.privateKey,new TextEncoder().encode(s))).toString('base64url')}
const t1=await token(),t2=await token({...claims,email:'two@example.invalid',sub:'synthetic-two'}),t3=await token({...claims,sub:'replacement-subject'}),short=await token({...claims,exp:NOW+1}),role=await token({...claims,role:'artist',authority_effect:'GRANT'});
// Two separate workerd instances, distinct D1 stores, no deployed route.
const {providerSchema,journalSchema}=await import('./reconcile-protocol.mjs');
const {signEnvelope}=await import('./external-protocol.mjs');
const ack=await crypto.subtle.generateKey('Ed25519',true,['sign','verify']);
const obs=await crypto.subtle.generateKey('Ed25519',true,['sign','verify']);
const exportKey=async k=>JSON.stringify(await crypto.subtle.exportKey('jwk',k));
const ackPublic=await exportKey(ack.publicKey),obsPublic=await exportKey(obs.publicKey);
const ackPrivate=await exportKey(ack.privateKey),obsPrivate=await exportKey(obs.privateKey);
const entry=files=>files.map(f=>({type:'ESModule',path:path.join(here,f)}));
let now=NOW,mode='safe',beforeProvider=null,observerMode='normal',providerCalls=0,reconcileMode='normal',previous=null;
const pm=new Miniflare(convertV4MiniflareOptions({modules:entry(['reconcile-provider.mjs','external-protocol.mjs']),modulesRoot:here,compatibilityDate:'2026-11-23',bindings:{FIXTURE_ONLY:'E34_PROVIDER',ACK_PRIVATE:ackPrivate},d1Databases:{STORE:'22222222-2222-4222-8222-222222222222'},d1Persist:false,serviceBindings:{TEST_CONTROL:async req=>{
 assert.equal(await req.text(),'');if(beforeProvider)await beforeProvider();return Response.json({now,mode});
}}}));
let pdb,db;
const mf=new Miniflare(convertV4MiniflareOptions({modules:entry(['reconcile-caller.mjs','reconcile-protocol.mjs','external-protocol.mjs','execution-adapter.mjs','execution-effect.mjs','clock-policy.mjs','frozen-e1/review/worker.mjs','frozen-e1/release-desk/guide-agent.mjs']),modulesRoot:here,compatibilityDate:'2026-11-23',bindings:{...cfg,FIXTURE_ONLY:'E34_CALLER',FIXTURE_JWK:JSON.stringify(jwk),ACK_PUBLIC:ackPublic,OBS_PUBLIC:obsPublic},d1Databases:{EVIDENCE:'11111111-1111-4111-8111-111111111111'},d1Persist:false,serviceBindings:{
 TEST_SYNC:async req=>{assert.equal(await req.text(),'');return Response.json({next_now:now})},
 PROVIDER:async req=>{providerCalls++;return pm.dispatchFetch('https://provider.invalid/submit',{method:'POST',body:await req.text()})},
 RECONCILE_OBSERVER:async req=>{
  const {job:j,nonce}=await req.json();if(reconcileMode==='unavailable')return new Response(null,{status:503});
  if(reconcileMode==='replay')return Response.json(previous);
  // One database snapshot: absence alone is not a terminal negative.
  const row=await pdb.prepare("SELECT 'EFFECT' AS state,performed_at AS event_at,id,binding,principal,generation,expires FROM effects WHERE id=? UNION ALL SELECT 'SEALED_NO_EFFECT',sealed_at,id,binding,principal,generation,expires FROM fences WHERE id=?").bind(j.id,j.id).all();
  if(row.results.length>1)throw Error('receiver invariant broken');
  const r=row.results[0];let record={...(r?{id:r.id,binding:r.binding,principal:r.principal,generation:r.generation,expires:r.expires}:j),issuer:'fixture-observer',nonce,state:r?.state||'ABSENT',event_at:r?.event_at||0,observed_at:now};
  if(reconcileMode==='pending')record={...record,state:'PENDING',event_at:0};
  if(reconcileMode==='wrong-binding')record.binding='0'.repeat(64);
  if(reconcileMode==='wrong-nonce')record.nonce='0'.repeat(64);
  if(reconcileMode==='future')record.observed_at=now+1;
  if(reconcileMode==='stale')record.observed_at=NOW-31;
  if(reconcileMode==='conflict')record={...record,state:'SEALED_NO_EFFECT',event_at:now};
  let e=await signEnvelope(record,reconcileMode==='provider-key'?ackPrivate:obsPrivate);
  if(reconcileMode==='forged')e.signature='0'.repeat(128);
  previous=e;return Response.json(e);
 },
 OBSERVER:async req=>{
  const j=await req.json();if(observerMode==='unavailable')return new Response(null,{status:503});
  const row=await pdb.prepare('SELECT * FROM effects WHERE id=?').bind(j.id).first();
  if(!row)return Response.json(null);
  let record={id:row.id,binding:row.binding,principal:row.principal,generation:row.generation,expires:row.expires,performed_at:row.performed_at,observed_at:now,issuer:'fixture-observer'};
  if(observerMode==='wrong-binding')record.binding='0'.repeat(64);
  if(observerMode==='future')record.observed_at=now+1;
  let e=await signEnvelope(record,obsPrivate);if(observerMode==='forged')e.signature='0'.repeat(128);
  if(observerMode==='provider-key')e=await signEnvelope(record,ackPrivate);
  return Response.json(e);
 }
}}));
// Independently sign the short-window grant and the matching challenge.
function fixtureSign(body,role){
 const seed=createHash('sha256').update('PUBLIC-TEST-ONLY:'+role).digest();
 const key=createPrivateKey({key:Buffer.concat([Buffer.from('302e020100300506032b657004220420','hex'),seed]),format:'der',type:'pkcs8'});
 return {body,signature:sign(null,Buffer.from(JSON.stringify(body,Object.keys(body).sort())),key).toString('hex')};
}
const brief=structuredClone(positive);
brief.packet.grant=fixtureSign({...brief.packet.grant.body,expires:new Date((NOW+3)*1000).toISOString().replace('.000Z','Z')},'artist');
const sorted=x=>x&&typeof x==='object'&&!Array.isArray(x)?Object.fromEntries(Object.keys(x).sort().map(k=>[k,sorted(x[k])])):x;
brief.trust.challenge_response=fixtureSign({...brief.trust.challenge_response.body,grant_digest:sha(Buffer.from(JSON.stringify(sorted(brief.packet.grant))))},'studio');
const auth=await identity(t1,cfg,async()=>Response.json({keys:[jwk]}),NOW);
assert.ok(auth);
async function call(route,b,t=t1){
 const res=await mf.dispatchFetch('https://'+HOST+route,{method:'POST',body:JSON.stringify(b),headers:{'cf-access-jwt-assertion':t,origin:'https://'+HOST,'sec-fetch-site':'same-origin','content-type':'application/json'}});
 const out=await res.json();assert.equal(out.authority_effect,'NONE');assert.equal(out.execution,'DISABLED');assert.equal(out.dispatch,false);assert.equal(out.accepted,false);return out;
}
const nEffects=async()=>Number((await pdb.prepare('SELECT count(*) AS n FROM effects').first()).n);
async function setup(){
 await db.exec('DELETE FROM observations;\nDELETE FROM handoffs;\nDELETE FROM synthetic_effects;\nDELETE FROM reservations;\nDELETE FROM challenges;\nDELETE FROM policy;\nDELETE FROM config;');
 await pdb.exec('DELETE FROM effects;\nDELETE FROM fences;\nDELETE FROM authority;');
 now=NOW;mode='safe';beforeProvider=null;observerMode='unavailable';providerCalls=0;reconcileMode='normal';previous=null;
 const id=randomBytes(32).toString('hex'),binding=await bind(brief.packet,brief.request);
 await db.prepare('INSERT INTO config VALUES(1,?,?)').bind(auth.epoch,auth.fingerprint).run();
 await db.prepare('INSERT INTO policy VALUES(1,1,1,0,?)').bind(NOW+100).run();
 await db.prepare('INSERT INTO challenges VALUES(?,?,?,?,?,?,?,?,?)').bind(id,auth.principal,auth.epoch,auth.fingerprint,binding,1,NOW+60,Date.parse(brief.packet.grant.body.expires)/1000,JSON.stringify(brief.trust)).run();
 const b={challenge_id:id,packet:brief.packet,request:brief.request};
 assert.equal((await call('/fixture/provenance',b)).decision,'ELIGIBLE_SYNTHETIC_ONLY');
 await pdb.prepare('INSERT INTO authority VALUES(?,?,?,?,?,1,0)').bind(id,binding,auth.principal,1,NOW+3).run();
 return b;
}
const results=[],races=[];
const getJob=async b=>JSON.parse((await db.prepare('SELECT job FROM handoffs WHERE id=?').bind(b.challenge_id).first()).job);
const countRows=async(table,store=db)=>Number((await store.prepare('SELECT count(*) AS n FROM '+table).first()).n);
async function uncertain(m='lost'){
 const b=await setup();mode=m;const x=await call('/fixture/effect',b);assert.equal(x.outcome,'UNKNOWN');if(m==='lost'||m==='lost-before-effect')assert.equal(x.ack,'UNKNOWN');assert.equal(providerCalls,1);assert.equal(await countRows('handoffs'),1);return b;
}
async function reconcile(name,b,state,opts={}){
 const before=providerCalls,old=await nEffects(),oldObs=await countRows('observations');
 reconcileMode=opts.mode||'normal';const r=await call('/fixture/reconcile',{id:b.challenge_id},opts.token||t1);
 assert.equal(r.reconciliation,state,name+' '+JSON.stringify(r));assert.equal(r.resubmit,false);assert.equal(r.replacement_requires_fresh_authority,true);
 assert.equal(providerCalls,before);assert.equal(await nEffects(),old);
 const added=await countRows('observations')-oldObs;if(opts.added!==undefined)assert.equal(added,opts.added,name);
 results.push({name,state,effects:old,provider_calls:providerCalls,new_evidence:added});return r;
}
async function providerCall(route,j){return pm.dispatchFetch('https://provider.invalid'+route,{method:'POST',body:JSON.stringify(j)})}
try{
 await pm.ready;await mf.ready;pdb=await pm.getD1Database('STORE');db=await mf.getD1Database('EVIDENCE');await pdb.exec(providerSchema);await db.exec(schema);await db.exec(journalSchema);
 // Exact ambiguity: the response was lost after the provider committed.
 {const b=await uncertain();assert.equal(await nEffects(),1);
 await reconcile('both channels unavailable',b,'UNKNOWN_HOLD',{mode:'unavailable',added:0});
 await reconcile('later valid observation resolves committed effect',b,'OBSERVED_EFFECT',{added:1});
 await reconcile('lost later read cannot erase verified effect',b,'OBSERVED_EFFECT',{mode:'unavailable',added:0});
 await reconcile('stale receipt replay cannot add evidence',b,'OBSERVED_EFFECT',{mode:'replay',added:0});
 await reconcile('conflicting signed terminal evidence retained',b,'CONFLICT_HOLD',{mode:'conflict',added:1});
 await reconcile('later matching effect cannot erase conflict',b,'CONFLICT_HOLD',{added:1});}
 {const b=await uncertain('lost-before-effect');assert.equal(await nEffects(),0);await reconcile('same unavailable channels, no effect',b,'UNKNOWN_HOLD',{mode:'unavailable',added:0});await reconcile('no effect yet is still unknown',b,'UNKNOWN_HOLD',{added:1});}
 // Absence is a snapshot, not a terminal guarantee. Delayed delivery can occur.
 {const b=await uncertain('queue');assert.equal(await nEffects(),0);
 await reconcile('signed absent snapshot',b,'UNKNOWN_HOLD',{added:1});
 await reconcile('signed pending snapshot',b,'UNKNOWN_HOLD',{mode:'pending',added:1});
 mode='safe';now=NOW+1;assert.equal((await providerCall('/submit',await getJob(b))).status,200);assert.equal(await nEffects(),1);
 await reconcile('delayed delivery after absence',b,'OBSERVED_EFFECT',{added:1});}
 // An explicit receiver-side fence wins against all later safe submissions.
 {const b=await uncertain('drop');await reconcile('dropped request still unknown',b,'UNKNOWN_HOLD',{added:1});
 const j=await getJob(b);assert.equal((await (await providerCall('/seal',j)).json()).sealed,true);
 await reconcile('receiver fence observed',b,'SEALED_NO_EFFECT',{added:1});
 mode='safe';assert.equal((await providerCall('/submit',j)).status,409);assert.equal(await nEffects(),0);
 await reconcile('fenced delayed submission cannot create effect',b,'SEALED_NO_EFFECT',{added:1});mode='unsafe';assert.equal((await providerCall('/submit',j)).status,400);assert.equal(await nEffects(),0);await reconcile('legacy unsafe mode disabled in recovery receiver',b,'SEALED_NO_EFFECT',{added:1});}
 // Effect before closure: closure must not falsely assert no execution.
 {const b=await uncertain();const j=await getJob(b);assert.equal((await (await providerCall('/seal',j)).json()).sealed,false);assert.equal(await countRows('fences',pdb),0);await reconcile('effect wins before seal',b,'OBSERVED_EFFECT',{added:1});}
 // Negative evidence from invalid sources must not advance the state.
 for(const m of ['wrong-binding','wrong-nonce','future','stale','forged','provider-key']){
   const b=await uncertain();await reconcile('invalid observation '+m,b,'UNKNOWN_HOLD',{mode:m,added:0});
 }
 {const b=await uncertain();await reconcile('other authenticated principal cannot read recovery',b,'UNKNOWN_HOLD',{token:t2,added:0});await reconcile('same email different subject',b,'UNKNOWN_HOLD',{token:t3,added:0});}
 {const b=await setup();await reconcile('reservation without handoff journal',b,'UNKNOWN_HOLD',{added:0});assert.equal(providerCalls,0);
 // Inject the exact local marker to model a crash between gate commit and journal insert.
 const r=await db.prepare('SELECT * FROM reservations WHERE id=?').bind(b.challenge_id).first();await db.prepare('INSERT INTO synthetic_effects VALUES(?,?,?,?)').bind(r.id,r.principal,r.binding,NOW).run();
 const x=await call('/fixture/effect',b);assert.equal(x.outcome,'UNKNOWN');assert.equal(providerCalls,0);await reconcile('crash-gap marker without journal blocks resubmit',b,'UNKNOWN_HOLD',{added:0});}
 {const b=await uncertain('drop');now=NOW+5;await reconcile('deadline expiry without fence is not terminal proof',b,'UNKNOWN_HOLD',{added:1});}
 // Race: cancellation/closure and effect are mutually exclusive at receiver.
 for(let i=0;i<10;i++){
   const b=await uncertain('queue'),j=await getJob(b);mode='safe';
   await Promise.all([providerCall('/submit',j),providerCall('/seal',j)]);
   const effects=await nEffects(),fences=await countRows('fences',pdb);assert.equal(effects+fences,1);
   await reconcile('race '+(i+1),b,effects?'OBSERVED_EFFECT':'SEALED_NO_EFFECT',{added:1});
   const again=await providerCall('/submit',j);assert.equal(await nEffects(),effects);races.push({round:i+1,exclusive_terminal_record:true,duplicate_effects:0});
 }
 // Never permit a user retry from an unresolved journal.
 {const b=await uncertain();const x=await call('/fixture/effect',b);assert.equal(x.outcome,'UNKNOWN');assert.equal(providerCalls,1);assert.equal(await nEffects(),1);await reconcile('retry does not resubmit ambiguous action',b,'OBSERVED_EFFECT',{added:1});}
 console.log(JSON.stringify({experiment:'PROVENANCE-AUTHORITY-E3.4-AMBIGUOUS-RECONCILIATION',scope:'two local workerd runtimes, separate D1; journal and signed nonce-bound readback; fixture-only explicit receiver fence',node:process.version,miniflare,workerd,cases:results.length,pass:results.length,results,concurrent:races,authority_effect:'NONE',execution:'DISABLED',benefit:'UNKNOWN',replacement:'REQUIRES_FRESH_AUTHORITY',live_provider:'NOT_TESTED',independent_review:'PENDING'},null,2));
}finally{await mf.dispose();await pm.dispose()}
