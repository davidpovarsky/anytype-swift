import json,pathlib,hashlib,ast,base64,datetime
B=pathlib.Path("/mnt/development/projects/evidence/pinkha-next-255b921a");T=B/"task-stream-completion-preclaim";N=T/"native-controller-r8-private-work4";O=T/"native-outer-r7-private-work4"
def hashed(p):
 b=p.read_bytes();return {"path":str(p),"bytes":len(b),"sha256":hashlib.sha256(b).hexdigest()}
def exact(meta):
 p=pathlib.Path(meta["path"]);b=p.read_bytes();assert len(b)==meta["bytes"] and hashlib.sha256(b).hexdigest()==meta["sha256"];return b.decode()
def inverse(child,ops):
 value=child
 for op in reversed(ops):
  assert value.count(op["new"])==1,(op["new"][:70],value.count(op["new"]))
  value=value.replace(op["new"],op["old"],1)
 return value
def funcs(txt):
 lines=txt.splitlines(keepends=True);return {n.name:"".join(lines[n.lineno-1:n.end_lineno]) for n in ast.parse(txt).body if isinstance(n,(ast.FunctionDef,ast.AsyncFunctionDef))}
inv=json.loads((N/"controller-inverse.json").read_bytes());child=exact(inv["child"]);parent=exact(inv["functionalParent"]);executed=exact(inv["originalExecutedParent"]);assert inverse(child,inv["replacements"])==parent
fi=inv["functionalParentInverse"];assert inverse(parent,fi["replacements"])==executed
cf,pf,ef=funcs(child),funcs(parent),funcs(executed);changed=[k for k in ef if cf[k]!=ef[k]];added=sorted(set(cf)-set(ef));assert changed==["dependency_snapshot","protected_failure_snapshot","validate_controls"] and added==["protected_resolve_failure_snapshot"]
assert cf["dependency_snapshot"]==pf["dependency_snapshot"]
si=json.loads((N/"spec-inverse.json").read_bytes());sp=exact(si["parent"]);sc=exact(si["child"]);assert sp==si["parent"]["raw"] and sc==si["child"]["raw"]
p,c=json.loads(sp),json.loads(sc);changedkeys=[k for k in dict.fromkeys([*p,*c]) if p.get(k)!=c.get(k)];assert changedkeys==si["changedFields"];assert len(c["inputs"])==32 and c["inputs"][:31]==p["inputs"]
freeze=json.loads((N/"input-freeze.json").read_bytes());assert len(freeze["inputs"])==32;frozen=[]
for row,want in zip(freeze["inputs"],c["inputs"]):
 assert all(row[k]==v for k,v in want.items());got=hashed(pathlib.Path(row["localPath"]));assert got["bytes"]==row["bytes"] and got["sha256"]==row["sha256"];frozen.append(got)
assert sum(r["bytes"] for r in frozen)==438240
outer=json.loads((O/"complete-inverse.json").read_bytes());oproofs=[]
for row in outer["proofs"]:
 pb=pathlib.Path(row["parentPath"]).read_bytes();cb=pathlib.Path(row["childPath"]).read_bytes();assert len(pb)==row["parentBytes"] and hashlib.sha256(pb).hexdigest()==row["parentSHA256"];assert len(cb)==row["childBytes"] and hashlib.sha256(cb).hexdigest()==row["childSHA256"]
 assert inverse(cb.decode(),outer["operations"][row["name"]])==pb.decode()
 f0,f1=funcs(pb.decode()),funcs(cb.decode());assert set(f0)==set(f1) and all(f0[k]==f1[k] for k in f0)
 assert len(f0)==row["unchangedTopLevelDefinitions"];oproofs.append({"file":row["name"],"fullInverseExact":True,"functionCount":len(f0),"bytes":len(cb),"sha256":hashlib.sha256(cb).hexdigest()})
