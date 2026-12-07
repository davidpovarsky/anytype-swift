import pathlib,json,hashlib,os,ctypes,fcntl,datetime,shutil,stat
EXPECTED_RECEIPT_SHA256="e51c685e8537e96ceafa71de6189e42aeee296c44aa9bc3fb4f7632d6a1561a2"
assert "UNBOUND" not in EXPECTED_RECEIPT_SHA256 and len(EXPECTED_RECEIPT_SHA256)==64,"Actual native result is not bound; this source template must not run"
root=pathlib.Path("/Users/m1/builds/pinkha-next-255b921a")
phase=root/"excerpt-find-native/mac1-excerpt-find-r1-warm"
proof=phase/"independent-readback-r1"
proof.mkdir(exist_ok=False)
def load(p):return json.loads(p.read_text())
def binding(p):
 b=p.read_bytes();return {"path":str(p),"bytes":len(b),"sha256":hashlib.sha256(b).hexdigest()}
assert binding(phase/"receipt.json")["sha256"]==EXPECTED_RECEIPT_SHA256
r=load(phase/"receipt.json");c=load(phase/"managed-lease-closure.json");d=load(root/"excerpt-find-native/controller-r1-dispatch.json")
specPath=root/"excerpt-find-native/native-spec-r2-compact-admission.json"
assert hashlib.sha256(specPath.read_bytes()).hexdigest()=="6b7fcfe9d967654130bddf7722a13914581e81a17519932e41fdf2832faf290b"
spec=load(specPath)
leasePath=pathlib.Path("/Users/m1/.local/state/mac-storage/leases")/(r["storagePlan"]["job_key"]+".direct-swiftpm.json")
lease=load(leasePath)
assert r["source"]==spec["source"] and sorted(r["passedMethods"])==sorted(spec["expectedMethods"])
assert r["nativeAcceptance"] is True and r["exitCode"]==0 and len(r["passedMethods"])==10
assert len(r["appGrammar"])==2 and all(x["exitCode"]==0 and x["closureVerified"] for x in r["appGrammar"])
assert [x["path"] for x in r["appGrammar"]]==spec["grammar"]["paths"]
assert sorted(r["startedMethods"])==sorted(spec["expectedMethods"])
assert r["sourceCount"]==spec["sourceCount"]==298 and r["dependencyCount"]==417 and r["inputsUnchanged"] and r["dependencyUnchanged"] and r["configurationUnchanged"]
assert c["verified"] and len(c["children"])==3 and all(x["verified"] for x in c["children"])
assert lease["state"]=="finished" and lease["closure_state"]=="verified" and lease["pid"]==d["pid"]
assert lease["agent_id"]=="agent-30674a23edc04dc3b3771c6d255c64dd"
assert lease["conversation_id"]=="conv-255b921ab603498188a57fe1ea49dfdb"
lib=ctypes.CDLL("/usr/lib/libproc.dylib",use_errno=True)
lib.proc_listpids.argtypes=[ctypes.c_uint32,ctypes.c_uint32,ctypes.c_void_p,ctypes.c_int];lib.proc_listpids.restype=ctypes.c_int
observations=[]
launches=r["ownedLaunches"]
assert len(launches)==3 and len(c["children"])==3
for child,launch in zip(c["children"],launches):
 assert child["pid"]==launch["pid"] and child["label"]==launch["label"]
 assert child["group"]["typeinfo"]==launch["pgid"]
identities=[{"label":"controller","pid":d["pid"],"pgid":d["pgid"]}]+[
 {"label":x["label"],"pid":x["pid"],"pgid":x["pgid"]} for x in launches]
