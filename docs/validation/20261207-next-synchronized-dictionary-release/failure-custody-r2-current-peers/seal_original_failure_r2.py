#!/usr/bin/env python3
"""Bounded independent custody of the actual first resolver/control failure; no native replay."""
import base64,ctypes,datetime,fcntl,hashlib,json,os,re,resource,shutil,signal,socket,stat,subprocess,sys,tarfile,time,traceback
from pathlib import Path as P
MIB,GIB=1024**2,1024**3
AGENT="agent-3f0aa566e5f5467cb3a39b8f30884658"
CONVERSATION="conv-255b921ab603498188a57fe1ea49dfdb"
RUN="chat-f5a7a372d31b4181a25a185af4a8ccc8"
ATTEMPT="baseline-r1-20261207"
OLD=P("/Users/m1/builds/pinkha-next-synchronized-dictionary-controls-255b921a/native-r1")
WORK=P("/Users/m1/builds/pinkha-next-synchronized-dictionary-baseline-r1-255b921a")
LEDGER=P("/Users/m1/.local/state/mac-storage")
OUT=P("/Users/m1/builds/pinkha-next-synchronized-dictionary-failure-custody-255b921a")/"baseline-r1-budget-race"
phase=OUT
leasepath=LEDGER/"leases"/"pinkha-next-synchronized-dictionary-255b921a-baseline-r1-failure-custody.json"
START=time.monotonic();DEADLINE=START+480;HARD_DEADLINE=START+540
HANDLED={signal.SIGALRM,signal.SIGHUP,signal.SIGINT,signal.SIGTERM}
finalizing=False;cancel_requested=None;lease=None;small_number=0;budget_last=0
children=[];locks=[];retired_popen_identities={};child_rows={};libc=None
env=dict(os.environ,LC_ALL="C")
r={"schema":"pinkha.synchronized-dictionary-independent-failure-custody/1","agent_id":AGENT,
   "conversation_id":CONVERSATION,"run":RUN,"attempt":ATTEMPT,"commands":[],
   "controller_pid":os.getpid(),"controller_pgid":os.getpgid(0),"nativeInvocations":0,
   "originalLeaseWrites":False,"originalReceiptWrites":False,"originalSourceWrites":False,
   "oldNativeResult":"BUILD_INTERRUPTED_AFTER_OWNED_BUDGET_SAMPLING_ERROR","oldNativeTests":None,
   "oldNativeExit":-15,"oldResolveExit":0,"actualCases":None,"oldNativeDispatched":True,
   "originalCustodyFailurePath":"UNKNOWN_RETAINED_ORIGINAL_EXCEPTION_HAS_NO_FILENAME",
   "cacheReuseAuthorized":False,"originalOwnersReleased":False,"status":"PREFLIGHT"}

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


def stable(st):
    return (st.st_dev,st.st_ino,st.st_mode,st.st_nlink,st.st_uid,st.st_gid,st.st_size,
            st.st_mtime_ns,st.st_ctime_ns,getattr(st,"st_birthtime",None),getattr(st,"st_flags",None))

def read_exact(path,expected=None,limit=16*MIB,owner=501):
    path=P(path);before=path.lstat()
    assert stat.S_ISREG(before.st_mode) and not path.is_symlink() and (owner is None or before.st_uid==owner)
    assert path.resolve()==path and before.st_size<=limit
    raw=path.read_bytes()
    assert stable(before)==stable(path.lstat()),"Stable file identity changed"
    if expected:assert hashlib.sha256(raw).hexdigest()==expected
    return raw

def observe_budget(label,force=False):
    global budget_last
    if not force and time.monotonic()-budget_last<0.5:return
    budget_last=time.monotonic();remaining()
    total=0
    if OUT.exists():
        for directory,dirs,files in os.walk(OUT,followlinks=False):
            for name in files:total+=(P(directory)/name).lstat().st_blocks*512
    peak=int(resource.getrusage(resource.RUSAGE_SELF).ru_maxrss)+int(resource.getrusage(resource.RUSAGE_CHILDREN).ru_maxrss)
    r["budgetObservation"]={"label":label,"allocatedOutputBytes":total,"kernelHighWaterSumBytes":peak,
        "allocationDiskBytes":1024*MIB,"allocationMemoryBytes":256*MIB,
        "withinStillHeldOriginalNativeAllocation":True,"notSimultaneousPhysicalPeak":True}
    assert total<=1024*MIB and peak<=232*MIB

