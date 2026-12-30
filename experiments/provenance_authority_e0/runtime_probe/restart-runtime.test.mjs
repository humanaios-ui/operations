// Linux CI only: isolated process groups and disk-backed local D1. No runtime dependencies added.
import assert from 'node:assert/strict';
import {fork,execFileSync} from 'node:child_process';
import {mkdtempSync,rmSync,mkdirSync,readFileSync} from 'node:fs';
import {tmpdir} from 'node:os';
import path from 'node:path';
import {fileURLToPath} from 'node:url';
import {createHash} from 'node:crypto';
assert.equal(process.platform,'linux');
const here=path.dirname(fileURLToPath(import.meta.url)),deps=path.resolve(process.argv[2]||'runtime-deps');
const root=mkdtempSync(path.join(tmpdir(),'e34-restart-'));
const rows=[];
const blob=b=>createHash('sha1').update('blob '+b.length+'\0').update(b).digest('hex');
// Source pin check against the reviewed E3.4 revision.
for(const [name,sha] of [['reconcile-caller.mjs','04bb876dc9323139c7d0a8d91a286df7f4f17428'],['reconcile-provider.mjs','ce5728d73ff616761560ebc4f5427cfe3f9bc652'],['reconcile-runtime.test.mjs','a6f13cf68d9469e1bfd891aa249a79e54c8bdb02']])assert.equal(blob(readFileSync(path.join(here,name))),sha);
const digest=x=>createHash('sha256').update(JSON.stringify(x)).digest('hex');
async function stage(dir,phase,scenario){
 const c=fork(path.join(here,'restart-child.mjs'),[deps,dir,phase,scenario],{detached:true,stdio:['ignore','inherit','inherit','ipc']});
 const pid=c.pid;let checkpoint,readback,result,requestedKill=false;
 function kill(){try{process.kill(-pid,'SIGKILL')}catch(e){if(e.code!=='ESRCH')throw e}}
 const exit=await new Promise((resolve,reject)=>{
  const timer=setTimeout(()=>{kill();reject(Error('stage timeout '+scenario+' '+phase))},90000);
  c.on('message',m=>{
   if(m.kind==='checkpoint'){assert.equal(phase,'start');assert.equal(m.pid,pid);checkpoint=m;requestedKill=true;kill()}
   if(m.kind==='readback')readback=m;
   if(m.kind==='result')result=m;
  });
  c.on('error',e=>{clearTimeout(timer);kill();reject(e)});
  c.on('exit',(code,signal)=>{clearTimeout(timer);resolve({code,signal})});
 });
 if(phase==='start'){
  assert.ok(checkpoint&&requestedKill);assert.equal(exit.signal,'SIGKILL');
  // Confirm no live process remains in the killed process group before reopen.
  // Zombie descendants may await reaping; they cannot write to storage.
  const ps=execFileSync('ps',['-eo','pgid=,stat='],{encoding:'utf8'});
  const live=ps.trim().split('\n').map(l=>l.trim().split(/\s+/)).filter(([group,stat])=>Number(group)===pid&&!stat.startsWith('Z'));
  assert.equal(live.length,0,'live process in killed group');
  return {pid,...checkpoint,exit};
 }
 assert.equal(exit.code,0);assert.ok(readback&&result);return {pid,readback,result,exit};
}
try{
 for(const scenario of ['before-provider','after-commit','observed','sealed','conflict','marker-gap']){
  const dir=path.join(root,scenario);mkdirSync(dir,{mode:0o700});
  const a=await stage(dir,'start',scenario),b=await stage(dir,'recover',scenario);
  assert.notEqual(a.pid,b.pid);
  assert.deepEqual(b.readback.snapshot,a.snapshot,scenario+' durable D1 readback mismatch');
  const m=a.snapshot['caller:synthetic_effects'].length,h=a.snapshot['caller:handoffs'].length;
  assert.equal(m,1);assert.equal(h,scenario==='marker-gap'?0:1);
  assert.equal(a.snapshot['provider:effects'].length,['after-commit','observed','conflict'].includes(scenario)?1:0);
  assert.equal(a.snapshot['provider:fences'].length,scenario==='sealed'?1:0);
  assert.equal(b.result.automatic_submissions,0);
  rows.push({scenario,checkpoint:a.label,terminated_signal:a.exit.signal,distinct_restart_process:true,pre_post_exact_match:true,snapshot_sha256:digest(a.snapshot),...b.result});
 }
 console.log(JSON.stringify({experiment:'PROVENANCE-AUTHORITY-E3.4-R1-DURABLE-RESTART',scope:'actual Linux process-group SIGKILL and fresh Node/workerd processes; existing Miniflare persistent local D1 directories; no schema reseed',cases:rows.length,pass:rows.length,rows,authority_effect:'NONE',execution:'DISABLED',benefit:'UNKNOWN',independent_review:'PENDING',power_loss:'NOT_TESTED',hosted_d1:'NOT_TESTED',observer_independence:'NOT_TESTED'},null,2));
}finally{rmSync(root,{recursive:true,force:true})}
