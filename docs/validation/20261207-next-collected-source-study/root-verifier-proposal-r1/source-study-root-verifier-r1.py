#!/usr/bin/env python3
"""Independent Root read-only SourceStudy packet verification; source-only proposal.

Root owns execution and acceptance. Derived from actually executed Heading Root
verifier SHAa0432c0c; its owned process/Git helpers are unchanged. No native replay, fetch, checkout, merge,
cache mutation, foreign signal, or whole-archive/materialized binary buffer.
"""
import base64,collections,ctypes,datetime,errno,fcntl,gc,hashlib,io,json,math,os,pathlib,re,resource,selectors,signal,socket,stat,subprocess,sys,tarfile,time,zlib
P=pathlib.Path
ROOT_HEAD='ea0e5a6933b84704b931cc100fdf966cc6fe8d07'
NATIVE='22302a3bc44717d13f1d65f14658fd886d0a40a8'
LEAF='d0d6ccbd6e7241f1d77798cea1d9ec956fc37ebc'
CACHE_REV='fc4b0aca347e6ad9f9172231b3f06d0fba184fea'
BASE=P('/Users/m1/builds/pinkha-next-255b921a/source-study-native')
ROOT=P('/Users/m1/builds/pinkha-next-255b921a/color-cohort')
REPO=P('/Users/m1/builds/pinkha-next-255b921a/source-study')
CACHE=P('/Users/m1/caches/DerivedData/pinkha-next-255b921a-source-drop-review/checkouts/TorahInspectorKit')
OUT=BASE/'root-complete-verification-r1.json'
DOCS='docs/validation/20261207-next-collected-source-study/delivery-r1/'
assert len(sys.argv)==1
print(json.dumps({"phase":"ROOT_READ_ONLY_SOURCE_STUDY_VERIFIER_STARTED","pid":os.getpid(),"pgid":os.getpgrp()}),flush=True)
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

PUBLIC_B64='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'
HEADING_INPUT_B64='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'
GCP_INPUT_B64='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'
EXTERNAL_TRANSPORTS_B64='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'
SOURCE_TRANSPORT_PID={'gcp-provenance/source-full-package-freeze-r1-transport.json': 1698802, 'gcp-provenance/source-full-package-freeze-r1-independent-read-transport.json': 1700503, 'gcp-provenance/control-stage-r1/final-controller-stage-r1-transport.json': 1721993, 'gcp-provenance/control-stage-r1/final-controller-stage-r1-independent-read-transport.json': 1723823, 'gcp-provenance/control-stage-r2-pointer-types/final-controller-stage-r2-pointer-types-transport.json': 1735340, 'gcp-provenance/control-stage-r2-pointer-types/final-controller-stage-r2-pointer-types-independent-read-transport.json': 1736415, 'gcp-provenance/native-transport-r1-final/native-r1-transport.json': 1738179, 'gcp-provenance/native-transport-r1-final/native-r1-independent-read-transport.json': 1739822}
PRIOR_INPUT_B64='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'

def source_snapshot():
 actual=git("rev-parse","HEAD",where=REPO).decode().strip();assert actual==NATIVE
 status=git("status","--porcelain=v1","-z","--untracked-files=all",where=REPO)
 assert status==b"?? .storage-pin\0",repr(status)
 pin=regular(REPO/".storage-pin")
 refs=git("show-ref","--head",where=REPO)
 return {"head":actual,"statusSHA256":h(status),"statusBase64":base64.b64encode(status).decode(),"refsSHA256":h(refs),"retainedOwnPin":{"sha256":fs(pin),"bytes":pin.stat().st_size,"mode":stat.S_IMODE(pin.stat().st_mode)}}

class CountingReader:
 def __init__(self,stream,size):
  self.stream=stream;self.size=size;self.count=0;self.digest=hashlib.sha256();self.git=hashlib.sha1(("blob "+str(size)+"\0").encode())
 def read(self,n=-1):
  assert 0<=n<=1048576,("unbounded nested read",n)
  raw=self.stream.read(n);self.count+=len(raw);self.digest.update(raw);self.git.update(raw);budget()
  assert self.count<=self.size
  return raw

assert not OUT.exists() and not OUT.is_symlink()
PUB=json.loads(zlib.decompress(base64.b64decode(PUBLIC_B64)))
PRIOR_S=json.loads(zlib.decompress(base64.b64decode(PRIOR_INPUT_B64)))
assert h(json.dumps(PRIOR_S,ensure_ascii=False,sort_keys=True,separators=(",",":")).encode())=="11cab7d6813ac66a20b50dbc39b366a68d72f12bd4d7a969083ec992a64ebc27"
headingInputRaw=zlib.decompress(base64.b64decode(HEADING_INPUT_B64))
assert h(headingInputRaw)=="19c49b8526a8b05d6dcb02aa7f737250d03f04bf414aebb0e0df4eb7cf572c60"
HS=read_json_bytes(headingInputRaw)
gcpInputRaw=zlib.decompress(base64.b64decode(GCP_INPUT_B64))
assert h(gcpInputRaw)=="d0dfcdf31c6bf66b352041c297eb0d0f79e52c80f3680ce9e9c1660d9122abf8"
GCP_INPUTS=read_json_bytes(gcpInputRaw)
EXTERNAL_TRANSPORTS=read_json_bytes(zlib.decompress(base64.b64decode(EXTERNAL_TRANSPORTS_B64)))
assert PUB["source"]==NATIVE and PUB["leaf"]==LEAF
publicRows={};publicFiles={}
for f in PUB["files"]:
 raw=f["content"].encode();assert f["encoding"]=="utf-8" and blob(raw)==f["sha"]
 assert f["path"] not in publicFiles
 publicFiles[f["path"]]=raw;publicRows[f["path"]]={"bytes":len(raw),"sha256":h(raw),"gitBlob":f["sha"]}
