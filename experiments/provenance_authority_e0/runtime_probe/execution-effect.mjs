// E3.2 synthetic internal action only. No external effect or real authorization.
import {HOST} from './frozen-e1/review/worker.mjs';
import {identity,bind,result} from './execution-adapter.mjs';
import {check,validClock,signedWindow} from './clock-policy.mjs';
const exact=(o,ks)=>o!==null&&typeof o==='object'&&!Array.isArray(o)&&Object.keys(o).length===ks.length&&ks.every(k=>Object.hasOwn(o,k));
// The effect IS this single atomic insert. No external dispatch follows it.
// Exact reservation snapshot + current challenge/config/policy + fresh signed
// bounds are all checked in the same write; the primary key consumes it once.
export const effectSQL=`INSERT INTO synthetic_effects(id,principal,binding,performed_at)
SELECT r.id,r.principal,r.binding,? FROM reservations r
JOIN challenges c ON c.id=r.id JOIN config f ON f.id=1 JOIN policy p ON p.id=1
WHERE r.id=? AND r.principal=? AND r.epoch=? AND r.fingerprint=? AND r.binding=?
AND r.policy_generation=? AND r.trust=? AND r.challenge_expires=? AND r.grant_expires=? AND r.grant_not_before=? AND r.reserved_at=? AND r.token_expires=?
AND c.principal=r.principal AND c.epoch=r.epoch AND c.fingerprint=r.fingerprint AND c.binding=r.binding
AND c.policy_generation=r.policy_generation AND c.trust=r.trust AND c.expires=r.challenge_expires AND c.grant_expires=r.grant_expires
AND f.epoch=r.epoch AND f.fingerprint=r.fingerprint AND p.generation=r.policy_generation
AND p.current=1 AND p.revoked=0 AND p.fresh_until>?
AND r.challenge_expires>? AND r.grant_expires>? AND r.grant_not_before<=? AND r.reserved_at<=? AND r.token_expires>? AND ?>?
ON CONFLICT(id) DO NOTHING`;
export async function perform(req,env,services,{unsafeBaseline=false}={}){
 try{
  const u=new URL(req.url);
  if(u.protocol!=='https:'||u.host!==HOST||u.search||u.pathname!=='/fixture/effect'||req.method!=='POST')return result('DENY','ROUTE');
  const authNow=services.now();if(!validClock(authNow))return result('HOLD','CLOCK_INVALID');
  const auth=await identity(req.headers.get('cf-access-jwt-assertion'),env,services.certs,authNow);if(!auth)return result('DENY','IDENTITY');
  if(req.headers.get('origin')!=='https://'+HOST||req.headers.get('sec-fetch-site')!=='same-origin'||req.headers.get('content-type')!=='application/json')return result('DENY','ORIGIN');
  if(!env.EVIDENCE)return result('HOLD','DB_UNAVAILABLE');
  const rd=req.body?.getReader();if(!rd)return result('DENY','BODY');let n=0,parts=[];try{while(true){const {value,done}=await rd.read();if(done)break;n+=value.byteLength;if(n>16384){await rd.cancel();return result('DENY','BODY_SIZE')}parts.push(value)}}finally{rd.releaseLock()}
  const all=new Uint8Array(n);let off=0;for(const part of parts){all.set(part,off);off+=part.length}
  let b;try{b=JSON.parse(new TextDecoder('utf-8',{fatal:true}).decode(all))}catch{return result('DENY','BODY')}
  if(!exact(b,['challenge_id','packet','request'])||typeof b.challenge_id!=='string'||!/^[a-f0-9]{64}$/.test(b.challenge_id)||!exact(b.packet,['bytes','digest','origin','grant'])||!exact(b.request,['asset_id','recipient','action','runtime']))return result('DENY','BODY');
  const db=env.EVIDENCE,r=await db.prepare('SELECT * FROM reservations WHERE id=?').bind(b.challenge_id).first();if(!r)return result('HOLD','RESERVATION_UNKNOWN');
  if(r.principal!==auth.principal||r.epoch!==auth.epoch||r.fingerprint!==auth.fingerprint)return result('DENY','PRINCIPAL_OR_EPOCH');
  const binding=await bind(b.packet,b.request);if(binding!==r.binding)return result('DENY','BINDING');
  // Deliberately unsafe comparison, not existing HumanAIOS behavior.
  if(unsafeBaseline){
   const x=await db.prepare('INSERT INTO synthetic_effects(id,principal,binding,performed_at) VALUES(?,?,?,?) ON CONFLICT(id) DO NOTHING').bind(r.id,r.principal,r.binding,authNow).run();
   return x.meta.changes===1?result('SYNTHETIC_EFFECT_RECORDED','UNSAFE_RESERVATION_ONLY'):result('HOLD','EFFECT_NOT_ESTABLISHED');
  }
  const proofNow=services.now();if(!validClock(proofNow)||proofNow<authNow||proofNow<r.reserved_at)return result('HOLD','CLOCK_INVALID');
  const [decision,reason]=await check(b.packet,b.request,JSON.parse(r.trust),proofNow);
  if(decision!=='ELIGIBLE_SYNTHETIC_ONLY')return result(decision,reason);
  const {notBefore,expires}=signedWindow(b.packet.grant);
  if(r.grant_not_before!==notBefore||r.grant_expires!==expires)return result('HOLD','SIGNED_WINDOW_MISMATCH');
  // Test seam only: allow host to change time/DB after native proof. No data
  // or decision sent. The final write is the simulated action itself.
  const now=await services.beforeEffect();
  if(!validClock(now)||now<proofNow)return result('HOLD','CLOCK_INVALID');
  if(now<notBefore||now>=expires||now>=auth.tokenExpires||now>=r.token_expires||now>=r.challenge_expires)return result('HOLD','FRESHNESS_CHANGED');
  const x=await db.prepare(effectSQL).bind(now,r.id,auth.principal,auth.epoch,auth.fingerprint,binding,r.policy_generation,r.trust,r.challenge_expires,expires,notBefore,r.reserved_at,r.token_expires,now,now,now,now,now,now,auth.tokenExpires,now).run();
  if(x?.meta?.changes!==1)return result('HOLD','EFFECT_NOT_ESTABLISHED');
  return result('SYNTHETIC_EFFECT_RECORDED','ATOMIC_LOCAL_EFFECT');
 }catch{return result('HOLD','VERIFICATION_UNAVAILABLE')}
}
