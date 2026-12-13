// Test-only Worker, no deployment configuration or external dispatch.
import {evaluate,result} from './execution-adapter.mjs';
import {check,validClock} from './clock-policy.mjs';
import {perform} from './execution-effect.mjs';
export default {async fetch(req,env){
 if(!['E32_SAFE','E32_UNSAFE_BASELINE'].includes(env.FIXTURE_ONLY)||!env.TEST_SYNC)return Response.json(result('HOLD','FIXTURE_CONFIG'));
 let now;
 async function tick(route){const response=await env.TEST_SYNC.fetch('https://sync.invalid/'+route,{method:'POST'});if(!response.ok)throw Error('clock');const b=await response.json();if(Object.keys(b).length!==1||!validClock(b.next_now)||(now!==undefined&&b.next_now<now))throw Error('clock');now=b.next_now;return now}
 try{await tick('before-auth')}catch{return Response.json(result('HOLD','CLOCK_INVALID'))}
 const services={now:()=>now,certs:async()=>Response.json({keys:[JSON.parse(env.FIXTURE_JWK)]}),policy:async(packet,request,trust,at)=>{const v=await check(packet,request,trust,at);if(v[0]==='ELIGIBLE_SYNTHETIC_ONLY')await tick('after-proof');return v},beforeEffect:async()=>{try{return await tick('before-effect')}catch{return null}}};
 return Response.json(await (new URL(req.url).pathname==='/fixture/effect'?perform(req,env,services,{unsafeBaseline:env.FIXTURE_ONLY==='E32_UNSAFE_BASELINE'}):evaluate(req,env,services)));
}};
