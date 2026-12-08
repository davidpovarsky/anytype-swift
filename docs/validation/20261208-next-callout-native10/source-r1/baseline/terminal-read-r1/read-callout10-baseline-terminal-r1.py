import pathlib,json,hashlib,stat,os,datetime,signal,time,socket,ctypes,fcntl,base64,gzip
assert socket.gethostname()=="109bcd84-6a7a-475f-9c53-0cf427912d04"
START=time.monotonic()
def interrupted(sig,frame):raise TimeoutError("Bounded cold preflight refusal read")
signal.signal(signal.SIGALRM,interrupted);signal.alarm(90)
ROOT=pathlib.Path("/Users/m1/builds/pinkha-next-255b921a")
N=ROOT/"callout10-baseline-native";P=N/"mac1-callout10-baseline-cold-r1"
def regular(p,limit=32*1024**2):
 s=p.lstat();assert stat.S_ISREG(s.st_mode) and not p.is_symlink() and s.st_size<=limit,str(p)
 b=p.read_bytes();a=p.lstat()
 assert (s.st_dev,s.st_ino,s.st_mode,s.st_uid,s.st_gid,s.st_size,s.st_mtime_ns)==(a.st_dev,a.st_ino,a.st_mode,a.st_uid,a.st_gid,a.st_size,a.st_mtime_ns)
 assert len(b)==s.st_size
 return b,s
def bind(p):
 b,s=regular(p);return {"path":str(p),"bytes":len(b),"sha256":hashlib.sha256(b).hexdigest(),"mode":stat.S_IMODE(s.st_mode),"uid":s.st_uid,"gid":s.st_gid,"device":s.st_dev,"inode":s.st_ino,"mtimeNs":s.st_mtime_ns}
import re
for name,sha in [("run-callout10-baseline-mac1-cold-r1.py","8318f0d185c1ea252f35a8a6232b88e1318e16555b5d412e95ae72b87f6783eb"),("native-spec-callout10-baseline-cold-r1.json","63776fd4f60e8479b14ae494d930c493d48941037186ab514ca6878e4fe9c709")]:
 assert bind(N/name)["sha256"]==sha
dispatchBytes,_=regular(N/"controller-callout10-baseline-cold-r1-dispatch.json",16384);dispatch=json.loads(dispatchBytes)
assert dispatch["pid"]==dispatch["pgid"]==69056 and dispatch["source"]=="5a0dab7db1830ae961924e913ed2722567fbfe87"
assert dispatch["runnerSHA256"]=="8318f0d185c1ea252f35a8a6232b88e1318e16555b5d412e95ae72b87f6783eb" and dispatch["specSHA256"]=="63776fd4f60e8479b14ae494d930c493d48941037186ab514ca6878e4fe9c709"
assert dispatch["rootReviewSHA256"]=="eefdc09de3fde9fa6021ab80c7eb030816a45f1ea0314c9ea42d6a0bb7c338a6"
ps=P.lstat();assert stat.S_ISDIR(ps.st_mode) and not P.is_symlink() and ps.st_uid==os.geteuid()
directChildren=sorted(x.name for x in P.iterdir())
selectedNames=["receipt.json","managed-lease-closure.json","cold-budget-observations.jsonl",
 "swift-test.log","swift-resolve.log","progress.jsonl","source-before.json","source-contracts-before.json",
 "cold-original-package-before.json","before-native-cold-dependency.json","dependency-before.json",
 "prior-fc4-dependency-manifest.json","app-grammar.json","cold-preparation.json",".heading-cold-owner.json","pid.json",
 "PinkhaNativeExportSnapshot-grammar.log","PinkhaNativeExportTextColor-grammar.log","PinkhaNativeImageExportCapture-grammar.log",
 "prior-source-freeze.json","source-after.json","source-contracts-after.json","dependency-after.json",
 "after-native-cold-dependency.json","binary-manifest.json"]
assert len(selectedNames)==len(set(selectedNames))==25 and set(selectedNames)<=set(directChildren)
nodes=[{"relative":".","mode":stat.S_IMODE(ps.st_mode),"uid":ps.st_uid,"gid":ps.st_gid,"device":ps.st_dev,"inode":ps.st_ino,
 "mtimeNs":ps.st_mtime_ns,"type":"directory","children":directChildren}]
