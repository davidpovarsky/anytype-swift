#!/usr/bin/env python3
"""Original encrypted cache custody: immutable PUT + independent GET of archive and raw metadata.
Never changes original/restored cache contents, signing material, tools or archive configuration.
The completed native gates remain mandatory and the original failed R5 proof remains intact.
"""
import argparse,datetime,fcntl,hashlib,io,json,os,pathlib,re,resource,shutil,signal,socket,stat,subprocess,sys,tarfile,time,traceback
P=pathlib.Path;GIB=1024**3;MIB=1024**2
CONV="conv-255b921ab603498188a57fe1ea49dfdb";AGENT="agent-47d24eb4e77347f6a89ad79ed46edd17"
ROOT=P("/Users/m1/builds/pinkha-next-root-cache-restore-255b921a")
ARCHIVE_ROOT=P("/Users/m1/builds/pinkha-next-root-archive-255b921a")
HELPER=P("/Users/m1/.local/bin/archive-object.py")
DISK=5*GIB;RAM=512*MIB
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

ap=argparse.ArgumentParser();ap.add_argument("--spec",required=True);ap.add_argument("--spec-sha256",required=True);ap.add_argument("--controller-sha256",required=True);args=ap.parse_args()
assert socket.gethostname()=="109bcd84-6a7a-475f-9c53-0cf427912d04" and sys.platform=="darwin"
assert os.getuid()==os.geteuid()==501
assert sha(__file__)==args.controller_sha256
assert sha("/Users/m1/AGENTS.md")=="5732d515f02686712a71ddbfaa35e619817971a40abb2a84f861bd41c6293cdc"
assert sha("/Users/m1/builds/AGENTS.md")=="a77f838d3190af534973dfa965364396a69201f73ac415b1579b0269fa360c76"
assert sha("/Users/m1/.local/share/mac-storage/mac_storage.py")=="612cb6b337fb1d7dca01f2d9bf361cc7d6462c6297431c2717528918a20bc2b9"
assert sha(HELPER)=="349ddeef7939daec47d3685c2537b807cbff24de835ea2d31182d5f70b58defe"
for p in [P("/Users/m1/builds"),ROOT,ROOT/"source-inputs",ARCHIVE_ROOT]:
 s=p.lstat();assert stat.S_ISDIR(s.st_mode) and s.st_uid==501 and not p.is_symlink() and p.resolve()==p
sp=P(args.spec);assert sp.parent==ROOT/"source-inputs" and not sp.is_symlink() and sp.stat().st_uid==501 and sha(sp)==args.spec_sha256
spec=json.loads(sp.read_bytes());assert spec["schema"]=="pinkha-complete-cache-original-private-cold-spec/1"
assert spec["attempt"]=="closed-cache-r2-20261206-1855"
assert spec["ownDiskBytes"]==DISK and spec["ownMemoryBytes"]==RAM
assert spec["sourceCacheMutation"] is False and spec["retirementAuthorized"] is False and spec["nativeReplay"] is False
base=ARCHIVE_ROOT/spec["attempt"];assert not os.path.lexists(base);base.mkdir()
locks=[]
for p in [ARCHIVE_ROOT/".root-cold-archive.lock",ROOT/".root-cache-native-restore.lock"]:
 if os.path.lexists(p):
  s=p.lstat();assert stat.S_ISREG(s.st_mode) and s.st_uid==501 and not p.is_symlink()
 fd=os.open(str(p),os.O_RDWR|os.O_CREAT|os.O_NOFOLLOW,0o600);f=os.fdopen(fd,"a+");fcntl.flock(f,fcntl.LOCK_EX|fcntl.LOCK_NB);locks.append(f)
ledger=P("/Users/m1/.local/state/mac-storage/leases");leasePath=ledger/("pinkha-next-root-cold-cache-255b921a-"+spec["attempt"]+".json");assert not os.path.lexists(leasePath)
r={"schema":"pinkha-complete-cache-original-private-cold-custody/1","at":utc(),"conversation_id":CONV,"agent_id":AGENT,"status":"PREFLIGHT","specSHA256":sha(sp),"controllerSHA256":sha(__file__),"archiveHelperSHA256":sha(HELPER),"ownDiskBytes":DISK,"ownMemoryForecastBytes":RAM,"sourceCacheMutation":False,"restoredCacheMutation":False,"retirementAuthorized":False,"nativeReplay":False,"steps":[],"packets":[],"signals":[]}
handles=[];lease=None;env=dict(os.environ,LC_ALL="C")
def save():write(base/"receipt.json",r)
def closed(p):
 result={"pid":p.pid,"pgid":p.pid,"exit":p.poll(),"reaped":p.poll() is not None}
 for key,fn in [("pidState",os.kill),("groupState",os.killpg)]:
  try:fn(p.pid,0);result[key]="PRESENT"
  except ProcessLookupError:result[key]="ESRCH"
  except PermissionError:result[key]="EPERM"
 return result
