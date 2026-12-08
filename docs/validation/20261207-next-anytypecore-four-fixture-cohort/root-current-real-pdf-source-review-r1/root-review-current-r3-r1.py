import ast,datetime,hashlib,json,pathlib,stat,traceback
B=pathlib.Path("/mnt/development/projects/evidence/pinkha-next-255b921a")
A=B/"anytypecore-four-fixture-cohort-preclaim"
N=A/"native-controller-r3-current-pdf-identity"; O=A/"native-outer-r4-current-pdf-identity"
R=A/"root-current-real-pdf-source-review-r1"
OLD="agent-ebb7b5e133444fe2b05edab1e3730b6d"; NEW="agent-8af61d3d52e94198b2d2a0e250635bbb"
def sha(b):return hashlib.sha256(b).hexdigest()
def blob(b):return hashlib.sha1(b"blob "+str(len(b)).encode()+b"\0"+b).hexdigest()
def canon(x):return (json.dumps(x,indent=2,sort_keys=True)+"\n").encode()
def info(p):
 p=pathlib.Path(p); s=p.lstat(); assert stat.S_ISREG(s.st_mode) and not p.is_symlink(),str(p)
 b=p.read_bytes(); z=p.lstat()
 assert (s.st_dev,s.st_ino,s.st_size,s.st_mtime_ns,s.st_mode)==(z.st_dev,z.st_ino,z.st_size,z.st_mtime_ns,z.st_mode),str(p)
 return {"path":str(p),"bytes":len(b),"sha256":sha(b),"gitBlob":blob(b),"stat":[s.st_dev,s.st_ino,s.st_size,s.st_mtime_ns,s.st_mode]},b
before={}
def checked(m):
 q,b=info(m["path"])
 for k in ["bytes","sha256","gitBlob"]:
  if k in m:assert q[k]==m[k],(m["path"],k,q[k],m[k])
 if q["path"] in before:assert before[q["path"]]==q,(q["path"],"changed")
 else:before[q["path"]]=q
 return b
def functions(b):
 t=b.decode(); ls=t.splitlines(keepends=True)
 return {n.name:"".join(ls[n.lineno-1:n.end_lineno]) for n in ast.parse(t).body if isinstance(n,(ast.FunctionDef,ast.AsyncFunctionDef))}
def offsets(b,needle):
 assert needle
 a=[]; p=0
 while True:
  p=b.find(needle,p)
  if p<0:return a
  a.append(p); p+=len(needle)
def differences(a,b,p=()):
 if type(a)!=type(b):return [(p,a,b)]
 if isinstance(a,dict):
  assert set(a)==set(b),("JSON keys",p)
  return [x for k in a for x in differences(a[k],b[k],p+(k,))]
 if isinstance(a,list):
  assert len(a)==len(b),("JSON list lengths",p)
  return [x for i in range(len(a)) for x in differences(a[i],b[i],p+(i,))]
 return [] if a==b else [(p,a,b)]
def write(p,x):
 b=canon(x)
 with pathlib.Path(p).open("xb") as f:f.write(b)
 return info(p)[0]
