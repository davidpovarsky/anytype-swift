#!/usr/bin/env python3
"""Restore exact native creation metadata only on the already-owned restored copy.
Preserves the frozen R5 failure, archive, source caches and full strict verifier.
No tar replay, cache retirement, original source writes, compiler or credentials.
"""
import argparse,ctypes,datetime,fcntl,hashlib,json,os,pathlib,re,shutil,signal,socket,stat,subprocess,sys,tarfile,time,traceback,resource
from decimal import Decimal
P=pathlib.Path;GIB=1024**3;MIB=1024**2
CONV="conv-255b921ab603498188a57fe1ea49dfdb";AGENT="agent-47d24eb4e77347f6a89ad79ed46edd17"
ROOTS=["/Users/m1/caches/managed/derived/cdb7978a3a46d6dd87d9f957","/Users/m1/caches/managed/packages/0d3530f4b5b78796325dfa38"]
INVENTORY_SHA="4048f915aecb0ecaeb04ff37d4199cfbd8a8d549e35fd32713fecec5f9a4ae61"
BIRTH_SHA="cf3413a69a39a4213855e4ed89cc616c4dcc795fcf86ed110b8cd0ee1a3b8cfe"
HELPER=P("/Users/m1/.local/bin/archive-object.py")
HELPER_SHA="349ddeef7939daec47d3685c2537b807cbff24de835ea2d31182d5f70b58defe"
HOME_POLICY=P("/Users/m1/AGENTS.md")
POLICY_SHA="5732d515f02686712a71ddbfaa35e619817971a40abb2a84f861bd41c6293cdc"
STORAGE=P("/Users/m1/.local/share/mac-storage/mac_storage.py")
STORAGE_SHA="612cb6b337fb1d7dca01f2d9bf361cc7d6462c6297431c2717528918a20bc2b9"
ROOT=P("/Users/m1/builds/pinkha-next-root-cache-restore-255b921a")
DISK=32*MIB;RAM=256*MIB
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
ap=argparse.ArgumentParser()
ap.add_argument("--spec",required=True);ap.add_argument("--spec-sha256",required=True)
ap.add_argument("--controller-sha256",required=True);args=ap.parse_args()
assert socket.gethostname()=="109bcd84-6a7a-475f-9c53-0cf427912d04" and sys.platform=="darwin"
assert os.getuid()==os.geteuid()==501
assert sha(__file__)==args.controller_sha256
assert sha(HOME_POLICY)==POLICY_SHA and b"mac-process-admission-policy-20261202" in HOME_POLICY.read_bytes()
assert sha(STORAGE)==STORAGE_SHA and sha(HELPER)==HELPER_SHA

# These receiver-created metadata paths must already be genuine own directories.
# Never follow a substituted ROOT, input directory, spec, or lock path.
for path,expectedUID in [(P("/Users"),0),(P("/Users/m1"),501),(P("/Users/m1/builds"),501),(ROOT,501),(ROOT/"source-inputs",501)]:
 s=path.lstat()
 assert stat.S_ISDIR(s.st_mode) and not path.is_symlink() and s.st_uid==expectedUID and path.resolve()==path,(str(path),"exact native root/ancestor ownership")
for path in [P(__file__),P(args.spec)]:
 s=path.lstat();assert stat.S_ISREG(s.st_mode) and not path.is_symlink() and s.st_uid==501 and path.resolve()==path
assert P(args.spec).parent==ROOT/"source-inputs"

sp=P(args.spec);assert sp.is_file() and not sp.is_symlink() and sha(sp)==args.spec_sha256
spec=json.loads(sp.read_text())
assert re.fullmatch(r"[a-z0-9][a-z0-9-]{1,50}",spec["attempt"])
assert spec["sourceInventorySHA256"]==INVENTORY_SHA and spec["birthtimeSHA256"]==BIRTH_SHA
assert type(spec["archiveBytes"]) is int and 4203804903<spec["archiveBytes"]<=5*GIB
assert re.fullmatch(r"[0-9a-f]{64}",spec["archiveSHA256"])
assert spec["sourceSenderStatus"]=="SOURCE_UNCHANGED_TAR_SENT_RECEIVER_VERIFY_REQUIRED"
assert spec["sourceSenderClosed"] is True and spec["receiverReadBackVerified"] is True
for key in ["sourceSenderReceiptSHA256","receiverReceiptSHA256"]:
 assert re.fullmatch(r"[0-9a-f]{64}",spec[key])
