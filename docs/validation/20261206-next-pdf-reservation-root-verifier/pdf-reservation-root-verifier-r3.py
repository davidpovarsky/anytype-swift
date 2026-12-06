#!/usr/bin/env python3
"""Root-owned, create-only reservation9 verifier. SOURCE ONLY until Root executes it.

Derived from reviewed styled verifier 862687ec and the original bounded postflight
reader 8de0786b. No exporter, compiler, test, fetch, checkout or cache mutation.
"""
import base64, collections, ctypes, datetime, errno, fcntl, gc, hashlib, io, json
import math, os, pathlib, re, resource, selectors, signal, socket, stat, subprocess
import sys, tarfile, time, zlib
P=pathlib.Path
ROOT_HEAD="e8b7064b0aae93d424066bf3faa4a3189f60a906"
NATIVE="2970b83ad9b8359d13eeb7a0c44b9fecfca8af95"
LEAF="ee6afcfaef00928f88735562aa36bfa77418510f"
INPUT_SHA="39c2199d409d49bec2cc48f72c05a54f8a78dfafc77c2a054236944c906ecb89"
BASE=P("/Users/m1/builds/pinkha-next-pdf-footnote-reservation-255b921a")
ROOT=P("/Users/m1/builds/pinkha-next-255b921a/color-cohort")
REPO=BASE/"candidate"
KIT=P("/Users/m1/builds/pinkha-next-pdf-bounded-paragraph-255b921a/original-package-cache/checkouts/TorahInspectorKit")
OUT=BASE/"coordination/root-complete-verification-r1.json"
INPUT=P(sys.argv[1]) if len(sys.argv)==2 else BASE/"coordination/root-complete-verification-inputs-r1.json"
assert len(sys.argv) in (1,2)
assert socket.gethostname()=="109bcd84-6a7a-475f-9c53-0cf427912d04" and os.getuid()==os.geteuid()==501
assert sys.platform=="darwin"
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
assert not OUT.exists() and not OUT.is_symlink()
assert INPUT.stat().st_size==95539 and fs(INPUT)==INPUT_SHA
S=json.loads(INPUT.read_bytes())
assert S["publicDocs"]["leaf"]==LEAF and S["publicDocs"]["nativeSource"]==NATIVE
assert S["nativeReplayAllowed"] is False and S["rootVerifierExecutedByWorker"] is False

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
ROOT_BEFORE=snapshot_root()
assert ROOT_BEFORE["statusSHA256"]=="3852ef91bbcba5f1bd20479010c7911185a6e10cac5f31082696dc3c819e79b3" and ROOT_BEFORE["statusEntries"]==19
assert git("rev-parse","HEAD").decode().strip()==LEAF
changed=git("diff","--name-only",NATIVE,LEAF).decode().splitlines()
assert changed and all(n.startswith(S["publicDocs"]["allowedChangedPrefix"]) for n in changed)
def bind(items,prefix,revision,records,where=REPO):
 names=list(items);assert len(names)==len(set(names))
 output=git("cat-file","--batch-check=%(objectname) %(objecttype)",where=where,
  data="".join(revision+":"+n+"\n" for n in names).encode()).decode().splitlines()
 assert len(output)==len(names)
 for n,line in zip(names,output):
  v=items[n];a=records[prefix+n]
  assert line==a["gitBlob"]+" blob",(revision,n)
  assert a["sha256"]==(v["sha256"] if isinstance(v,dict) else v)
  if isinstance(v,dict):
   assert a["bytes"]==v["bytes"]
   if "gitBlob" in v:assert a["gitBlob"]==v["gitBlob"]
def scan(path,prefix,retained):
 rows={};kept={}
 with tarfile.open(path,"r|gz") as t:
  for m in t:
   budget();assert m.isfile() and m.name.startswith(prefix),m.name
   name=m.name[len(prefix):];safe_rel(name);assert name not in rows
   keep=name in retained
   if keep:assert m.size<=2*1024**2,(name,"explicit metadata retention cap")
   dig=hashlib.sha256();oid=hashlib.sha1(("blob "+str(m.size)+"\0").encode());parts=[]
   with t.extractfile(m) as f:
    for b in iter(lambda:f.read(1024*1024),b""):
     dig.update(b);oid.update(b)
     if keep:parts.append(b)
     budget()
   rows[name]={"bytes":m.size,"sha256":dig.hexdigest(),"gitBlob":oid.hexdigest(),"mode":m.mode}
   if keep:kept[name]=b"".join(parts)
 assert retained<=set(rows),retained-set(rows)
 return rows,kept
def manifest_check(rows,kept,packet,schema):
 assert len(rows)==packet["regularMembers"]
 raw=kept["manifest.json"];assert h(raw)==packet["manifestSHA256"]
 m=json.loads(raw);assert m["schema"]==schema
 assert set(m["files"])==set(rows)-{"manifest.json"} and len(m["files"])==packet["indexedMembers"]
 for n,v in m["files"].items():
  assert set(v)<={"bytes","sha256","mode"}
  for key,value in v.items():assert rows[n][key]==value,(n,key)
 return m


