#!/usr/bin/env python3
"""Seal the closed actual ten-method Video candidate; read native attachments and copy only owned fixtures."""
import datetime,fcntl,gzip,hashlib,json,os,pathlib,resource,shutil,signal,socket,stat,subprocess,sys,tarfile,time
P=pathlib.Path;MIB=1024**2;GIB=1024**3
W=P("/Users/m1/builds/pinkha-next-video-preview-255b921a");E=W/"evidence";PH=E/"candidate-r1"
OUT=E/"candidate-r1-complete";ARC=E/"video-preview-candidate-r1-complete.tar.gz"
S=P("/Users/m1/.local/state/mac-storage");DOC=W/"source/docs/validation/20261206-next-video-preview-lifetime"
A="agent-3f0aa566e5f5467cb3a39b8f30884658";C="conv-255b921ab603498188a57fe1ea49dfdb";R="chat-f5a7a372d31b4181a25a185af4a8ccc8"
START=time.monotonic();DEADLINE=START+240;locks=[]
def check():
 assert time.monotonic()<DEADLINE,"Finite custody deadline"
 assert resource.getrusage(resource.RUSAGE_SELF).ru_maxrss<224*MIB,"Own custody RSS bound"
def sha(p):
 h=hashlib.sha256()
 with P(p).open("rb") as f:
  for b in iter(lambda:f.read(MIB),b""):check();h.update(b)
 return h.hexdigest()
def blob(b):return hashlib.sha256(b).hexdigest()
def put(p,v):
 with P(p).open("x") as f:json.dump(v,f,indent=2,sort_keys=True);f.write("\n")
def manifest(root):
 rows={}
 for p in [root]+sorted(root.rglob("*")):
  check();s=p.lstat();row={"mode":stat.S_IMODE(s.st_mode)}
  if stat.S_ISDIR(s.st_mode):row["type"]="directory"
  elif stat.S_ISLNK(s.st_mode):row.update(type="symlink",target=os.readlink(p))
  else:
   assert stat.S_ISREG(s.st_mode);row.update(type="file",bytes=s.st_size,sha256=sha(p))
  t=p.lstat();assert (s.st_ino,s.st_size,s.st_mode,s.st_mtime_ns,s.st_ctime_ns)==(t.st_ino,t.st_size,t.st_mode,t.st_mtime_ns,t.st_ctime_ns)
  rows[str(p.relative_to(root))]=row
 return rows
def absent(pid,group=False):
 try:(os.killpg if group else os.kill)(pid,0);return False
 except ProcessLookupError:return True
 except PermissionError:return False
def amount(v,keys):
 values=[v[k] for k in keys if k in v and v[k] is not None];assert all(type(x)is int and x>=0 for x in values)
 return max(values) if values else None
def alarm(sig,frame):raise TimeoutError("Finite closed-packet seal")
for sig in [signal.SIGALRM,signal.SIGHUP,signal.SIGINT,signal.SIGTERM]:signal.signal(sig,alarm)
signal.alarm(240)
assert socket.gethostname()=="109bcd84-6a7a-475f-9c53-0cf427912d04" and os.getuid()==501
assert not os.path.lexists(OUT) and not os.path.lexists(ARC)
for p in [W,E,PH,DOC,S/"leases"]:
 q=p.lstat();assert stat.S_ISDIR(q.st_mode) and q.st_uid==501 and p.resolve()==p