try:
 fb=checked({"path":str(N/"whole-source-inverse-and-control-freeze-r1.json"),"sha256":"dea91f559786babb4dd73f579de5f58742ee98a2a4fcfdd48a5e26109455187f"})
 F=json.loads(fb); P=json.loads(checked({"path":str(N/"complete-public-source-readback-r1.json"),"sha256":"a223bc12fc1d917773e4a17ad51ed7c70947764f136a502017cd4811eecb4ab1"}))
 Q=json.loads(checked({"path":str(R/"complete-fixed-git-inputs-r1.json"),"sha256":"eed0ee5f02e6a3bdb96b78da36c6887c705e8a64b01d488303a0a5240ea2c5e5"}))
 assert len(Q)==6 and len(F["allNewFiles"])==51 and len(F["oldR2FullInventory"])==91 and len(F["completeWholeIndexedInverses"])==39
 direct=[]
 for q in Q:
  p=A/q["relative"];b=checked({"path":str(p),"gitBlob":q["gitBlob"]});assert b==q["content"].encode()
  direct.append({k:v for k,v in q.items() if k!="content"})
 for q in F["allNewFiles"]+F["oldR2FullInventory"]+F["retainedParentReviews"]:checked(q)
 assert sum(q["bytes"] for q in F["allNewFiles"])==1182542
 chainproof=[]
 for c in F["completeWholeIndexedInverses"]:
  a=checked(c["parent"]); target=checked(c["successor"]); b=a;steps=[]
  for s in c["steps"]:
   old=s["old"].encode();new=s["new"].encode()
   assert len(b)==s["beforeBytes"] and sha(b)==s["beforeSHA256"]
   assert b.count(old)==s["occurrences"] and offsets(b,old)==s["oldByteOffsets"]
   b=b.replace(old,new)
   assert len(b)==s["afterBytes"] and sha(b)==s["afterSHA256"]
   assert offsets(b,new)==s["newByteOffsets"]
   steps.append({k:v for k,v in s.items() if k not in ["old","new"]})
  assert b==target
  for s in reversed(c["steps"]):
   new=s["new"].encode();old=s["old"].encode()
   assert b.count(new)==s["occurrences"]
   b=b.replace(new,old)
   assert len(b)==s["beforeBytes"] and sha(b)==s["beforeSHA256"]
  assert b==a
  chainproof.append({"parent":c["parent"],"successor":c["successor"],"steps":steps,"forwardExact":True,"reverseExact":True})
 sampler=checked(F["function"]); assert sha(sampler)=="81807f88f5bbe9f8493e782d31fad13b49268e7ff3a2a8dea0e73210159ba1fb"
 funproof=[];jsonproof=[]
 for row in F["rows"]:
  a=checked(row["parent"]);b=checked(row["successor"])
  if row["successor"]["path"].endswith(".py"):
   x=functions(a);y=functions(b);assert set(x)==set(y);changed=[n for n in x if x[n]!=y[n]]
   assert len(x)==row["originalFunctionCount"] and changed==row["changedFunctions"]
   if row["successor"]["path"].endswith("/run_original_anytypecore_cohort.py"):
    assert len(x)==43 and changed==["validate_controls"]
    assert x["validate_controls"].count(OLD)==1 and y["validate_controls"]==x["validate_controls"].replace(OLD,NEW)
    assert y["allocated_owned_bytes"].encode()==sampler
   else:assert not changed
   funproof.append({"path":row["successor"]["path"],"functions":[{"name":n,"parentSHA256":sha(x[n].encode()),"currentSHA256":sha(y[n].encode()),"exact":x[n]==y[n]} for n in x],"changed":changed})
  else:
   x=json.loads(a);y=json.loads(b);d=differences(x,y)
   assert {p[0] for p,_,_ in d}=={"attempt","work","control","controllerSHA256","peers"}
   for p,v,w in d:
    if p[0]=="peers":assert p[-1]=="agent_id" and v==OLD and w==NEW
   jsonproof.append({"path":row["successor"]["path"],"changes":[{"path":list(p),"before":v,"after":w} for p,v,w in d]})
 author=functions(checked(F["authoringSource"]));oldauthor=functions(checked(F["originalAuthoringHelpers"]["source"]))
 for n in ["info","functions","stage","derive"]:assert author[n]==oldauthor[n]
 guardproof=[]
 oldouter=A/"native-outer-r3-module-lock-baseline-r2"
 for kind,source in [("baseline","b766e38a3f84b359d59e992eb513fbce54ee0e54"),("candidate","0af837576d9632f208adab56ce87892be64113cc")]:
  spec=json.loads((N/kind/"native-spec.json").read_bytes())
  alloc=json.loads((O/kind/"root-allocation.template.json").read_bytes())
  launch=json.loads((O/kind/"launch-spec.template.json").read_bytes())
  assert (N/kind/"native-spec.json").read_bytes()==(O/kind/"native-spec.json").read_bytes()
  assert (N/kind/"root-allocation.template.json").read_bytes()==(O/kind/"root-allocation.template.json").read_bytes()
  assert spec["methods"]==40 and spec["source"]==source and spec["resultPolicy"]["candidateAuthorized"] is False
  assert spec["sourceReview"]["newControllerReview"]=="UNBOUND_SEPARATE_ROOT_REVIEW_REQUIRED"
  assert alloc["authorized"] is False and alloc["candidateAuthorized"] is False and alloc["otherCohortAuthorized"] is False
  assert launch["nativeAllocation"] is False and launch["candidateAuthorized"] is False and launch["automaticRetry"] is False
  assert alloc["attempts"]==launch["attempts"]==1 and launch["outerTotalSeconds"]==2640
  assert alloc["rootSourceReviewSHA256"]==launch["rootSourceReviewSHA256"]=="UNBOUND_ROOT_CORE40_CONTROLLER_REVIEW"
  assert launch["rootAuthorizationReference"]==alloc["rootAuthorizationReference"]=="UNBOUND_SEPARATE_ROOT_NATIVE_GRANT"
  assert spec["peers"]==launch["peers"]
  pdf=next(p for p in spec["peers"] if p["label"]=="pdf")
  assert pdf["agent_id"]==NEW and [pdf["diskBytes"],pdf["memoryBytes"]]==[1241513984,1879048192]
  assert spec["nativeDiskBytes"]==alloc["nativeDiskBytes"]==2684354560 and spec["nativeMemoryBytes"]==2147483648
  assert spec["attempt"]==alloc["attempt"]==launch["attempt"]=="core40-"+kind+"-r3-20261208"
  if kind=="candidate":
   for x in [spec,alloc,launch]:assert x["baselineOutcomeDispositionSHA256"]=="UNBOUND_ACTUAL_BASELINE_ROOT_DISPOSITION"
  else:
   for x in [spec,alloc,launch]:assert x["baselineOutcomeDispositionSHA256"]=="NOT_REQUIRED_FOR_FIRST_BASELINE"
  for d in [N/kind,O/kind]:assert not (d/"qualified-baseline-disposition.json").exists()
  for filename,allowed in [
   ("root-allocation.template.json",{"attempt","controllerSHA256","specSHA256","supervisorSHA256","agent_id","run"}),
   ("launch-spec.template.json",{"agent_id","run","attempt","allocationGCPPath","allocationSHA256","workspace","control","controllerSHA256","nativeSpecSHA256","supervisorSHA256","bootstrapSHA256","cancelReaderSHA256","closureReaderSHA256","launcherSHA256","gcpExecutionDirectory","reviewInputs","peers"})
  ]:
   x=json.loads((oldouter/kind/filename).read_bytes());y=json.loads((O/kind/filename).read_bytes());d=differences(x,y)
   assert {p[0] for p,_,_ in d}<=allowed,(filename,[p for p,_,_ in d])
   for p,v,w in d:
    if p[0]=="peers":assert p[-1]=="agent_id" and v==OLD and w==NEW
    if p[0]=="reviewInputs":assert p[1] in ["controller","whole-new-outer-review"] and p[-1]=="path"
   guardproof.append({"profile":kind,"file":filename,"changes":[{"path":list(p),"before":v,"after":w} for p,v,w in d],"authorizationFalse":True,"qualifiedBaselineAbsent":True})
  inputs=[q for q in F["profiles"][kind]["prospectivePayload"] if q["path"].startswith("inputs/")]
  assert len(inputs)==15 and sum(q["bytes"] for q in inputs)==722766
 assert P["totalFullBodies"]==63 and len(P["files"])==63 and P["totalBytes"]==1775286
 for q in P["files"]:checked(q)
 after={p:info(p)[0] for p in before};assert before==after
 proof={"schema":"pinkha.root-complete-core40-r3-current-pdf-source-review/1","atUTC":datetime.datetime.now(datetime.timezone.utc).isoformat(),"conversation_id":"conv-255b921ab603498188a57fe1ea49dfdb","agent_id":"agent-47d24eb4e77347f6a89ad79ed46edd17","run":"chat-244d5457ef784b1384cfaa7e4fc4d880","verdict":"SOURCE_CLEAR_PENDING_INDEPENDENT_PDF_PEER_AND_EXACT_SOURCE_BINDING_NO_NATIVE","freeze":info(N/"whole-source-inverse-and-control-freeze-r1.json")[0],"rootFixedGitFullBodies":direct,"producer63PublicRowsRecomputedLocally":True,"rootDirectPublicFetches":6,"wholeRuntimeAndInputInverses":chainproof,"wholeFunctionProof":funproof,"nativeJSONProof":jsonproof,"inertGuardProof":guardproof,"unchangedOriginalAuthoringHelpers":["info","functions","stage","derive"],"preservedSampler":F["function"],"prior27FilesystemControlsReusedWithoutRerun":"f934a212beb04122cb30b9e4e082592511e8af7f0b5384ffb3ca4f71b8a51a47","nativeFunctionChange":"Exactly one old PDF identity literal per validate_controls; remaining42 functions including sampler/policy/capacity exact.","ledgerSemantics":"Existing capacity function remains byte-exact: all nonterminal obligations count before matching-agent incremental peer floors; no stale owner released.","currentHeadingHold":{"diskMiB":2624,"memoryMiB":2304,"endedDisposition":None,"newNativeBlocked":True},"earlierCore40R1":"Resolver PCM.lock failed, zero native test methods, not a qualified candidate baseline.","authorization":{"Mac":False,"Native":False,"candidate":False,"retry":False,"oldLedgerRelease":False,"cleanup":False},"retainedParentReviews":F["retainedParentReviews"],"protectedCompleteFiles":list(before.values()),"allProtectedFullBytesAndLstatStable":True,"runtimeImportedOrExecuted":False,"pythonSyntaxOnly":True}
 complete=write(R/"root-complete-source-review-r1.json",proof)
 outputs=[complete]
 for p,scope in [(N/"root-controller-source-review-r1.json","Native controller and exact fixtures"),(O/"root-whole-outer-source-review-r1.json","Full outer lifecycle and inert launch controls")]:
  outputs.append(write(p,{"schema":"pinkha.root-core40-current-pdf-source-scope-review/1","atUTC":proof["atUTC"],"conversation_id":proof["conversation_id"],"agent_id":proof["agent_id"],"run":proof["run"],"scope":scope,"verdict":proof["verdict"],"completeSourceReview":complete,"preservedSampler":F["function"],"profiles":F["profiles"],"authorization":proof["authorization"],"currentHeadingHold":proof["currentHeadingHold"],"binding":"Future exact source review digest binding only after peer; separate actual one-attempt Native grant required."}))
 print(json.dumps({"ok":True,"outputs":outputs,"wholeChains":39,"protectedFiles":len(before),"newFiles":51,"oldFiles":91,"rootFixedPublicBodies":6,"producerPublicBodiesLocallyChecked":63,"nativeRuns":0}))
except Exception:
 failure={"atUTC":datetime.datetime.now(datetime.timezone.utc).isoformat(),"traceback":traceback.format_exc(),"runtimeChanged":False,"nativeRuns":0}
 p=R/("root-checker-diagnostic-"+datetime.datetime.now(datetime.timezone.utc).strftime("%Y%m%dT%H%M%S")+".json");m=write(p,failure);print(json.dumps({"ok":False,"failure":m,"traceback":failure["traceback"]}));raise
