import os,json,hashlib,base64,stat,signal,datetime,socket,fcntl,ctypes,tarfile,time,resource
from pathlib import Path
signal.alarm(480)
DEADLINE=time.monotonic()+450
MIB=1024**2
def remaining():assert time.monotonic()<DEADLINE
assert socket.gethostname()=="109bcd84-6a7a-475f-9c53-0cf427912d04" and os.getuid()==os.geteuid()==501
OUT=Path("/Users/m1/builds/pinkha-next-synchronized-dictionary-failure-custody-255b921a/baseline-r1-budget-race")
OLD=Path("/Users/m1/builds/pinkha-next-synchronized-dictionary-controls-255b921a/native-r1")
WORK=Path("/Users/m1/builds/pinkha-next-synchronized-dictionary-baseline-r1-255b921a")
LEDGER=Path("/Users/m1/.local/state/mac-storage")
ATTEMPT="baseline-r1-20261207"
AGENT="agent-3f0aa566e5f5467cb3a39b8f30884658"
CONV="conv-255b921ab603498188a57fe1ea49dfdb"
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
for key,p in [("receipt",OUT/"receipt.json"),("lease",LEDGER/"leases"/"pinkha-next-synchronized-dictionary-255b921a-baseline-r1-failure-custody.json"),("source",OUT/"executed-failure-custody.py")]:
 b,row=read(p,"7b1e0d296b116d8fd35651545c25ef8aa2bc45f51544505ad2ff9d5d6c200ca2" if key=="source" else None)
 row["base64"]=base64.b64encode(b).decode();files[key]=row
 if key!="source":parsed[key]=json.loads(b)
r,l=parsed["receipt"],parsed["lease"]
assert r["agent_id"]==AGENT and r["conversation_id"]==CONV and r["attempt"]==ATTEMPT
assert r["sourceSHA256"]=="7b1e0d296b116d8fd35651545c25ef8aa2bc45f51544505ad2ff9d5d6c200ca2"
assert r["status"]=="ORIGINAL_BUILD_INTERRUPTION_SEALED_NO_NATIVE_REPLAY" and r["exit"]==0 and r["allOwnChildrenClosed"] is True and r["closure_pending"] is False
assert not r.get("error") and r["originalFailureCustodyComplete"] is True
assert r["nativeInvocations"]==0 and r["oldNativeTests"] is None and r["actualCases"] is None
assert r["oldResolveExit"]==0 and r["oldNativeExit"]==-15 and r["oldNativeDispatched"] is True
assert r["oldNativeResult"]=="BUILD_INTERRUPTED_AFTER_OWNED_BUDGET_SAMPLING_ERROR"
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
fixed=[34736,34749,34750,34751,34752,34755,34756,34757,34758,34782,35048,35049,35050,35053,35054,35055,35056,35057,35058,35060,35074,35075,35076,35079,35081,35086,35088,35091,35093,35094,35096,35100,35101,35102,35106,35108,35109,35110,35111,35112,35114,35116,35117,35121,35123,35127,35130,35138,35144,35146,35150]
assert [x["pid"] for x in r["originalBefore"]["actualOriginalProcesses"]]==fixed
for x in r["originalBefore"]["actualOriginalProcesses"]:pairs.append((x["label"],x["pid"],x["pgid"]))
def absent(n,group=False):
 assert type(n) is int and n>1
 try:(os.killpg if group else os.kill)(n,0);return False
 except ProcessLookupError:return True
 except PermissionError:return False
observations=[{"label":label,"pid":pid,"pgid":pgid,"pidAbsent":absent(pid),"groupAbsent":absent(pgid,True),"signalsSent":False} for label,pid,pgid in pairs]
assert all(x["pidAbsent"] and x["groupAbsent"] for x in observations)
locks=[]
for name in ["pinkha-synchronized-dictionary-255b921a-workspace.lock","pinkha-synchronized-dictionary-255b921a-private-cache.lock","pinkha-synchronized-dictionary-255b921a-native.lock"]:
 p=LEDGER/"locks"/name;fd=os.open(p,os.O_RDONLY|os.O_NOFOLLOW)
 try:
  a=os.fstat(fd);assert stat.S_ISREG(a.st_mode) and a.st_uid==501
  fcntl.flock(fd,fcntl.LOCK_EX|fcntl.LOCK_NB);locks.append({"path":str(p),"free":True,"noCreateOrWrite":True})
 finally:os.close(fd)