# Every outer member and each nested archive member is hashed; retention is a
# whitelist, so unrelated large preclaim JSON never enters memory.
outer=S["completePacket"];outer_path=P(outer["packet"])
assert outer_path.parent==BASE/"delivery" and outer_path.stat().st_size==outer["bytes"]==72447265
assert fs(outer_path)==outer["sha256"]=="d5eb455d3e6b7a38b4175f0e004330f68f3f1d00ad3faccfda61dbcba205be0c"
outer_prefix=outer["manifestMember"].removesuffix("manifest.json")
outer_keep={"manifest.json","metadata/complete-current-custody.json","metadata/complete-worker-qualification.json",
 "metadata/candidate-r3-original-source-inverse.json","metadata/candidate-r3-actual-quantitative-comparison.json",
 "metadata/postflight-reader-r3-inputs.json","metadata/complete-packet-map.json"}
outer_rows,outer_kept=scan(outer_path,outer_prefix,outer_keep)
manifest_check(outer_rows,outer_kept,outer,"pinkha-note-reservation-complete-packet/1")
assert len(outer_rows)==40 and outer["nestedRegularMembers"]==3301
phases={};phase_summaries={};all_source_maps={}
for phase,entry in S["nested"].items():
 budget();packet=entry["seal"];path=P(packet["packet"]);prefix=entry["prefix"]
 assert path.parent==BASE/"delivery" and path.stat().st_size==packet["bytes"] and fs(path)==packet["sha256"]
 outer_member=entry["outerMember"].removeprefix(outer_prefix)
 assert outer_rows[outer_member]["sha256"]==packet["sha256"] and outer_rows[outer_member]["bytes"]==packet["bytes"]
 blocked=phase=="candidate-r2-no-dispatch"
 keep={"manifest.json","reconciliation.json","spec.json","controller.stdout","admission.json","previous-executed-binary-manifest.json"} if blocked else {
 "manifest.json","native/result-controller.json","native/native-test.log","native/inputs-before.json","native/inputs-after.json",
 "native/dependency-before.json","native/dependency-after.json","native/additional-inputs-before.json","native/additional-inputs-after.json",
 "metadata/executed-spec.json","metadata/finished-native-lease.json","metadata/"+phase+"-native-reconciliation.json"}
 if phase in ("baseline-r1","candidate-r3"):keep.add("native/binary-manifest.json")
 if phase=="candidate-r1":keep.add("native/compile-only-products-manifest.json")
 rows,kept=scan(path,prefix,keep)
 manifest_check(rows,kept,packet,entry["manifestSchema"])
 expected=S["expectedPhases"][phase]
 if blocked:
  reconciliation=json.loads(kept["reconciliation.json"]);spec=json.loads(kept["spec.json"])
  admission=json.loads(kept["admission.json"]);raw=json.loads(kept["controller.stdout"])
  assert reconciliation["outcome"]=="NO_DISPATCH" and reconciliation["methodsExecuted"]==0
  assert reconciliation["nativeLeaseNeverCreated"] and reconciliation["noNativeReceiptManufactured"]
  assert not reconciliation["nativeStarted"] and not reconciliation["compilerStarted"]
  assert raw["outcome"]==admission["outcome"]=="NO_DISPATCH"
  assert raw["controllerExit"]==admission["controllerExit"]==2
  assert admission["diskFree"]<admission["diskBudget"]
  assert not any("result-controller.json" in n or "native-test.log" in n for n in rows)
  assert h(kept["controller.stdout"])==reconciliation["originalStdoutSHA256"]
  assert h(kept["admission.json"])==reconciliation["originalAdmissionSHA256"]
  before=reconciliation["sourceInputs"];deps=reconciliation["dependencyInputs"]
  assert len(before)==284 and len(deps)==417
  bind(before,"current-source-inputs/",entry["sourceGit"],rows)
  bind(deps,"current-dependency-inputs/",S["kit"]["revision"],rows,KIT)
  assert len(reconciliation["additionalOriginalInputs"])==34
  assert reconciliation["lastExecutedBinaryMembers"]==38 and reconciliation["lastExecutedBinaryLiveAndSealedEqual"]
  assert h(kept["previous-executed-binary-manifest.json"])==reconciliation["lastExecutedBinaryManifestSHA256"]
  phase_summaries[phase]={"source":entry["sourceGit"],"outcome":"NO_DISPATCH","methods":0,"members":len(rows),"sourceGitBindings":284,"kitGitBindings":417}
  phases[phase]={"rows":rows,"kept":kept,"raw":None,"spec":spec,"reconciliation":reconciliation}
  all_source_maps[phase]=before
  continue
 before=json.loads(kept["native/inputs-before.json"]);after=json.loads(kept["native/inputs-after.json"])
 deps=json.loads(kept["native/dependency-before.json"]);deps_after=json.loads(kept["native/dependency-after.json"])
 assert before==after and deps==deps_after and len(before)==284 and len(deps)==417
 bind(before,"native/source-inputs/",entry["sourceGit"],rows)
 bind(deps,"native/dependency-inputs/TorahInspectorKit/",S["kit"]["revision"],rows,KIT)
 original=json.loads(kept["native/additional-inputs-before.json"])
 assert original==json.loads(kept["native/additional-inputs-after.json"]) and len(original)==expected["additionalInputs"]
 bind(original,"native/additional-source-inputs/",entry["sourceGit"],rows)
 if original:assert original==S["originalOracle"]["files"] and sum(x["bytes"] for x in original.values())==107626084
 raw=json.loads(kept["native/result-controller.json"]);log=kept["native/native-test.log"].decode()
 spec=json.loads(kept["metadata/executed-spec.json"])
 reconciliation=json.loads(kept["metadata/"+phase+"-native-reconciliation.json"])
 assert raw["source"]==spec["source"]==entry["sourceGit"] and raw["resolveExit"]==0 and raw["testExit"]==expected["nativeExit"]
 for key in ("inputsStable","dependencyStable","additionalInputsStable","ownedClosureVerified"):assert raw[key]
 assert raw["inputCount"]==284 and raw["dependencyCount"]==417 and not raw["gitStatusAfter"]
 assert raw["writerSHA256"]==spec["writerSHA256"]==before["Modules/PinkhaKit/Sources/PinkhaKit/Authoring/Export/PinkhaPDFExport.swift"]["sha256"]
 assert raw["fixtureSHA256"]==spec["fixtureSHA256"]==before["Modules/PinkhaKit/Tests/PinkhaKitTests/PinkhaPDFFootnoteReservationTests.swift"]["sha256"]
 assert raw["controllerSHA256"]==rows["metadata/native-controller.py"]["sha256"]
 cases=re.findall(r"Test Case '-\[(?:\w+\.)?(\w+) (test\w+)\]' (started|passed|failed)",log)
 by={tag:[(cls,method) for cls,method,state in cases if state==tag] for tag in ("started","passed","failed")}
 for tag in by:assert [n for _,n in by[tag]]==raw[tag+"Methods"]
 assert len(by["started"])==expected["methods"]
 triples=[list(map(int,x)) for x in re.findall(r"Executed (\d+) tests?, with (\d+) failures? \((\d+) unexpected\)",log)]
 assert triples==[[int(v) for v in x] for x in raw["nativeCaseSummaries"]]
 if phase=="candidate-r1":
  assert not cases and not triples and raw["nativeAcceptance"] is False and raw["binary"] is None
  assert "extraneous argument label" in log
 else:
  want=spec["methods"];assert len(set(want))==len(want)==expected["methods"]
  assert collections.Counter(raw["startedMethods"])==collections.Counter(want)
  assert set(cls for cls,_ in by["started"])<=set(spec["classes"])
  terminal="failed" if phase=="baseline-r1" else "passed";other="passed" if terminal=="failed" else "failed"
  assert collections.Counter(raw[terminal+"Methods"])==collections.Counter(want) and not raw[other+"Methods"]
  assert [expected["methods"],expected["assertionFailures"],0] in triples
  assert raw["nativeAcceptance"] is (phase=="candidate-r3")
  if phase=="candidate-r3":
   assert spec["methods"]==S["actualCandidateMethods"] and spec["classes"]==S["actualCandidateClasses"]
  bm=json.loads(kept["native/binary-manifest.json"]);assert len(bm)==38
  assert h(kept["native/binary-manifest.json"])==raw["binary"]["manifestSHA256"]
  for n,v in bm.items():
   a=rows["native/sealed-native-products/PinkhaKitTests.xctest/"+n]
   for k,val in v.items():assert a[k]==val
   roots=[P(raw["binary"]["sealed"])]+([P(raw["binary"]["original"])] if phase=="candidate-r3" else [])
   for directory in roots:
    f=directory/safe_rel(n);st=f.lstat()
    assert stat.S_ISREG(st.st_mode) and not f.is_symlink()
    assert st.st_size==v["bytes"] and stat.S_IMODE(st.st_mode)==v["mode"] and fs(f)==v["sha256"]
 assert reconciliation["source"]==raw["source"]
 assert h(kept["native/result-controller.json"])==reconciliation["resultSHA256"]
 assert h(kept["native/native-test.log"])==reconciliation["nativeLogSHA256"]
 assert h(kept["metadata/"+phase+"-native-reconciliation.json"])==packet["reconciliationSHA256"]
 assert reconciliation["sourceInputs"]==284 and reconciliation["dependencyInputs"]==417
 assert reconciliation["binaryMembers"]==(0 if phase=="candidate-r1" else 38)
 for p in raw["phases"]:
  assert p["wait4ReapedExactOwnPID"] and p["closure"]=={"group":"ESRCH","pid":"ESRCH"} and not p["finalGroup"]["pids"]
  assert p["stopReason"] is None and not p["sentSIGKILL"]
  assert rows["native/"+p["phase"]+".log"]["sha256"]==p["logSHA256"]
 lease=json.loads(kept["metadata/finished-native-lease.json"])
 assert lease["state"]=="finished" and lease["closure_state"]=="verified" and not lease.get("closure_pending")
 assert lease["agent_id"]=="agent-ebb7b5e133444fe2b05edab1e3730b6d"
 assert h(kept["metadata/finished-native-lease.json"])==reconciliation["leaseSHA256"]
 assert fs(reconciliation["leasePath"])==reconciliation["leaseSHA256"]
 for n,v in raw["artifactFiles"].items():
  a=rows["native/artifacts/"+n]
  for k,val in v.items():assert a[k]==val
 phase_summaries[phase]={"source":raw["source"],"members":len(rows),"sourceGitBindings":284,"kitGitBindings":417,
  "originalReferenceBindings":len(original),"actualMethods":by,"rawCaseSummaries":triples,
  "binaryMembers":0 if phase=="candidate-r1" else 38,"receiptSHA256":h(kept["native/result-controller.json"])}
 phases[phase]={"rows":rows,"kept":kept,"raw":raw,"spec":spec,"reconciliation":reconciliation}
 all_source_maps[phase]=before
