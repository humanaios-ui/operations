// TEST ONLY. No deployment configuration, provider or real authority.
import {evaluate,result} from './clock-adapter.mjs';
import {check,validClock} from './clock-policy.mjs';
export default {async fetch(request,env){
 if(env.FIXTURE_ONLY!=='E31_CLOCK_PROBE'||!env.TEST_SYNC)return Response.json(result('HOLD','FIXTURE_CONFIG'));
 // Test harness supplies time only, not a policy verdict. This is not a live clock.
 let now,policy_verdict=null;
 try{const res=await env.TEST_SYNC.fetch('https://sync.invalid/before-auth',{method:'POST'});if(!res.ok)throw Error('clock');const body=await res.json();if(Object.keys(body).length!==1||!validClock(body.next_now))throw Error('clock');now=body.next_now}catch{return Response.json({...result('HOLD','CLOCK_INVALID'),policy_verdict})}
 const services={
  now:()=>now,
  certs:async()=>Response.json({keys:[JSON.parse(env.FIXTURE_JWK)]}),
  policy:async(packet,requested,trust,proofNow)=>{
   const verdict=await check(packet,requested,trust,proofNow);
   policy_verdict=verdict;
   // Test-only synchronization: no asset, grant, trust, decision or verdict is
   // sent to the host; the host cannot supply an eligibility decision.
   if(verdict[0]==='ELIGIBLE_SYNTHETIC_ONLY'){
    const res=await env.TEST_SYNC.fetch('https://sync.invalid/after-proof',{method:'POST'});
    if(!res.ok)return ['HOLD','TEST_SYNC_UNAVAILABLE'];
    const body=await res.json();
    if(Object.keys(body).length!==1||!validClock(body.next_now)||body.next_now<now)return ['HOLD','CLOCK_INVALID'];
    now=body.next_now;
   }
   return verdict;
  }
 };
 const out=await evaluate(request,env,services);
 return Response.json({...out,policy_verdict});
}};
