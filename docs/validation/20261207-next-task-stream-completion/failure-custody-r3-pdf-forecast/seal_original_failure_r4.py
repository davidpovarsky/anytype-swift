#!/usr/bin/env python3
"""Bounded independent custody of the actual first resolver/control failure; no native replay."""
import base64,ctypes,datetime,fcntl,hashlib,json,os,re,resource,shutil,signal,socket,stat,subprocess,sys,tarfile,time,traceback
from pathlib import Path as P
MIB,GIB=1024**2,1024**3
AGENT="agent-3f0aa566e5f5467cb3a39b8f30884658"
CONVERSATION="conv-255b921ab603498188a57fe1ea49dfdb"
RUN="chat-f5a7a372d31b4181a25a185af4a8ccc8"
ATTEMPT="baseline-r1-20261207-0400"
OLD=P("/Users/m1/builds/pinkha-next-task-stream-controls-255b921a/native-r1")
WORK=P("/Users/m1/builds/pinkha-next-task-stream-completion-255b921a")
LEDGER=P("/Users/m1/.local/state/mac-storage")
PREVIOUS=P("/Users/m1/builds/pinkha-next-task-stream-failure-custody-255b921a")/"baseline-r1-resolve-failure"
PREVIOUS_LEASE=LEDGER/"leases"/"pinkha-next-task-stream-255b921a-baseline-r1-failure-custody.json"
OUT=PREVIOUS.parent/"baseline-r1-resolve-failure-r2-native-xattrs"
phase=OUT
leasepath=LEDGER/"leases"/"pinkha-next-task-stream-255b921a-baseline-r1-failure-custody-r2.json"
START=time.monotonic();DEADLINE=START+240;HARD_DEADLINE=START+270
HANDLED={signal.SIGALRM,signal.SIGHUP,signal.SIGINT,signal.SIGTERM}
finalizing=False;cancel_requested=None;lease=None;small_number=0;budget_last=0
children=[];locks=[];retired_popen_identities={};child_rows={};libc=None
env=dict(os.environ,LC_ALL="C")
r={"schema":"pinkha.task-stream-independent-failure-custody/1","agent_id":AGENT,
   "conversation_id":CONVERSATION,"run":RUN,"attempt":ATTEMPT,"commands":[],
   "controller_pid":os.getpid(),"controller_pgid":os.getpgid(0),"nativeInvocations":0,
   "originalLeaseWrites":False,"originalReceiptWrites":False,"originalSourceWrites":False,
   "oldNativeResult":"RESOLVER_FAILURE_BEFORE_NATIVE_TESTS","oldNativeTests":0,
   "priorCustodyResult":"OS_LISTXATTR_UNAVAILABLE_BEFORE_ARCHIVE","priorCustodyKeptUnchanged":True,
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
        "allocationDiskBytes":512*MIB,"allocationMemoryBytes":256*MIB,
        "withinStillHeldOriginalNativeAllocation":True,"notSimultaneousPhysicalPeak":True}
    assert total<=512*MIB and peak<=232*MIB

