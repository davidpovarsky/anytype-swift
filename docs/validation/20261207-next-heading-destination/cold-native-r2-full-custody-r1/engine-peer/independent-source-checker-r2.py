from pathlib import Path
import ast,base64,datetime,hashlib,json,os,re,shlex,stat,sys
B=Path("/mnt/development/projects/evidence/pinkha-next-255b921a")
HD=B/"heading-destination-preclaim";D=HD/"cold-native-r2-full-custody-r1";E=B/"engine-heading-full-custody-source-peer-r1"
seen={}
def sha(b):return hashlib.sha256(b).hexdigest()
def identity(s):return [s.st_dev,s.st_ino,s.st_mode,s.st_uid,s.st_gid,s.st_size,s.st_mtime_ns]
def read(p,size=None,digest=None):
 p=Path(p);a=p.lstat();assert stat.S_ISREG(a.st_mode) and not p.is_symlink() and a.st_uid==0
 b=p.read_bytes();assert len(b)==a.st_size and identity(a)==identity(p.lstat())
 if size is not None:assert len(b)==size,(str(p),len(b),size)
 if digest is not None:assert sha(b)==digest,(str(p),sha(b),digest)
 seen[str(p)]={"path":str(p),"bytes":len(b),"sha256":sha(b),"identity":identity(a)}
 return b
def funcs(b):
 s=b.decode();lines=s.splitlines(keepends=True);pairs=[(n.name,"".join(lines[n.lineno-1:n.end_lineno])) for n in ast.walk(ast.parse(s)) if isinstance(n,(ast.FunctionDef,ast.AsyncFunctionDef))]
 assert len(dict(pairs))==len(pairs)
 return {k:v.encode() for k,v in pairs}
def constant(b,name):
 t=ast.parse(b.decode());rows=[n.value for n in t.body if isinstance(n,ast.Assign) and any(isinstance(k,ast.Name) and k.id==name for k in n.targets)]
 assert len(rows)==1,name
 v=rows[0]
 if isinstance(v,ast.Call):
  assert isinstance(v.func,ast.Attribute) and isinstance(v.func.value,ast.Name) and v.func.value.id=="json" and v.func.attr=="loads" and len(v.args)==1 and not v.keywords
  return json.loads(ast.literal_eval(v.args[0]))
 return ast.literal_eval(v)
def inverse(parent,child,operations):
 cur=parent;rows=[]
 for i,o in enumerate(operations):
  assert sha(cur)==o["beforeSHA256"]
  x=o["before"].encode();y=o["after"].encode();assert cur.count(x)==o["count"]==1
  at=cur.index(x);cur=cur.replace(x,y)
  assert sha(cur)==o["afterSHA256"]
  rows.append({"step":i,"label":o["label"],"beforeSHA256":o["beforeSHA256"],"afterSHA256":o["afterSHA256"],"oldByteOffset":at,"oldBytes":len(x),"newBytes":len(y),"count":1})
 assert cur==child
 for o in reversed(operations):
  assert sha(cur)==o["afterSHA256"];x=o["before"].encode();y=o["after"].encode()
  assert cur.count(y)==o["count"]==1;cur=cur.replace(y,x);assert sha(cur)==o["beforeSHA256"]
 assert cur==parent
 return rows
