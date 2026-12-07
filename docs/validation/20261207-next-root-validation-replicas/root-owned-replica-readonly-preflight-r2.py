#!/usr/bin/env python3
"""Read-only full eligibility check for two owned, reproducible validation copies.
No unlink, rmtree, rename of candidates, metadata setter, compiler or product tests.
The original Mac2 caches and the private-cold gate remain protected.
"""
import pathlib,json,hashlib,os,sys,socket,signal,time,stat,fcntl,subprocess,selectors,ctypes,resource,re,shutil,datetime,traceback,importlib.util
sys.dont_write_bytecode=True
os.environ["GIT_NO_LAZY_FETCH"]="1";os.environ["GIT_OPTIONAL_LOCKS"]="0"
P=pathlib.Path;MIB=1024**2
ROOT=P("/Users/m1/builds/pinkha-next-root-cache-restore-255b921a")
PRIOR=ROOT/"r1-20261206-1700";DESTINATION=PRIOR/"restored";ARCHIVE=PRIOR/"cache-complete.pax.tar"
base=ROOT/"replica-retirement-preflight-r2-20261207"
DEV=P("/Applications/Xcode.app/Contents/Developer")
AGENT="agent-47d24eb4e77347f6a89ad79ed46edd17";CONV="conv-255b921ab603498188a57fe1ea49dfdb"
ROOTS=["/Users/m1/caches/managed/derived/cdb7978a3a46d6dd87d9f957","/Users/m1/caches/managed/packages/0d3530f4b5b78796325dfa38"]
INVENTORY_SHA="4048f915aecb0ecaeb04ff37d4199cfbd8a8d549e35fd32713fecec5f9a4ae61"
BIRTH_SHA="cf3413a69a39a4213855e4ed89cc616c4dcc795fcf86ed110b8cd0ee1a3b8cfe"
NATIVE_SHA="979254d1f11278132982104d0d2be3e56cf737496f6957390fb2d1c55e9be6f8"
NATIVE_INPUT=ROOT/"source-inputs/native-timespec-r2"
EXPECTED_ARCHIVE="4fd857535ca35ecedff06d909e4103c74746fc80da26955a7eadeb1c9b0e80d7"
NATIVE_HEADERS={"sys/attr.h":"5118b9245bc932bc32dcc60084b1e40d70bb5479a360b31cdbf188ef866deefe","sys/_types/_timespec.h":"3314f260a6b3ce09c02df185ba2253577b2a268dac05d3cad55f76bb3e8019e8","arm/_types.h":"4f0bde85f9a41cc7d30fff22ebd7e8f4eb206a55a926eda012a2e7481e3524fa","unistd.h":"8d535079658f063bcef358ef4c1c1b52b8e88dacfc22cbf4db0f6bf8abe40637"}
leasePath=P("/Users/m1/.local/state/mac-storage/leases/pinkha-next-root-replica-preflight-255b921a-r2.json")
assert socket.gethostname()=="109bcd84-6a7a-475f-9c53-0cf427912d04" and os.getuid()==os.geteuid()==501
assert base.is_dir() and not base.is_symlink() and base.resolve()==base and base.stat().st_uid==501
assert not (base/"receipt.json").exists() and not leasePath.exists()
r={"schema":"pinkha-root-owned-replica-readonly-preflight/1","status":"PREFLIGHT","commands":[],"gates":{},"agent_id":AGENT,"conversation_id":CONV,"nativeProductTests":0,"compiler":0,"candidateMutations":False,"deletionAuthorized":False,"creationRepairs":0}
lease=None;locks=[];protectedBefore=None
def now():return datetime.datetime.now(datetime.timezone.utc).isoformat()
def digest(data):return hashlib.sha256(data).hexdigest()


