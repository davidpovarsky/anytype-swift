import ast,copy,datetime,difflib,hashlib,json,pathlib,re,stat
B=pathlib.Path("/mnt/development/projects/evidence/pinkha-next-255b921a")
N=B/"engine-revision-bookmark-identity-preclaim-r1/native-retained-controls-r5-nested-framing"
O=B/"engine-revision-bookmark-identity-preclaim-r1/native-retained-controls-r1"
R=B/"root-bookmark-r5-original-source-peer-r1"
SEEN={}
def sha(b):return hashlib.sha256(b).hexdigest()
def blob(b):return hashlib.sha1(b"blob "+str(len(b)).encode()+b"\0"+b).hexdigest()
def identity(s):return [s.st_dev,s.st_ino,s.st_size,s.st_mtime_ns,s.st_ctime_ns]
def read(p,expected=None):
 p=pathlib.Path(p);a=p.lstat();assert stat.S_ISREG(a.st_mode) and not p.is_symlink(),str(p)
 b=p.read_bytes();z=p.lstat();assert identity(a)==identity(z),str(p)
 row={"path":str(p),"bytes":len(b),"sha256":sha(b),"gitBlobSHA":blob(b)}
 if expected:
  for k in ("bytes","sha256","gitBlobSHA"):
   if k in expected:assert row[k]==expected[k],(str(p),k,row[k],expected[k])
 SEEN[str(p)]=row
 return b
def meta(p):read(p);return SEEN[str(p)]
def funcs(b):
 t=b.decode();lines=t.splitlines(keepends=True)
 return {n.name:"".join(lines[n.lineno-1:n.end_lineno]) for n in ast.parse(t).body if isinstance(n,(ast.FunctionDef,ast.AsyncFunctionDef))}
def replace(t,a,b,count=1):
 assert t.count(a)==count,(a,t.count(a),count)
 return t.replace(a,b)
def js(p):return json.loads(read(p))
fpath=N/"complete-original-bookmark15-r5-source-freeze-r1.json"
f=json.loads(read(fpath,{"bytes":649917,"sha256":"69ffa1195eff43a168e8d85eb3b57e26338096d01543e23fde4acbe8d8354a01"}))
delivery=json.loads(read(N/"SOURCE_DELIVERY.json",{"bytes":19390,"sha256":"3fa91434cf4b3ac68e3d280b88d270ba45a6e3230b3501726c270d24f7889b4f"}))
assert len(f["protectedBeforeAndAfter"])==320 and len(f["outputs"])==34
for x in f["protectedBeforeAndAfter"]+f["outputs"]+f["rootSource"]+f["sourceAndFunctionOnlyEvidence"]+[f["author"],f["originalAuthor"],f["priorSourceAuthor"]]:read(x["path"],x)
immutable=[]
for x in f["immutableInputs"]:
 a=read(x["old"]["path"],x["old"]);p=N/"baseline/inputs"/x["relative"];b=read(p)
 assert a==b;immutable.append({"old":x["old"],"new":SEEN[str(p)],"fullEqual":True})
assert len(immutable)==21
chains=[]
for c in f["wholeForwardReverseChains"]:
 a=read(c["origin"]["path"],c["origin"]);z=read(c["target"]["path"],c["target"])
 assert sha(a)==c["beforeSHA256"] and sha(z)==c["afterSHA256"]
 t=a.decode()
 for op in c["operations"]:
  k=op["offset"];assert t[k:k+len(op["before"])]==op["before"];t=t[:k]+op["after"]+t[k+len(op["before"]):]
 assert t.encode()==z
 for op in reversed(c["operations"]):
  k=op["offset"];assert t[k:k+len(op["after"])]==op["after"];t=t[:k]+op["before"]+t[k+len(op["after"]):]
 assert t.encode()==a
 chains.append({"origin":c["origin"],"target":c["target"],"operationCount":len(c["operations"]),"wholeForwardAndReverseEqual":True})
