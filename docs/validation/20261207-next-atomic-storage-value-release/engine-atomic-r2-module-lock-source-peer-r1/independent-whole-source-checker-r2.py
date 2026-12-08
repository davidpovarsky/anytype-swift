from pathlib import Path
import ast,datetime,hashlib,json,os,re,stat,sys
BASE=Path("/mnt/development/projects/evidence/pinkha-next-255b921a")
A=BASE/"atomic-storage-release-preclaim";N=A/"native-acceptance-source-r2-module-lock";O=A/"native-outer-r2-module-lock"
E=BASE/"engine-atomic-r2-module-lock-source-peer-r1"
seen={}
def sha(b):return hashlib.sha256(b).hexdigest()
def blob(b):return hashlib.sha1(b"blob "+str(len(b)).encode()+b"\0"+b).hexdigest()
def ident(s):return [s.st_dev,s.st_ino,s.st_mode,s.st_uid,s.st_gid,s.st_size,s.st_mtime_ns]
def read(p,size=None,digest=None,git=None):
 p=Path(p);s=p.lstat();assert stat.S_ISREG(s.st_mode) and not p.is_symlink()
 b=p.read_bytes();assert len(b)==s.st_size and ident(s)==ident(p.lstat())
 if size is not None:assert len(b)==size,(str(p),len(b),size)
 if digest is not None:assert sha(b)==digest,(str(p),sha(b),digest)
 if git is not None:assert blob(b)==git,(str(p),blob(b),git)
 seen[str(p)]={"path":str(p),"bytes":len(b),"sha256":sha(b),"gitBlob":blob(b),"identity":ident(s)}
 return b
def bound(row):return read(row["path"],row["bytes"],row["sha256"],row.get("gitBlob"))
def funcs(b):
 s=b.decode();t=ast.parse(s)
 return {n.name:ast.get_source_segment(s,n).encode() for n in t.body if isinstance(n,(ast.FunctionDef,ast.AsyncFunctionDef))}
def indices(b,needle):
 assert needle
 out=[];start=0
 while True:
  k=b.find(needle,start)
  if k<0:return out
  out.append(k);start=k+len(needle)
def inverse(old,new,steps):
 cur=old
 for step in steps:
  assert len(cur)==step["beforeBytes"] and sha(cur)==step["beforeSHA256"]
  x=step["old"].encode();y=step["new"].encode()
  assert indices(cur,x)==step["oldByteOffsets"] and len(step["oldByteOffsets"])==step["occurrences"]
  cur=cur.replace(x,y)
  assert len(cur)==step["afterBytes"] and sha(cur)==step["afterSHA256"]
  assert indices(cur,y)==step["newByteOffsets"] and len(step["newByteOffsets"])==step["occurrences"]
 assert cur==new
 for step in reversed(steps):
  assert len(cur)==step["afterBytes"] and sha(cur)==step["afterSHA256"]
  x=step["old"].encode();y=step["new"].encode()
  assert indices(cur,y)==step["newByteOffsets"]
  cur=cur.replace(y,x)
  assert len(cur)==step["beforeBytes"] and sha(cur)==step["beforeSHA256"]
  assert indices(cur,x)==step["oldByteOffsets"]
 assert cur==old
def semantic(a,b,p=""):
 if type(a)!=type(b):return [{"path":p,"before":a,"after":b}]
 if isinstance(a,dict):
  assert set(a)==set(b),(p,"JSON key set changed")
  out=[]
  for k in sorted(a):out+=semantic(a[k],b[k],p+"/"+k)
  return out
 if isinstance(a,list):
  assert len(a)==len(b),(p,"JSON list length changed")
  out=[]
  for i,(x,y) in enumerate(zip(a,b)):out+=semantic(x,y,p+"/"+str(i))
  return out
 return [] if a==b else [{"path":p,"before":a,"after":b}]
