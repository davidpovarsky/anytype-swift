import os,json,hashlib,base64,stat,signal,datetime,socket,fcntl,ctypes,tarfile,time
from pathlib import Path
signal.alarm(40)
DEADLINE=time.monotonic()+38
MIB=1024**2
def remaining():assert time.monotonic()<DEADLINE
assert socket.gethostname()=="109bcd84-6a7a-475f-9c53-0cf427912d04" and os.getuid()==os.geteuid()==501
OUT=Path("/Users/m1/builds/pinkha-next-task-stream-failure-custody-255b921a/baseline-r1-resolve-failure-r2-native-xattrs")
OLD=Path("/Users/m1/builds/pinkha-next-task-stream-controls-255b921a/native-r1")
WORK=Path("/Users/m1/builds/pinkha-next-task-stream-completion-255b921a")
LEDGER=Path("/Users/m1/.local/state/mac-storage")
ATTEMPT="baseline-r1-20261207-0400"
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
for key,p in [("receipt",OUT/"receipt.json"),("lease",LEDGER/"leases"/"pinkha-next-task-stream-255b921a-baseline-r1-failure-custody-r2.json"),("source",OUT/"executed-failure-custody.py")]:
 b,row=read(p,"7bc70d1a80e5b378e8b8f58ad7b7d90c4706a09697c7b3dd235ef13b2e7e5d95" if key=="source" else None)
 row["base64"]=base64.b64encode(b).decode();files[key]=row
 if key!="source":parsed[key]=json.loads(b)
r,l=parsed["receipt"],parsed["lease"]
assert r["agent_id"]==AGENT and r["conversation_id"]==CONV and r["attempt"]==ATTEMPT
assert r["sourceSHA256"]=="7bc70d1a80e5b378e8b8f58ad7b7d90c4706a09697c7b3dd235ef13b2e7e5d95"
assert r["status"]=="ORIGINAL_RESOLVE_FAILURE_SEALED_NO_NATIVE_REPLAY" and r["exit"]==0 and r["allOwnChildrenClosed"] is True and r["closure_pending"] is False
assert not r.get("error") and r["originalFailureCustodyComplete"] is True
assert r["nativeInvocations"]==0 and r["oldNativeTests"]==0
assert r["originalBefore"]==r["originalAfter"] and r["originalPackageBefore"]==r["originalPackageAfter"]
assert l["agent_id"]==AGENT and l["conversation_id"]==CONV and l["workspace"]==str(OUT)
assert l["state"]=="finished" and l["exit"]==0 and l["closure_pending"] is False and l["closure_state"]=="verified"
assert l["pid"]==r["controller_pid"] and l["pgid"]==r["controller_pgid"]
assert len(r["commands"])==2 and [x["label"] for x in r["commands"]]==["read-1","read-2"]
pairs=[("custody-controller",r["controller_pid"],r["controller_pgid"])]
for x in r["commands"]:
 assert x["parentReaped"] and x["signalAuthorityRetired"] and x["closureVerified"]
 pairs.append((x["label"],x["pid"],x["pgid"]))
fixed=[65683,65699,65701,65703,65705,65708,65713,65716,65718,65720,65724,73449,73456,73457]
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
for name in ["pinkha-task-stream-255b921a-workspace.lock","pinkha-task-stream-255b921a-private-cache.lock","pinkha-task-stream-255b921a-native.lock"]:
 p=LEDGER/"locks"/name;fd=os.open(p,os.O_RDONLY|os.O_NOFOLLOW)
 try:
  a=os.fstat(fd);assert stat.S_ISREG(a.st_mode) and a.st_uid==501
  fcntl.flock(fd,fcntl.LOCK_EX|fcntl.LOCK_NB);locks.append({"path":str(p),"free":True,"noCreateOrWrite":True})
 finally:os.close(fd)
