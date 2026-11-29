function qualifyAny904Received(H, packet, audit, historicalSDK, primary, stdout, mount, rows, originalMap, sdkMap, combinedMap, job) {
  const need=(x,label)=>{if(!x)throw Error(label);};
  const canonical=x=>x===null||typeof x!=="object"?JSON.stringify(x):Array.isArray(x)?"["+x.map(canonical).join(",")+"]":"{"+Object.keys(x).sort().map(k=>JSON.stringify(k)+":"+canonical(x[k])).join(",")+"}";
  const eq=(a,b)=>canonical(a)===canonical(b);
  const file=(a,b)=>a&&b&&a.bytes===b.bytes&&a.sha256===b.sha256;
  const noAtime=x=>x.filter((_,i)=>i!==7);
  const mapPin=x=>{need(H.utf8(x.raw).length===x.bytes&&H.sha256(x.raw)===x.sha256&&H.gitBlobSHA(x.raw)===x.gitBlob,"whole embedded source map");};
  for(const pin of Object.values(packet.maps))mapPin(pin);
  mapPin(packet.sourceContract);
  need(Object.keys(originalMap.files).length===1638&&Object.keys(sdkMap.files).length===838&&Object.keys(combinedMap.files).length===1742,"map member counts");
  need(eq(Object.keys(combinedMap.files).sort(),Object.keys(combinedMap.modes).sort()),"map modes");
  const origins=new Map(audit.originals.map(r=>[r.path,r]));
  const historicalTools=new Map(historicalSDK.originals.filter(r=>r.path.startsWith(packet.goRoot+"/")).map(r=>[r.path,r]));
  const historicalStaged=new Map(historicalSDK.staged.map(r=>[r.path,r]));
  need(origins.size===1729&&packet.originals.length===1729,"exact1729 original input paths");
  const originCounts={};let sdkAtimeChanges=0;
  for(const spec of packet.originals) {
    const actual=origins.get(spec.path);
    need(file(actual,spec)&&actual.origin===spec.origin&&actual.identity.length===10&&actual.identity[5]===1&&actual.identity[6]===spec.bytes,"original input declaration");
    if(spec.origin==="tool") {
      const old=historicalTools.get(spec.path);
      need(file(old,actual)&&eq(old.identity,actual.identity)&&actual.identity[0]===2064&&actual.identity[2]===33261&&actual.identity[3]===1001&&actual.identity[4]===1002&&spec.allowAccessTimeChange===true,"three exact retained tool identities");
    } else {
      need(actual.identity[2]===32768+spec.mode&&actual.identity[3]===0&&actual.identity[4]===0&&spec.allowAccessTimeChange===false,"original source mode and owner");
      need(actual.identity[0]===(spec.origin==="SDK838"?2049:2064),"original role-specific filesystem");
      const base=spec.origin==="SDK838"?packet.sdkRoot:packet.anyOriginalRoot;
      const map=spec.origin==="SDK838"?sdkMap:originalMap;
      need(spec.path===base+"/"+spec.relativePath&&file(spec,map.files[spec.relativePath])&&spec.sourceMode===map.modes[spec.relativePath],"source path and complete map");
      if(spec.origin==="SDK838") {
        const old=historicalStaged.get(spec.path);
        need(file(old,actual)&&eq(noAtime(old.identity),noAtime(actual.identity)),"historical SDK complete non-atime identity");
        if(old.identity[7]!==actual.identity[7])sdkAtimeChanges++;
      }
    }
    originCounts[spec.origin]=(originCounts[spec.origin]||0)+1;
  }
  need(eq(originCounts,{SDK838:838,ANYOriginal:888,tool:3}),"original role counts");
  const sdkPrefix=".runtime-artifacts/sdk-source/";
  const sourceRoot=primary.output+"/candidate";
  const staged=new Map(audit.stagedOuterANY.map(r=>[r.path,r]));
  const outer=Object.keys(combinedMap.files).filter(k=>!k.startsWith(sdkPrefix));
  need(staged.size===904&&outer.length===904,"904 stage paths");
  let stageBytes=0;
  for(const path of outer) {
    const actual=staged.get(sourceRoot+"/"+path);
    need(file(actual,combinedMap.files[path])&&actual.identity.length===10&&actual.identity[0]===2049&&actual.identity[2]===33152&&actual.identity[3]===0&&actual.identity[4]===0&&actual.identity[5]===1&&actual.identity[6]===actual.bytes,"staged full producer10");
    stageBytes+=actual.bytes;
  }
  const reused=new Map(audit.reusedSDK838.map(r=>[r.path,r]));
  need(reused.size===838,"838 reused paths");
  let sdkBytes=0;
  for(const [path,spec] of Object.entries(sdkMap.files)) {
    const actual=reused.get(packet.sdkRoot+"/"+path);
    need(file(actual,spec)&&file(combinedMap.files[sdkPrefix+path],spec)&&eq(actual.identity,origins.get(actual.path).identity)&&actual.identity[2]===33152,"exact reused SDK source");
    sdkBytes+=actual.bytes;
  }
  let copyBytes=0;
  need(packet.sourceComposition.ANYCopyPaths.length===880&&new Set(packet.sourceComposition.ANYCopyPaths).size===880,"880 unique copies");
  for(const path of packet.sourceComposition.ANYCopyPaths) {
    need(file(originalMap.files[path],combinedMap.files[path]),"unchanged original copy");copyBytes+=combinedMap.files[path].bytes;
  }
  const supplied=new Map(packet.files.map(r=>[r.path,r]));let adds=0,replacements=0;
  need(supplied.size===24&&packet.sourceComposition.ANYActions.length===24&&packet.files.every(r=>r.path.startsWith("candidate/")&&!r.path.split("/").includes("..")),"24 exact candidate supplies");
  for(const action of packet.sourceComposition.ANYActions) {
    const row=supplied.get("candidate/"+action.path);
    need(file(row,action.after)&&file(row,combinedMap.files[action.path])&&row.gitBlobSHA===action.after.gitBlob&&row.sourceMode===action.after.mode&&combinedMap.modes[action.path]===action.after.mode,"exact action target");
    const raw=H.b64decode(row.base64);
    need(H.utf8(raw).length===row.bytes&&H.sha256(raw)===row.sha256&&H.gitBlobSHA(raw)===row.gitBlobSHA,"whole supplied bytes");
    if(action.operation==="add"){need(!originalMap.files[action.path]&&action.before===null,"add beforeimage");adds++;}
    else {need(action.operation==="replace"&&file(originalMap.files[action.path],action.before),"replace beforeimage");replacements++;}
  }
  need(adds===16&&replacements===8&&copyBytes===10605748&&stageBytes===10844293&&sdkBytes===7808092,"exact source accounting");
  need(Object.values(combinedMap.files).reduce((n,r)=>n+r.bytes,0)===18652385,"combined byte count");
  const index=new Map();
  for(const row of rows) {
    need(typeof row.ImportPath==="string"&&row.ImportPath.length>0&&row.ImportPath.length<=4096&&!row.ImportPath.includes("\0")&&!index.has(row.ImportPath)&&typeof row.Name==="string"&&row.Name,"unique package identity");
    need(!row.Error&&!row.Incomplete&&(!row.DepsErrors||!row.DepsErrors.length),"no metadata errors");
    index.set(row.ImportPath,row);
  }
  const targets=packet.targetPackages.map(t=>t.importPath);
  for(const target of targets)need(index.has(target)&&index.has(target+" ["+target+".test]")&&index.has(target+".test"),"exact current test variants");
  const queue=[...targets,...targets.map(t=>t+".test")],seen=new Set(),cgo=[],modules=new Map();let edges=0;
  while(queue.length) {
    const name=queue.pop();if(seen.has(name))continue;
    const row=index.get(name);need(row&&seen.size<1024,"resolved package");seen.add(name);
    if(row.CgoFiles&&row.CgoFiles.length)cgo.push(name);
    const deps=[...(row.Imports||[]),...(row.Deps||[])];edges+=deps.length;need(edges<=262144,"dependency edge cap");
    for(const dependency of deps) {
      const resolved=(row.ImportMap||{})[dependency]||dependency;
      if(resolved==="C"){need(row.CgoFiles&&row.CgoFiles.length,"Cgo declared");continue;}
      need(index.has(resolved),"closed dependency reference");
      if(!seen.has(resolved))queue.push(resolved);
    }
    if(row.Module)modules.set(row.Module.Path+"\0"+(row.Module.Version||""),row.Module);
  }
  need(index.size===936&&seen.size===936,"all936 requested graph reachable");
  const summary=primary.dependencySummary.contexts.ANY;
  need(edges===summary.dependencyEdges&&eq([...seen].sort(),summary.freshImportIdentities)&&eq(cgo.sort(),summary.packagesWithCgo),"independent graph joins original summary");
  need(eq([...modules.values()].sort((a,b)=>a.Path.localeCompare(b.Path)),summary.reachableModules.slice().sort((a,b)=>a.Path.localeCompare(b.Path))),"whole module identity join");
  const anyModule="github.com/anyproto/any",sdkModule="github.com/anyproto/any-sync-sdk",sdkView=sourceRoot+"/"+sdkPrefix.slice(0,-1);
  for(const [name,row] of index) {
    let logical=name;
    if(row.ForTest) {
      need(targets.includes(row.ForTest)&&name.endsWith(" ["+row.ForTest+".test]")&&name.split(" [").length===2,"only requested test variants");
      logical=name.split(" [")[0];if(logical===row.ForTest+"_test")logical=row.ForTest;
    } else if(name.endsWith(".test"))need(targets.includes(name.slice(0,-5))&&row.Name==="main","requested generated test main");
    const mod=row.Module;
    if(!mod){need((row.Standard===true||row.Goroot===true)&&row.Dir.startsWith(packet.goRoot+"/src/"),"exact standard GOROOT");continue;}
    if(mod.Path===anyModule) {
      need(mod.Main===true&&!mod.Replace&&!mod.Version&&mod.Dir===sourceRoot&&mod.GoMod===sourceRoot+"/go.mod","ANY original main module");
      if(!name.endsWith(".test"))need((logical===anyModule||logical.startsWith(anyModule+"/"))&&row.Dir===sourceRoot+(logical===anyModule?"":"/"+logical.slice(anyModule.length+1)),"ANY package path");
    } else if(mod.Path===sdkModule) {
      const repl=mod.Replace;
      need(mod.Main!==true&&mod.Version==="v0.8.0"&&repl&&repl.Path==="./.runtime-artifacts/sdk-source"&&!repl.Version&&mod.Dir===sdkView&&mod.GoMod===sdkView+"/go.mod"&&repl.Dir===sdkView&&repl.GoMod===sdkView+"/go.mod","exact read-only SDK replacement");
      need((logical===sdkModule||logical.startsWith(sdkModule+"/"))&&row.Dir===sdkView+(logical===sdkModule?"":"/"+logical.slice(sdkModule.length+1)),"SDK dependency package path");
    } else {
      need(mod.Main!==true,"no ambient main");
      if(mod.Replace)need(mod.Path==="github.com/valyala/fastjson"&&mod.Replace.Path==="github.com/rupayon123/fastjson"&&mod.Replace.Version==="v1.6.11-0.20260923141322-367520c10fb6","only original remote replacement");
      need((mod.Replace||mod).Version&&row.Dir.startsWith(primary.output+"/module-cache-view/"),"external exact readonly view");
    }
  }
  for(const target of packet.targetPackages) {
    const row=index.get(target.importPath);
    const files=Object.keys(combinedMap.files).filter(p=>p.slice(0,p.lastIndexOf("/"))===target.relative&&p.endsWith(".go")).map(p=>p.slice(p.lastIndexOf("/")+1)).sort();
    const selected=["GoFiles","CgoFiles","TestGoFiles","XTestGoFiles","IgnoredGoFiles"].flatMap(k=>row[k]||[]);
    need(new Set(selected).size===selected.length&&eq(selected.slice().sort(),files)&&(!row.CgoFiles||!row.CgoFiles.length)&&!row.InvalidGoFiles,"whole target Go file membership");
    for(const action of packet.sourceComposition.ANYActions.filter(a=>a.path.slice(0,a.path.lastIndexOf("/"))===target.relative&&a.path.endsWith(".go")))need((row[action.path.endsWith("_test.go")?"TestGoFiles":"GoFiles"]||[]).includes(action.path.slice(action.path.lastIndexOf("/")+1)),"current target source selected");
  }
  need(packet.selection.parents.length===24&&packet.selection.children.length===32&&packet.selection.eventCount===56&&packet.selection.allNOT_RUN===true&&packet.selection.oldTestsSelected===0,"unchanged future selection");
  need(job.status==="succeeded"&&job.exit_code===0&&job.error===null&&job.output_truncated===false&&job.timeout_s===180,"original successful provider");
  need(stdout.status==="PASS_GO_DEPENDENCY_METADATA_ONLY"&&stdout.terminalReceiptQualified===true&&stdout.errors.length===0&&stdout.failureFallback===null,"successful controller stdout");
  need(primary.status==="PROVISIONAL_NO_ACCEPTANCE"&&primary.terminalReceiptQualified===false&&primary.computedOutcome==="PASS_GO_DEPENDENCY_METADATA_ONLY","retain provisional primary semantics");
  need(primary.errors.length===0&&primary.commands.length===1&&eq(primary.commands,stdout.commands),"one original command");
  const command=stdout.commands[0];
  need(command.exitCode===0&&command.processGroupAbsent===true&&!command.forcedCleanup&&command.signals.length===0&&command.cleanupErrors.length===0&&command.stopReason===null&&command.seconds<30&&command.pid===command.pgid,"positive normal group closure");
  for(const key of ["controlInputAuditQualified","dependencyDescriptionsQualified","externalInputAuditQualified","originalInputAuditQualified","stagedInputAuditQualified","readonlyModuleViewQualified"])need(primary[key]===true&&stdout[key]===true,"final audit "+key);
  need(primary.testMethodsExecuted===0&&stdout.testMethodsExecuted===0&&primary.nativeInvocations===0&&!primary.compilationRequested&&!primary.testExecutionRequested&&!primary.acceptedReducer15Rerun&&!primary.retainedAccountAccess&&!primary.eCacheAccess&&primary.retainedSDKMetadataLogsRead===0&&primary.SDKFilesCopied===0,"no tests or prior stage replay");
  need(eq(primary.parentMountNamespaceBefore,primary.parentMountNamespaceAfter)&&eq(primary.parentMountNamespaceBefore,mount.originalNamespace)&&!eq(mount.originalNamespace,mount.isolatedNamespace),"private namespace only");
  need(mount.stage==="verified-preexec"&&mount.status==="READY_READONLY_MODULE_VIEW_NOT_GO_EXECUTION"&&mount.goExecutionClaim===false&&mount.parentNamespaceUnchangedClaim===false,"preexec receipt scope");
  need(eq(mount.argv,[packet.goRoot+"/bin/go",...packet.queryPlan[0].argv])&&mount.cwd===sourceRoot,"original exact metadata argv");
  for(const prefix of ["","SDK"]) {
    const before=mount[prefix==="SDK"?"SDKSourceBefore":"sourceBefore"],after=mount[prefix==="SDK"?"SDKSourceAfter":"sourceAfter"];
    const verified=mount[prefix==="SDK"?"SDKVerifiedMount":"verifiedMount"];
    need(before&&after&&eq(before,after)&&mount[prefix==="SDK"?"SDKViewSTReadonly":"viewSTReadonly"]===true&&verified.options.includes("ro")&&verified.options.includes("noatime")&&verified.options.includes("nodev")&&verified.options.includes("noexec")&&verified.options.includes("nosuid"),"both private readonly views");
  }
  need(mount.SDKSourceCopiedOrModified===false&&mount.SDKSourceMetadataUnchanged===true&&mount.SDKSourceViewIdentityEqual===true&&eq(mount.SDKSourceExpectedIdentity,packet.sdkOwner),"sharedSDKsource unchanged");
  need(primary.resourcesBefore.rootFreeBytes>=1140850688&&primary.resourcesBefore.MemAvailableBytes>=2147483648&&stdout.resourcesAfterFinalReceipts.rootFreeBytes>=1073741824&&stdout.resourcesAfterFinalReceipts.MemAvailableBytes>=1073741824,"unchanged resource floors");
  need(stdout.namespaceAfterFinalReceipts.allocatedBytes<=67108864&&stdout.namespaceAfterFinalReceipts.sourceAllocatedBytes<=25165824&&stdout.statistics.maximumSampledGroupRSSBytes<=536870912&&primary.sourceAllocationReservation.reservation<=25165824&&stdout.seconds<150,"unchanged resource caps");
  return {records:936,reachable:seen.size,edges,moduleCount:modules.size,cgoPackages:cgo,originCounts,allOriginal1729:true,allStaged904:true,allReusedSDK838:true,historicalSDKAtimeOnlyChanges:sdkAtimeChanges,sourceIdentityFields:10,stageBytes,sdkBytes,combinedBytes:stageBytes+sdkBytes,copied:880,copiedBytes:copyBytes,adds,replacements,selectedParents:24,selectedChildren:32,futureEvents:56,metadataQueries:1,testMethodsExecuted:0,moduleRouting:true,wholeTargetFileMembership:true,positiveGroupClosure:true,privateReadonlyViews:true,originalResourceGates:true};
}