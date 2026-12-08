import pathlib,json,hashlib,stat,os,datetime,signal,time,socket,ctypes,fcntl,base64,gzip
assert socket.gethostname()=="109bcd84-6a7a-475f-9c53-0cf427912d04"
START=time.monotonic()
def interrupted(sig,frame):raise TimeoutError("Bounded cold preflight refusal read")
signal.signal(signal.SIGALRM,interrupted);signal.alarm(90)
ROOT=pathlib.Path("/Users/m1/builds/pinkha-next-255b921a")
N=ROOT/"heading-destination-native";P=N/"mac1-heading-destination-cold-r2"
def regular(p,limit=32*1024**2):
 s=p.lstat();assert stat.S_ISREG(s.st_mode) and not p.is_symlink() and s.st_size<=limit,str(p)
 b=p.read_bytes();a=p.lstat()
 assert (s.st_dev,s.st_ino,s.st_mode,s.st_uid,s.st_gid,s.st_size,s.st_mtime_ns)==(a.st_dev,a.st_ino,a.st_mode,a.st_uid,a.st_gid,a.st_size,a.st_mtime_ns)
 assert len(b)==s.st_size
 return b,s
def bind(p):
 b,s=regular(p);return {"path":str(p),"bytes":len(b),"sha256":hashlib.sha256(b).hexdigest(),"mode":stat.S_IMODE(s.st_mode),"uid":s.st_uid,"gid":s.st_gid,"device":s.st_dev,"inode":s.st_ino,"mtimeNs":s.st_mtime_ns}
import re
for name,sha in [("run-heading-destination10-mac1-cold-r2.py","0f08493b13da56655b5d5b8773c37c9e060e88fa8aad6d070dc1e43f3b81b161"),("native-spec-cold-r2.json","6b93ebfcd67f67f406d9c8e20f673924208f70df14eba11fe80d5269378a6ecc")]:
 assert bind(N/name)["sha256"]==sha
dispatchBytes,_=regular(N/"controller-cold-r2-dispatch.json",16384);dispatch=json.loads(dispatchBytes)
assert dispatch["pid"]==dispatch["pgid"]==60101 and dispatch["source"]=="d4712b7042d0928f902e1b06a5cf114c685291bd"
assert dispatch["runnerSHA256"]=="0f08493b13da56655b5d5b8773c37c9e060e88fa8aad6d070dc1e43f3b81b161" and dispatch["specSHA256"]=="6b93ebfcd67f67f406d9c8e20f673924208f70df14eba11fe80d5269378a6ecc"
assert dispatch["rootReviewSHA256"]=="3b74a295f9d23bd31b17bcd9ada00979bb963d605fea466cc7dc225091a7e371"
ps=P.lstat();assert stat.S_ISDIR(ps.st_mode) and not P.is_symlink() and ps.st_uid==os.geteuid()
directChildren=sorted(x.name for x in P.iterdir())
selectedNames=["receipt.json","controller-error.json","managed-lease-closure.json","cold-budget-observations.jsonl",
 "swift-test.log","swift-resolve.log","progress.jsonl","source-before.json","source-contracts-before.json",
 "cold-original-package-before.json","before-native-cold-dependency.json","dependency-before.json",
 "prior-fc4-dependency-manifest.json","app-grammar.json","cold-preparation.json",".heading-cold-owner.json","pid.json",
 "PinkhaNativeHeadingDestination-grammar.log","PinkhaNativeHeadingDestinationTests-grammar.log","PinkhaAuthoringSidebar-grammar.log",
 "prior-source-freeze.json"]
assert len(selectedNames)==len(set(selectedNames))==21 and set(selectedNames)<=set(directChildren)
nodes=[{"relative":".","mode":stat.S_IMODE(ps.st_mode),"uid":ps.st_uid,"gid":ps.st_gid,"device":ps.st_dev,"inode":ps.st_ino,
 "mtimeNs":ps.st_mtime_ns,"type":"directory","children":directChildren}]
total=0
for name in selectedNames:
 assert time.monotonic()-START<85
 p=P/name;b,s=regular(p,16*1024**2);total+=len(b);assert total<=32*1024**2,"selected metadata/log bytes, not full phase size"
 nodes.append({"relative":name,"mode":stat.S_IMODE(s.st_mode),"uid":s.st_uid,"gid":s.st_gid,"device":s.st_dev,"inode":s.st_ino,
  "mtimeNs":s.st_mtime_ns,"type":"file","bytes":len(b),"sha256":hashlib.sha256(b).hexdigest(),"contentBase64":base64.b64encode(b).decode()})
