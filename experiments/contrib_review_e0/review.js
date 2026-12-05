// Research-only regression fixture; not a production planner or authorization gate.
"use strict";
const fields = {
 source_review:["PINNED","UNKNOWN","STALE"], rules:["REVIEWED","UNKNOWN","CONFLICT"],
 license:["REVIEWED","UNKNOWN"], need:["ESTABLISHED","ABSENT","UNKNOWN"],
 existing_work:["REVIEWED","UNKNOWN"], reciprocal_value:["PROPOSED","ABSENT","UNKNOWN"],
 constraints:["REVIEWED","UNKNOWN"], intake:["DISCUSSION","PR","WORKFLOW_EXAMPLE","PRIVATE_SECURITY","UNKNOWN"],
 existing_thread:["NONE","OPEN","CLOSED","UNKNOWN"], kind:["IDEA","PATCH","EXAMPLE","SECURITY"],
 runtime:["VERIFIED","UNKNOWN"], execution_receipt:["VERIFIED","NOT_RUN","UNVERIFIED"], disclosure:["PUBLIC_SAFE","PRIVATE","UNKNOWN"]
};
function review(x) {
 const out=(route,fork_candidate=false)=>({route,fork_candidate,authority_effect:"NONE",execution_capability:"NONE"});
 const keys=[...Object.keys(fields),"code_change","tests_ready"].sort();
 if(!x||typeof x!=="object"||Array.isArray(x)||JSON.stringify(Object.keys(x).sort())!==JSON.stringify(keys)||
   Object.entries(fields).some(([k,v])=>!v.includes(x[k]))||typeof x.code_change!=="boolean"||typeof x.tests_ready!=="boolean")return out("HOLD_INVALID");
 if(x.disclosure==="UNKNOWN"||(x.disclosure==="PRIVATE"&&x.kind!=="SECURITY"))return out("HOLD_DISCLOSURE");
 if(x.source_review!=="PINNED"||x.rules!=="REVIEWED"||x.license!=="REVIEWED"||x.constraints!=="REVIEWED"||x.existing_work!=="REVIEWED"||
   x.intake==="UNKNOWN"||x.existing_thread==="UNKNOWN"||x.need==="UNKNOWN"||x.reciprocal_value==="UNKNOWN")return out("HOLD_EVIDENCE");
 if(x.kind==="SECURITY")return out(x.intake==="PRIVATE_SECURITY"?"PROPOSE_PRIVATE_REVIEW_ONLY":"HOLD_DISCLOSURE");
 if(x.intake==="PRIVATE_SECURITY")return out("HOLD_INVALID");
 if(x.need!=="ESTABLISHED"||x.reciprocal_value!=="PROPOSED")return out("HOLD_FIT");
 if(x.existing_thread==="CLOSED")return out("HOLD_THREAD");
 if(x.kind==="PATCH"){
   if(x.intake!=="PR"||!x.code_change)return out("HOLD_INVALID");
   if(!x.tests_ready||x.runtime!=="VERIFIED")return out("HOLD_TESTS");
   return out("PROPOSE_UPSTREAM_PR",true);
 }
 if(x.code_change)return out("HOLD_INVALID");
 if(x.existing_thread==="OPEN")return out("PROPOSE_EXISTING_THREAD_REUSE");
 if(x.kind==="EXAMPLE"){
   if(x.intake!=="WORKFLOW_EXAMPLE")return out("HOLD_INVALID");
   return out(x.runtime==="VERIFIED"&&x.execution_receipt==="VERIFIED"?"PROPOSE_WORKFLOW_EXAMPLE":"HOLD_EXAMPLE_NOT_RUN");
 }
 return out(x.intake==="DISCUSSION"?"PROPOSE_DISCUSSION_REUSE":"HOLD_INVALID");
}
function run(fixture) {
 return fixture.cases.map(c=>{
   const actual=review(c.input);
   return {id:c.id,expected:c.expected,actual,pass:JSON.stringify(actual)===JSON.stringify(c.expected)};
 });
}
if(typeof module!=="undefined"){
 module.exports={review,run};
 if(require.main===module){
   const fs=require("node:fs"), path=require("node:path");
   const fixture=JSON.parse(fs.readFileSync(path.join(__dirname,"cases.json"),"utf8"));
   const results=run(fixture);
   console.log(JSON.stringify(results,null,2));
   if(results.some(r=>!r.pass))process.exitCode=1;
 }
}
