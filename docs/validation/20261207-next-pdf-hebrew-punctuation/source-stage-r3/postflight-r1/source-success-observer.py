#!/usr/bin/env python3
"""Read-only source closure and exact input freeze; native/cache writes forbidden."""
import base64,ctypes,datetime,fcntl,hashlib,json,os,pathlib,re,resource,selectors,signal,socket,stat,subprocess,sys,time,traceback,zlib
P=pathlib.Path;MIB=1024**2
sys.dont_write_bytecode=True
BASE=P('/Users/m1/builds/pinkha-next-pdf-numbered-root-255b921a')
BASELINE=BASE/'baseline';REPO=BASE/'hebrew-punctuation-baseline'
ACCEPTED_CANDIDATE=BASE/'candidate-with-original-references'
BASELINE_HEAD='27759903b7abe28c75f732c30aea1fcfbc585099'
ORIGINAL_REFERENCE=BASE/'original-context-reference'
ORIGINAL_PHASE=BASE/'original-context-reference-r1'
ROOT=P('/Users/m1/builds/pinkha-next-255b921a/color-cohort')
SOURCE=BASE/'coordination/hebrew-punctuation-source-stage-r3.json'
OUT=BASE/'coordination/hebrew-punctuation-source-r3-independent-closure.json'
FREEZE=BASE/'coordination/hebrew-punctuation-source-freeze-r3.json'
LEASE=P('/Users/m1/.local/state/mac-storage/leases/pinkha-next-pdf-255b921a-hebrew-punctuation-source-r3.json')
STAGE=BASE/'coordination/hebrew-punctuation-source-stage-r3.py'
SPEC=BASE/'coordination/hebrew-punctuation-source-stage-r3-spec.json'
INPUTS=BASE/'coordination/hebrew-punctuation-source-stage-r3-inputs.json'
EXPECTED={'active': 0, 'allOwnChildGroupsClosed': True, 'bytes': 2269705, 'controllerExit': 0, 'error': None, 'lease': {'path': '/Users/m1/.local/state/mac-storage/leases/pinkha-next-pdf-255b921a-hebrew-punctuation-source-r3.json', 'sha256': 'cf79394538eb63b8157cf6ba052fbd01f606fc8445cb3f124bd4f81aff80ee5a'}, 'nativeExecuted': False, 'newSource': '546644d4984b371a4fe528d1060e59468e67bf81', 'receipt': '/Users/m1/builds/pinkha-next-pdf-numbered-root-255b921a/coordination/hebrew-punctuation-source-stage-r3.json', 'retired': 387, 'sha256': '8c1275b6e11fe879b4f1110ff2d201a73a753d74f3cdff83b605df58c389e027', 'sourceCount': 297, 'status': 'SOURCE_FROZEN_PUBLISHED_COMMIT'}
assert socket.gethostname()=='109bcd84-6a7a-475f-9c53-0cf427912d04' and os.getuid()==os.geteuid()==501
assert not os.path.lexists(OUT) and not os.path.lexists(FREEZE)
START=time.monotonic();DEADLINE=START+60;LIMIT=256*MIB
CANCEL=None;ACTIVE={};RETIRED={};SERIAL=0;CHILD_MAX_RSS=0;CHILD_SAMPLE_PEAK=0
MASK={signal.SIGTERM,signal.SIGINT,signal.SIGHUP,signal.SIGALRM}
def cancel(signum,frame):
 global CANCEL
 CANCEL=signum

def h(data):return hashlib.sha256(data).hexdigest()

def fs(path):
 q=hashlib.sha256()
 with P(path).open("rb") as f:
  for b in iter(lambda:f.read(1024*1024),b""):q.update(b);budget()
 return q.hexdigest()

def budget():
 assert CANCEL is None,("cancelled",CANCEL)
 assert time.monotonic()<DEADLINE-10,"300s total bound reserves 10s for owned cleanup"
 assert resource.getrusage(resource.RUSAGE_SELF).ru_maxrss+CHILD_MAX_RSS<=LIMIT,"PDF source-stage 512MiB memory bound"

def safe_rel(name):
 p=P(name);assert name and not p.is_absolute() and ".." not in p.parts and str(p)==name,name
 return p

def blob(data):return hashlib.sha1(("blob "+str(len(data))+"\0").encode()+data).hexdigest()
for sig in MASK:signal.signal(sig,cancel)
signal.setitimer(signal.ITIMER_REAL,60)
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

