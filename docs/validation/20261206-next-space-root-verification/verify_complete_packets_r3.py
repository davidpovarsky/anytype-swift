#!/usr/bin/env python3
"""Independent Root read-only SpaceRecency packet verification; source-only handoff.

Root owns execution and acceptance. Derived only for process/lifecycle mechanics
from reviewed PDF Root R3 SHA787c33cc. No native replay, fetch, checkout, merge,
cache mutation, foreign signal, or whole-archive/materialized binary buffer.
"""
import base64,collections,ctypes,datetime,errno,fcntl,gc,hashlib,io,json,math,os,pathlib,re,resource,selectors,signal,socket,stat,subprocess,sys,tarfile,time,zlib
P=pathlib.Path
ROOT_HEAD='1e640c7058d04649cd826a05cefc3258be79baf7'
NATIVE='0abb333723cb644c4a2903c156803700488eb616'
LEAF='573ce25eb99cd4447e4eb5849b11aac91f077009'
BASE=P('/Users/m1/builds/pinkha-next-space-recency-255b921a')
ROOT=P('/Users/m1/builds/pinkha-next-255b921a/color-cohort')
REPO=BASE/'source'
INPUT_ROOT=BASE/'coordination/root-independent-space-r3'
INPUT=INPUT_ROOT/'root-verifier-inputs.json'
PUBLIC=INPUT_ROOT/'root-independent-public-readback-r1.json'
OUT=BASE/'evidence/root-complete-verification-r3.json'
DOCS='docs/validation/20261206-next-space-recency/'
assert len(sys.argv)==1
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
  assert name not in rows and typ=='blob' and mode in ('100644','100755','120000'),(name,typ,mode)
  rows[name]={'gitMode':mode,'gitBlob':oid}
 return rows


def norm_node(row):
 typ=row['type'];assert typ in ('file','directory','symlink'),typ
 out={'type':typ,'mode':row['mode']}
 if typ=='file':out.update(bytes=row['bytes'],sha256=row['sha256'])
 elif typ=='symlink':out['target']=row['target']
 return out


def relative_nodes(rows,prefix):
 out={}
 for n,v in rows.items():
  if n==prefix:out['.']=norm_node(v)
  elif n.startswith(prefix+'/'):out[n[len(prefix)+1:]]=norm_node(v)
 return out


def manifest_nodes(rows,prefix,expected):
 assert relative_nodes(rows,prefix)=={n:norm_node(v) for n,v in expected.items()},prefix


def current_nodes(path):
 base=P(path);assert base.is_dir() and not base.is_symlink();out={}
 for p in [base,*sorted(base.rglob('*'))]:
  budget();name='.' if p==base else p.relative_to(base).as_posix();s=p.lstat();mode=stat.S_IMODE(s.st_mode)
  if stat.S_ISDIR(s.st_mode):v={'type':'directory','mode':mode}
  elif stat.S_ISREG(s.st_mode):v={'type':'file','mode':mode,'bytes':s.st_size,'sha256':fs(p)}
  elif stat.S_ISLNK(s.st_mode):v={'type':'symlink','mode':mode,'target':os.readlink(p)}
  else:raise AssertionError(('unsupported filesystem node',str(p)))
  out[name]=v
 return out


def walk_tests(value):
 if isinstance(value,dict):
  if value.get('nodeType')=='Test Case':yield value
  for x in value.values():yield from walk_tests(x)
 elif isinstance(value,list):
  for x in value:yield from walk_tests(x)


def numeric_observation(pid,pgid):
 assert isinstance(pid,int) and pid>0 and isinstance(pgid,int) and pgid>0
 row={'numericPID':pid,'numericPGID':pgid,'observationOnly':True,'signalAuthority':False}
 for key,n,fn in [('pidProbe',pid,os.kill),('groupProbe',pgid,os.killpg)]:
  try:fn(n,0);row[key]='PRESENT_OR_REUSED'
  except ProcessLookupError:row[key]='ESRCH'
  except PermissionError:row[key]='EPERM'
 row['numericGroup']=group(pgid)
 return row



INPUT_SHA='abb3c74dd8f1ab8f00d01c5ade09f5800f50caf2730a2856e9de0097c4f1f646'
PUBLIC_SHA='3d51452c29981627e5b03e3d01d3f37dee12a54f2dc91977bdf8838e443cbcfe'
REFUSAL_SHA='d547ef0cd779f97521613a0a26af9707ca1f2a9a84b95ba6a9dba2720a821b4a'
S=bound_json(INPUT,INPUT_SHA);PUB=bound_json(PUBLIC,PUBLIC_SHA)
REFUSAL=bound_json(INPUT_ROOT/'root-source-refusal-proof-r1.json',REFUSAL_SHA)
assert S['nativeSource']==NATIVE and S['deliveryLeaf']==LEAF and PUB['leaf']==LEAF
assert PUB['root']==ROOT_HEAD and PUB['native']==NATIVE
assert len(PUB['files'])==len(S['publicDocuments'])==8
PUBLIC_BYTES={}
for expected,actual in zip(S['publicDocuments'],PUB['files']):
 assert all(actual[k]==v for k,v in expected.items())
 raw=actual['content'].encode();assert len(raw)==actual['bytes'] and h(raw)==actual['sha256']
 assert blob(raw)==actual['gitBlob']==actual['gitHubReturnedBlob']
 PUBLIC_BYTES[actual['repositoryPath']]=raw
