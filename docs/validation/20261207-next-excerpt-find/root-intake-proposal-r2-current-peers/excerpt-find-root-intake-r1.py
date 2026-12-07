#!/usr/bin/env python3
import pathlib,json,hashlib,subprocess,fcntl,datetime,shutil,os,signal,sys,socket,stat,re,time,traceback,resource
P=pathlib.Path;GIB=1024**3;MIB=1024**2
CONV="conv-255b921ab603498188a57fe1ea49dfdb";AGENT="agent-47d24eb4e77347f6a89ad79ed46edd17"
ROOT=P("/Users/m1/builds/pinkha-next-root-cache-restore-255b921a")
base=P("/Users/m1/builds/pinkha-next-255b921a/evidence/intake-excerpt-find-controller-20261207");assert not base.exists();base.mkdir()
DISK=256*MIB;RAM=256*MIB
ledger=P("/Users/m1/.local/state/mac-storage/leases");leasePath=ledger/"pinkha-next-root-excerpt-find-intake-255b921a-r1.json";assert not leasePath.exists()
def utc():return datetime.datetime.now(datetime.timezone.utc).isoformat()
def sha(path,deadline=None):
 h=hashlib.sha256()
 with P(path).open("rb") as f:
  for chunk in iter(lambda:f.read(MIB),b""):
   if deadline is not None:assert time.monotonic()<deadline,"Chunked verification deadline"
   h.update(chunk)
 if deadline is not None:assert time.monotonic()<deadline,"Final hash verification deadline"
 return h.hexdigest()
def write(path,value):
 tmp=path.with_name(path.name+".new")
 with tmp.open("x") as f:
  json.dump(value,f,indent=2,sort_keys=True);f.write("\n");f.flush();os.fsync(f.fileno())
 os.replace(tmp,path)

assert socket.gethostname()=="109bcd84-6a7a-475f-9c53-0cf427912d04" and os.getuid()==os.geteuid()==501
assert sha("/Users/m1/AGENTS.md")=="5732d515f02686712a71ddbfaa35e619817971a40abb2a84f861bd41c6293cdc"
assert sha("/Users/m1/.local/share/mac-storage/mac_storage.py")=="612cb6b337fb1d7dca01f2d9bf361cc7d6462c6297431c2717528918a20bc2b9"
assert sha("/Users/m1/builds/pinkha-next-255b921a/evidence/intake-heading-paragraph-controller-20261206/receipt.json")=="20a8d82dc23578ef64eace0d10b2d3c64ab6d996093cd90075e33ea5ea751e7f"
assert sha("/Users/m1/builds/pinkha-next-255b921a/evidence/intake-heading-paragraph-controller-20261206/ancestry-scope-diagnosis-r1.json")=="8051416bdc1e47a8f229065fd605d4f76ee6243552db8aa792e4e72af106e54d"
failed_lease=P("/Users/m1/.local/state/mac-storage/leases/pinkha-next-root-heading-paragraph-intake-255b921a-r1.json")
assert sha(failed_lease)=="568603164f32c16c2e3c3447fda1e96f69b1a667ffe47dfde4db184a83d86d17"
failed_record=json.loads(failed_lease.read_bytes())
assert failed_record["state"]=="finished" and failed_record["closure_state"]=="verified" and failed_record["exit_code"]==1
# The actual admission-only refusal and ended native allocations remain immutable.
assert sha("/Users/m1/builds/pinkha-next-255b921a/evidence/intake-heading-paragraph-controller-20261206-r2/receipt.json")=="0e0579a2f780d08d3b5185c5619cdefbaa0ee56673f6fb0f5bd382bef734623a"
assert not (ledger/"pinkha-next-root-heading-paragraph-intake-255b921a-r2.json").exists()
for peer_lease_name,peer_lease_sha in [("pinkha-next-video-preview-255b921a-candidate-r1.json","7b15884c5d8f163f62cda88e53ca6995dcba6a141373a787fbf023205addf50e"),("pinkha-next-video-preview-255b921a-candidate-r1-launch.json","e8f59c996fe37577900ead771625fb420caef7647145b8ddc2301f3ffcd1efe9")]:
 peer_lease_path=ledger/peer_lease_name
 assert sha(peer_lease_path)==peer_lease_sha
 peer_lease_record=json.loads(peer_lease_path.read_bytes())
 assert peer_lease_record["state"]=="finished" and peer_lease_record["closure_state"]=="verified" and peer_lease_record["exit_code"]==0
 assert peer_lease_record["agent_id"]=="agent-3f0aa566e5f5467cb3a39b8f30884658" and peer_lease_record["conversation_id"]==CONV