byName={x["relative"]:x for x in nodes};assert len(byName)==len(nodes)==22
selectedJSON={}
for name in selectedNames:
 if name.endswith(".json"):
  selectedJSON[name]=json.loads(base64.b64decode(byName[name]["contentBase64"],validate=True))
error=selectedJSON["controller-error.json"];receipt=selectedJSON["receipt.json"];managedClosure=selectedJSON["managed-lease-closure.json"]
assert error["source"]==receipt["source"]==dispatch["source"]
assert error["attempt"]==receipt["attempt"]=="mac1-heading-destination-cold-r2"
assert error["nativeDispatched"] is True and receipt["nativeDispatched"] is True
assert error["controllerError"]["type"]=="AssertionError" and error["controllerError"]["message"]=="cold disk observation ceiling"
assert "line 1399" in error["controllerError"]["traceback"] and "line 1163" in error["controllerError"]["traceback"]
assert receipt["controllerError"]==error["controllerError"]
assert receipt["managedLeaseClosure"]==managedClosure and managedClosure["verified"] is True
launches=receipt["ownedLaunches"];assert 1<=len(launches)<=256
assert launches==error["ownedLaunches"] and all(isinstance(x["pid"],int) and x["pid"]>1 and x["pgid"]==x["pid"] for x in launches)
assert len({x["pid"] for x in launches})==len(launches)
closureRows=managedClosure["children"]
assert len(closureRows)==len(launches) and {x["pid"] for x in closureRows}=={x["pid"] for x in launches}
assert all(x["verified"] and x["waitedCode"] is not None and not x["group"]["pids"] and all(c["closed"] for c in x["checks"]) for x in closureRows)
nativeLaunches=[x for x in launches if x["label"]=="Original full PinkhaKit Core10"];assert len(nativeLaunches)==1
assert nativeLaunches[0]["pid"]==receipt["pid"]==selectedJSON["pid.json"]["pid"]
nativeClosure=next(x for x in closureRows if x["pid"]==receipt["pid"])
assert receipt["nativeImmediateClosure"]["pid"]==receipt["pid"] and receipt["nativeImmediateClosure"]["verified"] is True
plan=receipt["storagePlan"];assert plan==error["storagePlan"]
key=plan["job_key"];wk=plan["workspace_lock_key"]
assert pathlib.PurePosixPath(key).name==key and pathlib.PurePosixPath(wk).name==wk and plan["workspace"]==str(ROOT/"heading-destination")
managed=pathlib.Path("/Users/m1/.local/state/mac-storage/leases")/(key+".direct-swiftpm.json")
managedRaw,_=regular(managed,1024**2);managedValue=json.loads(managedRaw);managedBinding=bind(managed)
assert managedValue["pid"]==60101 and managedValue["state"]=="finished" and managedValue["closure_state"]=="verified"
assert managedValue["workspace"]==str(ROOT/"heading-destination") and managedValue["owned_children"]==launches
owner=selectedJSON[".heading-cold-owner.json"]
assert owner["schema"]=="pinkha-heading-original-cold-owner/1" and owner["phase"]==str(P) and owner["source"]==dispatch["source"]
assert owner["agent_id"]=="agent-30674a23edc04dc3b3771c6d255c64dd" and owner["grantSHA256"]==dispatch["rootReviewSHA256"] and owner["cacheReuse"] is False
lib=ctypes.CDLL("/usr/lib/libproc.dylib",use_errno=True);lib.proc_listpids.argtypes=[ctypes.c_uint32,ctypes.c_uint32,ctypes.c_void_p,ctypes.c_int];lib.proc_listpids.restype=ctypes.c_int
buf=(ctypes.c_int*1000000)();observations=[]
for pid in [60101]+[x["pid"] for x in launches]:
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
assert byName["prior-source-freeze.json"]["bytes"]==190731 and byName["prior-source-freeze.json"]["sha256"]=="3b017810e1c239ba809f02fbb2ac38052d14d9deecc863618609682282c871eb"
source=selectedJSON["source-before.json"];assert len(source)==301 and source==freeze["sourceManifest"]
sourceBindings={}
for rel,row in source.items():
 parts=pathlib.PurePosixPath(rel);assert not parts.is_absolute() and ".." not in parts.parts
 p=ROOT/"heading-destination"/parts;b,s=regular(p,8*1024**2)
 assert len(b)==row["size"] and hashlib.sha256(b).hexdigest()==row["sha256"]
 sourceBindings[rel]={"size":len(b),"sha256":hashlib.sha256(b).hexdigest(),"mode":stat.S_IMODE(s.st_mode)}
