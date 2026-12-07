#!/usr/bin/env python3
"""Freeze the exact Media baseline and read its original SDK closure.

SOURCE-ONLY PROPOSAL. A separately hashed explicit Root source-stage allocation
is required before this script creates a source workspace. This script neither
imports nor executes the generator, compiler, test runner, SDK image or device.
The source and original SDK owners are never released by this finite phase.
"""
import argparse
import datetime
import fcntl
import hashlib
import json
import os
from pathlib import Path as P
import re
import resource
import shutil
import signal
import socket
import stat
import subprocess
import sys
import time
import traceback

MIB, GIB = 1024**2, 1024**3
AGENT = "agent-3f0aa566e5f5467cb3a39b8f30884658"
CONVERSATION = "conv-255b921ab603498188a57fe1ea49dfdb"
RUN = "chat-f5a7a372d31b4181a25a185af4a8ccc8"
ROOT_AGENT = "agent-47d24eb4e77347f6a89ad79ed46edd17"
EXPECTED_HOST = "b9c3396a-d75c-4700-870e-9cb7387c97ae"
HOME_POLICY_SHA = "0638a5b2a5d5d52aa3c8f7ebe53e87af1fc16eea2e02d9c485c032f36814ef7b"
WORK = P("/Users/m1/builds/pinkha-next-media-cache-heating-255b921a")
CONTROL_ROOT = P("/Users/m1/builds/pinkha-next-media-source-controls-255b921a")
PRODUCER = P("/Users/m1/builds/otz-integration-sdk-82e3b3e5")
PRODUCER_REPOSITORY = PRODUCER/"original-editor-producer"
DIST = PRODUCER/"original-editor-producer/build/application50b-debug02-work/distribution"
LEDGER = P("/Users/m1/.local/state/mac-storage")
DEV = P("/Applications/Xcode_27.2.app/Contents/Developer")
SOURCE = "d2d747e40f3bf58d5a28ca019a1c1991831b10a1"
MANIFEST_SHA = "1d9ca5a54c3776e3a112e763c52f6eb4998b2ce46a5d778baa45e856f061dc41"
SDK_CONTRACT_SHA = "6accf39b3aa78a9340166d1df043266dde76a5bbde73cf9308bf16d18aaa9f51"
RECIPE_SHA = "cf21bbdd85e82a2a12744c688a5f7fd47e0a3aab7668a408f6df2cea519a4649"
BINDING_SHA = "a2fac01466430bfaeb9c5f69de372fb4ed49ec6506e7ad8a0b92a25eaf745677"
NATIVE_CONTROLLER_SHA = "80c599261a4110e8f11c637e0207ce647b8ff2707833b934a436a974b434b92d"
SUPERVISOR_SHA = "0fdc9f5d0bd8600d8007697e1dd998290b545799adc3374a6f18cf428323726c"
OWN_DISK = OWN_MEMORY = 0
SOURCE_DISK, SOURCE_MEMORY = 64*MIB, 256*MIB
ROOT_DISK, ROOT_MEMORY = 256*MIB, 256*MIB
START = time.monotonic()
DEADLINE = START + 600
HARD_DEADLINE = START + 660
HANDLED = {signal.SIGALRM, signal.SIGHUP, signal.SIGINT, signal.SIGTERM}
finalizing = False
cancel_requested = None
children, locks = [], []
retired_popen_identities = {}
child_rows = {}
phase = lease = leasepath = None
repo = WORK/"source"
small_number = 0
budget_last = 0.0
budget_highwater = {"allocatedBytes":0,"selfMaxRSSBytes":0,"childMaxRSSBytes":0,
                    "conservativeHighWaterSumBytes":0}