class CreationAttrList(ctypes.Structure):
 _pack_=4
 _fields_=[("bitmapcount",ctypes.c_uint16),("reserved",ctypes.c_uint16),("commonattr",ctypes.c_uint32),
           ("volattr",ctypes.c_uint32),("dirattr",ctypes.c_uint32),("fileattr",ctypes.c_uint32),("forkattr",ctypes.c_uint32)]

class CreationReturn(ctypes.Structure):
 _pack_=4
 _fields_=[("length",ctypes.c_uint32),("seconds",ctypes.c_long),("nanoseconds",ctypes.c_long)]


libc=ctypes.CDLL("/usr/lib/libSystem.B.dylib",use_errno=True)
libc.listxattr.argtypes=[ctypes.c_char_p,ctypes.c_void_p,ctypes.c_size_t,ctypes.c_int];libc.listxattr.restype=ctypes.c_ssize_t
libc.getxattr.argtypes=[ctypes.c_char_p,ctypes.c_char_p,ctypes.c_void_p,ctypes.c_size_t,ctypes.c_uint32,ctypes.c_int];libc.getxattr.restype=ctypes.c_ssize_t
libc.getattrlist.argtypes=[ctypes.c_char_p,ctypes.c_void_p,ctypes.c_void_p,ctypes.c_size_t,ctypes.c_uint];libc.getattrlist.restype=ctypes.c_int
creationAttributes=CreationAttrList(5,0,0x200,0,0,0,0)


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

def native_creation(path):
 value=CreationReturn();ctypes.set_errno(0)
 rc=libc.getattrlist(os.fsencode(path),ctypes.byref(creationAttributes),ctypes.byref(value),20,1)
 if rc!=0:raise OSError(ctypes.get_errno(),os.strerror(ctypes.get_errno()),str(path))
 assert value.length==20 and 0<=value.nanoseconds<1000000000
 return int(value.seconds),int(value.nanoseconds)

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

def repair_budget(deadline):
 assert time.monotonic()<deadline,"Finite native creation metadata phase exceeded"
 assert resource.getrusage(resource.RUSAGE_SELF).ru_maxrss<=232*MIB,"232MiB controller;24MiB wrapper reserve"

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

def process_absent(pid, group=False):
    try:
        (os.killpg if group else os.kill)(pid, 0)
        return False
    except ProcessLookupError:
        return True
    except PermissionError:
        return False

