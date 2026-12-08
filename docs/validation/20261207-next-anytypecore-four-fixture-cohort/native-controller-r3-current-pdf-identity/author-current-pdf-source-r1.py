import pathlib,json,hashlib,ast,difflib,datetime,os,sys
B=pathlib.Path("/mnt/development/projects/evidence/pinkha-next-255b921a");A=B/"anytypecore-four-fixture-cohort-preclaim"
OLDN=A/"native-controller-r2-module-lock";OLDO=A/"native-outer-r3-module-lock-baseline-r2"
N=A/"native-controller-r3-current-pdf-identity";O=A/"native-outer-r4-current-pdf-identity";FIX=B/"core40-resolver-module-lock-fix-root-r1"
AGENT="agent-e5f3e53795564c35a8d9e0db3f7368b4";RUN="chat-3c33b21eeb3f4aae90058dc1f3074308";CONV="conv-255b921ab603498188a57fe1ea49dfdb"
OLD_PDF="agent-ebb7b5e133444fe2b05edab1e3730b6d";NEW_PDF="agent-8af61d3d52e94198b2d2a0e250635bbb"
sha=lambda b:hashlib.sha256(b).hexdigest()
jb=lambda j:(json.dumps(j,indent=2,sort_keys=True)+"\n").encode()
def info(path,b=None):
 b=pathlib.Path(path).read_bytes() if b is None else b
 return {"path":str(path),"bytes":len(b),"sha256":sha(b),"gitBlob":hashlib.sha1(b"blob "+str(len(b)).encode()+b"\0"+b).hexdigest()}
def functions(t):
 lines=t.splitlines(keepends=True)
 return {n.name:"".join(lines[n.lineno-1:n.end_lineno]) for n in ast.parse(t).body if isinstance(n,(ast.FunctionDef,ast.AsyncFunctionDef))}
grant=A/"root-current-real-pdf-identity-source-allocation-r1.json"
assert sha(grant.read_bytes())=="98177cd327e637341c898419b7ac113bd8acf63db4f9ac4d7695aebee247dc5a"
for p in [N,O]:
 own=json.loads((p/"source-owner.json").read_text());assert own["agent_id"]==AGENT and own["run"]==RUN and own["sourceOnly"] and not own["nativeAuthorized"]
