import pathlib,json,hashlib,os,ctypes,fcntl,datetime,stat,tarfile
root=pathlib.Path("/Users/m1/builds/pinkha-next-255b921a");native=root/"source-study-native"
def sha(p):
 h=hashlib.sha256()
 with p.open("rb") as f:
  for chunk in iter(lambda:f.read(1024*1024),b""):h.update(chunk)
 return h.hexdigest()
def bind(p):return {"path":str(p),"bytes":p.stat().st_size,"sha256":sha(p)}
receipt=native/"success-seal-r1-controller.json"
assert sha(receipt)=="830d83f9c967f83ae9ff257caa1ff6d6abcd64c6100ce6bd9176acb5817e8d84"
r=json.loads(receipt.read_bytes())
assert r["status"]=="SEALED" and r["custodyCompleted"] and r["allOwnedChildrenClosed"]
assert r["sourceInputs"]==295 and r["dependencyInputs"]==417 and r["supplementalInputs"]==6
assert r["allOriginalInputsUnchanged"] and r["allMembersReadBack"] and r["allSourceAndDependencyReverified"]
assert r["nativeDispatched"] is False and r["cacheMutated"] is False and not r.get("lockCleanupErrors")
assert r["controllerPID"]==r["controllerPGID"]==int("67483")
leasePath=pathlib.Path(r["custodyLease"]["path"])
assert sha(leasePath)=="8e8f5e222bd7a45b3a29fa1ff021660e1df45b28546e4dcdd1a41a7df25f86e5"
lease=json.loads(leasePath.read_bytes())
assert lease["state"]=="finished" and lease["closure_state"]=="verified"
assert lease["pid"]==r["controllerPID"] and lease["pgid"]==r["controllerPGID"]
assert lease["agent_id"]=="agent-30674a23edc04dc3b3771c6d255c64dd" and lease["conversation_id"]=="conv-255b921ab603498188a57fe1ea49dfdb"
assert len(r["steps"])==7
for x in r["steps"]:
 assert x["closure"]["verified"] and x["closure"]["reaped"] and x["closure"]["pidState"]==x["closure"]["groupState"]=="ESRCH"