contracts=selectedJSON["source-contracts-before.json"];assert len(contracts)==len(freeze["originalContracts"])==13 and set(contracts)==set(freeze["originalContracts"])
for name,row in contracts.items():
 expected=freeze["originalContracts"][name];p=pathlib.Path(row["path"]);assert p.is_absolute() and ".." not in p.parts
 b,s=regular(p,8*1024**2)
 assert row["path"]==expected["path"] and len(b)==row["bytes"]==expected["bytes"]
 assert hashlib.sha256(b).hexdigest()==row["sha256"]==expected["sha256"] and stat.S_IMODE(s.st_mode)==row["mode"]
 assert hashlib.sha1(b"blob "+str(len(b)).encode()+b"\0"+b).hexdigest()==expected["gitBlob"]
copyRows=selectedJSON["cold-original-package-before.json"]
assert len(copyRows)==298 and set(copyRows)=={n for n in source if n.startswith("Modules/PinkhaKit/")}
for rel,row in copyRows.items():
 p=P/"original-package/PinkhaKit"/pathlib.PurePosixPath(rel).relative_to("Modules/PinkhaKit");b,s=regular(p,8*1024**2)
 assert len(b)==row["size"]==source[rel]["size"] and hashlib.sha256(b).hexdigest()==row["sha256"]==source[rel]["sha256"]
 assert stat.S_IMODE(s.st_mode)==row["mode"] and hashlib.sha1(b"blob "+str(len(b)).encode()+b"\0"+b).hexdigest()==row["gitBlob"]
dependency=selectedJSON["before-native-cold-dependency.json"];dep=pathlib.Path(dependency["path"])
assert dep==pathlib.Path(receipt["coldActualDependencyPath"]) and dep.parent==P/"private-cache/scratch/checkouts"
assert dep.resolve()==dep and dependency["head"]=="fc4b0aca347e6ad9f9172231b3f06d0fba184fea"
depRows=selectedJSON["dependency-before.json"]
assert len(depRows)==len(dependency["files"])==417 and depRows==selectedJSON["prior-fc4-dependency-manifest.json"]
kitRaw,_=regular(N/"cold-r2-control-inputs/original-fc4-git-inputs.json",1024**2)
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
assert not os.path.lexists(pathlib.Path("/Users/m1/caches/DerivedData/pinkha-next-255b921a-source-drop-review"))
budgetRaw=base64.b64decode(byName["cold-budget-observations.jsonl"]["contentBase64"],validate=True)
samples=[json.loads(x) for x in budgetRaw.splitlines() if x];assert samples
last=samples[-1];observed=last["currentAllocatedObservation"];limit=last["diskStopBytes"]
assert last["label"]=="original-cold-native10" and limit==2048*1024**2
assert observed["allocatedBytes"]>limit or observed["logicalBytes"]>limit
assert receipt["coldResourceHighWater"]["samples"]==len(samples)
apps=selectedJSON["app-grammar.json"];assert apps==receipt["appGrammar"] and len(apps)==3
expectedApps=["Anytype/Sources/Pinkha/Authoring/Navigation/PinkhaNativeHeadingDestination.swift","AnytypeTests/Pinkha/Authoring/PinkhaNativeHeadingDestinationTests.swift","Anytype/Sources/Pinkha/Authoring/Navigation/PinkhaAuthoringSidebar.swift"]
assert [x["path"] for x in apps]==expectedApps and all(x["exitCode"]==0 and x["closureVerified"] for x in apps)
for row in apps:
 name=pathlib.PurePosixPath(row["path"]).stem+"-grammar.log"
 assert byName[name]["sha256"]==row["logSHA256"] and source[row["path"]]["sha256"]==row["sha256"]
logText=base64.b64decode(byName["swift-test.log"]["contentBase64"],validate=True).decode()
testRaw,_=regular(ROOT/"heading-destination/Modules/PinkhaKit/Tests/PinkhaKitTests/Authoring/PinkhaHeadingDestinationIntentTests.swift",1024**2)
expectedNames=sorted(re.findall(r"\bfunc (test\w+)\(",testRaw.decode()));assert len(expectedNames)==len(set(expectedNames))==10
observedMethods={state:re.findall(r"Test Case '-\[(?:\w+\.)?PinkhaHeadingDestinationIntentTests (test\w+)\]' "+state,logText) for state in ["started","passed","failed"]}
assert all(name in expectedNames for rows in observedMethods.values() for name in rows)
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