def original_bindings():
    assert socket.gethostname()=="109bcd84-6a7a-475f-9c53-0cf427912d04"
    assert os.getuid()==os.geteuid()==501 and os.getpgrp()==os.getpid()
    expected=json.loads("{\"/Users/m1/builds/pinkha-next-synchronized-dictionary-controls-255b921a/native-r1/run_original_anytypecore_baseline.py\":\"90c803c170d29e733e01d6ea687243bd1b8aabd6345206710c4bd42f60d492f8\",\"/Users/m1/builds/pinkha-next-synchronized-dictionary-controls-255b921a/native-r1/native-spec.json\":\"90bbe5aad2580e07ff66822a20c2d2614fe25ebeb3f4669d4c8f9924248703c6\",\"/Users/m1/builds/pinkha-next-synchronized-dictionary-controls-255b921a/native-r1/root-allocation.json\":\"22e21e130a78ac5ec5c91b2c3286df9d5d0da64bb63db10db3e2d6e6ef5f1ed8\",\"/Users/m1/builds/pinkha-next-synchronized-dictionary-controls-255b921a/native-r1/remote_supervisor.py\":\"78edefb681def4dd49722fd53038ec098fe8ee0a9e21bdea369725ceb628ec47\",\"/Users/m1/builds/pinkha-next-synchronized-dictionary-controls-255b921a/native-r1/inputs/original-package-inputs.json\":\"fbb5d1d7ab4fc898231d6f3284e9c58880edf51ed351adbf643286ae2411e7e1\",\"/Users/m1/builds/pinkha-next-synchronized-dictionary-controls-255b921a/native-r1/inputs/original-dependency-git-map.json\":\"f63e585e4308c82276910f8a1a9ea6d1fca0e715e3a64a40341519d78b5bd82c\",\"/Users/m1/builds/pinkha-next-synchronized-dictionary-controls-255b921a/native-r1/evidence/baseline-r1-20261207/before-native-dependencies.json\":\"bd7c4af58907ecefe4117bcfbcf920a0ce96078554a6cc7a7fe3258d9e812042\",\"/Users/m1/builds/pinkha-next-synchronized-dictionary-controls-255b921a/native-r1/evidence/baseline-r1-20261207/execution-receipt-before-seal.json\":\"0bafd843d33adf53bde7467d6f326b1f6a7d4cf934643551831f1cea6e3579e2\",\"/Users/m1/builds/pinkha-next-synchronized-dictionary-controls-255b921a/native-r1/evidence/baseline-r1-20261207/original-native10.stderr\":\"52a61ed81e9982a4d19f28921850bc95b5cea592c255dbb388c3eb166c3b8bce\",\"/Users/m1/builds/pinkha-next-synchronized-dictionary-controls-255b921a/native-r1/evidence/baseline-r1-20261207/original-native10.stdout\":\"f31eb0ac22a3fb02533813c3b85392f24a968f8d6e54e9a8193e564d1913435d\",\"/Users/m1/builds/pinkha-next-synchronized-dictionary-controls-255b921a/native-r1/evidence/baseline-r1-20261207/receipt.json\":\"e28a6bf6167216d8ba3c5a777ebf3be88bd0bcd13682c8c16217a9ffa67438ef\",\"/Users/m1/builds/pinkha-next-synchronized-dictionary-controls-255b921a/native-r1/evidence/baseline-r1-20261207/resolved-pin-before.json\":\"5d0327e5bf30292ef8ee7538c6d24875e2b1aec546f17b1b22a2fca1c0b6ed97\",\"/Users/m1/builds/pinkha-next-synchronized-dictionary-controls-255b921a/native-r1/evidence/baseline-r1-20261207/resolver-outputs-before.json\":\"5f8c00906b4be6fa6ca9f594c9cf77f8c862e6b1d42a5ca270bb43cf5d792fd7\",\"/Users/m1/builds/pinkha-next-synchronized-dictionary-controls-255b921a/native-r1/evidence/baseline-r1-20261207/source-after-final.json\":\"634d21ca7c266474a7721dc81ca1e026886f386480697eec99ed124cb2791536\",\"/Users/m1/builds/pinkha-next-synchronized-dictionary-controls-255b921a/native-r1/evidence/baseline-r1-20261207/source-before.json\":\"634d21ca7c266474a7721dc81ca1e026886f386480697eec99ed124cb2791536\",\"/Users/m1/builds/pinkha-next-synchronized-dictionary-controls-255b921a/native-r1/baseline-r1-20261207-supervisor.json\":\"98440ad2aef7fe2eae0539c912ed78be04d81e11969c2b5b70a55a15409f86a0\",\"/Users/m1/builds/pinkha-next-synchronized-dictionary-baseline-r1-255b921a/.synchronized-dictionary-owner.json\":\"c1a80f7b37028d0415b7a74a122686dc8a0a4a5d051f0c9b11c1ed06e2c261e6\",\"/Users/m1/.local/state/mac-storage/leases/pinkha-next-synchronized-dictionary-255b921a-baseline-r1-20261207.json\":\"2b195b928976392424c996c5ffb7745731eb2f83e2eb0833f31095c340e77b3b\",\"/Users/m1/.local/state/mac-storage/leases/pinkha-next-synchronized-dictionary-255b921a-baseline-r1-20261207-supervisor.json\":\"c191741221d32c3d0e0e1d73922c5dd5c7cb5f938456854f088d7197aac1f896\"}")
    records={path:read_exact(path,digest) for path,digest in expected.items()}
    owner=json.loads(records[str(WORK/".synchronized-dictionary-owner.json")])
    assert owner["agent_id"]==AGENT and owner["conversation_id"]==CONVERSATION
    assert owner["attempt"]==ATTEMPT and owner["source"]=="dd3d8eaf1a591c45bccb7a0fcddf9db076464b6e"
    assert owner["phaseFinished"] is True and owner["cacheReuseSafe"] is False and owner["archive"] is None
    pre=json.loads(records[str(OLD/"evidence"/ATTEMPT/"execution-receipt-before-seal.json")])
    raw=json.loads(records[str(OLD/"evidence"/ATTEMPT/"receipt.json")])
    outer=json.loads(records[str(OLD/(ATTEMPT+"-supervisor.json"))])
    for value in (pre,raw):
        assert value["agent_id"]==AGENT and value["conversation_id"]==CONVERSATION and value["run"]==RUN
        assert value["attempt"]==ATTEMPT and value["source"]==owner["source"]
        assert value["nativeDispatched"] is True and value["resolveDispatched"] is True
        assert value["resolveExit"]==0 and value["nativeExit"]==-15
        assert value["tests_run"] is None and value.get("actualCases") is None
        assert value["controller_pid"]==value["controller_pgid"]==34749
        assert value["allActualChildrenClosed"] is True and value["sourceStable"] is True
    assert raw["exit"]==1 and raw["custodyComplete"] is False and raw["cacheReuseSafe"] is False
    assert raw["error"]["type"]=="FileNotFoundError" and raw["custodyError"]=="FileNotFoundError(2, 'No such file or directory')"
    assert pre["commands"]==raw["commands"] and len(raw["commands"])==49
    assert outer["controllerPID"]==outer["controllerPGID"]==34749
    assert outer["wrapperPID"]==outer["wrapperPGID"]==34736 and outer["exitCode"]==1
    assert outer["allOriginalProcessesClosed"] is True and outer["originalChildClosureCount"]==49
    ids=[("original-supervisor",34736,34736),("original-controller",34749,34749)]
    for item in raw["commands"]:
        assert item["launchStarted"] and item["parentReaped"] and item["signalAuthorityRetired"] and item["closureVerified"]
        ids.append((item["label"],item["pid"],item["pgid"]))
    assert [x[1] for x in ids]==[34736,34749,34750,34751,34752,34755,34756,34757,34758,34782,35048,35049,35050,35053,35054,35055,35056,35057,35058,35060,35074,35075,35076,35079,35081,35086,35088,35091,35093,35094,35096,35100,35101,35102,35106,35108,35109,35110,35111,35112,35114,35116,35117,35121,35123,35127,35130,35138,35144,35146,35150]
    native=next(x for x in raw["commands"] if x["label"]=="original-native10")
    assert native["pid"]==native["pgid"]==35150 and native["exit"]==-15 and native["waitStatus"]==15
    assert native["interruption"]["type"]=="FileNotFoundError" and native["cleanup"]["signals"]==[15]
    inner=json.loads(records[str(LEDGER/"leases"/("pinkha-next-synchronized-dictionary-255b921a-"+ATTEMPT+".json"))])
    wrapper=json.loads(records[str(LEDGER/"leases"/("pinkha-next-synchronized-dictionary-255b921a-"+ATTEMPT+"-supervisor.json"))])
    for value in (inner,wrapper):
        assert value["agent_id"]==AGENT and value["conversation_id"]==CONVERSATION and value["run"]==RUN
        assert value["state"]=="finished" and value["closure_pending"] is False and value["closure_state"]=="verified"
        assert not value.get("child_pid")
    assert inner["pid"]==inner["pgid"]==34749 and inner["exit"]==1 and inner["phase"]=="original-native10"
    assert inner["source"]==owner["source"] and inner["workspace"]==str(WORK)
    assert inner["custodyComplete"] is False and inner["cache_reuse_safe"] is False
    assert wrapper["pid"]==wrapper["pgid"]==34736 and wrapper["exit_code"]==1 and wrapper["attempt"]==ATTEMPT
    assert wrapper["source_head"]==owner["source"] and wrapper["workspace"]==str(OLD)
    observed=[{"label":label,"pid":pid,"pgid":pgid,"pidAbsent":absent(pid),"groupAbsent":absent(pgid,True),"signalsSent":False} for label,pid,pgid in ids]
    assert all(x["pidAbsent"] and x["groupAbsent"] for x in observed)
    return {"files":[{"path":path,"bytes":len(data),"sha256":hashlib.sha256(data).hexdigest()} for path,data in records.items()],
            "actualOriginalProcesses":observed,"actualResolveExit":0,"actualNativeExit":-15,
            "actualTests":None,"actualCases":None,"originalResultAndLeasesKeptUnmodified":True,
            "historicalCustodyMissingPath":"UNKNOWN_ORIGINAL_RECEIPT_DID_NOT_PERSIST_FILENAME"}

