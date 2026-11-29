#!/usr/bin/env python3
"""Publish six exact existing native-source inputs as private draft assets."""
import sys
sys.dont_write_bytecode=True
import argparse,hashlib,io,json,os,selectors,shutil,signal,stat,subprocess,tarfile,time
from pathlib import Path
BASE=Path("/var/lib/pinkha-current-native-six-assets-20261129-prepared1")
OUTPUT=Path("/var/lib/pinkha-current-native-six-assets-20261129-1")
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
END=START+960
FIELDS=("st_dev","st_ino","st_size","st_mode","st_uid","st_gid","st_nlink","st_mtime_ns","st_ctime_ns")
R={"schema":"pinkha-current-native-six-original-assets-v1","status":"FAIL",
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
 require(time.monotonic()<END,"native_six_asset_960s_deadline")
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
 require(label in ["draft-list","draft-create","draft-primary","baseArchive-upload","baseArchive-readback","baseManifest-upload","baseManifest-readback","currentDeltaArchive-upload","currentDeltaArchive-readback","e305Manifest-upload","e305Manifest-readback","e305Overlay-upload","e305Overlay-readback","nativeDependenciesArchive-upload","nativeDependenciesArchive-readback","draft-final"]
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


EXPECTED_INPUTS=json.loads("[{\"role\":\"baseArchive\",\"path\":\"/mnt/development/projects/evidence/pinkha-w3-runtime18-apple-preparation-20261128-source/retained-inputs1/originals/original/native-source.tar.gz\",\"bytes\":26130845,\"sha256\":\"c70592e4ae160cbb5cb8eda3cb1caed08f727476a5c9fac7c207593cd9315830\",\"metadata\":{\"st_ctime_ns\":\"1795829397709259438\",\"st_dev\":\"2064\",\"st_gid\":\"1002\",\"st_ino\":\"939764\",\"st_mode\":\"33188\",\"st_mtime_ns\":\"1795829397709259438\",\"st_nlink\":\"1\",\"st_size\":\"26130845\",\"st_uid\":\"0\"},\"assetName\":\"native-source.tar.gz\"},{\"role\":\"baseManifest\",\"path\":\"/mnt/development/projects/evidence/pinkha-w3-runtime18-apple-preparation-20261128-source/prepared1/after/source-permission-manifest.original.json\",\"bytes\":818991,\"sha256\":\"8ac407e75a4bfb42c359a2f72b3822c44990caedf2351d00d78315de5c96a04b\",\"metadata\":{\"st_ctime_ns\":\"1795828715639879525\",\"st_dev\":\"2064\",\"st_gid\":\"1002\",\"st_ino\":\"939564\",\"st_mode\":\"33152\",\"st_mtime_ns\":\"1795828715639879525\",\"st_nlink\":\"1\",\"st_size\":\"818991\",\"st_uid\":\"0\"},\"assetName\":\"base-manifest.json\"},{\"role\":\"currentDeltaArchive\",\"path\":\"/var/lib/pinkha-current-native-cold-source-carrier-20261129-1/source-delta.tar.gz\",\"bytes\":2272966,\"sha256\":\"a4ae3d6ea0e35c3e85d1a0cbfcd7492fea6d56e186fbd71eac6e09bcc6fb547c\",\"metadata\":{\"st_ctime_ns\":\"1795983039916415556\",\"st_dev\":\"2049\",\"st_gid\":\"0\",\"st_ino\":\"2911101\",\"st_mode\":\"33152\",\"st_mtime_ns\":\"1795983039916415556\",\"st_nlink\":\"1\",\"st_size\":\"2272966\",\"st_uid\":\"0\"},\"assetName\":\"current-delta.tar.gz\"},{\"role\":\"e305Manifest\",\"path\":\"/mnt/development/projects/evidence/pinkha-w3-runtime18-apple-preparation-20261128-source/native64-apple-production-prepared4/after/source-runtime18-manifest.json\",\"bytes\":850421,\"sha256\":\"e30582913f15cecee4732b9cc41ad23662c8d38832b97389ea991ad17d01fb07\",\"metadata\":{\"st_ctime_ns\":\"1795896245955110913\",\"st_dev\":\"2064\",\"st_gid\":\"1002\",\"st_ino\":\"1061675\",\"st_mode\":\"33152\",\"st_mtime_ns\":\"1795896245955110913\",\"st_nlink\":\"1\",\"st_size\":\"850421\",\"st_uid\":\"0\"},\"assetName\":\"e305-manifest.json\"},{\"role\":\"e305Overlay\",\"path\":\"/mnt/development/projects/evidence/pinkha-w3-runtime18-apple-preparation-20261128-source/native64-apple-production-prepared4/after/source-overlay.json\",\"bytes\":1395090,\"sha256\":\"38028c6869f6654989dd0033d7311241b29571928efcccca9f6231a64c5d6bf1\",\"metadata\":{\"st_ctime_ns\":\"1795896246013797335\",\"st_dev\":\"2064\",\"st_gid\":\"1002\",\"st_ino\":\"1061676\",\"st_mode\":\"33152\",\"st_mtime_ns\":\"1795896246013797335\",\"st_nlink\":\"1\",\"st_size\":\"1395090\",\"st_uid\":\"0\"},\"assetName\":\"e305-overlay.json\"},{\"role\":\"nativeDependenciesArchive\",\"path\":\"/mnt/development/projects/evidence/pinkha-w3-runtime18-apple-preparation-20261128-source/retained-inputs1/originals/original/native-dependencies.tar.gz\",\"bytes\":55038316,\"sha256\":\"a20d84bcffa31bab35909ad0555142ec5b1f54f07c1482fb023675ad81309159\",\"metadata\":{\"st_ctime_ns\":\"1795829396041249728\",\"st_dev\":\"2064\",\"st_gid\":\"1002\",\"st_ino\":\"939752\",\"st_mode\":\"33188\",\"st_mtime_ns\":\"1795829396041249728\",\"st_nlink\":\"1\",\"st_size\":\"55038316\",\"st_uid\":\"0\"},\"assetName\":\"native-dependencies.tar.gz\"}]")
SOURCE_COMMIT="fab2eb2f9561dda707dfc5c9ec0a273964aa8971"
REPOSITORY="davidpovarsky/anytype-swift"
RELEASE_TAG="pinkha-current-native-49d16088-20261129-1"
def main():
 global TIMER_ARMED
 parser=argparse.ArgumentParser();parser.add_argument("--plan",type=Path,required=True)
 parser.add_argument("--plan-sha256",required=True);args=parser.parse_args()
 try:
  require(os.geteuid()==0 and sys.platform.startswith("linux"),"existing_Oracle_owner")
  require(args.plan==BASE/"publication-plan.json","fixed_native_asset_plan")
  raw=stable_read(args.plan,65536);require(hashlib.sha256(raw).hexdigest()==args.plan_sha256,"exact_root_plan_hash")
  plan=json.loads(raw)
  require(plan["schema"]=="pinkha-current-native-six-assets-plan-v1" and plan["ready"] is True
          and plan["repository"]==REPOSITORY and plan["releaseTag"]==RELEASE_TAG
          and plan["sourceCommit"]==SOURCE_COMMIT and plan["draft"] is True
          and plan["inputs"]==EXPECTED_INPUTS and len(EXPECTED_INPUTS)==6
          and plan["maximumReleaseCreates"]==1 and plan["maximumAssetUploads"]==6,
          "six_exact_source_inputs_and_private_draft")
  require(BASE.resolve()==BASE and not os.path.lexists(OUTPUT),"fresh_owned_publication_namespace")
  require(shutil.disk_usage("/").free>=ADMISSION and available_ram()>=RAM_ADMISSION,"original_resource_admission")
  source=stable_read(Path(__file__),65536,plan["publisher"])
  require(signal.getitimer(signal.ITIMER_REAL)==(0.0,0.0),"no_existing_owner_timer")
  for number in (signal.SIGALRM,signal.SIGTERM,signal.SIGINT):
   SIGNAL_HANDLERS[number]=signal.getsignal(number);signal.signal(number,interrupted)
  signal.setitimer(signal.ITIMER_REAL,max(.001,END-time.monotonic()));TIMER_ARMED=True
  OUTPUT.mkdir(mode=0o700)
  R["executedSource"]=write("publish.executed.py",source,65536)
  R["plan"]=write("publication-plan.original.json",raw,65536)
  R["assets"]=[];R["releaseCreateAttempts"]=0
  for row in EXPECTED_INPUTS:
   p=canonical(row["path"]);s=os.lstat(p)
   require({k:str(getattr(s,k)) for k in FIELDS}==row["metadata"],"observed_original_metadata_before_publication:"+row["role"])
  prefix=["/usr/sbin/runuser","-u","ubuntu","--","/usr/local/bin/gh","api"]
  listed,_=owned("draft-list",prefix+["repos/"+REPOSITORY+"/releases?per_page=100"],seconds=30)
  releases=json.loads(listed)
  require(isinstance(releases,list) and len(releases)<100 and
          all(x["tag_name"]!=RELEASE_TAG for x in releases),"complete_release_page_and_absent_exact_tag")
  payload=encoded({"tag_name":RELEASE_TAG,"target_commitish":SOURCE_COMMIT,
          "name":"Current native source inputs 49d16088",
          "body":"Private build inputs for the exact 5133-file native source. No app release or runtime acceptance.",
          "draft":True,"prerelease":True,"generate_release_notes":False})
  R["releaseCreateAttempts"]=1
  created,_=owned("draft-create",prefix+["--method","POST","repos/"+REPOSITORY+"/releases","--input","-"],payload=payload,seconds=30)
  release=json.loads(created);release_id=release["id"]
  require(type(release_id) is int and release_id>0 and release["tag_name"]==RELEASE_TAG
          and release["draft"] is True and release["prerelease"] is True
          and release["target_commitish"]==SOURCE_COMMIT and release["assets"]==[],
          "actual_one_empty_private_draft")
  R["release"]={"id":release_id,"tag":RELEASE_TAG,"draft":True,"targetCommit":SOURCE_COMMIT}
  endpoint="repos/"+REPOSITORY+"/releases/"+str(release_id)
  primary,_=owned("draft-primary",prefix+[endpoint],seconds=30)
  actual=json.loads(primary)
  require(actual["id"]==release_id and actual["tag_name"]==RELEASE_TAG
          and actual["draft"] is True and actual["assets"]==[],"primary_empty_private_draft")
  for row in EXPECTED_INPUTS:
   check()
   p=canonical(row["path"]);before=os.lstat(p)
   require({k:str(getattr(before,k)) for k in FIELDS}==row["metadata"],"original_metadata_before_read:"+row["role"])
   body=stable_read(p,ARCHIVE_CAP,{k:row[k] for k in ("path","bytes","sha256")})
   require({k:str(getattr(os.lstat(p),k)) for k in FIELDS}==row["metadata"],"original_metadata_after_read:"+row["role"])
   require(R["assetUploadAttempts"]<6 and row["role"] not in {x["role"] for x in R["assets"]},"one_upload_per_exact_role")
   R["assetUploadAttempts"]+=1
   url="https://uploads.github.com/repos/"+REPOSITORY+"/releases/"+str(release_id)+"/assets?name="+row["assetName"]
   uploaded,_=owned(row["role"]+"-upload",prefix+["--method","POST",url,"--header","Content-Type:application/octet-stream",
                "--header","Content-Length:"+str(len(body)),"--input","-"],payload=body,seconds=120)
   asset=json.loads(uploaded)
   require(type(asset["id"]) is int and asset["id"]>0 and asset["name"]==row["assetName"]
           and asset["state"]=="uploaded" and asset["size"]==row["bytes"],"complete_uploaded_exact_source_asset")
   if asset.get("digest") is not None:
    require(asset["digest"]=="sha256:"+row["sha256"],"server_source_asset_digest")
   receipt={"role":row["role"],"id":asset["id"],"name":asset["name"],"bytes":row["bytes"],
            "sha256":row["sha256"],"url":"https://api.github.com/repos/"+REPOSITORY+"/releases/assets/"+str(asset["id"]),
            "wholeReadback":False}
   R["assets"].append(receipt)
   del body
   _,readback=owned(row["role"]+"-readback",prefix+["repos/"+REPOSITORY+"/releases/assets/"+str(asset["id"]),
                 "--header","Accept:application/octet-stream"],seconds=120,maximum=ARCHIVE_CAP,capture=False)
   require(readback["stdout"]["bytes"]==row["bytes"] and readback["stdout"]["sha256"]==row["sha256"],
           "whole_authenticated_source_asset_readback")
   receipt["wholeReadback"]=True
  final,_=owned("draft-final",prefix+[endpoint],seconds=30)
  published=json.loads(final);actual_assets={x["id"]:x for x in published["assets"]}
  require(published["id"]==release_id and published["draft"] is True and published["tag_name"]==RELEASE_TAG
          and published["target_commitish"]==SOURCE_COMMIT and len(actual_assets)==6
          and all(x["id"] in actual_assets and actual_assets[x["id"]]["name"]==x["name"]
                  and actual_assets[x["id"]]["size"]==x["bytes"] and x["wholeReadback"] is True for x in R["assets"]),
          "six_exact_assets_and_draft_preserved")
  for row in EXPECTED_INPUTS:
   require({k:str(getattr(os.lstat(row["path"]),k)) for k in FIELDS}==row["metadata"],"all_original_metadata_unchanged")
  check();R.update(status="PASS_SIX_CURRENT_NATIVE_INPUT_ASSETS",releaseRemainsDraft=True,wholeReadbacks=6)
 except BaseException as caught:
  latch(caught,"native-original-input-publication");R["status"]="FAIL_RETAINED_NO_AUTOMATIC_RETRY"
 finally:
  if TIMER_ARMED:signal.setitimer(signal.ITIMER_REAL,0)
  for number,previous in SIGNAL_HANDLERS.items():signal.signal(number,previous)
  R["finishedUnix"]=time.time();R["elapsedSeconds"]=time.monotonic()-START
  receipt=None
  if OUTPUT.exists():
   try:receipt=write("receipt.json",encoded(R),MIB,terminal=True)
   except BaseException as caught:latch(caught,"native-publication-terminal");R["status"]="FAIL_RETAINED_NO_AUTOMATIC_RETRY"
  print(json.dumps({"status":R["status"],"receipt":receipt,"release":R.get("release"),"assets":R.get("assets",[]),
        "assetUploadAttempts":R["assetUploadAttempts"],"allKnownGroupsClosed":R["allKnownGroupsClosed"],
        "firstFailure":R["firstFailure"],"artifactFilesWritten":0}),flush=True)
 return 0 if R["status"]=="PASS_SIX_CURRENT_NATIVE_INPUT_ASSETS" else 1
if __name__=="__main__":raise SystemExit(main())