assert sum(len(v["rows"]) for v in phases.values())==3301
assert sum(S["nested"][n]["seal"]["indexedMembers"] for n in phases)==3297
r1=phases["candidate-r1"];cm=json.loads(r1["kept"]["native/compile-only-products-manifest.json"])
cp=BASE/"candidate-r1/compile-only-products.tar.gz"
assert cp.stat().st_size==S["compileOnlyProducts"]["archiveBytes"] and fs(cp)==S["compileOnlyProducts"]["archiveSHA256"]==cm["archiveSHA256"]
assert h(r1["kept"]["native/compile-only-products-manifest.json"])==S["compileOnlyProducts"]["manifestSHA256"]
assert cm["executedMethods"]==0 and cm["candidateExecutableQualified"] is False
seen={};tar_metadata=[]
with tarfile.open(cp,"r|gz") as t:
 for m in t:
  budget();assert m.name.startswith("Products/")
  n=m.name[len("Products/"):];safe_rel(n);assert n not in seen
  kind="file" if m.isfile() else "directory" if m.isdir() else "symlink" if m.issym() else "UNSUPPORTED"
  assert kind!="UNSUPPORTED"
  row={"kind":kind,"mode":m.mode}
  if kind=="file":
   dig=hashlib.sha256();length=0
   with t.extractfile(m) as f:
    for b in iter(lambda:f.read(1024*1024),b""):dig.update(b);length+=len(b);budget()
   row.update(bytes=length,sha256=dig.hexdigest())
  elif kind=="symlink":row["target"]=m.linkname
  seen[n]=row
  assert isinstance(m.uid,int) and isinstance(m.gid,int) and math.isfinite(m.mtime)
  tar_metadata.append({"name":m.name,"kind":kind,"mode":m.mode,"uid":m.uid,"gid":m.gid,"uname":m.uname,"gname":m.gname,"mtime":m.mtime,"paxHeaders":m.pax_headers,"linkname":m.linkname})