def bounded_read_command(argv, evidence, progress, timeout=30, accepted=(0,)):
    """Finite original read; retain the leader until the owned wait4 retirement."""
    started = time.monotonic()
    handled = {signal.SIGALRM, signal.SIGHUP, signal.SIGINT, signal.SIGTERM}
    p = None
    selector = None
    retired = False
    out, err = bytearray(), bytearray()
    row = {"argv": argv, "started": now(), "timeoutSeconds": timeout,
           "parentReaped": False, "signalAuthorityRetired": False}
    masks = []

    def block():
        previous = signal.pthread_sigmask(signal.SIG_BLOCK, handled)
        masks.append(previous)
        return previous

    def unblock(previous):
        assert masks and masks[-1] == previous
        masks.pop()
        signal.pthread_sigmask(signal.SIG_SETMASK, previous)

    def reap():
        nonlocal retired
        if p is None or retired:
            return retired
        previous = block()
        try:
            pid, status, usage = os.wait4(p.pid, os.WNOHANG)
            if pid == p.pid:
                # No poll(), wait() or communicate() may reap this identity.
                # Permanent retirement precedes delivery of any pending signal.
                p.returncode = os.waitstatus_to_exitcode(status)
                retired = True
                row.update({"parentReaped": True, "signalAuthorityRetired": True,
                            "waitStatus": status, "exitCode": p.returncode,
                            "childMaxRSSBytes": int(usage.ru_maxrss)})
                return True
            assert pid == 0
            return False
        finally:
            unblock(previous)

    def stop_unreaped():
        if p is None or retired:
            return
        for sig, grace in [(signal.SIGTERM, 3), (signal.SIGKILL, 3)]:
            if retired:
                break
            # The exact retained leader has not been reaped by this process,
            # so its numeric PID/PGID cannot have been reused by another owner.
            try:
                os.killpg(p.pid, sig)
            except ProcessLookupError:
                pass
            row.setdefault("cleanupSignals", []).append(int(sig))
            end = time.monotonic() + grace
            while time.monotonic() < end:
                if reap():
                    break
                time.sleep(0.025)
            if retired:
                break

    try:
        previous = block()
        try:
            inherited = sorted(int(x) for x in previous)
            bootstrap = ("import os,signal,sys; "
                         "signal.pthread_sigmask(signal.SIG_SETMASK," + repr(inherited) + "); "
                         "os.execvpe(sys.argv[1],sys.argv[1:],os.environ)")
            command = ["/usr/bin/python3", "-c", bootstrap, *argv]
            p = subprocess.Popen(command, stdin=subprocess.DEVNULL,
                                 stdout=subprocess.PIPE, stderr=subprocess.PIPE,
                                 start_new_session=True,
                                 env={**os.environ, "DEVELOPER_DIR": str(DEV)})
            row.update({"pid": p.pid, "pgid": p.pid,
                        "samePIDExecEnvelope": True, "inheritedSignalMask": inherited})
            evidence.append(row)
            progress()
        finally:
            unblock(previous)
        selector = selectors.DefaultSelector()
        for pipe, target, maximum in [(p.stdout, out, 4 * 1024 * 1024),
                                       (p.stderr, err, 256 * 1024)]:
            os.set_blocking(pipe.fileno(), False)
            selector.register(pipe, selectors.EVENT_READ, (target, maximum))
        deadline = started + timeout
        while True:
            if time.monotonic() >= deadline:
                raise TimeoutError("Original read exceeded its finite deadline")
            for key, events in selector.select(0.025):
                chunk = os.read(key.fileobj.fileno(), 65536)
                if not chunk:
                    selector.unregister(key.fileobj)
                else:
                    target, maximum = key.data
                    target.extend(chunk)
                    if len(target) > maximum:
                        raise RuntimeError("Original read exceeded its retained output bound")
            if not selector.get_map() and reap():
                break
    except BaseException as error:
        row["interrupted"] = True
        row["error"] = {"type": type(error).__name__, "message": str(error)}
        raise
    finally:
        previous = block()
        try:
            # The cleanup scope also covers Popen registration and every pipe
            # setup failure. Receipt-derived numeric identities are never used.
            try:
                stop_unreaped()
            finally:
                close_errors = []
                if selector is not None:
                    try:
                        selector.close()
                    except BaseException as error:
                        close_errors.append(type(error).__name__)
                if p is not None:
                    for pipe in [p.stdout, p.stderr]:
                        if pipe is not None:
                            try:
                                pipe.close()
                            except BaseException as error:
                                close_errors.append(type(error).__name__)
                    row.update({"finished": now(), "elapsedSeconds": time.monotonic() - started,
                                "exitCode": p.returncode, "parentReaped": retired,
                                "signalAuthorityRetired": retired,
                                "pidAbsent": process_absent(p.pid),
                                "groupAbsent": process_absent(p.pid, True),
                                "stdoutBytes": len(out), "stderrBytes": len(err),
                                "stdoutSHA256": digest(out), "stderrSHA256": digest(err),
                                "pipeCloseErrors": close_errors})
                    progress()
        finally:
            unblock(previous)
    assert p is not None and retired and p.returncode in accepted and not err
    assert row["pidAbsent"] and row["groupAbsent"] and not row["pipeCloseErrors"], row
    return bytes(out)


def save():write(base/"receipt.json",r)
def read_command(argv,label,timeout=30,accepted=(0,)):
 raw=bounded_read_command(argv,r["commands"],save,timeout=timeout,accepted=accepted)
 with (base/(label+".stdout")).open("xb") as f:f.write(raw)
 return raw