assert sha("/Users/m1/builds/pinkha-next-255b921a/evidence/intake-heading-paragraph-controller-20261206-r3/receipt.json")=="9c4133187091b2c0e55ff004867bc6b2bfaa0610b7ae980310d5cf2ba60ec26d"
assert sha("/Users/m1/builds/pinkha-next-255b921a/evidence/pdf-reservation-intake-ancestry-r1.json")=="010d9431c7781d81cf4f1df8d39fee9581db93faecc4b862f31c84c775f523a0"
assert sha("/Users/m1/builds/pinkha-next-255b921a/evidence/intake-pdf-footnote-reservation-controller-20261206/receipt.json")=="944447653675612443575d38d5dad0c6e85ce3b5384f62976c3a734ad34ab1d3"
specs=json.loads('[{"label":"excerpt-find","leaf":"58cc6aadcce0e2d7e10d0a923844b0520564a006","source":"307b962d3c1e3dcd0543b8fdbd61b6147735f366","proof":"/Users/m1/builds/pinkha-next-255b921a/excerpt-find-native/root-complete-verification-r1.json","proofSHA256":"d164b9f5a305f6c085d20c67d2ca43ac9a29622f1365e22ef6dbf346fda0d9fe","allowedPaths":["Anytype/Sources/Pinkha/Authoring/Research/PinkhaResearchExcerptFindView.swift","Anytype/Sources/Pinkha/Authoring/Research/PinkhaResearchWorkspaceView.swift","Modules/PinkhaKit/Sources/PinkhaKit/Authoring/Research/PinkhaResearchExcerptFind.swift","Modules/PinkhaKit/Tests/PinkhaKitTests/Authoring/Research/PinkhaResearchExcerptFindTests.swift"],"allowedPrefixes":["docs/validation/20261207-next-excerpt-find/"],"expectedMergeBases":["ccd2948038b16edef7224e112a94383348968c9c"],"expectedScopedPathCount":136,"expectedScopedPathsHashEncoding":"UTF-8 sorted path names, each followed by LF","facts":{"actualNativeMethods":10,"actualNativePassed":10,"actualNativeFailed":0,"actualNativeMethodNames":["testBoundedResultsReportOnlyObservedExtraHitAndKeepLongPreviewBounded","testEveryOccurrencePreservesOriginalCaptureOrderDuplicatesEditionsAndReview","testFailuresCancellationAndLateCompletionsCannotReplaceNewSearch","testFullGroupWitnessQueryLocaleScopeAndGenerationInvalidateRetainedResults","testHeldReaderCannotOpenAfterNextQueryReplacementCloseOrCancellation","testHeldSearchCannotPublishAfterReplacementOrActualTaskCancellation","testLinkOnlyEmptySavedAndLegacyEditionDoNotInventSearchTextOrReaderAuthority","testPreviousNextRefreshRetireEvenAnotherOccurrenceInTheSameCaptureBeforeRead","testReaderHandoffConsumesOnceAndRejectsChangedGroupQueryOrSelectedCapture","testUnicodeUTF16LiteralPhraseCaseAndDiacriticsUseUnmodifiedText"],"actualAppGrammarOnly":[{"closureVerified":true,"exitCode":0,"path":"Anytype/Sources/Pinkha/Authoring/Research/PinkhaResearchExcerptFindView.swift"},{"closureVerified":true,"exitCode":0,"path":"Anytype/Sources/Pinkha/Authoring/Research/PinkhaResearchWorkspaceView.swift"}],"sourceInputs":298,"originalKitInputs":417,"originalContractInputs":6,"executedBinaryMembers":38,"oldPointerGuards":12,"packetMembers":1100,"packetRegularMembers":1096,"packetLiteralLinks":4,"packetIndexedFiles":1099,"packetBytes":101232813,"packetSHA256":"6ff777a1fa450ab977264a4399c1b68bdbf9bedffea6e9243188f5d87730f10c","packetManifestSHA256":"7a9effe787edfac8fb2d1b388cc1035b819280df5747e7102fae5022f956af71","rootCompleteRecursiveMembers":5878,"rootCompleteRegularMembers":5866,"rootCompleteLiteralLinks":12,"rootProofBytes":2182927,"rootProofSHA256":"d164b9f5a305f6c085d20c67d2ca43ac9a29622f1365e22ef6dbf346fda0d9fe","rootIndependentClosureSHA256":"317d10f0f1f4637030e3faba4b1d343949aa3e7fb31d45df237d2a52ad14e54a","rootActualGitChildren":24,"rootIndependentCurrentIdentitiesAbsent":25,"rootAcceptanceDispositionSHA256":"59d703243540240e912a8aa273884b8b963626df33dcc4a8676253405d860766","priorStudyHeadingTopicCompletePacketsAndFailuresPreserved":true,"root19StatusAndTwoUntrackedPinsPreserved":true,"sourceAndCacheUnchanged":true,"nativeReplay":false,"originalOwnerObligationsReleased":false,"currentSourceOnlyMiB":{"disk":64,"memory":256},"nativeAllocationRemaining":false,"task":"1221210479402423","taskCompleted":false,"openGates":["Full App typecheck","Mounted ExcerptFind search, modal and original-reader handoff","Actual iPad/iPhone execution","Broader IDEA01 and IDEA06 product acceptance"],"localeBoundary":"The session\'s observed SwiftUI locale retires its current authority; no instantaneous global System Settings delivery claim."},"description":"Adds search through the original saved excerpts in a research group. Each result retains its original capture, canonical edition and nonoverlapping UTF-16 occurrence range; repeated captures and occurrence order remain distinct. Link-only group members still participate in the full currentness witness without inventing searchable text. Query, observed locale, group, owner and session changes retire older search and reader authority before suspension. Previous/next navigation retires the old occurrence before publishing the next selection, and the unchanged original collected-source review performs the full reread and one-use reader handoff. Results report the 4096 bound only after observing an actual extra match. The original provider, renderer, reader coordinator, persistence and SDK remain unchanged. Exactly ten genuine Core methods passed, including real held Tasks that were released and joined, and the two App files passed grammar checks only. Root independently verified the complete 5878-member recursive packet, 298 source inputs, 417 original Kit inputs, six original contracts, twelve pointer guards, all38 current sealed/live products, and every prior Study/Heading/Topic packet and failure. Its independent observer confirmed all24 actual Git children plus the controller absent and three locks free. This intake performs only the reviewed normal Git merge and normal push. Full App typecheck, mounted search/reader behavior, device execution and broader IDEA01/06 acceptance remain OPEN.","expectedScopedPathsSHA256":"4e4747d34b85d7e937b85322d30113002c1b5e3bc11706188942f5d1c6c0762f"}]')
spec=json.loads('{"peers":[{"agent_id":"agent-30674a23edc04dc3b3771c6d255c64dd","conversation_id":"conv-255b921ab603498188a57fe1ea49dfdb","diskBytes":67108864,"memoryBytes":268435456},{"agent_id":"agent-3f0aa566e5f5467cb3a39b8f30884658","conversation_id":"conv-255b921ab603498188a57fe1ea49dfdb","diskBytes":67108864,"memoryBytes":268435456},{"agent_id":"agent-ebb7b5e133444fe2b05edab1e3730b6d","conversation_id":"conv-255b921ab603498188a57fe1ea49dfdb","diskBytes":167772160,"memoryBytes":268435456}]}')
assert sha("/Users/m1/builds/pinkha-next-255b921a/heading-hierarchy-native/root-complete-verification-r1-independent-closure.json")=="7f73e50c4a04a195d6a8600e3b937d5031b196cb4a40cb9c2e9891c28450980c"
assert sha("/Users/m1/builds/pinkha-next-255b921a/source-study-native/root-complete-verification-r1-independent-closure.json")=="37dbd29ac9a5ea481683ee560c8b88b536fb0e2b3e521caef580e12f7a289a0e"
assert sha("/Users/m1/builds/pinkha-next-255b921a/evidence/heading-hierarchy-root-intake-independent-closure-r1.json")=="6374803014d5d11fc8b0fc35b49221de857d3540054a4f5b41cf986074e56ca1"
assert sha("/Users/m1/builds/pinkha-next-255b921a/evidence/intake-heading-hierarchy-controller-20261207/receipt.json")=="c54da3869735e131d662ed6739eda3684e79327df52f8f7990b91d82cc56fcb7"
assert sha(ledger/"pinkha-next-root-heading-hierarchy-intake-255b921a-r1.json")=="2e9772abc88c5230a2b57d1e586cd969315725a6930dff4b9a213e5c1c320829"
assert sha("/Users/m1/builds/pinkha-next-255b921a/evidence/intake-collected-source-study-controller-20261207/receipt.json")=="93869e7353b623cc6b8c20c8bf67b3fe4c234bada12874ee6ec5d3aa3c8af317"
assert sha("/Users/m1/builds/pinkha-next-255b921a/evidence/intake-pdf-long-numbered-root-footnote-controller-20261207/receipt.json")=="c54c314f4905bd94540bde5a8932a70513fb74270bc83d6676042f1ea99f848c"
assert sha(ledger/"pinkha-next-root-pdf-long-numbered-root-footnote-intake-255b921a-r1.json")=="d9325b935ce4d66b0da3a2c8d79dc741b6a0df596c296574ce14b35164a2a444"
assert sha("/Users/m1/builds/pinkha-next-255b921a/excerpt-find-native/root-complete-verification-r1-independent-closure.json")=="317d10f0f1f4637030e3faba4b1d343949aa3e7fb31d45df237d2a52ad14e54a"
r={"schema":"pinkha-root-bounded-source-intake/1","at":utc(),"status":"PREFLIGHT","steps":[],"sourceSHA256":sha(__file__),"ownDiskBytes":DISK,"ownMemoryBytes":RAM,"nativeReplay":False}
handles=[];retired={};lease=None;env=dict(os.environ,LC_ALL="C")
def save():write(base/"receipt.json",r)
def closed(p):
 result={"pid":p.pid,"pgid":p.pid,"exit":p.poll(),"reaped":p.poll() is not None}
 for key,fn in [("pidState",os.kill),("groupState",os.killpg)]:
  try:fn(p.pid,0);result[key]="PRESENT"
  except ProcessLookupError:result[key]="ESRCH"
  except PermissionError:result[key]="EPERM"
 return result