assert seen==cm["files"] and len(seen)==121
assert {k:sum(x["kind"]==k for x in seen.values()) for k in ("file","directory","symlink")}=={"file":88,"directory":33,"symlink":0}
# The exact archive hash binds uid/gid/timestamps/PAX metadata as well as bytes.
compile_metadata_sha=h(json.dumps(tar_metadata,sort_keys=True,separators=(",",":")).encode())
del seen,tar_metadata


# Bounded JSON traversal: full native line dictionaries are decoded one at a
# time. Unknown large subtrees are parsed/skipped recursively, never truncated.
class ValueTooLarge(Exception):pass
class JSONStream:
 def __init__(self,path):
  self.f=P(path).open("r",encoding="utf-8",newline="");self.buf="";self.pos=0;self.eof=False
  self.decoder=json.JSONDecoder(parse_constant=lambda x:(_ for _ in ()).throw(ValueError(x)))
 def close(self):self.f.close()
 def more(self):
  budget();self.buf=self.buf[self.pos:];self.pos=0
  b=self.f.read(65536);self.eof=not b;self.buf+=b
 def space(self):
  while True:
   while self.pos<len(self.buf) and self.buf[self.pos] in " \t\r\n":self.pos+=1
   if self.pos<len(self.buf) or self.eof:return
   self.more()
 def peek(self):
  self.space();assert self.pos<len(self.buf),"unexpected JSON EOF";return self.buf[self.pos]
 def char(self,want):
  assert self.peek()==want,(want,self.buf[self.pos:self.pos+30]);self.pos+=1
 def take(self,cap=4*1024**2):
  self.space()
  while True:
   try:value,end=self.decoder.raw_decode(self.buf,self.pos)
   except json.JSONDecodeError:
    if self.eof:raise
    if len(self.buf)-self.pos>=cap:raise ValueTooLarge()
    self.more();continue
   if end==len(self.buf) and not self.eof:
    if end-self.pos>=cap:raise ValueTooLarge()
    self.more();continue
   assert end-self.pos<=cap,"bounded JSON value"
   self.pos=end;return value
 def keys(self,depth=0):
  assert depth<128;self.char("{");seen=set()
  if self.peek()=="}":self.pos+=1;return
  while True:
   key=self.take();assert isinstance(key,str) and key not in seen;seen.add(key)
   self.char(":");yield key
   c=self.peek();self.pos+=1
   if c=="}":return
   assert c==","
 def indices(self,depth=0):
  assert depth<128;self.char("[");i=0
  if self.peek()=="]":self.pos+=1;return
  while True:
   yield i;i+=1
   c=self.peek();self.pos+=1
   if c=="]":return
   assert c==","
 def skip(self,depth=0):
  assert depth<128
  try:self.take(1024**2);return
  except ValueTooLarge:pass
  c=self.peek()
  if c=="{":
   for _ in self.keys(depth):self.skip(depth+1)
  elif c=="[":
   for _ in self.indices(depth):self.skip(depth+1)
  else:self.take(4*1024**2)
 def finish(self):
  self.space()
  if not self.eof:self.more();self.space()
  assert self.eof and self.pos==len(self.buf),"extra JSON input"