D=read_json_bytes(PUBLIC_BYTES[DOCS+'delivery.json'])
assert h(PUBLIC_BYTES[DOCS+'delivery.json'])==S['publicDelivery']['sha256']
assert D['nativeSource']==NATIVE and D['baselineSource']==S['baselineSource']
assert D['caseMapping']==read_json_bytes(PUBLIC_BYTES[DOCS+'actual-case-mapping.json'])
assert PUB['leafCompare']['status']=='ahead' and PUB['leafCompare']['ahead_by']==1 and PUB['leafCompare']['behind_by']==0
assert PUB['leafCompare']['merge_base_commit']['sha']==NATIVE
assert {x['filename'] for x in PUB['leafCompare']['files']}==set(PUBLIC_BYTES)
assert all(x['status']=='added' for x in PUB['leafCompare']['files'])
assert PUB['rootCompare']['merge_base_commit']['sha']=='e57f1c8a285f48cc01b2230bca735d9894173aea'
assert {x['filename'] for x in PUB['rootCompare']['files'] if not x['filename'].startswith(DOCS)}=={D['scope']['product'],D['scope']['fixture']}
assert REFUSAL['status']=='PASS_COMPLETE_HISTORICAL_NO_DISPATCH_CUSTODY'
assert len(REFUSAL['all39MembersVerified'])==39 and REFUSAL['nativeRuns']==0 and REFUSAL['nativeReplay'] is False
assert REFUSAL['archiveSHA256']==S['sourceRefusalArchive']['archive']['sha256']
assert REFUSAL['actualSourceReceiptSHA256']==S['sourceRefusalArchive']['actualSourceReceiptSHA256']
assert REFUSAL['independentClosureSHA256']==S['sourceRefusalArchive']['independentZeroLeaseClosureSHA256']
assert not OUT.exists()
ROOT_BEFORE=snapshot_root()
assert ROOT_BEFORE['statusEntries']==19 and ROOT_BEFORE['statusSHA256']=='3852ef91bbcba5f1bd20479010c7911185a6e10cac5f31082696dc3c819e79b3'
SOURCE_BEFORE=repo_snapshot(REPO,NATIVE)
DEPS_BEFORE={q['head']:repo_snapshot(P(q['path']),q['head']) for q in S['actualLiveDependencyCheckouts']}
DEPENDENCY_PATHS={q['head']:P(q['path']) for q in S['actualLiveDependencyCheckouts']}
METHODS=[x['nativeIdentifier'] for x in D['caseMapping']]
assert len(METHODS)==len(set(METHODS))==9
KEEP_PHASE={'receipt.json','actual-cases.json','xcresult-summary.stdout','xcresult-tests.stdout','native.stdout','native.stderr',
 'original-source-copy-manifest.json','source-inputs-before.json','source-inputs-after.json',
 'component-source-manifest.json','component-inputs-before.json','dependency-inputs-before.json','dependency-inputs-after.json',
 'dependency-artifacts-before.json','dependency-artifacts-after.json','native-products-manifest.json','xcresult-manifest.json','resolved-pin.json'}
def want(name):
 if name.startswith('phase/') and name[6:] in KEEP_PHASE:return True
 if name.startswith(('phase/original-source/','phase/component-inputs/')):return True
 if name.startswith('metadata/'):
  tail=name[9:];return '/' not in tail or tail.startswith('native-attachments/')
 return False