assert re.fullmatch(r"[0-9a-f]{40}",spec["expectedRootHead"])
inventoryPath=ROOT/"source-inputs"/"source-inventory.json"
birthPath=ROOT/"source-inputs"/"source-birthtimes.json"
for path,size in [(inventoryPath,10046334),(birthPath,3237791)]:
 s=path.lstat();assert stat.S_ISREG(s.st_mode) and not path.is_symlink() and path.resolve()==path and s.st_uid==501 and s.st_size==size
assert sha(inventoryPath)==INVENTORY_SHA and sha(birthPath)==BIRTH_SHA
inventory=json.loads(inventoryPath.read_text());births=json.loads(birthPath.read_text())
assert inventory["roots"]==ROOTS and len(inventory["entries"])==13026
assert births["originalInventorySHA256"]==INVENTORY_SHA and births["sourceSignatureStableBeforeAfter"] is True
assert len(births["entries"])==13026
base=ROOT/spec["attempt"];assert not base.exists();base.mkdir()
lockPath=ROOT/".root-cache-native-restore.lock"
if os.path.lexists(lockPath):
 s=lockPath.lstat();assert stat.S_ISREG(s.st_mode) and not lockPath.is_symlink() and s.st_uid==501
lockFD=os.open(str(lockPath),os.O_RDWR|os.O_CREAT|os.O_NOFOLLOW,0o600)
lock=os.fdopen(lockFD,"a+");fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
ledger=P("/Users/m1/.local/state/mac-storage/leases")
leasePath=ledger/("pinkha-next-root-cache-restore-255b921a-"+spec["attempt"]+".json")
assert not os.path.lexists(leasePath)
r={"schema":"pinkha-original-closed-cache-native-creation-restoration-v1","at":utc(),"attempt":spec["attempt"],
 "conversation_id":CONV,"agent_id":AGENT,"status":"PREFLIGHT","specSHA256":sha(sp),"controllerSHA256":sha(__file__),
 "policySHA256":POLICY_SHA,"storageSHA256":STORAGE_SHA,"archiveHelperSHA256":HELPER_SHA,
 "ownDiskBytes":DISK,"ownMemoryBytes":RAM,"retirementAuthorized":False,"sourceCacheMutation":False,
 "compilerOrRuntimeTests":0,"steps":[],"signals":[],"gates":{"transfer":False,"tarMembers":False,
 "nativeRestoration":False,"nativeCreationTimespec":False,"privateColdPUTGET":False},"sourceInventorySHA256":INVENTORY_SHA,"birthtimeSHA256":BIRTH_SHA}
handles=[];lease=None
env=dict(os.environ,LC_ALL="C");r["copyfileDisableRemoved"]="COPYFILE_DISABLE" in env;env.pop("COPYFILE_DISABLE",None)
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
  p=subprocess.Popen(argv,stdout=of,stderr=ef,start_new_session=True,env=env)
  entry={"label":label,"argv":argv,"pid":p.pid,"pgid":p.pid,"started":utc()}
  handles.append((p,entry));r["steps"].append(entry)
  if lease is not None:lease["children"].append({"pid":p.pid,"pgid":p.pid,"label":label});write(leasePath,lease)
  save()
  try:p.wait(timeout=timeout)
  except subprocess.TimeoutExpired:
   entry["timeout"]=True;entry["cleanup"]=stop_owned(p);raise
  finally:
   entry.update(finished=utc(),closure=closed(p),stdoutSHA256=sha(out),stderrSHA256=sha(err));save()
 assert p.returncode in accepted and entry["closure"]["pidState"]==entry["closure"]["groupState"]=="ESRCH",entry
 return out,err
def read_command(argv,label,timeout=30,accepted=(0,)):
 out,err=command(argv,label,timeout,accepted);assert err.stat().st_size==0,{"stderr":str(err)}
 assert out.stat().st_size<=8*MIB
 return out.read_bytes()
def interrupted(signum,frame):
 r["signals"].append({"signal":signum,"at":utc()})
 for sig in (signal.SIGHUP,signal.SIGINT,signal.SIGTERM):signal.signal(sig,signal.SIG_IGN)
 raise InterruptedError("Own restore/custody interrupted")
for sig in (signal.SIGHUP,signal.SIGINT,signal.SIGTERM):signal.signal(sig,interrupted)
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
  "requiredDisk":disk+4*GIB+DISK+32*MIB,"availableMemory":available,"requiredMemory":memory+2*GIB+RAM+256*MIB,
   "separateRootSourceForecast":{"diskBytes":32*MIB,"memoryBytes":256*MIB},
  "unknownMemoryPolicy":"Unknown remains explicit and ownership held; actual measured free memory and known/max forecasts apply",
  "processCountsAreNotGates":True,"at":utc()}
 save();assert free>=r["admission"]["requiredDisk"] and available>=r["admission"]["requiredMemory"],"Actual disk/RAM admission failed"