def line_stream(path,metadata):
 r=JSONStream(path)
 try:
  metadata["geometries"]=[]
  for key in r.keys():
   if key=="name":metadata["name"]=r.take()
   elif key=="geometries":
    for gi in r.indices():
     gm={"pages":[]};metadata["geometries"].append(gm)
     for gk in r.keys():
      if gk=="pages":
       for pi in r.indices():
        pm={};gm["pages"].append(pm)
        for pk in r.keys():
         if pk=="lines":
          count=0
          for li in r.indices():
           value=r.take();assert isinstance(value,dict);count+=1
           yield (gi,pi,li),value
          pm["lineCount"]=count
         elif pk in {"range","nativeBitmap","actualBitmapFile","actualCompressedSHA256","actualRawSHA256","originalRawSHA256","changedRGBABytes","pixelTolerance","bitmapRegionFromOriginal"}:
          pm[pk]=r.take()
         else:r.skip()
      elif gk in {"width","height","originalPlanningHeight","actualPlanningHeight"}:gm[gk]=r.take()
      else:r.skip()
   else:r.skip()
  r.finish()
 finally:r.close()
def canon_sha(value):
 dig=hashlib.sha256()
 for x in json.JSONEncoder(sort_keys=True,separators=(",",":"),ensure_ascii=False,allow_nan=False).iterencode(value):dig.update(x.encode())
 return dig.hexdigest()
def artifact(phase,name,cap=2*1024**2):
 safe_rel(name);row=phases[phase]["rows"]["native/artifacts/"+name];assert row["bytes"]<=cap
 raw=(BASE/phase/"artifacts"/name).read_bytes();assert len(raw)==row["bytes"] and h(raw)==row["sha256"]
 return json.loads(raw)
quantitative={"baseline":[],"candidate":[],"keepGroup":[]}
for phase,label in [("baseline-r1","baseline"),("candidate-r3","candidate")]:
 names=sorted(n.removeprefix("native/artifacts/") for n in phases[phase]["rows"] if n.startswith("native/artifacts/") and n.endswith("-reservation-witness.json"))
 assert len(names)==8
 for name in names:
  w=artifact(phase,name);assert w["sourceGeometryTolerance"]==.05
  actual={bytes.fromhex(x["tokenUTF8"]).decode():x for x in w["actual"]["locations"]}
  control={bytes.fromhex(x["tokenUTF8"]).decode():x for x in w["prefixControl"]["locations"]}
  assert len(actual)==len(w["actual"]["locations"]) and len(control)==len(w["prefixControl"]["locations"])
  rows=w["prefixComparisons"];assert len(rows)==24 and all(x["controlPage"]==0 for x in rows)
  on_zero=sum(x["actualPage"]==0 for x in rows)
  assert on_zero==(16 if label=="baseline" else 24)
  assert actual["LateAnchor"]["page"]==actual["LateRoot"]["page"]==1 and w["actual"]["pages"]==3
  if label=="candidate":
   for x in rows:
    for a,b in [("actualBounds","controlBounds"),("actualLine","controlLine")]:
     assert len(x[a])==len(x[b])==4 and all(math.isfinite(v) for v in x[a]+x[b])
     assert max(abs(v-u) for v,u in zip(x[a],x[b]))<=.05
  early=None
  if "EarlyRoot" in actual:
   a=actual["EarlyRoot"];c=control["EarlyRoot"]
   assert c["bounds"][1]==73.815 and a["bounds"][1]==(373.6655 if label=="baseline" else 73.815)
   if label=="candidate":
    assert a["page"]==c["page"]
    for key in ("bounds","lineBounds"):assert max(abs(x-y) for x,y in zip(a[key],c[key]))<=.05
   early={"actualY":a["bounds"][1],"controlY":c["bounds"][1],"control":"prefixControl"}
  quantitative[label].append({"name":name,"mode":w["mode"],"pageZeroPrefix":on_zero,"lateAnchorPage":1,"lateRootPage":1,"pages":3,"earlyNote":early})
names=sorted(n.removeprefix("native/artifacts/") for n in phases["candidate-r3"]["rows"] if n.startswith("native/artifacts/") and n.endswith("-keep-group-witness.json"))
assert len(names)==4
for name in names:
 w=artifact("candidate-r3",name);assert w["sourceGeometryTolerance"]==.05 and len(w["comparisons"])==28
 for x in w["comparisons"]:
  assert x["controlPage"]==0 and x["actualPage"]==(1 if x["token"] in {"KeepHeading","LateAnchor","BodyTail","LateRoot"} else 0)
  assert max(abs(a-b) for a,b in zip(x["actualLine"],x["controlLine"]))<=.05
 quantitative["keepGroup"].append({"name":name,"mode":w["mode"],"markers":28})