def original_bindings():
    assert socket.gethostname()=="109bcd84-6a7a-475f-9c53-0cf427912d04"
    assert os.getuid()==os.geteuid()==501 and os.getpgrp()==os.getpid()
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
      str(LEDGER/"leases"/("pinkha-next-task-stream-255b921a-"+ATTEMPT+"-supervisor.json")):"67fe599b92b09e7259857705b9709aa8dd90983d1f1388c51b41c04c05489002",
      str(PREVIOUS/"receipt.json"):"b9405ad48bf1edc967dd0742335edf1411bba8e7871cb14ec14c3278618a8669",
      str(PREVIOUS/"executed-failure-custody.py"):"62bacc5faffb0d25faf309cd275dc06cd8c1b6497123c8baf323b5c05d91e9c0",
      str(PREVIOUS_LEASE):"04b5daab91b5da9fc9e56bde2951be7247e9738fd0cca013ef0f2375948d0a49"}
    records={path:read_exact(path,digest) for path,digest in expected.items()}
    owner=json.loads(records[str(WORK/".task-stream-owner.json")])
    assert owner["agent_id"]==AGENT and owner["conversation_id"]==CONVERSATION
    assert owner["attempt"]==ATTEMPT and owner["source"]=="808c5075ab260a57844ba2c5127c7e1299ec9ffe"
    pre=json.loads(records[str(OLD/"evidence"/ATTEMPT/"execution-receipt-before-seal.json")])
    raw=json.loads(records[str(OLD/"evidence"/ATTEMPT/"receipt.json")])
    outer=json.loads(records[str(OLD/(ATTEMPT+"-supervisor.json"))])
    for value in (pre,raw):
        assert value["agent_id"]==AGENT and value["conversation_id"]==CONVERSATION and value["run"]==RUN
        assert value["attempt"]==ATTEMPT and value["source"]==owner["source"] and value["nativeDispatched"] is False
        assert value["tests_run"]==0 and value["controller_pid"]==65699 and value["controller_pgid"]==65699
    assert pre["resolveExit"]==1 and pre["allActualChildrenClosed"] is True and pre["sourceStable"] is True
    assert pre["commands"]==raw["commands"] and len(pre["commands"])==9
    assert outer["controllerPID"]==65699 and outer["wrapperPID"]==65683 and outer["exitCode"]==125
    ids=[("original-supervisor",65683,65683),("original-controller",65699,65699)]
    for item in pre["commands"]:
        assert item["launchStarted"] and item["parentReaped"] and item["signalAuthorityRetired"] and item["closureVerified"]
        ids.append((item["label"],item["pid"],item["pgid"]))
    assert [x[1] for x in ids]==[65683,65699,65701,65703,65705,65708,65713,65716,65718,65720,65724]
    prior=json.loads(records[str(PREVIOUS/"receipt.json")])
    prior_lease=json.loads(records[str(PREVIOUS_LEASE)])
    assert prior["agent_id"]==AGENT and prior["conversation_id"]==CONVERSATION and prior["run"]==RUN
    assert prior["attempt"]==ATTEMPT and prior["sourceSHA256"]=="62bacc5faffb0d25faf309cd275dc06cd8c1b6497123c8baf323b5c05d91e9c0"
    assert prior["status"]=="CUSTODY_FAILED" and prior["exit"]==1 and prior["allOwnChildrenClosed"] is True and prior["closure_pending"] is False
    assert prior["nativeInvocations"]==0 and prior["oldNativeTests"]==0 and not prior.get("originalFailureCustodyComplete",False)
    assert prior["error"]["type"]=="AttributeError" and prior["error"]["message"]=="module 'os' has no attribute 'listxattr'"
    assert prior_lease["agent_id"]==AGENT and prior_lease["conversation_id"]==CONVERSATION and prior_lease["run"]==RUN
    assert prior_lease["workspace"]==str(PREVIOUS) and prior_lease["state"]=="finished" and prior_lease["exit"]==1
    assert prior_lease["closure_pending"] is False and prior_lease["closure_state"]=="verified"
    assert prior["controller_pid"]==prior["controller_pgid"]==prior_lease["pid"]==prior_lease["pgid"]==73449
    assert len(prior["commands"])==2
    assert [(x["label"],x["pid"],x["pgid"]) for x in prior["commands"]]==[("read-1",73456,73456),("read-2",73457,73457)]
    assert all(x["parentReaped"] and x["signalAuthorityRetired"] and x["closureVerified"] for x in prior["commands"])
    ids.extend([("previous-custody-controller",73449,73449),("previous-custody-read-1",73456,73456),("previous-custody-read-2",73457,73457)])
    observed=[{"label":label,"pid":pid,"pgid":pgid,"pidAbsent":absent(pid),"groupAbsent":absent(pgid,True),"signalsSent":False} for label,pid,pgid in ids]
    assert all(x["pidAbsent"] and x["groupAbsent"] for x in observed)
    return {"files":[{"path":path,"bytes":len(data),"sha256":hashlib.sha256(data).hexdigest()} for path,data in records.items()],
            "actualOriginalProcesses":observed,"actualResolveExit":1,"actualTests":0,
            "staleOriginalReceiptRemainsUnmodified":True,"supervisor125Retained":True,
            "originalSupervisorLeaseRemainsRawRunningRecord":True}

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
    # The old unresolved supervisor stays in live. This new custody demand is below the still-held2GiB/1.5GiB phase.
    pressure=run(["/usr/bin/memory_pressure","-Q"])
    pct=re.search(r"System-wide memory free percentage:\s*(\d+(?:\.\d+)?)%",pressure);assert pct
    physical=int(run(["/usr/sbin/sysctl","-n","hw.memsize"]))
    available=int(physical*float(pct.group(1))/100)
    free=shutil.disk_usage("/System/Volumes/Data").free
    proof={"live":live,"finishedFinitePhases":finished,"peers":peers,"freeDisk":free,"availableMemoryEstimate":available,
           "requiredDisk":4*GIB+512*MIB+64*MIB+d,"requiredMemory":2*GIB+256*MIB+256*MIB+m,
           "originalAllocationStillHeld":True,"memoryPressure":pressure}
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
    manifest=json.loads(read_exact(OLD/"inputs"/"whole-original-package.json",
        "40a7511763bd571023532eb65db8f84483290818ce1c2ba4c2a1e5961dca3255"))
    rows=[x for x in manifest["files"] if x["sha"]!="1066477df6395743ac8e101785a02a0bd3037a81"]
    assert len(rows)==15 and len({x["path"] for x in rows})==15
    result=[]
    for row in rows:
        assert row["path"].startswith("Modules/AsyncTools/") and row["mode"]=="100644"
        p=WORK/"source"/row["path"]
        raw=read_exact(p,row["sha256"]);assert len(raw)==row["bytes"]
        assert hashlib.sha1(("blob "+str(len(raw))+"\0").encode()+raw).hexdigest()==row["sha"]
        result.append({"path":row["path"],"bytes":len(raw),"gitBlob":row["sha"],"sha256":row["sha256"]})
    lock=read_exact(WORK/"source"/"Modules"/"AsyncTools"/"Package.resolved",
        "8f47affd0c0481dd482300ccb21a63430b804601556215eab1ef22d8b2d2e5ba")
    assert len(lock)==685 and sum(x["bytes"] for x in result)==54669
    return {"source":"808c5075ab260a57844ba2c5127c7e1299ec9ffe","files":result,"filesCount":15,
            "bytes":54669,"originalResolvedLockBytes":685,"fixtureMethodsUnchanged":13}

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
    def visit(p,name):
        remaining();assert len(rows)<120000
        a=p.lstat();assert a.st_uid==501
        row={"mode":stat.S_IMODE(a.st_mode),"uid":a.st_uid,"gid":a.st_gid,"size":a.st_size,
             "mtime_ns":a.st_mtime_ns,"ctime_ns":a.st_ctime_ns,"birthtime":getattr(a,"st_birthtime",None),
             "flags":getattr(a,"st_flags",None),"dev":a.st_dev,"ino":a.st_ino,"nlink":a.st_nlink}
        row["xattrsBase64"]=native_xattrs(p)
        if stat.S_ISREG(a.st_mode):
            row["type"]="file";row["sha256"]=sha(p)
        elif stat.S_ISLNK(a.st_mode):
            row["type"]="symlink";row["target"]=os.readlink(p)
        elif stat.S_ISDIR(a.st_mode):
            row["type"]="directory";row["size"]=0
        else:raise AssertionError("Unsupported original node "+str(p))
        assert stable(p.lstat())==stable(a)
        rows[name]=row
        if row["type"]=="directory":
            for child in sorted(p.iterdir(),key=lambda x:x.name):visit(child,name+"/"+child.name)
    visit(path,prefix)