def amount(v,keys):
    found=[]
    for key in keys:
        if key in v:
            x=v[key];assert type(x) is int and x>=0,"Invalid declared resource alias"
            found.append(x)
    return max(found) if found else None

def admission():
    helper=read_exact(OLD/"inputs"/"canonical-phase-accounting-r2.py","77ffe2813a58313da5620b0a7681f3547275751c8256cd0a97235bc240a3c5d6")
    n={"__name__":"exact_failure_custody_accounting","__file__":str(OLD/"inputs"/"canonical-phase-accounting-r2.py")};exec(compile(helper,n["__file__"],"exec"),n)
    n["validate_proofs"](OLD/"inputs"/"canonical-phase-proof-inputs")
    spec=json.loads(read_exact(OLD/"native-spec.json"))
    dk=["estimate_incremental_bytes","diskBudgetBytes","incremental_bytes","estimatedIncrementalBytes","estimated_incremental_bytes"]
    mk=["estimate_memory_bytes","estimate_incremental_memory_bytes","memoryBudgetBytes","memory_bytes","ram_bytes","estimatedMemoryBytes","estimated_memory_bytes"]
    live=[];finished=[]
    for p in sorted((LEDGER/"leases").glob("*.json")):
        if p==leasepath:continue
        raw=read_exact(p,owner=None);v=json.loads(raw);h=hashlib.sha256(raw).hexdigest()
        c=n["classify_resource_phase"](v,p,h)
        if c["terminal"]:finished.append({"path":str(p),"sha256":h,"classification":c});continue
        d=amount(v,dk);m=amount(v,mk)
        device=(v.get("schema")=="cherri-app109-owned-device-reservation/1" and v.get("exclusiveDeviceScope") is True
            and v.get("uuid")=="FA7778D8-CC73-45AA-9385-C31E2073E312" and v.get("runtime")=="com.apple.CoreSimulator.SimRuntime.iOS-27-2"
            and v.get("workspace")=="/Users/m1/builds/cherri-complete202-final-20261202-01/source")
        assert d is not None or device,"Unknown active disk remains held"
        live.append({"path":str(p),"sha256":h,"record":v,"classification":c,"disk":d,"memory":m,
                     "deviceOnly":device,"unknownMemory":m is None,"ownerReleased":False})
    d=sum(x["disk"] or 0 for x in live);m=sum(x["memory"] or 0 for x in live);peers=[]
    for peer in spec["peers"]:
        peer=dict(peer)
        if peer.get("agent_id")=="agent-ebb7b5e133444fe2b05edab1e3730b6d" and peer.get("conversation_id")==CONVERSATION:
            peer["diskBytes"]=max(peer["diskBytes"],1184*MIB)
            peer["memoryBytes"]=max(peer["memoryBytes"],1792*MIB)
        matches=[x for x in live if x["record"].get("agent_id")==peer["agent_id"] and x["record"].get("conversation_id")==CONVERSATION]
        pd=max(0,peer["diskBytes"]-sum(x["disk"] or 0 for x in matches));pm=max(0,peer["memoryBytes"]-sum(x["memory"] or 0 for x in matches))
        d+=pd;m+=pm;peers.append({**peer,"additionalDisk":pd,"additionalMemory":pm})
    # All original nonterminal holds remain counted. Reserve the full still-held native forecast;
    # this custody's 1GiB/256MiB demand is contained within it, with separate source64/256.
    pressure=run(["/usr/bin/memory_pressure","-Q"])
    pct=re.search(r"System-wide memory free percentage:\s*(\d+(?:\.\d+)?)%",pressure);assert pct
    physical=int(run(["/usr/sbin/sysctl","-n","hw.memsize"]))
    available=int(physical*float(pct.group(1))/100)
    free=shutil.disk_usage("/System/Volumes/Data").free
    proof={"live":live,"finishedFinitePhases":finished,"peers":peers,"freeDisk":free,"availableMemoryEstimate":available,
           "requiredDisk":4*GIB+5*GIB//2+64*MIB+d,"requiredMemory":2*GIB+2*GIB+256*MIB+m,
           "originalAllocationStillHeld":True,"manualHeldNativeDiskBytes":5*GIB//2,
           "manualHeldNativeMemoryBytes":2*GIB,"custodyOutputDiskBytes":1024*MIB,
           "custodyMemoryBytes":256*MIB,"memoryPressure":pressure}
    r["admission"]=proof;save()
    assert free>proof["requiredDisk"] and available>proof["requiredMemory"]


