from pathlib import Path
import json,hashlib,ast,datetime,urllib.request,concurrent.futures
B=Path("/mnt/development/projects/evidence/pinkha-next-255b921a");D=B/"pdf-numbered-root-root-intake-proposal-r1"
def h(b):return hashlib.sha256(b).hexdigest()
def read(p,s=None,n=None):
 b=p.read_bytes()
 if s:assert h(b)==s,(str(p),h(b))
 if n is not None:assert len(b)==n
 return b
def bind(p):
 b=read(p);return {"path":str(p),"bytes":len(b),"sha256":h(b)}
def defs(b):
 s=b.decode();ns=[n for n in ast.walk(ast.parse(s)) if isinstance(n,ast.FunctionDef)];assert len(set(n.name for n in ns))==len(ns)
 return {n.name:ast.get_source_segment(s,n) for n in ns}
controller=read(D/"pdf-numbered-root-root-intake-r1.py","0e489044da97c5c84f3706e9777cf03e35b6be90a2df948c374fc16d598aaf3f",27882)
transport=read(D/"pdf-numbered-root-root-intake-transport-r1.py","50d9bc1b9f3f34665ed72642940a20579c171cf626fdb67563eaee8155b91190",5458)
proof=read(D/"root-complete-delivery-and-product-review-r1.json","e7cb45f62bd50176d39411b27bf5e9954ae513cde964f4114a8e8c6439d13465",15868)
inv=json.loads(read(D/"source.inverse.json","ace5ddeaeac6ce1b0ddad102404f025452887a7d6a80458a0159938246e625fd",16297))
checks=[]
for i,(kind,new) in enumerate([("controller",controller),("transport",transport)]):
 p=inv["parents"][i];old=read(Path(p["path"]),p["sha256"],p["bytes"]);s=old.decode();rows=inv["replacements"][kind]
 for x in rows:
  assert s.count(x["old"])==x["count"];s=s.replace(x["old"],x["new"],x["count"])
 assert s.encode()==new
 for x in reversed(rows):
  assert s.count(x["new"])==x["count"];s=s.replace(x["new"],x["old"],x["count"])
 assert s.encode()==old
 a=defs(old);b=defs(new);assert a.keys()==b.keys()
 changed=[k for k in a if a[k]!=b[k]]
 assert changed==(["perform_intake"] if kind=="controller" else [])
 checks.append({"kind":kind,"parent":p,"sourceSHA256":h(new),"wholeForwardAndInverseExact":True,"substitutions":len(rows),"functions":len(a),"changedFunctions":changed,"allOtherFunctionsExact":True})
assign={}
for n in ast.parse(controller).body:
 if isinstance(n,ast.Assign) and isinstance(n.value,ast.Call) and isinstance(n.value.func,ast.Attribute) and n.value.func.attr=="loads":
  for t in n.targets:
   if isinstance(t,ast.Name):assign[t.id]=json.loads(ast.literal_eval(n.value.args[0]))
spec=assign["specs"][0];peers=assign["spec"]["peers"]
assert len(assign["specs"])==1 and spec["leaf"]=="f9b6af47f05618b27f53a2c34629f8e6bf3f1eb9" and spec["proofSHA256"]==h(proof)
comp=json.loads(read(D/"public-ccd-to-acceptance-comparison.json","c26c8eb16509f96439bf64fa8d8bf2d04fa93468092a190ec141bbfb35d477d6",48211))
assert comp["base"]=="ccd2948038b16edef7224e112a94383348968c9c" and comp["head"]==spec["leaf"] and comp["merge_base_commit"]["sha"]==spec["expectedMergeBases"][0]
paths=[x["filename"] for x in comp["files"]];assert len(paths)==len(set(paths))==spec["expectedScopedPathCount"]==176
assert h(("\n".join(sorted(paths))+"\n").encode())==spec["expectedScopedPathsSHA256"]
product=[p for p in paths if not p.startswith("docs/validation/20261206-next-pdf-long-numbered-root-footnote/")];assert sorted(product)==sorted(spec["allowedPaths"]) and len(product)==3
assert spec["facts"]["actualNativePassed"]==10 and spec["facts"]["actualNativeFailed"]==0 and spec["facts"]["bitmapByteTolerance"]==0 and spec["facts"]["absoluteNativeOriginTolerance"]==1e-6
assert "assert len(before)==4296" in controller.decode() and "3852ef91bbcba5f1bd20479010c7911185a6e10cac5f31082696dc3c819e79b3" in controller.decode()
assert "assert g(\"status\",\"--porcelain=v1\",\"-z\",\"--untracked-files=all\")==before" in controller.decode()
assert "all(refs_after[k]==v for k,v in refs_before.items() if k not in mutable_refs)" in controller.decode()
pub=json.loads(read(D/"public-readback.json","b63314d43200a787ee82d0aa1d54ffc0b7af1dde50ed63ecdfe80d2a19dc659d",4509))
rows=pub["files"]
def remote(row):
 path=row["path"];data=urllib.request.urlopen("https://raw.githubusercontent.com/davidpovarsky/anytype-swift/"+pub["commit"]+"/"+path,timeout=30).read()
 assert len(data)==row["bytes"] and h(data)==row["sha256"]
 local=read(D/Path(path).name);assert data==local
 return {"path":path,"bytes":len(data),"sha256":h(data),"fullBytesEqual":True}
