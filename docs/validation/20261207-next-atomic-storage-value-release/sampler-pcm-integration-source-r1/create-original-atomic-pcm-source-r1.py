import ast,datetime,difflib,hashlib,json,os,re,stat
from pathlib import Path
B=Path("/mnt/development/projects/evidence/pinkha-next-255b921a")
A=B/"atomic-storage-release-preclaim"
S=A/"sampler-pcm-integration-source-r1"
N=A/"native-acceptance-source-r3-current-engine-identity"
O=A/"native-outer-r3-current-engine-identity"
C=B/"core40-baseline-r3-failure-repair-r1"
AGENT="agent-8af61d3d52e94198b2d2a0e250635bbb"
RUN="chat-f4487ab8e6b34c8dabbdda5d676e76ed"
observed={}
def sha(b):return hashlib.sha256(b).hexdigest()
def blob(b):return hashlib.sha1(b"blob "+str(len(b)).encode()+b"\0"+b).hexdigest()
def identity(st):return [st.st_dev,st.st_ino,st.st_mode,st.st_uid,st.st_gid,st.st_size,st.st_mtime_ns,st.st_ctime_ns]
def read(p):
 p=Path(p);st=p.lstat();assert stat.S_ISREG(st.st_mode) and not p.is_symlink(),str(p)
 b=p.read_bytes();assert len(b)==st.st_size and identity(st)==identity(p.lstat()),str(p)
 row={"path":str(p),"bytes":len(b),"sha256":sha(b),"gitBlob":blob(b),"identity":identity(st)}
 if str(p) in observed:assert observed[str(p)]==row,("source_changed",str(p))
 observed[str(p)]=row
 return b
def info(p):
 b=read(p);return {"path":str(p),"bytes":len(b),"sha256":sha(b),"gitBlob":blob(b)}
def pin(p,n,h):
 b=read(p);assert len(b)==n and sha(b)==h,(str(p),len(b),sha(b));return b
def rowcheck(row):
 b=pin(row["path"],row["bytes"],row["sha256"]);g=row.get("gitBlob",row.get("gitBlobSHA"))
 if g is not None:assert blob(b)==g,row["path"]
 return info(row["path"])
def functions(b):
 lines=b.decode().splitlines(True)
 return {n.name:"".join(lines[n.lineno-1:n.end_lineno]).encode() for n in ast.parse(b).body if isinstance(n,ast.FunctionDef)}
def transform(parent,ops):
 current=parent;steps=[]
 for before,after in ops:
  before=before.encode();after=after.encode();assert before and before!=after and current.count(before)==1
  at=current.index(before);following=current[:at]+after+current[at+len(before):]
  assert following[:at]+before+following[at+len(after):]==current
  steps.append({"offset":at,"before":before.decode(),"after":after.decode(),"oldBytes":len(before),"newBytes":len(after),"beforeSHA256":sha(current),"afterSHA256":sha(following)})
  current=following
 restored=current
 for step in reversed(steps):
  at=step["offset"];old=step["before"].encode();new=step["after"].encode()
  assert sha(restored)==step["afterSHA256"] and restored[at:at+len(new)]==new
  restored=restored[:at]+old+restored[at+len(new):]
  assert sha(restored)==step["beforeSHA256"]
 assert restored==parent
 return current,steps
def encoded(v):return (json.dumps(v,ensure_ascii=False,sort_keys=True,indent=2)+"\n").encode()
def create(path,b):
 assert path.parent==S and not os.path.lexists(path),str(path)
 with path.open("xb") as f:f.write(b)
 assert read(path)==b
 return info(path)