function=(FIX/"allocated_owned_bytes.module-lock-r2.py").read_text()
assert sha(function.encode())=="81807f88f5bbe9f8493e782d31fad13b49268e7ff3a2a8dea0e73210159ba1fb"
old_inventory=[info(p) for root in [OLDN,OLDO] for p in sorted(root.rglob("*")) if p.is_file()]
assert all(not pathlib.Path(x["path"]).is_symlink() for x in old_inventory)
oldfreeze=OLDN/"whole-source-inverse-and-control-freeze-r1.json"
assert sha(oldfreeze.read_bytes())=="261ee44f5d8d06dbf0e4d94c146acb2603afa466bc18eb426433e9ddfc1c444a"
for row in json.loads(oldfreeze.read_text())["allNewFiles"]:assert info(row["path"])==row
pending={};proof={"schema":"pinkha.core40-current-real-pdf-whole-source-inverse/1","at":datetime.datetime.now(datetime.timezone.utc).isoformat(),"agent_id":AGENT,"run":RUN,"conversation_id":CONV,"nativeInvocations":0,"MacInvocations":0,"function":info(FIX/"allocated_owned_bytes.module-lock-r2.py"),"authority":info(grant),"profiles":{},"rows":[]}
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
 workold=f"/Users/m1/builds/pinkha-next-anytypecore-cohort40-{cohort}-r2-255b921a";worknew=workold.replace("-r2-","-r3-")
 attemptold=f"core40-{cohort}-r2-20261207";attemptnew=f"core40-{cohort}-r3-20261208"
 # Full attempt/work identities precede the remaining per-profile child-name replacement.
 controlold=f"/Users/m1/builds/pinkha-next-anytypecore-cohort40-controls-255b921a/{cohort}-r2"
 common=[(OLD_PDF,NEW_PDF),(workold,worknew),(attemptold,attemptnew),(controlold,controlold.replace("-r2","-r3")),(f'"{cohort}-r2"',f'"{cohort}-r3"'),(f'"/{cohort}-r2"',f'"/{cohort}-r3"')]
 native=derive(oldprof/"run_original_anytypecore_cohort.py",newprof/"run_original_anytypecore_cohort.py",common,False)
 native_functions=functions(native);old_native_functions=functions((oldprof/"run_original_anytypecore_cohort.py").read_text())
 assert len(native_functions)==43 and [k for k in native_functions if native_functions[k]!=old_native_functions[k]]==["validate_controls"]
 assert old_native_functions["validate_controls"].count(OLD_PDF)==1 and native_functions["validate_controls"]==old_native_functions["validate_controls"].replace(OLD_PDF,NEW_PDF)
 assert native_functions["allocated_owned_bytes"]==function
 native_sha=sha(native.encode());old_native_sha=sha((oldprof/"run_original_anytypecore_cohort.py").read_bytes())
 oldspecraw=(oldprof/"native-spec.json").read_text();oldspec=json.loads(oldspecraw);spec=json.loads(oldspecraw)
 spec["attempt"]=attemptnew;spec["work"]=worknew;spec["control"]=spec["control"].replace(f"/{cohort}-r2",f"/{cohort}-r3");spec["controllerSHA256"]=native_sha
 assert spec["peers"][2]["agent_id"]==OLD_PDF and (spec["peers"][2]["diskBytes"],spec["peers"][2]["memoryBytes"])==(1241513984,1879048192)
 spec["peers"][2]["agent_id"]=NEW_PDF
 assert len(spec["expectedCases"])==40 and spec["inputs"]==oldspec["inputs"]
 peer_inverse=json.loads(json.dumps(spec["peers"]));peer_inverse[2]["agent_id"]=OLD_PDF;assert peer_inverse==oldspec["peers"]
 specraw=jb(spec);specsha=sha(specraw)
 stage(newprof/"native-spec.json",specraw);stage(newouter/"native-spec.json",specraw)
 proof["rows"].append({"parent":info(oldprof/"native-spec.json"),"successor":info(newprof/"native-spec.json",specraw),"wholeJSONInverseByteExact":jb(oldspec)==(oldprof/"native-spec.json").read_bytes(),"changedJSONKeys":["attempt","work","control","controllerSHA256","peers"],"unchangedOtherJSONKeys":sorted(set(spec)-{"attempt","work","control","controllerSHA256","peers"})})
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
  (f'TRANSPORT_ROOT=BASE/"anytypecore-four-fixture-cohort-preclaim/native-outer-r3-module-lock-baseline-r2/{cohort}"',f'TRANSPORT_ROOT=BASE/"anytypecore-four-fixture-cohort-preclaim/native-outer-r4-current-pdf-identity/{cohort}"'),
  ('SOURCE_ROOT=BASE/"anytypecore-four-fixture-cohort-preclaim/native-controller-r2-module-lock"','SOURCE_ROOT=BASE/"anytypecore-four-fixture-cohort-preclaim/native-controller-r3-current-pdf-identity"'),
  (old_native_sha,native_sha),(oldspec["controllerSHA256"],native_sha),(sha((oldprof/"native-spec.json").read_bytes()),specsha),
  (sha((oldouter/"remote_supervisor.py").read_bytes()),supersha),(sha((oldouter/"control_bootstrap.py").read_bytes()),bootsha),
  (sha((oldouter/"read_native_closure.py").read_bytes()),closesh),(sha((oldouter/"cancel_native.py").read_bytes()),cancelsha),
  (oldrevline,newline)]
 # Remove duplicate old literals; dependent hash mapping has one unambiguous value.
 unique=[];seen=set()
 for a,b in lpairs:
  if a not in seen:unique.append((a,b));seen.add(a)
 launcher=derive(oldouter/"gcp_launcher.template.py",newouter/"gcp_launcher.template.py",unique)
 launchsha=sha(launcher.encode())
 # Previous review-bound launcher differs only in whole-body binding literals; all18 lifecycle helpers are reused exactly.
 prior_bound=functions((oldouter/"gcp_launcher.review-bound.py").read_text());newfuncs=functions(launcher)
 assert set(prior_bound)==set(newfuncs) and all(prior_bound[k]==newfuncs[k] for k in prior_bound)
 launch=json.loads(json.dumps(oldlaunch))
 launch.update(agent_id=AGENT,run=RUN,attempt=attemptnew,allocationGCPPath=str(newouter/"root-allocation.json"),allocationSHA256=allocsha,workspace=worknew,control=spec["control"],controllerSHA256=native_sha,nativeSpecSHA256=specsha,supervisorSHA256=supersha,bootstrapSHA256=bootsha,cancelReaderSHA256=cancelsha,closureReaderSHA256=closesh,launcherSHA256=launchsha,gcpExecutionDirectory=str(B/"anytypecore-cohort40-native-execution"/attemptnew),reviewInputs=reviews,peers=spec["peers"])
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
  "fortyMethodsUnchanged":spec["expectedCases"]==oldspec["expectedCases"],"fifteenInputsUnchanged":spec["inputs"]==oldspec["inputs"],"nativeOther42FunctionsExact":all(functions(native)[k]==functions((oldprof/"run_original_anytypecore_cohort.py").read_text())[k] for k in functions(native) if k!="validate_controls"),
  "all18ReviewedLauncherLifecycleFunctionsExact":True,"currentReviewAndAuthorizationUNBOUND":True,"actualNativeRun":False}
 proof["profiles"][cohort]=profile
