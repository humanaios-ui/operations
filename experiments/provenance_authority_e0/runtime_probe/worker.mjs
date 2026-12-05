// TEST ONLY: no deployment config. No real signer, authority, or provider.
import {evaluate,result} from './adapter.mjs';
export default {async fetch(request,env){
  if(env.FIXTURE_ONLY!=='E2_RUNTIME_PROBE'||!env.POLICY)return Response.json(result('HOLD','FIXTURE_CONFIG'));
  let now=env.FIXED_NOW;
  const services={
    now:()=>now,
    certs:async()=>Response.json({keys:[JSON.parse(env.FIXTURE_JWK)]}),
    policy:async(packet,request,trust)=>{
      const res=await env.POLICY.fetch('https://policy.invalid/verify',{method:'POST',headers:{'content-type':'application/json'},body:JSON.stringify({packet,request,trust})});
      if(!res.ok)return ['HOLD','POLICY_UNAVAILABLE'];
      const body=await res.json();
      now=body.next_now;
      return body.verdict;
    }
  };
  return Response.json(await evaluate(request,env,services));
}};
