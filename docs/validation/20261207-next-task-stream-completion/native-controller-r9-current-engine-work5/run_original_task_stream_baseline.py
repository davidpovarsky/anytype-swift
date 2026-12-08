#!/usr/bin/env python3
"""One allocated original AsyncTools package cohort. No copied implementation.

The original15-file package, unchanged manifest and genuine resolved lock are
materialized byte-exactly. Baseline and candidate run the same13 new methods.
Source-only until an exact separate Root allocation is supplied.
"""
import argparse, base64, datetime, fcntl, hashlib, importlib.util, json, os
from pathlib import Path as P
import re, resource, shutil, signal, socket, stat, subprocess, sys, tarfile, time, traceback

MIB, GIB = 1024**2, 1024**3
AGENT = "agent-e5f3e53795564c35a8d9e0db3f7368b4"
CONVERSATION = "conv-255b921ab603498188a57fe1ea49dfdb"
RUN = "chat-3c33b21eeb3f4aae90058dc1f3074308"
ROOT_AGENT = "agent-47d24eb4e77347f6a89ad79ed46edd17"
EXPECTED_HOST = "109bcd84-6a7a-475f-9c53-0cf427912d04"
WORK = P("/Users/m1/builds/pinkha-next-task-stream-completion-r5-255b921a")
LEDGER = P("/Users/m1/.local/state/mac-storage")
DEV = P("/Applications/Xcode.app/Contents/Developer")
OWN_DISK, OWN_MEMORY = 2*GIB, 1536*MIB
SOURCE_DISK, SOURCE_MEMORY = 64*MIB, 256*MIB
HANDLED = {signal.SIGALRM, signal.SIGHUP, signal.SIGINT, signal.SIGTERM}
START = time.monotonic()
DEADLINE, HARD_DEADLINE = START+900, START+1020
finalizing = False
cancel_requested = None
children, locks = [], []
retired_popen_identities, child_rows = {}, {}
phase = lease = leasepath = spec = allocation = package = None
inputs = accounting = None
control = P(__file__).resolve().parent
small_number = 0
budget_last = 0.0
budget_highwater = {"allocatedGrowthBytes":0,"selfMaxRSSBytes":0,"childMaxRSSBytes":0,
                   "conservativeHighWaterSumBytes":0}
initial_allocated = 0
env = dict(os.environ, DEVELOPER_DIR=str(DEV), LC_ALL="C", GIT_NO_LAZY_FETCH="1",
           GIT_OPTIONAL_LOCKS="0", GIT_ALLOW_PROTOCOL="https")
r = {"schema":"pinkha.original-task-stream-native-controller/1",
     "agent_id":AGENT,"conversation_id":CONVERSATION,"run":RUN,
     "controller_pid":os.getpid(),"controller_pgid":os.getpgid(0),
     "status":"PREFLIGHT","commands":[],"tests_run":0,"nativeAcceptance":False,
     "nativeDispatched":False,"allActualChildrenClosed":False,"innerChildrenClosed":False,
     "sourceStable":False,"cacheReuseSafe":False,"originalOwnersReleased":False,
     "generatorInvocations":0,"simulatorActions":0,"deviceActions":0,
     "createdAt":datetime.datetime.now(datetime.timezone.utc).isoformat()}


def now():
    return datetime.datetime.now(datetime.timezone.utc).isoformat()

def remaining(cap=2400):
    if not finalizing and cancel_requested is not None:
        raise InterruptedError("Owned finite controller cancellation requested")
    seconds = DEADLINE - time.monotonic()
    assert seconds > 0, "Finite overall native phase deadline"
    return max(0.01,min(float(cap),seconds))

def sha(path):
    h = hashlib.sha256()
    with P(path).open("rb") as f:
        for data in iter(lambda: f.read(MIB), b""):
            remaining()
            h.update(data)
    return h.hexdigest()

def put(path, value):
    path = P(path)
    temporary = path.with_name(path.name + ".next-" + str(os.getpid()))
    with temporary.open("x") as f:
        json.dump(value, f, indent=2, sort_keys=True)
        f.write("\n")
        f.flush()
        os.fsync(f.fileno())
    os.replace(temporary, path)

def save():
    put(phase / "receipt.json", r)

def lease_save():
    if lease is not None:
        put(leasepath, lease)

def absent(pid, group=False):
    try:
        (os.killpg if group else os.kill)(pid, 0)
        return False
    except ProcessLookupError:
        return True
    except PermissionError:
        return False

def stop_owned(p):
    """Only the exact still-unreaped leader authorizes an owned group signal."""
    row = child_rows[id(p)]
    actions = []
    for sig, grace in [(signal.SIGTERM,10),(signal.SIGKILL,10)]:
        if id(p) in retired_popen_identities or time.monotonic() >= HARD_DEADLINE:
            break
        assert p.returncode is None
        try:
            os.killpg(p.pid,sig)
            actions.append(int(sig))
        except ProcessLookupError:
            pass
        until = min(time.monotonic()+grace,HARD_DEADLINE)
        while time.monotonic() < until:
            if reap_owned(p):
                break
            time.sleep(0.05)
    # After wait4 no numeric PID/PGID observation revives signal authority.
    until = min(time.monotonic()+2,HARD_DEADLINE)
    observation = current_child_closure(row["label"],p)
    while observation["parentReaped"] and not observation["groupAbsent"] and time.monotonic() < until:
        time.sleep(0.05)
        observation = current_child_closure(row["label"],p)
    return {**observation,"signals":actions}

def command(label, argv, limit=30, cleanup=False):
    assert re.fullmatch("[a-z0-9-]+",label)
    timeout = min(float(limit),HARD_DEADLINE-time.monotonic()) if cleanup else remaining(limit)
    assert timeout > 0, "Finite cleanup deadline"
    outpath, errpath = phase/(label+".stdout"), phase/(label+".stderr")
    row = {"label":label,"argv":argv,"started":now(),"timeoutSeconds":timeout,
           "parentReaped":False,"signalAuthorityRetired":False,"launchStarted":False}
    p = None
    stdout = stderr = None
    error = None
    r["commands"].append(row)
    save()
    try:
        # Cleanup covers output creation, spawning, registration and receipt writes.
        stdout = outpath.open("xb")
        stderr = errpath.open("xb")
        old = signal.pthread_sigmask(signal.SIG_BLOCK,HANDLED)
        try:
            if not cleanup and not finalizing and cancel_requested is not None:
                raise InterruptedError("Cancellation was already observed before child launch")
            inherited = sorted(int(x) for x in old)
            bootstrap = ("import os,signal,sys; signal.pthread_sigmask(signal.SIG_SETMASK,"
                         + repr(inherited) + "); os.execvpe(sys.argv[1],sys.argv[1:],os.environ)")
            row["launchStarted"] = True
            p = subprocess.Popen([sys.executable,"-c",bootstrap,*argv],cwd=phase,env=env,
                                 stdin=subprocess.DEVNULL,stdout=stdout,stderr=stderr,
                                 start_new_session=True)
            children.append((label,p))
            child_rows[id(p)] = row
            row.update(pid=p.pid,pgid=p.pid,samePIDExecEnvelope=True,inheritedSignalMask=inherited)
            if lease is not None:
                lease.setdefault("owned_children",[]).append({"phase":label,"pid":p.pid,"pgid":p.pid})
                lease["child_pid"] = p.pid
                lease["phase"] = label
                lease_save()
            save()
        finally:
            signal.pthread_sigmask(signal.SIG_SETMASK,old)
        end = min(time.monotonic()+timeout,HARD_DEADLINE if cleanup else DEADLINE)
        while True:
            observe_budget("owned-command-"+label)
            if not cleanup and not finalizing and cancel_requested is not None:
                raise InterruptedError("Owned controller received cooperative cancellation")
            if time.monotonic() >= end:
                raise TimeoutError("Actual owned command exceeded finite deadline")
            if outpath.stat().st_size + errpath.stat().st_size > 8*MIB:
                raise RuntimeError("Actual owned command exceeded retained log budget")
            if reap_owned(p):
                break
            time.sleep(0.1)
    except BaseException as caught:
        error = caught
        row["interruption"] = {"type":type(caught).__name__,"message":str(caught)}
        if row["launchStarted"] and p is None:
            row["launchIdentityUnknown"] = True
    finally:
        close_errors = []
        try:
            if p is not None and id(p) not in retired_popen_identities:
                row["cleanup"] = stop_owned(p)
        except BaseException as caught:
            row["cleanupError"] = repr(caught)
        finally:
            for handle in (stdout,stderr):
                if handle is not None:
                    try:
                        handle.close()
                    except BaseException as caught:
                        close_errors.append(repr(caught))
            row["outputCloseErrors"] = close_errors
            if p is not None:
                row.update(current_child_closure(label,p))
            row["finished"] = now()
            for key,path in (("stdout",outpath),("stderr",errpath)):
                if path.exists():
                    row[key+"Bytes"] = path.stat().st_size
            save()
    if error is not None:
        raise error
    assert p is not None
    assert row["parentReaped"] and row["pidAbsent"] and row["groupAbsent"], "CLOSURE_PENDING"
    assert row["signalAuthorityRetired"] and not row["outputCloseErrors"]
    # Hashing occurs after actual closure and still respects the bounded phase.
    if not cleanup:
        row.update(stdoutSHA256=sha(outpath),stderrSHA256=sha(errpath))
    save()
    if lease is not None:
        lease.pop("child_pid",None)
        lease_save()
    return row,outpath,errpath

def run(argv, timeout=30):
    global small_number
    small_number += 1
    row, out, err = command("read-"+str(small_number), argv, timeout)
    assert out.stat().st_size <= 16*MIB and err.stat().st_size <= MIB
    assert row["exit"] == 0, {"argv": argv, "exit": row["exit"], "stderr": err.read_text()[-2000:]}
    return out.read_text().strip()

def acquire(path):
    path = P(path)
    assert path.parent.is_dir() and path.parent.resolve() == path.parent
    fd = os.open(path, os.O_RDWR | os.O_CREAT | os.O_NOFOLLOW, 0o600)
    st = os.fstat(fd)
    assert stat.S_ISREG(st.st_mode) and st.st_uid == 501
    f = os.fdopen(fd, "a+")
    fcntl.flock(f.fileno(), fcntl.LOCK_EX | fcntl.LOCK_NB)
    locks.append(f)
    return str(path)

