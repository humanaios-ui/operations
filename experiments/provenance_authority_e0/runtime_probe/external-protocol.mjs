// Synthetic protocol only. No production keys or provider.
export const exact=(o,ks)=>o!==null&&typeof o==='object'&&!Array.isArray(o)&&Object.keys(o).length===ks.length&&ks.every(k=>Object.hasOwn(o,k));
export const validTime=t=>Number.isSafeInteger(t)&&t>0&&t<=253402300799;
export const hex=b=>Array.from(new Uint8Array(b),v=>v.toString(16).padStart(2,'0')).join('');
export const decode=s=>{if(typeof s!=='string'||s.length!==128||!/^[0-9a-f]+$/.test(s))throw Error('sig');return Uint8Array.from(s.match(/../g),v=>parseInt(v,16))};
export const bytes=o=>new TextEncoder().encode(JSON.stringify(Object.fromEntries(Object.keys(o).sort().map(k=>[k,o[k]]))));
export const jobKeys=['id','binding','principal','generation','expires'];
export const jobOK=j=>exact(j,jobKeys)&&[j.id,j.binding,j.principal].every(v=>typeof v==='string'&&/^[0-9a-f]{64}$/.test(v))&&Number.isSafeInteger(j.generation)&&j.generation>0&&validTime(j.expires);
export const same=(a,b)=>jobKeys.every(k=>a[k]===b[k]);
export async function verifyEnvelope(e,key,keys){try{
 if(!exact(e,['body','signature'])||!exact(e.body,keys))return false;
 const k=await crypto.subtle.importKey('jwk',JSON.parse(key),{name:'Ed25519'},false,['verify']);
 return await crypto.subtle.verify('Ed25519',k,decode(e.signature),bytes(e.body));
}catch{return false}}
export async function signEnvelope(body,key){
 const k=await crypto.subtle.importKey('jwk',JSON.parse(key),{name:'Ed25519'},false,['sign']);
 return {body,signature:hex(await crypto.subtle.sign('Ed25519',k,bytes(body)))};
}

export const schema=`CREATE TABLE authority (id TEXT PRIMARY KEY,binding TEXT NOT NULL,principal TEXT NOT NULL,generation INTEGER NOT NULL,expires INTEGER NOT NULL,current INTEGER NOT NULL,revoked INTEGER NOT NULL);
CREATE TABLE effects (id TEXT PRIMARY KEY,binding TEXT NOT NULL,principal TEXT NOT NULL,generation INTEGER NOT NULL,expires INTEGER NOT NULL,performed_at INTEGER NOT NULL);`;