assert len(publicFiles)==10
D=read_json_bytes(publicFiles[DOCS+"delivery.json"])
B=read_json_bytes(publicFiles[DOCS+"native-source-bindings.json"])
S=read_json_bytes(publicFiles[DOCS+"root-verification-inputs.json"])
C=read_json_bytes(publicFiles[DOCS+"independent-custody-closure.json"])
assert h(publicFiles[DOCS+"root-verification-inputs.json"])=="e41e3fd1d2950b80217e5212f22b795af9b171e6a5923a446b9e305e8fc3fbfe"
assert h(publicFiles[DOCS+"independent-custody-closure.json"])=="00d6eb03fa3e38f2cbac1330bab5a23a8d2de8c8ad4f2cff6c2f8ded3c9cb8cf"
assert S["schema"]=="pinkha-source-study-root-verification-inputs/1"
assert S["nativeSource"]==D["nativeSource"]==B["nativeSource"]==C["nativeSource"]==NATIVE
assert D["actualOutcome"]=="Core10 PASS; App3 grammar PASS" and D["fullAppTypecheckMountedStudyModalOriginalReaderDevice"]=="NOT_RUN"
assert D["counts"]=={"dependencyInputs":417,"nativeBinaryFiles":38,"nativeChildren":4,"originalContracts":6,"sealerChildren":7,"sourceInputs":295,"outerMembers":1156,"outerRegularMembers":1148,"outerSymlinks":8,"recursiveMembers":4778}
assert B["fullPackageInputs"]==295 and B["originalContractCount"]==6 and B["dependencyRevision"]==CACHE_REV
assert set(B["scopedPaths"])==set(S["source"]["scopedPaths"])
for name,value in B["scopedPaths"].items():
 assert publicRows[name]=={"bytes":value["manifest"]["size"],"sha256":value["manifest"]["sha256"],"gitBlob":value["git"]["gitBlob"]}
for key,baseRef in [("compareNativeToLeaf",NATIVE),("compareControllerToLeaf",S["controllerPublicCommit"]),("compareDeliveryParentToLeaf",D["evidenceParent"])]:
 q=PUB[key];assert q["base"]==baseRef and q["head"]==LEAF and q["status"]=="ahead" and q["behind_by"]==0 and not q.get("too_large",False)
 assert all(x["status"]=="added" and x["filename"].startswith("docs/validation/20261207-next-collected-source-study/") for x in q["files"])
assert len(PUB["compareNativeToLeaf"]["files"])==92 and len(PUB["compareControllerToLeaf"]["files"])==25
assert {x["filename"] for x in PUB["compareDeliveryParentToLeaf"]["files"]}=={n for n in publicFiles if n.startswith(DOCS)}
ROOT_BEFORE=snapshot_root()
assert ROOT_BEFORE["statusEntries"]==19 and ROOT_BEFORE["statusSHA256"]=="3852ef91bbcba5f1bd20479010c7911185a6e10cac5f31082696dc3c819e79b3"
SOURCE_BEFORE=source_snapshot();CACHE_BEFORE=repo_snapshot(CACHE,CACHE_REV)

KEEP={"manifest.json","source-git-bindings.json","dependency-git-bindings.json","supplemental-git-bindings.json",
 "verification-inputs.json","native-r1/source-before.json","native-r1/source-after.json",
 "native-r1/dependency-before.json","native-r1/dependency-after.json","native-r1/receipt.json",
 "native-r1/swift-test.log","native-r1/binary-manifest.json","native-r1/cache-reuse.json",
 "native-r1/managed-lease-closure.json","native-r1/managed-lease-finished.json",
 "native-r1/independent-readback-r1/receipt.json","controllers/controller-r1-dispatch.json",
 S["source"]["frozenManifest"],S["priorHeading"]["rootProofMember"],
 S["priorHeading"]["rootProofIndependentClosureMember"],S["priorHeading"]["historyBindings"],
 S["priorHeading"]["originalInputMap"],S["priorHeading"]["historicalTopicInputMap"]}
KEEP.update(S["finitePhases"]["transportFiles"])
for key in ["sourceR1","sourceR1IndependentClosure","controlStageR1","controlStageR1IndependentClosure","controlSupplementR2","controlSupplementR2IndependentClosure"]:
 KEEP.add(S["finitePhases"][key])
topicKeep={"manifest.json","verification-inputs.json","native-r4/receipt.json","native-r4/swift-test.log"}
topicChildren={}
for q in PRIOR_S["priorTopic"]:
 topicKeep.update([q["receiptMember"],q["closureMember"]])
 topicChildren[q["packetMember"]]={"label":q["label"],"packet":{**q["packet"],"manifestPath":q["manifestPath"],"manifestSHA256":q["manifestSHA256"],"regularMembers":q["regularMembers"],"indexedFiles":q["indexedFiles"]},"keep":{"manifest.json"},"children":{},"symlinks":{}}
topicNode={"label":"accepted-topic","packet":HS["priorTopic"]["packet"],"keep":topicKeep,"children":topicChildren,"symlinks":{}}
headingKeep={"manifest.json","verification-inputs.json","native-r1/receipt.json","native-r1/swift-test.log",
 HS["priorTopic"]["rootProofMember"],HS["priorTopic"]["originalInputMap"],HS["priorTopic"]["historyBindings"],
 HS["finitePhases"]["originalSourceRefusal"],HS["finitePhases"]["sourceR2"]}
headingKeep.update(HS["finitePhases"]["transportFiles"])
headingNode={"label":"accepted-heading","packet":{**S["priorHeading"]["packet"],"regularMembers":960},"keep":headingKeep,"children":{HS["priorTopic"]["packetMember"]:topicNode},"symlinks":{}}
fixtureLinks={x["member"]:x for x in C["metadataFixtureSymlinks"]}
assert len(fixtureLinks)==8 and all(x["mode"]==0o777 and x["literal"] in ("target","missing-target") and x["originalModePreserved"] for x in fixtureLinks.values())
outerNode={"label":"source-study","packet":{**D["packet"],"regularMembers":1148},"keep":KEEP,"children":{S["priorHeading"]["packetMember"]:headingNode},"symlinks":fixtureLinks}

