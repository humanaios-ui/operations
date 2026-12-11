// Host runner. Worker executes in workerd, storage in Miniflare's local D1.
// No Cloudflare API/token, live route or real tester. Python only generates frozen inputs before workerd starts.
import assert from 'node:assert/strict';
import {readFileSync,writeFileSync,mkdirSync,copyFileSync,readdirSync} from 'node:fs';
import {createHash,randomBytes,createPrivateKey,sign} from 'node:crypto';
import {createRequire} from 'node:module';
import {fileURLToPath,pathToFileURL} from 'node:url';
import path from 'node:path';
import {execFileSync} from 'node:child_process';
const here=path.dirname(fileURLToPath(import.meta.url));
const deps=path.resolve(process.argv[2]||'runtime-deps');
const root=path.resolve(process.argv[3]),phase=process.argv[4],scenario=process.argv[5];
assert.ok(['start','recover'].includes(phase));assert.ok(['before-provider','after-commit','observed','sealed','conflict','marker-gap'].includes(scenario));
const statePath=path.join(root,'synthetic-keys-and-input.json');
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
const cfg={REVIEW_MODE:'synthetic-only',ACCESS_ISSUER:'https://test.cloudflareaccess.com',ACCESS_AUD:'test-app',REVIEW_EMAILS:JSON.stringify(['one@example.invalid','two@example.invalid']),EPOCH:1};
const {providerSchema,journalSchema}=await import('./reconcile-protocol.mjs');
const {signEnvelope}=await import('./external-protocol.mjs');
const exportKey=async k=>JSON.stringify(await crypto.subtle.exportKey('jwk',k));
let fixture;
if(phase==='start'){
 const key=await crypto.subtle.generateKey({name:'RSASSA-PKCS1-v1_5',modulusLength:2048,publicExponent:new Uint8Array([1,0,1]),hash:'SHA-256'},true,['sign','verify']);
 const jwk={...await crypto.subtle.exportKey('jwk',key.publicKey),kid:'test'};
 const claims={iss:cfg.ACCESS_ISSUER,aud:[cfg.ACCESS_AUD],exp:NOW+3600,sub:'synthetic-one',email:'one@example.invalid'};
 const data=Buffer.from(JSON.stringify({alg:'RS256',kid:'test'})).toString('base64url')+'.'+Buffer.from(JSON.stringify(claims)).toString('base64url');
 const t1=data+'.'+Buffer.from(await crypto.subtle.sign('RSASSA-PKCS1-v1_5',key.privateKey,new TextEncoder().encode(data))).toString('base64url');
 const ack=await crypto.subtle.generateKey('Ed25519',true,['sign','verify']),obs=await crypto.subtle.generateKey('Ed25519',true,['sign','verify']);
 fixture={jwk,t1,ackPublic:await exportKey(ack.publicKey),ackPrivate:await exportKey(ack.privateKey),obsPublic:await exportKey(obs.publicKey),obsPrivate:await exportKey(obs.privateKey)};
 writeFileSync(statePath,JSON.stringify(fixture),{mode:0o600,flag:'wx'});
}else fixture=JSON.parse(readFileSync(statePath,'utf8'));
const {jwk,t1,ackPublic,ackPrivate,obsPublic,obsPrivate}=fixture;
const entry=files=>files.map(f=>({type:'ESModule',path:path.join(here,f)}));
let now=NOW,mode='safe',beforeProvider=null,observerMode='normal',providerCalls=0,reconcileMode='normal',previous=null;
const pm=new Miniflare(convertV4MiniflareOptions({modules:entry(['reconcile-provider.mjs','external-protocol.mjs']),modulesRoot:here,compatibilityDate:'2026-11-23',bindings:{FIXTURE_ONLY:'E34_PROVIDER',ACK_PRIVATE:ackPrivate},d1Databases:{STORE:'22222222-2222-4222-8222-222222222222'},resourcePersistencePath:path.join(root,'provider-db'),serviceBindings:{TEST_CONTROL:async req=>{
 assert.equal(await req.text(),'');if(beforeProvider)await beforeProvider();return Response.json({now,mode});
}}}));
let pdb,db;
const mf=new Miniflare(convertV4MiniflareOptions({modules:entry(['reconcile-caller.mjs','reconcile-protocol.mjs','external-protocol.mjs','execution-adapter.mjs','execution-effect.mjs','clock-policy.mjs','frozen-e1/review/worker.mjs','frozen-e1/release-desk/guide-agent.mjs']),modulesRoot:here,compatibilityDate:'2026-11-23',bindings:{...cfg,FIXTURE_ONLY:'E34_CALLER',FIXTURE_JWK:JSON.stringify(jwk),ACK_PUBLIC:ackPublic,OBS_PUBLIC:obsPublic},d1Databases:{EVIDENCE:'11111111-1111-4111-8111-111111111111'},resourcePersistencePath:path.join(root,'caller-db'),serviceBindings:{
 TEST_SYNC:async req=>{assert.equal(await req.text(),'');return Response.json({next_now:now})},
 PROVIDER:async req=>{
  providerCalls++;const body=await req.text();
  if(phase==='start'&&scenario==='before-provider')await checkpoint('journal-before-provider');
  const response=await pm.dispatchFetch('https://provider.invalid/submit',{method:'POST',body});
  if(phase==='start'&&scenario==='after-commit'){assert.equal(response.status,200);await checkpoint('provider-committed-before-ack')}
  return response
 },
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
 assert.equal(phase,'start');const id=randomBytes(32).toString('hex'),binding=await bind(brief.packet,brief.request);
 await db.prepare('INSERT INTO config VALUES(1,?,?)').bind(auth.epoch,auth.fingerprint).run();
 await db.prepare('INSERT INTO policy VALUES(1,1,1,0,?)').bind(NOW+100).run();
 await db.prepare('INSERT INTO challenges VALUES(?,?,?,?,?,?,?,?,?)').bind(id,auth.principal,auth.epoch,auth.fingerprint,binding,1,NOW+60,Date.parse(brief.packet.grant.body.expires)/1000,JSON.stringify(brief.trust)).run();
 const b={challenge_id:id,packet:brief.packet,request:brief.request};
 fixture.body=b;writeFileSync(statePath,JSON.stringify(fixture),{mode:0o600});
 assert.equal((await call('/fixture/provenance',b)).decision,'ELIGIBLE_SYNTHETIC_ONLY');
 await pdb.prepare('INSERT INTO authority VALUES(?,?,?,?,?,1,0)').bind(id,binding,auth.principal,1,NOW+3).run();
 return b;
}
// Snapshot only via D1 APIs, not copied database files. Parent compares actual
// recovered rows to pre-kill readback. No schema initialization on recovery.
async function snapshot(){
 const out={};
 for(const table of ['config','policy','challenges','reservations','synthetic_effects','handoffs','observations']){
  out['caller:'+table]=(await db.prepare('SELECT * FROM '+table+' ORDER BY '+(table==='observations'?'seq':'id')).all()).results;
 }
 for(const table of ['authority','effects','fences'])out['provider:'+table]=(await pdb.prepare('SELECT * FROM '+table+' ORDER BY id').all()).results;
 return out;
}
async function checkpoint(label){
 const s=await snapshot();
 for(const name of ['provider-db','caller-db']){
  const dir=path.join(root,name,'d1');
  const files=readdirSync(dir,{recursive:true});
  assert.ok(files.some(f=>String(f).endsWith('.sqlite')),name+' missing on-disk D1 sqlite database');
 }
 process.send({kind:'checkpoint',label,pid:process.pid,snapshot:s,providerCalls});
 // Parent sends SIGKILL to the entire detached process group. No disposal,
 // graceful shutdown, checkpoint command or database copy follows this point.
 await new Promise(()=>{});
}
async function rec(b,expected){
 const x=await call('/fixture/reconcile',{id:b.challenge_id});assert.equal(x.reconciliation,expected,JSON.stringify(x));assert.equal(x.resubmit,false);assert.equal(x.replacement_requires_fresh_authority,true);return x;
}
try{
 await pm.ready;await mf.ready;pdb=await pm.getD1Database('STORE');db=await mf.getD1Database('EVIDENCE');
 if(phase==='start'){
  await pdb.exec(providerSchema);await db.exec(schema);await db.exec(journalSchema);
  const b=await setup();observerMode='unavailable';
  if(scenario==='marker-gap'){
   // Same explicit injected marker as E3.4, followed by REAL process death.
   // This is not a claim that a crash naturally landed between two statements.
   const r=await db.prepare('SELECT * FROM reservations WHERE id=?').bind(b.challenge_id).first();
   await db.prepare('INSERT INTO synthetic_effects VALUES(?,?,?,?)').bind(r.id,r.principal,r.binding,NOW).run();
   await checkpoint('injected-marker-without-journal');
  }
  mode=scenario==='sealed'?'drop':'safe';
  const x=await call('/fixture/effect',b);assert.equal(x.outcome,'UNKNOWN');assert.equal(providerCalls,1);
  if(scenario==='before-provider'||scenario==='after-commit')throw Error('expected in-flight crash checkpoint');
  if(scenario==='sealed'){
   const j=JSON.parse((await db.prepare('SELECT job FROM handoffs WHERE id=?').bind(b.challenge_id).first()).job);
   const res=await pm.dispatchFetch('https://provider.invalid/seal',{method:'POST',body:JSON.stringify(j)});assert.equal((await res.json()).sealed,true);await rec(b,'SEALED_NO_EFFECT');
  }else{
   await rec(b,'OBSERVED_EFFECT');
   if(scenario==='conflict'){reconcileMode='conflict';await rec(b,'CONFLICT_HOLD')}
  }
  await checkpoint('persisted-'+scenario);
 }else{
  const b=fixture.body;assert.ok(b);const recovered=await snapshot();
  // Never restore from the parent's snapshot, never reseed or replay setup().
  // First compare disk-backed state; then exercise the exact public recovery path.
  process.send({kind:'readback',pid:process.pid,snapshot:recovered});
  reconcileMode='unavailable';
  const state=scenario==='observed'?'OBSERVED_EFFECT':scenario==='conflict'?'CONFLICT_HOLD':scenario==='sealed'?'SEALED_NO_EFFECT':'UNKNOWN_HOLD';
  await rec(b,state);
  const retry=await call('/fixture/effect',b);assert.equal(retry.outcome,'UNKNOWN');assert.equal(providerCalls,0);
  reconcileMode='normal';
  const expected=['after-commit','observed'].includes(scenario)?'OBSERVED_EFFECT':scenario==='sealed'?'SEALED_NO_EFFECT':scenario==='conflict'?'CONFLICT_HOLD':'UNKNOWN_HOLD';
  await rec(b,expected);assert.equal(providerCalls,0);
  const effectsBefore=await nEffects(),fencesBefore=Number((await pdb.prepare('SELECT count(*) AS n FROM fences').first()).n);
  assert.equal(effectsBefore,['after-commit','observed','conflict'].includes(scenario)?1:0);assert.equal(fencesBefore,scenario==='sealed'?1:0);
  if(scenario==='sealed'){
   const j=JSON.parse((await db.prepare('SELECT job FROM handoffs WHERE id=?').bind(b.challenge_id).first()).job);
   mode='safe';const late=await pm.dispatchFetch('https://provider.invalid/submit',{method:'POST',body:JSON.stringify(j)});assert.equal(late.status,409);assert.equal(await nEffects(),0);
  }
  assert.equal(providerCalls,0);
  process.send({kind:'result',scenario,first:state,final:expected,effects:effectsBefore,fences:fencesBefore,automatic_submissions:providerCalls});
 }
}finally{await mf.dispose();await pm.dispose()}
