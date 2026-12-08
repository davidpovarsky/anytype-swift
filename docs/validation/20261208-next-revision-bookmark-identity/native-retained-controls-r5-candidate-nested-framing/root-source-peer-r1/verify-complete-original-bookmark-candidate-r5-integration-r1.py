import ast,copy,datetime,gzip,hashlib,json,pathlib,re,stat
B=pathlib.Path("/mnt/development/projects/evidence/pinkha-next-255b921a")
N=B/"engine-revision-bookmark-identity-preclaim-r1/native-retained-controls-r5-candidate-nested-framing"
O=B/"engine-revision-bookmark-identity-preclaim-r1/native-retained-controls-r1"
R=B/"root-bookmark-r5-candidate-original-source-peer-r1"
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
def js(p):return json.loads(read(p))
def funcs(b):
 t=b.decode();lines=t.splitlines(keepends=True)
 return {n.name:"".join(lines[n.lineno-1:n.end_lineno]) for n in ast.parse(t).body if isinstance(n,(ast.FunctionDef,ast.AsyncFunctionDef))}
def replace(t,a,b,count=1):
 assert t.count(a)==count,(a,t.count(a),count)
 return t.replace(a,b)
fpath=N/"complete-original-bookmark15-candidate-r5-source-freeze-r1.json"
f=json.loads(read(fpath,{"bytes":711648,"sha256":"b20c027d00b2f2d771fc7dc9cb11338b002c951464b10ea075b3d084df658cd8"}))
delivery=json.loads(read(N/"SOURCE_DELIVERY.json",{"bytes":20351,"sha256":"17fea1102e364d59bfd1d156f602b580447517bb79a687801ed20e9b3f11822d"}))
assert len(f["protectedBeforeAndAfter"])==481 and len(f["outputs"])==34
for x in f["protectedBeforeAndAfter"]+f["outputs"]+f["rootSource"]+f["sourceAndFunctionOnlyEvidence"]+[f["author"],f["originalAuthor"],f["priorSourceAuthor"],f["baselineDisposition"]]:read(x["path"],x)
immutable=[]
for x in f["immutableInputs"]:
 a=read(x["old"]["path"],x["old"]);p=N/"candidate/inputs"/x["relative"];b=read(p)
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
ctrl=read(N/"candidate/run_original_revision_bookmarks.py")
sup=read(N/"candidate/outer/remote_supervisor.py")
oldW="/Users/m1/builds/pinkha-next-revision-bookmark-identity-candidate-r1-255b921a"
newW="/Users/m1/builds/pinkha-next-revision-bookmark-identity-candidate-r5-255b921a"
oldControl="/Users/m1/builds/pinkha-next-revision-bookmark-controls-255b921a/candidate-r1"
newControl="/Users/m1/builds/pinkha-next-revision-bookmark-controls-255b921a/candidate-r5"
oldAttempt="bookmark-candidate-r1-20261208";newAttempt="bookmark-candidate-r5-20261208"
oldCS="449d6e2570c1b33a5b4aeeaca0b65bb9a66a773db3cd04f7faff586943f2fc92"
baselineW=oldW.replace("candidate-r1","baseline-r1")
baselineControl=oldControl.replace("candidate-r1","baseline-r1")
baselineAttempt=oldAttempt.replace("candidate-r1","baseline-r1")
baseSource="83eac610282470663ef9ae493070ee4576f07d49"
candidateSource="fb46c3e00019fd2f12e93a264f46d4a9c0b4bcb4"
t=rootC.decode()
rootControllerMappings=[(baselineW,newW),(baselineControl,newControl),(baselineAttempt,newAttempt),(baseSource,candidateSource),('spec["cohort"]==\'baseline\'','spec["cohort"]==\'candidate\''),('"cohort":\'baseline\'','"cohort":\'candidate\''),("cohort='baseline'","cohort='candidate'"),('allocation["candidateAuthorized"] is False','allocation["candidateAuthorized"] is True')]
for a,b in rootControllerMappings:t=replace(t,a,b)
assert t.encode()==ctrl
t=rootS.decode()
rootSupervisorMappings=[(baselineW,newW),("408fd37dbf8e386e66a2bf0e73c67c94684d7b2d75164c293eca963b70ff3781",sha(ctrl)),(baselineAttempt,newAttempt),(baseSource,candidateSource),('CONTROL = CONTROL_ROOT/"baseline-r1"','CONTROL = CONTROL_ROOT/"candidate-r5"'),('"phase":"original-baseline15"','"phase":"original-candidate15"'),('v["cohort"]=="baseline"','v["cohort"]=="candidate"'),('v["sourceInputBytes"]==79977','v["sourceInputBytes"]==80840'),('allocation["candidateAuthorized"] is False and allocation["cohort"]=="baseline"','allocation["candidateAuthorized"] is True and allocation["cohort"]=="candidate"')]
for a,b in rootSupervisorMappings:t=replace(t,a,b)
assert t.encode()==sup
simple=[
 ("control_bootstrap.py",[(oldW,newW),(oldCS,sha(ctrl)),(oldAttempt,newAttempt),('target=ROOT/"candidate-r1"','target=ROOT/"candidate-r5"')]),
 ("read_native_closure.py",[(oldW,newW),(oldControl,newControl),(oldAttempt,newAttempt)]),
 ("cancel_native.py",[('root/"candidate-r1"','root/"candidate-r5"'),(oldAttempt,newAttempt)])
]
for name,replacements in simple:
 t=read(O/"candidate/outer"/name).decode()
 for a,b in replacements:t=replace(t,a,b)
 assert t.encode()==read(N/"candidate/outer"/name),name
