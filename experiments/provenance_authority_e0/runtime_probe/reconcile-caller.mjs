// Test-only caller. The E3.2 local write becomes a handoff marker, NOT an external outcome.
import {evaluate,result,identity,bind} from './execution-adapter.mjs';
import {HOST} from './frozen-e1/review/worker.mjs';
import {validate,disposition} from './reconcile-protocol.mjs';
import {perform} from './execution-effect.mjs';
import {check,validClock} from './clock-policy.mjs';
import {jobKeys,jobOK,same,validTime,verifyEnvelope} from './external-protocol.mjs';
const ackKeys=[...jobKeys,'issuer','status'];
const observationKeys=[...jobKeys,'issuer','performed_at','observed_at'];
export async function classify(j,ack,obs,ackKey,obsKey,now){
 const a=await verifyEnvelope(ack,ackKey,ackKeys)&&same(ack.body,j)&&ack.body.issuer==='fixture-provider'&&['ACCEPTED','COMPLETED','REJECTED'].includes(ack.body.status)?ack.body.status:'UNKNOWN';
 const valid=await verifyEnvelope(obs,obsKey,observationKeys)&&same(obs.body,j)&&obs.body.issuer==='fixture-observer'&&validTime(obs.body.performed_at)&&validTime(obs.body.observed_at)&&obs.body.performed_at<=obs.body.observed_at&&obs.body.observed_at<=now;
 // Outcome and authorization are separate. Late effects are evidence of a
 // failure, not a successful authorized action.
 const outcome=valid?'OBSERVED_EFFECT':'UNKNOWN';
 const timing=valid?(obs.body.performed_at<j.expires?'WITHIN_EFFECTIVE_DEADLINE':'AFTER_EFFECTIVE_DEADLINE'):'UNKNOWN';
 return {ack:a,outcome,timing,benefit:'UNKNOWN'};
}
export default {async fetch(req,env){
 if(env.FIXTURE_ONLY!=='E34_CALLER')return Response.json(result('HOLD','FIXTURE_CONFIG'));
 let now;
 async function tick(route){const res=await env.TEST_SYNC.fetch('https://sync.invalid/'+route,{method:'POST'});const b=await res.json();if(!res.ok||!validClock(b.next_now)||(now!==undefined&&b.next_now<now))throw Error('clock');now=b.next_now;return now}
 try{await tick('before-auth')}catch{return Response.json(result('HOLD','CLOCK_INVALID'))}
 const services={now:()=>now,certs:async()=>Response.json({keys:[JSON.parse(env.FIXTURE_JWK)]}),policy:async(p,r,t,at)=>check(p,r,t,at),beforeEffect:async()=>now};
 if(new URL(req.url).pathname==='/fixture/provenance')return Response.json(await evaluate(req,env,services));
 if(new URL(req.url).pathname==='/fixture/reconcile'){
  const answer=(state,reason)=>Response.json({...result('HOLD',reason),reconciliation:state,resubmit:false,replacement_requires_fresh_authority:true});
  try{
   const u=new URL(req.url);if(u.protocol!=='https:'||u.host!==HOST||u.search||req.method!=='POST'||req.headers.get('origin')!=='https://'+HOST||req.headers.get('sec-fetch-site')!=='same-origin'||req.headers.get('content-type')!=='application/json')return answer('UNKNOWN_HOLD','ROUTE');
   const auth=await identity(req.headers.get('cf-access-jwt-assertion'),env,services.certs,now);if(!auth)return answer('UNKNOWN_HOLD','IDENTITY');
   const reader=req.body?.getReader();if(!reader)return answer('UNKNOWN_HOLD','BODY');let n=0,parts=[];try{while(true){const {value,done}=await reader.read();if(done)break;n+=value.byteLength;if(n>256){await reader.cancel();return answer('UNKNOWN_HOLD','BODY_SIZE')}parts.push(value)}}finally{reader.releaseLock()}
   const arr=new Uint8Array(n);let off=0;for(const v of parts){arr.set(v,off);off+=v.length}
   const b=JSON.parse(new TextDecoder('utf-8',{fatal:true}).decode(arr));
   if(!b||Object.keys(b).length!==1||typeof b.id!=='string'||!/^[0-9a-f]{64}$/.test(b.id))return answer('UNKNOWN_HOLD','BODY');
   const db=env.EVIDENCE,h=await db.prepare('SELECT * FROM handoffs WHERE id=?').bind(b.id).first();
   if(!h)return answer('UNKNOWN_HOLD','HANDOFF_UNKNOWN');
   const j=JSON.parse(h.job);if(!jobOK(j)||j.id!==b.id||j.principal!==auth.principal)return answer('UNKNOWN_HOLD','PRINCIPAL_OR_BINDING');
   const nonce=Array.from(crypto.getRandomValues(new Uint8Array(32)),v=>v.toString(16).padStart(2,'0')).join('');
   let envelope=null;try{const x=await env.RECONCILE_OBSERVER.fetch('https://observer.invalid/status',{method:'POST',body:JSON.stringify({job:j,nonce})});if(x.ok)envelope=await x.json()}catch{}
   const at=await tick('after-observation');
   const v=await validate(j,envelope,env.OBS_PUBLIC,nonce,h.started_at,at);
   if(v)await db.prepare('INSERT INTO observations(id,nonce,state,event_at,receipt) VALUES(?,?,?,?,?)').bind(j.id,nonce,v.state,v.event_at,JSON.stringify(envelope)).run();
   const rows=(await db.prepare('SELECT state,event_at FROM observations WHERE id=? ORDER BY seq').bind(j.id).all()).results;
   // Historical verified facts remain; invalid/absent evidence does not erase them.
   return answer(disposition(rows),v?'EVIDENCE_RECORDED':'NO_NEW_VERIFIED_EVIDENCE');
  }catch{return answer('UNKNOWN_HOLD','RECONCILIATION_UNAVAILABLE')}
 }
 // Authenticate and establish local one-time handoff marker using exact E3.2.
 const copy=req.clone();
 const gate=await perform(req,env,services);
 if(gate.decision!=='SYNTHETIC_EFFECT_RECORDED')return Response.json({...gate,ack:'UNKNOWN',outcome:'UNKNOWN'});
 try{
 const body=await copy.json(); // only after the bounded E3.2 body check passed
 const row=await env.EVIDENCE.prepare('SELECT * FROM reservations WHERE id=?').bind(body.challenge_id).first();
 const j={id:row.id,binding:row.binding,principal:row.principal,generation:row.policy_generation,expires:Math.min(row.grant_expires,row.challenge_expires,row.token_expires)};
 if(!jobOK(j))throw Error('job');
 // Durable handoff intent before the service call. A crash before this insert
 // leaves the existing marker ambiguous and never permits an automatic retry.
 const h=await env.EVIDENCE.prepare('INSERT INTO handoffs(id,job,started_at) VALUES(?,?,?) ON CONFLICT(id) DO NOTHING').bind(j.id,JSON.stringify(j),now).run();if(h.meta.changes!==1)throw Error('journal');
 let ack=null,obs=null;
 try{const x=await env.PROVIDER.fetch('https://provider.invalid/submit',{method:'POST',body:JSON.stringify(j)});ack=await x.json()}catch{}
 // Separate read channel. Not the provider's acceptance message.
 try{const x=await env.OBSERVER.fetch('https://observer.invalid/read',{method:'POST',body:JSON.stringify(j)});obs=await x.json()}catch{}
 const t=await tick('after-observation');
 return Response.json({...result('HOLD','EXTERNAL_OUTCOME_EVALUATED'),...await classify(j,ack,obs,env.ACK_PUBLIC,env.OBS_PUBLIC,t)});
 }catch{return Response.json({...result('HOLD','EXTERNAL_OUTCOME_UNKNOWN'),ack:'UNKNOWN',outcome:'UNKNOWN'})}
}};