total=0
for name in selectedNames:
 assert time.monotonic()-START<85
 p=P/name;b,s=regular(p,16*1024**2);total+=len(b);assert total<=32*1024**2,"selected metadata/log bytes, not full phase size"
 nodes.append({"relative":name,"mode":stat.S_IMODE(s.st_mode),"uid":s.st_uid,"gid":s.st_gid,"device":s.st_dev,"inode":s.st_ino,
  "mtimeNs":s.st_mtime_ns,"type":"file","bytes":len(b),"sha256":hashlib.sha256(b).hexdigest(),"contentBase64":base64.b64encode(b).decode()})
byName={x["relative"]:x for x in nodes};assert len(byName)==len(nodes)==26
selectedJSON={}
for name in selectedNames:
 if name.endswith(".json"):
  selectedJSON[name]=json.loads(base64.b64decode(byName[name]["contentBase64"],validate=True))
receipt=selectedJSON["receipt.json"];managedClosure=selectedJSON["managed-lease-closure.json"]
assert "controller-error.json" not in directChildren and "controllerError" not in receipt
assert receipt["source"]==dispatch["source"] and receipt["attempt"]=="mac1-callout10-baseline-cold-r1"
assert receipt["runnerSHA256"]==dispatch["runnerSHA256"]
assert receipt["nativeDispatched"] is True and receipt["exitCode"]==1 and receipt.get("timeout") in (None,False)
assert receipt["nativeAcceptance"] is False and receipt["nativeProcessClosureVerified"] is True and receipt["ownNativeAfter"]==[]
assert receipt["sourceCount"]==302 and receipt["dependencyCount"]==417
assert all(receipt[x] is True for x in ["inputsUnchanged","dependencyUnchanged","configurationUnchanged",
 "oldSourcePointersUnchanged","priorHeadingPointersUnchanged","priorStudyPointersUnchanged","priorExcerptPointersUnchanged",
 "originalContractsUnchanged","ownedRetentionPinUnchanged","coldOriginalPackageUnchanged","coldOriginal417ProvenanceUnchanged",
 "oldWarmPathStillAbsent","oldDownloadsRootMetadataUnchanged"])
