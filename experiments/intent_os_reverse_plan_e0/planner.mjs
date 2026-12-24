// Z1 candidate. Read-only INTENT_GRAPH projection; no execution authority.
export function plan(snapshot, goalId, observations=[]) {
  const clone = v => JSON.parse(JSON.stringify(v));
  const cmp = (a,b) => a < b ? -1 : a > b ? 1 : 0;
  const graph = snapshot?.graph;
  const revision = snapshot?.source_commit;
  if (!graph || graph.schema !== "intent_graph/v1" || !/^[a-f0-9]{40}$/.test(revision || "") ||
      !Array.isArray(snapshot.validation_errors) || snapshot.validation_errors.length ||
      !Array.isArray(snapshot.validation_warnings) || !Array.isArray(graph.nodes) ||
      !Array.isArray(graph.edges) || graph.scheduling_authority !== false ||
      typeof graph.status !== "string") throw new Error("Invalid graph snapshot");
  const nodes = new Map();
  const types = new Set(["vision","mission","objective","principle","gate","instrument"]);
  const statuses = new Set(["LIVE","PROPOSED","CONFLICTED","CITED_NOT_IMPLEMENTED"]);
  for (const n of graph.nodes) {
    if (!n || typeof n.id !== "string" || !n.id || nodes.has(n.id) ||
        !types.has(n.type) || !statuses.has(n.status) || typeof n.source !== "string" || !n.source)
      throw new Error("Invalid graph node");
    nodes.set(n.id,n);
  }
  const domains = {
    realizes:[["objective","mission"],["mission","vision"]],
    grounds:[["principle"],["objective","gate"]],
    measures:[["instrument"],["objective"]],
    enforces:[["gate"],["principle"]],
    constrains:[["gate","principle"],["objective","gate","instrument"]]
  };
  for (const e of graph.edges) {
    if (!e || !nodes.has(e.from) || !nodes.has(e.to)) throw new Error("Invalid graph edge");
    if (e.rel === "conflicts_with") {
      if (typeof e.status !== "string" || (e.status === "OPEN" && !e.q_ref)) throw new Error("Invalid conflict");
    } else {
      const d = Object.hasOwn(domains,e.rel) ? domains[e.rel] : null;
      if (!d || !d[0].includes(nodes.get(e.from).type) || !d[1].includes(nodes.get(e.to).type))
        throw new Error("Invalid relation");
    }
  }
  const incoming = id => graph.edges.filter(e => e.to === id);
  const visited = new Set(), active = new Set();
  function checkRealizes(id) {
    if (active.has(id)) throw new Error("Cycle in realizes");
    if (visited.has(id)) return;
    active.add(id);
    for (const e of incoming(id)) if (e.rel === "realizes") checkRealizes(e.from);
    active.delete(id); visited.add(id);
  }
  for (const id of nodes.keys()) checkRealizes(id);
  const common = {schema:"intent_os/reverse_plan/e0", source_commit:revision,
    graph_status:graph.status, authority_effect:"NONE", execution_authority:"EXISTING_ALLOCATOR_ONLY",
    dispatch:false, validation_warnings:clone(snapshot.validation_warnings).sort(cmp)};
  if (!nodes.has(goalId) || !["vision","mission","objective"].includes(nodes.get(goalId).type))
    return {...common, status:"UNKNOWN", goal_id:goalId, objectives:[], controls:[], conflicts:[], relations:[], message:"Select an existing vision, mission or objective ID."};
  const goals = new Set([goalId]), pending = [goalId];
  while (pending.length) {
    const id = pending.pop();
    for (const e of incoming(id)) if (e.rel === "realizes" && !goals.has(e.from)) {
      goals.add(e.from); pending.push(e.from);
    }
  }
  const relevant = new Set(goals), controlsPending = [...goals];
  while (controlsPending.length) {
    const id = controlsPending.pop();
    for (const e of incoming(id)) if (["grounds","measures","enforces","constrains"].includes(e.rel) && !relevant.has(e.from)) {
      relevant.add(e.from); controlsPending.push(e.from);
    }
  }
  const describe = id => {
    const n=nodes.get(id);
    return {id:n.id,type:n.type,name:n.name??n.id,statement:n.statement??"",source:n.source,
      anchor:n.anchor??null,status:n.status,persistence:n.persistence??"RATIFIED",note:n.note??null};
  };
  const order = (a,b) => cmp(a.id,b.id);
  const edgeOrder = (a,b) => cmp(JSON.stringify([a.from,a.to,a.rel,a.status??"",a.q_ref??"",a.detail??""]),JSON.stringify([b.from,b.to,b.rel,b.status??"",b.q_ref??"",b.detail??""]));
  const conflicts = graph.edges.filter(e=>e.rel==="conflicts_with" && e.status==="OPEN" &&
    (relevant.has(e.from)||relevant.has(e.to))).map(e=>({...clone(e),from_node:describe(e.from),to_node:describe(e.to)})).sort(edgeOrder);
  const relations = graph.edges.filter(e=>e.rel!=="conflicts_with" && relevant.has(e.from)&&relevant.has(e.to)).map(clone).sort(edgeOrder);
  const objectives = [...goals].filter(id=>nodes.get(id).type==="objective").map(id=>{
    const measures=incoming(id).filter(e=>e.rel==="measures").map(e=>e.from);
    const uniqueMeasures=[...new Set(measures)].sort(cmp);
    const gaps=[];
    if (!uniqueMeasures.length) gaps.push("NO_MEASUREMENT_EDGE");
    if (uniqueMeasures.some(m=>nodes.get(m).status!=="LIVE")) gaps.push("MEASUREMENT_INSTRUMENT_NOT_LIVE");
    if (nodes.get(id).status!=="LIVE") gaps.push("OBJECTIVE_NOT_LIVE");
    if (conflicts.some(e=>e.from===id||e.to===id)) gaps.push("OPEN_CONFLICT");
    gaps.push("OUTCOME_EVIDENCE_NOT_ESTABLISHED_BY_GRAPH");
    const matches=(Array.isArray(observations)?observations:[]).filter(x=>x && x.objective_id===id &&
      x.source_commit===revision && typeof x.work_id==="string" && x.work_id.trim() &&
      typeof x.receipt_ref==="string" && x.receipt_ref.trim() &&
      ["READY","BLOCKED","COMPLETED","IN_PROGRESS","REFUSED_TO_START"].includes(x.reported_status));
    const counts=new Map();
    for (const x of matches) counts.set(x.work_id,(counts.get(x.work_id)||0)+1);
    const rows=matches.filter(x=>counts.get(x.work_id)===1).map(x=>({work_id:x.work_id,
      reported_status:x.reported_status,receipt_ref:x.receipt_ref,source_commit:x.source_commit,
      custody:"CALLER_REPORTED_UNVERIFIED"})).sort((a,b)=>cmp(a.work_id,b.work_id));
    if (!rows.length) gaps.push("WORK_MAPPING_OR_ALLOCATOR_RECEIPT_UNKNOWN");
    if ([...counts.values()].some(n=>n>1)) gaps.push("DUPLICATE_ALLOCATOR_OBSERVATION");
    return {...describe(id),measurement_instruments:uniqueMeasures,gaps,outcome_evidence:"UNKNOWN",
      allocator_observations:rows,execution_readiness:"UNKNOWN"};
  }).sort(order);
  return {...common,status:"PLAN_VIEW",goal_id:goalId,goal:describe(goalId),
    objectives, controls:[...relevant].filter(id=>!goals.has(id)).map(describe).sort(order),
    goal_nodes:[...goals].map(describe).sort(order),conflicts,relations};
}