# Independently reconstruct every complete non-diff control from its exact original body.
def byte_offsets(raw,needle):
 out=[];start=0
 while True:
  at=raw.find(needle,start)
  if at<0:return out
  out.append(at);start=at+len(needle)
def indexed_step(raw,old,new):
 x=old.encode();y=new.encode();assert x
 offsets=byte_offsets(raw,x);assert offsets
 nxt=raw.replace(x,y)
 return nxt,{"old":old,"new":new,"occurrences":len(offsets),"oldByteOffsets":offsets,"newByteOffsets":byte_offsets(nxt,y),"beforeBytes":len(raw),"beforeSHA256":sha(raw),"afterBytes":len(nxt),"afterSHA256":sha(nxt)}
derive_rows={r["successor"]["path"]:r for r in proof["rows"]}
complete=[]
for p,b in sorted(pending.items()):
 if p.suffix==".diff":continue
 rel=p.relative_to(N) if p.is_relative_to(N) else p.relative_to(O)
 parent=(OLDN if p.is_relative_to(N) else OLDO)/rel
 original=parent.read_bytes();cur=original;steps=[]
 row=derive_rows.get(str(p))
 if row and row.get("literalReplacements") is not None:
  for item in row["literalReplacements"]:
   cur,step=indexed_step(cur,item["old"],item["new"]);assert step["occurrences"]==item["count"];steps.append(step)
 elif b!=original:
  cur,step=indexed_step(cur,original.decode(),b.decode());steps.append(step)
 assert cur==b,(str(p),"forward")
 reverse=b
 for step in reversed(steps):
  assert sha(reverse)==step["afterSHA256"] and len(reverse)==step["afterBytes"]
  x=step["old"].encode();y=step["new"].encode()
  assert byte_offsets(reverse,y)==step["newByteOffsets"] and len(step["newByteOffsets"])==step["occurrences"]
  reverse=reverse.replace(y,x)
  assert sha(reverse)==step["beforeSHA256"] and len(reverse)==step["beforeBytes"]
 assert reverse==original,(str(p),"inverse")
 if p.suffix==".py":
  of=functions(original.decode());nf=functions(b.decode())
  if p.name=="run_original_anytypecore_cohort.py":
   assert len(of)==len(nf)==43 and [k for k in of if of[k]!=nf[k]]==["validate_controls"]
  else:assert of==nf,(str(p),"all helpers unchanged")
 complete.append({"parent":info(parent),"successor":info(p,b),"steps":steps,"wholeForwardExact":True,"wholeInverseExact":True})
