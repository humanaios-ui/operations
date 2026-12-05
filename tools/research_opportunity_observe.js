// Research-only read projection. No mutations, approvals, or live effects.
// Builder v1.7 compliant
const {createHash} = require("node:crypto");
const {readFileSync,mkdirSync,writeFileSync} = require("node:fs");
let TOOL_NAME, TOOL_VERSION, TOOL_CATEGORY, TOOL_ZONE;
TOOL_NAME = "research_opportunity_observe";
TOOL_VERSION = "1.0.2";
TOOL_CATEGORY = "reporting_tool";
TOOL_ZONE = 1;
const repositoryURL = "https://api.github.com/repos/humanaios-ui/operations";
function validRevision(v) {
  return typeof v === "string" && /^\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}Z$/.test(v) &&
    Number.isFinite(Date.parse(v)) && new Date(v).toISOString() === v.replace("Z",".000Z");
}
function settled(issue, now) {
  return validRevision(issue.updated_at) && Number.isFinite(now) &&
    now - Date.parse(issue.updated_at) >= 2000;
}
function normalize(issue) {
  if (!issue || !Number.isSafeInteger(issue.number) || issue.number<1 || typeof issue.title!=="string" || typeof issue.body!=="string" || !["open","closed"].includes(issue.state) || typeof issue.locked!=="boolean" || !Array.isArray(issue.labels) || issue.labels.some(x=>!x || typeof x.name!=="string") || issue.pull_request || !Number.isSafeInteger(issue.id) || issue.id<1 || issue.repository_url!==repositoryURL || !validRevision(issue.updated_at)) throw Error("invalid issue");
  const labels=issue.labels.map(x=>x.name).sort();
  return [issue.number,issue.title,issue.body,issue.state,issue.locked,labels,issue.id,issue.repository_url,issue.updated_at];
}