candidate=phases["candidate-r3"]
refs=S["originalOracle"]["files"];assert len(refs)==34 and sum(v["bytes"] for v in refs.values())==107626084
ref_prefix="native/additional-source-inputs/"
manifest_name=next(n for n,v in refs.items() if v["sha256"]==S["originalOracle"]["binding"]["manifestSHA256"])
manifest_path=BASE/"candidate-r3/additional-source-inputs"/manifest_name
assert fs(manifest_path)==refs[manifest_name]["sha256"]
oracle=json.loads(manifest_path.read_bytes());assert len(oracle["cases"])==6
pairs=[];line_count=0;maximum_origin_delta=0.0
for binding in oracle["cases"]:
 budget();name=binding["name"]
 original_name=str(P(manifest_name).parent/binding["file"])
 original_path=BASE/"candidate-r3/additional-source-inputs"/original_name
 expected=refs[original_name]
 assert expected["sha256"]==binding["sha256"] and expected["bytes"]==binding["bytes"]
 assert original_path.stat().st_size==expected["bytes"] and fs(original_path)==expected["sha256"]
 comparison_name="footnote-candidate-original-comparison-"+name+".json"
 comparison_path=BASE/"candidate-r3/artifacts"/comparison_name
 cr=candidate["rows"]["native/artifacts/"+comparison_name]
 assert comparison_path.stat().st_size==cr["bytes"] and fs(comparison_path)==cr["sha256"]
 om={};am={};og=line_stream(original_path,om);ag=line_stream(comparison_path,am)
 try:
  while True:
   try:ok,ov=next(og);have_o=True
   except StopIteration:have_o=False
   try:ak,av=next(ag);have_a=True
   except StopIteration:have_a=False
   assert have_o==have_a
   if not have_o:break
   assert ok==ak
   oo=ov.pop("origin");ao=av.pop("origin")
   assert canon_sha(ov)==canon_sha(av),(name,ok,"native line/run/glyph fields")
   assert len(oo)==len(ao)==2 and all(math.isfinite(v) for v in oo+ao)
   delta=max(abs(a-b) for a,b in zip(oo,ao));assert delta<=1e-6
   maximum_origin_delta=max(maximum_origin_delta,delta);line_count+=1
   del ov,av;budget()
 finally:og.close();ag.close()
 assert om["name"]==am["name"]==name
 assert len(om["geometries"])==len(am["geometries"])
 for gi,(o,a) in enumerate(zip(om["geometries"],am["geometries"])):
  assert o["width"]==a["width"] and o["height"]==a["height"] and o["originalPlanningHeight"]==a["actualPlanningHeight"]
  assert len(o["pages"])==len(a["pages"])
  for pi,(op,ap) in enumerate(zip(o["pages"],a["pages"])):
   assert op["range"]==ap["range"] and op["lineCount"]==ap["lineCount"]
   assert ap["changedRGBABytes"]==ap["pixelTolerance"]==0
   bm=op["nativeBitmap"];orig_ref=str(P(manifest_name).parent/bm["file"])
   orig_path=BASE/"candidate-r3/additional-source-inputs"/orig_ref
   cand_path=BASE/"candidate-r3/artifacts"/ap["actualBitmapFile"]
   assert fs(orig_path)==bm["compressedSHA256"]==refs[orig_ref]["sha256"]
   assert fs(cand_path)==ap["actualCompressedSHA256"]==candidate["rows"]["native/artifacts/"+ap["actualBitmapFile"]]["sha256"]
   assert 0<bm["rawBytes"]<=32*1024**2
   def decode_chunks(path):
    dec=zlib.decompressobj(-15);produced=0;pending=b"";piece=bytearray()
    with P(path).open("rb") as compressed:
     while not dec.eof:
      budget()
      incoming=pending if pending else compressed.read(65536)
      decoded=dec.decompress(incoming,65536-len(piece));pending=dec.unconsumed_tail
      assert not dec.unused_data,"trailing raw-DEFLATE bytes"
      produced+=len(decoded);assert produced<=bm["rawBytes"]
      piece.extend(decoded)
      if len(piece)==65536:
       yield bytes(piece);piece.clear()
      if dec.eof:
       assert not pending and not dec.unconsumed_tail and compressed.read(1)==b""
       break
      assert incoming or decoded,"truncated raw-DEFLATE stream"
      assert decoded or len(pending)<len(incoming),"raw-DEFLATE stream made no progress"
     assert dec.eof and produced==bm["rawBytes"] and not dec.unused_data and not dec.unconsumed_tail
     if piece:yield bytes(piece)
   ox=decode_chunks(orig_path);ay=decode_chunks(cand_path)
   od=hashlib.sha256();ad=hashlib.sha256();original_bytes=0;candidate_bytes=0
   try:
    while True:
     x=next(ox,None);y=next(ay,None)
     assert (x is None)==(y is None),"different raw bitmap lengths"
     if x is None:break
     assert 0<len(x)<=65536 and 0<len(y)<=65536 and x==y
     od.update(x);ad.update(y);original_bytes+=len(x);candidate_bytes+=len(y)
   finally:ox.close();ay.close()
   assert original_bytes==candidate_bytes==bm["rawBytes"]
   raw_sha=od.hexdigest()
   assert raw_sha==ad.hexdigest()==bm["rawSHA256"]==ap["actualRawSHA256"]==ap["originalRawSHA256"]
   pairs.append({"name":name,"geometry":gi,"page":pi,"originalReference":orig_ref,"candidateArtifact":ap["actualBitmapFile"],"rawBytes":original_bytes,"rawSHA256":raw_sha,"pixelTolerance":0})
   del x,y,od,ad;budget()
 assert fs(original_path)==expected["sha256"] and fs(comparison_path)==cr["sha256"]
 del om,am;gc.collect();budget()