assert receipt["changedInputs"]==[] and receipt["configurationBefore"]==receipt["configurationAfter"]
assert receipt["logSHA256"]=="40a82d66f2b7d1373364d2d0d9d9d6d3d338670481798591b57028599e70e8a3"
assert receipt["managedLeaseClosure"]==managedClosure and managedClosure["verified"] is True
launches=receipt["ownedLaunches"];assert 1<=len(launches)<=256
assert all(isinstance(x["pid"],int) and x["pid"]>1 and x["pgid"]==x["pid"] for x in launches)
assert len({x["pid"] for x in launches})==len(launches)
closureRows=managedClosure["children"]
assert len(closureRows)==len(launches) and {x["pid"] for x in closureRows}=={x["pid"] for x in launches}
assert all(x["verified"] and x["waitedCode"] is not None and not x["group"]["pids"] and all(c["closed"] for c in x["checks"]) for x in closureRows)
nativeLaunches=[x for x in launches if x["label"]=="Original full PinkhaKit Core10"];assert len(nativeLaunches)==1
assert nativeLaunches[0]["pid"]==receipt["pid"]==selectedJSON["pid.json"]["pid"]
nativeClosure=next(x for x in closureRows if x["pid"]==receipt["pid"])
assert nativeClosure["waitedCode"]==1 and receipt["nativeOwnedClosure"]["verified"] is True
assert receipt["nativeOwnedClosure"]["pid"]==receipt["pid"] and receipt["nativeOwnedClosure"]["waitedCode"]==1
assert receipt["nativeImmediateClosure"]["pid"]==receipt["pid"] and receipt["nativeImmediateClosure"]["verified"] is True
plan=receipt["storagePlan"]
key=plan["job_key"];wk=plan["workspace_lock_key"]
assert pathlib.PurePosixPath(key).name==key and pathlib.PurePosixPath(wk).name==wk and plan["workspace"]==str(ROOT/"callout10-baseline")
managed=pathlib.Path("/Users/m1/.local/state/mac-storage/leases")/(key+".direct-swiftpm.json")
managedRaw,_=regular(managed,1024**2);managedValue=json.loads(managedRaw);managedBinding=bind(managed)
assert managedValue["pid"]==69056 and managedValue["state"]=="finished" and managedValue["closure_state"]=="verified"
assert managedValue["workspace"]==str(ROOT/"callout10-baseline") and managedValue["owned_children"]==launches
owner=selectedJSON[".heading-cold-owner.json"]
assert owner["schema"]=="pinkha-heading-original-cold-owner/1" and owner["phase"]==str(P) and owner["source"]==dispatch["source"]
assert owner["agent_id"]=="agent-8af61d3d52e94198b2d2a0e250635bbb" and owner["grantSHA256"]==dispatch["rootReviewSHA256"] and owner["cacheReuse"] is False
lib=ctypes.CDLL("/usr/lib/libproc.dylib",use_errno=True);lib.proc_listpids.argtypes=[ctypes.c_uint32,ctypes.c_uint32,ctypes.c_void_p,ctypes.c_int];lib.proc_listpids.restype=ctypes.c_int
buf=(ctypes.c_int*1000000)();observations=[]
for pid in [69056]+[x["pid"] for x in launches]:
 assert time.monotonic()-START<85
 observation={"pid":pid,"pgid":pid,"notSignalAuthority":True}
 for label,fn in (("pidState",os.kill),("groupState",os.killpg)):
  try:fn(pid,0);observation[label]="PRESENT"
  except ProcessLookupError:observation[label]="ESRCH"
  except PermissionError:observation[label]="EPERM"
 n=lib.proc_listpids(2,pid,buf,ctypes.sizeof(buf));assert 0<=n<ctypes.sizeof(buf) and n%4==0
 observation["groupMembers"]=[x for x in list(buf)[:n//4] if x>0]
 assert observation["pidState"]==observation["groupState"]=="ESRCH" and not observation["groupMembers"]
 observations.append(observation)
prior=ROOT/"excerpt-find-native/mac1-excerpt-find-r1-warm/receipt.json";priorRaw,_=regular(prior)
assert hashlib.sha256(priorRaw).hexdigest()=="e51c685e8537e96ceafa71de6189e42aeee296c44aa9bc3fb4f7632d6a1561a2"
priorKey=json.loads(priorRaw)["storagePlan"]["workspace_lock_key"];assert pathlib.PurePosixPath(priorKey).name==priorKey
locks=[]
for p in [ROOT/".research-native.lock",pathlib.Path("/Users/m1/.local/state/mac-storage/locks")/wk,pathlib.Path("/Users/m1/.local/state/mac-storage/locks")/priorKey]:
 st=p.lstat();assert stat.S_ISREG(st.st_mode) and not p.is_symlink()
 with p.open("rb") as f:fcntl.flock(f.fileno(),fcntl.LOCK_EX|fcntl.LOCK_NB);fcntl.flock(f.fileno(),fcntl.LOCK_UN)
 locks.append({"path":str(p),"free":True})
freeze=selectedJSON["prior-source-freeze.json"]
assert byName["prior-source-freeze.json"]["bytes"]==188084 and byName["prior-source-freeze.json"]["sha256"]=="2e4f651ba7900efffa26864b152f06e98b6611eb537cc5494f96c5ec12f5bbb1"
source=selectedJSON["source-before.json"];assert len(source)==302 and source==freeze["sourceManifest"]==selectedJSON["source-after.json"]
sourceBindings={}
for rel,row in source.items():
 parts=pathlib.PurePosixPath(rel);assert not parts.is_absolute() and ".." not in parts.parts
 p=ROOT/"callout10-baseline"/parts;b,s=regular(p,8*1024**2)
 assert len(b)==row["size"] and hashlib.sha256(b).hexdigest()==row["sha256"]
 sourceBindings[rel]={"size":len(b),"sha256":hashlib.sha256(b).hexdigest(),"mode":stat.S_IMODE(s.st_mode)}
contracts=selectedJSON["source-contracts-before.json"];assert len(contracts)==len(freeze["originalContracts"])==6 and set(contracts)==set(freeze["originalContracts"])
assert contracts==selectedJSON["source-contracts-after.json"]
for name,row in contracts.items():
 expected=freeze["originalContracts"][name];p=pathlib.Path(row["path"]);assert p.is_absolute() and ".." not in p.parts
 b,s=regular(p,8*1024**2)
 assert row["path"]==expected["path"] and len(b)==row["bytes"]==expected["bytes"]
 assert hashlib.sha256(b).hexdigest()==row["sha256"]==expected["sha256"] and stat.S_IMODE(s.st_mode)==row["mode"]
 assert hashlib.sha1(b"blob "+str(len(b)).encode()+b"\0"+b).hexdigest()==expected["gitBlob"]
copyRows=selectedJSON["cold-original-package-before.json"]
assert len(copyRows)==299 and set(copyRows)=={n for n in source if n.startswith("Modules/PinkhaKit/")}
for rel,row in copyRows.items():
 p=P/"original-package/PinkhaKit"/pathlib.PurePosixPath(rel).relative_to("Modules/PinkhaKit");b,s=regular(p,8*1024**2)
 assert len(b)==row["size"]==source[rel]["size"] and hashlib.sha256(b).hexdigest()==row["sha256"]==source[rel]["sha256"]
 assert stat.S_IMODE(s.st_mode)==row["mode"] and hashlib.sha1(b"blob "+str(len(b)).encode()+b"\0"+b).hexdigest()==row["gitBlob"]
dependency=selectedJSON["before-native-cold-dependency.json"];dep=pathlib.Path(dependency["path"])
assert dependency==selectedJSON["after-native-cold-dependency.json"]
assert dep==pathlib.Path(receipt["coldActualDependencyPath"]) and dep.parent==P/"private-cache/scratch/checkouts"
assert dep.resolve()==dep and dependency["head"]=="fc4b0aca347e6ad9f9172231b3f06d0fba184fea"
depRows=selectedJSON["dependency-before.json"]
assert len(depRows)==len(dependency["files"])==417 and depRows==selectedJSON["prior-fc4-dependency-manifest.json"]==selectedJSON["dependency-after.json"]
kitRaw,_=regular(N/"callout10-baseline-cold-r1-control-inputs/original-fc4-git-inputs.json",1024**2)
assert hashlib.sha256(kitRaw).hexdigest()=="45f25ddb5f09171a5bc17751ad4d6761655a24dab76bdec3e58790c92861403a"
kit=json.loads(kitRaw);assert kit["revision"]==dependency["head"] and set(kit["files"])==set(depRows)==set(dependency["files"])
depMembers=set();stack=[dep];walked=0
while stack:
 assert time.monotonic()-START<85 and walked<4096
 p=stack.pop();st=p.lstat();walked+=1;rel=p.relative_to(dep)
 if rel.parts and rel.parts[0]==".git":continue
 assert not p.is_symlink()
 if stat.S_ISDIR(st.st_mode):stack.extend(p.iterdir());continue
 assert stat.S_ISREG(st.st_mode)
 name=str(rel);assert name in depRows;depMembers.add(name);b,s=regular(p,8*1024**2)
 assert len(b)==depRows[name]["size"]==dependency["files"][name]["size"]
 assert hashlib.sha256(b).hexdigest()==depRows[name]["sha256"]==dependency["files"][name]["sha256"]
 assert stat.S_IMODE(s.st_mode)==dependency["files"][name]["mode"]
 assert hashlib.sha1(b"blob "+str(len(b)).encode()+b"\0"+b).hexdigest()==kit["files"][name]["gitBlob"]==dependency["files"][name]["gitBlob"]
 assert bool(s.st_mode&0o111)==(kit["files"][name]["mode"]=="100755")
assert depMembers==set(depRows)
pointerGroups=selectedJSON["cold-preparation.json"];pointers={}
for name in ["originalMetadata","acceptedHeadingMetadata","acceptedStudyMetadata","acceptedExcerptMetadata"]:
 group=pointerGroups[name];assert len(group)==4
 for path,expected in group.items():
  assert path not in pointers;p=pathlib.Path(path)
  try:st=p.lstat()
  except FileNotFoundError:st=None
  if st is None:actual=None
  else:
   b,s=regular(p,8*1024**2);actual={"bytes":len(b),"sha256":hashlib.sha256(b).hexdigest()}
  assert actual==expected;pointers[path]=actual
assert len(pointers)==16
for beforeName,afterName in [("originalMetadata","oldSourcePointersAfter"),("acceptedHeadingMetadata","priorHeadingPointersAfter"),
 ("acceptedStudyMetadata","priorStudyPointersAfter"),("acceptedExcerptMetadata","priorExcerptPointersAfter")]:
 assert pointerGroups[beforeName]==receipt[afterName]
assert not os.path.lexists(pathlib.Path("/Users/m1/caches/DerivedData/pinkha-next-255b921a-source-drop-review"))
budgetRaw=base64.b64decode(byName["cold-budget-observations.jsonl"]["contentBase64"],validate=True)
samples=[json.loads(x) for x in budgetRaw.splitlines() if x];assert samples
last=samples[-1];observed=last["currentAllocatedObservation"];limit=last["diskStopBytes"]
assert last["label"]=="post-bundle-and-native-closure" and limit==2560*1024**2
assert receipt["coldFinalBudget"]==last and receipt["coldResourceHighWater"]["samples"]==len(samples)
assert all(x["diskStopBytes"] in (2048*1024**2,2560*1024**2) and x["allocationBytes"]==2560*1024**2 and x["memoryBytes"]==2048*1024**2 for x in samples)
assert all(x["currentAllocatedObservation"]["allocatedBytes"]<=x["diskStopBytes"] and x["currentAllocatedObservation"]["logicalBytes"]<=x["diskStopBytes"] and x["sumRSS"]<=x["memoryBytes"] and x["freeBytes"]>=x["requiredFreeBytes"] for x in samples)
assert receipt["coldResourceHighWater"]["maxAllocatedBytes"]==max(x["currentAllocatedObservation"]["allocatedBytes"] for x in samples)
assert receipt["coldResourceHighWater"]["maxLogicalBytes"]==max(x["currentAllocatedObservation"]["logicalBytes"] for x in samples)
assert receipt["coldResourceHighWater"]["maxRSSBytes"]==max(x["sumRSS"] for x in samples)
apps=selectedJSON["app-grammar.json"];assert apps==receipt["appGrammar"] and len(apps)==3
expectedApps=['Anytype/Sources/Pinkha/Authoring/Native/PinkhaNativeExportSnapshot.swift', 'Anytype/Sources/Pinkha/Authoring/Native/PinkhaNativeExportTextColor.swift', 'Anytype/Sources/Pinkha/Authoring/Native/PinkhaNativeImageExportCapture.swift']
assert [x["path"] for x in apps]==expectedApps and all(x["exitCode"]==0 and x["closureVerified"] for x in apps)
for row in apps:
 name=pathlib.PurePosixPath(row["path"]).stem+"-grammar.log"
 assert byName[name]["sha256"]==row["logSHA256"] and source[row["path"]]["sha256"]==row["sha256"]
logText=base64.b64decode(byName["swift-test.log"]["contentBase64"],validate=True).decode()
testFiles=[('PinkhaDOCXCalloutExportTests', 'Tests/PinkhaKitTests/Authoring/PinkhaDOCXCalloutExportTests.swift', 10)]
expectedNames=[]
for className,testPath,methodCount in testFiles:
 testRaw,_=regular(ROOT/"callout10-baseline/Modules/PinkhaKit"/testPath,1024**2)
 assert re.search(r"\bclass\s+"+className+r"\s*:\s*XCTestCase",testRaw.decode())
 names=sorted(re.findall(r"\bfunc (test\w+)\(",testRaw.decode()));assert len(names)==len(set(names))==methodCount
 expectedNames.extend(className+"."+name for name in names)
expectedNames=sorted(expectedNames);assert len(expectedNames)==len(set(expectedNames))==10
# Keep the original producer's exact strict matching. This read collects the
# known failed-record interleaving; it does not normalize the log or turn acceptance true.
observedMethods={state:[".".join(row) for row in re.findall(r"Test Case '-\[(?:\w+\.)?(PinkhaDOCXCalloutExportTests) (test\w+)\]' "+state,logText)] for state in ["started","passed","failed"]}
assert all(name in expectedNames for rows in observedMethods.values() for name in rows)
assert sorted(observedMethods["started"])==expectedNames and observedMethods["failed"]==['PinkhaDOCXCalloutExportTests.testCalloutOptInPreservesOriginalColorRangeAndUnsupportedContentGates', 'PinkhaDOCXCalloutExportTests.testCalloutsInOriginalTableCellsAndFootnotesKeepCanonicalPlacement', 'PinkhaDOCXCalloutExportTests.testEachExporterMustOptInWithoutChangingNavigationOrFootnoteValidation', 'PinkhaDOCXCalloutExportTests.testLongOriginalDocumentKeepsEveryCalloutAndOrdinaryBlockInOrder', 'PinkhaDOCXCalloutExportTests.testOriginalUnicodeLinksColorsAndOffsetsSurviveTheSeparateIconRun', 'PinkhaDOCXCalloutExportTests.testResolvedOriginalEmojiContractDoesNotInventAUnicodeEmojiValidator']
assert len(observedMethods["passed"])==len(set(observedMethods["passed"]))==3
assert set(expectedNames)-set(observedMethods["passed"])==set(['PinkhaDOCXCalloutExportTests.testCalloutOptInPreservesOriginalColorRangeAndUnsupportedContentGates', 'PinkhaDOCXCalloutExportTests.testCalloutsInOriginalTableCellsAndFootnotesKeepCanonicalPlacement', 'PinkhaDOCXCalloutExportTests.testEachExporterMustOptInWithoutChangingNavigationOrFootnoteValidation', 'PinkhaDOCXCalloutExportTests.testLongOriginalDocumentKeepsEveryCalloutAndOrdinaryBlockInOrder', 'PinkhaDOCXCalloutExportTests.testNativeImageIconIDIsExplicitlyRefusedAndNeverReplacedByAnEmoji', 'PinkhaDOCXCalloutExportTests.testOriginalUnicodeLinksColorsAndOffsetsSurviveTheSeparateIconRun', 'PinkhaDOCXCalloutExportTests.testResolvedOriginalEmojiContractDoesNotInventAUnicodeEmojiValidator']) and set(expectedNames)-set(observedMethods["passed"])-set(observedMethods["failed"])==set(['PinkhaDOCXCalloutExportTests.testNativeImageIconIDIsExplicitlyRefusedAndNeverReplacedByAnEmoji'])
assert "Executed 10 tests, with 7 failures (6 unexpected)" in logText
assert receipt["expectedMethods"]==expectedNames and receipt["startedMethods"]==observedMethods["started"] and receipt["passedMethods"]==observedMethods["passed"]
assert receipt["methodWitness"]=={name:1 for name in observedMethods["passed"]}
assert byName["swift-test.log"]["sha256"]==receipt["logSHA256"]
assert byName["binary-manifest.json"]["sha256"]==receipt["binary"]["manifestSHA256"]
assert len(selectedJSON["binary-manifest.json"])==receipt["binary"]["members"]==receipt["binary"]["regularCount"]==4
assert receipt["binary"]["sealed"]==str(P/"PinkhaKitTests.xctest")
assert pathlib.Path(receipt["binary"]["original"]).is_relative_to(P/"private-cache/scratch")
# This selected-file read binds the original binary manifest without copying or accepting full binary/cache custody.
assert receipt["coldResolution"]["exitCode"]==0 and receipt["coldResolution"]["closure"]["verified"]
assert receipt["coldResolution"]["logSHA256"]==byName["swift-resolve.log"]["sha256"]
# Recheck only the selected original direct files and their containing namespace.
# Full private-cache hashing, sparse extents, xattrs and archive custody remain pending.
for row in nodes:
 p=P/pathlib.PurePosixPath(row["relative"]);s=p.lstat()
 assert (s.st_dev,s.st_ino,stat.S_IMODE(s.st_mode),s.st_uid,s.st_gid,s.st_mtime_ns)==(row["device"],row["inode"],row["mode"],row["uid"],row["gid"],row["mtimeNs"])
 if row["type"]=="directory":assert sorted(x.name for x in p.iterdir())==row["children"]
 else:
  b,_=regular(p,16*1024**2);assert len(b)==row["bytes"] and hashlib.sha256(b).hexdigest()==row["sha256"]
assert bind(managed)==managedBinding and regular(managed,1024**2)[0]==managedRaw
document={"schema":"pinkha-callout10-baseline-cold-native-terminal-read/1","at":datetime.datetime.now(datetime.timezone.utc).isoformat(),
 "phase":str(P),"source":dispatch["source"],"dispatch":dispatch,"dispatchBinding":bind(N/"controller-callout10-baseline-cold-r1-dispatch.json"),
 "dispatchRawBase64":base64.b64encode(dispatchBytes).decode(),"currentNumericObservations":observations,
 "allCurrentNumericObservationsAbsent":True,"locks":locks,"managedLeaseBinding":managedBinding,
 "managedLeaseRawBase64":base64.b64encode(managedRaw).decode(),"managedLeaseFinished":True,
 "phaseNodes":nodes,"selectedNodeCount":len(nodes),"selectedFileCount":len(selectedNames),"selectedLogicalBytes":total,
 "fullPhaseInventoryComplete":False,"fullPrivateCacheCustodyComplete":False,
 "sourceInputsRehashed":302,"originalContractsRehashed":6,"originalColdCopyRowsRehashed":299,"originalDependencyFilesRehashed":417,
 "sourceBindings":sourceBindings,"pointerBindings":pointers,"nativeDispatched":True,"nativeWaitedCode":nativeClosure["waitedCode"],
 "grammarDispatched":True,"appGrammar":apps,"observedTestMethods":observedMethods,"expectedTestMethods":expectedNames,
 "actualTestCounts":{"observedStarted":len(observedMethods["started"]),"observedPassed":len(observedMethods["passed"]),"observedFailed":len(observedMethods["failed"]),"completionQualified":False},
 "nativeAcceptance":False,"controllerError":None,"budgetSampleCount":len(samples),"lastBudgetSample":last,
 "whichCeilingsExceeded":{"allocated":observed["allocatedBytes"]>limit,"logical":observed["logicalBytes"]>limit},
 "coldResourceHighWater":receipt["coldResourceHighWater"],"historicalAllOwnedChildrenClosed":True,
 "phaseAndOriginalsReadOnly":True,"processObservationNotSignalAuthority":True,
 "qualificationBoundary":"Complete selected original Callout10 baseline receipt/budget/full log bytes; original native exit1, exact raw strict parser10 starts/3 passes/6 intact failed names and original nativeAcceptancefalse remain unchanged. Suite reports10 tests/7 failures(6 unexpected); the warning-interleaved failed terminal record for testNativeImageIconIDIsExplicitlyRefusedAndNeverReplacedByAnEmoji awaits separate exact full-log reconciliation. No normalization in this reader. Three original App grammar exits and registered-child/controller absence, three locks,302 source/6 contracts/299 copied inputs/417 dependencies and16 pointers verified. Full phase/binary/archive/xattr/sparse custody and full App/mounted/RTL/device remain pending. No Native replay or acceptance correction."}
metadataOnly={k:v for k,v in document.items() if k not in {"phaseNodes","dispatchRawBase64","managedLeaseRawBase64"}}
assert len(json.dumps(metadataOnly,sort_keys=True).encode())<=4*1024**2,"bounded diagnostic metadata"
raw=(json.dumps(document,sort_keys=True,separators=(",",":"))+"\n").encode();assert len(raw)<=48*1024**2
compressed=gzip.compress(raw,mtime=0);assert len(compressed)<=49*1024**2
signal.alarm(0)
print(json.dumps({"schema":"pinkha-callout10-baseline-cold-native-terminal-read-transport/1","rawBytes":len(raw),"rawSHA256":hashlib.sha256(raw).hexdigest(),
 "gzipBytes":len(compressed),"gzipSHA256":hashlib.sha256(compressed).hexdigest(),"gzipBase64":base64.b64encode(compressed).decode(),
 "selectedNodes":len(nodes),"selectedFiles":len(selectedNames),"selectedLogicalBytes":total,"controllerPID":69056,
 "allCurrentNumericObservationsAbsent":True,"allThreeLocksFree":True,"nativeDispatched":True,"fullPrivateCacheCustodyComplete":False},sort_keys=True))
