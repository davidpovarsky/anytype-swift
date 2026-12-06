import pathlib,subprocess,json,hashlib,datetime,os,signal,shutil,collections,re,fcntl,atexit,resource,ctypes,socket,sys,traceback
assert socket.gethostname()=="109bcd84-6a7a-475f-9c53-0cf427912d04"
root=pathlib.Path("/Users/m1/builds/pinkha-next-255b921a/topic-questions")
nativeRoot=root.parent/"topic-questions-native"
evidence=nativeRoot/"mac1-topic-questions-r4-third-refusal-preserved"
evidence.mkdir(parents=True,exist_ok=False)
base=root/"Modules/PinkhaKit"
cache=pathlib.Path("/Users/m1/caches/DerivedData/pinkha-next-255b921a-source-drop-review")
downloads=pathlib.Path("/Users/m1/caches/pinkha-next-255b921a-outline-filter")
assert cache.is_dir(), "the measured original owned warm scratch must exist"
assert downloads.exists(), "original owned downloads cache is required"
lease=(root.parent/".research-native.lock").open("a+")
fcntl.flock(lease.fileno(),fcntl.LOCK_EX|fcntl.LOCK_NB)
source="c9fea61d2b88456051c58fc858280208ba6ccd18"
expectedKit="fc4b0aca347e6ad9f9172231b3f06d0fba184fea"
apps=[root/name for name in ["Anytype/Sources/Pinkha/Authoring/Research/PinkhaResearchTopicQuestionsView.swift","Anytype/Sources/Pinkha/Authoring/Research/PinkhaResearchWorkspaceModel.swift","Anytype/Sources/Pinkha/Authoring/Research/PinkhaResearchWorkspaceView.swift"]]
def save_progress(stage, data=None):
 entry={"stage":stage,"time":datetime.datetime.now(datetime.timezone.utc).isoformat(),"data":data}
 with (evidence/"progress.jsonl").open("a") as f:f.write(json.dumps(entry,sort_keys=True)+"\n")
def exception_hook(kind,value,tb):
 current=globals().get("receipt",{"source":source})
 current["controllerError"]={"type":kind.__name__,"message":str(value),"traceback":"".join(traceback.format_exception(kind,value,tb))}
 current["nativeDispatched"]=bool(current.get("nativeDispatched")) or any(label=="Original full PinkhaKit Core10" for label,child in globals().get("ownedChildren",[]))
 current["controllerErrorAt"]=datetime.datetime.now(datetime.timezone.utc).isoformat()
 (evidence/"controller-error.json").write_text(json.dumps(current,indent=2,sort_keys=True))
 sys.__excepthook__(kind,value,tb)
sys.excepthook=exception_hook
def run(cmd,t=20):
 save_progress("query-start",{"command":cmd,"timeout":t})
 try:
  r=subprocess.run(cmd,capture_output=True,text=True,timeout=t)
  value={"code":r.returncode,"stdout":r.stdout,"stderr":r.stderr}
  save_progress("query-end",{"command":cmd,"code":r.returncode})
  return value
 except subprocess.TimeoutExpired:
  save_progress("query-timeout",{"command":cmd,"timeout":t})
  raise
def output(cmd,t=20):
 value=run(cmd,t)
 assert value["code"]==0,value
 return value["stdout"]
libproc=ctypes.CDLL("/usr/lib/libproc.dylib",use_errno=True)
libproc.proc_listpids.argtypes=[ctypes.c_uint32,ctypes.c_uint32,ctypes.c_void_p,ctypes.c_int]
libproc.proc_listpids.restype=ctypes.c_int
try:
 kernelPIDCapacity=int(output(["/usr/sbin/sysctl","-n","kern.maxproc"]).strip())+1024
 if not 0<kernelPIDCapacity<1000000:raise ValueError("unexpected observation capacity")
except Exception as error:
 kernelPIDCapacity=1000000 # bounded4MiB observation buffer, not an OS/process admission gate
 save_progress("numeric-capacity-observation-unavailable",{"error":repr(error)})