def snapshot():
    rows={}
    inventory("original-controls",OLD,rows)
    inventory("original-workspace",WORK,rows)
    inventory("previous-failed-custody",PREVIOUS,rows)
    inventory("previous-failed-custody-lease.json",PREVIOUS_LEASE,rows)
    for kind,name in [("inner","pinkha-next-task-stream-255b921a-"+ATTEMPT+".json"),
                      ("supervisor","pinkha-next-task-stream-255b921a-"+ATTEMPT+"-supervisor.json")]:
        inventory("original-leases/"+kind+".json",LEDGER/"leases"/name,rows)
    for name in ["pinkha-task-stream-255b921a-workspace.lock","pinkha-task-stream-255b921a-private-cache.lock","pinkha-task-stream-255b921a-native.lock"]:
        inventory("original-locks/"+name,LEDGER/"locks"/name,rows)
    return rows

def native_path(name):
    if name=="previous-failed-custody" or name.startswith("previous-failed-custody/"):
        return PREVIOUS/name.removeprefix("previous-failed-custody/") if name!="previous-failed-custody" else PREVIOUS
    if name=="previous-failed-custody-lease.json":return PREVIOUS_LEASE
    if name=="original-controls" or name.startswith("original-controls/"):return OLD/name.removeprefix("original-controls/") if name!="original-controls" else OLD
    if name=="original-workspace" or name.startswith("original-workspace/"):return WORK/name.removeprefix("original-workspace/") if name!="original-workspace" else WORK
    if name.startswith("original-leases/"):
        suffix="-supervisor" if name.endswith("/supervisor.json") else ""
        return LEDGER/"leases"/("pinkha-next-task-stream-255b921a-"+ATTEMPT+suffix+".json")
    assert name.startswith("original-locks/")
    return LEDGER/"locks"/name.split("/",1)[1]