assert len(chains)==12
rootC=read(delivery["rootSource"][0]["path"],delivery["rootSource"][0])
rootS=read(delivery["rootSource"][1]["path"],delivery["rootSource"][1])
ctrl=read(N/"baseline/run_original_revision_bookmarks.py")
sup=read(N/"baseline/outer/remote_supervisor.py")
oldW="/Users/m1/builds/pinkha-next-revision-bookmark-identity-baseline-r1-255b921a"
newW="/Users/m1/builds/pinkha-next-revision-bookmark-identity-baseline-r5-255b921a"
oldControl="/Users/m1/builds/pinkha-next-revision-bookmark-controls-255b921a/baseline-r1"
newControl="/Users/m1/builds/pinkha-next-revision-bookmark-controls-255b921a/baseline-r5"
oldAttempt="bookmark-baseline-r1-20261208";newAttempt="bookmark-baseline-r5-20261208"
oldCS="408fd37dbf8e386e66a2bf0e73c67c94684d7b2d75164c293eca963b70ff3781"
t=rootC.decode()
for a,b in [(oldW,newW),(oldControl,newControl),(oldAttempt,newAttempt)]:t=replace(t,a,b)
assert t.encode()==ctrl
t=rootS.decode()
for a,b in [(oldW,newW),(oldCS,sha(ctrl)),(oldAttempt,newAttempt),('CONTROL = CONTROL_ROOT/"baseline-r1"','CONTROL = CONTROL_ROOT/"baseline-r5"'),('v["sourceInputBytes"]==79977','v["sourceInputBytes"]==80725')]:t=replace(t,a,b)
assert t.encode()==sup
simple=[
 ("control_bootstrap.py",[(oldW,newW),(oldCS,sha(ctrl)),(oldAttempt,newAttempt),('target=ROOT/"baseline-r1"','target=ROOT/"baseline-r5"')]),
 ("read_native_closure.py",[(oldW,newW),(oldControl,newControl),(oldAttempt,newAttempt)]),
 ("cancel_native.py",[('root/"baseline-r1"','root/"baseline-r5"'),(oldAttempt,newAttempt)])
]
for name,replacements in simple:
 t=read(O/"baseline/outer"/name).decode()
 for a,b in replacements:t=replace(t,a,b)
 assert t.encode()==read(N/"baseline/outer"/name),name
component=js(N/"baseline/inputs/original-component.json")
expectedComponent=js(O/"baseline/inputs/original-component.json")
for k in ["bytes","sha","sha256"]:expectedComponent["files"][4][k]={"bytes":len(ctrl),"sha":blob(ctrl),"sha256":sha(ctrl)}[k]
expectedComponent["nativeCommand"]=[x.replace(oldW,newW) for x in expectedComponent["nativeCommand"]]
assert component==expectedComponent
actualFive=[]
for row in component["files"]:
 b=read(N/"baseline/inputs/original-blobs"/row["sha"],{"bytes":row["bytes"],"sha256":row["sha256"],"gitBlobSHA":row["sha"]})
 actualFive.append({**row,"verifiedCompleteBytes":len(b)})
assert sum(x["verifiedCompleteBytes"] for x in actualFive)==80725
assert component["files"][:4]==js(O/"baseline/inputs/original-component.json")["files"][:4]
fixture=read(N/"baseline/inputs/original-blobs/7ce35aa213127bb63140ec07abf4f09b7a1fe517").decode()
methods=re.findall(r"^\s*func\s+(test\w+)\s*\(",fixture,re.M)
assert len(methods)==15 and sorted(methods)==sorted(f["fixtureMethods"])
spec=js(N/"baseline/native-spec.json");expectedSpec=js(O/"baseline/native-spec.json")
expectedSpec.update(attempt=newAttempt,control=newControl,work=newW,controllerSHA256=sha(ctrl),componentManifestSHA256=sha(read(N/"baseline/inputs/original-component.json")),sourceBytes=80725,currentRoleAuthority=delivery["sourceOnlyCurrentRole"])
for row in expectedSpec["inputs"]:
 if row["path"].startswith("original-blobs/391e15ac"):
  row.update(bytes=len(ctrl),path="original-blobs/"+blob(ctrl),sha256=sha(ctrl))
 if row["path"]=="original-component.json":row["sha256"]=expectedSpec["componentManifestSHA256"]
