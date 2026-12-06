#!/usr/bin/env python3
"""READ-ONLY full-cache tar sender. Stdout is ONLY the metadata-preserving tar.
No cache deletion, no SDK/source/device changes, and no local archive staging.
The existing authorized GCP SSH receiver owns the destination and verifies it.
"""
import argparse, collections, ctypes, datetime, fcntl, hashlib, json, os
import pathlib, re, resource, signal, socket, stat, subprocess, sys, time, traceback

P = pathlib.Path
GIB, MIB = 1024**3, 1024**2
WORK = P("/Users/m1/builds/pinkha-next-upload-255b921a")
EV = WORK / "evidence"
MANIFEST = EV / "closed-cache-full-inventory-20261206-1505-r2.json"
MANIFEST_SHA = "4048f915aecb0ecaeb04ff37d4199cfbd8a8d549e35fd32713fecec5f9a4ae61"
PRIVATE = EV / "closed-cache-sensitive-metadata-preflight-20261206-1509.json"
PRIVATE_SHA = "a0f09394c5644687c61558965ae8d08b9a7539cb20630ed77af4bed4ae15df67"
ROOTS = [P("/Users/m1/caches/managed/derived/cdb7978a3a46d6dd87d9f957"),
         P("/Users/m1/caches/managed/packages/0d3530f4b5b78796325dfa38")]
LOCKS = [P("/Users/m1/.local/state/mac-storage/locks/2e508226c634574c4508ce70.workspace.lock"),
         P("/Users/m1/.local/state/mac-storage/locks/0d3530f4b5b78796325dfa38.packages.lock"),
         WORK / "native-cache.lock"]
LEDGER = P("/Users/m1/.local/state/mac-storage/leases")
AGENT = "agent-3f0aa566e5f5467cb3a39b8f30884658"
CONVERSATION = "conv-255b921ab603498188a57fe1ea49dfdb"
EXPECTED_HOST = "b9c3396a-d75c-4700-870e-9cb7387c97ae"
HOME_POLICY = P("/Users/m1/AGENTS.md")
HOME_POLICY_SHA = "0638a5b2a5d5d52aa3c8f7ebe53e87af1fc16eea2e02d9c485c032f36814ef7b"
ROOT_AGENT = "agent-47d24eb4e77347f6a89ad79ed46edd17"
ROOT_MEMORY = 128*MIB
a = argparse.ArgumentParser()
a.add_argument("--attempt", required=True)
a.add_argument("--expected-controller-sha256", required=True)
args = a.parse_args()
assert re.fullmatch(r"[a-z0-9][a-z0-9-]{1,50}", args.attempt)
assert re.fullmatch(r"[0-9a-f]{64}", args.expected_controller_sha256)
# Host/user/controller/policy reads precede every sender-created directory/file.
assert sys.platform == "darwin" and socket.gethostname() == EXPECTED_HOST
assert os.getuid() == 501 and os.geteuid() == 501
assert hashlib.sha256(P(__file__).read_bytes()).hexdigest() == args.expected_controller_sha256
home_policy = HOME_POLICY.read_bytes()
assert hashlib.sha256(home_policy).hexdigest() == HOME_POLICY_SHA
assert b"mac-process-admission-policy-20261202" in home_policy
policy_inputs = {str(HOME_POLICY): {"present": True, "sha256": HOME_POLICY_SHA}}
optional_policy = P("/Users/m1/builds/AGENTS.md")
try:
    optional_data = optional_policy.read_bytes()
except FileNotFoundError as e:
    assert e.errno == 2
    policy_inputs[str(optional_policy)] = {"present": False, "errno": e.errno}
else:
    assert b"mac-process-admission-policy-20261202" in optional_data
    policy_inputs[str(optional_policy)] = {"present": True,
        "sha256": hashlib.sha256(optional_data).hexdigest()}