component=js(N/"candidate/inputs/original-component.json")
oldComponent=js(O/"candidate/inputs/original-component.json")
expectedComponent=copy.deepcopy(oldComponent)
for k in ["bytes","sha","sha256"]:expectedComponent["files"][4][k]={"bytes":len(ctrl),"sha":blob(ctrl),"sha256":sha(ctrl)}[k]
expectedComponent["nativeCommand"]=[x.replace(oldW,newW) for x in expectedComponent["nativeCommand"]]
assert component==expectedComponent and component["cohort"]=="candidate"
actualFive=[]
for row in component["files"]:
 b=read(N/"candidate/inputs/original-blobs"/row["sha"],{"bytes":row["bytes"],"sha256":row["sha256"],"gitBlobSHA":row["sha"]})
 actualFive.append({**row,"verifiedCompleteBytes":len(b)})
assert sum(x["verifiedCompleteBytes"] for x in actualFive)==80840
assert component["files"][:4]==oldComponent["files"][:4]
fixture=read(N/"candidate/inputs/original-blobs/7ce35aa213127bb63140ec07abf4f09b7a1fe517").decode()
methods=re.findall(r"^\s*func\s+(test\w+)\s*\(",fixture,re.M)
assert len(methods)==15 and sorted(methods)==sorted(f["fixtureMethods"])
assert sha(fixture.encode())=="e0534d54b4df839cbbdaa00e79d7b2c1f3e1387cc58f9c5dcca07a8f960f4f2f"
baseline=delivery["baselineDisposition"]
assert baseline["bytes"]==25111 and baseline["sha256"]=="17d447b0e80a59b82077a154c1007d20fbf158beb83968ffa169f904d9f2adfc"
read(baseline["path"],baseline)
spec=js(N/"candidate/native-spec.json");expectedSpec=js(O/"candidate/native-spec.json")
expectedSpec.update(attempt=newAttempt,control=newControl,work=newW,controllerSHA256=sha(ctrl),componentManifestSHA256=sha(read(N/"candidate/inputs/original-component.json")),sourceBytes=80840,currentRoleAuthority=delivery["sourceOnlyCurrentRole"],baselineDisposition=baseline)
oldControllerBlob=oldComponent["files"][4]["sha"]
for row in expectedSpec["inputs"]:
 if row["path"]=="original-blobs/"+oldControllerBlob:row.update(bytes=len(ctrl),path="original-blobs/"+blob(ctrl),sha256=sha(ctrl))
 if row["path"]=="original-component.json":row["sha256"]=expectedSpec["componentManifestSHA256"]
for row in expectedSpec["peers"]:
 if row["agent_id"]=="agent-8af61d3d52e94198b2d2a0e250635bbb":assert row["label"]=="atomic";row["label"]="pdf"