assert sha(PH/"receipt.json")=="82530e6e39d24c91234bdc1dc24585f653d397d5ee89fe00c5b7050ec5c4f7ea"
v=json.loads((PH/"receipt.json").read_bytes());wr=json.loads((E/"candidate-r1-launch.json").read_bytes())
assert v["tests_run"]==10 and v["actual_counts"]=={"failedTests":0,"passedTests":10,"skippedTests":0,"totalTestCount":10} and v["controller_exit_code"]==v["native_exit_code"]==0
assert all(v[k] is True for k in ["all_owned_processes_closed","custody_sealed","cache_reuse_safe","source_stable","component_stable","dependencies_stable"])
assert wr["allOriginalProcessesClosed"] and wr["exitCode"]==0
assert v["source_sha"]=="abac1221258435fa0fb4656cf1e4130a691b306a"
assert sha(E/"candidate-r1-launch.json")=="8d8ff6d2ce56830e194ce5b10da5f8b124cc709ead6294f27a55bbf6505ce1d7"
assert v["source_input_count"]==27 and v["dependency_input_count"]==90
assert v["native_products"]["members"]==39 and v["xcresult_custody"]["members"]==104
assert v["agent_id"]==A and v["conversation_id"]==C and v["run"]==R
ids={x["pid"] for x in v["owned_process_closure"]}|{wr["controllerPID"],wr["wrapperPID"]}
closure=[{"pid":pid,"pidAbsent":absent(pid),"groupAbsent":absent(pid,True)} for pid in sorted(ids)]
assert all(x["pidAbsent"] and x["groupAbsent"] for x in closure)
for p in [S/"leases/pinkha-next-video-preview-255b921a-candidate-r1.json",S/"leases/pinkha-next-video-preview-255b921a-candidate-r1-launch.json"]:
 z=json.loads(p.read_bytes());assert z["state"]=="finished" and z["closure_state"]=="verified" and z["closure_pending"] is False
for name in v["lock_paths"]:
 p=P(name);assert p.resolve()==p and not p.is_symlink()
 f=p.open("r");fcntl.flock(f.fileno(),fcntl.LOCK_EX|fcntl.LOCK_NB);locks.append(f)
account=DOC/"canonical-phase-accounting-r2.py"
assert sha(account)=="77ffe2813a58313da5620b0a7681f3547275751c8256cd0a97235bc240a3c5d6"
ns={"__name__":"video_closed_custody_accounting","__file__":str(account)}
exec(compile(account.read_bytes(),str(account),"exec"),ns)
ns["validate_proofs"](DOC/"canonical-phase-proof-inputs")
dk=["estimate_incremental_bytes","diskBudgetBytes","incremental_bytes","estimatedIncrementalBytes","estimated_incremental_bytes"]
mk=["estimate_memory_bytes","estimate_incremental_memory_bytes","memoryBudgetBytes","memory_bytes","ram_bytes","estimatedMemoryBytes","estimated_memory_bytes"]
live=[];terminal=[]
for p in sorted((S/"leases").glob("*.json")):
 raw=p.read_bytes();q=json.loads(raw);cl=ns["classify_resource_phase"](q,p,blob(raw))
 row={"path":str(p),"sha256":blob(raw),"classification":cl,"record":q}
 if cl["terminal"]:terminal.append(row);continue
 d=amount(q,dk);m=amount(q,mk)
 device=(q.get("schema")=="cherri-app109-owned-device-reservation/1" and q.get("exclusiveDeviceScope") is True and q.get("uuid")=="FA7778D8-CC73-45AA-9385-C31E2073E312" and q.get("runtime")=="com.apple.CoreSimulator.SimRuntime.iOS-27-2" and q.get("workspace")=="/Users/m1/builds/cherri-complete202-final-20261202-01/source")
 assert d is not None or device
 row.update(disk=d,memory=m,deviceOnly=device);live.append(row)
d=sum(x["disk"] or 0 for x in live);m=sum(x["memory"] or 0 for x in live)
peers=[("agent-47d24eb4e77347f6a89ad79ed46edd17",256*MIB,256*MIB),("agent-30674a23edc04dc3b3771c6d255c64dd",512*MIB,1536*MIB),("agent-ebb7b5e133444fe2b05edab1e3730b6d",GIB,1536*MIB)]
for agent,dd,mm in peers:
 xs=[x for x in live if x["record"].get("agent_id")==agent and x["record"].get("conversation_id")==C]
 d+=max(0,dd-sum(x["disk"] or 0 for x in xs));m+=max(0,mm-sum(x["memory"] or 0 for x in xs))
