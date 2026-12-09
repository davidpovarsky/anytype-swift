import pathlib,json,hashlib,ast,datetime,sys
sys.dont_write_bytecode=True
B=pathlib.Path("/mnt/development/projects/evidence/pinkha-next-255b921a")
Q=B/"research-shared-documents-core18-source-peer-r1"
P=B/"pdf-shared-documents-core18-native-preparation-r1"
def meta(p,b=None):
 p=pathlib.Path(p); b=p.read_bytes() if b is None else b
 return {"path":str(p),"bytes":len(b),"sha256":hashlib.sha256(b).hexdigest(),"gitBlob":hashlib.sha1(b"blob "+str(len(b)).encode()+b"\0"+b).hexdigest()}
def pinned(row):
 b=pathlib.Path(row["path"]).read_bytes()
 assert len(b)==row["bytes"] and hashlib.sha256(b).hexdigest()==row["sha256"]
 if "gitBlob" in row: assert meta(row["path"],b)["gitBlob"]==row["gitBlob"]
 return b
entry=json.loads((P/"SOURCE_ENTRY_R1.json").read_bytes())
proof=json.loads((P/"git-inputs-r1/complete-original-candidate-package-input-map-proof-r1.json").read_bytes())
old=json.loads(pinned(proof["originalOwnCalloutPackageMap"]))
new=json.loads(pinned(proof["fullPackage"]))
o={x["path"]:x for x in old["trackedInputs"] if x["path"].startswith("Modules/PinkhaKit/")}
n={x["path"]:x for x in new["trackedInputs"] if x["path"].startswith("Modules/PinkhaKit/")}
common=[p for p in sorted(o.keys()&n.keys()) if o[p]==n[p]]
changed=[{"path":p,"original":o[p],"current":n[p]} for p in sorted(o.keys()&n.keys()) if o[p]!=n[p]]
added=[n[p] for p in sorted(n.keys()-o.keys())]
removed=[o[p] for p in sorted(o.keys()-n.keys())]
assert len(common)==proof["commonPackageRowsUnchanged"]==295
assert changed==proof["changedExistingOriginalPackageFiles"] and len(changed)==3
assert added==proof["newOriginalFixture"] and len(added)==1
assert removed==proof["CalloutOnlyFixtureAbsentFromTargetCommit"] and len(removed)==1
assert len(o)==len(n)==299
assert o["Modules/PinkhaKit/Package.swift"]==n["Modules/PinkhaKit/Package.swift"]
stage=pinned(entry["originalStage"]["sourceStage"]).decode()
a=next(x for x in ast.parse(stage).body if isinstance(x,ast.Assign) and any(isinstance(t,ast.Name) and t.id=="CFG" for t in x.targets))
cfg=json.loads(ast.literal_eval(a.value.args[0]))
contracts=json.loads(pinned(entry["sixSupplementaryContexts"]))
cm={x["path"]:{k:v for k,v in x.items() if k!="path"} for x in contracts["rows"]}
assert len(cm)==6 and cm==cfg["contracts"]==entry["originalStage"]["contracts"]
assert contracts["source"]==entry["productCommit"]
full=[]
for row in proof["wholeKnownBodies"]:
 b=pinned(row)
 actual={x["path"]:x for x in new["trackedInputs"]}[row["repoPath"]]
 assert actual["bytes"]==len(b) and actual["oid"]==meta(row["path"],b)["gitBlob"]
 full.append({k:row[k] for k in ["path","repoPath","bytes","sha256","gitBlob"]})
assert len(full)==8 and sum(x["bytes"] for x in full)==207907
role=entry["postFreezeCurrentRole"]["authority"]
r=json.loads(pinned(role))
assert r["rolesMiB"]["engine"]["combined"]==[2624,2304]
assert r["rolesMiB"]["pdf"]["combined"]==[160,256]
assert r["rolesMiB"]["research"]["combined"]==[64,256]
assert r["previousSourceRoleSHA256"]==entry["originalStage"]["currentRoleAuthority"]["sha256"]
out={"schema":"pinkha-research-independent-shared18-map-role-crosscheck/1","atUTC":datetime.datetime.now(datetime.timezone.utc).isoformat(),"scope":"Independent static source/map comparison only; no producer execution or Mac access.","originalMap":proof["originalOwnCalloutPackageMap"],"currentMap":proof["fullPackage"],"packageCounts":[len(o),len(n)],"commonPackageRows":len(common),"changedExistingRows":changed,"newOriginalFixture":added,"CalloutOnlyFixtureAbsentAtTargetCommit":removed,"packageManifestGitObjectUnchanged":o["Modules/PinkhaKit/Package.swift"],"sixSupplementaryContexts":entry["sixSupplementaryContexts"],"sixContextRowsEqualStageConfig":True,"eightFullSelectedBodies":full,"eightFullSelectedBodyBytes":sum(x["bytes"] for x in full),"postFreezeCurrentRole":role,"roleMeaning":"f97c remains frozen historical source data. Entry explicitly binds cdef reservation as subsequent authority; future original execution must bind the then-current roles and exact grant, not execute this UNBOUND template. No role or Native grant is created by this review.","producerFilesEdited":False,"Mac":False,"Native":False}
raw=(json.dumps(out,ensure_ascii=False,indent=2,sort_keys=True)+"\n").encode()
target=Q/"independent-source-map-and-role-crosscheck-r1.json"
with target.open("xb") as f:f.write(raw)
print(json.dumps({"proof":meta(target,raw),"common":len(common),"changed":len(changed),"added":len(added),"removed":len(removed),"contexts":len(cm),"selectedBytes":207907}))