# Observe the exact historical controls without treating their pre-Native mtimes as current truth.
stagePath=ROOT/"heading-destination-preclaim/cold-controller-stage-r2.json"
stageRaw,stageStat=regular(stagePath,4*1024**2)
assert len(stageRaw)==1495720 and hashlib.sha256(stageRaw).hexdigest()=="a39c545bac9e6795586d92b2ce1551dbff928b45280b841951259b73a92a979b"
stageValue=json.loads(stageRaw)
historical=stageValue["existingNativeControlNodesAfter"]
assert historical==stageValue["existingNativeControlNodesBefore"] and len(historical)==112
assert len(stageValue["stagedControls"])==21
currentControls=[]
for name,row in sorted(stageValue["stagedControls"].items()):
 rel=pathlib.PurePosixPath(name);assert not rel.is_absolute() and ".." not in rel.parts
 p=N/rel;b,s=regular(p,16*1024**2)
 assert str(p)==row["path"] and len(b)==row["bytes"] and hashlib.sha256(b).hexdigest()==row["sha256"]
 assert (s.st_dev,s.st_ino,s.st_mtime_ns,stat.S_IMODE(s.st_mode))==(row["device"],row["inode"],row["mtimeNs"],row["mode"])
 assert hashlib.sha1(b"blob "+str(len(b)).encode()+b"\0"+b).hexdigest()==row["gitBlob"]
 currentControls.append({"name":name,"binding":bind(p),"gitBlob":row["gitBlob"]})
historicalRows=[];historicalReadBytes=0
for name,expected in sorted(historical.items()):
 assert time.monotonic()-START<85
 rel=pathlib.PurePosixPath(name);assert not rel.is_absolute() and ".." not in rel.parts
 p=N/rel
 try:s=p.lstat()
 except FileNotFoundError:
  historicalRows.append({"relative":name,"path":str(p),"expected":expected,"current":None,"differences":["absent"]});continue
 actual={"mode":stat.S_IMODE(s.st_mode),"uid":s.st_uid,"gid":s.st_gid,"device":s.st_dev,"inode":s.st_ino,
         "mtimeNs":s.st_mtime_ns,"ctimeNs":s.st_ctime_ns,"size":s.st_size,"blocks512":s.st_blocks,"nlink":s.st_nlink}
 if stat.S_ISREG(s.st_mode):
  actual["type"]="file";assert p.resolve()==p and s.st_uid==501
  b,a=regular(p,32*1024**2);historicalReadBytes+=len(b);assert historicalReadBytes<=32*1024**2
  actual.update(bytes=len(b),sha256=hashlib.sha256(b).hexdigest())
 elif stat.S_ISDIR(s.st_mode):
  actual["type"]="directory";assert p.resolve()==p and s.st_uid==501
  names=sorted(x.name for x in p.iterdir());assert len(names)<=4096;actual["children"]=names
 elif stat.S_ISLNK(s.st_mode):
  actual.update(type="symlink",target=os.readlink(p))
 else:actual["type"]="unsupported"
 a=p.lstat()
 assert (s.st_dev,s.st_ino,s.st_mode,s.st_uid,s.st_gid,s.st_size,s.st_mtime_ns,s.st_ctime_ns,s.st_blocks)==(a.st_dev,a.st_ino,a.st_mode,a.st_uid,a.st_gid,a.st_size,a.st_mtime_ns,a.st_ctime_ns,a.st_blocks)
 differences=[key for key,value in expected.items() if actual.get(key)!=value]
 historicalRows.append({"relative":name,"path":str(p),"expected":expected,"current":actual,"differences":differences})
assert len(historicalRows)==112
assert regular(stagePath,4*1024**2)[0]==stageRaw
custodyAbsence=[]
for q in [ROOT/"heading-destination-cold-r2-custody-r1",pathlib.Path("/Users/m1/.local/state/mac-storage/leases/pinkha-heading-destination-cold-r2-full-custody-r1.json")]:
 assert not os.path.lexists(q)
 custodyAbsence.append({"path":str(q),"lstatAbsent":True})
