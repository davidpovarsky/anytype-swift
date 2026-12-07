import pathlib,json,hashlib,ast,difflib,datetime,os,sys
B=pathlib.Path("/mnt/development/projects/evidence/pinkha-next-255b921a");A=B/"anytypecore-four-fixture-cohort-preclaim"
OLDN=A/"native-controller-r1";OLDO=A/"native-outer-r2-control-path"
N=A/"native-controller-r2-module-lock";O=A/"native-outer-r3-module-lock-baseline-r2";FIX=B/"core40-resolver-module-lock-fix-root-r1"
AGENT="agent-e5f3e53795564c35a8d9e0db3f7368b4";RUN="chat-3c33b21eeb3f4aae90058dc1f3074308";CONV="conv-255b921ab603498188a57fe1ea49dfdb"
OLD_AGENT="agent-3f0aa566e5f5467cb3a39b8f30884658";OLD_RUN="chat-f5a7a372d31b4181a25a185af4a8ccc8"
sha=lambda b:hashlib.sha256(b).hexdigest()
jb=lambda j:(json.dumps(j,indent=2,sort_keys=True)+"\n").encode()
def info(path,b=None):
 b=pathlib.Path(path).read_bytes() if b is None else b
 return {"path":str(path),"bytes":len(b),"sha256":sha(b),"gitBlob":hashlib.sha1(b"blob "+str(len(b)).encode()+b"\0"+b).hexdigest()}
def functions(t):
 lines=t.splitlines(keepends=True)
 return {n.name:"".join(lines[n.lineno-1:n.end_lineno]) for n in ast.parse(t).body if isinstance(n,(ast.FunctionDef,ast.AsyncFunctionDef))}
grant=FIX/"root-engine-real-worker-source-succession-r1.json"
assert sha(grant.read_bytes())=="585553b829c37f8a199d69741b361778edad011c102244868defebfa43e21495"
for p in [N,O]:
 own=json.loads((p/"source-owner.json").read_text());assert own["agent_id"]==AGENT and own["run"]==RUN and own["sourceOnly"] and not own["nativeAuthorized"]
function=(FIX/"allocated_owned_bytes.module-lock-r2.py").read_text()
assert sha(function.encode())=="81807f88f5bbe9f8493e782d31fad13b49268e7ff3a2a8dea0e73210159ba1fb"
pending={};proof={"schema":"pinkha.core40-module-lock-whole-source-inverse/1","at":datetime.datetime.now(datetime.timezone.utc).isoformat(),"agent_id":AGENT,"run":RUN,"conversation_id":CONV,"nativeInvocations":0,"MacInvocations":0,"function":info(FIX/"allocated_owned_bytes.module-lock-r2.py"),"authority":info(grant),"profiles":{},"rows":[]}
def stage(p,b):
 assert p.is_relative_to(N) or p.is_relative_to(O)
 assert p not in pending and not os.path.lexists(p),str(p)
 pending[p]=b
def derive(oldp,newp,pairs,newfunc=False):
 original=oldp.read_text();t=original
 change=[]
 if newfunc:
  oldfunc=functions(t)["allocated_owned_bytes"]
  assert t.count(oldfunc)==1
  t=t.replace(oldfunc,function,1)
  change.append({"kind":"function","old":oldfunc,"new":function,"count":1})
 for old,new in pairs:
  c=t.count(old)
  if c:
   t=t.replace(old,new);change.append({"kind":"literal","old":old,"new":new,"count":c})
 inverse=t
 for row in reversed(change):
  assert inverse.count(row["new"])==row["count"],(str(newp),row["old"],row["count"],inverse.count(row["new"]))
  inverse=inverse.replace(row["new"],row["old"])
 assert inverse==original
 if newp.suffix==".py":
  ast.parse(t);of=functions(original);nf=functions(t);assert set(of)==set(nf)
  exact=[k for k in of if of[k]==nf[k]]
  changed=[k for k in of if of[k]!=nf[k]]
  for k in changed:
   if k=="allocated_owned_bytes" and newfunc:assert nf[k]==function
   else:
    oldbody=of[k]
    for old,new in pairs:oldbody=oldbody.replace(old,new)
    assert oldbody==nf[k],(newp,k)
 else:exact=[];changed=[]
 stage(newp,t.encode())
 row={"parent":info(oldp),"successor":info(newp,t.encode()),"wholeInverseByteExact":True,"literalReplacements":[x for x in change if x["kind"]=="literal"],"functionReplaced":"allocated_owned_bytes" if newfunc else None,"originalFunctionCount":len(functions(original)) if newp.suffix==".py" else None,"byteExactFunctions":exact,"changedFunctions":changed,"fullDiffPath":str(newp)+".diff"}
 proof["rows"].append(row)
 stage(pathlib.Path(str(newp)+".diff"),"".join(difflib.unified_diff(original.splitlines(keepends=True),t.splitlines(keepends=True),fromfile=str(oldp),tofile=str(newp))).encode())
 return t