assert len(complete)==39
proof["completeWholeIndexedInverses"]=complete
proof["all39RuntimeAndInputBodiesFullyInverted"]=True
proof["retainedParentReviews"]=[info(OLDN/"root-controller-source-review-r1.json"),info(OLDO/"root-whole-outer-source-review-r1.json"),info(OLDO/"root-review-binding-r1.json")]
assert proof["retainedParentReviews"][0]["sha256"]=="527f953e0b619e650754d5681be4be9a47250ee252a9c15e614026f41d29b6de"
assert proof["retainedParentReviews"][1]["sha256"]=="80d2a5e2a0395487440b8ed7fe77f3ba424469f1b53a9155f8e70698f29c18b7"
proof["currentRealPDFIdentity"]=NEW_PDF
proof["historicalPDFIdentity"]=OLD_PDF
proof["unchangedPDFPeerFloor"]={"diskBytes":1241513984,"memoryBytes":1879048192}
proof["oldLedgerObligationsReleased"]=False
proof["currentRootReviewsRemainUNBOUND"]=True
proof["newNativeGrantsRemainFalse"]=True
original_author=OLDN/"author-source-r2.py"
author_text=pathlib.Path(__file__).read_text()
of=functions(original_author.read_text());nf=functions(author_text)
assert all(of[k]==nf[k] for k in ["info","functions","stage","derive"])
proof["originalAuthoringHelpers"]={"source":info(original_author),"exactFunctions":["info","functions","stage","derive"]}

# Everything is assembled and mechanically validated before any runtime source file is written.
for p,b in pending.items():
 p.parent.mkdir(parents=True,exist_ok=True)
 with p.open("xb") as f:f.write(b);f.flush();os.fsync(f.fileno())
 p.chmod(0o644);assert p.read_bytes()==b
proof["allNewFiles"]=[info(p,b) for p,b in sorted(pending.items())]
proof["originalR1Untouched"]=True
proof["allOriginalR2AndReviewBoundFilesUntouched"]=True
proof["oldR2FullInventory"]=old_inventory
for row in old_inventory:assert info(row["path"])==row
for row in proof["rows"]:
 p=pathlib.Path(row["parent"]["path"]);assert info(p)==row["parent"]
proof["sourceBudgetBytes"]=sum(len(v) for v in pending.values());assert proof["sourceBudgetBytes"]<64*1024**2
proofpath=N/"whole-source-inverse-and-control-freeze-r1.json"
proof["authoringSource"]=info(N/"author-current-pdf-source-r1.py",pathlib.Path(__file__).read_bytes())
with (N/"author-current-pdf-source-r1.py").open("xb") as f:f.write(pathlib.Path(__file__).read_bytes())
with proofpath.open("xb") as f:f.write(jb(proof))
plan={"schema":"pinkha.core40-current-pdf-identity-r3-source-delivery/1","status":"SOURCE_ONLY_ALL_NATIVE_GRANTS_AND_CURRENT_ROOT_REVIEWS_UNBOUND","sourceOwner":AGENT,"run":RUN,"conversation":CONV,"authority":info(grant),"approvedFunction":info(FIX/"allocated_owned_bytes.module-lock-r2.py"),"sourceProof":info(proofpath),"profiles":proof["profiles"],"sourceOnly":{"diskMiB":64,"memoryMiB":256,"MacStages":0,"nativeRuns":0},"failedR1QualifiedBaseline":False,"oldNativeHoldReleaseAuthorized":False,"oldPhysicalEvidenceRetained":True,"currentHeadingNativeRequiresSeparateEndingBeforeCore40Grant":True}
for p in [N/"PLAN.json",O/"PLAN.json"]:
 with p.open("xb") as f:f.write(jb(plan))
print(json.dumps({"status":plan["status"],"proof":info(proofpath),"sourceFileCount":len(pending),"sourceBytes":proof["sourceBudgetBytes"],"profiles":{k:{n:v[n] for n in ["nativeController","nativeSpec","launcher","supervisor","bootstrap","closure","cancel","allocation","launchSpec","prospectivePayloadBytes","nativeOther42FunctionsExact","all18ReviewedLauncherLifecycleFunctionsExact"]} for k,v in proof["profiles"].items()},"MacActions":0,"nativeRuns":0}))
