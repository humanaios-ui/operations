import { createHash } from 'node:crypto';
// Offline review fixture only. This module is not an importer or an authority gate.
const fields=['schema','schema_version','non_authoritative','disclaimer','generated_at','draft_revision','purpose','artist','design_variant','lesson_id','proposed_uses','artifacts','rights','license_granted','recording','product_capture','publication','authority_effect','real_pilot','receipt'];
const disclaimer='FICTIONAL / UNVERIFIED — UNSIGNED NON-AUTHORITATIVE DRAFT. No license, receipt, identity, or publication approval.';
const uses=['portfolio','flta_promo','artist_promo','education','adaptation','virtual_studio','merchandise','ai_training'];
const kinds=['art','capture','frame','lesson','sound','video'];
const max=4*1024*1024;
const exact=(o,keys)=>o!==null&&typeof o==='object'&&!Array.isArray(o)&&Object.keys(o).length===keys.length&&keys.every(k=>Object.hasOwn(o,k));
const result=(state,reason)=>({state,reason,accepted:false,dispatch:false,authority_effect:'NONE'});
export function quarantineDraft(m,companions,expected){
  const reject=r=>result('REJECT',r);
  if(!exact(m,fields)||m.schema!=='flta-studio-e0'||m.schema_version!==2||m.non_authoritative!==true||m.disclaimer!==disclaimer||m.artist!=='fictional:Lumen Vey'||m.rights!=='UNVERIFIED'||m.license_granted!==false||m.recording!=='NONE'||m.product_capture!=='NOT_LIVE'||m.publication!=='HOLD'||m.authority_effect!=='NONE'||m.real_pilot!=='HOLD'||m.receipt!=='NONE')return reject('SCHEMA_OR_AUTHORITY');
  if(!Number.isSafeInteger(m.draft_revision)||m.draft_revision<0||!['flta','artist'].includes(m.purpose)||![0,1,2].includes(m.design_variant)||!['space','line','shape'].includes(m.lesson_id)||typeof m.generated_at!=='string'||!/^\d{4}-\d\d-\d\dT\d\d:\d\d:\d\d\.\d{3}Z$/.test(m.generated_at)||!Number.isFinite(Date.parse(m.generated_at))||new Date(m.generated_at).toISOString()!==m.generated_at)return reject('INVALID_FIELDS');
  if(!exact(expected,['draft_revision','purpose','design_variant','lesson_id'])||Object.keys(expected).some(k=>m[k]!==expected[k]))return reject('STALE_OR_WRONG_CONTEXT');
  if(!Array.isArray(m.proposed_uses)||m.proposed_uses.length>uses.length||new Set(m.proposed_uses).size!==m.proposed_uses.length||!m.proposed_uses.every(x=>uses.includes(x)))return reject('INVALID_USES');
  if(!Array.isArray(m.artifacts)||m.artifacts.length<1||m.artifacts.length>kinds.length||!(companions instanceof Map)||companions.size!==m.artifacts.length)return reject('MISSING_OR_EXTRA_ARTIFACTS');
  const seen=new Set();for(const a of m.artifacts){if(!exact(a,['kind','bytes','sha256','digest_status'])||!kinds.includes(a.kind)||seen.has(a.kind)||!Number.isSafeInteger(a.bytes)||a.bytes<1||a.bytes>max||a.digest_status!=='MATCHABLE'||typeof a.sha256!=='string'||!/^[a-f0-9]{64}$/.test(a.sha256))return reject('INVALID_OR_UNKNOWN_DIGEST');seen.add(a.kind);const b=companions.get(a.kind);if(!Buffer.isBuffer(b)||b.length!==a.bytes||createHash('sha256').update(b).digest('hex')!==a.sha256)return reject('BYTE_MISMATCH')}
  return result('QUARANTINE','BYTE_MATCH_ONLY_UNVERIFIED');
}