def scan_space(packet):
 path=regular(packet['archive']['path'],packet['archive']['sha256'])
 assert path.stat().st_size==packet['archive']['bytes']
 expected=bound_json(packet['archiveManifest']['path'],packet['archiveManifest']['sha256'],8*1024**2)
 assert len(expected)==packet['archive']['members'];rows={};kept={};retained=0
 with tarfile.open(path,'r|gz') as t:
  for m in t:
   budget();name=m.name;safe_rel(name)
   assert name not in rows and name in expected and (name in ('phase','metadata') or name.startswith(('phase/','metadata/'))),name
   row={'mode':m.mode}
   if m.isdir():assert m.size==0;row['type']='directory'
   elif m.issym():
    assert m.size==0 and not P(m.linkname).is_absolute()
    row.update(type='symlink',target=m.linkname,gitBlob=blob(m.linkname.encode()))
   else:
    assert m.isfile() and not m.islnk() and m.size==expected[name]['bytes'],name
    keep=want(name);assert not keep or m.size<=8*1024**2,(name,'metadata cap')
    sha=hashlib.sha256();oid=hashlib.sha1(('blob '+str(m.size)+'\0').encode());parts=[];size=0
    with t.extractfile(m) as f:
     for chunk in iter(lambda:f.read(65536),b''):
      sha.update(chunk);oid.update(chunk);size+=len(chunk)
      if keep:parts.append(chunk)
      budget()
    assert size==m.size;row.update(type='file',bytes=size,sha256=sha.hexdigest(),gitBlob=oid.hexdigest())
    if keep:
     retained+=size;assert retained<=32*1024**2
     kept[name]=b''.join(parts)
   assert norm_node(row)==norm_node(expected[name]),name
   rows[name]=row
 assert set(rows)==set(expected)
 assert sum(n=='phase' or n.startswith('phase/') for n in rows)==packet['archive']['phaseMembers']
 return rows,kept
def j(kept,name):return read_json_bytes(kept[name],8*1024**2)
def bind_source(rows,items,prefix,revision,where,whole=False):
 tree=git_nodes(revision,where,None if whole else list(items));assert set(tree)==set(items)
 for name,row in items.items():
  safe_rel(name);actual=rows[prefix+name]
  assert row['type'] in ('file','symlink') and actual['type']==row['type'],name
  assert actual['gitBlob']==row['gitBlob']==tree[name]['gitBlob'] and row['gitMode']==tree[name]['gitMode'],name
  assert bool(actual['mode']&0o111)==(tree[name]['gitMode']=='100755') or row['type']=='symlink',name
  if row['type']=='file':assert (actual['bytes'],actual['sha256'])==(row['bytes'],row['sha256']),name
  else:assert actual['target']==row['target'] and tree[name]['gitMode']=='120000',name
 return tree
def bind_live(root,items):
 for name,row in items.items():
  p=P(root)/safe_rel(name);st=p.lstat()
  if row['type']=='file':
   assert stat.S_ISREG(st.st_mode) and not p.is_symlink() and st.st_size==row['bytes'] and fs(p)==row['sha256'],str(p)
   assert bool(st.st_mode&0o111)==(row['gitMode']=='100755')
  else:assert stat.S_ISLNK(st.st_mode) and os.readlink(p)==row['target'] and blob(os.readlink(p).encode())==row['gitBlob']
def fixture_methods(raw):
 return ['SpaceRecencyStorageTests/'+n+'()' for n in re.findall(r'^\s+func (test\w+)\(\)',raw.decode(),re.M)]