grant=pin(S/"root-original-atomic-sampler-source-grant-r1.json",2758,"28e5dfe15373c53ae9ad27b1a52780c6f4afa7c7133ffcd8d1aa7c730711b0b3")
g=json.loads(grant)
assert g["sole_source_and_product_owner"]==AGENT and g["run"]==RUN
assert g["allocation"]=={"GCPDiskMiB":160,"GCPMemoryMiB":256,"MacActions":0,"NativeActions":0}
intake=pin(S/"fresh-owned-source-intake-r1.json",36955,"1c6b25036a02d00685665de6f4527461a68eb57626aa2b952e4f87a3d5f6138b")
acceptance=pin(C/"root-focused-sampler-source-acceptance-r1.json",3506,"5d317a3fdf56dee1eb6da2c882cf0e8ec447712693507b24b3fccadb8239bace")
ac=json.loads(acceptance);assert ac["status"]=="ACCEPTED_SOURCE_AND_EXECUTED_GCP_CONTROL_BOUNDARY"
assert ac["nativeInvocationAuthorized"] is False
for row in ac["inputs"]:rowcheck(row)
core_parent=pin(B/"core40-resolver-module-lock-fix-root-r1/allocated_owned_bytes.module-lock-r2.py",5715,"81807f88f5bbe9f8493e782d31fad13b49268e7ff3a2a8dea0e73210159ba1fb")
core_child=pin(C/"allocated_owned_bytes.pcm-tmp-r1.py",6599,"a909306ea8700ad258fe536a0330eb5b1384480ae9cc9264d8c6c2b002e40c8d")
core_proof=json.loads(pin(C/"source-proposal-and-whole-inverse-r1.json",12441,"3730260333c2f97f1a4a13170ec6e373653f445f7630ee6d088648d4fd8f8c3e"))
controls=pin(C/"pcm-tmp-boundary-probes-r1.json",37159,"f7ff767cdc8bb08359d177bd062fcfbaa3204b874bc3a98a2a1c010f4e2ac9f2")
tests=json.loads(controls)
harness=pin(C/"run-pcm-tmp-boundary-probes-r1.py",15043,"dec182abec1bf49630a0186fbe39b4ee8b2ff2fc51b0892ccda68df96cd28c52")
core_controller=pin(C/"baseline-controller-source-only-prototype-r1.py",82774,"317aecba4f46fea7f8abc2de42c592c0ae403d23d6b7599cadffa5553968427b")
assert tests["testCount"]==tests["passed"]==len(tests["observations"])==36 and tests["failed"]==0
assert tests["source"]=={"functionSHA256":sha(core_child),"originalFunctionSHA256":sha(core_parent),"prototypeSHA256":sha(core_controller)}
assert tests["runtimeProductAcceptance"] is False and tests["MacActions"]==0
assert all(x["result"]=="PASS_CONTROL_BOUNDARY" for x in tests["observations"])
assert len(tests["actualOwnedGCPProcessClosure"])==3 and all(x["parentReaped"] and x["pidAbsent"] and x["groupAbsent"] and x["exit"]==0 for x in tests["actualOwnedGCPProcessClosure"])
mapping=[('"original-native40"','"original-native10"'),('".anytypecore-cohort40-owner.json"','".atomic-storage-owner.json"')]
atomic_original=pin(N/"allocated_owned_bytes.atomic-module-lock-r2.py",5709,"c6761ff7a9474acf2219df40361779907eecb303ead595ed9663e58710e27d30")
mapped_original,old_map=transform(core_parent,mapping);assert mapped_original==atomic_original
mapped_child,new_map=transform(core_child,mapping)
ops=[(x["before"],x["after"]) for x in core_proof["literalChanges"]]
assert len(ops)==5
assert transform(core_parent,ops)[0]==core_child
atomic_child,atomic_steps=transform(atomic_original,ops);assert atomic_child==mapped_child
assert len(atomic_child)==6593 and ast.dump(ast.parse(atomic_child))==ast.dump(ast.parse(mapped_child))
assert all(x not in atomic_child.decode() for x in ['"original-native40"','".anytypecore-cohort40-owner.json"'])
f=json.loads(pin(N/"whole-source-inverse-and-control-freeze-r1.json",282710,"6077ff41aaebed9ac9258a4b519a01ca3e4042ac91d8bf77cc69a2d718fa5da2"))
p=json.loads(pin(O/"root-review-binding-r1.json",125243,"c6324d11d452c3ab7898c7234d7601e537931f33e0f410eac59fa7f0bb12dbc7"))
pin(O/"root-review-binding-public-full-readback-r1.json",39653,"518dbfd84c2957542666c4eae7a3e8938237c8a5722cfc3a49510f31ec8a99ed")
protected=[rowcheck(x) for x in p["protectedBeforeAfterExact"]];assert len(protected)==214
current=[rowcheck(x) for x in f["allFrozenControls"]];old=[rowcheck(x) for x in f["oldOriginalInventory"]]
assert len(current)==42 and len(old)==144 and sum(x["bytes"] for x in current)==1368275
bound=[]
for name,v in p["profiles"].items():
 for key in ["allocation","launcher","launch"]:
  q=Path(v[key]["childPath"]);b=read(q);assert len(b)==v[key]["childBytes"] and sha(b)==v[key]["childSHA256"]
  bound.append(info(q))