PHASE = EV / ("closed-cache-stream-" + args.attempt)
PHASE.mkdir(exist_ok=False)
LEASE = LEDGER / ("pinkha-next-owned-cache-stream-255b921a-" + args.attempt + ".json")
assert not LEASE.exists()
env = dict(os.environ, LC_ALL="C", GIT_OPTIONAL_LOCKS="0", GIT_NO_LAZY_FETCH="1")
copyfile_disable_present = "COPYFILE_DISABLE" in env
env.pop("COPYFILE_DISABLE", None)  # Preserve native copyfile/AppleDouble metadata.
held, children = [], []
lease = None
exit_code = 125
r = {"schema": "pinkha.closed-cache-tar-sender/1", "attempt": args.attempt,
     "agent_id": AGENT, "conversation_id": CONVERSATION,
     "status": "PREFLIGHT", "retirement_authorized": False,
     "source_mutation": False, "local_archive_created": False,
     "source_roots": [str(x) for x in ROOTS],
     "archive_stdout_only": True, "wall_limit_seconds": 900,
     "tar_cpu_limit_seconds": 180, "tar_rss_limit_bytes": 192*MIB,
     "own_memory_forecast": 256*MIB, "existing_metadata_forecast": 32*MIB,
     "runtime_tests": 0,
     "host_identity": {"hostname": socket.gethostname(), "uid": os.getuid(),
                       "effective_uid": os.geteuid()},
     "policy_inputs": policy_inputs,
     "copyfile_disable_removed_from_child_environment": copyfile_disable_present,
     "signal_observations": []}

def now(): return datetime.datetime.now(datetime.timezone.utc).isoformat()
def sha(p):
    h=hashlib.sha256()
    with P(p).open("rb") as f:
        for b in iter(lambda:f.read(MIB), b""): h.update(b)
    return h.hexdigest()
def put(p, v):
    t=p.with_name(p.name+".new")
    with t.open("x") as f:
        json.dump(v,f,indent=2,sort_keys=True);f.write("\n");f.flush();os.fsync(f.fileno())
    os.replace(t,p)
def save(): put(PHASE/"receipt.json",r)
def group_closed(pid):
    try: os.killpg(pid,0); return False
    except ProcessLookupError: return True
def stop_owned(p):
    actions=[]
    if p.poll() is None:
        try: os.killpg(p.pid,signal.SIGTERM);actions.append("TERM_OWN_LIVE_PARENT_GROUP")
        except ProcessLookupError: actions.append("TERM_ESRCH")
        try: p.wait(timeout=8)
        except subprocess.TimeoutExpired:
            if p.poll() is None:
                try: os.killpg(p.pid,signal.SIGKILL);actions.append("KILL_OWN_LIVE_PARENT_GROUP")
                except ProcessLookupError: actions.append("KILL_ESRCH")
            p.wait(timeout=8)
    return {"exit":p.poll(),"group_closed":group_closed(p.pid),"actions":actions}
def readcmd(label, argv, timeout=20, accepted=(0,)):
    p=subprocess.Popen(argv,env=env,stdout=subprocess.PIPE,stderr=subprocess.PIPE,start_new_session=True)
    children.append((label,p))
    try: out,err=p.communicate(timeout=timeout)
    except subprocess.TimeoutExpired:
        result=stop_owned(p);raise RuntimeError(json.dumps({"phase":label,"timeout":timeout,"cleanup":result}))
    closed=group_closed(p.pid)
    r.setdefault("read_commands",[]).append({"phase":label,"argv":argv,"pid":p.pid,
        "pgid":p.pid,"exit":p.returncode,"group_closed":closed,
        "stdout_bytes":len(out),"stdout_sha256":hashlib.sha256(out).hexdigest(),
        "stderr_bytes":len(err),"stderr_sha256":hashlib.sha256(err).hexdigest()})
    assert p.returncode in accepted and closed, "Read command failed or group pending: "+label
    assert not err, "Read command stderr retained by hash; inspect before dispatch: "+label
    return out
def sig(s):
    return [s.st_dev,s.st_ino,s.st_mode,s.st_uid,s.st_gid,s.st_size,
            s.st_mtime_ns,s.st_ctime_ns,s.st_nlink]

header=pathlib.Path('/Applications/Xcode_27.2.app/Contents/Developer/Platforms/MacOSX.platform/Developer/SDKs/MacOSX.sdk/usr/include/sys/xattr.h')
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


