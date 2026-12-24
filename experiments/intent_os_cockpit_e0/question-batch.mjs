// Offline advisory specimen; input evidence flags are synthetic, not authenticated.
export function questionBatch(candidates, resolved = [], cap = 1) {
  if (!Array.isArray(candidates) || candidates.length > 200 ||
      !Array.isArray(resolved) || !resolved.every(x => typeof x === "string" && x.trim()) ||
      !Number.isInteger(cap) || cap < 0 || cap > 3) return {status:"HOLD_INPUT", questions:[], authority_effect:"NONE"};
  const known = new Set(resolved), ids = new Set();
  for (const q of candidates) {
    if (!q || typeof q.id !== "string" || !q.id.trim() || ids.has(q.id) ||
        !Array.isArray(q.requires) || !q.requires.every(x=>typeof x==="string" && x.trim()) ||
        typeof q.prompt !== "string" || !q.prompt.trim() ||
        typeof q.material !== "boolean" || typeof q.permitted !== "boolean" ||
        typeof q.evidence_checked !== "boolean" || typeof q.routing_gate !== "boolean" ||
        !Number.isFinite(q.priority)) return {status:"HOLD_INPUT",questions:[],authority_effect:"NONE"};
    ids.add(q.id);
  }
  const eligible = candidates.filter(q => q.material && q.permitted && q.evidence_checked &&
    !known.has(q.id) && q.requires.every(x=>known.has(x)))
    .sort((a,b)=>b.priority-a.priority || (a.id<b.id?-1:a.id>b.id?1:0));
  const gate = eligible.find(q=>q.routing_gate);
  const selected = cap===0 ? [] : gate ? [gate] : eligible.slice(0,cap);
  return {status:"ADVISORY_ONLY",questions:selected.map(({id,prompt})=>({id,prompt})),authority_effect:"NONE"};
}