header=pathlib.Path('/Applications/Xcode.app/Contents/Developer/Platforms/MacOSX.platform/Developer/SDKs/MacOSX.sdk/usr/include/sys/xattr.h')
htext=header.read_text()
assert '#define XATTR_NOFOLLOW   0x0001' in htext and '#define XATTR_SHOWCOMPRESSION 0x0020' in htext
assert 'ssize_t getxattr(const char *path, const char *name, void *value, size_t size, u_int32_t position, int options);' in htext
assert 'ssize_t listxattr(const char *path, char *namebuff, size_t size, int options);' in htext
libc=ctypes.CDLL('/usr/lib/libSystem.B.dylib',use_errno=True)
libc.listxattr.argtypes=[ctypes.c_char_p,ctypes.c_void_p,ctypes.c_size_t,ctypes.c_int];libc.listxattr.restype=ctypes.c_ssize_t
libc.getxattr.argtypes=[ctypes.c_char_p,ctypes.c_char_p,ctypes.c_void_p,ctypes.c_size_t,ctypes.c_uint32,ctypes.c_int];libc.getxattr.restype=ctypes.c_ssize_t
def native_xattrs(path):
 pb=os.fsencode(path);flags=0x0001|0x0020
 count=libc.listxattr(pb,None,0,flags)
 if count<0:raise OSError(ctypes.get_errno(),os.strerror(ctypes.get_errno()),str(path))
 if count>1024*1024:raise RuntimeError('xattr names exceed finite bound')
 if count==0:return {}
 b=ctypes.create_string_buffer(count);actual=libc.listxattr(pb,b,count,flags)
 if actual!=count:raise RuntimeError('xattr name set changed or read failed '+str(path))
 names=b.raw[:actual].split(b'\0');assert names[-1]==b''
 result={}
 for name in names[:-1]:
  n=libc.getxattr(pb,name,None,0,0,flags)
  if n<0:raise OSError(ctypes.get_errno(),os.strerror(ctypes.get_errno()),str(path))
  if n>16*1024*1024:raise RuntimeError('xattr payload exceeds finite memory bound')
  value=ctypes.create_string_buffer(max(n,1));got=libc.getxattr(pb,name,value,n,0,flags)
  if got!=n:raise RuntimeError('xattr changed or read failed '+str(path))
  result[os.fsdecode(name)]={'bytes':n,'sha256':hashlib.sha256(value.raw[:n]).hexdigest()}
 return result


def source_relative(x):
 root=P(x["root"]);assert str(root) in ROOTS
 relative=pathlib.PurePosixPath(x["relative"]);assert not relative.is_absolute() and ".." not in relative.parts
 return (pathlib.PurePosixPath(str(root.relative_to("/Users/m1/caches/managed")))/relative).as_posix()
expected={source_relative(x):x for x in inventory["entries"]}
birthByName={source_relative(x):x for x in births["entries"]}
assert len(expected)==len(birthByName)==13026 and set(expected)==set(birthByName)
def verify_tar(path):
 start=time.monotonic();deadline=start+240;seen=set();meta=[];regular=0;total=0
 with tarfile.open(path,"r:") as archive:
  for member in archive:
   assert time.monotonic()-start<240,"Finite full tar validation exceeded"
   name=member.name.rstrip("/") if member.isdir() else member.name
   parsed=pathlib.PurePosixPath(name)
   assert not parsed.is_absolute() and ".." not in parsed.parts and "\x00" not in name
   assert parsed.as_posix()==name and name not in seen
   seen.add(name)
   if name not in expected:
    # macOS bsdtar may emit native AppleDouble metadata companions. They may
    # describe ONLY one already-authorized native entry; they are not sources.
    assert member.isfile() and parsed.name.startswith("._")
    target=parsed.with_name(parsed.name[2:]).as_posix();assert target in expected
    assert 26<=member.size<=16*MIB
    file=archive.extractfile(member);assert file is not None;raw=file.read(16*MIB+1)
    assert len(raw)==member.size and raw[:4]==bytes.fromhex("00051607")
    meta.append({"name":name,"target":target,"bytes":len(raw),"sha256":hashlib.sha256(raw).hexdigest()})
    continue
   original=expected[name];sig=original["signature"]
   assert stat.S_IMODE(sig[2])==member.mode and sig[3]==member.uid and sig[4]==member.gid,(name,"archive mode/owner")
   mtime=Decimal(member.pax_headers.get("mtime",str(member.mtime)))
   assert mtime*Decimal(1000000000)==sig[6],(name,"archive native mtime")
   if original["kind"]=="directory":assert member.isdir()
   elif original["kind"]=="symlink":
    assert member.issym() and member.linkname==original["target"]
   elif original["kind"]=="file":
    assert member.isfile() and not member.islnk() and member.size==sig[5]
    file=archive.extractfile(member);assert file is not None
    digest=hashlib.sha256();count=0
    for chunk in iter(lambda:file.read(MIB),b""):
     assert time.monotonic()<deadline,"Full archive member read deadline"
     digest.update(chunk);count+=len(chunk)
    assert count==member.size and digest.hexdigest()==original["sha256"],(name,"archive original bytes")
    regular+=1;total+=count
   else:raise RuntimeError("Unknown authorized node type")
 assert set(expected).issubset(seen) and regular==10090 and total==4203804903
 proof={"at":utc(),"originalNodes":len(expected),"originalFiles":regular,"originalFileBytes":total,
  "metadataCompanions":meta,"allOriginalBytesModesOwnersMtimesAndSymlinkTargetsExact":True,
  "archiveSHA256":sha(path,deadline),"elapsedSeconds":time.monotonic()-start}
 write(base/"tar-verification.json",proof);r["tarVerificationSHA256"]=sha(base/"tar-verification.json")
 assert time.monotonic()<deadline,"Final tar verification gate deadline"
 r["gates"]["tarMembers"]=True;save()