def verify_source(label):
    started=time.monotonic()
    expected={(x["root"],x["relative"]):x for x in inventory["entries"]}
    seen=set();files=0;filebytes=0
    for root in ROOTS:
        assert root.resolve()==root and root.is_dir() and not root.is_symlink()
        stack=[root]
        while stack:
            assert time.monotonic()-started<120, "Finite source verification exceeded"
            p=stack.pop();key=(str(root),str(p.relative_to(root)))
            assert key in expected, "Unexpected cache path"
            x=expected[key];before=p.lstat();assert sig(before)==x["signature"], "Cache metadata changed"
            assert getattr(before,"st_flags",None)==x["flags"]
            assert native_xattrs(p)==x["xattrs"], "Original xattrs changed"
            if x["kind"]=="directory":
                stack.extend(sorted(p.iterdir(),reverse=True))
            elif x["kind"]=="symlink":
                assert p.is_symlink() and os.readlink(p)==x["target"]
                assert p.resolve().is_relative_to(root), "External symlink not admitted"
            elif x["kind"]=="file":
                assert stat.S_ISREG(before.st_mode) and before.st_nlink==1, "New hardlink topology"
                assert sha(p)==x["sha256"], "Cache bytes changed"
                files+=1;filebytes+=before.st_size
            else: raise RuntimeError("Unknown original node type")
            assert sig(p.lstat())==x["signature"]
            seen.add(key)
    assert seen==set(expected), "Cache membership changed"
    # Native metadata CLI is retained because the direct ACL API probe was
    # inconclusive. Any new ACL entry stops before retirement/qualification.
    acl=readcmd("native-acl-"+label,["/bin/ls","-laeR",*[str(p) for p in ROOTS]],30)
    assert not re.search(rb"^\s*\d+:\s",acl,re.MULTILINE), "ACL census changed; retain source"
    (PHASE/("native-acl-"+label+".txt")).write_bytes(acl)
    r[label]={"at":now(),"nodes":len(seen),"files":files,"file_bytes":filebytes,
        "manifest_sha256":MANIFEST_SHA,"all_content_and_metadata_exact":True,
        "acl_stdout_sha256":hashlib.sha256(acl).hexdigest(),"acl_entries":0,
        "elapsed_seconds":time.monotonic()-started}
    save()

def interrupted(signum, frame):
    # The first catchable disconnect/termination signal enters the same bounded
    # owned-child cleanup. Ignore repeats while that cleanup writes its receipt.
    r["signal_observations"].append({"signal":signum,"at":now()})
    for caught in (signal.SIGHUP, signal.SIGINT, signal.SIGTERM):
        signal.signal(caught, signal.SIG_IGN)
    raise InterruptedError("Receiver/owner interrupted sender: "+str(signum))

for caught in (signal.SIGHUP, signal.SIGINT, signal.SIGTERM):
    signal.signal(caught, interrupted)