assert shutil.disk_usage("/System/Volumes/Data").free>4*GIB+300*MIB+d
# Last actual native admission retained a 1.5GiB own budget; this closed phase uses256MiB.
# Fresh explicit budgets/unknowns above are retained; query actual available RAM now.
p=subprocess.run(["/usr/bin/memory_pressure","-Q"],capture_output=True,text=True,timeout=5,check=True)
import re
pct=float(re.search(r"System-wide memory free percentage:\s*([0-9.]+)%",p.stdout).group(1))
physical=int(subprocess.run(["/usr/sbin/sysctl","-n","hw.memsize"],capture_output=True,text=True,timeout=5,check=True).stdout)
available=int(physical*pct/100);assert available>2*GIB+256*MIB+m
before=manifest(PH);assert sum(x.get("bytes",0) for x in before.values())<150*MIB
OUT.mkdir(mode=0o700);meta=OUT/"metadata";meta.mkdir()
put(meta/"admission-and-closure.json",{"at":datetime.datetime.now(datetime.timezone.utc).isoformat(),"live":live,"terminal":terminal,"requiredDisk":4*GIB+300*MIB+d,"availableMemory":available,"requiredMemory":2*GIB+256*MIB+m,"closure":closure,"allThreeOwnedLocksHeld":True,"processCountGate":False,"ownershipReleased":False})
put(meta/"phase-manifest.json",before)
for src in [E/"candidate-r1-launch.json",E/"candidate-r1-launch.stdout",E/"candidate-r1-launch.stderr",
 E/"source-stage-r1.json",E/"source-stage-r2.json",E/"source-stage-r3.json",E/"source-stage-r4.json",E/"source-stage-r5.json",E/"source-stage-r6.json",E/"source-stage-r7.json",E/"source-stage-r6-ancestry-read.json",E/"source-stage-r6-parent-graph-read.json",
 S/"leases/pinkha-next-video-preview-255b921a-candidate-r1.json",
 S/"leases/pinkha-next-video-preview-255b921a-candidate-r1-launch.json"]:
 assert src.is_file() and not src.is_symlink();shutil.copy2(src,meta/src.name);assert sha(src)==sha(meta/src.name)
for name,b in SUPPLEMENTAL.items():
 assert "/" not in name;data=b.encode("utf-8")
 with (meta/name).open("xb") as f:f.write(data)

# Read the actual native attachments once; capture their real source movie bytes
# and original retained-fixture path witnesses without touching source fixtures.
attachments=meta/"native-attachments"
argv=["/Applications/Xcode.app/Contents/Developer/usr/bin/xcresulttool","export","attachments","--path",str(PH/"VideoPreviewLifetime.xcresult"),"--output-path",str(attachments)]
entry={"argv":argv};p=None
blocked={signal.SIGALRM,signal.SIGHUP,signal.SIGINT,signal.SIGTERM}
envelope="import json,os,signal,sys;signal.pthread_sigmask(signal.SIG_SETMASK,set(json.loads(sys.argv[1])));os.execvpe(sys.argv[2],sys.argv[2:],os.environ)"
try:
 mask=signal.pthread_sigmask(signal.SIG_BLOCK,blocked)
 try:
  p=subprocess.Popen(["/usr/bin/python3","-c",envelope,json.dumps([int(x) for x in mask])]+argv,stdout=subprocess.PIPE,stderr=subprocess.PIPE,start_new_session=True)
  entry.update(pid=p.pid,pgid=p.pid)
 finally:signal.pthread_sigmask(signal.SIG_SETMASK,mask)
 o,e=p.communicate(timeout=min(30,DEADLINE-time.monotonic()))
finally:
 # Only the still-unreaped direct child can authorize group signals.
 # communicate() may already have reaped it; never reacquire a reused number.
 if p is not None and p.returncode is None:
  try:os.killpg(p.pid,signal.SIGTERM)
  except ProcessLookupError:pass
  try:p.communicate(timeout=3)
  except subprocess.TimeoutExpired:
   if p.returncode is None:
    try:os.killpg(p.pid,signal.SIGKILL)
    except ProcessLookupError:pass
   p.communicate(timeout=3)
 entry.update(exit=p.returncode,pidAbsent=absent(p.pid),groupAbsent=absent(p.pid,True),reapedIdentityNeverSignalled=True) if p is not None else entry.update(notStarted=True)
 put(meta/"attachment-reader-closure.json",entry)