def direct_pids(kind,ident,allow_empty=False):
 buffer=(ctypes.c_int*kernelPIDCapacity)()
 ctypes.set_errno(0)
 count=libproc.proc_listpids(kind,ident,buffer,ctypes.sizeof(buffer))
 error=ctypes.get_errno()
 assert count>=0 and count<ctypes.sizeof(buffer) and count%ctypes.sizeof(ctypes.c_int)==0,(kind,count,error)
 assert count>0 or allow_empty,(kind,count,error)
 raw=list(buffer)[:count//ctypes.sizeof(ctypes.c_int)]
 values=sorted({pid for pid in raw if pid>0})
 assert len(values)==len([pid for pid in raw if pid>0])
 return {"kind":kind,"typeinfo":ident,"returnedBytes":count,"bufferBytes":ctypes.sizeof(buffer),"errno":error,"pids":values}
def observed_native_state():
 allBefore=direct_pids(1,0)
 effective=direct_pids(4,os.geteuid())
 real=direct_pids(5,os.getuid())
 allAfter=direct_pids(1,0)
 assert all(os.getpid() in row["pids"] for row in [allBefore,effective,real,allAfter])
 uidPIDs=set(effective["pids"])|set(real["pids"])
 return {"numericSource":"Installed Darwin libproc.proc_listpids, ALL1/UID4/RUID5; returned bytes, complete bounded buffers, ownPID present; conservative UID/RUID union and maximum bracketing global count.",
 "uid":os.getuid(),"effectiveUID":os.geteuid(),"ownUIDCount":len(uidPIDs),
 "totalCount":max(len(allBefore["pids"]),len(allAfter["pids"])),
 "allBefore":allBefore,"effectiveUIDPIDs":effective,"realUIDPIDs":real,"allAfter":allAfter,
 "native":[],"namedInventoryComplete":False,
 "namedInventoryNote":"UNKNOWN; no inference that foreign jobs are absent. Lease identities, exclusive owned cache/workspace locks, exact prior bundle custody, fixed owner route and current actual memory/disk budgets establish scoped admission; numeric process observations are diagnostic only."}

def native_state():
 try:return observed_native_state()
 except Exception as error:return {"numericObservationError":repr(error),"ownUIDCount":None,"totalCount":None,"namedInventoryComplete":False,"policy":"Diagnostic UNKNOWN; no headcount admission inference or gate."}

import tarfile
files=sorted(p for p in base.rglob("*") if p.is_file() and ".build" not in p.parts and ".swiftpm" not in p.parts)+apps
def manifest():
 return {str(p.relative_to(root)):{"size":p.stat().st_size,"sha256":hashlib.sha256(p.read_bytes()).hexdigest()} for p in files}
configsPaths=[root/".swiftpm/configuration/mirrors.json",base/".swiftpm/configuration/mirrors.json"]
def configs():
 return {str(p.relative_to(root)):hashlib.sha256(p.read_bytes()).hexdigest() if p.exists() else None for p in configsPaths}
assert output(["git","-C",str(root),"rev-parse","HEAD"]).strip()==source
assert output(["git","-C",str(root),"status","--porcelain"]) in ("", "?? .storage-pin\n")
ownedPin=root/".storage-pin"
ownedPinBefore=ownedPin.read_bytes()
(evidence/"owned-storage-pin.txt").write_bytes(ownedPinBefore)
assert expectedKit in (base/"Package.swift").read_text()
dep=cache/"checkouts/TorahInspectorKit"
previousRoot=root.parent/"heading-paragraph-native"
previousPhase=previousRoot/"mac1-heading-paragraph-r2-lifecycle-reviewed"
previousReceiptPath=previousPhase/"receipt.json"
assert hashlib.sha256(previousReceiptPath.read_bytes()).hexdigest()=="64f3bcc7cfdbb2f357f05baee545ce02fb2f6cc8c28b1cea70d58e4b5f296dec"
previousReceipt=json.loads(previousReceiptPath.read_bytes())
assert previousReceipt["source"]=="2ebbf65d740d487bfe6abd263fbbd35aa48321eb"
assert previousReceipt["nativeAcceptance"] and previousReceipt["exitCode"]==0
assert len(previousReceipt["startedMethods"])==10 and collections.Counter(previousReceipt["passedMethods"])==collections.Counter(previousReceipt["startedMethods"]) and len(set(previousReceipt["passedMethods"]))==10
assert previousReceipt["nativeProcessClosureVerified"] and not previousReceipt["ownNativeAfter"]
assert previousReceipt["inputsUnchanged"] and previousReceipt["dependencyUnchanged"] and previousReceipt["configurationUnchanged"]
assert previousReceipt["managedLeaseClosure"]["verified"] and len(previousReceipt["managedLeaseClosure"]["children"])==4
assert all(row["verified"] for row in previousReceipt["managedLeaseClosure"]["children"])
assert len(previousReceipt["appGrammar"])==3 and all(row["exitCode"]==0 for row in previousReceipt["appGrammar"])
(evidence/"prior-heading10-receipt.json").write_bytes(previousReceiptPath.read_bytes())
previousPacket=previousRoot/"heading-paragraph-2ebbf65-evidence.tar.gz"
previousSHA=hashlib.sha256(previousPacket.read_bytes()).hexdigest()
assert previousPacket.stat().st_size==14359307 and previousSHA=="3d47630217ec672fe3b9f9cc1cd38cfd5afb31441f57abdbf9159f3edb2be7e5"
priorManifestPath=previousPhase/"binary-manifest.json"
priorManifest=json.loads(priorManifestPath.read_text())
assert hashlib.sha256(priorManifestPath.read_bytes()).hexdigest()=="b7e72fb56dd09d0fe78a3aea3efd8796565546fc9467e9248b404396aea3c9df"
assert len(priorManifest)==38
for name,value in priorManifest.items():
 for bundle in [previousPhase/"PinkhaKitTests.xctest",cache/"out/Products/Debug/PinkhaKitTests.xctest"]:
  p=bundle/name
  if "sha256" in value:
   assert p.stat().st_size==value["size"] and hashlib.sha256(p.read_bytes()).hexdigest()==value["sha256"]
   assert p.stat().st_mode & 0o777 == value["mode"]
  elif "symlink" in value:assert os.readlink(p)==value["symlink"]
(evidence/"prior-heading10-binary-manifest.json").write_bytes(priorManifestPath.read_bytes())
previousClosurePath=previousPhase/"independent-readback-r2-schema/receipt.json"
assert hashlib.sha256(previousClosurePath.read_bytes()).hexdigest()=="237cc76e5d09b6c6679177128fd9bf15aed7022cd378d1b2fc9ae697fcd5d902"
(evidence/"prior-heading10-independent-closure.json").write_bytes(previousClosurePath.read_bytes())
numericClosurePath=previousPhase/"independent-readback-r2-schema/numeric-identity-supplement.json"
assert hashlib.sha256(numericClosurePath.read_bytes()).hexdigest()=="348c0ffabcc69f525a2ae8b919cb5eb415569683ff2cf1921be07a32bb0e718d"
(evidence/"prior-heading10-numeric-closure.json").write_bytes(numericClosurePath.read_bytes())
finishedLeasePath=previousRoot/"managed-lease-finished-snapshot.json"
assert hashlib.sha256(finishedLeasePath.read_bytes()).hexdigest()=="2ffd9b32532537f9d5d47572c57b500879924e405dc9ec85691e2f00f5a5d52d"
finishedLease=json.loads(finishedLeasePath.read_bytes())
assert finishedLease["state"]=="finished"
(evidence/"prior-heading10-managed-finished-lease.json").write_bytes(finishedLeasePath.read_bytes())
historicalRoot=root.parent/"document-comparison-native"
failedPacket=historicalRoot/"document-comparison-d959aa2-compile-failure-r1.tar.gz"
assert failedPacket.stat().st_size==22226030 and hashlib.sha256(failedPacket.read_bytes()).hexdigest()=="fc689b903ae2164bf9edf181a164477a2d66bb0fe1d448a3393e5335d8c79f5e"
comparisonPacket=historicalRoot/"document-comparison-2d6cd6c-evidence.tar.gz"
assert comparisonPacket.stat().st_size==34775471 and hashlib.sha256(comparisonPacket.read_bytes()).hexdigest()=="a0fb39d2ec445091973cd0537da091b3a04094f5670130061f0610a2e2b73295"
# Historical failed/successful comparison packets remain immutable. Only the
# most recent executed Heading38 is the current live cache witness.

rootProofPath=root.parent/"evidence/intake-heading-paragraph-20261206/root-verification-r2.json"
assert hashlib.sha256(rootProofPath.read_bytes()).hexdigest()=="b271fc1de1d672081e2b9c0776b78714ca91dab9452b53b9ce9cbbe3b9c8b367"
(evidence/"prior-heading10-root-proof.json").write_bytes(rootProofPath.read_bytes())

# Preserve the genuine first compilation failure before any second cache use.
# Preserve the admission-only R2 refusal and the actual completed peer phase.
# Preserve actual R3 admission-only refusal and its completed custody; historical numeric IDs confer no signal authority.
thirdRefusedPhase=nativeRoot/"mac1-topic-questions-r3-current-peers"
thirdRefusedReceiptPath=thirdRefusedPhase/"receipt.json"
assert hashlib.sha256(thirdRefusedReceiptPath.read_bytes()).hexdigest()=="ce67db84323513a6c3e3165731dc6f37a162087bcf683473d2f4c7849e12e7fd"
thirdRefusedReceipt=json.loads(thirdRefusedReceiptPath.read_bytes())
assert thirdRefusedReceipt["source"]==source and thirdRefusedReceipt["noDispatch"] and not thirdRefusedReceipt["nativeDispatched"]
assert not thirdRefusedReceipt.get("ownedLaunches") and not thirdRefusedReceipt.get("appGrammar")
assert thirdRefusedReceipt["inputsUnchanged"] and thirdRefusedReceipt["configurationUnchanged"] and thirdRefusedReceipt["sourceCount"]==293
thirdRefusedProofPath=thirdRefusedPhase/"independent-no-dispatch-r3/receipt.json"
assert hashlib.sha256(thirdRefusedProofPath.read_bytes()).hexdigest()=="4a9ad39fdda1a3d741770cc48254e1acfa4037eab14a502d6657f40a9c374569"
thirdRefusedProof=json.loads(thirdRefusedProofPath.read_bytes())
assert thirdRefusedProof["nativeChildren"]==0 and thirdRefusedProof["grammarChildren"]==0
assert thirdRefusedProof["controllerNumericClosure"]["pidState"]==thirdRefusedProof["controllerNumericClosure"]["groupState"]=="ESRCH"
assert not thirdRefusedProof["controllerNumericClosure"]["groupMembers"] and len(thirdRefusedProof["locks"])==3 and all(x["free"] for x in thirdRefusedProof["locks"])
thirdRefusedLeasePath=pathlib.Path(thirdRefusedProof["noOwnLease"])
assert thirdRefusedLeasePath==pathlib.Path("/Users/m1/.local/state/mac-storage/leases/08ea5384acb6eb4c281adb12.direct-swiftpm.json") and not thirdRefusedLeasePath.exists()
thirdRefusedPacket=nativeRoot/"topic-questions-c9fea-no-dispatch-r3.tar.gz"
assert thirdRefusedPacket.stat().st_size==2166487 and hashlib.sha256(thirdRefusedPacket.read_bytes()).hexdigest()=="db4fcd0077243f09da03a15350dfffca21f7278249f9825d4030767e69619b10"
thirdRefusedSealPath=root.parent/"topic-questions-preclaim/native-r3-no-dispatch-seal-r1.json"
assert hashlib.sha256(thirdRefusedSealPath.read_bytes()).hexdigest()=="946cdc93cceb73d9f1fdf51beda6239429c863437086f38c84ffadcd5bf25a90"
thirdRefusedSeal=json.loads(thirdRefusedSealPath.read_bytes())
assert thirdRefusedSeal["status"]=="SEALED" and thirdRefusedSeal["allOwnedChildrenClosed"] and not thirdRefusedSeal["nativeDispatched"]
assert thirdRefusedSeal["packet"]["sha256"]=="db4fcd0077243f09da03a15350dfffca21f7278249f9825d4030767e69619b10" and thirdRefusedSeal["packet"]["regularMembers"]==372
(evidence/"prior-topic-r3-no-dispatch-receipt.json").write_bytes(thirdRefusedReceiptPath.read_bytes())
(evidence/"prior-topic-r3-no-dispatch-closure.json").write_bytes(thirdRefusedProofPath.read_bytes())
(evidence/"prior-topic-r3-no-dispatch-sealer.json").write_bytes(thirdRefusedSealPath.read_bytes())
(evidence/"prior-topic-r3-no-dispatch-packet.json").write_text(json.dumps({"path":str(thirdRefusedPacket),"bytes":2166487,"sha256":"db4fcd0077243f09da03a15350dfffca21f7278249f9825d4030767e69619b10","nativeChildren":0,"grammarChildren":0,"methods":0,"noOwnLease":str(thirdRefusedLeasePath),"historicalClosureOnly":True},indent=2,sort_keys=True))

refusedPhase=nativeRoot/"mac1-topic-questions-r2-fixture-api-corrected"
refusedReceiptPath=refusedPhase/"receipt.json"
assert hashlib.sha256(refusedReceiptPath.read_bytes()).hexdigest()=="733e96d9e701009a11b357a24d5eab9ffdcab5b63f9ee801088f90210fbfd8f4"
refusedReceipt=json.loads(refusedReceiptPath.read_bytes())
assert refusedReceipt["source"]==source and refusedReceipt["noDispatch"] and not refusedReceipt["nativeDispatched"]
assert not refusedReceipt.get("ownedLaunches") and not refusedReceipt.get("appGrammar")
assert refusedReceipt["inputsUnchanged"] and refusedReceipt["configurationUnchanged"] and refusedReceipt["sourceCount"]==293
refusedProofPath=refusedPhase/"independent-no-dispatch-r2/receipt.json"
assert hashlib.sha256(refusedProofPath.read_bytes()).hexdigest()=="569a8887127b41637e16e53d12b447dd8c620ed00b5463db7dcb58bbb59f796f"
refusedProof=json.loads(refusedProofPath.read_bytes())
assert refusedProof["nativeChildren"]==0 and refusedProof["grammarChildren"]==0
assert refusedProof["controllerNumericClosure"]["pidState"]==refusedProof["controllerNumericClosure"]["groupState"]=="ESRCH"
assert not refusedProof["controllerNumericClosure"]["groupMembers"] and len(refusedProof["locks"])==3 and all(x["free"] for x in refusedProof["locks"])
refusedLeasePath=pathlib.Path(refusedProof["noOwnLease"])
assert refusedLeasePath==pathlib.Path("/Users/m1/.local/state/mac-storage/leases/2175fd560b6203eb6747ddf2.direct-swiftpm.json") and not refusedLeasePath.exists()
refusedPacket=nativeRoot/"topic-questions-c9fea-no-dispatch-r2.tar.gz"
assert refusedPacket.stat().st_size==1810688 and hashlib.sha256(refusedPacket.read_bytes()).hexdigest()=="436acbb1611675780d56c2b6e21ae605a16d71592e3df5649d282f49aab3bf10"
for name,expected in [
 ("native-r2-no-dispatch-seal-r1.json","d2c1c81fb1df170fe3d927419beceae64555e29b52e1761ba63ccf6a8707df7f"),
 ("native-r2-no-dispatch-seal-r2.json","51a36ffb5ea6d94327e6c1decf73c31e52614904947c45db0fd952e969846a1f")]:
 assert hashlib.sha256((root.parent/"topic-questions-preclaim"/name).read_bytes()).hexdigest()==expected
(evidence/"prior-topic-r2-no-dispatch-receipt.json").write_bytes(refusedReceiptPath.read_bytes())
(evidence/"prior-topic-r2-no-dispatch-closure.json").write_bytes(refusedProofPath.read_bytes())
(evidence/"prior-topic-r2-no-dispatch-packet.json").write_text(json.dumps({"path":str(refusedPacket),"bytes":1810688,"sha256":"436acbb1611675780d56c2b6e21ae605a16d71592e3df5649d282f49aab3bf10","nativeChildren":0,"grammarChildren":0,"methods":0,"noOwnLease":str(refusedLeasePath),"historicalClosureOnly":True},indent=2,sort_keys=True))
peerClosureProofs=[
 {"path":"/Users/m1/builds/pinkha-next-space-recency-255b921a/evidence/baseline-r1-independent-closure-r1.json","sha256":"73cffdeb3db35c03edb0fea01395f0887857b4cd867d97565994fdfd2ccb7f7d"},
 {"path":"/Users/m1/builds/pinkha-next-space-recency-255b921a/evidence/baseline-r1-complete/receipt.json","sha256":"fc69412e131573b1147cb56e472aaf2dce0733c4f6fa8311dee134732ff53b68"}]
for index,item in enumerate(peerClosureProofs):
 raw=pathlib.Path(item["path"]).read_bytes()
 assert hashlib.sha256(raw).hexdigest()==item["sha256"]
 item["bytes"]=len(raw)
 (evidence/("closed-engine-phase-proof-%d.json"%index)).write_bytes(raw)
(evidence/"peer-budget-closure-bindings.json").write_text(json.dumps({"proofs":peerClosureProofs,"scope":"Completed Space baseline and custody only. Current Engine source64MiB/256MiB; future allocations and all current live foreign leases remain separately accounted. No owner/UI/workspace release."},indent=2,sort_keys=True))

failedPhase=nativeRoot/"mac1-topic-questions-r1-warm"
failedReceiptPath=failedPhase/"receipt.json"
assert hashlib.sha256(failedReceiptPath.read_bytes()).hexdigest()=="7ee5ce04f085e54d773332ba02709514f1d2649d42ce1ef8843e400dbeedce92"
failedReceipt=json.loads(failedReceiptPath.read_bytes())
assert failedReceipt["source"]=="556a6b62391dca6fa5cc4c485f0e75bb09abec07"
assert failedReceipt["nativeDispatched"] and failedReceipt["exitCode"]==1 and not failedReceipt["nativeAcceptance"]
assert failedReceipt["startedMethods"]==[] and failedReceipt["passedMethods"]==[]
assert failedReceipt["sourceCount"]==293 and failedReceipt["dependencyCount"]==417
assert failedReceipt["inputsUnchanged"] and failedReceipt["dependencyUnchanged"] and failedReceipt["configurationUnchanged"]
assert failedReceipt["managedLeaseClosure"]["verified"] and len(failedReceipt["managedLeaseClosure"]["children"])==4
assert all(x["verified"] for x in failedReceipt["managedLeaseClosure"]["children"])
failedProofPath=failedPhase/"independent-failure-readback-r1/receipt.json"
assert hashlib.sha256(failedProofPath.read_bytes()).hexdigest()=="c1656fccbc0aa35c6fc52c69c8bdf6e4acbdd3dea042d8d8ce0c0dd97b41e45a"
failedProof=json.loads(failedProofPath.read_bytes())
failedLeasePath=pathlib.Path(failedProof["managedLease"]["path"])
assert hashlib.sha256(failedLeasePath.read_bytes()).hexdigest()=="d022eebce062d6e1b5f6b69a986a9a532c45d4749d1b2a459b62fa84911cb9ff"
assert json.loads(failedLeasePath.read_bytes())["state"]=="finished"
failedPacket=nativeRoot/"topic-questions-556a6b-compile-failure-r1.tar.gz"
assert failedPacket.stat().st_size==25990856 and hashlib.sha256(failedPacket.read_bytes()).hexdigest()=="91f50b82481a14191b7a8b2c26197a6d213f778433c43f0461e6e398430d651e"
assert hashlib.sha256((nativeRoot/"compile-failure-seal-r2-controller.json").read_bytes()).hexdigest()=="7f532f47be58f6cbd04ee9eb5120ce3baa46f4d872f14102d4726baed229e830"
assert hashlib.sha256((nativeRoot/"compile-failure-seal-r1-controller.json").read_bytes()).hexdigest()=="0068da131730cf2d949a3ca4139c9480b15d16774ff3432461dc03345efa55b6"
assert hashlib.sha256((nativeRoot/"compile-failure-seal-r1-independent-closure.json").read_bytes()).hexdigest()=="b6c67820f595387907aa849a790f9dd0d4c15a2be7ac44149a6d67b732bed903"
failedProducts=pathlib.Path(failedProof["productsRoot"])
failedProductManifest=failedProof["productsManifest"]
assert failedProducts==cache/"out/Products" and len(failedProductManifest)==121
assert {p.relative_to(failedProducts).as_posix() for p in failedProducts.rglob("*")}==set(failedProductManifest)
import stat
failedFileCount=0
for name,value in failedProductManifest.items():
 p=failedProducts/name;attrs=p.lstat()
 assert stat.S_IMODE(attrs.st_mode)==value["mode"],name
 if value["type"]=="directory":assert stat.S_ISDIR(attrs.st_mode)
 elif value["type"]=="symlink":assert p.is_symlink() and os.readlink(p)==value["target"]
 else:
  assert value["type"]=="file" and stat.S_ISREG(attrs.st_mode)
  assert p.stat().st_size==value["bytes"] and hashlib.sha256(p.read_bytes()).hexdigest()==value["sha256"],name
  failedFileCount+=1
assert failedFileCount==88
correctedFixturePath=root/"Modules/PinkhaKit/Tests/PinkhaKitTests/Authoring/Research/PinkhaResearchTopicQuestionsTests.swift"
restoredFixture=correctedFixturePath.read_text()
for corrected,failed in [
 ('var label = first.association; label.customMetadata = [TorahAssociationDisplayFormatter.customLabelKey: "changed"]','var label = first.association; label.customLabel = "changed"'),
 ('var custom = original; custom.item.customMetadata = [TorahAssociationDisplayFormatter.customLabelKey: "changed"]','var custom = original; custom.item.customLabel = "changed"')]:
 assert restoredFixture.count(corrected)==1
 restoredFixture=restoredFixture.replace(corrected,failed)
assert hashlib.sha256(restoredFixture.encode()).hexdigest()=="db6d840e70ea3a6bbe94b07033993af395fc78cab2a26298553ec6831e9f4c69"
(evidence/"prior-topic-r1-receipt.json").write_bytes(failedReceiptPath.read_bytes())
(evidence/"prior-topic-r1-independent-closure.json").write_bytes(failedProofPath.read_bytes())
(evidence/"prior-topic-r1-managed-finished-lease.json").write_bytes(failedLeasePath.read_bytes())
(evidence/"prior-topic-r1-products-manifest.json").write_text(json.dumps(failedProductManifest,indent=2,sort_keys=True))
(evidence/"prior-topic-r1-packet-binding.json").write_text(json.dumps({"path":str(failedPacket),"bytes":25990856,"sha256":"91f50b82481a14191b7a8b2c26197a6d213f778433c43f0461e6e398430d651e","originalSource":failedReceipt["source"],"nativeMethods":0,"fullSourceInputs":293,"originalKitInputs":417,"failedProductNodes":121,"failedProductFiles":88,"originalAssertionsPreserved":True},indent=2,sort_keys=True))


oldSource=root.parent/"heading-paragraph"
oldPointerPaths=[oldSource/"Modules/PinkhaKit/Package.swift",oldSource/"Modules/PinkhaKit/Package.resolved",
 oldSource/".swiftpm/configuration/mirrors.json",oldSource/"Modules/PinkhaKit/.swiftpm/configuration/mirrors.json"]
preparation={"source":source,"cache":str(cache.resolve()),"previousSource":previousReceipt["source"],
 "previousPacket":str(previousPacket),"previousPacketSHA256":previousSHA,
 "originalMetadata":{str(p):{"sha256":hashlib.sha256(p.read_bytes()).hexdigest(),"bytes":p.stat().st_size} if p.exists() else None for p in oldPointerPaths}}
(evidence/"cache-reuse.json").write_text(json.dumps(preparation,indent=2,sort_keys=True))
for name in ["workspace-state.json","manifest.pif"]:
 p=cache/name
 if p.is_file():(evidence/("prior-cache-"+name)).write_bytes(p.read_bytes())
before=manifest();configBefore=configs()
sourceFreezePath=root.parent/"topic-questions-preclaim/native-source-freeze-r2.json"
assert hashlib.sha256(sourceFreezePath.read_bytes()).hexdigest()=="7fa97d10f71f16a5128d7ce83740e3a54e50edc6fe08ce461c7504034c27230f"
sourceFreeze=json.loads(sourceFreezePath.read_bytes())
assert sourceFreeze["head"]["code"]==0 and sourceFreeze["head"]["stdout"].strip()==source
assert before==sourceFreeze["sourceManifest"],"all frozen current source/App inputs must match the exact preflight original source"
(evidence/"prior-source-freeze.json").write_bytes(sourceFreezePath.read_bytes())
assert len(before)==293
assert before["Modules/PinkhaKit/Tests/PinkhaKitTests/Authoring/Research/PinkhaResearchTopicQuestionsTests.swift"]["sha256"]=="8764a9c02d09a233bb40e2e679da31827abf32d62253e4b5387b046979e27f9a"
assert before["Modules/PinkhaKit/Sources/PinkhaKit/Authoring/Research/PinkhaResearchTopicQuestions.swift"]["sha256"]=="b11c739ed00d3f74c0c6eb8fe61dd1e40ac4987c5847d9d2f74af85ec2514e03"
(evidence/"source-before.json").write_text(json.dumps(before,indent=2,sort_keys=True))
priorDependencyPath=previousPhase/"dependency-before.json"
priorDependencyBytes=priorDependencyPath.read_bytes()
with tarfile.open(previousPacket,"r:gz") as archive:
 matches=[m for m in archive.getmembers() if m.isfile() and m.name.endswith("dependency-before.json")]
 assert any(archive.extractfile(m).read()==priorDependencyBytes for m in matches)
expectedDependency=json.loads(priorDependencyBytes)
assert len(expectedDependency)==417
(evidence/"prior-fc4-dependency-manifest.json").write_bytes(priorDependencyBytes)
cmd=["/usr/bin/xcrun","swift","test","--package-path",str(base),"--scratch-path",str(cache),"--cache-path",str(downloads),"--disable-automatic-resolution","--jobs","1","--filter","PinkhaResearchTopicQuestionsTests"]
receipt={"source":source,"command":cmd,"started":datetime.datetime.now(datetime.timezone.utc).isoformat(),"attempt":"mac1-topic-questions-r4-third-refusal-preserved",
 "sourceCount":len(before),"dependencyCount":0,"dependencyPreparation":"EXISTING_ORIGINAL_FC4_WARM_CACHE","nativeDispatched":False,
 "freeBefore":shutil.disk_usage("/System/Volumes/Data").free,"loadBefore":os.getloadavg(),"nativeBefore":native_state(),
 "memoryPressureBefore":run(["memory_pressure","-Q"],10),"processLimits":run(["sysctl","kern.maxproc","kern.maxprocperuid","hw.memsize"],10),
 "toolchain":run(["/usr/bin/xcrun","swift","--version"]),"xcode":run(["/usr/bin/xcodebuild","-version"]),
 "sdk":run(["/usr/bin/xcrun","--sdk","macosx","--show-sdk-path"]),
  "cacheReuse":"Own original research warm cache. Previous Heading2ebb receipt64f3, packet3d4763, root verificationb271 and all38 executed sealed/live members verified before reuse; original417fc4, metadata, pins and mirrors retained. Historical comparison d959/fc689 and2d6/a0fb packets remain sealed. No borrowed cache.",
  "dispatchNote":"Original collected-group question review through unchanged canonical source resolvers and authorized full-record supplier. Genuine full original PinkhaKit Core10; three App files syntax parse ONLY. App typecheck/mounted/native question route/device remain NOT_RUN.",
  "priorAttempt":"TopicQuestions R1 actually compiled and failed before methods; all293/417 and121nodes/88Products remain sealed in91f50. Two exact original customMetadata fixture mutations preserve every assertion. R2 on the same corrected source was actual admission-only NO_DISPATCH733e/569a at22:01:08, with zero native/grammar and no own lease; complete refusal packet436a retains the assembler-only missing-postflight-file error. Engine native/custody closure73cff/fc694 remains bound. R3 was also actual admission-only NO_DISPATCHce67/4a9ad with zero native/grammar/no08ea lease; packetdb4fcd and sealer946cdc preserve that new foreign Notebook5GiB+iTorah2GiB disk refusal. Later custody-only capacity improved, justifying separately reviewed R4 preparation; fresh native admission remains mandatory, with no foreign owner release."}
plan=json.loads(output(["/Users/m1/.local/bin/mac-storage","plan","--workspace",str(root),"--project","Anytype / Pinkha","--profile","PinkhaKit-macOS27.0-topic-questions10-warm-Mac1-R4"],30))
assert plan["workspace"]==str(root)
storageState=pathlib.Path("/Users/m1/.local/state/mac-storage")
workspaceLease=(storageState/"locks"/plan["workspace_lock_key"]).open("a+")
fcntl.flock(workspaceLease.fileno(),fcntl.LOCK_EX|fcntl.LOCK_NB)
receipt["storagePlan"]=plan
priorWorkspaceLease=(storageState/"locks"/previousReceipt["storagePlan"]["workspace_lock_key"]).open("a+")
fcntl.flock(priorWorkspaceLease.fileno(),fcntl.LOCK_EX|fcntl.LOCK_NB)
assert "Xcode 27.0" in receipt["xcode"]["stdout"],receipt["xcode"]
storageLeasePath=storageState/"leases"/(plan["job_key"]+".direct-swiftpm.json")
assert not storageLeasePath.exists()
storageLease=None
ownedChildren=[]
retiredChildren={}
def save_storage_lease():
 if storageLease is None:return
 temp=storageLeasePath.with_suffix(".tmp")
 temp.write_text(json.dumps(storageLease,indent=2,sort_keys=True))
 os.replace(temp,storageLeasePath)
def observe_owned_closure(child):
 group=direct_pids(2,child.pid,allow_empty=True)
 checks=[]
 for kind in ["pid","processGroup"]:
  try:
   (os.kill(child.pid,0) if kind=="pid" else os.killpg(child.pid,0))
   checks.append({"kind":kind,"closed":False,"result":"present; no identity/reusedPID action inferred"})
  except ProcessLookupError:checks.append({"kind":kind,"closed":True,"result":"ESRCH"})
  except Exception as error:checks.append({"kind":kind,"closed":False,"error":repr(error)})
 code=child.poll()
 return {"pid":child.pid,"waitedCode":code,"group":group,"checks":checks,
  "verified":code is not None and not group["pids"] and all(x["closed"] for x in checks)}
def record_owned_closure(child):
 try:observation=observe_owned_closure(child)
 except Exception as error:observation={"pid":child.pid,"verified":False,"observationError":repr(error)}
 if id(child) not in retiredChildren and observation["verified"]:
  retiredChildren[id(child)]={**observation,"identityRetiredAt":datetime.datetime.now(datetime.timezone.utc).isoformat(),"futureSignalAuthority":False}
 if id(child) in retiredChildren:
  return {**retiredChildren[id(child)],"currentNumericObservation":observation,"reacquiresSignalAuthority":False}
 return observation
def close_storage_lease():
 if storageLease is None:return
 closure={"at":datetime.datetime.now(datetime.timezone.utc).isoformat()}
 previous_mask=signal.pthread_sigmask(signal.SIG_BLOCK,{signal.SIGALRM,signal.SIGHUP,signal.SIGINT,signal.SIGTERM})
 try:
  children=[]
  for label,child in ownedChildren:
   cleanup=None
   if id(child) not in retiredChildren and child.poll() is None:
    try:cleanup={"waitedCode":terminate_own(child)}
    except Exception as error:cleanup={"error":repr(error)}
   children.append({"label":label,**record_owned_closure(child),"cleanup":cleanup})
  closure.update(children=children,verified=all(x["verified"] for x in children),
   reason="Every actual native/grammar Popen is waited and first verified PID/group closure is retained. Later numeric observations never reacquire signal authority. Empty owned list means no compiler dispatched.")
 except Exception as error:closure.update(verified=False,error=repr(error))
 closure["at"]=datetime.datetime.now(datetime.timezone.utc).isoformat()
 try:
  receipt["managedLeaseClosure"]=closure
  if closure["verified"]:
   storageLease.update(state="finished",closure_state="verified",finished=closure["at"],
    exit_code=receipt.get("exitCode",125),after_bytes=shutil.disk_usage(root).free)
  else:
   storageLease.update(state="running",closure_state="pending",closure_error=closure,
    controller_exit=receipt.get("exitCode",125))
  save_storage_lease()
  (evidence/"managed-lease-closure.json").write_text(json.dumps(closure,indent=2,sort_keys=True))
  (evidence/"receipt.json").write_text(json.dumps(receipt,indent=2,sort_keys=True))
 finally:
  signal.pthread_sigmask(signal.SIG_SETMASK,previous_mask)
def launch_owned(command,label,out,environment=None):
 previous_mask=signal.pthread_sigmask(signal.SIG_BLOCK,{signal.SIGALRM,signal.SIGHUP,signal.SIGINT,signal.SIGTERM})
 child=None
 try:
  envelope=("import json,os,signal,sys; "
   "signal.pthread_sigmask(signal.SIG_SETMASK,set(json.loads(sys.argv[1]))); "
   "argv=json.loads(sys.argv[2]); os.execvpe(argv[0],argv,os.environ)")
  launch=[sys.executable,"-c",envelope,json.dumps(sorted(int(x) for x in previous_mask)),json.dumps(command)]
  child=subprocess.Popen(launch,stdout=out,stderr=subprocess.STDOUT,start_new_session=True,cwd=root,env=environment)
  ownedChildren.append((label,child))
  entry={"label":label,"pid":child.pid,"pgid":child.pid,"originalCommand":command,"samePIDExecEnvelope":True,
   "registeredBeforeSignalUnmask":True,"at":datetime.datetime.now(datetime.timezone.utc).isoformat()}
  storageLease.setdefault("owned_children",[]).append(entry)
  storageLease["child_pid"]=child.pid
  if label=="Original full PinkhaKit Core10":
   receipt["nativeDispatched"]=True;receipt["pid"]=child.pid
  receipt.setdefault("ownedLaunches",[]).append(entry)
  save_storage_lease()
  (evidence/"receipt.json").write_text(json.dumps(receipt,indent=2,sort_keys=True))
  return child
 except BaseException:
  if child is not None:
   if not any(retained is child for _,retained in ownedChildren):ownedChildren.append((label,child))
   terminate_own(child)
  raise
 finally:
  signal.pthread_sigmask(signal.SIG_SETMASK,previous_mask)
def interrupt_owned(signum,frame):
 raise InterruptedError("Owned TopicQuestions phase interrupted by signal "+str(signum))
for caughtSignal in [signal.SIGALRM,signal.SIGHUP,signal.SIGINT,signal.SIGTERM]:
 signal.signal(caughtSignal,interrupt_owned)
atexit.register(close_storage_lease)

receipt["sourceReviews"]=[{"reviewer":"/root","reviewedSource":"ddc68f56d99a9ff7e149edd2f2f22123378fd4e2","result":"CORE_TEN_FIXTURES_CLEAR","text":"Independent full Core296/all437line ten fixtures review: original resolver/group reuse, full payload/unknown/Date witness, scope/order/edition semantics, retired late read/action suppression, real Task cancellation and64captures8192matches. Source only."},{"reviewer":"/root/engine_editor","reviewedSource":"ddc68f56d99a9ff7e149edd2f2f22123378fd4e2","result":"CORE_TEN_FIXTURES_CLEAR","text":"Original SourceQuestions be0f, TopicDocuments 5c49 and CitationReview 70bcc independently matched. Full capture/order/edition and question witnesses, shadow fields/Date bits, both generations and complete ordered canonical result bind row actions. Original codec roundtrip, per-capture unavailable counts, held Task retirement/cancellation and8192matches are substantive. Source only; no native/App claim."},{"reviewer":"/root","reviewedSource":"3cd020a97a9105cf50f789dde4d00b5d7f9c1ded","result":"APP_SOURCE_CLEAR","text":"Explicit read; original owner and source/question before-after read; cancellable detached resolver; full generation/payload revalidation without suspension before original QuestionReview/openQuestion. New modal guards comparison/study; edition provenance and partial coverage explicit. Section header delta separately read/CLEAR; App runtime remains NOT_RUN."}]
receipt["cacheExclusivity"]="Own research-native/current workspace locks plus prior Heading10 workspace lock. Exact original own warm cache, all prior executed sealed/live38 and original fc4 clean verified. Every live overlapping managed lease rejected."
headerRoot=pathlib.Path("/Applications/Xcode.app/Contents/Developer/Platforms/MacOSX.platform/Developer/SDKs/MacOSX27.0.sdk")
receipt["numericHeaderBinding"]={str(p):hashlib.sha256(p.read_bytes()).hexdigest() for p in [
 headerRoot/"usr/include/libproc.h",headerRoot/"usr/include/sys/proc_info.h"]}
assert set(receipt["numericHeaderBinding"].values())=={
 "246d87709fc6b9157ce5cf3c475656ac48e0e1ae8bbdc46cf45acd34294448cd",
 "e427fa96b348537b21552b9de71e01039410bcad2cedee5584c5e5fddafd70fc"}
receipt["numericReaderReason"]="Installed libproc observations only. Current owner policy explicitly removes agent-added headcount/spare-process/simulator gates; actual spawn failure, ownership, storage and memory constraints remain real. No process limits changed."
policyPath=pathlib.Path("/Users/m1/AGENTS.md")
assert hashlib.sha256(policyPath.read_bytes()).hexdigest()=="5732d515f02686712a71ddbfaa35e619817971a40abb2a84f861bd41c6293cdc","Re-read any changed owner policy before dispatch."
(evidence/"host-AGENTS.md").write_bytes(policyPath.read_bytes())
receipt["hostPolicy"]={"path":str(policyPath),"sha256":hashlib.sha256(policyPath.read_bytes()).hexdigest(),"processCountsAreDiagnosticOnly":True}
kernelUIDLimit=int(output(["sysctl","-n","kern.maxprocperuid"]).strip())
softLimit,hardLimit=resource.getrlimit(resource.RLIMIT_NPROC)
limit=min(kernelUIDLimit,softLimit) if softLimit>0 else kernelUIDLimit
receipt["inheritedProcessLimits"]={"soft":softLimit,"hard":hardLimit,"kernelUIDLimit":kernelUIDLimit,"effectiveLimit":limit}
globalLimit=int(output(["sysctl","-n","kern.maxproc"]).strip())
ram=int(output(["sysctl","-n","hw.memsize"]).strip())
headroom=limit-receipt["nativeBefore"]["ownUIDCount"] if receipt["nativeBefore"]["ownUIDCount"] is not None else None
m=re.search(r"memory free percentage:\s*(\d+)%",receipt["memoryPressureBefore"]["stdout"])
memoryFraction=int(m.group(1))/100 if m else 0
receipt["uidHeadroom"]=headroom;receipt["globalHeadroom"]=globalLimit-receipt["nativeBefore"]["totalCount"] if receipt["nativeBefore"]["totalCount"] is not None else None
receipt["memoryFreeFraction"]=memoryFraction
canonicalPolicy=pathlib.Path("/Users/m1/.local/share/mac-storage/mac_storage.py")
canonicalPolicySHA=hashlib.sha256(canonicalPolicy.read_bytes()).hexdigest()
assert canonicalPolicySHA=="612cb6b337fb1d7dca01f2d9bf361cc7d6462c6297431c2717528918a20bc2b9","Original lifecycle policy changed; review before dispatch."
(evidence/"canonical-mac_storage.py").write_bytes(canonicalPolicy.read_bytes())
receipt["canonicalResourceAccounting"]={"policy":str(canonicalPolicy),"sha256":canonicalPolicySHA,
 "leasesLines":[47,52],"runBuildLines":[493,531],
 "review":"Root approved lifecycle/business-status separation after bd74 exact current records and ec708 independent policy review.",
 "preservedObligations":"Q08/Q10 original query restoration/UI/marker obligations and exact Cherri exclusive device stay held. No foreign record or owner is modified.",
 "currentProof":"canonical-current-classification-r1/receipt.json SHA bd74d589275c2b1288a3d97cbf0e6da41a3abb7ce3e148854d717e3e4a79f584; five finished records had no declared PGID, process-closure pending or future resource allocation. Current PID absence is diagnostic only."}
import importlib.util
accountingHelper=nativeRoot/"canonical-phase-accounting-r2.py"
assert hashlib.sha256(accountingHelper.read_bytes()).hexdigest()=="77ffe2813a58313da5620b0a7681f3547275751c8256cd0a97235bc240a3c5d6"
accountingSpec=importlib.util.spec_from_file_location("pinkha_own_phase_accounting",str(accountingHelper))
accounting=importlib.util.module_from_spec(accountingSpec)
accountingSpec.loader.exec_module(accounting)
receipt["legacyPhasePrimaryProofs"]=accounting.validate_proofs(nativeRoot/"canonical-phase-proof-inputs")
for proof in receipt["legacyPhasePrimaryProofs"]:
 (evidence/("primary-"+pathlib.Path(proof["path"]).name)).write_bytes(pathlib.Path(proof["path"]).read_bytes())
(evidence/"canonical-phase-accounting-r2.py").write_bytes(accountingHelper.read_bytes())
liveLeases=[];terminalLeases=[]
for leasePath in (storageState/"leases").glob("*.json"):
 rawLease=leasePath.read_bytes()
 leaseValue=json.loads(rawLease)
 assert isinstance(leaseValue,dict),{"unknownLeaseSchema":str(leasePath)}
 identity={"path":str(leasePath),"sha256":hashlib.sha256(rawLease).hexdigest(),
  "lifecycleKey":"state","lifecycleValue":leaseValue.get("state")}
 classification=accounting.classify_resource_phase(leaseValue,leasePath,identity["sha256"])
 if classification["terminal"]:
  terminalLeases.append({**identity,"classification":classification,"lease":leaseValue})
  continue
 live=None
 try:os.kill(int(leaseValue.get("pid")),0);live=True
 except ProcessLookupError:live=False
 except (ValueError,TypeError):live=None
 except PermissionError:live=True
 liveLeases.append({**identity,"livePID":live,"lease":leaseValue,"classification":classification,
  "reservationPolicy":"Every unresolved reservation retained; exact six historical finite phases require bound primary proofs and fresh probes. Owner/UI/device/workspace/future obligations remain unchanged."})
receipt["terminalLeaseClassification"]=terminalLeases
receipt["activeOwnCacheLeases"]=[x for x in liveLeases if
 any(str(cache)==str(x["lease"].get(k,"")) or str(root)==str(x["lease"].get(k,""))
     for k in ["derived","workspace","cache","scratch"])]
assert not receipt["activeOwnCacheLeases"],receipt["activeOwnCacheLeases"]
originalSDK="/Users/m1/builds/otz-integration-sdk-82e3b3e5"
diskKeys=["estimate_incremental_bytes","estimatedIncrementalBytes","estimated_incremental_bytes","diskBudgetBytes","incremental_bytes"]
memoryKeys=["estimate_incremental_memory_bytes","estimatedMemoryBytes","estimated_memory_bytes","estimate_memory_bytes","memoryBudgetBytes","memory_bytes","ram_bytes"]
def amount(value, keys):
 values=[value[k] for k in keys if k in value]
 assert all(type(v) is int and v>=0 for v in values),{"invalidEstimate":values}
 return max(values,default=0)
def known_exclusive_device_only(value):
 return (value.get("schema")=="cherri-app109-owned-device-reservation/1"
  and value.get("exclusiveDeviceScope") is True
  and value.get("uuid")=="FA7778D8-CC73-45AA-9385-C31E2073E312"
  and value.get("runtime")=="com.apple.CoreSimulator.SimRuntime.iOS-27-2"
  and value.get("workspace")=="/Users/m1/builds/cherri-complete202-final-20261202-01/source"
  and not any(k in value for k in diskKeys+memoryKeys))
def lease_growth(value):
 if known_exclusive_device_only(value):return 0 # no quantified bytes; ownership and UNKNOWN resources remain explicitly retained below
 assert any(k in value for k in diskKeys),{"unquantifiedManagedBuildReservation":value}
 return amount(value,diskKeys)
def lease_memory(value):
 return amount(value,memoryKeys)
receipt["unquantifiedExclusiveDevices"]=[
 {"path":x["path"],"uuid":x["lease"]["uuid"],"runtime":x["lease"]["runtime"],"workspace":x["lease"]["workspace"],
 "ownership":"ACTIVE_RESERVED_RETAINED","disk":"UNKNOWN","memory":"UNKNOWN",
 "scope":"Exact known exclusive-device schema retained separately; this genuine macOS component uses no simulator. No zero-growth, released-owner or generic missing-budget inference."}
 for x in liveLeases if known_exclusive_device_only(x["lease"])]
receipt["unquantifiedMemoryReservations"]=[
 {"path":x["path"],"memory":"UNKNOWN","note":"No memory estimate is present; actual current free memory and unchanged dynamic/OS margin remain required. This is not a zero-memory claim."}
 for x in liveLeases if not any(k in x["lease"] for k in memoryKeys)]

otherGrowth=sum(lease_growth(x["lease"]) for x in liveLeases)
otherMemory=sum(lease_memory(x["lease"]) for x in liveLeases)
def peer_matches(agent):
 return [x for x in liveLeases if x["lease"].get("agent_id")==agent and x["lease"].get("conversation_id")=="conv-255b921ab603498188a57fe1ea49dfdb"]
announced=[
 {"owner":"Root source/intake256MiB/256MiB; all cold phases closed","disk":256*1024**2,"memory":256*1024**2,"processes":2,"matches":peer_matches("agent-47d24eb4e77347f6a89ad79ed46edd17")},
 {"owner":"Engine Space baseline and full custody actually closed73cff/fc694; current source64MiB/256MiB only","disk":64*1024**2,"memory":256*1024**2,"processes":2,"matches":peer_matches("agent-3f0aa566e5f5467cb3a39b8f30884658")},
 {"owner":"PDF numbered-root source160MiB/256MiB; native forecasts suspended until new allocation","disk":160*1024**2,"memory":256*1024**2,"processes":2,"matches":peer_matches("agent-ebb7b5e133444fe2b05edab1e3730b6d")}
]
pendingDisk=0;pendingMemory=0
for item in announced:
 disk=sum(lease_growth(x["lease"]) for x in item["matches"])
 memory=sum(lease_memory(x["lease"]) for x in item["matches"])
 item["additionalDisk"]=max(0,item["disk"]-disk)
 item["additionalMemory"]=max(0,item["memory"]-memory)
 item["matchedLeases"]=[x["path"] for x in item.pop("matches")]
 pendingDisk+=item["additionalDisk"];pendingMemory+=item["additionalMemory"]
requiredBytes=otherGrowth+pendingDisk+4*1024**3+512*1024**2
requiredMemory=otherMemory+pendingMemory+3*1024**3
diagnosticProcessForecast=85+sum(x["processes"] for x in announced)
receipt["liveLeases"]=liveLeases
receipt["reservationBudget"]={"otherLiveGrowth":otherGrowth,"otherLiveMemory":otherMemory,
 "announcedConcurrent":announced,"pendingDisk":pendingDisk,"pendingMemory":pendingMemory,
 "sharedOS":4*1024**3,"ownIncrement":512*1024**2,"requiredBytes":requiredBytes,
 "requiredMemory":requiredMemory,"diagnosticProcessForecast":diagnosticProcessForecast,"processAdmissionGate":False,
 "memoryForecast":{"ownWarmNative":3*1024**3//2,"OSAndDynamicMargin":3*1024**3//2},
 "zeroQuantifiedIncrementReservations":[x["path"] for x in liveLeases if not known_exclusive_device_only(x["lease"]) and lease_growth(x["lease"])==0],
   "authority":"Exact5 TopicQuestions paths claim1221202793844308 on IDEA06 task1219881052322677. Original group and canonical SourceQuestions resolver, authorized full-record read and original QuestionReview/openQuestion. Separate finite allocation required. Prior Heading10/38 and both historical comparison packets preserved. Own512MiB/1.5GiB; current peers bound. Original canonical77ffe exact path/hash proof accounting, UNKNOWN owner/device holds, five disk/seven RAM aliases, unchanged OS margins and no process-count gate."}
receipt["conflictingOriginalCompiler"]=[x for x in liveLeases if originalSDK in str(x["lease"].get("workspace",""))]
receipt["originalSDKHostBoundary"]="Original SDK/App producer remains on Mac2 under root coordination; no SDK cache, source, lock or pin is changed. Fresh managed leases on this host are protected independently; named process inventory is not claimed complete."
receipt["originalSDKPins"]={}
for pinName in [".storage-pin",".fleet-preserve"]:
 pinPath=pathlib.Path(originalSDK)/pinName
 receipt["originalSDKPins"][str(pinPath)]=hashlib.sha256(pinPath.read_bytes()).hexdigest() if pinPath.is_file() else None
receipt["admissionPassed"]=receipt["freeBefore"]>requiredBytes and ram*memoryFraction>=requiredMemory 
save_progress("admission",{"passed":receipt["admissionPassed"],"uidHeadroom":headroom,"globalHeadroom":receipt["globalHeadroom"],"freeBytes":receipt["freeBefore"],"memoryFraction":memoryFraction})
(evidence/"receipt-started.json").write_text(json.dumps(receipt,indent=2,sort_keys=True))
if not receipt["admissionPassed"]:
 receipt["noDispatch"]=True
 receipt["nativeAcceptance"]=False
 receipt["nativeDispatched"]=False
 receipt["ended"]=datetime.datetime.now(datetime.timezone.utc).isoformat()
 receipt["runnerSHA256"]=hashlib.sha256(pathlib.Path(__file__).read_bytes()).hexdigest()
 receipt["inputsUnchanged"]=before==manifest()
 receipt["dependencyPreparation"]="NOT_STARTED"
 receipt["dependencyUnchanged"]=None
 receipt["configurationUnchanged"]=configBefore==configs()
 receipt["gitStatusAfter"]=output(["git","-C",str(root),"status","--porcelain"])
 (evidence/"receipt.json").write_text(json.dumps(receipt,indent=2,sort_keys=True))
 print(json.dumps({k:receipt.get(k) for k in ["source","noDispatch","nativeDispatched","started","ended","admissionPassed","freeBefore","reservationBudget","uidHeadroom","globalHeadroom","memoryFreeFraction","inheritedProcessLimits","runnerSHA256","sourceCount","dependencyCount","inputsUnchanged","dependencyUnchanged","configurationUnchanged","gitStatusAfter"]}));raise SystemExit(75)
storageLease={**plan,"derived":str(cache),"sources":str(dep),"packages":str(downloads),"state":"running","pid":os.getpid(),"started":datetime.datetime.now(datetime.timezone.utc).isoformat(),"estimate_incremental_bytes":512*1024**2,"estimate_incremental_memory_bytes":3*1024**3//2,"estimate_incremental_processes":85,"before_bytes":receipt["freeBefore"],"ephemeral":False,"execution":"actual full original PinkhaKit SwiftPM test using unchanged original fc4 warm dependency; no miniature graph","agent_id":"agent-30674a23edc04dc3b3771c6d255c64dd","conversation_id":"conv-255b921ab603498188a57fe1ea49dfdb","run":"chat-b7578f4c020e43849da5337f9fd906ab"}
save_storage_lease()
def terminate_own(process):
 if id(process) in retiredChildren:return process.returncode
 if process.poll() is None:
  try:os.killpg(process.pid,signal.SIGTERM)
  except ProcessLookupError:pass
  try:process.wait(timeout=10)
  except subprocess.TimeoutExpired:
   if process.poll() is None:
    try:os.killpg(process.pid,signal.SIGKILL)
    except ProcessLookupError:pass
   process.wait(timeout=10)
 record_owned_closure(process)
 return process.returncode
assert before==manifest() and configBefore==configs(),"source, Package.resolved or mirrors changed before test"
assert output(["git","-C",str(dep),"rev-parse","HEAD"]).strip()==expectedKit
assert output(["git","-C",str(dep),"status","--porcelain"])==""
depPaths=output(["git","-C",str(dep),"ls-files","-z"]).split("\0")
def dep_manifest():
 return {p:{"size":(dep/p).stat().st_size,"sha256":hashlib.sha256((dep/p).read_bytes()).hexdigest()} for p in depPaths if p}
depBefore=dep_manifest()
assert depBefore==expectedDependency,"resolved original fc4 files differ from sealed417 original dependency inputs"
receipt["dependencyCount"]=len(depBefore)
receipt["original417DependencyBytesVerified"]=True
(evidence/"dependency-before.json").write_text(json.dumps(depBefore,indent=2,sort_keys=True))
receipt["appGrammar"]=[]
for app in apps:
 grammarCommand=["/usr/bin/xcrun","swiftc","-frontend","-parse",str(app)]
 grammarLog=evidence/(app.stem+"-grammar.log")
 with grammarLog.open("w") as out:
  grammarProcess=launch_owned(grammarCommand,"App syntax parse: "+app.name,out)
  try:
   try:grammarCode=grammarProcess.wait(timeout=30)
   except subprocess.TimeoutExpired:grammarCode=terminate_own(grammarProcess)
  except BaseException:
   terminate_own(grammarProcess)
   raise
  finally:grammarClosure=record_owned_closure(grammarProcess)
 grammarGroup=grammarClosure.get("group",{"pids":["unverified"]})
 grammarChecks=grammarClosure.get("checks",[{"closed":False,"result":"closure unverified"}])
 grammarResult={"path":str(app.relative_to(root)),"sha256":hashlib.sha256(app.read_bytes()).hexdigest(),
  "command":grammarCommand,"pid":grammarProcess.pid,"exitCode":grammarCode,"group":grammarGroup,"checks":grammarChecks,
  "closureVerified":not grammarGroup["pids"] and all(x["closed"] for x in grammarChecks),
  "logSHA256":hashlib.sha256(grammarLog.read_bytes()).hexdigest()}
 receipt["appGrammar"].append(grammarResult)
 (evidence/"app-grammar.json").write_text(json.dumps(receipt["appGrammar"],indent=2,sort_keys=True))
 assert grammarResult["closureVerified"],grammarResult
 assert grammarCode==0,grammarResult
receipt["appGrammarNote"]="Three exact original-type App files syntax parse only: native paragraph adapter, existing Sidebar consumer, and six App fixtures. No App typecheck, mounted original Context permissions/capture/ACK/Undo/window/device acceptance. Core10 executes full original PinkhaKit separately."
nativeEnvironment=dict(os.environ)
with (evidence/"swift-test.log").open("w") as log:
 nativeProcess=launch_owned(cmd,"Original full PinkhaKit Core10",log,nativeEnvironment)
 save_progress("swift-test-dispatched",{"pid":nativeProcess.pid,"command":cmd})
 (evidence/"pid.json").write_text(json.dumps({"pid":nativeProcess.pid,"source":source}))
 try:
  try:receipt["exitCode"]=nativeProcess.wait(timeout=420)
  except subprocess.TimeoutExpired:
   receipt["timeout"]=True;receipt["exitCode"]=terminate_own(nativeProcess)
 except BaseException:
  terminate_own(nativeProcess)
  raise
 finally:
  receipt["nativeImmediateClosure"]=record_owned_closure(nativeProcess)
save_progress("swift-test-terminal",{"exitCode":receipt["exitCode"],"timeout":receipt.get("timeout",False)})
receipt["oldSourcePointersAfter"]={}
assert len(oldPointerPaths)==4 and set(preparation["originalMetadata"])=={str(p) for p in oldPointerPaths}
for p in oldPointerPaths:
 path=str(p);value=preparation["originalMetadata"][path]
 afterPointer={"sha256":hashlib.sha256(p.read_bytes()).hexdigest(),"bytes":p.stat().st_size} if p.exists() else None
 receipt["oldSourcePointersAfter"][path]=afterPointer
 assert afterPointer==value,{"oldSourcePointerChanged":path,"before":value,"after":afterPointer}
assert len(receipt["oldSourcePointersAfter"])==4 and set(receipt["oldSourcePointersAfter"])=={str(p) for p in oldPointerPaths}
receipt["oldSourcePointersUnchanged"]=True
assert ownedPin.read_bytes()==ownedPinBefore,"own retention pin changed"
receipt["ownedRetentionPinUnchanged"]=True
after=manifest();depAfter=dep_manifest()
(evidence/"source-after.json").write_text(json.dumps(after,indent=2,sort_keys=True))
(evidence/"dependency-after.json").write_text(json.dumps(depAfter,indent=2,sort_keys=True))
receipt["inputsUnchanged"]=before==after;receipt["dependencyUnchanged"]=depBefore==depAfter
receipt["configurationBefore"]=configBefore;receipt["configurationAfter"]=configs()
receipt["configurationUnchanged"]=configBefore==receipt["configurationAfter"]
receipt["changedInputs"]=[p for p in before if before[p]!=after[p]]
receipt["gitStatusAfter"]=output(["git","-C",str(root),"status","--porcelain"])
receipt["dependencyHead"]=run(["git","-C",str(dep),"rev-parse","HEAD"])
receipt["dependencyStatus"]=run(["git","-C",str(dep),"status","--porcelain"])
receipt["ended"]=datetime.datetime.now(datetime.timezone.utc).isoformat()
receipt["freeAfter"]=shutil.disk_usage("/System/Volumes/Data").free
receipt["logSHA256"]=hashlib.sha256((evidence/"swift-test.log").read_bytes()).hexdigest()
receipt["runnerSHA256"]=hashlib.sha256(pathlib.Path(__file__).read_bytes()).hexdigest()
logText=(evidence/"swift-test.log").read_text()
testSource=(base/"Tests/PinkhaKitTests/Authoring/Research/PinkhaResearchTopicQuestionsTests.swift").read_text()
allMethodNames=sorted(re.findall(r"\bfunc (test\w+)\(",testSource))
assert len(allMethodNames)==10 and len(set(allMethodNames))==10
expectedNames=allMethodNames
assert all(name in allMethodNames for name in expectedNames)
receipt["unchangedAcceptanceMethodsNotSelected"]=[name for name in allMethodNames if name not in expectedNames]
startedNames=re.findall(r"Test Case '-\[(?:\w+\.)?PinkhaResearchTopicQuestionsTests (test\w+)\]' started",logText)
passedNames=re.findall(r"Test Case '-\[(?:\w+\.)?PinkhaResearchTopicQuestionsTests (test\w+)\]' passed",logText)
receipt["expectedMethods"]=expectedNames
receipt["startedMethods"]=startedNames
receipt["passedMethods"]=passedNames
receipt["methodWitness"]=dict(collections.Counter(passedNames))
receipt["nativeAcceptance"]=(receipt["exitCode"]==0 and collections.Counter(startedNames)==collections.Counter(expectedNames)
 and collections.Counter(passedNames)==collections.Counter(expectedNames) and "Executed 10 tests, with 0 failures" in logText)
receipt["measurementOnly"]=False
receipt["qualificationBoundary"]="Ten actual full original-package Core methods qualify group/canonical membership and complete working-set/record identity, request retirement, original resolver reuse, held read and real Task cancellation. Three App files grammar only. App typecheck/mounted/native question route/device remain NOT_RUN. The64capture8192match fixture is Core coverage, not mounted UI or corpus completeness."

if startedNames:
 bundle=cache/"out/Products/Debug/PinkhaKitTests.xctest"
 assert bundle.is_dir(),str(bundle)
 sealed=evidence/"PinkhaKitTests.xctest"
 assert not sealed.exists()
 shutil.copytree(bundle,sealed,symlinks=True)
 def bundle_manifest(path):
  result={}
  for p in sorted(path.rglob("*")):
   key=str(p.relative_to(path))
   if p.is_symlink():result[key]={"symlink":os.readlink(p)}
   elif p.is_file():result[key]={"size":p.stat().st_size,"sha256":hashlib.sha256(p.read_bytes()).hexdigest(),"mode":p.stat().st_mode & 0o777}
  return result
 originalBundle=bundle_manifest(bundle);sealedBundle=bundle_manifest(sealed)
 assert originalBundle==sealedBundle
 (evidence/"binary-manifest.json").write_text(json.dumps(sealedBundle,indent=2,sort_keys=True))
 receipt["binary"]={"original":str(bundle),"sealed":str(sealed),"regularCount":sum("sha256" in v for v in sealedBundle.values()),"members":len(sealedBundle),"manifestSHA256":hashlib.sha256((evidence/"binary-manifest.json").read_bytes()).hexdigest(),"executables":[{"path":key,**value} for key,value in sealedBundle.items() if key.startswith("Contents/MacOS/")]}

try:
 receipt["nativeAfter"]=native_state()
 nativeClosure=record_owned_closure(nativeProcess)
 receipt["nativeOwnedClosure"]=nativeClosure
 receipt["ownProcessGroupAfter"]=nativeClosure.get("group",{"pids":["unverified"]})
 receipt["ownNativeAfter"]=receipt["ownProcessGroupAfter"]["pids"]
 receipt["nativeProcessClosureVerified"]=nativeClosure["verified"] and not receipt["ownNativeAfter"] and nativeProcess.poll() is not None
 receipt["processClosureScope"]="Actual launched SwiftPM Popen waited and its first verified original PID/group closure is retained; subsequent numeric observations cannot regain signal authority. No claim about foreign native jobs."
except Exception as error:
 receipt["nativeProcessClosureVerified"]=False
 receipt["postflightError"]=repr(error)
 receipt["ownNativeAfter"]=None

(evidence/"receipt.json").write_text(json.dumps(receipt,indent=2,sort_keys=True))
print(json.dumps({k:receipt.get(k) for k in ["source","started","ended","exitCode","timeout","nativeAcceptance","passedMethods","sourceCount","dependencyCount","inputsUnchanged","dependencyUnchanged","configurationUnchanged","gitStatusAfter","logSHA256","runnerSHA256","binary","freeBefore","freeAfter","reservationBudget","uidHeadroom","memoryFreeFraction","ownNativeAfter","nativeProcessClosureVerified","oldSourcePointersUnchanged","inheritedProcessLimits","measurementOnly","appGrammar","qualificationBoundary"]}))
print((evidence/"swift-test.log").read_text()[-8000:])
okay=before==after and depBefore==depAfter and receipt["configurationUnchanged"] and receipt["nativeProcessClosureVerified"] and receipt["nativeAcceptance"]
raise SystemExit(receipt["exitCode"] or next((x["exitCode"] for x in receipt["appGrammar"] if x["exitCode"]),0) or (0 if okay else 1))
