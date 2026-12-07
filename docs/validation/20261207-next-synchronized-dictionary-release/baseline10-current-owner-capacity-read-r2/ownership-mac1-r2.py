import json
CFG=json.loads("{\"scope\":[\"Modules/AnytypeCore/AnytypeCore/Utils/Synchronized colections/SynchronizedDictionary.swift\",\"Modules/AnytypeCore/Tests/AnytypeCoreTests/SynchronizedDictionaryReleaseTests.swift\",\"docs/validation/20261207-next-synchronized-dictionary-release/\"],\"work\":\"/Users/m1/builds/pinkha-next-synchronized-dictionary-baseline-r1-255b921a\",\"control\":\"/Users/m1/builds/pinkha-next-synchronized-dictionary-controls-255b921a/native-r1\",\"source\":\"dd3d8eaf1a591c45bccb7a0fcddf9db076464b6e\",\"host\":\"109bcd84-6a7a-475f-9c53-0cf427912d04\",\"peers\":[{\"agent_id\":\"agent-47d24eb4e77347f6a89ad79ed46edd17\",\"conversation_id\":\"conv-255b921ab603498188a57fe1ea49dfdb\",\"diskBytes\":268435456,\"label\":\"root\",\"memoryBytes\":268435456,\"note\":\"Current Root source/read forecast; original owners remain held.\"},{\"agent_id\":\"agent-30674a23edc04dc3b3771c6d255c64dd\",\"conversation_id\":\"conv-255b921ab603498188a57fe1ea49dfdb\",\"diskBytes\":603979776,\"label\":\"research\",\"memoryBytes\":1879048192,\"note\":\"Current Heading55a01f manual512/1536 plus source64/256 remains held after reported no-child refusal until explicit Root disposition. This is read-only context, not an allocation or release.\"},{\"agent_id\":\"agent-ebb7b5e133444fe2b05edab1e3730b6d\",\"conversation_id\":\"conv-255b921ab603498188a57fe1ea49dfdb\",\"diskBytes\":167772160,\"label\":\"pdf\",\"memoryBytes\":268435456,\"note\":\"Current PDF source160/256 only, exact actual Root disposition d3f35a2eb539378cf6337caa38458d7ef89ea3d7e53d7afaad079b884ea6705f. Original physical source/evidence/cache remain held; no future Native/custody release is inferred.\"}],\"canon\":\"\\\"\\\"\\\"Read-only finite-phase resource accounting. Never releases owner/UI/device/workspace obligations.\\\"\\\"\\\"\\nimport hashlib\\nimport json\\nimport os\\nfrom pathlib import Path\\n\\nLEGACY_PHASES = json.loads(\\\"{\\\\\\\"/Users/m1/.local/state/mac-storage/leases/cherri-next-inspector-observed-import-4343abda-native02.json\\\\\\\":{\\\\\\\"sha256\\\\\\\":\\\\\\\"18b85f22d78282b2ce461cc100f9095909b463c3b657edc317fc89a2dc7fcf97\\\\\\\",\\\\\\\"pids\\\\\\\":[62102]},\\\\\\\"/Users/m1/.local/state/mac-storage/leases/inspector-4343abda-mac1-import-child-01.json\\\\\\\":{\\\\\\\"sha256\\\\\\\":\\\\\\\"9f991917e928a48b91b182f0f3c7dfd3f8d22442c0e217df08b88fd0ac42af8a\\\\\\\",\\\\\\\"pids\\\\\\\":[39295,39308]},\\\\\\\"/Users/m1/.local/state/mac-storage/leases/inspector-4343abda-mac1-import-01.json\\\\\\\":{\\\\\\\"sha256\\\\\\\":\\\\\\\"8dc6498fdc1a541efc597e30a19c73b485f156e3cb5a0ff13bc264dbd31a6b01\\\\\\\",\\\\\\\"pids\\\\\\\":[18863,18872]},\\\\\\\"/Users/m1/.local/state/mac-storage/leases/cherri-next-inspector-observed-import-4343abda-native03.json\\\\\\\":{\\\\\\\"sha256\\\\\\\":\\\\\\\"93369e574b1c23ed0cee430e1eb154ca80b7fe8cc1a0fe12253d54f95f824374\\\\\\\",\\\\\\\"pids\\\\\\\":[68670]},\\\\\\\"/Users/m1/.local/state/mac-storage/leases/cherri-next-function-device-baseline01-4343abda.json\\\\\\\":{\\\\\\\"sha256\\\\\\\":\\\\\\\"410facbf5609abbe7dc42fe064cbd493d34e82fffe5300f9c8f874239ab06415\\\\\\\",\\\\\\\"pids\\\\\\\":[25495]},\\\\\\\"/Users/m1/.local/state/mac-storage/leases/cherri-next-inspector-observed-import-4343abda-native01.json\\\\\\\":{\\\\\\\"sha256\\\\\\\":\\\\\\\"d006a8ec568573303f30e0d85fcbb3a6cc3c954dcfda11af3aefc927c7b6b245\\\\\\\",\\\\\\\"pids\\\\\\\":[60687]}}\\\")\\nPROOF_FILES = {\\n    \\\"root-cold-r4-receipt.json\\\": \\\"5e74175d5a92828b1b988b3cc2b7d06807564d0d457ab43d10fc930c434a6415\\\",\\n    \\\"legacy-primary.json\\\": \\\"e7bf5b30044e114eae4efb441f86daa0adecd12a3ee721030c661b9f405e4448\\\",\\n    \\\"legacy-native03-current-closure.json\\\": \\\"736b12c745016f95dfab3ec91c0d23b5861fd6a53a745a2a668fbf5db3e7ed02\\\",\\n}\\n\\ndef validate_proofs(directory):\\n    \\\"\\\"\\\"Bind accepted original R4 plus original 0/0/1-invocation and reaped-child evidence.\\\"\\\"\\\"\\n    directory = Path(directory)\\n    records = {}\\n    metadata = []\\n    for name, expected in PROOF_FILES.items():\\n        path = directory / name\\n        raw = path.read_bytes()\\n        actual = hashlib.sha256(raw).hexdigest()\\n        if actual != expected:\\n            raise ValueError({\\\"changedLegacyPrimaryProof\\\": str(path), \\\"actual\\\": actual})\\n        records[name] = json.loads(raw)\\n        metadata.append({\\\"path\\\": str(path), \\\"bytes\\\": len(raw), \\\"sha256\\\": actual})\\n    original = records[\\\"root-cold-r4-receipt.json\\\"]\\n    if original.get(\\\"status\\\") != \\\"ALL_PUT_GET_VERIFIED\\\" or original.get(\\\"allActualChildrenClosed\\\") is not True:\\n        raise ValueError(\\\"Original accepted R4 custody is not closed\\\")\\n    bound = {row[\\\"path\\\"]: row for row in original[\\\"terminalFailedPhaseObservations\\\"]}\\n    if set(bound) != set(LEGACY_PHASES):\\n        raise ValueError(\\\"Original six legacy phase bindings changed\\\")\\n    for path, expected in LEGACY_PHASES.items():\\n        row = bound[path]\\n        checks = row[\\\"checks\\\"]\\n        if (row[\\\"sha256\\\"] != expected[\\\"sha256\\\"] or row.get(\\\"phaseTerminal\\\") is not True\\n            or [check[\\\"processId\\\"] for check in checks] != expected[\\\"pids\\\"]\\n            or not all(check[\\\"pid\\\"] == check[\\\"group\\\"] == \\\"ESRCH\\\" for check in checks)):\\n            raise ValueError({\\\"originalLegacyBindingMismatch\\\": path})\\n    return metadata\\n\\ndef observe_recorded_identity(number):\\n    \\\"\\\"\\\"Observation only: never assumes an absent/reused numeric PID proves owner release.\\\"\\\"\\\"\\n    row = {\\\"recordedNumericID\\\": number}\\n    for label, function in ((\\\"pid\\\", os.kill), (\\\"sameNumericGroup\\\", os.killpg)):\\n        try:\\n            function(number, 0)\\n            row[label] = \\\"PRESENT\\\"\\n        except ProcessLookupError:\\n            row[label] = \\\"ESRCH\\\"\\n        except PermissionError:\\n            row[label] = \\\"EPERM\\\"\\n        except OSError as error:\\n            row[label] = \\\"ERROR:\\\" + str(error.errno)\\n    return row\\n\\ndef classify_resource_phase(record, path, raw_sha256, *, execution_evidence=None,\\n                            observer=observe_recorded_identity):\\n    \\\"\\\"\\\"Completed finite phase or retained obligation; business status is never a lifecycle fallback.\\\"\\\"\\\"\\n    state = record.get(\\\"state\\\")\\n    state = state.strip().lower() if isinstance(state, str) else None\\n    closure = record.get(\\\"closure_state\\\")\\n    closure = closure.strip().lower() if isinstance(closure, str) else closure\\n    common = {\\\"ownerAndUIObligationsReleased\\\": False,\\n              \\\"businessStatus\\\": record.get(\\\"status\\\"), \\\"rawState\\\": record.get(\\\"state\\\")}\\n    if execution_evidence is not None:\\n        return {**common, \\\"terminal\\\": False, \\\"reason\\\": \\\"CONCRETE_SAME_PHASE_EXECUTION\\\",\\n                \\\"executionEvidence\\\": execution_evidence}\\n    if record.get(\\\"closure_pending\\\", False) or closure in (\\\"pending\\\", \\\"unverified\\\"):\\n        return {**common, \\\"terminal\\\": False, \\\"reason\\\": \\\"EXPLICIT_PROCESS_CLOSURE_UNRESOLVED\\\"}\\n    if state == \\\"finished\\\":\\n        return {**common, \\\"terminal\\\": True, \\\"reason\\\": \\\"EXPLICIT_FINISHED_FINITE_PHASE\\\"}\\n    expected = LEGACY_PHASES.get(str(path))\\n    if expected is None:\\n        return {**common, \\\"terminal\\\": False, \\\"reason\\\": \\\"MISSING_UNKNOWN_OR_NONTERMINAL_STATE\\\"}\\n    if raw_sha256 != expected[\\\"sha256\\\"]:\\n        return {**common, \\\"terminal\\\": False, \\\"reason\\\": \\\"EXACT_LEGACY_RECORD_CHANGED\\\"}\\n    # Hash binds the exact original failed outcome, completed marker, owner,\\n    # declared numeric PID/child and optional original receipt. No general\\n    # status=failed, age, no-PID or historical-device exception is introduced.\\n    declared = [record[key] for key in (\\\"pid\\\", \\\"child_pid\\\")\\n                if type(record.get(key)) is int and record[key] > 0]\\n    if declared != expected[\\\"pids\\\"] or not (record.get(\\\"finished\\\") or record.get(\\\"completedUTC\\\")):\\n        return {**common, \\\"terminal\\\": False, \\\"reason\\\": \\\"LEGACY_COMPLETION_BINDING_MISMATCH\\\"}\\n    checks = [observer(number) for number in declared]\\n    closed = all(check[\\\"pid\\\"] == check[\\\"sameNumericGroup\\\"] == \\\"ESRCH\\\" for check in checks)\\n    return {**common, \\\"terminal\\\": closed,\\n            \\\"reason\\\": \\\"EXACT_PRIOR_CLOSED_FAILED_FINITE_PHASE\\\" if closed else \\\"LEGACY_IDENTITY_NOT_CLOSED\\\",\\n            \\\"freshDiagnostics\\\": checks, \\\"priorProofSHA256\\\": PROOF_FILES[\\\"root-cold-r4-receipt.json\\\"],\\n            \\\"originalPrimarySHA256\\\": PROOF_FILES[\\\"legacy-primary.json\\\"],\\n            \\\"originalReapedChildProofSHA256\\\": PROOF_FILES[\\\"legacy-native03-current-closure.json\\\"],\\n            \\\"scope\\\": \\\"Same numeric groups were checked in original R4; no undocumented PGID, UI or device release is inferred.\\\"}\\n\",\"canonSHA\":\"77ffe2813a58313da5620b0a7681f3547275751c8256cd0a97235bc240a3c5d6\",\"qualifiedRoot\":\"83eac610282470663ef9ae493070ee4576f07d49\",\"rootRepository\":\"/Users/m1/builds/pinkha-next-255b921a/color-cohort\",\"dictionarySourceSHA256\":\"8a65129f10093e643f35fb0e58e3892975bd1e1dd56dd6c9f0a2400ee530c8db\",\"declaredCachePaths\":[\"/Users/m1/builds/pinkha-next-synchronized-dictionary-baseline-r1-255b921a/cache\",\"/Users/m1/builds/pinkha-next-synchronized-dictionary-baseline-r1-255b921a/cache/derived-data\",\"/Users/m1/builds/pinkha-next-synchronized-dictionary-baseline-r1-255b921a/cache/source-packages\",\"/Users/m1/builds/pinkha-next-synchronized-dictionary-baseline-r1-255b921a/cache/package-cache\",\"/Users/m1/builds/pinkha-next-synchronized-dictionary-baseline-r1-255b921a/cache/clang-modules\",\"/Users/m1/builds/pinkha-next-synchronized-dictionary-baseline-r1-255b921a/cache/swift-modules\",\"/Users/m1/builds/pinkha-next-synchronized-dictionary-baseline-r1-255b921a/cache/tmp\",\"/Users/m1/builds/pinkha-next-synchronized-dictionary-baseline-r1-255b921a/cache/source-packages/repositories\",\"/Users/m1/builds/pinkha-next-synchronized-dictionary-baseline-r1-255b921a/cache/package-cache/repositories\",\"/Users/m1/builds/pinkha-next-synchronized-dictionary-baseline-r1-255b921a/cache/source-packages/checkouts\",\"/Users/m1/builds/pinkha-next-synchronized-dictionary-baseline-r1-255b921a/cache/source-packages/artifacts\",\"/Users/m1/builds/pinkha-next-synchronized-dictionary-baseline-r1-255b921a/cache/source-packages/workspace-state.json\"],\"declaredCachePathSource\":{\"controllerSHA256\":\"90c803c170d29e733e01d6ea687243bd1b8aabd6345206710c4bd42f60d492f8\",\"specSHA256\":\"90bbe5aad2580e07ff66822a20c2d2614fe25ebeb3f4669d4c8f9924248703c6\",\"mode\":\"COLD_CREATE_ONLY_OWN_WORKSPACE\",\"externalWarmPathPrerequisite\":null}}")
import pathlib,json,hashlib,subprocess,os,time,datetime,signal,sys,stat,socket,platform,resource
START=time.monotonic();DEADLINE=START+175
ENV=dict(os.environ,GIT_OPTIONAL_LOCKS="0",GIT_NO_LAZY_FETCH="1",GIT_NO_REPLACE_OBJECTS="1",GIT_TERMINAL_PROMPT="0",GIT_ALLOW_PROTOCOL="")
SIGNALS={signal.SIGHUP,signal.SIGINT,signal.SIGTERM,signal.SIGALRM}
OWNED=[];RETIRED=set();COMMANDS=[]
def interrupted(signum,frame):raise InterruptedError("read-only audit signal "+str(signum))
for sig in SIGNALS:signal.signal(sig,interrupted)
def probe(pid,group=False):
 try:(os.killpg if group else os.kill)(pid,0);return "PRESENT"
 except ProcessLookupError:return "ESRCH"
 except PermissionError:return "EPERM"
