// TEST ONLY. No deployment configuration, provider or real authority.
import {evaluate,result} from './adapter.mjs';
import {check} from './native-policy.mjs';
export default {async fetch(request,env){
 if(env.FIXTURE_ONLY!=='E2_NATIVE_POLICY_PROBE'||!env.TEST_SYNC)return Response.json(result('HOLD','FIXTURE_CONFIG'));
 let now=env.FIXED_NOW,policy_verdict=null;
 const services={
  now:()=>now,
  certs:async()=>Response.json({keys:[JSON.parse(env.FIXTURE_JWK)]}),
  policy:async(packet,requested,trust)=>{
   const verdict=await check(packet,requested,trust);
   policy_verdict=verdict;
   // Test-only synchronization: no asset, grant, trust, decision or verdict is
   // sent to the host; the host cannot supply an eligibility decision.
   if(verdict[0]==='ELIGIBLE_SYNTHETIC_ONLY'){
    const res=await env.TEST_SYNC.fetch('https://sync.invalid/after-proof',{method:'POST'});
    if(!res.ok)return ['HOLD','TEST_SYNC_UNAVAILABLE'];
    const body=await res.json();
    if(Object.keys(body).length!==1||!Number.isSafeInteger(body.next_now)||body.next_now<now)return ['HOLD','TEST_CLOCK_INVALID'];
    now=body.next_now;
   }
   return verdict;
  }
 };
 const out=await evaluate(request,env,services);
 return Response.json({...out,policy_verdict});
}};
