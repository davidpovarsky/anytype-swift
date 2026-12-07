import ast,copy,datetime,difflib,hashlib,json,os,pathlib,stat
B=pathlib.Path("/mnt/development/projects/evidence/pinkha-next-255b921a")
H=B/"heading-destination-preclaim";D=H/"cold-native-r3-current-peer-proposal-r1"
assert not os.path.lexists(D),"Create-only R3 proposal already exists"
def sha(b):return hashlib.sha256(b).hexdigest()
def meta(path,b):return {"path":str(path),"bytes":len(b),"sha256":sha(b),"gitBlob":hashlib.sha1(b"blob "+str(len(b)).encode()+b"\0"+b).hexdigest()}
def read(path,expected=None):
 p=pathlib.Path(path);st=p.lstat();assert stat.S_ISREG(st.st_mode) and not p.is_symlink()
 b=p.read_bytes()
 if expected:assert sha(b)==expected,(str(p),sha(b),expected)
 return b
def js(v):return (json.dumps(v,indent=2,ensure_ascii=False)+"\n").encode()
grantPath=H/"root-cold-r3-current-peer-source-allocation-r1.json"
grantRaw=read(grantPath,"8a2ed8dddd51bb190011ad0e28f680e980212b709bd4fd445eb70621525454bf")
grant=json.loads(grantRaw);assert grant["newDirectory"]==str(D) and not grant["nativeAllocation"] and not grant["MacActions"]
parents=[
(H/"cold-native-r2-bound-controls-r1/run-heading-destination10-mac1-cold-r2.py","0f08493b13da56655b5d5b8773c37c9e060e88fa8aad6d070dc1e43f3b81b161"),
(H/"cold-native-r2-bound-controls-r1/native-spec-cold-r2.json","6b93ebfcd67f67f406d9c8e20f673924208f70df14eba11fe80d5269378a6ecc"),
(H/"cold-native-r2-bound-transport-r1/native-cold-r2-remote-dispatch.py","85ace070ec6ecc7a9da448e414a4f3f9ad176615ac3222df89b15f3b66a9bb8d"),
(H/"cold-native-r2-bound-transport-r1/launch-native-cold-r2.py","faee67b5238171b2c792b749a1db55f87f665a625f815638b64ee1aabde197a9")]
pb=[read(p,h) for p,h in parents]
names=["run-heading-destination10-mac1-cold-r3.py","native-spec-cold-r3.json","native-cold-r3-remote-dispatch.py","launch-native-cold-r3.py"]
oldGrant="3b74a295f9d23bd31b17bcd9ada00979bb963d605fea466cc7dc225091a7e371";unbound="UNBOUND_ROOT_COLD_R3_GRANT"
rows=[];allOps={}
def derive(label,parent,ops):
 cur=parent.decode();steps=[]
 for before,after,count in ops:
  assert before!=after and cur.count(before)==count,(label,before,cur.count(before),count)
  old=cur;cur=cur.replace(before,after)
  steps.append({"before":before,"after":after,"count":count,"beforeSHA256":sha(old.encode()),"afterSHA256":sha(cur.encode())})
 back=cur
 for op in reversed(steps):
  assert sha(back.encode())==op["afterSHA256"] and back.count(op["after"])==op["count"],(label,op)
  back=back.replace(op["after"],op["before"])
  assert sha(back.encode())==op["beforeSHA256"]
 assert back.encode()==parent
 allOps[label]={"parent":meta(parents[names.index(label)][0],parent),"child":meta(D/label,cur.encode()),"steps":steps,"wholeForwardExact":True,"wholeReverseExact":True}
 return cur.encode()