for row in expectedSpec["peers"]:
 if row["agent_id"]=="agent-8af61d3d52e94198b2d2a0e250635bbb":assert row["label"]=="atomic";row["label"]="pdf"
assert spec==expectedSpec and read(N/"baseline/native-spec.json")==read(N/"baseline/outer/native-spec.json")
assert spec["sourceBytes"]==sum(x["bytes"] for x in component["files"])
assert spec["nativeDiskBytes"]==2560*1024**2 and spec["nativeMemoryBytes"]==2048*1024**2
assert spec["methods"]==15 and spec["timeoutsSeconds"]=={"cleanup":120,"native":180,"work":900}
role=js(delivery["sourceOnlyCurrentRole"]["path"])
allocation=js(N/"baseline/outer/root-allocation.template.json");expectedAllocation=js(O/"baseline/outer/root-allocation.template.json")
expectedAllocation.update(attempt=newAttempt,controllerSHA256=sha(ctrl),specSHA256=sha(read(N/"baseline/native-spec.json")),supervisorSHA256=sha(sup))
assert allocation==expectedAllocation and allocation["authorized"] is False and allocation["attempts"]==1
launch=js(N/"baseline/outer/launch-spec.template.json");expectedLaunch=js(O/"baseline/outer/launch-spec.template.json")
fileFields={"bootstrapSHA256":"control_bootstrap.py","cancelReaderSHA256":"cancel_native.py","closureReaderSHA256":"read_native_closure.py","launcherSHA256":"gcp_launcher.template.py"}
expectedLaunch.update(attempt=newAttempt,control=newControl,workspace=newW,allocationGCPPath=str(N/"baseline/outer/root-allocation.json"),controllerSHA256=sha(ctrl),nativeSpecSHA256=sha(read(N/"baseline/native-spec.json")),supervisorSHA256=sha(sup))
for k,n in fileFields.items():expectedLaunch[k]=sha(read(N/"baseline/outer"/n))
for k,n in [("controller","root-controller-source-review-r1.json"),("outer","root-whole-outer-source-review-r1.json")]:expectedLaunch["reviewInputs"][k]["path"]=str(N/n)
expectedLaunch["reviewInputs"]["current-held-peer-envelopes"]={k:delivery["sourceOnlyCurrentRole"][k] for k in ["path","sha256"]}
assert launch==expectedLaunch
lt=read(O/"baseline/outer/gcp_launcher.template.py").decode()
oldRel=str(O.relative_to(B));newRel=str(N.relative_to(B))
replacements=[("'"+oldRel+"/baseline/outer'","'"+newRel+"/baseline/outer'"),("'"+oldRel+"/baseline'","'"+newRel+"/baseline'"),(oldW,newW),(oldCS,sha(ctrl)),(oldAttempt,newAttempt),('control=CONTROL_ROOT+"/baseline-r1"','control=CONTROL_ROOT+"/baseline-r5"')]
oldLaunch=js(O/"baseline/outer/launch-spec.template.json")
for k in ["nativeSpecSHA256","supervisorSHA256","bootstrapSHA256","cancelReaderSHA256","closureReaderSHA256"]:replacements.append((oldLaunch[k],launch[k]))
for k in ["controller","outer","current-held-peer-envelopes"]:
 for field in ["path","sha256"]:
  a=oldLaunch["reviewInputs"][k][field];b=launch["reviewInputs"][k][field]
  if a!=b:replacements.append((a,b))
for a,b in replacements:lt=replace(lt,a,b)
assert lt.encode()==read(N/"baseline/outer/gcp_launcher.template.py")
groups=[]
for idx,group in [(0,"native"),(1,"supervisor"),(2,"bootstrap"),(3,"closure"),(4,"cancel"),(9,"launcher")]:
 c=f["wholeForwardReverseChains"][idx];a=funcs(read(c["origin"]["path"]));b=funcs(read(c["target"]["path"]));assert set(a)==set(b)
 changed=sorted(k for k in a if a[k]!=b[k]);expected=next(x for x in f["functionGroups"] if x["group"]==group)
 assert len(a)==expected["count"] and changed==expected["changedOnly"]
 groups.append({"group":group,"count":len(a),"changedOnly":changed,"allOtherFunctionsRawEqual":True,"functionBodies":{k:{"beforeSHA256":sha(a[k].encode()),"afterSHA256":sha(b[k].encode())} for k in a}})