payloadraw=(O/"prospective-control-payload.template.json").read_bytes();assert hashlib.sha256(payloadraw).hexdigest()=="42c2185a93848116872f9cc6a25a22f1dcc71258a2b9e20cdf17b025af1134bb"
payload=json.loads(payloadraw);assert len(payload["files"])==36;payloadchecks=[]
for name,row in payload["files"].items():
 raw=base64.b64decode(row["base64"],validate=True);assert len(raw)==row["bytes"] and hashlib.sha256(raw).hexdigest()==row["sha256"]
 if name.startswith("inputs/"):actual=(N/name).read_bytes()
 elif name=="run_original_task_stream_baseline.py":actual=(N/name).read_bytes()
 elif name=="root-allocation.json":actual=(O/"root-allocation.template.json").read_bytes()
 else:actual=(O/name).read_bytes()
 assert raw==actual;payloadchecks.append({"path":name,"bytes":len(raw),"sha256":row["sha256"]})
assert sum(r["bytes"] for r in payloadchecks)==550388
allocation=json.loads((O/"root-allocation.template.json").read_bytes());assert allocation["authorized"] is False and allocation["candidateAuthorized"] is False
launch=json.loads((O/"launch-spec.template.json").read_bytes());assert "UNBOUND" in launch["allocationSHA256"] and "UNBOUND" in launch["rootAuthorizationReference"]
for path in [O/"root-allocation.json",O/"launch-spec.json",B/"task-stream-native-execution/baseline-r4-20261207-1100"]:assert not path.exists(),str(path)
public=json.loads((O/"publication/public-full-readback-r1.json").read_bytes());assert public["fileCount"]==35 and public["commit"]=="b676f6b8aacab0e16a957762564b748670cc628a"
for row in public["files"]:
 raw=pathlib.Path(row["localPath"]).read_bytes();assert len(raw)==row["bytes"] and hashlib.sha256(raw).hexdigest()==row["sha256"];assert hashlib.sha1(b"blob "+str(len(raw)).encode()+b"\0"+raw).hexdigest()==row["gitBlob"];assert row["fullPublicBytesEqual"] is True
proof={"schema":"pinkha.root-engine-work4-whole-source-verification/1","atUTC":datetime.datetime.now(datetime.timezone.utc).isoformat(),"status":"LOCAL_SOURCE_WHOLE_INVERSE_AND_INPUTS_VERIFIED_NO_EXECUTION","controller":hashed(N/"run_original_task_stream_baseline.py"),"spec":hashed(N/"native-spec.json"),"functionalParentInverseExact":True,"originalExecutedInverseExact":True,"originalFunctionCount":len(ef),"unchangedOriginalFunctions":len(ef)-len(changed),"changedOriginalFunctions":changed,"addedFunctions":added,"dependencyFunctionExactReviewed12fb":True,"specChangedFields":changedkeys,"original31InputBytesAndOrderExact":True,"inputs32Bytes":438240,"inputFiles":frozen,"outer":oproofs,"payloadFiles":payloadchecks,"payloadBytes":len(payloadraw),"payloadFileBytes":550388,"publicWorkerFullReadbackBound":hashed(O/"publication/public-full-readback-r1.json"),"public35LocalContentsAndGitBlobsVerified":True,"namespaceAudit":hashed(O/"complete-namespace-input-audit.json"),"actualNativeAllocationAbsent":True,"actualLaunchAbsent":True,"nativeInvocations":0,"sourceOnly":True,"manualNativeAllocatedByThisReview":False,"rootFullNetworkPublicReadbackNotClaimedHere":True}
pth=O/"root-whole-source-verification-r1.json";b=(json.dumps(proof,ensure_ascii=False,indent=2)+"\n").encode();assert not pth.exists();pth.write_bytes(b);print(json.dumps({"verification":hashed(pth),"outerProofs":oproofs,"sourceFunctionCounts":{"original":len(ef),"unchanged":len(ef)-len(changed),"added":added},"inputFiles":len(frozen),"payloadFiles":len(payloadchecks),"native":0}))
