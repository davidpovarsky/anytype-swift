import pathlib,json,hashlib,ast,datetime
B=pathlib.Path("/mnt/development/projects/evidence/pinkha-next-255b921a");N=B/"pdf-hebrew-punctuation-native-plan-r3-bound";O=B/"pdf-hebrew-punctuation-native-plan-r2"
proof=json.loads((N/"actual-source-binding-and-full-inverse-r1.json").read_bytes())
assert hashlib.sha256((N/"actual-source-binding-and-full-inverse-r1.json").read_bytes()).hexdigest()=="8dc1af1c9feead5bef467bfdf0c38e92f1fb846a5bf0480dca2e87624f8bac5c"
def check(row):
 p=pathlib.Path(row["path"]);assert str(p).startswith(str(B)+"/");b=p.read_bytes();assert len(b)==row["bytes"] and hashlib.sha256(b).hexdigest()==row["sha256"]
 if "gitBlob" in row:assert hashlib.sha1(b"blob "+str(len(b)).encode()+b"\0"+b).hexdigest()==row["gitBlob"]
 return b
for row in proof["files"]+proof["parentFiles"]:check(row)
definitions={}
for name,ops in proof["sourceOperations"].items():
 original=(O/name).read_text();new=(N/name).read_text();inverse=new
 for op in reversed(ops):assert inverse.count(op["new"])==op["count"];inverse=inverse.replace(op["new"],op["old"],op["count"])
 assert inverse==original,name
 def funcs(s):return {n.name:ast.get_source_segment(s,n) for n in ast.parse(s).body if isinstance(n,(ast.FunctionDef,ast.AsyncFunctionDef,ast.ClassDef))}
 assert funcs(new)==funcs(original),name
 definitions[name]=len(funcs(new))
name="hebrew-punctuation-baseline-controller-r1.py";assert (N/name).read_bytes()==(O/name).read_bytes()
defs={n.name:ast.get_source_segment((N/name).read_text(),n) for n in ast.parse((N/name).read_text()).body if isinstance(n,(ast.FunctionDef,ast.AsyncFunctionDef,ast.ClassDef))};definitions[name]=len(defs)
sp="hebrew-punctuation-baseline-r1-spec.json";old=json.loads((O/sp).read_bytes());new=json.loads((N/sp).read_bytes());assert set(new)==set(old)
changed=sorted(k for k in new if new[k]!=old[k]);assert changed==proof["specChangedKeys"]
inverse=json.loads(json.dumps(new))
for k,row in proof["specFieldInverse"].items():assert row["new"]==new[k] and row["old"]==old[k];inverse[k]=row["old"]
assert inverse==old
assert (json.dumps(inverse,ensure_ascii=False,sort_keys=True,indent=2)+"\n").encode()==(O/sp).read_bytes()
checked=[]
for key,row in proof["proofsFullyRevalidated"].items():check(row);checked.append({"name":key,"bytes":row["bytes"],"sha256":row["sha256"]})
source_disposition=B/"pdf-hebrew-punctuation-source-stage-r3/postflight-r1/root-actual-source-disposition-r1.json";sd=source_disposition.read_bytes();assert hashlib.sha256(sd).hexdigest()=="6b1c9a06622e0ab162cb47158a8c7381a96bcf8f1d82a26360948d7944b8e28f"
sf=B/"pdf-hebrew-punctuation-source-stage-r3/postflight-r1/punctuation-source-freeze-r3.json";assert json.loads(sf.read_bytes())==new["sourceFreeze"]
assert [p["diskBytes"] for p in new["peers"]]==[268435456,67108864,67108864] and all(p["memoryBytes"]==268435456 for p in new["peers"])
assert new["executionBinding"]["nativeOutcome"]=="NOT_RUN"
out={"schema":"pinkha-root-punctuation-native-actual-binding-review/1","at":datetime.datetime.now(datetime.timezone.utc).isoformat(),"status":"ACTUAL_BOUND_SOURCE_CLEAR_SEPARATE_COPY_AND_ONE_NATIVE_GRANT_REQUIRED","source":proof["source"],"controllerSHA256":"ff2d5bcc8764921ea337d56183896113d5bc92ef3d6271a23454d949749926da","specSHA256":"b7226436835e84b2eb395d4ee82a75bf3271fe4d88a9afe0d8dba0b676954517","files":proof["files"],"changedSpecFields":changed,"wholeSourceInversesExact":True,"wholeSerializedSpecInverseExact":True,"allRuntimeDefinitionsByteExact":definitions,"fullLocalEvidenceBindingsChecked":checked,"rootActualSourceDisposition":{"path":str(source_disposition),"bytes":len(sd),"sha256":hashlib.sha256(sd).hexdigest()},"unchangedRequirements":"Original methodPairs dictionary, exact two punctuation methods, original71 references/76 controls, full source counts, live/sealed38 binary preflight, protected RootCDD/status/refs/pins, timing, RAM/disk, whole process-group containment and terminal observed-method/custody checks are unchanged from reviewed R2.","nativeAllocated":False,"nativeInvoked":False,"remaining":"Public full-byte tuple readback, create-only launch copy verified, fresh canonical peer/lease/admission, one explicit finite native grant."}
p=N/"root-actual-binding-review-r1.json";raw=(json.dumps(out,ensure_ascii=False,sort_keys=True,indent=2)+"\n").encode();assert not p.exists();p.write_bytes(raw)
print(json.dumps({"review":{"path":str(p),"bytes":len(raw),"sha256":hashlib.sha256(raw).hexdigest()},"changedSpecFields":changed,"definitions":definitions,"bindingsChecked":len(checked),"specKeys":list(new),"selectedBounds":{k:v for k,v in new.items() if any(w.lower() in k.lower() for w in ["budget","memory","seconds","timeout","method","filter","disk"])}},ensure_ascii=False))