assert spec==expectedSpec and read(N/"candidate/native-spec.json")==read(N/"candidate/outer/native-spec.json")
assert spec["sourceBytes"]==sum(x["bytes"] for x in component["files"])
assert spec["nativeDiskBytes"]==2560*1024**2 and spec["nativeMemoryBytes"]==2048*1024**2
assert spec["methods"]==15 and spec["timeoutsSeconds"]=={"cleanup":120,"native":180,"work":900}
assert len(spec["inputs"])==23 and spec["cohort"]=="candidate" and spec["source"]==candidateSource
role=js(delivery["sourceOnlyCurrentRole"]["path"])
allocation=js(N/"candidate/outer/root-allocation.template.json");expectedAllocation=js(O/"candidate/outer/root-allocation.template.json")
expectedAllocation.update(attempt=newAttempt,controllerSHA256=sha(ctrl),specSHA256=sha(read(N/"candidate/native-spec.json")),supervisorSHA256=sha(sup),baselineDisposition=baseline)
assert allocation==expectedAllocation and allocation["authorized"] is False and allocation["attempts"]==1
launch=js(N/"candidate/outer/launch-spec.template.json");expectedLaunch=js(O/"candidate/outer/launch-spec.template.json")
fileFields={"bootstrapSHA256":"control_bootstrap.py","cancelReaderSHA256":"cancel_native.py","closureReaderSHA256":"read_native_closure.py","launcherSHA256":"gcp_launcher.template.py"}
expectedLaunch.update(attempt=newAttempt,control=newControl,workspace=newW,allocationGCPPath=str(N/"candidate/outer/root-allocation.json"),controllerSHA256=sha(ctrl),nativeSpecSHA256=sha(read(N/"candidate/native-spec.json")),supervisorSHA256=sha(sup))
for k,n in fileFields.items():expectedLaunch[k]=sha(read(N/"candidate/outer"/n))
for k,n in [("controller","root-controller-source-review-r1.json"),("outer","root-whole-outer-source-review-r1.json")]:expectedLaunch["reviewInputs"][k]["path"]=str(N/n)
expectedLaunch["reviewInputs"]["current-held-peer-envelopes"]={k:delivery["sourceOnlyCurrentRole"][k] for k in ["path","sha256"]}
expectedLaunch["reviewInputs"]["original-baseline-disposition"]={k:baseline[k] for k in ["path","sha256"]}
assert launch==expectedLaunch and len(launch["reviewInputs"])==6
lt=read(O/"candidate/outer/gcp_launcher.template.py").decode()
oldRel=str(O.relative_to(B));newRel=str(N.relative_to(B))
replacements=[("'"+oldRel+"/candidate/outer'","'"+newRel+"/candidate/outer'"),("'"+oldRel+"/candidate'","'"+newRel+"/candidate'"),(oldW,newW),(oldCS,sha(ctrl)),(oldAttempt,newAttempt),('control=CONTROL_ROOT+"/candidate-r1"','control=CONTROL_ROOT+"/candidate-r5"')]
oldLaunch=js(O/"candidate/outer/launch-spec.template.json")
for k in ["nativeSpecSHA256","supervisorSHA256","bootstrapSHA256","cancelReaderSHA256","closureReaderSHA256"]:replacements.append((oldLaunch[k],launch[k]))
replacements.append(("expected_reviews="+json.dumps(oldLaunch["reviewInputs"],sort_keys=True,separators=(",",":")),"expected_reviews="+json.dumps(expectedLaunch["reviewInputs"],sort_keys=True,separators=(",",":"))))
for a,b in replacements:lt=replace(lt,a,b)
assert lt.encode()==read(N/"candidate/outer/gcp_launcher.template.py")
assert 'for name,item in expected_reviews.items():assert digest(plain(item["path"],MIB))==item["sha256"],name' in lt
groups=[]
for idx,group in [(0,"native"),(1,"supervisor"),(2,"bootstrap"),(3,"closure"),(4,"cancel"),(9,"launcher")]:
 c=f["wholeForwardReverseChains"][idx];a=funcs(read(c["origin"]["path"]));b=funcs(read(c["target"]["path"]));assert set(a)==set(b)
 changed=sorted(k for k in a if a[k]!=b[k]);expected=next(x for x in f["functionGroups"] if x["group"]==group)
 assert len(a)==expected["count"] and changed==expected["changedOnly"]
 groups.append({"group":group,"count":len(a),"changedOnly":changed,"allOtherFunctionsRawEqual":True,"functionBodies":{k:{"beforeSHA256":sha(a[k].encode()),"afterSHA256":sha(b[k].encode())} for k in a}})