assert entry["exit"]==0 and entry["pidAbsent"] and entry["groupAbsent"]
(meta/"attachment-reader.stdout").write_bytes(o);(meta/"attachment-reader.stderr").write_bytes(e)
assert attachments.is_dir() and not attachments.is_symlink()
items=json.loads((attachments/"manifest.json").read_bytes())
assert len(items)==10 and {x["testIdentifier"] for x in items}==set(v["expected_case_names"])
exports=[(x["testIdentifier"],a) for x in items for a in x["attachments"]]
assert len(exports)==22
by_filename={a["exportedFileName"]:test for test,a in exports}
assert len(by_filename)==22 and set(by_filename)|{"manifest.json"}=={p.name for p in attachments.iterdir()}
assert sum(1 for _,a in exports if a["exportedFileName"].endswith(".mov"))==12
retained=[];retained_bytes=0
for item in sorted(attachments.rglob("*")):
 check()
 if item.is_file() and not item.is_symlink() and item.stat().st_size<65536:
  text=item.read_bytes().decode("utf-8","replace")
  prefix="Retained owned video-preview fixture at "
  if text.startswith(prefix):
   lines=text.splitlines()
   assert len(lines)==2 and lines[1]=="completed and drained; retained for bounded native audit"
   observed=lines[0][len(prefix):]
   assert observed.startswith("/var/") or observed.startswith("/private/var/")
   original=P(observed);actual=original.resolve(strict=True)
   assert actual.name.startswith("VideoPreviewLifetime-") and actual.name==original.name
   assert actual.is_relative_to(P("/private/var/folders"))
   suffix=actual.name[len("VideoPreviewLifetime-"):]
   import uuid
   assert str(uuid.UUID(suffix)).upper()==suffix
   st=actual.lstat();assert stat.S_ISDIR(st.st_mode) and st.st_uid==501
   assert (actual/"owner").read_bytes()==suffix.encode("utf-8")
   assert (actual/"failure.txt").read_text()=="completed and drained; retained for bounded native audit"
   assert observed not in [x["observed"] for x in retained]
   contents=manifest(actual)
   retained_bytes+=sum(x.get("bytes",0) for x in contents.values())
   assert retained_bytes<=32*MIB,"Frozen retained-fixture allowance"
   assert all(x["type"]!="symlink" for x in contents.values())
   dest=meta/"retained-fixtures"/suffix
   dest.parent.mkdir(exist_ok=True);shutil.copytree(actual,dest)
   assert manifest(dest)==contents and manifest(actual)==contents
   retained.append({"testIdentifier":by_filename[item.name],"observed":observed,"canonical":str(actual),"nativeAttachment":str(item.relative_to(meta)),"ownerSHA256":sha(actual/"owner"),"members":len(contents),"manifest":contents,"sourceUnchanged":True})
assert len(retained)==10 and {x["testIdentifier"] for x in retained}==set(v["expected_case_names"]),"One actual retained fixture witness per executed method"
put(meta/"retained-fixtures.json",retained)
assert sha(E/"video-preview-baseline-r2-complete.tar.gz")=="7ea0f13a3647bf8b138374162d4e1a02dad2b0c212a6cd61c15f835f3eb6cf49"
assert sha(E/"baseline-r2-complete-r2/receipt.json")=="34412ce35a9bde994ff895b54fa87869488104676ddee10dc9d00d77170fc798"
shutil.copy2(E/"baseline-r2-complete-r2/receipt.json",meta/"prior-r2-complete-receipt.json")
put(meta/"prior-r2-packet-reference.json",{"path":str(E/"video-preview-baseline-r2-complete.tar.gz"),"bytes":113666225,"sha256":"7ea0f13a3647bf8b138374162d4e1a02dad2b0c212a6cd61c15f835f3eb6cf49","testsRun":10,"passed":5,"failed":5,"failedAssertions":7,"retainedDirectoryWitnesses":"NOT_PROVEN","nativeReplay":False})
put(meta/"prior-r1-packet-reference.json",{"path":str(E/"video-preview-baseline-r1-complete.tar.gz"),"sha256":"869c04d14e664e972c541c1fc25db964055699b1a6a3793fbcc978130bbc52fd","nativeTests":0,"nativeExit":65})