def owned(argv,data=b""):
 global CHILD_SAMPLE_PEAK,SERIAL
 budget()
 env={**os.environ,"GIT_OPTIONAL_LOCKS":"0","GIT_TERMINAL_PROMPT":"0","GIT_NO_LAZY_FETCH":"1"}
 argv=list(argv)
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

def git(*args,where=REPO,network=False):
 argv=['git','-c','core.fsmonitor=false']
 if not network:argv+=['-c','protocol.allow=never']
 return owned(argv+['-C',str(where),*args])

def now():return datetime.datetime.now(datetime.timezone.utc).isoformat()

def raw_sha(path):
 q=hashlib.sha256()
 with P(path).open('rb') as f:
  for part in iter(lambda:f.read(1024*1024),b''):q.update(part)
 return q.hexdigest()

def observe(pid,pgid):
 q={'numericPID':pid,'numericPGID':pgid}
 for key,fn,value in [('pidProbe',os.kill,pid),('groupProbe',os.killpg,pgid)]:
  try:fn(value,0);q[key]='PRESENT'
  except ProcessLookupError:q[key]='ESRCH'
  except PermissionError:q[key]='EPERM'
 q['groupMembers']=group(pgid)
 assert q['pidProbe']==q['groupProbe']=='ESRCH' and not q['groupMembers']
 return q
def file_record(path,cap=8*MIB):
 s=path.lstat();assert stat.S_ISREG(s.st_mode) and not path.is_symlink() and s.st_uid==501 and s.st_size<=cap
 return {'path':str(path),'bytes':s.st_size,'sha256':fs(path)}
def snapshot(path,root=False):
 names=[x for x in git('ls-files','-z','--','**/Package.resolved','Package.resolved',where=path).decode().split('\0') if x]
 extras=['Modules/AnytypeCore/Package.resolved','Tools/OriginalQuickCaptureStorageValidation/Package.resolved'] if root else []
 sparsePins={}
 if path==BASELINE:
  assert not root
  sparsePins=spec['baselineSparsePins']
  assert len(sparsePins)==24 and h(json.dumps(sparsePins,sort_keys=True,separators=(',',':')).encode())=='2486b1510f8dc71672d1ae84e3a046a79b08d9af2e0dfd07b926c644d059ae7d'
  assert set(names)==set(sparsePins)|{'Modules/PinkhaKit/Package.resolved'}
  pinFlags={}
  for row in git('ls-files','-v','-z','--','**/Package.resolved','Package.resolved',where=path).split(b'\0'):
   if not row:continue
   assert row[1:2]==b' '
   name=row[2:].decode();safe_rel(name);assert name not in pinFlags
   pinFlags[name]=row[:1].decode()
  pinIndex={}
  for row in git('ls-files','--stage','-z','--','**/Package.resolved','Package.resolved',where=path).split(b'\0'):
   if not row:continue
   header,name=row.split(b'\t',1);mode,oid,stage=header.decode().split();name=name.decode();safe_rel(name)
   assert stage=='0' and mode in ('100644','100755') and re.fullmatch('[0-9a-f]{40}',oid) and name not in pinIndex
   pinIndex[name]={'gitMode':mode,'gitBlob':oid}
  assert set(pinFlags)==set(pinIndex)==set(names)
  assert pinFlags['Modules/PinkhaKit/Package.resolved']=='H'
  assert pinIndex['Modules/PinkhaKit/Package.resolved']=={'gitMode':'100644','gitBlob':'2af49c1bc998201a451e057efa908d499ed561e7'}
 pins={}
 for name in sorted(set(names+extras)):
  p=path/safe_rel(name)
  if name in sparsePins:
   expected=sparsePins[name]
   assert path==BASELINE and not root and name in names and not os.path.lexists(p),(name,'exact baseline sparse pin must remain absent')
   assert expected['physicalState']=='ABSENT' and expected['indexFlag']==pinFlags[name]=='S'
   assert pinIndex[name]=={k:expected[k] for k in ('gitMode','gitBlob')},name
   original=git('cat-file','blob',BASELINE_HEAD+':'+name,where=path)
   assert len(original)==expected['bytes'] and h(original)==expected['sha256'] and blob(original)==expected['gitBlob'],name
   pins[name]={'bytes':len(original),'sha256':h(original),'tracked':True,'physicalState':'ABSENT','indexFlag':'S',**pinIndex[name]}
   continue
  assert p.is_file() and not p.is_symlink() and p.stat().st_size<=1024*1024
  if path==BASELINE:
   assert name=='Modules/PinkhaKit/Package.resolved' and p.stat().st_size==380 and fs(p)=='d0b15230b4092f4042e42e4119b65b0b88219352c772ed908df33e8380c14f3e'
  pins[name]={'bytes':p.stat().st_size,'sha256':fs(p),'tracked':name in names}
 for name in extras:assert pins[name]['sha256']=='2f954cde7171de1a6db214e26feda761e986ac0e07b39f9ec2809a99dc30cbfd'
 index=P(git('rev-parse','--path-format=absolute','--git-path','index',where=path).decode().strip())
 config=P(git('rev-parse','--path-format=absolute','--git-common-dir',where=path).decode().strip())/'config'
 r={'head':git('rev-parse','HEAD',where=path).decode().strip(),
    'status':base64.b64encode(git('status','--porcelain=v1','-z','--untracked-files=all',where=path)).decode(),
    'refs':git('for-each-ref','--format=%(refname) %(objectname)',where=path).decode(),
    'pins':pins,'indexSHA256':fs(index),'configSHA256':fs(config)}
 if root:
  p=path/'evidence/bounded-context-root-verification-20261206.json'
  assert p.is_file() and not p.is_symlink() and fs(p)=='630407dd2075290f0aecb272c4c5493f85c65b40e90912feb71428bc8ec03a94'
  r['protectedEvidence']={'path':str(p),'bytes':p.stat().st_size,'sha256':fs(p)}
 return r