sourcePath=D/"seal-original-heading-cold-r2-failure-r1.py"
launchPath=D/"launch-original-heading-cold-r2-custody-r1.template.py"
source=read(sourcePath,55892,"84db459374286af2f033617da08fba22104ead2f99b6c9183d7e3d2a83712afd")
launch=read(launchPath,21032,"f7132c17eecb4f317ff935a63d2e6eb57d4470e2816268f3020b80d60accf5ea")
invPath=D/"whole-source-and-launcher-inverse-r1.json";inv=json.loads(read(invPath,90923,"953db5d60291c0ab40f075e8ab10e1ee5dc78ab8a851da787d913bf5361c14fd"))
proposalPath=D/"custody-source-proposal-r1.json";proposal=json.loads(read(proposalPath,27648,"592d815ecb664f3bd998eba15b51bac666e95d68df50d90b32bec031f18aea92"))
parent=read(inv["parent"]["path"],38974,"7b1e0d296b116d8fd35651545c25ef8aa2bc45f51544505ad2ff9d5d6c200ca2")
launchParent=read(inv["launcherParent"]["path"],6595,"68efdc45465b9b67860eebeb56e5dff073121bce2135e69feb16c8a87c3f9389")
assert inv["child"]["sha256"]==sha(source) and inv["launcherChild"]["sha256"]==sha(launch)
sourceInverse=inverse(parent,source,inv["sourceOperations"]);outerInverse=inverse(launchParent,launch,inv["launcherOperations"])
assert len(sourceInverse)==13 and len(outerInverse)==9
pf=funcs(parent);cf=funcs(source);pl=funcs(launchParent);cl=funcs(launch)
assert len(pf)==len(cf)==inv["originalFunctionCount"]==31 and set(pf)==set(cf)
changed=sorted(k for k in pf if pf[k]!=cf[k]);unchanged=sorted(k for k in pf if pf[k]==cf[k])
assert changed==sorted(inv["changedFunctions"])==sorted(["original_bindings","admission","original_package","inventory","snapshot","native_path","main","visit"])
assert len(unchanged)==23 and set(inv["unchangedFunctionHashes"])==set(unchanged)
for k in unchanged:assert sha(cf[k])==inv["unchangedFunctionHashes"][k]
assert pl==cl and len(cl)==3 and {k:sha(v) for k,v in cl.items()}==inv["allLauncherFunctionHashes"]
assert cf["seal"]==pf["seal"] and cf["native_xattrs"]==pf["native_xattrs"] and cf["observe_budget"]==pf["observe_budget"]
assert cf["inventory"]==pf["inventory"].replace(b"a.st_size<=32*GIB",b"a.st_size<=64*GIB").replace(b"logical<=48*GIB",b"logical<=64*GIB")
assert constant(source,"AGENT")=="agent-30674a23edc04dc3b3771c6d255c64dd" and constant(source,"RUN")=="chat-b7578f4c020e43849da5337f9fd906ab"
assert constant(source,"CONVERSATION")=="conv-255b921ab603498188a57fe1ea49dfdb"
assert constant(source,"ATTEMPT")=="mac1-heading-destination-cold-r2"
assert constant(source,"SOURCE")=="d4712b7042d0928f902e1b06a5cf114c685291bd"
assert constant(source,"RUNNER_SHA")=="0f08493b13da56655b5d5b8773c37c9e060e88fa8aad6d070dc1e43f3b81b161"
assert constant(source,"SPEC_SHA")=="6b93ebfcd67f67f406d9c8e20f673924208f70df14eba11fe80d5269378a6ecc"
assert constant(source,"CONDITIONAL_GRANT_SHA")=="3b74a295f9d23bd31b17bcd9ada00979bb963d605fea466cc7dc225091a7e371"
assert constant(launch,"ROOT_GRANT_SHA256")=="UNBOUND_ROOT_HEADING_COLD_R2_CUSTODY_GRANT"
assert constant(launch,"EXPECTED")==sha(source)
gcp=constant(launch,"GCP_INPUTS");assert gcp==proposal["GCPInputs"]["files"] and len(gcp)==proposal["GCPInputs"]["count"]==52
assert sum(x["bytes"] for x in gcp)==proposal["GCPInputs"]["bytes"]==8278075
for row in gcp:read(row["path"],row["bytes"],row["sha256"])
direct=constant(source,"ACTUAL_DIRECT");assert len(direct)==21
selected=HD/"cold-native-r2-failure-diagnostic-r1/actual-selected-originals"
for name,row in direct.items():read(selected/name,row["bytes"],row["sha256"])
original=json.loads(read(selected/"receipt.json"));error=json.loads(read(selected/"controller-error.json"))
closure=json.loads(read(selected/"managed-lease-closure.json"));originalLease=json.loads(read(HD/"cold-native-r2-failure-diagnostic-r1/original-managed-lease.json"))
dispatch=json.loads(read(HD/"cold-native-r2-failure-diagnostic-r1/controller-cold-r2-dispatch.json"))
pids=constant(source,"ORIGINAL_PIDS")
assert len(pids)==len(set(pids))==20 and pids[0]==dispatch["pid"]==dispatch["pgid"]==60101
assert [x["pid"] for x in original["ownedLaunches"]]==pids[1:] and len(original["ownedLaunches"])==19
assert original["ownedLaunches"]==error["ownedLaunches"]==originalLease["owned_children"]
assert all(x["pid"]==x["pgid"] and x["registeredBeforeSignalUnmask"] for x in original["ownedLaunches"])
assert original["managedLeaseClosure"]==closure and closure["verified"] is True and len(closure["children"])==19
assert {x["pid"] for x in closure["children"]}==set(pids[1:])
assert all(x["verified"] and x["waitedCode"] is not None and not x["group"]["pids"] and all(y["closed"] for y in x["checks"]) for x in closure["children"])
assert next(x for x in closure["children"] if x["pid"]==60282)["waitedCode"]==-15
assert original["nativeImmediateClosure"]["pid"]==60282 and original["nativeImmediateClosure"]["waitedCode"]==-15
assert originalLease["state"]=="finished" and originalLease["closure_state"]=="verified" and originalLease["exit_code"]==125
assert original["source"]==error["source"]==constant(source,"SOURCE") and original["attempt"]==error["attempt"]==constant(source,"ATTEMPT")
assert original["nativeDispatched"] is True and original["pid"]==60282 and original["controllerError"]==error["controllerError"]
assert original["controllerError"]["type"]=="AssertionError" and original["controllerError"]["message"]=="cold disk observation ceiling"
samples=[json.loads(x) for x in read(selected/"cold-budget-observations.jsonl").splitlines() if x]
assert len(samples)==49 and original["coldResourceHighWater"]["samples"]==49
last=samples[-1];observed=last["currentAllocatedObservation"]
assert last["diskStopBytes"]==2*1024**3 and observed["logicalBytes"]==39771986118 and observed["allocatedBytes"]==48967680
assert observed["logicalBytes"]>last["diskStopBytes"]>observed["allocatedBytes"]
assert proposal["measuredDiagnosticSample"]["logicalBytes"]==observed["logicalBytes"] and proposal["measuredDiagnosticSample"]["allocatedBytes"]==observed["allocatedBytes"]
assert proposal["measuredDiagnosticSample"]["isFinalInventory"] is False
apps=json.loads(read(selected/"app-grammar.json"));assert apps==original["appGrammar"] and len(apps)==3
assert [x["path"] for x in apps]==constant(source,"APP_PATHS") and all(x["exitCode"]==0 and x["closureVerified"] is True for x in apps)
assert original["coldResolution"]["exitCode"]==0
log=read(selected/"swift-test.log").decode()
methods={state:re.findall(r"Test Case '-\[(?:\w+\.)?PinkhaHeadingDestinationIntentTests (test\w+)\]' "+state,log) for state in ["started","passed","failed"]}
assert methods=={"started":[],"passed":[],"failed":[]}
stage=json.loads(read(HD/"cold-control-materialization-r2-final/independent-r1/cold-controller-stage-r2.json"))
assert stage["source"]==constant(source,"SOURCE") and stage["sourceCount"]==301 and stage["originalContractsCount"]==13
assert len(stage["stagedControls"])==21 and sum(x["bytes"] for x in stage["stagedControls"].values())==927190
assert stage["existingNativeControlNodesBefore"]==stage["existingNativeControlNodesAfter"] and len(stage["existingNativeControlNodesAfter"])==112
freeze=json.loads(read(selected/"prior-source-freeze.json"));sourceMap=json.loads(read(selected/"source-before.json"))
assert freeze["source"]==constant(source,"SOURCE") and freeze["sourceCount"]==301 and freeze["sourceBytes"]==3628921
assert sourceMap==freeze["sourceManifest"] and len(sourceMap)==len(freeze["sourceGitBindings"])==301
contracts=json.loads(read(selected/"source-contracts-before.json"));assert len(contracts)==len(freeze["originalContracts"])==13 and set(contracts)==set(freeze["originalContracts"])
copies=json.loads(read(selected/"cold-original-package-before.json"));assert len(copies)==298 and set(copies)=={p for p in sourceMap if p.startswith("Modules/PinkhaKit/")}
dependency=json.loads(read(selected/"before-native-cold-dependency.json"));deps=json.loads(read(selected/"dependency-before.json"));priorDeps=json.loads(read(selected/"prior-fc4-dependency-manifest.json"))
assert deps==priorDeps and len(deps)==len(dependency["files"])==417 and dependency["head"]=="fc4b0aca347e6ad9f9172231b3f06d0fba184fea"
prep=json.loads(read(selected/"cold-preparation.json"));pointers={}
for key in ["originalMetadata","acceptedHeadingMetadata","acceptedStudyMetadata","acceptedExcerptMetadata"]:
 assert len(prep[key])==4
 for path,row in prep[key].items():assert path not in pointers;pointers[path]=row