def stop(p):
 if id(p) in RETIRED or p.poll() is not None:return
 try:os.killpg(p.pid,signal.SIGTERM)
 except ProcessLookupError:pass
 try:p.wait(timeout=2)
 except subprocess.TimeoutExpired:
  if p.poll() is None:
   try:os.killpg(p.pid,signal.SIGKILL)
   except ProcessLookupError:pass
  p.wait(timeout=3)
def run(argv,limit=4):
 if time.monotonic()>=DEADLINE:raise TimeoutError("read-only audit deadline")
 p=None;began=time.monotonic();row={"argv":argv};COMMANDS.append(row)
 try:
  old=signal.pthread_sigmask(signal.SIG_BLOCK,SIGNALS)
  try:
   envelope='import os,signal,sys,json;signal.pthread_sigmask(signal.SIG_SETMASK,set(json.loads(sys.argv[1])));os.execvpe(sys.argv[2],sys.argv[2:],os.environ)'
   p=subprocess.Popen([sys.executable,"-c",envelope,json.dumps([int(x) for x in old]),*argv],stdout=subprocess.PIPE,stderr=subprocess.PIPE,env=ENV,start_new_session=True)
   OWNED.append(p);row.update(pid=p.pid,pgid=p.pid)
  finally:signal.pthread_sigmask(signal.SIG_SETMASK,old)
  out,err=p.communicate(timeout=min(limit,max(.1,DEADLINE-time.monotonic())))
  row["exitCode"]=p.returncode
  return {"code":p.returncode,"stdout":out.decode("utf-8","replace"),"stderr":err.decode("utf-8","replace")}
 except subprocess.TimeoutExpired:
  row["timeout"]=True;stop(p);out,err=p.communicate(timeout=3)
  row["exitCode"]=p.returncode
  return {"code":p.returncode,"stdout":out.decode("utf-8","replace"),"stderr":err.decode("utf-8","replace"),"timeout":True}
 finally:
  if p is not None:
   if p.poll() is None:stop(p)
   row.update(reaped=p.poll() is not None,pidState=probe(p.pid),groupState=probe(p.pid,True))
   row["verified"]=row["reaped"] and row["pidState"]==row["groupState"]=="ESRCH"
   if row["verified"]:RETIRED.add(id(p))
  row["duration"]=time.monotonic()-began
