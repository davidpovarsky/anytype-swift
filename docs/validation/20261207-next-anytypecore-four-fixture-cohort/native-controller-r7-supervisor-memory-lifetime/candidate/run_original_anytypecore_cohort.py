#!/usr/bin/env python3
"""One separately allocated original AnytypeCoreTests Catalyst cohort.

All 68 original local package files and four unchanged ten-method fixtures
are materialized exactly; one separately authorized profile selects 40 methods. Original manifests, targets and default protoc stay
unchanged. Source-only until the exact separate Root allocation is supplied.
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
COHORT = "candidate"
ATTEMPT = "core40-candidate-r6-20261208"
WORK = P("/Users/m1/builds/pinkha-next-anytypecore-cohort40-candidate-r6-255b921a")
CONTROL = P("/Users/m1/builds/pinkha-next-anytypecore-cohort40-controls-255b921a/candidate-r6")
BASELINE_SOURCE = "b766e38a3f84b359d59e992eb513fbce54ee0e54"
CANDIDATE_SOURCE = "0af837576d9632f208adab56ce87892be64113cc"
PACKAGE_BYTES = {"baseline":188829,"candidate":189552}
LEDGER = P("/Users/m1/.local/state/mac-storage")
DEV = P("/Applications/Xcode.app/Contents/Developer")
PRODUCT_BLOBS = {'Modules/AnytypeCore/AnytypeCore/Utils/HandlerKeyStorage.swift': {'baseline': '8875bbdcf50f9b8f2666a603513cbcb3ba364a0d', 'candidate': '492b6e64c7cd9b95b52d0b9870135d15b4352a45'}, 'Modules/AnytypeCore/AnytypeCore/Utils/Synchronized colections/SynchronizedDictionary.swift': {'baseline': '20b8a645ba53f376300bf43ecab712dafb4000ee', 'candidate': '03a06176990133518cac114e9a910b99d22497e8'}, 'Modules/AnytypeCore/AnytypeCore/Utils/Synchronized colections/SynchronizedArray.swift': {'baseline': '75843993db5779252edeeaabfc8860a5071c256a', 'candidate': '1cbce5df9b5b1727e9e373be0fdfcba90b5d94e3'}}
FIXTURES = (('Modules/AnytypeCore/Tests/AnytypeCoreTests/SynchronizedArrayThrowingIterationTests.swift', 'SynchronizedArrayThrowingIterationTests', '3f4af8a23abfd4b6825a4a4e7bdf3930de8b3c4c'), ('Modules/AnytypeCore/Tests/AnytypeCoreTests/HandlerKeyStorageRegistrationTests.swift', 'HandlerKeyStorageRegistrationTests', '0988f64226e91944f688755b2c6763347616136d'), ('Modules/AnytypeCore/Tests/AnytypeCoreTests/SynchronizedDictionaryReleaseTests.swift', 'SynchronizedDictionaryReleaseTests', '97d725adb804174d400320e334188681a23e961e'), ('Modules/AnytypeCore/Tests/AnytypeCoreTests/SynchronizedArrayReleaseTests.swift', 'SynchronizedArrayReleaseTests', 'cb0d9ae58faef0ec99b857049bb8545b855d5783'))
LOCAL_PACKAGES = ("Modules/AnytypeCore","Modules/Logger","Modules/AppTarget")
COMPILED_ROOTS = ("Modules/AnytypeCore/AnytypeCore","Modules/AnytypeCore/Tests/AnytypeCoreTests",
                  "Modules/Logger/Sources","Modules/AppTarget/Sources")
DESTINATION = "platform=macOS,variant=Mac Catalyst,arch=arm64,id=00006020-001C403E2233C01E"
OWN_DISK, OWN_MEMORY = 5*GIB//2, 2*GIB
SOURCE_DISK, SOURCE_MEMORY = 64*MIB, 256*MIB
HANDLED = {signal.SIGALRM, signal.SIGHUP, signal.SIGINT, signal.SIGTERM}
START = time.monotonic()
DEADLINE, HARD_DEADLINE = START+2100, START+2280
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
r = {"schema":"pinkha.original-anytypecore-cohort40-native-controller/1",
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
    # Only one retained live original Xcode child may retire known generated
    # nodes. Source, input, foreign and closed trees keep strict lstat behavior.
    import errno
    volatile = WORK/"cache/derived-data/Build/Intermediates.noindex"
    module_cache = WORK/"cache/swift-modules"
    derived_module_cache = WORK/"cache/derived-data/ModuleCache.noindex"
    protoc_extract = WORK/"cache/source-packages/artifacts/extract/swift-protobuf/protoc"
    active = [(label,p) for label,p in children
              if id(p) not in retired_popen_identities and p.returncode is None]
    native = active[0][1] if (not finalizing and r.get("nativeDispatched") is True
                             and len(active)==1 and active[0][0]=="original-native40") else None
    resolver = active[0][1] if (not finalizing and r.get("resolveDispatched") is True
                               and r.get("resolveExit") is None and len(active)==1
                               and active[0][0]=="original-resolve") else None
    live = native if native is not None else resolver
    live_label = active[0][0] if live is not None else None
    inspected = 0
    samples = []
    races = r.setdefault("generatedCacheBudgetRaces",[])
    for sweep in range(2 if live is not None else 1):
        total = 0; seen = set(); raced = 0
        for root in [control,WORK]:
            if not os.path.lexists(root):
                assert live is None, "A live original build root disappeared"
                continue
            assert root.is_dir() and not root.is_symlink() and root.resolve()==root
            for directory,ds,fs in os.walk(root,followlinks=False):
                for p in [P(directory),*[P(directory)/n for n in fs],
                          *[P(directory)/n for n in ds if (P(directory)/n).is_symlink()]]:
                    remaining()
                    inspected += 1
                    assert inspected<=150000, "Private input/cache/output node bound"
                    try:
                        st = p.lstat()
                    except FileNotFoundError as missing:
                        # SwiftPM retires only its UUID extraction workspace while
                        # this retained original resolver is alive. Permanent
                        # artifacts, checkouts, pins and post-resolve trees stay strict.
                        extract_parts = (p.relative_to(protoc_extract).parts
                                         if resolver is not None and p.is_relative_to(protoc_extract) else ())
                        resolver_extract = (len(extract_parts)>=1
                            and re.fullmatch(r"[0-9A-F]{8}-[0-9A-F]{4}-[0-9A-F]{4}-[0-9A-F]{4}-[0-9A-F]{12}",
                                             extract_parts[0]) is not None)
                        if resolver_extract:
                            if (missing.errno!=errno.ENOENT or finalizing
                                    or id(resolver) in retired_popen_identities
                                    or resolver.returncode is not None
                                    or not (p==P(directory) or (p.parent==P(directory) and p.name in fs))):
                                raise
                            owner=json.loads(regular(WORK/".anytypecore-cohort40-owner.json"))
                            assert (owner["agent_id"]==AGENT and owner["conversation_id"]==CONVERSATION
                                    and owner["attempt"]==spec["attempt"] and owner["source"]==spec["source"])
                            extraction_root=protoc_extract/extract_parts[0]
                            retired_ancestors=[]
                            ancestor=p.parent
                            while True:
                                try:
                                    parent_stat=ancestor.lstat()
                                except FileNotFoundError as retired:
                                    if (retired.errno!=errno.ENOENT
                                            or not ancestor.is_relative_to(extraction_root)):
                                        raise
                                    retired_ancestors.append(str(ancestor))
                                else:
                                    assert (stat.S_ISDIR(parent_stat.st_mode) and parent_stat.st_uid==501
                                            and not ancestor.is_symlink() and ancestor.resolve()==ancestor)
                                if ancestor==WORK: break
                                assert WORK in ancestor.parents
                                ancestor=ancestor.parent
                            assert len(races)<256, "Finite generated-cache race evidence bound"
                            event={"path":str(p),"at":now(),"sweep":sweep,
                                   "childLabel":live_label,"observedErrno":missing.errno,
                                   "originalInputsExcluded":True,"missingOnImmediateReread":None,
                                   "generatedScope":"swiftpm-protoc-uuid-extraction",
                                   "extractionRoot":str(extraction_root),
                                   "retiredTemporaryAncestors":retired_ancestors,
                                   "sampledWalkEntryKind":"directory" if p==P(directory) else "file",
                                   "prunedRetiredWalkDirectory":False}
                            races.append(event); raced += 1
                            try:
                                st=p.lstat()
                            except FileNotFoundError as again:
                                if again.errno!=errno.ENOENT: raise
                                event["missingOnImmediateReread"]=True
                                if p==P(directory) or retired_ancestors:
                                    # A retired directory cannot contribute later
                                    # siblings from the stale walk enumeration.
                                    ds[:]=[]
                                    event["prunedRetiredWalkDirectory"]=True
                                    break
                                continue
                            event["missingOnImmediateReread"]=False
                            assert st.st_uid==501 and not p.is_symlink() and p.resolve()==p
                            assert stat.S_ISDIR(st.st_mode) if p==P(directory) else stat.S_ISREG(st.st_mode)
                            # A reappearing node must have a wholly present, owned
                            # ordinary ancestry; retirement permission is not reused.
                            ancestor=p.parent
                            while True:
                                parent_stat=ancestor.lstat()
                                assert (stat.S_ISDIR(parent_stat.st_mode) and parent_stat.st_uid==501
                                        and not ancestor.is_symlink() and ancestor.resolve()==ancestor)
                                if ancestor==WORK: break
                                assert WORK in ancestor.parents
                                ancestor=ancestor.parent
                            key=(st.st_dev,st.st_ino)
                            if key not in seen:
                                total+=st.st_blocks*512; seen.add(key)
                            if p==P(directory) or retired_ancestors:
                                ds[:]=[]
                                event["prunedRetiredWalkDirectory"]=True
                                break
                            continue
                        # Permission follows the retained process object, never a
                        # read-back PID. Both validated Xcode phases may retire this
                        # exact two-level module-cache lock, never cache content.
                        module_lock = (live is not None
                            and p.is_relative_to(module_cache)
                            and len(p.relative_to(module_cache).parts)==2
                            and re.fullmatch(r"[A-Z0-9]{1,64}",p.parent.name) is not None
                            and re.fullmatch(r"[A-Za-z0-9_][A-Za-z0-9_.+-]{0,223}\.pcm\.lock",p.name) is not None)
                        # The actual native build may rename only this generated
                        # two-level PCM temporary leaf. Permanent PCM content and
                        # resolver/other phases retain their original strictness.
                        native_pcm_tmp = (native is not None
                            and p.is_relative_to(derived_module_cache)
                            and len(p.relative_to(derived_module_cache).parts)==2
                            and re.fullmatch(r"[A-Z0-9]{1,64}",p.parent.name) is not None
                            and re.fullmatch(r"[A-Za-z0-9_][A-Za-z0-9_.+-]{0,223}\.pcm\.tmp",p.name) is not None)
                        native_intermediate = native is not None and p.is_relative_to(volatile)
                        if (missing.errno!=errno.ENOENT or live is None or finalizing
                                or id(live) in retired_popen_identities
                                or live.returncode is not None
                                or p.parent!=P(directory) or p.name not in fs
                                or not (native_intermediate or module_lock or native_pcm_tmp)):
                            raise
                        owner=json.loads(regular(WORK/".anytypecore-cohort40-owner.json"))
                        assert (owner["agent_id"]==AGENT and owner["conversation_id"]==CONVERSATION
                                and owner["attempt"]==spec["attempt"] and owner["source"]==spec["source"])
                        # Every ancestor remains an owned ordinary directory.
                        ancestor=p.parent
                        while True:
                            parent_stat=ancestor.lstat()
                            assert (stat.S_ISDIR(parent_stat.st_mode) and parent_stat.st_uid==501
                                    and not ancestor.is_symlink() and ancestor.resolve()==ancestor)
                            if ancestor==WORK: break
                            assert WORK in ancestor.parents
                            ancestor=ancestor.parent
                        assert len(races)<256, "Finite generated-cache race evidence bound"
                        event={"path":str(p),"at":now(),"sweep":sweep,
                               "childLabel":live_label,"observedErrno":missing.errno,
                               "originalInputsExcluded":True,"missingOnImmediateReread":None,
                               "generatedScope":("derived-module-pcm-temporary" if native_pcm_tmp
                                                 else "swift-module-lock" if module_lock else "build-intermediate")}
                        races.append(event); raced += 1
                        try:
                            st=p.lstat()
                        except FileNotFoundError as again:
                            if again.errno!=errno.ENOENT: raise
                            event["missingOnImmediateReread"]=True
                            continue
                        event["missingOnImmediateReread"]=False
                        assert st.st_uid==501 and (stat.S_ISREG(st.st_mode) or (not native_pcm_tmp and stat.S_ISLNK(st.st_mode)))
                    key=(st.st_dev,st.st_ino)
                    if key not in seen:
                        total+=st.st_blocks*512; seen.add(key)
        samples.append({"sweep":sweep,"allocatedBytes":total,"racedEntries":raced})
        if not raced: break
    # Re-enumerate once after a race and retain the larger sample. This remains
    # a bounded live usage observation, never an exact in-flight snapshot.
    result=max(row["allocatedBytes"] for row in samples)
    r["allocatedOwnedSampling"]={"samples":samples,"inspectedNodes":inspected,
        "largestObservedAllocatedBytes":result,"atomicSnapshot":False,
        "strictWhenNoLiveOriginalBuild":live is None,"recordedRaces":len(races),
        "liveOriginalCommand":live_label}
    return result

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
    row,out,err=command("original-xcode-help",[str(DEV/"usr/bin/xcodebuild"),"-help"],30)
    assert row["exit"]==0
    help_text=(out.read_bytes()+b"\n"+err.read_bytes()).decode("utf-8","replace")
    for flag in ("-resolvePackageDependencies","-clonedSourcePackagesDirPath","-packageCachePath",
                 "-disableAutomaticPackageResolution","-onlyUsePackageVersionsFromResolvedFile",
                 "-only-testing","-resultBundlePath"):
        assert flag in help_text, "Installed original Xcode route lacks "+flag
    r["installedXcodeHelpSHA256"]=hashlib.sha256(help_text.encode()).hexdigest()
    save()



def package_rows():
    manifest=json.loads(exact_input("original-package-inputs.json","2e97c6a08e0972403c8235dddea36965a05573b8d55125c1f6ad09665917a397"))
    assert COHORT in ("baseline","candidate")
    assert manifest["baseline"]==BASELINE_SOURCE and manifest["candidate"]==CANDIDATE_SOURCE
    assert manifest["qualifiedBase"]=="83eac610282470663ef9ae493070ee4576f07d49"
    assert manifest["originalFileCount"]==68 and manifest["phaseFileCount"]==72
    assert manifest["baselinePackageBytes"]==PACKAGE_BYTES["baseline"]
    assert manifest["candidatePackageBytes"]==PACKAGE_BYTES["candidate"]
    assert manifest["originalManifestsUnchanged"] is True
    assert manifest["allOriginal68EqualQualified83e"] is True
    bodies={x["path"]:x["content"].encode("utf-8") for x in manifest["originalBodies"]}
    assert len(bodies)==len(manifest["originalBodies"])==68
    fixture_rows=manifest["newIdenticalFixtures"]
    assert len(fixture_rows)==4 and len({x["path"] for x in fixture_rows})==4
    assert {(x["path"],x["testClass"],x["gitBlob"]) for x in fixture_rows}==set(FIXTURES)
    expected_cases=[]
    for fixture in fixture_rows:
        name=fixture["path"]; assert name not in bodies
        raw=fixture["content"].encode("utf-8")
        methods=re.findall(r"^    func (test[A-Za-z0-9_]+)\(",fixture["content"],re.M)
        assert len(methods)==len(set(methods))==10 and methods==fixture["methods"]
        assert len(raw)==fixture["bytes"] and hashlib.sha256(raw).hexdigest()==fixture["sha256"]
        assert hashlib.sha1(b"blob "+str(len(raw)).encode()+b"\0"+raw).hexdigest()==fixture["gitBlob"]
        bodies[name]=raw
        expected_cases.extend(fixture["testClass"]+"/"+method+"()" for method in methods)
    assert len(expected_cases)==len(set(expected_cases))==40
    assert sorted(expected_cases)==manifest["expectedCases"]==spec["expectedCases"]
    variants={"baseline":bodies,"candidate":dict(bodies)}
    changes=manifest["candidateReplacements"]
    assert len(changes)==3 and {x["path"] for x in changes}==set(PRODUCT_BLOBS)
    for change in changes:
        name=change["path"]; old=change["old"].encode("utf-8"); new=change["new"].encode("utf-8")
        assert bodies[name]==old and old!=new
        variants["candidate"][name]=new
    assert set(manifest["originalPackagePaths"])==set(LOCAL_PACKAGES)
    assert manifest["compiledRoots"]==list(COMPILED_ROOTS)
    for cohort in ("baseline","candidate"):
        selected=manifest[cohort+"Files"]; phase_bodies=variants[cohort]
        assert len(selected)==72 and set(selected)==set(phase_bodies)
        for name,item in selected.items():
            assert not P(name).is_absolute() and ".." not in P(name).parts
            assert any(name.startswith(prefix+"/") for prefix in LOCAL_PACKAGES)
            raw=phase_bodies[name]
            assert item["gitMode"]=="100644" and len(raw)==item["bytes"]
            assert hashlib.sha256(raw).hexdigest()==item["sha256"]
            assert hashlib.sha1(b"blob "+str(len(raw)).encode()+b"\0"+raw).hexdigest()==item["gitBlob"]
        assert sum(x["bytes"] for x in selected.values())==PACKAGE_BYTES[cohort]
        for name,blobs in PRODUCT_BLOBS.items(): assert selected[name]["gitBlob"]==blobs[cohort]
        for name,klass,blob in FIXTURES: assert selected[name]["gitBlob"]==blob
    assert {n for n in bodies if manifest["baselineFiles"][n]!=manifest["candidateFiles"][n]}==set(PRODUCT_BLOBS)
    result={name:{**item,"content":variants[COHORT][name]} for name,item in manifest[COHORT+"Files"].items()}
    assert sum(name.startswith("Modules/AnytypeCore/Tests/AnytypeCoreTests/") for name in result)==10
    return result

def source_snapshot():
    root=WORK/"source"
    expected_directories={"."}
    for name in inputs:
        parent=P(name).parent
        while str(parent)!=".":
            expected_directories.add(parent.as_posix()); parent=parent.parent
    result={}
    for name,item in sorted(inputs.items()):
        path=root/name
        assert path.resolve()==path and not path.is_symlink()
        raw=regular(path)
        st=path.lstat()
        assert stat.S_IMODE(st.st_mode)==0o644
        assert len(raw)==item["bytes"] and hashlib.sha256(raw).hexdigest()==item["sha256"]
        assert hashlib.sha1(b"blob "+str(len(raw)).encode()+b"\0"+raw).hexdigest()==item["gitBlob"]
        result[name]={key:item[key] for key in ("gitMode","gitBlob","bytes","sha256")}
    # The original manifests keep their complete production and test membership.
    # Xcode's own generated package support is retained separately as output.
    for prefix in COMPILED_ROOTS:
        target=root/prefix
        observed=tree(target)
        expected={name[len(prefix)+1:] for name in inputs if name.startswith(prefix+"/")}
        assert {name for name,row in observed.items() if row["type"]!="directory"}==expected
        assert all(row["type"]!="symlink" for row in observed.values())
    allowed_extras={"Package.resolved",".swiftpm",".build"}
    for prefix in LOCAL_PACKAGES:
        package_root=root/prefix
        st=package_root.lstat()
        assert stat.S_ISDIR(st.st_mode) and st.st_uid==501 and not package_root.is_symlink()
        original_children={P(name).relative_to(prefix).parts[0] for name in inputs if name.startswith(prefix+"/")}
        assert {p.name for p in package_root.iterdir()} <= original_children|allowed_extras
        support=package_root/".swiftpm"
        if os.path.lexists(support):
            assert support.is_dir() and not support.is_symlink() and support.resolve()==support
            for directory,ds,fs in os.walk(support,followlinks=False):
                for p in [P(directory),*[P(directory)/n for n in ds],*[P(directory)/n for n in fs]]:
                    assert not p.is_symlink() and p.lstat().st_uid==501
                    assert p.name!="mirrors.json", "No dependency redirection in package support"
    assert {p.name for p in (root/"Modules").iterdir()}=={"AnytypeCore","Logger","AppTarget"}
    assert {p.name for p in root.iterdir()}=={"Modules"}
    return {"source":spec["source"],"files":result,"fileCount":72,"sourceBytes":PACKAGE_BYTES[COHORT],
            "wholeOriginalTestTarget":"AnytypeCoreTests","existingTestFiles":6,"newTestFiles":4,
            "originalManifestChanged":False,"adaptations":[]}

def materialize_package():
    assert not os.path.lexists(WORK), "New exclusive original-package workspace required"
    WORK.mkdir(mode=0o700)
    put(WORK/".anytypecore-cohort40-owner.json",{"schema":"pinkha.anytypecore-cohort40-workspace/1",
        "agent_id":AGENT,"conversation_id":CONVERSATION,"createdAt":now(),
        "source":spec["source"],"attempt":spec["attempt"],"cacheReuseSafe":False})
    for name,item in sorted(inputs.items()):
        path=WORK/"source"/name
        path.parent.mkdir(parents=True,exist_ok=True,mode=0o700)
        with path.open("xb") as handle: handle.write(item["content"])
        path.chmod(0o644)
    assert not os.path.lexists(package/"Package.resolved"), "Original package has no prewritten lock"
    for name in ("derived-data","source-packages","package-cache","clang-modules","swift-modules","tmp"):
        (WORK/"cache"/name).mkdir(parents=True,mode=0o700)
    assert "PROTOBUF_NO_PROTOC" not in os.environ, "Preserve the original default protoc artifact"
    assert "SWIFTCI_USE_LOCAL_DEPS" not in os.environ, "Preserve the original remote dependencies"
    for key in ("GIT_CONFIG_COUNT","GIT_CONFIG_PARAMETERS","GIT_DIR","GIT_WORK_TREE",
                "GIT_INDEX_FILE","GIT_OBJECT_DIRECTORY","GIT_ALTERNATE_OBJECT_DIRECTORIES",
                "SWIFTPM_MIRROR_CONFIG","SWIFTPM_CUSTOM_BIN_DIR","TOOLCHAINS","SDKROOT"):
        env.pop(key,None)
    env.update(GIT_CONFIG_SYSTEM="/dev/null",GIT_CONFIG_GLOBAL="/dev/null",
               GIT_TERMINAL_PROMPT="0",GIT_ALLOW_PROTOCOL="https",GIT_NO_LAZY_FETCH="1",
               GIT_OPTIONAL_LOCKS="0",CLANG_MODULE_CACHE_PATH=str(WORK/"cache/clang-modules"),
               SWIFTPM_MODULECACHE_OVERRIDE=str(WORK/"cache/swift-modules"),
               TMPDIR=str(WORK/"cache/tmp"),TERM="dumb",NO_COLOR="1",CLICOLOR="0")
    r["sourceBefore"]=source_snapshot()
    put(phase/"source-before.json",r["sourceBefore"])
    r["packageSupportBefore"]={prefix:tree(WORK/"source"/prefix/".swiftpm") for prefix in LOCAL_PACKAGES}
    save()

def xcode_arguments(action):
    flags=["-scheme","AnytypeCore","-derivedDataPath",str(WORK/"cache/derived-data"),
           "-clonedSourcePackagesDirPath",str(WORK/"cache/source-packages"),
           "-packageCachePath",str(WORK/"cache/package-cache")]
    locked=flags+["-disableAutomaticPackageResolution","-onlyUsePackageVersionsFromResolvedFile"]
    if action=="original-resolve": return ["-resolvePackageDependencies",*flags]
    if action=="original-schemes": return ["-list","-json",*locked]
    if action=="original-destinations": return ["-showdestinations",*locked]
    assert action=="original-native40"
    return ["test",*locked,"-destination",DESTINATION,"-jobs","1",
            "-parallel-testing-enabled","NO","-test-timeouts-enabled","YES",
            "-default-test-execution-time-allowance","30","-maximum-test-execution-time-allowance","60",
            *["-only-testing:AnytypeCoreTests/"+case.removesuffix("()") for case in spec["expectedCases"]],
            "-resultBundlePath",str(phase/"AnytypeCoreCohort40.xcresult"),
            "CODE_SIGNING_ALLOWED=NO"]

def original_dependency_map():
    value=json.loads(exact_input("original-dependency-git-map.json","f63e585e4308c82276910f8a1a9ea6d1fca0e715e3a64a40341519d78b5bd82c"))
    assert value["trackedEntries"]==1028 and value["regularFiles"]==1026 and value["literalSymlinks"]==2
    assert value["noSynthesizedResolverLock"] is True and value["defaultProtocPreserved"] is True
    original_pin=exact_input("original-App-Package.resolved","3c30632004f2af9072f76d4cd8b4344a811027e8670cd2b6c500fc2c52d80cc9")
    pins=json.loads(original_pin)["pins"]
    assert len(pins)==80
    original={x["identity"]:x for x in pins}
    assert len(original)==len(pins)
    assert set(value["dependencies"])==set(value["consumedPins"])=={"pulse","swift-log","swift-protobuf"}
    for name,item in value["dependencies"].items():
        assert original[name]==value["consumedPins"][name]
        assert item["revision"]==original[name]["state"]["revision"]
        assert item["gitTreeResponseTruncated"] is False
        assert len(item["files"])==item["fileCount"]
        for name2,row in item["files"].items():
            assert not P(name2).is_absolute() and ".." not in P(name2).parts
            assert row["gitMode"] in ("100644","100755","120000")
            assert re.fullmatch("[0-9a-f]{40}",row["gitBlob"])
    assert sum(x["fileCount"] for x in value["dependencies"].values())==1028
    return value

def resolved_pin():
    path=package/"Package.resolved"
    raw=regular(path)
    value=json.loads(raw)
    pins=value["pins"]
    assert len(pins)==3 and len({x["identity"] for x in pins})==3
    expected=original_dependency_map()["consumedPins"]
    assert {x["identity"] for x in pins}==set(expected)
    for pin in pins:
        original=expected[pin["identity"]]
        assert pin["kind"]=="remoteSourceControl"
        assert pin["location"].removesuffix(".git")==original["location"].removesuffix(".git")
        assert pin["state"]["revision"]==original["state"]["revision"]
        assert pin["state"].get("branch")==original["state"].get("branch")
    return {"path":str(path),"bytes":len(raw),"sha256":hashlib.sha256(raw).hexdigest(),
            "value":value,"createdByActualOriginalXcodeResolver":True,
            "synthesized":False,"originalThreeAppRevisionsExact":True}

def owned_directory(path):
    path=P(path)
    relative=path.relative_to(WORK)
    observed={}
    current=WORK
    for part in ("",*relative.parts):
        if part: current=current/part
        st=current.lstat()
        assert stat.S_ISDIR(st.st_mode) and not current.is_symlink() and current.resolve()==current
        mode=stat.S_IMODE(st.st_mode)
        assert st.st_uid==501 and mode&0o500==0o500 and not mode&0o7022
        assert stable_identity(current.lstat())==stable_identity(st)
        observed[str(current)]={"type":"directory","mode":mode,"uid":st.st_uid,
                               "gid":st.st_gid,"canonical":str(current.resolve())}
    return observed

def readonly_git(root):
    return ["/usr/bin/env","GIT_ALLOW_PROTOCOL=","GIT_NO_LAZY_FETCH=1","/usr/bin/git",
            "-c","protocol.allow=never","-c","core.fsmonitor=false","-c","gc.auto=0","-C",str(root)]

def checkout_provenance(root, original, expected_tree):
    owner=json.loads(regular(WORK/".anytypecore-cohort40-owner.json"))
    assert owner["agent_id"]==AGENT and owner["conversation_id"]==CONVERSATION
    assert owner["attempt"]==spec["attempt"] and owner["source"]==spec["source"]
    directories=owned_directory(root)
    directories.update(owned_directory(root/".git/objects/info"))
    assert not os.path.lexists(root/".git/commondir")
    git=readonly_git(root)
    assert run(git+["rev-parse","--is-bare-repository"])=="false"
    origin=run(git+["config","--local","--get-all","remote.origin.url"])
    expected_url=original["location"]
    alternate=root/".git/objects/info/alternates"
    alternate_present=os.path.lexists(alternate)
    configurations={}
    config=root/".git/config"
    config_raw=regular(config,64*1024)
    configurations["checkout"]={"path":str(config),"bytes":len(config_raw),
        "sha256":hashlib.sha256(config_raw).hexdigest(),"mode":stat.S_IMODE(config.lstat().st_mode)}
    repositories={}
    if origin.removesuffix(".git")==expected_url.removesuffix(".git"):
        assert not alternate_present, "HTTPS checkout cannot borrow unbound objects"
        route="original-https-checkout-without-alternate"
    else:
        repository=P(origin)
        allowed=[WORK/"cache/source-packages/repositories",WORK/"cache/package-cache/repositories"]
        assert repository.is_absolute() and repository.parent in allowed
        assert re.fullmatch("[A-Za-z0-9][A-Za-z0-9._-]{0,159}",repository.name)
        candidates=[repository]
        for parent in allowed:
            sibling=parent/repository.name
            if sibling!=repository and os.path.lexists(sibling): candidates.append(sibling)
        for repo in candidates:
            directories.update(owned_directory(repo/"objects/info"))
            directories.update(owned_directory(repo/"objects/pack"))
            assert not os.path.lexists(repo/"objects/info/alternates"), "No nested or foreign object borrowing"
            assert not os.path.lexists(repo/"commondir")
            bare=readonly_git(repo)
            assert run(bare+["rev-parse","--is-bare-repository"])=="true"
            url=run(bare+["config","--local","--get-all","remote.origin.url"])
            assert url.removesuffix(".git")==expected_url.removesuffix(".git")
            assert run(bare+["rev-parse",original["state"]["revision"]+"^{tree}"])==expected_tree
            raw=regular(repo/"config",64*1024)
            configurations[str(repo)]={"path":str(repo/"config"),"bytes":len(raw),
                "sha256":hashlib.sha256(raw).hexdigest(),"mode":stat.S_IMODE((repo/"config").lstat().st_mode)}
            repositories[str(repo)]={"path":str(repo),"originalHTTPSOrigin":url,
                "pinnedRevision":original["state"]["revision"],"pinnedTree":expected_tree,"bare":True}
        if alternate_present:
            raw=regular(alternate,64*1024)
            assert raw==(str(repository/"objects")+"\n").encode("utf-8")
            assert alternate.resolve()==alternate
            mode=stat.S_IMODE(alternate.lstat().st_mode)
            assert mode&0o400 and not mode&0o7022
            configurations["alternate"]={"path":str(alternate),"bytes":len(raw),
                "sha256":hashlib.sha256(raw).hexdigest(),"literal":raw.decode(),"mode":mode}
        route="own-private-original-SwiftPM-clone"
    return {"route":route,"checkoutOrigin":origin,"alternatePresent":alternate_present,
        "ownImmutableOwnerBound":True,"directories":directories,"configurations":configurations,
        "repositories":repositories,"gitReadNetworkDenied":True,"foreignOrNestedAlternates":False}

def dependency_snapshot(label):
    original=original_dependency_map()
    pins=original["consumedPins"]
    checkout_root=WORK/"cache/source-packages/checkouts"
    owned_directory(checkout_root)
    checkouts=list(checkout_root.iterdir())
    assert len(checkouts)==3
    expected_by_revision={x["revision"]:name for name,x in original["dependencies"].items()}
    assert len(expected_by_revision)==3
    result={}
    for root in sorted(checkouts):
        owned_directory(root); owned_directory(root/".git")
        git=readonly_git(root)
        head=run(git+["rev-parse","HEAD"])
        assert head in expected_by_revision
        name=expected_by_revision[head]
        assert name not in result
        frozen=original["dependencies"][name]
        tree_id=run(git+["rev-parse","HEAD^{tree}"])
        assert re.fullmatch("[0-9a-f]{40}",tree_id)
        provenance=checkout_provenance(root,pins[name],tree_id)
        assert run(git+["status","--porcelain=v1","--untracked-files=all"])==""
        row,out,err=command(label+"-"+name+"-git-tree",git+["ls-tree","-rz","--full-tree","HEAD"],30)
        assert row["exit"]==0
        tracked={}
        for line in out.read_bytes().split(b"\0"):
            if not line: continue
            descriptor,name_bytes=line.split(b"\t",1)
            mode,kind,blob=descriptor.decode("ascii").split(" ")
            relative=name_bytes.decode("utf-8")
            assert relative not in tracked and not P(relative).is_absolute() and ".." not in P(relative).parts
            assert kind=="blob" and mode in ("100644","100755","120000")
            tracked[relative]={"gitMode":mode,"gitBlob":blob}
        expected=frozen["files"]
        assert set(tracked)==set(expected)
        actual=tree(root,exclude_git=True)
        files={n:v for n,v in actual.items() if v["type"]!="directory"}
        assert set(files)==set(expected)
        verified={}
        for relative,binding in sorted(tracked.items()):
            known=expected[relative]; current=files[relative]; path=root/relative
            assert binding["gitMode"]==known["gitMode"] and binding["gitBlob"]==known["gitBlob"]
            if binding["gitMode"]=="120000":
                assert current["type"]=="symlink"
                literal=os.readlink(path)
                assert literal==known["literalTarget"]
                target=root/known["targetPath"]
                assert path.resolve()==target and target.is_file() and not target.is_symlink()
                assert expected[known["targetPath"]]["gitMode"] in ("100644","100755")
                raw=literal.encode("utf-8")
                assert len(raw)==known["bytes"]
                blob=hashlib.sha1(b"blob "+str(len(raw)).encode()+b"\0"+raw).hexdigest()
                content_sha=sha(target)
            else:
                assert current["type"]=="file" and not path.is_symlink()
                assert current["size"]==known["bytes"]
                assert bool(current["mode"]&0o111)==(binding["gitMode"]=="100755")
                assert current["mode"]&0o400 and not current["mode"]&0o7000
                state=path.lstat()
                h=hashlib.sha1(b"blob "+str(current["size"]).encode()+b"\0")
                with path.open("rb") as handle:
                    for data in iter(lambda:handle.read(MIB),b""): remaining(); h.update(data)
                assert stable_identity(path.lstat())==stable_identity(state)
                blob=h.hexdigest(); content_sha=current["sha256"]
            assert blob==known["gitBlob"]
            verified[relative]={**binding,**current,"resolvedContentSHA256":content_sha}
        result[name]={"path":str(root),"head":head,"tree":tree_id,"status":"",
            "fileCount":len(verified),"files":verified,"provenance":provenance}
    assert set(result)==set(pins) and sum(x["fileCount"] for x in result.values())==1028
    put(phase/(label+"-dependencies.json"),result)
    return result

def resolver_outputs():
    artifacts=WORK/"cache/source-packages/artifacts"
    snapshot=tree(artifacts)
    for relative,row in snapshot.items():
        if row["type"]=="symlink":
            path=artifacts/relative
            assert path.resolve().is_relative_to(artifacts) and path.resolve().is_file()
    state=WORK/"cache/source-packages/workspace-state.json"
    raw=regular(state)
    value=json.loads(raw)
    assert isinstance(value,dict)
    return {"artifactPath":str(artifacts),"artifactsPresent":os.path.lexists(artifacts),
        "artifacts":snapshot,"workspaceState":{"path":str(state),"bytes":len(raw),
            "sha256":hashlib.sha256(raw).hexdigest(),"value":value},
        "defaultProtocManifestUnchanged":True,"PROTOBUF_NO_PROTOC":False,
        "newDownloadChecksumIndependentlyRecomputed":False}

def actual_cases():
    expected=[]
    fixture_cases={}
    for path,klass,blob in FIXTURES:
        raw=regular(WORK/"source"/path)
        assert hashlib.sha1(b"blob "+str(len(raw)).encode()+b"\0"+raw).hexdigest()==blob
        methods=re.findall(r"^    func (test[A-Za-z0-9_]+)\(",raw.decode("utf-8"),re.M)
        assert len(methods)==len(set(methods))==10
        cases=sorted(klass+"/"+name+"()" for name in methods)
        fixture_cases[klass]=cases; expected.extend(cases)
    expected=sorted(expected)
    assert len(expected)==len(set(expected))==40 and expected==spec["expectedCases"]
    result_path=phase/"AnytypeCoreCohort40.xcresult"
    observation={"expected":expected,"rawNativeExit":r.get("nativeExit"),
        "complete40":False,"nativeAcceptance":False,"cases":[],"counts":None,
        "wholeAppAcceptance":False,"currentApplicationCallerClaim":False,
        "baselineFailureAssumed":False,"resultBundlePresent":os.path.lexists(result_path)}
    if os.path.lexists(result_path):
        st=result_path.lstat()
        assert stat.S_ISDIR(st.st_mode) and not result_path.is_symlink() and result_path.resolve()==result_path
        summary_row,out,err=command("xcresult-summary",["/usr/bin/xcrun","xcresulttool","get",
            "test-results","summary","--path",str(result_path)],60)
        tests_row,tests_out,tests_err=command("xcresult-tests",["/usr/bin/xcrun","xcresulttool","get",
            "test-results","tests","--path",str(result_path)],60)
        observation["summaryExit"]=summary_row["exit"]; observation["testsExit"]=tests_row["exit"]
        if summary_row["exit"]==0 and tests_row["exit"]==0:
            summary=json.loads(regular(out,8*MIB)); native_tree=json.loads(regular(tests_out,8*MIB))
            counts={key:summary.get(key) for key in ("totalTestCount","passedTests","failedTests","skippedTests")}
            nodes=[]
            def visit(value):
                if isinstance(value,dict):
                    if value.get("nodeType")=="Test Case": nodes.append(value)
                    for child in value.values(): visit(child)
                elif isinstance(value,list):
                    for child in value: visit(child)
            visit(native_tree)
            found=[]; unknown=[]
            for node in nodes:
                identifier=node.get("nodeIdentifier")
                matches=[name for name in expected if isinstance(identifier,str)
                         and (identifier==name or identifier.endswith("/"+name))]
                if len(matches)!=1 or node.get("result") not in ("Passed","Failed","Skipped"):
                    unknown.append(node)
                else:
                    found.append({"sourceCase":matches[0],"nativeIdentifier":identifier,
                                  "result":node["result"],"nativeNode":node})
            observation.update(counts=counts,cases=found,unexpectedCases=unknown,
                actualNativeCaseNodes=len(nodes),rawIssueDescriptions=summary.get("testFailures"),
                wholeOriginalTestTargetCompiledClaim=r.get("nativeExit")==0 or bool(nodes))
            complete=(not unknown and len(found)==40 and sorted(x["sourceCase"] for x in found)==expected
                and counts["totalTestCount"]==40
                and all(type(counts[k]) is int for k in counts)
                and sum(counts[k] for k in ("passedTests","failedTests","skippedTests"))==40
                and counts["passedTests"]==sum(x["result"]=="Passed" for x in found)
                and counts["failedTests"]==sum(x["result"]=="Failed" for x in found)
                and counts["skippedTests"]==sum(x["result"]=="Skipped" for x in found))
            observation["fixtureCohorts"]={}
            for klass,cases in fixture_cases.items():
                actual=[row for row in found if row["sourceCase"] in cases]
                observation["fixtureCohorts"][klass]={"expected":cases,"actualCases":actual,
                    "complete10":len(actual)==10 and sorted(row["sourceCase"] for row in actual)==cases,
                    "passed":sum(row["result"]=="Passed" for row in actual),
                    "failed":sum(row["result"]=="Failed" for row in actual),
                    "skipped":sum(row["result"]=="Skipped" for row in actual)}
            assert len(observation["fixtureCohorts"])==4
            observation["complete40"]=complete and all(row["complete10"] for row in observation["fixtureCohorts"].values())
            complete=observation["complete40"]
            observation["nativeAcceptance"]=bool(r.get("nativeExit")==0 and complete
                and counts["passedTests"]==40 and counts["failedTests"]==counts["skippedTests"]==0)
            if type(counts["totalTestCount"]) is int:
                r["tests_run"]=counts["totalTestCount"]
        attachments=phase/"native-attachments"
        assert not os.path.lexists(attachments)
        row,out,err=command("xcresult-attachments",["/usr/bin/xcrun","xcresulttool","export",
            "attachments","--path",str(result_path),"--output-path",str(attachments)],60)
        observation["attachmentExportExit"]=row["exit"]
        observation["attachmentExport"]=tree(attachments)
        observation["originalXCResultRetainedForWitnessReadback"]=True
        observation["exportedWitnessContentQualified"]=False
    r["actualCases"]=observation
    r["nativeAcceptance"]=observation["nativeAcceptance"]
    put(phase/"actual-cases.json",observation)
    save()
    return observation



def seal_complete_phase():
    assert all(current_child_closure(label,p).get("historicallyClosed",False) for label,p in children)
    if os.path.lexists(WORK):
        assert {p.name for p in WORK.iterdir()} <= {".anytypecore-cohort40-owner.json","source","cache"}
        if os.path.lexists(WORK/".anytypecore-cohort40-owner.json"):
            owner_raw=regular(WORK/".anytypecore-cohort40-owner.json")
            with (phase/"workspace-owner-before-seal.json").open("xb") as handle: handle.write(owner_raw)
    if leasepath is not None and os.path.lexists(leasepath):
        lease_raw=regular(leasepath)
        with (phase/"native-lease-before-seal.json").open("xb") as handle: handle.write(lease_raw)
    payloads={"original-source":WORK/"source","original-private-cache":WORK/"cache"}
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
    manifest={"schema":"pinkha.anytypecore-cohort40-complete-native-custody/1","attempt":spec["attempt"],
        "source":spec["source"],"controllerSHA256":r["controllerSHA256"],"specSHA256":r["specSHA256"],
        "trees":manifests,"members":member_count,"actualCases":r.get("actualCases"),
        "nativeExit":r.get("nativeExit"),"allExistingSelectedRootsRetained":True,
        "mutableReceiptOutsidePacket":True,"terminalLeaseAndOwnerOutsidePacket":True,
        "metadataRestoreQualification":False,
        "sourceDirectoryPresent":os.path.lexists(WORK/"source"),
        "cacheDirectoryPresent":os.path.lexists(WORK/"cache"),
        "originalSource72Materialized":r.get("sourceBefore",{}).get("fileCount")==72,
        "nativeDispatched":r["nativeDispatched"],"retainedRoots":sorted(manifests)}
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







def validate_controls(args):
    global spec,allocation,inputs,accounting,initial_allocated,package,phase,leasepath
    assert socket.gethostname()==EXPECTED_HOST and os.getuid()==501 and os.uname().machine=="arm64"
    assert os.getpgrp()==os.getpid(), "Explicit own controller session required"
    assert P(__file__).absolute()==P(__file__).resolve() and not P(__file__).is_symlink()
    assert control==CONTROL
    for p in (P("/Users/m1"),P("/Users/m1/builds"),control.parent,control,control/"inputs",
              LEDGER,LEDGER/"leases",LEDGER/"locks"):
        st=p.lstat()
        assert stat.S_ISDIR(st.st_mode) and not p.is_symlink() and p.resolve()==p and st.st_uid==501
    spec_path=P(args.spec); allocation_path=P(args.allocation)
    assert spec_path==control/"native-spec.json" and allocation_path==control/"root-allocation.json"
    spec_raw=regular(spec_path); allocation_raw=regular(allocation_path)
    assert hashlib.sha256(spec_raw).hexdigest()==args.spec_sha256
    assert hashlib.sha256(allocation_raw).hexdigest()==args.allocation_sha256
    spec=json.loads(spec_raw); allocation=json.loads(allocation_raw)
    controller_raw=regular(P(__file__)); controller_sha=hashlib.sha256(controller_raw).hexdigest()
    assert spec["schema"]=="pinkha.anytypecore-cohort40-native-spec/1"
    assert spec["status"]=="SOURCE_ONLY_REQUIRES_SEPARATE_ROOT_GRANT"
    assert COHORT in ("baseline","candidate")
    expected_source=BASELINE_SOURCE if COHORT=="baseline" else CANDIDATE_SOURCE
    other_source=CANDIDATE_SOURCE if COHORT=="baseline" else BASELINE_SOURCE
    assert spec["controllerSHA256"]==controller_sha and spec["source"]==expected_source
    assert spec["otherSourceNotAuthorized"]==other_source
    assert spec["cohort"]==COHORT and spec["methods"]==40
    assert spec["work"]==str(WORK) and spec["control"]==str(control) and spec["host"]==EXPECTED_HOST
    assert spec["destination"]==DESTINATION and spec["jobs"]==1 and spec["simulator"] is False
    assert (spec["nativeDiskBytes"],spec["nativeMemoryBytes"])==(OWN_DISK,OWN_MEMORY)
    assert (spec["sourceDiskBytes"],spec["sourceMemoryBytes"])==(SOURCE_DISK,SOURCE_MEMORY)
    assert spec["attempt"]==ATTEMPT
    assert allocation["schema"]=="pinkha.anytypecore-cohort40-root-native-allocation/1"
    assert allocation["authorized"] is True and allocation["attempts"]==1
    assert re.fullmatch("[0-9a-f]{64}",allocation["rootAuthorizationReference"])
    assert re.fullmatch("[0-9a-f]{64}",allocation["rootSourceReviewSHA256"])
    for key,expected in {"source":spec["source"],"cohort":COHORT,"methods":40,
            "attempt":spec["attempt"],"controllerSHA256":controller_sha,"specSHA256":args.spec_sha256,
            "host":EXPECTED_HOST,"agent_id":AGENT,"conversation_id":CONVERSATION,
            "nativeDiskBytes":OWN_DISK,"nativeMemoryBytes":OWN_MEMORY}.items():
        assert allocation[key]==expected, "Exact separate Root grant mismatch: "+key
    assert allocation["candidateAuthorized"] is (COHORT=="candidate")
    assert allocation["otherCohortAuthorized"] is False
    if COHORT=="candidate":
        # A future candidate is a separate attempt, bound to a real Root baseline
        # disposition. No expected red result or unobserved baseline is accepted.
        disposition=spec["baselineOutcomeDispositionSHA256"]
        assert re.fullmatch("[0-9a-f]{64}",disposition)
        assert allocation["baselineOutcomeDispositionSHA256"]==disposition
        assert isinstance(json.loads(exact_input("qualified-baseline-disposition.json",disposition)),dict)
    assert set(x["agent_id"] for x in spec["peers"])=={
        ROOT_AGENT,"agent-30674a23edc04dc3b3771c6d255c64dd","agent-8af61d3d52e94198b2d2a0e250635bbb"}
    for peer in spec["peers"]:
        assert peer["conversation_id"]==CONVERSATION
        assert type(peer["diskBytes"]) is int and peer["diskBytes"]>=0
        assert type(peer["memoryBytes"]) is int and peer["memoryBytes"]>=0
    expected_inputs={item["path"]:item for item in spec["inputs"]}
    assert len(expected_inputs)==len(spec["inputs"])
    actual_inputs=tree(control/"inputs")
    assert {name for name,row in actual_inputs.items() if row["type"]!="directory"}==set(expected_inputs)
    for name,item in expected_inputs.items():
        row=actual_inputs[name]
        assert row["type"]=="file" and row["mode"]==0o644
        assert row["size"]==item["bytes"] and row["sha256"]==item["sha256"]
    policy_inputs()
    accounting=load_accounting(); inputs=package_rows()
    original_dependency_map()
    assert not os.path.lexists(WORK), "No original-package workspace or cache reuse"
    evidence=control/"evidence"
    if os.path.lexists(evidence):
        assert evidence.is_dir() and not evidence.is_symlink() and evidence.resolve()==evidence
    else: evidence.mkdir(mode=0o700)
    phase=evidence/spec["attempt"]
    phase.mkdir(mode=0o700)
    package=WORK/"source/Modules/AnytypeCore"
    leasepath=LEDGER/"leases"/("pinkha-next-anytypecore-cohort40-255b921a-"+spec["attempt"]+".json")
    assert not os.path.lexists(leasepath), "No lease replay"
    r.update(attempt=spec["attempt"],source=spec["source"],cohort=COHORT,
        controllerSHA256=controller_sha,specSHA256=args.spec_sha256,
        allocationSHA256=args.allocation_sha256,workspace=str(WORK),phase=str(phase),
        sourceInputCount=72,sourceInputBytes=PACKAGE_BYTES[COHORT],fixtureMethods=40,
        controlsInputCount=len(expected_inputs),originalPackageManifestUnchanged=True,
        wholeOriginalTestTarget="AnytypeCoreTests",otherCohortAuthorized=False)
    for name,raw in (("executed-controller.py",controller_raw),("executed-spec.json",spec_raw),
                     ("root-allocation.json",allocation_raw)):
        with (phase/name).open("xb") as handle: handle.write(raw)
        (phase/name).chmod(0o644)
    initial_allocated=allocated_owned_bytes()
    assert initial_allocated<=SOURCE_DISK, "New controls exceed announced source allowance"
    save()

def original_xcode_command(label, limit):
    assert label in ("original-resolve","original-schemes","original-destinations","original-native40")
    owner=json.loads(regular(WORK/".anytypecore-cohort40-owner.json"))
    assert owner["agent_id"]==AGENT and owner["conversation_id"]==CONVERSATION
    assert owner["attempt"]==spec["attempt"] and owner["source"]==spec["source"]
    verified=[]
    for path in (WORK,WORK/"source",WORK/"source/Modules",package,WORK/"cache",
                 WORK/"cache/derived-data",WORK/"cache/source-packages",WORK/"cache/package-cache"):
        st=path.lstat()
        assert stat.S_ISDIR(st.st_mode) and not path.is_symlink() and path.resolve()==path and st.st_uid==501
        verified.append(str(path))
    # The existing command lifecycle still owns one retained process object.
    # A same-PID exec changes only cwd before invoking the genuine xcodebuild.
    chdir_exec="import os,sys; os.chdir(sys.argv[1]); os.execvpe(sys.argv[2],sys.argv[2:],os.environ)"
    argv=[sys.executable,"-c",chdir_exec,str(package),str(DEV/"usr/bin/xcodebuild"),*xcode_arguments(label)]
    previous=env["GIT_ALLOW_PROTOCOL"]; assert previous=="https"
    r.setdefault("originalXcodeCommands",{})[label]={"argv":argv,"cwd":str(package),
        "samePIDCwdExec":True,"verifiedPrivatePaths":verified,"protocols":["https","file"],
        "hostOrGlobalGitConfigurationChanged":False,"originalManifestUnchanged":True}
    save()
    try:
        # Original SwiftPM may clone its own fresh HTTPS repository through file.
        # Every consumed checkout is subsequently bound to its own cache and pin.
        env["GIT_ALLOW_PROTOCOL"]="https:file"
        return command(label,argv,limit)
    finally:
        env["GIT_ALLOW_PROTOCOL"]=previous

def execute_cohort(args):
    global lease
    validate_controls(args)
    capacity("admission")
    for name in ("pinkha-anytypecore-cohort40-255b921a-workspace.lock",
                 "pinkha-anytypecore-cohort40-255b921a-private-cache.lock",
                 "pinkha-anytypecore-cohort40-255b921a-native.lock"):
        acquire(LEDGER/"locks"/name)
    lease={"schema":"pinkha.anytypecore-cohort40-native-lease/1","agent_id":AGENT,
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
    r["status"]="ORIGINAL_PACKAGE_RESOLUTION"; r["resolveDispatched"]=True; save()
    row,out,err=original_xcode_command("original-resolve",240)
    r["resolveExit"]=row["exit"]; save()
    assert row["exit"]==0, "Actual original package resolution failed; retain all output"
    pin_before=resolved_pin(); r["resolvedPinBefore"]=pin_before
    put(phase/"resolved-pin-before.json",pin_before)
    before=dependency_snapshot("before-native"); r["dependenciesBefore"]=before
    outputs_before=resolver_outputs(); r["resolverOutputsBefore"]=outputs_before
    put(phase/"resolver-outputs-before.json",outputs_before)
    assert source_snapshot()==r["sourceBefore"]
    row,out,err=original_xcode_command("original-schemes",90)
    assert row["exit"]==0, "Original package scheme discovery failed"
    schemes=json.loads(regular(out,8*MIB))
    discovered=[]
    def visit(value):
        if isinstance(value,dict):
            if "schemes" in value and isinstance(value["schemes"],list): discovered.extend(value["schemes"])
            for child in value.values(): visit(child)
        elif isinstance(value,list):
            for child in value: visit(child)
    visit(schemes)
    assert "AnytypeCore" in discovered, "Actual original AnytypeCore scheme is mandatory"
    r["actualSchemeDiscovery"]=schemes
    row,out,err=original_xcode_command("original-destinations",90)
    assert row["exit"]==0
    destination_text=regular(out,8*MIB).decode("utf-8","replace")
    matching=[line for line in destination_text.splitlines()
              if "Mac Catalyst" in line and "00006020-001C403E2233C01E" in line and "arm64" in line]
    assert matching, "Actual original hardware Catalyst destination is mandatory"
    r["actualDestinationLines"]=matching
    assert resolved_pin()==pin_before and resolver_outputs()==outputs_before
    assert source_snapshot()==r["sourceBefore"]
    capacity("preNativeAdmission")
    r.update(status="NATIVE_RUNNING",nativeDispatched=True,tests_run=None)
    save()
    row,out,err=original_xcode_command("original-native40",900)
    r["nativeExit"]=row["exit"]; save()
    actual_cases()
    after=dependency_snapshot("after-native")
    outputs_after=resolver_outputs()
    pin_after=resolved_pin()
    assert after==before, "Complete original dependency files or provenance changed"
    assert outputs_after==outputs_before, "Actual original resolver artifacts or state changed"
    assert pin_after==pin_before, "Actual original three-pin lock changed"
    assert source_snapshot()==r["sourceBefore"], "Original whole-module source changed"
    r.update(sourceStable=True,dependenciesStable=True,resolverOutputsStable=True,
             originalPinStable=True,sourceAndDependencyProofComplete=True)
    put(phase/"resolver-outputs-after.json",outputs_after)
    put(phase/"resolved-pin-after.json",pin_after)
    put(phase/"source-after.json",source_snapshot())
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
        if row["label"]=="original-native40" and "exit" in row: r["nativeExit"]=row["exit"]
        if row["label"]=="original-resolve" and "exit" in row: r["resolveExit"]=row["exit"]
    if phase is None:
        assert not children
        r.update(status="NO_DISPATCH_BEFORE_PHASE_CREATION",finishedAt=now(),exit=75)
        return 75
    try:
        if package is not None and os.path.lexists(package):
            try:
                r["sourceAfter"]=source_snapshot()
                r["sourceStable"]=r["sourceAfter"]==r.get("sourceBefore")
                put(phase/"source-after-final.json",r["sourceAfter"])
            except BaseException as source_error:
                r["sourceStable"]=False; r["sourceAfterError"]=repr(source_error)
        put(phase/"execution-receipt-before-seal.json",r)
        if all_closed:
            try:
                seal_complete_phase()
                r["custodyComplete"]=True
            except BaseException as custody_error:
                r["custodyComplete"]=False; r["custodyError"]=repr(custody_error)
        else: r["custodyComplete"]=False
    except BaseException as final_error:
        r["finalEvidenceError"]=repr(final_error); r["custodyComplete"]=False
    r["cacheReuseSafe"]=bool(all_closed and r.get("custodyComplete") and r.get("sourceStable")
        and r.get("dependenciesStable") and r.get("resolverOutputsStable")
        and r.get("originalPinStable") and r.get("sourceAndDependencyProofComplete"))
    native_exit=r.get("nativeExit")
    if not all_closed: exit_code=125; status="CLOSURE_PENDING"
    elif error is not None:
        exit_code=75 if not r["nativeDispatched"] and not r.get("resolveDispatched") else 1
        status="ACTUAL_PHASE_FAILURE_RETAINED"
    elif not r.get("custodyComplete") or not r.get("sourceStable") or not r.get("dependenciesStable"):
        exit_code=1; status="CUSTODY_OR_SOURCE_QUALIFICATION_FAILED"
    elif native_exit==0 and r.get("nativeAcceptance"):
        exit_code=0; status="ACTUAL_CORE40_"+COHORT.upper()+"_PASS_ALL_CUSTODY_CLOSED"
    elif native_exit is not None and native_exit!=0:
        exit_code=native_exit if isinstance(native_exit,int) and 0<native_exit<126 else 125
        status="ACTUAL_CORE40_"+COHORT.upper()+"_RESULT_RETAINED_ALL_CUSTODY_CLOSED"
    else:
        exit_code=1; status="ACTUAL_NATIVE_OUTPUT_NOT_QUALIFIED_AS40"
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
            r["finishedLeaseSHA256"]=sha(leasepath)
        owner_path=WORK/".anytypecore-cohort40-owner.json"
        if os.path.lexists(owner_path):
            owner=json.loads(regular(owner_path))
            assert owner["agent_id"]==AGENT and owner["conversation_id"]==CONVERSATION
            assert owner["attempt"]==spec["attempt"] and owner["source"]==spec["source"]
            owner.update(cacheReuseSafe=r["cacheReuseSafe"],phaseFinished=all_closed,
                         receipt=str(phase/"receipt.json"),archive=r.get("completeCustody"))
            put(owner_path,owner)
            r["terminalWorkspaceOwnerSHA256"]=sha(owner_path)
        save()
    except BaseException as write_error:
        r["terminalWriteError"]=repr(write_error)
        # Attempt a separate immutable failure record without replacing original output.
        try:
            path=phase/"terminal-write-error.json"
            with path.open("x") as handle:
                json.dump({"error":repr(write_error),"at":now(),"receipt":r},handle,sort_keys=True)
                handle.write("\n"); handle.flush(); os.fsync(handle.fileno())
        except BaseException:
            pass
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
    signal.alarm(2100)
    error=None
    try:
        execute_cohort(args)
    except BaseException as caught:
        error=caught
        r["traceback"]=traceback.format_exc()
    exit_code=close_phase(error)
    signal.alarm(0)
    print(json.dumps({"status":r.get("status"),"exit":exit_code,"phase":str(phase) if phase else None,
        "tests_run":r["tests_run"],"nativeAcceptance":r["nativeAcceptance"],
        "allActualChildrenClosed":r["allActualChildrenClosed"],"custodyComplete":r.get("custodyComplete"),
        "cacheReuseSafe":r["cacheReuseSafe"],"error":r.get("error"),
        "terminalWriteError":r.get("terminalWriteError")}))
    raise SystemExit(exit_code)

if __name__=="__main__":
    main()