def stop_owned(p):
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
 return {"actions":actions,"closure":closed(p)}

def command(argv,label,timeout=30,accepted=(0,)):
 out=base/(label+".stdout");err=base/(label+".stderr")
 with out.open("xb") as of,err.open("xb") as ef:
  entry={"label":label,"argv":argv,"started":utc(),"identityPermanentlyRetired":False}
  # Only the launch/registration critical section blocks catchable controller signals.
  # The owned exec envelope restores the previous mask BEFORE exec of the exact original argv.
  previousMask=signal.pthread_sigmask(signal.SIG_BLOCK,{signal.SIGALRM,signal.SIGHUP,signal.SIGINT,signal.SIGTERM})
  try:
   envelope="import json,os,signal,sys; signal.pthread_sigmask(signal.SIG_SETMASK,set(json.loads(sys.argv[1]))); argv=json.loads(sys.argv[2]); os.execvpe(argv[0],argv,os.environ)"
   launch=[sys.executable,"-c",envelope,json.dumps(sorted(int(x) for x in previousMask)),json.dumps(argv)]
   p=subprocess.Popen(launch,stdout=of,stderr=ef,start_new_session=True,env=env)
   handles.append((p,entry))
   entry.update(pid=p.pid,pgid=p.pid,exactOriginalArgvExecSamePID=True,launchMaskRestoredBeforeOriginalExec=True)
   r["steps"].append(entry)
   if lease is not None:
    lease["children"].append({"pid":p.pid,"pgid":p.pid,"label":label});write(leasePath,lease)
   save()
  finally:
   signal.pthread_sigmask(signal.SIG_SETMASK,previousMask)
  try:p.wait(timeout=timeout)
  except BaseException as exc:
   entry["waitError"]=repr(exc)
   if p.poll() is None:entry["cleanup"]=stop_owned(p)
   raise
  finally:
   closure=closed(p);entry.update(finished=utc(),closure=closure,stdoutSHA256=sha(out),stderrSHA256=sha(err))
   entry["identityPermanentlyRetired"]=closure["reaped"] and closure["pidState"]==closure["groupState"]=="ESRCH"
   save()
 assert p.returncode in accepted and entry["identityPermanentlyRetired"],entry
 assert out.stat().st_size<8*MIB and err.stat().st_size<8*MIB
 return out,err
def read_command(argv,label,timeout=30,accepted=(0,)):
 out,err=command(argv,label,timeout,accepted);assert err.stat().st_size==0,{"stderr":str(err)}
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
  "requiredDisk":disk+4*GIB+DISK+256*MIB,"availableMemory":available,"requiredMemory":memory+2*GIB+RAM+256*MIB,
   "separateRootSourceForecast":{"diskBytes":256*MIB,"memoryBytes":256*MIB},
  "unknownMemoryPolicy":"Unknown remains explicit and ownership held; actual measured free memory and known/max forecasts apply",
  "processCountsAreNotGates":True,"at":utc()}
 save();assert free>=r["admission"]["requiredDisk"] and available>=r["admission"]["requiredMemory"],"Actual disk/RAM admission failed"

def sig_tuple(s):return [s.st_dev,s.st_ino,s.st_mode,s.st_uid,s.st_gid,s.st_size,s.st_mtime_ns,s.st_ctime_ns,s.st_nlink]
def input_row(row):
 p=P(row["path"]);s=p.lstat()
 assert stat.S_ISREG(s.st_mode) and not p.is_symlink() and s.st_uid==501 and p.resolve()==p,str(p)
 assert s.st_size==row["bytes"] and sha(p)==row["sha256"],str(p)
 assert row["archiveName"] and not row["archiveName"].startswith("/") and ".." not in P(row["archiveName"]).parts
 assert sig_tuple(s)==sig_tuple(p.lstat()),str(p)
 return p,s