b,mrow=read(OUT/"complete-manifest.json",r["manifestSHA256"])
mrow["base64"]=base64.b64encode(b).decode();files["manifest"]=mrow
manifest=json.loads(b);rows=manifest["rows"];assert manifest["attempt"]==ATTEMPT and len(rows)==manifest["members"]==277
archive=OUT/"complete-original-failure.tar.gz"
assert r["originalFailureArchive"]=={"path":str(archive),"bytes":50799703,"sha256":"31fdcded717a95036cbe1044fcf3e2518f7fcc47858a3549c103b1c0d44e45c1","members":277,"fileBytes":55471273,"allMembersReadBack":True,"fullOriginalTreesStable":True,"hardlinkTopologyAndXattrsRecordedInManifest":True,"noRestoreOrDeletionQualification":True}
assert archive.stat().st_size==50799703 and stream_hash(archive)=="31fdcded717a95036cbe1044fcf3e2518f7fcc47858a3549c103b1c0d44e45c1"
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
assert seen==set(rows) and total==55471273
PREVIOUS=OUT.parent/"baseline-r1-resolve-failure"
PREVIOUS_LEASE=LEDGER/"leases"/"pinkha-next-task-stream-255b921a-baseline-r1-failure-custody.json"
def native_path(name):
 if name=="original-controls":return OLD
 if name.startswith("original-controls/"):return OLD/name.removeprefix("original-controls/")
 if name=="original-workspace":return WORK
 if name.startswith("original-workspace/"):return WORK/name.removeprefix("original-workspace/")
 if name=="previous-failed-custody":return PREVIOUS
 if name.startswith("previous-failed-custody/"):return PREVIOUS/name.removeprefix("previous-failed-custody/")
 if name=="previous-failed-custody-lease.json":return PREVIOUS_LEASE
 if name.startswith("original-leases/"):
  assert name in ("original-leases/inner.json","original-leases/supervisor.json")
  return LEDGER/"leases"/("pinkha-next-task-stream-255b921a-"+ATTEMPT+("-supervisor" if name.endswith("supervisor.json") else "")+".json")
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
 assert stable(a)==stable(p.lstat())
# Reconstruct complete membership; no .build, .next, Git, source or cache filtering.
members=set()
def collect(p,name):
 remaining();members.add(name)
 a=p.lstat()
 if stat.S_ISDIR(a.st_mode):
  for child in p.iterdir():collect(child,name+"/"+child.name)
for name,p in [("original-controls",OLD),("original-workspace",WORK),("previous-failed-custody",PREVIOUS),("previous-failed-custody-lease.json",PREVIOUS_LEASE),("original-leases/inner.json",LEDGER/"leases"/("pinkha-next-task-stream-255b921a-"+ATTEMPT+".json")),("original-leases/supervisor.json",LEDGER/"leases"/("pinkha-next-task-stream-255b921a-"+ATTEMPT+"-supervisor.json"))]:
 collect(p,name)
for row in locks:collect(Path(row["path"]),"original-locks/"+Path(row["path"]).name)
assert members==set(rows)
expected={
 str(OLD/"run_original_task_stream_baseline.py"):"785cb6a55ebf5fb2a057c87d5759e2c7b18597f4f068eb12793d55cc07546c3f",
 str(OLD/"native-spec.json"):"f0911ed74d31fd73721e049ac09a64fa0124b8d4b03a172ffdc681900df89d3e",
 str(OLD/"root-allocation.json"):"734501df4d848a16b643d308b39485aae49ab08c12149f8063ae5caa13d8ba57",
 str(OLD/"remote_supervisor.py"):"7df72edba209f5be7435d0b6eb2d9831a7e8b9bc5678d04090cd7a9a5a6f48e0",
 str(OLD/"evidence"/ATTEMPT/"receipt.json"):"7332ebcfa3b4bc286786782841ee839f60b919352ac7345c9e350184743bc026",
 str(OLD/"evidence"/ATTEMPT/"execution-receipt-before-seal.json"):"cda1bb655397afa3963f77cf6dc2d9e132e99c488cdfa906499f3321cbe4abee",
 str(OLD/(ATTEMPT+"-supervisor.json")):"e87a9c2638b921e513ce5cf9dcc278803f53421c2d4348f40f50d2745f9982c0",
 str(WORK/".task-stream-owner.json"):"2c1382e65708a10fc79ad7cbee01cdf01d82af180aad9602d3929c10a49dc5ce",
 str(LEDGER/"leases"/("pinkha-next-task-stream-255b921a-"+ATTEMPT+".json")):"164b43fcdc9eff15afbebc870e8c2d945a57446bf5198607bd6599219c7c4c47",
 str(LEDGER/"leases"/("pinkha-next-task-stream-255b921a-"+ATTEMPT+"-supervisor.json")):"67fe599b92b09e7259857705b9709aa8dd90983d1f1388c51b41c04c05489002"
}
originals=[]
for p,h in expected.items():
 b,row=read(p,h);originals.append(row)