def witness_proof(rows,kept,phase):
 bindings=j(kept,'metadata/actual-defaults-witnesses.json');items=j(kept,'metadata/native-attachments/manifest.json')
 assert len(items)==9 and {x['testIdentifier'] for x in items}==set(METHODS)
 exported=[(r['testIdentifier'],a) for r in items for a in r['attachments']]
 files={a['exportedFileName'] for _,a in exported}
 assert len(files)==len(exported)==34+phase['nativeIssueDescriptions']
 actualFiles={n[len('metadata/native-attachments/'):] for n,v in rows.items() if n.startswith('metadata/native-attachments/') and v['type']=='file'}
 assert files|{'manifest.json'}==actualFiles;owners={};issues=[];witnessCount=encodedCount=0
 for test,a in exported:
  name=a['exportedFileName'];safe_rel(name);assert '/' not in name
  raw=kept['metadata/native-attachments/'+name];human=a['suggestedHumanReadableName']
  row={'file':name,'bytes':len(raw),'sha256':h(raw),'originalAttachment':a}
  if human=='Complete Issue Description.txt':
   assert a['isAssociatedWithFailure'] is True
   issues.append({'test':test,'file':name,'sha256':h(raw),'bytes':len(raw)});continue
  match=re.fullmatch(r'original-defaults-([0-9A-F-]{36})-(before|after)(-witness)?_[0-9]+_[0-9A-F-]{36}\.(txt|json)',human)
  assert match,human;owner,stage,witness,extension=match.groups()
  assert re.fullmatch(r'[0-9A-F]{8}(?:-[0-9A-F]{4}){3}-[0-9A-F]{12}',owner)
  record=owners.setdefault(owner,{'test':test,'before':{},'after':{}});assert record['test']==test;target=record[stage]
  if witness:
   assert extension=='txt' and 'witness' not in target
   fields=dict(line.split('=',1) for line in raw.decode().splitlines())
   assert set(fields)=={'key','owner','phase','workersDrained','completedWorkers','originalEncodedValuePresent'}
   assert fields['owner']==owner and fields['key']=='PinkhaTests.SpaceRecency.'+owner and fields['phase']==stage
   assert fields['workersDrained']=='true' and fields['originalEncodedValuePresent'] in ('true','false')
   row['fields']=fields;target['witness']=row;witnessCount+=1
  else:
   assert extension=='json' and 'encoded' not in target
   def pairs(values):
    assert len(values)==len({k for k,v in values});return dict(values)
   value=json.loads(raw,object_pairs_hook=pairs)
   assert isinstance(value,dict) and all(isinstance(k,str) and type(v) in (int,float) and math.isfinite(v) for k,v in value.items())
   row.update(decodedEntries=len(value),decoded=value);target['encoded']=row;encodedCount+=1
 assert len(owners)==10 and witnessCount==20 and encodedCount==14 and len(issues)==phase['nativeIssueDescriptions']
 byTest={}
 for owner,row in owners.items():
  byTest.setdefault(row['test'],[]).append(owner);case=next(x for x in D['caseMapping'] if x['nativeIdentifier']==row['test'])
  for stage in ('before','after'):
   assert ('encoded' in row[stage])==(row[stage]['witness']['fields']['originalEncodedValuePresent']=='true')
  assert row['before']['witness']['fields']['completedWorkers']=='0'
  assert int(row['after']['witness']['fields']['completedWorkers'])==case.get('completedWorkers',0)
  if 'expectedEntries' in case:assert row['after']['encoded']['decodedEntries']==case['candidateEntries' if phase['name']=='candidate-r1' else 'baselineEntries']
 assert set(byTest)==set(METHODS)
 assert all(len(v)==(2 if 'testSeparateOriginalStorageKeysRemainIsolated' in k else 1) for k,v in byTest.items())
 assert bindings['owners']==owners and bindings['byTest']==byTest
 assert bindings['witnessCount']==20 and bindings['encodedCount']==14 and bindings['nativeIssueDescriptions']==issues
 assert bindings['allActualWorkersDrained'] is True and bindings['unrelatedDefaultsRead'] is False and bindings['fixtureSourceUnchanged'] is True
 return {'owners':owners,'nativeIssues':issues,'witnessCount':20,'encodedCount':14,'instances':10}

proof={'schema':'pinkha-root-space-complete-verification/1','started':datetime.datetime.now(datetime.timezone.utc).isoformat(),
 'source':NATIVE,'publicLeaf':LEAF,'qualifiedRoot':ROOT_HEAD,'nativeReplay':False,'packets':[],
 'publicReadbackSHA256':PUBLIC_SHA,'inputMapSHA256':INPUT_SHA,'sourceRefusalProof':REFUSAL}