identities=[{"label":"sealer-controller","pid":r["controllerPID"],"pgid":r["controllerPGID"]}]+[{"label":"sealer-query-"+str(i),"pid":x["pid"],"pgid":x["pgid"]} for i,x in enumerate(r["steps"])]
lib=ctypes.CDLL("/usr/lib/libproc.dylib",use_errno=True)
lib.proc_listpids.argtypes=[ctypes.c_uint32,ctypes.c_uint32,ctypes.c_void_p,ctypes.c_int];lib.proc_listpids.restype=ctypes.c_int
observations=[]
for x in identities:
 row=dict(x);row["notSignalAuthority"]=True
 for key,fn,n in [("pidState",os.kill,x["pid"]),("groupState",os.killpg,x["pgid"])]:
  try:fn(n,0);row[key]="PRESENT_NUMERIC_OBSERVATION_ONLY"
  except ProcessLookupError:row[key]="ESRCH"
  except PermissionError:row[key]="EPERM"
 buf=(ctypes.c_int*1000000)();n=lib.proc_listpids(2,x["pgid"],buf,ctypes.sizeof(buf));assert 0<=n<ctypes.sizeof(buf) and n%4==0
 row["groupMembers"]=[v for v in list(buf)[:n//4] if v>0];observations.append(row)
packet=pathlib.Path(r["packet"]["path"])
assert bind(packet)=={k:r["packet"][k] for k in ("path","bytes","sha256")}
assert packet.stat().st_size==int("79987169") and sha(packet)=="6b9e9403e437713f2112ef44455bcd09fed4e642a0a48d8274353a5c43a02253"
prefix="source-study-22302a3-evidence-r1/"
meta=native/"source-study-22302a3-evidence-r1-metadata"
manifestRaw=(meta/"manifest.json").read_bytes()
assert hashlib.sha256(manifestRaw).hexdigest()=="7cc0b719108a7c214725c199e2bb0c9828a0d91ad02ecf646ded66b83fa6ffd8"
manifest=json.loads(manifestRaw);assert manifest["schema"]=="pinkha-evidence-files/1" and len(manifest["files"])==int("1155")
for target in ("source-git-bindings.json","dependency-git-bindings.json","supplemental-git-bindings.json","custody.json","verification-inputs.json"):
 p=meta/target;v=manifest["files"][target]
 assert not p.is_symlink() and stat.S_ISREG(p.lstat().st_mode) and p.stat().st_size==v["size"] and sha(p)==v["sha256"]
source=json.loads((meta/"source-git-bindings.json").read_bytes());dependency=json.loads((meta/"dependency-git-bindings.json").read_bytes());supplement=json.loads((meta/"supplemental-git-bindings.json").read_bytes())
assert len(source)==295 and len(dependency)==417 and len(supplement)==6
inputs=json.loads((meta/"verification-inputs.json").read_bytes())
assert inputs["source"]["count"]==295 and inputs["dependency"]["count"]==417 and inputs["originalContracts"]["count"]==6 and inputs["native"]["binaryFiles"]==38 and inputs["oldPointers"]["count"]==8
fixtureLinks={name:value for name,value in manifest["files"].items() if name.startswith("gcp-provenance/native-r2-pointer-types/pointer-refusal-fixtures/") and "symlink" in value}
assert len(fixtureLinks)==8
fixtureLinkObservations=[]
for name,value in sorted(fixtureLinks.items()):
 p=meta/name;st=p.lstat();literal=os.readlink(p)
 assert stat.S_ISLNK(st.st_mode) and literal==value["symlink"] and stat.S_IMODE(st.st_mode)==value["mode"]==0o777
 assert hashlib.sha256(literal.encode()).hexdigest()==value["sha256"]
 fixtureLinkObservations.append({"member":name,"literal":literal,"mode":stat.S_IMODE(st.st_mode),"sha256":value["sha256"],"originalModePreserved":True})
nativeClosure=native/"mac1-source-study-r1-warm/independent-readback-r1/receipt.json"
assert sha(nativeClosure)=="0f9d6be68313d11250ddc0959678ea8ade79a0e03fd38efe25eeb2738e05ce82"
prior=json.loads(nativeClosure.read_bytes());locks=[]
for entry in prior["locks"]:
 p=pathlib.Path(entry["path"])
 with p.open("r+") as f:
  fcntl.flock(f.fileno(),fcntl.LOCK_EX|fcntl.LOCK_NB);locks.append({"path":str(p),"free":True});fcntl.flock(f.fileno(),fcntl.LOCK_UN)
assert len(locks)==3
out={"schema":"pinkha-source-study-success-seal-independent-closure/1","at":datetime.datetime.now(datetime.timezone.utc).isoformat(),"nativeSource":r["source"],"sealerReceipt":bind(receipt),"custodyLease":bind(leasePath),"custodyLeaseFinished":lease["finished"],"custodyLeaseState":lease["state"],"custodyLeaseClosureState":lease["closure_state"],"sealerFinitePhaseClosed":True,"historicalSealerChildren":[{"pid":x["pid"],"pgid":x["pgid"],"closure":x["closure"]} for x in r["steps"]],"currentNumericObservations":observations,"currentNumericObservationsAuthorizeNoSignal":True,"allCurrentNumericObservationsAbsent":all(x["pidState"]==x["groupState"]=="ESRCH" and not x["groupMembers"] for x in observations),"locks":locks,"packet":r["packet"],"manifest":bind(meta/"manifest.json"),"sourceInputs":295,"dependencyInputs":417,"supplementalInputs":6,"sealedNativeFiles":38,"nativeMethods":prior["nativeMethods"],"nativeClosure":bind(nativeClosure),"nativeOutcome":"Core10 PASS and App3 grammar PASS; full App runtime/typecheck/mounted study/modal/original reader/device NOT_RUN","custodyAllocatedBytes":r["custodyAllocatedBytes"],"custodyBudgetBytes":209715200,"sourceAndCacheMutated":False,"metadataFixtureSymlinks":fixtureLinkObservations,"verificationInputs":inputs,"verificationInputsFile":bind(meta/"verification-inputs.json"),"supplementalMap":supplement,"custodyFile":bind(meta/"custody.json")}
assert out["custodyAllocatedBytes"]<out["custodyBudgetBytes"]
p=native/"success-seal-r1-independent-closure.json";raw=(json.dumps(out,sort_keys=True,indent=2)+"\n").encode()
with p.open("xb") as f:f.write(raw)
print(json.dumps({"proof":out,"path":str(p),"bytes":len(raw),"sha256":hashlib.sha256(raw).hexdigest()}))