def record_closure(p):
 observation=closed(p)
 if id(p) not in retired and observation["reaped"] and observation["pidState"]==observation["groupState"]=="ESRCH":
  retired[id(p)]={**observation,"identityRetiredAt":utc(),"futureSignalAuthority":False}
 if id(p) in retired:
  return {**retired[id(p)],"currentNumericObservation":observation,"reacquiresSignalAuthority":False}
 return observation
def stop_owned(p):
 if id(p) in retired:
  return {"actions":[],"identityAlreadyRetired":True,"closure":retired[id(p)]}
 actions=[]
 if p.poll() is None:
  try:os.killpg(p.pid,signal.SIGTERM);actions.append("TERM")
  except ProcessLookupError:actions.append("TERM_ESRCH")
  try:p.wait(timeout=8)
  except subprocess.TimeoutExpired:
   if p.poll() is None:
    try:os.killpg(p.pid,signal.SIGKILL);actions.append("KILL")
    except ProcessLookupError:actions.append("KILL_ESRCH")
   p.wait(timeout=8)
 return {"actions":actions,"closure":record_closure(p)}
def command(argv,label,timeout=30,accepted=(0,)):
 out=base/(label+".stdout");err=base/(label+".stderr")
 entry={"label":label,"argv":argv,"started":utc()}
 p=None
 with out.open("xb") as of,err.open("xb") as ef:
  try:
   previous_mask=signal.pthread_sigmask(signal.SIG_BLOCK,{signal.SIGALRM,signal.SIGHUP,signal.SIGINT,signal.SIGTERM})
   try:
    envelope=("import json,os,signal,sys; "
     "signal.pthread_sigmask(signal.SIG_SETMASK,set(json.loads(sys.argv[1]))); "
     "argv=json.loads(sys.argv[2]); os.execvpe(argv[0],argv,os.environ)")
    launch=[sys.executable,"-c",envelope,json.dumps(sorted(int(x) for x in previous_mask)),json.dumps(argv)]
    p=subprocess.Popen(launch,stdout=of,stderr=ef,start_new_session=True,env=env)
    entry.update(pid=p.pid,pgid=p.pid,exactOriginalArgvExecSamePID=True,launchMaskRestoredBeforeOriginalExec=True)
    handles.append((p,entry));r["steps"].append(entry)
    if lease is not None:lease["children"].append({"pid":p.pid,"pgid":p.pid,"label":label});write(leasePath,lease)
    save()
   finally:
    signal.pthread_sigmask(signal.SIG_SETMASK,previous_mask)
   p.wait(timeout=timeout)
  except BaseException as error:
   entry["interruption"]=repr(error)
   if isinstance(error,subprocess.TimeoutExpired):entry["timeout"]=True
   if p is not None:entry["cleanup"]=stop_owned(p)
   raise
  finally:
   if p is not None:
    entry.update(finished=utc(),closure=record_closure(p),stdoutSHA256=sha(out),stderrSHA256=sha(err));save()
 assert p.returncode in accepted and id(p) in retired and entry["closure"]["pidState"]==entry["closure"]["groupState"]=="ESRCH",entry
 return out,err