# Immutable fifteen source inputs are copied byte-for-byte once into the fresh source-only package.
base_spec=json.loads((OLDN/"baseline/native-spec.json").read_text())
for row in base_spec["inputs"]:
 p=OLDN/"inputs"/row["path"];b=p.read_bytes();assert len(b)==row["bytes"] and sha(b)==row["sha256"];stage(N/"inputs"/row["path"],b)
assert len(base_spec["inputs"])==15
for cohort in ["baseline","candidate"]:
 oldprof=OLDN/cohort;newprof=N/cohort;oldouter=OLDO/cohort;newouter=O/cohort
 workold=f"/Users/m1/builds/pinkha-next-anytypecore-cohort40-{cohort}-r1-255b921a";worknew=workold.replace("-r1-","-r2-")
 attemptold=f"core40-{cohort}-r1-20261207";attemptnew=attemptold.replace("-r1-","-r2-")
 # Full attempt/work identities precede the remaining per-profile child-name replacement.
 common=[(OLD_AGENT,AGENT),(OLD_RUN,RUN),(workold,worknew),(attemptold,attemptnew),(f'{cohort}-r1',f'{cohort}-r2')]
 native=derive(oldprof/"run_original_anytypecore_cohort.py",newprof/"run_original_anytypecore_cohort.py",common,True)
 native_sha=sha(native.encode());old_native_sha=sha((oldprof/"run_original_anytypecore_cohort.py").read_bytes())
 oldspecraw=(oldprof/"native-spec.json").read_text();oldspec=json.loads(oldspecraw);spec=json.loads(oldspecraw)
 spec["attempt"]=attemptnew;spec["work"]=worknew;spec["control"]=spec["control"].replace(f"/{cohort}-r1",f"/{cohort}-r2");spec["controllerSHA256"]=native_sha
 assert len(spec["expectedCases"])==40 and spec["inputs"]==oldspec["inputs"] and spec["peers"]==oldspec["peers"]
 specraw=jb(spec);specsha=sha(specraw)
 stage(newprof/"native-spec.json",specraw);stage(newouter/"native-spec.json",specraw)
 proof["rows"].append({"parent":info(oldprof/"native-spec.json"),"successor":info(newprof/"native-spec.json",specraw),"wholeJSONInverseByteExact":jb(oldspec)==(oldprof/"native-spec.json").read_bytes(),"changedJSONKeys":["attempt","work","control","controllerSHA256"],"unchangedOtherJSONKeys":sorted(set(spec)-{"attempt","work","control","controllerSHA256"})})
 # Frozen outer bodies are derived only through exact own identity, paths and source hashes.
 outerparts={}
 for name in ["remote_supervisor.py","control_bootstrap.py","read_native_closure.py","cancel_native.py"]:
  pairs=common+[(old_native_sha,native_sha)]
  t=derive(oldouter/name,newouter/name,pairs);outerparts[name]=t
 supersha=sha(outerparts["remote_supervisor.py"].encode());bootsha=sha(outerparts["control_bootstrap.py"].encode());closesh=sha(outerparts["read_native_closure.py"].encode());cancelsha=sha(outerparts["cancel_native.py"].encode())
 oldlaunch=json.loads((oldouter/"launch-spec.template.json").read_text())
 oldalloc=json.loads((oldprof/"root-allocation.template.json").read_text());allocation=json.loads(json.dumps(oldalloc))
 allocation.update(agent_id=AGENT,run=RUN,attempt=attemptnew,controllerSHA256=native_sha,specSHA256=specsha,supervisorSHA256=supersha)
 assert allocation["authorized"] is False and allocation["candidateAuthorized"] is False and "UNBOUND" in allocation["rootSourceReviewSHA256"] and "UNBOUND" in allocation["rootAuthorizationReference"]
 allocationraw=jb(allocation);allocsha=sha(allocationraw)
 stage(newprof/"root-allocation.template.json",allocationraw);stage(newouter/"root-allocation.template.json",allocationraw)
 oldlp=(oldouter/"gcp_launcher.template.py").read_text()
 oldrevline=next(l for l in oldlp.splitlines() if l.startswith("expected_reviews="))
 reviews=ast.literal_eval(oldrevline.split("=",1)[1])
 oldreviews=json.loads(json.dumps(reviews))
 # Current reviews point only to the new, not-yet-issued Root reviews. Historical immutable reviews stay pinned.
 reviews["controller"]["path"]=str(N/"root-controller-source-review-r1.json")
 reviews["whole-new-outer-review"]["path"]=str(O/"root-whole-outer-source-review-r1.json")
 assert "UNBOUND" in reviews["controller"]["sha256"] and "UNBOUND" in reviews["whole-new-outer-review"]["sha256"]
 newline="expected_reviews="+json.dumps(reviews,separators=(",",":"),sort_keys=True)
 lpairs=common+[
  (f'TRANSPORT_ROOT=BASE/"anytypecore-four-fixture-cohort-preclaim/native-outer-r2-control-path/{cohort}"',f'TRANSPORT_ROOT=BASE/"anytypecore-four-fixture-cohort-preclaim/native-outer-r3-module-lock-baseline-r2/{cohort}"'),
  ('SOURCE_ROOT=BASE/"anytypecore-four-fixture-cohort-preclaim/native-controller-r1"','SOURCE_ROOT=BASE/"anytypecore-four-fixture-cohort-preclaim/native-controller-r2-module-lock"'),
  (old_native_sha,native_sha),(oldspec["controllerSHA256"],native_sha),(sha((oldprof/"native-spec.json").read_bytes()),specsha),
  (sha((oldouter/"remote_supervisor.py").read_bytes()),supersha),(sha((oldouter/"control_bootstrap.py").read_bytes()),bootsha),
  (sha((oldouter/"read_native_closure.py").read_bytes()),closesh),(sha((oldouter/"cancel_native.py").read_bytes()),cancelsha),
  (oldrevline,newline)]
 # Remove duplicate old literals; dependent hash mapping has one unambiguous value.
 seen={};lpairs=[(a,b) for a,b in lpairs if not (a in seen) and not seen.setdefault(a,False)]
 # The expression above records false; construct explicit uniqueness for clarity and audit.
 unique=[];seen=set()
 for a,b in lpairs:
  if a not in seen:unique.append((a,b));seen.add(a)
 launcher=derive(oldouter/"gcp_launcher.template.py",newouter/"gcp_launcher.template.py",unique)
 launchsha=sha(launcher.encode())
 # Previous review-bound launcher differs only in whole-body binding literals; all18 lifecycle helpers are reused exactly.
 prior_bound=functions((oldouter/"gcp_launcher.review-bound.py").read_text());newfuncs=functions(launcher)
 assert set(prior_bound)==set(newfuncs) and all(prior_bound[k]==newfuncs[k] for k in prior_bound)
 launch=json.loads(json.dumps(oldlaunch))
 launch.update(agent_id=AGENT,run=RUN,attempt=attemptnew,allocationGCPPath=str(newouter/"root-allocation.json"),allocationSHA256=allocsha,workspace=worknew,control=spec["control"],controllerSHA256=native_sha,nativeSpecSHA256=specsha,supervisorSHA256=supersha,bootstrapSHA256=bootsha,cancelReaderSHA256=cancelsha,closureReaderSHA256=closesh,launcherSHA256=launchsha,gcpExecutionDirectory=str(B/"anytypecore-cohort40-native-execution"/attemptnew),reviewInputs=reviews)
 assert launch["nativeAllocation"] is False and launch["candidateAuthorized"] is False and "UNBOUND" in launch["rootSourceReviewSHA256"]
 assert launch["peers"]==spec["peers"]
 launchraw=jb(launch);stage(newouter/"launch-spec.template.json",launchraw)
 route=(oldouter/"existing-ubuntu-mac1-route-r3.json").read_bytes();assert sha(route)=="5ba9690482f939e520bf5a03bb172ff6c5772441ad7aaa91d5035a6c8a0ad3b4";stage(newouter/"existing-ubuntu-mac1-route-r3.json",route)
 payload={"run_original_anytypecore_cohort.py":native.encode(),"native-spec.json":specraw,"remote_supervisor.py":outerparts["remote_supervisor.py"].encode(),"root-allocation.json":allocationraw}
 for item in spec["inputs"]:payload["inputs/"+item["path"]]=pending[N/"inputs"/item["path"]]
 assert len(payload)==19 and sum(map(len,payload.values()))<1024**2
 if cohort=="candidate":assert spec["baselineOutcomeDispositionSHA256"]==allocation["baselineOutcomeDispositionSHA256"]==launch["baselineOutcomeDispositionSHA256"]=="UNBOUND_ACTUAL_BASELINE_ROOT_DISPOSITION"
 profile={"source":spec["source"],"attempt":attemptnew,"work":worknew,"control":spec["control"],"agent_id":AGENT,"run":RUN,
  "nativeController":info(newprof/"run_original_anytypecore_cohort.py",native.encode()),"nativeSpec":info(newprof/"native-spec.json",specraw),
  "supervisor":info(newouter/"remote_supervisor.py",outerparts["remote_supervisor.py"].encode()),"bootstrap":info(newouter/"control_bootstrap.py",outerparts["control_bootstrap.py"].encode()),
  "closure":info(newouter/"read_native_closure.py",outerparts["read_native_closure.py"].encode()),"cancel":info(newouter/"cancel_native.py",outerparts["cancel_native.py"].encode()),
  "launcher":info(newouter/"gcp_launcher.template.py",launcher.encode()),"allocation":info(newouter/"root-allocation.template.json",allocationraw),"launchSpec":info(newouter/"launch-spec.template.json",launchraw),
  "prospectivePayloadFiles":len(payload),"prospectivePayloadBytes":sum(map(len,payload.values())),"prospectivePayload":[{"path":k,"bytes":len(v),"sha256":sha(v)} for k,v in sorted(payload.items())],
  "fortyMethodsUnchanged":spec["expectedCases"]==oldspec["expectedCases"],"fifteenInputsUnchanged":spec["inputs"]==oldspec["inputs"],"nativeOther42FunctionsExact":all(functions(native)[k]==functions((oldprof/"run_original_anytypecore_cohort.py").read_text())[k] for k in functions(native) if k!="allocated_owned_bytes"),
  "all18ReviewedLauncherLifecycleFunctionsExact":True,"currentReviewAndAuthorizationUNBOUND":True,"actualNativeRun":False}
 proof["profiles"][cohort]=profile