historicalComparison={"stageBinding":bind(stagePath),"nodes":112,"rows":historicalRows,
 "changed":[x["relative"] for x in historicalRows if x["differences"]],"regularBytesRead":historicalReadBytes,
 "stagedControlFiles":currentControls,"custodyOutputAndLeaseAbsent":custodyAbsence,
 "originalCustodySourceSHA256":"84db459374286af2f033617da08fba22104ead2f99b6c9183d7e3d2a83712afd",
 "originalCustodyJob":"job_b54f0715df93","originalCustodyFailurePredicate":"line325: st.st_mtime_ns==row['mtimeNs']",
 "historicalCustodyPID":None,"historicalCustodyPIDReason":"Not emitted before the original prewrite assertion",
 "originalCustodyCurrentNumericClosureClaimed":False,"sourceOrMetadataWritten":False}

document={"schema":"pinkha-heading-custody-initial-refusal-metadata/1","at":datetime.datetime.now(datetime.timezone.utc).isoformat(),
 "readerPID":os.getpid(),"readerPGID":os.getpgrp(),"historicalControlComparison":historicalComparison,
 "phase":str(P),"source":dispatch["source"],"dispatch":dispatch,"dispatchBinding":bind(N/"controller-cold-r2-dispatch.json"),
 "dispatchRawBase64":base64.b64encode(dispatchBytes).decode(),"currentNumericObservations":observations,
 "allCurrentNumericObservationsAbsent":True,"locks":locks,"managedLeaseBinding":managedBinding,
 "managedLeaseRawBase64":base64.b64encode(managedRaw).decode(),"managedLeaseFinished":True,
 "phaseNodes":nodes,"selectedNodeCount":len(nodes),"selectedFileCount":len(selectedNames),"selectedLogicalBytes":total,
 "fullPhaseInventoryComplete":False,"fullPrivateCacheCustodyComplete":False,
 "sourceInputsRehashed":301,"originalContractsRehashed":13,"originalColdCopyRowsRehashed":298,"originalDependencyFilesRehashed":417,
 "sourceBindings":sourceBindings,"pointerBindings":pointers,"nativeDispatched":True,"nativeWaitedCode":nativeClosure["waitedCode"],
 "grammarDispatched":True,"appGrammar":apps,"observedTestMethods":observedMethods,"expectedTestMethods":expectedNames,
 "actualTestCounts":{"observedStarted":len(observedMethods["started"]),"observedPassed":len(observedMethods["passed"]),"observedFailed":len(observedMethods["failed"]),"completionQualified":False},
 "nativeAcceptance":False,"controllerError":error["controllerError"],"budgetSampleCount":len(samples),"lastBudgetSample":last,
 "whichCeilingsExceeded":{"allocated":observed["allocatedBytes"]>limit,"logical":observed["logicalBytes"]>limit},
 "coldResourceHighWater":receipt["coldResourceHighWater"],"historicalAllOwnedChildrenClosed":True,
 "phaseAndOriginalsReadOnly":True,"processObservationNotSignalAuthority":True,
 "qualificationBoundary":"Complete selected actual original receipt/error/budget/log bytes; actual registered children and controller numeric absence, three locks,301 source/13 contracts/298 copied original inputs/417 dependency files and16 pointers. Full phase/archive/xattr/sparse custody remains pending; no native or App acceptance."}
metadataOnly={k:v for k,v in document.items() if k not in {"phaseNodes","dispatchRawBase64","managedLeaseRawBase64"}}
assert len(json.dumps(metadataOnly,sort_keys=True).encode())<=4*1024**2,"bounded diagnostic metadata"
raw=(json.dumps(document,sort_keys=True,separators=(",",":"))+"\n").encode();assert len(raw)<=48*1024**2
compressed=gzip.compress(raw,mtime=0);assert len(compressed)<=49*1024**2
signal.alarm(0)
print(json.dumps({"schema":"pinkha-heading-custody-initial-refusal-metadata-transport/1","rawBytes":len(raw),"rawSHA256":hashlib.sha256(raw).hexdigest(),
 "gzipBytes":len(compressed),"gzipSHA256":hashlib.sha256(compressed).hexdigest(),"gzipBase64":base64.b64encode(compressed).decode(),
 "selectedNodes":len(nodes),"selectedFiles":len(selectedNames),"selectedLogicalBytes":total,"controllerPID":60101,
 "allCurrentNumericObservationsAbsent":True,"allThreeLocksFree":True,"nativeDispatched":True,"fullPrivateCacheCustodyComplete":False},sort_keys=True))
