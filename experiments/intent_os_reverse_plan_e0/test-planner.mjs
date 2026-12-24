import {plan, renderPlan} from "./planner.mjs";
function runTests(plan,renderPlan) {
  const sha="a".repeat(40);
  const n=(id,type,status="LIVE",name=id)=>({id,type,status,name,source:id+".md"});
  const e=(from,to,rel,extra={})=>({from,to,rel,...extra});
  const fixture=()=>({source_commit:sha,validation_errors:[],validation_warnings:["W2 O-B no measures"],graph:{
    schema:"intent_graph/v1",status:"PROPOSED",scheduling_authority:false,
    nodes:[n("V","vision"),n("M","mission"),n("O-A","objective","LIVE","<script>bad</script>"),n("O-B","objective","CONFLICTED"),n("P","principle"),n("G","gate","CITED_NOT_IMPLEMENTED"),n("I","instrument"),n("X","objective")],
    edges:[e("M","V","realizes"),e("O-A","M","realizes"),e("O-B","M","realizes"),e("P","O-A","grounds"),e("P","O-B","grounds"),e("G","P","enforces"),e("P","G","grounds"),e("I","O-A","measures"),e("O-B","X","conflicts_with",{status:"OPEN",q_ref:"Q-TEST-01"}),e("O-A","X","conflicts_with",{status:"RESOLVED",q_ref:"Q-OLD-01"})]}});
  const obs=(status="BLOCKED",revision=sha)=>({objective_id:"O-A",source_commit:revision,work_id:"Q-WORK-01",receipt_ref:"receipt:1",reported_status:status});
  const ok=(v)=>{if(!v)throw Error("assertion failed")};
  const eq=(a,b)=>ok(JSON.stringify(a)===JSON.stringify(b));
  const reject=f=>{let failed=false;try{f()}catch{failed=true}ok(failed)};
  const tests=[
    ["known vision resolves objectives",()=>eq(plan(fixture(),"V").objectives.map(x=>x.id),["O-A","O-B"])],
    ["mission and objective scopes",()=>{eq(plan(fixture(),"M").objectives.map(x=>x.id),["O-A","O-B"]);eq(plan(fixture(),"O-A").objectives.map(x=>x.id),["O-A"])}],
    ["unknown goal",()=>eq(plan(fixture(),"NOPE").status,"UNKNOWN")],
    ["control is not goal",()=>eq(plan(fixture(),"P").status,"UNKNOWN")],
    ["shared control and control cycle",()=>eq(plan(fixture(),"V").controls.map(x=>x.id),["G","I","P"])],
    ["open conflict retained; resolved excluded",()=>{let p=plan(fixture(),"V");eq(p.conflicts.map(x=>x.q_ref),["Q-TEST-01"]);eq(p.conflicts[0].to_node.id,"X")}],
    ["missing evidence stays unknown",()=>{let p=plan(fixture(),"V");ok(p.objectives[1].gaps.includes("NO_MEASUREMENT_EDGE"));ok(p.objectives.every(o=>o.outcome_evidence==="UNKNOWN"))}],
    ["upstream validation error rejected",()=>{let s=fixture();s.validation_errors=["E3"];reject(()=>plan(s,"V"))}],
    ["duplicate node rejected",()=>{let s=fixture();s.graph.nodes.push(s.graph.nodes[0]);reject(()=>plan(s,"V"))}],
    ["dangling edge rejected",()=>{let s=fixture();s.graph.edges.push(e("absent","V","realizes"));reject(()=>plan(s,"V"))}],
    ["realizes cycle rejected",()=>{let s=fixture();s.graph.edges.push(e("M","M","realizes"));reject(()=>plan(s,"V"))}],
    ["allocator blocked stays reported blocked",()=>{let o=plan(fixture(),"V",[obs()]).objectives[0];eq(o.allocator_observations[0].reported_status,"BLOCKED");eq(o.execution_readiness,"UNKNOWN")}],
    ["no allocator result stays unknown",()=>eq(plan(fixture(),"V").objectives[0].execution_readiness,"UNKNOWN")],
    ["ready observation cannot confer authority",()=>{let p=plan(fixture(),"V",[obs("READY")]);eq(p.objectives[0].execution_readiness,"UNKNOWN");eq(p.authority_effect,"NONE");eq(p.dispatch,false)}],
    ["wrong source commit omitted",()=>eq(plan(fixture(),"V",[obs("READY","b".repeat(40))]).objectives[0].allocator_observations,[])],
    ["duplicate observations not resolved silently",()=>{let o=plan(fixture(),"V",[obs("READY"),obs()]).objectives[0];eq(o.allocator_observations,[]);ok(o.gaps.includes("DUPLICATE_ALLOCATOR_OBSERVATION"))}],
    ["determinism and no input mutation",()=>{let s=fixture(),a=[obs()],before=JSON.stringify([s,a]);eq(plan(s,"V",a),plan(s,"V",a));eq(JSON.stringify([s,a]),before)}],
    ["graph proposal remains proposal",()=>eq(plan(fixture(),"V").graph_status,"PROPOSED")],
    ["non-live instrument exposed",()=>{let s=fixture();s.graph.nodes.find(n=>n.id==="I").status="PROPOSED";ok(plan(s,"V").objectives[0].gaps.includes("MEASUREMENT_INSTRUMENT_NOT_LIVE"))}],
    ["HTML escaped and no action controls",()=>{let html=renderPlan(plan(fixture(),"V",[obs("READY")]));ok(html.includes("&lt;script&gt;bad&lt;/script&gt;"));ok(!html.includes("<script>"));ok(!/<(button|form|input|a)\b/.test(html));ok(html.includes("UNKNOWN"))}],
    ["allocator status does not reorder objectives",()=>eq(plan(fixture(),"V",[obs("READY")]).objectives.map(o=>o.id),["O-A","O-B"])],
    ["scheduling authority rejected",()=>{let s=fixture();s.graph.scheduling_authority=true;reject(()=>plan(s,"V"))}],
  ];
  return tests.map(([name,fn])=>{try{fn();return {name,pass:true}}catch(e){return {name,pass:false,error:String(e)}}});
}
const results=runTests(plan,renderPlan);
for(const r of results) console.log(JSON.stringify(r));
if(results.some(r=>!r.pass)) process.exitCode=1;