assert len(bound)==6
product_original=pin(A/"source-r1/AtomicStorage.original.swift",700,"5197893967990bb38bcbc9d6584f4b52eff3e7624ff2a9f6c7ff8e18e6789add")
product_candidate=pin(A/"source-r1/AtomicStorage.candidate.swift",781,"9f2f32536771c7683d4228007f8693164d7740a542eacefe4e33f311efb961ee")
fixture=pin(A/"source-r1/AtomicStorageReleaseTests.swift",27334,"a95fa6ba97b995b37886c1f3f21af439f0e587ea5c220937fa5b4471a65c5946")
methods=sorted(re.findall(r"^    func (test\w+)\(",fixture.decode(),re.M));assert len(methods)==10
profiles={};prototypes={};packages=[]
core_funcs=functions(core_controller)
for name,expected_count,expected_sha in [("baseline",43,"933113aaeb21a0146beae8af1b4f8c359f6c1f5b93ead559b5dae3487770a25a"),("candidate",44,"d9ba9bbedea22ee5f9e4296291847837dbd1c28b70556430646b95c3ccb9f529")]:
 q=N/name/"run_original_anytypecore_baseline.py";before=read(q);assert sha(before)==expected_sha
 funcs=functions(before);assert len(funcs)==expected_count and funcs["allocated_owned_bytes"]==atomic_original
 assert before.count(atomic_original)==1
 at=before.index(atomic_original);after=before[:at]+atomic_child+before[at+len(atomic_original):]
 assert after[:at]+atomic_original+after[at+len(atomic_child):]==before
 childfuncs=functions(after);assert set(funcs)==set(childfuncs)
 assert [x for x in funcs if funcs[x]!=childfuncs[x]]==["allocated_owned_bytes"]
 others={x:{"bytes":len(b),"sha256":sha(b),"rawUnchanged":b==childfuncs[x]} for x,b in funcs.items() if x!="allocated_owned_bytes"}
 assert len(others)==expected_count-1 and all(x["rawUnchanged"] for x in others.values())
 helpers={}
 for label in ["regular","stable_identity","remaining","now","sha"]:
  assert funcs[label]==core_funcs[label]
  helpers[label]={"bytes":len(funcs[label]),"sha256":sha(funcs[label]),"exactAcceptedCoreHelper":True}
 strings=[]
 tree=ast.parse(before)
 for node in ast.walk(tree):
  if isinstance(node,ast.Constant) and node.value in ["original-native10",".atomic-storage-owner.json"]:
   contexts=[v.name for v in tree.body if isinstance(v,ast.FunctionDef) and v.lineno<=node.lineno<=v.end_lineno]
   strings.append({"value":node.value,"line":node.lineno,"function":contexts[0] if contexts else "module"})
 assert any(x["value"]=="original-native10" and x["function"]!="allocated_owned_bytes" for x in strings)
 assert any(x["value"]==".atomic-storage-owner.json" and x["function"]!="allocated_owned_bytes" for x in strings)
 spec=json.loads(read(N/name/"native-spec.json"))
 assert spec["executionBinding"] is None and all(x is None for x in spec["sourceReview"].values())
 assert spec["methods"]==10 and spec["jobs"]==1 and spec["resultPolicy"]["candidateAuthorized"] is False
 inputs=[];future=[]
 for row in spec["inputs"]:
  path=N/name/"inputs"/row["path"]
  if row["sha256"] is None:
   assert name=="candidate" and row=={"bytes":None,"mode":"100644","path":"accepted-baseline-disposition.json","sha256":None}
   assert not os.path.lexists(path);future.append(row)
  else:pin(path,row["bytes"],row["sha256"]);inputs.append(info(path))
 assert len(inputs)==10 and sum(x["bytes"] for x in inputs)==507411 and len(future)==(1 if name=="candidate" else 0)
 package=json.loads(read(N/name/"inputs/original-package-inputs.json"))
 bodies={x["path"]:x["content"].encode() for x in package["originalBodies"]};assert len(bodies)==68
 assert package["newIdenticalFixture"]["content"].encode()==fixture
 bodies[package["newIdenticalFixture"]["path"]]=fixture
 if name=="candidate":
  assert package["candidateOnlyReplacement"]["content"].encode()==product_candidate
  bodies[package["candidateOnlyReplacement"]["path"]]=product_candidate
 assert len(bodies)==69 and set(bodies)==set(package[name+"Files"])
 rows=[]
 for path,b in sorted(bodies.items()):
  row=package[name+"Files"][path];assert len(b)==row["bytes"] and sha(b)==row["sha256"] and blob(b)==row["gitBlob"] and row["gitMode"]=="100644"
  rows.append({"path":path,"bytes":len(b),"sha256":sha(b),"gitBlob":blob(b)})
 assert sum(x["bytes"] for x in rows)==(150664 if name=="baseline" else 150745)
 dep=json.loads(read(N/name/"inputs/original-dependency-git-map.json"));app=json.loads(read(N/name/"inputs/original-App-Package.resolved"))
 assert dep["trackedEntries"]==1028 and dep["regularFiles"]==1026 and dep["literalSymlinks"]==2 and len(dep["consumedPins"])==3
 assert dep["originalAppPinEntries"]==len(app["pins"])==80
 packages.append({"profile":name,"source":f["profiles"][name]["source"],"all69FullBodiesHashAndGitBlobExact":True,"rows":rows,"fixtureSHA256":sha(fixture),"methods":methods,"pins":3,"dependencyEntries":1028,"AppPins":80})
 allocation=json.loads(read(O/name/"root-allocation.review-bound.template.json"))
 launch=json.loads(read(O/name/"launch-spec.review-bound.template.json"))
 assert allocation["authorized"] is False and launch["nativeAllocation"] is False
 assert name!="candidate" or (allocation["candidateAuthorized"] is True and launch["candidateAuthorized"] is True and launch["baselinePrerequisite"] is None and spec["baselinePrerequisite"] is None)
 prototypes[name]=after
 profiles[name]={"originalController":info(q),"newPrototypePath":str(S/(name+"-controller-source-only-prototype-r1.py")),"newPrototypeBytes":len(after),"newPrototypeSHA256":sha(after),"newPrototypeGitBlob":blob(after),"changedFunction":"allocated_owned_bytes","wholeControllerInverse":{"offset":at,"oldBytes":len(atomic_original),"newBytes":len(atomic_child),"parentSHA256":sha(before),"childSHA256":sha(after),"originalFunctionSHA256":sha(atomic_original),"newFunctionSHA256":sha(atomic_child),"fullForwardAndReverseExact":True,"prefixSuffixUnchanged":True},"totalFunctions":expected_count,"rawUnchangedFunctions":others,"calledHelperMappings":helpers,"originalCallerAndOwnerBindings":strings,"originalNativeSpec":info(N/name/"native-spec.json"),"allOriginalBoundInputs":inputs,"qualifiedBaselineFutureInput":future,"actualAuthorization":False,"nativeAllocation":False,"candidateProfileMarkerInert":name=="candidate","executionBinding":None,"prototypeExecutableDispatchAuthorized":False}