Fpath=N/"whole-source-inverse-and-control-freeze-r1.json"
F=json.loads(read(Fpath,280680,"801b391bfabe881da1665655665f68306da47f0cc8e44a51e683185fa974a1a5"))
assert F["agent_id"]=="agent-8af61d3d52e94198b2d2a0e250635bbb" and F["run"]=="chat-f4487ab8e6b34c8dabbdda5d676e76ed"
assert F["status"]=="SOURCE_IMPLEMENTED_FROZEN_UNBOUND_NO_MAC_NO_NATIVE"
assert len(F["allFrozenControls"])==len(F["wholeSourceInverses"])==42
assert sum(x["bytes"] for x in F["allFrozenControls"])==1367435
assert {x["path"] for x in F["allFrozenControls"]}=={x["successor"]["path"] for x in F["wholeSourceInverses"]}
grant=json.loads(bound(F["grant"]));amendment=json.loads(bound(F["validateControlsAmendment"]))
assert F["grant"]["sha256"]=="e7b6d067dce491edfc917c3b7c19140f523bd7c038ebacf47bcc95104b26f7be"
assert F["validateControlsAmendment"]["sha256"]=="53f231e362b04a758a5cddfb77da8d5ccf2da405866b6c209673e55301767326"
assert grant["ownerAgent"]==F["agent_id"] and grant["ownerRun"]==F["run"]
assert grant["MacCommandsAuthorized"] is False and grant["newNativeAllocation"]==[0,0]
assert amendment["nativeAuthorization"] is False
oldRootPath=A/"native-acceptance-source-r1/root-complete-native-source-review-r1.json"
oldRoot=json.loads(read(oldRootPath,25818,"6bc9ff4815799e71a7b165b45a695300a7e02b7c8b29ddbff7639b4f5b9c3147"))
assert oldRoot["status"]=="SOURCE_CLEAR_UNBOUND_NO_NATIVE_ALLOCATION" and oldRoot["nativeInvocations"]==0
assert len(F["oldOriginalInventory"])==85
for row in F["oldOriginalInventory"]:bound(row)
for row in F["allFrozenControls"]:bound(row)
rootSampler=bound(F["sampler"]["root"]);adapted=bound(F["sampler"]["adapted"])
assert len(rootSampler)==5715 and sha(rootSampler)=="81807f88f5bbe9f8493e782d31fad13b49268e7ff3a2a8dea0e73210159ba1fb"
assert len(adapted)==5709 and sha(adapted)=="c6761ff7a9474acf2219df40361779907eecb303ead595ed9663e58710e27d30"
assert [(s["old"],s["new"],s["occurrences"]) for s in F["sampler"]["steps"]]==[
 ("original-native40","original-native10",1),(".anytypecore-cohort40-owner.json",".atomic-storage-owner.json",1)]
inverse(rootSampler,adapted,F["sampler"]["steps"])
inverseRows=[];functionRows=[]
for item in F["wholeSourceInverses"]:
 old=bound(item["original"]);new=bound(item["successor"])
 inverse(old,new,item["steps"])
 p=Path(item["successor"]["path"]);row={"original":item["original"],"successor":item["successor"],
 "kind":item["kind"],"operationCount":len(item["steps"]),"allIntermediateHashesOffsetsAndCountsExact":True,"wholeForwardAndReverseExact":True}
 inverseRows.append(row)
 if p.suffix!=".py":continue
 before=funcs(old);after=funcs(new);assert set(before)==set(after)
 changes=sorted(k for k in before if before[k]!=after[k])
 profile="baseline" if "/baseline/" in str(p) else "candidate"
 if p.name=="run_original_anytypecore_baseline.py":
  assert changes==["allocated_owned_bytes","validate_controls"]
  assert after["allocated_owned_bytes"]==adapted.rstrip(b"\n")
  oldSpec=json.loads(read(Path(item["original"]["path"]).parent/"native-spec.json"))
  newSpec=json.loads(read(p.parent/"native-spec.json"))
  changes2=[(oldSpec["control"],newSpec["control"]),(oldSpec["attempt"],newSpec["attempt"])]
  restored=after["validate_controls"]
  for x,y in changes2:
   assert restored.count(y.encode())==1;restored=restored.replace(y.encode(),x.encode())
  assert restored==before["validate_controls"]
  assert len(before)==(43 if profile=="baseline" else 44)
  if profile=="candidate":
   assert before["accepted_baseline_prerequisite"]==after["accepted_baseline_prerequisite"]
   validate=after["validate_controls"].decode()
   assert validate.index("accepted_baseline_prerequisite()")<validate.index("phase.mkdir(")
   assert 'reference=spec.get("baselinePrerequisite")' in after["accepted_baseline_prerequisite"].decode()
 else:assert not changes,(str(p),changes)
 if p.name=="gcp_launcher.py":assert len(before)==18
 if p.name=="remote_supervisor.py":assert len(before)==12
 if p.name=="control_bootstrap.py":assert len(before)==5
 if p.name=="read_native_closure.py":assert len(before)==5
 functionRows.append({"path":str(p),"profile":profile,"total":len(before),"changed":changes,
 "rawUnchanged":len(before)-len(changes),"allFunctions":[{"name":k,"originalSHA256":sha(before[k]),"successorSHA256":sha(after[k]),"rawUnchanged":before[k]==after[k]} for k in before]})
