// Offline regression contract. No GitHub requests or credentials.
const test = require("node:test");
const assert = require("node:assert/strict");
const {createHash} = require("node:crypto");
const {readFileSync} = require("node:fs");
const {resolve} = require("node:path");
const {normalize,eligible,validateManifest,routeEvent} = require("../research_opportunity_observe.js");
const digest = s => createHash("sha256").update(s,"utf8").digest("hex");
const issue={number:7,id:123,repository_url:"https://api.github.com/repos/humanaios-ui/operations",updated_at:"2026-01-01T00:00:00Z",title:"test",body:"scope",state:"open",locked:false,labels:[{name:"experiment"},{name:"help wanted"}]};
const record={number:7,sha256:digest(JSON.stringify(normalize(issue))),reviewed_by:"reviewer-example",review_ref:"https://github.com/humanaios-ui/operations/pull/10#pullrequestreview-20"};
const manifest={schema:"research-opportunities/v3",reviewed:[record]};
test("positive control uses real SHA-256",()=>assert.equal(eligible(issue,record,digest).status,"ELIGIBLE"));
test("changed title/body, closure, lock, restored revision hold",()=>{
 for(const changed of [{title:"changed"},{body:"changed"},{state:"closed"},{locked:true},{updated_at:"2026-01-01T00:01:00Z"}]){
  assert.equal(eligible({...issue,...changed},record,digest).status,"HOLD");
 }
});
test("unpinned issue and PR comment never route to snapshot",()=>{
 assert.equal(routeEvent("issues",{issue:{number:8}},manifest),false);
 assert.equal(routeEvent("issue_comment",{issue:{number:8}},manifest),false);
 assert.equal(routeEvent("issue_comment",{issue:{number:7,pull_request:{}}},manifest),false);
 assert.equal(routeEvent("issues",{issue:{number:7}},manifest),true);
 assert.equal(routeEvent("issue_comment",{issue:{number:7}},manifest),true);
});
test("missing reviewer or evidence pin fails closed",()=>{
 for(const field of ["reviewed_by","review_ref","sha256"]){
  const incomplete={...record};delete incomplete[field];
  assert.throws(()=>validateManifest({...manifest,reviewed:[incomplete]}));
  assert.equal(eligible(issue,incomplete,digest).status,"HOLD");
 }
});
test("workflow source contract gates snapshot concurrency after routing",()=>{
 const source=readFileSync(resolve(__dirname,"../../.github/workflows/research-opportunity-observe.yml"),"utf8");
 assert.doesNotMatch(source,/^concurrency:/m);
 assert.match(source,/^  observe:\n    needs: route\n    if: .*needs\.route\.outputs\.observe == 'true'/m);
 assert.match(source,/^    concurrency:\n      group: research-opportunity-observation\n      cancel-in-progress: false/m);
 assert.match(source,/node tools\/research_opportunity_observe\.js --route/);
});
// Static wiring check, not a GitHub scheduler reproduction.
