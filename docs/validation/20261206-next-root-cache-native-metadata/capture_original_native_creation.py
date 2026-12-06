#!/usr/bin/env python3
"""Read exact original Darwin creation times. No original-cache mutation."""
import ctypes,datetime,fcntl,hashlib,json,os,pathlib,resource,signal,socket,stat,sys,time,traceback
P=pathlib.Path;MIB=1024**2
HOST="b9c3396a-d75c-4700-870e-9cb7387c97ae"
CONV="conv-255b921ab603498188a57fe1ea49dfdb";AGENT="agent-47d24eb4e77347f6a89ad79ed46edd17"
BASE=P("/Users/m1/builds/pinkha-next-upload-255b921a")
ROOTS=[P("/Users/m1/caches/managed/derived/cdb7978a3a46d6dd87d9f957"),P("/Users/m1/caches/managed/packages/0d3530f4b5b78796325dfa38")]
INV=BASE/"evidence/closed-cache-full-inventory-20261206-1505-r2.json"
BIRTH=BASE/"evidence/closed-cache-native-birthtimes-20261206-1558.json"
INV_SHA="4048f915aecb0ecaeb04ff37d4199cfbd8a8d549e35fd32713fecec5f9a4ae61"
BIRTH_SHA="cf3413a69a39a4213855e4ed89cc616c4dcc795fcf86ed110b8cd0ee1a3b8cfe"
LOCKS=[P("/Users/m1/.local/state/mac-storage/locks/2e508226c634574c4508ce70.workspace.lock"),P("/Users/m1/.local/state/mac-storage/locks/0d3530f4b5b78796325dfa38.packages.lock"),BASE/"native-cache.lock"]
OUTPUT=BASE/"evidence/closed-cache-native-creation-timespec-r2.json"
RECEIPT=BASE/"evidence/closed-cache-native-creation-timespec-r2-receipt.json"
LEASE=P("/Users/m1/.local/state/mac-storage/leases/pinkha-next-root-native-crtime-capture-r2.json")
SDK=P("/Applications/Xcode.app/Contents/Developer/Platforms/MacOSX.platform/Developer/SDKs/MacOSX.sdk/usr/include")
HEADERS={
"sys/attr.h":"5118b9245bc932bc32dcc60084b1e40d70bb5479a360b31cdbf188ef866deefe",
"sys/_types/_timespec.h":"3314f260a6b3ce09c02df185ba2253577b2a268dac05d3cad55f76bb3e8019e8",
"arm/_types.h":"4f0bde85f9a41cc7d30fff22ebd7e8f4eb206a55a926eda012a2e7481e3524fa",
"unistd.h":"8d535079658f063bcef358ef4c1c1b52b8e88dacfc22cbf4db0f6bf8abe40637"}
def now():return datetime.datetime.now(datetime.timezone.utc).isoformat()
def sha(p):return hashlib.sha256(P(p).read_bytes()).hexdigest()
def sig(s):return [s.st_dev,s.st_ino,s.st_mode,s.st_uid,s.st_gid,s.st_size,s.st_mtime_ns,s.st_ctime_ns,s.st_nlink]
def own_directory(p):
 p=P(p);s=p.lstat()
 assert stat.S_ISDIR(s.st_mode) and not p.is_symlink() and p.resolve()==p and s.st_uid==501,str(p)
def exact_read(p,expected,maximum):
 s=p.lstat();assert stat.S_ISREG(s.st_mode) and not p.is_symlink() and p.resolve()==p and s.st_uid==501 and s.st_size<=maximum
 raw=p.read_bytes();assert sig(s)==sig(p.lstat()) and hashlib.sha256(raw).hexdigest()==expected
 return json.loads(raw)
def atomic_new(p,value):
 assert not os.path.lexists(p)
 raw=(json.dumps(value,sort_keys=True,separators=(",",":"))+"\n").encode()
 assert len(raw)<16*MIB
 with p.open("xb") as f:f.write(raw);f.flush();os.fsync(f.fileno())
 return {"path":str(p),"bytes":len(raw),"sha256":hashlib.sha256(raw).hexdigest()}
def update_lease(v):
 tmp=LEASE.with_name(LEASE.name+".next")
 with tmp.open("x") as f:json.dump(v,f,sort_keys=True);f.write("\n");f.flush();os.fsync(f.fileno())
 os.replace(tmp,LEASE)