assert len(functionRows)==14
for record in F["functionProofs"]:
 match=[r for r in functionRows if r["profile"]==record["profile"] and Path(r["path"]).name==record["file"]]
 assert len(match)==1 and match[0]["total"]==record["total"] and match[0]["rawUnchanged"]==record["rawUnchanged"]
for recorded in F["jsonSemanticChanges"]:
 profile=recorded["profile"];name=recorded["file"]
 newPath=(N if name=="native-spec.json" else O)/profile/name
 oldPath=A/"native-acceptance-source-r1"/profile/name
 diffs=semantic(json.loads(read(oldPath)),json.loads(read(newPath)))
 assert diffs==recorded["allSemanticChanges"]
package=json.loads(read(N/"baseline/inputs/original-package-inputs.json"))
assert read(N/"baseline/inputs/original-package-inputs.json")==read(N/"candidate/inputs/original-package-inputs.json")
assert package["baseline"]=="523cfc1622fa9b7ea749fb4b95b0f8f6d614e771" and package["candidate"]=="e1d56f2a1474cb486e1acd475670470fe6b7be5a"
original={x["path"]:x["content"].encode() for x in package["originalBodies"]}
assert len(original)==len(package["originalBodies"])==68
fixture=package["newIdenticalFixture"];replacement=package["candidateOnlyReplacement"]
assert fixture["path"] not in original and replacement["path"] in original
assert fixture["bytes"]==27334 and fixture["sha256"]=="a95fa6ba97b995b37886c1f3f21af439f0e587ea5c220937fa5b4471a65c5946"
fixtureBody=fixture["content"].encode()
assert len(fixtureBody)==fixture["bytes"] and sha(fixtureBody)==fixture["sha256"] and blob(fixtureBody)==fixture["gitBlob"]
methods=sorted(re.findall(r"\bfunc (test\w+)\s*\(",fixtureBody.decode()));assert len(methods)==len(set(methods))==10
packageRows=[]
for profile,wantSize in [("baseline",150664),("candidate",150745)]:
 bodies=dict(original);bodies[fixture["path"]]=fixtureBody
 if profile=="candidate":bodies[replacement["path"]]=replacement["content"].encode()
 rows=package[profile+"Files"];assert len(bodies)==len(rows)==69 and set(bodies)==set(rows)
 for path,b in bodies.items():
  r=rows[path];assert len(b)==r["bytes"] and sha(b)==r["sha256"] and blob(b)==r["gitBlob"],path
 assert sum(len(x) for x in bodies.values())==wantSize
 ns=json.loads(read(N/profile/"native-spec.json"))
 assert ns["source"]==package[profile] and ns["originalPackage"]["phaseFiles"]==69 and ns["originalPackage"]["phaseBytes"]==wantSize
 assert sorted(ns["expectedCases"])==["AtomicStorageReleaseTests/"+m+"()" for m in methods]
 assert ns["methods"]==10 and ns["executionBinding"] is None and all(v is None for v in ns["sourceReview"].values())
 assert ns["resultPolicy"]["candidateAuthorized"] is False
 assert ns["dependencies"]["pins"]==3 and ns["dependencies"]["trackedEntries"]==1028
 futureDisposition={"bytes":None,"mode":"100644","path":"accepted-baseline-disposition.json","sha256":None}
 if profile=="candidate":
  assert len(ns["inputs"])==11 and ns["inputs"][-1]==futureDisposition
  boundInputs=ns["inputs"][:-1]
  assert not os.path.lexists(N/profile/"inputs"/futureDisposition["path"])
 else:
  assert len(ns["inputs"])==10 and all(r["path"]!="accepted-baseline-disposition.json" for r in ns["inputs"])
  boundInputs=ns["inputs"]
 assert len(boundInputs)==10 and len({r["path"] for r in boundInputs})==10
 for r in boundInputs:
  assert type(r["bytes"]) is int and r["bytes"]>0 and isinstance(r["sha256"],str) and len(r["sha256"])==64
  read(N/profile/"inputs"/r["path"],r["bytes"],r["sha256"])
 actual={str(p.relative_to(N/profile/"inputs")) for p in (N/profile/"inputs").rglob("*") if p.is_file()}
 assert actual=={r["path"] for r in boundInputs}
 al=json.loads(read(O/profile/"root-allocation.template.json"));ls=json.loads(read(O/profile/"launch-spec.template.json"))
 assert al["authorized"] is False and ls["nativeAllocation"] is False and ls["automaticRetry"] is False
 assert al["rootAuthorizationReference"] is None and ls["rootAuthorizationReference"] is None
 assert al["rootSourceReviewSHA256"] is None and ls["rootSourceReviewSHA256"] is None and ls["allocationSHA256"] is None
 assert ls["executionBinding"] is None and ns["peers"]==ls["peers"]
 assert al["candidateAuthorized"] is (profile=="candidate") and ls["candidateAuthorized"] is (profile=="candidate")
 assert not os.path.lexists(ls["allocationGCPPath"]) and not os.path.lexists(ls["gcpExecutionDirectory"])
 assert read(N/profile/"native-spec.json")==read(O/profile/"native-spec.json")
 native=read(N/profile/"run_original_anytypecore_baseline.py")
 assert sha(native)==ns["controllerSHA256"]==al["controllerSHA256"]==ls["controllerSHA256"]
 assert sha(read(N/profile/"native-spec.json"))==al["specSHA256"]==ls["nativeSpecSHA256"]
 assert ls["launcherSHA256"]==sha(read(O/profile/"gcp_launcher.py"))
 for field,name in [("supervisorSHA256","remote_supervisor.py"),("bootstrapSHA256","control_bootstrap.py"),("closureReaderSHA256","read_native_closure.py"),("cancelReaderSHA256","cancel_native.py")]:
  assert ls[field]==sha(read(O/profile/name))
 assert al["agent_id"]==ls["agent_id"]==F["agent_id"] and al["run"]==ls["run"]==F["run"]
 assert ls["attempt"]==ns["attempt"]==al["attempt"] and ns["work"]==ls["workspace"] and ns["control"]==ls["control"]
 launcher=read(O/profile/"gcp_launcher.py");tree=ast.parse(launcher)
 expectedNode=next(n.value for n in tree.body if isinstance(n,ast.Assign) and any(isinstance(t,ast.Name) and t.id=="expected_reviews" for t in n.targets))
 rv=ast.literal_eval(expectedNode);assert rv==ls["reviewInputs"]
 for label,r in rv.items():
  if r["sha256"] is not None:read(r["path"],digest=r["sha256"])
 for label in ["controller","whole-new-outer-review","atomic-product-fixture"]:assert rv[label]["sha256"] is None
 payload={"run_original_anytypecore_baseline.py":native,"native-spec.json":read(N/profile/"native-spec.json"),
 "remote_supervisor.py":read(O/profile/"remote_supervisor.py")}
 payload.update({"inputs/"+r["path"]:read(N/profile/"inputs"/r["path"]) for r in boundInputs})
 assert len(payload)==13 and sum(map(len,payload.values()))<1024**2
 if profile=="candidate":
  assert ns["baselinePrerequisite"] is None and ls["baselinePrerequisite"] is None
  assert al["baselineActualMethods"] is None and al["baselineDispositionSHA256"] is None
  assert rv["actual-baseline-disposition"]=={"path":None,"sha256":None}
  assert not (N/profile/"inputs/accepted-baseline-disposition.json").exists()
  assert b'assert len(fixed_inputs)==14' in launcher and b'assert len(payload_files)==15' in launcher
 else:
  assert b'assert len(fixed_inputs)==13' in launcher and b'assert len(payload_files)==14' in launcher
 packageRows.append({"profile":profile,"source":ns["source"],"files":69,"bytes":wantSize,"allEmbeddedBodiesSHA256AndGitBlobExact":True,
 "fixture":{k:v for k,v in fixture.items() if k!="content"},"expectedCases":ns["expectedCases"],
 "declaredInputCount":len(ns["inputs"]),"currentInputFiles":len(boundInputs),"futureDispositionDeclaration":futureDisposition if profile=="candidate" else None,"prospectiveCurrentPayloadFilesWithoutUnboundAllocation":13,"prospectiveCurrentPayloadBytes":sum(map(len,payload.values())),
 "futureRequiredBaselineInputAbsent":profile=="candidate","futureCompletePayloadFileCountIncludingActualGrant":15 if profile=="candidate" else 14,
 "sourceReviewNull":True,"executionBindingNull":True,"allocationAuthorized":False,"nativeAllocation":False,"candidateProfileMarker":profile=="candidate",
 "nativeResultPolicyCandidateAuthorized":False})
