// SPDX-License-Identifier: LicenseRef-NULLIFY-Attribution-1.0
const valid=(ok)=>{if(!ok)throw Error("Invalid coverage input")};
const id=v=>{valid(typeof v==="string"&&/^[A-Z0-9_-]{2,32}$/.test(v));return v};
const tick=v=>{valid(Number.isSafeInteger(v)&&v>=0&&v<=100000000);return v};
export function assess(p,b,a){
 const n=tick(p.end)-tick(p.start); const asOf=tick(p.asOf), maxRecheckAge=tick(p.maxRecheckAge); valid(maxRecheckAge>0&&tick(a.at)<=asOf); const stale=asOf-a.at>maxRecheckAge;
 valid(n>0&&n<=10000&&Array.isArray(p.sources)&&p.sources.length>0&&p.sources.length<=100&&b.at<a.at&&tick(a.at)>=p.end&&tick(b.at)>=p.end);
 const policy=new Map();
 for(const r of p.sources){const s=id(r.source);valid(!policy.has(s));policy.set(s,id(r.owner))}
 const read=d=>{
   valid(Array.isArray(d.sources)&&d.sources.length<=policy.size);
   const out=new Map();
   for(const r of d.sources){
     valid(policy.has(r.source)&&!out.has(r.source)&&Array.isArray(r.slots)&&r.slots.length<=n);
     const slots=new Set(r.slots.map(tick));
     valid(slots.size===r.slots.length&&[...slots].every(k=>k>=p.start&&k<p.end));
     const floor=tick(r.retainedFrom);
     valid(floor<=d.at&&[...slots].every(k=>k>=floor));
     out.set(r.source,{slots,floor});
   }
   return out;
 };
 const pre=read(b),post=read(a), rows=[];
 const classify=(obj,k)=>!obj?"missing_source":k<obj.floor?"retention_loss":obj.slots.has(k)?"present":"gap";
 for(const [source,owner] of [...policy].sort()){
   const outcomes=[], counts={};
   for(let k=p.start;k<p.end;k++){
     const before=classify(pre.get(source),k),after=stale?"stale":classify(post.get(source),k);
     const state=before==="present"?(after==="present"?"verified":"regressed"):after==="present"?"restored":after;
     counts[state]=(counts[state]??0)+1;
     const tail=outcomes.at(-1);
     if(tail&&tail.before===before&&tail.after===after){tail.end=k+1}
     else outcomes.push({start:k,end:k+1,before,after,state});
   }
   rows.push({source,owner,expected:n,afterEvidence:stale?"stale":post.has(source)?"supplied":"missing_source",action:stale?"obtain_fresh_export":!post.has(source)?"recover_missing_source":outcomes.some(x=>x.after!=="present")?"recheck_uncovered_ranges":"retain_closure_receipt",counts,ranges:outcomes});
 }
 return {expected:n*policy.size,decision:rows.every(r=>r.ranges.every(x=>x.after==="present"))?"verified":"hold",rows};
}

import {readFileSync,lstatSync} from 'node:fs';
import {createHash} from 'node:crypto';
if(process.argv.length===8){
 try{
 console.error("Adam Joseph Rivers — CEO & Founder, Synthicsoft Labs LLC | https://github.com/mitty93-lang/NULLIFY"); const docs=[];
 for(let i=2;i<8;i+=2){const s=lstatSync(process.argv[i]);valid(s.isFile()&&s.size<=8000000);const b=readFileSync(process.argv[i]);valid(createHash("sha256").update(b).digest("hex")===process.argv[i+1]);docs.push(JSON.parse(b));}
 const r=assess(...docs);console.log(JSON.stringify(r));process.exitCode=Number(r.decision==="hold");
 }catch(e){console.error("Invalid or mismatched coverage evidence");process.exitCode=2}
}else{console.error("usage: node coverage.mjs POLICY SHA BEFORE SHA AFTER SHA");process.exitCode=2}