assert line_count==979 and len(pairs)==23 and maximum_origin_delta==0.0
assert {(x["name"],x["geometry"],x["page"],x["rawSHA256"]) for x in pairs}=={(x["name"],x["geometry"],x["page"],x["rawSHA256"]) for x in S["quantitativeEvidence"]["bitmapPairs"]}


# Independently recover the original source boundaries.
inverse=json.loads(outer_kept["metadata/candidate-r3-original-source-inverse.json"])
payload=json.loads(outer_kept["metadata/postflight-reader-r3-inputs.json"])
assert inverse==S["sourceBindings"]["writerAndFixtureInverse"]
wr=inverse["writer"]["path"];fi=inverse["fixture"]["path"]
writer=git("show",NATIVE+":"+wr);fixture=git("show",NATIVE+":"+fi)
assert h(writer)==inverse["writer"]["sha256"]==S["sourceBindings"]["writerCandidateSHA256"]
assert h(fixture)==inverse["fixture"]["sha256"]==S["sourceBindings"]["fixtureCandidateSHA256"]
for field,key in [("helper","removedHelperSHA256"),("refinement","removedRefinementSHA256")]:
 x=payload[field].encode();assert writer.count(x)==1 and h(x)==inverse["writer"][key];writer=writer.replace(x,b"",1)
assert h(writer)==inverse["writer"]["exactOriginalRestoredSHA256"]
assert writer==git("show",S["sourceBindings"]["qualifiedBase"]+":"+wr)
method=payload["method"].encode();assert fixture.count(method)==1 and h(method)==inverse["fixture"]["removedAddedMethodSHA256"]
assert h(fixture.replace(method,b"",1))==inverse["fixture"]["exactOriginalTwoMethodsAndHelpersRestoredSHA256"]
assert fixture.replace(method,b"",1)==git("show",S["nested"]["baseline-r1"]["sourceGit"]+":"+fi)
old=git("show",S["nested"]["candidate-r1"]["sourceGit"]+":"+fi)
assert old.count(b".heading(level: 2)")==1 and old.replace(b".heading(level: 2)",b".heading(2)",1)==fixture
for path,expected in inverse["unchangedWholeFiles"].items():
 a=git("show",expected["qualifiedBase"]+":"+path);b=git("show",NATIVE+":"+path);c=git("show",LEAF+":"+path)
 assert a==b==c and len(a)==expected["bytes"] and h(a)==expected["sha256"] and blob(a)==expected["gitBlob"]
assert set(all_source_maps["baseline-r1"])==set(all_source_maps["candidate-r3"])
input_changes=[n for n in all_source_maps["baseline-r1"] if all_source_maps["baseline-r1"][n]!=all_source_maps["candidate-r3"][n]]
assert set(input_changes)==set(S["sourceBindings"]["onlyBaselineToCandidateInputChanges"])=={wr,fi}
for path,expected in S["publicDocs"]["files"].items():
 data=git("show",LEAF+":"+path)
 assert len(data)==expected["bytes"] and h(data)==expected["sha256"] and blob(data)==expected["gitBlob"]
# Original reference provenance remains the earlier immutable capture; no replay.
bind(refs,ref_prefix,S["originalOracle"]["binding"]["docsSource"],candidate["rows"])
bind(refs,ref_prefix,LEAF,candidate["rows"])
old_custody=S["originalOracle"]["retainedOriginalCustody"]
assert fs(old_custody["packet"])==old_custody["sha256"]
old_proof_path=P("/Users/m1/builds/pinkha-next-pdf-styled-footnote-255b921a/coordination/root-complete-verification-r1.json")
assert fs(old_proof_path)==old_custody["rootProofSHA256"]=="d94ac84e942143a8427c57889646535f1c6d5b18bb980d71a3a952df48dcca35"
old_proof=json.loads(old_proof_path.read_bytes())
assert old_proof["originalReferenceArtifacts"]==34 and old_proof["bitmapsCompared"]==23 and old_proof["nativeReplay"] is False
original_xctest=old_proof["phases"]["original-oracle-r1"]["xctest"]
assert original_xctest["methods"]==1 and original_xctest["assertionFailures"]==0

# Fresh native ownership observation only. Captured historical native IDs are
# never signalled (signal zero is an existence query), and foreign records stay.
closure=S["currentClosure"];fresh=[]
for row in closure["snapshot"]["ownProcesses"]:
 observation={"numericPID":row["pid"],"numericPGID":row["pgid"]}
 for key,fn,number in [("pidProbe",os.kill,row["pid"]),("groupProbe",os.killpg,row["pgid"])]:
  try:fn(number,0);observation[key]="PRESENT_OR_REUSED_NO_SIGNAL"
  except ProcessLookupError:observation[key]="ESRCH"
 assert observation["pidProbe"]==observation["groupProbe"]=="ESRCH",observation
 observation["numericGroup"]=group(row["pgid"]);assert not observation["numericGroup"]
 fresh.append(observation)