def interrupted(signum,frame):
    global cancel_requested
    if cancel_requested is None:
        cancel_requested = int(signum)
    r.setdefault("cooperativeCancellationSignals",[]).append({"signal":int(signum),"at":now(),
                                                            "duringCleanup":finalizing})

def reap_owned(p):
    """The only reaper. Retirement precedes unmasking and is permanent."""
    if id(p) in retired_popen_identities:
        return True
    row = child_rows[id(p)]
    old = signal.pthread_sigmask(signal.SIG_BLOCK, HANDLED)
    try:
        pid, status, usage = os.wait4(p.pid, os.WNOHANG)
        assert pid in (0,p.pid)
        if not pid:
            return False
        p.returncode = os.waitstatus_to_exitcode(status)
        history = {"label":row["label"],"pid":p.pid,"pgid":p.pid,
                   "exit":p.returncode,"waitStatus":status,"parentReaped":True,
                   "childMaxRSSBytes":int(usage.ru_maxrss),"signalAuthorityRetired":True,
                   "identityRetiredAt":now(),"futureSignalAuthority":False,
                   "pidAbsent":absent(p.pid),"groupAbsent":absent(p.pid,True)}
        history["closureVerified"] = history["pidAbsent"] and history["groupAbsent"]
        # Strong Popen references remain in children; object identities cannot recycle.
        retired_popen_identities[id(p)] = history
        row.update(history)
        return True
    finally:
        signal.pthread_sigmask(signal.SIG_SETMASK, old)

def current_child_closure(label, p):
    history = retired_popen_identities.get(id(p))
    if history is None:
        return {"label":label,"pid":p.pid,"pgid":p.pid,"exit":p.returncode,
                "parentReaped":False,"signalAuthorityRetired":False,
                "pidAbsent":absent(p.pid),"groupAbsent":absent(p.pid,True)}
    numeric = {"pidAbsent":absent(p.pid),"groupAbsent":absent(p.pid,True),
               "reacquiresOwnership":False}
    if not history["closureVerified"] and numeric["pidAbsent"] and numeric["groupAbsent"]:
        history.update(pidAbsent=True,groupAbsent=True,closureVerified=True,closureVerifiedAt=now())
    return {**history,"historicallyClosed":history["closureVerified"],
            "currentNumericObservation":numeric}


def stable_identity(st):
    # A read may update access time; identity/content metadata remains mandatory.
    return (st.st_dev,st.st_ino,st.st_mode,st.st_nlink,st.st_uid,st.st_gid,st.st_size,
            st.st_mtime_ns,st.st_ctime_ns,getattr(st,"st_birthtime",None),getattr(st,"st_flags",None))

def regular(path, limit=16*MIB, owner=501):
    path=P(path); st=path.lstat()
    assert stat.S_ISREG(st.st_mode) and not path.is_symlink()
    assert owner is None or st.st_uid==owner
    assert st.st_size<=limit
    data=path.read_bytes()
    assert stable_identity(path.lstat())==stable_identity(st), "Stable input identity changed during bounded read"
    return data

def exact_input(name, expected, limit=16*MIB):
    assert isinstance(name,str) and not name.startswith("/") and ".." not in P(name).parts
    path=control/"inputs"/name
    assert path.resolve()==path and path.is_relative_to(control/"inputs")
    data=regular(path,limit)
    assert hashlib.sha256(data).hexdigest()==expected, "Frozen input hash changed: "+name
    return data

def amount(record,keys):
    values=[record[k] for k in keys if k in record and record[k] is not None]
    assert all(type(v) is int and v>=0 for v in values), "Invalid resource alias"
    return max(values) if values else None

def tree(root, include_hash=True, exclude_git=False):
    root=P(root)
    if not os.path.lexists(root):
        return {}
    assert root.is_dir() and not root.is_symlink() and root.resolve()==root
    rows={}
    for directory,dirs,files in os.walk(root,followlinks=False):
        dirs.sort(); files.sort()
        if exclude_git and P(directory)==root:
            dirs[:]=[x for x in dirs if x!=".git"]
            files=[x for x in files if x!=".git"]
        for p in [P(directory),*[P(directory)/x for x in files],
                  *[P(directory)/x for x in dirs if (P(directory)/x).is_symlink()]]:
            remaining()
            assert len(rows)<100000, "Bounded complete node inventory"
            name=p.relative_to(root).as_posix(); st=p.lstat()
            row={"mode":stat.S_IMODE(st.st_mode),"uid":st.st_uid,"gid":st.st_gid,
                 "size":st.st_size,"mtime_ns":st.st_mtime_ns}
            assert st.st_uid==501, "Unexpected owner in private phase"
            if stat.S_ISREG(st.st_mode):
                row["type"]="file"
                if include_hash: row["sha256"]=sha(p)
            elif stat.S_ISDIR(st.st_mode):
                row["type"]="directory"; row["size"]=0
            elif stat.S_ISLNK(st.st_mode):
                row["type"]="symlink"; row["target"]=os.readlink(p)
            else:
                raise AssertionError("Unsupported private tree node: "+str(p))
            assert stable_identity(p.lstat())==stable_identity(st), "Stable tree identity changed while reading: "+str(p)
            rows[name]=row
    return rows

def allocated_owned_bytes():
    total=count=0; seen=set()
    for root in [control,WORK]:
        if not os.path.lexists(root): continue
        assert root.is_dir() and not root.is_symlink() and root.resolve()==root
        for directory,ds,fs in os.walk(root,followlinks=False):
            for p in [P(directory),*[P(directory)/n for n in fs],
                      *[P(directory)/n for n in ds if (P(directory)/n).is_symlink()]]:
                count+=1
                assert count<=150000, "Private input/cache/output node bound"
                st=p.lstat(); key=(st.st_dev,st.st_ino)
                if key not in seen:
                    total+=st.st_blocks*512; seen.add(key)
    return total

def observe_budget(label, force=False):
    global budget_last
    at=time.monotonic()
    if not force and at-budget_last<0.5: return
    budget_last=at
    disk=allocated_owned_bytes()
    self_peak=int(resource.getrusage(resource.RUSAGE_SELF).ru_maxrss)
    child_peak=int(resource.getrusage(resource.RUSAGE_CHILDREN).ru_maxrss)
    observed=self_peak+child_peak
    budget_highwater["allocatedGrowthBytes"]=max(budget_highwater["allocatedGrowthBytes"],max(0,disk-initial_allocated))
    budget_highwater["selfMaxRSSBytes"]=max(budget_highwater["selfMaxRSSBytes"],self_peak)
    budget_highwater["childMaxRSSBytes"]=max(budget_highwater["childMaxRSSBytes"],child_peak)
    budget_highwater["conservativeHighWaterSumBytes"]=max(budget_highwater["conservativeHighWaterSumBytes"],observed)
    r["budgetObservations"]={**budget_highwater,"latestLabel":label,"currentAllocatedBytes":disk,
        "initialAllocatedBytes":initial_allocated,"announcedNativeDiskBytes":OWN_DISK,
        "announcedNativeMemoryBytes":OWN_MEMORY,"announcedSourceDiskBytes":SOURCE_DISK,
        "announcedSourceMemoryBytes":SOURCE_MEMORY,
        "caveat":"Kernel self and reaped-child high-water observations; not sampled simultaneous physical peak. Outer retains its own source allowance."}
    assert max(0,disk-initial_allocated)<=OWN_DISK+SOURCE_DISK, "Private phase disk increment exceeded allocation"
    assert observed<=OWN_MEMORY+SOURCE_MEMORY-32*MIB, "Observed kernel high-water sum exceeded bounded allocation"

def load_accounting():
    source=exact_input("canonical-phase-accounting-r2.py","77ffe2813a58313da5620b0a7681f3547275751c8256cd0a97235bc240a3c5d6")
    namespace={"__file__":str(control/"inputs/canonical-phase-accounting-r2.py")}
    exec(compile(source,namespace["__file__"],"exec"),namespace)
    for name,expected in namespace["PROOF_FILES"].items():
        exact_input("canonical-phase-proof-inputs/"+name,expected)
    r["canonicalAccountingProofs"]=namespace["validate_proofs"](control/"inputs/canonical-phase-proof-inputs")
    return namespace

