// Research-only read projection. No mutations, approvals, or live effects.
import {createHash} from "node:crypto";
import {readFileSync,mkdirSync,writeFileSync} from "node:fs";
function normalize(issue) {
  if (!issue || !Number.isSafeInteger(issue.number) || issue.number<1 || typeof issue.title!=="string" || typeof issue.body!=="string" || !["open","closed"].includes(issue.state) || typeof issue.locked!=="boolean" || !Array.isArray(issue.labels) || issue.labels.some(x=>!x || typeof x.name!=="string") || issue.pull_request) throw Error("invalid issue");
  const labels=issue.labels.map(x=>x.name).sort();
  return [issue.number,issue.title,issue.body,issue.state,issue.locked,labels];
}

function validateManifest(doc) {
  if(!doc || doc.schema!=="research-opportunities/v1" || !Array.isArray(doc.reviewed) || doc.reviewed.length>50) throw Error("invalid manifest");
  const seen=new Set();
  for(const r of doc.reviewed) {
    if(!r || !Number.isSafeInteger(r.number) || r.number<1 || seen.has(r.number) || typeof r.sha256!=="string" || !/^[a-f0-9]{64}$/.test(r.sha256) || typeof r.review_ref!=="string" || !/^https:\/\/github\.com\/humanaios-ui\/operations\/(?:issues|pull)\/[1-9]\d*#(?:issuecomment|pullrequestreview)-[1-9]\d*$/.test(r.review_ref)) throw Error("invalid review record");
    seen.add(r.number);
  }
  return doc.reviewed;
}

function eligible(issue,record,digest) {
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
 const valid={number:7,title:"Test & <tag>",body:"bounded test",state:"open",locked:false,labels:[{name:"help wanted"},{name:"experiment"}]};
 const sha="a".repeat(64), record={number:7,sha256:sha,review_ref:"https://github.com/humanaios-ui/operations/pull/10#pullrequestreview-20"};
 const digest=(s)=>s===JSON.stringify(normalize(valid))?sha:"b".repeat(64);
 const tests=[
 ["valid",()=>eligible(valid,record,digest).status==="ELIGIBLE"],
 ["closed",()=>eligible({...valid,state:"closed"},record,digest).status==="HOLD"],
 ["changed body",()=>eligible({...valid,body:"changed"},record,digest).status==="HOLD"],
 ["removed label",()=>eligible({...valid,labels:[]},record,digest).status==="HOLD"],
 ["locked",()=>eligible({...valid,locked:true},record,digest).status==="HOLD"],
 ["pull request",()=>eligible({...valid,pull_request:{}},record,digest).status==="HOLD"],
 ["wrong number",()=>eligible({...valid,number:8},record,digest).status==="HOLD"],
 ["invalid body",()=>eligible({...valid,body:null},record,digest).status==="HOLD"],
 ["empty manifest",()=>validateManifest({schema:"research-opportunities/v1",reviewed:[]}).length===0],
 ["duplicate",()=>{try{validateManifest({schema:"research-opportunities/v1",reviewed:[record,record]});return false}catch{return true}}],
 ["invalid review reference",()=>{try{validateManifest({schema:"research-opportunities/v1",reviewed:[{...record,review_ref:"https://example.org/"}]});return false}catch{return true}}],
 ["XML escaping",()=>graphic([eligible(valid,record,digest)],"Snapshot").includes("Test &amp; &lt;tag&gt;")],
 ["label order stable",()=>eligible({...valid,labels:[...valid.labels].reverse()},record,digest).status==="ELIGIBLE"]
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
  return response.json();
}
async function main(){
  const args=process.argv.slice(2);
  if(args.length===1 && args[0]==="--self-test"){
    const results=selfTest(); console.log(JSON.stringify(results,null,2)); if(results.some(r=>!r.pass))process.exitCode=1; return;
  }
  if(args.length===2 && args[0]==="--pin" && /^[1-9][0-9]*$/.test(args[1])){
    const issue=await fetchIssue(Number(args[1])); console.log(digest(JSON.stringify(normalize(issue)))); return;
  }
  if(args.length!==1 || args[0]!=="--render")throw Error("use --self-test, --pin NUMBER, or --render");
  let rows=[],state="OBSERVED",error=null;
  try{
    const reviewed=validateManifest(JSON.parse(readFileSync("docs/research/reviewed-opportunities.json","utf8")));
    for(const record of reviewed)rows.push(eligible(await fetchIssue(record.number),record,digest));
  }catch{rows=[];state="UNKNOWN";error="manifest or source retrieval unavailable";process.exitCode=1;}
  const n=rows.filter(r=>r.status==="ELIGIBLE").length;
  const summary=state==="UNKNOWN"?"UNKNOWN — source unavailable":n+" verified manifest entries";
  const out="research-opportunities-output";mkdirSync(out,{recursive:true});
  writeFileSync(out+"/opportunities.svg",graphic(rows,summary));
  writeFileSync(out+"/receipt.json",JSON.stringify({schema:"research-opportunities-receipt/v1",state,error,observed_at:new Date().toISOString(),source_commit:process.env.GITHUB_SHA||null,authority_effect:"NONE",coverage:"reviewed manifest only",rows},null,2)+"\n");
  // Use fixed issue URLs, never interpolate untrusted Markdown or issue-body text.
  writeFileSync(out+"/index.md","# Independent research snapshot\n\n"+summary+"\n\n"+rows.filter(r=>r.status==="ELIGIBLE").map(r=>"- https://github.com/humanaios-ui/operations/issues/"+r.number).join("\n")+"\n\nDiscovery only; recheck current state.\n");
  console.log(summary);
}
main().catch(()=>{console.error("Research opportunity observer failed");process.exitCode=1;});