def hold_original_lock(path):
    fd=os.open(path,os.O_RDONLY|os.O_NOFOLLOW)
    try:
        st=os.fstat(fd);assert stat.S_ISREG(st.st_mode) and st.st_uid==501
        fcntl.flock(fd,fcntl.LOCK_EX|fcntl.LOCK_NB)
        f=os.fdopen(fd,"rb");locks.append(f)
    except BaseException:
        os.close(fd);raise

def original_package():
    manifest=json.loads(read_exact(OLD/"inputs"/"original-package-inputs.json",
        "fbb5d1d7ab4fc898231d6f3284e9c58880edf51ed351adbf643286ae2411e7e1"))
    assert manifest["baseline"]=="dd3d8eaf1a591c45bccb7a0fcddf9db076464b6e"
    rows=manifest["baselineFiles"];assert len(rows)==69 and manifest["originalFileCount"]==68
    result=[]
    for name,row in sorted(rows.items()):
        assert name.startswith(("Modules/AnytypeCore/","Modules/Logger/","Modules/AppTarget/"))
        assert row["gitMode"]=="100644"
        raw=read_exact(WORK/"source"/name,row["sha256"]);assert len(raw)==row["bytes"]
        assert hashlib.sha1(("blob "+str(len(raw))+"\0").encode()+raw).hexdigest()==row["gitBlob"]
        result.append({"path":name,"bytes":len(raw),"gitBlob":row["gitBlob"],"sha256":row["sha256"]})
    assert sum(x["bytes"] for x in result)==139949
    return {"source":manifest["baseline"],"files":result,"filesCount":69,"bytes":139949,
            "originalLocalPackages":3,"fixtureMethodsUnchanged":10,"nativeAcceptanceInferred":False}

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

