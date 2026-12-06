import datetime,fcntl,hashlib,json,os,pathlib,re,shutil,signal,socket,stat,subprocess,sys,time,traceback
P=pathlib.Path;G=1024**3;M=1024**2
assert socket.gethostname()=="109bcd84-6a7a-475f-9c53-0cf427912d04" and os.getuid()==501
WORK=P("/Users/m1/builds/pinkha-next-video-preview-255b921a")
UP=P("/Users/m1/builds/pinkha-next-255b921a/color-cohort")
SRC=WORK/"source";LEDGER=P("/Users/m1/.local/state/mac-storage/leases")
AGENT="agent-3f0aa566e5f5467cb3a39b8f30884658";CONV="conv-255b921ab603498188a57fe1ea49dfdb"
REF="abac1221258435fa0fb4656cf1e4130a691b306a"
branch="codex/chatgpt-wave15-next-video-preview-lifetime-20261206"
t=time.monotonic();end=t+240
env=dict(os.environ,GIT_OPTIONAL_LOCKS="0",GIT_TERMINAL_PROMPT="0")
rows=[];children=[];retired={};locks=[];lease=None;leasepath=LEDGER/"pinkha-next-video-preview-255b921a-source-r7.json"
result={"schema":"pinkha-original-video-source-stage/1","source":REF,"sourceStageControllerSHA256":STAGE_SOURCE_SHA,"nativeTests":0,"compiler":False,"generator":False,"commands":rows}
assert not os.path.lexists(WORK/"evidence"/"source-stage-r7.json"),"Refuse any repeated source-stage7 execution"
def now():return datetime.datetime.now(datetime.timezone.utc).isoformat()
def sha(p):
 h=hashlib.sha256()
 with P(p).open("rb") as f:
  for c in iter(lambda:f.read(M),b""):h.update(c)
 return h.hexdigest()
def put(p,v):
 q=p.with_name(p.name+".next-"+str(os.getpid()))
 with q.open("x") as f:json.dump(v,f,indent=2,sort_keys=True);f.write("\n")
 os.replace(q,p)
def closed(p):
 p.poll();d={"reaped":p.returncode is not None,"exit":p.returncode}
 for k,fn in [("pid",os.kill),("group",os.killpg)]:
  try:fn(p.pid,0);d[k]="PRESENT"
  except ProcessLookupError:d[k]="ESRCH"
  except PermissionError:d[k]="EPERM"
 if id(p) not in retired and d["reaped"] and d["pid"]==d["group"]=="ESRCH":
  retired[id(p)]={**d,"identityRetiredAt":now(),"futureSignalAuthority":False}
 return {**retired[id(p)],"currentNumericObservation":d} if id(p) in retired else d
def stop_owned(p):
 if id(p) in retired:return {"identityRetired":True,"closure":closed(p),"signals":[]}
 actions=[]
 if p.poll() is None:
  try:os.killpg(p.pid,signal.SIGTERM);actions.append("TERM")
  except ProcessLookupError:actions.append("TERM_ESRCH")
  try:p.communicate(timeout=5)
  except subprocess.TimeoutExpired:
   if p.poll() is None:
    try:os.killpg(p.pid,signal.SIGKILL);actions.append("KILL")
    except ProcessLookupError:actions.append("KILL_ESRCH")
   p.communicate(timeout=5)
 return {"closure":closed(p),"signals":actions}
