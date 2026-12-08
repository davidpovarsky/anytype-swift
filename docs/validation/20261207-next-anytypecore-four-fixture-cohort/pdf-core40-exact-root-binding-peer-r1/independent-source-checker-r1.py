import ast,datetime,hashlib,json,os,stat,traceback
from pathlib import Path
B=Path("/mnt/development/projects/evidence/pinkha-next-255b921a")
E=B/"pdf-core40-exact-root-binding-peer-r1"
A=B/"anytypecore-four-fixture-cohort-preclaim"
N=A/"native-controller-r3-current-pdf-identity"
O=A/"native-outer-r4-current-pdf-identity"
P=B/"pdf-core40-r3-current-peer-source-review-r1"
AGENT="agent-8af61d3d52e94198b2d2a0e250635bbb"
RUN="chat-f4487ab8e6b34c8dabbdda5d676e76ed"
INNER="bee8b7de6b43ba60cf8fa8803877078b4514a461c88375522fc32628f1bd5556"
OUTER="be14ff0037c8644bbd4ddcbac2703168e3bb64afb6cc194a1e2c6b428141c883"
observed={}
def sha(b):return hashlib.sha256(b).hexdigest()
def blob(b):return hashlib.sha1(b"blob "+str(len(b)).encode()+b"\0"+b).hexdigest()
def ident(s):return [s.st_dev,s.st_ino,s.st_mode,s.st_uid,s.st_gid,s.st_size,s.st_mtime_ns,s.st_ctime_ns]
def read(p):
 p=Path(p);s=p.lstat()
 assert stat.S_ISREG(s.st_mode) and not p.is_symlink(),str(p)
 b=p.read_bytes()
 assert len(b)==s.st_size and ident(s)==ident(p.lstat()),str(p)
 row={"path":str(p),"bytes":len(b),"sha256":sha(b),"gitBlob":blob(b),"identity":ident(s)}
 if str(p) in observed:assert observed[str(p)]==row,("changed",str(p))
 observed[str(p)]=row
 return b
def info(p):
 b=read(p)
 return {"path":str(p),"bytes":len(b),"sha256":sha(b),"gitBlob":blob(b)}
def pin(p,n,h):
 b=read(p);assert len(b)==n and sha(b)==h,(str(p),len(b),sha(b));return b
def rowcheck(r):
 b=read(r["path"])
 assert len(b)==r["bytes"] and sha(b)==r["sha256"],r["path"]
 g=r.get("gitBlobSHA",r.get("gitBlob"))
 if g is not None:assert blob(b)==g,(r["path"],"git")
 return info(r["path"])
def fnmap(b):
 s=b.decode("utf-8")
 return {n.name:ast.get_source_segment(s,n).encode("utf-8") for n in ast.parse(s).body if isinstance(n,(ast.FunctionDef,ast.AsyncFunctionDef))}
def assignment(b,name):
 nodes=[n.value for n in ast.parse(b).body if isinstance(n,ast.Assign) and any(isinstance(t,ast.Name) and t.id==name for t in n.targets)]
 assert len(nodes)==1,name
 return ast.literal_eval(nodes[0])
def leaves(v,prefix=""):
 if isinstance(v,dict):
  d={}
  for k,x in v.items():d.update(leaves(x,prefix+"."+k if prefix else k))
  return d
 if isinstance(v,list):
  d={}
  for i,x in enumerate(v):d.update(leaves(x,prefix+"["+str(i)+"]"))
  return d
 return {prefix:v}
def diffs(a,b,prefix):
 x=leaves(a,prefix);y=leaves(b,prefix)
 assert set(x)==set(y)
 return sorted(k for k in x if x[k]!=y[k])
def absent(p):
 assert not os.path.lexists(p),("actual_path_present",str(p))
 return {"path":str(p),"absent":True}