def plain(p,maxbytes=None):
 p=P(p);s=p.lstat()
 assert stat.S_ISREG(s.st_mode) and not p.is_symlink() and p.resolve()==p and s.st_uid==501
 if maxbytes is not None:assert s.st_size<=maxbytes
 return s
def identity(p):
 s=P(p).lstat()
 return [s.st_dev,s.st_ino,s.st_mode,s.st_uid,s.st_gid,s.st_size,s.st_mtime_ns,s.st_ctime_ns,s.st_nlink,s.st_flags]
def protected_snapshot():
 result={}
 for directory,dirs,files in os.walk(ROOT,followlinks=False):
  dirs[:]=[n for n in dirs if P(directory)/n not in [DESTINATION,base]]
  for name in dirs+files:
   p=P(directory)/name
   if p in [DESTINATION,ARCHIVE,base]:continue
   s=p.lstat();assert s.st_uid==501 and s.st_dev==ROOT.stat().st_dev
   row={"typeMode":stat.S_IFMT(s.st_mode),"mode":stat.S_IMODE(s.st_mode),"uid":s.st_uid,"gid":s.st_gid,"flags":s.st_flags,"dev":s.st_dev,"inode":s.st_ino}
   if stat.S_ISREG(s.st_mode):row.update(bytes=s.st_size,sha256=sha(p),mtime_ns=s.st_mtime_ns,nlink=s.st_nlink)
   elif stat.S_ISLNK(s.st_mode):row.update(target=os.readlink(p),mtime_ns=s.st_mtime_ns)
   else:assert stat.S_ISDIR(s.st_mode)
   result[p.relative_to(ROOT).as_posix()]=row
 return result
def replica_snapshot():
 result={".":identity(DESTINATION)}
 for directory,dirs,files in os.walk(DESTINATION,followlinks=False):
  for name in dirs+files:
   p=P(directory)/name;s=p.lstat()
   assert s.st_dev==DESTINATION.stat().st_dev and s.st_uid==501
   assert p.parent.resolve()==p.parent
   if stat.S_ISREG(s.st_mode):assert s.st_nlink==1
   elif stat.S_ISLNK(s.st_mode):assert p.resolve().is_relative_to(DESTINATION)
   else:assert stat.S_ISDIR(s.st_mode)
   result[p.relative_to(DESTINATION).as_posix()]=identity(p)
 assert set(result)==set(expected)|{".","derived","packages"},("unexpected wrapper membership",len(result))
 return result
def canonical_owners():
 helper=ROOT/"source-inputs/canonical-phase-accounting-r2.py"
 assert sha(helper)=="77ffe2813a58313da5620b0a7681f3547275751c8256cd0a97235bc240a3c5d6"
 ns={"__name__":"owned_readonly_accounting"};exec(compile(helper.read_bytes(),str(helper),"exec"),ns)
 ns["validate_proofs"](ROOT/"source-inputs/canonical-phase-proof-inputs")
 rows=[]
 for p in sorted(leasePath.parent.glob("*.json")):
  if p==leasePath:continue
  data=p.read_bytes();v=json.loads(data);c=ns["classify_resource_phase"](v,p,digest(data))
  references=any(str(t) in json.dumps(v) for t in [ROOT,DESTINATION,ARCHIVE,P("/Users/m1/builds/pinkha-next-root-archive-255b921a")])
  if references:assert c["terminal"],("overlapping owner phase held",str(p))
  rows.append({"path":str(p),"sha256":digest(data),"terminal":c["terminal"],"referencesRootReplicaScope":references,"agent_id":v.get("agent_id"),"workspace":v.get("workspace")})
 return rows