def capacity(label):
    live=[]; terminal=[]
    disk_keys=["estimate_incremental_bytes","diskBudgetBytes","incremental_bytes",
               "estimatedIncrementalBytes","estimated_incremental_bytes"]
    memory_keys=["estimate_memory_bytes","estimate_incremental_memory_bytes","memoryBudgetBytes",
                 "memory_bytes","ram_bytes","estimatedMemoryBytes","estimated_memory_bytes"]
    for path in sorted((LEDGER/"leases").glob("*.json")):
        if path==leasepath: continue
        raw=regular(path,owner=None); value=json.loads(raw); assert isinstance(value,dict)
        identity={"path":str(path),"sha256":hashlib.sha256(raw).hexdigest()}
        classification=accounting["classify_resource_phase"](value,path,identity["sha256"])
        if classification["terminal"]:
            terminal.append({**identity,"classification":classification,"record":value}); continue
        disk=amount(value,disk_keys); memory=amount(value,memory_keys)
        device_only=(value.get("schema")=="cherri-app109-owned-device-reservation/1"
            and value.get("exclusiveDeviceScope") is True
            and value.get("uuid")=="FA7778D8-CC73-45AA-9385-C31E2073E312"
            and value.get("runtime")=="com.apple.CoreSimulator.SimRuntime.iOS-27-2"
            and value.get("workspace")=="/Users/m1/builds/cherri-complete202-final-20261202-01/source")
        live.append({**identity,"classification":classification,"record":value,"disk":disk,"memory":memory,
            "deviceOnly":device_only,"unknownDisk":disk is None,"unknownMemory":memory is None,
            "ownerAndDeviceObligationsReleased":False})
        workspace=str(value.get("workspace",""))
        assert not (workspace==str(WORK) or workspace.startswith(str(WORK)+"/")), "Existing private workspace phase remains held"
    disks=sum(x["disk"] or 0 for x in live); memories=sum(x["memory"] or 0 for x in live); peers=[]
    for peer in spec["peers"]:
        matches=[x for x in live if x["record"].get("agent_id")==peer["agent_id"]
                 and x["record"].get("conversation_id")==peer["conversation_id"]]
        d=max(0,peer["diskBytes"]-sum(x["disk"] or 0 for x in matches))
        m=max(0,peer["memoryBytes"]-sum(x["memory"] or 0 for x in matches))
        disks+=d; memories+=m
        peers.append({**peer,"additionalDisk":d,"additionalMemory":m,
                      "matchedRecords":[x["path"] for x in matches]})
    own_matches=[x for x in live if x["record"].get("agent_id")==AGENT
                 and x["record"].get("conversation_id")==CONVERSATION]
    own_source_disk=max(0,SOURCE_DISK-sum(x["disk"] or 0 for x in own_matches))
    own_source_memory=max(0,SOURCE_MEMORY-sum(x["memory"] or 0 for x in own_matches))
    pressure=run(["/usr/bin/memory_pressure","-Q"])
    match=re.search(r"System-wide memory free percentage:\s*(\d+(?:\.\d+)?)%",pressure); assert match
    physical=int(run(["/usr/sbin/sysctl","-n","hw.memsize"]))
    available=int(physical*float(match.group(1))/100)
    observation={"at":now(),"liveAllocations":live,"terminalFinitePhases":terminal,"peers":peers,
        "freeDisk":shutil.disk_usage("/System/Volumes/Data").free,
        "availableMemoryEstimate":available,"memoryPressure":pressure,"physicalMemory":physical,
        "requiredDisk":OWN_DISK+4*GIB+disks+own_source_disk,
        "requiredMemory":OWN_MEMORY+2*GIB+memories+own_source_memory,
        "ownNativeDisk":OWN_DISK,"ownNativeMemory":OWN_MEMORY,
        "ownSourceAdditionalDisk":own_source_disk,"ownSourceAdditionalMemory":own_source_memory,
        "sharedOSDisk":4*GIB,"dynamicOSMemory":2*GIB,"processCountsAreDiagnosticOnly":True,
        "unknownMemory":"Retained explicitly; measured availability and all positive explicit forecasts apply.",
        "ownershipAndDeviceObligationsReleased":False}
    r[label]=observation; save()
    assert all(x["disk"] is not None or x["deviceOnly"] for x in live), "NO_DISPATCH: unresolved live allocation disk"
    assert observation["freeDisk"]>observation["requiredDisk"], "NO_DISPATCH: actual package disk does not fit"
    assert available>observation["requiredMemory"], "NO_DISPATCH: actual package memory does not fit"

def policy_inputs():
    r["policyInputs"]={}
    for path,expected,required in [
        (P("/Users/m1/AGENTS.md"),"5732d515f02686712a71ddbfaa35e619817971a40abb2a84f861bd41c6293cdc",True),
        (P("/Users/m1/builds/AGENTS.md"),"a77f838d3190af534973dfa965364396a69201f73ac415b1579b0269fa360c76",False)]:
        try: raw=regular(path)
        except FileNotFoundError as error:
            assert not required
            r["policyInputs"][str(path)]={"present":False,"error":repr(error)}; continue
        assert hashlib.sha256(raw).hexdigest()==expected
        assert b"mac-process-admission-policy-20261202" in raw
        r["policyInputs"][str(path)]={"present":True,"sha256":expected}
    assert sha("/Users/m1/.local/share/mac-storage/mac_storage.py")=="612cb6b337fb1d7dca01f2d9bf361cc7d6462c6297431c2717528918a20bc2b9"

def policy_and_toolchain():
    r["xcodeVersion"]=run([str(DEV/"usr/bin/xcodebuild"),"-version"])
    assert r["xcodeVersion"]=="Xcode 27.0\nBuild version 27A266a"
    r["swiftVersion"]=run(["/usr/bin/xcrun","swift","--version"])
    assert r["swiftVersion"].startswith("Apple Swift version 6.4")
    r["osVersion"]=run(["/usr/bin/sw_vers"])
    r["sdkPath"]=run(["/usr/bin/xcrun","--sdk","macosx","--show-sdk-path"])
    assert r["sdkPath"].startswith(str(DEV)+"/") and r["sdkPath"].endswith("/MacOSX27.0.sdk")
    assert os.uname().machine=="arm64"
    test_help=run(["/usr/bin/xcrun","swift","test","--help"])
    package_help=run(["/usr/bin/xcrun","swift","package","--help"])
    for option in ["--package-path","--scratch-path","--cache-path","--config-path","--security-path"]:
        assert option in test_help and option in package_help, "Installed original SwiftPM route lacks "+option
    for option in ["--skip-update","--force-resolved-versions","--filter","--jobs","--triple"]:
        assert option in test_help, "Installed original SwiftPM native route lacks "+option
    r["installedHelpSHA256"]={"test":hashlib.sha256(test_help.encode()).hexdigest(),
                              "package":hashlib.sha256(package_help.encode()).hexdigest()}
    save()



def package_rows():
    manifest=json.loads(exact_input("whole-original-package.json","40a7511763bd571023532eb65db8f84483290818ce1c2ba4c2a1e5961dca3255"))
    assert manifest["wholePackageFilesPerCohort"]==15 and manifest["uniqueBlobs"]==16
    assert manifest["baseline"]=="808c5075ab260a57844ba2c5127c7e1299ec9ffe"
    assert manifest["candidate"]=="9814137d01da38b46b20e7fe2f5425186a6a3105"
    assert manifest["adaptations"]==[]
    selected={}
    for item in manifest["files"]:
        relative=P(item["path"]).relative_to("Modules/AsyncTools").as_posix()
        if relative=="Sources/AsyncTools/TaskStream.swift" and item["sourceRef"]!=manifest["baseline"]:
            continue
        assert relative not in selected and ".." not in P(relative).parts
        assert item["type"]=="blob" and item["mode"]=="100644"
        raw=exact_input("original-blobs/"+item["sha"],item["sha256"])
        assert len(raw)==item["bytes"] and hashlib.sha1(b"blob "+str(len(raw)).encode()+b"\0"+raw).hexdigest()==item["sha"]
        selected[relative]={**item,"relative":relative}
    assert len(selected)==15 and sum(x["bytes"] for x in selected.values())==54669
    assert selected["Sources/AsyncTools/TaskStream.swift"]["sha"]=="7d1de13ee796ccb727e08e473df02223da3387a9"
    assert selected["Tests/AsyncToolsTests/TaskStreamCompletionTests.swift"]["sha"]=="d0795f9a938054f643db83d7fdc065bde28a0088"
    return selected

def source_snapshot():
    expected=set(inputs)
    directories=set()
    for name in expected:
        parent=P(name).parent
        while str(parent)!=".":
            directories.add(parent.as_posix()); parent=parent.parent
    actual={}
    for prefix in ["Sources","Tests"]:
        for directory,ds,fs in os.walk(package/prefix,followlinks=False):
            for p in [P(directory),*[P(directory)/n for n in fs],
                      *[P(directory)/n for n in ds if (P(directory)/n).is_symlink()]]:
                name=p.relative_to(package).as_posix(); st=p.lstat()
                assert st.st_uid==501 and not p.is_symlink() and p.resolve()==p
                if name in directories:
                    assert stat.S_ISDIR(st.st_mode); actual[name]={"type":"directory"}
                else:
                    assert name in inputs and stat.S_ISREG(st.st_mode)
                    raw=regular(p); item=inputs[name]
                    assert len(raw)==item["bytes"] and hashlib.sha256(raw).hexdigest()==item["sha256"]
                    assert hashlib.sha1(b"blob "+str(len(raw)).encode()+b"\0"+raw).hexdigest()==item["sha"]
                    assert stat.S_IMODE(st.st_mode)==0o644
                    actual[name]={"type":"file","bytes":len(raw),"sha256":item["sha256"],"gitBlob":item["sha"],"mode":"100644"}
    raw=regular(package/"Package.swift")
    item=inputs["Package.swift"]
    assert hashlib.sha256(raw).hexdigest()==item["sha256"] and len(raw)==item["bytes"]
    assert stat.S_IMODE((package/"Package.swift").lstat().st_mode)==0o644
    actual["Package.swift"]={"type":"file","bytes":len(raw),"sha256":item["sha256"],"gitBlob":item["sha"],"mode":"100644"}
    assert set(actual)==expected|directories
    lock=regular(package/"Package.resolved")
    assert lock==exact_input("original-Package.resolved","8f47affd0c0481dd482300ccb21a63430b804601556215eab1ef22d8b2d2e5ba")
    assert not os.path.lexists(package/".build"), "Unexpected package-local scratch path"
    for p in package.iterdir():
        assert p.name in {"Sources","Tests","Package.swift","Package.resolved",".swiftpm"}, "Unexpected package root input"
        if p.name==".swiftpm":
            assert p.is_dir() and not p.is_symlink() and p.resolve()==p
            for entry in p.rglob("*"):
                assert not entry.is_symlink(), "Unexpected SwiftPM support symlink"
                assert entry.name!="mirrors.json", "No local dependency redirection"
    return {"source":spec["source"],"files":actual,"fileCount":len(expected),
            "sourceBytes":sum(x["bytes"] for x in inputs.values()),
            "resolvedSHA256":hashlib.sha256(lock).hexdigest(),"adaptations":[]}