r = {"schema":"pinkha.original-media-source-stage-controller/1",
     "agent_id":AGENT,"conversation_id":CONVERSATION,"run":RUN,
     "sourceSHA":SOURCE,"status":"SOURCE_PREFLIGHT","commands":[],
     "nativeTests":0,"compilerCommands":0,"generatorInvocations":0,"deviceActions":0,
     "controllerSHA256":NATIVE_CONTROLLER_SHA,"supervisorSHA256":SUPERVISOR_SHA,
     "controller_pid":os.getpid(),"controller_pgid":os.getpgid(0),
     "allActualChildrenClosed":False,"sourceStable":False,
     "originalSDKOwnerReleased":False,"currentManagedT2OrAppAcceptance":False,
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

def capacity(label):
    live = []
    terminal = []
    for path in sorted((LEDGER / "leases").glob("*.json")):
        if path == leasepath:
            continue
        raw = path.read_bytes()
        v = json.loads(raw)
        assert isinstance(v, dict), "Unknown lease schema"
        lifecycle_key = "state"
        lifecycle_value = v.get("state")
        state = lifecycle_value.strip().lower() if isinstance(lifecycle_value, str) else None
        closure_state = v.get("closure_state")
        closure_state = closure_state.strip().lower() if isinstance(closure_state, str) else closure_state
        identity = {"path": str(path), "sha256": hashlib.sha256(raw).hexdigest(),
                    "lifecycle_key": lifecycle_key, "lifecycle_value": lifecycle_value}
        # Original canonical manager612cb6 owns finite-phase lifecycle in state,
        # independently of success/failure business status. No owner release.
        if (state == "finished" and not v.get("closure_pending", False)
                and closure_state not in ("pending", "unverified")):
            terminal.append({**identity, "classification": "explicit_finished_finite_phase",
                             "business_status": v.get("status"),
                             "closure_state": v.get("closure_state"),
                             "closure_pending": v.get("closure_pending"),
                             "queryRestorationPending": v.get("queryRestorationPending"),
                             "ownerAndUIObligationsReleased": False})
            continue
        disk_keys = ["estimate_incremental_bytes", "diskBudgetBytes", "incremental_bytes",
                     "estimatedIncrementalBytes", "estimated_incremental_bytes"]
        memory_keys = ["estimate_memory_bytes", "estimate_incremental_memory_bytes",
                       "memoryBudgetBytes", "memory_bytes", "ram_bytes",
                       "estimatedMemoryBytes", "estimated_memory_bytes"]
        disks = [v[k] for k in disk_keys if k in v and v[k] is not None]
        memories = [v[k] for k in memory_keys if k in v and v[k] is not None]
        assert all(isinstance(n, int) and not isinstance(n, bool) and n >= 0
                   for n in disks + memories), "Invalid resource alias"
        disk = max(disks) if disks else None
        memory = max(memories) if memories else None
        live.append({**identity, "lease": v, "disk": disk, "memory": memory,
                     "disk_aliases_present": [k for k in disk_keys if k in v],
                     "memory_aliases_present": [k for k in memory_keys if k in v],
                     "missing_disk": "UNKNOWN, not zero" if disk is None else None,
                     "missing_memory": "UNKNOWN, not zero" if memory is None else None,
                     "matches_root_peer": v.get("agent_id") == ROOT_AGENT and
                                          v.get("conversation_id") == CONVERSATION,
                     "original_sdk_overlap": (str(v.get("workspace", "")) ==
                         "/Users/m1/builds/otz-integration-sdk-82e3b3e5" or
                         str(v.get("workspace", "")).startswith(
                         "/Users/m1/builds/otz-integration-sdk-82e3b3e5/"))})
    matched_root_disk = sum(x["disk"] or 0 for x in live if x["matches_root_peer"])
    matched_root_memory = sum(x["memory"] or 0 for x in live if x["matches_root_peer"])
    root_disk_addition = max(0, ROOT_DISK-matched_root_disk)
    root_memory_addition = max(0, ROOT_MEMORY-matched_root_memory)
    pressure = run(["memory_pressure", "-Q"])
    match = re.search(r"System-wide memory free percentage:\s*(\d+(?:\.\d+)?)%", pressure)
    assert match
    total = int(run(["sysctl", "-n", "hw.memsize"]))
    available = int(total * float(match.group(1)) / 100)
    # Mac2 original App's announced ten-GiB future reservation stays protected.
    # Its closed phases do not release ownership or invent an unreported RAM value.
    disk_required = OWN_DISK + SOURCE_DISK + (10 + 4) * GIB + root_disk_addition + sum(x["disk"] or 0 for x in live)
    memory_required = OWN_MEMORY + SOURCE_MEMORY + 2 * GIB + root_memory_addition + sum(x["memory"] or 0 for x in live)
    observation = {
        "at": now(), "free_disk": shutil.disk_usage("/System/Volumes/Data").free,
        "memory_pressure": pressure, "available_memory_estimate": available,
        "own_disk": OWN_DISK, "own_memory": OWN_MEMORY,
        "original_app_future_disk": 10 * GIB, "os_disk": 4 * GIB,
        "dynamic_os_memory": 2 * GIB, "root_source_disk": ROOT_DISK, "root_source_memory": ROOT_MEMORY,
        "own_source_disk":SOURCE_DISK,"own_source_memory":SOURCE_MEMORY,
        "live_allocations": live, "terminal_lease_classification": terminal,
        "root_peer_deduplication": {"agent_id": ROOT_AGENT, "conversation_id": CONVERSATION,
                                   "matched_disk": matched_root_disk, "matched_memory": matched_root_memory,
                                   "additional_disk": root_disk_addition, "additional_memory": root_memory_addition},
        "required_disk": disk_required, "required_memory": memory_required,
        "optional_unknown_memory": "Preserved as unknown; actual available memory plus all explicit positive pending estimates apply under canonical policy.",
        "process_counts": "Diagnostic only; no numerical headcount/load/simulator gate",
    }
    r[label] = observation
    save()
    assert not any(x["original_sdk_overlap"] for x in live), "NO_DISPATCH: original SDK/App owner has a nonterminal or unresolved allocation"
    assert all(x["disk"] is not None for x in live), "NO_DISPATCH: unresolved nonterminal disk forecast retained; no zero-growth assumption"
    assert observation["free_disk"] > disk_required, "NO_DISPATCH: actual original hosted phase disk does not fit"
    assert available > memory_required, "NO_DISPATCH: actual original hosted phase memory does not fit"

def interrupted(signum,frame):
    global cancel_requested
    if cancel_requested is None:
        cancel_requested = int(signum)
    r.setdefault("cooperativeCancellationSignals",[]).append({"signal":int(signum),"at":now(),
                                                            "duringCleanup":finalizing})

def phase_signature(objects, target, isa):
    result = []
    for phase_id in target["buildPhases"]:
        phase = objects[phase_id]
        if phase["isa"] != isa:
            continue
        rows = []
        for build_id in phase["files"]:
            build = objects[build_id]
            assert build["isa"] == "PBXBuildFile" and "productRef" not in build
            ref = objects[build["fileRef"]]
            rows.append({"fileRef": build["fileRef"], "path": ref["path"],
                         "name": ref.get("name"), "settings": build.get("settings")})
        result.append({"id": phase_id, "isa": isa, "name": phase.get("name"),
                       "dstPath": phase.get("dstPath"),
                       "dstSubfolderSpec": phase.get("dstSubfolderSpec"),
                       "files": rows, "shellScript": phase.get("shellScript")})
    return result


def plain_exact(path, expected=None, maximum=4*MIB):
    path = P(path)
    before = path.lstat()
    assert stat.S_ISREG(before.st_mode) and not path.is_symlink()
    assert path.resolve() == path and before.st_uid == 501
    assert 0 <= before.st_size <= maximum
    raw = path.read_bytes()
    after = path.lstat()
    assert (before.st_dev,before.st_ino,before.st_size,before.st_mtime_ns,before.st_ctime_ns) == (
        after.st_dev,after.st_ino,after.st_size,after.st_mtime_ns,after.st_ctime_ns)
    if expected is not None:
        assert hashlib.sha256(raw).hexdigest() == expected, str(path)
    return raw

def safe_directory(path):
    path = P(path)
    assert path.is_dir() and not path.is_symlink() and path.resolve() == path
    assert path.lstat().st_uid == 501
    return path

def node_signature(st):
    return [st.st_dev,st.st_ino,st.st_mode,st.st_uid,st.st_gid,st.st_size,
            st.st_mtime_ns,st.st_ctime_ns]

def allocated_owned_bytes():
    total = count = 0
    seen = set()
    for root in [control, WORK]:
        if not os.path.lexists(root):
            continue
        assert root.is_dir() and not root.is_symlink() and root.resolve() == root
        for directory, ds, fs in os.walk(root, followlinks=False):
            ds.sort(); fs.sort()
            for p in [P(directory),*[P(directory)/n for n in fs],
                      *[P(directory)/n for n in ds if (P(directory)/n).is_symlink()]]:
                count += 1
                assert count <= 50000, "Owned source/control inventory bound exceeded"
                st = p.lstat()
                key = (st.st_dev,st.st_ino)
                if key not in seen:
                    total += st.st_blocks*512
                    seen.add(key)
    return total

def observe_budget(label, force=False):
    global budget_last
    at = time.monotonic()
    if not force and at-budget_last < 0.5:
        return
    budget_last = at
    disk = allocated_owned_bytes()
    self_peak = int(resource.getrusage(resource.RUSAGE_SELF).ru_maxrss)
    child_peak = int(resource.getrusage(resource.RUSAGE_CHILDREN).ru_maxrss)
    # These are kernel high-water observations, not simultaneous physical RSS.
    # A 24 MiB envelope allowance remains inside the announced 256 MiB source total.
    observed = self_peak + child_peak + 24*MIB
    budget_highwater["allocatedBytes"] = max(budget_highwater["allocatedBytes"],disk)
    budget_highwater["selfMaxRSSBytes"] = max(budget_highwater["selfMaxRSSBytes"],self_peak)
    budget_highwater["childMaxRSSBytes"] = max(budget_highwater["childMaxRSSBytes"],child_peak)
    budget_highwater["conservativeHighWaterSumBytes"] = max(
        budget_highwater["conservativeHighWaterSumBytes"],observed)
    r["budgetObservations"] = {**budget_highwater,"latestLabel":label,
        "childRSSCaveat":"RUSAGE_CHILDREN covers reaped children; no sampled simultaneous physical-peak claim.",
        "announcedDiskBytes":SOURCE_DISK,"announcedMemoryBytes":SOURCE_MEMORY}
    assert disk <= SOURCE_DISK, "Actual owned source/control disk exceeded its source allocation"
    assert observed <= SOURCE_MEMORY, "Observed own kernel high-water sum exceeded its source allocation"

def git_at(root, *arguments, timeout=30):
    argv = ["/usr/bin/git","-c","core.hooksPath=/dev/null","-c","gc.auto=0",
            "-c","maintenance.auto=false","-c","core.fsmonitor=false",
            "-c","core.autocrlf=false","-C",str(root),*arguments]
    if P(root) == PRODUCER_REPOSITORY:
        argv = ["/usr/bin/env","GIT_NO_LAZY_FETCH=1","GIT_ALLOW_PROTOCOL=",
                argv[0],"-c","protocol.allow=never",*argv[1:]]
    return run(argv,timeout)

def original_ownership(label):
    row,out,err = command("original-processes-"+label,
        ["/bin/ps","-axo","pid=,comm=,command="],15)
    assert row["exit"] == 0 and out.stat().st_size <= 8*MIB
    selected = []
    for line in out.read_text().splitlines():
        parts = line.strip().split(None,2)
        if len(parts) != 3 or not parts[0].isdigit():
            continue
        if str(PRODUCER) not in parts[2]:
            continue
        selected.append({"pid":int(parts[0]),"executable":parts[1],
                         "protectedProducerPathInArguments":True,
                         "argumentSHA256":hashlib.sha256(parts[2].encode()).hexdigest()})
    r["originalOwnership_"+label] = {"at":now(),"selected":selected,
        "priorHeartbeat":spec["historicalOriginalOwner"],
        "oldHeartbeatOrPIDAbsenceReleasesOwner":False,"processCountIsAdmissionGate":False}
    save()
    assert not selected, "NO_DISPATCH: original producer has current execution"
    # The canonical capacity reader also retains actual nonterminal producer-root
    # allocations. This additional exact workspace check prevents a second owner.
    live = r["capacity_"+label]["live_allocations"]
    assert not any(str(x["lease"].get("workspace","")) == str(WORK) or
                   str(x["lease"].get("workspace","")).startswith(str(WORK)+"/")
                   for x in live), "NO_DISPATCH: own source root already has an active owner"

def protected_producer_snapshot(label):
    assert PRODUCER_REPOSITORY.is_dir() and PRODUCER_REPOSITORY.resolve() == PRODUCER_REPOSITORY and not PRODUCER_REPOSITORY.is_symlink()
    gdir = P(git_at(PRODUCER_REPOSITORY,"rev-parse","--absolute-git-dir"))
    common_text = git_at(PRODUCER_REPOSITORY,"rev-parse","--git-common-dir")
    common = P(common_text) if P(common_text).is_absolute() else PRODUCER_REPOSITORY/common_text
    common = common.resolve()
    assert gdir.is_dir() and gdir.resolve() == gdir and common.is_dir()
    values = {"HEAD":git_at(PRODUCER_REPOSITORY,"rev-parse","HEAD"),
              "symbolicHEAD":git_at(PRODUCER_REPOSITORY,"rev-parse","--symbolic-full-name","HEAD"),
              "refs":git_at(PRODUCER_REPOSITORY,"show-ref","--head")}
    row,out,err = command("producer-status-"+label,
        ["/usr/bin/env","GIT_NO_LAZY_FETCH=1","GIT_ALLOW_PROTOCOL=",
         "/usr/bin/git","-c","protocol.allow=never","-c","core.fsmonitor=false",
         "-C",str(PRODUCER_REPOSITORY),"status","--porcelain=v1","-z","--untracked-files=no"],30)
    assert row["exit"] == 0 and out.stat().st_size <= 8*MIB
    values["trackedStatus"] = {"bytes":out.stat().st_size,"sha256":sha(out)}
    assert values["HEAD"] == sdk_contract["source"], "Protected original f34 producer changed"
    files = {}
    for p in sorted(set([gdir/"HEAD",gdir/"index",gdir/"config",
                         common/"config",common/"packed-refs"])):
        if not os.path.lexists(p):
            files[str(p)] = {"present":False}
            continue
        before = p.lstat()
        assert stat.S_ISREG(before.st_mode) and not p.is_symlink() and p.resolve() == p
        files[str(p)] = {"present":True,"bytes":before.st_size,"sha256":sha(p),
                         "signature":node_signature(before)}
        assert node_signature(p.lstat()) == node_signature(before)
    assert not os.path.lexists(gdir/"index.lock")
    value = {"root":str(PRODUCER_REPOSITORY),"gitDir":str(gdir),"commonDir":str(common),
             "values":values,"files":files,"trackedCleanRequired":False,
             "untrackedOriginalSourceTouched":False}
    put(phase/("protected-producer-"+label+".json"),value)
    return value

def read_sdk_tree(root, confinement):
    safe_directory(root)
    paths = [root]
    for directory,ds,fs in os.walk(root,followlinks=False):
        remaining()
        ds.sort();fs.sort()
        paths.extend(P(directory)/n for n in ds+fs)
        assert len(paths) <= 50000, "Bounded original SDK tree inventory exceeded"
    rows = {}
    for p in sorted(set(paths)):
        remaining()
        before = p.lstat()
        row = {"uid":before.st_uid,"gid":before.st_gid,
               "mode":stat.S_IMODE(before.st_mode),"signature":node_signature(before)}
        if stat.S_ISDIR(before.st_mode):
            assert not p.is_symlink()
            row["type"] = "directory"
        elif stat.S_ISLNK(before.st_mode):
            assert p.resolve().is_relative_to(confinement)
            row.update(type="symlink",target=os.readlink(p))
        elif stat.S_ISREG(before.st_mode):
            row.update(type="file",bytes=before.st_size,sha256=sha(p))
        else:
            raise AssertionError("Unsupported original SDK node: "+str(p))
        assert node_signature(p.lstat()) == node_signature(before), str(p)
        rows[str(p.relative_to(root))] = row
    return rows

def original_sdk_snapshot(label):
    safe_directory(DIST)
    assert sha(DIST/"QUALIFICATION.json") == sdk_contract["qualificationSHA256"]
    assert sha(DIST/sdk_contract["module"]["path"]) == sdk_contract["module"]["sha256"]
    result = {"distribution":str(DIST),"originalF34Source":sdk_contract["source"],
              "qualification":{},"host":{},"trees":{},"counts":{"trees":0,"nodes":0,"files":0,"regularBytes":0}}
    q = DIST/"QUALIFICATION.json"
    qb = q.lstat()
    assert stat.S_ISREG(qb.st_mode) and not q.is_symlink() and q.resolve() == q
    result["qualification"] = {"bytes":qb.st_size,"sha256":sha(q),"signature":node_signature(qb)}
    assert node_signature(q.lstat()) == node_signature(qb)
    for item in sdk_contract["host"]:
        p = P(item["path"])
        raw = plain_exact(p,item["sha256"])
        assert len(raw) == item["bytes"]
        result["host"][str(p)] = {"bytes":len(raw),"sha256":item["sha256"],
                                 "signature":node_signature(p.lstat())}
    for name in sdk_contract["requiredCompleteTrees"]:
        root = DIST/name
        assert root.resolve().is_relative_to(DIST)
        rows = read_sdk_tree(root,DIST)
        result["trees"][name] = rows
        result["counts"]["trees"] += 1
        result["counts"]["nodes"] += len(rows)
        result["counts"]["files"] += sum(v["type"]=="file" for v in rows.values())
        result["counts"]["regularBytes"] += sum(v.get("bytes",0) for v in rows.values())
        assert result["counts"]["nodes"] <= 50000
        observe_budget("original-sdk-"+label)
    assert result["counts"]["trees"] == 106
    put(phase/("sdk-full-"+label+".json"),result)
    r["sdk_"+label] = {"path":str(phase/("sdk-full-"+label+".json")),
                        "sha256":sha(phase/("sdk-full-"+label+".json")),"counts":result["counts"]}
    save()
    return result

def verify_original_host_graph():
    p = P(recipe["original_project"]["path"])
    graph = json.loads(run(["/usr/bin/plutil","-convert","json","-o","-",str(p)],30))
    objects = graph["objects"]
    project = objects[graph["rootObject"]]
    assert project["isa"] == "PBXProject" and len(project["targets"]) == 1
    assert not project.get("packageReferences")
    assert not any(x.get("isa") in ["PBXShellScriptBuildPhase","XCRemoteSwiftPackageReference",
                   "XCLocalSwiftPackageReference","XCSwiftPackageProductDependency"] for x in objects.values())
    host = objects[project["targets"][0]]
    assert host["isa"] == "PBXNativeTarget" and host["name"] == "OriginalEditorConsumer"
    assert host["productType"] == "com.apple.product-type.application"
    assert not host.get("dependencies") and not host.get("packageProductDependencies")
    actual = []
    for isa,count in [("PBXResourcesBuildPhase",60),("PBXFrameworksBuildPhase",41),
                      ("PBXCopyFilesBuildPhase",41)]:
        rows = phase_signature(objects,host,isa)
        assert rows == [p for p in recipe["original_phases"] if p["isa"] == isa]
        assert len(rows) == 1 and len(rows[0]["files"]) == count
        actual.extend(rows)
    assert [x["fileRef"] for x in actual[1]["files"]] == [x["fileRef"] for x in actual[2]["files"]]
    assert all(x["settings"] is None for x in actual[2]["files"])
    assert str(actual[2]["dstSubfolderSpec"]) == "10"
    configs = objects[host["buildConfigurationList"]]["buildConfigurations"]
    debug = [objects[x] for x in configs if objects[x]["name"] == "Debug"]
    assert len(debug) == 1 and debug[0]["buildSettings"] == recipe["original_debug_settings"]
    sources = phase_signature(objects,host,"PBXSourcesBuildPhase")
    assert len(sources) == 1 and len(sources[0]["files"]) == 1
    assert P(sources[0]["files"][0]["path"]).name == "ConsumerApp.swift"
    value = {"frameworkLinks":41,"unalteredFrameworkEmbeds":41,"resources":60,
             "exactOriginalPhases":actual,"exactDebugSettings":debug[0]["buildSettings"],
             "originalHostSourceFiles":sources,"generatedTargets":0,"hostLaunched":False}
    put(phase/"original-host-graph-read.json",value)
    return value

def verify_git_chain():
    assert git_at(repo,"rev-parse","HEAD") == SOURCE
    assert git_at(repo,"rev-parse","HEAD^{tree}") == manifest["sourceTree"]
    assert git_at(repo,"rev-list","--count",SOURCE) == "6"
    for expected in manifest["commitChain"]:
        raw = git_at(repo,"cat-file","commit",expected["sha"])
        lines = raw.splitlines()
        assert lines[0] == "tree "+expected["tree"]
        parents = [line[7:] for line in lines[1:] if line.startswith("parent ")]
        assert parents == expected["parents"], expected["sha"]
    git_at(repo,"merge-base","--is-ancestor",manifest["baselineProductSource"],SOURCE)
    assert git_at(repo,"config","--get","remote.origin.url") == manifest["repository"]
    assert not os.path.lexists(repo/".git/objects/info/alternates")
    assert git_at(repo,"rev-parse","--absolute-git-dir") == str(repo/".git")
    assert git_at(repo,"rev-parse","--git-common-dir") == ".git"

def source_snapshot(label):
    expected = {x["path"]:x for x in manifest["files"]}
    found, directories = set(), set()
    for directory,ds,fs in os.walk(repo,followlinks=False):
        remaining()
        if P(directory) == repo:
            ds[:] = [d for d in ds if d != ".git"]
        ds.sort();fs.sort()
        for n in ds:
            p = P(directory)/n
            assert not p.is_symlink() and p.resolve() == p and p.lstat().st_uid == 501
            directories.add(str(p.relative_to(repo)))
        for n in fs:
            p = P(directory)/n
            rel = str(p.relative_to(repo))
            assert rel in expected, "Unexpected materialized input: "+rel
            st = p.lstat()
            assert stat.S_ISREG(st.st_mode) and not p.is_symlink() and st.st_uid == 501
            assert p.resolve() == p and not (stat.S_IMODE(st.st_mode)&0o111)
            found.add(rel)
    assert found == set(expected) and len(found) == 61
    wanted_dirs = set()
    for name in expected:
        parent = P(name).parent
        while str(parent) != ".":
            wanted_dirs.add(str(parent));parent=parent.parent
    assert directories == wanted_dirs
    rows = {}
    for name,item in sorted(expected.items()):
        p = repo/name
        raw = plain_exact(p,item["sha256"])
        assert len(raw) == item["bytes"]
        assert hashlib.sha1(b"blob "+str(len(raw)).encode()+b"\0"+raw).hexdigest() == item["gitBlob"]
        rows[name] = {**item,"physicalMode":stat.S_IMODE(p.lstat().st_mode),
                      "signature":node_signature(p.lstat())}
    row,out,err = command("source-git-tree-"+label,
        ["/usr/bin/git","-C",str(repo),"ls-tree","-rz",SOURCE,"--",*sorted(expected)],30)
    assert row["exit"] == 0 and out.stat().st_size <= MIB
    gitrows = {}
    for entry in out.read_bytes().split(b"\0"):
        if not entry:continue
        meta,path = entry.split(b"\t",1)
        mode,kind,oid = meta.decode().split()
        gitrows[path.decode()] = {"mode":mode,"type":kind,"gitBlob":oid}
    assert set(gitrows) == set(expected)
    for path,item in expected.items():
        assert gitrows[path] == {k:item[k] for k in ["mode","type","gitBlob"]}
    assert not git_at(repo,"status","--porcelain=v1","--untracked-files=all")
    verify_git_chain()
    result = {"sourceSHA":SOURCE,"sourceTree":manifest["sourceTree"],"files":rows,
              "filesCount":len(rows),"regularBytes":sum(v["bytes"] for v in rows.values()),
              "compiledServiceFiles":1,"fixtureFiles":1,"fixtureMethods":14,
              "metadataFiles":10,"documentationFiles":48,"repositoryPolicies":1,
              "sourceAdaptations":0,"nativeTests":0}
    put(phase/("source-full-"+label+".json"),result)
    r["source_"+label] = {"path":str(phase/("source-full-"+label+".json")),
                          "sha256":sha(phase/("source-full-"+label+".json")),
                          "filesCount":len(rows),"regularBytes":result["regularBytes"]}
    save()
    return result



parser = argparse.ArgumentParser()
parser.add_argument("--spec",required=True)
parser.add_argument("--spec-sha256",required=True)
parser.add_argument("--allocation",required=True)
parser.add_argument("--allocation-sha256",required=True)
parser.add_argument("--controller-sha256",required=True)
args = parser.parse_args()
# The copied native capacity helper does not access a device in this source phase.
args.phase = "source"
for value in [args.spec_sha256,args.allocation_sha256,args.controller_sha256]:
    assert re.fullmatch("[a-f0-9]{64}",value)
assert sys.platform == "darwin" and socket.gethostname() == EXPECTED_HOST
assert os.getuid() == os.geteuid() == 501
safe_directory(P("/Users/m1"))
safe_directory(P("/Users/m1/builds"))
safe_directory(CONTROL_ROOT)
control = safe_directory(P(__file__).resolve().parent)
assert control.parent == CONTROL_ROOT
assert re.fullmatch("[a-z0-9][a-z0-9-]{1,55}",control.name)
assert P(__file__).name == "freeze_original_media_source.py"
assert hashlib.sha256(plain_exact(__file__)).hexdigest() == args.controller_sha256
assert P(args.spec) == control/"source-stage-spec.json"
assert P(args.allocation) == control/"source-stage-allocation.json"
spec = json.loads(plain_exact(args.spec,args.spec_sha256))
allocation = json.loads(plain_exact(args.allocation,args.allocation_sha256))
assert spec["schema"] == "pinkha.original-media-source-stage-spec/1"
assert spec["status"] == "SOURCE_CONTROLS_FROZEN_NATIVE_UNALLOCATED"
assert spec["sourceSHA"] == SOURCE and spec["host"] == EXPECTED_HOST
assert spec["sourceStageControllerSHA256"] == args.controller_sha256
assert spec["nativeControllerSHA256"] == NATIVE_CONTROLLER_SHA
assert spec["remoteSupervisorSHA256"] == SUPERVISOR_SHA
assert spec["inputManifestSHA256"] == MANIFEST_SHA
assert spec["sdkContractSHA256"] == SDK_CONTRACT_SHA
assert spec["ownDiskBytes"] == SOURCE_DISK and spec["ownMemoryBytes"] == SOURCE_MEMORY
assert spec["nativeTests"] == spec["generatorInvocations"] == spec["deviceActions"] == 0
assert spec["originalAppFutureDiskBytes"] == 10*GIB and spec["osDiskBytes"] == 4*GIB
assert spec["dynamicOSMemoryBytes"] == 2*GIB
assert spec["workSeconds"] == 600 and spec["totalSeconds"] == 660
assert allocation["schema"] == "pinkha.original-media-source-stage-allocation/1"
assert allocation["status"] == "EXPLICIT_ROOT_SOURCE_STAGE_ALLOCATION"
assert allocation["root_agent_id"] == ROOT_AGENT
assert allocation["agent_id"] == AGENT and allocation["conversation_id"] == CONVERSATION
assert allocation["run"] == RUN and allocation["host"] == EXPECTED_HOST
assert allocation["attempt"] == control.name and allocation["sourceSHA"] == SOURCE
assert allocation["sourceStageControllerSHA256"] == args.controller_sha256
assert allocation["sourceStageSpecSHA256"] == args.spec_sha256
assert allocation["inputManifestSHA256"] == MANIFEST_SHA
assert allocation["sdkContractSHA256"] == SDK_CONTRACT_SHA
assert allocation["ownDiskBytes"] == SOURCE_DISK and allocation["ownMemoryBytes"] == SOURCE_MEMORY
assert allocation["nativeTests"] == 0 and allocation["rootAuthorizationReference"]
assert allocation["noGeneratorCompilerOrDevice"] is True
assert hashlib.sha256(plain_exact("/Users/m1/AGENTS.md")).hexdigest() == HOME_POLICY_SHA
manifest = json.loads(plain_exact(control/"public-input-manifest.json",MANIFEST_SHA))
sdk_contract = json.loads(plain_exact(control/"original-sdk-stage-contract.json",SDK_CONTRACT_SHA))
recipe = json.loads(plain_exact(control/"original-runtime-host-recipe.json",RECIPE_SHA))
binding = json.loads(plain_exact(control/"genuine-sdk-source-binding.json",BINDING_SHA))
assert manifest["sourceSHA"] == SOURCE and len(manifest["files"]) == manifest["fileCount"] == 61
assert sum(x["bytes"] for x in manifest["files"]) == manifest["regularBytes"] == 715826
assert len({x["path"] for x in manifest["files"]}) == 61
assert len(manifest["commitChain"]) == 6
assert all(x["type"] == "blob" and x["mode"] == "100644" for x in manifest["files"])
assert len(sdk_contract["requiredCompleteTrees"]) == sdk_contract["treeCount"] == 106
assert sdk_contract["source"] == recipe["source_model"] == binding["original_sdk"]["source"]
assert sdk_contract["distribution"] == str(DIST)
assert sdk_contract["producerRepository"] == str(PRODUCER_REPOSITORY)
assert sdk_contract["originalPhaseEdges"] == recipe["original_phases"]
assert sdk_contract["qualificationSHA256"] == binding["original_sdk"]["qualification_sha256"]
for item in spec["reviewInputs"]:
    assert P(item["name"]).name == item["name"]
    raw = plain_exact(control/"review-inputs"/item["name"],item["sha256"])
    assert len(raw) == item["bytes"]
r.update({"attempt":control.name,"sourceStageControllerSHA256":args.controller_sha256,
          "sourceStageSpecSHA256":args.spec_sha256,"allocationSHA256":args.allocation_sha256,
          "sourceManifestSHA256":MANIFEST_SHA,"sdkContractSHA256":SDK_CONTRACT_SHA,
          "policySHA256":HOME_POLICY_SHA,"sourceStageOnly":True,
          "control":str(control),"workspace":str(WORK),
          "rootAuthorizationReference":allocation["rootAuthorizationReference"],
          "announcedSourceBudget":{"diskBytes":SOURCE_DISK,"memoryBytes":SOURCE_MEMORY},
          "originalF34VsManagedT2Boundary":binding["manifest_boundary"]})
phase = control/"evidence"
assert not os.path.lexists(phase)
phase.mkdir(mode=0o700)
env = dict(os.environ)
removed_git_env = []
for key in ["GIT_DIR","GIT_WORK_TREE","GIT_COMMON_DIR","GIT_INDEX_FILE","GIT_OBJECT_DIRECTORY",
            "GIT_ALTERNATE_OBJECT_DIRECTORIES","GIT_CONFIG_PARAMETERS","GIT_CONFIG_COUNT"]:
    if key in env:
        removed_git_env.append(key)
        env.pop(key)
env.update(GIT_TERMINAL_PROMPT="0",GIT_OPTIONAL_LOCKS="0")
r["removedInheritedGitVariableNames"] = removed_git_env
for sig in HANDLED:
    signal.signal(sig,interrupted)
signal.setitimer(signal.ITIMER_REAL,max(0.01,DEADLINE-time.monotonic()))
save()
source_before = sdk_before = producer_before = None
work_created = False
lease = None
exit_code = 2
try:
    r["policy_inputs"] = {}
    for path,required in [(P("/Users/m1/AGENTS.md"),True),(P("/Users/m1/builds/AGENTS.md"),False)]:
        try:
            raw = plain_exact(path)
        except FileNotFoundError as error:
            assert not required
            r["policy_inputs"][str(path)] = {"present":False,"error":repr(error)}
            continue
        assert b"mac-process-admission-policy-20261202" in raw
        r["policy_inputs"][str(path)] = {"present":True,"sha256":hashlib.sha256(raw).hexdigest()}
    assert not os.path.lexists(WORK), "First source stage requires its own never-created workspace"
    capacity("capacity_before")
    original_ownership("before")
    observe_budget("preflight",True)
    # The native toolchain is not executed here. Its actual version checks remain
    # mandatory inside the later reviewed native controller.
    assert DEV.is_dir() and not DEV.is_symlink() and DEV.resolve() == DEV
    assert DEV.lstat().st_uid in (0,501)
    version = DEV.parent/"version.plist"
    vstat = version.lstat()
    assert stat.S_ISREG(vstat.st_mode) and not version.is_symlink()
    assert version.resolve() == version and vstat.st_uid in (0,501) and vstat.st_size <= MIB
    raw_version = version.read_bytes()
    assert node_signature(version.lstat()) == node_signature(vstat)
    r["installedXcodeVersionFile"] = {"path":str(version),"bytes":len(raw_version),
        "sha256":hashlib.sha256(raw_version).hexdigest(),"uid":vstat.st_uid,
        "signature":node_signature(vstat),"compilerExecuted":False,
        "actualXcodeAndSwiftVersionCommandsRemainNativeGate":True}
    r["lock_paths"] = [acquire(LEDGER/"locks"/"pinkha-media-source-255b921a.lock")]
    assert not os.path.lexists(WORK)
    WORK.mkdir(mode=0o700)
    work_created = True
    for name in ["inputs","evidence"]:
        (WORK/name).mkdir(mode=0o700)
    r["lock_paths"].append(acquire(WORK/"native-import.lock"))
    leasepath = LEDGER/"leases"/("pinkha-next-media-source-255b921a-"+control.name+".json")
    assert not os.path.lexists(leasepath)
    lease = {"schema":"pinkha.original-media-source-stage-lease/1",
             "workspace":str(WORK),"state":"running","phase":"SOURCE_FREEZE",
             "pid":os.getpid(),"pgid":os.getpgid(0),"started":now(),
             "agent_id":AGENT,"conversation_id":CONVERSATION,"run":RUN,
             "source_head":SOURCE,"sourceStageControllerSHA256":args.controller_sha256,
             "estimate_incremental_bytes":SOURCE_DISK,"estimate_memory_bytes":SOURCE_MEMORY,
             "native_tests":0,"generator":False,"simulator":False,"cache_reuse_safe":False,
             "source_frozen":False,"owner_and_UI_obligations_released":False}
    r["lease_path"] = str(leasepath)
    lease_save()
    put(WORK/"source-owner.json",{"schema":"pinkha.original-media-source-owner/1",
        "agent_id":AGENT,"conversation_id":CONVERSATION,"run":RUN,"workspace":str(WORK),
        "sourceSHA":SOURCE,"sourceStageControllerSHA256":args.controller_sha256,
        "inputManifestSHA256":MANIFEST_SHA,"lease":str(leasepath),"frozen":False})
    producer_before = protected_producer_snapshot("before")
    sdk_before = original_sdk_snapshot("before")
    verify_original_host_graph()
    repo.mkdir(mode=0o700)
    git_at(repo,"init","--quiet","--template=","--initial-branch","media-source-freeze")
    git_at(repo,"remote","add","origin",manifest["repository"])
    git_at(repo,"config","--local","remote.origin.promisor","true")
    git_at(repo,"config","--local","remote.origin.partialclonefilter","blob:none")
    git_at(repo,"sparse-checkout","init","--no-cone")
    patterns = ["/"+x["path"] for x in manifest["files"]]
    assert all(not any(c in p for c in "*?[]\\\n\r") for p in patterns)
    git_at(repo,"sparse-checkout","set","--no-cone","--",*patterns)
    git_at(repo,"-c","protocol.version=2","fetch","--no-tags","--depth=6","--filter=blob:none",
           "--no-recurse-submodules","origin",SOURCE,timeout=180)
    git_at(repo,"checkout","--detach",SOURCE,timeout=120)
    source_before = source_snapshot("before")
    assert source_before["regularBytes"] == 715826
    fixture = repo/"AnyTypeTests/Services/MediaCacheHeatingServiceTests.swift"
    names = re.findall(r"^\s+func (test\w+)\(",fixture.read_text(),re.MULTILINE)
    assert len(names) == len(set(names)) == 14
    r["fixtureMethods"] = names
    r["status"] = "SOURCE_MATERIALIZED_NOT_YET_FINAL"
    save()
    capacity("capacity_after")
    original_ownership("after")
    producer_after = protected_producer_snapshot("after")
    assert producer_before == producer_after, "Original producer Git/source state changed"
    sdk_after = original_sdk_snapshot("after")
    assert sdk_before == sdk_after, "Original SDK/host closure changed"
    source_after = source_snapshot("after")
    assert source_before == source_after, "Exact materialized source changed"
    assert plain_exact(control/"source-stage-spec.json",args.spec_sha256)
    assert plain_exact(control/"source-stage-allocation.json",args.allocation_sha256)
    r.update(sourceStable=True,originalSDKStable=True,originalProducerStateStable=True,
             sourceFileCount=61,sourceRegularBytes=715826,
             status="SOURCE_FROZEN_NO_NATIVE_INNER_CHILDREN_CLOSED")
    observe_budget("source-frozen",True)
    exit_code = 0
except BaseException as error:
    r["status"] = "SOURCE_STAGE_REFUSED_OR_FAILED_RETAINED"
    r["error"] = {"type":type(error).__name__,"message":str(error),"traceback":traceback.format_exc()}
    r["sourceStable"] = False
    exit_code = 75 if not work_created else 1
finally:
    finalizing = True
    DEADLINE = HARD_DEADLINE
    signal.setitimer(signal.ITIMER_REAL,0)
    closure_errors = []
    for label,p in children:
        try:
            if id(p) not in retired_popen_identities:
                stop_owned(p)
            row = child_rows[id(p)]
            row.update(current_child_closure(label,p))
        except BaseException as error:
            closure_errors.append({"label":label,"error":repr(error)})
    closed = not closure_errors and all(
        row.get("parentReaped") is True and row.get("signalAuthorityRetired") is True and
        row.get("closureVerified") is True and not row.get("launchIdentityUnknown") and
        not row.get("outputCloseErrors") for row in r["commands"] if row.get("launchStarted"))
    r["innerChildrenClosed"] = closed
    r["allActualChildrenClosed"] = False
    r["outerClosureStillRequired"] = "Independent current source-controller plus SSH/wrapper closure and actual finished source lease must be bound before a final pinkha.original-media-source-stage/1 proof."
    r["closureErrors"] = closure_errors
    if not closed:
        r["status"] = "SOURCE_STAGE_CLOSURE_PENDING"
        exit_code = 125
    if work_created and os.path.lexists(WORK/"source-owner.json"):
        try:
            owner = json.loads(plain_exact(WORK/"source-owner.json"))
            assert owner["agent_id"] == AGENT and owner["conversation_id"] == CONVERSATION
            assert owner["run"] == RUN and owner["sourceSHA"] == SOURCE
            owner.update(frozen=bool(exit_code==0 and closed and r["sourceStable"]),
                         sourceStageReceipt=str(phase/"receipt.json"),nativeAcceptance=False)
            put(WORK/"source-owner.json",owner)
        except BaseException as error:
            r["sourceOwnerFinalizeError"] = repr(error)
            r["sourceStable"] = False
            if exit_code == 0:
                exit_code = 1
                r["status"] = "SOURCE_OWNER_FINALIZATION_FAILED"
    if lease is not None:
        lease.update(state="finished" if closed else "running",phase=r["status"],
                     exit=exit_code,source_frozen=bool(exit_code==0 and closed and r["sourceStable"]),
                     closure_pending=not closed,cache_reuse_safe=False)
        if closed:
            lease["finished"] = now()
            lease["children_closed"] = True
            lease.pop("child_pid",None)
        else:
            lease["closure_state"] = "pending"
        lease_save()
    # Unlocking a file descriptor does not release a closure-pending canonical
    # resource record. Unknown actual execution remains running and prevents reuse.
    for f in reversed(locks):
        try:
            fcntl.flock(f.fileno(),fcntl.LOCK_UN);f.close()
        except BaseException as error:
            r.setdefault("lockReleaseErrors",[]).append(repr(error))
    if r.get("lockReleaseErrors"):
        r["status"] = "SOURCE_STAGE_LOCK_CLOSURE_PENDING"
        exit_code = 125
        if lease is not None:
            lease.update(state="running",closure_pending=True,closure_state="pending",
                         source_frozen=False,exit=125)
            lease_save()
    r["exit"] = exit_code
    r["finished"] = now()
    r["elapsedSeconds"] = time.monotonic()-START
    r["retainedSourceAndFailures"] = True
    r["noAutomaticRetryOrDeletion"] = True
    save()
print(json.dumps({"receipt":str(phase/"receipt.json"),"status":r["status"],
                  "exit":exit_code,"nativeTests":0,"innerChildrenClosed":closed},sort_keys=True))
sys.exit(exit_code)