def transform(t):
 before=read(t["parent"]["path"]);rowcheck(t["parent"])
 current=before;steps=[]
 for op in t["operations"]:
  x=op["old"].encode();y=op["new"].encode();offsets=[];start=0
  assert x and x!=y
  while True:
   i=current.find(x,start)
   if i<0:break
   offsets.append(i);start=i+len(x)
  assert len(offsets)==op["occurrences"] and offsets==op["byteOffsetsBefore"],t["childPath"]
  assert sha(current)==op["sha256Before"]
  following=current.replace(x,y)
  assert sha(following)==op["sha256After"]
  newoffsets=[off+i*(len(y)-len(x)) for i,off in enumerate(offsets)]
  restored=following
  for off in reversed(newoffsets):
   assert restored[off:off+len(y)]==y
   restored=restored[:off]+x+restored[off+len(y):]
  assert restored==current
  steps.append({"old":op["old"],"new":op["new"],"occurrences":len(offsets),"offsetsBefore":offsets,"offsetsAfter":newoffsets,"beforeSHA256":sha(current),"afterSHA256":sha(following),"wholeStepInverseExact":True})
  current=following
 child=read(t["childPath"]);assert child==current
 assert len(child)==t["childBytes"] and sha(child)==t["childSHA256"]
 back=child
 for step in reversed(steps):
  x=step["old"].encode();y=step["new"].encode()
  assert sha(back)==step["afterSHA256"]
  for off in reversed(step["offsetsAfter"]):
   assert back[off:off+len(y)]==y
   back=back[:off]+x+back[off+len(y):]
  assert sha(back)==step["beforeSHA256"]
 assert back==before
 return {"parent":info(t["parent"]["path"]),"child":info(t["childPath"]),"steps":steps,"wholeForwardAndReverseExact":True}
