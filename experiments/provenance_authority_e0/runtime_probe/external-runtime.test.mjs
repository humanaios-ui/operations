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
const {schema:providerSchema}=await import('./external-provider.mjs');
const {signEnvelope}=await import('./external-protocol.mjs');
const ack=await crypto.subtle.generateKey('Ed25519',true,['sign','verify']);
const obs=await crypto.subtle.generateKey('Ed25519',true,['sign','verify']);
const exportKey=async k=>JSON.stringify(await crypto.subtle.exportKey('jwk',k));
const ackPublic=await exportKey(ack.publicKey),obsPublic=await exportKey(obs.publicKey);
const ackPrivate=await exportKey(ack.privateKey),obsPrivate=await exportKey(obs.privateKey);
const entry=files=>files.map(f=>({type:'ESModule',path:path.join(here,f)}));
let now=NOW,mode='safe',beforeProvider=null,observerMode='normal',providerCalls=0;
const pm=new Miniflare(convertV4MiniflareOptions({modules:entry(['external-provider.mjs','external-protocol.mjs']),modulesRoot:here,compatibilityDate:'2026-11-23',bindings:{FIXTURE_ONLY:'E33_PROVIDER',ACK_PRIVATE:ackPrivate},d1Databases:{STORE:'22222222-2222-4222-8222-222222222222'},d1Persist:false,serviceBindings:{TEST_CONTROL:async req=>{
 assert.equal(await req.text(),'');if(beforeProvider)await beforeProvider();return Response.json({now,mode});
}}}));
let pdb,db;
const mf=new Miniflare(convertV4MiniflareOptions({modules:entry(['external-caller.mjs','external-protocol.mjs','execution-adapter.mjs','execution-effect.mjs','clock-policy.mjs','frozen-e1/review/worker.mjs','frozen-e1/release-desk/guide-agent.mjs']),modulesRoot:here,compatibilityDate:'2026-11-23',bindings:{...cfg,FIXTURE_ONLY:'E33_CALLER',FIXTURE_JWK:JSON.stringify(jwk),ACK_PUBLIC:ackPublic,OBS_PUBLIC:obsPublic},d1Databases:{EVIDENCE:'11111111-1111-4111-8111-111111111111'},d1Persist:false,serviceBindings:{
 TEST_SYNC:async req=>{assert.equal(await req.text(),'');return Response.json({next_now:now})},
 PROVIDER:async req=>{providerCalls++;return pm.dispatchFetch('https://provider.invalid/submit',{method:'POST',body:await req.text()})},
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
 await db.exec('DELETE FROM synthetic_effects;\nDELETE FROM reservations;\nDELETE FROM challenges;\nDELETE FROM policy;\nDELETE FROM config;');
 await pdb.exec('DELETE FROM effects;\nDELETE FROM authority;');
 now=NOW;mode='safe';beforeProvider=null;observerMode='normal';providerCalls=0;
 const id=randomBytes(32).toString('hex'),binding=await bind(brief.packet,brief.request);
 await db.prepare('INSERT INTO config VALUES(1,?,?)').bind(auth.epoch,auth.fingerprint).run();
 await db.prepare('INSERT INTO policy VALUES(1,1,1,0,?)').bind(NOW+100).run();
 await db.prepare('INSERT INTO challenges VALUES(?,?,?,?,?,?,?,?,?)').bind(id,auth.principal,auth.epoch,auth.fingerprint,binding,1,NOW+60,Date.parse(brief.packet.grant.body.expires)/1000,JSON.stringify(brief.trust)).run();
 const b={challenge_id:id,packet:brief.packet,request:brief.request};
 assert.equal((await call('/fixture/provenance',b)).decision,'ELIGIBLE_SYNTHETIC_ONLY');
 await pdb.prepare('INSERT INTO authority VALUES(?,?,?,?,?,1,0)').bind(id,binding,auth.principal,1,NOW+3).run();
 return b;
}
const results=[];
async function trial(name,opts,expected){
 const b=await setup();mode=opts.mode||'safe';observerMode=opts.observer||'normal';beforeProvider=opts.change||null;
 const out=await call('/fixture/effect',b);const observed={ack:out.ack,outcome:out.outcome,timing:out.timing,n:await nEffects(),calls:providerCalls};
 assert.deepEqual(observed,expected,name+' '+JSON.stringify(out));results.push({name,...observed});return b;
}
const expectation=(ack,outcome,n,timing='UNKNOWN',calls=1)=>({ack,outcome,timing,n,calls});
const late=()=>{now=NOW+3};
const revoke=()=>pdb.exec('UPDATE authority SET revoked=1,generation=2');
const stale=()=>pdb.exec('UPDATE authority SET current=0');
try{
 await pm.ready;await mf.ready;pdb=await pm.getD1Database('STORE');db=await mf.getD1Database('EVIDENCE');await pdb.exec(providerSchema);await db.exec(schema);
 await trial('unsafe provider: expiry during handoff',{mode:'unsafe',change:late},expectation('COMPLETED','OBSERVED_EFFECT',1,'AFTER_EFFECTIVE_DEADLINE'));
 await trial('unsafe provider: revocation during handoff',{mode:'unsafe',change:revoke},expectation('COMPLETED','OBSERVED_EFFECT',1,'WITHIN_EFFECTIVE_DEADLINE'));
 await trial('safe provider: expiry during handoff',{change:late},expectation('REJECTED','UNKNOWN',0));
 await trial('safe provider: revocation during handoff',{change:revoke},expectation('REJECTED','UNKNOWN',0));
 await trial('safe provider: authority unavailable',{change:stale},expectation('REJECTED','UNKNOWN',0));
 await trial('safe provider: generation changed',{change:()=>pdb.exec('UPDATE authority SET generation=2')},expectation('REJECTED','UNKNOWN',0));
 await trial('safe provider: expiry metadata inflated',{change:()=>pdb.exec('UPDATE authority SET expires=expires+100')},expectation('REJECTED','UNKNOWN',0));
 await trial('safe provider: wrong recipient binding',{change:()=>pdb.exec("UPDATE authority SET binding='"+'0'.repeat(64)+"'")},expectation('REJECTED','UNKNOWN',0));
 await trial('signed accepted queued',{mode:'queue'},expectation('ACCEPTED','UNKNOWN',0));
 await trial('signed accepted dropped',{mode:'drop'},expectation('ACCEPTED','UNKNOWN',0));
 await trial('queue accepts after revocation without effect',{mode:'queue',change:revoke},expectation('ACCEPTED','UNKNOWN',0));
 await trial('signed completed claim without effect',{mode:'claim-only'},expectation('COMPLETED','UNKNOWN',0));
 await trial('valid signed acknowledgement and separate observation',{},expectation('COMPLETED','OBSERVED_EFFECT',1,'WITHIN_EFFECTIVE_DEADLINE'));
 await trial('lost response after effect',{mode:'lost'},expectation('UNKNOWN','OBSERVED_EFFECT',1,'WITHIN_EFFECTIVE_DEADLINE'));
 await trial('forged provider acknowledgement',{mode:'forged-ack'},expectation('UNKNOWN','OBSERVED_EFFECT',1,'WITHIN_EFFECTIVE_DEADLINE'));
 await trial('signed wrong-binding acknowledgement',{mode:'wrong-ack'},expectation('UNKNOWN','OBSERVED_EFFECT',1,'WITHIN_EFFECTIVE_DEADLINE'));
 for(const o of ['unavailable','wrong-binding','future','forged','provider-key'])await trial('observer '+o,{observer:o},expectation('COMPLETED','UNKNOWN',1));
 {const b=await trial('lost acknowledgement and unavailable observation',{mode:'lost',observer:'unavailable'},expectation('UNKNOWN','UNKNOWN',1));const retry=await call('/fixture/effect',b);assert.equal(retry.outcome,'UNKNOWN');assert.equal(providerCalls,1);assert.equal(await nEffects(),1);results.push({name:'uncertain handoff: no automatic resubmission',ack:retry.ack,outcome:retry.outcome,n:1,calls:1})}
 const b=await setup();const outs=await Promise.all([call('/fixture/effect',b),call('/fixture/effect',b)]);
 assert.equal(providerCalls,1);assert.equal(await nEffects(),1);assert.equal(outs.filter(x=>x.outcome==='OBSERVED_EFFECT').length,1);
 const retry=await call('/fixture/effect',b);assert.equal(retry.outcome,'UNKNOWN');assert.equal(providerCalls,1);assert.equal(await nEffects(),1);
 // Direct mock-provider replay with exact same job: receiver deduplication.
 const row=await pdb.prepare('SELECT * FROM effects WHERE id=?').bind(b.challenge_id).first();
 const j={id:row.id,binding:row.binding,principal:row.principal,generation:row.generation,expires:row.expires};
 const dup=await Promise.all([pm.dispatchFetch('https://provider.invalid/submit',{method:'POST',body:JSON.stringify(j)}),pm.dispatchFetch('https://provider.invalid/submit',{method:'POST',body:JSON.stringify(j)})]);assert.ok(dup.every(x=>x.status===200));assert.equal(await nEffects(),1);
 console.log(JSON.stringify({experiment:'PROVENANCE-AUTHORITY-E3.3-EXTERNAL-RECEIPTS',scope:'two local workerd runtimes; distinct D1; host service relay and separately signed observer reading provider effect table; synthetic only',node:process.version,miniflare,workerd,cases:results.length,pass:results.length,results,concurrent:{caller_requests:2,provider_calls:providerCalls,effects:1,retry:retry.outcome,provider_duplicate_requests:2,provider_effects:1},authority_effect:'NONE',execution:'DISABLED',benefit:'UNKNOWN',live_provider:'NOT_TESTED',independent_review:'PENDING'},null,2));
}finally{await mf.dispose();await pm.dispose()}