export function renderPlan(result) {
  const esc = x=>String(x??"").replace(/[&<>"']/g,c=>({"&":"&amp;","<":"&lt;",">":"&gt;",'"':"&quot;","'":"&#39;"}[c]));
  const line = (title,value)=>`<p><strong>${esc(title)}:</strong> ${esc(value)}</p>`;
  const list = arr=>`<ul>${arr.map(x=>`<li>${esc(x)}</li>`).join("")}</ul>`;
  return `<section aria-label="Reverse goal plan" data-authority-effect="NONE"><h2>Reverse goal plan — read only</h2>`+
    line("Goal",result.goal?.name??result.goal_id)+line("Source commit",result.source_commit)+
    line("Graph status",result.graph_status)+line("Execution authority",result.execution_authority)+
    line("Plan status",result.status)+(result.message?line("Notice",result.message):"")+
    result.objectives.map(o=>`<article><h3>${esc(o.name)}</h3>`+line("Objective",o.id)+line("Graph status",o.status)+
      line("Source",o.source)+line("Outcome evidence",o.outcome_evidence)+line("Execution readiness",o.execution_readiness)+
      `<h4>Measurement instruments</h4>${list(o.measurement_instruments)}<h4>Evidence and mapping gaps</h4>${list(o.gaps)}`+
      `<h4>Caller-reported allocator observations (unverified)</h4>${list(o.allocator_observations.map(r=>r.work_id+" — "+r.reported_status+" — "+r.receipt_ref))}</article>`).join("")+
    `<h3>Controls and instruments</h3>${list(result.controls.map(c=>c.id+" — "+c.status+" — "+c.source))}`+
    `<h3>Open conflicts</h3>${list(result.conflicts.map(c=>c.from+" → "+c.to+" — "+c.q_ref+" — "+(c.detail??"")))}`+
    `<h3>Validator warnings</h3>${list(result.validation_warnings)}</section>`;
}
