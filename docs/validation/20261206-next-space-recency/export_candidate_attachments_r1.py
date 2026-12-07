#!/usr/bin/env python3
"""Seal the closed actual original SpaceRecency baseline and genuine defaults attachments; no native replay."""
import datetime,fcntl,gzip,hashlib,json,os,pathlib,resource,shutil,signal,socket,stat,subprocess,sys,tarfile,time
P=pathlib.Path;MIB=1024**2;GIB=1024**3
W=P("/Users/m1/builds/pinkha-next-space-recency-255b921a");E=W/"evidence";PH=E/"candidate-r1"
OUT=E/"candidate-r1-complete";ARC=E/"space-recency-candidate-r1-complete.tar.gz"
S=P("/Users/m1/.local/state/mac-storage");DOC=W/"source/docs/validation/20261206-next-space-recency"
A="agent-3f0aa566e5f5467cb3a39b8f30884658";C="conv-255b921ab603498188a57fe1ea49dfdb";R="chat-f5a7a372d31b4181a25a185af4a8ccc8"
START=time.monotonic();DEADLINE=START+90;locks=[]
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
signal.alarm(90)
assert socket.gethostname()=="109bcd84-6a7a-475f-9c53-0cf427912d04" and os.getuid()==501

for p in [W,E,PH,DOC,S/"leases"]:
 q=p.lstat();assert stat.S_ISDIR(q.st_mode) and q.st_uid==501 and p.resolve()==p

assert sha(PH/"receipt.json")=="699db39ca2d33ae1233ecea8328ff10523a657cad1f964ee29a1f8cdf4ffb389"
v=json.loads((PH/"receipt.json").read_bytes())
assert v["actual_counts"]=={"failedTests":0,"passedTests":9,"skippedTests":0,"totalTestCount":9}
assert v["cache_reuse_safe"] and v["custody_sealed"] and v["all_owned_processes_closed"]
assert sha(E/"candidate-r1-independent-closure-r1.json")=="67eff216346ecd8c4e4052b22efaf999d6d61558cfeb1c6a8c8b3f240df3898e"
assert all(absent(x["pid"]) and absent(x["pgid"],True) for x in v["owned_process_closure"])
for name in v["lock_paths"]:
 p=P(name);assert p.resolve()==p and not p.is_symlink()
 f=p.open("r");fcntl.flock(f.fileno(),fcntl.LOCK_EX|fcntl.LOCK_NB);locks.append(f)
assert len(locks)==3
account=DOC/"canonical-phase-accounting-r2.py"
assert sha(account)=="77ffe2813a58313da5620b0a7681f3547275751c8256cd0a97235bc240a3c5d6"
ns={"__name__":"space_closed_custody_accounting","__file__":str(account)}
exec(compile(account.read_bytes(),str(account),"exec"),ns);ns["validate_proofs"](DOC/"canonical-phase-proof-inputs")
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
 row.update(disk=d,memory=m,deviceOnly=device,unknownDisk=d is None,unknownMemory=m is None);live.append(row)
d=sum(x["disk"] or 0 for x in live);m=sum(x["memory"] or 0 for x in live)
peers=[(A,64*MIB,256*MIB),("agent-47d24eb4e77347f6a89ad79ed46edd17",256*MIB,256*MIB),("agent-30674a23edc04dc3b3771c6d255c64dd",576*MIB,1792*MIB),("agent-ebb7b5e133444fe2b05edab1e3730b6d",160*MIB,256*MIB)]
for agent,dd,mm in peers:
 xs=[x for x in live if x["record"].get("agent_id")==agent and x["record"].get("conversation_id")==C]
 d+=max(0,dd-sum(x["disk"] or 0 for x in xs));m+=max(0,mm-sum(x["memory"] or 0 for x in xs))
free=shutil.disk_usage("/System/Volumes/Data").free;assert free>4*GIB+512*MIB+d
probe_children=[]
def probe(argv):
 p=None;o=b"";e=b"";entry={"argv":argv};blocked={signal.SIGALRM,signal.SIGHUP,signal.SIGINT,signal.SIGTERM}
 try:
  mask=signal.pthread_sigmask(signal.SIG_BLOCK,blocked)
  try:
   envelope="import json,os,signal,sys;signal.pthread_sigmask(signal.SIG_SETMASK,set(json.loads(sys.argv[1])));a=json.loads(sys.argv[2]);os.execvpe(a[0],a,os.environ)"
   p=subprocess.Popen([sys.executable,"-c",envelope,json.dumps([int(x) for x in mask]),json.dumps(argv)],stdout=subprocess.PIPE,stderr=subprocess.PIPE,start_new_session=True)
   entry.update(pid=p.pid,pgid=p.pid);probe_children.append((p,entry))
  finally:signal.pthread_sigmask(signal.SIG_SETMASK,mask)
  o,e=p.communicate(timeout=min(5,DEADLINE-time.monotonic()))
 finally:
  if p is not None and p.returncode is None:
   try:os.killpg(p.pid,signal.SIGTERM)
   except ProcessLookupError:pass
   try:o,e=p.communicate(timeout=3)
   except subprocess.TimeoutExpired:
    if p.returncode is None:
     try:os.killpg(p.pid,signal.SIGKILL)
     except ProcessLookupError:pass
    o,e=p.communicate(timeout=3)
  if p is not None:entry.update(exit=p.returncode,parentReaped=p.returncode is not None,pidAbsent=absent(p.pid),groupAbsent=absent(p.pid,True),futureSignalAuthority=False,stdout=o.decode("utf-8","replace"),stderr=e.decode("utf-8","replace"))
 assert entry.get("exit")==0 and entry.get("parentReaped") and entry.get("pidAbsent") and entry.get("groupAbsent")
 return o.decode()