def main():
 authority=pin(E/"root-exact-binding-peer-allocation-r1.json",2158,"4eeed8d6d999b5940c9b2a4b774cd2f8158d868c371f0015be0af6a2918096c2")
 proof=pin(O/"root-review-binding-r1.json",119510,"4385b2e441050cb0685d7437cbf8ba7eafeaf78a24b147c94a3906de57c043cb")
 public=pin(O/"root-review-binding-public-full-readback-r1.json",41741,"706aeaf8b15edacb82cb5fc6e239fd12243145567554c707a8fd1df254795b01")
 oldreview=pin(P/"independent-source-review-r1.json",15424,"3e2c5798c240cf2b482dfc80592a2f7737a2b2e3c5fe1526e782624938031c94")
 oldproof=pin(P/"independent-mechanical-source-review-r2.json",346298,"d94ac7f6481d3abbed4374f31983768147d504ce6519591963a8c41fa2bcfce0")
 freeze=pin(N/"whole-source-inverse-and-control-freeze-r1.json",416149,"dea91f559786babb4dd73f579de5f58742ee98a2a4fcfdd48a5e26109455187f")
 grant=pin(N/"root-reviewed-source-binding-allocation-r1.json",36333,"5a5af58b938206aa9c59639f1041de8a3ff74726ed2db62e7effb5c27db513d5")
 clarification=pin(N/"root-source-binding-original-filenames-clarification-r1.json",835,"59e2d8a4d9ee9c21f08c76d38e78a1813ee1f59ce0112e589eede0eed86ab585")
 p=json.loads(proof);r=json.loads(public);prior=json.loads(oldproof);f=json.loads(freeze);g=json.loads(grant);cl=json.loads(clarification)
 assert p["nativeInvocations"]==p["MacActions"]==0 and p["oldLedgerReleased"] is False and p["physicalDeletion"] is False
 assert p["actualNativeGrant"]=="UNBOUND_SEPARATE_ROOT_NATIVE_GRANT"
 assert p["candidateActualBaselineDisposition"]=="UNBOUND_ACTUAL_BASELINE_ROOT_DISPOSITION"
 assert p["currentHeadingHoldMiB"]=={"disk":2624,"memory":2304}
 assert g["NativeAuthorized"] is False and g["MacActionsAuthorized"]==0 and g["oldLedgerReleased"] is False and g["physicalDeletion"] is False
 assert cl["parentGrantSHA256"]==sha(grant) and cl["NativeAuthorized"] is False
 assert cl["actualAllocationAndExecutionPathsMustRemainAbsent"] is True
 assert p["acceptedCompleteRootAndPDFReviews"]==g["acceptedReviews"]
 accepted=[rowcheck(x) for x in g["acceptedReviews"]];assert len(accepted)==5
 assert sha(oldreview) in [x["sha256"] for x in accepted] and sha(oldproof) in [x["sha256"] for x in accepted]
 protected=[rowcheck(x) for x in p["protectedBeforeAfterExact"]];assert len(protected)==188
 now51=[rowcheck(x) for x in f["allNewFiles"]];old91=[rowcheck(x) for x in f["oldR2FullInventory"]]
 assert len(now51)==51 and sum(x["bytes"] for x in now51)==1182542 and len(old91)==91
 assert now51==prior["all51NewSourceBodies"] and old91==prior["all91ProtectedOriginals"]
 assert p["frozenRuntimeFiles"]==len(now51) and p["oldR2AndReviewBoundFilesPreserved"]==len(old91)
 assert len(prior["all39WholeInverses"])==39 and prior["sourceClear"] is True
 assert prior["dependencyPins"]==3 and prior["dependencyEntries"]==1028 and prior["originalAppPins"]==80
 assert len(prior["actualSourceCaseNames"])==40 and len(prior["allFourOriginalFixtures"])==4
 assert [x["fileCount"] for x in prior["originalPackageRows"]]==[72,72]
 inner=pin(N/"root-controller-source-review-r1.json",17801,INNER)
 outer=pin(O/"root-whole-outer-source-review-r1.json",17811,OUTER)
 ir=json.loads(inner);orr=json.loads(outer)
 for review in (ir,orr):
  assert review["authorization"]=={"Mac":False,"Native":False,"candidate":False,"cleanup":False,"oldLedgerRelease":False,"retry":False}
  assert review["currentHeadingHold"]=={"diskMiB":2624,"endedDisposition":None,"memoryMiB":2304,"newNativeBlocked":True}
  assert review["completeSourceReview"]["sha256"]=="9c67d428ae957d176c717b50bb11d3425a486b45ead20a9751b491d7a2b7af61"
  rowcheck(review["completeSourceReview"])
 isame=dict(ir);osame=dict(orr);assert isame.pop("scope")=="Native controller and exact fixtures";assert osame.pop("scope")=="Full outer lifecycle and inert launch controls";assert isame==osame
 author=pin(O/"create-root-review-binding-r1.py",34558,"2df99ca2e1142366d2bf4cb517b9d2c1dc1f8afddf64680a5695d743317e238b")
 original=pin(p["originalBindingMechanism"]["path"],23742,"676e42b58e2feeac23b332686b20c2f76b7ee6da8fac82d77ed06dc486dcd85a")
 originalparent=pin(p["originalMechanismParent"]["path"],38188,"e524efe9ff3311f3f81a08ca6f417e07c4948b8b61bc6e68e93ea825cdcb1c5a")
 hf=fnmap(author);assert hf==fnmap(original)==fnmap(originalparent) and len(hf)==9
 assert {k:sha(v) for k,v in hf.items()}==p["nineAuthoringHelperHashes"]
 sampler=rowcheck(prior["sampler81807Exact"])
 assert sampler["bytes"]==5715 and sampler["sha256"]=="81807f88f5bbe9f8493e782d31fad13b49268e7ff3a2a8dea0e73210159ba1fb"
 transforms=[];profiles={};observed_absent=[]
 for name,v in p["profiles"].items():
  for key in ["allocation","launcher","launch"]:transforms.append({"profile":name,"kind":key,**transform(v[key])})
  source_launcher=read(v["launcher"]["parent"]["path"]);bound_launcher=read(v["launcher"]["childPath"])
  functions=fnmap(source_launcher);assert functions==fnmap(bound_launcher) and len(functions)==18
  assert {k:sha(b) for k,b in functions.items()}==v["unchanged18Functions"]
  oldallocation=json.loads(read(v["allocation"]["parent"]["path"]));allocation=json.loads(read(v["allocation"]["childPath"]))
  oldlaunch=json.loads(read(v["launch"]["parent"]["path"]));launch=json.loads(read(v["launch"]["childPath"]))
  changes=diffs(oldallocation,allocation,"allocation")+diffs(oldlaunch,launch,"launch")
  assert sorted(changes)==sorted(v["onlyChangedJSONLeafPaths"])==sorted(["allocation.rootSourceReviewSHA256","launch.reviewInputs.controller.sha256","launch.reviewInputs.whole-new-outer-review.sha256","launch.rootSourceReviewSHA256","launch.launcherSHA256","launch.allocationSHA256"])
  assert allocation["rootSourceReviewSHA256"]==launch["rootSourceReviewSHA256"]==INNER
  assert launch["launcherSHA256"]==sha(bound_launcher) and launch["allocationSHA256"]==sha(read(v["allocation"]["childPath"]))
  for key in ["authorized","candidateAuthorized","otherCohortAuthorized"]:assert allocation[key] is False
  for key in ["nativeAllocation","candidateAuthorized","automaticRetry"]:assert launch[key] is False
  assert allocation["rootAuthorizationReference"]==launch["rootAuthorizationReference"]=="UNBOUND_SEPARATE_ROOT_NATIVE_GRANT"
  assert launch["status"]=="SOURCE_ONLY_UNBOUND_NO_NATIVE_AUTHORIZATION"
  assert allocation["attempts"]==launch["attempts"]==1 and allocation["methods"]==launch["methods"]==40
  assert launch["nativeDiskBytes"]==allocation["nativeDiskBytes"]==2684354560 and launch["nativeMemoryBytes"]==allocation["nativeMemoryBytes"]==2147483648
  assert launch["outerTotalSeconds"]==2640 and launch["sourceDiskBytes"]==67108864 and launch["sourceMemoryBytes"]==268435456
  assert launch["peers"]==oldlaunch["peers"]
  pdf=[x for x in launch["peers"] if x["label"]=="pdf"];assert len(pdf)==1
  assert pdf[0]["agent_id"]==AGENT and pdf[0]["diskBytes"]==1184*1024**2 and pdf[0]["memoryBytes"]==1792*1024**2
  assert allocation["agent_id"]==launch["agent_id"]==g["authorizedSourceAgent"]=="agent-e5f3e53795564c35a8d9e0db3f7368b4"
  assert allocation["run"]==launch["run"]==g["authorizedSourceRun"]=="chat-3c33b21eeb3f4aae90058dc1f3074308"
  expected=assignment(bound_launcher,"expected_reviews")
  originalexpected=assignment(source_launcher,"expected_reviews")
  assert expected==launch["reviewInputs"] and len(expected)==26
  assert {k:x["path"] for k,x in expected.items()}=={k:x["path"] for k,x in originalexpected.items()}
  assert diffs(originalexpected,expected,"reviewInputs")==sorted(["reviewInputs.controller.sha256","reviewInputs.whole-new-outer-review.sha256"])
  assert expected["controller"]=={"path":str(N/"root-controller-source-review-r1.json"),"sha256":INNER}
  assert expected["whole-new-outer-review"]=={"path":str(O/"root-whole-outer-source-review-r1.json"),"sha256":OUTER}
  reviewrows=[]
  for item in v["complete26ReviewInputs"]:
   checked=rowcheck(item);assert expected[item["label"]]=={"path":checked["path"],"sha256":checked["sha256"]}
   reviewrows.append({"label":item["label"],**checked})
  assert len(reviewrows)==26 and len({x["label"] for x in reviewrows})==26
  controller=read(N/name/"run_original_anytypecore_cohort.py")
  native=read(N/name/"native-spec.json")
  assert native==read(O/name/"native-spec.json")
  assert sha(controller)==allocation["controllerSHA256"]==launch["controllerSHA256"]==v["controllerUnchanged"]
  assert sha(native)==allocation["specSHA256"]==launch["nativeSpecSHA256"]==v["nativeSpecUnchanged"]
  nativefn=fnmap(controller);assert nativefn["allocated_owned_bytes"]+b"\n"==read(sampler["path"])
  for k,filename in [("supervisorSHA256","remote_supervisor.py"),("bootstrapSHA256","control_bootstrap.py"),("cancelReaderSHA256","cancel_native.py"),("closureReaderSHA256","read_native_closure.py"),("routeBindingSHA256","existing-ubuntu-mac1-route-r3.json")]:
   assert launch[k]==sha(read(O/name/filename)),(name,k)
  assert allocation["supervisorSHA256"]==launch["supervisorSHA256"]
  ns=json.loads(native);inputs=[]
  for ent in ns["inputs"]:
   q=N/"inputs"/ent["path"];b=read(q)
   assert len(b)==ent["bytes"] and sha(b)==ent["sha256"]
   inputs.append(info(q))
  assert len(inputs)==15 and sum(x["bytes"] for x in inputs)==722766
  assert ns["inputs"]==json.loads(read(N/"baseline/native-spec.json"))["inputs"]
  assert ns["expectedCases"]==json.loads(read(N/"baseline/native-spec.json"))["expectedCases"] and ns["methods"]==40
  for path in [launch["allocationGCPPath"],launch["gcpExecutionDirectory"],O/name/"root-launch-spec.json"]:
   observed_absent.append(absent(path))
  if name=="candidate":
   assert allocation["baselineOutcomeDispositionSHA256"]==launch["baselineOutcomeDispositionSHA256"]=="UNBOUND_ACTUAL_BASELINE_ROOT_DISPOSITION"
   observed_absent.append(absent(N/"inputs/qualified-baseline-disposition.json"))
  else:assert allocation["baselineOutcomeDispositionSHA256"]==launch["baselineOutcomeDispositionSHA256"]=="NOT_REQUIRED_FOR_FIRST_BASELINE"
  profiles[name]={"sixJSONLeafChanges":changes,"unchanged18Functions":v["unchanged18Functions"],"complete26ReviewInputs":reviewrows,"controller":info(N/name/"run_original_anytypecore_cohort.py"),"nativeSpec":info(N/name/"native-spec.json"),"unchangedInputs":inputs,"actualAllocationAbsent":True,"nativeAuthorized":False,"candidateAuthorized":False,"actualBaselineDispositionBound":False,"originalSampler81807Exact":True,"currentRealPDFIdentityAnd1184_1792FloorUnchanged":True,"allLifecycleAndGuardBodiesUnchanged":True}
 assert len(transforms)==6 and sum(len(x["steps"]) for x in transforms)==14
 actual_inputs=sorted(str(x) for x in (N/"inputs").rglob("*") if x.is_file())
 assert actual_inputs==sorted(x["path"] for x in profiles["baseline"]["unchangedInputs"])
 publicrows=[]
 for item in r["fullPublicFiles"]:
  b=read(item["localPath"])
  assert len(b)==item["bytes"] and sha(b)==item["sha256"] and blob(b)==item["gitBlobSHA"]
  assert item["gitStatus"]=="added"
  publicrows.append({"publicPath":item["publicPath"],**info(item["localPath"]),"producerFullPublicEqualityRetained":item["fullContentExact"]})
 assert len(publicrows)==35 and sum(x["bytes"] for x in publicrows)==1795791
 receiptpins=[(4107,"d9e1fa98d5cea361bb2b7b9055342ba3841ca1e835aca255a3dde9c4c87c92f1"),(1491,"ecd7e2ce3330a77a7a5d60fd16b5fe218d1246c4af50947952635faca13fb942"),(2119,"d3078ecb8592329be449ef63e862424da1607bde9f3ef3e2dd92b34bafb095fd")]
 independent_public=[]
 for i,(size,h) in enumerate(receiptpins):
  q=E/("public-readback-batch-"+str(i)+"-r1.json");pin(q,size,h);independent_public.append(info(q))
 before=list(observed.values())
 for row in before:read(row["path"])
 out={"schema":"pinkha.independent-core40-exact-root-binding-peer/1","atUTC":datetime.datetime.now(datetime.timezone.utc).isoformat(),"reviewerAgent":AGENT,"reviewerRun":RUN,
 "sourceCommit":"ecc2c448e55683f8f8a5a947fb38ccc110c18c19","docsCommit":"7ddf686f63acc46fdd2ff5928287fb23923b4929","authority":info(E/"root-exact-binding-peer-allocation-r1.json"),
 "priorCompleteSourcePeer":info(P/"independent-source-review-r1.json"),"priorCompleteMechanicalPeer":info(P/"independent-mechanical-source-review-r2.json"),
 "producerBindingProof":info(O/"root-review-binding-r1.json"),"producerPublicReadback":info(O/"root-review-binding-public-full-readback-r1.json"),
 "fullSixByteInverses":transforms,"all188ProtectedFiles":protected,"all51FrozenCurrentFiles":now51,"all91ProtectedOldFiles":old91,
 "nineOriginalAuthoringHelpers":{k:{"bytes":len(v),"sha256":sha(v)} for k,v in hf.items()},"originalBinder":info(p["originalBindingMechanism"]["path"]),"originalMechanismParent":info(p["originalMechanismParent"]["path"]),
 "sourceBindingGrant":info(N/"root-reviewed-source-binding-allocation-r1.json"),"sourceFilenameClarification":info(N/"root-source-binding-original-filenames-clarification-r1.json"),"allFiveAcceptedCompleteReviews":accepted,
 "innerRootReview":info(N/"root-controller-source-review-r1.json"),"outerRootReview":info(O/"root-whole-outer-source-review-r1.json"),
 "profiles":profiles,"all35ProducerPublicRowsIndependentlyRehashedLocally":publicrows,"independentFixedPublicReadbackReceipts":independent_public,
 "independentFullGitBodyCount":11,"independentFullGitBytes":320350,"all35IndependentGitDownloadsClaimed":False,
 "priorOriginalProductScopeRetained":{"whole39SourceInversesCoveredByUnchangedPriorProof":39,"packageFilesPerProfile":72,"originalFixtures":4,"originalCases":40,"dependencyPins":3,"dependencyEntries":1028,"originalAppPins":80,"fifteenInputsBytes":722766,"sampler":sampler},
 "actualPathsAbsent":observed_absent,"finalProtectedReadIdentities":before,"finalPhysicalIdentityRecheckCount":len(before),
 "sourceClear":True,"actualNativeGrant":"UNBOUND_SEPARATE_ROOT_NATIVE_GRANT","qualifiedActualBaseline":"UNBOUND_ACTUAL_BASELINE_ROOT_DISPOSITION","sourceDiskMiB":160,"sourceMemoryMiB":256,"testsExecuted":0,"Native":0,"Mac":0,"SSH":0,"producerMutation":False,"publication":False,"oldLedgerRelease":False}
 raw=(json.dumps(out,ensure_ascii=False,indent=2,sort_keys=True)+"\n").encode()
 path=E/"independent-mechanical-source-review-r1.json"
 with path.open("xb") as h:h.write(raw)
 assert path.read_bytes()==raw
 print(json.dumps({"status":"PASS_SOURCE_ONLY","proof":{"path":str(path),"bytes":len(raw),"sha256":sha(raw),"gitBlob":blob(raw)},"wholeInverses":len(transforms),"literalSteps":14,"protected":188,"current":51,"old":91,"publicBodies":11,"publicBytes":320350,"localPublicMap":35,"finalStableReads":len(before),"Native":0}))
if __name__=="__main__":
 try:main()
 except Exception:
  diagnostic={"atUTC":datetime.datetime.now(datetime.timezone.utc).isoformat(),"checker":str(Path(__file__)),"traceback":traceback.format_exc(),"kind":"Independent checker diagnostic; no producer runtime or mutation"}
  raw=(json.dumps(diagnostic,sort_keys=True,indent=2)+"\n").encode()
  target=E/"independent-checker-diagnostic-r1.json"
  if not target.exists():
   with target.open("xb") as h:h.write(raw)
  raise
