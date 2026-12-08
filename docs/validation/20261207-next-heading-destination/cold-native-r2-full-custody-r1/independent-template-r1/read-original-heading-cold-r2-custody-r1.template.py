import os,json,hashlib,base64,stat,signal,datetime,socket,fcntl,ctypes,tarfile,time,resource
from pathlib import Path
P=Path
signal.alarm(480)
DEADLINE=time.monotonic()+450
MIB=1024**2
def remaining():assert time.monotonic()<DEADLINE
assert socket.gethostname()=="109bcd84-6a7a-475f-9c53-0cf427912d04" and os.getuid()==os.geteuid()==501
ROOT=Path("/Users/m1/builds/pinkha-next-255b921a")
OUT=ROOT/"heading-destination-cold-r2-custody-r1"
OLD=ROOT/"heading-destination-native"
WORK=ROOT/"heading-destination"
LEDGER=Path("/Users/m1/.local/state/mac-storage")
ATTEMPT="mac1-heading-destination-cold-r2"
FAILED=OLD/ATTEMPT
CONTRACTS=ROOT/"heading-destination-preclaim/original-contracts-r2"
SOURCE="d4712b7042d0928f902e1b06a5cf114c685291bd"
AGENT="agent-30674a23edc04dc3b3771c6d255c64dd"
CONV="conv-255b921ab603498188a57fe1ea49dfdb"
EXPECTED_ACTUAL_CUSTODY=None
assert isinstance(EXPECTED_ACTUAL_CUSTODY,dict),"UNBOUND_ACTUAL_COMPLETE_CUSTODY"
ACTUAL_DIRECT=json.loads('{".heading-cold-owner.json":{"bytes":613,"sha256":"b34a82abba6c6fcad9959164f0ffc02aa3c88f5530d59ea6c05b3421b00b8f64"},"PinkhaAuthoringSidebar-grammar.log":{"bytes":0,"sha256":"e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855"},"PinkhaNativeHeadingDestination-grammar.log":{"bytes":0,"sha256":"e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855"},"PinkhaNativeHeadingDestinationTests-grammar.log":{"bytes":0,"sha256":"e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855"},"app-grammar.json":{"bytes":2809,"sha256":"9340ed5559ba2bd0a0ceac0db4b0d731e853ddbbdeb21c82de893b1e41f16639"},"before-native-cold-dependency.json":{"bytes":122784,"sha256":"08e41b75407df5c7fd2a61baa5a2953994fac72a3884f194e223bfc5da3a1583"},"cold-budget-observations.jsonl":{"bytes":41497,"sha256":"6e2482e305c6398ae2c80ad30d82427631810025d749e0985655493cf26a3b1c"},"cold-original-package-before.json":{"bytes":81062,"sha256":"e1510d9db24cff2d8ce42fb859e612ad30b1e532f6ebf3c6335a35d55eef4713"},"cold-preparation.json":{"bytes":4368,"sha256":"d62220b5930e8b97d97d32948550618a504bf57edb77ec612a39028a17c935e7"},"controller-error.json":{"bytes":1574804,"sha256":"0450da13eafdd722fe833fb5a5566a7d729742b2cef6c6c190344761e4cd72aa"},"dependency-before.json":{"bytes":78550,"sha256":"951a13207a9e36cd7c681ec54c0b18bf2b9220c8b6845c3725c4a84fd3360e46"},"managed-lease-closure.json":{"bytes":24629,"sha256":"156f763407ff0d87c14d3fe580cb60110e4186821f51bb7519f1bfe2791ab38d"},"pid.json":{"bytes":68,"sha256":"1bb46c2d6d1f9667e40326506fa67f1495b096b53e937e4a37e70422b22fdafa"},"prior-fc4-dependency-manifest.json":{"bytes":78550,"sha256":"951a13207a9e36cd7c681ec54c0b18bf2b9220c8b6845c3725c4a84fd3360e46"},"prior-source-freeze.json":{"bytes":190731,"sha256":"3b017810e1c239ba809f02fbb2ac38052d14d9deecc863618609682282c871eb"},"progress.jsonl":{"bytes":7328,"sha256":"d1cbd598d10c897e1614bba3fafc029aa9a7a27873207270bdeb0951f5471751"},"receipt.json":{"bytes":1601562,"sha256":"6a5c950bf42a73f0f3d5b6edce4010ce6eb00be4c696de25d58bb1e9a4de4b3c"},"source-before.json":{"bytes":58977,"sha256":"59ea8c04a4a8f0d5874eb7b775bb3385dd0e28a3f409334e7c383ff3dde6487a"},"source-contracts-before.json":{"bytes":5075,"sha256":"bbf0e4041dd7e7a944b06c61204c18a5dfc01826560a784ab211f5083f29eb12"},"swift-resolve.log":{"bytes":376,"sha256":"dff5702a7f9ef2b668cd26b6ebe7bb5ac8166c8e0cc0466a35d64784e9155c09"},"swift-test.log":{"bytes":79,"sha256":"412f4ae722d0ca7e9341e49dfaa968f79d0a5c98336e0e6696c6ef43a702c81f"}}')
EXTRA_FILES=json.loads('{"accepted-excerpt/custodyLease.json":{"bytes":2686,"path":"/Users/m1/.local/state/mac-storage/leases/pinkha-excerpt-find-success-custody-r1.json","sha256":"2e2a2eb611a2f590d818783c41e8fb18aa78a56c1a791412037d5e93bae18407"},"accepted-excerpt/custodyReceipt.json":{"bytes":1227079,"path":"/Users/m1/builds/pinkha-next-255b921a/excerpt-find-native/success-seal-r1-controller.json","sha256":"cf57405d13ce255a2ea5f98a3f9d7bcd4539573e6447b08c21bfbf92e5eee49a"},"accepted-excerpt/independentCustodyClosure.json":{"bytes":34291,"path":"/Users/m1/builds/pinkha-next-255b921a/excerpt-find-native/success-seal-r1-independent-closure.json","sha256":"891f9ad2047e9c5481fd13463983210b04f5515e4840ed94822e115fe315f71f"},"accepted-excerpt/inputMap.json":{"bytes":21173,"path":"/Users/m1/builds/pinkha-next-255b921a/excerpt-find-native/excerpt-find-307b962-evidence-r1-metadata/verification-inputs.json","sha256":"01e1399617f94cf65975618b3f54986225e3f41e390fe337d4f466d481121fa0"},"accepted-excerpt/native-binaryManifest.json":{"bytes":8299,"path":"/Users/m1/builds/pinkha-next-255b921a/excerpt-find-native/mac1-excerpt-find-r1-warm/binary-manifest.json","sha256":"9b7d0512409aef415778f58492c237528994bcf556ff0609060afd0b881f20eb"},"accepted-excerpt/native-independentClosure.json":{"bytes":15912,"path":"/Users/m1/builds/pinkha-next-255b921a/excerpt-find-native/mac1-excerpt-find-r1-warm/independent-readback-r1/receipt.json","sha256":"a9f881b1509c2c47001d0d1a1befc70727d4bfabfed2f88ce71aabd57109f54e"},"accepted-excerpt/native-log.json":{"bytes":10341,"path":"/Users/m1/builds/pinkha-next-255b921a/excerpt-find-native/mac1-excerpt-find-r1-warm/swift-test.log","sha256":"cec4b3fd506389f65efcd6faf0f050c030ed5b3d5c5493ba30645313326d2438"},"accepted-excerpt/native-managedClosure.json":{"bytes":4127,"path":"/Users/m1/builds/pinkha-next-255b921a/excerpt-find-native/mac1-excerpt-find-r1-warm/managed-lease-closure.json","sha256":"ee51857bb0e7834fc74efa16f8a36f69121475adf978ac8a9662e9056a28e9fd"},"accepted-excerpt/native-managedLease.json":{"bytes":3110,"path":"/Users/m1/.local/state/mac-storage/leases/85e0f5a68b3410efcdb673f3.direct-swiftpm.json","sha256":"15ab4486916289b05db99e2d9ed4556f44be5178b6d367d709808a8dc92a9444"},"accepted-excerpt/native-receipt.json":{"bytes":1332113,"path":"/Users/m1/builds/pinkha-next-255b921a/excerpt-find-native/mac1-excerpt-find-r1-warm/receipt.json","sha256":"e51c685e8537e96ceafa71de6189e42aeee296c44aa9bc3fb4f7632d6a1561a2"},"accepted-excerpt/rootProof.json":{"bytes":2182927,"path":"/Users/m1/builds/pinkha-next-255b921a/excerpt-find-native/root-complete-verification-r1.json","sha256":"d164b9f5a305f6c085d20c67d2ca43ac9a29622f1365e22ef6dbf346fda0d9fe"},"accepted-excerpt/rootProofIndependentClosure.json":{"bytes":6771,"path":"/Users/m1/builds/pinkha-next-255b921a/excerpt-find-native/root-complete-verification-r1-independent-closure.json","sha256":"317d10f0f1f4637030e3faba4b1d343949aa3e7fb31d45df237d2a52ad14e54a"},"dispatch/controller-cold-r2-dispatch.json":{"bytes":569,"path":"/Users/m1/builds/pinkha-next-255b921a/heading-destination-native/controller-cold-r2-dispatch.json","sha256":"0a802b54dba099f9790e5a36e65bc4f7af90079a391d5a7922a8db00852f119d"},"leases/original-native.json":{"bytes":17197,"path":"/Users/m1/.local/state/mac-storage/leases/f69cf7336cbd8537f0da6502.direct-swiftpm.json","sha256":"bb5ef77ec9c489fb25e29c9a534168459a9839fe8cc2a63f50edbb62c2637c15"},"pins/parent.json":{"bytes":433,"path":"/Users/m1/builds/pinkha-next-255b921a/excerpt-find/.storage-pin","sha256":"43761d81cbb40922b4534c493581725fd0966f3ec7c15b903eb50cb1f8ced189"},"pins/workspace.json":{"bytes":449,"path":"/Users/m1/builds/pinkha-next-255b921a/heading-destination/.storage-pin","sha256":"bd94bd161729cec4b6b8bab3e35ce56e279f12930742bd2bd741d6d7c82ac671"},"source-stage/actual-stage.json":{"bytes":1495720,"path":"/Users/m1/builds/pinkha-next-255b921a/heading-destination-preclaim/cold-controller-stage-r2.json","sha256":"a39c545bac9e6795586d92b2ce1551dbff928b45280b841951259b73a92a979b"},"source-stage/sourceClosure.json":{"bytes":16876,"path":"/Users/m1/builds/pinkha-next-255b921a/heading-destination-preclaim/source-full-package-freeze-r2-independent-closure.json","sha256":"6683e61d2a64f295ff68d12c5e3f307d6348fa1b479c8f3508b5174a47b38173"},"source-stage/sourceFreeze.json":{"bytes":190731,"path":"/Users/m1/builds/pinkha-next-255b921a/heading-destination-preclaim/native-source-freeze-r2.json","sha256":"3b017810e1c239ba809f02fbb2ac38052d14d9deecc863618609682282c871eb"},"source-stage/sourcePhase.json":{"bytes":1736604,"path":"/Users/m1/builds/pinkha-next-255b921a/heading-destination-preclaim/source-full-package-freeze-r2.json","sha256":"cf92ac87943e1aaa169f44d99c0408a30cce4e0f717676cd08953b0991fce11a"}}')
HISTORY_PACKETS=json.loads('{"excerpt.tar.gz":{"hashKey":"previousPacketSHA256","path":"/Users/m1/builds/pinkha-next-255b921a/excerpt-find-native/excerpt-find-307b962-evidence-r1.tar.gz","pathKey":"previousPacket","sha256":"6ff777a1fa450ab977264a4399c1b68bdbf9bedffea6e9243188f5d87730f10c"},"heading.tar.gz":{"hashKey":"historicalHeadingPacketSHA256","path":"/Users/m1/builds/pinkha-next-255b921a/heading-hierarchy-native/heading-hierarchy-13f560-evidence-r1.tar.gz","pathKey":"historicalHeadingPacket","sha256":"a9540e436136abfc68d41187e55c9d3caae35f605ca153fa8571968d66bb4d0a"},"study.tar.gz":{"hashKey":"historicalStudyPacketSHA256","path":"/Users/m1/builds/pinkha-next-255b921a/source-study-native/source-study-22302a3-evidence-r1.tar.gz","pathKey":"historicalStudyPacket","sha256":"6b9e9403e437713f2112ef44455bcd09fed4e642a0a48d8274353a5c43a02253"},"topic.tar.gz":{"hashKey":"historicalTopicPacketSHA256","path":"/Users/m1/builds/pinkha-next-255b921a/topic-questions-native/topic-questions-c9fea61-evidence-r2.tar.gz","pathKey":"historicalTopicPacket","sha256":"aaa251acdca979724ee933ff68d60df846cf5c9f19e72da8827ba4b0527bf3c1"}}')
ORIGINAL_LOCKS=json.loads('{"accepted-excerpt-workspace.lock":"/Users/m1/.local/state/mac-storage/locks/013801835c76e3ef8fff6b25.workspace.lock","heading-workspace.lock":"/Users/m1/.local/state/mac-storage/locks/e23e412db3acf3f819a12ca1.workspace.lock","research-native.lock":"/Users/m1/builds/pinkha-next-255b921a/.research-native.lock"}')
ORIGINAL_PIDS=json.loads('[60101,60137,60138,60139,60261,60262,60263,60264,60265,60266,60269,60270,60271,60272,60273,60274,60279,60280,60281,60282]')
def stable(s):return (s.st_dev,s.st_ino,s.st_mode,s.st_uid,s.st_gid,s.st_nlink,s.st_size,s.st_mtime_ns,s.st_ctime_ns,getattr(s,"st_birthtime",None),getattr(s,"st_flags",None))
def read(p,expected=None):
 p=Path(p);a=p.lstat()
 assert stat.S_ISREG(a.st_mode) and a.st_uid==501 and not p.is_symlink() and p.resolve()==p and a.st_size<=8*1024**2
 b=p.read_bytes();assert stable(a)==stable(p.lstat())
 h=hashlib.sha256(b).hexdigest()
 if expected is not None:assert h==expected,str(p)
 return b,{"path":str(p),"bytes":len(b),"sha256":h,"mode":stat.S_IMODE(a.st_mode)}