baselineFixture=baselineModules=baselineDependencies=baselineArtifacts=baselineController=None
candidateSource=candidateDependencies=candidateComponent=candidateComponentInputs=None
for phase in D['phases']:
 budget();name=phase['name'];candidate=name=='candidate-r1';rows,kept=scan_space(phase)
 seal=bound_json(phase['seal']['path'],phase['seal']['sha256'],8*1024**2)
 assert seal['archive']==phase['archive'] and seal['manifestSHA256']==phase['archiveManifest']['sha256']
 assert seal['source']==phase['source'] and seal['testsRun']==9 and seal['nativeExit']==phase['nativeExit']
 assert seal['actualCounts']==phase['actualCounts'] and seal['sourceInputs']==phase['sourceInputs'] and seal['dependencyInputs']==1028
 assert seal['originalLocalModuleInputs']==68 and seal['sourceUnchanged'] is seal['noCacheMutation'] is seal['noNativeReplay'] is True
 manifest_nodes(rows,'phase',j(kept,'metadata/phase-manifest.json'))
 for filename,binding in phase['files'].items():
  data=kept['phase/'+filename];assert len(data)==binding['bytes'] and h(data)==binding['sha256']
  parsed=j(kept,'phase/'+filename);assert len(parsed)==binding['count']
 raw=j(kept,'phase/receipt.json');summary=j(kept,'phase/xcresult-summary.stdout');tree=j(kept,'phase/xcresult-tests.stdout')
 assert raw['schema']=='pinkha-original-space-recency-native/1' and raw['attempt']==name and raw['source_sha']==phase['source']
 assert raw['agent_id']==D['owner']['agent'] and raw['conversation_id']==D['owner']['conversation'] and raw['run']==D['owner']['run']
 assert raw['controller_sha256']==phase['controllerSHA256']
 assert raw['tests_run']==9 and raw['native_exit_code']==raw['controller_exit_code']==phase['nativeExit'] and raw['resolve_exit_code']==0
 assert raw['actual_counts']==phase['actualCounts'] and {k:summary[k] for k in phase['actualCounts']}==phase['actualCounts']
 for key in ('source_stable','component_stable','dependencies_stable','dependency_artifacts_stable','custody_sealed','cache_reuse_safe','all_owned_processes_closed'):assert raw[key] is True,key
 assert raw['source_input_count']==phase['sourceInputs'] and raw['original_module_file_count']==68 and raw['dependency_input_count']==1028
 assert raw['expected_case_names']==METHODS and raw['case_names_reconciled'] is True
 actual=j(kept,'phase/actual-cases.json');nodes=list(walk_tests(tree));assert len(actual)==len(nodes)==9
 expected={c['nativeIdentifier']:c['candidateResult' if candidate else 'baselineResult'] for c in D['caseMapping']}
 assert {n['nodeIdentifier']:n['result'] for n in nodes}==expected
 byNode={n['nodeIdentifier']:n for n in nodes}
 for row in actual:
  assert row['sourceCase']==row['nativeIdentifier'] and row['result']==expected[row['sourceCase']]
  assert row['nativeNode']==byNode[row['sourceCase']]
 log=kept['phase/native.stdout'].decode()
 starts=re.findall(r"^Test Case '-\[OriginalSpaceRecencyComponentTests\.SpaceRecencyStorageTests (test\w+)\]' started\.$",log,re.M)
 endings=re.findall(r"^Test Case '-\[OriginalSpaceRecencyComponentTests\.SpaceRecencyStorageTests (test\w+)\]' (passed|failed) \([^\n]+\)\.$",log,re.M)
 assert len(starts)==len(endings)==9
 assert ['SpaceRecencyStorageTests/'+m+'()' for m in starts]==METHODS
 assert ['SpaceRecencyStorageTests/'+m+'()' for m,result in endings]==METHODS
 assert all(result==expected['SpaceRecencyStorageTests/'+m+'()'].lower() for m,result in endings)
 totals=re.findall(r'Executed (\d+) tests?, with (\d+) failures? \((\d+) unexpected\)',log)
 assert totals and set(totals)=={('9',str(phase['rawAssertionFailures']),'0')}
 assertionCount=len(re.findall(r'^.*: error: -\[OriginalSpaceRecencyComponentTests\.SpaceRecencyStorageTests ',log,re.M))
 assert assertionCount==phase['rawAssertionFailures'] and len(summary['testFailures'])==phase['actualCounts']['failedTests']
 source=j(kept,'phase/source-inputs-before.json')
 assert source==j(kept,'phase/source-inputs-after.json') and len(source)==phase['sourceInputs']
 sourceCopy=j(kept,'phase/original-source-copy-manifest.json');manifest_nodes(rows,'phase/original-source',sourceCopy)
 assert {n for n,v in sourceCopy.items() if v['type'] in ('file','symlink')}==set(source)
 bind_source(rows,source,'phase/original-source/',phase['source'],REPO)
 modules={n:v for n,v in source.items() if n.startswith(('Modules/AnytypeCore/','Modules/Logger/','Modules/AppTarget/'))}
 assert len(modules)==68
 fullModuleTree=git_nodes(phase['source'],REPO,['Modules/AnytypeCore','Modules/Logger','Modules/AppTarget'])
 assert set(fullModuleTree)==set(modules)
 provenance=raw['component_provenance']
 assert provenance['entireOriginalFilesCopiedWithoutAdaptation'] is provenance['originalLocalPackagesConsumedInPlace'] is True
 originalModules=provenance['originalModules']
 assert originalModules['trackedFileCount']==68 and originalModules['compiledTargetMembershipExact'] is originalModules['originalPackageManifestsUnchanged'] is True
 assert set(originalModules['files'])==set(modules)
 for n,v in originalModules['files'].items():assert all(modules[n][k]==value for k,value in v.items())
 deps=j(kept,'phase/dependency-inputs-before.json');assert deps==j(kept,'phase/dependency-inputs-after.json')
 assert set(deps)==set(DEPENDENCY_PATHS) and sum(len(v['files']) for v in deps.values())==1028
 assert sum(v['type']=='symlink' for d in deps.values() for v in d['files'].values())==2
 for revision,dependency in deps.items():
  assert dependency['path']==str(DEPENDENCY_PATHS[revision])
  bind_source(rows,dependency['files'],'phase/original-dependencies/'+revision+'/',revision,DEPENDENCY_PATHS[revision],whole=True)
 artifacts=j(kept,'phase/dependency-artifacts-before.json');assert artifacts==j(kept,'phase/dependency-artifacts-after.json')
 assert artifacts['present'] is True
 manifest_nodes(rows,'phase/original-dependency-artifacts',artifacts['manifest'])
 assert sum(v['type']=='file' for v in artifacts['manifest'].values())==87
 product=source[D['scope']['product']];fixture=source[D['scope']['fixture']]
 assert product['gitBlob']==D['product']['candidateBlob' if candidate else 'baselineBlob']
 assert product['sha256']==D['product']['candidateSHA256' if candidate else 'baselineSHA256']
 assert fixture['gitBlob']==D['fixture']['blob'] and fixture['sha256']==D['fixture']['sha256'] and fixture['bytes']==13045
 assert source[D['originalStorage']['path']]['gitBlob']==D['originalStorage']['blob']
 fixtureRaw=kept['phase/original-source/'+D['scope']['fixture']]
 assert sorted(fixture_methods(fixtureRaw))==METHODS
 for k in ('product','fixture'):
  q=provenance[k];assert q['originalPath']==D['scope'][k]
  assert q['gitBlob']==source[q['originalPath']]['gitBlob'] and q['sha256']==source[q['originalPath']]['sha256']
 component=j(kept,'phase/component-source-manifest.json');manifest_nodes(rows,'phase/component-inputs',component)
 componentInputs=j(kept,'phase/component-inputs-before.json')
 assert componentInputs==raw['component_input_manifest'] and len(componentInputs)==3 and len(component)==9
 assert {n for n,v in component.items() if v['type']=='file'}==set(componentInputs)|{'Package.resolved'}
 for relative,item in componentInputs.items():
  row=rows['phase/component-inputs/'+relative]
  assert row['bytes']==item['bytes'] and row['sha256']==item['sha256'] and row['gitBlob']==item['gitBlob']
  originals=[n for n,v in source.items() if v['type']=='file' and v['gitBlob']==row['gitBlob']]
  assert originals,(relative,'component whole-file original provenance')
  if P(relative).name=='SpaceRecencyStorage.swift':assert D['scope']['product'] in originals
  elif P(relative).name=='SpaceRecencyStorageTests.swift':assert D['scope']['fixture'] in originals
  elif relative=='Package.swift':assert row['sha256']==D['route']['componentManifestSHA256']
  else:raise AssertionError(('unexpected component input',relative))
 pin=j(kept,'phase/resolved-pin.json');assert pin==raw['resolved_pin'] and pin['createdByActualOriginalXcodeResolver'] is pin['allThreeRevisionsMatchOriginalApp'] is True
 pinBytes=kept['phase/component-inputs/Package.resolved'];assert json.loads(pinBytes)==pin['value'] and h(pinBytes)==pin['sha256']
 assert {v['state']['revision'] for v in pin['value']['pins']}==set(DEPENDENCY_PATHS)
 appPin=provenance['originalAppPin']
 assert source[appPin['path']]['gitBlob']==appPin['gitBlob'] and source[appPin['path']]['sha256']==appPin['sha256']
 assert {x['identity']:x for x in pin['value']['pins']}==appPin['consumedPins']
 controller=kept['phase/original-source/'+DOCS+'run_original_catalyst.py'];assert h(controller)==phase['controllerSHA256']
 assert len([n for n,v in source.items() if v.get('sha256')==D['route']['generatorSHA256']])==1
 if not candidate:
  baselineFixture=fixtureRaw;baselineModules=modules;baselineDependencies=deps;baselineArtifacts=artifacts;baselineController=controller
 else:
  assert fixtureRaw==baselineFixture and modules==baselineModules and deps==baselineDependencies and artifacts==baselineArtifacts
  assert controller.count(b'OWN_DISK, OWN_MEMORY = 1024*MIB, 2*GIB')==1
  assert controller.replace(b'OWN_DISK, OWN_MEMORY = 1024*MIB, 2*GIB',b'OWN_DISK, OWN_MEMORY = 2560*MIB, 2*GIB')==baselineController
  candidateSource=source;candidateDependencies=deps;candidateComponent=component;candidateComponentInputs=componentInputs
 for manifestName,prefix,key,rawKey in [('native-products-manifest.json','phase/native-products','products','native_products'),('xcresult-manifest.json','phase/SpaceRecencyStorage.xcresult','xcresult','xcresult_custody')]:
  manifest=j(kept,'phase/'+manifestName)
  assert len(manifest)==phase[key]['members'] and h(kept['phase/'+manifestName])==phase[key]['manifestSHA256']
  manifest_nodes(rows,prefix,manifest);assert raw[rawKey]==phase[key] and seal[key]==phase[key]
  assert current_nodes(phase[key]['path'])=={n:norm_node(v) for n,v in manifest.items()}
 commands=raw['commands'];closed=raw['owned_process_closure']
 assert len(commands)==len(closed)==40 and len({x['label'] for x in closed})==40
 byLabel={x['label']:x for x in closed};observed=[]
 for command in commands:
  closure=byLabel[command['label']]
  assert command['pid']==command['pgid']==closure['pid']==closure['pgid'] and command['exit']==closure['exit']
  for k in ('parentReaped','pidAbsent','groupAbsent','exactOriginalArgvExecSamePID','launchMaskRestoredBeforeOriginalExec'):assert command[k] is True
  assert closure['parentReaped'] is closure['historicallyClosed'] is closure['pidAbsent'] is closure['groupAbsent'] is True and closure['futureSignalAuthority'] is False
  observed.append(numeric_observation(command['pid'],command['pgid']))
 wrapperRaw=kept['metadata/'+name+'-launch.json'];wrapper=read_json_bytes(wrapperRaw,8*1024**2);expectedPhase=S['phaseSpecBindings'][name]
 assert wrapper['source']==phase['source'] and wrapper['controllerSHA256']==expectedPhase['controllerSHA256'] and wrapper['specSHA256']==expectedPhase['specSHA256']
 assert wrapper['exactControllerArgv']==expectedPhase['exactControllerArgv']
 assert wrapper['controllerPID']==expectedPhase['controllerPID'] and wrapper['wrapperPID']==expectedPhase['wrapperPID']
 assert wrapper['exitCode']==phase['nativeExit'] and wrapper['allOriginalProcessesClosed'] is True and wrapper['originalChildClosureCount']==40
 assert wrapper['nativeReceipt']['sha256']==h(kept['phase/receipt.json'])
 assert wrapper['nativeResult']['actual_counts']==phase['actualCounts'] and wrapper['nativeResult']['native_exit_code']==phase['nativeExit']
 for k in ('controller','wrapper'):observed.append(numeric_observation(wrapper[k+'PID'],wrapper[k+'PGID']))
 export=j(kept,'metadata/'+name+'-attachment-export.json')
 assert export['exit']==0 and export['parentReaped'] is export['pidAbsent'] is export['groupAbsent'] is True and export['nativeReplay'] is False
 observed.append(numeric_observation(export['pid'],export['pgid']));leases=[]
 for key in ('nativeLease','wrapperLease'):
  item=phase[key];leaseBytes=kept['metadata/'+P(item['path']).name];assert h(leaseBytes)==item['sha256'];lease=read_json_bytes(leaseBytes,8*1024**2)
  assert lease['state']=='finished' and lease['closure_state']=='verified' and lease['closure_pending'] is False
  assert lease['agent_id']==D['owner']['agent'] and lease['conversation_id']==D['owner']['conversation'] and lease['run']==D['owner']['run']
  assert lease['exit_code']==phase['nativeExit'] and regular(item['path']).read_bytes()==leaseBytes;leases.append(item)
 independent=phase['independentClosure']
 assert h(kept['metadata/'+P(independent['path']).name])==independent['sha256'] and fs(independent['path'])==independent['sha256']
 witness=witness_proof(rows,kept,phase)
 proof['packets'].append({'phase':name,'source':phase['source'],'archive':phase['archive'],'manifestSHA256':phase['archiveManifest']['sha256'],
  'allNodes':rows,'sourceInputs':source,'originalLocalModuleInputs':68,'dependencyInputs':1028,'dependencySymlinks':2,
  'actualProtocArtifactFiles':87,'allSourceAndDependencyGitBlobsBound':True,'actualCounts':raw['actual_counts'],
  'nativeExit':raw['native_exit_code'],'rawAssertionFailures':assertionCount,'actualCases':actual,'nativeWitnesses':witness,
  'originalOwnedCommands':commands,'originalOwnedClosure':closed,'historicalNumericObservationsOnly':observed,
  'leases':leases,'independentClosure':independent,'fixtureWholeFileSHA256':h(fixtureRaw)})
 del kept,rows,raw,summary,tree;gc.collect();budget()