def cmd(args,timeout=25,inp=None):
 assert time.monotonic()<end
 row={"argv":[str(x) for x in args]};p=None;out=b"";err=b""
 try:
  oldmask=signal.pthread_sigmask(signal.SIG_BLOCK,{signal.SIGALRM,signal.SIGHUP,signal.SIGINT,signal.SIGTERM})
  try:
   envelope="import json,os,signal,sys;signal.pthread_sigmask(signal.SIG_SETMASK,set(json.loads(sys.argv[1])));a=json.loads(sys.argv[2]);os.execvpe(a[0],a,os.environ)"
   launch=[sys.executable,"-c",envelope,json.dumps(sorted(int(x) for x in oldmask)),json.dumps([str(x) for x in args])]
   p=subprocess.Popen(launch,env=env,stdout=subprocess.PIPE,stderr=subprocess.PIPE,stdin=subprocess.PIPE if inp is not None else subprocess.DEVNULL,start_new_session=True)
   row.update(pid=p.pid,pgid=p.pid,exactArgvExecSamePID=True);children.append((p,row));rows.append(row)
  finally:signal.pthread_sigmask(signal.SIG_SETMASK,oldmask)
  out,err=p.communicate(input=inp,timeout=min(timeout,end-time.monotonic()))
 except BaseException as error:
  row["error"]=repr(error)
  if p is not None:row["cleanup"]=stop_owned(p)
  raise
 finally:
  if p is not None:row["closure"]=closed(p);row["exit"]=p.returncode
  row["stderr"]=err.decode(errors="replace")[-3000:];row["stdoutSHA256"]=hashlib.sha256(out).hexdigest()
 assert id(p) in retired and row["closure"]["reaped"] and row["closure"]["pid"]==row["closure"]["group"]=="ESRCH"
 assert p.returncode==0,row
 assert len(out)<2*M and len(err)<M
 return out
