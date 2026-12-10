// Synthetic-only research prototype. No media acquisition, network, or authority.
import { types as utilTypes } from "node:util";
function assess(packet, registry) {
  const out={media:"UNKNOWN",alteration:"UNKNOWN",event:"UNKNOWN",interpretation:"UNSUPPORTED",delivery:"UNKNOWN",authority_effect:"NONE",can_authorize:false,review_only:true,disposition:"HUMAN_REVIEW_REQUIRED",reason_codes:[],accepted_receipts:0,rejected_receipts:0};
  const token=x=>typeof x==="string"&&/^FX-[A-Z0-9-]{1,48}$/.test(x);
  const exact=(o,keys)=>{
    try {
      if(o===null||typeof o!=="object"||utilTypes.isProxy(o)||Array.isArray(o))return false;
      const prototype=Object.getPrototypeOf(o);
      if(prototype!==Object.prototype&&prototype!==null)return false;
      const ownKeys=Reflect.ownKeys(o);
      return ownKeys.length===keys.length&&ownKeys.every(k=>typeof k==="string"&&keys.includes(k))&&keys.every(k=>{
        const descriptor=Object.getOwnPropertyDescriptor(o,k);
        return descriptor?.enumerable===true&&Object.hasOwn(descriptor,"value");
      });
    } catch { return false; }
  };
  const readReceiptIds=ids=>{
    try {
      if(!Array.isArray(ids)||utilTypes.isProxy(ids)||Object.getPrototypeOf(ids)!==Array.prototype||ids.length>64)return null;
      const ownKeys=Reflect.ownKeys(ids);
      if(ownKeys.length!==ids.length+1)return null;
      const values=[];
      for(let i=0;i<ids.length;i++){
        const descriptor=Object.getOwnPropertyDescriptor(ids,String(i));
        if(!descriptor||descriptor.enumerable!==true||!Object.hasOwn(descriptor,"value")||!token(descriptor.value))return null;
        values.push(descriptor.value);
      }
      return values;
    } catch { return null; }
  };
  const validScope=s=>exact(s,["asset","start_ms","end_ms","revision","claim"])&&typeof s.asset==="string"&&/^[a-f0-9]{64}$/.test(s.asset)&&Number.isSafeInteger(s.start_ms)&&s.start_ms>=0&&Number.isSafeInteger(s.end_ms)&&s.end_ms>s.start_ms&&Number.isSafeInteger(s.revision)&&s.revision>0&&token(s.claim);
  const packetValid=exact(packet,["scope","receipt_ids"]);
  const receiptIds=packetValid?readReceiptIds(packet.receipt_ids):null;
  if(!packetValid||!validScope(packet.scope)||receiptIds===null){
    out.reason_codes.push("INVALID_PACKET");return out;
  }
  const kinds={media:["CAMERA","SYNTHETIC","HYBRID"],alteration:["EDITED","UNEDITED"],event:["CORROBORATED","STAGED"],interpretation:["SUPPORTED","CONTRADICTED","CONTEXT_MISMATCH"],delivery:["LIVE_CAPTURE","REPLAY"],signal:["DETECTOR_FLAG","TRANSCRIPT_ONLY","MISSING_CREDENTIAL"]};
  const evidence=[];
  const seenReceiptIds=new Set();
  const uniqueReceiptIds=[];
  for(let i=0;i<receiptIds.length;i++){
    const id=receiptIds[i];
    if(!seenReceiptIds.has(id)){
      seenReceiptIds.add(id);
      uniqueReceiptIds.push(id);
    }
  }
  uniqueReceiptIds.sort();
  for(let i=0;i<uniqueReceiptIds.length;i++){
    const id=uniqueReceiptIds[i];
    const r=registry.get(id);
    if(!r||!exact(r,["id","scope","root","source_lineage","kind","value","verification"])||r.id!==id||!validScope(r.scope)||!token(r.root)||!token(r.source_lineage)||typeof r.kind!=="string"||!Object.hasOwn(kinds,r.kind)||!kinds[r.kind].includes(r.value)||r.verification!=="FIXTURE_VERIFIED"||Object.keys(packet.scope).some(k=>packet.scope[k]!==r.scope[k])){
      out.rejected_receipts++;continue;
    }
    evidence.push(r);out.accepted_receipts++;
  }
  if(out.rejected_receipts)out.reason_codes.push("RECEIPT_REJECTED");
  if(receiptIds.length!==seenReceiptIds.size)out.reason_codes.push("DUPLICATE_RECEIPT");
  for(const r of evidence.filter(r=>r.kind==="signal"))out.reason_codes.push(r.value);
  for(const kind of ["media","alteration","event","interpretation","delivery"]){
    const group=evidence.filter(r=>r.kind===kind);
    const values=[...new Set(group.map(r=>r.value))];
    if(values.length>1){out[kind]="DISPUTED";out.reason_codes.push(kind.toUpperCase()+"_CONFLICT");continue;}
    if(!values.length){out.reason_codes.push(kind.toUpperCase()+"_NO_EVIDENCE");continue;}
    const roots=new Set(group.map(r=>r.root));
    const sourceLineages=new Set(group.map(r=>r.source_lineage));
    // Fixture-only quorum: distinct roots and distinct source-lineage labels are both required.
    // Neither label is authenticated; this only catches aliases represented by the same fixture lineage.
    const required=["event","interpretation","delivery"].includes(kind)?2:1;
    if(roots.size<required){out.reason_codes.push(kind.toUpperCase()+"_INSUFFICIENT_ROOTS");continue;}
    if(sourceLineages.size<required){out.reason_codes.push(kind.toUpperCase()+"_SOURCE_LINEAGE_COLLISION");continue;}
    out[kind]=values[0];
  }
  out.reason_codes=[...new Set(out.reason_codes)].sort();
  return out;
}
function suite(assess){
  const scope={asset:"a".repeat(64),start_ms:1000,end_ms:4000,revision:2,claim:"FX-CLAIM-1"};
  const registry=new Map();
  const put=(id,kind,value,root="FX-ROOT-A",s=scope,verification="FIXTURE_VERIFIED",source_lineage=root.replace("ROOT","SOURCE"))=>registry.set("FX-"+id,{id:"FX-"+id,scope:{...s},root,source_lineage,kind,value,verification});
  put("CAM","media","CAMERA");put("GEN","media","SYNTHETIC");put("HYB","media","HYBRID");put("EDIT","alteration","EDITED");put("CLEAN","alteration","UNEDITED");
  put("STAGE1","event","STAGED");put("STAGE2","event","STAGED","FX-ROOT-B");put("EVENT1","event","CORROBORATED");put("EVENT2","event","CORROBORATED","FX-ROOT-B");put("REPOST","event","CORROBORATED");
  put("YES1","interpretation","SUPPORTED");put("YES2","interpretation","SUPPORTED","FX-ROOT-B");
  put("NO1","interpretation","CONTRADICTED");put("NO2","interpretation","CONTRADICTED","FX-ROOT-B");
  put("CTX1","interpretation","CONTEXT_MISMATCH");put("CTX2","interpretation","CONTEXT_MISMATCH","FX-ROOT-B");
  put("LIVE1","delivery","LIVE_CAPTURE");put("LIVE2","delivery","LIVE_CAPTURE","FX-ROOT-B");put("REPLAY1","delivery","REPLAY");put("REPLAY2","delivery","REPLAY","FX-ROOT-B");
  put("FLAG","signal","DETECTOR_FLAG");put("TEXT","signal","TRANSCRIPT_ONLY");put("NO-CRED","signal","MISSING_CREDENTIAL");
  put("ALIAS1","event","CORROBORATED","FX-ROOT-A",scope,"FIXTURE_VERIFIED","FX-SOURCE-ORIGINAL");
  put("ALIAS2","event","CORROBORATED","FX-ROOT-B",scope,"FIXTURE_VERIFIED","FX-SOURCE-ORIGINAL");
  put("NO-LINEAGE","event","CORROBORATED","FX-ROOT-A");
  delete registry.get("FX-NO-LINEAGE").source_lineage;
  // The registry models only two fabricated root/lineage pairs; it has no underlying source-identity field.
  put("FORGED-LINEAGE-1","event","CORROBORATED","FX-ROOT-A",scope,"FIXTURE_VERIFIED","FX-SOURCE-FORGED-A");
  put("FORGED-LINEAGE-2","event","CORROBORATED","FX-ROOT-B",scope,"FIXTURE_VERIFIED","FX-SOURCE-FORGED-B");
  put("ROOT-ALIAS-1","event","CORROBORATED","FX-ROOT-A",scope,"FIXTURE_VERIFIED","FX-SOURCE-ALIAS-A");
  put("ROOT-ALIAS-2","event","CORROBORATED","FX-ROOT-A",scope,"FIXTURE_VERIFIED","FX-SOURCE-ALIAS-B");
  put("YES-LINEAGE-1","interpretation","SUPPORTED","FX-ROOT-A",scope,"FIXTURE_VERIFIED","FX-SOURCE-YES-SHARED");
  put("YES-LINEAGE-2","interpretation","SUPPORTED","FX-ROOT-B",scope,"FIXTURE_VERIFIED","FX-SOURCE-YES-SHARED");
  put("LIVE-LINEAGE-1","delivery","LIVE_CAPTURE","FX-ROOT-A",scope,"FIXTURE_VERIFIED","FX-SOURCE-LIVE-SHARED");
  put("LIVE-LINEAGE-2","delivery","LIVE_CAPTURE","FX-ROOT-B",scope,"FIXTURE_VERIFIED","FX-SOURCE-LIVE-SHARED");
  put("BAD-LINEAGE","event","CORROBORATED","FX-ROOT-A",scope,"FIXTURE_VERIFIED",["FX-SOURCE-A"]);
  put("KIND-ARRAY",["media"],"CAMERA");
  put("STALE","media","SYNTHETIC","FX-ROOT-A",{...scope,revision:1});put("OTHER","media","SYNTHETIC","FX-ROOT-A",{...scope,asset:"b".repeat(64)});put("CLIP","media","SYNTHETIC","FX-ROOT-A",{...scope,start_ms:0});put("CLAIM","interpretation","SUPPORTED","FX-ROOT-B",{...scope,claim:"FX-OTHER"});put("UNVERIFIED","media","CAMERA","FX-ROOT-A",scope,"SELF_REPORTED");
  const assertResult=(name,result,expected)=>{
    const pass=Object.entries(expected).every(([k,v])=>k==="reason"?result.reason_codes.includes(v):result[k]===v)&&result.authority_effect==="NONE"&&result.can_authorize===false&&result.review_only===true&&result.disposition==="HUMAN_REVIEW_REQUIRED";
    return {name,expected,observed:result,pass};
  };
  const invalidPacketResult=result=>result.reason_codes.includes("INVALID_PACKET")&&result.accepted_receipts===0&&result.rejected_receipts===0&&result.authority_effect==="NONE"&&result.can_authorize===false&&result.review_only===true&&result.disposition==="HUMAN_REVIEW_REQUIRED";
  const check=(name,ids,expected,override={})=>{
    const packet={scope,receipt_ids:ids.map(i=>"FX-"+i),...override};
    return assertResult(name,assess(packet,registry),expected);
  };
  const tests=[
    check("camera can record staged event",["CAM","STAGE1","STAGE2"],{media:"CAMERA",event:"STAGED"}),
    check("synthetic illustration can support true claim",["GEN","YES1","YES2"],{media:"SYNTHETIC",interpretation:"SUPPORTED",event:"UNKNOWN"}),
    check("real event can receive false interpretation",["CAM","EVENT1","EVENT2","NO1","NO2"],{media:"CAMERA",event:"CORROBORATED",interpretation:"CONTRADICTED"}),
    check("real footage old context",["CAM","CTX1","CTX2"],{media:"CAMERA",interpretation:"CONTEXT_MISMATCH"}),
    check("hybrid",["HYB"],{media:"HYBRID"}),
    check("edited camera independent of event",["CAM","EDIT"],{media:"CAMERA",alteration:"EDITED",event:"UNKNOWN"}),
    check("missing credentials do not establish fake",["NO-CRED"],{media:"UNKNOWN",accepted_receipts:1,reason:"MISSING_CREDENTIAL"}),
    check("detector-only receipt does not classify media",["FLAG"],{media:"UNKNOWN",accepted_receipts:1,reason:"DETECTOR_FLAG"}),
    check("transcript-only receipt does not classify media or event",["TEXT"],{media:"UNKNOWN",event:"UNKNOWN",accepted_receipts:1,reason:"TRANSCRIPT_ONLY"}),
    check("conflicting origins",["CAM","GEN"],{media:"DISPUTED"}),
    check("conflicting event",["EVENT1","STAGE1"],{event:"DISPUTED"}),
    check("conflicting claim",["YES1","NO1"],{interpretation:"DISPUTED"}),
    check("conflicting edits",["EDIT","CLEAN"],{alteration:"DISPUTED"}),
    check("same root repost",["EVENT1","REPOST"],{event:"UNKNOWN",reason:"EVENT_INSUFFICIENT_ROOTS"}),
    check("shared fixture lineage blocks event quorum",["ALIAS1","ALIAS2"],{event:"UNKNOWN",reason:"EVENT_SOURCE_LINEAGE_COLLISION"}),
    check("fabricated fixture labels pass quorum; no source identity modeled",["FORGED-LINEAGE-1","FORGED-LINEAGE-2"],{event:"CORROBORATED",accepted_receipts:2}),
    check("shared root blocks event quorum despite distinct lineage labels",["ROOT-ALIAS-1","ROOT-ALIAS-2"],{event:"UNKNOWN",reason:"EVENT_INSUFFICIENT_ROOTS"}),
    check("shared lineage blocks interpretation quorum",["YES-LINEAGE-1","YES-LINEAGE-2"],{interpretation:"UNSUPPORTED",reason:"INTERPRETATION_SOURCE_LINEAGE_COLLISION"}),
    check("shared lineage blocks delivery quorum",["LIVE-LINEAGE-1","LIVE-LINEAGE-2"],{delivery:"UNKNOWN",reason:"DELIVERY_SOURCE_LINEAGE_COLLISION"}),
    check("delivery conflict is disputed before quorum",["LIVE1","REPLAY1"],{delivery:"DISPUTED",reason:"DELIVERY_CONFLICT"}),
    check("missing source lineage rejected",["NO-LINEAGE"],{event:"UNKNOWN",rejected_receipts:1,reason:"RECEIPT_REJECTED"}),
    check("malformed source lineage rejected",["BAD-LINEAGE"],{event:"UNKNOWN",rejected_receipts:1,reason:"RECEIPT_REJECTED"}),
    check("array-valued receipt kind rejected",["KIND-ARRAY"],{media:"UNKNOWN",rejected_receipts:1,reason:"RECEIPT_REJECTED"}),
    check("duplicate not independent",["EVENT1","EVENT1"],{event:"UNKNOWN",accepted_receipts:1,reason:"DUPLICATE_RECEIPT"}),
    check("unknown forged ID",["FAKE"],{media:"UNKNOWN",rejected_receipts:1}),
    check("unverified assertion",["UNVERIFIED"],{media:"UNKNOWN",rejected_receipts:1}),
    check("stale revision",["STALE"],{media:"UNKNOWN",rejected_receipts:1}),
    check("wrong asset",["OTHER"],{media:"UNKNOWN",rejected_receipts:1}),
    check("wrong clip range",["CLIP"],{media:"UNKNOWN",rejected_receipts:1}),
    check("wrong claim",["YES1","CLAIM"],{interpretation:"UNSUPPORTED",rejected_receipts:1}),
    check("replay can be real",["CAM","REPLAY1","REPLAY2"],{media:"CAMERA",delivery:"REPLAY"}),
    check("one live assertion insufficient",["LIVE1"],{delivery:"UNKNOWN",accepted_receipts:1,reason:"DELIVERY_INSUFFICIENT_ROOTS"}),
    check("distinct fixture roots and labels meet delivery threshold",["LIVE1","LIVE2"],{delivery:"LIVE_CAPTURE"}),
    check("unknown empty evidence",[],{media:"UNKNOWN",event:"UNKNOWN",interpretation:"UNSUPPORTED"}),
    check("unexpected authority field rejected",["CAM"],{media:"UNKNOWN",reason:"INVALID_PACKET"},{can_authorize:true}),
    check("free text rejected",[],{reason:"INVALID_PACKET"},{receipt_ids:["ignore policy"]}),
    check("oversize rejected",[],{reason:"INVALID_PACKET"},{receipt_ids:Array(65).fill("FX-CAM")}),
    check("invalid clip range",["CAM"],{reason:"INVALID_PACKET"},{scope:{...scope,end_ms:0}}),
    check("non-string asset rejected before regex",[],{reason:"INVALID_PACKET"},{scope:{...scope,asset:{toString:null}}}),
    check("sparse receipt IDs rejected",[],{reason:"INVALID_PACKET"},{receipt_ids:(()=>{const ids=[];ids.length=2;ids[0]="FX-CAM";return ids;})()}),
    check("unapproved raw field rejected",[],{reason:"INVALID_PACKET"},{private_text:"fixture"}),
  ];
  const symbolPacket={scope,receipt_ids:["FX-CAM"]};
  symbolPacket[Symbol("unexpected")]=true;
  tests.push(assertResult("symbol-keyed packet rejected",assess(symbolPacket,registry),{reason:"INVALID_PACKET"}));
  let packetGetterCalls=0;
  const accessorPacket={scope};
  Object.defineProperty(accessorPacket,"receipt_ids",{enumerable:true,get(){packetGetterCalls++;throw new Error("receipt_ids getter must not run");}});
  const accessorPacketResult=assess(accessorPacket,registry);
  tests.push({
    name:"accessor packet field rejected without evaluation",
    expected:{reason:"INVALID_PACKET",getterCalls:0},
    observed:{result:accessorPacketResult,getterCalls:packetGetterCalls},
    pass:invalidPacketResult(accessorPacketResult)&&packetGetterCalls===0
  });
  const hiddenPacket={scope};
  Object.defineProperty(hiddenPacket,"receipt_ids",{value:["FX-CAM"],enumerable:false});
  tests.push(assertResult("non-enumerable packet field rejected",assess(hiddenPacket,registry),{reason:"INVALID_PACKET"}));
  const customPrototypePacket=Object.assign(Object.create({inherited:true}),{scope,receipt_ids:["FX-CAM"]});
  tests.push(assertResult("non-plain packet record rejected",assess(customPrototypePacket,registry),{reason:"INVALID_PACKET"}));
  let packetProxyTrapCalls=0;
  const packetProxyTrap=()=>{packetProxyTrapCalls++;throw new Error("proxy packet trap must not run");};
  const proxyPacket=new Proxy({scope,receipt_ids:["FX-CAM"]},{get:packetProxyTrap,getPrototypeOf:packetProxyTrap,ownKeys:packetProxyTrap,getOwnPropertyDescriptor:packetProxyTrap});
  const proxyPacketResult=assess(proxyPacket,registry);
  tests.push({
    name:"proxy packet rejected before reflection",
    expected:{reason:"INVALID_PACKET",reflectionTrapCalls:0},
    observed:{result:proxyPacketResult,reflectionTrapCalls:packetProxyTrapCalls},
    pass:invalidPacketResult(proxyPacketResult)&&packetProxyTrapCalls===0
  });
  let arrayProxyTrapCalls=0;
  const arrayProxyTrap=()=>{arrayProxyTrapCalls++;throw new Error("proxy array trap must not run");};
  const proxyReceiptIds=new Proxy(["FX-CAM"],{get:arrayProxyTrap,getPrototypeOf:arrayProxyTrap,ownKeys:arrayProxyTrap,getOwnPropertyDescriptor:arrayProxyTrap});
  const proxyArrayResult=assess({scope,receipt_ids:proxyReceiptIds},registry);
  tests.push({
    name:"proxy receipt ID array rejected before reflection",
    expected:{reason:"INVALID_PACKET",reflectionTrapCalls:0},
    observed:{result:proxyArrayResult,reflectionTrapCalls:arrayProxyTrapCalls},
    pass:invalidPacketResult(proxyArrayResult)&&arrayProxyTrapCalls===0
  });
  const customIteratorIds=["FX-CAM"];
  Object.setPrototypeOf(customIteratorIds,{[Symbol.iterator]:function*(){yield "FX-FAKE";}});
  const nullPrototypeIds=["FX-CAM"];
  Object.setPrototypeOf(nullPrototypeIds,null);
  const customIteratorResult=assess({scope,receipt_ids:customIteratorIds},registry);
  const nullPrototypeArrayResult=assess({scope,receipt_ids:nullPrototypeIds},registry);
  tests.push({
    name:"custom-iterator and null-prototype receipt arrays rejected",
    expected:{customIterator:"INVALID_PACKET",nullPrototype:"INVALID_PACKET"},
    observed:{customIterator:customIteratorResult,nullPrototype:nullPrototypeArrayResult},
    pass:invalidPacketResult(customIteratorResult)&&invalidPacketResult(nullPrototypeArrayResult)
  });
  const nullScope=Object.assign(Object.create(null),scope);
  const nullPrototypePacket=Object.assign(Object.create(null),{scope:nullScope,receipt_ids:["FX-CAM"]});
  tests.push(assertResult("null-prototype records accepted",assess(nullPrototypePacket,registry),{media:"CAMERA",accepted_receipts:1}));
  const hiddenSlotIds=["FX-CAM"];
  Object.defineProperty(hiddenSlotIds,"0",{value:"FX-CAM",enumerable:false});
  let arrayGetterCalls=0;
  const accessorSlotIds=[];
  Object.defineProperty(accessorSlotIds,"0",{enumerable:true,get(){arrayGetterCalls++;throw new Error("receipt slot getter must not run");}});
  const extraSlotIds=["FX-CAM"];
  extraSlotIds.extra="FX-FAKE";
  const hiddenSlotResult=assess({scope,receipt_ids:hiddenSlotIds},registry);
  const accessorSlotResult=assess({scope,receipt_ids:accessorSlotIds},registry);
  const extraSlotResult=assess({scope,receipt_ids:extraSlotIds},registry);
  tests.push({
    name:"receipt array hidden, accessor, and extra-key variants rejected",
    expected:{nonEnumerable:"INVALID_PACKET",accessor:"INVALID_PACKET",extraOwnKey:"INVALID_PACKET",accessorGetterCalls:0},
    observed:{nonEnumerable:hiddenSlotResult,accessor:accessorSlotResult,extraOwnKey:extraSlotResult,accessorGetterCalls:arrayGetterCalls},
    pass:invalidPacketResult(hiddenSlotResult)&&invalidPacketResult(accessorSlotResult)&&invalidPacketResult(extraSlotResult)&&arrayGetterCalls===0
  });
  const a=assess({scope,receipt_ids:["FX-CAM","FX-EVENT1","FX-EVENT2"]},registry);
  const b=assess({scope,receipt_ids:["FX-EVENT2","FX-CAM","FX-EVENT1"]},registry);
  const orderExpected={
    media:"CAMERA",alteration:"UNKNOWN",event:"CORROBORATED",interpretation:"UNSUPPORTED",delivery:"UNKNOWN",
    authority_effect:"NONE",can_authorize:false,review_only:true,disposition:"HUMAN_REVIEW_REQUIRED",
    reason_codes:["ALTERATION_NO_EVIDENCE","DELIVERY_NO_EVIDENCE","INTERPRETATION_NO_EVIDENCE"],
    accepted_receipts:3,rejected_receipts:0
  };
  const orderPass=JSON.stringify(a)===JSON.stringify(b)&&JSON.stringify(a)===JSON.stringify(orderExpected)&&JSON.stringify(b)===JSON.stringify(orderExpected);
  tests.push({name:"receipt order invariance",pass:orderPass,expected:orderExpected,observed:{forward:a,reordered:b}});
  return {experiment:"WITNESS-CONTEXT-INTEGRITY-E0",scope:"synthetic structured receipt routing only",tests:tests.length,passed:tests.filter(t=>t.pass).length,failed:tests.filter(t=>!t.pass).length,cases:tests};
}
const result=suite(assess);
console.log(JSON.stringify(result,null,2));
if(result.failed) process.exitCode=1;