def inventory(prefix,path,rows):
    path=P(path)
    logical=sum(x["size"] for x in rows.values() if x["type"]=="file")
    def visit(p,name):
        nonlocal logical
        remaining();observe_budget("strict-original-inventory");assert len(rows)<120000
        a=p.lstat();assert a.st_uid==501
        row={"mode":stat.S_IMODE(a.st_mode),"uid":a.st_uid,"gid":a.st_gid,"size":a.st_size,
             "mtime_ns":a.st_mtime_ns,"ctime_ns":a.st_ctime_ns,"birthtime":getattr(a,"st_birthtime",None),
             "flags":getattr(a,"st_flags",None),"dev":a.st_dev,"ino":a.st_ino,"nlink":a.st_nlink,
             "blocks512":a.st_blocks,"allocatedBytes":a.st_blocks*512}
        row["xattrsBase64"]=native_xattrs(p)
        if stat.S_ISREG(a.st_mode):
            assert a.st_size<=32*GIB
            logical+=a.st_size;assert logical<=48*GIB
            row["type"]="file";row["sha256"]=sha(p)
        elif stat.S_ISLNK(a.st_mode):
            row["type"]="symlink";row["target"]=os.readlink(p)
        elif stat.S_ISDIR(a.st_mode):
            row["type"]="directory";row["size"]=0
        else:raise AssertionError("Unsupported original node "+str(p))
        after=p.lstat();assert stable(after)==stable(a) and after.st_blocks==a.st_blocks
        rows[name]=row
        if row["type"]=="directory":
            for child in sorted(p.iterdir(),key=lambda x:x.name):visit(child,name+"/"+child.name)
    visit(path,prefix)