rows={**{("phase" if k=="." else "phase/"+k):x for k,x in before.items()},**{("metadata" if k=="." else "metadata/"+k):x for k,x in manifest(meta).items()}}
metadataBytes=sum(x.get("bytes",0) for k,x in rows.items() if k.startswith("metadata/"))
assert metadataBytes<150*MIB
with ARC.open("xb") as af,gzip.GzipFile(fileobj=af,mode="wb",mtime=0) as gz,tarfile.open(fileobj=gz,mode="w|",format=tarfile.PAX_FORMAT) as tf:
 for label,root in [("phase",PH),("metadata",meta)]:
  for p in [root]+sorted(root.rglob("*")):
   check();name=label if p==root else label+"/"+p.relative_to(root).as_posix()
   ti=tf.gettarinfo(str(p),arcname=name)
   if ti.isfile():
    with p.open("rb") as f:tf.addfile(ti,f)
   else:tf.addfile(ti)
 assert af.tell()+metadataBytes<300*MIB
seen=set()
with tarfile.open(ARC,"r:gz") as tf:
 for ti in tf:
  check();name=ti.name;assert name not in seen;seen.add(name);x=rows[name]
  assert ti.mode==x["mode"]
  if ti.isfile():
   assert x["type"]=="file" and ti.size==x["bytes"];h=hashlib.sha256();f=tf.extractfile(ti)
   for b in iter(lambda:f.read(MIB),b""):check();h.update(b)
   assert h.hexdigest()==x["sha256"]
  elif ti.issym():assert x["type"]=="symlink" and ti.linkname==x["target"]
  else:assert ti.isdir() and x["type"]=="directory"
assert seen==set(rows) and manifest(PH)==before
archive={"path":str(ARC),"bytes":ARC.stat().st_size,"sha256":sha(ARC),"members":len(rows),"phaseMembers":len(before)}
put(OUT/"archive-manifest.json",rows)
receipt={"status":"FULL_ACTUAL_CANDIDATE_PACKET_WITH_TEN_RETAINED_FIXTURES_SEALED_AND_READ_BACK","source":"abac1221258435fa0fb4656cf1e4130a691b306a","testsRun":10,"actualCounts":v["actual_counts"],"nativeExit":0,"archive":archive,"manifestSHA256":sha(OUT/"archive-manifest.json"),"sourceInputs":v["source_input_count"],"dependencyInputs":v["dependency_input_count"],"products":v["native_products"],"xcresult":v["xcresult_custody"],"actualOwnedClosure":closure,"attachmentReader":entry,"retainedFixtures":len(retained),"retainedFixtureBytes":retained_bytes,"rawMovieExports":12,"nativeTextWitnesses":10,"sourceUnchanged":True,"noCacheMutation":True,"finished":datetime.datetime.now(datetime.timezone.utc).isoformat(),"ownKernelMaxRSSBytes":resource.getrusage(resource.RUSAGE_SELF).ru_maxrss,"childKernelMaxRSSBytes":resource.getrusage(resource.RUSAGE_CHILDREN).ru_maxrss,"RSSMetric":"individual kernel high-water observations, not sampled simultaneous physical peak"}
put(OUT/"receipt.json",receipt)
for f in reversed(locks):fcntl.flock(f.fileno(),fcntl.LOCK_UN);f.close()
signal.alarm(0)
print(json.dumps({"receipt":str(OUT/"receipt.json"),"receiptSHA256":sha(OUT/"receipt.json"),**receipt}),flush=True)