def restored_signature(s):
 return [s.st_mode,s.st_uid,s.st_gid,s.st_size,s.st_mtime_ns,getattr(s,"st_flags",None),s.st_nlink]
def verify_restored(destination):
 start=time.monotonic();deadline=start+240;seen=set();files=0;total=0
 for root in ROOTS:
  relative=P(root).relative_to("/Users/m1/caches/managed");restored=destination/relative
  assert restored.is_dir() and not restored.is_symlink() and restored.resolve()==restored
  stack=[restored]
  while stack:
   assert time.monotonic()-start<240,"Finite native restored verification exceeded"
   p=stack.pop();name=p.relative_to(destination).as_posix();assert name in expected and name not in seen
   x=expected[name];before=p.lstat();sig=x["signature"]
   assert [before.st_mode,before.st_uid,before.st_gid]==sig[2:5],(name,"native mode/owner")
   assert before.st_mtime_ns==sig[6] and getattr(before,"st_flags",None)==x["flags"],(name,"native time/flags")
   assert native_xattrs(p)==x["xattrs"],(name,"native exact xattrs")
   assert before.st_birthtime==birthByName[name]["birthtime"],(name,"native observed creation time")
   if birthByName[name]["birthtime_ns"] is not None:
    assert getattr(before,"st_birthtime_ns",None)==birthByName[name]["birthtime_ns"]
   if x["kind"]=="directory":stack.extend(sorted(p.iterdir(),reverse=True))
   elif x["kind"]=="symlink":
    assert p.is_symlink() and os.readlink(p)==x["target"]
    assert p.resolve().is_relative_to(restored)
   else:
    assert x["kind"]=="file" and stat.S_ISREG(before.st_mode) and before.st_size==sig[5] and before.st_nlink==1
    assert sha(p,deadline)==x["sha256"],(name,"native original file bytes")
    files+=1;total+=before.st_size
   assert restored_signature(before)==restored_signature(p.lstat()),(name,"restore changed while read")
   seen.add(name)
 assert seen==set(expected) and files==10090 and total==4203804903
 acl=read_command(["/bin/ls","-laeR",*[str(destination/P(root).relative_to("/Users/m1/caches/managed")) for root in ROOTS]],
                  "native-restored-acl",max(0.1,min(45,deadline-time.monotonic())))
 assert time.monotonic()<deadline,"Final native ACL verification deadline"
 assert not re.search(rb"^\s*\d+:\s",acl,re.MULTILINE),"Unexpected restored native ACL entry"
 proof={"at":utc(),"nodes":len(seen),"files":files,"fileBytes":total,"allFileBytesAndNativeMetadataExact":True,
  "verifiedMetadata":["type","mode","uid","gid","regular-file size","mtime_ns","native st_birthtime as available",
    "flags","native xattr name/value hashes","symlink target","file nlink1","native ACL listing has0 entries"],
  "notComparedAcrossHosts":["device","inode","ctime","mutable atime","directory internal storage size"],
  "birthtimePrecision":"Original native Python float; nanosecond field unavailable at source, no unsupported precision claim",
  "nativeACLBytes":len(acl),"nativeACLSHA256":hashlib.sha256(acl).hexdigest(),
  "sourceInventorySHA256":INVENTORY_SHA,"birthtimeSHA256":BIRTH_SHA,"elapsedSeconds":time.monotonic()-start}
 write(base/"native-restore-verification.json",proof)
 r["restoration"]={"path":str(destination),"proofSHA256":sha(base/"native-restore-verification.json"),"nodes":13026}
 assert time.monotonic()<deadline,"Final native restore verification gate deadline"
 r["gates"]["nativeRestoration"]=True;save()