def git(root,*args):
 return run(["git","--no-optional-locks","-c","protocol.allow=never","-c","core.fsmonitor=false","-c","core.untrackedCache=false","-c","gc.auto=0","-C",str(root),*args])
def physical(root):
 out={}
 for rel in CFG["scope"]:
  p=pathlib.Path(root)/rel
  try:s=p.lstat()
  except FileNotFoundError:continue
  except OSError as e:out[rel]={"error":str(e)};continue
  v={"mode":stat.S_IMODE(s.st_mode),"bytes":s.st_size,"mtimeNS":s.st_mtime_ns}
  if stat.S_ISREG(s.st_mode):
   v["type"]="file"
   if s.st_size<=3*1024**2:
    raw=p.read_bytes();v["sha256"]=hashlib.sha256(raw).hexdigest();v["gitBlob"]=hashlib.sha1(b"blob "+str(len(raw)).encode()+b"\0"+raw).hexdigest()
   else:v["error"]="size bound; contents UNKNOWN"
  elif stat.S_ISLNK(s.st_mode):v.update(type="symlink",target=os.readlink(p))
  else:v["type"]="other"
  out[rel]=v
 return out

def stable_read(path,limit=2*1024**2):
 p=pathlib.Path(path);a=p.lstat()
 assert stat.S_ISREG(a.st_mode) and not p.is_symlink() and a.st_size<=limit
 raw=p.read_bytes();b=p.lstat()
 fields=lambda s:(s.st_dev,s.st_ino,s.st_mode,s.st_uid,s.st_gid,s.st_size,s.st_mtime_ns,s.st_ctime_ns)
 assert fields(a)==fields(b) and len(raw)==a.st_size
 return raw,{"path":str(p),"bytes":len(raw),"sha256":hashlib.sha256(raw).hexdigest(),"mode":stat.S_IMODE(a.st_mode),"uid":a.st_uid,"gid":a.st_gid,"mtimeNS":a.st_mtime_ns}