def interrupted(signum,frame):raise RuntimeError("Source stage interrupted by signal "+str(signum))
for sig in [signal.SIGALRM,signal.SIGHUP,signal.SIGINT,signal.SIGTERM]:signal.signal(sig,interrupted)
signal.alarm(240)
try:
 assert WORK.is_dir() and WORK.resolve()==WORK and WORK.stat().st_uid==501
 assert SRC.is_dir() and SRC.resolve()==SRC and SRC.stat().st_uid==501
 assert sha(WORK/"evidence"/"source-stage-r1.json")=="adbc905ca84412429699d85dbe04844151e61b288c9a1982a954dcabac897885"
 assert sha(WORK/"evidence"/"source-stage-r2.json")=="a45e08bc37c1557d1e67ed7a901a149f76f1a3456e5541e1e44ea7fd96a64e25"
 assert sha(WORK/"evidence"/"source-stage-r3.json")=="e2819477e63b0af600f49955f57c1b760bd458c5a592318f16ef8c4884cb067a"
 assert not os.path.lexists(LEDGER/"pinkha-next-video-preview-255b921a-source-r3.json")
 assert not os.path.lexists(LEDGER/"pinkha-next-video-preview-255b921a-source-r2.json")
 oldlease=json.loads((LEDGER/"pinkha-next-video-preview-255b921a-source-r1.json").read_bytes())
 assert oldlease["state"]=="finished" and oldlease["closure_state"]=="verified" and not oldlease["closure_pending"]
 assert sha(WORK/"evidence/source-stage-r4.json")=="1e6557131e93d10a882da687c690eb9315bcaa70b5ee19efdb21e1a58ade05f1"
 assert sha(WORK/"evidence/source-stage-r5.json")=="20c3aa64b6ed3516d945c63e01924771587972eeb125ba5d2042d64dd56067f0"
 # Failed source-stage R6 is immutable: no checkout or native occurred.
 assert sha(WORK/"evidence/source-stage-r6.json")=="52613e681f7b283be0ac4eec0d618ed5bc2c3aeab35cb5fb77800788edb7735e"
 failed_stage=json.loads((WORK/"evidence/source-stage-r6.json").read_bytes())
 assert failed_stage["status"]=="SOURCE_STAGE_FAILED_OR_NO_DISPATCH" and failed_stage["allActualChildrenClosed"] is True
 assert failed_stage["nativeTests"]==0 and failed_stage["compiler"] is False and failed_stage["generator"] is False
 assert sha(LEDGER/"pinkha-next-video-preview-255b921a-source-r6.json")=="cd8253f60db3591ca37a3ef6fc98f5e3f88df68724c64df53949c2adb1fb6704"
 failed_lease=json.loads((LEDGER/"pinkha-next-video-preview-255b921a-source-r6.json").read_bytes())
 assert failed_lease["agent_id"]==AGENT and failed_lease["conversation_id"]==CONV
 assert failed_lease["state"]=="finished" and failed_lease["closure_state"]=="verified" and failed_lease["closure_pending"] is False
 assert sha(WORK/"evidence/source-stage-r6-ancestry-read.json")=="0f206640f5dd88069377c59cc107ecd8ece5add334829e4f1588b96922155fe1"
 assert sha(WORK/"evidence/source-stage-r6-parent-graph-read.json")=="7bb11b49f7af8237abf1d7222d1537a9170fc6244f2fec061dffc7248fe3a50e"
 priorpath=WORK/"evidence/baseline-r2/receipt.json"
 assert sha(priorpath)=="885186e5723c77555c6a1df8261d9e8f5f40645ceadd4f12a277416446009c95"
 prior=json.loads(priorpath.read_bytes())
 assert all(prior[k] is True for k in ["cache_reuse_safe","all_owned_processes_closed","custody_sealed","source_stable","component_stable","dependencies_stable"])
 assert prior["source_sha"]=="3138037bc37331f5bae3962482778884150ef269" and prior["tests_run"]==10 and prior["native_exit_code"]==prior["controller_exit_code"]==65
 assert prior["actual_counts"]=={"failedTests":5,"passedTests":5,"skippedTests":0,"totalTestCount":10}
 assert sha(WORK/"evidence/video-preview-baseline-r2-complete.tar.gz")=="7ea0f13a3647bf8b138374162d4e1a02dad2b0c212a6cd61c15f835f3eb6cf49"
 assert sha(WORK/"evidence/baseline-r2-complete-r2/receipt.json")=="34412ce35a9bde994ff895b54fa87869488104676ddee10dc9d00d77170fc798"
 sealed=json.loads((WORK/"evidence/baseline-r2-complete-r2/receipt.json").read_bytes())
 assert sealed["sourceUnchanged"] and sealed["noCacheMutation"] and sealed["rawMovieExports"]==12
 assert sealed["fixtureRetentionLimitation"]["retainedDirectoryWitnesses"]=="NOT_PROVEN"
 for name,expected in [("baseline-r2","cfd01eab728a72303a3211fa11318cfc3583512636fdb60d6e9448275309ec78"),("baseline-r2-launch","8649cee40c59ae05c46e8d42bdd2b52efd1d3b69cf2e5001c05344ac8f06003a"),("source-r5","09c5be9c366478ef3be42282c0482be55090dd9b72460a98fa42641a107e0a44")]:
  ownedpath=LEDGER/("pinkha-next-video-preview-255b921a-"+name+".json")
  assert sha(ownedpath)==expected
  owned=json.loads(ownedpath.read_bytes())
  assert owned["agent_id"]==AGENT and owned["conversation_id"]==CONV and owned["run"]=="chat-f5a7a372d31b4181a25a185af4a8ccc8"
  assert owned["state"]=="finished" and owned["closure_state"]=="verified" and owned["closure_pending"] is False
 owner=json.loads((WORK/"native-cache-owner.json").read_bytes())
 assert owner["last_sealed_phase"]==str(priorpath.parent) and owner["last_sealed_receipt_sha256"]==sha(priorpath) and not owner.get("active_phase")
 assert owner["identity"]["agent_id"]==AGENT and owner["identity"]["conversation_id"]==CONV
 for name in prior["lock_paths"]:
  path=P(name);assert path.resolve()==path and not path.is_symlink()
  f=path.open("r");fcntl.flock(f.fileno(),fcntl.LOCK_EX|fcntl.LOCK_NB);locks.append(f)
 for row in prior["owned_process_closure"]:
  assert row["parentReaped"] and row["pidAbsent"] and row["groupAbsent"]
  for fn in [os.kill,os.killpg]:
   try:fn(row["pid"],0)
   except ProcessLookupError:pass
   else:raise AssertionError("Historical PID/group currently present; no authority to signal")
 result["closedPriorPhase"]={"receiptSHA256":sha(priorpath),"archiveSHA256":"7ea0f13a3647bf8b138374162d4e1a02dad2b0c212a6cd61c15f835f3eb6cf49","sealReceiptSHA256":"34412ce35a9bde994ff895b54fa87869488104676ddee10dc9d00d77170fc798","failedDirectoryRetention":"NOT_PROVEN","allThreeOwnLocksHeld":True,"noCacheFilesWritten":True}
 assert cmd(["git","-C",str(SRC),"rev-parse","HEAD"]).decode().strip()=="3138037bc37331f5bae3962482778884150ef269"
 assert not cmd(["git","-C",str(SRC),"status","--porcelain","--untracked-files=all"])
 assert not os.path.lexists(leasepath)
 for p,h in [(P("/Users/m1/AGENTS.md"),"5732d515f02686712a71ddbfaa35e619817971a40abb2a84f861bd41c6293cdc"),(P("/Users/m1/builds/AGENTS.md"),"a77f838d3190af534973dfa965364396a69201f73ac415b1579b0269fa360c76")]:
  assert sha(p)==h
 helper=P("/Users/m1/builds/pinkha-next-root-cache-restore-255b921a/source-inputs/canonical-phase-accounting-r2.py")
 assert sha(helper)=="77ffe2813a58313da5620b0a7681f3547275751c8256cd0a97235bc240a3c5d6"
 accounting={"__name__":"owned_source_stage_readonly"};exec(compile(helper.read_bytes(),str(helper),"exec"),accounting)
 result["canonicalProofs"]=accounting["validate_proofs"](helper.parent/"canonical-phase-proof-inputs")
 diskkeys=["estimate_incremental_bytes","estimatedIncrementalBytes","estimated_incremental_bytes","diskBudgetBytes","incremental_bytes"]
 ramkeys=["estimate_memory_bytes","estimate_incremental_memory_bytes","estimatedMemoryBytes","estimated_memory_bytes","memoryBudgetBytes","memory_bytes","ram_bytes"]
 live=[];terminal=[]
 for p in sorted(LEDGER.glob("*.json")):
  raw=p.read_bytes();v=json.loads(raw);h=hashlib.sha256(raw).hexdigest();c=accounting["classify_resource_phase"](v,p,h)
  if c["terminal"]:terminal.append({"path":str(p),"sha256":h,"classification":c});continue
  values=lambda keys:[v[k] for k in keys if k in v and v[k] is not None]
  ds,ms=values(diskkeys),values(ramkeys)
  assert all(type(x)is int and x>=0 for x in ds+ms)
  d=max(ds) if ds else None;m=max(ms) if ms else None
  device=(v.get("schema")=="cherri-app109-owned-device-reservation/1" and v.get("exclusiveDeviceScope") is True and v.get("uuid")=="FA7778D8-CC73-45AA-9385-C31E2073E312")
  assert d is not None or device,{"unknownDisk":str(p)}
  live.append({"path":str(p),"sha256":h,"record":v,"disk":d,"memory":m,"deviceOwnershipHeld":device})
 peers=[("agent-47d24eb4e77347f6a89ad79ed46edd17",256*M,256*M),("agent-30674a23edc04dc3b3771c6d255c64dd",512*M,1536*M),("agent-ebb7b5e133444fe2b05edab1e3730b6d",G,1536*M)]
 disk=sum(x["disk"] or 0 for x in live);ram=sum(x["memory"] or 0 for x in live)
 for agent,d,m in peers:
  matches=[x for x in live if x["record"].get("agent_id")==agent and x["record"].get("conversation_id")==CONV]
  disk+=max(0,d-sum(x["disk"] or 0 for x in matches));ram+=max(0,m-sum(x["memory"] or 0 for x in matches))
 pressure=cmd(["/usr/bin/memory_pressure","-Q"]).decode()
 match=re.search(r"System-wide memory free percentage:\s*(\d+)%",pressure);assert match
 physical=int(cmd(["/usr/sbin/sysctl","-n","hw.memsize"]).strip())
 available=physical*int(match.group(1))//100;free=shutil.disk_usage("/System/Volumes/Data").free
 result["admission"]={"freeDisk":free,"requiredDisk":disk+4*G+64*M,"availableMemory":available,"requiredMemory":ram+2*G+128*M,"live":live,"terminal":terminal,"at":now()}
 assert free>result["admission"]["requiredDisk"] and available>result["admission"]["requiredMemory"],"NO_DISPATCH source footprint"
 result["toolchain"]=cmd(["/Applications/Xcode.app/Contents/Developer/usr/bin/xcodebuild","-version"],timeout=25).decode().strip()
 assert result["toolchain"]=="Xcode 27.0\nBuild version 27A266a","Original reviewed toolchain mismatch"
 before={"head":cmd(["git","-C",str(UP),"rev-parse","HEAD"]).decode().strip(),"status":cmd(["git","-C",str(UP),"status","--porcelain","--untracked-files=all"]).decode()}
 remote=cmd(["git","-C",str(UP),"remote","get-url","origin"]).decode().strip()
 assert re.fullmatch(r"(https://github.com/davidpovarsky/anytype-swift(?:\.git)?|git@github.com:davidpovarsky/anytype-swift(?:\.git)?)",remote),"Retain existing auth; unexpected remote URL"
 result["originSHA256"]=hashlib.sha256(remote.encode()).hexdigest()
 assert (WORK/"evidence").is_dir() and not os.path.lexists(WORK/"evidence"/"source-stage-r7.json")
 lease={"project":"Anytype / Pinkha","workspace":str(SRC),"state":"running","pid":os.getpid(),"agent_id":AGENT,"conversation_id":CONV,"run":"chat-f5a7a372d31b4181a25a185af4a8ccc8","estimate_incremental_bytes":64*M,"estimate_memory_bytes":128*M,"purpose":"Sparse exact Video source staging only; no generator/compiler/native/cache","started":now()}
 put(leasepath,lease)
 assert cmd(["git","-C",str(SRC),"remote","get-url","origin"]).decode().strip()==remote
 cmd(["git","-C",str(SRC),"fetch","--filter=blob:none","--no-tags","origin","refs/heads/"+branch],75)
 assert cmd(["git","-C",str(SRC),"rev-parse","FETCH_HEAD"]).decode().strip()==REF
 # The frozen baseline and candidate are sibling histories from the same original Root.
 # Switching this owned detached checkout rewrites neither branch nor published history.
 assert set(cmd(["git","-C",str(SRC),"merge-base","--all","3138037bc37331f5bae3962482778884150ef269",REF]).decode().splitlines())=={"c60fe404543387bc70b563ec8ed6cafb14585d29","b584894397e60a66a74584e4515e0137c0472bc5"}
 cmd(["git","-C",str(SRC),"merge-base","--is-ancestor","1c21eb9def3e403ee06de2ede1a0965bb6691a68",REF])
 changed=cmd(["git","-C",str(SRC),"diff","--name-only","3138037bc37331f5bae3962482778884150ef269",REF]).decode().splitlines()
 allocated={"Anytype/Sources/ServiceLayer/VideoPreviewStorage/VideoPreviewStorage.swift","AnyTypeTests/Services/VideoPreviewStorageLifetimeTests.swift"}
 assert allocated.issubset(set(changed))
 assert all(name in allocated or name.startswith("docs/validation/20261206-next-video-preview-lifetime/") for name in changed)
 result["sourceTransition"]={"from":"3138037bc37331f5bae3962482778884150ef269","to":REF,"exactCommonAncestors":["c60fe404543387bc70b563ec8ed6cafb14585d29","b584894397e60a66a74584e4515e0137c0472bc5"],"changedPaths":changed,"publishedHistoryRewritten":False}
 cmd(["git","-C",str(SRC),"checkout","--detach",REF],55)
 assert cmd(["git","-C",str(SRC),"rev-parse","HEAD"]).decode().strip()==REF
 assert not cmd(["git","-C",str(SRC),"status","--porcelain","--untracked-files=all"])
 checks={"Anytype/Sources/ServiceLayer/VideoPreviewStorage/VideoPreviewStorage.swift":"7375dca619d5c552eb9ad7c8cb1d2c8aa9ef8e6a","AnyTypeTests/Services/VideoPreviewStorageLifetimeTests.swift":"bbf1faae6c5fb0d8aac2511f5b403778a034526d","docs/validation/20261206-next-video-preview-lifetime/run_original_catalyst.py":"53563bb91fc0c24b9854a6c037d643b463ecca34","docs/validation/20261206-next-video-preview-lifetime/prepare_component.py":"29c39c709bffde7265fa6506a9aef379707f4b6d","docs/validation/20261206-next-video-preview-lifetime/native-plan.json":"b2c0a011f02fcac196e67e885c8a98ecfdc99ccd"}
 for name,blob in checks.items():
  raw=(SRC/name).read_bytes();assert hashlib.sha1(b"blob "+str(len(raw)).encode()+b"\0"+raw).hexdigest()==blob
 after={"head":cmd(["git","-C",str(UP),"rev-parse","HEAD"]).decode().strip(),"status":cmd(["git","-C",str(UP),"status","--porcelain","--untracked-files=all"]).decode()}
 assert before==after,"Root source/index/status preserved"
 result.update(status="EXACT_SPARSE_SOURCE_STAGED_NATIVE_NOT_RUN",rootBefore=before,rootAfter=after,sourcePaths=checks,freeAfter=shutil.disk_usage("/System/Volumes/Data").free)