libc=ctypes.CDLL("/usr/lib/libSystem.B.dylib",use_errno=True)
libc.listxattr.argtypes=[ctypes.c_char_p,ctypes.c_void_p,ctypes.c_size_t,ctypes.c_int];libc.listxattr.restype=ctypes.c_ssize_t
libc.getxattr.argtypes=[ctypes.c_char_p,ctypes.c_char_p,ctypes.c_void_p,ctypes.c_size_t,ctypes.c_uint32,ctypes.c_int];libc.getxattr.restype=ctypes.c_ssize_t
def native_xattrs(path):
    """Original Darwin getter contract, retaining complete raw values."""
    remaining()
    pb=os.fsencode(path);flags=0x0001|0x0020
    count=libc.listxattr(pb,None,0,flags)
    if count<0:
        error=ctypes.get_errno();raise OSError(error,os.strerror(error),str(path))
    if count>MIB:raise RuntimeError("xattr names exceed finite bound")
    if count==0:return {}
    buffer=ctypes.create_string_buffer(count)
    actual=libc.listxattr(pb,buffer,count,flags)
    if actual<0:
        error=ctypes.get_errno();raise OSError(error,os.strerror(error),str(path))
    if actual!=count:raise RuntimeError("xattr name set changed "+str(path))
    names=buffer.raw[:actual].split(b"\0")
    assert names[-1]==b"" and all(names[:-1]) and len(names[:-1])==len(set(names[:-1]))
    result={}
    for name in sorted(names[:-1]):
        remaining()
        n=libc.getxattr(pb,name,None,0,0,flags)
        if n<0:
            error=ctypes.get_errno();raise OSError(error,os.strerror(error),str(path))
        if n>MIB:raise RuntimeError("xattr payload exceeds unchanged finite bound")
        value=ctypes.create_string_buffer(max(n,1))
        got=libc.getxattr(pb,name,value,n,0,flags)
        if got<0:
            error=ctypes.get_errno();raise OSError(error,os.strerror(error),str(path))
        if got!=n:raise RuntimeError("xattr changed "+str(path))
        result[os.fsdecode(name)]=base64.b64encode(value.raw[:n]).decode()
    return result

