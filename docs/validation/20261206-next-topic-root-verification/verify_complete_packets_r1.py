#!/usr/bin/env python3
"""Independent Root read-only Topic questions packet verification; source-only handoff.

Root owns execution and acceptance. Derived only for process/lifecycle mechanics
from reviewed PDF Root R3 SHA787c33cc. No native replay, fetch, checkout, merge,
cache mutation, foreign signal, or whole-archive/materialized binary buffer.
"""
import base64,collections,ctypes,datetime,errno,fcntl,gc,hashlib,io,json,math,os,pathlib,re,resource,selectors,signal,socket,stat,subprocess,sys,tarfile,time,zlib
P=pathlib.Path
ROOT_HEAD='e57f1c8a285f48cc01b2230bca735d9894173aea'
NATIVE='c9fea61d2b88456051c58fc858280208ba6ccd18'
LEAF='32a27d1e1211d500e6eb61aed77a1014a9c6560c'
CACHE_REV='fc4b0aca347e6ad9f9172231b3f06d0fba184fea'
BASE=P('/Users/m1/builds/pinkha-next-255b921a/topic-questions-native')
ROOT=P('/Users/m1/builds/pinkha-next-255b921a/color-cohort')
REPO=P('/Users/m1/builds/pinkha-next-255b921a/topic-questions')
CACHE=P('/Users/m1/caches/DerivedData/pinkha-next-255b921a-source-drop-review/checkouts/TorahInspectorKit')
OUT=BASE/'root-complete-verification-r1.json'
DOCS='docs/validation/20261206-next-topic-questions/'
assert len(sys.argv)==1
print(json.dumps({"phase":"ROOT_READ_ONLY_TOPIC_VERIFIER_STARTED","pid":os.getpid(),"pgid":os.getpgrp()}),flush=True)
assert sys.platform=='darwin' and socket.gethostname()=='109bcd84-6a7a-475f-9c53-0cf427912d04' and os.getuid()==os.geteuid()==501
START=time.monotonic(); DEADLINE=START+300; LIMIT=256*1024**2
CANCEL=None; ACTIVE={}; RETIRED={}; SERIAL=0; CHILD_MAX_RSS=0; CHILD_SAMPLE_PEAK=0
MASK={signal.SIGTERM,signal.SIGINT,signal.SIGHUP,signal.SIGALRM}
def cancel(signum,frame):
 global CANCEL
 CANCEL=signum                  # No asynchronous cleanup, reaping or PID signalling.
for signum in MASK:signal.signal(signum,cancel)
signal.setitimer(signal.ITIMER_REAL,300)
def h(data):return hashlib.sha256(data).hexdigest()
def fs(path):
 q=hashlib.sha256()
 with P(path).open("rb") as f:
  for b in iter(lambda:f.read(1024*1024),b""):q.update(b);budget()
 return q.hexdigest()
def budget():
 assert CANCEL is None,("cancelled",CANCEL)
 assert time.monotonic()<DEADLINE-10,"300s total bound reserves 10s for owned cleanup"
 assert resource.getrusage(resource.RUSAGE_SELF).ru_maxrss+CHILD_MAX_RSS<=LIMIT,"Root 256MiB memory bound"
def safe_rel(name):
 p=P(name);assert name and not p.is_absolute() and ".." not in p.parts and str(p)==name,name
 return p
def read_json_bytes(raw,cap=2*1024**2):
 assert len(raw)<=cap;return json.loads(raw)
def blob(data):return hashlib.sha1(("blob "+str(len(data))+"\0").encode()+data).hexdigest()
# Own direct Git children stay unreaped while cleanup may signal their groups.
# Spawn/registration and wait4/retirement transitions mask handled signals.
# No poll()/communicate()/wait() can silently reap a child behind this registry.
lib=ctypes.CDLL("/usr/lib/libproc.dylib",use_errno=True)
lib.proc_listpids.argtypes=[ctypes.c_uint32,ctypes.c_uint32,ctypes.c_void_p,ctypes.c_int]
lib.proc_listpids.restype=ctypes.c_int
class TaskInfo(ctypes.Structure):
 _fields_=[(x,ctypes.c_uint64) for x in ("pti_virtual_size","pti_resident_size","pti_total_user","pti_total_system","pti_threads_user","pti_threads_system")]+[(x,ctypes.c_int32) for x in ("pti_policy","pti_faults","pti_pageins","pti_cow_faults","pti_messages_sent","pti_messages_received","pti_syscalls_mach","pti_syscalls_unix","pti_csw","pti_threadnum","pti_numrunning","pti_priority")]