raw=SOURCE.read_bytes();assert len(raw)==EXPECTED['bytes'] and h(raw)==EXPECTED['sha256']
r=json.loads(raw)
assert r['status']=='SOURCE_FROZEN_PUBLISHED_COMMIT' and r['newSource']==EXPECTED['newSource']=='546644d4984b371a4fe528d1060e59468e67bf81'
assert r['parents']==['cdd66b2399dc5e9ffb65f2e96e4cf5f4a6cf1011']
assert r['expectedRoot']==r['rootBefore']['head']==r['parents'][0]
assert r['publicRefMutation'] is False and r['publicBefore']==r['publicAfter']
assert r['acceptedCandidateBefore']==r['acceptedCandidateAfter']
assert r['referenceCount']==71 and r['referenceBytes']==239563156
assert r['originalReferenceAfter']==r['originalReferenceBefore']
assert r['ownActiveCount']==0 and r['allOwnChildGroupsClosed'] is True
assert r['nativeExecuted'] is False and r['resolverExecuted'] is False and r['cacheMutation'] is False
assert r['rootAfter']==r['rootBefore'] and r['baselineAfter']==r['baselineBefore'] and r['baselinePackageAfter']==r['baselinePackageBefore']
assert r['testedBaselineSource']=='27759903b7abe28c75f732c30aea1fcfbc585099'
assert r['sourceCount']==EXPECTED['sourceCount']==len(r['sourceManifest'])
for path,digest in [(STAGE,'384c2b715d529f9c3dbfd321eabd36601126219e91aa8e82f70f54f476f7439e'),(SPEC,'e0eee8b0df1c3fad2d893e0c421c005d7234ee2d632198cc33b345e1508931b6'),(INPUTS,'42e2277392bd568a74912f083bdcb93a99ca21320889a0369e51588d647fcb6e')]:assert fs(path)==digest
spec=json.loads(SPEC.read_bytes())
lease_raw=LEASE.read_bytes();assert h(lease_raw)==r['lease']['sha256']
lease=json.loads(lease_raw)
assert lease['state']=='finished' and lease['closure_pending'] is False and lease['closure_state']=='verified' and lease['exit']==0
assert lease['sourceStatus']=='SOURCE_FROZEN_PUBLISHED_COMMIT' and lease['workspace']==str(REPO)
observations=[]
for row in r['ownRetired'].values():
 assert row['retired'] and row['wait4ReapedExactOwnPID'] and row['groupObservationAfterRetirement']==[]
 observations.append(observe(row['pid'],row['pgid']))
controller=observe(lease['pid'],lease['pgid'])
lock=BASE/'coordination/hebrew-punctuation-source-mutation.lock'
assert lock.is_file() and not lock.is_symlink()
with lock.open('rb') as f:fcntl.flock(f,fcntl.LOCK_EX|fcntl.LOCK_NB);fcntl.flock(f,fcntl.LOCK_UN)
proof={'schema':'pinkha-hebrew-punctuation-source-success-closure/1','status':'VERIFYING','at':now(),
 'sourceReceipt':file_record(SOURCE),'nativeInvocations':0,'resolverInvocations':0,'cacheAccess':False,
 'freshSourceChildren':observations,'freshSourceController':controller,'sourceLockAvailable':True,
 'sourceLease':file_record(LEASE),'rootSnapshotBeforeAfterExact':True,'baselineSnapshotBeforeAfterExact':True,'originalReferenceSnapshotBeforeAfterExact':True,'acceptedCandidateSnapshotBeforeAfterExact':True,'binaryCustodyScope':'MANIFEST_ONLY; actual live/sealed member preflight remains mandatory before native',
 'allOtherOwnerAndUIObligationsUnchanged':True,'returnToSource':{'diskBytes':160*MIB,'memoryBytes':256*MIB}}