def exact_path_observation(path):
 p=pathlib.Path(path)
 try:s=p.lstat()
 except FileNotFoundError:return {"path":str(p),"present":False,"absenceKind":"FileNotFoundError","noCreation":True}
 return {"path":str(p),"present":True,"type":"directory" if stat.S_ISDIR(s.st_mode) else "file" if stat.S_ISREG(s.st_mode) else "symlink" if stat.S_ISLNK(s.st_mode) else "other","mode":stat.S_IMODE(s.st_mode),"uid":s.st_uid,"gid":s.st_gid,"bytes":s.st_size,"noMutation":True}

def main():
 assert socket.gethostname()==CFG["host"] and os.getuid()==501 and os.uname().machine=="arm64"
 result={"schema":"pinkha-synchronized-dictionary-baseline-current-readonly-proposal-observation/1","startedUTC":datetime.datetime.now(datetime.timezone.utc).isoformat(),"hostname":socket.gethostname(),"uid":os.getuid(),"readerPid":os.getpid(),"readerPGID":os.getpgrp(),"readOnly":True,"nativeInvocations":0,"cacheReads":0,"gitWrites":0,"sourceWrites":0,"ownerReleaseInferred":False,"errors":[]}
 try:
  result["paths"]=[exact_path_observation(x) for x in ["/Users/m1","/Users/m1/builds",str(pathlib.Path(CFG["control"]).parent),CFG["control"],CFG["work"],"/Users/m1/.local/state/mac-storage","/Users/m1/.local/state/mac-storage/leases","/Users/m1/.local/state/mac-storage/locks"]]
  result["declaredCachePathSource"]=CFG["declaredCachePathSource"]
  result["declaredCachePathsBefore"]=[exact_path_observation(x) for x in CFG["declaredCachePaths"]]
  result["cacheContentReads"]=0
  result["cacheReadsDefinition"]="No cache content or tree reads; exact lstat observations are separately recorded."
  result["contextualPeerForecasts"]=CFG["peers"]
  policies=[("/Users/m1/AGENTS.md","5732d515f02686712a71ddbfaa35e619817971a40abb2a84f861bd41c6293cdc",True),("/Users/m1/builds/AGENTS.md","a77f838d3190af534973dfa965364396a69201f73ac415b1579b0269fa360c76",False),("/Users/m1/.local/share/mac-storage/mac_storage.py","612cb6b337fb1d7dca01f2d9bf361cc7d6462c6297431c2717528918a20bc2b9",True)]
  result["policies"]=[]
  for path,expected,required in policies:
   try:raw,m=stable_read(path)
   except FileNotFoundError:
    assert not required;result["policies"].append({"path":path,"present":False});continue
   m.update(present=True,expectedSHA256=expected,exact=m["sha256"]==expected);result["policies"].append(m)
  source=CFG["canon"];assert hashlib.sha256(source.encode()).hexdigest()==CFG["canonSHA"]
  account={};exec(compile(source,"<exact-canonical-phase-accounting-readonly>","exec"),account)
  lease_paths=sorted(pathlib.Path("/Users/m1/.local/state/mac-storage/leases").glob("*.json"))
  assert len(lease_paths)<=512
  total=0;result["leases"]=[]
  for p in lease_paths:
   raw,m=stable_read(p);total+=len(raw);assert total<=8*1024**2
   value=json.loads(raw);assert isinstance(value,dict)
   m.update(record=value,classification=account["classify_resource_phase"](value,p,m["sha256"]))
   result["leases"].append(m)
  result["leaseInputBytes"]=total;result["canonicalAccountingSHA256"]=CFG["canonSHA"]
  result["freeDiskBytes"]=__import__("shutil").disk_usage("/System/Volumes/Data").free
  result["memoryPressure"]=run(["/usr/bin/memory_pressure","-Q"],4)
  result["physicalMemory"]=run(["/usr/sbin/sysctl","-n","hw.memsize"],4)
  process=run(["/bin/ps","-axo","pid=,ppid=,pgid=,uid=,comm="],4)
  assert process["code"]==0
  result["processObservation"]={"argv":["/bin/ps","-axo","pid=,ppid=,pgid=,uid=,comm="],"stdoutSHA256":hashlib.sha256(process["stdout"].encode()).hexdigest(),"rows":len(process["stdout"].splitlines()),"compilerRows":[x for x in process["stdout"].splitlines() if any(t in x.lower() for t in ["xcodebuild","swift-frontend","swiftc","clang","xctest"])],"processCountsAreDiagnosticOnly":True}
  root=CFG["rootRepository"];result["root"]={"repository":root,"expectedQualifiedHead":CFG["qualifiedRoot"]}
  for label,argv in [("head",["rev-parse","--verify","HEAD"]),("branch",["symbolic-ref","-q","HEAD"]),("scopeStatus",["status","--porcelain=v1","--untracked-files=all","--",*CFG["scope"]]),("scopeIndex",["ls-files","--stage","--",*CFG["scope"]]),("scopeTree",["ls-tree","-r","HEAD","--",*CFG["scope"]]),("headAfter",["rev-parse","--verify","HEAD"])]:
   result["root"][label]=git(root,*argv)
  result["root"]["physical"]=physical(root)
  result["root"]["qualifiedHeadObserved"]=result["root"]["head"]["code"]==result["root"]["headAfter"]["code"]==0 and result["root"]["head"]["stdout"].strip()==result["root"]["headAfter"]["stdout"].strip()==CFG["qualifiedRoot"]
  result["root"]["scopeCleanObserved"]=result["root"]["scopeStatus"]["code"]==0 and result["root"]["scopeStatus"]["stdout"]==""
  result["declaredCachePathsAfter"]=[exact_path_observation(x) for x in CFG["declaredCachePaths"]]
  result["declaredCacheMetadataStableObserved"]=result["declaredCachePathsAfter"]==result["declaredCachePathsBefore"]
  result["cacheMetadataObservations"]=len(result["declaredCachePathsBefore"])+len(result["declaredCachePathsAfter"])
  result["proposalOnly"]=True;result["futureAdmissionRequired"]=True;result["headingPriorityWindowRetained"]=True
 except BaseException as e:
  result["errors"].append({"type":type(e).__name__,"message":str(e)})
 finally:
  for p in OWNED:
   if id(p) not in RETIRED:stop(p)
  result["commands"]=COMMANDS;result["allOwnedCommandGroupsClosed"]=all(x.get("verified") for x in COMMANDS)
  result["elapsedSeconds"]=time.monotonic()-START
  result["endedUTC"]=datetime.datetime.now(datetime.timezone.utc).isoformat()
  result["peakSelfRSSBytes"]=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss
 return result
try:os.setsid()
except PermissionError:assert os.getpid()==os.getpgrp()
DEADLINE=START+30
signal.alarm(34)
result=main()
signal.alarm(0)
print(json.dumps(result,ensure_ascii=False,sort_keys=True))