except BaseException as e:
 result.update(status="SOURCE_STAGE_FAILED_OR_NO_DISPATCH",error=repr(e),traceback=traceback.format_exc())
finally:
 signal.alarm(0)
 for p,row in children:
  if id(p) not in retired and p.poll() is None:row["finalCleanup"]=stop_owned(p)
  row["finalObservation"]=closed(p)
 allclosed=all(id(p) in retired and row.get("closure",{}).get("reaped") and row.get("closure",{}).get("pid")==row.get("closure",{}).get("group")=="ESRCH" for p,row in children)
 for f in reversed(locks):fcntl.flock(f.fileno(),fcntl.LOCK_UN);f.close()
 result.update(allActualChildrenClosed=allclosed,finished=now())
 if lease is not None:
  lease.update(state="finished" if allclosed else "running",closure_pending=not allclosed,closure_state="verified" if allclosed else "pending",finished=now() if allclosed else None)
  put(leasepath,lease)
 if (WORK/"evidence").is_dir():put(WORK/"evidence"/"source-stage-r7.json",result)
 receipt=WORK/"evidence"/"source-stage-r7.json"
 print(json.dumps({"status":result.get("status"),"error":result.get("error"),"source":REF,"allActualChildrenClosed":allclosed,"finished":result["finished"],"nativeTests":0,"compiler":False,"generator":False,"receipt":{"path":str(receipt),"sha256":sha(receipt),"bytes":receipt.stat().st_size},"lease":{"path":str(leasepath),"sha256":sha(leasepath) if leasepath.exists() else None},"admission":{k:v for k,v in result.get("admission",{}).items() if k not in ["live","terminal"]}}))

sys.exit(0 if result.get("status")=="EXACT_SPARSE_SOURCE_STAGED_NATIVE_NOT_RUN" and allclosed else (125 if not allclosed else 1))