# Python keeps SIGPIPE ignored. A closed receiver makes the native tar child
# fail with EPIPE/SIGPIPE; its actual exit and owned group are then reconciled.
r["started_at"]=now();save()
try:
    assert sha(__file__)==args.expected_controller_sha256
    r["controller_sha256"]=sha(__file__)
    assert sha(MANIFEST)==MANIFEST_SHA and sha(PRIVATE)==PRIVATE_SHA
    inventory=json.loads(MANIFEST.read_text())
    assert inventory["status"]=="PASS_STABLE_READ_ONLY_INVENTORY"
    assert inventory["roots"]==[str(x) for x in ROOTS]
    assert inventory["xattr_header_sha256"]==hashlib.sha256(header.read_bytes()).hexdigest()
    assert len(inventory["entries"])==13026
    private=json.loads(PRIVATE.read_text())
    assert private["sensitive_filename_candidates"]==[]
    assert all(not x["sensitive_setting_present"] and not x["remote_embedded_credentials_present"]
               and not x["local_secret_identity_path_present"] and x["exit"]==0
               for x in private["git_configs"])
    r["private_material_preflight_sha256"]=PRIVATE_SHA
    assert hashlib.sha256(HOME_POLICY.read_bytes()).hexdigest()==HOME_POLICY_SHA
    for path, observed in policy_inputs.items():
        p=P(path)
        if observed["present"]:
            assert sha(p)==observed["sha256"], "Applicable policy changed"
        else:
            try:p.read_bytes()
            except FileNotFoundError as e:assert e.errno==2
            else:raise RuntimeError("Optional policy appeared; review before dispatch")
    for p in LOCKS:
        assert p.is_file() and not p.is_symlink()
        fd=os.open(str(p),os.O_RDONLY|os.O_NOFOLLOW)
        fcntl.flock(fd,fcntl.LOCK_EX|fcntl.LOCK_NB);held.append(fd)
    live=[];terminal=[]
    for p in sorted(LEDGER.glob("*.json")):
        raw=p.read_bytes();v=json.loads(raw)
        assert isinstance(v,dict), "Unknown lease schema"
        # The installed canonical manager 612cb6b3 writes state=finished.
        # Some original external records use status=finished instead. Only that
        # explicit terminal value is excluded; all missing/other values remain.
        lifecycle_key="state" if v.get("state") is not None else "status"
        lifecycle_value=v.get(lifecycle_key)
        state=lifecycle_value.strip().lower() if isinstance(lifecycle_value,str) else None
        secondary_status=v.get("status") if lifecycle_key=="state" else None
        secondary_absent=(secondary_status is None or
            (isinstance(secondary_status,str) and not secondary_status.strip()))
        secondary_finished=(isinstance(secondary_status,str) and
                            secondary_status.strip().lower()=="finished")
        # A nonempty unrecognized status may be diagnostic, but that has not
        # been proved for this record. Retain it rather than infer retirement.
        proven_terminal=(state=="finished" and not v.get("closure_pending",False)
                         and (secondary_absent or secondary_finished))
        identity={"path":str(p),"sha256":hashlib.sha256(raw).hexdigest(),
                  "lifecycle_key":lifecycle_key,"lifecycle_value":lifecycle_value}
        if proven_terminal:
            terminal.append({**identity,"classification":"explicit_finished"});continue
        # A nonterminal/unknown record mentioning either exact cache conflicts.
        assert all(str(root).encode() not in raw for root in ROOTS), "Live/unknown exact cache owner"
        keys=["estimate_memory_bytes","estimate_incremental_memory_bytes","memoryBudgetBytes",
              "memory_bytes","ram_bytes","estimatedMemoryBytes","estimated_memory_bytes"]
        memories=[v[k] for k in keys if k in v and v[k] is not None]
        assert all(isinstance(n,int) and not isinstance(n,bool) and n>=0 for n in memories)
        memory=max(memories) if memories else None
        live.append({**identity,"memory_bytes":memory,"memory_unknown":not memories,
                     "memory_aliases_present":[k for k in keys if k in v],
                     "classification":"nonterminal_or_unknown",
                     "matches_root_peer":v.get("agent_id")==ROOT_AGENT and
                                         v.get("conversation_id")==CONVERSATION})
    matched_root_memory=sum(x["memory_bytes"] or 0 for x in live if x["matches_root_peer"])
    root_memory_increment=max(0,ROOT_MEMORY-matched_root_memory)
    r["terminal_lease_classification"]=terminal
    pressure=readcmd("memory",["/usr/bin/memory_pressure","-Q"]).decode()
    m=re.search(r"System-wide memory free percentage:\s*(\d+(?:\.\d+)?)%",pressure);assert m
    physical=int(readcmd("physical-memory",["/usr/sbin/sysctl","-n","hw.memsize"]))
    available=int(physical*float(m.group(1))/100)
    required=256*MIB+2*GIB+sum(x["memory_bytes"] or 0 for x in live)+root_memory_increment
    free=os.statvfs("/System/Volumes/Data").f_bavail*os.statvfs("/System/Volumes/Data").f_frsize
    r["capacity"]={"at":now(),"available_memory_estimate":available,"required_memory":required,
       "live_or_unknown_allocations":live,"memory_pressure":pressure,"free_disk":free,
       "root_peer_forecast":{"agent_id":ROOT_AGENT,"conversation_id":CONVERSATION,
          "announced_memory":ROOT_MEMORY,"matching_validated_memory":matched_root_memory,
          "additional_memory":root_memory_increment},
       "unknown_memory_policy":"Retained explicitly; missing RAM is not declared zero or an ownership release.",

       "local_archive_growth":0,"existing_metadata_budget":32*MIB,
       "original_app_future_disk":10*GIB,"os_disk_margin":4*GIB,
       "disk_note":"No archive/cache materialization on this Mac; existing32MiB metadata scope only. Future original reservations remain held, not borrowed.",
       "process_counts":"Diagnostic only; no agent headcount/CPU-load/simulator count gate."}
    assert available>required, "No fit for bounded sender memory"
    assert free>32*MIB, "Even metadata reservation does not fit"
    for i,p in enumerate(ROOTS):
        out=readcmd("open-handles-"+str(i),["/usr/sbin/lsof","-nP","+D",str(p)],30,accepted=(1,))
        assert not out, "Open cache handles"
    man=P("/usr/share/man/man1/bsdtar.1")
    assert sha(man)=="e7e0f61433da7fd2002d1c8b9dadb7bf497302eede7b488828d136b4a117a553"
    text=man.read_text()
    for flag in ["acls","xattrs","fflags","mac-metadata"]:assert ".It Fl Fl "+flag in text
    version=readcmd("tar-version",["/usr/bin/tar","--version"]).decode().strip()
    assert version.startswith("bsdtar 3.5.3 - libarchive 3.7.4")
    r["tar_version"]=version;r["tar_binary_sha256"]=sha("/usr/bin/tar")
    verify_source("source_before")
    lease={"state":"running","pid":os.getpid(),"started":now(),"agent_id":AGENT,
       "conversation_id":CONVERSATION,"run":"chat-f5a7a372d31b4181a25a185af4a8ccc8",
       "workspace":str(WORK),"source_roots":[str(p) for p in ROOTS],
       "estimate_incremental_bytes":0,"estimate_memory_bytes":256*MIB,
       "execution":"Read-only closed-owned-cache tar stream; no native/cache deletion/SDK writes"}
    put(LEASE,lease)
    command=["/usr/bin/tar","-c","--format=pax","--acls","--xattrs","--fflags","--mac-metadata",
       "-f","-","-C","/Users/m1/caches/managed",
       "derived/cdb7978a3a46d6dd87d9f957","packages/0d3530f4b5b78796325dfa38"]
    def limits():resource.setrlimit(resource.RLIMIT_CPU,(180,180))
    r["tar_command"]=command;r["status"]="STREAMING";save()
    started=time.monotonic();maxrss=0
    with (PHASE/"tar.stderr").open("xb") as err:
        child=subprocess.Popen(command,env=env,stdout=sys.stdout.buffer,stderr=err,
                               start_new_session=True,preexec_fn=limits)
        children.append(("tar-stream",child));lease.update(child_pid=child.pid,child_pgid=child.pid)
        put(LEASE,lease);r["tar_pid"]=child.pid;r["tar_pgid"]=child.pid;save()
        while True:
            try:code=child.wait(timeout=2);break
            except subprocess.TimeoutExpired:pass
            assert time.monotonic()-started<900, "Finite transfer wall deadline"
            sample=readcmd("tar-rss-"+str(len(r.get("read_commands",[]))),
                           ["/bin/ps","-o","rss=","-p",str(child.pid)],5,accepted=(0,1))
            if sample.strip():
                rss=int(sample.strip())*1024;maxrss=max(maxrss,rss)
                assert rss<=192*MIB, "Own tar RSS budget exceeded"
            elif child.poll() is None:raise RuntimeError("Own tar RSS unavailable while parent live")
        r["tar_exit"]=code;r["tar_rss_peak_observed"]=maxrss
        assert code==0 and group_closed(child.pid), "Tar did not close successfully"
    r["tar_stderr_bytes"]=(PHASE/"tar.stderr").stat().st_size
    r["tar_stderr_sha256"]=sha(PHASE/"tar.stderr")
    assert r["tar_stderr_bytes"]==0, "Native tar warning retained; no qualification"
    verify_source("source_after")
    assert r["source_before"]["acl_stdout_sha256"]==r["source_after"]["acl_stdout_sha256"]
    r["status"]="SOURCE_UNCHANGED_TAR_SENT_RECEIVER_VERIFY_REQUIRED"
    exit_code=0