oldEngine='Engine current original Dictionary native2560MiB/2048MiB plus source64MiB/256MiB held through actual failure custody/disposition; this cold proposal allocates none'
newEngine='Engine conservative queued Core40 baseline2560MiB/2048MiB plus source64MiB/256MiB; current native0 and no allocation from this cold source proposal'
oldPDF='{"owner":"PDF original filename Core12 one native grant10ee is held: native1024MiB/1536MiB plus source160MiB/256MiB; actual outcome and disposition remain separate","disk":1184*1024**2,"memory":1792*1024**2'
newPDF='{"owner":"PDF current source160MiB/256MiB only after actual ended-native disposition bce475; native0, all physical originals protected","disk":160*1024**2,"memory":256*1024**2'
runner=derive(names[0],pb[0],[
('COLD_GRANT_SHA256="'+oldGrant+'"','COLD_GRANT_SHA256="'+unbound+'"',1),
('mac1-heading-destination-cold-r2','mac1-heading-destination-cold-r3',2),
('cold-r2-control-inputs','cold-r3-control-inputs',1),
('root-one-cold-native-allocation-r2.json','root-one-cold-native-allocation-r3.json',1),
(oldEngine,newEngine,1),(oldPDF,newPDF,1),
('Actual current Dictionary2624/2304 and allocated PDF1184/1792 retained.','Conservative queued Engine2624/2304 and actual PDF source160/256 after ended-only bce475 retained.',1)])
sourceMeta=meta(D/names[0],runner)
pdfPath=B/"export-document-filename-core12-full-custody-r1/postflight-r1/root-ended-core12-native-forecast-disposition-r1.json"
pdfRaw=read(pdfPath,"bce47555684979f020fa2fd9c185310a37c03023381e8667dcaed37171f592cf");pdf=json.loads(pdfRaw)
assert pdf["remainingSourceHeldMiB"]=={"disk":160,"memory":256} and pdf["endedForecastMiB"]=={"disk":1024,"memory":1536}
ownerPath=B/"root-owner-refresh-20261207-2142-r1.json";ownerRaw=read(ownerPath,"8abee5cab5cff0790dd615fe37b66b054db16f3116e1443482da84b38520efca");owner=json.loads(ownerRaw)
assert all(x["status"]=="fulfilled" for k in ["ownership","refs","newReads"] for x in owner[k])
macPath=B/"root-mac1-current-capacity-20261207-2145-r1.json";macRaw=read(macPath,"d316090a14dc90241101949f88699f063e5232af0525abc640a1691bfc51f59a");macEnvelope=json.loads(macRaw);mac=json.loads(macEnvelope["read"]["stdout"])
assert mac["atUTC"]=="2026-12-07T21:39:50.433698+00:00" and mac["headingR2PhaseAbsent"] and mac["headingR2DispatchAbsent"]
assert macEnvelope["read"]["code"]==0 and all(x["exit"]==0 and x["pidAbsent"] and x["groupAbsent"] for x in macEnvelope["ownedCommands"])
s0=json.loads(pb[1]);assert js(s0)==pb[1]
s=copy.deepcopy(s0)
def rename(v):
 if isinstance(v,str):
  return v.replace("mac1-heading-destination-cold-r2","mac1-heading-destination-cold-r3").replace("cold-r2-control-inputs","cold-r3-control-inputs").replace("root-one-cold-native-allocation-r2.json","root-one-cold-native-allocation-r3.json").replace("run-heading-destination10-mac1-cold-r2.py","run-heading-destination10-mac1-cold-r3.py")
 if isinstance(v,list):return [rename(x) for x in v]
 if isinstance(v,dict):return {k:rename(x) for k,x in v.items()}
 return v