assert len(proof['packets'])==2 and candidateSource is not None
bind_live(REPO,candidateSource)
for revision,entry in candidateDependencies.items():bind_live(DEPENDENCY_PATHS[revision],entry['files'])
componentRoot=P(S['actualLiveComponent'])
ownerPath=regular(componentRoot/'.original-component-owner.json','3126445115b6d030875934259801cc9eeca1f48f109dbd388b2e6e6bbc6c99b1',8192)
ownerBytes=ownerPath.read_bytes();owner=json.loads(ownerBytes)
assert owner['schema']=='pinkha-original-space-recency-component/1' and owner['source']==NATIVE and owner['cohort']=='candidate9'
assert owner['agent_id']==D['owner']['agent'] and owner['conversation_id']==D['owner']['conversation'] and owner['root']==str(componentRoot)
assert owner['files']==candidateComponentInputs
# The original generator owns a marker and Xcode's .swiftpm support directory.
# Bind these separately; they were never part of the sealed nine-node source copy.
top={p.name:{'mode':stat.S_IMODE(p.lstat().st_mode),'kind':'directory' if p.is_dir() else 'file','symlink':p.is_symlink()} for p in componentRoot.iterdir()}
assert set(top)=={'.original-component-owner.json','.swiftpm','Package.swift','Package.resolved','Sources','Tests'}
assert all(not row['symlink'] for row in top.values()) and top['.swiftpm']['kind']=='directory'
liveInputs={}
for name in ('.','Package.swift','Package.resolved'):
 p=componentRoot if name=='.' else componentRoot/name;st=p.lstat()
 if name=='.':
  assert stat.S_ISDIR(st.st_mode) and not p.is_symlink() and p.resolve()==p and st.st_uid==501
  actual={'type':'directory','mode':stat.S_IMODE(st.st_mode)}
  # The collector created its separate container; directory modes are not Git blobs.
  # Its sealed mode is already verified against the archive, not equated to this live root.
 else:
  regular(p);actual={'type':'file','mode':stat.S_IMODE(st.st_mode),'bytes':st.st_size,'sha256':fs(p)}
  assert actual==norm_node(candidateComponent[name]),name
 liveInputs[name]=actual