def scan_archive(stream,node,depth=0):
 assert 0<=depth<=3
 cfg=node["packet"];root=cfg["manifestPath"].rsplit("/",1)[0]+"/"
 rows={};kept={};children={};regularCount=0;symlinkCount=0
 with tarfile.open(fileobj=stream,mode="r|gz") as archive:
  for member in archive:
   budget();assert member.name.startswith(root),(member.name,member.type)
   name=member.name[len(root):];safe_rel(name);assert name not in rows
   if member.issym():
    assert depth==0 and name in node["symlinks"] and member.size==0,(name,member.type,member.size)
    expected=node["symlinks"][name];literal=member.linkname.encode()
    assert member.linkname==expected["literal"] and member.mode==expected["mode"]==0o777
    assert h(literal)==expected["sha256"]
    rows[name]={"size":len(literal),"sha256":h(literal),"gitBlob":blob(literal),"mode":member.mode,"symlink":member.linkname}
    symlinkCount+=1;continue
   assert member.isfile() and name not in node["symlinks"],(name,member.type)
   regularCount+=1
   with archive.extractfile(member) as file:
    reader=CountingReader(file,member.size)
    if name in node["children"]:
     child=node["children"][name]
     value=scan_archive(reader,child,depth+1)
     while reader.read(1048576):pass
     assert reader.count==child["packet"]["bytes"] and reader.digest.hexdigest()==child["packet"]["sha256"]
     children[child["label"]]=value
    else:
     keep=name in node["keep"]
     if keep:assert member.size<=8*1024**2,(name,member.size)
     chunks=[]
     while True:
      chunk=reader.read(1048576)
      if not chunk:break
      if keep:chunks.append(chunk)
     if keep:kept[name]=b"".join(chunks)
    assert reader.count==member.size
    rows[name]={"size":member.size,"sha256":reader.digest.hexdigest(),"gitBlob":reader.git.hexdigest(),"mode":member.mode}
 assert regularCount==cfg["regularMembers"] and symlinkCount==len(node["symlinks"]),(node["label"],regularCount,symlinkCount)
 assert len(rows)==cfg["regularMembers"]+len(node["symlinks"])
 assert h(kept["manifest.json"])==cfg["manifestSHA256"]
 manifest=read_json_bytes(kept["manifest.json"],8*1024**2)
 assert manifest["schema"]=="pinkha-evidence-files/1"
 assert len(manifest["files"])==cfg["indexedFiles"] and set(manifest["files"])==set(rows)-{"manifest.json"}
 for name,value in manifest["files"].items():
  expectedKeys={"size","sha256","mode","symlink"} if name in node["symlinks"] else {"size","sha256","mode"}
  assert set(value)==expectedKeys,(name,value)
  assert {k:rows[name][k] for k in value}==value,name
 assert set(children)=={x["label"] for x in node["children"].values()}
 return {"label":node["label"],"rows":rows,"kept":kept,"children":children,
         "members":len(rows),"regularMembers":regularCount,"symlinkMembers":symlinkCount,
         "totalMembers":len(rows)+sum(x["totalMembers"] for x in children.values())}

packet=D["packet"];packetPath=regular(packet["path"],packet["sha256"]);packetBefore=packetPath.stat()
assert packetBefore.st_size==packet["bytes"]==79987169
with packetPath.open("rb") as file:tree=scan_archive(file,outerNode)
rows=tree["rows"];kept=tree["kept"];heading=tree["children"]["accepted-heading"];topic=heading["children"]["accepted-topic"]
assert tree["members"]==1156 and tree["regularMembers"]==1148 and tree["symlinkMembers"]==8 and tree["totalMembers"]==4778
assert heading["members"]==960 and heading["totalMembers"]==3622 and topic["totalMembers"]==2662
def decode(name):return read_json_bytes(kept[name],8*1024**2)
assert kept["verification-inputs.json"]==publicFiles[DOCS+"root-verification-inputs.json"]
source=decode("native-r1/source-before.json");dep=decode("native-r1/dependency-before.json")
assert len(source)==295 and source==decode("native-r1/source-after.json")
assert len(dep)==417 and dep==decode("native-r1/dependency-after.json")
frozen=decode(S["source"]["frozenManifest"])
assert h(kept[S["source"]["frozenManifest"]])==S["source"]["freezeSHA256"]
assert frozen["source"]==NATIVE and frozen["sourceManifest"]==source and frozen["sourceCount"]==295
sourceIndex=decode("source-git-bindings.json");depIndex=decode("dependency-git-bindings.json");extraIndex=decode("supplemental-git-bindings.json")
assert sourceIndex==frozen["sourceGitBindings"] and set(sourceIndex)==set(source) and set(depIndex)==set(dep)
assert extraIndex==frozen["originalContracts"]==B["originalContracts"] and len(extraIndex)==6

def bind_literals(index,prefix,revision,where,actual,live):
 nodes=git_nodes(revision,where,list(index));assert set(nodes)==set(index)
 for name,value in index.items():
  item=rows[prefix+name]
  assert nodes[name]=={"gitMode":value["gitMode"],"gitBlob":value["gitBlob"]}
  assert value["gitMode"] in ("100644","100755")
  assert item["gitBlob"]==value["gitBlob"] and item["sha256"]==value["literalSHA256"] and item["size"]==value["literalBytes"],name
  assert item["mode"]==value["filesystemMode"]
  assert (item["mode"]&0o111)==(int(value["gitMode"],8)&0o111)
  assert actual[name]=={"sha256":value["literalSHA256"],"size":value["literalBytes"]}
  p=regular(live/safe_rel(name),item["sha256"]);st=p.stat()
  assert st.st_size==item["size"] and stat.S_IMODE(st.st_mode)==item["mode"],name

bind_literals(sourceIndex,"source/",NATIVE,REPO,source,REPO)
bind_literals(depIndex,"dependency/",CACHE_REV,CACHE,dep,CACHE)
for rev in sorted({x["ref"] for x in extraIndex.values()}):
 subset={n:v for n,v in extraIndex.items() if v["ref"]==rev}
 nodes=git_nodes(rev,REPO,list(subset));assert set(nodes)==set(subset)
 for name,value in subset.items():
  item=rows["original-contracts/"+name]
  assert nodes[name]["gitBlob"]==item["gitBlob"]==value["gitBlob"]
  assert item["sha256"]==value["sha256"] and item["size"]==value["bytes"]
  assert (item["mode"]&0o111)==(int(nodes[name]["gitMode"],8)&0o111)
  p=regular(value["path"],item["sha256"]);assert p.stat().st_size==item["size"] and stat.S_IMODE(p.stat().st_mode)==item["mode"]
for name,value in B["scopedPaths"].items():assert sourceIndex[name]==value["git"] and source[name]==value["manifest"]

raw=decode("native-r1/receipt.json")
for key in ["nativeAcceptance","nativeDispatched","inputsUnchanged","dependencyUnchanged","configurationUnchanged","nativeProcessClosureVerified","oldSourcePointersUnchanged","priorHeadingPointersUnchanged","original417DependencyBytesVerified"]:
 assert raw[key] is True,key
