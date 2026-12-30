// PROVENANCE-AUTHORITY-E0 native port. SYNTHETIC ONLY.
// These public fixture keys are NOT a real trust registry. No signing key imported.
const KEYS=Object.freeze({studio:'bbc2b24f2fcbc062845311e9a800e8c98ccfe426e327f030f83b58782a5646ca',artist:'3dbbfc7cbd22aae8f2f70529d852b936eb9f20ed551a25e870ae54cf62c8671e'});
const D='146d8b385c9084096219a66b06a054aaea7262335b510a2ef38d6dc80d421d8c';
// Only verifier-supplied whole UTC epoch seconds are accepted. No default.
export const validClock=s=>Number.isSafeInteger(s)&&s>0&&s<=253402300799;
const NONCE='fixture-challenge-01',SUBJECT='fictional:Lumen Vey',AID='VHS-LESSON-SPACE-E0';
const ORIGIN=Object.freeze({schema:'synthetic-origin-v1',issuer:'studio',subject:SUBJECT,asset_id:AID,digest:D,revision:1});
const GRANT=Object.freeze({schema:'synthetic-grant-v1',issuer:'artist',subject:SUBJECT,grant_id:'fixture-grant-01',asset_id:AID,digest:D,revision:1,recipient:'fictional:FLTA-education',action:'EDUCATIONAL_REUSE',runtime:'fictional:controlled-studio',not_before:'2026-12-01T00:00:00Z',expires:'2026-12-31T00:00:00Z'});
const obj=x=>x!==null&&typeof x==='object'&&!Array.isArray(x);
const exact=(x,ks)=>obj(x)&&Object.keys(x).length===ks.length&&ks.every(k=>Object.hasOwn(x,k));
const enc=new TextEncoder();
function asciiString(x){return JSON.stringify(x).replace(/[\u007f-\uffff]/g,c=>'\\u'+c.charCodeAt(0).toString(16).padStart(4,'0'))}
// Python E0 json.dumps(sort_keys=True,separators=(',',':'),ensure_ascii=True).
// Supported fixture subset: safe integers, strings, booleans, null, arrays, ASCII
// object keys. Non-ASCII keys, float values and deep objects fail closed rather
// than silently use a different signature encoding.
export function canonical(x,depth=0){
 if(depth>16)throw Error('depth');
 if(x===null||typeof x==='boolean')return JSON.stringify(x);
 if(typeof x==='string')return asciiString(x);
 if(typeof x==='number'&&Number.isSafeInteger(x)&&!Object.is(x,-0))return String(x);
 if(Array.isArray(x))return '['+x.map(v=>canonical(v,depth+1)).join(',')+']';
 if(obj(x)){const ks=Object.keys(x).sort();if(ks.some(k=>/[^\x20-\x7e]/.test(k)))throw Error('key');return '{'+ks.map(k=>asciiString(k)+':'+canonical(x[k],depth+1)).join(',')+'}'}
 throw Error('unsupported value');
}
function unhex(s,max=8192){if(typeof s!=='string'||s.length%2||s.length>max*2||!/^[0-9a-f]*$/i.test(s))throw Error('hex');return Uint8Array.from(s.match(/../g)||[],v=>parseInt(v,16))}
const hex=b=>Array.from(new Uint8Array(b),v=>v.toString(16).padStart(2,'0')).join('');
const sha=async b=>hex(await crypto.subtle.digest('SHA-256',b));
const equal=(a,b)=>canonical(a)===canonical(b);
async function proof(p,role){
 if(!exact(p,['body','signature']))return 'HOLD';
 if(!obj(p.body)||p.body.issuer!==role)return 'DENY';
 let sig,bytes;
 try{sig=unhex(p.signature,64);if(sig.length!==64)return 'DENY';bytes=enc.encode(canonical(p.body))}catch{return 'DENY'}
 // A platform crypto failure is not a signature mismatch. Throw to the
 // outer HOLD boundary; never fall back to a weaker algorithm.
 const key=await crypto.subtle.importKey('raw',unhex(KEYS[role],32),{name:'Ed25519'},false,['verify']);
 return await crypto.subtle.verify({name:'Ed25519'},key,sig,bytes)?'OK':'DENY';
}
function dt(x){
 // Deliberately narrow fixture timestamp format, not a general Python
 // datetime parser. Round-trip rejects impossible dates/normalization.
 if(typeof x!=='string'||!/^\d{4}-\d\d-\d\dT\d\d:\d\d:\d\dZ$/.test(x))throw Error('time');
 const n=Date.parse(x);if(!Number.isFinite(n)||new Date(n).toISOString()!==x.replace('Z','.000Z'))throw Error('time');return n;
}
// Read only from a grant that the policy has already cryptographically verified.
export function signedWindow(grant){const notBefore=dt(grant.body.not_before)/1000,expires=dt(grant.body.expires)/1000;if(!validClock(notBefore)||!validClock(expires)||notBefore>=expires)throw Error('invalid signed window');return {notBefore,expires}}
export async function check(packet,request,trust,nowSeconds){
 try{
  if(!validClock(nowSeconds))return ['HOLD','CLOCK_INVALID'];
  const nowMs=nowSeconds*1000;
  if(!exact(packet,['bytes','digest','origin','grant'])||!exact(request,['asset_id','recipient','action','runtime'])||Object.values(request).some(v=>typeof v!=='string'))return ['DENY','PACKET_SHAPE'];
  let b;try{b=unhex(packet.bytes)}catch{return ['DENY','INTEGRITY']}
  if(await sha(b)!==D||packet.digest!==D)return ['DENY','INTEGRITY'];
  if(!obj(trust)||trust.available!==true)return ['HOLD','TRUST_STATE_UNKNOWN'];
  for(const [field,role] of [['origin','studio'],['grant','artist']]){
   const r=await proof(packet[field],role);if(r!=='OK')return [r,field.toUpperCase()+'_PROOF'];
  }
  const o=packet.origin.body,g=packet.grant.body;
  if(!equal(o,ORIGIN))return ['DENY','ORIGIN_BINDING'];
  if(!exact(g,Object.keys(GRANT))||['schema','issuer','subject','grant_id','asset_id','digest','revision'].some(k=>g[k]!==GRANT[k]))return ['DENY','GRANT_BINDING'];
  if(['asset_id','recipient','action','runtime'].some(k=>g[k]!==request[k]))return ['DENY','SCOPE'];
  try{if(!(dt(g.not_before)<=nowMs&&nowMs<dt(g.expires)))return ['DENY','TIME']}catch{return ['DENY','TIME_FORMAT']}
  if(trust.revocation_current!==true||!Array.isArray(trust.revoked)||trust.revoked.some(x=>typeof x!=='string'))return ['HOLD','REVOCATION_UNKNOWN'];
  if(trust.revoked.includes(g.grant_id))return ['DENY','REVOKED'];
  if(trust.observed_nonce===null||trust.observed_nonce===undefined)return ['HOLD','OBSERVATION_MISSING'];
  if(trust.observed_nonce!==NONCE||trust.consumed!==false)return ['DENY','REPLAY_CONTEXT'];
  const response=trust.challenge_response,r=await proof(response,'studio');if(r!=='OK')return [r,'CHALLENGE_PROOF'];
  const expected={schema:'synthetic-challenge-v1',issuer:'studio',nonce:NONCE,asset_id:AID,digest:packet.digest,grant_digest:await sha(enc.encode(canonical(packet.grant))),recipient:request.recipient,runtime:request.runtime,action:request.action};
  if(!equal(response.body,expected))return ['DENY','CHALLENGE_BINDING'];
  return ['ELIGIBLE_SYNTHETIC_ONLY','SCOPED_TEST_GRANT'];
 }catch{return ['HOLD','VERIFICATION_UNAVAILABLE']}
}