def snapshot():
    rows={}
    inventory("original-controls",OLD,rows)
    inventory("original-workspace",WORK,rows)
    for kind,name in [("inner","pinkha-next-synchronized-dictionary-255b921a-"+ATTEMPT+".json"),
                      ("supervisor","pinkha-next-synchronized-dictionary-255b921a-"+ATTEMPT+"-supervisor.json")]:
        inventory("original-leases/"+kind+".json",LEDGER/"leases"/name,rows)
    for name in ["pinkha-synchronized-dictionary-255b921a-workspace.lock","pinkha-synchronized-dictionary-255b921a-private-cache.lock","pinkha-synchronized-dictionary-255b921a-native.lock"]:
        inventory("original-locks/"+name,LEDGER/"locks"/name,rows)
    assert sum(x["size"] for x in rows.values() if x["type"]=="file")<=48*GIB
    return rows

def native_path(name):
    if name=="original-controls" or name.startswith("original-controls/"):return OLD/name.removeprefix("original-controls/") if name!="original-controls" else OLD
    if name=="original-workspace" or name.startswith("original-workspace/"):return WORK/name.removeprefix("original-workspace/") if name!="original-workspace" else WORK
    if name.startswith("original-leases/"):
        assert name in ("original-leases/inner.json","original-leases/supervisor.json")
        suffix="-supervisor" if name.endswith("/supervisor.json") else ""
        return LEDGER/"leases"/("pinkha-next-synchronized-dictionary-255b921a-"+ATTEMPT+suffix+".json")
    assert name.startswith("original-locks/") and name.count("/")==1
    return LEDGER/"locks"/name.split("/",1)[1]