s=rename(s)
s["controlRevision"]=s0["controlRevision"]+1
s["runner"].update(bytes=len(runner),sha256=sha(runner),gitBlob=sourceMeta["gitBlob"])
s["coldGrant"]["state"]="UNBOUND_DISTINCT_COLD_R3_SOURCE_ONLY"
s["coldGrant"]["literal"]=unbound
s["reviewStateAtFreeze"]="Root source-only continuation8a2ed8 authorizes this separate R3 proposal, not Mac staging or Native. New R3 grant is UNBOUND. The successful R2 source stage/closure88aa and its unconsumed native tuple remain immutable. All35 functions, original bounds and unknown-owner guards remain exact; only current PDF160/256, conservative Engine2624/2304 descriptions and fresh R3 identity literals change."
s["peerForecasts"][1]["scope"]="Conservative queued Core40 baseline2560/2048 plus source64/256 retained; current Engine Native0. Root source continuation8a2ed8 requires this unchanged2624/2304 floor for the next queued baseline."
assert s["peerForecasts"][1]["disk"]==2751463424 and s["peerForecasts"][1]["memory"]==2415919104
s["peerForecasts"][2].update(disk=167772160,memory=268435456,scope="Actual ended-only Root dispositionbce475 released filename Core12 native1024/1536; current PDF source160/256, native0/custody0. Physical bytes freed0; original evidence/caches remain protected.")
s["currentPDFForecastAuthority"]=meta(pdfPath,pdfRaw)
s["newControllerChanges"][-1]="R3 derives from the staged but unconsumed R2 tuple using fresh R3/UNBOUND identities and current PDF source160/256 under bce475. Engine2624/2304 remains conservative for queued Core40. All35 function bodies,301/13/fc4/417/Core10/App3, original resource/owner guards and own bounds remain byte-exact."
s["pendingConditions"][1]="Create-only distinct R3 controls require separate allocation, full staged-byte readback and actual closure. Accepted R2 all21 controls/927190B, its unconsumed Native tuple and all112 historical nodes stay unchanged; no R2 reuse or dispatch is authorized."
assert s["executionAllowed"] is False
assert s["sourceCount"]==301 and s["dependencyFiles"]==417
assert s["coldRequiredRetainedInputs"]==s0["coldRequiredRetainedInputs"]
assert s["admissionAttemptNumber"]==s0["admissionAttemptNumber"] and s["nativeAttemptNumber"]==s0["nativeAttemptNumber"]
spec=js(s)
# Exact raw UTF-8 inverse uses positional edits and intermediate full hashes.
def raw_inverse(label,parent,child):
 a=parent.decode();b=child.decode();ops=[];cur=a
 aa=a.splitlines(True);bb=b.splitlines(True);ao=[0];bo=[0]
 for line in aa:ao.append(ao[-1]+len(line))
 for line in bb:bo.append(bo[-1]+len(line))
 diffs=[x for x in difflib.SequenceMatcher(None,aa,bb,autojunk=False).get_opcodes() if x[0]!="equal"]
 for tag,ai,aj,bk,bl in reversed(diffs):
  i,j,k,l=ao[ai],ao[aj],bo[bk],bo[bl]
  old=cur;assert cur[i:j]==a[i:j];cur=cur[:i]+b[k:l]+cur[j:]
  ops.append({"offset":i,"before":a[i:j],"after":b[k:l],"beforeSHA256":sha(old.encode()),"afterSHA256":sha(cur.encode())})
 assert cur==b
 for op in reversed(ops):
  assert sha(cur.encode())==op["afterSHA256"];i=op["offset"];assert cur[i:i+len(op["after"])]==op["after"]
  cur=cur[:i]+op["before"]+cur[i+len(op["after"]):];assert sha(cur.encode())==op["beforeSHA256"]
 assert cur==a
 allOps[label]={"parent":meta(parents[names.index(label)][0],parent),"child":meta(D/label,child),"rawUTF8PositionalSteps":ops,"wholeForwardExact":True,"wholeReverseExact":True}
raw_inverse(names[1],pb[1],spec)
def json_changes(a,b,path=()):
 out=[]
 assert type(a)==type(b),(path,type(a),type(b))
 if isinstance(a,dict):
  assert list(a)==list(b),path
  for k in a:out+=json_changes(a[k],b[k],path+(k,))
 elif isinstance(a,list):
  assert len(a)==len(b),path
  for i in range(len(a)):out+=json_changes(a[i],b[i],path+(i,))
 elif a!=b:out.append({"path":list(path),"before":a,"after":b})
 return out
specChanges=json_changes(s0,s)
remote=derive(names[2],pb[2],[
(oldGrant,unbound,1),
("run-heading-destination10-mac1-cold-r2.py","run-heading-destination10-mac1-cold-r3.py",1),
("native-spec-cold-r2.json","native-spec-cold-r3.json",1),
(sha(pb[0]),sha(runner),2),(sha(pb[1]),sha(spec),2),
("mac1-heading-destination-cold-r2","mac1-heading-destination-cold-r3",1),
("controller-cold-r2-dispatch.json","controller-cold-r3-dispatch.json",1)])
launcher=derive(names[3],pb[3],[
(oldGrant,unbound,1),
(str(H/"cold-native-r2-bound-transport-r1"),str(D),1),
("native-cold-r2-remote-dispatch.py","native-cold-r3-remote-dispatch.py",1),
(sha(pb[2]),sha(remote),1),
("native-cold-r2-transport.json","native-cold-r3-transport.json",1),
("native-cold-r2-stdout.bin","native-cold-r3-stdout.bin",1),
("native-cold-r2-stderr.bin","native-cold-r3-stderr.bin",1)])
def functions(b):
 src=b.decode();t=ast.parse(src)
 return [(n.name,ast.get_source_segment(src,n)) for n in ast.walk(t) if isinstance(n,(ast.FunctionDef,ast.AsyncFunctionDef))]