lease_path=P(closure["ownLease"]);lease=json.loads(lease_path.read_bytes())
assert fs(lease_path)==closure["snapshot"]["leaseSHA256"] and lease["state"]=="finished"
assert lease["closure_state"]=="verified" and not lease.get("closure_pending")
assert lease["agent_id"]=="agent-ebb7b5e133444fe2b05edab1e3730b6d"
assert not (lease_path.parent/"pinkha-next-note-reservation-255b921a-candidate-r2.json").exists()
locks=[]
for name in closure["snapshot"]["locksAvailable"]:
 path=P(name);st=path.lstat();assert stat.S_ISREG(st.st_mode) and not path.is_symlink() and path.resolve()==path
 with path.open("r") as f:
  fcntl.flock(f,fcntl.LOCK_EX|fcntl.LOCK_NB);locks.append(name);fcntl.flock(f,fcntl.LOCK_UN)
assert len(locks)==4
binary=json.loads(candidate["kept"]["native/binary-manifest.json"])
for directory in [P(closure["liveBinary"]),P(closure["sealedBinary"])]:
 actual={}
 for path in sorted(directory.rglob("*")):
  assert not path.is_symlink()
  if path.is_file():
   st=path.stat();actual[str(path.relative_to(directory))]={"bytes":st.st_size,"sha256":fs(path),"mode":stat.S_IMODE(st.st_mode)}
 assert actual==binary and len(actual)==38
ROOT_AFTER=snapshot_root();assert ROOT_BEFORE==ROOT_AFTER
assert git("rev-parse","HEAD").decode().strip()==LEAF
assert not ACTIVE and all(x["wait4ReapedExactOwnPID"] and not x["groupObservationAfterRetirement"] for x in RETIRED.values())
budget()
proof={"schema":"pinkha-root-pdf-reservation-complete-verification/1","at":datetime.datetime.now(datetime.timezone.utc).isoformat(),
 "rootHEAD":ROOT_HEAD,"sourceNative":NATIVE,"publishedLeaf":LEAF,"inputSHA256":INPUT_SHA,"packetSHA256":outer["sha256"],
 "outerRegularMembers":40,"outerIndexedMembers":39,"nestedRegularMembers":3301,"nestedIndexedMembers":3297,
 "phaseOutcomes":phase_summaries,"compileOnlyProducts":{"nodes":121,"regularFiles":88,"directories":33,"symlinks":0,"metadataSHA256":compile_metadata_sha,"archiveSHA256":S["compileOnlyProducts"]["archiveSHA256"],"executedMethods":0},
 "originalReferenceInputs":34,"originalReferenceBytes":107626084,"originalOracleNativeMethodsPreviouslyQualified":1,"originalOracleRootProofSHA256":old_custody["rootProofSHA256"],
 "bitmapPairs":pairs,"nativeLineRecords":line_count,"maximumOriginalOriginDelta":maximum_origin_delta,"originTolerance":1e-6,"pixelTolerance":0,
 "reservationControls":quantitative,"sourceInputChanges":input_changes,"sourceInverseVerified":True,"oldFixturesAndHelperUnchanged":True,
 "rootRepositoryBefore":ROOT_BEFORE,"rootRepositoryAfter":ROOT_AFTER,"rootHeadStatusRefsAndPinsPreserved":True,
 "currentCandidateProcesses":fresh,"fourLocksAvailable":locks,"finishedCandidateLease":str(lease_path),"finishedCandidateLeaseSHA256":fs(lease_path),
 "sealedAndLiveBinaryMembers":38,"ownedGitProcesses":list(RETIRED.values()),"ownedGitHandlesActive":0,"retiredIdentitiesNeverSignalled":True,
 "elapsedSeconds":time.monotonic()-START,"selfKernelPeakRSS":resource.getrusage(resource.RUSAGE_SELF).ru_maxrss,
 "ownedGitKernelPeakRSS":CHILD_MAX_RSS,"sampledOwnedGitGroupPeakRSS":CHILD_SAMPLE_PEAK,"memoryBoundBytes":LIMIT,"totalDeadlineSeconds":300,
 "nativeReplay":False,"exportOrOracleCapture":False,"exactCopy804":"OPEN","color69":"OPEN","fullApp":"NOT_RUN","numberedRoot":"SOURCE_ONLY_NOT_RUN"}
encoded=(json.dumps(proof,indent=2,sort_keys=True)+"\n").encode()
assert not OUT.exists() and OUT.parent.resolve()==BASE/"coordination"
fd=os.open(OUT,os.O_WRONLY|os.O_CREAT|os.O_EXCL|os.O_NOFOLLOW,0o644)
with os.fdopen(fd,"wb") as f:f.write(encoded);f.flush();os.fsync(f.fileno())
signal.setitimer(signal.ITIMER_REAL,0)
print(json.dumps({"path":str(OUT),"sha256":h(encoded),"bytes":len(encoded),"rootHEAD":ROOT_HEAD,"source":NATIVE,"leaf":LEAF,
 "actualMethods":9,"assertionFailures":0,"outerMembers":40,"nestedMembers":3301,"bitmapPairs":23,"nativeLineRecords":979,"nativeReplay":False}))