assert raw["source"]==NATIVE and raw["sourceCount"]==295 and raw["dependencyCount"]==417
assert raw["dependencyHead"]["code"]==0 and raw["dependencyHead"]["stdout"].strip()==CACHE_REV
assert raw["exitCode"]==0 and not raw.get("timeout") and not raw["ownNativeAfter"]
assert raw["ended"]==D["nativeEnded"] and raw["runnerSHA256"]==D["nativeRunner"]["sha256"]=="8cf9eb12ef11348c9ec57a39cb67d3be4803d8c5778e6f6a5ab19d50d8bdd262"
bindings={"receipt":D["nativeReceipt"],"log":D["nativeLog"],"binaryManifest":D["nativeBinaryManifest"],"managedClosure":D["nativeManagedClosure"],"managedLease":D["nativeManagedLease"]}
for key,rel in [("receipt","native-r1/receipt.json"),("log","native-r1/swift-test.log"),("binaryManifest","native-r1/binary-manifest.json"),("managedClosure","native-r1/managed-lease-closure.json"),("managedLease","native-r1/managed-lease-finished.json")]:
 value=bindings[key];assert rows[rel]["size"]==value["bytes"] and rows[rel]["sha256"]==value["sha256"]
 assert regular(value["path"],value["sha256"]).stat().st_size==value["bytes"]
methods=S["native"]["expectedMethods"]
assert len(methods)==len(set(methods))==10 and raw["expectedMethods"]==raw["startedMethods"]==raw["passedMethods"]==D["nativeMethods"]==methods
log=kept["native-r1/swift-test.log"].decode()
starts=re.findall(r"Test Case '-\[PinkhaKitTests\.PinkhaResearchSourceStudyTests (test\w+)\]' started\.",log)
passes=re.findall(r"Test Case '-\[PinkhaKitTests\.PinkhaResearchSourceStudyTests (test\w+)\]' passed \(",log)
assert starts==passes==methods
assert "Executed 10 tests, with 0 failures (0 unexpected) in 0.704" in log and " failed " not in log and " skipped " not in log
binary=decode("native-r1/binary-manifest.json")
assert len(binary)==raw["binary"]["members"]==raw["binary"]["regularCount"]==38
assert raw["binary"]["manifestSHA256"]==D["nativeBinaryManifest"]["sha256"]
for name,value in binary.items():assert {k:rows["native-r1/PinkhaKitTests.xctest/"+name][k] for k in value}==value
for live in [P(raw["binary"]["original"]),P(raw["binary"]["sealed"])]:
 actual={}
 for p in live.rglob("*"):
  budget();st=p.lstat();assert not stat.S_ISLNK(st.st_mode) and (stat.S_ISREG(st.st_mode) or stat.S_ISDIR(st.st_mode))
  if stat.S_ISREG(st.st_mode):actual[p.relative_to(live).as_posix()]={"size":st.st_size,"sha256":fs(p),"mode":stat.S_IMODE(st.st_mode)}
 assert actual==binary,str(live)
grammar=raw["appGrammar"];assert len(grammar)==3 and grammar==S["native"]["AppGrammar"]
assert [{k:x[k] for k in ("path","exitCode","closureVerified")} for x in grammar]==D["appGrammar"]
assert len(raw["ownedLaunches"])==4
for item,launch in zip(grammar,raw["ownedLaunches"][:3]):
 assert item["exitCode"]==0 and item["closureVerified"] and item["sha256"]==source[item["path"]]["sha256"]
 assert launch["pid"]==item["pid"] and launch["pgid"]==item["pid"]
 assert launch["originalCommand"]==["/usr/bin/xcrun","swiftc","-frontend","-parse",str(REPO/item["path"])]
 assert all(x["closed"] and x["result"]=="ESRCH" for x in item["checks"]) and not item["group"]["pids"]
nativeLaunch=raw["ownedLaunches"][3]
assert nativeLaunch["pid"]==raw["pid"] and nativeLaunch["originalCommand"]==raw["command"]
assert raw["command"][-2:]==["--filter","PinkhaResearchSourceStudyTests"] and raw["command"][raw["command"].index("--jobs")+1]=="1"
managed=decode("native-r1/managed-lease-closure.json")
assert managed==raw["managedLeaseClosure"] and managed["verified"] and len(managed["children"])==4
assert {x["pid"] for x in managed["children"]}=={x["pid"] for x in raw["ownedLaunches"]}
for child in managed["children"]:
 assert child["verified"] and child["waitedCode"]==0 and not child["group"]["pids"] and not child["futureSignalAuthority"] and not child["reacquiresSignalAuthority"]
 assert all(x["closed"] and x["result"]=="ESRCH" for x in child["checks"])
closure=decode("native-r1/independent-readback-r1/receipt.json")
assert closure["schema"]=="pinkha-source-study-independent-readback/1" and closure["source"]==NATIVE
assert closure["sourceCount"]==295 and closure["dependencyCount"]==417 and closure["sealedAndLiveBinaryFiles"]==38
assert closure["finitePhaseClosed"] and closure["historicalAllFourChildrenVerified"]==managed and closure["nativeMethods"]==methods
assert closure["appGrammar"]==D["appGrammar"] and closure["oldPointerGuardCount"]==8 and closure["managedLeaseFinished"]==D["nativeManagedLeaseFinished"]
assert rows["native-r1/independent-readback-r1/receipt.json"]["sha256"]==D["nativeIndependentClosure"]["sha256"]
assert h(kept["controllers/controller-r1-dispatch.json"])==closure["controllerDispatch"]["sha256"]
current=[]
assert len(closure["currentNumericObservations"])==5
for row in closure["currentNumericObservations"]:
 assert row["pidState"]==row["groupState"]=="ESRCH" and not row["groupMembers"] and row["notSignalAuthority"]
 q=numeric_observation(row["numericPID"],row["declaredPGID"])
 assert q["pidProbe"]==q["groupProbe"]=="ESRCH" and not q["numericGroup"];current.append(q)