difference=[path for path in package["baselineFiles"] if package["baselineFiles"][path]!=package["candidateFiles"][path]]
assert difference==["Modules/AnytypeCore/AnytypeCore/Utils/AtomicStorage.swift"]
depsRaw=read(N/"baseline/inputs/original-dependency-git-map.json",216553,"f63e585e4308c82276910f8a1a9ea6d1fca0e715e3a64a40341519d78b5bd82c")
assert depsRaw==read(N/"candidate/inputs/original-dependency-git-map.json")
deps=json.loads(depsRaw);assert len(deps["consumedPins"])==len(deps["dependencies"])==3
assert deps["trackedEntries"]==1028 and deps["regularFiles"]==1026 and deps["literalSymlinks"]==2
assert sum(len(v["files"]) for v in deps["dependencies"].values())==1028
modes=[r["gitMode"] for v in deps["dependencies"].values() for r in v["files"].values()]
assert modes.count("120000")==2 and sum(m in ["100644","100755"] for m in modes)==1026
for name,v in deps["dependencies"].items():
 assert v["revision"]==deps["consumedPins"][name]["state"]["revision"]
 m=v["originalManifest"];b=m["content"].encode()
 assert len(b)==m["bytes"] and sha(b)==m["sha256"] and blob(b)==m["gitBlob"]