def materialize_package():
    assert not os.path.lexists(WORK), "Cold baseline workspace must be exclusive and new"
    WORK.mkdir(mode=0o700)
    put(WORK/".task-stream-owner.json",{"schema":"pinkha.task-stream-workspace/1","agent_id":AGENT,
        "conversation_id":CONVERSATION,"createdAt":now(),"source":spec["source"],
        "attempt":spec["attempt"],"cacheReuseSafe":False})
    package.mkdir(parents=True,mode=0o700)
    for name,item in sorted(inputs.items()):
        path=package/name; path.parent.mkdir(parents=True,exist_ok=True)
        raw=exact_input("original-blobs/"+item["sha"],item["sha256"])
        with path.open("xb") as handle: handle.write(raw)
        path.chmod(0o644)
    with (package/"Package.resolved").open("xb") as handle:
        handle.write(exact_input("original-Package.resolved","8f47affd0c0481dd482300ccb21a63430b804601556215eab1ef22d8b2d2e5ba"))
    (package/"Package.resolved").chmod(0o644)
    for name in ["scratch","repositories","configuration","security","clang-modules","swift-modules","tmp"]:
        (WORK/"cache"/name).mkdir(parents=True,mode=0o700)
    env.update(CLANG_MODULE_CACHE_PATH=str(WORK/"cache/clang-modules"),
               SWIFTPM_MODULECACHE_OVERRIDE=str(WORK/"cache/swift-modules"),
               TMPDIR=str(WORK/"cache/tmp"),TERM="dumb",NO_COLOR="1",CLICOLOR="0")
    assert "SWIFTCI_USE_LOCAL_DEPS" not in os.environ, "Original dependencies must remain remote revision pins"
    for key in ["GIT_CONFIG_COUNT","GIT_CONFIG_PARAMETERS","GIT_DIR","GIT_WORK_TREE",
                "GIT_INDEX_FILE","GIT_OBJECT_DIRECTORY","GIT_ALTERNATE_OBJECT_DIRECTORIES",
                "SWIFTPM_MIRROR_CONFIG","SWIFTPM_CUSTOM_BIN_DIR","TOOLCHAINS","SDKROOT"]:
        env.pop(key,None)
    env.update(GIT_CONFIG_SYSTEM="/dev/null",GIT_CONFIG_GLOBAL="/dev/null",
               GIT_TERMINAL_PROMPT="0",GIT_ALLOW_PROTOCOL="https",
               GIT_NO_LAZY_FETCH="1",GIT_OPTIONAL_LOCKS="0")
    r["sourceBefore"]=source_snapshot(); put(phase/"source-before.json",r["sourceBefore"])
    r["packageSupportBefore"]=tree(package/".swiftpm")
    save()

def swiftpm_arguments():
    return ["--package-path",str(package),"--scratch-path",str(WORK/"cache/scratch"),
            "--cache-path",str(WORK/"cache/repositories"),
            "--config-path",str(WORK/"cache/configuration"),
            "--security-path",str(WORK/"cache/security")]

def dependency_snapshot(label):
    previous=json.loads(exact_input("original-dependency-manifest.json","a923380033cf801c9b66fecab0c4f13e1ee34e22f432d0430c01bf7c8736da40"))
    original_lock=json.loads(exact_input("original-Package.resolved","8f47affd0c0481dd482300ccb21a63430b804601556215eab1ef22d8b2d2e5ba"))
    pins={pin["identity"]:pin for pin in original_lock["pins"]}
    assert len(pins)==len(original_lock["pins"]) and set(pins)==set(previous)
    cache_names={"swift-async-algorithms":"swift-async-algorithms-c3a8d752",
                 "swift-collections":"swift-collections-9a58d5cf"}
    assert set(cache_names)==set(previous)
    for name,pin in pins.items():
        assert pin["kind"]=="remoteSourceControl" and pin["state"]["revision"]==previous[name]["head"]
    owner=json.loads(regular(WORK/".task-stream-owner.json"))
    assert owner["agent_id"]==AGENT and owner["conversation_id"]==CONVERSATION
    assert owner["attempt"]==spec["attempt"] and owner["source"]==spec["source"]
    assert owner["cacheReuseSafe"] is False
    checkout_root=WORK/"cache/scratch/checkouts"
    assert checkout_root.is_dir() and not checkout_root.is_symlink()
    assert {p.name for p in checkout_root.iterdir()}==set(previous)
    result={}
    for name,original in sorted(previous.items()):
        root=checkout_root/name
        assert root.is_dir() and not root.is_symlink() and root.resolve()==root
        assert (root/".git").is_dir() and not (root/".git").is_symlink()
        git=["/usr/bin/env","GIT_ALLOW_PROTOCOL=","GIT_NO_LAZY_FETCH=1","/usr/bin/git","-c","protocol.allow=never","-c","core.fsmonitor=false","-c","gc.auto=0","-C",str(root)]
        alternate=root/".git/objects/info/alternates"
        private_objects=None
        if os.path.lexists(alternate):
            # SwiftPM's original local clone borrows this dependency's objects
            # from its own scratch mirror. No foreign or recursive alternate.
            repository=WORK/"cache/scratch/repositories"/cache_names[name]
            cached_repository=WORK/"cache/repositories/repositories"/cache_names[name]
            objects=repository/"objects"
            directories={}
            for path in [WORK,WORK/"cache",WORK/"cache/scratch",checkout_root,root,
                         root/".git",root/".git/objects",root/".git/objects/info",
                         WORK/"cache/scratch/repositories",repository,objects,
                         objects/"info",objects/"pack",WORK/"cache/repositories",
                         WORK/"cache/repositories/repositories",cached_repository,
                         cached_repository/"objects",cached_repository/"objects/info",
                         cached_repository/"objects/pack"]:
                st=path.lstat()
                assert stat.S_ISDIR(st.st_mode) and not path.is_symlink() and path.resolve()==path
                assert st.st_uid==501 and stat.S_IMODE(st.st_mode)&0o500==0o500
                assert not stat.S_IMODE(st.st_mode)&0o7022
                directories[str(path)]={"type":"directory","mode":stat.S_IMODE(st.st_mode),
                    "uid":st.st_uid,"gid":st.st_gid,"canonical":str(path.resolve())}
                assert stable_identity(path.lstat())==stable_identity(st)
            assert not os.path.lexists(root/".git/commondir")
            assert not os.path.lexists(objects/"info/alternates")
            assert not os.path.lexists(cached_repository/"objects/info/alternates")
            bindings={}
            for role,path in [("alternate",alternate),("checkoutConfig",root/".git/config"),
                              ("bareConfig",repository/"config"),("cacheConfig",cached_repository/"config")]:
                st=path.lstat(); raw=regular(path,64*1024)
                assert path.resolve()==path and stable_identity(path.lstat())==stable_identity(st)
                assert stat.S_IMODE(st.st_mode)&0o400 and not stat.S_IMODE(st.st_mode)&0o7022
                if role=="alternate":
                    assert raw==(str(objects)+"\n").encode("utf-8"), "Only the exact own single objects target"
                bindings[role]={"path":str(path),"bytes":len(raw),"sha256":hashlib.sha256(raw).hexdigest(),
                    "mode":stat.S_IMODE(st.st_mode),"uid":st.st_uid,"gid":st.st_gid,
                    "mtime_ns":st.st_mtime_ns}
            checkout_origin=run(git+["config","--local","--get-all","remote.origin.url"])
            assert checkout_origin==str(repository)
            assert run(git+["rev-parse","--is-bare-repository"])=="false"
            repositories={}
            for role,path in [("scratch",repository),("cache",cached_repository)]:
                bare_git=git[:-1]+[str(path)]
                assert run(bare_git+["rev-parse","--is-bare-repository"])=="true"
                origin=run(bare_git+["config","--local","--get-all","remote.origin.url"])
                assert origin==pins[name]["location"]
                pinned_tree=run(bare_git+["rev-parse",original["head"]+"^{tree}"])
                assert pinned_tree==original["tree"]
                repositories[role]={"path":str(path),"origin":origin,"bare":True,
                                    "pinnedRevision":original["head"],"pinnedTree":pinned_tree}
            private_objects={"alternateLiteral":str(objects)+"\n","canonicalObjects":str(objects.resolve()),
                "checkoutOrigin":checkout_origin,"directories":directories,"bindings":bindings,
                "repositories":repositories,"nestedAlternatesAbsent":True,
                "workspaceOwnerBound":True,"gitReadNetworkDenied":True}
        head=run(git+["rev-parse","HEAD"]); tree_id=run(git+["rev-parse","HEAD^{tree}"])
        status=run(git+["status","--porcelain=v1","--untracked-files=all"])
        assert head==original["head"] and tree_id==original["tree"] and status==""
        row,out,err=command(label+"-"+name+"-git-tree",git+["ls-tree","-rz","--full-tree","HEAD"],30)
        assert row["exit"]==0
        tracked={}
        for line in out.read_bytes().split(b"\0"):
            if not line: continue
            descriptor,path_bytes=line.split(b"\t",1)
            mode,kind,blob=descriptor.decode("ascii").split(" ")
            path=path_bytes.decode("utf-8")
            assert path not in tracked and not path.startswith("/") and ".." not in P(path).parts
            assert kind=="blob" and mode in ("100644","100755","120000"), "Unreviewed dependency node type"
            tracked[path]={"mode":mode,"gitBlob":blob}
        actual=tree(root,exclude_git=True)
        files={n:v for n,v in actual.items() if v["type"]!="directory"}
        assert set(files)==set(tracked)==set(original["files"])
        rows={}
        for relative,binding in tracked.items():
            p=root/relative; current=files[relative]
            if binding["mode"]=="120000":
                assert current["type"]=="symlink"
                target=os.readlink(p).encode("utf-8")
                blob_hash=hashlib.sha1(b"blob "+str(len(target)).encode()+b"\0"+target).hexdigest()
                assert p.resolve().is_relative_to(root) and p.resolve().is_file()
                historical_sha=sha(p)
            else:
                assert current["type"]=="file" and not p.is_symlink()
                expected_executable=binding["mode"]=="100755"
                assert bool(current["mode"] & 0o111)==expected_executable
                assert current["mode"] & 0o400 and not current["mode"] & 0o7000
                # SwiftPM may make original Git files read-only (0444/0555).
                # Preserve the observed POSIX mode in the full before/after witness;
                # no checkout mode is normalized or changed.
                h=hashlib.sha1(b"blob "+str(current["size"]).encode()+b"\0")
                with p.open("rb") as handle:
                    for data in iter(lambda:handle.read(MIB),b""): remaining(); h.update(data)
                blob_hash=h.hexdigest(); historical_sha=current["sha256"]
            assert blob_hash==binding["gitBlob"]
            assert historical_sha==original["files"][relative]
            rows[relative]={**binding,**current,"historicalResolvedContentSHA256":historical_sha}
        result[name]={"head":head,"tree":tree_id,"status":status,"files":rows,
                      "fileCount":len(rows),"gitReadNetworkDenied":True,
                      "privateObjectsProvenance":private_objects}
    assert sum(x["fileCount"] for x in result.values())==1067
    put(phase/(label+"-dependencies.json"),result)
    return result