lease=decode("native-r1/managed-lease-finished.json")
assert lease["state"]=="finished" and lease["closure_state"]=="verified" and lease["finished"]==closure["managedLeaseFinished"]
assert lease["agent_id"]=="agent-30674a23edc04dc3b3771c6d255c64dd" and lease["conversation_id"]=="conv-255b921ab603498188a57fe1ea49dfdb"
assert regular(closure["managedLease"]["path"]).read_bytes()==kept["native-r1/managed-lease-finished.json"]
locks=[]
for row in closure["locks"]:
 assert row["free"] and P(row["path"]).is_file()
 with open(row["path"],"r") as file:fcntl.flock(file,fcntl.LOCK_EX|fcntl.LOCK_NB)
 locks.append({"path":row["path"],"exclusiveProbe":"FREE"})
assert len(locks)==3
cacheReuse=decode("native-r1/cache-reuse.json")
assert cacheReuse["source"]==NATIVE
oldPointers={}
for item in S["oldPointers"]["groups"]:
 before=cacheReuse[item["beforeField"]];after=raw[item["afterReceiptField"]]
 assert before==after and len(after)==item["count"]==4 and raw[item["unchangedReceiptField"]] is True
 for path,value in after.items():
  assert path not in oldPointers;oldPointers[path]=value;p=P(path)
  if value is None:
   try:p.lstat()
   except FileNotFoundError:pass
   else:raise AssertionError(("expected true pointer absence",path))
  else:assert regular(p,value["sha256"]).stat().st_size==value["bytes"]
assert len(oldPointers)==S["oldPointers"]["count"]==8

headingProof=decode(S["priorHeading"]["rootProofMember"])
assert rows[S["priorHeading"]["rootProofMember"]]["sha256"]==S["priorHeading"]["rootProof"]["sha256"]=="a590ee82e46b7d866f13356fd81abb6f97f717d2f345dcdcf31ca4753e175c6a"
assert regular(S["priorHeading"]["rootProof"]["path"]).read_bytes()==kept[S["priorHeading"]["rootProofMember"]]
assert headingProof["status"]=="PASS_READ_ONLY_COMPONENT_CUSTODY" and headingProof["source"]=="13f560c0b66480eb959834557b87274ee84281a5"
assert headingProof["actualNativePassed"]==10 and headingProof["actualNativeFailed"]==0 and headingProof["allRegularEntriesIncludingNested"]==3622
assert headingProof["outerRows"]==heading["rows"] and set(headingProof["nestedPackets"])=={"accepted-topic"}
assert headingProof["nestedPackets"]["accepted-topic"]["rows"]==topic["rows"]
assert headingProof["nestedPackets"]["accepted-topic"]["totalMembers"]==2662
headingProofClosure=decode(S["priorHeading"]["rootProofIndependentClosureMember"])
assert rows[S["priorHeading"]["rootProofIndependentClosureMember"]]["sha256"]==S["priorHeading"]["rootProofIndependentClosure"]["sha256"]=="7f73e50c4a04a195d6a8600e3b937d5031b196cb4a40cb9c2e9891c28450980c"
assert regular(S["priorHeading"]["rootProofIndependentClosure"]["path"]).read_bytes()==kept[S["priorHeading"]["rootProofIndependentClosureMember"]]
assert headingProofClosure["schema"]=="pinkha-root-heading-complete-independent-closure/1" and headingProofClosure["status"]=="ACTUAL_ROOT_VERIFIER_CLOSED_AND_PROOF_EXACT"
assert headingProofClosure["allCurrentNumericIdentitiesAbsent"] and headingProofClosure["rootProofUnchanged"] and headingProofClosure["closedGitChildren"]==23
assert headingProofClosure["rootProof"]==S["priorHeading"]["rootProof"]
assert headingProofClosure["executedSourceSHA256"]=="a0432c0c46f28a0560106ef5626349f057136535bdc3e43892bf820999722cc7"
assert not headingProofClosure["nativeReplay"] and not headingProofClosure["cacheMutation"] and not headingProofClosure["sourceMutation"] and not headingProofClosure["nonzeroSignals"]
assert h(kept[S["priorHeading"]["originalInputMap"]])==h(headingInputRaw)
assert read_json_bytes(heading["kept"]["verification-inputs.json"])==HS
assert read_json_bytes(kept[S["priorHeading"]["historicalTopicInputMap"]])==PRIOR_S
priorProof=read_json_bytes(heading["kept"][HS["priorTopic"]["rootProofMember"]],8*1024**2)
assert heading["rows"][HS["priorTopic"]["rootProofMember"]]["sha256"]==HS["priorTopic"]["rootProof"]["sha256"]=="1673c17cd8f1c2e08ad62cbcc40131b09a5101a63e8d83a346a9392e3fde2e2a"
assert regular(HS["priorTopic"]["rootProof"]["path"]).read_bytes()==heading["kept"][HS["priorTopic"]["rootProofMember"]]
assert priorProof["status"]=="PASS_READ_ONLY_COMPONENT_CUSTODY" and priorProof["source"]=="c9fea61d2b88456051c58fc858280208ba6ccd18"
assert priorProof["actualNativePassed"]==10 and priorProof["actualNativeFailed"]==0 and priorProof["allRegularEntriesIncludingNested"]==2662
assert priorProof["outerRows"]==topic["rows"]
assert set(priorProof["nestedPackets"])==set(topic["children"])
for label,value in topic["children"].items():
 assert value["rows"]==priorProof["nestedPackets"][label]["rows"]
 assert value["rows"]==headingProof["nestedPackets"]["accepted-topic"]["children"][label]["rows"]
history={}
for item in PRIOR_S["priorTopic"]:
 rr=read_json_bytes(topic["kept"][item["receiptMember"]],8*1024**2)
 cc=read_json_bytes(topic["kept"][item["closureMember"]],8*1024**2)
 assert h(topic["kept"][item["receiptMember"]])==item["receipt"]["sha256"]
 assert h(topic["kept"][item["closureMember"]])==item["closure"]["sha256"]
 assert not rr.get("startedMethods") and not rr.get("passedMethods") and not rr["nativeAcceptance"]
 if item["label"]=="compile-r1":assert rr["exitCode"]==1 and rr["nativeDispatched"]
 else:assert "exitCode" not in rr and rr["noDispatch"] and not rr["nativeDispatched"] and not rr["admissionPassed"]
 history[item["label"]]={"outcome":item["outcome"],"receiptSHA256":item["receipt"]["sha256"],"closureSHA256":item["closure"]["sha256"],"members":topic["children"][item["label"]]["members"]}
