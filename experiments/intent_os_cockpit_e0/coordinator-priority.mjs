 // COORDINATOR-PRIORITY-E0; offline advisory projection; no authentication or execution.
export function projectCoordinator(input) {
 const none={authority_effect:"NONE",execution:"DISABLED",merge_authority:false};
 const hold=reason=>({...none,status:"HOLD_INPUT",reason,priority:[],decision:[],builder:[],verification:[],blocked:[],unranked:[],rows:[]});
 const sha=x=>typeof x==="string"&&/^[0-9a-f]{40}$/.test(x);
 const digest=x=>typeof x==="string"&&/^[0-9a-f]{64}$/.test(x);
 const list=x=>Array.isArray(x)&&x.length<=500;
 const obj=x=>x!==null&&typeof x==="object"&&!Array.isArray(x);
 const repo="humanaios-ui/operations";
 if(!obj(input)||!obj(input.index)||!obj(input.observed)||!list(input.rankings)||!list(input.readiness))return hold("INVALID_ENVELOPE");
 const {index:i,observed:o,rankings,readiness}=input;
 if(i.repository!==repo||i.schema_version!=="0.2"||i.authority_effect!=="ADMISSION_ROUTING_ONLY"||!list(i.items)||!obj(i.state_receipt)||!obj(i.capacity))return hold("INDEX_SCOPE_OR_SCHEMA");
 const s=i.state_receipt;
 if(o.repository!==repo||!sha(o.main_sha)||!sha(o.state_sha)||!sha(o.allocator_sha)||!digest(s.ledger_sha256)||!digest(s.projection_sha256)||s.policy_ref!=="main"||s.state_branch!=="repository-coordinator-state"||i.main_sha!==o.main_sha||s.policy_sha!==o.main_sha||s.state_sha!==o.state_sha)return hold("STALE_OR_MISSING_PINS");
 if(!Number.isSafeInteger(i.capacity.active_operator_queue_limit)||i.capacity.active_operator_queue_limit<0||!Number.isSafeInteger(i.capacity.admitted_ready_count)||i.capacity.admitted_ready_count<0||typeof i.capacity.contention!=="boolean"||i.capacity.contention!==(i.capacity.admitted_ready_count>i.capacity.active_operator_queue_limit))return hold("CAPACITY_UNKNOWN");
 const required=o.required_checks;
 if(!list(required)||!required.length||!required.every(x=>typeof x==="string"&&x.trim())||new Set(required).size!==required.length)return hold("REQUIRED_CHECKS_UNKNOWN");
 const map=new Map(), ranks=new Map(), evidence=new Map(), usedRanks=new Set();
 const lanes=new Set(["CAPACITY_CONTENTION","CONTROL_PLANE","ACTIVE","ADMITTED_TO_EVALUATION","ADMISSION_REVIEW","WORKBENCH","MAINTENANCE"]);
 for(const row of i.items){
  if(!obj(row)||!Number.isSafeInteger(row.number)||row.number<=0||!sha(row.head_sha)||row.url!==`https://github.com/${repo}/pull/${row.number}`||typeof row.title!=="string"||row.title.length>300||typeof row.draft!=="boolean"||!lanes.has(row.lane)||!obj(row.admission)||!obj(row.guidance)||!obj(row.dependency)||!obj(row.evidence)||!obj(row.canonical_gates)||!obj(row.authority)||!obj(row.merge_surface)||!list(row.findings)||map.has(row.number))return hold("INVALID_OR_FOREIGN_COORDINATOR_ROW");
  map.set(row.number,row);
 }
 for(const rank of rankings){
  if(!obj(rank)||rank.repository!==repo||!map.has(rank.number)||rank.head_sha!==map.get(rank.number).head_sha||rank.main_sha!==o.main_sha||rank.allocator_sha!==o.allocator_sha||typeof rank.allocation_ref!=="string"||!rank.allocation_ref.trim()||rank.allocation_ref.length>200||!["A","B","UNPRICED"].includes(rank.band)||ranks.has(rank.number))return hold("INVALID_RANK_BINDING");
  if(rank.band==="UNPRICED"){if(rank.rank!==null)return hold("UNPRICED_RANK");}
  else if(!Number.isSafeInteger(rank.rank)||rank.rank<0||usedRanks.has(rank.rank))return hold("INVALID_RANK");
  else usedRanks.add(rank.rank);
  ranks.set(rank.number,rank);
 }
 for(const e of readiness){
  if(!obj(e)||e.repository!==repo||!map.has(e.number)||evidence.has(e.number)||!sha(e.head_sha)||!sha(e.base_sha)||!sha(e.state_sha)||!obj(e.checks)||!["PASS","FAIL","UNKNOWN"].includes(e.admission_check)||!["PASS","FAIL","UNKNOWN"].includes(e.independent_review)||!["PASS","FAIL","UNKNOWN"].includes(e.negative_controls)||typeof e.review_ref!=="string"||typeof e.check_ref!=="string"||!Number.isSafeInteger(e.unresolved_threads)||e.unresolved_threads<0||!list(e.builder_needs)||!e.builder_needs.every(x=>typeof x==="string"&&x.trim()&&x.length<=200))return hold("INVALID_READINESS");
  evidence.set(e.number,e);
 }
 const rows=[];
 for(const row of map.values()){
  const e=evidence.get(row.number),rank=ranks.get(row.number);
  const current=!!e&&e.head_sha===row.head_sha&&e.base_sha===o.main_sha&&e.state_sha===o.state_sha;
  const gaps=[];
  if(!current)gaps.push("READINESS_MISSING_OR_STALE");
  if(row.draft||row.lane==="WORKBENCH")gaps.push("DRAFT");
  if(i.capacity.contention||row.lane==="CAPACITY_CONTENTION")gaps.push("CAPACITY_CONTENTION");
  if(row.dependency.status!=="SATISFIED"||row.evidence.status!=="CURRENT"||row.state_alignment!=="CURRENT"||row.canonical_gates.status!=="CLEAR"||row.authority.status!=="ALIGNED_OR_UNCLAIMED"||row.merge_surface.files_complete!==true||row.merge_surface.zero_diff!==false||row.merge_surface.mergeable_state!=="clean"||row.findings.some(f=>!obj(f)||f.severity==="HIGH"))gaps.push("COORDINATOR_REPAIR_OR_REVIEW_REQUIRED");
  if(current){
   if(!e.check_ref.trim()||required.some(k=>e.checks[k]!=="SUCCESS"))gaps.push("REQUIRED_CHECKS_NOT_PROVEN");
   if(e.unresolved_threads!==0)gaps.push("REVIEW_THREADS_OPEN");
   if(e.negative_controls!=="PASS")gaps.push("NEGATIVE_CONTROLS_NOT_PASSED");
   if(e.admission_check!==row.admission.gate)gaps.push("ADMISSION_DISAGREEMENT");
   if(e.builder_needs.length)gaps.push("BUILDER_NEED");
   if(e.independent_review==="FAIL")gaps.push("INDEPENDENT_CHALLENGE");
  }
  const rankKnown=!!rank&&rank.band!=="UNPRICED";
  const noReview=!current||e.independent_review!=="PASS"||!e.review_ref.trim();
  const route=row.lane==="ACTIVE"&&row.admission.gate==="PASS"?"ACTIVE":row.lane==="ADMISSION_REVIEW"&&row.admission.gate==="FAIL"&&row.admission.gate_reason==="ready non-maintenance work has no explicit admission record"?"ADMISSION":row.lane==="CONTROL_PLANE"&&row.admission.gate==="PASS"?"Z2":null;
  const actionOK=(route==="Z2"?row.guidance.action==="ROUTE_TO_Z2":row.guidance.action==="ADVANCE");
  if(!route||!actionOK)gaps.push("ROUTE_NOT_READY");
  if(route==="ADMISSION"&&i.capacity.admitted_ready_count>=i.capacity.active_operator_queue_limit)gaps.push("NO_ADMISSION_SLOT");
  const builder= current&&(e.builder_needs.length>0||e.negative_controls==="FAIL"||e.independent_review==="FAIL")||["REEXAMINE","REBASE_RETEST","COMPARE_CONSOLIDATE"].includes(row.guidance.action);
  let disposition=builder?"BUILDER":gaps.length?"BLOCKED":noReview?"INDEPENDENT_VERIFICATION":!rankKnown?"UNRANKED":route==="ADMISSION"?"ADMISSION_REVIEW_CANDIDATE":route==="Z2"?"Z2_REVIEW_CANDIDATE":"HUMAN_REVIEW_CANDIDATE";
  rows.push({repository:repo,number:row.number,head_sha:row.head_sha,title:row.title,url:row.url,lane:row.lane,gate:row.admission.gate,rank:rankKnown?rank.rank:null,band:rank?.band??"UNKNOWN",disposition,gaps:[...gaps,...(noReview?["INDEPENDENT_REVIEW_NOT_PROVEN"]:[]),...(!rankKnown?["ALLOCATOR_RANK_MISSING_OR_UNPRICED"]:[])],builder_needs:current?e.builder_needs:[],check_ref:current?e.check_ref:null,review_ref:current?e.review_ref:null});
 }
 const ranked=rows.filter(x=>x.rank!==null).sort((a,b)=>a.rank-b.rank);
 return {...none,status:"ADVISORY_INPUT_PROJECTION",reason:"Supplied evidence is not authenticated by this projection; re-read before decision.",main_sha:o.main_sha,state_sha:o.state_sha,capacity:{limit:i.capacity.active_operator_queue_limit,admitted:i.capacity.admitted_ready_count},priority:ranked.slice(0,3),decision:ranked.filter(x=>x.disposition.endsWith("_CANDIDATE")).slice(0,3),builder:rows.filter(x=>x.disposition==="BUILDER"),verification:rows.filter(x=>x.disposition==="INDEPENDENT_VERIFICATION"),blocked:rows.filter(x=>["BLOCKED","BUILDER","INDEPENDENT_VERIFICATION","UNRANKED"].includes(x.disposition)),unranked:rows.filter(x=>x.rank===null),rows};
}