def actual_cases(outpath,errpath,native_exit):
    data=outpath.read_bytes()+b"\n"+errpath.read_bytes()
    assert len(data)<=8*MIB
    text=data.decode("utf-8","replace")
    text=re.sub(r"\x1b\[[0-9;]*m","",text)
    fixture=regular(package/"Tests/AsyncToolsTests/TaskStreamCompletionTests.swift").decode()
    names=re.findall(r"@Test(?: @MainActor)?\s+func ([A-Za-z0-9_]+)\(",fixture)
    assert len(names)==len(set(names))==13
    result={name:{"started":0,"passed":0,"failed":0,"events":[]} for name in names}
    unexpected=[]
    for line in text.splitlines():
        match=re.search(r"\bTest ([A-Za-z0-9_]+)\(\) (started|passed after|failed after)",line)
        if not match: continue
        name,kind=match.groups()
        if name not in result:
            unexpected.append(line); continue
        key="started" if kind=="started" else ("passed" if kind=="passed after" else "failed")
        result[name][key]+=1; result[name]["events"].append(line)
    terminal=sum(1 for row in result.values() if row["passed"]+row["failed"]==1)
    complete=(not unexpected and all(row["started"]==1 and row["passed"]+row["failed"]==1 for row in result.values()))
    passed=sum(1 for row in result.values() if row["passed"]==1 and row["failed"]==0)
    failed=sum(1 for row in result.values() if row["failed"]==1 and row["passed"]==0)
    summaries=[line for line in text.splitlines() if re.search(r"Test run with \d+ tests? (passed|failed)",line)]
    exact_summary=any(re.search(r"Test run with 13 tests (passed|failed)",line) for line in summaries)
    observation={"expected":names,"methods":result,"unexpectedMethodEvents":unexpected,"summaries":summaries,
        "rawNativeExit":native_exit,"started":sum(1 for row in result.values() if row["started"]>0),
        "terminal":terminal,"passed":passed,"failed":failed,
        "complete13":complete and exact_summary,
        "nativeAcceptance":native_exit==0 and complete and exact_summary and passed==13 and failed==0,
        "hiddenProducerTaskValueJoined":False,"wholeAppAcceptance":False}
    put(phase/"actual-cases.json",observation)
    r["actualCases"]=observation; r["tests_run"]=observation["started"]
    r["nativeAcceptance"]=observation["nativeAcceptance"]
    save()
    return observation

def normalized_content(snapshot):
    return {name:{key:value for key,value in row.items() if key not in ("mtime_ns","gid")}
            for name,row in snapshot.items()}