def no_open_handles(label):
 for name,target in [("tree",DESTINATION),("archive",ARCHIVE)]:
  argv=["/usr/sbin/lsof","-n","-P","-w","-F0"]
  argv+=(["+D",str(target)] if name=="tree" else ["--",str(target)])
  data=read_command(argv,"lsof-"+label+"-"+name,timeout=40,accepted=(0,1))
  assert data==b"",("active open handles",name)
  assert r["commands"][-1]["exitCode"]==1,("lsof empty result must have no-match exit1",name)
def interrupted(sig,frame):raise InterruptedError("Owned read-only replica preflight interrupted "+str(sig))
for sig in [signal.SIGALRM,signal.SIGINT,signal.SIGTERM,signal.SIGHUP]:signal.signal(sig,interrupted)
signal.alarm(440)
try:
 for p in [ROOT,PRIOR,DESTINATION,ROOT/"source-inputs",NATIVE_INPUT]:
  s=p.lstat();assert stat.S_ISDIR(s.st_mode) and s.st_uid==501 and p.resolve()==p and not p.is_symlink()
 assert sha("/Users/m1/AGENTS.md")=="5732d515f02686712a71ddbfaa35e619817971a40abb2a84f861bd41c6293cdc"
 assert sha("/Users/m1/.local/share/mac-storage/mac_storage.py")=="612cb6b337fb1d7dca01f2d9bf361cc7d6462c6297431c2717528918a20bc2b9"
 proofPath=base/"primary-archive-proof.json";plain(proofPath,MIB)
 assert sha(proofPath)=="8b272c04ef29442e628415ae0454bcbf34e03f9993f3f61a044c675ae42f5f9b"
 primary=json.loads(proofPath.read_bytes())
 assert primary["sha256"]==EXPECTED_ARCHIVE and primary["bytes"]==4226498560 and primary["beforeAfterIdentityUnchanged"]
 r["primaryArchive"]=primary
 r["freeBefore"]=shutil.disk_usage("/System/Volumes/Data").free
 assert r["freeBefore"]>=64*MIB,"Insufficient space even for bounded read-only receipts"
 mp=read_command(["/usr/bin/memory_pressure","-Q"],"memory-pressure").decode()
 hw=int(read_command(["/usr/sbin/sysctl","-n","hw.memsize"],"memory-size").strip())
 percent=re.search(r"System-wide memory free percentage:\s*(\d+)%",mp);assert percent
 r["availableMemory"]=hw*int(percent.group(1))//100
 assert r["availableMemory"]>=3*1024**3,"Preserve2GiBOS plus four256MiB source allocations"
 for path in [ROOT/".root-cache-native-restore.lock",P("/Users/m1/builds/pinkha-next-root-archive-255b921a/.root-cold-archive.lock")]:
  plain(path,4096);fd=os.open(path,os.O_RDWR|os.O_NOFOLLOW)
  lock=os.fdopen(fd,"r+");fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB);locks.append(lock)
 r["ownerScanBefore"]=canonical_owners()
 lease={"schema":"pinkha-owned-validation-replica-readonly/1","state":"running","workspace":str(base),"pid":os.getpid(),"agent_id":AGENT,"conversation_id":CONV,"started":utc(),"estimate_incremental_bytes":32*MIB,"estimate_memory_bytes":256*MIB,"purpose":"Read-only exact validation-replica equivalence; no deletion/native build"}
 write(leasePath,lease)
 protectedBefore=protected_snapshot();write(base/"protected-before.json",protectedBefore)
 for p,wantedHash in [(ROOT/"crtime-r1-20261206-1756/receipt.json","548da44093acfa39fb0df163aaf965714ded58e0784c43d72335d65ec0f218d0"),(ROOT/"crtime-r1-20261206-1756/native-restore-verification.json","1b4dc0f7619231c7daea8c7e7d7dfebbbb8ac4751705cb2ad07eb75c40fc3f56"),(ROOT/"crtime-r1-20261206-1756/native-creation-verification.json","c0447cf80801ff1d9be249938507acbc63bcad07782e8b95a05a3bd3a3730274"),(PRIOR/"receipt.json","991b4484b83035a13f9681db67d1c6de9dfeb13ca607d9d205a302556176430c"),(PRIOR/"tar-verification.json","abcece1cacd4681db98c1a0a58a534cccff32e1188b287ed1cfb78b03e6ca886")]:
  plain(p,2*MIB);assert sha(p)==wantedHash
 inventoryPath=ROOT/"source-inputs/source-inventory.json";birthPath=ROOT/"source-inputs/source-birthtimes.json"
 plain(inventoryPath,12*MIB);plain(birthPath,4*MIB);assert sha(inventoryPath)==INVENTORY_SHA and sha(birthPath)==BIRTH_SHA
 inventory=json.loads(inventoryPath.read_bytes());births=json.loads(birthPath.read_bytes())
 expected={source_relative(x):x for x in inventory["entries"]};birthByName={source_relative(x):x for x in births["entries"]}
 nativePath=NATIVE_INPUT/"source-creation-timespec.json";plain(nativePath,4*MIB);assert sha(nativePath)==NATIVE_SHA
 nativeDoc=json.loads(nativePath.read_bytes());native={source_relative(x):x for x in nativeDoc["entries"]}
 assert len(expected)==13026 and set(expected)==set(birthByName)==set(native)
 assert nativeDoc["installedHeaders"]==NATIVE_HEADERS and nativeDoc["sourceMutation"] is False
 header=P("/Applications/Xcode.app/Contents/Developer/Platforms/MacOSX.platform/Developer/SDKs/MacOSX.sdk/usr/include/sys/xattr.h")
 htext=header.read_text();assert "#define XATTR_NOFOLLOW   0x0001" in htext and "#define XATTR_SHOWCOMPRESSION 0x0020" in htext
 sdk=header.parent.parent
 for name,wantedHash in NATIVE_HEADERS.items():assert sha(sdk/name)==wantedHash
 assert os.uname().machine=="arm64" and ctypes.sizeof(ctypes.c_long)==ctypes.sizeof(ctypes.c_void_p)==8
 assert ctypes.sizeof(CreationAttrList)==24 and ctypes.sizeof(CreationReturn)==20 and CreationReturn.seconds.offset==4 and CreationReturn.nanoseconds.offset==12
 r["sourceMetadataBindings"]={"inventory":INVENTORY_SHA,"birth":BIRTH_SHA,"native":NATIVE_SHA}
 repo=P("/Users/m1/builds/pinkha-next-255b921a/color-cohort")
 gitPointer=repo/".git";plain(gitPointer,4096)
 pointer=gitPointer.read_text();assert pointer.startswith("gitdir: ") and len(pointer.splitlines())==1
 gitDir=P(pointer[8:].strip());assert gitDir.is_absolute() and gitDir.resolve()==gitDir
 common=P("/Users/m1/builds/pinkha-next-255b921a/repository.git")
 assert gitDir.is_relative_to(common/"worktrees") and gitDir.stat().st_uid==501
 gitGuardPaths=[gitPointer,gitDir/"index",common/"config"]
 for guardPath in gitGuardPaths:plain(guardPath,64*MIB)
 gitBefore={str(guardPath):{"identity":identity(guardPath),"sha256":sha(guardPath)} for guardPath in gitGuardPaths}
 r["gitPrivateFilesBefore"]=gitBefore
 beforeHead=read_command(["git","--no-optional-locks","-C",str(repo),"rev-parse","HEAD"],"root-head-before")
 beforeStatus=read_command(["git","--no-optional-locks","-C",str(repo),"status","--porcelain","-z"],"root-status-before")
 assert beforeHead.strip()==b"1e640c7058d04649cd826a05cefc3258be79baf7"
 assert digest(beforeStatus)=="3852ef91bbcba5f1bd20479010c7911185a6e10cac5f31082696dc3c819e79b3"
 no_open_handles("before")
 first=replica_snapshot();archiveBefore=identity(ARCHIVE);plain(ARCHIVE,5*1024**3)
 assert archiveBefore[5]==4226498560 and archiveBefore[8]==1 and archiveBefore[9]==0
 assert sha(ARCHIVE,time.monotonic()+150)==EXPECTED_ARCHIVE and identity(ARCHIVE)==archiveBefore
 verify_restored(DESTINATION)
 verify_native_creation_after_full_original_gate(native)
 second=replica_snapshot();assert first==second and identity(ARCHIVE)==archiveBefore
 write(base/"replica-node-identities.json",{"root":str(DESTINATION),"nodes":second,"archivePath":str(ARCHIVE),"archiveIdentity":archiveBefore,"archiveSHA256":EXPECTED_ARCHIVE})
 no_open_handles("after")
 r["ownerScanAfter"]=canonical_owners()
 assert protected_snapshot()==protectedBefore
 gitAfter={str(guardPath):{"identity":identity(guardPath),"sha256":sha(guardPath)} for guardPath in gitGuardPaths}
 assert gitAfter==gitBefore,"Root Git pointer/index/config changed"
 r["gitPrivateFilesAfter"]=gitAfter
 assert read_command(["git","--no-optional-locks","-C",str(repo),"rev-parse","HEAD"],"root-head-after")==beforeHead
 assert read_command(["git","--no-optional-locks","-C",str(repo),"status","--porcelain","-z"],"root-status-after")==beforeStatus
 r.update(status="PASS_READ_ONLY_REPLICA_EQUIVALENCE",nodes=len(second),originalNodes=13026,regularFiles=10090,regularBytes=4203804903,
  archiveBytes=4226498560,archiveSHA256=EXPECTED_ARCHIVE,replicaIdentitySHA256=sha(base/"replica-node-identities.json"),
  protectedBeforeSHA256=sha(base/"protected-before.json"),protectedUnchanged=True,rootHead=beforeHead.decode().strip(),
  rootStatusSHA256=digest(beforeStatus),futureColdRequiresExactRestageRebindIfCopiesRetired=True,originalCacheRetirementAuthorized=False)