# Installed native ABI has been independently read on BOTH Macs. Native integer
# seconds/nanoseconds are original getattrlist observations, never float-derived.
NATIVE_SHA="979254d1f11278132982104d0d2be3e56cf737496f6957390fb2d1c55e9be6f8"
PRIOR=ROOT/"r1-20261206-1700"
DESTINATION=PRIOR/"restored"
NATIVE_INPUT=ROOT/"source-inputs/native-timespec-r2"
NATIVE_HEADERS={
 "sys/attr.h":"5118b9245bc932bc32dcc60084b1e40d70bb5479a360b31cdbf188ef866deefe",
 "sys/_types/_timespec.h":"3314f260a6b3ce09c02df185ba2253577b2a268dac05d3cad55f76bb3e8019e8",
 "arm/_types.h":"4f0bde85f9a41cc7d30fff22ebd7e8f4eb206a55a926eda012a2e7481e3524fa",
 "unistd.h":"8d535079658f063bcef358ef4c1c1b52b8e88dacfc22cbf4db0f6bf8abe40637"}
sdk=header.parent.parent
for relative,digest in NATIVE_HEADERS.items():assert sha(sdk/relative)==digest
assert os.uname().machine=="arm64" and ctypes.sizeof(ctypes.c_long)==ctypes.sizeof(ctypes.c_void_p)==8
class CreationAttrList(ctypes.Structure):
 _pack_=4
 _fields_=[("bitmapcount",ctypes.c_uint16),("reserved",ctypes.c_uint16),("commonattr",ctypes.c_uint32),
           ("volattr",ctypes.c_uint32),("dirattr",ctypes.c_uint32),("fileattr",ctypes.c_uint32),("forkattr",ctypes.c_uint32)]
class CreationReturn(ctypes.Structure):
 _pack_=4
 _fields_=[("length",ctypes.c_uint32),("seconds",ctypes.c_long),("nanoseconds",ctypes.c_long)]
class CreationPayload(ctypes.Structure):
 _fields_=[("seconds",ctypes.c_long),("nanoseconds",ctypes.c_long)]
assert ctypes.sizeof(CreationAttrList)==24 and ctypes.sizeof(CreationReturn)==20 and ctypes.sizeof(CreationPayload)==16
assert CreationReturn.seconds.offset==4 and CreationReturn.nanoseconds.offset==12 and CreationPayload.nanoseconds.offset==8
libc.getattrlist.argtypes=[ctypes.c_char_p,ctypes.c_void_p,ctypes.c_void_p,ctypes.c_size_t,ctypes.c_uint]
libc.getattrlist.restype=ctypes.c_int
libc.setattrlist.argtypes=[ctypes.c_char_p,ctypes.c_void_p,ctypes.c_void_p,ctypes.c_size_t,ctypes.c_uint]
libc.setattrlist.restype=ctypes.c_int
creationAttributes=CreationAttrList(5,0,0x200,0,0,0,0)
def native_creation(path):
 value=CreationReturn();ctypes.set_errno(0)
 rc=libc.getattrlist(os.fsencode(path),ctypes.byref(creationAttributes),ctypes.byref(value),20,1)
 if rc!=0:raise OSError(ctypes.get_errno(),os.strerror(ctypes.get_errno()),str(path))
 assert value.length==20 and 0<=value.nanoseconds<1000000000
 return int(value.seconds),int(value.nanoseconds)
def set_native_creation(path,seconds,nanoseconds):
 # Only the separately owned copy under the literal frozen destination can
 # reach the setter. Original cache roots are never in this address space.
 path=P(path)
 assert path.is_relative_to(DESTINATION) and path.parent.resolve()==path.parent
 assert type(seconds) is int and type(nanoseconds) is int and 0<=nanoseconds<1000000000
 value=CreationPayload(seconds,nanoseconds);ctypes.set_errno(0)
 rc=libc.setattrlist(os.fsencode(path),ctypes.byref(creationAttributes),ctypes.byref(value),16,1)
 if rc!=0:raise OSError(ctypes.get_errno(),os.strerror(ctypes.get_errno()),str(path))