def seal_complete_phase():
    assert all(current_child_closure(label,p).get("historicallyClosed",False) for label,p in children)
    payloads={"original-package":package,"original-scratch":WORK/"cache/scratch",
              "original-repository-cache":WORK/"cache/repositories",
              "original-config":WORK/"cache/configuration","original-security":WORK/"cache/security",
              "original-clang-modules":WORK/"cache/clang-modules","original-swift-modules":WORK/"cache/swift-modules",
              "original-temp":WORK/"cache/tmp"}
    manifests={prefix:tree(path) for prefix,path in payloads.items() if os.path.lexists(path)}
    # Immutable source controls and all original metadata/log files are also retained.
    controls={name:tree(control/"inputs") for name in ["frozen-controls"]}
    manifests.update(controls); payloads["frozen-controls"]=control/"inputs"
    # SwiftPM help/resolve can create a real .build subtree beside the raw logs.
    # Retain every actual node, including unfinished .next files; exclude only this
    # sealer's four mutable top-level outputs from its immutable input manifest.
    evidence={name:row for name,row in tree(phase).items()
              if name not in ("receipt.json","complete-manifest.json","complete-phase.tar.gz","seal-readback.json")}
    manifests["raw-evidence"]=evidence; payloads["raw-evidence"]=phase
    member_count=sum(len(x) for x in manifests.values())
    assert member_count<=150000
    manifest={"schema":"pinkha.task-stream-complete-native-custody/1","attempt":spec["attempt"],
        "source":spec["source"],"controllerSHA256":r["controllerSHA256"],"specSHA256":r["specSHA256"],
        "trees":manifests,"members":member_count,"actualCases":r.get("actualCases"),
        "nativeExit":r.get("nativeExit"),"includesWholeActualScratch":True,
        "mutableReceiptOutsidePacket":True}
    put(phase/"complete-manifest.json",manifest)
    archive=phase/"complete-phase.tar.gz"
    with tarfile.open(archive,"x:gz",format=tarfile.PAX_FORMAT,compresslevel=3) as tf:
        for prefix,rows in manifests.items():
            for name,row in sorted(rows.items()):
                remaining(); observe_budget("archive-write")
                path=payloads[prefix] if name=="." else payloads[prefix]/name
                info=tarfile.TarInfo(prefix if name=="." else prefix+"/"+name)
                info.mode=row["mode"]; info.uid=row["uid"]; info.gid=row["gid"]
                info.mtime=row["mtime_ns"]//1000000000
                info.pax_headers={"mtime":str(row["mtime_ns"]//1000000000)+"."+str(row["mtime_ns"]%1000000000).zfill(9)}
                if row["type"]=="directory":
                    info.type=tarfile.DIRTYPE; tf.addfile(info)
                elif row["type"]=="symlink":
                    info.type=tarfile.SYMTYPE; info.linkname=row["target"]; tf.addfile(info)
                else:
                    info.type=tarfile.REGTYPE; info.size=row["size"]
                    with path.open("rb") as handle: tf.addfile(info,handle)
    expected={}
    for prefix,rows in manifests.items():
        for name,row in rows.items():
            expected[prefix if name=="." else prefix+"/"+name]=row
    seen=set(); total=0
    with tarfile.open(archive,"r|gz") as tf:
        for member in tf:
            remaining(); observe_budget("archive-readback")
            assert member.name in expected and member.name not in seen
            seen.add(member.name); row=expected[member.name]
            assert member.mode==row["mode"] and member.uid==row["uid"] and member.gid==row["gid"]
            mtime=member.pax_headers.get("mtime")
            assert mtime==str(row["mtime_ns"]//1000000000)+"."+str(row["mtime_ns"]%1000000000).zfill(9)
            if row["type"]=="directory": assert member.isdir()
            elif row["type"]=="symlink": assert member.issym() and member.linkname==row["target"]
            else:
                assert member.isfile() and member.size==row["size"]
                h=hashlib.sha256(); count=0
                with tf.extractfile(member) as handle:
                    for data in iter(lambda:handle.read(MIB),b""):
                        remaining(); h.update(data); count+=len(data)
                assert count==row["size"] and h.hexdigest()==row["sha256"]; total+=count
    assert seen==set(expected)
    for prefix in manifests:
        if prefix=="raw-evidence": continue
        assert tree(payloads[prefix])==manifests[prefix], "Complete native tree changed after archive readback"
    raw_after={name:row for name,row in tree(phase).items()
               if name not in ("receipt.json","complete-manifest.json","complete-phase.tar.gz","seal-readback.json")}
    assert set(raw_after)==set(evidence), "Complete raw evidence membership changed"
    for name,row in evidence.items():
        if name==".":
            # Only this sealer's excluded own outputs change the root mtime.
            assert {k:v for k,v in raw_after[name].items() if k!="mtime_ns"}=={k:v for k,v in row.items() if k!="mtime_ns"}
        else:
            assert raw_after[name]==row, "Original raw evidence changed after archive readback"
    result={"archive":str(archive),"bytes":archive.stat().st_size,"sha256":sha(archive),
            "manifest":str(phase/"complete-manifest.json"),"manifestSHA256":sha(phase/"complete-manifest.json"),
            "members":len(seen),"fileBytes":total,"allMembersReadBack":True,
            "liveTreesStable":True,"allOwnedCommandGroupsClosed":True}
    put(phase/"seal-readback.json",result)
    r["completeCustody"]=result; save()
    return result



def protected_resolve_failure_snapshot():
    """Preserve the accepted O6 failed workspace/cache and complete custody."""
    disposition=json.loads(exact_input("prior-resolved-failure/root-disposition.json",
        "21159fbce31b8b88dd68663bf5a549633618f4b685d4fb73b6b776812961e1a4"))
    assert disposition["status"]=="FAILED_BEFORE_TESTS_COMPLETE_CUSTODY_CLOSED_MANUAL_NATIVE_ALLOCATION_RELEASED"
    assert disposition["attempt"]=="baseline-r3-20261207-0810"
    assert disposition["source"]=="808c5075ab260a57844ba2c5127c7e1299ec9ffe"
    assert disposition["actual"]["resolveExit"]==0 and disposition["actual"]["testsRun"]==0
    assert disposition["actual"]["methodsNotRun"]==13 and disposition["actual"]["cacheReuseSafe"] is False
    assert disposition["scope"]["failedWorkspaceImmutable"] is True
    assert disposition["scope"]["nextNativeInvocationAuthorized"] is False
    old_work=P("/Users/m1/builds/pinkha-next-task-stream-completion-r3-255b921a")
    old_control=P("/Users/m1/builds/pinkha-next-task-stream-controls-255b921a/native-r3")
    old_phase=old_control/"evidence/baseline-r3-20261207-0810"
    assert old_work!=WORK and old_control!=control and old_phase!=phase
    manifest_raw=regular(old_phase/"complete-manifest.json")
    assert hashlib.sha256(manifest_raw).hexdigest()=="4ca788cc39197b6a0b6bb75f84015b76a0800dc3f23529731ae8ea054f58194e"
    manifest=json.loads(manifest_raw)
    assert manifest["schema"]=="pinkha.task-stream-complete-native-custody/1"
    assert manifest["attempt"]==disposition["attempt"] and manifest["source"]==disposition["source"]
    assert manifest["controllerSHA256"]=="17fc9241f0adbf86b3f39bd65f3db23abd9a5819c20ea63ebcd8c9dd98f49e40"
    assert manifest["specSHA256"]=="b212961e0c51de56623af7d18c08f875be971d332d3679aac8c1406fb9075867"
    assert manifest["members"]==1572 and sum(len(x) for x in manifest["trees"].values())==1572
    assert manifest["actualCases"] is None and manifest["nativeExit"] is None
    payloads={"original-package":old_work/"source/Modules/AsyncTools",
              "original-scratch":old_work/"cache/scratch",
              "original-repository-cache":old_work/"cache/repositories",
              "original-config":old_work/"cache/configuration",
              "original-security":old_work/"cache/security",
              "original-clang-modules":old_work/"cache/clang-modules",
              "original-swift-modules":old_work/"cache/swift-modules",
              "original-temp":old_work/"cache/tmp",
              "frozen-controls":old_control/"inputs","raw-evidence":old_phase}
    assert set(payloads)==set(manifest["trees"])
    observed={}
    exclusions={"receipt.json","complete-manifest.json","complete-phase.tar.gz","seal-readback.json"}
    expected_work={".",".task-stream-owner.json"}
    archived_work_members=set()
    for prefix,root in payloads.items():
        actual=tree(root)
        if prefix=="raw-evidence":
            assert exclusions<=set(actual)
            actual={name:row for name,row in actual.items() if name not in exclusions}
        expected=manifest["trees"][prefix]
        assert set(actual)==set(expected), "Accepted O6 member set changed: "+prefix
        for name,row in expected.items():
            if prefix=="raw-evidence" and name==".":
                # The completed sealer changed only its root mtime after taking
                # this original manifest. The observed value joins pre/post equality.
                assert {k:v for k,v in actual[name].items() if k!="mtime_ns"}=={
                       k:v for k,v in row.items() if k!="mtime_ns"}
            else:
                assert actual[name]==row, "Accepted O6 member changed: "+prefix+"/"+name
        observed[prefix]=actual
        if root.is_relative_to(old_work):
            for name in actual:
                relative=(root if name=="." else root/name).relative_to(old_work)
                expected_work.add(relative.as_posix());archived_work_members.add(relative.as_posix())
                while relative!=P("."):
                    relative=relative.parent;expected_work.add(relative.as_posix())
    whole_work=tree(old_work)
    assert set(whole_work)==expected_work, "No extra/missing node in the accepted failed WORK3"
    for name,row in whole_work.items():
        if name!=".task-stream-owner.json" and name not in archived_work_members:
            assert row["type"]=="directory", "Only original parent directories between archived roots"
    owner_raw=regular(old_work/".task-stream-owner.json")
    assert hashlib.sha256(owner_raw).hexdigest()=="11417a18a9c1686b71cc09ff10491040a1107ae1b1aafa9a7fc2c916afd1feaf"
    owner=json.loads(owner_raw)
    assert owner["agent_id"]=="agent-3f0aa566e5f5467cb3a39b8f30884658" and owner["conversation_id"]==CONVERSATION
    assert owner["attempt"]==disposition["attempt"] and owner["source"]==disposition["source"]
    assert owner["phaseFinished"] is True and owner["cacheReuseSafe"] is False
    bindings={
        old_phase/"receipt.json":(1191288,"b751e092e448996fe8a0e9c276a54f80c502c726c9d17e899c18c26b9b0bafa5"),
        old_phase/"seal-readback.json":(618,"cecd90c34a35a268a4a7adb9530c0385da08cc87b97e30cadef72f91ead30fce"),
        old_control/"baseline-r3-20261207-0810-supervisor.json":(3693,"a9efea09bc62006732d32b9b36b24606e0f99bdc7853206318d67a41f231f14d"),
        old_control/"run_original_task_stream_baseline.py":(64890,"17fc9241f0adbf86b3f39bd65f3db23abd9a5819c20ea63ebcd8c9dd98f49e40"),
        old_control/"native-spec.json":(12190,"b212961e0c51de56623af7d18c08f875be971d332d3679aac8c1406fb9075867"),
        old_control/"remote_supervisor.py":(19258,"e17c93bfdcc0dd9c02f009eea34e8bd58f4159cdb730aebbd850c5378d6b79e2"),
        old_control/"root-allocation.json":(983,"41a2993d80553e422c506834aeaeb2a0970b4ee3734bfee9498391559afa0fa2"),
        LEDGER/"leases/pinkha-next-task-stream-255b921a-baseline-r3-20261207-0810.json":(6925,"7390a50fce285a583d27cbff75e7e2370ca9c87eccba1578f767ccc5239ccf9d"),
        LEDGER/"leases/pinkha-next-task-stream-255b921a-baseline-r3-20261207-0810-supervisor.json":(1306,"cc2aad0ad491367466daf0ac54905e106d4d6580d2a9f3682227a3ab9d347f60"),
        LEDGER/"leases/pinkha-next-task-stream-255b921a-baseline-r1-20261207-0400-supervisor.json":(1294,"67fe599b92b09e7259857705b9709aa8dd90983d1f1388c51b41c04c05489002")}
    checked={}
    for path,(size,digest) in bindings.items():
        before=path.lstat();raw=regular(path)
        assert len(raw)==size and hashlib.sha256(raw).hexdigest()==digest
        assert path.resolve()==path and stable_identity(path.lstat())==stable_identity(before)
        checked[str(path)]={"bytes":size,"sha256":digest,"mode":stat.S_IMODE(before.st_mode),
                            "uid":before.st_uid,"gid":before.st_gid,"mtime_ns":before.st_mtime_ns}
    receipt=json.loads(regular(old_phase/"receipt.json"))
    assert receipt["resolveExit"]==0 and receipt["tests_run"]==0 and receipt["nativeDispatched"] is False
    assert receipt["custodyComplete"] is True and receipt["cacheReuseSafe"] is False
    for path in [LEDGER/"leases/pinkha-next-task-stream-255b921a-baseline-r3-20261207-0810.json",
                 LEDGER/"leases/pinkha-next-task-stream-255b921a-baseline-r3-20261207-0810-supervisor.json"]:
        assert json.loads(regular(path))["state"]=="finished"
    archive=old_phase/"complete-phase.tar.gz";before=archive.lstat()
    assert stat.S_ISREG(before.st_mode) and before.st_uid==501 and not archive.is_symlink()
    assert archive.resolve()==archive and before.st_size==57218805
    assert sha(archive)=="d272e3579af6956d736ca4594f043dfa77a7e9a6701c19cac43324f1535e0cc7"
    assert stable_identity(archive.lstat())==stable_identity(before)
    return {"rootDispositionSHA256":"21159fbce31b8b88dd68663bf5a549633618f4b685d4fb73b6b776812961e1a4",
            "manifestSHA256":hashlib.sha256(manifest_raw).hexdigest(),"archiveMembers":1572,
            "archiveSHA256":"d272e3579af6956d736ca4594f043dfa77a7e9a6701c19cac43324f1535e0cc7",
            "archiveMode":stat.S_IMODE(before.st_mode),"archiveUID":before.st_uid,"archiveGID":before.st_gid,
            "archiveMtimeNS":before.st_mtime_ns,"wholeFailedWorkspaceNodes":len(whole_work),
            "wholeFailedWorkspaceSHA256":hashlib.sha256(json.dumps(whole_work,sort_keys=True,separators=(",",":")).encode()).hexdigest(),
            "archivedTreesCurrentSHA256":hashlib.sha256(json.dumps(observed,sort_keys=True,separators=(",",":")).encode()).hexdigest(),
            "additionalExactBindings":checked,"ownerSHA256":hashlib.sha256(owner_raw).hexdigest(),
            "cacheReuseAuthorized":False,"oldProcessSignals":False,"metadataRestorationClaim":False}

def protected_failure_snapshot():
    """Read the accepted failed attempt without changing or reusing its paths."""
    disposition=json.loads(exact_input("prior-failure/root-disposition.json",
        "33e700f23c850b9d66c86d469613f84d7d83df1b94097ae8f20aa4a8a937d886"))
    proof=json.loads(exact_input("prior-failure/independent-proof.json",
        "b1c4065b0912f48de5fea8a739316ca8c16ab22f67dbdd58012b804b26c0fe3b"))
    manifest_raw=exact_input("prior-failure/complete-manifest.json",
        "9d4aecc838d6aaed04c119b0aacc9fa6fad35e550afbb1200af3531879f84cbc")
    manifest=json.loads(manifest_raw)
    assert disposition["status"]=="COMPLETE_ORIGINAL_FAILURE_CUSTODY_AND_INDEPENDENT_CLOSURE_VERIFIED"
    assert disposition["actualNativeResolverExit"]==1 and disposition["actualNativeTests"]==0
    assert disposition["oldRawPendingSupervisorLeaseUnmodified"] is True
    assert disposition["oldPendingLedgerRecordMustStillBeCountedConservativelyByFutureAdmission"] is True
    assert disposition["genericLeaseExceptionAuthorized"] is False
    assert proof["custodyPass"] is True and proof["nativeTests"]==0
    assert proof["originalRawPendingLeaseUnchanged"] is True
    assert disposition["completeReconciliationSHA256"]=="b1c4065b0912f48de5fea8a739316ca8c16ab22f67dbdd58012b804b26c0fe3b"
    assert manifest["schema"]=="pinkha.task-stream-original-failure-full-manifest/1"
    assert manifest["attempt"]=="baseline-r1-20261207-0400" and manifest["members"]==277
    assert manifest["noNativeReplay"] is True and len(manifest["rows"])==277
    old_control=P("/Users/m1/builds/pinkha-next-task-stream-controls-255b921a/native-r1")
    old_work=P("/Users/m1/builds/pinkha-next-task-stream-completion-255b921a")
    old_custody=P("/Users/m1/builds/pinkha-next-task-stream-failure-custody-255b921a/baseline-r1-resolve-failure")
    assert old_work!=WORK and old_control!=control
    roots={"original-controls":old_control,"original-workspace":old_work,
           "previous-failed-custody":old_custody}
    single={
        "original-leases/inner.json":
            LEDGER/"leases/pinkha-next-task-stream-255b921a-baseline-r1-20261207-0400.json",
        "original-leases/supervisor.json":
            LEDGER/"leases/pinkha-next-task-stream-255b921a-baseline-r1-20261207-0400-supervisor.json",
        "original-locks/pinkha-task-stream-255b921a-workspace.lock":
            LEDGER/"locks/pinkha-task-stream-255b921a-workspace.lock",
        "original-locks/pinkha-task-stream-255b921a-private-cache.lock":
            LEDGER/"locks/pinkha-task-stream-255b921a-private-cache.lock",
        "original-locks/pinkha-task-stream-255b921a-native.lock":
            LEDGER/"locks/pinkha-task-stream-255b921a-native.lock",
        "previous-failed-custody-lease.json":
            LEDGER/"leases/pinkha-next-task-stream-255b921a-baseline-r1-failure-custody.json"}
    paths=dict(single)
    for prefix,root in roots.items():
        assert root.is_dir() and not root.is_symlink() and root.resolve()==root
        for directory,dirs,files in os.walk(root,followlinks=False):
            remaining();dirs.sort();files.sort()
            nodes=[P(directory),*[P(directory)/name for name in files],
                   *[P(directory)/name for name in dirs if (P(directory)/name).is_symlink()]]
            for path in nodes:
                name=path.relative_to(root).as_posix()
                key=prefix if name=="." else prefix+"/"+name
                assert key not in paths and len(paths)<278
                paths[key]=path
    assert set(paths)==set(manifest["rows"]), "Original failure tree membership changed"
    checked={}
    for name,path in sorted(paths.items()):
        remaining();before=path.lstat();expected=manifest["rows"][name]
        assert path.resolve()==path and not path.is_symlink()
        actual={"dev":before.st_dev,"ino":before.st_ino,"mode":stat.S_IMODE(before.st_mode),
                "uid":before.st_uid,"gid":before.st_gid,"nlink":before.st_nlink,
                "mtime_ns":before.st_mtime_ns,"ctime_ns":before.st_ctime_ns,
                "birthtime":getattr(before,"st_birthtime",None),"flags":getattr(before,"st_flags",None)}
        assert before.st_uid==501
        if stat.S_ISREG(before.st_mode):
            actual.update(type="file",size=before.st_size,sha256=sha(path))
        else:
            assert stat.S_ISDIR(before.st_mode)
            actual.update(type="directory",size=0)
        # Raw xattrs stay in the exact accepted manifest/archive. This read binds
        # every original inode and ctime; it makes no new native-xattr replay claim.
        assert actual=={k:v for k,v in expected.items() if k!="xattrsBase64"}
        assert stable_identity(path.lstat())==stable_identity(before)
        checked[name]=actual
    archive=proof["archive"];assert disposition["archive"]==archive
    assert archive["path"]=="/Users/m1/builds/pinkha-next-task-stream-failure-custody-255b921a/baseline-r1-resolve-failure-r2-native-xattrs/complete-original-failure.tar.gz"
    assert archive["bytes"]==50799703 and archive["sha256"]=="31fdcded717a95036cbe1044fcf3e2518f7fcc47858a3549c103b1c0d44e45c1"
    p=P(archive["path"]);before=p.lstat()
    assert stat.S_ISREG(before.st_mode) and before.st_uid==501 and not p.is_symlink() and p.resolve()==p
    assert before.st_size==archive["bytes"] and sha(p)==archive["sha256"]
    assert stable_identity(p.lstat())==stable_identity(before)
    for binding in list(proof["files"].values())+proof["originalBindings"]:
        p=P(binding["path"]);raw=regular(p)
        assert len(raw)==binding["bytes"] and hashlib.sha256(raw).hexdigest()==binding["sha256"]
    assert regular(P(proof["files"]["manifest"]["path"]))==manifest_raw
    prior_lease=json.loads(regular(P(proof["files"]["lease"]["path"])))
    assert prior_lease["state"]=="finished" and prior_lease["exit"]==0
    assert prior_lease["closure_pending"] is False and prior_lease["closure_state"]=="verified"
    return {"rootDispositionSHA256":"33e700f23c850b9d66c86d469613f84d7d83df1b94097ae8f20aa4a8a937d886",
            "independentProofSHA256":"b1c4065b0912f48de5fea8a739316ca8c16ab22f67dbdd58012b804b26c0fe3b",
            "manifestSHA256":"9d4aecc838d6aaed04c119b0aacc9fa6fad35e550afbb1200af3531879f84cbc",
            "originalNodes":len(checked),"contentAndStableMetadataSHA256":
                hashlib.sha256(json.dumps(checked,sort_keys=True,separators=(",",":")).encode()).hexdigest(),
            "archiveSHA256":archive["sha256"],"originalRawPendingRecordUnmodified":True,
            "originalPhaseReused":False,"originalProcessSignals":False,
            "newNativeXattrOrRestoreQualification":False,
            "resolvedFailure":protected_resolve_failure_snapshot()}

def validate_controls(args):
    global spec,allocation,inputs,accounting,initial_allocated,package,phase,leasepath
    assert socket.gethostname()==EXPECTED_HOST and os.getuid()==501 and os.uname().machine=="arm64"
    assert P(__file__).absolute()==P(__file__).resolve() and not P(__file__).is_symlink()
    assert control==P("/Users/m1/builds/pinkha-next-task-stream-controls-255b921a/native-r5")
    for p in [P("/Users/m1"),P("/Users/m1/builds"),control.parent,control,control/"inputs",LEDGER,LEDGER/"leases",LEDGER/"locks"]:
        st=p.lstat()
        assert stat.S_ISDIR(st.st_mode) and not p.is_symlink() and p.resolve()==p
        assert st.st_uid==501
    spec_path=P(args.spec); allocation_path=P(args.allocation)
    assert spec_path==control/"native-spec.json" and allocation_path==control/"root-allocation.json"
    spec_raw=regular(spec_path); allocation_raw=regular(allocation_path)
    assert hashlib.sha256(spec_raw).hexdigest()==args.spec_sha256
    assert hashlib.sha256(allocation_raw).hexdigest()==args.allocation_sha256
    spec=json.loads(spec_raw); allocation=json.loads(allocation_raw)
    controller_raw=regular(P(__file__))
    controller_sha=hashlib.sha256(controller_raw).hexdigest()
    assert spec["schema"]=="pinkha.task-stream-baseline-native-spec/1"
    assert spec["status"]=="SOURCE_ONLY_REQUIRES_SEPARATE_ROOT_GRANT"
    assert spec["controllerSHA256"]==controller_sha and spec["source"]=="808c5075ab260a57844ba2c5127c7e1299ec9ffe"
    assert spec["cohort"]=="baseline" and spec["methods"]==13
    assert spec["work"]==str(WORK) and spec["host"]==EXPECTED_HOST
    assert (spec["nativeDiskBytes"],spec["nativeMemoryBytes"])==(OWN_DISK,OWN_MEMORY)
    assert (spec["sourceDiskBytes"],spec["sourceMemoryBytes"])==(SOURCE_DISK,SOURCE_MEMORY)
    assert re.fullmatch("baseline-r5-20261208-0700",spec["attempt"])
    assert allocation["schema"]=="pinkha.task-stream-root-native-allocation/1"
    assert allocation["authorized"] is True and allocation["attempts"]==1
    for key,expected in {"source":spec["source"],"cohort":"baseline","methods":13,"attempt":spec["attempt"],
                         "controllerSHA256":controller_sha,"specSHA256":args.spec_sha256,
                         "host":EXPECTED_HOST,"agent_id":AGENT,"conversation_id":CONVERSATION,
                         "nativeDiskBytes":OWN_DISK,"nativeMemoryBytes":OWN_MEMORY}.items():
        assert allocation[key]==expected, "Exact separate Root grant mismatch: "+key
    assert allocation["candidateAuthorized"] is False
    assert set(x["agent_id"] for x in spec["peers"])=={
        ROOT_AGENT,"agent-30674a23edc04dc3b3771c6d255c64dd","agent-8af61d3d52e94198b2d2a0e250635bbb"}
    for peer in spec["peers"]:
        assert peer["conversation_id"]==CONVERSATION
        assert type(peer["diskBytes"]) is int and peer["diskBytes"]>=0
        assert type(peer["memoryBytes"]) is int and peer["memoryBytes"]>=0
    expected_inputs={entry["path"]:entry for entry in spec["inputs"]}
    assert len(expected_inputs)==len(spec["inputs"])
    actual_inputs=tree(control/"inputs")
    assert {n for n,v in actual_inputs.items() if v["type"]!="directory"}==set(expected_inputs)
    for name,entry in expected_inputs.items():
        row=actual_inputs[name]
        assert row["type"]=="file" and row["mode"]==0o644
        assert row["size"]==entry["bytes"] and row["sha256"]==entry["sha256"]
    policy_inputs()
    accounting=load_accounting(); inputs=package_rows()
    assert not os.path.lexists(WORK), "No cold-baseline replay or private workspace reuse"
    evidence=control/"evidence"
    if os.path.lexists(evidence):
        assert evidence.is_dir() and not evidence.is_symlink() and evidence.resolve()==evidence
    else: evidence.mkdir(mode=0o700)
    phase=evidence/spec["attempt"]
    phase.mkdir(mode=0o700)
    package=WORK/"source"/"Modules"/"AsyncTools"
    leasepath=LEDGER/"leases"/("pinkha-next-task-stream-255b921a-"+spec["attempt"]+".json")
    assert not os.path.lexists(leasepath), "No lease replay"
    r.update(attempt=spec["attempt"],source=spec["source"],cohort="baseline",
             controllerSHA256=controller_sha,specSHA256=args.spec_sha256,
             allocationSHA256=args.allocation_sha256,workspace=str(WORK),phase=str(phase),
             sourceInputCount=15,sourceInputBytes=54669,fixtureMethods=13,
             controlsInputCount=len(expected_inputs),originalPackageManifestUnchanged=True,
             futureCandidateAuthorized=False)
    for name,raw in [("executed-controller.py",controller_raw),("executed-spec.json",spec_raw),
                     ("root-allocation.json",allocation_raw)]:
        with (phase/name).open("xb") as handle: handle.write(raw)
        (phase/name).chmod(0o644)
    initial_allocated=allocated_owned_bytes()
    assert initial_allocated<=SOURCE_DISK, "New control/source inputs exceed announced source disk"
    save()

def original_swiftpm_command(label, argv, limit):
    expected={
        "original-resolve":["/usr/bin/xcrun","swift","package",*swiftpm_arguments(),"resolve"],
        "original-native13":["/usr/bin/xcrun","swift","test",*swiftpm_arguments(),
            "--skip-update","--force-resolved-versions","--triple","arm64-apple-macosx27.0",
            "--jobs","1","--filter","TaskStreamCompletionTests"]}
    assert label in expected and argv==expected[label]
    owner=json.loads(regular(WORK/".task-stream-owner.json"))
    assert owner["agent_id"]==AGENT and owner["conversation_id"]==CONVERSATION
    assert owner["attempt"]==spec["attempt"] and owner["source"]==spec["source"]
    verified=[]
    for path in [WORK,package,WORK/"cache",*[WORK/"cache"/name for name in
                 ("scratch","repositories","configuration","security")]]:
        st=path.lstat()
        assert stat.S_ISDIR(st.st_mode) and not path.is_symlink() and path.resolve()==path and st.st_uid==501
        verified.append(str(path))
    # SwiftPM creates its working copies by cloning the exact private repository
    # cache with Git's file transport after the original HTTPS fetch. Scope this
    # environment to these two exact original commands; ordinary Git readers keep
    # their existing protocol denial and the original complete pin/tree gates.
    previous=env["GIT_ALLOW_PROTOCOL"];assert previous=="https"
    r.setdefault("scopedSwiftPMProtocol",{})[label]={"protocols":["https","file"],
        "verifiedPrivatePaths":verified,"originalCommandExact":True,
        "hostOrGlobalGitConfigurationChanged":False,"originalPinAndFullTreeGatesUnchanged":True}
    save()
    try:
        env["GIT_ALLOW_PROTOCOL"]="https:file"
        return command(label,argv,limit)
    finally:
        env["GIT_ALLOW_PROTOCOL"]=previous

def execute_baseline(args):
    global lease
    validate_controls(args)
    r["priorFailureBefore"]=protected_failure_snapshot()
    save()
    capacity("admission")
    for name in ["pinkha-task-stream-255b921a-workspace.lock",
                 "pinkha-task-stream-255b921a-private-cache.lock",
                 "pinkha-task-stream-255b921a-native.lock"]:
        acquire(LEDGER/"locks"/name)
    # The own lease does not release any historical workspace, device or UI owner.
    lease={"schema":"pinkha.task-stream-native-lease/1","agent_id":AGENT,
        "conversation_id":CONVERSATION,"run":RUN,"state":"running","status":"ADMITTED",
        "workspace":str(WORK),"phase":spec["attempt"],"pid":os.getpid(),"pgid":os.getpgid(0),
        "source":spec["source"],"controllerSHA256":r["controllerSHA256"],"specSHA256":r["specSHA256"],
        "estimate_incremental_bytes":OWN_DISK,"estimate_memory_bytes":OWN_MEMORY,
        "sourceDiskBytes":SOURCE_DISK,"sourceMemoryBytes":SOURCE_MEMORY,
        "sourceBudgetAccountedSeparately":True,"started":now(),"owned_children":[],
        "originalOwnersReleased":False,"cache_reuse_safe":False}
    lease_save(); r["status"]="ADMITTED"; save()
    materialize_package()
    policy_and_toolchain()
    r["resolveDispatched"]=True; save()
    resolve_args=["/usr/bin/xcrun","swift","package",*swiftpm_arguments(),"resolve"]
    row,out,err=original_swiftpm_command("original-resolve",resolve_args,180)
    r["resolveExit"]=row["exit"]; save()
    assert row["exit"]==0, "Original resolver failed; retain actual output"
    assert regular(package/"Package.resolved")==exact_input("original-Package.resolved","8f47affd0c0481dd482300ccb21a63430b804601556215eab1ef22d8b2d2e5ba")
    before=dependency_snapshot("before-native"); r["dependenciesBefore"]=before
    assert source_snapshot()==r["sourceBefore"]
    capacity("preNativeAdmission")
    r["status"]="NATIVE_RUNNING"; r["nativeDispatched"]=True; save()
    native_args=["/usr/bin/xcrun","swift","test",*swiftpm_arguments(),
                 "--skip-update","--force-resolved-versions","--triple","arm64-apple-macosx27.0",
                 "--jobs","1","--filter","TaskStreamCompletionTests"]
    row,out,err=original_swiftpm_command("original-native13",native_args,420)
    r["nativeExit"]=row["exit"]; save()
    actual_cases(out,err,row["exit"])
    after=dependency_snapshot("after-native")
    assert before==after, "Original complete dependency trees changed during native"
    assert source_snapshot()==r["sourceBefore"], "Original source or genuine lock changed"
    r["sourceStable"]=True; r["dependenciesStable"]=True
    r["packageSupportAfter"]=tree(package/".swiftpm")
    put(phase/"source-after.json",source_snapshot())
    r["sourceAndDependencyProofComplete"]=True
    save()

def close_phase(error):
    global finalizing,DEADLINE
    finalizing=True; DEADLINE=HARD_DEADLINE
    if error is not None:
        r["error"]={"type":type(error).__name__,"message":str(error)}
    closures=[]
    for label,p in children:
        if id(p) not in retired_popen_identities:
            try: stop_owned(p)
            except BaseException as cleanup_error:
                r.setdefault("cleanupErrors",[]).append({"label":label,"error":repr(cleanup_error)})
        closures.append(current_child_closure(label,p))
    unknown=any(row.get("launchIdentityUnknown") for row in r["commands"])
    all_closed=not unknown and all(row.get("historicallyClosed",False) for row in closures)
    r["actualChildClosure"]=closures
    r["allActualChildrenClosed"]=all_closed; r["innerChildrenClosed"]=all_closed
    r["closure_pending"]=not all_closed
    for row in r["commands"]:
        if row["label"]=="original-native13" and "exit" in row:
            r["nativeExit"]=row["exit"]
    if phase is None:
        # Startup refused before private phase creation. No mutation or child launch is accepted.
        assert not children
        return 75
    try:
        if package is not None and package.exists():
            try:
                r["sourceAfter"]=source_snapshot()
                r["sourceStable"]=r["sourceAfter"]==r.get("sourceBefore")
                put(phase/"source-after-final.json",r["sourceAfter"])
            except BaseException as source_error:
                r["sourceStable"]=False; r["sourceAfterError"]=repr(source_error)
            if r.get("nativeDispatched") and "actualCases" not in r:
                out,err=phase/"original-native13.stdout",phase/"original-native13.stderr"
                if out.is_file() and err.is_file():
                    try: actual_cases(out,err,r.get("nativeExit"))
                    except BaseException as parse_error: r["actualCaseReadError"]=repr(parse_error)
        put(phase/"execution-receipt-before-seal.json",r)
        if all_closed and package is not None:
            try:
                seal_complete_phase()
                r["custodyComplete"]=True
            except BaseException as custody_error:
                r["custodyComplete"]=False; r["custodyError"]=repr(custody_error)
        else: r["custodyComplete"]=False
    except BaseException as final_error:
        r["finalEvidenceError"]=repr(final_error); r["custodyComplete"]=False
    r["cacheReuseSafe"]=bool(all_closed and r.get("custodyComplete") and r.get("sourceStable")
                              and r.get("dependenciesStable") and r.get("sourceAndDependencyProofComplete")
                              and r.get("priorFailureStable"))
    native_exit=r.get("nativeExit")
    if not all_closed: exit_code=125; status="CLOSURE_PENDING"
    elif error is not None: exit_code=75 if not r["nativeDispatched"] and not r.get("resolveDispatched") else 1; status="ACTUAL_PHASE_FAILURE_RETAINED"
    elif not r.get("custodyComplete") or not r.get("sourceStable") or not r.get("dependenciesStable"):
        exit_code=1; status="CUSTODY_OR_SOURCE_QUALIFICATION_FAILED"
    elif native_exit==0 and r.get("nativeAcceptance"): exit_code=0; status="ACTUAL_BASELINE13_PASS_ALL_CUSTODY_CLOSED"
    elif native_exit is not None and native_exit!=0:
        exit_code=native_exit if isinstance(native_exit,int) and 0<native_exit<126 else 125
        status="ACTUAL_BASELINE_RESULT_RETAINED_ALL_CUSTODY_CLOSED"
    else: exit_code=1; status="ACTUAL_NATIVE_OUTPUT_NOT_QUALIFIED_AS13"
    r.update(status=status,exit=exit_code,finishedAt=now(),finalResourceObservations=budget_highwater,
             pendingCandidateAuthorized=False,originalOwnersReleased=False)
    try:
        if lease is not None:
            lease.update(state="finished" if all_closed else "running",status=status,
                exit=exit_code,finished=now() if all_closed else None,
                closure_pending=not all_closed,closure_state="verified" if all_closed else "pending",
                cache_reuse_safe=r["cacheReuseSafe"],actual_children=closures,
                custodyComplete=r.get("custodyComplete",False))
            if all_closed: lease.pop("child_pid",None)
            lease_save()
        if os.path.lexists(WORK/".task-stream-owner.json"):
            owner=json.loads(regular(WORK/".task-stream-owner.json"))
            assert owner["agent_id"]==AGENT and owner["conversation_id"]==CONVERSATION and owner["attempt"]==spec["attempt"]
            owner.update(cacheReuseSafe=r["cacheReuseSafe"],phaseFinished=all_closed,
                         receipt=str(phase/"receipt.json"),archive=r.get("completeCustody"))
            put(WORK/".task-stream-owner.json",owner)
        save()
    except BaseException as write_error:
        r["terminalWriteError"]=repr(write_error)
        return 125
    finally:
        if all_closed:
            for handle in reversed(locks): handle.close()
    return exit_code

def main():
    parser=argparse.ArgumentParser()
    parser.add_argument("--spec",required=True)
    parser.add_argument("--spec-sha256",required=True)
    parser.add_argument("--allocation",required=True)
    parser.add_argument("--allocation-sha256",required=True)
    args=parser.parse_args()
    for signum in HANDLED: signal.signal(signum,interrupted)
    signal.alarm(900)
    error=None
    try:
        execute_baseline(args)
    except BaseException as caught:
        error=caught
        r["traceback"]=traceback.format_exc()
    if r.get("priorFailureBefore") is not None:
        try:
            r["priorFailureAfter"]=protected_failure_snapshot()
            assert r["priorFailureAfter"]==r["priorFailureBefore"], "Protected original failure changed"
            r["priorFailureStable"]=True
        except BaseException as prior_error:
            r["priorFailureStable"]=False
            r["priorFailurePostflightError"]=repr(prior_error)
            if error is None: error=prior_error
    exit_code=close_phase(error)
    signal.alarm(0)
    print(json.dumps({"status":r.get("status"),"exit":exit_code,"phase":str(phase) if phase else None,
                      "tests_run":r["tests_run"],"nativeAcceptance":r["nativeAcceptance"],
                      "allActualChildrenClosed":r["allActualChildrenClosed"],
                      "cacheReuseSafe":r["cacheReuseSafe"],"error":r.get("error")}))
    raise SystemExit(exit_code)

if __name__=="__main__":
    main()