def read_command(argv,label,timeout=30,accepted=(0,)):
 out,err=command(argv,label,timeout,accepted);assert err.stat().st_size==0,{"stderr":str(err)}
 assert out.stat().st_size<=8*MIB
 return out.read_bytes()

def amount(v,keys):
 values=[v[k] for k in keys if k in v]
 assert all(type(x) is int and x>=0 for x in values),values
 return max(values) if values else None
def known_device(v):
 return (v.get("schema")=="cherri-app109-owned-device-reservation/1" and v.get("exclusiveDeviceScope") is True
  and v.get("uuid")=="FA7778D8-CC73-45AA-9385-C31E2073E312"
  and v.get("runtime")=="com.apple.CoreSimulator.SimRuntime.iOS-27-2"
  and v.get("workspace")=="/Users/m1/builds/cherri-complete202-final-20261202-01/source")
def admission():
 # Reuse the exact reviewed canonical lifecycle and legacy finite-phase reader.
 # Its six immutable legacy bindings do not release source/UI/device/future owners.
 helperPath=ROOT/"source-inputs"/"canonical-phase-accounting-r2.py"
 proofDirectory=ROOT/"source-inputs"/"canonical-phase-proof-inputs"
 hs=helperPath.lstat();ps=proofDirectory.lstat()
 assert stat.S_ISREG(hs.st_mode) and hs.st_uid==501 and helperPath.resolve()==helperPath and not helperPath.is_symlink()
 assert stat.S_ISDIR(ps.st_mode) and ps.st_uid==501 and proofDirectory.resolve()==proofDirectory and not proofDirectory.is_symlink()
 helperBytes=helperPath.read_bytes()
 assert len(helperBytes)==6408 and hashlib.sha256(helperBytes).hexdigest()=="77ffe2813a58313da5620b0a7681f3547275751c8256cd0a97235bc240a3c5d6"
 accounting={"__name__":"pinkha_owned_phase_accounting"}
 exec(compile(helperBytes,str(helperPath),"exec"),accounting)
 for name in accounting["PROOF_FILES"]:
  path=proofDirectory/name;s=path.lstat()
  assert stat.S_ISREG(s.st_mode) and s.st_uid==501 and s.st_size<1024*1024 and path.resolve()==path and not path.is_symlink()
 r["accountingHelperSHA256"]=hashlib.sha256(helperBytes).hexdigest()
 r["legacyPhasePrimaryProofs"]=accounting["validate_proofs"](proofDirectory)
 diskKeys=["estimate_incremental_bytes","estimatedIncrementalBytes","estimated_incremental_bytes","diskBudgetBytes","incremental_bytes"]
 memoryKeys=["estimate_incremental_memory_bytes","estimate_memory_bytes","estimatedMemoryBytes","estimated_memory_bytes","memoryBudgetBytes","memory_bytes","ram_bytes"]
 live=[];terminal=[]
 for path in sorted(ledger.glob("*.json")):
  raw=path.read_bytes();v=json.loads(raw);assert isinstance(v,dict)
  value=v.get("state")
  item={"path":str(path),"sha256":hashlib.sha256(raw).hexdigest()}
  classification=accounting["classify_resource_phase"](v,path,item["sha256"])
  if classification["terminal"]:
   terminal.append({**item,"classification":classification,"record":v});continue
  disk=amount(v,diskKeys);memory=amount(v,memoryKeys)
  assert disk is not None or known_device(v),{"unquantifiedHeldDisk":item,"state":value}
  assert not (v.get("agent_id")==AGENT and v.get("conversation_id")==CONV and
              ("cache-restore" in str(v.get("workspace","")) or "root-archive" in str(v.get("workspace","")))),{"ownOverlap":item}
  live.append({**item,"record":v,"disk":disk,"memory":memory,"unknownDisk":disk is None,"unknownMemory":memory is None})
 peers=spec["peers"];assert len(peers)==3
 expectedAgents={"agent-30674a23edc04dc3b3771c6d255c64dd","agent-3f0aa566e5f5467cb3a39b8f30884658","agent-ebb7b5e133444fe2b05edab1e3730b6d"}
 assert {x["agent_id"] for x in peers}==expectedAgents
 disk=sum(x["disk"] or 0 for x in live);memory=sum(x["memory"] or 0 for x in live)
 for peer in peers:
  assert peer["conversation_id"]==CONV and type(peer["diskBytes"]) is int and type(peer["memoryBytes"]) is int
  assert peer["diskBytes"]>=0 and peer["memoryBytes"]>=0
  matches=[x for x in live if x["record"].get("agent_id")==peer["agent_id"] and x["record"].get("conversation_id")==CONV]
  disk+=max(0,peer["diskBytes"]-sum(x["disk"] or 0 for x in matches))
  memory+=max(0,peer["memoryBytes"]-sum(x["memory"] or 0 for x in matches))
 mp=read_command(["/usr/bin/memory_pressure","-Q"],"memory-pressure-before").decode()
 hw=int(read_command(["/usr/sbin/sysctl","-n","hw.memsize"],"hw-memory").strip())
 match=re.search(r"System-wide memory free percentage:\s*(\d+)%",mp);assert match
 available=hw*int(match.group(1))//100;free=shutil.disk_usage(base).free
 r["admission"]={"liveLeases":live,"explicitFinished":terminal,"peers":peers,"freeDisk":free,
  "requiredDisk":disk+4*GIB+DISK,"availableMemory":available,"requiredMemory":memory+2*GIB+RAM,
   "prospectiveRootColdForecast":{"diskBytes":0,"memoryBytes":0,"suspendedByRoot":True,"reason":"Actual cold terminal Drive quota failure and verified closure at19:13; Root released future5GiB/512MiB at19:14. Original caches remain retained."},
  "unknownMemoryPolicy":"Unknown remains explicit and ownership held; actual measured free memory and known/max forecasts apply",
  "processCountsAreNotGates":True,"at":utc()}
 save();assert free>=r["admission"]["requiredDisk"] and available>=r["admission"]["requiredMemory"],"Actual disk/RAM admission failed"

