(function buildNative56Models(inputs,H) {
const INPUTS={
  "primary": {
    "gitBlob": "24251b49f4fd94904528c55b744c339662fd7512",
    "bytes": 337853,
    "sha256": "7ba07b49471996166bec69e52e388620b57baa7d42c1294de6ed72d28a5a47d3"
  },
  "terminal": {
    "gitBlob": "5d088fa1956659fa5c684cbcd7cf1d2cc6518ede",
    "bytes": 1152,
    "sha256": "1abc6fada67eb732bf4ce8bba49c922a283ffd80304e9de74134a5351eb4c38c"
  },
  "notification": {
    "gitBlob": "2611386e30af7a3d74074dfe04ea7b3f4956e372",
    "bytes": 12030,
    "sha256": "f414a6b95edbdd69896d7a4b26fde7ad5d3d6864b56494dd63b81bef66e14943"
  },
  "stdout": {
    "gitBlob": "010d9aa645a3981034a42579de36aac145b9ee53",
    "bytes": 10800,
    "sha256": "5c94984e7b3f2d8755abac8ef1e7074b617b2738b6fb26db04d812055596e780"
  },
  "sdk_tests": {
    "gitBlob": "95334335d34d33dfc136b9119e542b15f2ca90e4",
    "bytes": 110238,
    "sha256": "ddef21ec43d541f7c922bfc807e307ce29add40252a79d02a976ec1c6b9954cd"
  },
  "sdk_space": {
    "gitBlob": "c3dd433bbddba2972d0b67e759bf701cd8d6eb78",
    "bytes": 17633,
    "sha256": "ad999cbf1ee8e2e23d2527cec7753c4cad497c7020329753923b92ad58343805"
  },
  "any": {
    "gitBlob": "f1ffb89f4c3011de9cf006b7a333aedbeba8781c",
    "bytes": 4941476,
    "sha256": "5ed552d984d72ee61cee62a2fe507cf2240966b6dc28591b57049274705d1572"
  },
  "packet": {
    "gitBlob": "43e3dcf3f58c33d2b329087d581c166bed9ec6ab",
    "bytes": 2091019,
    "sha256": "12bfd264d375e26a1b2a41828c98edc4d0d0346afdeb0b6c21c4602f700644df"
  },
  "retained594": {
    "gitBlob": "709decad6e0f1bdaf0d395cd1a7dd8b61f152deb",
    "bytes": 2241722,
    "sha256": "b86bde38f5c70b652f85db633976455c0e9b520276f0973fa91321df971109ba"
  },
  "sdk787Tests12": {
    "gitBlob": "fd35c2d36617304869930201c77339f9ef16ae52",
    "bytes": 164366,
    "sha256": "65a6c9e416fd950e7765dbcd2b7d42fd875f4dfcf7d12bcf4c3a1cbaa7c36127"
  },
  "sdk787API2": {
    "gitBlob": "bbcedacb04114d65eabcdaf1279b9793817300df",
    "bytes": 23894,
    "sha256": "a4ef8977075ad78a482f6aad349a5ac1f83984b8e41cc9ce9215018e99601f2d"
  },
  "sdk827Tests6": {
    "gitBlob": "bdb4fef54a1be1c1494ccddaccbe504299da2520",
    "bytes": 58121,
    "sha256": "48064f22d677e50f0155cc1046681956268de043532642a3059f822f073ea477"
  },
  "sdk827Dependency1": {
    "gitBlob": "5b2e0282acbadf50e0f8475a5c2910cd183e4956",
    "bytes": 8405,
    "sha256": "8684846ffada9b1fe3622bd1d8432ab8cf5cdf6d107b062b3adad985e474c648"
  },
  "go_action": {
    "gitBlob": "8b3897e215ed57ab303b040a786bc3945c80b505",
    "bytes": 42515,
    "sha256": "7e264948cdf181f50560cbb21c95b2c526611923ea2e11d859a60f0962e786ec"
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
function derive(inputs,H,INPUTS,split,canonical) {
 const need=(v,m)=>{if(!v)throw Error(m);},eq=(a,b)=>canonical(a)===canonical(b),pin=k=>({...INPUTS[k]});
 function names(v,label){need(Array.isArray(v)&&v.length<=4096&&v.every(x=>typeof x==="string"&&x.length>0&&x.length<=4096&&!x.includes("\0")),label+" finite names");return v;}
 function absolute(p){need(typeof p==="string"&&p.length<=4096&&p.startsWith("/")&&!p.includes("\\")&&!p.includes("\0")&&p.split("/").slice(1).every(x=>x&&x!=="."&&x!==".."),"closed absolute path "+p);return p;}
 function relative(p){need(typeof p==="string"&&p.length<=4096&&!p.startsWith("/")&&!p.includes("\\")&&!p.includes("\0")&&p.split("/").every(x=>x&&x!=="."&&x!==".."),"closed relative path "+p);return p;}
 need(eq(Object.keys(inputs).sort(),Object.keys(INPUTS).sort()),"closed input set");
 for(const [k,v] of Object.entries(INPUTS))need(typeof inputs[k]==="string"&&H.utf8(inputs[k]).length===v.bytes&&H.sha256(inputs[k])===v.sha256&&H.gitBlobSHA(inputs[k])===v.gitBlob,"whole pin "+k);
 const packet=JSON.parse(inputs.packet),primary=JSON.parse(inputs.primary),terminal=JSON.parse(inputs.terminal),original=JSON.parse(inputs.notification),out=JSON.parse(inputs.stdout);
 const ROOT="/var/lib/pinkha-w1-structural-native56-20261129-metadata1",ANY=ROOT+"/candidate",VIEW=ANY+"/.runtime-artifacts/sdk-source",SDK=packet.sdkRoot,MOD=packet.moduleCache,GO=packet.goRoot;
 [ROOT,ANY,VIEW,SDK,MOD,GO].forEach(absolute);
 need(packet.schema==="pinkha-native56-offline-missing-target-metadata-inputs-v1"&&packet.selection.parentCount===24&&packet.selection.childCount===32&&packet.selection.eventCount===56&&packet.selection.allMandatory===true&&packet.selection.oldTestsSelected===0,"source/selection");
 const job=original.job;
 need(original.ok===true&&job.id==="job_b28f61b6bc97"&&job.type==="job_result"&&job.tool==="exec"&&job.source==="exec@host_299cf75f6b338ecd"&&job.host==="host_299cf75f6b338ecd"&&job.status==="succeeded"&&job.exit_code===0&&job.error===null&&job.output_truncated===false&&job.timeout_s===180&&job.duration_s>=0&&job.duration_s<=180&&job.output===inputs.stdout,"original successful metadata envelope");
 need(out.status==="PASS_GO_DEPENDENCY_METADATA_ONLY"&&out.terminalReceiptQualified===true&&out.testMethodsExecuted===0&&out.dependencyPackageCount===943&&out.errors.length===0&&out.output===ROOT,"metadata-only final stdout");
 for(const k of ["controlInputAuditQualified","dependencyDescriptionsQualified","externalInputAuditQualified","originalInputAuditQualified","readonlyModuleViewQualified","stagedInputAuditQualified"])need(out[k]===true,"final flag "+k);
 for(const [k,v]of[["primary",out.primary],["terminal",out.terminalCandidate]])need(v.bytes===INPUTS[k].bytes&&v.sha256===INPUTS[k].sha256,"qualified final artifact "+k);
 need(primary.status==="PROVISIONAL_NO_ACCEPTANCE"&&primary.terminalReceiptQualified===false&&primary.computedOutcome==="PASS_GO_DEPENDENCY_METADATA_ONLY"&&primary.testMethodsExecuted===0&&primary.errors.length===0&&terminal.status==="QUALIFICATION_CANDIDATE_NO_STANDALONE_ACCEPTANCE"&&terminal.terminalReceiptQualified===false&&terminal.commandsNormallyClosed===true&&terminal.primary.bytes===INPUTS.primary.bytes&&terminal.primary.sha256===INPUTS.primary.sha256,"provisional primary/terminal with original final qualification");
 for(const x of [out,primary,terminal])need(x.sourcePacketSHA256===INPUTS.packet.sha256,"same source packet");
 need(primary.commands.length===3&&out.commands.length===3,"three commands");
 primary.commands.forEach((c,i)=>need(c.exitCode===0&&c.processGroupAbsent===true&&!c.forcedCleanup&&c.signals.length===0&&c.cleanupErrors.length===0&&c.stopReason===null&&c.logSHA256===out.commands[i].logSHA256,"normal original command "+i));
 const maps={};
 for(const key of ["SDK","combined"]){const m=packet.maps[key];need(H.utf8(m.raw).length===m.bytes&&H.sha256(m.raw)===m.sha256&&H.gitBlobSHA(m.raw)===m.gitBlob,"embedded full map "+key);maps[key]=JSON.parse(m.raw);need(eq(Object.keys(maps[key].files).sort(),Object.keys(maps[key].modes).sort()),"file/mode membership");}
 need(Object.keys(maps.SDK.files).length===827&&Object.keys(maps.combined.files).length===1724&&packet.sourceComposition.stageMode===384,"exact stage/source maps");
 const logs={},indices={SDK:Object.create(null),ANY:Object.create(null)};
 function readLog(k,count){const a=split(inputs[k]);need(a.length===count,"exact record count "+k);const seen=new Set();for(let i=0;i<a.length;i++){const r=a[i],v=r.value,id=v.ImportPath;need(typeof id==="string"&&id.length>0&&id.length<=4096&&!id.includes("\0")&&!seen.has(id)&&typeof v.Name==="string"&&v.Name&&!v.Error&&!(v.DepsErrors||[]).length&&!v.Incomplete,"unique complete metadata");seen.add(id);r.origin=k;r.recordIndex=i;r.logPin=pin(k);r.canonicalDescriptionSHA256=H.sha256(canonical(v)+"\n");r.originalRecordSHA256=H.sha256(r.raw);}logs[k]=a;return a;}
 for(const p of packet.retainedMetadata.logs){need(eq(pin(p.label),{gitBlob:p.gitBlob,bytes:p.bytes,sha256:p.sha256}),"retained raw authority");for(const r of readLog(p.label,p.expectedRecords))indices.SDK[r.value.ImportPath]=r;}
 need(Object.keys(indices.SDK).length===596,"retained596");
 const retained=Object.assign(Object.create(null),indices.SDK),fresh=[...readLog("sdk_tests",6),...readLog("sdk_space",1)];
 for(const r of fresh)indices.SDK[r.value.ImportPath]=r;
 for(const r of readLog("any",936))indices.ANY[r.value.ImportPath]=r;
 need(Object.keys(indices.SDK).length===596,"seven exact replacements");
 for(const [k,q,c,n]of[["sdk_tests","sdk-tests","SDK",6],["sdk_space","sdk-space","SDK",1],["any","any-tests","ANY",936]]){const r=primary.dependencySummary.rawLogs.find(x=>x.query===q);need(r&&r.moduleContext===c&&r.packageRecords===n&&r.bytes===INPUTS[k].bytes&&r.sha256===INPUTS[k].sha256&&r.path===ROOT+"/commands/go-list-"+q+"/original.log","original raw log join "+k);}
 const translations=[];
 function add(from,to,role){absolute(from);absolute(to);const old=translations.find(x=>x.from===from);if(old)need(old.to===to&&old.role===role,"unique physical translation");else translations.push({from,to,role});}
 for(const old of packet.retainedMetadata.oldRoots){need(old.endsWith("/candidate"),"old source suffix");add(old,SDK,"sdk");add(old.slice(0,-10)+"/module-cache-view",MOD,"module");}
 add(VIEW,SDK,"sdk");add(ANY,ANY,"any");add(ROOT+"/module-cache-view",MOD,"module");add(SDK,SDK,"sdk");add(MOD,MOD,"module");add(GO,GO,"goroot");
 translations.sort((a,b)=>b.from.length-a.from.length||(a.from<b.from?-1:a.from>b.from?1:0));
 function physical(path){absolute(path);for(const t of translations)if(path===t.from||path.startsWith(t.from+"/"))return{path:absolute(t.to+path.slice(t.from.length)),role:t.role,observedPath:path};throw Error("unmapped metadata path "+path);}
 function moduleRecord(m){if(!m)return null;const x=JSON.parse(JSON.stringify(m));for(const k of ["Dir","GoMod"])if(x[k])x[k]=physical(x[k]).path;if(x.Replace)for(const k of ["Dir","GoMod"])if(x.Replace[k])x.Replace[k]=physical(x.Replace[k]).path;return x;}
 function walk(context,starts){const index=indices[context],todo=[...starts],queued=new Set(starts),seen=new Set();need(starts.length>0&&starts.length<=1024,"bounded graph starts");let edges=0;while(todo.length){const id=todo.pop();if(seen.has(id))continue;need(Object.hasOwn(index,id)&&seen.size<1024,"resolved exact identity "+id);seen.add(id);const r=index[id].value,m=r.ImportMap||{};need(typeof m==="object"&&!Array.isArray(m)&&Object.keys(m).length<=4096,"bounded import map");for(const[a,b]of Object.entries(m))need(typeof a==="string"&&typeof b==="string"&&a.length<=4096&&b.length<=4096,"exact import mapping");const deps=[...names(r.Imports||[],"Imports"),...names(r.Deps||[],"Deps")];edges+=deps.length;need(edges<=262144,"edge cap");for(const d of deps){const z=Object.hasOwn(m,d)?m[d]:d;if(z==="C"){need((r.CgoFiles||[]).length>0,"Cgo edge");continue;}need(Object.hasOwn(index,z),"missing "+context+" identity "+z);if(!queued.has(z)){need(queued.size<1024,"worklist cap before append");queued.add(z);todo.push(z);}}}return{ids:[...seen].sort(),edges};}
 const targets=packet.targetPackages.filter(x=>x.testMetadata);
 need(targets.length===4&&targets.filter(x=>x.module==="SDK").length===2&&targets.filter(x=>x.module==="ANY").length===2,"four commands");
 const walks={SDK:walk("SDK",fresh.map(x=>x.value.ImportPath)),ANY:walk("ANY",targets.filter(t=>t.module==="ANY").flatMap(t=>[t.importPath,t.importPath+".test"]))};
 for(const c of ["SDK","ANY"]){const s=primary.dependencySummary.contexts[c],w=walks[c];need(w.ids.length===s.reachablePackageCount&&w.edges===s.dependencyEdges&&eq(w.ids.filter(id=>(indices[c][id].value.CgoFiles||[]).length),s.packagesWithCgo),"original graph/count/Cgo "+c);}
 need(eq(walks.ANY.ids,Object.keys(indices.ANY).sort()),"complete ANY graph");
 const reused=walks.SDK.ids.filter(id=>!fresh.some(r=>r.value.ImportPath===id)).map(id=>({importPath:id,canonicalDescriptionSHA256:retained[id].canonicalDescriptionSHA256}));
 need(reused.length===585&&eq(reused,primary.dependencySummary.contexts.SDK.reusedDescriptions),"all585 canonical description joins");
 const commands=targets.map(t=>{const w=walk(t.module,[t.importPath,t.importPath+".test"]);return{moduleContext:t.module,target:t.importPath,relativePackage:"./"+t.relative,selectedParents:[...t.selectedParents],selectedChildren:[...t.selectedChildren],exactAdmittedPackageIdentities:w.ids,metadataDependencyEdges:w.edges,selectedEvents:t.selectedParents.length+t.selectedChildren.length};});
 need(commands.reduce((n,c)=>n+c.selectedParents.length,0)===24&&commands.reduce((n,c)=>n+c.selectedChildren.length,0)===32,"unchanged24+32");
 const directFields=["GoFiles","CgoFiles","CFiles","CXXFiles","MFiles","HFiles","FFiles","SFiles","SwigFiles","SwigCXXFiles","SysoFiles","EmbedFiles"],ignoredFields=["IgnoredGoFiles","IgnoredOtherFiles"],flagFields=["CgoCFLAGS","CgoCPPFLAGS","CgoCXXFLAGS","CgoFFLAGS","CgoLDFLAGS","CgoPkgConfig"],models={};
 for(const context of ["SDK","ANY"]){
  const files=new Map(),ignored=new Map(),packages=[],mods=new Map(),selectedTargets=new Set(targets.filter(t=>t.module===context).map(t=>t.importPath));
  function addFile(item,field,id,isIgnored){
   const map=isIgnored?ignored:files;need(map.has(item.path)||map.size<16384,"direct file cap");let row=map.get(item.path);
   if(!row){const root={sdk:SDK,any:ANY,module:MOD,goroot:GO}[item.role],rel=relative(item.path.slice(root.length+1));let expected=null;
    if(item.role==="sdk"||item.role==="any"){const key=item.role==="sdk"?"SDK":"combined",m=maps[key],e=m.files[rel];need(e&&Number.isSafeInteger(e.bytes)&&e.bytes>=0&&/^[0-9a-f]{64}$/.test(e.sha256)&&[384,420,448,493].includes(m.modes[rel]),"exact source map member "+rel);expected={...e,provenanceMode:m.modes[rel],actualPrivateStageMode:384,mapGitBlob:packet.maps[key].gitBlob,authority:"EXPECTED_MAP_PIN_REQUIRES_CURRENT_BYTE_WITNESS"};}
    row={role:item.role,path:item.path,relativePath:rel,expectedSource:expected,metadataFields:[],packages:[],observedPaths:[],byteAdmission:"PENDING_CURRENT_CAPTURE_OR_QUALIFIED_REUSE"};map.set(item.path,row);
   }
   need(row.role===item.role,"one physical role");if(!row.metadataFields.includes(field))row.metadataFields.push(field);if(!row.packages.includes(id))row.packages.push(id);if(!row.observedPaths.includes(item.observedPath))row.observedPaths.push(item.observedPath);
  }
  for(const id of walks[context].ids){
   const entry=indices[context][id],r=entry.value,generated=id.endsWith(".test")&&!r.ForTest;
   need(!generated||(selectedTargets.has(id.slice(0,-5))&&r.Name==="main"),"selected generated test main");
   const dir=physical(r.Dir),isSDK=r.Module?.Path==="github.com/anyproto/any-sync-sdk",isANY=r.Module?.Path==="github.com/anyproto/any";
   if(isSDK)need(dir.role==="sdk","SDK source root");else if(isANY)need(context==="ANY"&&dir.role==="any","ANY root");else if(r.Module)need(dir.role==="module","external module root");else need(r.Standard===true&&r.Goroot===true&&dir.role==="goroot","standard source root");
   const m=moduleRecord(r.Module);if(m){const k=m.Path+"@"+(m.Version||"");if(mods.has(k))need(eq(mods.get(k),m),"consistent complete module "+k);else mods.set(k,m);}
   const direct={},notCompiled={},generatedNames=[];
   for(const field of [...directFields,...ignoredFields]){
    const values=names(r[field]||[],field),ignore=ignoredFields.includes(field),selected=[];
    need(new Set(values).size===values.length,"unique metadata files");
    if(generated){if(field==="GoFiles"){need(values.length===1&&values[0].startsWith(ROOT+"/cache/")&&/^[0-9a-f]{2}\/[0-9a-f]{64}-d$/.test(values[0].slice((ROOT+"/cache/").length)),"metadata generated cache path only");generatedNames.push(...values);}else need(values.length===0,"closed generated source fields");}
    else for(const name of values){relative(name);const item=physical(r.Dir+"/"+name);need(item.role===dir.role&&item.path.startsWith(dir.path+"/"),"same package subtree");selected.push(item.path);addFile(item,field,id,ignore);}
    (ignore?notCompiled:direct)[field]=selected;
   }
   const metadataOnly=id==="unsafe"&&r.Standard===true&&r.Goroot===true&&dir.path===GO+"/src/unsafe";if(id==="unsafe")need(metadataOnly&&eq(r.GoFiles,["unsafe.go"]),"exact unsafe");
   const cgoFlags={};for(const f of flagFields)cgoFlags[f]=names(r[f]||[],f);
   packages.push({id,baseImportPath:id.includes(" [")?id.slice(0,id.indexOf(" [")):id,name:r.Name,forTest:r.ForTest||null,moduleContext:context,dir:dir.path,observedDir:r.Dir,standard:r.Standard===true,generatedTestMain:generated,metadataOnlyBuiltin:metadataOnly,buildActorExpected:!metadataOnly,metadata:{origin:entry.origin,originalLog:entry.logPin,recordIndex:entry.recordIndex,canonicalDescriptionSHA256:entry.canonicalDescriptionSHA256,originalRecordSHA256:entry.originalRecordSHA256},module:m,files:direct,ignoredFiles:notCompiled,cgoFlags,generatedMain:{observedMetadataCacheFiles:generatedNames,reusableCacheOrSourceAdmission:false,requiresOwnedCurrentDriverGeneratedSource:generated},imports:[...(r.Imports||[])],importMap:{...(r.ImportMap||{})},declaredTestFiles:[...(r.TestGoFiles||[])],declaredExternalTestFiles:[...(r.XTestGoFiles||[])],testFileDeclarationIsCompileInput:false});
  }
  function finish(m){return[...m.values()].sort((a,b)=>(a.path<b.path?-1:a.path>b.path?1:0)).map(x=>{x.metadataFields.sort();x.packages.sort();x.observedPaths.sort();return x;});}
  const modules=[...mods.values()].sort((a,b)=>((a.Path+"@"+(a.Version||""))<(b.Path+"@"+(b.Version||""))?-1:(a.Path+"@"+(a.Version||""))>(b.Path+"@"+(b.Version||""))?1:0));
  need(modules.length===primary.dependencySummary.contexts[context].reachableModules.length,"module count");
  models[context]={schema:"pinkha-native56-separated-compiler-input-model-v1",status:"DESCRIPTIONS_AND_EXPECTED_SOURCE_ONLY_NOT_BYTE_OR_RUNTIME_ADMISSION",moduleContext:context,actualMetadataJob:job.id,wholeInputPins:INPUTS,sourceMaps:Object.fromEntries(["SDK","combined"].map(k=>[k,{gitBlob:packet.maps[k].gitBlob,bytes:packet.maps[k].bytes,sha256:packet.maps[k].sha256}])),packageCount:packages.length,moduleCount:modules.length,metadataDependencyEdges:walks[context].edges,packages,modules,sourceFiles:finish(files),ignoredAnalyzerFiles:finish(ignored),commands:commands.filter(c=>c.moduleContext===context),canonicalRoots:{sdk:SDK,any:ANY,module:MOD,goroot:GO},exactObservedTranslations:translations,standardBuiltinAuthority:{source:pin("go_action"),rule:"Exact standard builtin/unsafe Actor=nil, original lines675-681; no nonzero compile/vet actor expected for that exact identity"},sourceFieldPolicy:{direct:directFields,ignoredAnalyzerOnly:ignoredFields,tests:"TestGoFiles/XTestGoFiles alone are declarations; compilation follows actual selected variant GoFiles only",generatedMain:"Old metadata cache files are data only; future owned driver must generate and prove the main"},acceptance:{externalBytes:false,toolchainBytes:false,gnuClosure:false,sourceInputBeforeWholeWitnessRequired:true,newSourceCopyOrMount:false,assemblyIncludes:false,cgoBuildTrace:false,currentCompilerTrace:false,originalRuntimeJob:false,testEvents:0,activeSourceAdoption:false},pending:["Whole source-inputs-before and Root aggregate qualification","Current exact external/Go byte capture or explicit accepted full11 reuse","Successful GNU/ELF/header prerequisite plus actual Cgo-generated-input audit","Context-complete assembly includes, not causal-only60 coverage","Complete bounded owner/current prerequisite gates/final closure"]};
 }
 const differences=[];for(const a of models.SDK.modules){const b=models.ANY.modules.find(x=>x.Path===a.Path);if(!b)continue;const shape=x=>({version:x.Version||null,replace:x.Replace?.Path||null,replaceVersion:x.Replace?.Version||null,main:x.Main===true});if(!eq(shape(a),shape(b)))differences.push({module:a.Path,SDK:shape(a),ANY:shape(b)});}
 const all=new Map();for(const c of ["SDK","ANY"])for(const f of models[c].sourceFiles){const old=all.get(f.path);if(old)need(old.role===f.role&&eq(old.expectedSource,f.expectedSource),"shared physical pin equality");else all.set(f.path,f);}
 return{models,summary:{schema:"pinkha-native56-separated-model-derivation-v1",status:"PURE_DATA_RECONSTRUCTION_NOT_RUNTIME_ACCEPTANCE",inputPins:INPUTS,completeRetainedSDKCanonicalJoins:585,originalFreshMetadataRecords:943,contexts:Object.fromEntries(["SDK","ANY"].map(c=>[c,{packages:models[c].packageCount,modules:models[c].moduleCount,sourceFiles:models[c].sourceFiles.length,ignoredAnalyzerFiles:models[c].ignoredAnalyzerFiles.length,generatedTestMains:models[c].packages.filter(x=>x.generatedTestMain).length,metadataOnlyBuiltins:models[c].packages.filter(x=>x.metadataOnlyBuiltin).map(x=>x.id),cgoPackages:models[c].packages.filter(x=>x.files.CgoFiles.length).map(x=>x.id),byRole:Object.fromEntries(["sdk","any","module","goroot"].map(r=>[r,models[c].sourceFiles.filter(x=>x.role===r).length]))}])),perCommand:commands.map(x=>({moduleContext:x.moduleContext,target:x.target,packageIdentities:x.exactAdmittedPackageIdentities.length,selectedEvents:x.selectedEvents})),combinedUniqueDirectSourceFiles:all.size,moduleContextDifferences:differences,selection:packet.selection,noContextSubstitution:true,noHostOrCompilerOperation:true,noSourceOrResourcePolicyMutation:true,testsExecuted:0}};
}
return derive(inputs,H,INPUTS,split,canonical);
})