for prefix in ('Sources','Tests'):
 expected={'.':norm_node(candidateComponent[prefix])}
 expected.update({name[len(prefix)+1:]:norm_node(row) for name,row in candidateComponent.items() if name.startswith(prefix+'/')})
 observed=current_nodes(componentRoot/prefix);assert observed==expected,prefix
 liveInputs[prefix]=observed
assert fs(ownerPath)==h(ownerBytes)
proof['liveComponent']={'owner':owner,'ownerSHA256':h(ownerBytes),'ownerBytes':len(ownerBytes),'exactSourceAndTestMembership':liveInputs,'originalSupportTopLevel':top,'supportContentsUnchangedByVerifier':True}
assert current_nodes(baselineArtifacts['path'])=={n:norm_node(v) for n,v in baselineArtifacts['manifest'].items()}
sourceAfter=repo_snapshot(REPO,NATIVE);depsAfter={q['head']:repo_snapshot(P(q['path']),q['head']) for q in S['actualLiveDependencyCheckouts']}
assert sourceAfter==SOURCE_BEFORE and depsAfter==DEPS_BEFORE
locks=[]
for name in S['ownedLocks']:
 p=regular(name);before=(p.stat().st_size,fs(p));fd=os.open(p,os.O_RDONLY)
 try:
  fcntl.flock(fd,fcntl.LOCK_EX|fcntl.LOCK_NB);locks.append({'path':name,'available':True,'openedReadOnly':True,'bytes':before[0],'sha256':before[1]})
 finally:fcntl.flock(fd,fcntl.LOCK_UN);os.close(fd)
 assert before==(p.stat().st_size,fs(p))
