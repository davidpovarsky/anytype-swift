#!/usr/bin/env python3
import pathlib,json,hashlib,subprocess,fcntl,datetime,shutil,os,signal,sys,socket,stat,re,time,traceback,resource
P=pathlib.Path;GIB=1024**3;MIB=1024**2
CONV="conv-255b921ab603498188a57fe1ea49dfdb";AGENT="agent-47d24eb4e77347f6a89ad79ed46edd17"
ROOT=P("/Users/m1/builds/pinkha-next-root-cache-restore-255b921a")
base=P("/Users/m1/builds/pinkha-next-255b921a/evidence/intake-document-comparison-controller-20261206");assert not base.exists();base.mkdir()
DISK=256*MIB;RAM=256*MIB
ledger=P("/Users/m1/.local/state/mac-storage/leases");leasePath=ledger/"pinkha-next-root-document-comparison-intake-255b921a-r1.json";assert not leasePath.exists()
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
specs=json.loads("[{\"label\":\"document-comparison\",\"leaf\":\"e99cdf107989fc59a0430bbe7412bf489bcd46ad\",\"source\":\"2d6cd6c96f83068169b2a40d751c4aef912a7f7a\",\"proof\":\"/Users/m1/builds/pinkha-next-255b921a/evidence/intake-document-comparison-20261206/root-verification-r2.json\",\"proofSHA256\":\"726adf29884ef545b8b4803b2827d6c13967e425ceab8d527df456376d48586c\",\"allowedPaths\":[\"Modules/PinkhaKit/Sources/PinkhaKit/Authoring/Research/PinkhaDocumentReferenceComparison.swift\",\"Modules/PinkhaKit/Tests/PinkhaKitTests/Authoring/Research/PinkhaDocumentReferenceComparisonTests.swift\",\"Anytype/Sources/Pinkha/Authoring/Research/PinkhaDocumentReferenceComparisonView.swift\",\"Anytype/Sources/Pinkha/Authoring/Research/PinkhaResearchWorkspaceModel.swift\",\"Anytype/Sources/Pinkha/Authoring/Research/PinkhaResearchWorkspaceView.swift\"],\"allowedPrefixes\":[\"docs/validation/20261206-next-document-comparison/\"],\"facts\":{\"actualNativeMethodsPassed\":11,\"actualNativeFailed\":0,\"actualAppGrammarFilesPassed\":3,\"packetSHA256\":\"a0fb39d2ec445091973cd0537da091b3a04094f5670130061f0610a2e2b73295\",\"packetMembers\":819,\"packetIndexed\":818,\"sourceGitBindings\":287,\"originalKitGitBindings\":417,\"supplementalOriginalGitBindings\":2,\"actualSealedAndLiveBinaryMembers\":38,\"actualOriginalChildrenClosed\":4,\"threeLocksAvailable\":true,\"sourceFiveExactAcrossNativeLeaf\":true,\"retainedCompileFailure\":{\"methodsExecuted\":0,\"packetMembers\":854,\"indexedFiles\":853,\"actualCompileProducts\":88,\"correction\":\"Two try tokens only; complete inverse preserves failed fixture and all product bytes.\"},\"nativeSource\":\"2d6cd6c96f83068169b2a40d751c4aef912a7f7a\",\"testedQualifiedBase\":\"5a11a929ec4a5e4127b1c4e0872dd16ac315f58c\",\"rootIndependentProofSHA256\":\"726adf29884ef545b8b4803b2827d6c13967e425ceab8d527df456376d48586c\",\"AppTypecheck\":\"NOT_RUN\",\"mountedOwnerProviderReader\":\"NOT_RUN\",\"device\":\"NOT_RUN\",\"fullIDEA09\":\"OPEN\",\"nativeReplay\":false,\"ownerDeviceUIObligationsReleased\":false},\"description\":\"The original research workspace can prepare a comparison of two explicitly selected source occurrences already recorded in a document, preserving ordered duplicate occurrences and the complete original source/edition payload witness. The existing comparison and reader routes retain native owner authority, current scope and actual dismissal checks. Actual original PinkhaKit Core11 passed with zero failures on 2d6cd6c; three App files passed grammar only. Root independently verified all819 packet members,287 source Git bindings,417 original Kit bindings,2 supplemental original bindings,38 sealed and live binary members, the four original child closures and three free locks. The retained first attempt executed zero methods after a two-token fixture compilation failure; its complete854-member packet and88 compile products remain. Native execution used qualified base5a11; unrelated later Root PDF changes do not imply whole-union replay. App typecheck, mounted original owner/provider/reader, physical device and full IDEA09 acceptance remain open.\"}]")
spec=json.loads("{\"peers\":[{\"agent_id\":\"agent-30674a23edc04dc3b3771c6d255c64dd\",\"conversation_id\":\"conv-255b921ab603498188a57fe1ea49dfdb\",\"diskBytes\":67108864,\"memoryBytes\":134217728},{\"agent_id\":\"agent-3f0aa566e5f5467cb3a39b8f30884658\",\"conversation_id\":\"conv-255b921ab603498188a57fe1ea49dfdb\",\"diskBytes\":67108864,\"memoryBytes\":134217728},{\"agent_id\":\"agent-ebb7b5e133444fe2b05edab1e3730b6d\",\"conversation_id\":\"conv-255b921ab603498188a57fe1ea49dfdb\",\"diskBytes\":1073741824,\"memoryBytes\":1610612736}]}")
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
  "requiredDisk":disk+4*GIB+DISK+5*GIB,"availableMemory":available,"requiredMemory":memory+2*GIB+RAM+512*MIB,
   "prospectiveRootColdForecast":{"diskBytes":5*GIB,"memoryBytes":512*MIB,"suspendedByRoot":False,"newDeclarationAfterPreservedR1Suspension":True},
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
  assert g("rev-parse","HEAD").decode().strip()=="b584894397e60a66a74584e4515e0137c0472bc5"
  branch=g("branch","--show-current").decode().strip();assert branch=="codex/chatgpt-wave15-next-qualified-cohort-20261205"
  before=g("status","--porcelain","-z");assert len([x for x in before.split(b"\0") if x])==19
  assert g("diff","--cached","--name-only")==b""
  pinpaths=["Modules/AnytypeCore/Package.resolved","Tools/OriginalQuickCaptureStorageValidation/Package.resolved"]
  pins={p:sha(repo/p) for p in pinpaths};assert set(pins.values())=={"2f954cde7171de1a6db214e26feda761e986ac0e07b39f9ec2809a99dc30cbfd"}
  rootoldproof=repo/"evidence/bounded-context-root-verification-20261206.json";assert sha(rootoldproof)=="630407dd2075290f0aecb272c4c5493f85c65b40e90912feb71428bc8ec03a94"
  publications=[]
  for s in specs:
   previous=g("rev-parse","HEAD").decode().strip();assert sha(s["proof"])==s["proofSHA256"]
   base=g("merge-base","HEAD",s["leaf"]).decode().strip()
   changes=g("diff","--name-only",base,s["leaf"]).decode().splitlines();assert changes
   for p in changes:assert p in s.get("allowedPaths",[]) or any(p.startswith(x) for x in s["allowedPrefixes"]),(s["label"],p)
   g("merge","--no-ff","--no-edit",s["leaf"]);merge=g("rev-parse","HEAD").decode().strip()
   assert g("status","--porcelain","-z")==before
   actual=g("diff","--name-only",previous,merge).decode().splitlines();assert sorted(actual)==sorted(changes)
   for p in changes:assert g("rev-parse","HEAD:"+p)==g("rev-parse",s["leaf"]+":"+p),(p,"merge changed source")
   d=repo/"docs/validation"/("20261206-next-"+s["label"]+"-intake");assert not d.exists();d.mkdir()
   shutil.copyfile(s["proof"],d/"root-verification.json")
   receipt={"schema":"pinkha-root-scoped-intake-v1","at":datetime.datetime.now(datetime.timezone.utc).isoformat(),"conversation":"conv-255b921ab603498188a57fe1ea49dfdb","agent":"agent-47d24eb4e77347f6a89ad79ed46edd17","previousHead":previous,"source":s["source"],"leaf":s["leaf"],"merge":merge,"scope":actual,"rootProofSHA256":s["proofSHA256"],"qualification":s["facts"],"preexistingStatusPreserved":True,"nativeReplay":False}
   (d/"receipt.json").write_text(json.dumps(receipt,indent=2)+"\n")
   (d/"README.md").write_text("# Root scoped intake: "+s["label"]+"\n\n"+s["description"]+"\n\nSource: "+s["source"]+"\n\nReviewed leaf: "+s["leaf"]+"\n\nPrevious root: "+previous+"\n\nMerge: "+merge+"\n\nRoot verification SHA-256: "+s["proofSHA256"]+"\n\nThe original16 unstaged historical deletions, two untracked original pin files and root-owned untracked proof remain byte-for-byte unchanged. No simulator or compiler was started for this intake. Product tasks stay open for their remaining acceptance requirements.\n")
   own=[str((d/x).relative_to(repo)) for x in ["README.md","receipt.json","root-verification.json"]]
   g("add","--",*own);assert sorted(g("diff","--cached","--name-only").decode().splitlines())==sorted(own)
   g("diff","--cached","--check");g("commit","-m","Record independently verified "+s["label"]+" intake")
   head=g("rev-parse","HEAD").decode().strip();assert g("status","--porcelain","-z")==before
   for p,h in pins.items():assert sha(repo/p)==h
   assert sha(rootoldproof)=="630407dd2075290f0aecb272c4c5493f85c65b40e90912feb71428bc8ec03a94"
   g("push","origin","HEAD:refs/heads/"+branch)
   assert g("ls-remote","origin","refs/heads/"+branch).decode().split()[0]==head
   out={"at":datetime.datetime.now(datetime.timezone.utc).isoformat(),"label":s["label"],"head":head,"previousHead":previous,"merge":merge,"source":s["source"],"leaf":s["leaf"],"normalPush":True,"proofSHA256":s["proofSHA256"],"receiptSHA256":sha(d/"receipt.json"),"preexistingStatusUnchanged":True,"nativeReplay":False}
   ev=root/"evidence"/("intake-"+s["label"]+"-controller-20261206");ev.mkdir(exist_ok=True);dest=ev/"publication-r1.json";assert not dest.exists();dest.write_text(json.dumps(out,indent=2)+"\n");publications.append(out)
  return {"publications":publications,"head":g("rev-parse","HEAD").decode().strip(),"statusRecords":19}
 
def alarm(s,f):raise TimeoutError("Finite root source intake deadline")
def interrupt(s,f):raise InterruptedError("Owned source intake interrupted")
for sig in [signal.SIGHUP,signal.SIGINT,signal.SIGTERM]:signal.signal(sig,interrupt)
signal.signal(signal.SIGALRM,alarm)
try:
 signal.alarm(480)
 admission()
 lease={"project":"Anytype / Pinkha","workspace":str(base),"state":"running","pid":os.getpid(),"started":utc(),"estimate_incremental_bytes":DISK,"estimate_memory_bytes":RAM,"agent_id":AGENT,"conversation_id":CONV,"purpose":"Qualified document comparison Core11 normal Git intake; no native tests","children":[{"pid":p.pid,"pgid":p.pid,"label":e["label"]} for p,e in handles]}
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
