(function buildCurrentNative56Models(inputs,H,sdkCompatibilitySource) {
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
  },
  "anyPrimary": {
    "gitBlob": "3ae362877cb95f1ba19322ea5936610939625afa",
    "bytes": 145446,
    "sha256": "12b29386abdf079cae022a2bd4add88faecee3eaecf3079344cc5d0231e066ba"
  },
  "anyTerminal": {
    "gitBlob": "0bdb9a56972be05517cc790a379504ea8b4500c3",
    "bytes": 1164,
    "sha256": "2f07d3e71b07121c898e1de10593efc65db4715ac875532a38129060574ad3ad"
  },
  "anyNotification": {
    "gitBlob": "9857f366bca14db2a83aaa916d9be08592e23a98",
    "bytes": 5823,
    "sha256": "8bcb76cceff692284008943412304134b3deb3dc75837b5c9b11b0c94c982846"
  },
  "anyStdout": {
    "gitBlob": "9e5a7fc81453cca985f7b7861cc4c4135f17664d",
    "bytes": 5009,
    "sha256": "b7ce010fa3ebdd91e4a7c0792ed1470aea0e304eb8371a2fbde29784d04e7eea"
  },
  "anyLog": {
    "gitBlob": "af484fb1777e5a55bcb4ec1a8666e5f94f3c39a7",
    "bytes": 4976395,
    "sha256": "c1259e05878b68ebaf97966e4f7afb113930aa8da8bca987cba313557894e5d7"
  },
  "anySourceAudit": {
    "gitBlob": "ee982cc561bb9b2c9032e717521c29970563a602",
    "bytes": 1618725,
    "sha256": "9e358f223535eb85e3aafe8d2de3df8c7160dcfe2bb080831440bd6fde22c88e"
  },
  "anyQualification": {
    "gitBlob": "63263773c726e86b39597475334423edd329a04a",
    "bytes": 21600,
    "sha256": "6d83a5daec427f5e6f851b0a46b7a07f8dd691fbf5853a0d8264f52545397ca3"
  },
  "packet": {
    "gitBlob": "bfe9b60edd9a0e97d907f3ec721b248318488b07",
    "bytes": 2090781,
    "sha256": "06bf6643b6ed449cf3c92b71f907803a5abb8ca7d583b5d4a401ef11bb8d2d7a"
  },
  "go_action": {
    "gitBlob": "8b3897e215ed57ab303b040a786bc3945c80b505",
    "bytes": 42515,
    "sha256": "7e264948cdf181f50560cbb21c95b2c526611923ea2e11d859a60f0962e786ec"
  },
  "previousSummary": {
    "gitBlob": "4f4fcd6ebc0ada17e7b63f60a9b2b3224c17d912",
    "bytes": 23429,
    "sha256": "7e13b3e0151f0fb0ad195f0edbc2689151c1cb9076cead44d977b9b0b7c18693"
  }
};
const SDK_COMPATIBILITY_PIN={"gitBlob":"94622ca7e2ab9890180b110ab942e35cfda16f37","bytes":24154,"sha256":"74dddefee70dd1765c90d9683ec869153971906402824beed1f7ca661b1f4de4"};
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
function derive(inputs,H,INPUTS,split,canonical,sdkCompatibilitySource) {
 const need=(v,m)=>{if(!v)throw Error(m);},eq=(a,b)=>canonical(a)===canonical(b),pin=k=>({...INPUTS[k]});
 function names(v,label){need(Array.isArray(v)&&v.length<=4096&&v.every(x=>typeof x==="string"&&x.length>0&&x.length<=4096&&!x.includes("\0")),label+" finite names");return v;}
 function absolute(p){need(typeof p==="string"&&p.length<=4096&&p.startsWith("/")&&!p.includes("\\")&&!p.includes("\0")&&p.split("/").slice(1).every(x=>x&&x!=="."&&x!==".."),"closed absolute path "+p);return p;}
 function relative(p){need(typeof p==="string"&&p.length<=4096&&!p.startsWith("/")&&!p.includes("\\")&&!p.includes("\0")&&p.split("/").every(x=>x&&x!=="."&&x!==".."),"closed relative path "+p);return p;}
 need(eq(Object.keys(inputs).sort(),Object.keys(INPUTS).sort()),"closed input set");
 need(Object.values(INPUTS).every(p=>p&&Number.isSafeInteger(p.bytes)&&p.bytes>=0)&&Object.values(INPUTS).reduce((n,p)=>n+p.bytes,0)<=16777216,"fixed complete raw input total within16MiB");
  for(const [k,v] of Object.entries(INPUTS))need(v&&typeof inputs[k]==="string"&&Number.isSafeInteger(v.bytes)&&v.bytes<=8388608&&H.utf8(inputs[k]).length===v.bytes&&H.sha256(inputs[k])===v.sha256&&H.gitBlobSHA(inputs[k])===v.gitBlob,"whole current pin "+k);
 need(typeof sdkCompatibilitySource==="string"&&H.utf8(sdkCompatibilitySource).length===SDK_COMPATIBILITY_PIN.bytes&&H.sha256(sdkCompatibilitySource)===SDK_COMPATIBILITY_PIN.sha256&&H.gitBlobSHA(sdkCompatibilitySource)===SDK_COMPATIBILITY_PIN.gitBlob,"complete fixed SDK compatibility source");
 const sdkInputNames=["currentLog","currentPrimary","currentTerminal","currentNotification","currentStdout","currentQualification","currentSourceAudit","currentMap","retainedLog","retainedPrimary","retainedTerminal","retainedNotification","retainedStdout","retainedQualification","retainedSourceAudit","retainedMap"];
 const sdkBuilt=eval(sdkCompatibilitySource)(Object.fromEntries(sdkInputNames.map(k=>[k,inputs[k]])),H);
 const sdkPrimary=JSON.parse(inputs.currentPrimary),sdkQualification=JSON.parse(inputs.currentQualification);
 const packet=JSON.parse(inputs.packet),primary=JSON.parse(inputs.anyPrimary),terminal=JSON.parse(inputs.anyTerminal),original=JSON.parse(inputs.anyNotification),out=JSON.parse(inputs.anyStdout),anyQualification=JSON.parse(inputs.anyQualification);
 const ROOT="/var/lib/pinkha-w1-structural-native56-current1742-20261129-metadata1",ANY=ROOT+"/candidate",VIEW=ANY+"/.runtime-artifacts/sdk-source",SDK=packet.sdkRoot,MOD=packet.moduleCache,GO=packet.goRoot;
 const SDK_ROOT="/var/lib/pinkha-w1-structural-sdk838-20261129-metadata1",RETAINED_ROOT="/var/lib/pinkha-w1-structural-native56-20261129-metadata1";
 [ROOT,ANY,VIEW,SDK,MOD,GO].forEach(absolute);
 need(packet.schema==="pinkha-current1742-any904-offline-metadata-inputs-v1"&&packet.selection.parentCount===24&&packet.selection.childCount===32&&packet.selection.eventCount===56&&packet.selection.allMandatory===true&&packet.selection.oldTestsSelected===0,"current source/unchanged selection");
 const job=original.job;
 need(original.ok===true&&job.id==="job_14231d286207"&&job.type==="job_result"&&job.tool==="exec"&&job.source==="exec@host_299cf75f6b338ecd"&&job.host==="host_299cf75f6b338ecd"&&job.status==="succeeded"&&job.exit_code===0&&job.error===null&&job.output_truncated===false&&job.timeout_s===180&&job.duration_s>=0&&job.duration_s<=180&&job.output===inputs.anyStdout,"original successful ANY metadata envelope");
 need(out.status==="PASS_GO_DEPENDENCY_METADATA_ONLY"&&out.terminalReceiptQualified===true&&out.testMethodsExecuted===0&&out.dependencyPackageCount===936&&out.errors.length===0&&out.output===ROOT,"metadata-only final ANY stdout");
 for(const k of ["controlInputAuditQualified","dependencyDescriptionsQualified","externalInputAuditQualified","originalInputAuditQualified","readonlyModuleViewQualified","stagedInputAuditQualified"])need(out[k]===true&&primary[k]===true,"final current ANY flag "+k);
 for(const [k,v]of[["anyPrimary",out.primary],["anyTerminal",out.terminalCandidate]])need(v.bytes===INPUTS[k].bytes&&v.sha256===INPUTS[k].sha256,"qualified final artifact "+k);
 need(primary.status==="PROVISIONAL_NO_ACCEPTANCE"&&primary.terminalReceiptQualified===false&&primary.computedOutcome==="PASS_GO_DEPENDENCY_METADATA_ONLY"&&primary.testMethodsExecuted===0&&primary.errors.length===0&&terminal.status==="QUALIFICATION_CANDIDATE_NO_STANDALONE_ACCEPTANCE"&&terminal.terminalReceiptQualified===false&&terminal.commandsNormallyClosed===true&&terminal.primary.bytes===INPUTS.anyPrimary.bytes&&terminal.primary.sha256===INPUTS.anyPrimary.sha256,"provisional ANY primary/terminal with original final qualification");
 for(const x of [out,primary,terminal])need(x.sourcePacketSHA256===INPUTS.packet.sha256,"same current ANY packet");
 need(primary.commands.length===1&&out.commands.length===1,"one ANY query command");
 primary.commands.forEach((c,i)=>need(c.exitCode===0&&c.processGroupAbsent===true&&!c.forcedCleanup&&c.signals.length===0&&c.cleanupErrors.length===0&&c.stopReason===null&&c.logSHA256===out.commands[i].logSHA256,"normal original ANY command "+i));
 need(primary.SDKFilesCopied===0&&primary.SDKReusedSourceFiles===838&&primary.retainedSDKMetadataLogsRead===0,"exact already-qualified SDK reuse, no SDK query or copy replay");
 need(packet.sdkOriginalQualification.gitBlob===INPUTS.currentQualification.gitBlob&&packet.sdkOriginalQualification.bytes===INPUTS.currentQualification.bytes&&packet.sdkOriginalQualification.sha256===INPUTS.currentQualification.sha256,"packet binds genuine current SDK qualification");
 need(primary.sourceInputBefore.bytes===INPUTS.anySourceAudit.bytes&&primary.sourceInputBefore.sha256===INPUTS.anySourceAudit.sha256,"whole current ANY source audit");
 const actualMetadataJobs={SDK:sdkBuilt.proof.currentAuthority.jobID,ANY:job.id};
 const metadataRootQualifications={SDK:pin("currentQualification"),ANY:pin("anyQualification")};
 const sourceAuditPins={SDK:pin("currentSourceAudit"),ANY:pin("anySourceAudit")};
 need(anyQualification.schema==="pinkha-any904-current1742-metadata-root-actual-qualification-v1"&&anyQualification.status==="PASS_ONE_CURRENT_ANY904_METADATA_QUERY_NOT_NATIVE_ACCEPTANCE"&&anyQualification.job.id===job.id&&anyQualification.job.exitCode===0&&anyQualification.job.error===null&&anyQualification.job.outputTruncated===false&&anyQualification.job.providerTimeoutSeconds===180,"exact current ANY Root qualification");
 for(const key of ["currentANY904SourceComposition","current1742CombinedSourceMap","currentANYMainModuleDependencyDescriptions","SDK838ReadOnlySourceReuse","currentTargetTestFileMetadata","oneOwnedMetadataGroupNormallyClosed","originalArtifactsDurablyRetained"])need(anyQualification.acceptedScopes[key]===true,"current qualified scope "+key);
 need(anyQualification.independentDataChecks.records===936&&anyQualification.independentDataChecks.edges===126851&&anyQualification.independentDataChecks.moduleCount===123&&anyQualification.independentDataChecks.metadataQueries===1&&anyQualification.independentDataChecks.testMethodsExecuted===0&&anyQualification.sourceIdentityScope.producerFieldCount===10,"exact current ANY data and ten-field source scope");
 for(const[name,path]of[["anyPrimary","result.json"],["anyTerminal","terminal-candidate.json"],["anySourceAudit","source-inputs-before.json"],["anyLog","commands/go-list-any-tests/original.log"]]){
  const rows=anyQualification.artifacts.filter(r=>r.path===ROOT+"/"+path);need(rows.length===1&&rows[0].git===INPUTS[name].gitBlob&&rows[0].bytes===INPUTS[name].bytes&&rows[0].sha256===INPUTS[name].sha256,"current Root whole artifact "+name);
 }
 for(const[name,kind]of[["anyNotification","notification"],["anyStdout","stdout"]]){const rows=anyQualification.originalJob.filter(r=>r.name===kind);need(rows.length===1&&rows[0].gitBlob===INPUTS[name].gitBlob&&rows[0].bytes===INPUTS[name].bytes&&rows[0].sha256===INPUTS[name].sha256,"current Root original "+name);}
 need(eq(anyQualification.actualQuery.argv,[GO+"/bin/go","list","-deps","-test","-json","./internal/editor","./internal/pinkha/migrationnative"])&&anyQualification.actualQuery.cwd===ANY&&anyQualification.actualQuery.SDKMetadataSubstitutedForANYMVS===false&&anyQualification.actualQuery.SDKMetadataQueryReplayed===false&&anyQualification.actualQuery.SDKSourceFilesCopied===0,"current exact ANY query and context isolation");
 const maps={};
 for(const key of ["SDK","combined"]){const m=packet.maps[key];need(H.utf8(m.raw).length===m.bytes&&H.sha256(m.raw)===m.sha256&&H.gitBlobSHA(m.raw)===m.gitBlob,"embedded full map "+key);maps[key]=JSON.parse(m.raw);need(eq(Object.keys(maps[key].files).sort(),Object.keys(maps[key].modes).sort()),"file/mode membership");}
 need(Object.keys(maps.SDK.files).length===838&&Object.keys(maps.combined.files).length===1742&&packet.sourceComposition.stageMode===384,"exact current 838+904 stage/source maps");
 const logs={},indices={SDK:sdkBuilt.index,ANY:Object.create(null)};
 function readLog(k,count){const a=split(inputs[k]);need(a.length===count,"exact record count "+k);const seen=new Set();for(let i=0;i<a.length;i++){const r=a[i],v=r.value,id=v.ImportPath;need(typeof id==="string"&&id.length>0&&id.length<=4096&&!id.includes("\0")&&!seen.has(id)&&typeof v.Name==="string"&&v.Name&&!v.Error&&!(v.DepsErrors||[]).length&&!v.Incomplete,"unique complete metadata");seen.add(id);r.origin=k;r.recordIndex=i;r.logPin=pin(k);r.canonicalDescriptionSHA256=H.sha256(canonical(v)+"\n");r.originalRecordSHA256=H.sha256(r.raw);}logs[k]=a;return a;}
 for(const r of readLog("anyLog",936))indices.ANY[r.value.ImportPath]=r;
 need(Object.keys(indices.SDK).length===594,"592 fresh SDK records plus only two compatible retained CRDT variants");
 const declaredLog=primary.dependencySummary.rawLogs.filter(x=>x.query==="any-tests");
 need(declaredLog.length===1&&declaredLog[0].moduleContext==="ANY"&&declaredLog[0].packageRecords===936&&declaredLog[0].bytes===INPUTS.anyLog.bytes&&declaredLog[0].sha256===INPUTS.anyLog.sha256&&declaredLog[0].path===ROOT+"/commands/go-list-any-tests/original.log","current ANY raw log and original query join");
 const translations=[];
 function add(from,to,role){absolute(from);absolute(to);const old=translations.find(x=>x.from===from);if(old)need(old.to===to&&old.role===role,"unique physical translation");else translations.push({from,to,role});}
 add(RETAINED_ROOT+"/candidate/.runtime-artifacts/sdk-source",SDK,"sdk");add(RETAINED_ROOT+"/module-cache-view",MOD,"module");add(SDK_ROOT+"/module-cache-view",MOD,"module");
 add(VIEW,SDK,"sdk");add(ANY,ANY,"any");add(ROOT+"/module-cache-view",MOD,"module");add(SDK,SDK,"sdk");add(MOD,MOD,"module");add(GO,GO,"goroot");
 translations.sort((a,b)=>b.from.length-a.from.length||(a.from<b.from?-1:a.from>b.from?1:0));
 function physical(path){absolute(path);for(const t of translations)if(path===t.from||path.startsWith(t.from+"/"))return{path:absolute(t.to+path.slice(t.from.length)),role:t.role,observedPath:path};throw Error("unmapped metadata path "+path);}
 function moduleRecord(m){if(!m)return null;const x=JSON.parse(JSON.stringify(m));for(const k of ["Dir","GoMod"])if(x[k])x[k]=physical(x[k]).path;if(x.Replace)for(const k of ["Dir","GoMod"])if(x.Replace[k])x.Replace[k]=physical(x.Replace[k]).path;return x;}
 function walk(context,starts){const index=indices[context],todo=[...starts],queued=new Set(starts),seen=new Set();need(starts.length>0&&starts.length<=1024,"bounded graph starts");let edges=0;while(todo.length){const id=todo.pop();if(seen.has(id))continue;need(Object.hasOwn(index,id)&&seen.size<1024,"resolved exact identity "+id);seen.add(id);const r=index[id].value,m=r.ImportMap||{};need(typeof m==="object"&&!Array.isArray(m)&&Object.keys(m).length<=4096,"bounded import map");for(const[a,b]of Object.entries(m))need(typeof a==="string"&&typeof b==="string"&&a.length<=4096&&b.length<=4096,"exact import mapping");const deps=[...names(r.Imports||[],"Imports"),...names(r.Deps||[],"Deps")];edges+=deps.length;need(edges<=262144,"edge cap");for(const d of deps){const z=Object.hasOwn(m,d)?m[d]:d;if(z==="C"){need((r.CgoFiles||[]).length>0,"Cgo edge");continue;}need(Object.hasOwn(index,z),"missing "+context+" identity "+z);if(!queued.has(z)){need(queued.size<1024,"worklist cap before append");queued.add(z);todo.push(z);}}}return{ids:[...seen].sort(),edges};}
 const previous=JSON.parse(inputs.previousSummary);
 need(eq(packet.selection,previous.selection),"complete unchanged historical 24-parent/32-child selection packet");
 const targetSpecs=[["SDK","internal/object"],["SDK","internal/crdt"],["ANY","internal/editor"],["ANY","internal/pinkha/migrationnative"]];
 const targets=targetSpecs.map(([module,relative])=>{const importPath=(module==="SDK"?"github.com/anyproto/any-sync-sdk/":"github.com/anyproto/any/")+relative,cs=packet.selection.cohorts.filter(c=>c.module===module&&c.package===importPath);need(cs.length>0,"exact selected cohorts");return{module,relative,importPath,testMetadata:true,selectedParents:cs.flatMap(c=>c.parents),selectedChildren:cs.flatMap(c=>c.children)};});
 const walks={SDK:walk("SDK",targets.filter(t=>t.module==="SDK").flatMap(t=>[t.importPath,t.importPath+".test"])),ANY:walk("ANY",targets.filter(t=>t.module==="ANY").flatMap(t=>[t.importPath,t.importPath+".test"]))};
 need(eq(walks.SDK,sdkBuilt.nativeWalk),"complete independently-qualified current SDK native graph");
 const s=primary.dependencySummary.contexts.ANY,w=walks.ANY;
 need(w.ids.length===s.reachablePackageCount&&w.edges===s.dependencyEdges&&eq(w.ids.filter(id=>(indices.ANY[id].value.CgoFiles||[]).length),s.packagesWithCgo),"original current ANY graph/count/Cgo");
 need(eq(walks.ANY.ids,Object.keys(indices.ANY).sort()),"complete current ANY graph");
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
    if(generated){if(field==="GoFiles"){const cacheRoot=entry.origin==="retainedLog"?RETAINED_ROOT:context==="SDK"?SDK_ROOT:ROOT;need(values.length===1&&values[0].startsWith(cacheRoot+"/cache/")&&/^[0-9a-f]{2}\/[0-9a-f]{64}-d$/.test(values[0].slice((cacheRoot+"/cache/").length)),"metadata generated cache path only, never a cache read");generatedNames.push(...values);}else need(values.length===0,"closed generated source fields");}
    else for(const name of values){relative(name);const item=physical(r.Dir+"/"+name);need(item.role===dir.role&&item.path.startsWith(dir.path+"/"),"same package subtree");selected.push(item.path);addFile(item,field,id,ignore);}
    (ignore?notCompiled:direct)[field]=selected;
   }
   const metadataOnly=id==="unsafe"&&r.Standard===true&&r.Goroot===true&&dir.path===GO+"/src/unsafe";if(id==="unsafe")need(metadataOnly&&eq(r.GoFiles,["unsafe.go"]),"exact unsafe");
   const cgoFlags={};for(const f of flagFields)cgoFlags[f]=names(r[f]||[],f);
   packages.push({id,baseImportPath:id.includes(" [")?id.slice(0,id.indexOf(" [")):id,name:r.Name,forTest:r.ForTest||null,moduleContext:context,dir:dir.path,observedDir:r.Dir,standard:r.Standard===true,generatedTestMain:generated,metadataOnlyBuiltin:metadataOnly,buildActorExpected:!metadataOnly,metadata:{origin:entry.origin,originalLog:entry.logPin,recordIndex:entry.recordIndex,canonicalDescriptionSHA256:entry.canonicalDescriptionSHA256,originalRecordSHA256:entry.originalRecordSHA256},module:m,files:direct,ignoredFiles:notCompiled,cgoFlags,generatedMain:{observedMetadataCacheFiles:generatedNames,reusableCacheOrSourceAdmission:false,requiresOwnedCurrentDriverGeneratedSource:generated},imports:[...(r.Imports||[])],importMap:{...(r.ImportMap||{})},declaredTestFiles:[...(r.TestGoFiles||[])],declaredExternalTestFiles:[...(r.XTestGoFiles||[])],testFileDeclarationIsCompileInput:false});
  }
  function finish(m){return[...m.values()].sort((a,b)=>(a.path<b.path?-1:a.path>b.path?1:0)).map(x=>{x.metadataFields.sort();x.packages.sort();x.observedPaths.sort();return x;});}
  const modules=[...mods.values()].sort((a,b)=>((a.Path+"@"+(a.Version||""))<(b.Path+"@"+(b.Version||""))?-1:(a.Path+"@"+(a.Version||""))>(b.Path+"@"+(b.Version||""))?1:0));
  need(modules.length===(context==="SDK"?sdkPrimary.dependencySummary.reachableModules:primary.dependencySummary.contexts.ANY.reachableModules).length,"separate actual module count");
  models[context]={schema:"pinkha-native56-current1742-separated-compiler-input-model-v1",status:"DESCRIPTIONS_AND_EXPECTED_SOURCE_ONLY_NOT_BYTE_OR_RUNTIME_ADMISSION",moduleContext:context,actualMetadataJob:actualMetadataJobs[context],wholeInputPins:INPUTS,sourceMaps:Object.fromEntries(["SDK","combined"].map(k=>[k,{gitBlob:packet.maps[k].gitBlob,bytes:packet.maps[k].bytes,sha256:packet.maps[k].sha256}])),packageCount:packages.length,moduleCount:modules.length,metadataDependencyEdges:walks[context].edges,packages,modules,sourceFiles:finish(files),ignoredAnalyzerFiles:finish(ignored),commands:commands.filter(c=>c.moduleContext===context),canonicalRoots:{sdk:SDK,any:ANY,module:MOD,goroot:GO},exactObservedTranslations:translations,standardBuiltinAuthority:{source:pin("go_action"),rule:"Exact standard builtin/unsafe Actor=nil, original lines675-681; no nonzero compile/vet actor expected for that exact identity"},sourceFieldPolicy:{direct:directFields,ignoredAnalyzerOnly:ignoredFields,tests:"TestGoFiles/XTestGoFiles alone are declarations; compilation follows actual selected variant GoFiles only",generatedMain:"Old metadata cache files are data only; future owned driver must generate and prove the main"},acceptance:{externalBytes:false,toolchainBytes:false,gnuClosure:false,sourceInputBeforeWholeWitnessRequired:true,newSourceCopyOrMount:false,assemblyIncludes:false,cgoBuildTrace:false,currentCompilerTrace:false,originalRuntimeJob:false,testEvents:0,activeSourceAdoption:false},pending:["Whole source-inputs-before and Root aggregate qualification","Current exact external/Go byte capture or explicit accepted full11 reuse","Successful GNU/ELF/header prerequisite plus actual Cgo-generated-input audit","Context-complete assembly includes, not causal-only60 coverage","Complete bounded owner/current prerequisite gates/final closure"]};
 }
 const differences=[];for(const a of models.SDK.modules){const b=models.ANY.modules.find(x=>x.Path===a.Path);if(!b)continue;const shape=x=>({version:x.Version||null,replace:x.Replace?.Path||null,replaceVersion:x.Replace?.Version||null,main:x.Main===true});if(!eq(shape(a),shape(b)))differences.push({module:a.Path,SDK:shape(a),ANY:shape(b)});}
 const all=new Map();for(const c of ["SDK","ANY"])for(const f of models[c].sourceFiles){const old=all.get(f.path);if(old)need(old.role===f.role&&eq(old.expectedSource,f.expectedSource),"shared physical pin equality");else all.set(f.path,f);}
 return{models,metadataAuthority:{schema:"pinkha-native56-current1742-two-context-metadata-authority-v1",status:"PURE_QUALIFIED_DESCRIPTION_COMPOSITION_NOT_RUNTIME_ADMISSION",originalJobs:actualMetadataJobs,originalRootQualifications:metadataRootQualifications,sourceAudits:sourceAuditPins,retainedCRDTCompatibility:{source:SDK_COMPATIBILITY_PIN,proof:sdkBuilt.proof},sourceMaps:models.SDK.sourceMaps,recordCounts:{currentSDK:592,currentANY:936,retainedCRDTVariants:2,nativeSDK:592},noQueryReplay:true,testEvents:0},summary:{schema:"pinkha-native56-current1742-separated-model-derivation-v1",status:"PURE_DATA_RECONSTRUCTION_NOT_RUNTIME_ACCEPTANCE",inputPins:INPUTS,completeRetainedCRDTVariants:2,originalFreshMetadataRecords:1528,metadataOriginalJobs:actualMetadataJobs,contexts:Object.fromEntries(["SDK","ANY"].map(c=>[c,{packages:models[c].packageCount,modules:models[c].moduleCount,sourceFiles:models[c].sourceFiles.length,ignoredAnalyzerFiles:models[c].ignoredAnalyzerFiles.length,generatedTestMains:models[c].packages.filter(x=>x.generatedTestMain).length,metadataOnlyBuiltins:models[c].packages.filter(x=>x.metadataOnlyBuiltin).map(x=>x.id),cgoPackages:models[c].packages.filter(x=>x.files.CgoFiles.length).map(x=>x.id),byRole:Object.fromEntries(["sdk","any","module","goroot"].map(r=>[r,models[c].sourceFiles.filter(x=>x.role===r).length]))}])),perCommand:commands.map(x=>({moduleContext:x.moduleContext,target:x.target,packageIdentities:x.exactAdmittedPackageIdentities.length,selectedEvents:x.selectedEvents})),combinedUniqueDirectSourceFiles:all.size,moduleContextDifferences:differences,selection:packet.selection,noContextSubstitution:true,noHostOrCompilerOperation:true,noSourceOrResourcePolicyMutation:true,testsExecuted:0}};
}
return derive(inputs,H,INPUTS,split,canonical,sdkCompatibilitySource);
})