with concurrent.futures.ThreadPoolExecutor(max_workers=4) as ex:public=list(ex.map(remote,rows))
assert len(public)==11 and sum(x["bytes"] for x in public)==179312
ownership=json.loads("{\"qualifiedHead\":\"ccd2948038b16edef7224e112a94383348968c9c\",\"pdfTask\":{\"gid\":\"1221202461890821\",\"modified_at\":\"2026-12-07T06:35:32.472Z\",\"completed\":false},\"engineTask\":{\"gid\":\"1221207814312314\",\"modified_at\":\"2026-12-07T06:48:19.363Z\",\"completed\":false},\"graph\":{\"path\":\"/mnt/development/projects/evidence/pinkha-next-255b921a/asana-complete-graph-refresh-20261207-0631.json\",\"sha256\":\"a9be929593cff8f26c089cc0d943d373b3ae573ed271e6613071a2b021d48f19\",\"projectTasks\":172,\"projectOpen\":110,\"expandedTasks\":229,\"expandedOpen\":167},\"sharedGitSourceClosure\":\"17537dd7d6ac110887b2a03637bfbe53db5a0ba456cb37db49a5e4babf2e67be\",\"engineNativeHoldReleased\":\"39af6c4432b87fe1cad6d7787b2cb1e3266ebb024983465425837e65812f0ba2\",\"researchNativeDispatchSerializedAfterRootIntake\":true}")
assert ownership["qualifiedHead"]==comp["base"]
read(B/"excerpt-find-preclaim/source-full-package-freeze-r1/root-source-freeze-actual-disposition-r1.json",ownership["sharedGitSourceClosure"])
read(B/"task-stream-completion-preclaim/baseline-r3-bootstrap-refusal-custody-r1/root-bootstrap-refusal-disposition-r1.json",ownership["engineNativeHoldReleased"])
out={"schema":"pinkha.root.pdf-numbered-intake-source-review/1","atUTC":datetime.datetime.now(datetime.timezone.utc).isoformat(),"status":"EXACT_SOURCE_CLEAR_ONE_NORMAL_ROOT_INTAKE","conversation_id":"conv-255b921ab603498188a57fe1ea49dfdb","agent_id":"agent-47d24eb4e77347f6a89ad79ed46edd17","bindings":[bind(D/"pdf-numbered-root-root-intake-r1.py"),bind(D/"pdf-numbered-root-root-intake-transport-r1.py"),bind(D/"root-complete-delivery-and-product-review-r1.json"),bind(D/"source.inverse.json"),bind(D/"public-ccd-to-acceptance-comparison.json")],"wholeActualStudyParentDerivation":checks,"topLevelExecutableBindingsFullyRead":True,"exactReviewedScope":{"base":comp["base"],"leaf":spec["leaf"],"mergeBase":comp["merge_base_commit"]["sha"],"ahead":49,"behind":16,"paths":176,"productPaths":product,"ownDocumentationPaths":173,"sortedPathsSHA256":spec["expectedScopedPathsSHA256"]},"acceptance":{"rootLiveCustody":"98fbe314f0b44c7a1596fd4432f143900aada7efd8064df67767a177fd086b95","rootCompleteDeliveryAndProductReview":h(proof),"candidateMethods":10,"candidatePassed":10,"candidateFailures":0,"retainedBaseline":"2 FAIL /8 assertions","originalReference":"1 PASS/4 cases","zeroRGBAAndExactOriginsPreserved":True,"openGates":spec["facts"]["openGates"]},"preservation":{"normalMergeAndPushOnly":True,"all19PreexistingStatusBytes":True,"twoUntrackedOriginalPins":True,"unrelatedRepositoryRefs":True,"canonicalPreviewTreeAndEveryLeafBlobChecked":True,"allHistoricalFailureGuards":True,"allExistingLifecycleBodies":True,"createOnlyUniquePhases":True,"noNativeReplay":True},"resource":{"ownDiskBytes":268435456,"ownMemoryBytes":268435456,"fixedFreeDiskMarginBytes":4294967296,"fixedFreeMemoryMarginBytes":2147483648,"frozenPeerFloors":peers,"engineFloorConservativeDespiteReleasedHold":True,"researchNativeSerializedAfterActualClosure":True,"actualAdmissionRequired":True},"deadlineSeconds":{"controller":480,"transport":540,"transportAlarm":560},"publicCommit":pub["commit"],"all11PublicBodies":public,"ownership":ownership}
dest=D/"root-intake-source-review-r1.json";raw=(json.dumps(out,sort_keys=True,indent=2)+"\n").encode()
with dest.open("xb") as f:f.write(raw)
review=bind(dest)
grant={"schema":"pinkha.root-one-pdf-numbered-normal-intake-grant/1","atUTC":datetime.datetime.now(datetime.timezone.utc).isoformat(),"authorized":True,"attempts":1,"executor":"Root agent-47d24eb4e77347f6a89ad79ed46edd17","conversation_id":"conv-255b921ab603498188a57fe1ea49dfdb","review":review,"controllerSHA256":h(controller),"transportSHA256":h(transport),"completeAcceptanceSHA256":h(proof),"expectedRoot":comp["base"],"acceptedLeaf":spec["leaf"],"host":"109bcd84-6a7a-475f-9c53-0cf427912d04","route":"Existing ubuntu StrictHostKeyChecking scaleway-mac","sourceDiskBytes":268435456,"sourceMemoryBytes":268435456,"normalMergeAndNormalPushOnly":True,"nativeReplayAuthorized":False,"researchNativeWaitsForActualRootIntakeClosure":True,"afterExecution":"Read actual complete receipt and independently reconcile controller/children/lease/lock/ref/status preservation; no automatic replay on failure.","ownerAndProductParentGatesRemainOpen":True}
gp=D/"root-intake-grant-r1.json";raw=(json.dumps(grant,sort_keys=True,indent=2)+"\n").encode()
with gp.open("xb") as f:f.write(raw)
print(json.dumps({"review":review,"grant":bind(gp),"publicFiles":len(public),"status":out["status"]}))