function validReviewRecord(r) {
  return !(!r || !Number.isSafeInteger(r.number) || r.number<1 || typeof r.sha256!=="string" || !/^[a-f0-9]{64}$/.test(r.sha256) || typeof r.review_ref!=="string" || !/^https:\/\/github\.com\/humanaios-ui\/operations\/(?:issues|pull)\/[1-9]\d*#(?:issuecomment|pullrequestreview)-[1-9]\d*$/.test(r.review_ref)) &&
    typeof r.reviewed_by==="string" && /^[A-Za-z0-9](?:[A-Za-z0-9-]{0,37}[A-Za-z0-9])?$/.test(r.reviewed_by) && !r.reviewed_by.includes("--");
}
function validateManifest(doc) {
  if(!doc || doc.schema!=="research-opportunities/v3" || !Array.isArray(doc.reviewed) || doc.reviewed.length>50) throw Error("invalid manifest");
  const seen=new Set();
  for(const r of doc.reviewed) {
    if(!validReviewRecord(r) || seen.has(r.number)) throw Error("invalid review record");
    seen.add(r.number);
  }
  return doc.reviewed;
}
// Routing is not evidence of eligibility.
function routeEvent(eventName,event,doc) {
  const reviewed=validateManifest(doc);
  if(eventName==="push" || eventName==="workflow_dispatch") return true;
  if(eventName!=="issues" && eventName!=="issue_comment") return false;
  const issue=event?.issue;
  if(!issue || issue.pull_request || !Number.isSafeInteger(issue.number) || issue.number<1) return false;
  return reviewed.some(r=>r.number===issue.number);
}

function eligible(issue,record,digest) {
  if(!validReviewRecord(record)) return {number:record?.number??null,status:"HOLD",reason:"invalid review record"};
  let n;
  try { n=normalize(issue); } catch {return {number:record.number,status:"HOLD",reason:"invalid issue"};}
  const [number,title,body,state,locked,labels]=n;
  if(number!==record.number || state!=="open" || locked || !labels.includes("experiment") || !labels.includes("help wanted")) return {number:record.number,status:"HOLD",reason:"not open and available"};
  if(digest(JSON.stringify(n))!==record.sha256) return {number,status:"HOLD",reason:"review pin mismatch"};
  return {number,status:"ELIGIBLE",title,review_ref:record.review_ref};
}

function xml(s) {return String(s).replace(/[\u0000-\u0008\u000b\u000c\u000e-\u001f\ufffe\uffff]/g,"").replace(/[&<>"']/g,x=>({"&":"&amp;","<":"&lt;",">":"&gt;",'"':"&quot;","'":"&apos;"}[x]));}

function graphic(rows,status) {
  const visible=rows.filter(x=>x.status==="ELIGIBLE").slice(0,8);
  const h=220+visible.length*38;
  let items=visible.map((r,i)=>`<text x="30" y="${215+i*38}" font-size="16" fill="#f0e8d5">#${r.number} · ${xml([...r.title].slice(0,64).join(""))}</text>`).join("");
  return `<svg xmlns="http://www.w3.org/2000/svg" width="760" height="${h}" viewBox="0 0 760 ${h}" role="img" aria-labelledby="t d"><title id="t">HumanAIOS independent research opportunities</title><desc id="d">${xml(status)}. ${visible.length} displayed review-pinned issues.</desc><rect x="0" y="0" width="760" height="${h}" rx="16" fill="#111820"/><path d="M30 30h700" stroke="#c5a56a" stroke-width="2"/><g font-family="system-ui,sans-serif"><text x="30" y="68" font-size="29" font-weight="bold" fill="#f0e8d5">Independent research observatory</text><text x="30" y="100" font-size="17" fill="#b9c7ce">Reproduce · Challenge · Validate · Improve</text><text x="30" y="145" font-size="20" fill="#c5a56a">${xml(status)}</text><text x="30" y="175" font-size="14" fill="#b9c7ce">Issue links and current review status are provided separately.</text>${items}</g></svg>\n`;
}

function selfTest(){
 const valid={number:7,id:123,repository_url:repositoryURL,updated_at:"2026-01-01T00:00:00Z",title:"Test & <tag>",body:"bounded test",state:"open",locked:false,labels:[{name:"help wanted"},{name:"experiment"}]};
 const sha="a".repeat(64), record={number:7,sha256:sha,reviewed_by:"reviewer-example",review_ref:"https://github.com/humanaios-ui/operations/pull/10#pullrequestreview-20"};
 const digest=(s)=>s===JSON.stringify(normalize(valid))?sha:"b".repeat(64);
 const tests=[
 ["valid",()=>eligible(valid,record,digest).status==="ELIGIBLE"],
 ["closed",()=>eligible({...valid,state:"closed"},record,digest).status==="HOLD"],
 ["changed body",()=>eligible({...valid,body:"changed"},record,digest).status==="HOLD"],
 ["reopened issue",()=>eligible({...valid,state:"open",updated_at:"2026-01-01T00:01:00Z"},record,digest).status==="HOLD"],
 ["edited then restored",()=>eligible({...valid,body:valid.body,updated_at:"2026-01-01T00:02:00Z"},record,digest).status==="HOLD"],
 ["labels removed then restored",()=>eligible({...valid,labels:valid.labels,updated_at:"2026-01-01T00:03:00Z"},record,digest).status==="HOLD"],
 ["replacement issue id",()=>eligible({...valid,id:124},record,digest).status==="HOLD"],
 ["different repository",()=>eligible({...valid,repository_url:"https://api.github.com/repos/other/repo"},record,digest).status==="HOLD"],
 ["missing revision",()=>eligible({...valid,updated_at:undefined},record,digest).status==="HOLD"],
 ["invalid revision",()=>eligible({...valid,updated_at:"2026-02-30T00:00:00Z"},record,digest).status==="HOLD"],
 ["recent revision cannot be pinned",()=>!settled(valid,Date.parse(valid.updated_at)+1000)],
 ["old revision may be pinned",()=>settled(valid,Date.parse(valid.updated_at)+2000)],
 ["unknown server time",()=>!settled(valid,NaN)],
 ["removed label",()=>eligible({...valid,labels:[]},record,digest).status==="HOLD"],
 ["locked",()=>eligible({...valid,locked:true},record,digest).status==="HOLD"],
 ["pull request",()=>eligible({...valid,pull_request:{}},record,digest).status==="HOLD"],
 ["wrong number",()=>eligible({...valid,number:8},record,digest).status==="HOLD"],
 ["invalid body",()=>eligible({...valid,body:null},record,digest).status==="HOLD"],
 ["empty manifest",()=>validateManifest({schema:"research-opportunities/v3",reviewed:[]}).length===0],
 ["duplicate",()=>{try{validateManifest({schema:"research-opportunities/v3",reviewed:[record,record]});return false}catch{return true}}],
 ["invalid review reference",()=>{try{validateManifest({schema:"research-opportunities/v3",reviewed:[{...record,review_ref:"https://example.org/"}]});return false}catch{return true}}],
 ["XML escaping",()=>graphic([eligible(valid,record,digest)],"Snapshot").includes("Test &amp; &lt;tag&gt;")],
 ["label order stable",()=>eligible({...valid,labels:[...valid.labels].reverse()},record,digest).status==="ELIGIBLE"],
 ["changed title",()=>eligible({...valid,title:"changed"},record,digest).status==="HOLD"],
 ["missing reviewer",()=>eligible(valid,{...record,reviewed_by:undefined},digest).status==="HOLD"],
 ["missing review reference",()=>eligible(valid,{...record,review_ref:undefined},digest).status==="HOLD"],
 ["missing hash",()=>eligible(valid,{...record,sha256:undefined},digest).status==="HOLD"],
 ["manifest rejects missing reviewer",()=>{try{validateManifest({schema:"research-opportunities/v3",reviewed:[{...record,reviewed_by:undefined}]});return false}catch{return true}}],
 ["manifest rejects missing review reference",()=>{try{validateManifest({schema:"research-opportunities/v3",reviewed:[{...record,review_ref:undefined}]});return false}catch{return true}}],
 ["route reviewed issue",()=>routeEvent("issues",{issue:{number:7}},{schema:"research-opportunities/v3",reviewed:[record]})===true],
 ["route reviewed issue comment",()=>routeEvent("issue_comment",{issue:{number:7}},{schema:"research-opportunities/v3",reviewed:[record]})===true],
 ["exclude PR comment even if number pinned",()=>routeEvent("issue_comment",{issue:{number:7,pull_request:{}}},{schema:"research-opportunities/v3",reviewed:[record]})===false],
 ["exclude unpinned issue",()=>routeEvent("issues",{issue:{number:8}},{schema:"research-opportunities/v3",reviewed:[record]})===false],
 ["exclude unpinned issue comment",()=>routeEvent("issue_comment",{issue:{number:8}},{schema:"research-opportunities/v3",reviewed:[record]})===false],
 ["exclude issue churn with empty manifest",()=>routeEvent("issues",{issue:{number:7}},{schema:"research-opportunities/v3",reviewed:[]})===false],
 ["manual refresh",()=>routeEvent("workflow_dispatch",{},{schema:"research-opportunities/v3",reviewed:[]})===true],
 ["manifest push refresh",()=>routeEvent("push",{},{schema:"research-opportunities/v3",reviewed:[]})===true],
 ["invalid event",()=>routeEvent("issues",{issue:{number:"7"}},{schema:"research-opportunities/v3",reviewed:[record]})===false],
 ["unknown event",()=>routeEvent("pull_request",{issue:{number:7}},{schema:"research-opportunities/v3",reviewed:[record]})===false]
 ];
 return tests.map(([name,fn])=>({name,pass:fn()}));
}

const digest = s => createHash("sha256").update(s,"utf8").digest("hex");
const api = "https://api.github.com/repos/humanaios-ui/operations/issues/";
async function fetchIssue(number) {
  if (!Number.isSafeInteger(number) || number<1) throw Error("invalid issue number");
  const headers={"Accept":"application/vnd.github+json","X-GitHub-Api-Version":"2022-11-28","User-Agent":"humanaios-research-opportunity-observe"};
  if(process.env.GITHUB_TOKEN) headers.Authorization="Bearer "+process.env.GITHUB_TOKEN;
  const response=await fetch(api+number,{headers,redirect:"error",signal:AbortSignal.timeout(10000)});
  if(!response.ok) throw Error("issue fetch unavailable: "+response.status);
  return {issue:await response.json(), observedAt:Date.parse(response.headers.get("date"))};
}
async function __main__(){
  const args=process.argv.slice(2);
  if(args.length===1 && ["--self-test","--smoke-test"].includes(args[0])){
    const results=selfTest(); console.log(JSON.stringify(results,null,2)); if(results.some(r=>!r.pass))process.exitCode=1; return;
  }
  if(args.length===1 && args[0]==="--route"){
    const eventName=process.env.GITHUB_EVENT_NAME;
    const event=JSON.parse(readFileSync(process.env.GITHUB_EVENT_PATH,"utf8"));
    const doc=JSON.parse(readFileSync("docs/research/reviewed-opportunities.json","utf8"));
    console.log(routeEvent(eventName,event,doc)?"true":"false"); return;
  }
  if(args.length===2 && args[0]==="--pin" && /^[1-9][0-9]*$/.test(args[1])){
    const {issue,observedAt}=await fetchIssue(Number(args[1]));
    if(!settled(issue,observedAt)) throw Error("revision too recent or server time unavailable");
    console.log(digest(JSON.stringify(normalize(issue)))); return;
  }
  if(args.length!==1 || args[0]!=="--render")throw Error("use --self-test, --route, --pin NUMBER, or --render");
  let rows=[],state="OBSERVED",error=null;
  try{
    const reviewed=validateManifest(JSON.parse(readFileSync("docs/research/reviewed-opportunities.json","utf8")));
    for(const record of reviewed){
      const {issue,observedAt}=await fetchIssue(record.number);
      rows.push(settled(issue,observedAt)?eligible(issue,record,digest):{number:record.number,status:"HOLD",reason:"revision too recent or source time unavailable"});
    }
  }catch{rows=[];state="UNKNOWN";error="manifest or source retrieval unavailable";process.exitCode=1;}
  const n=rows.filter(r=>r.status==="ELIGIBLE").length;
  const summary=state==="UNKNOWN"?"UNKNOWN — source unavailable":n+" current reviewed-pin matches";
  const out="research-opportunities-output";mkdirSync(out,{recursive:true});
  const observedAt=new Date().toISOString();
  writeFileSync(out+"/opportunities.svg",graphic(rows,summary+" · "+observedAt));
  writeFileSync(out+"/receipt.json",JSON.stringify({schema:"research-opportunities-receipt/v1",state,error,observed_at:observedAt,source_commit:process.env.GITHUB_SHA||null,authority_effect:"NONE",coverage:"reviewed manifest only",rows},null,2)+"\n");
  // Use fixed issue URLs, never interpolate untrusted Markdown or issue-body text.
  writeFileSync(out+"/index.md","# Independent research snapshot\n\n"+summary+"\n\n"+rows.filter(r=>r.status==="ELIGIBLE").map(r=>"- https://github.com/humanaios-ui/operations/issues/"+r.number).join("\n")+"\n\nSnapshot only; observed "+observedAt+". Recheck current state.\n");
  console.log(summary);
}
if(require.main===module) __main__().catch(()=>{console.error("Research opportunity observer failed");process.exitCode=1;});
module.exports={normalize,validateManifest,eligible,settled,graphic,selfTest,routeEvent,validReviewRecord};