def stream_hash(p):
 a=p.lstat();assert stat.S_ISREG(a.st_mode) and a.st_uid==501 and not p.is_symlink()
 h=hashlib.sha256();count=0
 with p.open("rb") as f:
  for block in iter(lambda:f.read(MIB),b""):remaining();h.update(block);count+=len(block)
 assert stable(a)==stable(p.lstat()) and count==a.st_size
 return h.hexdigest()
files={};parsed={}
for key,p in [("receipt",OUT/"receipt.json"),("lease",LEDGER/"leases"/"pinkha-heading-destination-cold-r2-full-custody-r1.json"),("source",OUT/"executed-failure-custody.py")]:
 b,row=read(p,"84db459374286af2f033617da08fba22104ead2f99b6c9183d7e3d2a83712afd" if key=="source" else EXPECTED_ACTUAL_CUSTODY[key]["sha256"])
 assert len(b)==EXPECTED_ACTUAL_CUSTODY[key]["bytes"] if key!="source" else len(b)==55892
 row["base64"]=base64.b64encode(b).decode();files[key]=row
 if key!="source":parsed[key]=json.loads(b)
r,l=parsed["receipt"],parsed["lease"]
assert r["agent_id"]==AGENT and r["conversation_id"]==CONV and r["attempt"]==ATTEMPT
assert r["sourceSHA256"]=="84db459374286af2f033617da08fba22104ead2f99b6c9183d7e3d2a83712afd"
assert r["status"]=="ORIGINAL_BUILD_INTERRUPTION_SEALED_NO_NATIVE_REPLAY" and r["exit"]==0 and r["allOwnChildrenClosed"] is True and r["closure_pending"] is False
assert not r.get("error") and r["originalFailureCustodyComplete"] is True
assert r["nativeInvocations"]==0 and r["oldNativeTests"] is None and r["actualCases"] is None
assert r["oldResolveExit"]==0 and r["oldNativeExit"]==-15 and r["oldNativeDispatched"] is True
assert r["oldNativeResult"]=="BUILD_INTERRUPTED_AT_LOGICAL_BYTE_CEILING"
assert r["oldNativeObservedStartedMethods"]==r["oldNativeObservedPassedMethods"]==r["oldNativeObservedFailedMethods"]==0
assert r["controller_pid"]==r["controller_pgid"]==EXPECTED_ACTUAL_CUSTODY["controllerPID"]
assert r["cacheReuseAuthorized"] is False and r["originalOwnersReleased"] is False
assert r["originalBefore"]==r["originalAfter"] and r["originalPackageBefore"]==r["originalPackageAfter"]
assert l["agent_id"]==AGENT and l["conversation_id"]==CONV and l["workspace"]==str(OUT)
assert l["state"]=="finished" and l["exit"]==0 and l["closure_pending"] is False and l["closure_state"]=="verified"
assert l["pid"]==r["controller_pid"] and l["pgid"]==r["controller_pgid"]
assert len(r["commands"])==2 and [x["label"] for x in r["commands"]]==["read-1","read-2"]
pairs=[("custody-controller",r["controller_pid"],r["controller_pgid"])]
for x in r["commands"]:
 assert x["parentReaped"] and x["signalAuthorityRetired"] and x["closureVerified"]
 pairs.append((x["label"],x["pid"],x["pgid"]))