assert len(priorProof["original959StageFiles"])==959
sourceRefusal=read_json_bytes(heading["kept"][HS["finitePhases"]["originalSourceRefusal"]],8*1024**2)
assert sourceRefusal["status"]=="NO_DISPATCH" and not sourceRefusal["sourcePrepared"] and not sourceRefusal["nativeDispatched"] and sourceRefusal["allOwnedChildrenClosed"]
headingPrepared=read_json_bytes(heading["kept"][HS["finitePhases"]["sourceR2"]],8*1024**2)
assert headingPrepared["sourcePrepared"] and headingPrepared["sourceCount"]==295 and headingPrepared["allOwnedChildrenClosed"] and not headingPrepared["nativeDispatched"]
headingTransportExpected={
 "gcp-provenance/native-r1-transport.json":("pinkha-heading-hierarchy-native-transport/1","728c0fe39ef6f1e319c04263eaedde12984ce2a3dfab4e09aea5d81206588def",10632,1690338,"transportClosure"),
 "gcp-provenance/native-r1-independent-read-transport.json":("pinkha-source-independent-read-transport/1","ff261b40b41512c03dc771a26d2f9f397f75f521642ce2011b783f367d3b7d6e",989,1691484,"closure"),
 "gcp-provenance/final-controller-stage-r1-transport.json":("pinkha-heading-hierarchy-control-stage-transport/1","5f97985e8ffa5b317e4c028cf56f8b5f542afdbf5199e8bf2ccdfe9e733f4fdb",2188,1689946,"transportClosure")}
assert set(HS["finitePhases"]["transportFiles"])==set(headingTransportExpected)
for rel in HS["finitePhases"]["transportFiles"]:
 tr=read_json_bytes(heading["kept"][rel]);schema,sha,size,pid,closureKey=headingTransportExpected[rel]
 assert heading["rows"][rel]["sha256"]==sha and heading["rows"][rel]["size"]==size
 assert tr["schema"]==schema and tr["pid"]==tr["pgid"]==pid and tr["exitCode"]==0 and tr["registeredBeforeUnmask"] is True
 closed=tr[closureKey]
 assert closed["pid"]==closed["pgid"]==pid and closed["exitCode"]==0
 assert closed["reaped"] is True and closed["pidState"]==closed["groupState"]=="ESRCH"
 if closureKey=="closure":assert tr["allOwnedTransportClosed"] is True and closed["signalAuthorityRetired"] is True
 else:assert tr["state"]=="closed" and closed["verified"] is True

sourcePrepared=decode(S["finitePhases"]["sourceR1"])
sourcePreparedClosure=decode(S["finitePhases"]["sourceR1IndependentClosure"])
assert h(kept[S["finitePhases"]["sourceR1"]])=="76dd2fdaee27e0246e6c91f1393e83d6f2dd1b5a0dd6eae45647b7749294088f"
assert h(kept[S["finitePhases"]["sourceR1IndependentClosure"]])=="a6e36fd8dfd4430d27d12ff327fbfe6fa3bdfd6d1b10ba04dfbcbb5313a6448e"
assert sourcePrepared["sourcePrepared"] and sourcePrepared["sourceCount"]==295 and sourcePrepared["allOwnedChildrenClosed"] and not sourcePrepared["nativeDispatched"]
assert sourcePreparedClosure["schema"]=="pinkha-source-study-full-package-independent-closure/1" and sourcePreparedClosure["source"]==NATIVE
assert sourcePreparedClosure["historicalAll23ChildrenClosed"] and sourcePreparedClosure["allCurrentNumericObservationsAbsent"] and sourcePreparedClosure["allSourceAndContractBytesReverified"]
assert sourcePreparedClosure["sourceInputs"]==295 and len(sourcePreparedClosure["historicalChildren"])==23 and sourcePreparedClosure["priorTopicPointerCount"]==4
assert not sourcePreparedClosure["nativeDispatched"] and not sourcePreparedClosure["grammarDispatched"] and not sourcePreparedClosure["cacheReadOrMutation"]
assert sourcePreparedClosure["sourceFreeze"]["sha256"]==S["source"]["freezeSHA256"]
for item in sourcePreparedClosure["historicalChildren"]:
 x=item["closure"];assert x["verified"] and x["reaped"] and x["signalAuthorityRetired"] and x["pidState"]==x["groupState"]=="ESRCH"
stageEvidence={}
for name,closureName,rawSHA,closeSHA,schema,fileCount in [
 ("controlStageR1","controlStageR1IndependentClosure","d6a0f7a978e7d2f5fd938ca78692bd886cf771a50c4f7c01af480d7e3ffe039c","91aaa1eec25e63b317b4f4ca4bbf39d59bd6bd97fabea43103e410cfc258328c","pinkha-source-study-native-control-stage-independent/1",14),
 ("controlSupplementR2","controlSupplementR2IndependentClosure","783976a676d91910fba8d26f30f8e267724bdf46af5197f246ff302bfb01a6c0","fbe76301fe8edcdfb1dbed7fc9a4b584ce766ff39386bc5d8978a2eb30467b14","pinkha-source-study-native-control-stage-independent/2",24)]:
 rr=decode(S["finitePhases"][name]);cc=decode(S["finitePhases"][closureName])
 assert h(kept[S["finitePhases"][name]])==rawSHA and h(kept[S["finitePhases"][closureName]])==closeSHA
 assert rr["sourcePrepared"] and rr["sourceCount"]==295 and rr["allOwnedChildrenClosed"] and not rr["nativeDispatched"]
 assert cc["schema"]==schema and cc["source"]==NATIVE and cc["sourceReceipt"]["sha256"]==rawSHA
 assert cc["status"]=="PASS" and cc["sourcePrepared"] and cc["allOwnedProcessesAbsent"] and cc["allStagedRegularFilesExact"]
 assert cc["sourceCheckBoundaries"]=={"allBytesTypesModesAndGitBlobsExact":True,"originalContractsCount":6,"priorHeadingPointers":4,"priorTopicPointers":4,"sourceCount":295}
 assert not cc["nativeDispatched"] and not cc["cacheReadOrMutation"] and len(cc["ownedIdentities"])==15 and len(cc["stagedFiles"])==fileCount
 for item in cc["ownedIdentities"]:assert item["pidState"]==item["groupState"]=="ESRCH" and item["pid"]==item["pgid"]
 for item in cc["stagedFiles"]:
  path=P(item["path"]);assert path.is_relative_to(BASE)
  rel="controllers/"+path.relative_to(BASE).as_posix()
  assert rows[rel]["size"]==item["bytes"] and rows[rel]["sha256"]==item["sha256"]
  assert regular(path,item["sha256"]).stat().st_size==item["bytes"]
 if fileCount==24:
  assert cc["all14PriorControlsPreserved"] and cc["all24RegularFilesExact"] and cc["exactControlNodes"]==25
  assert cc["priorStageClosureSHA256"]=="91aaa1eec25e63b317b4f4ca4bbf39d59bd6bd97fabea43103e410cfc258328c"
  assert cc["priorStageReceiptSHA256"]=="d6a0f7a978e7d2f5fd938ca78692bd886cf771a50c4f7c01af480d7e3ffe039c"
 stageEvidence[name]={"receiptSHA256":rawSHA,"closureSHA256":closeSHA,"stagedFiles":fileCount,"historicalOwnedIdentities":15}
