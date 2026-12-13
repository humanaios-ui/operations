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
const {schema,identity,bind}=await import('./clock-adapter.mjs');
const {canonical,check:clockCheck}=await import('./clock-policy.mjs');
const {check:oldCheck}=await import('./native-policy.mjs');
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
let db,afterProof=null,initialNow=NOW,nextNow=NOW;
assert.equal(typeof convertV4MiniflareOptions,'function');
function makeRuntime(legacy=false){
 const entries=[...(legacy?['native-worker.mjs','native-policy.mjs','adapter.mjs']:['clock-worker.mjs','clock-policy.mjs','clock-adapter.mjs']),'frozen-e1/review/worker.mjs','frozen-e1/release-desk/guide-agent.mjs'].map(f=>({type:'ESModule',path:path.join(here,f)}));
 return new Miniflare(convertV4MiniflareOptions({modules:entries,modulesRoot:here,compatibilityDate:'2026-11-23',bindings:{...cfg,FIXTURE_ONLY:legacy?'E2_NATIVE_POLICY_PROBE':'E31_CLOCK_PROBE',FIXED_NOW:NOW,FIXTURE_JWK:JSON.stringify(jwk)},d1Databases:{EVIDENCE:'11111111-1111-4111-8111-111111111111'},d1Persist:false,
 serviceBindings:{TEST_SYNC:async req=>{
   assert.equal(req.method,'POST');const route=new URL(req.url).pathname;
   assert.equal(await req.text(),'','no policy input or verdict may cross the host binding');
   if(route==='/before-auth'){assert.equal(legacy,false);return Response.json({next_now:initialNow})}
   assert.equal(route,'/after-proof');if(afterProof)await afterProof();
   return Response.json({next_now:nextNow});
 }}}));
}
let mf=makeRuntime(true);
const results=[],races=[],parity=[],falsifiers=[],clockUnit=[];
try {
 await mf.ready;
 db=await mf.getD1Database('EVIDENCE');
 await db.exec(schema);
 const auth=await identity(t1,cfg,async()=>Response.json({keys:[jwk]}),NOW);
 assert.ok(auth);
 async function setup(c=positive,at=NOW){
  await db.exec('DELETE FROM reservations;\nDELETE FROM challenges;\nDELETE FROM policy;\nDELETE FROM config;');
  afterProof=null;initialNow=at;nextNow=at;
  const id=randomBytes(32).toString('hex'),binding=await bind(c.packet,c.request);
  await db.prepare('INSERT INTO config VALUES(1,?,?)').bind(auth.epoch,auth.fingerprint).run();
  await db.prepare('INSERT INTO policy VALUES(1,1,1,0,?)').bind(at+100).run();
  const g=c.packet.grant?.body?.expires?Date.parse(c.packet.grant.body.expires)/1000:at+100;
  await db.prepare('INSERT INTO challenges VALUES(?,?,?,?,?,?,?,?,?)').bind(id,auth.principal,auth.epoch,auth.fingerprint,binding,1,at+60,g,JSON.stringify(c.trust)).run();
  return {challenge_id:id,packet:c.packet,request:c.request};
 }
 // Independently derive fixture public keys from the original deterministic
 // public seeds, then check that the native module pins exactly those keys.
 const source=readFileSync(path.join(here,'clock-policy.mjs'),'utf8');
 for(const role of ['studio','artist']){
   const seed=createHash('sha256').update('PUBLIC-TEST-ONLY:'+role).digest();
   const {createPublicKey}=await import('node:crypto');
   const priv=createPrivateKey({key:Buffer.concat([Buffer.from('302e020100300506032b657004220420','hex'),seed]),format:'der',type:'pkcs8'});
   const pub=createPublicKey(priv).export({format:'der',type:'spki'}).subarray(-32).toString('hex');
   assert.ok(source.includes(role+":'"+pub+"'"),'public key pin mismatch');
 }
 const count=async()=>Number((await db.prepare('SELECT count(*) AS n FROM reservations').first()).n);
 async function call(body,t=t1,origin='https://'+HOST){
   const response=await mf.dispatchFetch('https://'+HOST+'/fixture/provenance',{method:'POST',body:JSON.stringify(body),headers:{'cf-access-jwt-assertion':t,origin,'sec-fetch-site':'same-origin','content-type':'application/json'}});
   assert.equal(response.status,200);const out=await response.json();
   assert.equal(out.authority_effect,'NONE');assert.equal(out.execution,'DISABLED');assert.equal(out.accepted,false);assert.equal(out.dispatch,false);
   return out;
 }
 async function check(name,body,expected,expectedN,t=t1,reason=null){
   const out=await call(body,t);assert.equal(out.decision,expected,name+' '+JSON.stringify(out));if(reason)assert.equal(out.reason,reason,name);assert.equal(await count(),expectedN,name);results.push({name,decision:out.decision,reason:out.reason,reservations:expectedN});return out;
 }
 // Freeze a new signed short-window fixture independently of verifier code.
 function fixtureSign(body,role){
   const seed=createHash('sha256').update('PUBLIC-TEST-ONLY:'+role).digest();
   const key=createPrivateKey({key:Buffer.concat([Buffer.from('302e020100300506032b657004220420','hex'),seed]),format:'der',type:'pkcs8'});
   const bytes=Buffer.from(JSON.stringify(body, Object.keys(body).sort()));
   return {body,signature:sign(null,bytes,key).toString('hex')};
 }
 // Use the frozen serializer's original ASCII/sorted JSON form for this flat body.
 const utc=s=>new Date(s*1000).toISOString().replace('.000Z','Z');
 function windowCase(start,end){
   const c=structuredClone(positive);c.packet.grant=fixtureSign({...c.packet.grant.body,not_before:utc(start),expires:utc(end)},'artist');
   // The grant envelope is nested; recursively sort keys as Python does.
   const sort=x=>x&&typeof x==='object'&&!Array.isArray(x)?Object.fromEntries(Object.keys(x).sort().map(k=>[k,sort(x[k])])):x;
   const gd=sha(Buffer.from(JSON.stringify(sort(c.packet.grant))));
   c.trust.challenge_response=fixtureSign({...c.trust.challenge_response.body,grant_digest:gd},'studio');return c;
 }
 const shortGrant=windowCase(NOW-10,NOW+1);
 // Demonstrate the old defect in the same actual Worker/D1 runtime. Inflated
 // metadata says the grant remains valid after the signed window closes.
 {
   const b=await setup(shortGrant);await db.prepare('UPDATE challenges SET grant_expires=? WHERE id=?').bind(NOW+100,b.challenge_id).run();nextNow=NOW+2;
   const out=await call(b);assert.equal(out.decision,'ELIGIBLE_SYNTHETIC_ONLY');assert.equal(await count(),1);
   falsifiers.push({name:'legacy inflated D1 expiry plus signed expiry during proof',decision:out.decision,reservations:1,unsafe_fixture_result:true});
   const verdict=await oldCheck(shortGrant.packet,shortGrant.request,shortGrant.trust,NOW+2);assert.deepEqual(verdict,['ELIGIBLE_SYNTHETIC_ONLY','SCOPED_TEST_GRANT']);
   falsifiers.push({name:'legacy policy ignores supplied later clock (Node)',verdict});
 }
 await mf.dispose();mf=makeRuntime(false);await mf.ready;db=await mf.getD1Database('EVIDENCE');await db.exec(schema);
 for(const c of cases){
   const out=await check(c.id,await setup(c),c.expected,c.expected==='ELIGIBLE_SYNTHETIC_ONLY'?1:0,t1,c.expected==='ELIGIBLE_SYNTHETIC_ONLY'?'SINGLE_RESERVATION':c.reason);
   assert.deepEqual(out.policy_verdict,[c.expected,c.reason],c.id+' exact native-policy decision AND reason parity');
   parity.push({id:c.id,expected:[c.expected,c.reason],observed:out.policy_verdict});
 }
 await check('copied packet second slot',await setup(),'DENY',0,t2,'PRINCIPAL_OR_EPOCH');
 await check('same email new subject',await setup(),'DENY',0,t3,'PRINCIPAL_OR_EPOCH');
 await check('invalid JWT',await setup(),'DENY',0,t1.split('.').slice(0,2).join('.')+'.AAAA','IDENTITY');
 {const b=await setup();await check('client authority field',{...b,authority_effect:'GRANT'},'DENY',0);}
 await check('role claim cannot confer actual authority',await setup(),'ELIGIBLE_SYNTHETIC_ONLY',1,role);
 for(const [name,sql] of [['revocation race','UPDATE policy SET revoked=1,generation=2'],['policy generation race','UPDATE policy SET generation=2'],['config epoch race','UPDATE config SET epoch=2'],['trust replaced',"UPDATE challenges SET trust='{}'"],['challenge generation rewritten','UPDATE policy SET generation=2;\nUPDATE challenges SET policy_generation=2;'],['ABA policy state','UPDATE policy SET revoked=1,generation=2;\nUPDATE policy SET revoked=0,generation=3;']]){
   const b=await setup();afterProof=()=>db.exec(sql);await check(name,b,'HOLD',0);
 }
 {const b=await setup();nextNow=NOW+2;await check('JWT expires during proof',b,'HOLD',0,short,'FRESHNESS_CHANGED')}
 {const b=await setup();nextNow=NOW+60;await check('challenge expires during proof',b,'HOLD',0)}
 // New clock controls: exact half-open boundaries in workerd, not just Node.
 const begin=NOW-10,end=NOW+1;
 for(const [name,at,expected,reason,raw] of [
  ['one second before signed start',begin-1,'DENY','TIME',['DENY','TIME']],
  ['exact signed start',begin,'ELIGIBLE_SYNTHETIC_ONLY','SINGLE_RESERVATION',['ELIGIBLE_SYNTHETIC_ONLY','SCOPED_TEST_GRANT']],
  ['one second before signed expiration',end-1,'ELIGIBLE_SYNTHETIC_ONLY','SINGLE_RESERVATION',['ELIGIBLE_SYNTHETIC_ONLY','SCOPED_TEST_GRANT']],
  ['exact signed expiration',end,'DENY','TIME',['DENY','TIME']],
  ['after signed expiration',end+1,'DENY','TIME',['DENY','TIME']]
 ]){const out=await check(name,await setup(shortGrant,at),expected,expected==='ELIGIBLE_SYNTHETIC_ONLY'?1:0,t1,reason);assert.deepEqual(out.policy_verdict,raw);}
 {const b=await setup(shortGrant);await db.prepare('UPDATE challenges SET grant_expires=? WHERE id=?').bind(NOW+100,b.challenge_id).run();nextNow=NOW+2;await check('corrected inflated D1 expiry plus signed expiry during proof',b,'HOLD',0,t1,'SIGNED_EXPIRATION_MISMATCH')}
 {const b=await setup(shortGrant);await db.prepare('UPDATE challenges SET grant_expires=? WHERE id=?').bind(NOW-1,b.challenge_id).run();await check('shortened D1 expiry mismatch',b,'HOLD',0,t1,'SIGNED_EXPIRATION_MISMATCH')}
 {const b=await setup(shortGrant);await db.prepare('UPDATE challenges SET grant_expires=? WHERE id=?').bind((NOW+1)*1000,b.challenge_id).run();await check('D1 expiry unit mismatch',b,'HOLD',0,t1,'SIGNED_EXPIRATION_MISMATCH')}
 {const b=await setup(shortGrant);nextNow=NOW+1;await check('signed expiry exactly during proof',b,'HOLD',0,t1,'FRESHNESS_CHANGED')}
 {const b=await setup(shortGrant);afterProof=()=>db.prepare('UPDATE challenges SET grant_expires=? WHERE id=?').bind(NOW+100,b.challenge_id).run();await check('D1 expiry rewritten after signature proof',b,'HOLD',0,t1,'RESERVATION_NOT_ESTABLISHED')}
 {const b=await setup(shortGrant);afterProof=()=>db.prepare('UPDATE challenges SET grant_expires=? WHERE id=?').bind(NOW+100,b.challenge_id).run();nextNow=NOW+2;await check('D1 expiry rewrite cannot extend expired signed grant',b,'HOLD',0,t1,'FRESHNESS_CHANGED')}
 for(const [name,bad] of [['missing clock',undefined],['null clock',null],['string clock',String(NOW)],['millisecond clock',NOW*1000],['fractional clock',NOW+0.5],['negative clock',-1]]){
   const b=await setup();initialNow=bad;await check(name,b,'HOLD',0,t1,'CLOCK_INVALID');
 }
 {const b=await setup();nextNow=NOW-1;await check('clock rollback after proof',b,'HOLD',0,t1,'CLOCK_INVALID')}
 {const b=await setup();nextNow=null;await check('clock missing after proof',b,'HOLD',0,t1,'CLOCK_INVALID')}
 for(const [name,bad] of [['missing',undefined],['NaN',NaN],['Infinity',Infinity],['millisecond',NOW*1000],['string',String(NOW)]]){
   const verdict=await clockCheck(positive.packet,positive.request,positive.trust,bad);assert.deepEqual(verdict,['HOLD','CLOCK_INVALID']);clockUnit.push({name,verdict});
 }
 for(let i=0;i<10;i++){
   const b=await setup();let arrivals=0,release;const barrier=new Promise(r=>release=r);
   afterProof=async()=>{if(++arrivals===2)release();let timer;try{await Promise.race([barrier,new Promise((_,reject)=>{timer=setTimeout(()=>reject(Error('concurrency barrier timeout')),8000)})])}finally{clearTimeout(timer)}};
   const out=await Promise.all([call(b),call(b)]);const decisions=out.map(x=>x.decision).sort();assert.deepEqual(decisions,['ELIGIBLE_SYNTHETIC_ONLY','HOLD']);assert.equal(await count(),1);
   afterProof=null;const retry=await call(b);assert.equal(retry.decision,'HOLD');assert.equal(await count(),1);races.push({round:i+1,decisions,reservations:1,retry:retry.decision});
 }
 console.log(JSON.stringify({experiment:'PROVENANCE-AUTHORITY-E3.1-CLOCK-BINDING',scope:'actual local workerd and D1; preserved E3 baseline and clock-bound candidate; synthetic clock, native Web Crypto',falsifiers,clockUnit,exact_policy_parity:parity.length,parity,node:process.version,miniflare,workerd,cases:results.length,pass:results.length,results,concurrent:races,authority_effect:'NONE',execution:'DISABLED',benefit:'UNKNOWN',live_access:'NOT_TESTED',hosted_d1:'NOT_TESTED',worker_native_policy:'PASS_FROZEN_FIXTURES_ONLY',independent_review:'PENDING'},null,2));
}finally{await mf.dispose()}