assert functions(pb[0])==functions(runner) and len(functions(runner))==35
assert functions(pb[3])==functions(launcher) and len(functions(launcher))==4
assert functions(pb[2])==functions(remote)==[]
def assignment(b,name):
 t=ast.parse(b.decode())
 matches=[n for n in ast.walk(t) if isinstance(n,ast.Assign) and any(isinstance(x,ast.Name) and x.id==name for x in n.targets)]
 assert len(matches)==1,(name,len(matches));return ast.get_source_segment(b.decode(),matches[0])
unchangedAssignments=["SOURCE_STAGE_BINDINGS","COLD_REQUIRED_INPUTS","COLD_PHASE_SECONDS","COLD_RESOLVE_SECONDS","COLD_TEST_SECONDS","COLD_DISK","COLD_BUILD_DISK_STOP","COLD_MEMORY","expectedKit","apps"]
for name in unchangedAssignments:assert assignment(pb[0],name)==assignment(runner,name),name
runtime=[runner,spec,remote,launcher]
for i in [0,2,3]:ast.parse(runtime[i].decode())
inputRows=[]
for name,item in s["coldRequiredRetainedInputs"].items():
 b=read(item["path"],item["sha256"]);assert len(b)==item["bytes"]
 inputRows.append({"name":name,**meta(item["path"],b),"expectedMode":item["mode"]})