b,mrow=read(OUT/"complete-manifest.json",r["manifestSHA256"])
mrow["base64"]=base64.b64encode(b).decode();files["manifest"]=mrow
manifest=json.loads(b);rows=manifest["rows"];assert manifest["attempt"]==ATTEMPT and len(rows)==manifest["members"]==8219
archive=OUT/"complete-original-failure.tar.gz"
EXPECTED_ARCHIVE=json.loads("{\"allMembersReadBack\":true,\"bytes\":522521190,\"fileBytes\":40348995666,\"fullOriginalTreesStable\":true,\"hardlinkTopologyAndXattrsRecordedInManifest\":true,\"members\":8219,\"noSparseLayoutRestoreOrDeletionQualification\":true,\"originalAllocationMetadataRecorded\":true,\"path\":\"/Users/m1/builds/pinkha-next-synchronized-dictionary-failure-custody-255b921a/baseline-r1-budget-race/complete-original-failure.tar.gz\",\"sha256\":\"3e2f732e27b1992b31588dc3cbbfd4ba82d28638b0ee067f27df15eb341bcbc9\",\"sparseLogicalBytesPreserved\":true}")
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
assert seen==set(rows) and total==40348995666
assert manifest["originalSparseFilesNotRewritten"] is True and manifest["sparseExtentRestorationQualified"] is False
assert manifest["allocationBlocksRecorded"] is True
def native_path(name):
    if name=="original-controls" or name.startswith("original-controls/"):return OLD/name.removeprefix("original-controls/") if name!="original-controls" else OLD
    if name=="original-workspace" or name.startswith("original-workspace/"):return WORK/name.removeprefix("original-workspace/") if name!="original-workspace" else WORK
    if name.startswith("original-leases/"):
        assert name in ("original-leases/inner.json","original-leases/supervisor.json")
        suffix="-supervisor" if name.endswith("/supervisor.json") else ""
        return LEDGER/"leases"/("pinkha-next-synchronized-dictionary-255b921a-"+ATTEMPT+suffix+".json")
    assert name.startswith("original-locks/") and name.count("/")==1
    return LEDGER/"locks"/name.split("/",1)[1]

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
 remaining();assert len(members)<8219 and name not in members;members.add(name)
 a=p.lstat()
 if stat.S_ISDIR(a.st_mode):
  for child in p.iterdir():collect(child,name+"/"+child.name)
for name,p in [("original-controls",OLD),("original-workspace",WORK),("original-leases/inner.json",LEDGER/"leases"/("pinkha-next-synchronized-dictionary-255b921a-"+ATTEMPT+".json")),("original-leases/supervisor.json",LEDGER/"leases"/("pinkha-next-synchronized-dictionary-255b921a-"+ATTEMPT+"-supervisor.json"))]:
 collect(p,name)
for row in locks:collect(Path(row["path"]),"original-locks/"+Path(row["path"]).name)
assert members==set(rows)
expected=json.loads("{\"/Users/m1/builds/pinkha-next-synchronized-dictionary-controls-255b921a/native-r1/run_original_anytypecore_baseline.py\":\"90c803c170d29e733e01d6ea687243bd1b8aabd6345206710c4bd42f60d492f8\",\"/Users/m1/builds/pinkha-next-synchronized-dictionary-controls-255b921a/native-r1/native-spec.json\":\"90bbe5aad2580e07ff66822a20c2d2614fe25ebeb3f4669d4c8f9924248703c6\",\"/Users/m1/builds/pinkha-next-synchronized-dictionary-controls-255b921a/native-r1/root-allocation.json\":\"22e21e130a78ac5ec5c91b2c3286df9d5d0da64bb63db10db3e2d6e6ef5f1ed8\",\"/Users/m1/builds/pinkha-next-synchronized-dictionary-controls-255b921a/native-r1/remote_supervisor.py\":\"78edefb681def4dd49722fd53038ec098fe8ee0a9e21bdea369725ceb628ec47\",\"/Users/m1/builds/pinkha-next-synchronized-dictionary-controls-255b921a/native-r1/inputs/original-package-inputs.json\":\"fbb5d1d7ab4fc898231d6f3284e9c58880edf51ed351adbf643286ae2411e7e1\",\"/Users/m1/builds/pinkha-next-synchronized-dictionary-controls-255b921a/native-r1/inputs/original-dependency-git-map.json\":\"f63e585e4308c82276910f8a1a9ea6d1fca0e715e3a64a40341519d78b5bd82c\",\"/Users/m1/builds/pinkha-next-synchronized-dictionary-controls-255b921a/native-r1/evidence/baseline-r1-20261207/before-native-dependencies.json\":\"bd7c4af58907ecefe4117bcfbcf920a0ce96078554a6cc7a7fe3258d9e812042\",\"/Users/m1/builds/pinkha-next-synchronized-dictionary-controls-255b921a/native-r1/evidence/baseline-r1-20261207/execution-receipt-before-seal.json\":\"0bafd843d33adf53bde7467d6f326b1f6a7d4cf934643551831f1cea6e3579e2\",\"/Users/m1/builds/pinkha-next-synchronized-dictionary-controls-255b921a/native-r1/evidence/baseline-r1-20261207/original-native10.stderr\":\"52a61ed81e9982a4d19f28921850bc95b5cea592c255dbb388c3eb166c3b8bce\",\"/Users/m1/builds/pinkha-next-synchronized-dictionary-controls-255b921a/native-r1/evidence/baseline-r1-20261207/original-native10.stdout\":\"f31eb0ac22a3fb02533813c3b85392f24a968f8d6e54e9a8193e564d1913435d\",\"/Users/m1/builds/pinkha-next-synchronized-dictionary-controls-255b921a/native-r1/evidence/baseline-r1-20261207/receipt.json\":\"e28a6bf6167216d8ba3c5a777ebf3be88bd0bcd13682c8c16217a9ffa67438ef\",\"/Users/m1/builds/pinkha-next-synchronized-dictionary-controls-255b921a/native-r1/evidence/baseline-r1-20261207/resolved-pin-before.json\":\"5d0327e5bf30292ef8ee7538c6d24875e2b1aec546f17b1b22a2fca1c0b6ed97\",\"/Users/m1/builds/pinkha-next-synchronized-dictionary-controls-255b921a/native-r1/evidence/baseline-r1-20261207/resolver-outputs-before.json\":\"5f8c00906b4be6fa6ca9f594c9cf77f8c862e6b1d42a5ca270bb43cf5d792fd7\",\"/Users/m1/builds/pinkha-next-synchronized-dictionary-controls-255b921a/native-r1/evidence/baseline-r1-20261207/source-after-final.json\":\"634d21ca7c266474a7721dc81ca1e026886f386480697eec99ed124cb2791536\",\"/Users/m1/builds/pinkha-next-synchronized-dictionary-controls-255b921a/native-r1/evidence/baseline-r1-20261207/source-before.json\":\"634d21ca7c266474a7721dc81ca1e026886f386480697eec99ed124cb2791536\",\"/Users/m1/builds/pinkha-next-synchronized-dictionary-controls-255b921a/native-r1/baseline-r1-20261207-supervisor.json\":\"98440ad2aef7fe2eae0539c912ed78be04d81e11969c2b5b70a55a15409f86a0\",\"/Users/m1/builds/pinkha-next-synchronized-dictionary-baseline-r1-255b921a/.synchronized-dictionary-owner.json\":\"c1a80f7b37028d0415b7a74a122686dc8a0a4a5d051f0c9b11c1ed06e2c261e6\",\"/Users/m1/.local/state/mac-storage/leases/pinkha-next-synchronized-dictionary-255b921a-baseline-r1-20261207.json\":\"2b195b928976392424c996c5ffb7745731eb2f83e2eb0833f31095c340e77b3b\",\"/Users/m1/.local/state/mac-storage/leases/pinkha-next-synchronized-dictionary-255b921a-baseline-r1-20261207-supervisor.json\":\"c191741221d32c3d0e0e1d73922c5dd5c7cb5f938456854f088d7197aac1f896\"}")
originals=[]
for p,h in expected.items():
 b,row=read(p,h);originals.append(row)