appRaw=read(N/"baseline/inputs/original-App-Package.resolved",21317,"3c30632004f2af9072f76d4cd8b4344a811027e8670cd2b6c500fc2c52d80cc9")
app=json.loads(appRaw);pins=app["pins"] if "pins" in app else app["object"]["pins"]
assert len(pins)==deps["originalAppPinEntries"]==80
public=json.loads(sys.argv[1]);assert len(public)==53 and sum(x["bytes"] for x in public)==1745220
for r in public:read(r["path"],r["bytes"],r["sha256"],r["gitBlob"])
read(N/"complete-public-source-readback-r1.json",57933,"535c0919580e09f1eac2f331c7b558234d9f00a4c763871d84ee791bf7319159")
for row in list(seen.values()):
 read(row["path"],row["bytes"],row["sha256"],row["gitBlob"])
 assert seen[row["path"]]["identity"]==row["identity"]
diagnosticPath=E/"preparation-schema-diagnostic-r1.json"
read(diagnosticPath,1698,"770f6c820817673df6831d47700a730500008442e9e2aa8652240b8433125050")
proof={"preparationSchemaDiagnostic":seen[str(diagnosticPath)],"schema":"pinkha-engine-independent-atomic-r2-whole-source-mechanical-review/1","atUTC":datetime.datetime.now(datetime.timezone.utc).isoformat(),
 "reviewerAgent":"agent-e5f3e53795564c35a8d9e0db3f7368b4","reviewerRun":"chat-3c33b21eeb3f4aae90058dc1f3074308",
 "conversationId":"conv-255b921ab603498188a57fe1ea49dfdb","state":"SOURCE_CLEAR_NATIVE_UNBOUND",
 "sourceFreeze":seen[str(Fpath)],"sourceGrant":F["grant"],"sourceAmendment":F["validateControlsAmendment"],"originalRootReview":seen[str(oldRootPath)],
 "completeOriginal85FilesUnchanged":True,"completeFrozen42ControlsUnchanged":True,"frozenControlBytes":1367435,
 "wholeIndexedForwardReverse":inverseRows,"functionGroups":functionRows,"nativeRawUnchangedCounts":{"baseline":41,"candidate":42},
 "twoNativeFunctionsChangedOnly":True,"nativeValidateControlsExactlyTwoOwnLiterals":True,"all18LauncherHelpersExactPerProfile":True,
 "allOtherOuterHelpersExact":True,"samplerRoot":F["sampler"]["root"],"samplerAdapted":F["sampler"]["adapted"],"samplerExactlyTwoConsumerLiterals":True,
 "wholeOriginalPackages":packageRows,"soleOriginalProductDifference":difference,
 "originalDependencyMap":{"pins":3,"entries":1028,"regularFiles":1026,"literalSymlinks":2,"fullAppPins":80,"sha256":sha(depsRaw),"currentPhysicalCheckoutQualified":False},
 "independentPublicFullBodies":public,"publicCommit":"dc5cbb731131109d1ca9788513f979118418c9d9","publicBytes":1745220,
 "fullProtectedInputsBeforeAfter":list(seen.values()),"fullProtectedInputCount":len(seen),"fullProtectedInputBytes":sum(r["bytes"] for r in seen.values()),
 "runtimeProgramsExecuted":False,"newRuntimeControlProbeRuns":0,"SwiftRuns":0,"NativeRuns":0,"MacActions":0,
 "ownershipAndBudget":"Own GCP read-only peer/source64MiB/256MiB; PDF writer retains Atomic source; Heading hold2624MiB/2304MiB unchanged.",
 "futureGates":["Bind actual current peer identities/evidence; historical Engine3f0 allowlist remains unchanged and does not establish current ownership or allocation.",
 "All current review/grant/execution fields are null and source-only. Candidate true flags are inert profile markers in both allocation and launch templates; native resultPolicy.candidateAuthorized is false.",
 "Candidate accepted-baseline-disposition.json is absent/null and must be supplied from a real complete original ten-method Root-qualified baseline before phase creation; no compile-only or zero-test substitute.",
 "Native requires separate exact Root review/binding, complete current custody/closure, fresh admission and one-use grant."]}