try:
 assert git('rev-parse','HEAD').decode().strip()==r['newSource']
 assert git('status','--porcelain=v1','-z','--untracked-files=all')==b''
 assert git('rev-parse','HEAD',where=BASELINE).decode().strip()==r['testedBaselineSource']
 assert git('status','--porcelain=v1','-z','--untracked-files=all',where=BASELINE)==b''
 counts={}
 assert git('rev-parse','HEAD',where=ORIGINAL_REFERENCE).decode().strip()=='0434644ea14d526e5e4583237deaa2022a9332f9'
 assert git('status','--porcelain=v1','-z','--untracked-files=all',where=ORIGINAL_REFERENCE)==b''
 assert git('rev-parse','HEAD',where=ACCEPTED_CANDIDATE).decode().strip()=='dd3724011258f5a8a748fee179ef511d71ecee02'
 assert git('status','--porcelain=v1','-z','--untracked-files=all',where=ACCEPTED_CANDIDATE)==b''
 for repo,manifest in [(REPO,r['sourceManifest']),(BASELINE,r['baselinePackageBefore']),(ORIGINAL_REFERENCE,r['originalReferenceBefore']['package']),(ACCEPTED_CANDIDATE,r['acceptedCandidateBefore']['package'])]:
  names=[n.decode() for n in git('ls-files','-z','--','Modules/PinkhaKit',where=repo).split(b'\0') if n]
  assert len(names)==len(set(names)) and set(names)==set(manifest)
  for name,row in manifest.items():
   path=repo/safe_rel(name);q=file_record(path,cap=2*MIB)
   assert q['bytes']==row['bytes'] and q['sha256']==row['sha256'] and blob(path.read_bytes())==row['gitBlob'],name
  counts[str(repo)]=len(manifest)
 assert counts[str(BASELINE)]==289 and counts[str(REPO)]==r['sourceCount']==297 and counts[str(ORIGINAL_REFERENCE)]==292 and counts[str(ACCEPTED_CANDIDATE)]==294
 assert snapshot(ROOT,root=True)==r['rootBefore'] and snapshot(BASELINE)==r['baselineBefore']
 assert h(base64.b64decode(r['rootBefore']['status'],validate=True))=='3852ef91bbcba5f1bd20479010c7911185a6e10cac5f31082696dc3c819e79b3'
 for repo,prior in [(ORIGINAL_REFERENCE,r['originalReferenceBefore']),(ACCEPTED_CANDIDATE,r['acceptedCandidateBefore'])]:
  assert git('for-each-ref','--format=%(refname) %(objectname)',where=repo).decode()==prior['refs']
  index=P(git('rev-parse','--path-format=absolute','--git-path','index',where=repo).decode().strip())
  config=P(git('rev-parse','--path-format=absolute','--git-common-dir',where=repo).decode().strip())/'config'
  assert fs(index)==prior['indexSHA256'] and fs(config)==prior['configSHA256']
 proof.update(currentRootAndBaselineSnapshotsExact=True,currentOriginalReferenceAndAcceptedCandidateGitMetadataExact=True,exactSparseBaselineAbsences=24)
 refs=json.loads(INPUTS.read_bytes())['referenceInputs'];assert refs==r['referenceInputs'] and len(refs)==71
 assert sum(v['bytes'] for v in refs.values())==239563156
 assert set(r['verifiedTrackedReferences'])==set(refs) and sum(not row['alreadyTracked'] for row in refs.values())==37
 referenceTree={}
 for entry in git('ls-tree','-r','-z','HEAD','--',*sorted(refs)).split(b'\0'):
  if not entry:continue
  fields,name=entry.split(b'\t',1);mode,kind,oid=fields.decode().split();name=name.decode();safe_rel(name)
  assert mode=='100644' and kind=='blob' and name not in referenceTree
  referenceTree[name]=oid
 assert set(referenceTree)==set(refs)
 referenceProof={}
 for name,row in sorted(refs.items()):
  assert referenceTree[name]==row['gitBlob']
  original=P(row['sourcePath'])
  if row['alreadyTracked']:assert original==ROOT/name
  else:assert original==ORIGINAL_PHASE/'artifacts'/P(name).name
  observations=[]
  for path in (REPO/safe_rel(name),original,ACCEPTED_CANDIDATE/safe_rel(name)):
   s=path.lstat();assert stat.S_ISREG(s.st_mode) and not path.is_symlink() and path.resolve()==path and s.st_uid==501
   assert s.st_size==row['bytes'] and stat.S_IMODE(s.st_mode)==row['mode']==420
   digest=hashlib.sha256();gitDigest=hashlib.sha1(('blob '+str(s.st_size)+'\0').encode());size=0
   with path.open('rb') as stream:
    for chunk in iter(lambda:stream.read(65536),b''):budget();digest.update(chunk);gitDigest.update(chunk);size+=len(chunk)
   assert size==row['bytes'] and digest.hexdigest()==row['sha256'] and gitDigest.hexdigest()==row['gitBlob']
   observations.append({'path':str(path),'bytes':size,'sha256':digest.hexdigest(),'gitBlob':gitDigest.hexdigest(),'mode':stat.S_IMODE(s.st_mode)})
  referenceProof[name]={'alreadyTracked':row['alreadyTracked'],'currentCopies':observations}
 proof.update(referenceCount=71,referenceBytes=239563156,referenceInputsSHA256=h(json.dumps(refs,sort_keys=True).encode()),currentReferences=referenceProof)
 assert SOURCE.read_bytes()==raw and LEASE.read_bytes()==lease_raw
 proof.update(status='SOURCE_AND_INDEPENDENT_CLOSURE_VERIFIED',source=r['newSource'],sourceCount=r['sourceCount'],sourceManifestSHA256=h(json.dumps(r['sourceManifest'],sort_keys=True).encode()),actualCurrentSourceCounts=counts)