package_manifest,_=read(OLD/"inputs"/"original-package-inputs.json","fbb5d1d7ab4fc898231d6f3284e9c58880edf51ed351adbf643286ae2411e7e1")
pm=json.loads(package_manifest)
assert pm["baseline"]=="dd3d8eaf1a591c45bccb7a0fcddf9db076464b6e" and pm["originalFileCount"]==68
package_rows=pm["baselineFiles"];assert len(package_rows)==69
package=[]
for name,row in sorted(package_rows.items()):
 assert name.startswith(("Modules/AnytypeCore/","Modules/Logger/","Modules/AppTarget/")) and row["gitMode"]=="100644"
 b,item=read(WORK/"source"/name,row["sha256"])
 assert len(b)==row["bytes"] and hashlib.sha1(("blob "+str(len(b))+"\0").encode()+b).hexdigest()==row["gitBlob"]
 package.append(item)
assert sum(x["bytes"] for x in package)==139949

for row in r["originalAfter"]["files"]:
 b,actual=read(row["path"],row["sha256"]);assert len(b)==row["bytes"]
assert len(originals)==19 and len(observations)==54
summary={"schema":"pinkha.synchronized-dictionary-complete-failure-independent-closure/1",
 "atUTC":datetime.datetime.now(datetime.timezone.utc).isoformat(),"readerPID":os.getpid(),"readerPGID":os.getpgrp(),
 "files":files,"observations":observations,"locks":locks,"originalBindings":originals,"original69Files":package,
 "actualResolveExit":0,"actualNativeExit":-15,"actualTests":None,"actualCases":None,
 "originalRawResultAndLeasesUnchanged":True,"custodyPass":True,"archive":r["originalFailureArchive"],
 "all8219MembersIndependentlyReadAndMatched":True,"all8219OriginalNodesRawXattrsAndAllocationMetadataCurrentlyExact":True,
 "logicalFileBytes":total,"nonemptyXattrNodes":nonempty_xattrs,"actualCustodyControllerAndChildrenClosed":True,
 "noSourceOrLeaseWrites":True,"sparseExtentRestoreOrDeletionQualified":False,"resourceReleaseRequiresRootDisposition":True}
payload=json.dumps(summary,sort_keys=True)
assert len(payload.encode())<=16*MIB
assert int(resource.getrusage(resource.RUSAGE_SELF).ru_maxrss)<=232*MIB
print(payload)