def repair_budget(deadline):
 assert time.monotonic()<deadline,"Finite native creation metadata phase exceeded"
 assert resource.getrusage(resource.RUSAGE_SELF).ru_maxrss<=232*MIB,"232MiB controller;24MiB wrapper reserve"
def exact_owned_json(path,digest,maximum):
 path=P(path);s=path.lstat()
 assert stat.S_ISREG(s.st_mode) and not path.is_symlink() and path.resolve()==path and s.st_uid==501 and s.st_size<=maximum
 raw=path.read_bytes()
 assert hashlib.sha256(raw).hexdigest()==digest
 after=path.lstat()
 assert (s.st_dev,s.st_ino,s.st_size,s.st_mtime_ns,s.st_ctime_ns)==(after.st_dev,after.st_ino,after.st_size,after.st_mtime_ns,after.st_ctime_ns)
 return json.loads(raw)
def validate_prior_and_creation_input():
 for path in [PRIOR,DESTINATION,NATIVE_INPUT]:
  s=path.lstat();assert stat.S_ISDIR(s.st_mode) and s.st_uid==501 and path.resolve()==path and not path.is_symlink()
 prior=exact_owned_json(PRIOR/"receipt.json","991b4484b83035a13f9681db67d1c6de9dfeb13ca607d9d205a302556176430c",MIB)
 assert prior["gates"]["transfer"] is True and prior["gates"]["tarMembers"] is True and prior["gates"]["nativeRestoration"] is False
 assert prior["allActualChildrenClosed"] is True and prior["processExit"]==1 and "native observed creation time" in prior["error"]
 for child in prior["closures"]:
  assert child["reaped"] is True and child["pidState"]==child["groupState"]=="ESRCH"
  for fn in [os.kill,os.killpg]:
   try:fn(child["pid"],0)
   except ProcessLookupError:pass
   else:raise AssertionError("Prior native child identity not currently absent")
 oldlease=exact_owned_json(P(prior["lease"]),"b9aed14557f33455209aa2766b0ff86ef24247769b9e7fe28e7582526a4db708",4096)
 assert oldlease["state"]=="finished" and oldlease["closure_state"]=="verified"
 archive=PRIOR/"cache-complete.pax.tar";s=archive.lstat()
 assert stat.S_ISREG(s.st_mode) and s.st_uid==501 and not archive.is_symlink() and archive.resolve()==archive
 assert s.st_size==spec["archiveBytes"] and sha(archive,time.monotonic()+180)==spec["archiveSHA256"]
 tarproof=exact_owned_json(PRIOR/"tar-verification.json",prior["tarVerificationSHA256"],MIB)
 assert tarproof["originalNodes"]==13026 and tarproof["originalFiles"]==10090 and tarproof["originalFileBytes"]==4203804903
 assert tarproof["archiveSHA256"]==spec["archiveSHA256"] and tarproof["allOriginalBytesModesOwnersMtimesAndSymlinkTargetsExact"] is True
 capture=exact_owned_json(NATIVE_INPUT/"source-creation-timespec-receipt.json","bb5adbf58a3c6347df1a7799efb9b2553086c170af85fb464c54287c05ff7b88",4096)
 wrapper=exact_owned_json(NATIVE_INPUT/"source-creation-timespec-wrapper.json","8d6e70bf71d28f8cfa729ee21c3ac26615bcb061f2e0570b8b591dac22dca541",8192)
 assert capture["status"]=="PASS_ORIGINAL_NATIVE_CREATION_TIMESPEC_CAPTURE" and capture["entries"]==13026
 assert capture["originalMutation"] is False and capture["output"]["sha256"]==NATIVE_SHA and capture["allOwnLocksReleased"] is True
 assert wrapper["exit"]==0 and wrapper["allActualChildrenClosed"] is True and wrapper["closure"]=={"pid":"ESRCH","group":"ESRCH"}
 assert wrapper["aggregateMemoryBudgetPassed"] is True and wrapper["sourceSHA256"]=="6292d9080ff619d048e93828b17240e9c4ac4023348ee3e049467bf9607e505b"
 source=exact_owned_json(NATIVE_INPUT/"source-creation-timespec.json",NATIVE_SHA,4*MIB)
 assert source["inventorySHA256"]==INVENTORY_SHA and source["birthFloatSidecarSHA256"]==BIRTH_SHA
 assert source["sourceMutation"] is False and source["originalSignatureStableBeforeAfter"] is True
 assert source["originalFloatBirthStableBeforeAfter"] is True and source["nativeTimespecStableBeforeAfter"] is True
 assert source["installedHeaders"]==NATIVE_HEADERS
 native={source_relative(x):x for x in source["entries"]}
 assert len(native)==13026 and set(native)==set(expected)
 for name,x in native.items():
  assert type(x["seconds"]) is int and type(x["nanoseconds"]) is int and 0<=x["nanoseconds"]<1000000000
  assert x["originalFloatBirth"]==birthByName[name]["birthtime"]
 r["priorFailureReceiptSHA256"]="991b4484b83035a13f9681db67d1c6de9dfeb13ca607d9d205a302556176430c"
 r["originalCreationTimespecSHA256"]=NATIVE_SHA
 r["archive"]={"path":str(archive),"bytes":s.st_size,"sha256":spec["archiveSHA256"],"retainedExactOriginalTransfer":True}
 r["gates"]["transfer"]=True;r["gates"]["tarMembers"]=True
 return native