except BaseException as e:
    r.update(status="FAILED_RETAIN_SOURCE",error=repr(e),traceback=traceback.format_exc())
finally:
    # A second HUP/TERM cannot interrupt reconciliation after an I/O/timeout
    # exception has already entered cleanup.
    for caught in (signal.SIGHUP, signal.SIGINT, signal.SIGTERM):
        signal.signal(caught, signal.SIG_IGN)
    r["cleanup"]=[]
    for label,p in children:
        if p.poll() is None:
            try:r["cleanup"].append({"phase":label,**stop_owned(p)})
            except BaseException as e:r["cleanup"].append({"phase":label,"error":repr(e)})
    closure=[{"phase":label,"pid":p.pid,"pgid":p.pid,"parent_reaped":p.poll() is not None,
              "exit":p.poll(),"group_closed":group_closed(p.pid)} for label,p in children]
    r["owned_processes"]=closure
    all_closed=all(x["parent_reaped"] and x["group_closed"] for x in closure)
    r["all_owned_processes_closed"]=all_closed;r["finished_at"]=now()
    if not all_closed:r["status"]="CLOSURE_PENDING";exit_code=125
    if lease is not None:
        lease.update(owned_processes=closure,exit_code=exit_code)
        if all_closed:lease.update(state="finished",finished=now());lease.pop("child_pid",None)
        else:lease.update(state="running",phase="CLOSURE_PENDING",closure_pending=True)
        put(LEASE,lease)
    r["exit_code"]=exit_code;save()
    for fd in reversed(held):fcntl.flock(fd,fcntl.LOCK_UN);os.close(fd)
    sys.stderr.write(json.dumps({"receipt":str(PHASE/"receipt.json"),"sha256":sha(PHASE/"receipt.json"),
       "status":r["status"],"exit_code":exit_code,"all_owned_processes_closed":all_closed})+"\n")
    sys.stderr.flush()
sys.exit(exit_code)
