import test from 'node:test';
import assert from 'node:assert/strict';
import {projectCoordinator} from './coordinator-priority.mjs';
function fixture(){
 const repo="humanaios-ui/operations",a="a".repeat(40),b="b".repeat(40),c="c".repeat(40),h="d".repeat(40),d="e".repeat(64);
 const row=(number,lane="ACTIVE")=>({number,head_sha:h,title:"Synthetic "+number,url:`https://github.com/${repo}/pull/${number}`,draft:false,lane,admission:{gate:lane==="ADMISSION_REVIEW"?"FAIL":"PASS",gate_reason:lane==="ADMISSION_REVIEW"?"ready non-maintenance work has no explicit admission record":"explicit admission"},guidance:{action:lane==="CONTROL_PLANE"?"ROUTE_TO_Z2":"ADVANCE"},dependency:{status:"SATISFIED"},evidence:{status:"CURRENT"},state_alignment:"CURRENT",canonical_gates:{status:"CLEAR"},authority:{status:"ALIGNED_OR_UNCLAIMED"},merge_surface:{files_complete:true,zero_diff:false,mergeable_state:"clean"},findings:[]});
 const items=[row(1),row(2,"ADMISSION_REVIEW"),row(3),row(4,"CONTROL_PLANE")];
 return {index:{schema_version:"0.2",repository:repo,authority_effect:"ADMISSION_ROUTING_ONLY",main_sha:a,state_receipt:{policy_ref:"main",policy_sha:a,state_branch:"repository-coordinator-state",state_sha:b,ledger_sha256:d,projection_sha256:d},capacity:{active_operator_queue_limit:9,admitted_ready_count:2,contention:false},items},observed:{repository:repo,main_sha:a,state_sha:b,allocator_sha:c,required_checks:["guard","security"]},rankings:items.map((x,n)=>({repository:repo,number:x.number,head_sha:h,main_sha:a,allocator_sha:c,allocation_ref:"SYNTHETIC_RBE_FIXTURE",band:"B",rank:n})),readiness:items.map(x=>({repository:repo,number:x.number,head_sha:h,base_sha:a,state_sha:b,checks:{guard:"SUCCESS",security:"SUCCESS"},admission_check:x.admission.gate,independent_review:"PASS",negative_controls:"PASS",review_ref:"SYNTHETIC_REVIEW",check_ref:"SYNTHETIC_CHECK",unresolved_threads:0,builder_needs:[]}))};
}
function cases(){
 return [
 ["rank order and cap",x=>{},y=>y.priority.map(x=>x.number).join()==="1,2,3"&&y.decision.length===3],
 ["admission candidate distinct",x=>{},y=>y.rows[1].disposition==="ADMISSION_REVIEW_CANDIDATE"],
 ["Z2 route separate",x=>{},y=>y.rows[3].disposition==="Z2_REVIEW_CANDIDATE"],
 ["builder need overrides admission",x=>x.readiness[0].builder_needs.push("foreign origin"),y=>y.rows[0].disposition==="BUILDER"&&!y.decision.some(x=>x.number===1)],
 ["failed negative test routes builder",x=>x.readiness[0].negative_controls="FAIL",y=>y.rows[0].disposition==="BUILDER"],
 ["missing negative test blocks",x=>x.readiness[0].negative_controls="UNKNOWN",y=>y.rows[0].disposition==="BLOCKED"],
 ["independent review missing",x=>x.readiness[0].independent_review="UNKNOWN",y=>y.rows[0].disposition==="INDEPENDENT_VERIFICATION"],
 ["stale state holds envelope",x=>x.observed.state_sha="f".repeat(40),y=>y.status==="HOLD_INPUT"],
 ["stale head blocks row",x=>x.readiness[0].head_sha="f".repeat(40),y=>y.rows[0].disposition==="BLOCKED"],
 ["foreign row rejects envelope",x=>x.index.items[0].url="https://github.com/humanaios-ui/findlocaltattooartists/pull/1",y=>y.status==="HOLD_INPUT"],
 ["foreign readiness rejects",x=>x.readiness[0].repository="humanaios-ui/findlocaltattooartists",y=>y.status==="HOLD_INPUT"],
 ["rank identity mismatch",x=>x.rankings[0].head_sha="f".repeat(40),y=>y.status==="HOLD_INPUT"],
 ["unpriced not ranked",x=>{x.rankings[0].band="UNPRICED";x.rankings[0].rank=null},y=>!y.priority.some(x=>x.number===1)&&y.unranked[0].number===1],
 ["no invented rank",x=>x.rankings.shift(),y=>y.rows[0].rank===null&&!y.decision.some(x=>x.number===1)],
 ["failed required check blocks",x=>x.readiness[0].checks.security="FAILURE",y=>y.rows[0].disposition==="BLOCKED"],
 ["missing check blocks",x=>delete x.readiness[0].checks.security,y=>y.rows[0].disposition==="BLOCKED"],
 ["admission disagreement blocks",x=>x.readiness[0].admission_check="FAIL",y=>y.rows[0].disposition==="BLOCKED"],
 ["full capacity blocks admission",x=>x.index.capacity.admitted_ready_count=9,y=>y.rows[1].disposition==="BLOCKED"],
 ["contention blocks",x=>{x.index.capacity.admitted_ready_count=10;x.index.capacity.contention=true},y=>y.decision.length===0],
 ["open threads block",x=>x.readiness[0].unresolved_threads=1,y=>y.rows[0].disposition==="BLOCKED"],
 ["high finding blocks",x=>x.index.items[0].findings.push({severity:"HIGH"}),y=>y.rows[0].disposition==="BLOCKED"],
 ["draft blocks",x=>x.index.items[0].draft=true,y=>y.rows[0].disposition==="BLOCKED"],
 ["duplicate identity holds",x=>x.index.items.push(x.index.items[0]),y=>y.status==="HOLD_INPUT"],
 ["duplicate ranks hold",x=>x.rankings[1].rank=0,y=>y.status==="HOLD_INPUT"],
 ["no authority",x=>{},y=>y.authority_effect==="NONE"&&y.merge_authority===false&&y.execution==="DISABLED"]
 ];
}
for(const [name,mutate,check] of cases()) test(name,()=>{const x=fixture();mutate(x);const before=JSON.stringify(x);assert.ok(check(projectCoordinator(x)));assert.equal(JSON.stringify(x),before);});
