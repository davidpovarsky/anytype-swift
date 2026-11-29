#!/usr/bin/env python3
"""One exact accepted-tool RAM stream and private draft release upload."""
import sys
sys.dont_write_bytecode=True
import argparse,hashlib,io,json,os,selectors,shutil,signal,stat,subprocess,tarfile,time
from pathlib import Path
BASE=Path("/var/lib/pinkha-accepted-swift-tools-ram-transfer-20261129-prepared2")
OUTPUT=Path("/var/lib/pinkha-accepted-swift-tools-ram-transfer-20261129-2")
MIB=1024**2
FLOOR=640*MIB
ADMISSION=768*MIB
OWNED_CAP=8*MIB
TERMINAL_RESERVE=MIB
ARCHIVE_CAP=64*MIB
RAM_ADMISSION=512*MIB
RAM_FLOOR=256*MIB
CLEANING=False
SIGNAL_HANDLERS={}
TIMER_ARMED=False
START=time.monotonic()
END=START+300
FIELDS=("st_dev","st_ino","st_size","st_mode","st_uid","st_gid","st_nlink","st_mtime_ns","st_ctime_ns")
R={"schema":"pinkha-accepted-swift-tools-ram-transfer-v1","status":"FAIL",
   "startedUnix":time.time(),"requests":[],"allKnownGroupsClosed":True,
   "firstFailure":None,"secondaryErrors":[],"assetUploadAttempts":0,
   "nativeBuilds":0,"testsExecuted":0,"sourceActivations":0,
   "sourceAccountDataRead":False,"macFilesCreated":0,"artifactFilesWritten":0}
def require(value, message):
    if not value:
        raise ValueError(message)

def err(caught):
    return {"type": type(caught).__name__, "message": str(caught)}

def latch(caught, phase):
    value = err(caught)
    if R["firstFailure"] is None:
        R["firstFailure"] = value
    elif R["firstFailure"] != value:
        R["secondaryErrors"].append({"phase": phase, **value})

def interrupted(signum, _frame):
    R.setdefault("interruptions", []).append({"signal": signum, "at": time.time()})
    if not CLEANING:
        raise InterruptedError("source_carrier_signal_" + str(signum))

def canonical(path):
    path = Path(path)
    require(path.is_absolute() and str(path) == os.path.normpath(str(path)),
            "canonical_absolute_path_required")
    for parent in reversed((path, *path.parents)):
        require(not stat.S_ISLNK(parent.lstat().st_mode), "physical_path_required")
    return path

def stable_read(path, maximum, expected=None):
    path = canonical(path)
    fd = os.open(path, os.O_RDONLY | os.O_NOFOLLOW | os.O_NOATIME)
    try:
        before = os.fstat(fd)
        require(stat.S_ISREG(before.st_mode) and before.st_nlink == 1
                and before.st_uid == 0 and 0 <= before.st_size <= maximum,
                "bounded_root_owned_regular_input_required")
        with os.fdopen(fd, "rb", closefd=False) as stream:
            data = stream.read(maximum + 1)
        after = os.fstat(fd)
        named = os.lstat(path)
        require(len(data) == before.st_size and all(
            getattr(before, k) == getattr(after, k) == getattr(named, k) for k in FIELDS),
            "stable_whole_input_required")
        if expected is not None:
            require(set(expected) == {"path", "bytes", "sha256"}
                    and expected["path"] == str(path) and len(data) == expected["bytes"]
                    and hashlib.sha256(data).hexdigest() == expected["sha256"],
                    "exact_whole_input_reference_required")
        return data
    finally:
        os.close(fd)

def owned_allocated():
    total, count, seen = 0, 0, set()
    def visit(path, depth):
        nonlocal total, count
        require(depth <= 32, "bounded_source_output_depth")
        s = path.lstat()
        require(s.st_uid == 0 and (stat.S_ISDIR(s.st_mode) or stat.S_ISREG(s.st_mode)),
                "owned_source_output_type")
        if stat.S_ISDIR(s.st_mode):
            require(stat.S_IMODE(s.st_mode) == 0o700, "private_source_output_directory")
        else:
            require(s.st_nlink == 1, "source_output_not_aliased")
        count += 1
        require(count <= 4096, "source_output_entry_bound")
        identity = (s.st_dev, s.st_ino)
        if identity not in seen:
            total += s.st_blocks * 512
            seen.add(identity)
        if stat.S_ISDIR(s.st_mode):
            with os.scandir(path) as entries:
                for entry in entries:
                    visit(Path(entry.path), depth + 1)
    for path in (BASE, OUTPUT):
        if path.exists():
            visit(path, 0)
    source = Path(__file__)
    s = source.lstat()
    if (s.st_dev, s.st_ino) not in seen:
        total += s.st_blocks * 512
    return total