assert len(inputRows)==17
stageAcceptance=H/"cold-control-materialization-r2-final/independent-r1/root-actual-complete-source-stage-review-r1.json"
stageRaw=read(stageAcceptance,"88aa578b772063ff1e24949f58882ddda27e031879c11e4aaabdbe1ff779edc6")
observed=json.loads(stageRaw)
# Retain exact current R2 stage/observer/raw receipt; no remote or original write.
r2Paths=[
(H/"cold-control-materialization-r2-final/independent-r1/cold-controller-stage-r2.json","a39c545bac9e6795586d92b2ce1551dbff928b45280b841951259b73a92a979b"),
(H/"cold-control-materialization-r2-final/independent-r1/cold-control-independent-closure-r2.json","f80dd5c3e30edd9ab876383ae8a0f11f2e5928fb8f5faecc7821680fc32d665c")]
r2meta=[meta(p,read(p,h)) for p,h in r2Paths]
def funcs_meta(b):return [{"name":n,"sourceSHA256":sha(x.encode())} for n,x in functions(b)]
peer=grant["authorizedResourceBinding"]
floorDisk=sum(x["diskBytes"] for x in peer.values())+4*1024**3+2560*1024**2
floorMemory=sum(x["memoryBytes"] for x in peer.values())+2048*1024**2+1536*1024**2
assert floorDisk==9760*1024**2 and floorMemory==6656*1024**2
proof={
"schema":"pinkha-heading-cold-r3-minimal-source-proof/1","atUTC":datetime.datetime.now(datetime.timezone.utc).isoformat(),
"scope":"SOURCE_ONLY_NOT_INVOKED","authorization":meta(grantPath,grantRaw),
"parents":[meta(p,b) for (p,h),b in zip(parents,pb)],"runtime":[meta(D/n,b) for n,b in zip(names,runtime)],
"wholeForwardAndReverseExact":True,"sourceSubstitutions":len(allOps[names[0]]["steps"]),"sourceReplacementOccurrences":sum(x["count"] for x in allOps[names[0]]["steps"]),
"specIndexedChanges":len(specChanges),"specRawInverseSteps":len(allOps[names[1]]["rawUTF8PositionalSteps"]),
"remoteSubstitutions":len(allOps[names[2]]["steps"]),"launcherSubstitutions":len(allOps[names[3]]["steps"]),
"native35FunctionsByteExact":funcs_meta(runner),"transport4FunctionsByteExact":funcs_meta(launcher),
"unchangedTopLevelAssignments":unchangedAssignments,"retained17Inputs":inputRows,
"currentR2SourceStageAcceptance":meta(stageAcceptance,stageRaw),"preservedR2ActualRecords":r2meta,
"source301":True,"originalContracts13":True,"dependency417fc4":True,"Core10AndApp3SelectionUnchanged":True,
"nativeAttemptsThisPreparation":0,"MacActions":False,"sourceOrSharedRootEdits":False,
"actualFutureInputStage":"NOT_ALLOCATED_UNBOUND","actualFutureNative":"NOT_ALLOCATED_UNBOUND",
"currentStagePayloadBoundary":"All17 original retained inputs and original dependency Git map remain exact. A later conditional grant will replace only its own grant and new runner/spec in the existing21-file mechanism; no stage is prepared or executed here."}
plan={
"schema":"pinkha-heading-cold-r3-current-peer-proposal/1","atUTC":proof["atUTC"],
"authorization":meta(grantPath,grantRaw),"runtime":proof["runtime"],
"state":"SOURCE_ONLY_UNBOUND_STAGE_AND_NATIVE_NOT_ALLOCATED",
"currentFootprint":{"MacSourceMiB":{"disk":64,"memory":256},"MacNativeMiB":{"disk":0,"memory":0},"separateGCPSourceMiB":{"disk":256,"memory":512}},
"proposedFutureNativeMiB":{"disk":2560,"memory":2048},"unchangedBounds":{"nativeSeconds":1200,"resolveSeconds":180,"testSeconds":600,"outerWaitSeconds":1500,"outerSignalSeconds":1530,"jobs":1,"activeBuildDiskStopMiB":2048,"closureMarginMiB":512,"OSDiskFloorMiB":4096,"OSMemoryMarginMiB":1536},
"authorizedPeerFloors":peer,"currentPDFBasis":meta(pdfPath,pdfRaw),"currentOwnershipBatch":meta(ownerPath,ownerRaw),"currentMacRead":meta(macPath,macRaw),
"actualObservationUTC":mac["atUTC"],"prospectiveFilenameLabelsAreNotCaptureTimes":True,
"retainedRootObservation":{"freeDiskBytes":mac["freeDiskBytes"],"availableMemoryDerivedBytes":mac["availableMemoryDerivedBytes"],"qualifiedRoot":mac["qualifiedHEAD"]["stdout"].strip(),"ownedVReaderState":mac["vreaderLeases"][0]["body"]["state"],"ownedVReaderIncrementalDisk":mac["vreaderLeases"][0]["body"]["estimate_incremental_bytes"],"ownedVReaderIncrementalMemory":mac["vreaderLeases"][0]["body"]["estimate_incremental_memory_bytes"],"nativeProcessDiagnosticOnly":mac["nativeProcessDiagnosticOnly"],"ownedReadCommandsClosed":macEnvelope["ownedCommands"]},
"staticMissingPeerArithmetic":{"diskBytesBeforeLiveForeignAdditions":floorDisk,"memoryBytesBeforeLiveForeignAdditions":floorMemory,"diskMiB":9760,"memoryMiB":6656,"decreaseFromFrozenR2DiskMiB":1024,"decreaseFromFrozenR2MemoryMiB":1536,"actualAdmissionClaim":False,"boundary":"Original live canonical lease accounting subtracts only matched peer amounts and adds all current foreign growth/memory. Unknown-owner and unquantified refusal remains. This arithmetic is not a fresh native admission or peak prediction."},
"preservation":{"R2ConditionalGrantConsumed":False,"R2NativePhaseAbsentAtRetainedObservation":mac["headingR2PhaseAbsent"],"R2DispatchAbsentAtRetainedObservation":mac["headingR2DispatchAbsent"],"R2RuntimeParents":proof["parents"],"R2ActualSourceAcceptance":meta(stageAcceptance,stageRaw),"R2ActualRecords":r2meta,"R2StagedControls":21,"R2StagedBytes":927190,"priorRetainedNodes":112,"priorRetainedLogicalBytes":25316375,"allPriorFailuresProtected":True,"physicalBytesFreed":0,"cacheRestore":False,"reuse":False},
"attemptNumberBoundary":"R3 is a fresh namespace, not an assertion that unconsumed R2 ran. Existing numeric nativeAttemptNumber3/admissionAttemptNumber2 are retained; no native attempt occurs during preparation.",
"unboundBoundary":"All three grant gates reject UNBOUND before their own mutations. In the native controller, after a real hex grant is mechanically bound, its own empty phase mkdir still precedes actual grant-file/hash verification, exactly as reviewed; no shared/original source/cache mutation precedes that verification.",
"retainedInputBoundary":"The historical10ee PDF grant remains an immutable original retained input. Current PDF forecast authority is the later exactbce475 ended-only disposition and current Root source allocation. No historical input is rewritten.",
"next":"Root review and distinct source binding/stage/actual closure/native activation are required. No Mac invocation, source stage, compiler, cache recreation or qualifiedRoot mutation is authorized by this proposal.",
"acceptanceBoundary":"Original Core10/App3 grammar remains NOT_RUN in this lane; App6, full App typecheck, mounted Context/permission/capture/save/ACK/Undo and device remain OPEN."}
inverse={"schema":"pinkha-heading-cold-r3-whole-source-inverse/1","operations":allOps,"specIndexedChanges":specChanges,"parentSerialization":{"indent":2,"ensure_ascii":False,"sort_keys":False,"trailingNewline":True},"allRawBodiesForwardReverseExact":True}
diagnostic={"schema":"pinkha-source-preparation-read-diagnostic/1","stage":"READ_ONLY_BEFORE_ANY_R3_WRITE","event":"Combined Root ownership/capacity read exceeded connector output and local JSON.parse reported bad control character at position59968. Remote read returned0; no file or runtime modification occurred.","correction":"Read compact metadata, parse complete original authority locally, verify exact full source SHA, extract relevant current values. Entire423644B authority remains untouched at its original path/hash.","nativeExecution":False,"sourceChangeFromDiagnostic":False}
contents={n:b for n,b in zip(names,runtime)}
contents.update({"whole-r3-to-r2-inverse-r1.json":js(inverse),"source-proof-r1.json":js(proof),"source-proposal-r1.json":js(plan),"root-cold-r3-current-peer-source-allocation-r1.json":grantRaw,"source-preparation-read-diagnostic-r1.json":js(diagnostic)})
contents["runtime-r3.diff"]="".join("".join(difflib.unified_diff(a.decode().splitlines(True),b.decode().splitlines(True),fromfile=str(parents[i][0]),tofile=str(D/names[i]))) for i,(a,b) in enumerate(zip(pb,runtime))).encode()
contents["prepare-r3-source-only.py"]=GENERATOR_SOURCE.encode()
contents["prepare-r3-source-only.initial-char-diff-timeout.py"]=INITIAL_GENERATOR_SOURCE.encode()
contents["source-generation-initial-timeout-r1.json"]=js({"job":"job_ff47df04c046","toolTerminal":"timeout","durationSeconds":60.07,"finishedAt":"2026-12-07T21:50:09.366655+00:00","reportedExitCode":-1,"output":"⏱️ Timeout","originalGeneratorSHA256":sha(INITIAL_GENERATOR_SOURCE.encode()),"correctedGeneratorSHA256":sha(GENERATOR_SOURCE.encode()),"causeBoundary":"Initial character-wise difflib matching exceeded its60s source-generation limit before any create-only output write. The correction indexes whole lines for the same exact reversible UTF8 spans; runtime sources/spec changes are unchanged.","freshOutputDirectoryAbsentAtStart":True,"MacActions":False,"nativeActions":False,"numericProcessClosureClaim":False})
# All derivation, exact inverses, full rehashes and source validation precede the create-only write.
D.mkdir()
for name,b in contents.items():
 p=D/name
 with p.open("xb") as f:f.write(b)
 os.chmod(p,0o644);assert p.read_bytes()==b
rows=[dict(meta(D/n,b),mode=stat.S_IMODE((D/n).lstat().st_mode),content=b.decode() if len(b)<50000 else None) for n,b in contents.items()]
print(json.dumps({"directory":str(D),"files":rows,"counts":{"nativeFunctions":35,"transportFunctions":4,"sourceOps":proof["sourceSubstitutions"],"specIndexedChanges":len(specChanges),"specRawSteps":proof["specRawInverseSteps"],"remoteOps":proof["remoteSubstitutions"],"launcherOps":proof["launcherSubstitutions"],"retainedInputs":17},"native0":True,"MacActions":False}))