checker=Path(__file__).read_bytes();checkerPath=E/"independent-whole-source-checker-r2.py"
proof["checker"]={"path":str(checkerPath),"bytes":len(checker),"sha256":sha(checker)}
codec=sys.argv[2].encode();codecPath=E/"independent-public-body-sha256-codec-r1.js"
proof["independentPublicHashCodec"]={"path":str(codecPath),"bytes":len(codec),"sha256":sha(codec),"standardVectors":3,"method":"Full GitHub fetch_file strings independently encoded as UTF8 and SHA256-hashed; API Git blobs also exact."}
out=E/"independent-whole-source-mechanical-review-r1.json";outBytes=(json.dumps(proof,sort_keys=True,indent=2)+"\n").encode()
for p,b in [(checkerPath,checker),(codecPath,codec),(out,outBytes)]:
 with p.open("xb") as f:f.write(b)
 assert p.read_bytes()==b
print(json.dumps({"proof":{"path":str(out),"bytes":len(outBytes),"sha256":sha(outBytes)},"checker":proof["checker"],"codec":proof["independentPublicHashCodec"],
 "state":proof["state"],"fullProtectedInputCount":len(seen),"fullProtectedInputBytes":proof["fullProtectedInputBytes"],"wholeInverses":42,"pythonFunctionGroups":len(functionRows),"publicBodies":53,"publicBytes":1745220,
 "payloadProfiles":[{"profile":r["profile"],"currentFiles":r["prospectiveCurrentPayloadFilesWithoutUnboundAllocation"],"bytes":r["prospectiveCurrentPayloadBytes"],"futureFullWithGrant":r["futureCompletePayloadFileCountIncludingActualGrant"]} for r in packageRows]}))
