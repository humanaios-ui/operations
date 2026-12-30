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
let db,initialNow=NOW,nextNow=NOW,beforeEffect=null;
function makeRuntime(unsafe){
 const entries=['execution-worker.mjs','execution-adapter.mjs','execution-effect.mjs','clock-policy.mjs','frozen-e1/review/worker.mjs','frozen-e1/release-desk/guide-agent.mjs'].map(f=>({type:'ESModule',path:path.join(here,f)}));
 return new Miniflare(convertV4MiniflareOptions({modules:entries,modulesRoot:here,compatibilityDate:'2026-11-23',bindings:{...cfg,FIXTURE_ONLY:unsafe?'E32_UNSAFE_BASELINE':'E32_SAFE',FIXTURE_JWK:JSON.stringify(jwk)},d1Databases:{EVIDENCE:'11111111-1111-4111-8111-111111111111'},d1Persist:false,serviceBindings:{TEST_SYNC:async req=>{
  assert.equal(req.method,'POST');assert.equal(await req.text(),'');const route=new URL(req.url).pathname;
  if(route==='/before-auth')return Response.json({next_now:initialNow});
  if(route==='/after-proof')return Response.json({next_now:initialNow});
  assert.equal(route,'/before-effect');if(beforeEffect)await beforeEffect();return Response.json({next_now:nextNow});
 }}}));
}
let mf=makeRuntime(true);
const baseline=[],corrected=[],races=[];
const auth=await identity(t1,cfg,async()=>Response.json({keys:[jwk]}),NOW);
assert.ok(auth);
const count=async table=>Number((await db.prepare('SELECT count(*) AS n FROM '+table).first()).n);
async function call(path,body,t=t1){
 const res=await mf.dispatchFetch('https://'+HOST+path,{method:'POST',body:JSON.stringify(body),headers:{'cf-access-jwt-assertion':t,origin:'https://'+HOST,'sec-fetch-site':'same-origin','content-type':'application/json'}});
 assert.equal(res.status,200);const out=await res.json();assert.equal(out.authority_effect,'NONE');assert.equal(out.execution,'DISABLED');assert.equal(out.accepted,false);assert.equal(out.dispatch,false);return out;
}
function fixtureSign(body,role){
 const seed=createHash('sha256').update('PUBLIC-TEST-ONLY:'+role).digest();
 const k=createPrivateKey({key:Buffer.concat([Buffer.from('302e020100300506032b657004220420','hex'),seed]),format:'der',type:'pkcs8'});
 return {body,signature:sign(null,Buffer.from(JSON.stringify(body,Object.keys(body).sort())),k).toString('hex')};
}
const utc=s=>new Date(s*1000).toISOString().replace('.000Z','Z');
const sort=x=>x&&typeof x==='object'&&!Array.isArray(x)?Object.fromEntries(Object.keys(x).sort().map(k=>[k,sort(x[k])])):x;
const brief=structuredClone(positive);
brief.packet.grant=fixtureSign({...brief.packet.grant.body,not_before:utc(NOW-10),expires:utc(NOW+3)},'artist');
brief.trust.challenge_response=fixtureSign({...brief.trust.challenge_response.body,grant_digest:sha(Buffer.from(JSON.stringify(sort(brief.packet.grant))))},'studio');
async function setup(c=positive,t=t1,reserve=true){
 await db.exec('DELETE FROM synthetic_effects;\nDELETE FROM reservations;\nDELETE FROM challenges;\nDELETE FROM policy;\nDELETE FROM config;');
 initialNow=NOW;nextNow=NOW;beforeEffect=null;
 const id=randomBytes(32).toString('hex'),binding=await bind(c.packet,c.request);
 await db.prepare('INSERT INTO config VALUES(1,?,?)').bind(auth.epoch,auth.fingerprint).run();
 await db.prepare('INSERT INTO policy VALUES(1,1,1,0,?)').bind(NOW+100).run();
 await db.prepare('INSERT INTO challenges VALUES(?,?,?,?,?,?,?,?,?)').bind(id,auth.principal,auth.epoch,auth.fingerprint,binding,1,NOW+60,Date.parse(c.packet.grant.body.expires)/1000,JSON.stringify(c.trust)).run();
 const body={challenge_id:id,packet:c.packet,request:c.request};
 if(reserve){const out=await call('/fixture/provenance',body,t);assert.equal(out.decision,'ELIGIBLE_SYNTHETIC_ONLY');assert.equal(await count('reservations'),1)}
 assert.equal(await count('synthetic_effects'),0);return body;
}
async function record(name,body,expected,n,t=t1,reason=null){
 const out=await call('/fixture/effect',body,t);
 assert.equal(out.decision,expected,name+' '+JSON.stringify(out));if(reason)assert.equal(out.reason,reason,name);assert.equal(await count('synthetic_effects'),n,name);
 corrected.push({name,decision:out.decision,reason:out.reason,effects:n});return out;
}
const mutations=[
 ['grant expires after reservation',brief,async()=>{initialNow=nextNow=NOW+3},'DENY','TIME'],
 ['revocation after reservation',positive,()=>db.exec('UPDATE policy SET revoked=1,generation=2'),'HOLD','EFFECT_NOT_ESTABLISHED'],
 ['policy freshness lost',positive,()=>db.exec('UPDATE policy SET current=0'),'HOLD','EFFECT_NOT_ESTABLISHED'],
 ['policy evidence expires',positive,async()=>{await db.exec('UPDATE policy SET fresh_until='+NOW)},'HOLD','EFFECT_NOT_ESTABLISHED'],
 ['config epoch changes',positive,()=>db.exec('UPDATE config SET epoch=2'),'HOLD','EFFECT_NOT_ESTABLISHED'],
 ['challenge expires',positive,async()=>{initialNow=nextNow=NOW+60},'HOLD','FRESHNESS_CHANGED'],
 ['trust record replaced',positive,()=>db.exec("UPDATE challenges SET trust='{}'"),'HOLD','EFFECT_NOT_ESTABLISHED'],
 ['signed expiry metadata inflated',brief,()=>db.exec('UPDATE challenges SET grant_expires='+(NOW+100)),'HOLD','EFFECT_NOT_ESTABLISHED'],
 ['policy revoked and restored with new generation',positive,()=>db.exec('UPDATE policy SET revoked=1,generation=2;\nUPDATE policy SET revoked=0,generation=3;'),'HOLD','EFFECT_NOT_ESTABLISHED']
];
try{
 await mf.ready;db=await mf.getD1Database('EVIDENCE');await db.exec(schema);
 for(const [name,c,mutate] of mutations){
  const body=await setup(c);await mutate();const out=await call('/fixture/effect',body);assert.equal(out.decision,'SYNTHETIC_EFFECT_RECORDED',name);assert.equal(await count('synthetic_effects'),1);baseline.push({name,decision:out.decision,effects:1});
 }
 {const body=await setup(positive,short);initialNow=nextNow=NOW+1;const out=await call('/fixture/effect',body,t1);assert.equal(out.decision,'SYNTHETIC_EFFECT_RECORDED');assert.equal(await count('synthetic_effects'),1);baseline.push({name:'original reservation JWT expired; renewed session',decision:out.decision,effects:1})}
 await mf.dispose();mf=makeRuntime(false);await mf.ready;db=await mf.getD1Database('EVIDENCE');await db.exec(schema);
 for(const [name,c,mutate,decision,reason] of mutations){const body=await setup(c);await mutate();await record(name,body,decision,0,t1,reason)}
 {const body=await setup(positive,short);initialNow=nextNow=NOW+1;await record('original reservation JWT expired; renewed session',body,'HOLD',0,t1,'FRESHNESS_CHANGED')}
 {const body=await setup();await record('valid reservation current signed permission',body,'SYNTHETIC_EFFECT_RECORDED',1,t1,'ATOMIC_LOCAL_EFFECT');await record('retry after effect acknowledgement discarded',body,'HOLD',1,t1,'EFFECT_NOT_ESTABLISHED')}
 {const body=await setup();await record('other authenticated principal',body,'DENY',0,t2,'PRINCIPAL_OR_EPOCH')}
 {const body=await setup();await record('same email different subject',body,'DENY',0,t3,'PRINCIPAL_OR_EPOCH')}
 {const body=await setup();await record('changed action',{...body,request:{...body.request,action:'ROBOTIC_APPLICATION'}},'DENY',0,t1,'BINDING')}
 {const body=await setup();await record('invalid signature token',body,'DENY',0,t1.split('.').slice(0,2).join('.')+'.AAAA','IDENTITY')}
 {const body=await setup(positive,t1,false);await record('no reservation',body,'HOLD',0,t1,'RESERVATION_UNKNOWN')}
 {const body=await setup(brief);nextNow=NOW+3;await record('grant expires after fresh proof',body,'HOLD',0,t1,'FRESHNESS_CHANGED')}
 {const body=await setup();beforeEffect=()=>db.exec('UPDATE policy SET revoked=1,generation=2');await record('revocation after fresh proof',body,'HOLD',0,t1,'EFFECT_NOT_ESTABLISHED')}
 {const body=await setup();beforeEffect=()=>db.exec('UPDATE config SET epoch=2');await record('config changed after fresh proof',body,'HOLD',0,t1,'EFFECT_NOT_ESTABLISHED')}
 {const body=await setup();beforeEffect=()=>db.exec("UPDATE reservations SET trust='{}'");await record('reservation snapshot changed after fresh proof',body,'HOLD',0,t1,'EFFECT_NOT_ESTABLISHED')}
 {const body=await setup();nextNow=NOW-1;await record('clock rollback after fresh proof',body,'HOLD',0,t1,'CLOCK_INVALID')}
 {const body=await setup();initialNow=NOW-1;nextNow=NOW-1;await record('clock before original reservation',body,'HOLD',0,t1,'CLOCK_INVALID')}
 {const body=await setup();initialNow=null;await record('missing execution clock',body,'HOLD',0,t1,'CLOCK_INVALID')}
 for(let i=0;i<10;i++){
  const body=await setup();let arrivals=0,release;const barrier=new Promise(r=>release=r);
  beforeEffect=async()=>{if(++arrivals===2)release();let timer;try{await Promise.race([barrier,new Promise((_,rej)=>{timer=setTimeout(()=>rej(Error('barrier timeout')),8000)})])}finally{clearTimeout(timer)}};
  const out=await Promise.all([call('/fixture/effect',body),call('/fixture/effect',body)]);assert.deepEqual(out.map(x=>x.decision).sort(),['HOLD','SYNTHETIC_EFFECT_RECORDED']);assert.equal(await count('synthetic_effects'),1);
  beforeEffect=null;const retry=await call('/fixture/effect',body);assert.equal(retry.decision,'HOLD');assert.equal(await count('synthetic_effects'),1);races.push({round:i+1,effects:1,retry:'HOLD'});
 }
 console.log(JSON.stringify({experiment:'PROVENANCE-AUTHORITY-E3.2-RESERVATION-TO-EFFECT',scope:'actual local workerd/Miniflare D1; synthetic internal effect only; unsafe comparison not existing production code',node:process.version,miniflare,workerd,baseline_false_effects:baseline.length,baseline,corrected_cases:corrected.length,corrected,concurrent:races,authority_effect:'NONE',execution:'DISABLED',external_dispatch:'NOT_TESTED',hosted_d1:'NOT_TESTED',clock:'SYNTHETIC',benefit:'UNKNOWN',independent_review:'PENDING'},null,2));
}finally{await mf.dispose()}
