(function qualifySDK838RetainedCRDT(inputs,H) {
const INPUTS={
  "currentLog": {
    "gitBlob": "7560da4c2d25d5b8bbe1e00c66bfed1ecf4fce1e",
    "bytes": 2228032,
    "sha256": "14922c260a1271a15b8331e9b6bc3d5a0d040b04d00179b7dffeb4174bc8f89e"
  },
  "currentPrimary": {
    "gitBlob": "68ca66b48d877bb592973784ad076eb60b3d9bee",
    "bytes": 99032,
    "sha256": "b96c32a4c62b6f37adedf471278f0c79f167abb3f1f7c7844522dd5ce6dc2759"
  },
  "currentTerminal": {
    "gitBlob": "9946304898b3ccdba0e8f52584ee22fee0e62cec",
    "bytes": 1146,
    "sha256": "cec0c087723dc72b3714710f1000bf556bf5e8d626a4946ec9007febc1d900b4"
  },
  "currentNotification": {
    "gitBlob": "7dfd7499e7312b04b7f3e126633a77e1556b92d0",
    "bytes": 4747,
    "sha256": "6ce4542faa133536dc676ed441782dc4c93177b1df70aafca2c200f32248dfac"
  },
  "currentStdout": {
    "gitBlob": "e229849b3b2b34793bc3b7a4a2cf2a9653ed272b",
    "bytes": 3994,
    "sha256": "baea3e19f25e0c98ef41d6d3b7588515635e1307a566f6a889da253a7989366b"
  },
  "currentQualification": {
    "gitBlob": "8b8b590421f7d7d4b91985e595aee6eb53152fb7",
    "bytes": 15376,
    "sha256": "a27f0ef848d93fb60744accfc2eb4870698ec436309af7a2563090d4da36d84b"
  },
  "currentSourceAudit": {
    "gitBlob": "694321dadb644154d3998573b4cbdb1bf6de71d5",
    "bytes": 739697,
    "sha256": "b5e951e341fd6891988492d05ad831294c39420522100345500fb9e76b7123d8"
  },
  "currentMap": {
    "gitBlob": "c8ef22cd5cb1774a1ae4e7ffdcd933381afb3e95",
    "bytes": 166640,
    "sha256": "9f3915e3d8d8c48dba82d518883126b5ecbdca6200ab0622ae10f8fcfa40442f"
  },
  "retainedLog": {
    "gitBlob": "95334335d34d33dfc136b9119e542b15f2ca90e4",
    "bytes": 110238,
    "sha256": "ddef21ec43d541f7c922bfc807e307ce29add40252a79d02a976ec1c6b9954cd"
  },
  "retainedPrimary": {
    "gitBlob": "24251b49f4fd94904528c55b744c339662fd7512",
    "bytes": 337853,
    "sha256": "7ba07b49471996166bec69e52e388620b57baa7d42c1294de6ed72d28a5a47d3"
  },
  "retainedTerminal": {
    "gitBlob": "5d088fa1956659fa5c684cbcd7cf1d2cc6518ede",
    "bytes": 1152,
    "sha256": "1abc6fada67eb732bf4ce8bba49c922a283ffd80304e9de74134a5351eb4c38c"
  },
  "retainedNotification": {
    "gitBlob": "2611386e30af7a3d74074dfe04ea7b3f4956e372",
    "bytes": 12030,
    "sha256": "f414a6b95edbdd69896d7a4b26fde7ad5d3d6864b56494dd63b81bef66e14943"
  },
  "retainedStdout": {
    "gitBlob": "010d9aa645a3981034a42579de36aac145b9ee53",
    "bytes": 10800,
    "sha256": "5c94984e7b3f2d8755abac8ef1e7074b617b2738b6fb26db04d812055596e780"
  },
  "retainedQualification": {
    "gitBlob": "d2dd2848d5fdbb835bac7bfca182eb35f7fdcd7d",
    "bytes": 340750,
    "sha256": "f33cb4a65f69a7c69dde615df5c11c75c092cd3c25d146c29df4b62a2c5da81b"
  },
  "retainedSourceAudit": {
    "gitBlob": "c1e871276b28fa9e915e9eedba1a5bb27e85e190",
    "bytes": 1596592,
    "sha256": "d2140d21dfd4621d688264912888dd7c955f6422868c22b0adde272c21c75b22"
  },
  "retainedMap": {
    "gitBlob": "99c640567edea4134e0bea3eae2460353eb1e9b1",
    "bytes": 164235,
    "sha256": "beaab7a0f5f97d1dbcb3e0cbb526663ffc652c4df22fb0a8ac18c12773963425"
  }
};
const split=(function splitGoListJSON(raw) {
 if (typeof raw !== "string" || raw.length > 8388608) throw new Error("finite Go list raw text");
 const rows=[]; let at=0;
 while(at<raw.length) {
  while(at<raw.length && /[\t\n\r ]/.test(raw[at])) at++;
  if(at===raw.length) break;
  if(raw[at]!=="{") throw new Error("top-level Go list object");
  const start=at; let depth=0, quoted=false, escaped=false;
  for(;at<raw.length;at++) {
   const ch=raw[at];
   if(quoted) { if(escaped) escaped=false; else if(ch==="\\") escaped=true; else if(ch==='"') quoted=false; continue; }
   if(ch==='"') quoted=true;
   else if(ch==="{"||ch==="[") depth++;
   else if(ch==="}"||ch==="]") { depth--; if(depth<0) throw new Error("unbalanced metadata"); if(depth===0) { at++; break; } }
  }
  if(quoted||depth!==0) throw new Error("incomplete Go list object");
  const source=raw.slice(start,at); const value=JSON.parse(source);
  if(value===null||Array.isArray(value)||typeof value!=="object") throw new Error("Go list object");
  rows.push({start,end:at,raw:source,value});
  if(rows.length>4096)throw new Error("metadata count cap");
 }
 return rows;
});
const canonical=(function stableAsciiJSON(value) {
 if(value===null)return "null";
 if(typeof value==="string")return JSON.stringify(value).replace(/[\u007f-\uffff]/g,c=>"\\u"+c.charCodeAt(0).toString(16).padStart(4,"0"));
 if(typeof value==="boolean")return value?"true":"false";
 if(typeof value==="number"){if(!Number.isSafeInteger(value))throw new Error("exact integer JSON only");return String(value);}
 if(Array.isArray(value))return "["+value.map(stableAsciiJSON).join(",")+"]";
 if(typeof value==="object")return "{"+Object.keys(value).sort().map(k=>stableAsciiJSON(k)+":"+stableAsciiJSON(value[k])).join(",")+"}";
 throw new Error("unsupported canonical JSON value");
});
function preciseJSON(raw){let out="",i=0;while(i<raw.length){if(raw[i]==='"'){let j=i+1;while(j<raw.length){if(raw[j]==="\\"){j+=2;continue;}if(raw[j++]==='"')break;}out+=raw.slice(i,j);i=j;}else if(raw[i]==="-"||/[0-9]/.test(raw[i])){const m=/^-?(?:0|[1-9]\d*)(?:\.\d+)?(?:[eE][+-]?\d+)?/.exec(raw.slice(i));if(!m)throw Error("numeric token");const t=m[0];out+=/^-?\d+$/.test(t)&&!Number.isSafeInteger(Number(t))?JSON.stringify(t):t;i+=t.length;}else out+=raw[i++];}return JSON.parse(out);}
 function names(v,label){need(Array.isArray(v)&&v.length<=4096&&v.every(x=>typeof x==="string"&&x.length>0&&x.length<=4096&&!x.includes("\0")),label+" finite names");return v;}
 function walk(context,starts){const index=indices[context],todo=[...starts],queued=new Set(starts),seen=new Set();need(starts.length>0&&starts.length<=1024,"bounded graph starts");let edges=0;while(todo.length){const id=todo.pop();if(seen.has(id))continue;need(Object.hasOwn(index,id)&&seen.size<1024,"resolved exact identity "+id);seen.add(id);const r=index[id].value,m=r.ImportMap||{};need(typeof m==="object"&&!Array.isArray(m)&&Object.keys(m).length<=4096,"bounded import map");for(const[a,b]of Object.entries(m))need(typeof a==="string"&&typeof b==="string"&&a.length<=4096&&b.length<=4096,"exact import mapping");const deps=[...names(r.Imports||[],"Imports"),...names(r.Deps||[],"Deps")];edges+=deps.length;need(edges<=262144,"edge cap");for(const d of deps){const z=Object.hasOwn(m,d)?m[d]:d;if(z==="C"){need((r.CgoFiles||[]).length>0,"Cgo edge");continue;}need(Object.hasOwn(index,z),"missing "+context+" identity "+z);if(!queued.has(z)){need(queued.size<1024,"worklist cap before append");queued.add(z);todo.push(z);}}}return{ids:[...seen].sort(),edges};}

 function need(v,m){if(!v)throw Error("current SDK838/retained CRDT: "+m);}
 const eq=(a,b)=>canonical(a)===canonical(b),pin=k=>({...INPUTS[k]});
 need(eq(Object.keys(inputs).sort(),Object.keys(INPUTS).sort()),"closed sixteen raw inputs");
 let totalBytes=0;
 for(const[k,p]of Object.entries(INPUTS)){
  need(typeof inputs[k]==="string"&&p.bytes<=8388608,"finite input "+k);
  totalBytes+=p.bytes;need(totalBytes<=16777216,"sixteen-input 16 MiB ceiling");
  need(H.utf8(inputs[k]).length===p.bytes&&H.sha256(inputs[k])===p.sha256&&H.gitBlobSHA(inputs[k])===p.gitBlob,"whole original "+k);
 }
 const OLD="/var/lib/pinkha-w1-structural-native56-20261129-metadata1";
 const CURRENT="/var/lib/pinkha-w1-structural-sdk838-20261129-metadata1";
 const OLD_VIEW=OLD+"/candidate/.runtime-artifacts/sdk-source";
 const OLD_SDK="/var/lib/pinkha-w1-structural-sdk827-20261129-metadata1/candidate";
 const SDK=CURRENT+"/candidate",MOD="/root/go/pkg/mod",GO="/mnt/development/toolchains/go1.27.4/go";
 const TARGET="github.com/anyproto/any-sync-sdk/internal/crdt",OBJECT="github.com/anyproto/any-sync-sdk/internal/object";
 const VARIANT=TARGET+" ["+TARGET+".test]",MAIN=TARGET+".test";
 const oldPrimary=preciseJSON(inputs.retainedPrimary),newPrimary=preciseJSON(inputs.currentPrimary);
 const oldAudit=preciseJSON(inputs.retainedSourceAudit),newAudit=preciseJSON(inputs.currentSourceAudit);
 const oldMap=JSON.parse(inputs.retainedMap),newMap=JSON.parse(inputs.currentMap);
 function samePin(row,p){return row&&row.gitBlob===p.gitBlob&&row.bytes===p.bytes&&row.sha256===p.sha256;}
 function declaredArtifact(rows,path,p){need(Array.isArray(rows),"artifact list");const a=rows.filter(r=>r.path===path);need(a.length===1&&samePin(a[0],p),"whole declared artifact "+path);}
 function successful(prefix,jobID,count,root,commands){
  const original=preciseJSON(inputs[prefix+"Notification"]),out=preciseJSON(inputs[prefix+"Stdout"]);
  const primary=prefix==="retained"?oldPrimary:newPrimary,terminal=preciseJSON(inputs[prefix+"Terminal"]),j=original.job;
  need(original.ok===true&&j.id===jobID&&j.type==="job_result"&&j.tool==="exec"&&j.source==="exec@host_299cf75f6b338ecd"&&j.host==="host_299cf75f6b338ecd"&&j.status==="succeeded"&&j.exit_code===0&&j.error===null&&j.output_truncated===false&&j.timeout_s===180&&j.duration_s>=0&&j.duration_s<=180&&j.output===inputs[prefix+"Stdout"],"genuine original "+prefix);
  need(out.status==="PASS_GO_DEPENDENCY_METADATA_ONLY"&&out.terminalReceiptQualified===true&&out.testMethodsExecuted===0&&out.dependencyPackageCount===count&&eq(out.errors,[])&&out.output===root,"original final metadata-only stdout "+prefix);
  for(const k of ["controlInputAuditQualified","dependencyDescriptionsQualified","externalInputAuditQualified","originalInputAuditQualified","readonlyModuleViewQualified","stagedInputAuditQualified"])need(out[k]===true&&primary[k]===true,"producer audit "+prefix+"/"+k);
  for(const[name,row]of[["Primary",out.primary],["Terminal",out.terminalCandidate]])need(row.bytes===INPUTS[prefix+name].bytes&&row.sha256===INPUTS[prefix+name].sha256,"original artifact "+prefix+name);
  need(primary.status==="PROVISIONAL_NO_ACCEPTANCE"&&primary.terminalReceiptQualified===false&&primary.computedOutcome==="PASS_GO_DEPENDENCY_METADATA_ONLY"&&primary.testMethodsExecuted===0&&primary.compilationRequested===false&&primary.testExecutionRequested===false&&eq(primary.errors,[]),"provisional primary "+prefix);
  need(terminal.status==="QUALIFICATION_CANDIDATE_NO_STANDALONE_ACCEPTANCE"&&terminal.terminalReceiptQualified===false&&terminal.commandsNormallyClosed===true&&terminal.primary.bytes===INPUTS[prefix+"Primary"].bytes&&terminal.primary.sha256===INPUTS[prefix+"Primary"].sha256,"provisional terminal "+prefix);
  need(primary.commands.length===commands&&out.commands.length===commands,"exact original command count "+prefix);
  for(let i=0;i<commands;i++){const c=primary.commands[i];need(c.exitCode===0&&c.processGroupAbsent===true&&c.forcedCleanup===false&&eq(c.signals,[])&&eq(c.cleanupErrors,[])&&c.stopReason===null&&c.logSHA256===out.commands[i].logSHA256,"normal original group "+prefix+"/"+i);}
  need(primary.sourceInputBefore.bytes===INPUTS[prefix+"SourceAudit"].bytes&&primary.sourceInputBefore.sha256===INPUTS[prefix+"SourceAudit"].sha256,"whole source audit "+prefix);
  return{jobID,primary:pin(prefix+"Primary"),terminal:pin(prefix+"Terminal"),notification:pin(prefix+"Notification"),stdout:pin(prefix+"Stdout"),qualification:pin(prefix+"Qualification"),sourceAudit:pin(prefix+"SourceAudit"),originalCommandCount:commands,originalFreshRecordCount:count,testMethodsExecuted:0};
 }
 const originalAuthority=successful("retained","job_b28f61b6bc97",943,OLD,3);
 const currentAuthority=successful("current","job_c51bc4e2238a",592,CURRENT,1);
 const oq=preciseJSON(inputs.retainedQualification),cq=preciseJSON(inputs.currentQualification);
 need(oq.status==="PASS_GO_DEPENDENCY_METADATA_ONLY"&&oq.job.id===originalAuthority.jobID&&oq.job.exitCode===0&&oq.job.truncated===false&&oq.qualificationBoundary.testMethodsExecuted===0&&oq.qualificationBoundary.compilerOrGNUClosureAccepted===false,"retained Root qualification");
 declaredArtifact(oq.artifactManifest,"source-inputs-before.json",INPUTS.retainedSourceAudit);
 declaredArtifact(oq.artifactManifest,"commands/go-list-sdk-tests/original.log",INPUTS.retainedLog);
 declaredArtifact(oq.artifactManifest,"result.json",INPUTS.retainedPrimary);
 declaredArtifact(oq.artifactManifest,"terminal-candidate.json",INPUTS.retainedTerminal);
 need(cq.status==="PASS_ONE_CURRENT_SDK838_METADATA_QUERY_NOT_NATIVE_ACCEPTANCE"&&cq.job.id===currentAuthority.jobID&&cq.job.exitCode===0&&cq.job.outputTruncated===false&&cq.acceptedScopes.currentSDKSourceComposition===true&&cq.acceptedScopes.currentDependencyDescriptions===true&&cq.independentDataChecks.records===592,"current Root qualification");
 for(const[role,path]of[["Log","commands/go-list-tests/original.log"],["SourceAudit","source-inputs-before.json"],["Primary","result.json"],["Terminal","terminal-candidate.json"]])declaredArtifact(cq.artifacts,CURRENT+"/"+path,INPUTS["current"+role]);
 need(eq(cq.actualQuery.argv,[GO+"/bin/go","list","-deps","-test","-json","./internal/object","./internal/migrationintent"])&&cq.actualQuery.cwd===SDK,"exact current query");
 need(newPrimary.retainedCRDTMetadataRerun===false&&eq(newPrimary.retainedMetadataInputs,[]),"no retained metadata query replay");
 function rawJoin(primary,label,k,records,root){const rs=primary.dependencySummary.rawLogs.filter(r=>r.query===label);need(rs.length===1&&rs[0].packageRecords===records&&rs[0].bytes===INPUTS[k].bytes&&rs[0].sha256===INPUTS[k].sha256&&rs[0].path===root+"/commands/go-list-"+label+"/original.log","actual raw log "+k);}
 rawJoin(oldPrimary,"sdk-tests","retainedLog",6,OLD);rawJoin(newPrimary,"tests","currentLog",592,CURRENT);
 function mapCheck(m,count){need(m&&eq(Object.keys(m).sort(),["files","modes"])&&Object.keys(m.files).length===count&&eq(Object.keys(m.files).sort(),Object.keys(m.modes).sort()),"whole map membership");}
 mapCheck(oldMap,827);mapCheck(newMap,838);
 need(samePin(oldAudit.currentSDK827Map,INPUTS.retainedMap)&&samePin(newAudit.currentSDK838Map,INPUTS.currentMap)&&samePin(newAudit.finalSDK838Map,INPUTS.currentMap),"original source-map declarations");
 need(oldAudit.identityFieldCount===10&&oldAudit.SDKSourceCopied===false&&oldAudit.reusedSDK827.length===827&&oldAudit.originals.length===1718&&newAudit.staged.length===838&&newAudit.originals.length===830,"source receipt membership");
 function rowIndex(rows){const out=new Map();for(let i=0;i<rows.length;i++){const r=rows[i],id=r.identity||r.identity10;need(!out.has(r.path)&&Array.isArray(id)&&id.length===10&&id[6]===r.bytes&&Number.isSafeInteger(r.bytes)&&r.bytes>=0&&/^[0-9a-f]{64}$/.test(r.sha256),"source receipt row");out.set(r.path,{row:r,index:i});}return out;}
 const oldRows=rowIndex(oldAudit.reusedSDK827),newRows=rowIndex(newAudit.staged);
 function sourceJoin(rel){
  const a=oldMap.files[rel],b=newMap.files[rel],o=oldRows.get(OLD_SDK+"/"+rel),n=newRows.get(SDK+"/"+rel);
  need(a&&b&&eq(a,b)&&oldMap.modes[rel]===newMap.modes[rel]&&o&&n&&o.row.bytes===a.bytes&&o.row.sha256===a.sha256&&n.row.bytes===b.bytes&&n.row.sha256===b.sha256,"unchanged source and both actual audits "+rel);
  const oi=o.row.identity||o.row.identity10,ni=n.row.identity||n.row.identity10;
  need(oi[2]===33152&&ni[2]===33152,"actual private staged modes");
  return{relativePath:rel,bytes:b.bytes,sha256:b.sha256,provenanceMode:newMap.modes[rel],oldAudit:{pin:pin("retainedSourceAudit"),group:"reusedSDK827",index:o.index,fields:10},currentAudit:{pin:pin("currentSourceAudit"),group:"staged",index:n.index,fields:10},currentPayloadOrFull11ReuseAdmission:false};
 }
 const packagePaths=Object.keys(newMap.files).filter(p=>p.startsWith("internal/crdt/")).sort();
 need(eq(packagePaths,Object.keys(oldMap.files).filter(p=>p.startsWith("internal/crdt/")).sort())&&packagePaths.length===62,"complete unchanged CRDT package membership");
 const packageSources=packagePaths.map(sourceJoin),moduleSources=["go.mod","go.sum"].map(sourceJoin);
 need(packageSources.reduce((s,r)=>s+r.bytes,0)===652470,"CRDT package source bytes");
 const toolPaths=[GO+"/bin/go",GO+"/pkg/tool/linux_arm64/compile",GO+"/pkg/tool/linux_arm64/link"];
 const toolEquality=toolPaths.map(path=>{const a=oldAudit.originals.filter(r=>r.path===path),b=newAudit.originals.filter(r=>r.path===path);need(a.length===1&&b.length===1&&a[0].bytes===b[0].bytes&&a[0].sha256===b[0].sha256&&eq(a[0].identity,b[0].identity),"three observed Go payload and exact historical identity10 joins");return{path,bytes:b[0].bytes,sha256:b[0].sha256,identity10Equal:true,oldAudit:pin("retainedSourceAudit"),currentAudit:pin("currentSourceAudit"),currentRuntimeToolAdmission:false};});
 const oldEnv=JSON.parse(JSON.stringify(oldPrimary.environment)),newEnv=newPrimary.environment;
 need(Object.keys(oldEnv).length===23&&Object.keys(newEnv).length===23,"closed original metadata environments");
 const environmentTranslations=[];
 for(const name of ["GOCACHE","GOMODCACHE","GOTMPDIR","TMPDIR"]){need(oldEnv[name].startsWith(OLD+"/")&&newEnv[name]===CURRENT+oldEnv[name].slice(OLD.length),"fixed metadata root-only environment difference");environmentTranslations.push({name,from:oldEnv[name],to:newEnv[name]});oldEnv[name]=newEnv[name];}
 need(eq(oldEnv,newEnv),"complete original closed environment equality after four declared root translations");
 const oldRecords=split(inputs.retainedLog),fresh=split(inputs.currentLog);
 need(oldRecords.length===6&&fresh.length===592,"exact raw records");
 function indexRows(rows,k){const index=Object.create(null);for(let i=0;i<rows.length;i++){const r=rows[i],v=r.value;need(typeof v.ImportPath==="string"&&v.ImportPath&&typeof v.Name==="string"&&v.Name&&!Object.hasOwn(index,v.ImportPath)&&!v.Error&&!(v.DepsErrors||[]).length&&!v.Incomplete,"unique complete record");r.origin=k;r.recordIndex=i;r.logPin=pin(k);r.canonicalDescriptionSHA256=H.sha256(canonical(v)+"\n");r.originalRecordSHA256=H.sha256(r.raw);index[v.ImportPath]=r;}return index;}
 const prior=indexRows(oldRecords,"retainedLog"),current=indexRows(fresh,"currentLog");
 need(prior[TARGET]&&prior[VARIANT]&&prior[MAIN]&&current[TARGET]&&!current[VARIANT]&&!current[MAIN],"exact reused record boundary");
 const oldOrd=prior[TARGET].value,newOrd=current[TARGET].value;
 function translateValue(value){
  if(typeof value==="string"){
   for(const[from,to]of[[OLD_VIEW,SDK],[OLD+"/module-cache-view",MOD],[CURRENT+"/module-cache-view",MOD]])if(value===from||value.startsWith(from+"/"))return to+value.slice(from.length);
   return value;
  }
  if(Array.isArray(value))return value.map(translateValue);
  if(value&&typeof value==="object")return Object.fromEntries(Object.entries(value).map(([k,v])=>[k,translateValue(v)]));
  return value;
 }
 const normalizedOld=translateValue(oldOrd),normalizedNew=translateValue(newOrd);
 need(eq(normalizedOld.Match,["./internal/crdt"])&&!Object.hasOwn(normalizedOld,"DepOnly")&&normalizedNew.DepOnly===true&&!Object.hasOwn(normalizedNew,"Match"),"two exact observed query-position fields");
 delete normalizedOld.Match;delete normalizedNew.DepOnly;
 need(eq(normalizedOld,normalizedNew),"entire ordinary record correspondence excluding only declared query-position fields");
 const variant=prior[VARIANT].value,main=prior[MAIN].value;
 need(variant.ForTest===TARGET&&variant.Name===newOrd.Name&&eq(variant.GoFiles,[...newOrd.GoFiles,...newOrd.TestGoFiles])&&eq(variant.Imports,[...newOrd.TestImports,...newOrd.Imports])&&eq(variant.TestGoFiles,newOrd.TestGoFiles)&&eq(variant.TestImports,newOrd.TestImports),"full unchanged compiled test-file and import selection");
 need(eq(translateValue(variant.Module),newOrd.Module)&&eq(translateValue(main.Module),newOrd.Module)&&main.Name==="main"&&!main.ForTest&&eq(main.Imports,[VARIANT,"os","reflect","testing","testing/internal/testdeps"])&&eq(main.ImportMap,{[TARGET]:VARIANT}),"exact retained generated-main module and import mapping");
 need(main.GoFiles.length===1&&main.GoFiles[0].startsWith(OLD+"/cache/")&&/^[0-9a-f]{2}\/[0-9a-f]{64}-d$/.test(main.GoFiles[0].slice((OLD+"/cache/").length)),"historical generated-cache name, never read or admitted");
 for(const id of [VARIANT,MAIN])current[id]=prior[id];
 need(Object.keys(current).length===594,"592 fresh plus only two retained variants");
 const indices={SDK:current};
 const crdt=walk("SDK",[TARGET,MAIN]),object=walk("SDK",[OBJECT,OBJECT+".test"]),native=walk("SDK",[TARGET,MAIN,OBJECT,OBJECT+".test"]);
 need(crdt.ids.length===275&&crdt.edges===17624&&H.sha256(JSON.stringify(crdt.ids))==="dc3d13264f2440782230b5aed31acf6ae3e7d06e1086d51d145b0f6c8af84db6","unchanged exact CRDT graph identity selection");
 need(object.ids.length===590&&object.edges===55721&&native.ids.length===592&&native.edges===56313,"current Object/native SDK graph");
 const excluded=Object.keys(current).filter(id=>!native.ids.includes(id)).sort();
 need(eq(excluded,["github.com/anyproto/any-sync-sdk/internal/migrationintent [github.com/anyproto/any-sync-sdk/internal/migrationintent.test]","github.com/anyproto/any-sync-sdk/internal/migrationintent.test"]),"journal-only selected variants remain separate");
 const directFields=["GoFiles","CgoFiles","CFiles","CXXFiles","MFiles","HFiles","FFiles","SFiles","SwigFiles","SwigCXXFiles","SysoFiles","EmbedFiles"];
 const ignoredFields=["IgnoredGoFiles","IgnoredOtherFiles"];
 const compiled=new Set(),allDirect=new Set(),ignored=new Set();
 for(const id of crdt.ids){
  const r=current[id].value;if(id===MAIN)continue;
  const dir=translateValue(r.Dir);
  for(const field of [...directFields,...ignoredFields])for(const name of r[field]||[]){
   need(!name.startsWith("/")&&!name.includes("..")&&!name.includes("\\")&&!name.includes("\0"),"relative declared source");
   const path=dir+"/"+name;if(ignoredFields.includes(field))ignored.add(path);else{allDirect.add(path);if(path.startsWith(SDK+"/"))compiled.add(path.slice(SDK.length+1));}
  }
 }
 const compiledSources=[...compiled].sort().map(sourceJoin);
 need(compiledSources.length===68&&allDirect.size===1772&&ignored.size===1803,"complete CRDT direct/ignored/project correspondence");
 function recordWitness(r){return{importPath:r.value.ImportPath,log:r.logPin,recordIndex:r.recordIndex,start:r.start,end:r.end,originalRecordSHA256:r.originalRecordSHA256,canonicalDescriptionSHA256:r.canonicalDescriptionSHA256};}
 const proof={
  schema:"pinkha-sdk838-retained-crdt-metadata-compatibility-v1",
  status:"QUALIFIED_DESCRIPTION_COMPOSITION_NOT_RUNTIME_OR_CURRENT_BYTE_ADMISSION",
  wholeInputs:INPUTS,originalAuthority,currentAuthority,
  freshRecordCount:592,retainedRecordCount:2,indexedRecordCount:594,nativeSDKRecordCount:592,
  retainedRecords:[recordWitness(prior[MAIN]),recordWitness(prior[VARIANT])],
  ordinaryRecordCorrespondence:{old:recordWitness(prior[TARGET]),current:recordWitness(current[TARGET]),pathTranslations:[[OLD_VIEW,SDK],[OLD+"/module-cache-view",MOD],[CURRENT+"/module-cache-view",MOD]],onlyQueryPositionDifferences:[{side:"retained",field:"Match",value:["./internal/crdt"]},{side:"current",field:"DepOnly",value:true}],remainingWholeObjectEqual:true,rawDescriptionsRetainedUnchanged:true},
  completePackageSources:packageSources,completeCompiledProjectSources:compiledSources,moduleSources,toolEquality,environmentTranslations,
  graph:{crdt:{packages:crdt.ids.length,edges:crdt.edges,packageIdentitySHA256:H.sha256(JSON.stringify(crdt.ids)),directFiles:allDirect.size,ignoredFiles:ignored.size,SDKFiles:compiledSources.length},object:{packages:object.ids.length,edges:object.edges,packageIdentitySHA256:H.sha256(JSON.stringify(object.ids))},nativeSDK:{packages:native.ids.length,edges:native.edges},excludedJournalTestVariants:excluded},
  limits:{wholeInputBytes:totalBytes,maximumRawInputBytes:8388608,wholeInputCeiling:16777216,recordCeiling:4096,graphIdentities:1024,graphEdges:262144},
  authorityLimits:{originalIdentityFieldCount:10,rawNanosecondsPreservedByReference:true,sourceIdentityFull11Claim:false,currentDependencyPayloadAdmission:false,currentToolRuntimeAdmission:false,generatedMainCacheReadOrReuse:false,metadataQueryReplayed:false,compilerOrTestRun:false,testEvents:0,sharedGNUOrOsUserAdmission:false,oldNativeBehaviorRequalified:false}
 };
 return{proof,index:current,nativeWalk:native,commandWalks:{object,crdt},canonicalRoots:{sdk:SDK,module:MOD,goroot:GO},rawInputs:INPUTS};

})