def verify_gcp_nested(path):
 with tarfile.open(path,"r:") as t:
  ms=t.getmembers();assert len(ms)==spec["gcpNestedMembers"] and len({m.name for m in ms})==len(ms)
  for m in ms:assert m.isfile() and not m.name.startswith("/") and ".." not in P(m.name).parts
  raw=t.extractfile("manifest.json").read();assert hashlib.sha256(raw).hexdigest()==spec["gcpNestedManifestSHA256"]
  d=json.loads(raw);assert len(d["files"])==spec["gcpNestedIndexed"]
  for m in ms:
   if m.name=="manifest.json":continue
   raw=t.extractfile(m).read();v=d["files"][m.name];assert len(raw)==v["bytes"] and hashlib.sha256(raw).hexdigest()==v["sha256"]
 return {"members":len(ms),"indexed":len(d["files"]),"sha256":sha(path)}
def prepare_metadata():
 rows=spec["metadataInputs"];assert len({v["archiveName"] for v in rows})==len(rows)
 nativeReceipt=ROOT/"crtime-r1-20261206-1756/receipt.json"
 assert sha(nativeReceipt)==spec["nativeReceiptSHA256"]
 nr=json.loads(nativeReceipt.read_bytes())
 assert nr["status"]=="NATIVE_RESTORE_VERIFIED_PRIVATE_COLD_STILL_REQUIRED" and nr["processExit"]==0 and nr["allActualChildrenClosed"]
 assert all(nr["gates"][k] for k in ["transfer","tarMembers","nativeRestoration","nativeCreationTimespec"]) and not nr["gates"]["privateColdPUTGET"]
 assert sha(ROOT/"r1-20261206-1700/receipt.json")==spec["failedR5ReceiptSHA256"]
 assert sha(ROOT/"crtime-r1-20261206-1756/native-restore-verification.json")==spec["nativeFullGateSHA256"]
 assert sha(ROOT/"crtime-r1-20261206-1756/native-creation-verification.json")==spec["nativeCreationGateSHA256"]
 assert sha(ROOT/"source-inputs/source-inventory.json")==spec["sourceInventorySHA256"]
 assert sha(ROOT/"source-inputs/native-timespec-r2/source-creation-timespec.json")==spec["originalNativeTimespecSHA256"]
 nc=json.loads((ROOT/"crtime-r1-20261206-1756/native-creation-verification.json").read_bytes())
 assert nc["nodes"]==13026 and nc["allOriginalNativeSecondsNanosecondsExact"] and nc["fullOriginalR5VerifierUnchanged"]
 for row in rows:
  input_row(row)
  if row["archiveName"].startswith("mac1-leases/"):
   v=json.loads(P(row["path"]).read_bytes())
   expectedExit=0 if "crtime-r1" in row["path"] else 1
   assert v["state"]=="finished" and v["closure_state"]=="verified" and not v["closure_pending"] and v["exit"]==expectedExit
 r["metadataTransferIndependentReadback"]=verify_gcp_nested(ROOT/"source-inputs/closed-cache-gcp-and-source-metadata-r1.tar")
 r["priorTransferReaderFailure"]="R1 completed raw transfer and57-member validation then requested nonexistent lease exit_code; R2 binds actual original exit field and exact immutable lease SHA. No retransfer or native replay."
 r["nativeRestoreReceiptSHA256"]=spec["nativeReceiptSHA256"];save()
 extra=[{"path":str(HELPER),"bytes":HELPER.stat().st_size,"sha256":sha(HELPER),"archiveName":"controllers/original-archive-object.py"},
        {"path":str(sp),"bytes":sp.stat().st_size,"sha256":sha(sp),"archiveName":"controllers/cold-spec.json"},
        {"path":__file__,"bytes":P(__file__).stat().st_size,"sha256":sha(__file__),"archiveName":"controllers/private-cold-custody.py"}]
 allRows=rows+extra;target=base/"closed-cache-complete-metadata.tar";manifest={}
 with tarfile.open(target,"w",format=tarfile.PAX_FORMAT) as tf:
  for row in allRows:
   p,s=input_row(row);name=row["archiveName"];assert name not in manifest
   info=tarfile.TarInfo(name);info.size=s.st_size;info.mode=stat.S_IMODE(s.st_mode);info.uid=s.st_uid;info.gid=s.st_gid
   # Raw JSON/native timespec bytes are copied unchanged. Exact file metadata is also retained in this index.
   with p.open("rb") as f:tf.addfile(info,f)
   assert sig_tuple(p.lstat())==sig_tuple(s) and sha(p)==row["sha256"],str(p)
   manifest[name]={"source":str(p),"bytes":s.st_size,"sha256":row["sha256"],"nativeStat":sig_tuple(s)}
  notes=("This metadata archive accompanies cache-complete.pax.tar SHA "+spec["archive"]["sha256"]+".\n"
   "The original PAX archive does not by itself reproduce every native creation timestamp. Preserve this metadata archive with it.\n"
   "Restore the PAX with original native BSD tar metadata behavior, then apply original seconds/nanoseconds from source-creation-timespec.json using Darwin ATTR_CMN_CRTIME and FSOPT_NOFOLLOW only to an owned restored copy.\n"
   "The retained creation-restore-r2 controller contains the exact setter and unchanged full R5 verifier; its hard destination fence must be independently reviewed for any future destination.\n"
   "Re-run the full original content/native metadata/ACL gate and then verify all13026 exact creation timespecs. The failed R5 evidence, original inputs and old restored creation values are retained.\n"
   "No original source cache was modified or retired by this custody operation. Original ownership/handles/leases must be checked afresh before any retirement.\n").encode()
  ni=tarfile.TarInfo("RECOVERY.txt");ni.size=len(notes);ni.mode=0o600;tf.addfile(ni,io.BytesIO(notes));manifest["RECOVERY.txt"]={"bytes":len(notes),"sha256":hashlib.sha256(notes).hexdigest()}
  data={"schema":"pinkha-complete-cache-raw-metadata/1","at":utc(),"archive":spec["archive"],"files":manifest,"originalNativeTimespecSHA256":spec["originalNativeTimespecSHA256"],"fullOriginalNativeGateSHA256":spec["nativeFullGateSHA256"],"exactNativeCreationGateSHA256":spec["nativeCreationGateSHA256"],"rawNativeIntegersNeverReserialized":True,"retirementAuthorized":False}
  raw=(json.dumps(data,sort_keys=True,indent=2)+"\n").encode();mi=tarfile.TarInfo("manifest.json");mi.size=len(raw);mi.mode=0o600;tf.addfile(mi,io.BytesIO(raw))
 assert target.stat().st_size<64*MIB
 with tarfile.open(target,"r:") as tf:
  ms=tf.getmembers();assert len(ms)==len(manifest)+1 and len({m.name for m in ms})==len(ms)
  for m in ms:
   assert m.isfile() and not m.name.startswith("/") and ".." not in P(m.name).parts
   raw=tf.extractfile(m).read()
   if m.name=="manifest.json":continue
   e=manifest[m.name];assert len(raw)==e["bytes"] and hashlib.sha256(raw).hexdigest()==e["sha256"]
 r["metadataPacket"]={"path":str(target),"bytes":target.stat().st_size,"sha256":sha(target),"regularMembers":len(ms),"indexed":len(manifest),"nestedOriginalGCP":r["metadataTransferIndependentReadback"]};save()
 return target
