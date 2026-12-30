// Synthetic fixture, never a deployment entrypoint. No real authority.
import {verify,HOST} from './frozen-e1/review/worker.mjs';
import {validClock,signedWindow} from './clock-policy.mjs';
const enc=new TextEncoder();
const canon=x=>JSON.stringify(x,(_k,v)=>v&&typeof v==='object'&&!Array.isArray(v)?Object.fromEntries(Object.keys(v).sort().map(k=>[k,v[k]])):v);
export async function hash(x){return Array.from(new Uint8Array(await crypto.subtle.digest('SHA-256',enc.encode(canon(x)))),b=>b.toString(16).padStart(2,'0')).join('')}
export const schema=`CREATE TABLE config (id INTEGER PRIMARY KEY CHECK(id=1), epoch INTEGER NOT NULL, fingerprint TEXT NOT NULL);
CREATE TABLE policy (id INTEGER PRIMARY KEY CHECK(id=1), generation INTEGER NOT NULL, current INTEGER NOT NULL CHECK(current IN(0,1)), revoked INTEGER NOT NULL CHECK(revoked IN(0,1)), fresh_until INTEGER NOT NULL);
CREATE TABLE challenges (id TEXT PRIMARY KEY, principal TEXT NOT NULL, epoch INTEGER NOT NULL, fingerprint TEXT NOT NULL, binding TEXT NOT NULL, policy_generation INTEGER NOT NULL, expires INTEGER NOT NULL, grant_expires INTEGER NOT NULL, trust TEXT NOT NULL);
CREATE TABLE reservations (id TEXT PRIMARY KEY, principal TEXT NOT NULL, epoch INTEGER NOT NULL, binding TEXT NOT NULL, policy_generation INTEGER NOT NULL, fingerprint TEXT NOT NULL, trust TEXT NOT NULL, challenge_expires INTEGER NOT NULL, grant_expires INTEGER NOT NULL, grant_not_before INTEGER NOT NULL, reserved_at INTEGER NOT NULL, token_expires INTEGER NOT NULL, FOREIGN KEY(id) REFERENCES challenges(id));
CREATE TABLE synthetic_effects (id TEXT PRIMARY KEY, principal TEXT NOT NULL, binding TEXT NOT NULL, performed_at INTEGER NOT NULL, FOREIGN KEY(id) REFERENCES reservations(id));`;
// A single conditional insert, not read/check/insert in separate writes. All current
// authorization-context predicates are checked in the same statement as uniqueness.
export const reserveSQL=`INSERT INTO reservations(id,principal,epoch,binding,policy_generation,fingerprint,trust,challenge_expires,grant_expires,grant_not_before,reserved_at,token_expires)
SELECT c.id,c.principal,c.epoch,c.binding,p.generation,c.fingerprint,c.trust,c.expires,c.grant_expires,?,?,? FROM challenges c JOIN config f ON f.id=1 JOIN policy p ON p.id=1
WHERE c.id=? AND c.principal=? AND c.epoch=? AND c.fingerprint=? AND c.binding=?
AND f.epoch=c.epoch AND f.fingerprint=c.fingerprint AND p.generation=c.policy_generation
AND c.policy_generation=? AND c.trust=? AND c.expires=? AND c.grant_expires=?
AND p.current=1 AND p.revoked=0 AND p.fresh_until>? AND c.expires>? AND c.grant_expires>? AND ?>? AND ?>? AND ?<=?
ON CONFLICT(id) DO NOTHING`;
export const result=(decision,reason)=>({decision,reason,authority_effect:'NONE',execution:'DISABLED',accepted:false,dispatch:false,benefit:'UNKNOWN'});
const exact=(o,ks)=>o!==null&&typeof o==='object'&&!Array.isArray(o)&&Object.keys(o).length===ks.length&&ks.every(k=>Object.hasOwn(o,k));
export async function identity(token,env,fetcher,now){
 // Freeze the exact config used for verify; token is immutable. Decode claims only
 // AFTER actual Worker signature/issuer/audience verification of that same token.
 const cfg=Object.freeze({REVIEW_MODE:env.REVIEW_MODE,ACCESS_ISSUER:env.ACCESS_ISSUER,ACCESS_AUD:env.ACCESS_AUD,REVIEW_EMAILS:env.REVIEW_EMAILS});
 const epoch=env.EPOCH;if(!Number.isSafeInteger(epoch)||epoch<1)return null;
 const slot=await verify(token,cfg,fetcher,now);if(!slot)return null;
 const s=token.split('.')[1];const claims=JSON.parse(new TextDecoder('utf-8',{fatal:true}).decode(Uint8Array.from(atob(s.replace(/-/g,'+').replace(/_/g,'/')+'='.repeat((4-s.length%4)%4)),c=>c.charCodeAt(0))));
 const fingerprint=await hash(cfg);const principal=await hash({iss:claims.iss,aud:cfg.ACCESS_AUD,sub:claims.sub,email:claims.email.toLowerCase(),slot});return {principal,epoch,fingerprint,tokenExpires:claims.exp};
}
export async function bind(packet,request){return hash({packet,request})}
export async function evaluate(req,env,services){
 try{
  const url=new URL(req.url);if(url.protocol!=='https:'||url.host!==HOST||url.pathname!=='/fixture/provenance'||url.search||req.method!=='POST')return result('DENY','ROUTE');
  const authNow=services.now();if(!validClock(authNow))return result('HOLD','CLOCK_INVALID');
  const token=req.headers.get('cf-access-jwt-assertion');const auth=await identity(token,env,services.certs,authNow);if(!auth)return result('DENY','IDENTITY');
  if(req.headers.get('origin')!=='https://'+HOST||req.headers.get('sec-fetch-site')!=='same-origin'||req.headers.get('content-type')!=='application/json')return result('DENY','ORIGIN');
  if(!env.EVIDENCE)return result('HOLD','DB_UNAVAILABLE');
  const rd=req.body?.getReader();if(!rd)return result('DENY','BODY');let size=0,chunks=[];try{while(true){const {value,done}=await rd.read();if(done)break;size+=value.byteLength;if(size>16384){await rd.cancel();return result('DENY','BODY_SIZE')}chunks.push(value)}}finally{rd.releaseLock()};const all=new Uint8Array(size);let offset=0;for(const c of chunks){all.set(c,offset);offset+=c.length};
  let body;try{body=JSON.parse(new TextDecoder('utf-8',{fatal:true}).decode(all))}catch{return result('DENY','BODY')}
  if(!exact(body,['challenge_id','packet','request'])||typeof body.challenge_id!=='string'||!/^[a-f0-9]{64}$/.test(body.challenge_id)||!exact(body.packet,['bytes','digest','origin','grant'])||!exact(body.request,['asset_id','recipient','action','runtime']))return result('DENY','BODY');
  const db=env.EVIDENCE,row=await db.prepare('SELECT * FROM challenges WHERE id=?').bind(body.challenge_id).first();if(!row)return result('HOLD','CHALLENGE_UNKNOWN');
  if(row.principal!==auth.principal||row.epoch!==auth.epoch||row.fingerprint!==auth.fingerprint)return result('DENY','PRINCIPAL_OR_EPOCH');
  const binding=await bind(body.packet,body.request);if(binding!==row.binding)return result('DENY','BINDING');
  const proofNow=services.now();if(!validClock(proofNow)||proofNow<authNow)return result('HOLD','CLOCK_INVALID');
  if(row.expires<=proofNow)return result('DENY','CHALLENGE_EXPIRED');
  const [decision,reason]=await services.policy(body.packet,body.request,JSON.parse(row.trust),proofNow);if(decision!=='ELIGIBLE_SYNTHETIC_ONLY')return result(decision,reason);
  // Only after verified signature/scope: derive both window bounds from signed bytes.
  const {notBefore,expires}=signedWindow(body.packet.grant);
  if(!Number.isSafeInteger(row.grant_expires)||row.grant_expires!==expires)return result('HOLD','SIGNED_EXPIRATION_MISMATCH');
  const now=services.now();if(!validClock(now)||now<proofNow)return result('HOLD','CLOCK_INVALID');
  if(notBefore>now||now>=expires||auth.tokenExpires<=now)return result('HOLD','FRESHNESS_CHANGED');
  // Exact signed expiration is used as the row equality predicate AND the
  // independent upper bound; a later row rewrite cannot extend the grant.
  const r=await db.prepare(reserveSQL).bind(notBefore,now,auth.tokenExpires,row.id,auth.principal,auth.epoch,auth.fingerprint,binding,row.policy_generation,row.trust,row.expires,expires,now,now,now,auth.tokenExpires,now,expires,now,notBefore,now).run();
  // A zero-row conditional write is deliberately undifferentiated (stale policy,
  // consumed nonce, revoked grant, expiry, epoch drift); never auto retry.
  if(r?.meta?.changes!==1)return result('HOLD','RESERVATION_NOT_ESTABLISHED');
  return result('ELIGIBLE_SYNTHETIC_ONLY','SINGLE_RESERVATION');
 }catch{return result('HOLD','VERIFICATION_UNAVAILABLE')}
}