# All immutable originals and source evidence are compared again before any source output write.
for row in list(observed.values()):read(row["path"])
outputs={}
outputs["function"]=create(S/"allocated_owned_bytes.atomic-pcm-tmp-r1.py",atomic_child)
for name,b in prototypes.items():outputs[name]=create(S/(name+"-controller-source-only-prototype-r1.py"),b)
diff="".join(difflib.unified_diff(atomic_original.decode().splitlines(True),atomic_child.decode().splitlines(True),fromfile="original-Atomic-c6761-allocated_owned_bytes",tofile="original-native10-only-pcm-temporary-sampling"))
outputs["diff"]=create(S/"single-function-atomic-pcm-tmp-r1.diff",diff.encode())
reused={"schema":"pinkha.atomic-pcm-exact-control-evidence-reuse/1","atUTC":datetime.datetime.now(datetime.timezone.utc).isoformat(),"owner":AGENT,"run":RUN,"acceptedRootSource":info(C/"root-focused-sampler-source-acceptance-r1.json"),"original36Controls":info(C/"pcm-tmp-boundary-probes-r1.json"),"originalHarness":info(C/"run-pcm-tmp-boundary-probes-r1.py"),"sourceFunction":info(C/"allocated_owned_bytes.pcm-tmp-r1.py"),"atomicFunction":outputs["function"],"literalMappingExactly":new_map,"oldOriginalMappingExactly":old_map,"fiveOriginalCalledHelpersExactPerProfile":{k:v["calledHelperMappings"] for k,v in profiles.items()},"all36Cases":[{"name":x["name"],"result":x["result"],"expected":x["expected"],"actualErrorType":x["actualError"]["type"] if x["actualError"] else None,"originalUnfixedNegativeControl":x["originalUnfixedNegativeControl"]} for x in tests["observations"]],"inheritedExecutedControlCount":36,"executedByThisAtomicAdaptation":0,"newControlSuiteCreated":False,"newProcessesStarted":0,"mappingRationale":"Both the original and repaired complete function bytes are identical after exactly the existing original-native40 to original-native10 phase literal and .anytypecore-cohort40-owner.json to .atomic-storage-owner.json path literal. Both called original input helpers and deadline/time/hash helpers are raw-byte exact. Actual original Atomic callers and owner-file writers already bind those same original Atomic literals; every other byte, guard and numeric constant is preserved. The former accepted controls modeled phase labels; their real filesystem/Popen boundaries therefore map without new uncovered code or a duplicate suite.","distinctUncoveredAdaptationRisk":None,"referenceScope":tests["method"],"originalGCPChildrenReaped":tests["actualOwnedGCPProcessClosure"],"NativeTests":0,"MacActions":0,"runtimeProductAcceptance":False}
outputs["reusedControls"]=create(S/"reused-original36-control-evidence-r1.json",encoded(reused))
proof={"schema":"pinkha.atomic-original-sampler-pcm-source-integration/1","atUTC":datetime.datetime.now(datetime.timezone.utc).isoformat(),"sourceOwner":AGENT,"run":RUN,"conversation":g["conversation_id"],"task":g["task"],"branch":g["branch"],"expectedBranchParent":g["headRead"],"status":"IMPLEMENTED_SOURCE_ONLY_NEVER_DISPATCH_PROTOTYPES","grant":info(S/"root-original-atomic-sampler-source-grant-r1.json"),"freshOwnership":info(S/"fresh-owned-source-intake-r1.json"),"acceptedCoreSource":info(C/"root-focused-sampler-source-acceptance-r1.json"),"coreSourceInverse":info(C/"source-proposal-and-whole-inverse-r1.json"),"originalAtomicFunction":info(N/"allocated_owned_bytes.atomic-module-lock-r2.py"),"outputs":outputs,"coreOriginalToAtomicOriginalTwoLiteralInverse":old_map,"coreAcceptedToAtomicAcceptedTwoLiteralInverse":new_map,"originalAtomicFiveChangeWholeFunctionInverse":atomic_steps,"fullForwardReverseFunctionExact":True,"profiles":profiles,"all214PriorProtectedBodiesUnchanged":protected,"all42FrozenControlsUnchanged":current,"all144OriginalFilesUnchanged":old,"allSixReviewedBoundSourcesUnchanged":bound,"originalProduct":info(A/"source-r1/AtomicStorage.original.swift"),"candidateProduct":info(A/"source-r1/AtomicStorage.candidate.swift"),"originalTenFixture":info(A/"source-r1/AtomicStorageReleaseTests.swift"),"originalPackageAndDependencyProofs":packages,"sourceVerification":{"PythonASTAndCompleteByteInverses":True,"existingCoreGCPControlsReused":36,"newControlsExecuted":0,"generatedRuntimeProgramsExecuted":0,"MacActions":0,"SSHActions":0,"SwiftActions":0,"NativeMethods":0},"preservedGuards":{"soleRetainedNativeChild":"original-native10 only","ownerFile":".atomic-storage-owner.json","temporaryLeaf":"cache/derived-data/ModuleCache.noindex/<uppercase alphanumeric key>/<bounded module name>.pcm.tmp","nativePhaseOnly":True,"resolverPermanentSourceControlAndUnknownChildrenStrict":True,"ownedRegularFileOnlyOnTemporaryRevival":True,"retainedOriginalModuleLockAndIntermediateScopes":True,"twoSweepsMaximum":2,"inspectedNodeBound":150000,"recordedRaceBound":256,"allocatedBytes":"original st_blocks*512, inode deduplication and largest observed sample retained","allOtherFunctionsAndNumericGuardsExact":True},"futureExecution":"These two complete source-only prototypes intentionally retain every prior control/path literal outside the one replaced function to prove a full one-function inverse. They must never be executed or staged. A future original attempt needs separately authorized fresh namespaces, exact review/spec/hash bindings, live capacity and one-use Root grant.","originalCandidateTrueProfileMarkerRemainsInert":True,"actualQualifiedBaseline":None,"actualNativeGrant":None,"resourceRelease":False}
outputs["proof"]=create(S/"complete-source-inverse-and-control-reuse-r1.json",encoded(proof))
for row in list(observed.values()):read(row["path"])
print(json.dumps({"status":proof["status"],"outputs":outputs,"changedFunctionOnly":"allocated_owned_bytes","unchangedFunctions":{"baseline":42,"candidate":43},"originalFixtureMethods":10,"CoreExecutedControlsReused":36,"AtomicNewControlsExecuted":0,"MacActions":0,"NativeActions":0,"allFrozenOriginalsUnchanged":True},ensure_ascii=False))