def interrupted(signum,frame):raise RuntimeError("Owned read-only source capture interrupted:"+str(signum))
assert sys.platform=="darwin" and socket.gethostname()==HOST and os.getuid()==os.geteuid()==501
assert os.uname().machine=="arm64" and ctypes.sizeof(ctypes.c_void_p)==ctypes.sizeof(ctypes.c_long)==8
assert sha("/Users/m1/AGENTS.md")=="0638a5b2a5d5d52aa3c8f7ebe53e87af1fc16eea2e02d9c485c032f36814ef7b"
try:P("/Users/m1/builds/AGENTS.md").lstat()
except FileNotFoundError:pass
else:raise AssertionError("New builds policy requires reread")
for p in [P("/Users/m1"),P("/Users/m1/builds"),BASE,BASE/"evidence",P("/Users/m1/caches"),P("/Users/m1/caches/managed"),P("/Users/m1/caches/managed/derived"),P("/Users/m1/caches/managed/packages"),*ROOTS,LEASE.parent,*{p.parent for p in LOCKS}]:own_directory(p)
for rel,h in HEADERS.items():assert sha(SDK/rel)==h,rel
for p in [OUTPUT,RECEIPT,LEASE]:assert not os.path.lexists(p),str(p)
inventory=exact_read(INV,INV_SHA,11*MIB);birth=exact_read(BIRTH,BIRTH_SHA,4*MIB)
assert inventory["status"]=="PASS_STABLE_READ_ONLY_INVENTORY" and inventory["roots"]==[str(p) for p in ROOTS]
assert birth["originalInventorySHA256"]==INV_SHA and birth["sourceSignatureStableBeforeAfter"] is True
def key(x):
 root=P(x["root"]);rel=P(x["relative"])
 assert root in ROOTS and not rel.is_absolute() and ".." not in rel.parts
 return str(root/rel)
expected={key(x):x for x in inventory["entries"]};births={key(x):x for x in birth["entries"]}
assert len(expected)==len(births)==13026 and set(expected)==set(births)
class AttrList(ctypes.Structure):
 _pack_=4
 _fields_=[("bitmapcount",ctypes.c_uint16),("reserved",ctypes.c_uint16),("commonattr",ctypes.c_uint32),("volattr",ctypes.c_uint32),("dirattr",ctypes.c_uint32),("fileattr",ctypes.c_uint32),("forkattr",ctypes.c_uint32)]
class CreationReturn(ctypes.Structure):
 _pack_=4
 _fields_=[("length",ctypes.c_uint32),("seconds",ctypes.c_long),("nanoseconds",ctypes.c_long)]
assert ctypes.sizeof(AttrList)==24 and ctypes.sizeof(CreationReturn)==20
assert CreationReturn.seconds.offset==4 and CreationReturn.nanoseconds.offset==12
libc=ctypes.CDLL("/usr/lib/libSystem.B.dylib",use_errno=True)
get=libc.getattrlist
get.argtypes=[ctypes.c_char_p,ctypes.c_void_p,ctypes.c_void_p,ctypes.c_size_t,ctypes.c_uint]
get.restype=ctypes.c_int
attributes=AttrList(5,0,0x200,0,0,0,0)
def native_creation(p):
 value=CreationReturn()
 ctypes.set_errno(0)
 rc=get(os.fsencode(p),ctypes.byref(attributes),ctypes.byref(value),ctypes.sizeof(value),1)
 if rc!=0:raise OSError(ctypes.get_errno(),os.strerror(ctypes.get_errno()),str(p))
 assert value.length==20 and 0<=value.nanoseconds<1000000000
 return int(value.seconds),int(value.nanoseconds)
start=time.monotonic();deadline=start+90
def check_budget():
 assert time.monotonic()<deadline,"finite90second source capture deadline"
 assert resource.getrusage(resource.RUSAGE_SELF).ru_maxrss<=104*MIB,"source capture RSS budget exceeded;24MiB reserved for wrapper"
def membership():
 found=set()
 for root in ROOTS:
  found.add(str(root))
  for base,dirs,files in os.walk(root,followlinks=False):
   check_budget()
   for name in dirs+files:found.add(str(P(base)/name))
 assert found==set(expected),"source node membership changed"
def current(p,x):
 s=P(p).lstat()
 assert sig(s)==x["signature"] and s.st_flags==x["flags"],(p,"original source signature changed")
 assert s.st_birthtime==births[p]["birthtime"],(p,"original float birth changed")
 assert P(p).parent.resolve()==P(p).parent,(p,"ancestor symlink")
 return s