for value in [D["nativeRunner"]["sha256"],D["nativeSpec"]["sha256"],S["source"]["freezeSHA256"]]:
 assert any(row["sha256"]==value for row in rows.values())
transportBindings={x["member"]:x for x in S["finitePhases"]["transportBindings"]}
assert len(transportBindings)==8 and set(S["finitePhases"]["transportFiles"])==set(transportBindings)
transportPID=SOURCE_TRANSPORT_PID
transportProof={}
for rel in S["finitePhases"]["transportFiles"]:
 tr=decode(rel);binding=transportBindings[rel]
 assert rows[rel]["sha256"]==binding["sha256"] and rows[rel]["size"]==binding["bytes"] and sorted(tr)==binding["topLevelKeys"]
 assert tr["schema"]==binding["schema"] and tr["pid"]==tr["pgid"]==transportPID[rel] and tr["exitCode"]==0 and tr["registeredBeforeUnmask"] is True
 if binding["schema"]=="pinkha-source-independent-read-transport/1":
  closed=tr["closure"];assert tr["allOwnedTransportClosed"] is True and tr["native"] is False and closed["signalAuthorityRetired"] is True
 else:
  assert binding["schema"] in {"pinkha-source-study-source-freeze-transport/1","pinkha-source-study-control-stage-transport/1","pinkha-source-study-control-stage-transport/2","pinkha-source-study-native-transport/1"}
  closed=tr["transportClosure"];assert tr["state"]=="closed" and closed["verified"] is True
  if binding["schema"]!="pinkha-source-study-native-transport/1":
   assert tr["remoteSummary"]==binding["actualRemoteSummary"] and tr["remoteSummary"]["sourcePrepared"] and tr["remoteSummary"]["allOwnedChildrenClosed"] and not tr["remoteSummary"]["nativeDispatched"]
 assert closed["pid"]==closed["pgid"]==tr["pid"] and closed["exitCode"]==0 and closed["reaped"] is True and closed["pidState"]==closed["groupState"]=="ESRCH"
 transportProof[rel]={"schema":tr["schema"],"sha256":binding["sha256"],"closedPID":tr["pid"]}
assert len(EXTERNAL_TRANSPORTS)==2
for label,key,schema,pid in [
 ("sealer","sealerTransport","pinkha-source-study-success-seal-transport/1",1758617),
 ("observer","observerTransport","pinkha-source-independent-read-transport/1",1759546)]:
 value=EXTERNAL_TRANSPORTS[label];rawTransport=base64.b64decode(value["base64"],validate=True)
 assert len(rawTransport)==D[key]["bytes"]==value["bytes"] and h(rawTransport)==D[key]["sha256"]==value["sha256"]
 tr=read_json_bytes(rawTransport);assert tr["schema"]==schema and tr["pid"]==tr["pgid"]==pid and tr["exitCode"]==0
 if label=="sealer":
  x=tr["transportClosure"];assert tr["state"]=="closed" and x["verified"] and tr["remoteSummary"]["packet"]==D["packet"]
  assert tr["remoteSummary"]["receiptSHA256"]==C["sealerReceipt"]["sha256"] and tr["remoteSummary"]["allOwnedChildrenClosed"] and not tr["remoteSummary"]["nativeDispatched"] and not tr["remoteSummary"]["cacheMutated"]
 else:
  x=tr["closure"];assert tr["allOwnedTransportClosed"] and x["signalAuthorityRetired"] and tr["remoteResult"]["sha256"]==D["independentCustodyClosure"]["sha256"] and tr["native"] is False
 assert x["pid"]==x["pgid"]==pid and x["exitCode"]==0 and x["reaped"] and x["pidState"]==x["groupState"]=="ESRCH"

assert GCP_INPUTS["schema"]=="pinkha-frozen-gcp-provenance/1" and GCP_INPUTS["count"]==len(GCP_INPUTS["files"])==291
assert sum(x["bytes"] for x in GCP_INPUTS["files"])==GCP_INPUTS["bytes"]==12321981
assert sum(x["kind"]=="file" for x in GCP_INPUTS["files"])==283 and sum(x["kind"]=="symlink" for x in GCP_INPUTS["files"])==8
gcpMembers={"gcp-provenance/"+x["name"] for x in GCP_INPUTS["files"]}
assert len(gcpMembers)==291 and {name for name in rows if name.startswith("gcp-provenance/")}==gcpMembers
metadataRoot=P(C["manifest"]["path"]).parent
for item in GCP_INPUTS["files"]:
 name="gcp-provenance/"+item["name"];value=rows[name];p=metadataRoot/safe_rel(name);st=p.lstat()
 assert value["size"]==item["bytes"] and value["sha256"]==item["sha256"] and value["mode"]==item["mode"]==stat.S_IMODE(st.st_mode)
 if item["kind"]=="symlink":
  assert name in fixtureLinks and stat.S_ISLNK(st.st_mode) and os.readlink(p)==value["symlink"]==fixtureLinks[name]["literal"]
  assert item["mode"]==0o777
 else:
  assert item["kind"]=="file" and "symlink" not in value and stat.S_ISREG(st.st_mode) and not p.is_symlink()
  assert p.stat().st_size==value["size"] and fs(p)==value["sha256"]