manifest,_=read(OLD/"inputs"/"whole-original-package.json","40a7511763bd571023532eb65db8f84483290818ce1c2ba4c2a1e5961dca3255")
rows=[x for x in json.loads(manifest)["files"] if x["sha"]!="1066477df6395743ac8e101785a02a0bd3037a81"]
assert len(rows)==15 and sum(x["bytes"] for x in rows)==54669
package=[]
for row in rows:
 b,item=read(WORK/"source"/row["path"],row["sha256"])
 assert len(b)==row["bytes"] and hashlib.sha1(("blob "+str(len(b))+"\0").encode()+b).hexdigest()==row["sha"]
 package.append(item)
pin,_=read(WORK/"source"/"Modules/AsyncTools/Package.resolved","8f47affd0c0481dd482300ccb21a63430b804601556215eab1ef22d8b2d2e5ba")
assert len(pin)==685

for row in r["originalAfter"]["files"]:
 b,actual=read(row["path"],row["sha256"]);assert len(b)==row["bytes"]
assert stat.S_ISDIR((OLD/"evidence"/ATTEMPT/".build").lstat().st_mode)
prior_report={"schema":"pinkha.task-stream-complete-failure-independent-closure/1","atUTC":datetime.datetime.now(datetime.timezone.utc).isoformat(),"readerPID":os.getpid(),"readerPGID":os.getpgrp(),"files":files,"observations":observations,"locks":locks,"originalBindings":originals,"original15Files":package,"actualResolveExit":1,"nativeTests":0,"originalRawPendingLeaseUnchanged":True,"custodyPass":True,"archive":r["originalFailureArchive"],"all277MembersIndependentlyReadAndMatched":True,"all277OriginalNodesAndRawXattrsCurrentlyExact":True,"nonemptyXattrNodes":nonempty_xattrs,"actualCustodyControllerAndChildrenClosed":True,"firstFailedCustodyFullyIncluded":True,"noSourceOrLeaseWrites":True,"resourceReleaseRequiresRootDisposition":True}

# Current isolated refusal: only a read-only observation and byte capture.
NEW=Path("/Users/m1/builds/pinkha-next-task-stream-controls-255b921a/native-r2")
NEW_WORK=Path("/Users/m1/builds/pinkha-next-task-stream-completion-r2-255b921a")
NEW_ATTEMPT="baseline-r2-20261207-0540"
NATIVE_LEASE=LEDGER/"leases"/("pinkha-next-task-stream-255b921a-"+NEW_ATTEMPT+".json")
SUPERVISOR_LEASE=LEDGER/"leases"/("pinkha-next-task-stream-255b921a-"+NEW_ATTEMPT+"-supervisor.json")
accepted=json.loads(base64.b64decode(files["manifest"]["base64"]))["rows"]
canonical=set(members)
wrong=set(canonical)
wrong.remove("original-leases/inner.json");wrong.remove("original-leases/supervisor.json")
wrong.add("original-leases/pinkha-next-task-stream-255b921a-baseline-r1-20261207-0400.json")
wrong.add("original-leases/pinkha-next-task-stream-255b921a-baseline-r1-20261207-0400-supervisor.json")
missing=sorted(set(accepted)-wrong);extra=sorted(wrong-set(accepted))
assert len(missing)==len(extra)==2 and canonical==set(accepted)
source_raw,_=read(NEW/"run_original_task_stream_baseline.py","92d15a72b1de434ab8e16a9cad06bb6eb52a612619ec1dbf63e89d357e81e493")
source_text=source_raw.decode()
assert all(('"'+name+'":') in source_text for name in extra)
assert '"original-leases/inner.json":' not in source_text and '"original-leases/supervisor.json":' not in source_text
def true_absence(path):
 try:
  s=path.lstat()
 except FileNotFoundError:return {"path":str(path),"absent":True,"lstatFileNotFound":True}
 return {"path":str(path),"absent":False,"mode":s.st_mode}