def restored_membership(deadline):
 seen=set()
 for root in ROOTS:
  top=DESTINATION/P(root).relative_to("/Users/m1/caches/managed")
  s=top.lstat();assert stat.S_ISDIR(s.st_mode) and top.resolve()==top and not top.is_symlink()
  seen.add(top.relative_to(DESTINATION).as_posix())
  for parent,dirs,files in os.walk(top,followlinks=False):
   repair_budget(deadline)
   for name in dirs+files:seen.add((P(parent)/name).relative_to(DESTINATION).as_posix())
 assert seen==set(expected),"Restored node membership changed"
def original_portable_metadata(path,name):
 s=path.lstat();x=expected[name];v=x["signature"]
 assert [s.st_mode,s.st_uid,s.st_gid]==v[2:5] and s.st_mtime_ns==v[6] and s.st_flags==x["flags"],(name,"portable metadata changed")
 assert path.parent.resolve()==path.parent,(name,"ancestor symlink")
 if x["kind"]=="file":assert stat.S_ISREG(s.st_mode) and s.st_size==v[5] and s.st_nlink==1
 elif x["kind"]=="directory":assert stat.S_ISDIR(s.st_mode) and not path.is_symlink()
 else:assert x["kind"]=="symlink" and path.is_symlink() and os.readlink(path)==x["target"]
 return s
def restore_native_creation(native):
 deadline=time.monotonic()+120;restored_membership(deadline);before=[]
 for name in expected:
  repair_budget(deadline);p=DESTINATION/name;s=original_portable_metadata(p,name)
  seconds,nanoseconds=native_creation(p)
  assert restored_signature(s)==restored_signature(p.lstat())
  before.append({"name":name,"seconds":seconds,"nanoseconds":nanoseconds,"device":s.st_dev,"inode":s.st_ino})
 # Preserve every old exact creation value before the first metadata mutation.
 write(base/"native-creation-before.json",{"schema":"pinkha-owned-restored-creation-before/1","at":utc(),"entries":before})
 r["restoredBeforeCreationSHA256"]=sha(base/"native-creation-before.json");r["creationRepairs"]=0;save()
 for row in before:
  repair_budget(deadline);name=row["name"];p=DESTINATION/name;x=native[name]
  s=original_portable_metadata(p,name);old=(row["seconds"],row["nanoseconds"])
  assert (s.st_dev,s.st_ino)==(row["device"],row["inode"]) and native_creation(p)==old
  wanted=(x["seconds"],x["nanoseconds"])
  if old!=wanted:
   set_native_creation(p,*wanted);r["creationRepairs"]+=1
  after=p.lstat()
  assert (s.st_dev,s.st_ino)==(after.st_dev,after.st_ino) and restored_signature(s)==restored_signature(after)
  assert native_creation(p)==wanted and after.st_birthtime==birthByName[name]["birthtime"],(name,"exact native creation replay")
 restored_membership(deadline);repair_budget(deadline)
 r["creationValuesReplayed"]=len(before);save()