af=funcs(read(f["author"]["path"]));of=funcs(read(f["originalAuthor"]["path"]))
for name in f["nineAuthorHelpersExact"]:assert af[name]==of[name]
gitRows=[]
for i in [0,1]:
 packet=js(R/("complete-fixed-public-body-packet-"+str(i)+".json"))
 assert packet["fixedSource"]=="b53c750503202812529d64b16e153f27bb0508d8"
 for x in packet["rows"]:
  row=x["row"];v=x["result"];rel=row["path"].split("native-retained-controls-r5-nested-framing/",1)[1]
  b=read(N/rel);assert b==v["content"].encode() and blob(b)==v["sha"]==row["gitBlobSHA"] and sha(b)==row["sha256"]
  gitRows.append({**row,"completeOriginalLocalBodyEqual":True})
assert len(gitRows)==4 and sum(x["bytes"] for x in gitRows)==113546
for path in [N/"baseline/outer/root-allocation.json",N/"baseline/outer/launch-spec.json",N/"baseline/outer/execution-bound-r1"]:
 assert not path.exists(),str(path)
for path,row in list(SEEN.items()):read(path,row)
proof={"schema":"pinkha-root-independent-original-bookmark-r5-integration-mechanical-review/1","atUTC":datetime.datetime.now(datetime.timezone.utc).isoformat(),"reviewer":"agent-47d24eb4e77347f6a89ad79ed46edd17","conversation":"conv-255b921ab603498188a57fe1ea49dfdb","fixedSourceCommit":"b53c750503202812529d64b16e153f27bb0508d8","sourceFreeze":meta(fpath),"uniqueFullInputCount":len(SEEN),"uniqueFullInputBytes":sum(x["bytes"] for x in SEEN.values()),"uniqueFullInputs":sorted(SEEN.values(),key=lambda x:x["path"]),"all320ProtectedOriginalsUnchanged":True,"all21ImmutableCopiesCompleteEqual":True,"wholeForwardReverseChains":chains,"independentlyExpectedCompletePythonMappings":True,"independentlyExpectedCompleteJSONMappings":True,"functionGroups":groups,"nineOriginalAuthorHelpersRawEqual":f["nineAuthorHelpersExact"],"component":{"allFiveActualInputs":actualFive,"sourceInputBytes":80725,"methods":methods,"all15OriginalFixtureMethods":True,"nativeCommand":component["nativeCommand"],"originalProductAndProtocolAndManifestUnchanged":True},"freshRootFixedGitBodies":gitRows,"freshRootFixedGitBodyCount":4,"freshRootFixedGitBytes":113546,"wrapperMemoryLimitMiB":24,"wholeWrapper24MiBAcceptance":"NOT_RUN","actualAllocationAndLaunchAbsent":True,"MacActions":0,"Native":0,"parserReplays":0,"reviewerDiagnostic":"One initial read-only oversized source packet was rejected as incomplete; complete bounded source packets were used. No runtime source was changed.","publicationClassification":"Own review metadata/source only. Three complete private canonical input bodies were read and preserved; their raw bytes are not present in this proof.","status":"COMPLETE_ORIGINAL_R5_SOURCE_BINDING_CLEAR"}
target=R/"root-complete-original-bookmark-r5-mechanical-review-r1.json"
data=(json.dumps(proof,ensure_ascii=False,indent=2,sort_keys=True)+"\n").encode()
with target.open("xb") as q:q.write(data)
print(json.dumps({"proof":{"path":str(target),"bytes":len(data),"sha256":sha(data)},"uniqueFullInputCount":proof["uniqueFullInputCount"],"uniqueFullInputBytes":proof["uniqueFullInputBytes"],"protected":320,"immutable":21,"chains":12,"functions":[{"group":g["group"],"count":g["count"],"changedOnly":g["changedOnly"]} for g in groups],"componentBytes":80725,"methods":len(methods),"fixedGitBytes":113546,"Native":0,"MacActions":0,"status":proof["status"]}))