def verified_cold(source,expectedBytes,expectedSHA,label,timeout):
 s=source.lstat();assert stat.S_ISREG(s.st_mode) and not source.is_symlink() and source.resolve()==source
 before=sig_tuple(s);assert s.st_size==expectedBytes and sha(source)==expectedSHA
 subpath=spec["remoteSubpath"];remote="evidence/"+subpath+"/"+source.name
 out,err=command([sys.executable,str(HELPER),"put","--category","evidence","--subpath",subpath,"--source",str(source)],label+"-put",timeout)
 put=json.loads(out.read_bytes());assert put["status"]=="VERIFIED_OFFLOAD_OK" and put["source"]==str(source) and put["remote"]=="dev_archive_crypt:"+remote and put["bytes"]==expectedBytes and put["sha256"]==expectedSHA and put["local_deleted"] is False
 assert sig_tuple(source.lstat())==before and sha(source)==expectedSHA
 restored=base/("restored-"+source.name);assert not os.path.lexists(restored)
 out,err=command([sys.executable,str(HELPER),"get","--remote",remote,"--sha256",expectedSHA,"--dest",str(restored)],label+"-get",timeout)
 get=json.loads(out.read_bytes());assert get["status"]=="VERIFIED_RESTORE_OK" and get["remote"]=="dev_archive_crypt:"+remote and get["destination"]==str(restored) and get["bytes"]==expectedBytes and get["sha256"]==expectedSHA
 assert restored.stat().st_size==expectedBytes and sha(restored)==sha(source)==expectedSHA
 assert sig_tuple(source.lstat())==before
 row={"source":str(source),"bytes":expectedBytes,"sha256":expectedSHA,"remote":"dev_archive_crypt:"+remote,"restored":str(restored),"putAndGetVerified":True,"verifiedAt":utc(),"sourceUnchanged":True}
 r["packets"].append(row);save();return row
def interrupted(signum,frame):
 r["signals"].append({"signal":signum,"at":utc()})
 for sig in [signal.SIGHUP,signal.SIGINT,signal.SIGTERM]:signal.signal(sig,signal.SIG_IGN)
 raise InterruptedError("Owned original cold custody interrupted")