def write(relative, data, maximum, *, terminal=False, mode=0o600):
    require(isinstance(relative, str) and relative and not relative.startswith("/")
            and "\\" not in relative and "\0" not in relative
            and all(p not in ("", ".", "..") for p in relative.split("/"))
            and len(data) <= maximum, "bounded_relative_output_required")
    if not terminal:
        check()
    require(owned_allocated() + ((len(data) + 4095) // 4096) * 4096 + 65536 <= OWNED_CAP,
            "source_output_allocation_admission")
    path = OUTPUT / relative
    parent = OUTPUT
    for component in Path(relative).parts[:-1]:
        parent = parent / component
        if not parent.exists():
            parent.mkdir(mode=0o700)
        require(parent.resolve() == parent and parent.is_dir()
                and parent.stat().st_uid == 0 and stat.S_IMODE(parent.stat().st_mode) == 0o700,
                "private_source_output_parent")
    fd = os.open(path, os.O_WRONLY | os.O_CREAT | os.O_EXCL | os.O_NOFOLLOW, mode)
    with os.fdopen(fd, "wb") as stream:
        os.fchmod(stream.fileno(), mode)
        stream.write(data)
        stream.flush()
        os.fsync(stream.fileno())
    require(stable_read(path, len(data)) == data, "whole_source_output_readback")
    return {"path": str(path), "bytes": len(data), "sha256": hashlib.sha256(data).hexdigest()}

def absent(pid):
 try:os.killpg(pid,0)
 except ProcessLookupError:return True
 except PermissionError:return False
 return False

def cleanup(p,row):
 if p is None or row.get("closureObserved"):return
 for sig,seconds in ((signal.SIGTERM,2),(signal.SIGKILL,3)):
  if absent(p.pid):row["allKnownGroupsClosed"]=True;row["closureObserved"]=True;break
  try:os.killpg(p.pid,sig);row["signals"].append({"pgid":p.pid,"signal":int(sig)})
  except ProcessLookupError:pass
  try:p.wait(timeout=seconds)
  except subprocess.TimeoutExpired:pass
  stop=time.monotonic()+seconds
  while time.monotonic()<stop:
   if absent(p.pid):row["allKnownGroupsClosed"]=True;row["closureObserved"]=True;break
   time.sleep(.05)
  if row.get("closureObserved"):break
 try:p.wait(timeout=1)
 except subprocess.TimeoutExpired:pass
 if not row.get("closureObserved"):row["allKnownGroupsClosed"]=absent(p.pid);row["closureObserved"]=row["allKnownGroupsClosed"]

def available_ram():
 raw=Path("/proc/meminfo").read_bytes()
 require(len(raw)<=65536,"bounded_RAM_metadata")
 rows=[line.split() for line in raw.decode().splitlines() if line.startswith("MemAvailable:")]
 require(len(rows)==1 and len(rows[0])==3 and rows[0][2]=="kB" and rows[0][1].isdigit(),
         "actual_Linux_MemAvailable_required")
 return int(rows[0][1])*1024

def check(phase=None,seconds=180):
 require(not R.get("interruptions"),"RAM_transfer_interrupted")
 require(time.monotonic()<END,"RAM_transfer_300s_deadline")
 if phase is not None:require(time.monotonic()-phase<seconds,"owned_child_deadline")
 free=shutil.disk_usage("/").free
 require(free>=FLOOR,"original_metadata_owner_640MiB_disk_floor")
 ram=available_ram()
 require(ram>=RAM_FLOOR,"RAM_transfer_256MiB_live_floor")
 allocated=owned_allocated()
 require(allocated<=OWNED_CAP-TERMINAL_RESERVE,"eight_MiB_evidence_with_terminal_reserve")
 R["minimumFreeBytes"]=min(free,R.get("minimumFreeBytes",free))
 R["minimumAvailableRAMBytes"]=min(ram,R.get("minimumAvailableRAMBytes",ram))
 R["peakOwnedAllocatedBytes"]=max(allocated,R.get("peakOwnedAllocatedBytes",0))

def encoded(value):return (json.dumps(value,sort_keys=True,indent=2)+"\n").encode()

def owned(label,argv,payload=None,seconds=60,maximum=MIB,capture=True):
 global CLEANING
 check()
 require(label in ("draft-before","accepted-tools-source","upload-one-draft-asset",
                   "whole-uploaded-asset-readback","draft-after")
         and label not in {r["role"] for r in R["requests"]},"one_fixed_owned_operation")
 require(seconds<=180 and 0<maximum<=ARCHIVE_CAP,"bounded_original_child")
 view=None if payload is None else memoryview(payload)
 require(view is None or len(view)<=ARCHIVE_CAP,"bounded_original_stdin")
 row={"role":label,"argv":argv,"startedUnix":time.time(),"signals":[],
      "allKnownGroupsClosed":True,"stdoutBytes":0,"stderrBytes":0,"stdinBytes":0}
 R["requests"].append(row)
 row["startedRecord"]=write(label+"/started.json",encoded(row),65536)
 phase=time.monotonic();p=None;failure=None
 stdout=bytearray() if capture else None;stderr=bytearray()
 outhash,errhash=hashlib.sha256(),hashlib.sha256()
 try:
  p=subprocess.Popen(argv,cwd=OUTPUT,stdin=subprocess.PIPE if view is not None else subprocess.DEVNULL,
                     stdout=subprocess.PIPE,stderr=subprocess.PIPE,start_new_session=True)
  row["process"]={"pid":p.pid,"pgid":p.pid};row["allKnownGroupsClosed"]=False
  selector=selectors.DefaultSelector()
  try:
   for pipe,tag in ((p.stdout,"stdout"),(p.stderr,"stderr")):
    os.set_blocking(pipe.fileno(),False);selector.register(pipe,selectors.EVENT_READ,tag)
   if view is not None:
    os.set_blocking(p.stdin.fileno(),False);selector.register(p.stdin,selectors.EVENT_WRITE,"stdin")
   while selector.get_map():
    check(phase,seconds)
    for key,_mask in selector.select(.1):
     tag=key.data
     if tag=="stdin":
      offset=row["stdinBytes"]
      if offset==len(view):selector.unregister(p.stdin);p.stdin.close();continue
      count=os.write(p.stdin.fileno(),view[offset:offset+65536])
      require(count>0,"positive_owned_stdin_write");row["stdinBytes"]+=count;continue
     cap=maximum if tag=="stdout" else 65536
     raw=os.read(key.fileobj.fileno(),min(65536,cap-row[tag+"Bytes"]+1))
     if not raw:selector.unregister(key.fileobj);continue
     row[tag+"Bytes"]+=len(raw);require(row[tag+"Bytes"]<=cap,"bounded_owned_output")
     (outhash if tag=="stdout" else errhash).update(raw)
     if tag=="stdout":
      if stdout is not None:stdout.extend(raw)
     else:stderr.extend(raw)
   p.wait(timeout=max(.01,min(seconds-(time.monotonic()-phase),END-time.monotonic())))
   row["returncode"]=p.returncode
   require(p.returncode==0 and (view is None or row["stdinBytes"]==len(view)),"complete_owned_child_exit_zero")
  finally:selector.close()
 except BaseException as caught:
  failure=caught;row["failure"]=err(caught);latch(caught,label)
 finally:
  CLEANING=True
  try:cleanup(p,row)
  except BaseException as caught:
   row["allKnownGroupsClosed"]=False;row.setdefault("cleanupErrors",[]).append(err(caught))
   latch(caught,label+"-cleanup")
   if failure is None:failure=caught
  if p is not None:
   row["directChildReturnCode"]=p.poll()
   if p.poll() is None:row["allKnownGroupsClosed"]=False;row["cleanupFailure"]="owned_direct_child_not_reaped"
   for pipe in (p.stdin,p.stdout,p.stderr):
    if pipe is not None and not pipe.closed:
     try:pipe.close()
     except BaseException as caught:
      latch(caught,label+"-pipe-close")
      if failure is None:failure=caught
  if view is not None:view.release()
  CLEANING=False
  row["elapsedSeconds"]=time.monotonic()-phase
  row["stdout"]={"bytes":row["stdoutBytes"],"sha256":outhash.hexdigest(),
                 "storage":"bounded-memory" if capture else "streamed-hash-no-file"}
  row["stderr"]={"bytes":row["stderrBytes"],"sha256":errhash.hexdigest()}
  R["allKnownGroupsClosed"]=R["allKnownGroupsClosed"] and row["allKnownGroupsClosed"]
  try:
   row["stderrOriginal"]=write(label+"/stderr.original.log",stderr,65536,terminal=True)
   if capture and label!="accepted-tools-source":
    row["stdoutOriginal"]=write(label+"/stdout.original.json",stdout,MIB,terminal=True)
   row["closureRecord"]=write(label+"/closure.json",encoded(row),65536,terminal=True)
  except BaseException as caught:
   latch(caught,label+"-terminal")
   if failure is None:failure=caught
 if failure is not None:raise failure
 require(row["allKnownGroupsClosed"] and row["directChildReturnCode"]==0 and not stderr,
         "positive_original_owner_closure_and_empty_stderr")
 return stdout,row

class MemoryViewReader:
 def __init__(self,buffer):self.view=memoryview(buffer);self.position=0
 def read(self,size=-1):
  require(0<=size<=MIB,"bounded_archive_parser_read")
  end=min(len(self.view),self.position+size);raw=self.view[self.position:end].tobytes()
  self.position=end;return raw
 def seek(self,offset,whence=0):
  position=offset if whence==0 else self.position+offset if whence==1 else len(self.view)+offset
  require(0<=position<=len(self.view),"archive_seek_bound");self.position=position;return position
 def tell(self):return self.position
 def seekable(self):return True
 def close(self):self.view.release()

def qualify(buffer,spec,spec_sha):
 require(0<len(buffer)<=ARCHIVE_CAP,"whole_memory_archive_bound")
 table={r["archiveName"]:r for r in spec["files"]};seen=set();total=0;custody=None
 reader=MemoryViewReader(buffer)
 try:
  with tarfile.open(fileobj=reader,mode="r:") as tar:
   for member in tar:
    check()
    require(member.isfile() and member.name not in seen and member.uid==member.gid==member.mtime==0,
            "regular_exact_original_archive_member")
    seen.add(member.name)
    if member.name=="source-custody.original.json":
     require(member.size<=256*1024 and member.mode==0o600,"bounded_original_source_custody")
     raw=tar.extractfile(member).read(member.size+1)
     require(len(raw)==member.size,"complete_source_custody");custody=json.loads(raw)
     R["sourceCustodyOriginal"]=write("source-custody.original.json",raw,256*1024)
     continue
    require(member.name in table,"unexpected_original_archive_member")
    expected=table[member.name]
    require(member.size==expected["bytes"] and member.mode==expected["mode"],"whole_original_member_length_mode")
    h=hashlib.sha256();count=0
    with tar.extractfile(member) as stream:
     while True:
      check();chunk=stream.read(MIB)
      if not chunk:break
      count+=len(chunk);require(count<=member.size,"member_stream_bound");h.update(chunk)
    require(count==member.size and h.hexdigest()==expected["sha256"],"whole_original_member_hash")
    total+=count
 finally:reader.close()
 require(seen==set(table)|{"source-custody.original.json"} and total==48754938,"all_68_whole_original_members")
 require(custody and custody["status"]=="PASS_68_ORIGINALS_AND_3_VERIFY_ONLY_NO_MUTATION"
         and custody["specSHA256"]==spec_sha and custody["inventorySHA256"]==spec["originalInventorySHA256"]
         and custody["payloadFiles"]==68 and custody["payloadBytes"]==48754938
         and custody["verifyOnlyFiles"]==3 and custody["sourceBefore"]==custody["sourceAfter"]
         and custody["allSourceMetadataUnchanged"] is True
         and custody["childrenStarted"]==custody["filesCreated"]==custody["sourceWrites"]==custody["compilerInvocations"]==0,
         "complete_current_source_custody_and_no_mutation")
 facts={r["path"]:r for r in custody["sourceBefore"]}
 require(len(facts)==71,"complete_71_original_custody")
 for expected in spec["files"]+spec["verifyInPlaceOnly"]:
  fact=facts[expected["path"]]
  require(all(fact[k]==expected[k] for k in ("bytes","sha256","mode"))
          and fact["metadata"]["st_uid"]=="501" and fact["metadata"]["st_gid"]=="20"
          and fact["metadata"]["st_nlink"]=="1"
          and int(fact["metadata"]["st_size"])==expected["bytes"],"exact_received_original_source_join")
 return {"bytes":len(buffer),"sha256":hashlib.sha256(buffer).hexdigest(),"payloadFiles":68,
         "payloadBytes":total,"verifyOnlyFiles":3,"wholeArchiveAndMembersVerified":True}

def main():
 global TIMER_ARMED
 parser=argparse.ArgumentParser();parser.add_argument("--plan",type=Path,required=True)
 parser.add_argument("--plan-sha256",required=True);args=parser.parse_args()
 try:
  require(os.geteuid()==0 and sys.platform.startswith("linux"),"original_Oracle_metadata_owner")
  require(args.plan==BASE/"run-plan.bound.json","fixed_bound_transfer_plan")
  raw=stable_read(args.plan,2*MIB);require(hashlib.sha256(raw).hexdigest()==args.plan_sha256,"whole_bound_transfer_plan")
  plan=json.loads(raw)
  require(plan["schema"]=="pinkha-accepted-swift-tools-ram-transfer-plan-v1"
          and plan["readyToExecute"] is True and plan["rootWindow"]
          and plan["maximumInvocations"]==1 and plan["maximumUploads"]==1
          and plan["outputRoot"]==str(OUTPUT)
          and plan["archiveCapBytes"]==ARCHIVE_CAP and plan["RAMAdmissionBytes"]==RAM_ADMISSION
          and plan["RAMLiveFloorBytes"]==RAM_FLOOR and plan["diskAdmissionBytes"]==ADMISSION
          and plan["diskLiveFloorBytes"]==FLOOR and plan["evidenceCapBytes"]==OWNED_CAP
          and plan["activeSeconds"]==300 and plan["remoteSeconds"]==120
          and plan["sshSeconds"]==180 and plan["artifactFilesWritten"]==0,
          "exact_reviewed_RAM_only_one_upload_window")
  stable_read(Path(__file__),65536,plan["receiver"])
  producer=stable_read(BASE/"stream_accepted_tools.py",2*MIB,plan["producer"])
  spec_raw=stable_read(BASE/"stream-spec.json",2*MIB,plan["spec"]);spec=json.loads(spec_raw)
  spec_sha=hashlib.sha256(spec_raw).hexdigest()
  require(spec["originalInventorySHA256"]=="d0152a2a0d537d037893024ba6cf2b81da5ef1d469d5b2b12f38d32f4991160d"
          and len(spec["files"])==68 and len(spec["verifyInPlaceOnly"])==3,"frozen_exact_tool_inventory")
  release=plan["release"]
  require(set(release)=={"repository","id","tag","assetName","draft"}
          and release["repository"]=="davidpovarsky/anytype-swift"
          and type(release["id"]) is int and release["id"]>0 and release["draft"] is True
          and release["tag"]=="pinkha-current-swift-tools-20261129-1"
          and release["assetName"]=="accepted-swiftprotobuf132-filesplit-universal.tar",
          "one_exact_Root_private_draft_asset")
  require(BASE.resolve()==BASE and not os.path.lexists(OUTPUT),"fresh_transfer_namespace")
  free=shutil.disk_usage("/").free;ram=available_ram()
  R.update(actualFreeBytesBefore=free,actualAvailableRAMBefore=ram,plan={"path":str(args.plan),"bytes":len(raw),"sha256":args.plan_sha256})
  require(free>=ADMISSION and ram>=RAM_ADMISSION,"original_disk_and_RAM_admission")
  require(signal.getitimer(signal.ITIMER_REAL)==(0.0,0.0),"no_existing_owner_timer")
  for number in (signal.SIGALRM,signal.SIGTERM,signal.SIGINT):
   SIGNAL_HANDLERS[number]=signal.getsignal(number);signal.signal(number,interrupted)
  signal.setitimer(signal.ITIMER_REAL,max(.001,END-time.monotonic()));TIMER_ARMED=True
  OUTPUT.mkdir(mode=0o700)
  R["executedSource"]=write("receive_and_upload.executed.py",stable_read(Path(__file__),65536,plan["receiver"]),65536)
  R["boundPlan"]=write("run-plan.original.json",raw,2*MIB)
  prefix=["/usr/sbin/runuser","-u","ubuntu","--","/usr/local/bin/gh","api"]
  endpoint="repos/"+release["repository"]+"/releases/"+str(release["id"])
  original,_=owned("draft-before",prefix+[endpoint],seconds=30)
  draft=json.loads(original)
  require(draft["id"]==release["id"] and draft["tag_name"]==release["tag"] and draft["draft"] is True
          and len(draft["assets"])<=100 and all(a["name"]!=release["assetName"] for a in draft["assets"]),
          "actual_private_draft_and_absent_asset")
  argv=["/usr/sbin/runuser","-u","ubuntu","--","/usr/bin/ssh","-T",
        "-o","StrictHostKeyChecking=yes","-o","BatchMode=yes","-o","ConnectTimeout=10",
        "-o","ServerAliveInterval=5","-o","ServerAliveCountMax=2","scaleway-mac",
        "env PYTHONDONTWRITEBYTECODE=1 /opt/homebrew/opt/python@3.12/bin/python3.12 -"]
  archive,source_row=owned("accepted-tools-source",argv,payload=producer,seconds=180,maximum=ARCHIVE_CAP)
  R["archive"]=qualify(archive,spec,spec_sha)
  require(source_row["stdout"]["sha256"]==R["archive"]["sha256"]
          and source_row["stdout"]["bytes"]==R["archive"]["bytes"],"owned_source_stream_equals_verified_archive")
  upload_url="https://uploads.github.com/repos/"+release["repository"]+"/releases/"+str(release["id"])+"/assets?name="+release["assetName"]
  require(R["assetUploadAttempts"]==0,"one_upload_no_retry")
  R["assetUploadAttempts"]=1
  uploaded,_=owned("upload-one-draft-asset",prefix+["--method","POST",upload_url,
          "--header","Content-Type:application/octet-stream","--header","Content-Length:"+str(len(archive)),
          "--input","-"],payload=archive,seconds=120,maximum=MIB)
  asset=json.loads(uploaded)
  require(type(asset["id"]) is int and asset["id"]>0 and asset["name"]==release["assetName"]
          and asset["state"]=="uploaded" and asset["size"]==len(archive),
          "actual_complete_one_uploaded_asset")
  if asset.get("digest") is not None:
   require(asset["digest"]=="sha256:"+R["archive"]["sha256"],"actual_server_asset_digest")
  R["asset"]={"id":asset["id"],"name":asset["name"],"bytes":asset["size"],"sha256":R["archive"]["sha256"],
              "releaseId":release["id"],"releaseTag":release["tag"],"draft":True}
  del archive
  _,readback=owned("whole-uploaded-asset-readback",
       prefix+["repos/"+release["repository"]+"/releases/assets/"+str(asset["id"]),
               "--header","Accept:application/octet-stream"],seconds=120,maximum=ARCHIVE_CAP,capture=False)
  require(readback["stdout"]["bytes"]==R["archive"]["bytes"]
          and readback["stdout"]["sha256"]==R["archive"]["sha256"],"whole_GitHub_asset_readback")
  after,_=owned("draft-after",prefix+[endpoint],seconds=30)
  final=json.loads(after)
  matches=[x for x in final["assets"] if x["name"]==release["assetName"]]
  require(final["id"]==release["id"] and final["tag_name"]==release["tag"]
          and final["draft"] is True and len(matches)==1
          and matches[0]["id"]==asset["id"] and matches[0]["size"]==R["archive"]["bytes"],
          "draft_preserved_exact_asset_after")
  stable_read(BASE/"stream_accepted_tools.py",2*MIB,plan["producer"])
  stable_read(BASE/"stream-spec.json",2*MIB,plan["spec"])
  stable_read(args.plan,2*MIB,R["plan"])
  check();R.update(status="PASS_EXACT_ACCEPTED_SWIFT_TOOLS_DRAFT_ASSET",
       wholeUploadReadback=True,releaseRemainsDraft=True,allOriginalMetadataUnchanged=True)
 except BaseException as caught:
  latch(caught,"RAM-transfer");R["status"]="FAIL_RETAINED_NO_RETRY"
 finally:
  if TIMER_ARMED:signal.setitimer(signal.ITIMER_REAL,0)
  for number,previous in SIGNAL_HANDLERS.items():signal.signal(number,previous)
  R["finishedUnix"]=time.time();R["elapsedSeconds"]=time.monotonic()-START
  R["freeBytesAfter"]=shutil.disk_usage("/").free;R["availableRAMAfter"]=available_ram()
  receipt=None
  if OUTPUT.exists():
   try:receipt=write("receipt.json",encoded(R),MIB,terminal=True)
   except BaseException as caught:latch(caught,"RAM-transfer-terminal");R["status"]="FAIL_RETAINED_NO_RETRY"
  print(json.dumps({"status":R["status"],"receipt":receipt,"asset":R.get("asset"),
       "allKnownGroupsClosed":R["allKnownGroupsClosed"],"firstFailure":R["firstFailure"],
       "assetUploadAttempts":R["assetUploadAttempts"],"artifactFilesWritten":0}),flush=True)
 return 0 if R["status"]=="PASS_EXACT_ACCEPTED_SWIFT_TOOLS_DRAFT_ASSET" else 1
if __name__=="__main__":raise SystemExit(main())
