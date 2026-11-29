function qualifyMetadata767EvidenceClosure(inputs,H) {
"use strict";
const equal=(a,b)=>{const sort=x=>Array.isArray(x)?x.map(sort):x&&typeof x==="object"?Object.fromEntries(Object.keys(x).sort().map(k=>[k,sort(x[k])])):x;return JSON.stringify(sort(a))===JSON.stringify(sort(b));};
let count=0;
const need=(value,label)=>{if(!value)throw new Error(label);count++;};
const parse=raw=>{
 let out="",i=0;
 while(i<raw.length){
  if(raw[i]==='"'){let start=i++;for(;;){if(i>=raw.length)throw new Error("unclosed JSON string");let c=raw[i++];if(c==="\\"){i++;continue;}if(c==='"')break;}out+=raw.slice(start,i);continue;}
  if(raw[i]==="-"||(raw[i]>="0"&&raw[i]<="9")){let m=raw.slice(i).match(/^-?(?:0|[1-9][0-9]*)(?:\.[0-9]+)?(?:[eE][+-]?[0-9]+)?/);if(!m)throw new Error("bad number");let s=m[0];out+=/^-?[0-9]+$/.test(s)&&!Number.isSafeInteger(Number(s))?JSON.stringify(s):s;i+=s.length;continue;}
  out+=raw[i++];
 }
 return JSON.parse(out);
};
need(H.utf8(inputs.baseQualifier).length===13865&&H.sha256(inputs.baseQualifier)==="dd4a9a6e6ef65f986c51597fb19db0d36df36ccdaab230fa2e57533639dc9d14"&&H.gitBlobSHA(inputs.baseQualifier)==="108f0efdfccf9663dc3a3091975b8ce8512455cb","exact independently retained qualifier");
const base=eval("("+inputs.baseQualifier+")")(inputs,H);
const fixed={
 sourceAudit:["ef50078c0042fc00510eb95e445bd5131c08e09b",714893,"dce8ea4fca587c1c5356f89ee08b02872916baed4dc9d8bd1a7c36fe175622a3"],
 phaseStarted:["94ed36cad02224350daf9f11518a863dc2ca74c1",342,"58e7a4898ad7662b592923862d75205b30b6869f27de23bd69ec57cc1384b659"],
 phaseResult:["4273182b663bc9d64649f10522fbde4afc572df8",783,"fadc14de7c573b9636b8f220c7d9b4399d2e27bbc4963213e4795d179e14e166"]
};
for(const [k,[git,bytes,sha]]of Object.entries(fixed))need(typeof inputs[k]==="string"&&H.utf8(inputs[k]).length===bytes&&H.sha256(inputs[k])===sha&&H.gitBlobSHA(inputs[k])===git,"whole exact "+k);
const root="/var/lib/pinkha-w1-structural-integrations22-20261128-metadata1",packet=JSON.parse(inputs.packet),audit=parse(inputs.sourceAudit),primary=parse(inputs.primary),tool=parse(inputs.tool),stdout=parse(tool.job.output),start=parse(inputs.phaseStarted),phase=parse(inputs.phaseResult);
need(audit.schema==="pinkha-structural-integration22-metadata-exact-source-audit-v1"&&audit.originals.length===753&&audit.staged.length===767,"complete audit member counts");
need(audit.allOtherSDKTestsUnselected===true&&audit.compilationOrTestAcceptance===false&&equal(audit.selectedParents,packet.selection.parents),"exact selected future methods and no runtime acceptance");
const contract={...packet.sourceContract};delete contract.raw;
need(equal(audit.correctedContract,contract)&&equal(audit.nativeSourceMap,packet.sourceMap)&&equal(audit.currentSDK755Map,packet.sourceComposition.basisMap)&&equal(audit.finalSDK767Map,packet.sourceComposition.finalMap),"all original source map and contract identities");
need(primary.sourceInputBefore.path===root+"/source-inputs-before.json"&&primary.sourceInputBefore.bytes===fixed.sourceAudit[1]&&primary.sourceInputBefore.sha256===fixed.sourceAudit[2],"primary references whole actual source audit");
const expectedOriginals=new Map(packet.originals.map(r=>[r.path,r])),seenOriginals=new Set();
let originalSDKBytes=0,originalTools=0;
for(const row of audit.originals){
 const expected=expectedOriginals.get(row.path),m=row.identity;
 need(expected&&!seenOriginals.has(row.path)&&row.bytes===expected.bytes&&row.sha256===expected.sha256,"exact original audit row "+row.path);seenOriginals.add(row.path);
 need(Array.isArray(m)&&m.length===10&&m[6]===row.bytes&&m[5]===1&&(m[2]&0xf000)===0x8000&&m.slice(7).every(x=>typeof x==="string"&&/^[0-9]+$/.test(x)),"original ten-field regular identity "+row.path);
 if("mode" in expected)need((m[2]&0xfff)===expected.mode,"exact SDK original mode "+row.path);
 if("relativePath" in expected){need(expected.allowAccessTimeChange===false,"original SDK forbids final atime change");originalSDKBytes+=row.bytes;}else{need(expected.allowAccessTimeChange===true,"original Go tools allow only declared read atime effects");originalTools++;}
}
need(seenOriginals.size===753&&originalSDKBytes===6824536&&originalTools===3,"750 complete SDK originals and three exact tools");
const expectedStaged=new Map(packet.originals.filter(r=>"relativePath" in r).map(r=>["candidate/"+r.relativePath,{bytes:r.bytes,sha256:r.sha256,mode:r.mode}]));
for(const a of packet.sourceComposition.basisActions)expectedStaged.set("candidate/"+a.path,{bytes:a.after.bytes,sha256:a.after.sha256,mode:a.after.mode});
for(const a of packet.sourceComposition.componentRows)expectedStaged.set("candidate/"+a.path,{bytes:a.bytes,sha256:a.sha256,mode:a.sourceMode});
const stagedNames=new Set(),stagedInodes=new Set();let stagedBytes=0;
const originalInodes=new Set(audit.originals.map(r=>r.identity[0]+":"+r.identity[1]));
for(const row of audit.staged){need(row.path.startsWith(root+"/"),"owned staged path");const relative=row.path.slice(root.length+1),expected=expectedStaged.get(relative),m=row.identity;
 need(expected&&!stagedNames.has(relative)&&row.bytes===expected.bytes&&row.sha256===expected.sha256,"exact staged audit row "+relative);
 need(Array.isArray(m)&&m.length===10&&m[6]===row.bytes&&m[5]===1&&(m[2]&0xf000)===0x8000&&(m[2]&0xfff)===384&&m[3]===0&&m[4]===0&&m.slice(7).every(x=>typeof x==="string"&&/^[0-9]+$/.test(x)),"private single-link staged ten-field identity "+relative);
 const inode=m[0]+":"+m[1];need(!stagedInodes.has(inode)&&!originalInodes.has(inode),"fresh distinct staged inode "+relative);stagedInodes.add(inode);stagedNames.add(relative);stagedBytes+=row.bytes;}
need(stagedNames.size===767&&expectedStaged.size===767&&stagedBytes===6994125,"complete exact 767 source namespace");
need(equal(phase,primary.commands[0])&&equal(phase,stdout.commands[0]),"whole original phase result equals primary and qualified stdout");
need(start.pid===phase.pid&&equal(start.argv,phase.argv)&&start.cwd===phase.cwd,"original started journal joins current phase without PID probing");
need(Number.isFinite(start.at)&&start.at>=Date.parse(tool.job.started_at)/1000&&start.at<=Date.parse(tool.job.finished_at)/1000,"original start timestamp inside actual job interval");
const observations=[];
for(const item of inputs.observations){
 const envelope=parse(item.toolRaw),value=parse(item.stdoutRaw);
 need(envelope.ok===true&&envelope.returncode===0&&envelope.output===item.stdoutRaw&&envelope.cleanup===true&&envelope.duration<=20,"exact successful readonly observation envelope "+item.name);
 need(value.status==="PASS"&&equal(value.errors,[])&&value.children===0&&value.targetImports===0&&value.targetExecutions===0&&value.sourceWrites===0&&value.cacheActions===0,"zero-target-effect observation "+item.name);
 for(const file of value.files){need(equal(file.before,file.after)&&file.parents.every(p=>equal(p.before,p.after)),"all original ten-field file and parent identities unchanged "+item.name);const own=file.parents.find(p=>p.path===root);need(own&&equal([own.before[0],own.before[1],own.before[2],own.before[4],own.before[5]],[2049,2892439,16832,0,0]),"original owned namespace identity "+item.name);}
 observations.push({name:item.name,toolGit:H.gitBlobSHA(item.toolRaw),toolBytes:H.utf8(item.toolRaw).length,toolSHA256:H.sha256(item.toolRaw),stdoutGit:H.gitBlobSHA(item.stdoutRaw),stdoutBytes:H.utf8(item.stdoutRaw).length,stdoutSHA256:H.sha256(item.stdoutRaw),durationSeconds:envelope.duration,fileCount:value.files.length});
}
const phaseObservation=parse(inputs.observations.find(x=>x.name==="phase-receipts").stdoutRaw);
for(const [relative,k]of [["commands/go-list/started.json","phaseStarted"],["commands/go-list/result.json","phaseResult"]]){const row=phaseObservation.files.find(x=>x.relative===relative);need(row&&H.b64decode(row.base64)===inputs[k]&&row.bytes===fixed[k][1]&&row.sha256===fixed[k][2],"verbatim phase-body extraction "+relative);}
const auditParts=inputs.observations.filter(x=>x.name.startsWith("source-audit-part")).map(x=>parse(x.stdoutRaw).files[0]).sort((a,b)=>a.transport.partIndex-b.transport.partIndex);
need(auditParts.length===3&&auditParts.every((r,i)=>r.transport.partIndex===i&&r.transport.partCount===3&&r.transport.compressedBytes===110063&&r.transport.compressedSHA256==="993ee3b271a3c5e73b9c06c2409f893f64a084bf26903dcefa2efcc671bf1813"&&r.bytes===fixed.sourceAudit[1]&&r.sha256===fixed.sourceAudit[2]&&equal(r.before,auditParts[0].before)),"all three lossless source-audit transports and full original identity");
const decodeBytes=s=>{const alphabet="ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789+/",out=[];let acc=0,bits=0;for(const c of s){if(c==="=")break;const v=alphabet.indexOf(c);if(v<0)throw new Error("invalid transport base64");acc=(acc<<6)|v;bits+=6;if(bits>=8){bits-=8;out.push((acc>>>bits)&255);}}return out;};
const compressed=[];
for(const file of auditParts){const t=file.transport,piece=decodeBytes(t.base64);need(t.offset===compressed.length&&piece.length===t.partBytes&&H.sha256(piece)===t.partSHA256&&H.b64encode(piece)===t.base64,"complete exact canonical compressed chunk");compressed.push(...piece);}
need(compressed.length===110063&&H.sha256(compressed)==="993ee3b271a3c5e73b9c06c2409f893f64a084bf26903dcefa2efcc671bf1813","whole compressed source-audit stream");
need(H.utf8(inputs.inflateHelper).length===21479&&H.sha256(inputs.inflateHelper)==="fa226c8e1e3556993260e6a5c1fe94e225da59b3418a06811fdc51d308f8bb43"&&H.gitBlobSHA(inputs.inflateHelper)==="587fbdd52115bb7d7215e0aeab5398280a4b1fdd","exact official pure inflate helper");
const exports={},module={exports};
new Function("exports","module","require","tools",inputs.inflateHelper)(exports,module,undefined,undefined);
need(exports.ungzip(new Uint8Array(compressed),{to:"string"})===inputs.sourceAudit,"lossless complete transport equals exact original source-audit bytes");
const observed=auditParts[0].before;
need(equal([observed[0],observed[1],observed[2],observed[4],observed[5],observed[3],observed[6],observed[9],observed[7],observed[8]],primary.sourceInputBefore.identity),"captured audit inode/size/mode/nanosecond identity equals original primary pointer");
need(stdout.namespaceAfterFinalReceipts.allocatedBytes<67108864&&stdout.statistics.maximumAllocatedBytes<67108864&&stdout.namespaceAfterFinalReceipts.entries<=20000&&stdout.statistics.maximumSampledGroupRSSBytes<=536870912&&H.utf8(inputs.log).length<8388608,"original actual namespace log and sampled RSS limits");
need(primary.resourcesBefore.rootFreeBytes>=1140850688&&primary.resourcesBefore.MemAvailableBytes>=2147483648&&stdout.resourcesAfterFinalReceipts.rootFreeBytes>=1073741824&&stdout.resourcesAfterFinalReceipts.MemAvailableBytes>=1073741824&&phase.seconds<=45&&primary.seconds<=150,"original actual admitted root/memory and duration limits");
return {schema:"pinkha-e-structural-metadata767-evidence-closure-v1",status:"PASS_QUALIFIED_RETAINED_GO_DEPENDENCY_METADATA_ONLY",jobID:tool.job.id,baseQualifierGit:"108f0efdfccf9663dc3a3091975b8ce8512455cb",baseChecks:base.checks.length,additionalChecks:count,newExactArtifacts:fixed,sourceAudit:{originalSDKFiles:750,originalSDKBytes,originalToolFiles:3,totalOriginalInputs:753,stagedFiles:767,stagedBytes,allOriginalRowsJoined:true,allStagedRowsJoined:true,distinctStagedInodes:true,originalModeAndDeclaredAtimePoliciesJoined:true,completeBeforeAudit:true,controllerFinalAuditFlags:{"originalInputAuditQualified":primary.originalInputAuditQualified,"stagedInputAuditQualified":primary.stagedInputAuditQualified,"controlInputAuditQualified":primary.controlInputAuditQualified},finalAuditsAttribution:"The original controller performed and qualified final whole hash/metadata audits. This peer independently reconstructs their exact before-source graph and joins those preserved original flags; it does not claim a second per-file physical after-audit."},phaseQualification:{wholeResultEqualsPrimaryAndStdout:true,startedPidArgvCwdJoined:true,pid:phase.pid,normalExit:phase.exitCode,positiveGroupAbsence:phase.processGroupAbsent,signals:phase.signals,cleanupErrors:phase.cleanupErrors,postRunPidProbe:false},observations,directS2:base.directS2,packagesWithCgo:base.packagesWithCgo,dependencyPackageCount:base.dependencyPackageCount,moduleCount:base.moduleCount,remainingPhysicalArtifacts:[],wholeLogTransportLimitationUnchanged:"Four earlier log-chunk intermediate tool envelopes were lost before publication; exact original complete log and hash, observer sources, and original truncated tool/output remain durable. No physical log reread occurred.",originalProvisionalLabelsPreserved:true,originalQualifiedStdoutRequired:true,methodsExecuted:0,selectedFutureParents:14,selectedFutureChildren:8,compilationQualified:false,nativeQualified:false,activationQualified:false,nextComponentRequirement:"This resolves installed metadata, including the direct S2 edge. A separate current whole dependency-source/Cgo toolchain closure and reviewed finite compiler/test owner are still required before component execution. No new source graph or old accepted cohort is implicitly adopted."};
}