function qualifyMetadata767(inputs,H) {
"use strict";
const checks=[];
const need=(ok,label)=>{if(!ok)throw new Error(label);checks.push(label);};
const sorted=x=>Array.isArray(x)?x.map(sorted):x&&typeof x==="object"?Object.fromEntries(Object.keys(x).sort().map(k=>[k,sorted(x[k])])):x;
const canonical=x=>JSON.stringify(sorted(x));
const equal=(a,b)=>canonical(a)===canonical(b);
const lossless=raw=>{
 let out="",i=0;
 while(i<raw.length){
  if(raw[i]==='"'){let start=i++;for(;;){if(i>=raw.length)throw new Error("unclosed JSON string");let c=raw[i++];if(c==="\\"){i++;continue;}if(c==='"')break;}out+=raw.slice(start,i);continue;}
  if(raw[i]==="-"||(raw[i]>="0"&&raw[i]<="9")){let m=raw.slice(i).match(/^-?(?:0|[1-9][0-9]*)(?:\.[0-9]+)?(?:[eE][+-]?[0-9]+)?/);if(!m)throw new Error("bad number");let s=m[0];out+=/^-?[0-9]+$/.test(s)&&!Number.isSafeInteger(Number(s))?JSON.stringify(s):s;i+=s.length;continue;}
  out+=raw[i++];
 }
 return JSON.parse(out);
};
const stream=raw=>{
 let i=0,rows=[];
 while(i<raw.length){while(/\s/.test(raw[i]||"")&&i<raw.length)i++;if(i===raw.length)break;need(raw[i]==="{","metadata object at position "+i);let begin=i,depth=0,quote=false,escape=false;
  for(;i<raw.length;i++){let c=raw[i];if(quote){if(escape)escape=false;else if(c==="\\")escape=true;else if(c==='"')quote=false;continue;}if(c==='"'){quote=true;continue;}if(c==="{")depth++;else if(c==="}"&&--depth===0){i++;break;}}
  if(depth!==0||quote)throw new Error("incomplete metadata stream");
  rows.push(JSON.parse(raw.slice(begin,i)));if(rows.length>1024)throw new Error("metadata cap");
 }
 return rows;
};
const pins={
 controller:["f6493707a05fd99f09a43ad2a85e794b4a9d629c",1005202,"a5220481fcd21b55a1fd4d7dea8e9f221e5013a6594e49f1244e57b1680e7374"],
 packet:["fca1e3a6743844ea6f13c6529d012a5c0b9cab6a",726795,"709e57d6b0b35a72ac7ba0d026c3ba5712f4494ad4b7355f86afc0eb8e8330bd"],
 tool:["7e30d18bf010b2cab66620dfe23f549838b9aba4",4359,"c9b47cfbb421af49af563aa6d96ccfe2ca8450512f6aa17e6bf2c11259897492"],
 primary:["69447baf328fba3b377c5d1397486324bf13b5ed",80173,"bb1e35f0d1eecf60194d0817b4bdf5cd539da6a5324fdc4486b7ece4d74ed734"],
 terminal:["f8a504be368c0b4b6e3f55595a0e0452d3c9f5bf",1060,"69b5f6b5be1dfd845533f5827152f8f13d9737d3f1184fdb0384b1751e7c6b38"],
 moduleView:["7d3ef113b98ddc3936f8c0842f75e98c6208782c",4998,"e3cdb03c2c1ccb9065f162d1d44da796d942ea7c93313bcebea7b2ae3d18eb90"],
 log:["709decad6e0f1bdaf0d395cd1a7dd8b61f152deb",2241722,"b86bde38f5c70b652f85db633976455c0e9b520276f0973fa91321df971109ba"]
};
for(const [key,[git,bytes,sha]] of Object.entries(pins))need(typeof inputs[key]==="string"&&H.utf8(inputs[key]).length===bytes&&H.sha256(inputs[key])===sha&&H.gitBlobSHA(inputs[key])===git,"whole immutable "+key);
const packet=JSON.parse(inputs.packet),tool=lossless(inputs.tool),primary=lossless(inputs.primary),terminal=lossless(inputs.terminal),moduleView=lossless(inputs.moduleView);
need(tool.ok===true&&tool.job.id==="job_8e8ff42532bb"&&tool.job.status==="succeeded"&&tool.job.exit_code===0,"original successful owned job");
need(tool.job.output_truncated===false,"original job output not truncated");
const stdout=lossless(tool.job.output);
need(stdout.status==="PASS_GO_DEPENDENCY_METADATA_ONLY"&&stdout.terminalReceiptQualified===true&&stdout.failureFallback===null&&equal(stdout.errors,[]),"exact original stdout qualifies");
need(primary.status==="PROVISIONAL_NO_ACCEPTANCE"&&primary.terminalReceiptQualified===false&&primary.computedOutcome===stdout.status,"primary retains provisional label");
need(terminal.status==="QUALIFICATION_CANDIDATE_NO_STANDALONE_ACCEPTANCE"&&terminal.terminalReceiptQualified===false&&terminal.requiresExactSuccessfulControllerStdout===true&&terminal.computedOutcome===stdout.status,"terminal retains candidate label");
const root="/var/lib/pinkha-w1-structural-integrations22-20261128-metadata1";
need(stdout.output===root&&primary.output===root,"fixed owned output");
for(const [name,key] of [["primary","primary"],["terminalCandidate","terminal"]])need(stdout[name].bytes===pins[key][1]&&stdout[name].sha256===pins[key][2]&&stdout[name].path===root+"/"+(key==="primary"?"result.json":"terminal-candidate.json"),"stdout "+key+" byte join");
need(terminal.primary.bytes===pins.primary[1]&&terminal.primary.sha256===pins.primary[2]&&terminal.primary.path===root+"/result.json","terminal exact primary join");
need(equal(stdout.commands,primary.commands)&&primary.commands.length===1,"single command stdout-primary equality");
const command=primary.commands[0];
need(command.pid===2227855&&command.pgid===2227855&&command.exitCode===0&&command.processGroupAbsent===true&&command.forcedCleanup===false&&equal(command.signals,[])&&equal(command.cleanupErrors,[])&&command.stopReason===null,"normal owned command closure");
need(command.unreapedLeaderDuringGroupCleanup===true&&command.absenceObservedAtSeconds<=command.seconds,"unreaped ownership and positive absence observation");
need(command.logSHA256===pins.log[2]&&stdout.rawLogSHA256===pins.log[2],"whole log and command digest");
need(equal(command.argv,["/usr/bin/python3",root+"/module_cache_readonly.py",root])&&command.cwd===root+"/candidate","exact wrapper argv and SDK cwd");
need(primary.controller.bytes===pins.controller[1]&&primary.controller.sha256===pins.controller[2]&&equal(stdout.controller,primary.controller)&&equal(terminal.controller,primary.controller),"exact controller origin");
need(primary.sourcePacketSHA256===pins.packet[2]&&stdout.sourcePacketSHA256===pins.packet[2]&&terminal.sourcePacketSHA256===pins.packet[2],"exact packet origin");
for(const key of ["originalInputAuditQualified","stagedInputAuditQualified","controlInputAuditQualified","readonlyModuleViewQualified"])need(primary[key]===true&&stdout[key]===true,"actual controller asserted "+key);
need(primary.sourceCompositionQualified===true&&equal(primary.errors,[]),"actual controller source composition");
need(primary.testMethodsExecuted===0&&stdout.testMethodsExecuted===0&&terminal.testsExecuted===0&&primary.compilationRequested===false&&primary.testExecutionRequested===false&&primary.nativeInvocations===0&&primary.acceptedReducer15Rerun===false,"metadata-only no compiler test native or old-cohort run");
need(equal(primary.parentMountNamespaceBefore,primary.parentMountNamespaceAfter),"original parent mount namespace unchanged");
need(primary.moduleViewReceipt.bytes===pins.moduleView[1]&&primary.moduleViewReceipt.sha256===pins.moduleView[2]&&equal(primary.moduleViewReceipt,stdout.moduleViewReceipt),"module-view original receipt joins");
need(equal(moduleView.goArgv,[packet.goRoot+"/bin/go","list","-deps","-test","-json","./internal/crdt","./internal/structural","./internal/object"]),"fixed actual Go dependency argv");
need(moduleView.goExecutionClaim===false,"READY receipt does not itself claim Go execution");
need(equal(moduleView.originalNamespace,primary.parentMountNamespaceBefore)&&!equal(moduleView.originalNamespace,moduleView.isolatedNamespace),"child-only distinct mount namespace");
const composition=packet.sourceComposition,originalSDK=packet.originals.filter(r=>"relativePath" in r);
need(packet.originals.length===753&&originalSDK.length===750&&packet.files.length===21,"full source packet counts");
const map={files:Object.fromEntries(originalSDK.map(r=>[r.relativePath,{bytes:r.bytes,sha256:r.sha256}])),modes:Object.fromEntries(originalSDK.map(r=>[r.relativePath,r.mode]))};
const pretty=x=>JSON.stringify(sorted(x),null,2)+"\n";
const originalMap=pretty(map),payloads=new Map(packet.files.map(r=>[r.path,r]));
let replaced=0;
for(const action of composition.basisActions){const prior=map.files[action.path];need(equal(prior?{...prior,mode:map.modes[action.path]}:null,action.before),"basis exact beforeimage "+action.path);if(prior)replaced++;map.files[action.path]={bytes:action.after.bytes,sha256:action.after.sha256};map.modes[action.path]=action.after.mode;}
need(replaced===4&&Object.keys(map.files).length===755&&H.utf8(pretty(map)).length===composition.basisMap.bytes&&H.sha256(pretty(map))===composition.basisMap.sha256,"full original750 to current755 map");
for(const row of composition.componentRows){need(!(row.path in map.files),"absent component beforeimage "+row.path);map.files[row.path]={bytes:row.bytes,sha256:row.sha256};map.modes[row.path]=row.sourceMode;}
need(Object.keys(map.files).length===767&&Object.values(map.files).reduce((n,r)=>n+r.bytes,0)===6994125&&H.utf8(pretty(map)).length===composition.finalMap.bytes&&H.sha256(pretty(map))===composition.finalMap.sha256,"whole final767 map");
for(const row of packet.files){const raw=H.b64decode(row.base64),relative=row.path.replace(/^candidate\//,"");need(H.utf8(raw).length===row.bytes&&H.sha256(raw)===row.sha256&&H.gitBlobSHA(raw)===row.gitBlobSHA&&equal(map.files[relative],{bytes:row.bytes,sha256:row.sha256}),"whole supplied body "+relative);}
for(const row of [...composition.componentRows].reverse()){delete map.files[row.path];delete map.modes[row.path];}
for(const action of [...composition.basisActions].reverse()){if(action.before===null){delete map.files[action.path];delete map.modes[action.path];}else{map.files[action.path]={bytes:action.before.bytes,sha256:action.before.sha256};map.modes[action.path]=action.before.mode;}}
need(pretty(map)===originalMap,"full source composition inverse");
const packages=stream(inputs.log);
need(packages.length===594&&new Set(packages.map(p=>p.ImportPath)).size===594,"594 unique complete dependency records");
need(packages.every(p=>!p.Error&&!p.DepsErrors&&!p.Incomplete),"no dependency errors or incomplete records");
const modules=new Map();for(const p of packages)if(p.Module)modules.set(p.Module.Path+"\0"+(p.Module.Version||""),p.Module);
need(modules.size===70,"70 module identities");
const s2=packages.filter(p=>p.ImportPath==="github.com/klauspost/compress/s2");
need(s2.length===1&&s2[0].Module.Path==="github.com/klauspost/compress"&&s2[0].Module.Version==="v1.20.3"&&s2[0].Dir===root+"/module-cache-view/github.com/klauspost/compress@v1.20.3/s2","installed direct S2 resolution");
need(s2[0].Module.Sum==="h1:zWNoFqq/lSuYQRim3dUXlXeA0IqwuZGicdG5ZTfY5j4="&&s2[0].Module.GoModSum==="h1:LUdAzn7YLVvxLpc7y3V1m40wESHTgc1422pwwBSKYuI=","S2 module sum identities");
const objects=packages.filter(p=>p.ImportPath==="github.com/anyproto/any-sync-sdk/internal/object"||p.ForTest==="github.com/anyproto/any-sync-sdk/internal/object");
need(objects.length===2&&objects.every(p=>(p.Imports||[]).includes("github.com/klauspost/compress/s2")),"ordinary and test object source directly import resolved S2");
const targets=[];
for(const d of packet.targetPackages){const found=packages.filter(p=>p.ImportPath===d.importPath&&!p.ForTest);need(found.length===1&&found[0].Dir===root+"/candidate/"+d.relative,"exact target package "+d.relative);const p=found[0],categories=Object.fromEntries(["GoFiles","TestGoFiles","XTestGoFiles","IgnoredGoFiles"].map(k=>[k,p[k]||[]]));const names=Object.values(categories).flat();const declared=Object.keys(composition.componentRows.reduce((a,r)=>(a[r.path]=true,a),{}));const fullMap={...Object.fromEntries(originalSDK.map(r=>[r.relativePath,true]))};for(const a of composition.basisActions)fullMap[a.path]=true;for(const r of composition.componentRows)fullMap[r.path]=true;const expected=Object.keys(fullMap).filter(path=>path.slice(0,path.lastIndexOf("/"))===d.relative&&path.endsWith(".go")).map(path=>path.slice(path.lastIndexOf("/")+1));need(names.length===new Set(names).size&&equal([...names].sort(),expected.sort())&&!p.CgoFiles&&!p.InvalidGoFiles,"full target source membership "+d.relative);targets.push({importPath:d.importPath,dir:p.Dir,...categories,selectedParentsForLaterComponentOnly:d.selectedParents,selectedChildrenForLaterComponentOnly:d.selectedChildren,testExecutionClaim:false});}
const summary={packageCount:packages.length,moduleCount:modules.size,packagesWithCgo:packages.filter(p=>p.CgoFiles).map(p=>p.ImportPath),projectPackages:packages.filter(p=>String(p.ImportPath||"").startsWith("github.com/anyproto/any-sync-sdk/")).map(p=>({importPath:p.ImportPath??null,name:p.Name??null,dir:p.Dir??null,goFiles:p.GoFiles??null,testGoFiles:p.TestGoFiles??null,forTest:p.ForTest??null})),modules:[...modules.values()],rawLogBytes:H.utf8(inputs.log).length,rawLogSHA256:H.sha256(inputs.log),sourceCompilationOrTestAcceptance:false,qualifiedTargets:targets,finalSourceMap:primary.finalSourceMap};
need(equal(summary,primary.dependencySummary),"whole derived dependency summary equals original primary");
need(equal(targets,primary.qualifiedTargets),"whole target membership equals original primary");
need(packet.selection.parentCount===14&&packet.selection.childCount===8&&packet.selection.oldTestsSelected===0&&packet.selection.methodsRun===0,"22 future events remain unrun");
return {schema:"pinkha-e-metadata767-retained-evidence-join-v1",status:"RETAINED_STDOUT_LOG_AND_SOURCE_PACKET_JOINED_PHYSICAL_SOURCE_AUDIT_AND_PHASE_FILES_PENDING",inputPins:pins,checks,originalJobID:tool.job.id,originalStatus:stdout.status,originalControllerTerminalQualified:true,originalPrimaryProvisionalLabelPreserved:true,originalTerminalCandidateLabelPreserved:true,sourcePacketCompositionAndInverse:true,sourceAuditPhysicalRead:false,phaseStartedAndResultPhysicalRead:false,dependencyPackageCount:packages.length,moduleCount:modules.size,directS2:{importPath:s2[0].ImportPath,dir:s2[0].Dir,module:s2[0].Module,goFiles:s2[0].GoFiles,cgoFiles:s2[0].CgoFiles||[],directObjectImportRows:objects.map(p=>p.ImportPath)},packagesWithCgo:packages.filter(p=>p.CgoFiles).map(p=>({importPath:p.ImportPath,cgoFiles:p.CgoFiles})),selectedParents:14,selectedChildren:8,methodsExecuted:0,compilationQualified:false,nativeQualified:false,physicalEvidencePending:["source-inputs-before.json","commands/go-list/started.json","commands/go-list/result.json"],dependencySummary:summary};
}