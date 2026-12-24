// E3.4 isolated recovery fixture. Prior protocol unchanged.
import {schema as prior,jobKeys,jobOK,same,exact,validTime,verifyEnvelope} from './external-protocol.mjs';
export const providerSchema=prior+`
CREATE TABLE fences(id TEXT PRIMARY KEY,binding TEXT NOT NULL,principal TEXT NOT NULL,generation INTEGER NOT NULL,expires INTEGER NOT NULL,sealed_at INTEGER NOT NULL);`;
export const journalSchema=`CREATE TABLE handoffs(id TEXT PRIMARY KEY,job TEXT NOT NULL,started_at INTEGER NOT NULL);
CREATE TABLE observations(seq INTEGER PRIMARY KEY AUTOINCREMENT,id TEXT NOT NULL,nonce TEXT UNIQUE NOT NULL,state TEXT NOT NULL,event_at INTEGER NOT NULL,receipt TEXT NOT NULL,FOREIGN KEY(id) REFERENCES handoffs(id));`;
export const keys=[...jobKeys,'issuer','nonce','state','event_at','observed_at'];
export async function validate(j,e,key,nonce,started,now){
 if(!jobOK(j)||!validTime(started)||!validTime(now)||now<started)return null;
 if(!await verifyEnvelope(e,key,keys))return null;
 const b=e.body;
 if(!same(b,j)||b.issuer!=='fixture-observer'||b.nonce!==nonce||!validTime(b.observed_at)||b.observed_at<started||b.observed_at>now||now-b.observed_at>30)return null;
 if(b.state==='ABSENT'||b.state==='PENDING')return b.event_at===0?b:null;
 if(!['EFFECT','SEALED_NO_EFFECT'].includes(b.state)||!validTime(b.event_at)||b.event_at<started||b.event_at>b.observed_at)return null;
 return b;
}
export function disposition(rows){
 const effects=rows.filter(r=>r.state==='EFFECT'),seals=rows.filter(r=>r.state==='SEALED_NO_EFFECT');
 if((effects.length&&seals.length)||new Set(effects.map(r=>r.event_at)).size>1||new Set(seals.map(r=>r.event_at)).size>1)return 'CONFLICT_HOLD';
 if(effects.length)return 'OBSERVED_EFFECT';
 if(seals.length)return 'SEALED_NO_EFFECT';
 return 'UNKNOWN_HOLD';
}