af=funcs(read(f["author"]["path"]));of=funcs(read(f["originalAuthor"]["path"]))
for name in f["nineAuthorHelpersExact"]:assert af[name]==of[name]
packet=json.loads(gzip.decompress(read(R/"complete-root-fixed-six-body-packet-r1.private.json.gz",{"bytes":40122,"sha256":"16e56fe7afcfa3c528f4eb82d6a96e2fdca5a998891b260a7ef16b8f55c2dcbd"})))
assert packet["fixedSource"]=="bc989806d62954fb47cd7e231be5f0105a11d90c" and packet["allCompleteAPIBodiesComparedExactly"]
gitRows=[]
for x in packet["rows"]:
 row=x["row"];v=x["result"];b=read(row["path"],row)
 assert x["fullBodyComparedInToolRuntime"] and b==v["content"].encode() and blob(b)==v["sha"]==row["gitBlobSHA"]
 gitRows.append({**row,"publicPath":x["path"],"completeOriginalLocalBodyEqual":True})
assert len(gitRows)==6 and sum(x["bytes"] for x in gitRows)==139759
for path in [N/"candidate/outer/root-allocation.json",N/"candidate/outer/launch-spec.json",N/"candidate/outer/execution-bound-r1",N/"root-controller-source-review-r1.json",N/"root-whole-outer-source-review-r1.json"]:
 assert not path.exists(),str(path)
for path,row in list(SEEN.items()):read(path,row)
proof={"schema":"pinkha-root-independent-original-bookmark-candidate-r5-mechanical-review/1","atUTC":datetime.datetime.now(datetime.timezone.utc).isoformat(),"reviewer":"agent-47d24eb4e77347f6a89ad79ed46edd17","conversation":"conv-255b921ab603498188a57fe1ea49dfdb","fixedSourceCommit":packet["fixedSource"],"sourceFreeze":meta(fpath),"uniqueFullInputCount":len(SEEN),"uniqueFullInputBytes":sum(x["bytes"] for x in SEEN.values()),"uniqueFullInputs":sorted(SEEN.values(),key=lambda x:x["path"]),"all481ProtectedOriginalsUnchanged":True,"all21ImmutableCopiesCompleteEqual":True,"wholeForwardReverseChains":chains,"independentlyExpectedCompletePythonMappings":True,"independentlyExpectedCompleteJSONMappings":True,"rootFrozenControllerMappings":[{"before":a,"after":b} for a,b in rootControllerMappings],"rootFrozenSupervisorMappings":[{"before":a,"after":b} for a,b in rootSupervisorMappings],"functionGroups":groups,"nineOriginalAuthorHelpersRawEqual":f["nineAuthorHelpersExact"],"component":{"allFiveActualInputs":actualFive,"sourceInputBytes":80840,"methods":methods,"all15OriginalFixtureMethods":True,"nativeCommand":component["nativeCommand"],"originalCandidateProductAndProtocolAndManifestUnchanged":True},"baselineDisposition":baseline,"baselineBoundInOriginalSpecAllocationAndGenericLauncherReview":True,"allSixFullReviewIdentitiesRequiredBeforeLaunch":True,"freshRootFixedGitBodies":gitRows,"freshRootFixedGitBodyCount":6,"freshRootFixedGitBytes":139759,"fixedGitRetentionProvenance":packet["bodyRetentionProvenance"],"wrapperMemoryLimitMiB":24,"wholeCandidate24MiBAcceptance":"NOT_RUN","actualAllocationAndLaunchAbsent":True,"MacActions":0,"Native":0,"parserReplays":0,"publicationClassification":"Own review metadata/source only; private canonical raw bodies were fully checked and never embedded.","status":"COMPLETE_ORIGINAL_CANDIDATE_R5_SOURCE_BINDING_CLEAR"}
target=R/"root-complete-original-bookmark-candidate-r5-mechanical-review-r1.json"
data=(json.dumps(proof,ensure_ascii=False,indent=2,sort_keys=True)+"\n").encode()
with target.open("xb") as q:q.write(data)
print(json.dumps({"proof":{"path":str(target),"bytes":len(data),"sha256":sha(data)},"uniqueFullInputCount":proof["uniqueFullInputCount"],"uniqueFullInputBytes":proof["uniqueFullInputBytes"],"protected":481,"immutable":21,"chains":12,"functions":[{"group":g["group"],"count":g["count"],"changedOnly":g["changedOnly"]} for g in groups],"componentBytes":80840,"methods":len(methods),"fixedGitBytes":139759,"Native":0,"MacActions":0,"status":proof["status"]}))