assert len(pointers)==16
history=constant(source,"HISTORY_PACKETS");locks=constant(source,"ORIGINAL_LOCKS");extras=constant(source,"EXTRA_FILES");peers=constant(source,"CUSTODY_PEERS")
assert len(history)==4 and len(locks)==3 and len(extras)==20
for name,row in history.items():assert prep[row["pathKey"]]==row["path"] and prep[row["hashKey"]]==row["sha256"]
assert history==proposal["completeScope"]["wholeHistoricalPackets"] and extras==proposal["completeScope"]["additionalExactOriginalFiles"]
assert peers==proposal["currentNewCustodyPeers"]
assert [x["agent_id"] for x in peers]==["agent-47d24eb4e77347f6a89ad79ed46edd17","agent-e5f3e53795564c35a8d9e0db3f7368b4","agent-8af61d3d52e94198b2d2a0e250635bbb"]
assert [(x["diskBytes"],x["memoryBytes"]) for x in peers]==[(256*1024**2,256*1024**2),(64*1024**2,256*1024**2),(160*1024**2,256*1024**2)]
assert b'for peer in CUSTODY_PEERS:' in cf["admission"] and b'4*GIB+5*GIB//2+64*MIB+d' in cf["admission"]
bounds=proposal["bounds"]
assert bounds["logicalTotalBytes"]==bounds["singleLogicalFileBytes"]==64*1024**3
assert bounds["outputAllocationBytes"]==1024**3 and bounds["MacMemoryBytes"]==256*1024**2 and bounds["MacPeakStopBytes"]==232*1024**2
assert [bounds[x] for x in ["workSeconds","hardCleanupSeconds","sshSeconds","outerAlarmSeconds"]]==[480,540,600,630]
assert bounds["GCPDenseArchiveBytes"]==0 and bounds["GCPPhaseOutputBytes"]==64*1024**2
assert b"DEADLINE=START+480;HARD_DEADLINE=START+540" in source and b"signal.alarm(630)" in launch and b"time.monotonic()+600" in launch
assert b'assert total<=1024*MIB and peak<=232*MIB' in cf["observe_budget"]
assert b"StrictHostKeyChecking=yes" in launch and b'"automaticRetry":False' in launch and b'"independentMacClosureStillRequired"' in launch
assert b"sparseExtentRestorationQualified" in source and b'"sparseExtentRestorationQualified":False' in source
assert proposal["preservation"]["sparseExtentRestorationQualified"] is False and proposal["preservation"]["hardlinkRestoreQualified"] is False and proposal["preservation"]["deletionAuthorized"] is False
remote=("import base64,os\nif os.getpgrp()!=os.getpid():os.setsid()\nassert os.getpgrp()==os.getpid()\nEXECUTED_SOURCE=base64.b64decode("+repr(base64.b64encode(source).decode())+");exec(compile(EXECUTED_SOURCE,'<exact-heading-cold-r2-failure-custody>','exec'))")
remoteArg=shlex.join(["/usr/bin/python3","-c",remote]).encode()
assert len(remoteArg)==inv["exactRemoteArgBytes"]==74777 and len(remoteArg)<=inv["remoteArgLimitBytes"]==96*1024
previous=B/"synchronized-dictionary-release-preclaim/failure-custody-r2-current-peers"
previousReceipt=json.loads(read(previous/"execution/receipt.json",55023,"55d2a41086dae4dacd7501504532db8990f02cdbd865b3796cfe27aa287202da"))
previousOutput=json.loads(read(previous/"execution/stdout.txt",972,"7740f9b278e1d294b744a77a7527041e92d8fba7e83efe9b1d98ba3cc5801a65"))
assert previousOutput["exit"]==0 and previousOutput["originalFailureCustodyComplete"] is True and previousOutput["allOwnChildrenClosed"] is True
archive=previousOutput["archive"];assert archive["bytes"]==522521190 and archive["fileBytes"]==40348995666 and archive["members"]==8219 and archive["allMembersReadBack"] is True
assert archive["noSparseLayoutRestoreOrDeletionQualification"] is True
assert proposal["basis"]["predecessorArchiveBytes"]==archive["bytes"] and proposal["basis"]["predecessorLogicalBytes"]==archive["fileBytes"] and proposal["basis"]["compressionNotInferredFromAllocatedBytes"] is True
assert not os.path.lexists(D/"execution")
diagnosticPath=E/"preparation-function-hash-diagnostic-r1.json"
read(diagnosticPath,1459,"d21ac9b66fce36c09c2bf4978aefa3806ad6fb6a17996565b5bac62f6845e5e7")
for row in list(seen.values()):
 read(row["path"],row["bytes"],row["sha256"]);assert seen[row["path"]]["identity"]==row["identity"]