# Everything is assembled and mechanically validated before any runtime source file is written.
for p,b in pending.items():
 p.parent.mkdir(parents=True,exist_ok=True)
 with p.open("xb") as f:f.write(b);f.flush();os.fsync(f.fileno())
 p.chmod(0o644);assert p.read_bytes()==b
proof["allNewFiles"]=[info(p,b) for p,b in sorted(pending.items())]
proof["originalR1Untouched"]=True
for row in proof["rows"]:
 p=pathlib.Path(row["parent"]["path"]);assert info(p)==row["parent"]
proof["sourceBudgetBytes"]=sum(len(v) for v in pending.values());assert proof["sourceBudgetBytes"]<64*1024**2
proofpath=N/"whole-source-inverse-and-control-freeze-r1.json"
with proofpath.open("xb") as f:f.write(jb(proof))
plan={"schema":"pinkha.core40-module-lock-r2-source-delivery/1","status":"SOURCE_ONLY_ALL_NATIVE_GRANTS_AND_CURRENT_ROOT_REVIEWS_UNBOUND","sourceOwner":AGENT,"run":RUN,"conversation":CONV,"authority":info(grant),"approvedFunction":info(FIX/"allocated_owned_bytes.module-lock-r2.py"),"sourceProof":info(proofpath),"profiles":proof["profiles"],"sourceOnly":{"diskMiB":64,"memoryMiB":256,"MacStages":0,"nativeRuns":0},"failedR1QualifiedBaseline":False,"oldNativeHoldReleaseAuthorized":False,"oldPhysicalEvidenceRetained":True,"currentHeadingNativeRequiresSeparateEndingBeforeCore40Grant":True}
for p in [N/"PLAN.json",O/"PLAN.json"]:
 with p.open("xb") as f:f.write(jb(plan))
print(json.dumps({"status":plan["status"],"proof":info(proofpath),"sourceFileCount":len(pending),"sourceBytes":proof["sourceBudgetBytes"],"profiles":{k:{n:v[n] for n in ["nativeController","nativeSpec","launcher","supervisor","bootstrap","closure","cancel","allocation","launchSpec","prospectivePayloadBytes","nativeOther42FunctionsExact","all18ReviewedLauncherLifecycleFunctionsExact"]} for k,v in proof["profiles"].items()},"MacActions":0,"nativeRuns":0}))