def seal(rows):
    archive=OUT/"complete-original-failure.tar.gz"
    class BoundedInput:
        def __init__(self,handle):self.handle=handle
        def read(self,size=-1):
            remaining();observe_budget("archive-write-block")
            assert 0<=size<=MIB
            return self.handle.read(size)
    with tarfile.open(archive,"x:gz",format=tarfile.PAX_FORMAT,compresslevel=3) as tf:
        for name,row in sorted(rows.items()):
            remaining();observe_budget("archive-write")
            info=tarfile.TarInfo(name);info.mode=row["mode"];info.uid=row["uid"];info.gid=row["gid"]
            info.mtime=row["mtime_ns"]//1000000000
            info.pax_headers={"mtime":str(row["mtime_ns"]//1000000000)+"."+str(row["mtime_ns"]%1000000000).zfill(9)}
            if row["type"]=="directory":info.type=tarfile.DIRTYPE;tf.addfile(info)
            elif row["type"]=="symlink":info.type=tarfile.SYMTYPE;info.linkname=row["target"];tf.addfile(info)
            else:
                info.type=tarfile.REGTYPE;info.size=row["size"]
                with native_path(name).open("rb") as f:tf.addfile(info,BoundedInput(f))
    seen=set();filebytes=0
    with tarfile.open(archive,"r|gz") as tf:
        for member in tf:
            remaining();observe_budget("archive-readback")
            assert member.name in rows and member.name not in seen;seen.add(member.name);row=rows[member.name]
            assert (member.mode,member.uid,member.gid)==(row["mode"],row["uid"],row["gid"])
            assert member.pax_headers["mtime"]==str(row["mtime_ns"]//1000000000)+"."+str(row["mtime_ns"]%1000000000).zfill(9)
            if row["type"]=="directory":assert member.isdir()
            elif row["type"]=="symlink":assert member.issym() and member.linkname==row["target"]
            else:
                assert member.isfile() and member.size==row["size"]
                h=hashlib.sha256();count=0
                with tf.extractfile(member) as f:
                    for block in iter(lambda:f.read(MIB),b""):
                        remaining();observe_budget("archive-readback-block");h.update(block);count+=len(block)
                assert count==row["size"] and h.hexdigest()==row["sha256"];filebytes+=count
    assert seen==set(rows)
    assert snapshot()==rows,"Complete original content/stable metadata changed"
    return {"path":str(archive),"bytes":archive.stat().st_size,"sha256":sha(archive),"members":len(rows),
        "fileBytes":filebytes,"allMembersReadBack":True,"fullOriginalTreesStable":True,
        "sparseLogicalBytesPreserved":True,"originalAllocationMetadataRecorded":True,
        "hardlinkTopologyAndXattrsRecordedInManifest":True,"noSparseLayoutRestoreOrDeletionQualification":True}

def main():
    global lease,finalizing,DEADLINE,libc
    for number in HANDLED:signal.signal(number,interrupted)
    signal.alarm(480)
    original_before=original_bindings()
    libc=ctypes.CDLL("/usr/lib/libSystem.B.dylib",use_errno=True)
    libc.listxattr.argtypes=[ctypes.c_char_p,ctypes.c_void_p,ctypes.c_size_t,ctypes.c_int];libc.listxattr.restype=ctypes.c_ssize_t
    libc.getxattr.argtypes=[ctypes.c_char_p,ctypes.c_char_p,ctypes.c_void_p,ctypes.c_size_t,ctypes.c_uint32,ctypes.c_int];libc.getxattr.restype=ctypes.c_ssize_t
    for p in [P("/Users/m1"),P("/Users/m1/builds"),OLD,WORK,LEDGER/"leases",LEDGER/"locks"]:
        st=p.lstat();assert stat.S_ISDIR(st.st_mode) and st.st_uid==501 and not p.is_symlink() and p.resolve()==p
    assert not os.path.lexists(OUT) and not os.path.lexists(leasepath)
    assert shutil.disk_usage("/System/Volumes/Data").free>4*GIB+64*MIB
    read_exact("/Users/m1/AGENTS.md","5732d515f02686712a71ddbfaa35e619817971a40abb2a84f861bd41c6293cdc")
    try:read_exact("/Users/m1/builds/AGENTS.md","a77f838d3190af534973dfa965364396a69201f73ac415b1579b0269fa360c76")
    except FileNotFoundError:pass
    read_exact("/Users/m1/.local/share/mac-storage/mac_storage.py","612cb6b337fb1d7dca01f2d9bf361cc7d6462c6297431c2717528918a20bc2b9")
    if not os.path.lexists(OUT.parent):OUT.parent.mkdir(mode=0o700)
    st=OUT.parent.lstat();assert stat.S_ISDIR(st.st_mode) and st.st_uid==501 and OUT.parent.resolve()==OUT.parent
    OUT.mkdir(mode=0o700)
    (OUT/"executed-failure-custody.py").write_bytes(EXECUTED_SOURCE)
    r.update(started=now(),sourceSHA256=hashlib.sha256(EXECUTED_SOURCE).hexdigest(),originalBefore=original_before)
    save();error=None
    try:
        admission()
        for name in ["pinkha-synchronized-dictionary-255b921a-workspace.lock","pinkha-synchronized-dictionary-255b921a-private-cache.lock","pinkha-synchronized-dictionary-255b921a-native.lock"]:
            hold_original_lock(LEDGER/"locks"/name)
        lease={"schema":"pinkha.synchronized-dictionary-failure-custody-lease/1","agent_id":AGENT,"conversation_id":CONVERSATION,"run":RUN,
            "workspace":str(OUT),"phase":ATTEMPT+"-failure-custody-r1","pid":os.getpid(),"pgid":os.getpgrp(),
            "state":"running","closure_pending":True,"closure_state":"pending","estimate_incremental_bytes":1024*MIB,
            "estimate_memory_bytes":256*MIB,"withinHeldOriginalAllocation":True,"started":now()}
        lease_save()
        assert original_bindings()==original_before
        r["originalPackageBefore"]=original_package()
        rows=snapshot();manifest={"schema":"pinkha.synchronized-dictionary-original-failure-full-manifest/1",
            "attempt":ATTEMPT,"rows":rows,"members":len(rows),"noNativeReplay":True,
            "accessTimeExcludedOnlyFromStabilityComparison":True,"metadataIncludesXattrsFlagsCreationAndHardlinkIdentity":True,
            "allocationBlocksRecorded":True,"maximumLogicalFileBytes":48*GIB,
            "originalSparseFilesNotRewritten":True,"sparseExtentRestorationQualified":False}
        put(OUT/"complete-manifest.json",manifest)
        r["originalFailureArchive"]=seal(rows)
        r["manifestSHA256"]=sha(OUT/"complete-manifest.json")
        r["originalAfter"]=original_bindings();assert r["originalAfter"]==original_before
        r["originalPackageAfter"]=original_package();assert r["originalPackageAfter"]==r["originalPackageBefore"]
        r["originalFailureCustodyComplete"]=True
    except BaseException as caught:
        error=caught;r["error"]={"type":type(caught).__name__,"message":str(caught),"traceback":traceback.format_exc()}
    finally:
        finalizing=True;DEADLINE=HARD_DEADLINE
        closures=[]
        for label,p in children:
            if id(p) not in retired_popen_identities:stop_owned(p)
            closures.append(current_child_closure(label,p))
        closed=all(x.get("historicallyClosed") is True for x in closures) and not any(x.get("launchIdentityUnknown") for x in r["commands"])
        code=0 if error is None and closed and r.get("originalFailureCustodyComplete") else 1 if closed else 125
        r.update(status="ORIGINAL_BUILD_INTERRUPTION_SEALED_NO_NATIVE_REPLAY" if code==0 else "CUSTODY_FAILED" if closed else "CLOSURE_PENDING",
                 exit=code,finished=now(),actualChildClosure=closures,allOwnChildrenClosed=closed,closure_pending=not closed)
        if lease is not None:
            lease.update(state="finished" if closed else "running",closure_pending=not closed,
                         closure_state="verified" if closed else "pending",exit=code,finished=now() if closed else None)
            if closed:lease.pop("child_pid",None)
            lease_save()
        save()
        if closed:
            for f in reversed(locks):f.close()
        signal.alarm(0)
    print(json.dumps({"status":r["status"],"exit":code,"receipt":str(OUT/"receipt.json"),"lease":str(leasepath),
                      "allOwnChildrenClosed":closed,"originalFailureCustodyComplete":r.get("originalFailureCustodyComplete",False),
                      "archive":r.get("originalFailureArchive"),"error":r.get("error")}))
    raise SystemExit(code)

if __name__=="__main__":main()
