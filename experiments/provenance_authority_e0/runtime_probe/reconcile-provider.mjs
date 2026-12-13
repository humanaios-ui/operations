// Separate local workerd instance and D1 ledger. Test-only.
import {jobOK,same,validTime,signEnvelope} from './external-protocol.mjs';
export default {async fetch(req,env){
 try{
 if(env.FIXTURE_ONLY!=='E34_PROVIDER'||req.method!=='POST'||!['/submit','/seal'].includes(new URL(req.url).pathname))return new Response(null,{status:403});
 const j=await req.json();if(!jobOK(j))return new Response(null,{status:400});
 const ctl=await (await env.TEST_CONTROL.fetch('https://control.invalid/at-effect',{method:'POST'})).json();
 const at=ctl.now;if(!validTime(at))return new Response(null,{status:503});
 // Explicit fixture-only operator closure, NOT an automatic recovery action.
 if(new URL(req.url).pathname==='/seal'){
  const x=await env.STORE.prepare(`INSERT INTO fences(id,binding,principal,generation,expires,sealed_at)
  SELECT id,binding,principal,generation,expires,? FROM authority
  WHERE id=? AND binding=? AND principal=? AND generation=? AND expires=?
  AND NOT EXISTS(SELECT 1 FROM effects WHERE id=?) ON CONFLICT(id) DO NOTHING`).bind(at,j.id,j.binding,j.principal,j.generation,j.expires,j.id).run();
  return Response.json({sealed:x.meta.changes===1});
 }
 let status='ACCEPTED',mode=ctl.mode;
 if(!['safe','lost','lost-before-effect','queue','drop','claim-only','forged-ack','wrong-ack'].includes(mode))return new Response(null,{status:400});
 if(mode==='lost-before-effect')return new Response(null,{status:503});
 // ACCEPTED can mean queued, not completed. The mock may drop work.
 if(mode==='queue'||mode==='drop'||mode==='claim-only'){}
 else{
  const sql=`INSERT INTO effects(id,binding,principal,generation,expires,performed_at)
     SELECT id,binding,principal,generation,expires,? FROM authority
     WHERE id=? AND binding=? AND principal=? AND generation=? AND expires=?
     AND current=1 AND revoked=0 AND expires>? AND NOT EXISTS(SELECT 1 FROM fences WHERE id=?) ON CONFLICT(id) DO NOTHING`;
  const q=env.STORE.prepare(sql).bind(at,j.id,j.binding,j.principal,j.generation,j.expires,at,j.id);
  const r=await q.run();
  if(r.meta.changes===1)status='COMPLETED';
  else {const prev=await env.STORE.prepare('SELECT * FROM effects WHERE id=?').bind(j.id).first();status=prev&&same(prev,j)?'COMPLETED':'REJECTED'}
 }
 if(mode==='claim-only')status='COMPLETED';
 if(mode==='lost')return new Response(null,{status:503}); // effect may already exist
 let ack=await signEnvelope({...j,status,issuer:'fixture-provider'},env.ACK_PRIVATE);
 if(mode==='forged-ack')ack.signature='0'.repeat(128);
 if(mode==='wrong-ack')ack=await signEnvelope({...j,binding:'0'.repeat(64),status,issuer:'fixture-provider'},env.ACK_PRIVATE);
 return Response.json(ack,{status:status==='REJECTED'?409:status==='ACCEPTED'?202:200});
 }catch{return new Response(null,{status:503})}
}};