fixed=ORIGINAL_PIDS
assert len(fixed)==20 and [x["pid"] for x in r["originalBefore"]["actualOriginalProcesses"]]==fixed
for x in r["originalBefore"]["actualOriginalProcesses"]:pairs.append(("original-"+str(x["pid"]),x["pid"],x["pgid"]))
def absent(n,group=False):
 assert type(n) is int and n>1
 try:(os.killpg if group else os.kill)(n,0);return False
 except ProcessLookupError:return True
 except PermissionError:return False
observations=[{"label":label,"pid":pid,"pgid":pgid,"pidAbsent":absent(pid),"groupAbsent":absent(pgid,True),"signalsSent":False} for label,pid,pgid in pairs]
assert all(x["pidAbsent"] and x["groupAbsent"] for x in observations)
locks=[]
for name,path in ORIGINAL_LOCKS.items():
 p=Path(path);fd=os.open(p,os.O_RDONLY|os.O_NOFOLLOW)
 try:
  a=os.fstat(fd);assert stat.S_ISREG(a.st_mode) and a.st_uid==501
  fcntl.flock(fd,fcntl.LOCK_EX|fcntl.LOCK_NB);locks.append({"path":str(p),"free":True,"noCreateOrWrite":True})
 finally:os.close(fd)
b,mrow=read(OUT/"complete-manifest.json",r["manifestSHA256"])
mrow["base64"]=base64.b64encode(b).decode();files["manifest"]=mrow
manifest=json.loads(b);rows=manifest["rows"];assert manifest["attempt"]==ATTEMPT and len(rows)==manifest["members"]==EXPECTED_ACTUAL_CUSTODY["archive"]["members"]
assert mrow["sha256"]==EXPECTED_ACTUAL_CUSTODY["manifest"]["sha256"] and mrow["bytes"]==EXPECTED_ACTUAL_CUSTODY["manifest"]["bytes"]
assert manifest["maximumLogicalFileBytes"]==manifest["maximumSingleLogicalFileBytes"]==64*1024**3
assert sum(x["size"] for x in rows.values() if x["type"]=="file")<=64*1024**3
assert all(x["size"]<=64*1024**3 for x in rows.values() if x["type"]=="file")
archive=OUT/"complete-original-failure.tar.gz"
EXPECTED_ARCHIVE=EXPECTED_ACTUAL_CUSTODY["archive"]
assert EXPECTED_ARCHIVE["path"]==str(archive) and EXPECTED_ARCHIVE["bytes"]<=1024**3
assert r["originalFailureArchive"]==EXPECTED_ARCHIVE
assert archive.stat().st_size==EXPECTED_ARCHIVE["bytes"] and stream_hash(archive)==EXPECTED_ARCHIVE["sha256"]
seen=set();total=0
with tarfile.open(archive,"r|gz") as tf:
 for member in tf:
  remaining();assert member.name in rows and member.name not in seen;seen.add(member.name);row=rows[member.name]
  assert (member.mode,member.uid,member.gid)==(row["mode"],row["uid"],row["gid"])
  assert member.pax_headers["mtime"]==str(row["mtime_ns"]//1000000000)+"."+str(row["mtime_ns"]%1000000000).zfill(9)
  if row["type"]=="directory":assert member.isdir()
  elif row["type"]=="symlink":assert member.issym() and member.linkname==row["target"]
  else:
   assert member.isfile() and member.size==row["size"];h=hashlib.sha256();count=0
   with tf.extractfile(member) as f:
    for block in iter(lambda:f.read(MIB),b""):remaining();h.update(block);count+=len(block)
   assert count==row["size"] and h.hexdigest()==row["sha256"];total+=count
assert seen==set(rows) and total==EXPECTED_ARCHIVE["fileBytes"]==manifest["actualLogicalFileBytes"]
assert sum(x["allocatedBytes"] for x in rows.values())==manifest["actualAllocatedPathBytes"]
assert manifest["allocatedBytesArePerPathNotUniqueExtentAccounting"] is True
assert manifest["originalSparseFilesNotRewritten"] is True and manifest["sparseExtentRestorationQualified"] is False
assert manifest["allocationBlocksRecorded"] is True
def native_path(name):
    if name=="original-controls" or name.startswith("original-controls/"):return OLD/name.removeprefix("original-controls/") if name!="original-controls" else OLD
    if name.startswith("original-source/"):return WORK/name.removeprefix("original-source/")
    if name.startswith("original-contracts/"):return CONTRACTS/name.removeprefix("original-contracts/")
    if name.startswith("original-evidence/"):return P(EXTRA_FILES[name.removeprefix("original-evidence/")]["path"])
    if name.startswith("historical-packets/"):return P(HISTORY_PACKETS[name.removeprefix("historical-packets/")]["path"])
    if name.startswith("historical-pointers/"):return ROOT/name.removeprefix("historical-pointers/")
    assert name.startswith("original-locks/") and name.count("/")==1
    return P(ORIGINAL_LOCKS[name.split("/",1)[1]])

nonempty_xattrs=0
for name,row in rows.items():
 remaining();p=native_path(name);a=p.lstat()
 assert (stat.S_IMODE(a.st_mode),a.st_uid,a.st_gid,a.st_mtime_ns,a.st_ctime_ns,a.st_dev,a.st_ino,a.st_nlink,getattr(a,"st_birthtime",None),getattr(a,"st_flags",None))==(row["mode"],row["uid"],row["gid"],row["mtime_ns"],row["ctime_ns"],row["dev"],row["ino"],row["nlink"],row["birthtime"],row["flags"])
 if row["type"]=="file":assert stat.S_ISREG(a.st_mode) and a.st_size==row["size"] and stream_hash(p)==row["sha256"]
 elif row["type"]=="directory":assert stat.S_ISDIR(a.st_mode)
 else:assert stat.S_ISLNK(a.st_mode) and os.readlink(p)==row["target"]
 attrs=native_xattrs(p);assert attrs==row["xattrsBase64"]
 nonempty_xattrs+=bool(attrs)
 assert a.st_blocks==row["blocks512"] and a.st_blocks*512==row["allocatedBytes"]
 assert stable(a)==stable(p.lstat()) and p.lstat().st_blocks==a.st_blocks
# Reconstruct complete membership; no .build, .next, Git, source or cache filtering.
members=set()
def collect(p,name):
 remaining();assert len(members)<EXPECTED_ARCHIVE["members"] and name not in members;members.add(name)
 a=p.lstat()
 if stat.S_ISDIR(a.st_mode):
  for child in p.iterdir():collect(child,name+"/"+child.name)
collect(OLD,"original-controls")
source_rows=json.loads(read(FAILED/"source-before.json",ACTUAL_DIRECT["source-before.json"]["sha256"])[0]);assert len(source_rows)==301
for name in sorted(source_rows):collect(WORK/name,"original-source/"+name)
contract_rows=json.loads(read(FAILED/"source-contracts-before.json",ACTUAL_DIRECT["source-contracts-before.json"]["sha256"])[0]);assert len(contract_rows)==13
for name,row in sorted(contract_rows.items()):collect(Path(row["path"]),"original-contracts/"+name)
for name,row in sorted(EXTRA_FILES.items()):collect(Path(row["path"]),"original-evidence/"+name)
for name,row in sorted(HISTORY_PACKETS.items()):collect(Path(row["path"]),"historical-packets/"+name)
for name,path in ORIGINAL_LOCKS.items():collect(Path(path),"original-locks/"+name)
prep=json.loads(read(FAILED/"cold-preparation.json",ACTUAL_DIRECT["cold-preparation.json"]["sha256"])[0])
for group in ["originalMetadata","acceptedHeadingMetadata","acceptedStudyMetadata","acceptedExcerptMetadata"]:
 for path,row in sorted(prep[group].items()):
  if row is not None:collect(Path(path),"historical-pointers/"+str(Path(path).relative_to(ROOT)))
assert members==set(rows)
def read_exact(path,expected=None,limit=16*MIB,owner=501):
    path=P(path);before=path.lstat()
    assert stat.S_ISREG(before.st_mode) and not path.is_symlink() and (owner is None or before.st_uid==owner)
    assert path.resolve()==path and before.st_size<=limit
    raw=path.read_bytes()
    assert stable(before)==stable(path.lstat()),"Stable file identity changed"
    if expected:assert hashlib.sha256(raw).hexdigest()==expected
    return raw


def original_package():
    freeze=json.loads(read_exact(FAILED/"prior-source-freeze.json",ACTUAL_DIRECT["prior-source-freeze.json"]["sha256"]))
    source=json.loads(read_exact(FAILED/"source-before.json",ACTUAL_DIRECT["source-before.json"]["sha256"]))
    assert freeze["source"]==SOURCE and freeze["sourceCount"]==301 and freeze["sourceBytes"]==3628921
    assert source==freeze["sourceManifest"] and len(source)==len(freeze["sourceGitBindings"])==301
    result=[]
    for name,row in sorted(source.items()):
        rel=P(name);assert not rel.is_absolute() and ".." not in rel.parts
        raw=read_exact(WORK/rel,row["sha256"],limit=8*MIB);st=(WORK/rel).lstat();git=freeze["sourceGitBindings"][name]
        assert len(raw)==row["size"]==git["literalBytes"] and row["sha256"]==git["literalSHA256"]
        assert git["source"]==SOURCE and git["gitMode"]=="100644" and stat.S_IMODE(st.st_mode)==git["filesystemMode"]
        assert hashlib.sha1(b"blob "+str(len(raw)).encode()+b"\0"+raw).hexdigest()==git["gitBlob"]
        result.append({"path":name,"bytes":len(raw),"sha256":row["sha256"],"gitBlob":git["gitBlob"],"mode":stat.S_IMODE(st.st_mode)})
    assert sum(x["bytes"] for x in result)==3628921
    contracts=json.loads(read_exact(FAILED/"source-contracts-before.json",ACTUAL_DIRECT["source-contracts-before.json"]["sha256"]))
    assert len(contracts)==len(freeze["originalContracts"])==13 and set(contracts)==set(freeze["originalContracts"])
    contract_result=[]
    for name,row in sorted(contracts.items()):
        expected=freeze["originalContracts"][name];path=P(row["path"])
        assert path==CONTRACTS/P(name) and row["path"]==expected["path"]
        data=read_exact(path,row["sha256"],limit=8*MIB)
        assert len(data)==row["bytes"]==expected["bytes"] and row["sha256"]==expected["sha256"]
        assert stat.S_IMODE(path.lstat().st_mode)==row["mode"]
        assert hashlib.sha1(b"blob "+str(len(data)).encode()+b"\0"+data).hexdigest()==expected["gitBlob"]
        contract_result.append({"path":str(path),"bytes":len(data),"sha256":row["sha256"],"gitBlob":expected["gitBlob"],"mode":row["mode"]})
    copies=json.loads(read_exact(FAILED/"cold-original-package-before.json",ACTUAL_DIRECT["cold-original-package-before.json"]["sha256"]))
    assert len(copies)==298 and set(copies)=={name for name in source if name.startswith("Modules/PinkhaKit/")}
    for name,row in sorted(copies.items()):
        path=FAILED/"original-package/PinkhaKit"/P(name).relative_to("Modules/PinkhaKit")
        data=read_exact(path,row["sha256"],limit=8*MIB)
        assert len(data)==row["size"]==source[name]["size"] and row["sha256"]==source[name]["sha256"]
        assert stat.S_IMODE(path.lstat().st_mode)==row["mode"]
        assert hashlib.sha1(b"blob "+str(len(data)).encode()+b"\0"+data).hexdigest()==row["gitBlob"]
    dependency=json.loads(read_exact(FAILED/"before-native-cold-dependency.json",ACTUAL_DIRECT["before-native-cold-dependency.json"]["sha256"]))
    raw=json.loads(read_exact(FAILED/"receipt.json",ACTUAL_DIRECT["receipt.json"]["sha256"]))
    dep=P(dependency["path"]);assert dep==P(raw["coldActualDependencyPath"]) and dep.parent==FAILED/"private-cache/scratch/checkouts"
    assert dep.resolve()==dep and dependency["head"]=="fc4b0aca347e6ad9f9172231b3f06d0fba184fea"
    rows=json.loads(read_exact(FAILED/"dependency-before.json",ACTUAL_DIRECT["dependency-before.json"]["sha256"]))
    prior=json.loads(read_exact(FAILED/"prior-fc4-dependency-manifest.json",ACTUAL_DIRECT["prior-fc4-dependency-manifest.json"]["sha256"]))
    kit=json.loads(read_exact(OLD/"cold-r2-control-inputs/original-fc4-git-inputs.json","45f25ddb5f09171a5bc17751ad4d6761655a24dab76bdec3e58790c92861403a"))
    assert rows==prior and len(rows)==len(dependency["files"])==417
    assert kit["revision"]==dependency["head"] and set(kit["files"])==set(rows)==set(dependency["files"])
    stack=[dep];members=set();walked=0;dep_result=[]
    while stack:
        remaining();assert walked<4096
        path=stack.pop();st=path.lstat();walked+=1;rel=path.relative_to(dep)
        if rel.parts and rel.parts[0]==".git":continue
        assert not path.is_symlink()
        if stat.S_ISDIR(st.st_mode):stack.extend(path.iterdir());continue
        assert stat.S_ISREG(st.st_mode);name=str(rel);assert name in rows;members.add(name)
        data=read_exact(path,rows[name]["sha256"],limit=8*MIB);row=dependency["files"][name]
        assert len(data)==rows[name]["size"]==row["size"] and rows[name]["sha256"]==row["sha256"]
        assert stat.S_IMODE(st.st_mode)==row["mode"]
        assert hashlib.sha1(b"blob "+str(len(data)).encode()+b"\0"+data).hexdigest()==row["gitBlob"]==kit["files"][name]["gitBlob"]
        assert bool(st.st_mode&0o111)==(kit["files"][name]["mode"]=="100755")
        dep_result.append({"path":name,"bytes":len(data),"sha256":row["sha256"],"gitBlob":row["gitBlob"],"mode":row["mode"]})
    assert members==set(rows)
    prep=json.loads(read_exact(FAILED/"cold-preparation.json",ACTUAL_DIRECT["cold-preparation.json"]["sha256"]))
    pointers={}
    for group in ["originalMetadata","acceptedHeadingMetadata","acceptedStudyMetadata","acceptedExcerptMetadata"]:
        assert len(prep[group])==4
        for name,expected in sorted(prep[group].items()):
            assert name not in pointers;path=P(name);assert path.is_absolute() and ".." not in path.parts
            try:st=path.lstat()
            except FileNotFoundError:st=None
            if st is None:actual=None
            else:
                data=read_exact(path,limit=8*MIB);actual={"bytes":len(data),"sha256":hashlib.sha256(data).hexdigest()}
            assert actual==expected;pointers[name]=actual
    assert len(pointers)==16
    assert not os.path.lexists("/Users/m1/caches/DerivedData/pinkha-next-255b921a-source-drop-review")
    return {"source":SOURCE,"files":result,"filesCount":301,"bytes":3628921,"originalContracts":contract_result,
            "originalContractsCount":13,"originalColdCopyCount":298,"originalDependencyFiles":sorted(dep_result,key=lambda x:x["path"]),
            "originalDependencyFilesCount":417,"originalDependency":dependency["head"],"priorPointers":pointers,
            "fixtureMethodsUnchanged":10,"actualAppGrammarOnly":3,"nativeAcceptanceInferred":False}


expected={str(FAILED/name):row for name,row in ACTUAL_DIRECT.items()}
expected.update({row["path"]:row for row in EXTRA_FILES.values()})
originals=[]
for path,row in sorted(expected.items()):
 b,item=read(path,row["sha256"]);assert len(b)==row["bytes"];originals.append(item)
package_result=original_package();assert package_result==r["originalPackageAfter"]
assert package_result["filesCount"]==301 and package_result["originalContractsCount"]==13 and package_result["originalDependencyFilesCount"]==417
for row in r["originalAfter"]["selectedFiles"]+r["originalAfter"]["extraFiles"]:
 b,actual=read(row["path"],row["sha256"]);assert len(b)==row["bytes"]
assert len(originals)==len(expected) and len(observations)==23
assert len(r["originalAfter"]["selectedFiles"])==21 and len(r["originalAfter"]["extraFiles"])==len(EXTRA_FILES)
assert r["originalAfter"]["actualObservedMethods"]=={"started":[],"passed":[],"failed":[]}
assert r["originalAfter"]["actualGrammarExits"]==[0,0,0]

summary={"schema":"pinkha.heading-destination-cold-r2-complete-failure-independent-closure/1",
 "atUTC":datetime.datetime.now(datetime.timezone.utc).isoformat(),"readerPID":os.getpid(),"readerPGID":os.getpgrp(),
 "files":files,"observations":observations,"locks":locks,"originalBindings":originals,"original301Files":package_result["files"],"original13Contracts":package_result["originalContracts"],"original417DependencyFiles":package_result["originalDependencyFiles"],
 "original16Pointers":package_result["priorPointers"],"actualObservedMethodCounts":{"started":0,"passed":0,"failed":0},"actualGrammarExits":[0,0,0],
 "actualResolveExit":0,"actualNativeExit":-15,"actualTests":None,"actualCases":None,
 "originalRawResultAndLeasesUnchanged":True,"custodyPass":True,"archive":r["originalFailureArchive"],
 "allActualMembersIndependentlyReadAndMatched":True,"allActualOriginalNodesRawXattrsAndAllocationMetadataCurrentlyExact":True,
 "logicalFileBytes":total,"nonemptyXattrNodes":nonempty_xattrs,"actualCustodyControllerAndChildrenClosed":True,
 "noSourceOrLeaseWrites":True,"sparseExtentRestoreOrDeletionQualified":False,"resourceReleaseRequiresRootDisposition":True}
payload=json.dumps(summary,sort_keys=True)
assert len(payload.encode())<=16*MIB
assert int(resource.getrusage(resource.RUSAGE_SELF).ru_maxrss)<=232*MIB
print(payload)