for index,identity in enumerate(identities):
 pid=identity["pid"];pgid=identity["pgid"]
 assert type(pid) is int and pid>0 and type(pgid) is int and pgid>0
 row={"identityIndex":index,"label":identity["label"],"numericPID":pid,"declaredPGID":pgid,"notSignalAuthority":True}
 for label,fn in (("pidState",lambda:os.kill(pid,0)),("groupState",lambda:os.killpg(pgid,0))):
  try:fn();row[label]="PRESENT_NUMERIC_OBSERVATION_ONLY"
  except ProcessLookupError:row[label]="ESRCH"
  except PermissionError:row[label]="EPERM"
 buf=(ctypes.c_int*1000000)();n=lib.proc_listpids(2,pgid,buf,ctypes.sizeof(buf));assert 0<=n<ctypes.sizeof(buf) and n%4==0
 row["groupMembers"]=[x for x in list(buf)[:n//4] if x>0];observations.append(row)

oldPath=pathlib.Path(spec["priorCustody"]["nativeBindings"]["receipt"]["path"]);assert binding(oldPath)==spec["priorCustody"]["nativeBindings"]["receipt"]
old=load(oldPath)
lockpaths=[root/".research-native.lock",pathlib.Path("/Users/m1/.local/state/mac-storage/locks")/r["storagePlan"]["workspace_lock_key"],pathlib.Path("/Users/m1/.local/state/mac-storage/locks")/old["storagePlan"]["workspace_lock_key"]]
locks=[]
for p in lockpaths:
 assert p.is_file()
 with p.open("r+") as f:
  fcntl.flock(f.fileno(),fcntl.LOCK_EX|fcntl.LOCK_NB);locks.append({"path":str(p),"free":True});fcntl.flock(f.fileno(),fcntl.LOCK_UN)
bm=load(phase/"binary-manifest.json")
assert len(bm)==38
verified=[]
for base in (pathlib.Path(r["binary"]["original"]),pathlib.Path(r["binary"]["sealed"])):
 assert {str(p.relative_to(base)) for p in base.rglob("*") if p.is_file() or p.is_symlink()}==set(bm)
for rel,v in bm.items():
 for base in (pathlib.Path(r["binary"]["original"]),pathlib.Path(r["binary"]["sealed"])):
  p=base/rel;st=p.lstat()
  if "sha256" in v:
   assert not p.is_symlink() and stat.S_ISREG(st.st_mode) and st.st_size==v["size"] and st.st_mode&0o777==v["mode"]
   assert hashlib.sha256(p.read_bytes()).hexdigest()==v["sha256"],str(p)
  else:assert p.is_symlink() and os.readlink(p)==v["symlink"]
 if "sha256" in v:verified.append(rel)
assert len(verified)==38
log=(phase/"swift-test.log").read_bytes();assert hashlib.sha256(log).hexdigest()==r["logSHA256"]
preparation=load(phase/"cache-reuse.json")
assert len(preparation["originalMetadata"])==4 and len(r["oldSourcePointersAfter"])==4 and preparation["originalMetadata"]==r["oldSourcePointersAfter"] and r["oldSourcePointersUnchanged"]
assert len(preparation["acceptedHeadingMetadata"])==4 and preparation["acceptedHeadingMetadata"]==r["priorHeadingPointersAfter"] and r["priorHeadingPointersUnchanged"]
assert len(preparation["acceptedStudyMetadata"])==4 and preparation["acceptedStudyMetadata"]==r["priorStudyPointersAfter"] and r["priorStudyPointersUnchanged"]
for expected in [preparation["originalMetadata"],preparation["acceptedHeadingMetadata"],preparation["acceptedStudyMetadata"]]:
 for name,value in expected.items():
  p=pathlib.Path(name)
  try:st=p.lstat()
  except FileNotFoundError:st=None
  if value is None:assert st is None,name
  else:
   assert st is not None and stat.S_ISREG(st.st_mode) and not p.is_symlink(),name
   raw=p.read_bytes();assert len(raw)==value["bytes"] and hashlib.sha256(raw).hexdigest()==value["sha256"],name
sourceContractsBefore=load(phase/"source-contracts-before.json")
sourceContractsAfter=load(phase/"source-contracts-after.json")
assert r["originalContractsUnchanged"] is True and sourceContractsBefore==sourceContractsAfter
assert len(sourceContractsAfter)==spec["originalSupplementalContracts"]["count"]==6
assert set(sourceContractsAfter)==set(spec["originalSupplementalContracts"]["bindings"])
contractsVerified=[]
for name,row in sourceContractsAfter.items():
 p=pathlib.Path(row["path"]);st=p.lstat()
 assert stat.S_ISREG(st.st_mode) and not p.is_symlink() and stat.S_IMODE(st.st_mode)==row["mode"],name
 raw=p.read_bytes()
 assert len(raw)==row["bytes"]==st.st_size and hashlib.sha256(raw).hexdigest()==row["sha256"],name
 frozen=spec["originalSupplementalContracts"]["bindings"][name]
 assert row["path"]==frozen["path"] and row["bytes"]==frozen["bytes"] and row["sha256"]==frozen["sha256"],name
 assert hashlib.sha1(b"blob "+str(len(raw)).encode()+b"\0"+raw).hexdigest()==frozen["gitBlob"],name
 contractsVerified.append({"name":name,**row,"gitBlob":frozen["gitBlob"],"currentRegularTypeBytesAndModeVerified":True})
priorPhases=[]
for phaseBinding in spec["priorTopicPhases"]:
 entries={}
 for key in ["packet","receipt","closure"]:
  expected=phaseBinding[key];p=pathlib.Path(expected["path"])
  assert p.stat().st_size==expected["bytes"]
  digest=hashlib.sha256()
  with p.open("rb") as f:
   for chunk in iter(lambda:f.read(1024*1024),b""):digest.update(chunk)
  assert digest.hexdigest()==expected["sha256"]
  entries[key]=expected
 priorPhases.append({"label":phaseBinding["label"],"bindings":entries})
out={"schema":"pinkha-excerpt-find-independent-readback/1","at":datetime.datetime.now(datetime.timezone.utc).isoformat(),"source":r["source"],"receipt":binding(phase/"receipt.json"),"log":binding(phase/"swift-test.log"),"binaryManifest":binding(phase/"binary-manifest.json"),"managedClosure":binding(phase/"managed-lease-closure.json"),"managedLease":binding(leasePath),"controllerDispatch":binding(root/"excerpt-find-native/controller-r1-dispatch.json"),"finitePhaseClosed":True,"historicalAllThreeChildrenVerified":c,"currentNumericObservations":observations,"currentNumericObservationsAuthorizeNoSignal":True,"locks":locks,"sealedAndLiveBinaryFiles":len(verified),"sourceCount":r["sourceCount"],"dependencyCount":r["dependencyCount"],"nativeMethods":r["passedMethods"],"appGrammar":[{"path":x["path"],"exitCode":x["exitCode"],"closureVerified":x["closureVerified"]} for x in r["appGrammar"]],"nativeStarted":r["started"],"nativeEnded":r["ended"],"managedLeaseFinished":lease["finished"],"oldPointerGuardCount":12,"originalContracts":contractsVerified,"originalContractCount":len(contractsVerified),"rawOutcome":"Core10 PASS and App2 syntax parse PASS only; full App typecheck/mounted excerpt-find/modal/original-reader/window/device and instantaneous external locale delivery remain NOT_RUN","freeBytes":shutil.disk_usage(root).free}
out["priorTopicPhasesPreserved"]=priorPhases
out["allCurrentNumericObservationsAbsent"]=all(x["pidState"]==x["groupState"]=="ESRCH" and not x["groupMembers"] for x in observations)
out["spec"]=binding(specPath)
out["nativeRunner"]=binding(root/"excerpt-find-native/run-excerpt-find10-mac1-r1.py")
assert out["nativeRunner"]["sha256"]=="ca7b322f851b7f1f819907d19a7509c0ee1e8265bca9b34c7dea5e304776a5b5"
p=proof/"receipt.json";raw=(json.dumps(out,indent=2,sort_keys=True)+"\n").encode()
with p.open("xb") as f:f.write(raw)
print(json.dumps({"proof":out,"path":str(p),"bytes":len(raw),"sha256":hashlib.sha256(raw).hexdigest()}))