absence_before=[true_absence(NEW_WORK),true_absence(NATIVE_LEASE)]
assert all(x["absent"] for x in absence_before)
control_rows={};raw_control={};byte_count=[0]
def capture_node(path,name,with_bytes):
 remaining()
 assert name not in control_rows
 a=path.lstat();assert a.st_uid==501 and path.resolve()==path and not path.is_symlink()
 row={"path":str(path),"stableIdentity":list(stable(a)),"mode":stat.S_IMODE(a.st_mode),
      "uid":a.st_uid,"gid":a.st_gid,"mtime_ns":a.st_mtime_ns,"ctime_ns":a.st_ctime_ns,
      "birthtime":getattr(a,"st_birthtime",None),"flags":getattr(a,"st_flags",None),
      "dev":a.st_dev,"ino":a.st_ino,"nlink":a.st_nlink,"xattrsBase64":native_xattrs(path)}
 if stat.S_ISREG(a.st_mode):
  row.update(type="file",bytes=a.st_size)
  assert a.st_size<=8*MIB
  b,small=read(path)
  row["sha256"]=small["sha256"]
  if with_bytes:
   byte_count[0]+=len(b);assert byte_count[0]<=24*MIB
   raw_control[name]=base64.b64encode(b).decode()
 elif stat.S_ISDIR(a.st_mode):
  row.update(type="directory",bytes=0)
 else:raise AssertionError("Unexpected current control node type: "+str(path))
 control_rows[name]=row
 if row["type"]=="directory":
  for child in sorted(path.iterdir()):capture_node(child,name+"/"+child.name,with_bytes)
 assert stable(a)==stable(path.lstat())
capture_node(NEW,"current-controls",True)
capture_node(SUPERVISOR_LEASE,"current-supervisor-lease.json",True)
first_rows=control_rows
def captured_json(name):return json.loads(base64.b64decode(raw_control[name]))
nr=captured_json("current-controls/evidence/"+NEW_ATTEMPT+"/receipt.json")
sr=captured_json("current-controls/"+NEW_ATTEMPT+"-supervisor.json")
sl=captured_json("current-supervisor-lease.json")
assert nr["agent_id"]==AGENT and nr["conversation_id"]==CONV and nr["attempt"]==NEW_ATTEMPT
assert nr["controllerSHA256"]=="92d15a72b1de434ab8e16a9cad06bb6eb52a612619ec1dbf63e89d357e81e493"
assert nr["specSHA256"]=="25ca574936653167da6caecc53d421ecfcf227e8970e8da3ffecb84705a79d8a"
assert nr["error"]=={"type":"AssertionError","message":"Original failure tree membership changed"}
assert nr["exit"]==75 and nr["commands"]==[] and nr["tests_run"]==0
assert nr["nativeDispatched"] is False and not nr.get("resolveDispatched",False)
assert nr["allActualChildrenClosed"] is True and nr["innerChildrenClosed"] is True and nr["closure_pending"] is False
assert nr["controller_pid"]==nr["controller_pgid"]==93468
assert sl["agent_id"]==AGENT and sl["conversation_id"]==CONV
assert sl["state"]=="finished" and sl["exit_code"]==75 and sl["closure_pending"] is False
assert sl["pid"]==sl["pgid"]==93461
new_observations=[{"label":label,"pid":pid,"pgid":pid,"pidAbsent":absent(pid),"groupAbsent":absent(pid,True),"signalsSent":False}
 for label,pid in [("actual-current-supervisor",93461),("actual-current-controller",93468)]]