except BaseException as ex:
 r.update(status="READ_ONLY_PREFLIGHT_FAILED",error={"type":type(ex).__name__,"message":str(ex),"traceback":traceback.format_exc()})
finally:
 signal.alarm(0)
 closed=all(x.get("parentReaped") and x.get("signalAuthorityRetired") and x.get("pidAbsent") and x.get("groupAbsent") for x in r["commands"])
 r.update(finished=utc(),allOwnChildrenClosed=closed,controllerMaxRSSBytes=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss,sourceSHA256=sha(__file__))
 for lock in reversed(locks):fcntl.flock(lock,fcntl.LOCK_UN);lock.close()
 r["ownLocksReleased"]=True
 if lease is not None:
  lease.update(state="finished" if closed else "running",closure_state="verified" if closed else "pending",finished=utc() if closed else None,exit_code=0 if r["status"]=="PASS_READ_ONLY_REPLICA_EQUIVALENCE" else 1)
  write(leasePath,lease)
 save()
 print(json.dumps({"status":r["status"],"receipt":str(base/"receipt.json"),"receiptBytes":(base/"receipt.json").stat().st_size,"receiptSHA256":sha(base/"receipt.json"),"replicaIdentitySHA256":r.get("replicaIdentitySHA256"),"originalNodes":r.get("originalNodes"),"totalNodes":r.get("nodes"),"regularBytes":r.get("regularBytes"),"archiveBytes":r.get("archiveBytes"),"allOwnChildrenClosed":closed,"children":len(r["commands"]),"freeBefore":r.get("freeBefore"),"error":r.get("error"),"deletionAuthorized":False,"candidateMutations":False}))
sys.exit(0 if r["status"]=="PASS_READ_ONLY_REPLICA_EQUIVALENCE" and closed else 1)

