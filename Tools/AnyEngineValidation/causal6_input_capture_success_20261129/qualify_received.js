function qualifyCausal6(p,t,out,pkt,job,sourcePin){
const need=(x,m)=>{if(!x)throw Error(m)};
const canonical=v=>JSON.stringify((function n(x){if(Array.isArray(x))return x.map(n);if(x&&typeof x==="object")return Object.fromEntries(Object.keys(x).sort().map(k=>[k,n(x[k])]));return x})(v));
const eq=(a,b)=>canonical(a)===canonical(b);
need(job.ok&&job.returncode===0&&job.duration===2.42,"original job");
need(out.status==="PASS_READONLY_CAUSAL6_SOURCE_TOOL_CAPTURE_NO_COMPILER"&&out.allExpectedSourceBytesExact&&out.allFinalInputMetadataExact&&out.allRetainedArtifactsExact,"stdout");
need(p.status==="PROVISIONAL_REQUIRES_ORIGINAL_SUCCESSFUL_JOB_AND_FINAL_STDOUT"&&t.status==="CANDIDATE_REQUIRES_ORIGINAL_SUCCESSFUL_JOB_AND_QUALIFIED_STDOUT","provisional originals");
need(eq(t.primary,out.primary),"terminal/primary");
for(const k of ["proposal","preservedProposal","closure","sourceMap","sourceBundle","metadataBasis","sdkStagedModeAuthority","transitiveHeaderAuthority"])need(eq(p[k],pkt[k]),"packet "+k);
const mp=new Map(p.inputs.map(r=>[r.path,r]));need(mp.size===2101&&p.inputs.length===2101&&out.observedInputs===2101&&p.observedInputCount===2101,"unique2101");
let sum=0;const roles={};
for(const r of p.inputs){need(r.identity.length===11&&r.identity.every(v=>typeof v==="number"&&Number.isSafeInteger(v)||typeof v==="string"&&/^\d+$/.test(v)),"lossless11");need((Number(r.identity[2])&61440)===32768&&r.identity[5]===1&&r.identity[6]===r.bytes&&/^[a-f0-9]{64}$/.test(r.sha256),"regular identity");sum+=r.bytes;roles[r.role]=(roles[r.role]||0)+1}
need(sum===84277602&&p.payloadBytesRead===sum&&out.payloadBytesRead===sum&&t.payloadBytesRead===sum,"payloadsum");
for(let i=0;i<pkt.files.length;i++){const a=pkt.files[i],r=p.inputs[i];need(a.path===r.path&&a.role===r.role,"exact fixed row order");for(const k of ["expectedBytes","expectedSHA256","expectedMode"])need((a[k]??null)===(r[k]??null),"expected field");if(a.expectedBytes!==null&&a.expectedBytes!==undefined)need(a.expectedBytes===r.bytes,"expected bytes");if(a.expectedSHA256)need(a.expectedSHA256===r.sha256,"expected hash");if(a.expectedMode!==null&&a.expectedMode!==undefined)need((r.identity[2]&511)===a.expectedMode,"physical mode")}
const opts=pkt.optionalFiles.filter(x=>!p.optionalAbsences.includes(x));need(p.optionalAbsences.length===1&&p.optionalAbsences[0].endsWith("/internal/structural/default.pgo"),"optional absence");
const expectedSet=new Set([...pkt.files.map(x=>x.path),...opts,...p.headerDirectory.names.map(x=>pkt.headerDirectory+"/"+x)]);need(expectedSet.size===2101&&[...mp.keys()].every(x=>expectedSet.has(x)),"closed complete set");
need(p.knownInputs===2092&&out.knownInputs===2092&&pkt.knownFileCount===2092&&p.sourceCompositionFiles===787&&p.directCompilationFiles===1323&&p.uniqueSourceFiles===2074&&p.supportingHeaderFiles===1&&out.supportingHeaderFiles===1&&p.goToolFiles===5&&p.moduleMetadataFiles===12,"declared counts");
need(p.headerDirectory.path===pkt.headerDirectory&&p.headerDirectory.names.length<=32&&p.headerDirectory.names.every(x=>/^[^/]+\.h$/.test(x)),"fixed header namespace");
need(eq(Object.keys(p.roots).sort(),["goroot","module","sdk"]),"three roots");
for(const [k,v] of Object.entries(p.roots)){const expected=k==="goroot"?[2064,4718596,17917,1001,1002]:pkt.rootOwners[k];need(v.path===pkt.roots[k]&&eq(v.identity.slice(0,5),expected),"root observed owner")}
need(p.includeClosure.assemblySources===60&&p.includeClosure.noOutsideInputExpansion&&p.includeClosure.generatedGoAsmHeaderAcceptance===false&&p.includeClosure.visitedFiles<=256,"include closure");
for(const e of p.includeClosure.edges){need(mp.has(e.source),"include source");if(e.name==="go_asm.h")need(e.role==="generated-owned-build-output-not-input","generated distinction");else need(e.declaredCandidates.length>0&&e.declaredCandidates.every(x=>mp.has(x))&&e.searchOrderClaim===false,"literal candidates")}
for(const k of ["allExpectedSourceBytesExact","allFinalInputMetadataExact","allInputMetadataExactBeforeAndAfterRead","noOutsideClosureExpansion"])need(p[k]===true,"primary flag");
for(const q of [p,out]){for(const k of ["childrenStarted","compilerInvocations","testMethodsExecuted"])need(q[k]===0,"zero scope");need(q.futureTestGrant===false&&q.cacheMutation===false,"scope flags")}
need(p.producerSource.gitBlob===sourcePin.gitBlob&&p.producerSource.bytes===sourcePin.bytes&&p.producerSource.sha256===sourcePin.sha256,"executed source");
need(out.ownedAllocationBytes<=pkt.limits.ownedOutputBytes&&out.seconds<45,"allocation/time");
need(p.resourcesBefore.rootFreeBytes>=pkt.limits.rootLiveBytes+pkt.limits.ownedOutputBytes&&p.resourcesBefore.MemAvailableBytes>=pkt.limits.memoryInitialBytes,"initial resources");
need(out.resourcesAfterFinalReceipts.rootFreeBytes>=pkt.limits.rootLiveBytes&&out.resourcesAfterFinalReceipts.MemAvailableBytes>=pkt.limits.memoryLiveBytes,"final resources");
return{schema:"pinkha-root-causal6-received-primary-terminal-join-v1",status:"RECEIVED_DATA_CLOSED_ORIGINAL_TRANSPORT_JOB_QUALIFICATION_SEPARATE",records:2101,known:2092,sdk:787,direct:1323,sources:2074,supportHeaders:1,goTools:5,moduleMetadata:12,payloadBytes:sum,roles,optionalPresent:opts.length,optionalAbsent:p.optionalAbsences.length,immediateHeaders:p.headerDirectory.names.length,assemblySources:60,visitedIncludeFiles:p.includeClosure.visitedFiles,includeEdges:p.includeClosure.edges.length,originalJobSeconds:2.42,runtimeAdmission:false};
}