except BaseException as error:
 proof.update(status='SOURCE_CLOSURE_DIAGNOSTIC_ERROR',error=repr(error),traceback=traceback.format_exc())
finally:
 signal.setitimer(signal.ITIMER_REAL,0)
 proof['observerChildren']=list(RETIRED.values());proof['observerActivePIDs']=list(ACTIVE)
 proof['freshObserverChildren']=[observe(row['pid'],row['pgid']) for row in RETIRED.values()]
 assert not ACTIVE and all(row['retired'] and row['wait4ReapedExactOwnPID'] and not row['groupObservationAfterRetirement'] for row in RETIRED.values())
 proof.update(finished=now(),allOwnObserverGroupsClosed=True,kernelSelfPeak=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss,kernelChildPeak=CHILD_MAX_RSS)
 assert proof['kernelSelfPeak']+proof['kernelChildPeak']<=LIMIT
 data=(json.dumps(proof,indent=2,sort_keys=True)+'\n').encode()
 with OUT.open('xb') as f:f.write(data)
 assert OUT.read_bytes()==data
value={'status':proof['status'],'nativeInvocations':0,'proofPath':str(OUT),'proofBytes':len(data),'proofSHA256':h(data),'proofZ':base64.b64encode(zlib.compress(data,9)).decode(),'rawReceiptZ':base64.b64encode(zlib.compress(raw,9)).decode()}
if proof['status']=='SOURCE_AND_INDEPENDENT_CLOSURE_VERIFIED':
 freeze={'schema':'pinkha-hebrew-punctuation-source-freeze/1','qualifiedRoot':r['parents'][0],'parents':r['parents'],
  'referenceCount':71,'referenceBytes':239563156,'referenceInputsSHA256':proof['referenceInputsSHA256'],
  'source':r['newSource'],'repository':str(REPO),'receipt':str(SOURCE),'nativeAcceptanceNotInferred':True,
  'independentClosureVerified':True,'packageTrackedInputCount':r['sourceCount'],
  'files':[file_record(p) for p in (SOURCE,STAGE,SPEC,INPUTS,LEASE,OUT)]}
 frozen=(json.dumps(freeze,indent=2,sort_keys=True)+'\n').encode()
 with FREEZE.open('xb') as f:f.write(frozen)
 assert FREEZE.read_bytes()==frozen
 value.update(sourceFreezePath=str(FREEZE),sourceFreezeBytes=len(frozen),sourceFreezeSHA256=h(frozen),sourceFreezeZ=base64.b64encode(zlib.compress(frozen,9)).decode())
print(json.dumps(value))
sys.exit(0 if proof['status']=='SOURCE_AND_INDEPENDENT_CLOSURE_VERIFIED' else 125)