def perform_intake():
 root=pathlib.Path("/Users/m1/builds/pinkha-next-255b921a");repo=root/"color-cohort"
 def g(*a):
  out,err=command(["git","-C",str(repo),*a],"git-%03d"%len(handles),timeout=100)
  return out.read_bytes()
 with (root/".root-intake.lock").open("a+") as lock:
  fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
  assert g("rev-parse","HEAD").decode().strip()=="cdd66b2399dc5e9ffb65f2e96e4cf5f4a6cf1011"
  branch=g("branch","--show-current").decode().strip();assert branch=="codex/chatgpt-wave15-next-qualified-cohort-20261205"
  refs_before_rows=g("show-ref","--head").decode().splitlines()
  assert all(len(x.split())==2 for x in refs_before_rows)
  refs_before={x.split()[1]:x.split()[0] for x in refs_before_rows};assert len(refs_before)==len(refs_before_rows)
  mutable_refs={"HEAD","refs/heads/"+branch,"refs/remotes/origin/"+branch}
  assert mutable_refs<=set(refs_before) and all(refs_before[k]=="cdd66b2399dc5e9ffb65f2e96e4cf5f4a6cf1011" for k in mutable_refs)
  before=g("status","--porcelain=v1","-z","--untracked-files=all");assert len([x for x in before.split(b"\0") if x])==19
  assert len(before)==4296 and hashlib.sha256(before).hexdigest()=="3852ef91bbcba5f1bd20479010c7911185a6e10cac5f31082696dc3c819e79b3"
  assert g("diff","--cached","--name-only")==b""
  pinpaths=["Modules/AnytypeCore/Package.resolved","Tools/OriginalQuickCaptureStorageValidation/Package.resolved"]
  pins={p:sha(repo/p) for p in pinpaths};assert set(pins.values())=={"2f954cde7171de1a6db214e26feda761e986ac0e07b39f9ec2809a99dc30cbfd"}
  rootoldproof=repo/"evidence/bounded-context-root-verification-20261206.json";assert sha(rootoldproof)=="630407dd2075290f0aecb272c4c5493f85c65b40e90912feb71428bc8ec03a94"
  publications=[]
  for s in specs:
   previous=g("rev-parse","HEAD").decode().strip();assert sha(s["proof"])==s["proofSHA256"]
   g("-c","gc.auto=0","-c","maintenance.auto=false","fetch","origin",s["leaf"])
   bases=g("merge-base","--all",previous,s["leaf"]).decode().splitlines()
   assert set(bases)==set(s["expectedMergeBases"]),(s["label"],bases)
   proposed=g("merge-tree","--write-tree",previous,s["leaf"]).decode().splitlines()
   assert len(proposed)==1 and re.fullmatch(r"[0-9a-f]{40}",proposed[0]),proposed
   proposed_tree=proposed[0]
   changes=g("diff","--name-only",previous,proposed_tree).decode().splitlines();assert changes
   for p in changes:assert p in s.get("allowedPaths",[]) or any(p.startswith(x) for x in s["allowedPrefixes"]),(s["label"],p)
   assert len(changes)==s["expectedScopedPathCount"] and hashlib.sha256(("\n".join(sorted(changes))+"\n").encode()).hexdigest()==s["expectedScopedPathsSHA256"],(s["label"],"Exact reviewed path set changed",changes)
   r.setdefault("mergePreviews",[]).append({"previous":previous,"leaf":s["leaf"],"allCommonBases":bases,"proposedTree":proposed_tree,"scopedPaths":changes});save()
   g("merge","--no-ff","--no-edit",s["leaf"]);merge=g("rev-parse","HEAD").decode().strip()
   assert g("rev-parse","HEAD^{tree}").decode().strip()==proposed_tree,"Actual merge must equal canonical preflight tree"
   assert g("status","--porcelain=v1","-z","--untracked-files=all")==before
   actual=g("diff","--name-only",previous,merge).decode().splitlines();assert sorted(actual)==sorted(changes)
   for p in changes:assert g("rev-parse","HEAD:"+p)==g("rev-parse",s["leaf"]+":"+p),(p,"merge changed source")
   d=repo/"docs/validation"/("20261207-next-"+s["label"]+"-intake");assert not d.exists();d.mkdir()
   shutil.copyfile(s["proof"],d/"root-verification.json")
   receipt={"schema":"pinkha-root-scoped-intake-v1","at":datetime.datetime.now(datetime.timezone.utc).isoformat(),"conversation":"conv-255b921ab603498188a57fe1ea49dfdb","agent":"agent-47d24eb4e77347f6a89ad79ed46edd17","previousHead":previous,"source":s["source"],"leaf":s["leaf"],"merge":merge,"proposedTree":proposed_tree,"allCommonBases":bases,"scope":actual,"rootProofSHA256":s["proofSHA256"],"qualification":s["facts"],"preexistingStatusPreserved":True,"nativeReplay":False}
   (d/"receipt.json").write_text(json.dumps(receipt,indent=2)+"\n")
   (d/"README.md").write_text("# Root scoped intake: "+s["label"]+"\n\n"+s["description"]+"\n\nSource: "+s["source"]+"\n\nReviewed leaf: "+s["leaf"]+"\n\nPrevious root: "+previous+"\n\nMerge: "+merge+"\n\nRoot verification SHA-256: "+s["proofSHA256"]+"\n\nAll19 preexisting Git status entries, including the two untracked original pin files and root-owned untracked proof, remain byte-for-byte unchanged. No simulator or compiler was started for this intake. Broader research tasks and full App/device gates stay open for their remaining acceptance requirements.\n")
   own=[str((d/x).relative_to(repo)) for x in ["README.md","receipt.json","root-verification.json"]]
   g("add","--",*own);assert sorted(g("diff","--cached","--name-only").decode().splitlines())==sorted(own)
   g("diff","--cached","--check");g("commit","-m","Record independently verified "+s["label"]+" intake")
   head=g("rev-parse","HEAD").decode().strip();assert g("status","--porcelain=v1","-z","--untracked-files=all")==before
   for p,h in pins.items():assert sha(repo/p)==h
   assert sha(rootoldproof)=="630407dd2075290f0aecb272c4c5493f85c65b40e90912feb71428bc8ec03a94"
   g("push","origin","HEAD:refs/heads/"+branch)
   assert g("ls-remote","origin","refs/heads/"+branch).decode().split()[0]==head
   refs_after_rows=g("show-ref","--head").decode().splitlines()
   assert all(len(x.split())==2 for x in refs_after_rows)
   refs_after={x.split()[1]:x.split()[0] for x in refs_after_rows};assert len(refs_after)==len(refs_after_rows)
   assert set(refs_after)==set(refs_before) and all(refs_after[k]==v for k,v in refs_before.items() if k not in mutable_refs),"Unrelated repository refs changed"
   assert all(refs_after[k]==head for k in mutable_refs)
   r["repositoryRefPreservation"]={"before":refs_before,"after":refs_after,"authorizedChangedRefs":sorted(mutable_refs),"allOtherRefsUnchanged":True};save()
   out={"at":datetime.datetime.now(datetime.timezone.utc).isoformat(),"label":s["label"],"head":head,"previousHead":previous,"merge":merge,"source":s["source"],"leaf":s["leaf"],"normalPush":True,"proofSHA256":s["proofSHA256"],"receiptSHA256":sha(d/"receipt.json"),"preexistingStatusUnchanged":True,"nativeReplay":False}
   ev=base;ev.mkdir(exist_ok=True);dest=ev/"publication-r1.json";assert not dest.exists();dest.write_text(json.dumps(out,indent=2)+"\n");publications.append(out)
  return {"publications":publications,"head":g("rev-parse","HEAD").decode().strip(),"statusRecords":19}
 
