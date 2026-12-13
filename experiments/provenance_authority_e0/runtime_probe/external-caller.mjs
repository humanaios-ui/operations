// Test-only caller. The E3.2 local write becomes a handoff marker, NOT an external outcome.
import {evaluate,result} from './execution-adapter.mjs';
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
 if(env.FIXTURE_ONLY!=='E33_CALLER')return Response.json(result('HOLD','FIXTURE_CONFIG'));
 let now;
 async function tick(route){const res=await env.TEST_SYNC.fetch('https://sync.invalid/'+route,{method:'POST'});const b=await res.json();if(!res.ok||!validClock(b.next_now)||(now!==undefined&&b.next_now<now))throw Error('clock');now=b.next_now;return now}
 try{await tick('before-auth')}catch{return Response.json(result('HOLD','CLOCK_INVALID'))}
 const services={now:()=>now,certs:async()=>Response.json({keys:[JSON.parse(env.FIXTURE_JWK)]}),policy:async(p,r,t,at)=>check(p,r,t,at),beforeEffect:async()=>now};
 if(new URL(req.url).pathname==='/fixture/provenance')return Response.json(await evaluate(req,env,services));
 // Authenticate and establish local one-time handoff marker using exact E3.2.
 const copy=req.clone();
 const gate=await perform(req,env,services);
 if(gate.decision!=='SYNTHETIC_EFFECT_RECORDED')return Response.json({...gate,ack:'UNKNOWN',outcome:'UNKNOWN'});
 try{
 const body=await copy.json(); // only after the bounded E3.2 body check passed
 const row=await env.EVIDENCE.prepare('SELECT * FROM reservations WHERE id=?').bind(body.challenge_id).first();
 const j={id:row.id,binding:row.binding,principal:row.principal,generation:row.policy_generation,expires:Math.min(row.grant_expires,row.challenge_expires,row.token_expires)};
 if(!jobOK(j))throw Error('job');
 let ack=null,obs=null;
 try{const x=await env.PROVIDER.fetch('https://provider.invalid/submit',{method:'POST',body:JSON.stringify(j)});ack=await x.json()}catch{}
 // Separate read channel. Not the provider's acceptance message.
 try{const x=await env.OBSERVER.fetch('https://observer.invalid/read',{method:'POST',body:JSON.stringify(j)});obs=await x.json()}catch{}
 const t=await tick('after-observation');
 return Response.json({...result('HOLD','EXTERNAL_OUTCOME_EVALUATED'),...await classify(j,ack,obs,env.ACK_PUBLIC,env.OBS_PUBLIC,t)});
 }catch{return Response.json({...result('HOLD','EXTERNAL_OUTCOME_UNKNOWN'),ack:'UNKNOWN',outcome:'UNKNOWN'})}
}};