def verify_native_creation_after_full_original_gate(native):
 deadline=time.monotonic()+90
 restored_membership(deadline)
 for name,x in native.items():
  repair_budget(deadline);p=DESTINATION/name;s=original_portable_metadata(p,name)
  assert native_creation(p)==(x["seconds"],x["nanoseconds"]) and s.st_birthtime==birthByName[name]["birthtime"]
  assert restored_signature(s)==restored_signature(p.lstat())
 restored_membership(deadline)
 proof={"schema":"pinkha-native-restored-exact-creation-timespec/1","at":utc(),"nodes":13026,
        "originalCreationTimespecSHA256":NATIVE_SHA,"allOriginalNativeSecondsNanosecondsExact":True,
        "fullOriginalR5VerifierUnchanged":True,"originalR5VerificationSHA256":r["restoration"]["proofSHA256"],
        "originalSourceMutation":False,"priorFailureRetained":True,"creationRepairs":r["creationRepairs"],
        "controllerMaxRSSBytes":resource.getrusage(resource.RUSAGE_SELF).ru_maxrss}
 write(base/"native-creation-verification.json",proof);repair_budget(deadline)
 r["nativeCreationProofSHA256"]=sha(base/"native-creation-verification.json")
 r["gates"]["nativeCreationTimespec"]=True;save()

try:
 signal.signal(signal.SIGALRM,lambda signum,frame: (_ for _ in ()).throw(TimeoutError("Finite600second metadata restoration")))
 signal.alarm(600)
 actualHead=read_command(["git","-C","/Users/m1/builds/pinkha-next-255b921a/color-cohort","rev-parse","HEAD"],"root-head").decode().strip()
 read_command(["git","-C","/Users/m1/builds/pinkha-next-255b921a/color-cohort","merge-base","--is-ancestor",spec["expectedRootHead"],actualHead],"root-ancestry")
 r["actualRootHead"]=actualHead
 admission()
 lease={"project":"Anytype / Pinkha","workspace":str(base),"state":"running","pid":os.getpid(),"started":utc(),
  "estimate_incremental_bytes":DISK,"estimate_memory_bytes":RAM,"agent_id":AGENT,"conversation_id":CONV,
  "purpose":"Own restored-copy native creation metadata replay and full original R5 verifier; no source/cache retirement","children":[]}
 write(leasePath,lease)
 r["status"]="VALIDATING_RETAINED_ORIGINAL_ARCHIVE_AND_NATIVE_METADATA";save()
 native=validate_prior_and_creation_input()
 r["status"]="RESTORING_ORIGINAL_NATIVE_CREATION_ON_OWN_COPY";save()
 restore_native_creation(native)
 # This is the complete frozen R5 function, unchanged byte-for-byte.
 verify_restored(DESTINATION)
 verify_native_creation_after_full_original_gate(native)
 signal.alarm(0)
 r["status"]="NATIVE_RESTORE_VERIFIED_PRIVATE_COLD_STILL_REQUIRED"
except BaseException as error:
 signal.alarm(0);r["error"]=repr(error);r["traceback"]=traceback.format_exc()
 r["status"]="NO_DISPATCH_RESOURCE_OR_PREFLIGHT" if lease is None else "RESTORE_INCOMPLETE_SOURCE_RETAINED"
finally:
 for sig in (signal.SIGHUP,signal.SIGINT,signal.SIGTERM):signal.signal(sig,signal.SIG_IGN)
 for p,entry in handles:
  if p.poll() is None:entry["finalCleanup"]=stop_owned(p)
  entry["finalClosure"]=closed(p)
 closures=[entry["finalClosure"] for _,entry in handles]
 allClosed=all(x["reaped"] and x["pidState"]==x["groupState"]=="ESRCH" for x in closures)
 r.update(finished=utc(),allActualChildrenClosed=allClosed,actualChildCount=len(handles),closures=closures,
          lease=str(leasePath) if lease is not None else None,retirementAuthorized=False)
 phasePassed=(all(r["gates"][k] for k in ["transfer","tarMembers","nativeRestoration","nativeCreationTimespec"])
              and allClosed and "error" not in r and r["status"]=="NATIVE_RESTORE_VERIFIED_PRIVATE_COLD_STILL_REQUIRED")
 processExit=0 if phasePassed else (125 if not allClosed else (2 if lease is None else 1))
 if not allClosed:r["outcomeBeforeClosure"]=r["status"];r["status"]="CLOSURE_PENDING"
 r["processExit"]=processExit
 if lease is not None:
  lease.update(state="finished" if allClosed else "running",closure_state="verified" if allClosed else "pending",
   closure_pending=not allClosed,finished=utc() if allClosed else None,
   exit=processExit)
  write(leasePath,lease)
 save()
 print(json.dumps({"status":r["status"],"receipt":str(base/"receipt.json"),"receiptSHA256":sha(base/"receipt.json"),
  "gates":r["gates"],"processExit":processExit,"allActualChildrenClosed":allClosed,"leaseFinished":lease is not None and lease["state"]=="finished",
  "error":r.get("error"),"finished":r["finished"],"retirementAuthorized":False}))

sys.exit(processExit)