def alarm(s,f):raise TimeoutError("Finite root source intake deadline")
def interrupt(s,f):raise InterruptedError("Owned source intake interrupted")
for sig in [signal.SIGHUP,signal.SIGINT,signal.SIGTERM]:signal.signal(sig,interrupt)
signal.signal(signal.SIGALRM,alarm)
try:
 signal.alarm(480)
 admission()
 lease={"project":"Anytype / Pinkha","workspace":str(base),"state":"running","pid":os.getpid(),"started":utc(),"estimate_incremental_bytes":DISK,"estimate_memory_bytes":RAM,"agent_id":AGENT,"conversation_id":CONV,"purpose":"Qualified original ExcerptFind Core10 normal Git intake; App/device gates remain open; no native tests","children":[{"pid":p.pid,"pgid":p.pid,"label":e["label"]} for p,e in handles]}
 write(leasePath,lease)
 r["publication"]=perform_intake();r["status"]="QUALIFIED_SOURCE_NORMAL_PUSHED"
except BaseException as exc:
 r["status"]="ERROR_OR_INCOMPLETE";r["error"]=repr(exc);r["traceback"]=traceback.format_exc()
finally:
 signal.alarm(0)
 for p,e in handles:
  if id(p) not in retired and p.poll() is None:e["cleanup"]=stop_owned(p)
  e["finalObservation"]=closed(p)
 done=all(id(p) in retired and e.get("closure",{}).get("reaped") and e["closure"]["pidState"]==e["closure"]["groupState"]=="ESRCH" for p,e in handles)
 r.update(finished=utc(),allActualChildrenClosedAtReturn=done,currentNumericObservationsAreNotNewSignalAuthority=True,controllerRSSBytes=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss)
 if lease is not None:
  lease.update(state="finished" if done else "running",closure_state="verified" if done else "pending",finished=utc() if done else None,exit_code=0 if r["status"]=="QUALIFIED_SOURCE_NORMAL_PUSHED" else 1);write(leasePath,lease)
 save();print(json.dumps({"status":r["status"],"receipt":str(base/"receipt.json"),"receiptSHA256":sha(base/"receipt.json"),"publication":r.get("publication"),"children":len(handles),"allClosed":done,"error":r.get("error"),"finished":r["finished"]}))
sys.exit(0 if r["status"]=="QUALIFIED_SOURCE_NORMAL_PUSHED" and done else 1)