assert len(locks)==3;rootAfter=snapshot_root();assert rootAfter==ROOT_BEFORE
assert fs(INPUT)==INPUT_SHA and fs(PUBLIC)==PUBLIC_SHA and fs(INPUT_ROOT/'root-source-refusal-proof-r1.json')==REFUSAL_SHA
budget();assert not ACTIVE and all(v['retired'] and v['wait4ReapedExactOwnPID'] and not v['groupObservationAfterRetirement'] for v in RETIRED.values())
proof.update(status='PASS_READ_ONLY_COMPONENT_CUSTODY',finished=datetime.datetime.now(datetime.timezone.utc).isoformat(),
 seconds=time.monotonic()-START,rootBefore=ROOT_BEFORE,rootAfter=rootAfter,sourceBefore=SOURCE_BEFORE,sourceAfter=sourceAfter,
 dependenciesBefore=DEPS_BEFORE,dependenciesAfter=depsAfter,locks=locks,ownGitRetired=RETIRED,ownGitActive=[],
 sourceAndCacheInputsUnchanged=True,nativeReplay=False,fullAppRuntime='NOT_RUN',
 kernelSelfMaximumRSS=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss,maximumIndividualGitKernelRSS=CHILD_MAX_RSS,
 sampledOwnedGitGroupRSSPeak=CHILD_SAMPLE_PEAK,memoryBoundBytes=LIMIT,totalDeadlineSeconds=300,
 metricsAreNotSimultaneousPhysicalPeak=True,ownershipOfForeignResourcesReleased=False)
with OUT.open('x') as f:json.dump(proof,f,ensure_ascii=False,indent=2,sort_keys=True);f.write('\n')
signal.setitimer(signal.ITIMER_REAL,0);digest=hashlib.sha256()
with OUT.open('rb') as f:
 for b in iter(lambda:f.read(65536),b''):digest.update(b)
print(json.dumps({'status':proof['status'],'path':str(OUT),'bytes':OUT.stat().st_size,'sha256':digest.hexdigest(),
 'actualCandidateMethods':9,'baselinePassed':5,'baselineFailed':4,'baselineAssertions':5,
 'nativeArchiveNodes':sum(p['archive']['members'] for p in D['phases']),'sourceRefusalNodes':39,
 'ownRetiredGitChildren':len(RETIRED),'nativeReplay':False},sort_keys=True))