proof={"reviewerPreparationDiagnostic":seen[str(diagnosticPath)],"schema":"pinkha-engine-independent-heading-full-custody-source-mechanical-review/1","atUTC":datetime.datetime.now(datetime.timezone.utc).isoformat(),
 "agentId":"agent-e5f3e53795564c35a8d9e0db3f7368b4","run":"chat-3c33b21eeb3f4aae90058dc1f3074308","conversationId":"conv-255b921ab603498188a57fe1ea49dfdb",
 "status":"SOURCE_CLEAR_EXACT_FUTURE_GRANT_UNBOUND","source":seen[str(sourcePath)],"launcher":seen[str(launchPath)],"inverseProof":seen[str(invPath)],"proposal":seen[str(proposalPath)],
 "sourceWholeForwardReverse":sourceInverse,"launcherWholeForwardReverse":outerInverse,"all31SourceFunctionNamesPreserved":True,"changedFunctionNames":changed,"unchanged23SourceFunctionHashes":{k:sha(cf[k]) for k in unchanged},
 "all3LauncherFunctionHashes":{k:sha(cl[k]) for k in cl},"nativeXattrsAndSealExactOriginal":True,"onlyInventoryLimitChanges":[["single32GiB","single64GiB"],["total48GiB","total64GiB"]],
 "GCPInputFullBodies":52,"GCPInputBytes":8278075,"actualOriginalProcessIDs":pids,"originalLocks":locks,"originalScopes":{"sourceFiles":301,"sourceBytes":3628921,"contracts":13,"copiedPackageFiles":298,"dependencyFiles":417,"pointers":16,"oldControlNodes":112,"stagedControls":21,"actualSelectedDirectFiles":21,"extraPinnedFiles":20,"wholeHistoricalPackets":4},
 "actualRetainedFailure":{"resolveExit":0,"appGrammarExits":[0,0,0],"nativeWaitedCode":-15,"observedMethods":methods,"lastSampleLogicalBytes":39771986118,"lastSampleAllocatedBytes":48967680,"lastSampleIsFinalInventory":False,"qualifiedBaseline":False},
 "bounds":bounds,"currentPeers":peers,"retainedAllocation":proposal["retainedAllocation"],"predecessorArchiveMetadata":archive,
 "futureActualGrant":"UNBOUND_ROOT_HEADING_COLD_R2_CUSTODY_GRANT","executionOutputAbsent":True,"exactRemoteArgBytes":len(remoteArg),
 "fullProtectedInputsBeforeAfter":list(seen.values()),"fullProtectedFiles":len(seen),"fullProtectedBytes":sum(x["bytes"] for x in seen.values()),
 "reviewedProgramsExecuted":False,"NativeRuns":0,"SwiftRuns":0,"MacActions":0,"producerEdits":0,
 "explicitLimits":["Source peer does not establish current Mac inventory, archive success, independent post-custody closure or any allocation release.","64GiB input ceilings are separate from the unchanged1GiB allocated-output ceiling and256MiB memory envelope; no compression ratio or sparse layout is inferred.","Full regular logical bytes are hashed/stored/stream-read back; raw xattrs, hardlink identity, flags, allocation and timestamps remain in the manifest. Sparse/hardlink restoration and deletion qualification remain false.","Root must bind a separate exact one-custody grant and fresh admission. Actual full archive and manifest plus original and new child/controller closure must subsequently be read independently."]}
cp=E/"independent-source-checker-r2.py";code=Path(__file__).read_bytes();proof["checker"]={"path":str(cp),"bytes":len(code),"sha256":sha(code)}
out=E/"independent-mechanical-source-review-r1.json";b=(json.dumps(proof,sort_keys=True,indent=2)+"\n").encode()
for p,raw in [(cp,code),(out,b)]:
 with p.open("xb") as f:f.write(raw)
 assert p.read_bytes()==raw
print(json.dumps({"proof":{"path":str(out),"bytes":len(b),"sha256":sha(b)},"checker":proof["checker"],"fullFiles":len(seen),"fullBytes":proof["fullProtectedBytes"],"status":proof["status"]}))