import re,uuid
pressure=probe(["/usr/bin/memory_pressure","-Q"])
pct=float(re.search(r"System-wide memory free percentage:\s*([0-9.]+)%",pressure).group(1))
physical=int(probe(["/usr/sbin/sysctl","-n","hw.memsize"]))
available=int(physical*pct/100);assert available>2*GIB+256*MIB+m

destination=E/"candidate-r1-native-attachments";receipt_path=E/"candidate-r1-attachment-export.json"
assert not os.path.lexists(destination) and not os.path.lexists(receipt_path)
native_before=manifest(PH/"SpaceRecencyStorage.xcresult")
assert native_before==json.loads((PH/"xcresult-manifest.json").read_bytes())
argv=["/Applications/Xcode.app/Contents/Developer/usr/bin/xcresulttool","export","attachments","--path",str(PH/"SpaceRecencyStorage.xcresult"),"--output-path",str(destination)]
entry={"argv":argv,"started":datetime.datetime.now(datetime.timezone.utc).isoformat(),"nativeReceiptSHA256":sha(PH/"receipt.json"),"nativeReplay":False}
p=None;retired=False;error=None;usage=None;blocked={signal.SIGALRM,signal.SIGHUP,signal.SIGINT,signal.SIGTERM}
stdout_path=E/"candidate-r1-attachment-export.stdout";stderr_path=E/"candidate-r1-attachment-export.stderr"
def reap_once():
 global retired,usage
 mask=signal.pthread_sigmask(signal.SIG_BLOCK,blocked)
 try:
  if retired:return True
  pid,status,ru=os.wait4(p.pid,os.WNOHANG)
  if pid:
   assert pid==p.pid
   p.returncode=os.waitstatus_to_exitcode(status);retired=True;usage=ru
   entry.update(exit=p.returncode,parentReaped=True,reapedIdentityNeverSignalled=True)
  return retired
 finally:signal.pthread_sigmask(signal.SIG_SETMASK,mask)
def bounded_reap(seconds):
 end=time.monotonic()+seconds
 while time.monotonic()<end:
  if reap_once():return True
  time.sleep(.025)
 return reap_once()
try:
 with stdout_path.open("xb") as out,stderr_path.open("xb") as err:
  mask=signal.pthread_sigmask(signal.SIG_BLOCK,blocked)
  try:
   envelope="import json,os,signal,sys;signal.pthread_sigmask(signal.SIG_SETMASK,set(json.loads(sys.argv[1])));a=json.loads(sys.argv[2]);os.execvpe(a[0],a,os.environ)"
   p=subprocess.Popen([sys.executable,"-c",envelope,json.dumps([int(x) for x in mask]),json.dumps(argv)],stdout=out,stderr=err,start_new_session=True)
   entry.update(pid=p.pid,pgid=p.pid)
  finally:signal.pthread_sigmask(signal.SIG_SETMASK,mask)
  assert bounded_reap(min(30,DEADLINE-time.monotonic())),"Attachment reader timeout"
except BaseException as exc:
 error=repr(exc)
finally:
 if p is not None and not retired:
  try:os.killpg(p.pid,signal.SIGTERM)
  except ProcessLookupError:pass
  if not bounded_reap(3):
   if not retired:
    try:os.killpg(p.pid,signal.SIGKILL)
    except ProcessLookupError:pass
   bounded_reap(3)
 if p is not None:entry.update(parentReaped=retired,exit=p.returncode,pidAbsent=absent(p.pid),groupAbsent=absent(p.pid,True),futureSignalAuthority=False)
 entry.update(error=error,finished=datetime.datetime.now(datetime.timezone.utc).isoformat(),probeChildren=[x for _,x in probe_children],ownKernelMaxRSSBytes=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss,childKernelMaxRSSBytes=usage.ru_maxrss if usage else None)
 if p is not None and retired and entry["pidAbsent"] and entry["groupAbsent"] and entry["exit"]==0 and error is None:
  entry["manifest"]=manifest(destination);entry["bytes"]=sum(x.get("bytes",0) for x in entry["manifest"].values());assert entry["bytes"]<8*MIB
  assert manifest(PH/"SpaceRecencyStorage.xcresult")==native_before
 put(receipt_path,entry)
 for f in reversed(locks):fcntl.flock(f.fileno(),fcntl.LOCK_UN);f.close()
signal.alarm(0)
assert entry.get("parentReaped") and entry.get("pidAbsent") and entry.get("groupAbsent") and entry.get("exit")==0 and error is None
print(json.dumps({"path":str(receipt_path),"bytes":receipt_path.stat().st_size,"sha256":sha(receipt_path),"pid":p.pid,"exit":p.returncode,"attachmentFiles":sum(x["type"]=="file" for x in entry["manifest"].values()),"attachmentBytes":entry["bytes"],"ownKernelMaxRSSBytes":entry["ownKernelMaxRSSBytes"],"childKernelMaxRSSBytes":entry["childKernelMaxRSSBytes"]}),flush=True)