sealer=bound_json(C["sealerReceipt"]["path"],C["sealerReceipt"]["sha256"])
assert sealer["status"]=="SEALED" and sealer["allOwnedChildrenClosed"] and sealer["source"]==NATIVE
assert sealer["packet"]==packet and sealer["allOriginalInputsUnchanged"] and sealer["allMembersReadBack"] and sealer["allSourceAndDependencyReverified"]
assert C["sealerFinitePhaseClosed"] and C["allCurrentNumericObservationsAbsent"] and not C["sourceAndCacheMutated"]
assert C["custodyLeaseState"]=="finished" and C["custodyLeaseClosureState"]=="verified" and C["custodyAllocatedBytes"]==100225024<C["custodyBudgetBytes"]==209715200
custodyLease=bound_json(C["custodyLease"]["path"],C["custodyLease"]["sha256"])
assert custodyLease["state"]=="finished" and custodyLease["closure_state"]=="verified" and custodyLease["finished"]==C["custodyLeaseFinished"]
assert custodyLease["agent_id"]=="agent-30674a23edc04dc3b3771c6d255c64dd" and custodyLease["conversation_id"]=="conv-255b921ab603498188a57fe1ea49dfdb"
assemblyCurrent=[]
for row in C["currentNumericObservations"]:
 assert row["pidState"]==row["groupState"]=="ESRCH" and not row["groupMembers"]
 pid=row.get("numericPID",row.get("pid"));pgid=row.get("declaredPGID",row.get("pgid",pid))
 q=numeric_observation(pid,pgid)
 assert q["pidProbe"]==q["groupProbe"]=="ESRCH" and not q["numericGroup"];assemblyCurrent.append(q)
assert len(C["historicalSealerChildren"])==7
for row in C["historicalSealerChildren"]:
 value=row["closure"];assert value["reaped"] and value["signalAuthorityRetired"] and value["verified"] and value["pidState"]==value["groupState"]=="ESRCH"
for item in [C["manifest"],C["verificationInputsFile"],C["custodyFile"]]:
 assert regular(item["path"],item["sha256"]).stat().st_size==item["bytes"]
assert regular(BASE/"success-seal-r1-independent-closure.json").read_bytes()==publicFiles[DOCS+"independent-custody-closure.json"]
sourceAfter=source_snapshot();cacheAfter=repo_snapshot(CACHE,CACHE_REV)
assert sourceAfter==SOURCE_BEFORE and cacheAfter==CACHE_BEFORE
rootAfter=snapshot_root();assert rootAfter==ROOT_BEFORE
packetAfter=packetPath.stat()
assert (packetBefore.st_dev,packetBefore.st_ino,packetBefore.st_size,packetBefore.st_mtime_ns)==(packetAfter.st_dev,packetAfter.st_ino,packetAfter.st_size,packetAfter.st_mtime_ns)
budget();assert not ACTIVE and all(x["retired"] and x["wait4ReapedExactOwnPID"] and not x["groupObservationAfterRetirement"] for x in RETIRED.values())
def public_tree(value):
 return {"label":value["label"],"rows":value["rows"],"members":value["members"],"totalMembers":value["totalMembers"],"children":{k:public_tree(v) for k,v in value["children"].items()}}
proof={"schema":"pinkha-root-source-study-complete-verification/1","status":"PASS_READ_ONLY_COMPONENT_CUSTODY",
 "at":datetime.datetime.now(datetime.timezone.utc).isoformat(),"conversation":"conv-255b921ab603498188a57fe1ea49dfdb","agent":"agent-47d24eb4e77347f6a89ad79ed46edd17",
 "source":NATIVE,"publicLeaf":LEAF,"publicRecords":publicRows,"nativeToLeafDocsOnly":True,"packet":packet,"allEntriesIncludingNested":tree["totalMembers"],"allRegularEntriesIncludingNested":tree["totalMembers"]-8,"literalSymlinkEntries":8,
 "outerRows":rows,"nestedPackets":{"accepted-heading":public_tree(heading)},"sourceGitBindings":295,"originalKitGitBindings":417,"originalContractGitBindings":6,
 "actualNativeMethods":methods,"actualNativePassed":10,"actualNativeFailed":0,"actualAppGrammarOnly":D["appGrammar"],"binaryFiles":38,"rawBindings":bindings,
 "currentActualNativeAndControllerObservations":current,"finishedLease":lease,"locks":locks,"oldPointerGuards":oldPointers,
 "originalTopicCompleteProofSHA256":HS["priorTopic"]["rootProof"]["sha256"],"originalHeadingCompleteProofSHA256":S["priorHeading"]["rootProof"]["sha256"],"preservedOriginalTopicOutcomes":history,"preservedOriginal959StageEvidence":True,
 "priorHeadingSourceR1NoDispatchPreserved":True,"studySourceR1All295Preserved":True,"studyControls":stageEvidence,"studyTransports":transportProof,"frozenGCPRegularFiles":283,"frozenGCPLiteralLinks":C["metadataFixtureSymlinks"],"assemblyCurrentChildren":assemblyCurrent,"sealerProof":C,
 "rootBefore":ROOT_BEFORE,"rootAfter":rootAfter,"sourceBefore":SOURCE_BEFORE,"sourceAfter":sourceAfter,"cacheBefore":CACHE_BEFORE,"cacheAfter":cacheAfter,
 "nativeReplay":False,"fetchCheckoutMerge":False,"cacheMutation":False,"fullAppTypecheckRuntimeDevice":"NOT_RUN","ownGitRetired":RETIRED,"ownGitActive":[],
 "kernelSelfMaximumRSS":resource.getrusage(resource.RUSAGE_SELF).ru_maxrss,"maximumIndividualGitKernelRSS":CHILD_MAX_RSS,
 "sampledOwnedGitGroupRSSPeak":CHILD_SAMPLE_PEAK,"memoryBoundBytes":LIMIT,"totalDeadlineSeconds":300,"seconds":time.monotonic()-START}
with OUT.open("x") as file:json.dump(proof,file,ensure_ascii=False,indent=2,sort_keys=True);file.write("\n")
signal.setitimer(signal.ITIMER_REAL,0)
print(json.dumps({"status":proof["status"],"path":str(OUT),"bytes":OUT.stat().st_size,"sha256":fs(OUT),"actualMethods":10,"grammarOnly":3,"archiveMembers":tree["totalMembers"],"retiredGitChildren":len(RETIRED),"nativeReplay":False}))