assert ctypes.sizeof(TaskInfo)==96
lib.proc_pidinfo.argtypes=[ctypes.c_int,ctypes.c_int,ctypes.c_uint64,ctypes.c_void_p,ctypes.c_int]
lib.proc_pidinfo.restype=ctypes.c_int
HEADER=P("/Applications/Xcode.app/Contents/Developer/Platforms/MacOSX.platform/Developer/SDKs/MacOSX.sdk/usr/include/sys/proc_info.h")
assert fs(HEADER)=="e427fa96b348537b21552b9de71e01039410bcad2cedee5584c5e5fddafd70fc"
header_text=HEADER.read_text()
assert int(re.search(r"#define\s+PROC_PIDTASKINFO\s+(\d+)",header_text).group(1))==4
assert int(re.search(r"#define\s+PROC_PGRP_ONLY\s+(\d+)",header_text).group(1))==2
native_fields=re.search(r"struct proc_taskinfo\s*\{([\s\S]*?)\n\};",header_text).group(1)
assert re.findall(r"\b(uint64_t|int32_t)\s+(pti_\w+)\s*;",native_fields)==[("uint64_t" if typ is ctypes.c_uint64 else "int32_t",name) for name,typ in TaskInfo._fields_]
def group(pgid):
 ctypes.set_errno(0);n=lib.proc_listpids(2,pgid,None,0)
 assert n>=0,(pgid,n,ctypes.get_errno())
 if n==0:return []
 size=max(n+4096,65536);assert size<=4*1024**2
 a=(ctypes.c_int*((size+3)//4))();ctypes.set_errno(0)
 got=lib.proc_listpids(2,pgid,a,ctypes.sizeof(a))
 assert 0<=got<ctypes.sizeof(a) and got%4==0,(pgid,got)
 return sorted({int(a[i]) for i in range(got//4) if a[i]>0})
def sample_group(pgid):
 total=0;unknown=[]
 for pid in group(pgid):
  ti=TaskInfo();ctypes.set_errno(0)
  n=lib.proc_pidinfo(pid,4,0,ctypes.byref(ti),ctypes.sizeof(ti))
  if n==ctypes.sizeof(ti):total+=ti.pti_resident_size
  else:unknown.append({"pid":pid,"bytes":n,"errno":ctypes.get_errno()})
 return total,unknown
def signal_owned(row,sig):
 p=row["handle"];assert ACTIVE.get(p.pid) is row and not row["retired"] and p.returncode is None
 # The direct child has never been reaped: even an exited child pins this PID.
 try:os.killpg(p.pid,sig)
 except ProcessLookupError:pass
 row["signals"].append(sig)
def retire(row,status,usage):
 global CHILD_MAX_RSS
 p=row["handle"];assert ACTIVE.get(p.pid) is row and not row["retired"]
 p.returncode=os.waitstatus_to_exitcode(status)
 info={k:v for k,v in row.items() if k!="handle"}
 info.update(exit=p.returncode,wait4ReapedExactOwnPID=True,kernelMaximumRSS=usage.ru_maxrss,retiredAt=time.monotonic())
 CHILD_MAX_RSS=max(CHILD_MAX_RSS,usage.ru_maxrss)
 row["retired"]=True;info["retired"]=True
 del ACTIVE[p.pid];RETIRED[row["serial"]]=info
 # Observations only after retirement; NEVER signal a retired/reused identity.
 try:info["groupObservationAfterRetirement"]=group(p.pid)
 except BaseException as error:info["groupObservationAfterRetirement"]={"unavailable":repr(error)}
 return info
def git(*args,where=REPO,data=b""):
 global CHILD_SAMPLE_PEAK,SERIAL
 budget()
 env={**os.environ,"GIT_OPTIONAL_LOCKS":"0","GIT_TERMINAL_PROMPT":"0","GIT_NO_LAZY_FETCH":"1"}
 argv=["git","-c","core.fsmonitor=false","-c","protocol.allow=never","-C",str(where),*args]
 p=None;sel=None
 try:
  old=signal.pthread_sigmask(signal.SIG_BLOCK,MASK)
  try:
   def unmask_child():signal.pthread_sigmask(signal.SIG_SETMASK,old)
   p=subprocess.Popen(argv,stdin=subprocess.PIPE,stdout=subprocess.PIPE,stderr=subprocess.PIPE,
    env=env,start_new_session=True,preexec_fn=unmask_child)
   assert p.pid not in ACTIVE
   SERIAL+=1
   row={"handle":p,"serial":SERIAL,"retired":False,"pid":p.pid,"pgid":p.pid,"argv":argv,"started":time.monotonic(),"signals":[],"sampledGroupRSS":0,"unavailableTaskSamples":0}
   ACTIVE[p.pid]=row
  finally:signal.pthread_sigmask(signal.SIG_SETMASK,old)
  sel=selectors.DefaultSelector();buffers={"out":bytearray(),"err":bytearray()};offset=0
  for f in (p.stdin,p.stdout,p.stderr):os.set_blocking(f.fileno(),False)
  if data:sel.register(p.stdin,selectors.EVENT_WRITE,"in")
  else:p.stdin.close()
  sel.register(p.stdout,selectors.EVENT_READ,"out");sel.register(p.stderr,selectors.EVENT_READ,"err")
  end=min(time.monotonic()+45,DEADLINE-10);failure=None;stopping=None;info=None
  while info is None:
   try:
    budget();rss,unknown=sample_group(p.pid)
    row["sampledGroupRSS"]=max(row["sampledGroupRSS"],rss);row["unavailableTaskSamples"]+=len(unknown)
    CHILD_SAMPLE_PEAK=max(CHILD_SAMPLE_PEAK,rss)
    assert resource.getrusage(resource.RUSAGE_SELF).ru_maxrss+rss<=LIMIT
    assert time.monotonic()<end,"Git command deadline"
   except BaseException as error:
    if failure is None:failure=repr(error)
   if failure is not None and stopping is None:
    stopping=time.monotonic();signal_owned(row,signal.SIGTERM)
   if stopping is not None and time.monotonic()-stopping>=2 and signal.SIGKILL not in row["signals"]:
    signal_owned(row,signal.SIGKILL)
   for key,event in sel.select(0.05):
    stream=key.fileobj;kind=key.data
    if kind=="in":
     try:offset+=os.write(stream.fileno(),data[offset:offset+65536])
     except BrokenPipeError:offset=len(data)
     if offset==len(data):sel.unregister(stream);stream.close()
    else:
     try:b=os.read(stream.fileno(),65536)
     except BlockingIOError:continue
     if b:
      available=8*1024**2-len(buffers[kind])
      buffers[kind].extend(b[:available])
      if len(b)>available:failure="bounded Git output exceeded"
     else:sel.unregister(stream);stream.close()
   outputs_open=any(k.data in ("out","err") for k in sel.get_map().values())
   # Do not reap a leader while any observed member of its group remains.
   others=[pid for pid in group(p.pid) if pid!=p.pid]
   if not outputs_open and others and failure is None:failure="Git descendant group survived pipe closure"
   if not outputs_open and not others:
    old=signal.pthread_sigmask(signal.SIG_BLOCK,MASK)
    try:
     w,status,usage=os.wait4(p.pid,os.WNOHANG)
     if w:
      assert w==p.pid;info=retire(row,status,usage)
    finally:signal.pthread_sigmask(signal.SIG_SETMASK,old)
   if stopping is not None and time.monotonic()-stopping>8:
    assert info is not None,"owned Git cleanup did not close within 8s"
  assert not info["groupObservationAfterRetirement"],info
  assert failure is None,(failure,info)
  assert p.returncode==0,(argv,p.returncode,bytes(buffers["err"])[-2000:])
  budget();return bytes(buffers["out"])
 finally:
  try:
   if sel is not None:sel.close()
   if p is not None:
    for f in (p.stdin,p.stdout,p.stderr):
     if f is not None and not f.closed:f.close()
  finally:
   # On an unexpected Python exception, keep the direct child unreaped until
   # bounded group cleanup; never address any already-retired process number.
   if p is not None and p.pid in ACTIVE:
    row=ACTIVE[p.pid];signal_owned(row,signal.SIGTERM)
    until=min(DEADLINE,time.monotonic()+2)
    while time.monotonic()<until:time.sleep(.05)
    # No libproc observation is required to terminate an unreaped owned group.
    # Reap only after the final group signal; retirement forbids later signals.
    signal_owned(row,signal.SIGKILL)
    until=min(DEADLINE,time.monotonic()+6)
    while time.monotonic()<until:
     old=signal.pthread_sigmask(signal.SIG_BLOCK,MASK)
     try:
      w,status,usage=os.wait4(p.pid,os.WNOHANG)
      if w:assert w==p.pid;retire(row,status,usage)
     finally:signal.pthread_sigmask(signal.SIG_SETMASK,old)
     if p.pid not in ACTIVE:break
     time.sleep(.05)
    assert p.pid not in ACTIVE,("unresolved owned Git handle; proof forbidden",p.pid,argv)

def snapshot_root():
 head=git("rev-parse","HEAD",where=ROOT).decode().strip();assert head==ROOT_HEAD
 status_bytes=git("status","--porcelain=v1","-z","--untracked-files=all",where=ROOT)
 refs=git("show-ref","--head",where=ROOT)
 tracked=git("ls-files","-z",where=ROOT).decode().split("\0")
 pins={}
 for name in tracked:
  if name and P(name).name in {"Package.resolved","Podfile.lock","Cartfile.resolved"}:
   p=ROOT/safe_rel(name);st=p.lstat();assert stat.S_ISREG(st.st_mode) and not p.is_symlink()
   pins[name]={"bytes":st.st_size,"sha256":fs(p),"mode":stat.S_IMODE(st.st_mode)}
 protected={
  "Modules/AnytypeCore/Package.resolved":"2f954cde7171de1a6db214e26feda761e986ac0e07b39f9ec2809a99dc30cbfd",
  "Tools/OriginalQuickCaptureStorageValidation/Package.resolved":"2f954cde7171de1a6db214e26feda761e986ac0e07b39f9ec2809a99dc30cbfd"}
 for name,expected in protected.items():
  p=ROOT/safe_rel(name);st=p.lstat();assert stat.S_ISREG(st.st_mode) and not p.is_symlink()
  row={"bytes":st.st_size,"sha256":fs(p),"mode":stat.S_IMODE(st.st_mode)}
  assert row["sha256"]==expected
  if name in pins:assert pins[name]==row
  pins[name]=row
 evidence_name="evidence/bounded-context-root-verification-20261206.json"
 evidence_path=ROOT/safe_rel(evidence_name);evidence_stat=evidence_path.lstat()
 assert stat.S_ISREG(evidence_stat.st_mode) and not evidence_path.is_symlink()
 protected_evidence={evidence_name:{"bytes":evidence_stat.st_size,"sha256":fs(evidence_path),"mode":stat.S_IMODE(evidence_stat.st_mode)}}
 assert protected_evidence[evidence_name]["sha256"]=="630407dd2075290f0aecb272c4c5493f85c65b40e90912feb71428bc8ec03a94"
 return {"head":head,"statusBase64":base64.b64encode(status_bytes).decode(),"statusSHA256":h(status_bytes),
  "statusEntries":status_bytes.count(b"\0"),"refsBase64":base64.b64encode(refs).decode(),"refsSHA256":h(refs),"pins":pins,"protectedEvidence":protected_evidence}

def regular(path,expected=None,cap=None):
 p=P(path);s=p.lstat();assert stat.S_ISREG(s.st_mode) and not p.is_symlink(),str(p)
 if cap is not None:assert s.st_size<=cap,(str(p),s.st_size,cap)
 if expected is not None:assert fs(p)==expected,str(p)
 return p
def bound_json(path,expected,cap=2*1024**2):
 return json.loads(regular(path,expected,cap).read_bytes())
def repo_snapshot(where,head):
 actual=git('rev-parse','HEAD',where=where).decode().strip();assert actual==head,(str(where),actual)
 status_raw=git('status','--porcelain=v1','-z','--untracked-files=all',where=where);assert status_raw==b'',str(where)
 refs=git('show-ref','--head',where=where)
 return {'head':actual,'statusSHA256':h(status_raw),'refsSHA256':h(refs),'refsBase64':base64.b64encode(refs).decode()}
def git_nodes(revision,where,names=None):
 args=['ls-tree','-r','-z',revision]
 if names is not None:args+=['--',*names]
 rows={}
 for raw in git(*args,where=where).split(b'\0'):
  if not raw:continue
  meta,name=raw.split(b'\t',1);mode,typ,oid=meta.decode().split();name=name.decode();safe_rel(name)
  assert name not in rows and typ=='blob' and mode in ('100644','100755'),(name,typ,mode)
  rows[name]={'gitMode':mode,'gitBlob':oid}
 return rows
def numeric_observation(pid,pgid):
 assert isinstance(pid,int) and pid>0 and isinstance(pgid,int) and pgid>0
 row={'numericPID':pid,'numericPGID':pgid,'observationOnly':True,'signalAuthority':False}
 for key,n,fn in [('pidProbe',pid,os.kill),('groupProbe',pgid,os.killpg)]:
  try:fn(n,0);row[key]='PRESENT_OR_REUSED'
  except ProcessLookupError:row[key]='ESRCH'
  except PermissionError:row[key]='EPERM'
 row['numericGroup']=group(pgid)
 return row
INPUT_B64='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'
INPUT_CANONICAL_SHA='11cab7d6813ac66a20b50dbc39b366a68d72f12bd4d7a969083ec992a64ebc27'
PUBLIC_B64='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'

assert not OUT.exists() and not OUT.is_symlink()
S=json.loads(zlib.decompress(base64.b64decode(INPUT_B64)))
PUB=json.loads(zlib.decompress(base64.b64decode(PUBLIC_B64)))
assert h(json.dumps(S,ensure_ascii=False,sort_keys=True,separators=(",",":")).encode())==INPUT_CANONICAL_SHA
assert S["schema"]=="pinkha-topic-questions-root-verification-inputs/2"
assert S["nativeSource"]==NATIVE and PUB["source"]==NATIVE and PUB["leaf"]==LEAF
publicRows={};publicFiles={}
for f in PUB["files"]:
 raw=f["content"].encode();assert f["encoding"]=="utf-8" and blob(raw)==f["sha"],f["path"]
 assert f["path"] not in publicFiles
 publicFiles[f["path"]]=raw;publicRows[f["path"]]={"bytes":len(raw),"sha256":h(raw),"gitBlob":f["sha"]}
assert len(publicRows)==10
assert h(publicFiles[DOCS+"root-verification-inputs-r4.json"])=="9ada0c44e82e50834ae01e5522dfd8594fbbeacd0def8f5654385a54aed2f886"
assert json.loads(publicFiles[DOCS+"root-verification-inputs-r4.json"])==S
for path,v in S["source"]["scopeBytes"].items():
 assert publicRows[path]=={"bytes":v["size"],"sha256":v["sha256"],"gitBlob":v["gitBlob"]}
for key,baseRef in [("compareNativeToLeaf",NATIVE),("compareControllerToLeaf",S["controllerPublicCommit"])]:
 c=PUB[key];assert c["base"]==baseRef and c["head"]==LEAF and c["status"]=="ahead" and c["behind_by"]==0 and not c.get("too_large",False)
 assert all(x["status"]=="added" and x["filename"].startswith(DOCS) for x in c["files"])
assert len(PUB["compareControllerToLeaf"]["files"])==5
assert {x["filename"] for x in PUB["compareControllerToLeaf"]["files"]}=={p for p in publicRows if p.startswith(DOCS)}
HANDOFF=json.loads(publicFiles[DOCS+"handoff-r4.json"])
CORRECTIONS=json.loads(publicFiles[DOCS+"success-sealer-r2-correction.json"])
PUBLIC_RESULT=json.loads(publicFiles[DOCS+"native-r4-result-summary.json"])
assert PUBLIC_RESULT["source"]==NATIVE and PUBLIC_RESULT["passed"]==10 and PUBLIC_RESULT["failed"]==0 and PUBLIC_RESULT["unexpected"]==0
assert PUBLIC_RESULT["receipt"]==S["native"]["bindings"]["receipt"]
ROOT_BEFORE=snapshot_root()
assert ROOT_BEFORE["statusEntries"]==19 and ROOT_BEFORE["statusSHA256"]=="3852ef91bbcba5f1bd20479010c7911185a6e10cac5f31082696dc3c819e79b3"
def source_snapshot():
 actual=git("rev-parse","HEAD",where=REPO).decode().strip();assert actual==NATIVE
 status=git("status","--porcelain=v1","-z","--untracked-files=all",where=REPO)
 assert status==b"?? .storage-pin\0",repr(status)
 pin=regular(REPO/".storage-pin")
 refs=git("show-ref","--head",where=REPO)
 return {"head":actual,"statusSHA256":h(status),"statusBase64":base64.b64encode(status).decode(),"refsSHA256":h(refs),"retainedOwnPin":{"sha256":fs(pin),"bytes":pin.stat().st_size,"mode":stat.S_IMODE(pin.stat().st_mode)}}

SOURCE_BEFORE=source_snapshot()
CACHE_BEFORE=repo_snapshot(CACHE,CACHE_REV)
KEEP={"manifest.json","source-git-bindings.json","dependency-git-bindings.json","supplemental-git-bindings.json",
 "verification-inputs.json","native-r4/source-before.json","native-r4/source-after.json",
 "native-r4/dependency-before.json","native-r4/dependency-after.json","native-r4/receipt.json",
 "native-r4/swift-test.log","native-r4/binary-manifest.json","native-r4/cache-reuse.json",
 "native-r4/managed-lease-closure.json","native-r4/managed-lease-finished.json",
 "native-r4/independent-readback-r4/receipt.json","controllers/controller-r6-dispatch.json"}
for r in S["priorTopic"]:KEEP.update([r["receiptMember"],r["closureMember"]])
NESTED={r["packetMember"]:r for r in S["priorTopic"]}
class CountingReader:
 def __init__(self,stream,size):
  self.stream=stream;self.size=size;self.count=0;self.digest=hashlib.sha256();self.git=hashlib.sha1(("blob "+str(size)+"\0").encode())
 def read(self,n=-1):
  assert 0<=n<=1048576,("unbounded nested read",n)
  raw=self.stream.read(n);self.count+=len(raw);self.digest.update(raw);self.git.update(raw);budget()
  assert self.count<=self.size
  return raw
def scan(stream,manifestPath,manifestHash,regularCount,indexedCount,allowNested=False):
 root=manifestPath.rsplit("/",1)[0]+"/";rows={};kept={};nested={}
 with tarfile.open(fileobj=stream,mode="r|gz") as archive:
  for m in archive:
   budget();assert m.isfile() and m.name.startswith(root),(m.name,m.type)
   name=m.name[len(root):];safe_rel(name);assert name not in rows
   with archive.extractfile(m) as f:
    reader=CountingReader(f,m.size)
    if allowNested and name in NESTED:
     q=NESTED[name];childRows,childKept,childNested=scan(reader,q["manifestPath"],q["manifestSHA256"],q["regularMembers"],q["indexedFiles"])
     assert not childNested
     nested[q["label"]]={"packet":q["packet"],"manifestPath":q["manifestPath"],"manifestSHA256":q["manifestSHA256"],"regularMembers":len(childRows),"indexedFiles":len(childRows)-1,"rows":childRows}
     while reader.read(1048576):pass
     assert reader.digest.hexdigest()==q["packet"]["sha256"] and reader.count==q["packet"]["bytes"]
    else:
     keep=(name in KEEP) if allowNested else name=="manifest.json"
     if keep:assert m.size<=8*1024**2,(name,m.size)
     chunks=[]
     while True:
      chunk=reader.read(1048576)
      if not chunk:break
      if keep:chunks.append(chunk)
     if keep:kept[name]=b"".join(chunks)
    assert reader.count==m.size
    rows[name]={"size":m.size,"sha256":reader.digest.hexdigest(),"gitBlob":reader.git.hexdigest(),"mode":m.mode}
 assert len(rows)==regularCount,(len(rows),regularCount)
 assert h(kept["manifest.json"])==manifestHash
 manifest=json.loads(kept["manifest.json"])
 assert manifest["schema"]=="pinkha-evidence-files/1"
 assert len(manifest["files"])==indexedCount and set(manifest["files"])==set(rows)-{"manifest.json"}
 for n,v in manifest["files"].items():
  assert set(v)=={"size","sha256","mode"},(n,v)
  assert {k:rows[n][k] for k in v}==v,n
 return rows,kept,nested
packet=S["packet"];packetPath=regular(packet["path"],packet["sha256"]);packetBefore=packetPath.stat()
assert packetBefore.st_size==packet["bytes"]
with packetPath.open("rb") as f:rows,kept,nested=scan(f,packet["manifestPath"],packet["manifestSHA256"],packet["regularMembers"],packet["indexedFiles"],True)
assert set(nested)=={x["label"] for x in S["priorTopic"]}
assert len(rows)+sum(x["regularMembers"] for x in nested.values())==2662
def decode(name):return read_json_bytes(kept[name],8*1024**2)
source=decode("native-r4/source-before.json");dep=decode("native-r4/dependency-before.json")
assert len(source)==293 and source==decode("native-r4/source-after.json")
assert len(dep)==417 and dep==decode("native-r4/dependency-after.json")
sourceIndex=decode("source-git-bindings.json");depIndex=decode("dependency-git-bindings.json");extraIndex=decode("supplemental-git-bindings.json")
assert set(sourceIndex)==set(source) and set(depIndex)==set(dep) and extraIndex==S["originalContracts"]["records"]
def bind(index,prefix,revision,where,actual=None,live=None):
 nodes=git_nodes(revision,where,list(index));assert set(nodes)==set(index)
 for name,v in index.items():
  a=rows[prefix+name];assert nodes[name]=={"gitMode":v["gitMode"],"gitBlob":v["gitBlob"]}
  assert a["gitBlob"]==v["gitBlob"] and a["sha256"]==v["sha256"] and a["size"]==v["size"],name
  assert (a["mode"]&0o111)==(int(v["gitMode"],8)&0o111)
  if "currentPOSIXMode" in v:assert a["mode"]==v["currentPOSIXMode"],name
  if actual is not None:assert actual[name]=={"sha256":v["sha256"],"size":v["size"]}
  if live is not None:
   p=regular(live/safe_rel(name),a["sha256"]);st=p.stat();assert st.st_size==a["size"] and stat.S_IMODE(st.st_mode)==a["mode"],name
bind(sourceIndex,"source/",NATIVE,REPO,source,REPO)
bind(depIndex,"dependency/",CACHE_REV,CACHE,dep,CACHE)
for rev in sorted({v["ref"] for v in extraIndex.values()}):
 bind({n:v for n,v in extraIndex.items() if v["ref"]==rev},"original-contracts/",rev,REPO)
for path,v in S["source"]["scopeBytes"].items():assert sourceIndex[path]==v
raw=decode("native-r4/receipt.json")
for key in ["nativeAcceptance","nativeDispatched","inputsUnchanged","dependencyUnchanged","configurationUnchanged","nativeProcessClosureVerified","oldSourcePointersUnchanged","original417DependencyBytesVerified"]:assert raw[key] is True,key
assert raw["source"]==NATIVE and raw["sourceCount"]==293 and raw["dependencyCount"]==417
assert raw["dependencyHead"]["code"]==0 and raw["dependencyHead"]["stdout"].strip()==CACHE_REV and raw["exitCode"]==0 and not raw.get("timeout") and not raw["ownNativeAfter"]
assert raw["ended"]==S["native"]["expectedOutcome"]["nativeEndedUTC"]
assert raw["runnerSHA256"]==S["actualTuple"]["controllerSHA256"]
for key,rel in [("receipt","native-r4/receipt.json"),("log","native-r4/swift-test.log"),("binaryManifest","native-r4/binary-manifest.json"),("independentClosure","native-r4/independent-readback-r4/receipt.json"),("managedLease","native-r4/managed-lease-finished.json")]:
 b=S["native"]["bindings"][key];assert rows[rel]["size"]==b["bytes"] and rows[rel]["sha256"]==b["sha256"]
 assert fs(regular(b["path"]))==b["sha256"]
methods=S["native"]["expectedMethods"];assert len(methods)==len(set(methods))==10
assert raw["expectedMethods"]==raw["startedMethods"]==raw["passedMethods"]==methods
assert PUBLIC_RESULT["methods"]==methods
log=kept["native-r4/swift-test.log"].decode()
starts=re.findall(r"Test Case '-\[PinkhaKitTests\.PinkhaResearchTopicQuestionsTests (test\w+)\]' started\.",log)
passes=re.findall(r"Test Case '-\[PinkhaKitTests\.PinkhaResearchTopicQuestionsTests (test\w+)\]' passed \(",log)
assert starts==passes==methods,(starts,passes)
assert "Executed 10 tests, with 0 failures (0 unexpected) in 0.103" in log
assert " failed " not in log
binary=decode("native-r4/binary-manifest.json");assert len(binary)==38
assert raw["binary"]["members"]==raw["binary"]["regularCount"]==38
assert raw["binary"]["manifestSHA256"]==S["native"]["bindings"]["binaryManifest"]["sha256"]
for name,v in binary.items():
 assert {k:rows["native-r4/PinkhaKitTests.xctest/"+name][k] for k in v}==v,name
for live in [P(raw["binary"]["original"]),P(raw["binary"]["sealed"])]:
 actual={}
 for p in live.rglob("*"):
  budget();st=p.lstat();assert not stat.S_ISLNK(st.st_mode) and (stat.S_ISREG(st.st_mode) or stat.S_ISDIR(st.st_mode))
  if stat.S_ISREG(st.st_mode):actual[p.relative_to(live).as_posix()]={"size":st.st_size,"sha256":fs(p),"mode":stat.S_IMODE(st.st_mode)}
 assert actual==binary,str(live)
grammar=raw["appGrammar"];assert len(grammar)==3
assert [{"path":x["path"],"exitCode":x["exitCode"],"closureVerified":x["closureVerified"]} for x in grammar]==S["native"]["AppGrammar"]
assert len(raw["ownedLaunches"])==4
for item,launch in zip(grammar,raw["ownedLaunches"][:3]):
 assert item["exitCode"]==0 and item["closureVerified"] and item["sha256"]==source[item["path"]]["sha256"]
 assert launch["pid"]==item["pid"] and launch["pgid"]==item["pid"] and launch["originalCommand"]==["/usr/bin/xcrun","swiftc","-frontend","-parse",str(REPO/item["path"])]
 assert all(x["closed"] and x["result"]=="ESRCH" for x in item["checks"]) and not item["group"]["pids"]
nativeLaunch=raw["ownedLaunches"][3]
assert nativeLaunch["pid"]==raw["pid"] and nativeLaunch["originalCommand"]==raw["command"]
assert raw["command"][-2:]==["--filter","PinkhaResearchTopicQuestionsTests"]
assert raw["command"][raw["command"].index("--jobs")+1]=="1"
managed=decode("native-r4/managed-lease-closure.json")
assert managed==raw["managedLeaseClosure"] and managed["verified"] and len(managed["children"])==4
assert {x["pid"] for x in managed["children"]}=={x["pid"] for x in raw["ownedLaunches"]}
for c in managed["children"]:
 assert c["verified"] and c["waitedCode"]==0 and not c["group"]["pids"] and not c["futureSignalAuthority"] and not c["reacquiresSignalAuthority"]
 assert all(x["closed"] and x["result"]=="ESRCH" for x in c["checks"])
closure=decode("native-r4/independent-readback-r4/receipt.json")
assert closure["schema"]=="pinkha-topic-questions-independent-readback/1" and closure["source"]==NATIVE
assert closure["sourceCount"]==293 and closure["dependencyCount"]==417 and closure["sealedAndLiveBinaryFiles"]==38
assert closure["finitePhaseClosed"] and closure["historicalAllFourChildrenVerified"]==managed and closure["nativeMethods"]==methods
assert closure["appGrammar"]==S["native"]["AppGrammar"] and closure["oldPointerGuardCount"]==4
assert closure["managedLeaseFinished"]==S["native"]["expectedOutcome"]["leaseFinishedUTC"]
dispatch=decode("controllers/controller-r6-dispatch.json")
assert h(kept["controllers/controller-r6-dispatch.json"])==closure["controllerDispatch"]["sha256"]
current=[]
assert len(closure["currentNumericObservations"])==5
for c in closure["currentNumericObservations"]:
 assert c["pidState"]==c["groupState"]=="ESRCH" and not c["groupMembers"] and c["notSignalAuthority"]
 q=numeric_observation(c["numericPID"],c["declaredPGID"]);assert q["pidProbe"]==q["groupProbe"]=="ESRCH" and not q["numericGroup"];current.append(q)
lease=decode("native-r4/managed-lease-finished.json")
assert lease["state"]=="finished" and lease["closure_state"]=="verified" and lease["finished"]==closure["managedLeaseFinished"]
assert lease["agent_id"]=="agent-30674a23edc04dc3b3771c6d255c64dd" and lease["conversation_id"]=="conv-255b921ab603498188a57fe1ea49dfdb"
assert regular(closure["managedLease"]["path"]).read_bytes()==kept["native-r4/managed-lease-finished.json"]
locks=[]
for row in closure["locks"]:
 assert row["free"] and P(row["path"]).is_file()
 with open(row["path"],"r") as f:fcntl.flock(f,fcntl.LOCK_EX|fcntl.LOCK_NB)
 locks.append({"path":row["path"],"exclusiveProbe":"FREE"})
assert len(locks)==3
cacheReuse=decode("native-r4/cache-reuse.json")
assert cacheReuse["source"]==NATIVE and cacheReuse["originalMetadata"]==raw["oldSourcePointersAfter"] and len(raw["oldSourcePointersAfter"])==4
for path,v in raw["oldSourcePointersAfter"].items():
 p=P(path)
 if v is None:assert not p.exists() and not p.is_symlink()
 else:assert regular(p,v["sha256"]).stat().st_size==v["bytes"]
priorProof={}
for q in S["priorTopic"]:
 rr=decode(q["receiptMember"]);cc=decode(q["closureMember"])
 assert h(kept[q["receiptMember"]])==q["receipt"]["sha256"] and len(kept[q["receiptMember"]])==q["receipt"]["bytes"]
 assert h(kept[q["closureMember"]])==q["closure"]["sha256"]
 nr=nested[q["label"]]["rows"]
 assert any(x["sha256"]==q["receipt"]["sha256"] for x in nr.values())
 assert any(x["sha256"]==q["closure"]["sha256"] for x in nr.values())
 assert not rr.get("startedMethods") and not rr.get("passedMethods") and not rr["nativeAcceptance"]
 if q["label"]=="compile-r1":
  assert rr["exitCode"]==1 and rr["nativeDispatched"] and len(rr["appGrammar"])==3
  assert rr["source"]=="556a6b62391dca6fa5cc4c485f0e75bb09abec07"
 else:
  assert "exitCode" not in rr and rr["noDispatch"] and not rr["nativeDispatched"] and not rr["admissionPassed"]
  assert not rr.get("appGrammar") and not rr.get("ownedLaunches") and rr["source"]==NATIVE
 priorProof[q["label"]]={"outcome":q["outcome"],"receiptSHA256":q["receipt"]["sha256"],"closureSHA256":q["closure"]["sha256"],"actualStartedMethods":rr.get("startedMethods",[]),"nativeDispatched":rr["nativeDispatched"],"rawExitCodePresent":"exitCode" in rr,"regularMembers":q["regularMembers"]}
for value in [S["actualTuple"]["controllerSHA256"],S["actualTuple"]["specSHA256"],S["source"]["freezeSHA256"],S["priorHeading"]["rootProofSHA256"]]:
 assert any(row["sha256"]==value for row in rows.values()),value
assert h(kept["verification-inputs.json"])==S["packetInternalInputMap"]["sha256"]
assert len(kept["verification-inputs.json"])==S["packetInternalInputMap"]["bytes"]
for key in ["sealerReceipt","finalReadback"]:
 a=S["assembly"][key];assert regular(a["path"],a["sha256"]).stat().st_size==a["bytes"]
# Preserve failed success assembly bytes as facts. Actual old-stage bytes are verified below.
failure=CORRECTIONS["sealerFailure"]
assert regular(failure["receipt"]["path"],failure["receipt"]["sha256"]).stat().st_size==failure["receipt"]["bytes"]
inventoryPath=regular(failure["inventory"]["path"],failure["inventory"]["sha256"])
inventory=json.loads(inventoryPath.read_bytes())
assert inventory["schema"]=="pinkha-sealer-partial-stage-before-correction/1"
assert inventory["stage"]==failure["partialStage"] and inventory["failureReceipt"]==failure["receipt"]
assert len(inventory["files"])==959 and sum(v["bytes"] for v in inventory["files"].values())==96932815
oldStage=P(inventory["stage"]);newStage=P(packet["path"]).parent/S["payloadPrefix"]
oldStageProof={}
for name,v in inventory["files"].items():
 safe_rel(name);a=rows[name];assert a["size"]==v["bytes"] and a["sha256"]==v["sha256"] and a["mode"]==v["mode"],name
 old=regular(oldStage/name,v["sha256"]);new=regular(newStage/name,v["sha256"]);ost=old.stat();nst=new.stat()
 assert ost.st_size==nst.st_size==v["bytes"] and stat.S_IMODE(ost.st_mode)==stat.S_IMODE(nst.st_mode)==v["mode"]
 assert (ost.st_dev,ost.st_ino)==(nst.st_dev,nst.st_ino),name
 for prefix,live in [("source/",REPO),("dependency/",CACHE),("native-r4/PinkhaKitTests.xctest/",P(raw["binary"]["original"]))]:
  if name.startswith(prefix):
   actual=(live/name[len(prefix):]).stat();assert (actual.st_dev,actual.st_ino)!=(ost.st_dev,ost.st_ino),name
 oldStageProof[name]={"bytes":v["bytes"],"sha256":v["sha256"],"mode":v["mode"],"sameOwnedStageInode":True}
assert rows["controllers/success-seal-r1-partial-stage-manifest.json"]["sha256"]==failure["inventory"]["sha256"]
assert rows["controllers/success-seal-r1-controller.json"]["sha256"]==failure["receipt"]["sha256"]
sealer=json.loads(P(S["assembly"]["sealerReceipt"]["path"]).read_bytes())
finalReadback=json.loads(P(S["assembly"]["finalReadback"]["path"]).read_bytes())
assert sealer["status"]=="SEALED" and sealer["allOwnedChildrenClosed"] and sealer["source"]==NATIVE
assert sealer["ended"]==finalReadback["sealerEnded"]==S["assembly"]["sealerEnded"]
assert finalReadback["uniqueCustodyAllocatedBytes"]==S["assembly"]["uniqueAllocatedBytes"]==155099136
assert len(finalReadback["sealerChildren"])==2 and finalReadback["priorSealerFailure"]["all959FilesPreservedAfterAssembly"]
assemblyCurrent=[]
for child in finalReadback["sealerChildren"]:
 c=child["closure"];assert c["reaped"] and c["verified"] and c["pidState"]==c["groupState"]=="ESRCH" and child["exitCode"]==0
 q=numeric_observation(child["pid"],child["pgid"]);assert q["pidProbe"]==q["groupProbe"]=="ESRCH" and not q["numericGroup"];assemblyCurrent.append(q)
assert HANDOFF["packet"]==S["packet"] and HANDOFF["nativeSource"]==NATIVE

sourceAfter=source_snapshot();cacheAfter=repo_snapshot(CACHE,CACHE_REV)
assert sourceAfter==SOURCE_BEFORE and cacheAfter==CACHE_BEFORE
rootAfter=snapshot_root();assert rootAfter==ROOT_BEFORE
packetAfter=packetPath.stat()
assert (packetBefore.st_dev,packetBefore.st_ino,packetBefore.st_size,packetBefore.st_mtime_ns)==(packetAfter.st_dev,packetAfter.st_ino,packetAfter.st_size,packetAfter.st_mtime_ns)
budget()
assert not ACTIVE and all(v["retired"] and v["wait4ReapedExactOwnPID"] and not v["groupObservationAfterRetirement"] for v in RETIRED.values())
proof={"schema":"pinkha-root-topic-questions-complete-verification/1","status":"PASS_READ_ONLY_COMPONENT_CUSTODY",
 "at":datetime.datetime.now(datetime.timezone.utc).isoformat(),"conversation":"conv-255b921ab603498188a57fe1ea49dfdb","agent":"agent-47d24eb4e77347f6a89ad79ed46edd17",
 "source":NATIVE,"publicLeaf":LEAF,"publicRecords":publicRows,"nativeToLeafDocsOnly":True,"packet":packet,"allRegularEntriesIncludingNested":2662,
 "outerRows":rows,"nestedPackets":nested,"sourceGitBindings":293,"originalKitGitBindings":417,"originalContractGitBindings":8,
 "actualNativeMethods":methods,"actualNativePassed":10,"actualNativeFailed":0,"actualAppGrammarOnly":S["native"]["AppGrammar"],"binaryFiles":38,
 "rawBindings":S["native"]["bindings"],"currentActualNativeAndControllerObservations":current,"finishedLease":lease,"locks":locks,
 "priorActualOutcomes":priorProof,"oldPointerGuards":raw["oldSourcePointersAfter"],"assembly":S["assembly"],"original959StageFiles":oldStageProof,"assemblyCurrentChildren":assemblyCurrent,"metadataCorrections":CORRECTIONS,
 "rootBefore":ROOT_BEFORE,"rootAfter":rootAfter,"sourceBefore":SOURCE_BEFORE,"sourceAfter":sourceAfter,"cacheBefore":CACHE_BEFORE,"cacheAfter":cacheAfter,
 "nativeReplay":False,"fetchCheckoutMerge":False,"cacheMutation":False,"fullAppTypecheckRuntimeDevice":"NOT_RUN","ownGitRetired":RETIRED,"ownGitActive":[],
 "kernelSelfMaximumRSS":resource.getrusage(resource.RUSAGE_SELF).ru_maxrss,"maximumIndividualGitKernelRSS":CHILD_MAX_RSS,
 "sampledOwnedGitGroupRSSPeak":CHILD_SAMPLE_PEAK,"memoryBoundBytes":LIMIT,"totalDeadlineSeconds":300,"seconds":time.monotonic()-START}
with OUT.open("x") as f:json.dump(proof,f,ensure_ascii=False,indent=2,sort_keys=True);f.write("\n")
signal.setitimer(signal.ITIMER_REAL,0)
print(json.dumps({"status":proof["status"],"path":str(OUT),"bytes":OUT.stat().st_size,"sha256":fs(OUT),"actualMethods":10,"grammarOnly":3,"archiveMembers":2662,"retiredGitChildren":len(RETIRED),"nativeReplay":False}))