handles=[];lease=None
r={"schema":"pinkha-native-original-creation-timespec-capture-receipt/1","started":now(),"pid":os.getpid(),"pgid":os.getpgid(0),"host":HOST,"agent_id":AGENT,"conversation_id":CONV,"originalMutation":False,"retirementAuthorized":False,"status":"PREFLIGHT","children":[]}
try:
 for lp in LOCKS:
  s=lp.lstat();assert stat.S_ISREG(s.st_mode) and s.st_uid==501 and not lp.is_symlink() and lp.resolve()==lp
  fd=os.open(str(lp),os.O_RDONLY|os.O_NOFOLLOW)
  f=os.fdopen(fd,"r");handles.append(f)
  assert sig(os.fstat(fd))==sig(s)
  fcntl.flock(fd,fcntl.LOCK_EX|fcntl.LOCK_NB)
 lease={"project":"Anytype / Pinkha","state":"running","phase":"SOURCE_NATIVE_METADATA_READ_ONLY","pid":os.getpid(),"pgid":os.getpgid(0),"workspace":str(BASE),"agent_id":AGENT,"conversation_id":CONV,"run":"chat-244d5457ef784b1384cfaa7e4fc4d880","started":now(),"estimate_incremental_bytes":32*MIB,"estimate_memory_bytes":128*MIB,"children":[]}
 update_lease(lease)
 for sn in (signal.SIGTERM,signal.SIGINT,signal.SIGHUP):signal.signal(sn,interrupted)
 membership()
 entries=[]
 for i,(p,x) in enumerate(expected.items()):
  if i%128==0:check_budget()
  before=current(p,x);seconds,nanos=native_creation(p);after=current(p,x)
  assert sig(before)==sig(after)
  assert float(seconds)+float(nanos)*1e-9==before.st_birthtime,(p,"native getter/Python float mismatch")
  if births[p]["birthtime_ns"] is not None:assert seconds*1000000000+nanos==births[p]["birthtime_ns"]
  entries.append({"root":x["root"],"relative":x["relative"],"seconds":seconds,"nanoseconds":nanos,"originalFloatBirth":births[p]["birthtime"]})
 membership()
 for i,row in enumerate(entries):
  if i%128==0:check_budget()
  p=key(row);before=current(p,expected[p])
  assert native_creation(p)==(row["seconds"],row["nanoseconds"]),(p,"native creation changed during read")
  assert sig(before)==sig(current(p,expected[p]))
 membership()
 check_budget()
 data={"schema":"pinkha-native-original-creation-timespec/1","at":now(),"host":HOST,"agent_id":AGENT,"conversation_id":CONV,"inventorySHA256":INV_SHA,"birthFloatSidecarSHA256":BIRTH_SHA,"originalSignatureStableBeforeAfter":True,"originalFloatBirthStableBeforeAfter":True,"nativeTimespecStableBeforeAfter":True,"nativeMethod":"getattrlist ATTR_CMN_CRTIME FSOPT_NOFOLLOW","nativeLayout":{"pointerBytes":8,"longBytes":8,"attrListBytes":24,"returnBytes":20,"lengthBytes":4,"payloadBytes":16,"secondsOffset":4,"nanosecondsOffset":12,"optionsType":"unsigned int"},"installedHeaders":HEADERS,"sourceMutation":False,"retirementAuthorized":False,"entries":entries}
 r["output"]=atomic_new(OUTPUT,data)
 check_budget()
 r["status"]="PASS_ORIGINAL_NATIVE_CREATION_TIMESPEC_CAPTURE"
 r["entries"]=len(entries)
except BaseException as error:
 r["status"]="FAILED_SOURCE_RETAINED"
 r["error"]={"type":type(error).__name__,"message":str(error),"traceback":traceback.format_exc()}
finally:
 r["finished"]=now();r["elapsedSeconds"]=time.monotonic()-start;r["maxRSSBytes"]=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss
 for f in reversed(handles):fcntl.flock(f.fileno(),fcntl.LOCK_UN);f.close()
 r["allOwnLocksReleased"]=True
 if lease is not None:
  lease.update(state="finished",closure_state="verified",finished=now(),children=[],status=r["status"],sourceMutation=False)
  update_lease(lease);r["leasePath"]=str(LEASE);r["leaseSHA256"]=sha(LEASE)
 result=atomic_new(RECEIPT,r)
 print(json.dumps({"receipt":result,"result":r}),flush=True)
sys.exit(0 if r["status"].startswith("PASS_") else 1)