assert all(x["pidAbsent"] and x["groupAbsent"] for x in new_observations)
for key,expected_hash in [
 ("current-controls/evidence/"+NEW_ATTEMPT+"/receipt.json","3fe51ada59f33a7a71814979f0a8b78d42e158571382f1f117cbd5159f16646e"),
 ("current-controls/"+NEW_ATTEMPT+"-supervisor.json","c26b4041cee72d1e7e45abaf07e3462a4450e63ff1f863b101049265c9465eee"),
 ("current-supervisor-lease.json","250d5675e7f709546b1ddda6d5074c77f30ba05cab892b2efa7ae44651a1673e")]:
 assert first_rows[key]["sha256"]==expected_hash
control_rows={}
capture_node(NEW,"current-controls",False)
capture_node(SUPERVISOR_LEASE,"current-supervisor-lease.json",False)
assert control_rows==first_rows
absence_after=[true_absence(NEW_WORK),true_absence(NATIVE_LEASE)]
assert absence_after==absence_before
# A second full original metadata/content comparison after the new-control read.
for name,row in accepted.items():
 remaining();path=native_path(name);before=path.lstat()
 assert (stat.S_IMODE(before.st_mode),before.st_uid,before.st_gid,before.st_mtime_ns,before.st_ctime_ns,before.st_dev,before.st_ino,before.st_nlink,getattr(before,"st_birthtime",None),getattr(before,"st_flags",None))==(row["mode"],row["uid"],row["gid"],row["mtime_ns"],row["ctime_ns"],row["dev"],row["ino"],row["nlink"],row["birthtime"],row["flags"])
 if row["type"]=="file":assert stat.S_ISREG(before.st_mode) and before.st_size==row["size"] and stream_hash(path)==row["sha256"]
 else:assert row["type"]=="directory" and stat.S_ISDIR(before.st_mode)
 assert native_xattrs(path)==row["xattrsBase64"] and stable(before)==stable(path.lstat())
current_member_names=set()
def collect_current(path,name):
 remaining();current_member_names.add(name);s=path.lstat()
 if stat.S_ISDIR(s.st_mode):
  for child in path.iterdir():collect_current(child,name+"/"+child.name)
for name in accepted:
 if "/" not in name or name.startswith("original-leases/") or name.startswith("original-locks/"):
  collect_current(native_path(name),name)
assert current_member_names==set(accepted)
report={"schema":"pinkha.task-stream-isolated-control-refusal-independent/1",
 "atUTC":datetime.datetime.now(datetime.timezone.utc).isoformat(),"readerPID":os.getpid(),"readerPGID":os.getpgrp(),
 "attempt":NEW_ATTEMPT,"controllerSHA256":"92d15a72b1de434ab8e16a9cad06bb6eb52a612619ec1dbf63e89d357e81e493",
 "status":"CONTROL_MANIFEST_KEY_PREMISE_PROVED_ORIGINAL277_EXACT",
 "actualExit":75,"resolverDispatched":False,"nativeDispatched":False,"nativeTests":0,
 "manifestKeyDiagnosis":{"acceptedManifestSHA256":files["manifest"]["sha256"],"acceptedMembers":277,
   "canonicalCurrentMembers":len(canonical),"erroneousHelperMembers":len(wrong),"missing":missing,"extra":extra,
   "physicalPathsAlreadyCorrect":True,"originalTreeChangeObserved":False},
 "currentReceipt":nr,"currentSupervisorReceipt":sr,"currentSupervisorLease":sl,
 "currentProcessObservations":new_observations,"workspaceAndNativeLeaseAbsence":absence_after,
 "currentControlNodes":len(first_rows),"currentControlFileBytes":byte_count[0],
 "currentControlMetadata":first_rows,"currentControlRawBase64":raw_control,"currentControlBeforeAfterExact":True,
 "priorCompleteFailure":prior_report,"all277OriginalNodesBeforeAfterExact":True,
 "rawPendingOriginalLeaseUnchanged":True,"noMacWrites":True,"noSignalsSent":True,
 "scope":"Complete current control tree and supervisor lease only; no new package/workspace, resolver or native products exist.",
 "nativeOrResolverRetry":False,"resourceReleaseRequiresRootDisposition":True}
remaining();print(json.dumps(report,sort_keys=True))