def seal(rows):
    archive=OUT/"complete-original-failure.tar.gz"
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
                with native_path(name).open("rb") as f:tf.addfile(info,f)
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
                    for block in iter(lambda:f.read(MIB),b""):remaining();h.update(block);count+=len(block)
                assert count==row["size"] and h.hexdigest()==row["sha256"];filebytes+=count
    assert seen==set(rows)
    assert snapshot()==rows,"Complete original content/stable metadata changed"
    return {"path":str(archive),"bytes":archive.stat().st_size,"sha256":sha(archive),"members":len(rows),
        "fileBytes":filebytes,"allMembersReadBack":True,"fullOriginalTreesStable":True,
        "hardlinkTopologyAndXattrsRecordedInManifest":True,"noRestoreOrDeletionQualification":True}

def main():
    global lease,finalizing,DEADLINE,libc
    for number in HANDLED:signal.signal(number,interrupted)
    signal.alarm(240)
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
        for name in ["pinkha-task-stream-255b921a-workspace.lock","pinkha-task-stream-255b921a-private-cache.lock","pinkha-task-stream-255b921a-native.lock"]:
            hold_original_lock(LEDGER/"locks"/name)
        lease={"schema":"pinkha.task-stream-failure-custody-lease/1","agent_id":AGENT,"conversation_id":CONVERSATION,"run":RUN,
            "workspace":str(OUT),"phase":ATTEMPT+"-failure-custody-r2","pid":os.getpid(),"pgid":os.getpgrp(),
            "state":"running","closure_pending":True,"closure_state":"pending","estimate_incremental_bytes":512*MIB,
            "estimate_memory_bytes":256*MIB,"withinHeldOriginalAllocation":True,"started":now()}
        lease_save()
        assert original_bindings()==original_before
        r["originalPackageBefore"]=original_package()
        rows=snapshot();manifest={"schema":"pinkha.task-stream-original-failure-full-manifest/1",
            "attempt":ATTEMPT,"rows":rows,"members":len(rows),"noNativeReplay":True,
            "accessTimeExcludedOnlyFromStabilityComparison":True,"metadataIncludesXattrsFlagsCreationAndHardlinkIdentity":True}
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
        r.update(status="ORIGINAL_RESOLVE_FAILURE_SEALED_NO_NATIVE_REPLAY" if code==0 else "CUSTODY_FAILED" if closed else "CLOSURE_PENDING",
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