def deadline(signum,frame):raise TimeoutError("Finite original cold custody3300second deadline")
for sig in [signal.SIGHUP,signal.SIGINT,signal.SIGTERM]:signal.signal(sig,interrupted)
signal.signal(signal.SIGALRM,deadline)
try:
 signal.alarm(spec["globalDeadlineSeconds"])
 actualHead=read_command(["git","-C","/Users/m1/builds/pinkha-next-255b921a/color-cohort","rev-parse","HEAD"],"root-head").decode().strip()
 read_command(["git","-C","/Users/m1/builds/pinkha-next-255b921a/color-cohort","merge-base","--is-ancestor",spec["expectedRootHead"],actualHead],"root-ancestry")
 r["actualRootHead"]=actualHead;admission()
 lease={"project":"Anytype / Pinkha","workspace":str(base),"state":"running","pid":os.getpid(),"started":utc(),"estimate_incremental_bytes":DISK,"estimate_memory_bytes":RAM,"agent_id":AGENT,"conversation_id":CONV,"purpose":"Original immutable encrypted full cache plus exact raw native metadata PUT/GET; no source/cache retirement","children":[]};write(leasePath,lease)
 r["status"]="PREPARING_COMPLETE_RAW_METADATA";save();metadata=prepare_metadata()
 archive=P(spec["archive"]["path"]);assert archive==ROOT/"r1-20261206-1700/cache-complete.pax.tar"
 assert 2*metadata.stat().st_size+spec["archive"]["bytes"]+64*MIB<DISK
 r["status"]="ORIGINAL_PRIVATE_COLD_PUT_GET";save()
 # Preserve metadata first so the remote full archive is always accompanied by recovery inputs.
 verified_cold(metadata,metadata.stat().st_size,sha(metadata),"metadata",spec["metadataOperationDeadlineSeconds"])
 verified_cold(archive,spec["archive"]["bytes"],spec["archive"]["sha256"],"archive",spec["archiveOperationDeadlineSeconds"])
 for row in spec["metadataInputs"]:input_row(row)
 assert sha(HELPER)==spec["archiveHelperSHA256"]
 r["status"]="COMPLETE_ARCHIVE_AND_NATIVE_METADATA_PUT_GET_VERIFIED"
except BaseException as exc:
 r["status"]="NO_DISPATCH_RESOURCE_OR_PREFLIGHT" if lease is None else "COLD_CUSTODY_INCOMPLETE_SOURCE_RETAINED"
 r["error"]=repr(exc);r["traceback"]=traceback.format_exc()
finally:
 signal.alarm(0)
 for sig in [signal.SIGHUP,signal.SIGINT,signal.SIGTERM]:signal.signal(sig,signal.SIG_IGN)
 for p,e in handles:
  # Once a child was reaped and its original group was empty, numeric reuse can never create signal authority.
  if not e["identityPermanentlyRetired"] and p.poll() is None:e["finalCleanup"]=stop_owned(p)
  e["currentNumericObservation"]=closed(p)
  if not e["identityPermanentlyRetired"]:
   v=e["currentNumericObservation"];e["identityPermanentlyRetired"]=v["reaped"] and v["pidState"]==v["groupState"]=="ESRCH"
 allClosed=all(e["identityPermanentlyRetired"] for _,e in handles)
 passed=r["status"]=="COMPLETE_ARCHIVE_AND_NATIVE_METADATA_PUT_GET_VERIFIED" and len(r["packets"])==2 and allClosed and "error" not in r
 r.update(finished=utc(),allActualChildrenClosedAtReturn=allClosed,actualChildCount=len(handles),controllerRSSBytes=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss,childrenKernelMaxRSSBytes=resource.getrusage(resource.RUSAGE_CHILDREN).ru_maxrss,retirementAuthorized=False,currentNumericObservationsAreNotNewSignalAuthority=True)
 if lease is not None:
  lease.update(state="finished" if allClosed else "running",closure_state="verified" if allClosed else "pending",closure_pending=not allClosed,finished=utc() if allClosed else None,exit=0 if passed else 1);write(leasePath,lease)
 save()
 print(json.dumps({"status":r["status"],"receipt":str(base/"receipt.json"),"receiptSHA256":sha(base/"receipt.json"),"packets":r["packets"],"actualChildCount":len(handles),"allActualChildrenClosed":allClosed,"error":r.get("error"),"finished":r["finished"],"retirementAuthorized":False}))
sys.exit(0 if passed else 1)
