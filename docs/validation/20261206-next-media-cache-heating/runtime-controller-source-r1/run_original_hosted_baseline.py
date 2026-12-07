#!/usr/bin/env python3
"""Finite genuine original MediaCacheHeating hosted baseline controller.

SOURCE ONLY. An exact new Root allocation is mandatory before this controller
can create a phase. The complete original f34 host and one whole original
service/identical 14-method fixture are consumed without source adaptations.
The first controller admits baseline only. Candidate is a later reviewed child
after actual baseline results, complete custody and independent closure.
"""
import argparse
import datetime
import fcntl
import hashlib
import json
import os
from pathlib import Path as P
import plistlib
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

GIB, MIB = 1024**3, 1024**2
AGENT = "agent-3f0aa566e5f5467cb3a39b8f30884658"
CONVERSATION = "conv-255b921ab603498188a57fe1ea49dfdb"
RUN = "chat-f5a7a372d31b4181a25a185af4a8ccc8"
ROOT_AGENT = "agent-47d24eb4e77347f6a89ad79ed46edd17"
EXPECTED_HOST = "b9c3396a-d75c-4700-870e-9cb7387c97ae"
HOME_POLICY_SHA = "0638a5b2a5d5d52aa3c8f7ebe53e87af1fc16eea2e02d9c485c032f36814ef7b"
WORK = P("/Users/m1/builds/pinkha-next-media-cache-heating-255b921a")
DIST = P("/Users/m1/builds/otz-integration-sdk-82e3b3e5/original-editor-producer/build/application50b-debug02-work/distribution")
DEV = "/Applications/Xcode_27.2.app/Contents/Developer"
LEDGER = P("/Users/m1/.local/state/mac-storage")
DOC_PATH = "docs/validation/20261206-next-media-cache-heating/runtime-source-r1"
CONTROLLER_DOC_PATH = "docs/validation/20261206-next-media-cache-heating/runtime-controller-source-r1"
QUALIFICATION_SHA = "dd0a210540d3056170c30f07aa524012e5e906cad64ed98f1bc580ef9fd4198c"
ORIGINAL_MODULE_SHA = "542104afa15a87fce72c5ef7632a31b4f4648d1097db46f889cfdc03ef778612"
GENERATOR_SHA = "14b483e2b952a36879daee4bb3186343f05dba28c964e5be8d82bbe58fb5599b"
RECIPE_SHA = "cf21bbdd85e82a2a12744c688a5f7fd47e0a3aab7668a408f6df2cea519a4649"
BINDING_SHA = "a2fac01466430bfaeb9c5f69de372fb4ed49ec6506e7ad8a0b92a25eaf745677"
BASELINE_PRODUCT_SOURCE = "e4b4448086ca331d4dee3dfc6393cb068a64ca4d"
CANDIDATE_PRODUCT_SOURCE = "b09079e1893b13dedc2bf8f4dcea1b347dab2601"
# Historical identity is only an allowlist; it is not a new device allocation.
PRIOR_DEVICE = "7784B887-894C-4A96-A9E1-583059B6585C"
PRIOR_OWNER_RECORD = P("/Users/m1/builds/pinkha-next-root-255b921a/quick-move-sdk-consumer/owned-simulator.json")
PRIOR_OWNER_RECORD_SHA = "e66b7036c063e3ce80d6afc065835845790605b9d21cec866279a5c5a8a20aee"
PRIOR_DEVICE_LOCK = PRIOR_OWNER_RECORD.parent / "native-cache.lock"
HANDLED = {signal.SIGALRM, signal.SIGTERM, signal.SIGINT, signal.SIGHUP}
a = argparse.ArgumentParser()
a.add_argument("--source", required=True)
a.add_argument("--attempt", required=True)
a.add_argument("--cohort", choices=["baseline"], required=True)
a.add_argument("--phase", choices=["build", "test"], required=True)
a.add_argument("--expected-controller-sha256", required=True)
a.add_argument("--allocation-plan", required=True)
a.add_argument("--allocation-plan-sha256", required=True)
a.add_argument("--device-authorization")
a.add_argument("--device-authorization-sha256")
args = a.parse_args()
assert re.fullmatch("[a-f0-9]{40}", args.source)
assert re.fullmatch("[a-z0-9][a-z0-9-]{1,55}", args.attempt)
assert re.fullmatch("[a-f0-9]{64}", args.expected_controller_sha256)
assert re.fullmatch("[a-f0-9]{64}", args.allocation_plan_sha256)
assert sys.platform == "darwin" and socket.gethostname() == EXPECTED_HOST
assert os.getuid() == os.geteuid() == 501
assert hashlib.sha256(P("/Users/m1/AGENTS.md").read_bytes()).hexdigest() == HOME_POLICY_SHA
repo = P(__file__).resolve().parents[4]
assert repo == WORK / "source" and repo.resolve() == repo
assert hashlib.sha256(P(__file__).read_bytes()).hexdigest() == args.expected_controller_sha256
assert bool(args.device_authorization) == bool(args.device_authorization_sha256)
assert bool(args.device_authorization) == (args.phase == "test")
OWN_DISK = (6 if args.phase == "build" else 8) * GIB
OWN_MEMORY = 3 * GIB
SOURCE_DISK, SOURCE_MEMORY = 64*MIB, 256*MIB
ROOT_DISK, ROOT_MEMORY = 256*MIB, 256*MIB
START = time.monotonic()
DEADLINE = START + 2400
HARD_DEADLINE = START + 2700
finalizing = False
cancel_requested = None
# Pin a real future allocation before creating any phase. The published template
# has status SOURCE_ONLY_UNALLOCATED and cannot satisfy this gate.
allocation_path = P(args.allocation_plan)
assert allocation_path.is_relative_to(WORK/"inputs") and allocation_path.resolve() == allocation_path
allocation_stat = allocation_path.lstat()
assert stat.S_ISREG(allocation_stat.st_mode) and not allocation_path.is_symlink()
assert allocation_stat.st_uid == 501 and allocation_stat.st_size <= MIB
allocation_raw = allocation_path.read_bytes()
assert hashlib.sha256(allocation_raw).hexdigest() == args.allocation_plan_sha256
allocation_after = allocation_path.lstat()
assert (allocation_stat.st_dev,allocation_stat.st_ino,allocation_stat.st_size,
        allocation_stat.st_mtime_ns,allocation_stat.st_ctime_ns) == (
        allocation_after.st_dev,allocation_after.st_ino,allocation_after.st_size,
        allocation_after.st_mtime_ns,allocation_after.st_ctime_ns)
allocation = json.loads(allocation_raw)
assert allocation["schema"] == "pinkha.original-media-cache-heating-hosted-allocation/1"
assert allocation["status"] == "EXPLICIT_ROOT_ALLOCATION"
assert allocation["root_agent_id"] == ROOT_AGENT and allocation["agent_id"] == AGENT
assert allocation["conversation_id"] == CONVERSATION and allocation["run"] == RUN
assert allocation["host"] == EXPECTED_HOST and allocation["attempt"] == args.attempt
assert allocation["source_sha"] == args.source and allocation["cohort"] == args.cohort
assert allocation["phase"] == args.phase and allocation["controller_sha256"] == args.expected_controller_sha256
assert allocation["generator_sha256"] == GENERATOR_SHA and allocation["binding_sha256"] == BINDING_SHA
assert allocation["recipe_sha256"] == RECIPE_SHA and allocation["root_authorization_reference"]
assert allocation["own_native_disk_bytes"] == OWN_DISK and allocation["own_native_memory_bytes"] == OWN_MEMORY
assert allocation["own_source_disk_bytes"] == SOURCE_DISK and allocation["own_source_memory_bytes"] == SOURCE_MEMORY
assert allocation["root_source_disk_bytes"] == ROOT_DISK and allocation["root_source_memory_bytes"] == ROOT_MEMORY
assert allocation["original_app_future_disk_bytes"] == 10*GIB and allocation["os_disk_bytes"] == 4*GIB
assert allocation["dynamic_os_memory_bytes"] == 2*GIB
assert allocation["device_authorization_sha256"] == args.device_authorization_sha256
phase = WORK / "evidence" / args.attempt
assert phase.parent.is_dir() and phase.parent.resolve() == phase.parent
assert not os.path.lexists(phase)
phase.mkdir(mode=0o700)
env = dict(os.environ, DEVELOPER_DIR=DEV)
children, locks = [], []
retired_popen_identities = {}
child_rows = {}
generator_read_closure_history = None
lease = leasepath = cache = cache_owner = sdk_before = None
source_inputs = {}
simulator_admitted = False
simulator_touched = False
test_result_reconciled = False
exit_code = 125
r = {"schema": "pinkha.original-media-cache-heating-hosted-native/1",
     "agent_id": AGENT, "conversation_id": CONVERSATION, "run": RUN,
     "source_sha": args.source, "attempt": args.attempt, "cohort": args.cohort,
     "phase": args.phase, "status": "PREFLIGHT", "tests_run": 0,
     "controller_pid": os.getpid(), "controller_pgid": os.getpgid(0),
     "controller_sha256": args.expected_controller_sha256,
     "allocation_plan": {"path":str(allocation_path),"sha256":args.allocation_plan_sha256,"value":allocation},
     "budget": {"diskBytes": OWN_DISK, "memoryBytes": OWN_MEMORY,
                "sourceDiskBytes":SOURCE_DISK,"sourceMemoryBytes":SOURCE_MEMORY,
                "originalAppFutureDiskBytes":10*GIB,"sharedOSDiskBytes":4*GIB},
     "scope": "Actual original MediaCacheHeating service and f34 hosted XCTest only; no current full App/DI/Chat/Discussion/managed-T2/Heart/Journal/middleware RPC or opaque-ID ownership acceptance",
     "commands": [], "createdAt": datetime.datetime.now(datetime.timezone.utc).isoformat()}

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
            if not cleanup and not finalizing and cancel_requested is not None:
                raise InterruptedError("Owned controller received cooperative cancellation")
            if time.monotonic() >= end:
                raise TimeoutError("Actual owned command exceeded finite deadline")
            if outpath.stat().st_size + errpath.stat().st_size > 128*MIB:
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

small_number = 0
def run(argv, timeout=30):
    global small_number
    small_number += 1
    row, out, err = command("read-"+str(small_number), argv, timeout)
    assert out.stat().st_size <= 16*MIB and err.stat().st_size <= MIB
    assert row["exit"] == 0, {"argv": argv, "exit": row["exit"], "stderr": err.read_text()[-2000:]}
    return out.read_text().strip()

def git(*arguments):
    return run(["/usr/bin/git", "-C", str(repo), *arguments])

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


def source_block(text, symbol):
    index = text.index(symbol)
    opening = text.index("{", index)
    depth, end = 1, opening + 1
    while depth:
        assert end < len(text)
        if text[end] == "{": depth += 1
        elif text[end] == "}": depth -= 1
        end += 1
    return text[index:end].encode("utf-8")

def tree_manifest(root, confinement=None):
    root = P(root)
    assert root.is_dir() and not root.is_symlink() and root.resolve() == root
    rows = {}
    paths = [root]
    for directory, ds, fs in os.walk(root, followlinks=False):
        remaining()
        ds.sort(); fs.sort()
        paths.extend(P(directory)/name for name in ds+fs)
    for path in sorted(set(paths)):
        remaining()
        relative = str(path.relative_to(root))
        before = path.lstat()
        row = {"mode": stat.S_IMODE(before.st_mode)}
        if stat.S_ISLNK(before.st_mode):
            target = os.readlink(path)
            if confinement is not None:
                assert path.resolve().is_relative_to(confinement), str(path)
            row.update(type="symlink", target=target)
        elif stat.S_ISDIR(before.st_mode):
            row["type"] = "directory"
        elif stat.S_ISREG(before.st_mode):
            row.update(type="file", bytes=before.st_size, sha256=sha(path))
        else:
            raise AssertionError("Unsupported component node: " + str(path))
        after = path.lstat()
        assert (before.st_dev,before.st_ino,before.st_mode,before.st_size,before.st_mtime_ns,before.st_ctime_ns) == (
            after.st_dev,after.st_ino,after.st_mode,after.st_size,after.st_mtime_ns,after.st_ctime_ns), str(path)
        rows[relative] = row
    return rows

def sdk_inventory(recipe):
    # All actual nominal declarations, include files and library-search inputs,
    # plus the exact 41 original linked frameworks and 60 main-bundle resources.
    roots = [DIST/name for name in ["Modules","Clang","Include","Libraries","SourceProvenance"]]
    original_paths = {}
    for phase_info in recipe["original_phases"]:
        for row in phase_info["files"]:
            rel = P(row["path"])
            assert rel.parts[:2] == ("..","distribution")
            source = DIST.joinpath(*rel.parts[2:])
            assert source.resolve().is_relative_to(DIST) and source.is_dir()
            original_paths[str(source)] = source
    roots.extend(original_paths.values())
    result = {"QUALIFICATION.json": {"bytes":(DIST/"QUALIFICATION.json").stat().st_size,
                                     "sha256":sha(DIST/"QUALIFICATION.json")}}
    for key,name in [("original_project","OriginalEditorConsumer.xcodeproj/project.pbxproj"),
                     ("original_host","ConsumerApp.swift"),("original_info","Info.plist")]:
        path = DIST.parent/"external-consumer"/name
        before = path.lstat()
        assert stat.S_ISREG(before.st_mode) and not path.is_symlink() and path.resolve() == path
        assert before.st_size == recipe[key]["bytes"] and sha(path) == recipe[key]["sha256"]
        result["original-host/"+name] = {"bytes":before.st_size,"sha256":sha(path),
                                        "mode":stat.S_IMODE(before.st_mode)}
    for root in sorted(set(roots)):
        prefix = str(root.relative_to(DIST))
        result[prefix] = tree_manifest(root, DIST)
    return result

def original_process_observation(label):
    # Command/PID observations are ownership diagnostics, never process-count caps.
    raw = run(["/bin/ps","-axo","pid=,comm=,command="], timeout=15)
    rows = []
    for line in raw.splitlines():
        parts = line.strip().split(None,2)
        if len(parts) != 3 or not parts[0].isdigit():
            continue
        executable = P(parts[1]).name
        if executable not in ["xcodebuild","swift-frontend","swiftc","xctest","Simulator"]:
            continue
        owns_producer = "/Users/m1/builds/otz-integration-sdk-82e3b3e5" in parts[2]
        owns_device = args.phase == "test" and PRIOR_DEVICE in parts[2]
        rows.append({"pid":int(parts[0]),"executable":parts[1],
                     "originalProducerPath":owns_producer,"handedDevice":owns_device})
    r[label] = {"at":now(),"selected":rows,"processCountIsAdmissionGate":False}
    save()
    assert not any(x["originalProducerPath"] or x["handedDevice"] for x in rows), (
        "NO_DISPATCH: current original producer or reserved device execution")

def load_json_exact(path, expected_sha, maximum=16*MIB):
    path = P(path)
    before = path.lstat()
    assert stat.S_ISREG(before.st_mode) and not path.is_symlink()
    assert path.resolve() == path and before.st_uid == 501 and before.st_size <= maximum
    assert sha(path) == expected_sha
    value = json.loads(path.read_bytes())
    after = path.lstat()
    assert (before.st_dev,before.st_ino,before.st_size,before.st_mtime_ns,before.st_ctime_ns) == (
        after.st_dev,after.st_ino,after.st_size,after.st_mtime_ns,after.st_ctime_ns)
    return value

def device_snapshot(label):
    data = json.loads(run(["/usr/bin/xcrun","simctl","list","devices","available","--json"],45))
    values = [{**device,"runtime":runtime} for runtime,devices in data["devices"].items()
              for device in devices if device.get("udid") == PRIOR_DEVICE]
    r[label] = values
    save()
    assert len(values) == 1 and values[0]["isAvailable"] is True
    return values[0]

def admit_device():
    global simulator_admitted
    auth_path = P(args.device_authorization)
    assert auth_path.is_relative_to(WORK/"inputs")
    auth = load_json_exact(auth_path,args.device_authorization_sha256)
    assert auth["schema"] == "pinkha.original-media-cache-heating-device-handoff/1"
    assert auth["agent_id"] == AGENT and auth["conversation_id"] == CONVERSATION
    assert auth["root_agent_id"] == ROOT_AGENT and auth["udid"] == PRIOR_DEVICE
    assert auth["authorized_for_media_cache_heating"] is True
    assert auth["phase"] == args.attempt and auth["source_sha"] == args.source
    assert auth["no_erase_or_reset"] is True
    assert auth["root_authorization_reference"], "Actual new root handoff required, not a historical blanket permission"
    owner = load_json_exact(PRIOR_OWNER_RECORD,PRIOR_OWNER_RECORD_SHA)
    assert owner["udid"] == PRIOR_DEVICE
    r["device_lock"] = acquire(PRIOR_DEVICE_LOCK)
    for path in sorted((LEDGER/"leases").glob("*.json")):
        if path == leasepath:
            continue
        raw = path.read_bytes()
        v = json.loads(raw)
        state = v.get("state")
        state = state.strip().lower() if isinstance(state,str) else None
        closure = v.get("closure_state")
        closure = closure.strip().lower() if isinstance(closure,str) else closure
        terminal = state == "finished" and not v.get("closure_pending",False) and closure not in ["pending","unverified"]
        if not terminal and PRIOR_DEVICE.encode() in raw:
            raise AssertionError("NO_DISPATCH: existing active or unresolved device allocation " + str(path))
    actual = device_snapshot("simulator_before")
    assert actual["state"] == "Shutdown" and actual["runtime"] == owner["runtime"]
    r["device_handoff"] = {"authorization":auth,"authorizationSHA256":args.device_authorization_sha256,
                           "originalOwnerRecordSHA256":PRIOR_OWNER_RECORD_SHA,"originalOwner":owner,
                           "initialState":actual,"eraseOrReset":False}
    simulator_admitted = True

def return_device():
    global simulator_touched
    if not simulator_admitted:
        return
    # Only this positively admitted device, never another simulator by name/count.
    if simulator_touched:
        row,out,err = command("owned-device-shutdown",["/usr/bin/xcrun","simctl","shutdown",PRIOR_DEVICE],
                               limit=30,cleanup=True)
        r["device_shutdown_command"] = {"exit":row["exit"],"stdout":out.read_text(),"stderr":err.read_text()}
    else:
        r["device_shutdown_command"] = {"notRequested": True, "reason": "No owned boot/test dispatch"}
    row,out,err = command("owned-device-final-state",
                           ["/usr/bin/xcrun","simctl","list","devices","available","--json"],
                           limit=30,cleanup=True)
    assert row["exit"] == 0 and out.stat().st_size <= 16*MIB
    data = json.loads(out.read_bytes())
    values = [{**device,"runtime":runtime} for runtime,devices in data["devices"].items()
              for device in devices if device.get("udid") == PRIOR_DEVICE]
    r["simulator_after"] = values
    assert len(values) == 1 and values[0]["state"] == "Shutdown"
    assert values[0]["runtime"] == r["device_handoff"]["originalOwner"]["runtime"]
    r["owned_simulator_returned_shutdown"] = True
    simulator_touched = False
    save()

def expected_case_names(fixtures):
    names = []
    for path,raw in fixtures.items():
        text = raw.decode()
        classes = re.findall(r"final class (\w+Tests)\s*:\s*XCTestCase",text)
        assert len(classes) == 1
        methods = re.findall(r"    func (test\w+)\(",text)
        names.extend(classes[0]+"/"+method+"()" for method in methods)
    assert len(names) == 14
    assert len(set(names)) == len(names)
    return sorted(names)

def actual_cases(tree, expected):
    nodes = []
    def visit(value):
        if isinstance(value,dict):
            if value.get("nodeType") == "Test Case":
                nodes.append(value)
            for item in value.values(): visit(item)
        elif isinstance(value,list):
            for item in value: visit(item)
    visit(tree)
    r["actual_xctest_nodes_observed"] = len(nodes)
    actual = []
    for node in nodes:
        identifier = node.get("nodeIdentifier")
        assert isinstance(identifier,str)
        matches = [name for name in expected if identifier == name or identifier.endswith("/"+name)]
        assert len(matches) == 1, identifier
        assert node.get("result") in ["Passed","Failed","Skipped"], node
        actual.append({"sourceCase":matches[0],"nativeIdentifier":identifier,
                       "result":node["result"],"nativeNode":node})
    assert len({x["sourceCase"] for x in actual}) == len(actual), "Duplicated actual XCTest identity"
    assert set(x["sourceCase"] for x in actual).issubset(expected)
    return actual

def copy_owned_file(source, destination):
    # Only new, unpublished custody files; never modify a source/cache member.
    source, destination = P(source), P(destination)
    before = source.lstat()
    assert stat.S_ISREG(before.st_mode) and not destination.exists()
    with source.open("rb") as incoming, destination.open("xb") as outgoing:
        for data in iter(lambda: incoming.read(MIB), b""):
            remaining()
            outgoing.write(data)
        outgoing.flush()
        os.fsync(outgoing.fileno())
    shutil.copystat(source, destination, follow_symlinks=False)
    after = source.lstat()
    assert (before.st_dev,before.st_ino,before.st_size,before.st_mtime_ns,before.st_ctime_ns) == (
        after.st_dev,after.st_ino,after.st_size,after.st_mtime_ns,after.st_ctime_ns)
    return str(destination)

def seal_products():
    # Seal both independently. A failed build can still emit an important xcresult.
    outcomes = {}
    source = cache/"Build/Products"
    result = phase/"OriginalMediaCacheHeating.xcresult"
    for kind in ["products", "xcresult"]:
        try:
            if kind == "products":
                assert source.is_dir(), "No actual build products emitted"
                before = tree_manifest(source)
                destination = phase/"executed-products"
                assert not os.path.lexists(destination)
                shutil.copytree(source,destination,symlinks=True,copy_function=copy_owned_file)
                copied = tree_manifest(destination)
                assert copied == before and tree_manifest(source) == before, "Products changed during sealing"
                manifest = phase/"executed-products-manifest.json"
                put(manifest,copied)
                r["executed_products"] = {"path":str(destination),"manifestSHA256":sha(manifest),
                    "members":len(copied),"files":sum(x["type"]=="file" for x in copied.values()),
                    "bytes":sum(x.get("bytes",0) for x in copied.values()),"fullCopyReadbackExact":True}
            else:
                assert result.is_dir(), "No actual native xcresult emitted"
                xc = tree_manifest(result)
                manifest = phase/"xcresult-full-manifest.json"
                put(manifest,xc)
                assert tree_manifest(result) == xc
                r["xcresult_custody"] = {"path":str(result),"manifestSHA256":sha(manifest),
                    "members":len(xc),"files":sum(x["type"]=="file" for x in xc.values()),
                    "bytes":sum(x.get("bytes",0) for x in xc.values()),"fullTreeStable":True}
            outcomes[kind] = {"complete":True}
        except BaseException as error:
            outcomes[kind] = {"complete":False,"error":repr(error)}
        save()
    r["native_custody_outcomes"] = outcomes
    r["native_binary_custody_complete"] = all(x["complete"] for x in outcomes.values())
    save()

def reconcile_generator(label):
    global generator_read_closure_history
    # The generator creates two independent read-command sessions. Its own leader
    # ending never proves those sessions closed. These are observations only:
    # no PID learned from a file is signalled or treated as a current Popen owner.
    if generator_read_closure_history is not None:
        # These exact nested identities already closed before the long native phase.
        # A reused number is diagnostic only; it cannot revive signal authority.
        proof = {"at":now(),"allClosed":True,"historicallyClosed":True,"signalsSent":False,
                 "historicalClosure":generator_read_closure_history,
                 "currentNumericObservations":[
                    {"pid":x["pid"],"pgid":x["pgid"],"pidAbsent":absent(x["pid"]),
                     "groupAbsent":absent(x["pgid"],True),"reacquiresOwnership":False}
                    for x in generator_read_closure_history["currentReadChildren"]]}
        r[label] = proof
        save()
        return True
    actual = [(name,p) for name,p in children if name == "prepare-original-project"]
    proof = {"at":now(),"source":str(phase/"project/project-preparation-receipt.json"),
             "allClosed":False,"currentReadChildren":[],"signalsSent":False}
    if not actual:
        proof.update(notStarted=True,allClosed=True)
    else:
        try:
            assert len(actual) == 1
            p = actual[0][1]
            generator_parent = current_child_closure(actual[0][0],p)
            assert generator_parent["parentReaped"] and generator_parent["pidAbsent"] and generator_parent["groupAbsent"]
            path = phase/"project/project-preparation-receipt.json"
            st = path.lstat()
            assert stat.S_ISREG(st.st_mode) and not path.is_symlink()
            assert path.resolve() == path and st.st_uid == 501 and st.st_size <= 8*MIB
            raw = path.read_bytes()
            v = json.loads(raw)
            after = path.lstat()
            assert (st.st_dev,st.st_ino,st.st_size,st.st_mtime_ns,st.st_ctime_ns) == (
                after.st_dev,after.st_ino,after.st_size,after.st_mtime_ns,after.st_ctime_ns)
            assert v["schema"] == "pinkha.original-media-cache-heating-project-preparation/1"
            assert v["agent_id"] == AGENT and v["conversation_id"] == CONVERSATION and v["run"] == RUN
            assert v["sourceSHA"] == args.source and v["cohort"] == args.cohort
            assert v["generatorSHA256"] == GENERATOR_SHA and v["recipeSHA256"] == RECIPE_SHA
            assert v["sourceBindingSHA256"] == BINDING_SHA
            admission = phase/"project-admission.json"
            assert v["admissionPath"] == str(admission) and v["admissionSHA256"] == sha(admission)
            assert v["compilers"] == v["tests"] == 0
            assert v.get("finished") and v["allOwnReadChildrenClosed"] is True
            for path_,digest in source_inputs.items():
                if path_.startswith("Anytype/") or path_.startswith("AnyTypeTests/"):
                    if path_ in sources or path_ in fixtures:
                        assert v["sourceInputs"].get(str(repo/path_)) == digest
            expected = [
                ["/usr/bin/git","-C",str(repo),"rev-parse","HEAD"],
                ["/usr/bin/plutil","-convert","json","-o","-",
                 str(DIST.parent/"external-consumer/OriginalEditorConsumer.xcodeproj/project.pbxproj")],
            ]
            commands = v["commands"]
            assert isinstance(commands,list) and len(commands) <= len(expected)
            for index,observed in enumerate(commands):
                assert observed["argv"] == expected[index]
                pid,pgid = observed["pid"],observed["pgid"]
                assert isinstance(pid,int) and not isinstance(pid,bool) and pid > 1 and pgid == pid
                assert pid not in [os.getpid(),os.getpgid(0),p.pid]
                current = {"pid":pid,"pgid":pgid,"native":observed,
                           "pidAbsent":absent(pid),"groupAbsent":absent(pgid,True)}
                proof["currentReadChildren"].append(current)
                assert observed.get("finished") and isinstance(observed.get("exitCode"),int)
                assert observed.get("parentReaped") is True and observed.get("signalAuthorityRetired") is True
                assert observed["pidAbsent"] is True and observed["groupAbsent"] is True
                assert current["pidAbsent"] and current["groupAbsent"], "Generator child closure unresolved"
            proof.update(allClosed=True,receiptSHA256=hashlib.sha256(raw).hexdigest(),
                         generatorStatus=v["status"],generatorCompleted=bool(v.get("finished")),
                         identityRetiredAt=now(),futureSignalAuthority=False)
            generator_read_closure_history = json.loads(json.dumps(proof))
        except BaseException as error:
            proof["error"] = repr(error)
    r[label] = proof
    save()
    return proof["allClosed"]

def verify_generated_inputs(prepared,label):
    root = phase/"project"
    expected = {}
    for path,raw in {**sources,**fixtures}.items():
        expected["OriginalSourceImports/"+P(path).name] = hashlib.sha256(raw).hexdigest()
    expected.update({
        "OriginalHost/ConsumerApp.swift":recipe["original_host"]["sha256"],
        "OriginalHost/Info.plist":recipe["original_info"]["sha256"],
        "OriginalMediaCacheHeating.xcodeproj/project.pbxproj":prepared["projectSHA256"],
        "OriginalMediaCacheHeating.xcodeproj/xcshareddata/xcschemes/OriginalMediaCacheHeatingComponent.xcscheme":prepared["schemeSHA256"],
    })
    for relative,digest in expected.items():
        path = root/relative
        st = path.lstat()
        assert stat.S_ISREG(st.st_mode) and not path.is_symlink() and path.resolve() == path
        assert st.st_uid == 501 and sha(path) == digest
    for directory,names in [
        ("OriginalSourceImports",{P(path).name for path in sources}|{P(path).name for path in fixtures}),
        ("OriginalHost",{"ConsumerApp.swift","Info.plist"})]:
        assert {p.name for p in (root/directory).iterdir()} == names
    mapping = prepared["projectMapping"]
    assert mapping["originalPhaseInverseExact"] is True
    assert mapping["originalHostBodyChanged"] is False and mapping["originalInfoPlistBytesChanged"] is False
    assert mapping["originalFrameworkCopyAttributesChanged"] is False
    assert mapping["frameworkLinks"] == mapping["frameworkCopies"] == 41
    assert mapping["mainBundleResourceCopies"] == 60 and mapping["additionalSwiftPackageProducers"] == 0
    r[label] = {"fullSourceExact":True,"inputs":expected,"originalMapping":mapping,"at":now()}
    save()

def postflight_custody():
    # This still runs after a compile/test/assertion/parser failure, but only once
    # all real parent, nested reader and device closures have been established.
    if source_inputs:
        try:
            after = {path:sha(repo/path) for path in source_inputs}
            r["source_inputs_after"] = after
            assert after == source_inputs and not git("status","--porcelain")
            assert git("rev-parse","HEAD") == args.source
            assert sha(allocation_path) == args.allocation_plan_sha256
            captured = phase/"original-source-inputs"
            assert not os.path.lexists(captured)
            captured.mkdir(mode=0o700)
            for path,digest in source_inputs.items():
                target = captured/path
                target.parent.mkdir(parents=True,exist_ok=True)
                copy_owned_file(repo/path,target)
                assert sha(target) == digest
            put(phase/"original-source-inputs-full-manifest.json",tree_manifest(captured))
            r["source_stable"] = True
            r["complete_source_copy"] = {"path":str(captured),
                "manifestSHA256":sha(phase/"original-source-inputs-full-manifest.json"),"files":len(source_inputs)}
        except BaseException as error:
            r["source_stable"] = False
            r["source_postflight_error"] = repr(error)
    if sdk_before is not None:
        try:
            sdk_after = sdk_inventory(recipe)
            put(phase/"sdk-runtime-inputs-after.json",sdk_after)
            assert sdk_after == sdk_before, "Original SDK/runtime resource inputs changed"
            r["sdk_stable"] = True
        except BaseException as error:
            r["sdk_stable"] = False
            r["sdk_postflight_error"] = repr(error)
    r["source_sdk_stable"] = r.get("source_stable") is True and r.get("sdk_stable") is True
    if r.get("project_preparation_receipt"):
        verify_generated_inputs(prepared,"generated_inputs_after")
    project_root = phase/"project"
    if project_root.is_dir():
        try:
            project_files = tree_manifest(project_root)
            put(phase/"prepared-project-full-manifest.json",project_files)
            assert tree_manifest(project_root) == project_files
            r["prepared_project_custody"] = {"members":len(project_files),
                "manifestSHA256":sha(phase/"prepared-project-full-manifest.json"),"fullTreeStable":True}
        except BaseException as error:
            r["prepared_project_custody_error"] = repr(error)
    if cache is not None:
        seal_products()
    save()

def collect_fixture_witnesses():
    """Bind original keepAlways traces to the actual XCTest attachment manifest."""
    result = phase/"OriginalMediaCacheHeating.xcresult"
    output = phase/"native-attachments"
    assert not os.path.lexists(output)
    row,out,err = command("xcresult-export-attachments",
        ["/usr/bin/xcrun","xcresulttool","export","attachments",
         "--path",str(result),"--output-path",str(output)],120)
    r["fixture_attachment_export"] = {"exit":row["exit"],"stdoutSHA256":sha(out),
                                     "stderrSHA256":sha(err),"path":str(output)}
    save()
    assert row["exit"] == 0
    manifest_path = output/"manifest.json"
    st = manifest_path.lstat()
    assert stat.S_ISREG(st.st_mode) and not manifest_path.is_symlink()
    assert st.st_size <= 16*MIB
    manifest = json.loads(manifest_path.read_bytes())
    assert isinstance(manifest,list) and len(manifest) == 14
    expected = r["expected_case_names"]
    normalized = {}
    exported = {}
    witnesses = []
    owners = set()
    for item in manifest:
        identifier = item["testIdentifier"]
        matches = [name for name in expected if identifier == name or identifier.endswith("/"+name)]
        assert len(matches) == 1 and matches[0] not in normalized
        case = matches[0]
        normalized[case] = identifier
        assert isinstance(item["attachments"],list)
        found = []
        for attachment in item["attachments"]:
            name = attachment["exportedFileName"]
            assert isinstance(name,str) and name and "/" not in name and name not in (".","..")
            assert name not in exported
            path = output/name
            before = path.lstat()
            assert stat.S_ISREG(before.st_mode) and not path.is_symlink()
            assert path.resolve() == path and before.st_uid == 501
            digest = sha(path)
            exported[name] = {"case":case,"bytes":before.st_size,"sha256":digest,
                              "originalAttachment":attachment}
            human = attachment["suggestedHumanReadableName"]
            assert isinstance(human,str)
            if not human.startswith("original-media-cache-heating-"):
                # Keep all genuine assertion/diagnostic attachments unchanged.
                continue
            assert before.st_size <= 4*MIB
            value = json.loads(path.read_bytes())
            owner = value["owner"]
            assert isinstance(owner,str) and re.fullmatch(
                r"[0-9A-F]{8}(?:-[0-9A-F]{4}){3}-[0-9A-F]{12}",owner)
            assert owner not in owners
            assert re.fullmatch(re.escape("original-media-cache-heating-"+owner+"-events")+
                                r"(?:_[0-9]+_[0-9A-F-]{36})?\.json",human)
            assert set(value) == {"owner","scope","allActualTasksAndObserversReturned",
                "allActualOperationsDrained","callerCount","admissionObservations","protocolObservations"}
            assert value["scope"] == "actual original service/protocol unit boundary; not middleware RPC or App acceptance"
            assert isinstance(value["allActualTasksAndObserversReturned"],bool)
            assert isinstance(value["allActualOperationsDrained"],bool)
            assert isinstance(value["callerCount"],int) and not isinstance(value["callerCount"],bool)
            assert isinstance(value["admissionObservations"],list)
            snapshot = value["protocolObservations"]
            assert isinstance(snapshot,dict) and set(snapshot) == {
                "events","activeIDs","inFlight","waitingOperations","maximumInFlight","unexpectedCalls"}
            assert isinstance(snapshot["events"],list) and isinstance(snapshot["activeIDs"],list)
            assert isinstance(snapshot["unexpectedCalls"],list)
            for key in ("inFlight","waitingOperations","maximumInFlight"):
                assert isinstance(snapshot[key],int) and not isinstance(snapshot[key],bool) and snapshot[key] >= 0
            after = path.lstat()
            assert (before.st_dev,before.st_ino,before.st_mode,before.st_size,
                    before.st_mtime_ns,before.st_ctime_ns) == (
                    after.st_dev,after.st_ino,after.st_mode,after.st_size,
                    after.st_mtime_ns,after.st_ctime_ns)
            assert sha(path) == digest
            owners.add(owner)
            found.append({"case":case,"file":name,"bytes":before.st_size,"sha256":digest,"value":value})
        assert len(found) == 1, "One real fixture trace per actual source method"
        witnesses.extend(found)
    assert set(normalized) == set(expected) and len(owners) == len(witnesses) == 14
    physical = {str(p.relative_to(output)) for p in output.rglob("*") if p.is_file() or p.is_symlink()}
    assert physical == set(exported)|{"manifest.json"}, "Unknown exported attachment membership"
    tree = tree_manifest(output)
    assert all(name == "." or row["type"] == "file" for name,row in tree.items())
    put(phase/"native-attachments-full-manifest.json",tree)
    put(phase/"actual-protocol-witnesses.json",{"manifestSHA256":sha(manifest_path),
        "sourceFixtureSHA256":"a5564ff85cc5d79902644cac197e8c31fe4157643145b9e5a68e0ed46fc1d288",
        "cases":normalized,"exportedFiles":exported,"witnesses":witnesses,
        "witnessAssertionsNotReinterpreted":True,
        "boundary":"Actual original protocol fixture traces, not RPC ACK, full App or opaque-ID authority."})
    assert tree_manifest(output) == tree
    r["actual_fixture_witnesses"] = {"path":str(phase/"actual-protocol-witnesses.json"),
        "sha256":sha(phase/"actual-protocol-witnesses.json"),"methods":14,"owners":14,
        "allActualSourceMethodsCovered":True,"fullExportTreeStable":True,
        "exportTreeManifestSHA256":sha(phase/"native-attachments-full-manifest.json")}
    save()

def interrupted(signum,frame):
    global cancel_requested
    if cancel_requested is None:
        cancel_requested = int(signum)
    r.setdefault("cooperativeCancellationSignals",[]).append({"signal":int(signum),"at":now(),
                                                            "duringCleanup":finalizing})
    # Flag only: the current owned command cooperatively closes its own group;
    # no asynchronous exception can strand a separately grouped child.

for sig in HANDLED:
    signal.signal(sig,interrupted)
signal.setitimer(signal.ITIMER_REAL,max(0.01,DEADLINE-time.monotonic()))
save()


try:
    assert git("rev-parse","HEAD") == args.source and not git("status","--porcelain")
    r["policy_inputs"] = {}
    for path,required in [(P("/Users/m1/AGENTS.md"),True),(P("/Users/m1/builds/AGENTS.md"),False)]:
        try:
            content = path.read_bytes()
        except FileNotFoundError as error:
            assert not required
            r["policy_inputs"][str(path)] = {"present":False,"error":repr(error)}
            continue
        assert b"mac-process-admission-policy-20261202" in content
        r["policy_inputs"][str(path)] = {"present":True,"sha256":hashlib.sha256(content).hexdigest()}
    r["toolchain"] = run([DEV+"/usr/bin/xcodebuild","-version"])
    assert r["toolchain"] == "Xcode 27.2\nBuild version 27B52"
    r["swift_version"] = run(["/usr/bin/xcrun","swift","--version"])
    assert "swiftlang-6.4.2.1.9" in r["swift_version"]
    assert sha(DIST/"QUALIFICATION.json") == QUALIFICATION_SHA
    module = DIST/"Frameworks/AnytypeOriginalEditor.framework/Modules/AnytypeOriginalEditor.swiftmodule/arm64-apple-ios-simulator.swiftmodule"
    assert sha(module) == ORIGINAL_MODULE_SHA
    recipe_path = repo/DOC_PATH/"original-runtime-host-recipe.json"
    recipe = load_json_exact(recipe_path,RECIPE_SHA)
    generator = repo/DOC_PATH/"prepare_original_runtime_project.py"
    assert sha(generator) == GENERATOR_SHA
    binding_path = repo/DOC_PATH/"genuine-sdk-source-binding.json"
    binding = load_json_exact(binding_path,BINDING_SHA)
    assert binding["schema"] == "pinkha.original-media-cache-heating-source-binding/1"
    assert binding["source_cohorts"] == {"baseline":BASELINE_PRODUCT_SOURCE,"candidate":CANDIDATE_PRODUCT_SOURCE}
    assert binding["original_sdk"]["qualification_sha256"] == QUALIFICATION_SHA
    assert binding["original_sdk"]["source"] == recipe["source_model"] == "f34d0ffecf613c1219ac5bab00ae2bde2ca03507"
    assert binding["original_host_recipe_sha256"] == RECIPE_SHA
    assert binding["named_component"]["product"] == "OriginalMediaCacheHeatingComponent"
    assert binding["named_component"]["source_adaptations"] == []
    assert len(binding["metadata_inputs"]) == 10
    git("merge-base","--is-ancestor",BASELINE_PRODUCT_SOURCE,args.source)
    native_plan_path = repo/CONTROLLER_DOC_PATH/"hosted-native-source-plan.json"
    native_plan = load_json_exact(native_plan_path,allocation["native_source_plan_sha256"])
    assert native_plan["controller"]["sha256"] == args.expected_controller_sha256
    assert native_plan["generator"]["sha256"] == GENERATOR_SHA
    assert native_plan["bindingSHA256"] == BINDING_SHA and native_plan["recipeSHA256"] == RECIPE_SHA
    assert native_plan["firstControllerCohort"] == "baseline" and native_plan["methods"] == 14
    sources,fixtures = {},{}
    r["source_git_blobs_before"] = {}
    for path,expected in binding["product_inputs"][args.cohort].items():
        full = repo/path
        st = full.lstat()
        assert stat.S_ISREG(st.st_mode) and not full.is_symlink() and full.resolve() == full and st.st_uid == 501
        raw = full.read_bytes()
        assert len(raw) == expected["bytes"] and hashlib.sha256(raw).hexdigest() == expected["sha256"]
        assert git("rev-parse",args.source+":"+path) == expected["gitBlob"]
        sources[path] = raw
        source_inputs[path] = expected["sha256"]
        r["source_git_blobs_before"][path] = expected["gitBlob"]
    assert set(sources) == {"Anytype/Sources/ServiceLayer/MediaCacheHeating/MediaCacheHeatingService.swift"}
    for path,expected in binding["fixture_inputs"].items():
        assert expected["cohorts"] == ["baseline","candidate"] and expected["methods"] == 14
        full = repo/path
        st = full.lstat()
        assert stat.S_ISREG(st.st_mode) and not full.is_symlink() and full.resolve() == full and st.st_uid == 501
        raw = full.read_bytes()
        assert len(raw) == expected["bytes"] and hashlib.sha256(raw).hexdigest() == expected["sha256"]
        assert git("rev-parse",args.source+":"+path) == expected["gitBlob"]
        fixtures[path] = raw
        source_inputs[path] = expected["sha256"]
        r["source_git_blobs_before"][path] = expected["gitBlob"]
    assert set(fixtures) == {"AnyTypeTests/Services/MediaCacheHeatingServiceTests.swift"}
    for path,expected in binding["metadata_inputs"].items():
        full = repo/path
        st = full.lstat()
        assert stat.S_ISREG(st.st_mode) and not full.is_symlink() and full.resolve() == full and st.st_uid == 501
        raw = full.read_bytes()
        assert len(raw) == expected["bytes"] and hashlib.sha256(raw).hexdigest() == expected["sha256"]
        assert git("rev-parse",args.source+":"+path) == expected["gitBlob"]
        source_inputs[path] = expected["sha256"]
        r["source_git_blobs_before"][path] = expected["gitBlob"]
    for name in ["genuine-sdk-source-binding.json","original-runtime-host-recipe.json",
                 "prepare_original_runtime_project.py","runtime-source-plan.json",
                 "original-source-binding-receipt.json"]:
        source_inputs[DOC_PATH+"/"+name] = sha(repo/DOC_PATH/name)
    for name in [P(__file__).name,"hosted-native-source-plan.json"]:
        source_inputs[CONTROLLER_DOC_PATH+"/"+name] = sha(repo/CONTROLLER_DOC_PATH/name)
    r["source_inputs_before"] = dict(source_inputs)
    r["expected_case_names"] = expected_case_names(fixtures)
    r["original_nominal_type_binding"] = binding["metadata_inputs"]
    r["original_manifest_boundary"] = binding["manifest_boundary"]
    r["native_source_plan"] = {"path":str(native_plan_path),
        "sha256":allocation["native_source_plan_sha256"],"value":native_plan}
    capacity("capacity_before_allocation")
    original_process_observation("original_execution_before_allocation")
    plan_cmd = ["/Users/m1/.local/bin/mac-storage","plan","--workspace",str(WORK),
                "--project","Anytype / Pinkha","--profile","OriginalMediaCacheHeatingHosted-ios272-f34-Swift642",
                "--dependency-file",str(binding_path),"--dependency-file",str(recipe_path)]
    plan = json.loads(run(plan_cmd))
    assert P(plan["derived"]).parent == P("/Users/m1/caches/managed/derived")
    assert re.fullmatch("[a-f0-9]{24}",P(plan["derived"]).name)
    r["storage_plan_command"] = plan_cmd
    r["storage_plan"] = plan
    r["lock_paths"] = [
        acquire(LEDGER/"locks"/plan["workspace_lock_key"]),
        acquire(WORK/"native-import.lock"),
        acquire(LEDGER/"locks"/(plan["job_key"]+".media-cache-heating-hosted.lock")),
    ]
    # Every phase owns a never-before-created child of its own canonical key.
    # No previous upload, Chat, compiler, SDK, root or foreign cache is reused.
    cache = P(plan["derived"])/args.attempt
    assert not os.path.lexists(cache)
    leasepath = LEDGER/"leases"/("pinkha-next-media-cache-heating-hosted-255b921a-"+args.attempt+".json")
    assert not os.path.lexists(leasepath)
    lease = {**plan,"workspace":str(WORK),"state":"running","phase":"ALLOCATED",
             "pid":os.getpid(),"pgid":os.getpgid(0),"started":now(),
             "agent_id":AGENT,"conversation_id":CONVERSATION,"run":RUN,
             "source_head":args.source,"estimate_incremental_bytes":OWN_DISK+SOURCE_DISK,
             "estimate_memory_bytes":OWN_MEMORY+SOURCE_MEMORY,"simulator":False,
             "native_disk_bytes":OWN_DISK,"native_memory_bytes":OWN_MEMORY,
             "source_disk_bytes":SOURCE_DISK,"source_memory_bytes":SOURCE_MEMORY,
             "execution":"Original f34 host and actual whole MediaCacheHeating source; no SDK producer",
             "cache_reuse_safe":False}
    lease_save()
    r["lease_path"] = str(leasepath)
    cache.mkdir(parents=True,exist_ok=False)
    cache_owner = phase/"cache-owner.json"
    put(cache_owner,{"agent_id":AGENT,"conversation_id":CONVERSATION,"run":RUN,
                     "workspace":str(WORK),"cache":str(cache),"source_sha":args.source,
                     "lease":str(leasepath),"cache_reuse_safe":False,"createdAt":now()})
    sdk_before = sdk_inventory(recipe)
    put(phase/"sdk-runtime-inputs-before.json",sdk_before)
    r["sdk_runtime_before_sha256"] = sha(phase/"sdk-runtime-inputs-before.json")
    r["sdk_roots"] = len(sdk_before)
    r["status"] = "PREPARING_ORIGINAL_HOST_PROJECT"
    admission = {"schema":"pinkha.original-media-cache-heating-native-admission/1",
                 "agent_id":AGENT,"conversation_id":CONVERSATION,"run":RUN,
                 "source_sha":args.source,"cohort":args.cohort,"stage":"PREPARING_PROJECT",
                 "phase":"prepare-original-project","controller_pid":os.getpid(),
                 "controller_pgid":os.getpgid(0),"original_producer_overlap":False,
                 "fresh_resource_guards_passed":True,"lease_path":str(leasepath),
                 "source_binding_sha256":BINDING_SHA}
    admission_path = phase/"project-admission.json"
    capacity("capacity_before_project")
    original_process_observation("original_execution_before_project")
    put(admission_path,admission)
    row,out,err = command("prepare-original-project",
        [sys.executable,str(generator),"--source",str(repo),"--source-sha",args.source,
         "--cohort",args.cohort,"--output",str(phase/"project"),
         "--admission",str(admission_path),"--recipe-sha256",RECIPE_SHA,
         "--expected-generator-sha256",GENERATOR_SHA],120)
    assert reconcile_generator("generator_read_closure_after_preparation"), "CLOSURE_PENDING: actual nested generator readers"
    assert row["exit"] == 0,"Original project preparation failed; retain its exact diagnostics"
    prepared_path = phase/"project/project-preparation-receipt.json"
    prepared = json.loads(prepared_path.read_bytes())
    assert prepared["status"] == "ORIGINAL_HOST_PROJECT_PREPARED_ZERO_COMPILERS_ZERO_TESTS"
    assert prepared["allOwnReadChildrenClosed"] is True and prepared["sourceStable"] is True
    assert prepared["sourceSHA"] == args.source and prepared["generatorSHA256"] == GENERATOR_SHA
    assert prepared["recipeSHA256"] == RECIPE_SHA and prepared["cohort"] == args.cohort
    assert prepared["sourceBindingSHA256"] == BINDING_SHA and prepared["successfulProjectPreparation"] is True
    assert prepared["hostNonceArgumentSupplied"] is False
    for observed in prepared["commands"]:
        assert observed["pidAbsent"] is True and observed["groupAbsent"] is True
    r["project_preparation_receipt"] = {"path":str(prepared_path),"sha256":sha(prepared_path),
                                       "readChildProofs":prepared["commands"]}
    project = phase/"project/OriginalMediaCacheHeating.xcodeproj"
    assert sha(project/"project.pbxproj") == prepared["projectSHA256"]
    # Actual list-only check of this generated project. No package graph exists.
    listing = json.loads(run([DEV+"/usr/bin/xcodebuild","-list","-json","-project",str(project),
                              "-disableAutomaticPackageResolution"],60))
    assert set(listing["project"]["targets"]) == {
        "OriginalMediaCacheHeatingComponent","OriginalMediaCacheHeatingHost","OriginalMediaCacheHeatingTests"}
    assert "OriginalMediaCacheHeatingComponent" in listing["project"]["schemes"]
    r["actual_project_list"] = listing
    if args.phase == "test":
        admit_device()
        lease["simulator"] = PRIOR_DEVICE
        lease["device_handoff_authorization_sha256"] = args.device_authorization_sha256
        lease_save()
    capacity("capacity_before_native")
    original_process_observation("original_execution_before_native")
    if args.phase == "test":
        assert device_snapshot("simulator_before_owned_boot")["state"] == "Shutdown"
        # Set before dispatch so ambiguous boot outcomes remain owned/held.
        simulator_touched = True
        row,out,err = command("owned-device-boot",["/usr/bin/xcrun","simctl","boot",PRIOR_DEVICE],45)
        assert row["exit"] == 0,"Owned device boot failed"
        row,out,err = command("owned-device-bootstatus",
                              ["/usr/bin/xcrun","simctl","bootstatus",PRIOR_DEVICE,"-b"],120)
        assert row["exit"] == 0 and device_snapshot("simulator_booted")["state"] == "Booted"
    destination = "generic/platform=iOS Simulator" if args.phase=="build" else "platform=iOS Simulator,id="+PRIOR_DEVICE
    result = phase/"OriginalMediaCacheHeating.xcresult"
    cmd = [DEV+"/usr/bin/xcodebuild","build-for-testing" if args.phase=="build" else "test",
           "-project",str(project),"-scheme","OriginalMediaCacheHeatingComponent",
           "-configuration","Debug","-destination",destination,"-derivedDataPath",str(cache),
           "-resultBundlePath",str(result),"-jobs","1","-parallel-testing-enabled","NO",
           "-disableAutomaticPackageResolution","-skipPackageUpdates",
           "CLANG_MODULE_CACHE_PATH="+str(cache/"ModuleCache.noindex"),
           "SWIFT_MODULE_CACHE_PATH="+str(cache/"ModuleCache.noindex")]
    for name in sorted({x.split("/")[0] for x in r["expected_case_names"]}):
        cmd.append("-only-testing:OriginalMediaCacheHeatingTests/"+name)
    capacity("capacity_at_native_dispatch")
    original_process_observation("original_execution_at_native_dispatch")
    verify_generated_inputs(prepared,"generated_inputs_before_native")
    r["status"] = "ORIGINAL_NATIVE_BUILD" if args.phase=="build" else "ORIGINAL_NATIVE_TESTS"
    r["native_dispatched_at"] = now()
    save()
    row,out,err = command("original-native-xcode",cmd,900)
    r["native_exit_code"] = row["exit"]
    # Preserve raw negative/large native results; keep the OS controller domain bounded.
    native_exit = row["exit"]
    assert isinstance(native_exit,int) and not isinstance(native_exit,bool)
    exit_code = native_exit if 0 <= native_exit < 125 else 1
    if args.phase == "test" and result.is_dir():
        for sub in ["summary","tests"]:
            row2,path2,err2 = command("xcresult-"+sub,
                ["/usr/bin/xcrun","xcresulttool","get","test-results",sub,"--path",str(result)],60)
            r["xcresult_"+sub] = {"exit":row2["exit"],"path":str(path2),
                                  "sha256":sha(path2),"stderrSHA256":sha(err2)}
            assert row2["exit"] == 0 and path2.stat().st_size <= 16*MIB
        cases = actual_cases(json.loads((phase/"xcresult-tests.stdout").read_bytes()),r["expected_case_names"])
        r["actual_cases"] = cases
        r["tests_run"] = len(cases)
        r["actual_case_counts"] = {value:sum(x["result"]==value for x in cases)
                                   for value in ["Passed","Failed","Skipped"]}
        put(phase/"actual-cases.json",{"expected":r["expected_case_names"],"actual":cases,
                                      "counts":r["actual_case_counts"]})
        save()
        if not cases:
            assert native_exit != 0, "Native exit zero with zero actual methods is not test success"
            r["zero_method_native_failure"] = True
            r["status"] = "ORIGINAL_HOST_COMPILE_OR_LAUNCH_FAILURE_ZERO_METHODS_RETAINED"
        else:
            assert len(cases) == 14, "Partial original baseline execution retained without full qualification"
            assert sorted(x["sourceCase"] for x in cases) == r["expected_case_names"]
            assert r["actual_case_counts"]["Skipped"] == 0, "Original baseline skipped source fixtures"
            test_result_reconciled = True
            r["actual_cases_exact_source_membership"] = True
            r["baseline_reproduced_failures"] = r["actual_case_counts"]["Failed"]
            if r["actual_case_counts"]["Failed"] == 0:
                assert native_exit == 0, "Native infrastructure error despite passed cases remains a failure"
            else:
                assert native_exit != 0, "Native exit conflicts with failed source cases"
            collect_fixture_witnesses()
            r["status"] = "ORIGINAL_MEDIA_CACHE_HEATING_BASELINE14_ACTUAL_RESULTS_RETAINED"
    elif args.phase == "test":
        raise AssertionError("No actual native xcresult; test execution remains unqualified")
    else:
        r["tests_run"] = 0
        r["status"] = "ORIGINAL_HOST_BUILD_FOR_TESTING_PASS_ZERO_TESTS" if exit_code == 0 else "ORIGINAL_HOST_BUILD_FAILURE_RETAINED"
except BaseException as error:
    r["error"] = {"type":type(error).__name__,"message":str(error),"traceback":traceback.format_exc()}
    if not r.get("native_dispatched_at"):
        r["status"] = "NO_NATIVE_DISPATCH_FAILURE_RETAINED"
        exit_code = 2 if lease is None else 1
    else:
        r["status"] = "NATIVE_OR_CONTROLLER_FAILURE_RETAINED"
        if exit_code in (0,125,None):
            exit_code = 1
finally:
    finalizing = True
    signal.setitimer(signal.ITIMER_REAL,0)
    DEADLINE = min(HARD_DEADLINE,time.monotonic()+300)
    r["bounded_postflight"] = {"maximumSeconds":300,"maximumTotalSeconds":2700,"started":now()}
    # Only actual still-unreaped handles may authorize cleanup. No stored numeric
    # identity, including a reaped leader with surviving group members, is signalled.
    for label,p in children:
        if id(p) not in retired_popen_identities:
            try:
                r.setdefault("exception_owned_cleanup",[]).append({"label":label,**stop_owned(p)})
            except BaseException as error:
                r.setdefault("exception_owned_cleanup",[]).append({"label":label,"error":repr(error)})
    nested_closed = reconcile_generator("generator_read_closure_final")
    preliminary = [current_child_closure(label,p) for label,p in children]
    launch_unknown = any(x.get("launchIdentityUnknown") is True for x in r["commands"])
    process_closed = not launch_unknown and all(
        x["parentReaped"] and x["signalAuthorityRetired"] and x["pidAbsent"] and x["groupAbsent"]
        for x in preliminary)
    if simulator_admitted:
        if process_closed and nested_closed:
            try:
                return_device()
            except BaseException as error:
                r["simulator_return_error"] = repr(error)
                r["owned_simulator_returned_shutdown"] = False
        else:
            r["simulator_return_deferred"] = "Unresolved owned child/reader identity; device and allocation remain held"
            r["owned_simulator_returned_shutdown"] = False
    prelim_closed = process_closed and nested_closed
    if simulator_admitted:
        prelim_closed = prelim_closed and r.get("owned_simulator_returned_shutdown") is True
    if prelim_closed:
        try:
            postflight_custody()
        except BaseException as error:
            r["postflight_custody_error"] = repr(error)
    else:
        r["postflight_custody_deferred"] = "Original live or unresolved owned processes/device; all inputs retained"
    closure = [current_child_closure(label,p) for label,p in children]
    launch_unknown = any(x.get("launchIdentityUnknown") is True for x in r["commands"])
    all_closed = nested_closed and not launch_unknown and all(
        x["parentReaped"] and x["signalAuthorityRetired"] and x["pidAbsent"] and x["groupAbsent"]
        for x in closure)
    if simulator_admitted:
        all_closed = all_closed and r.get("owned_simulator_returned_shutdown") is True
    r["owned_process_closure"] = closure
    r["all_owned_processes_and_device_closed"] = all_closed
    r["actual_test_result_reconciled"] = test_result_reconciled
    r["runtime_result_qualified"] = bool(test_result_reconciled and all_closed and
        r.get("source_sdk_stable") is True and r.get("native_binary_custody_complete") is True and
        r.get("generated_inputs_after",{}).get("fullSourceExact") is True and
        r.get("actual_fixture_witnesses",{}).get("allActualSourceMethodsCovered") is True)
    r["cache_reuse_safe"] = bool(all_closed and r.get("source_sdk_stable") is True and
        r.get("native_binary_custody_complete") is True and
        r.get("generated_inputs_after",{}).get("fullSourceExact") is True and
        r.get("prepared_project_custody",{}).get("fullTreeStable") is True and
        r.get("complete_source_copy",{}).get("files") == len(source_inputs))
    if exit_code == 0 and not r["cache_reuse_safe"]:
        exit_code = 1
        r["native_result_before_custody_failure"] = r["status"]
        r["status"] = "POSTFLIGHT_OR_CUSTODY_FAILURE_RETAINED"
    if not all_closed:
        exit_code = 125
        r["status"] = "CLOSURE_PENDING"
    r["finished_at"] = now()
    r["readerPeakRSSBytes"] = int(resource.getrusage(resource.RUSAGE_SELF).ru_maxrss)
    r["largestReapedChildRSSBytes"] = int(resource.getrusage(resource.RUSAGE_CHILDREN).ru_maxrss)
    r["rssMeasurementBoundary"] = "Kernel high-water observations, not a sampled simultaneous physical peak of all descendant processes"
    r["free_after"] = shutil.disk_usage("/System/Volumes/Data").free
    r["lease_finished"] = False
    if lease is not None:
        lease.update(owned_process_closure=closure,nested_read_closure=r.get("generator_read_closure_final"),
                     cache_reuse_safe=r["cache_reuse_safe"],
                     after_bytes=r["free_after"],status=r["status"],exit_code=exit_code)
        if all_closed:
            lease.update(state="finished",finished=now(),closure_state="verified")
            lease.pop("child_pid",None)
            r["lease_finished"] = True
        else:
            lease.update(state="running",phase="CLOSURE_PENDING",closure_pending=True,
                         closure_state="pending",controller_returned_at=now())
        lease_save()
    else:
        r["own_native_lease_never_created"] = True
    if cache_owner is not None:
        put(cache_owner,{"agent_id":AGENT,"conversation_id":CONVERSATION,"run":RUN,
                         "workspace":str(WORK),"cache":str(cache),"source_sha":args.source,
                         "lease":str(leasepath),"cache_reuse_safe":r["cache_reuse_safe"],
                         "held_for_custody":not r["cache_reuse_safe"],"finished_at":now()})
    r["controller_exit_code"] = exit_code
    save()
    for f in reversed(locks):
        fcntl.flock(f.fileno(),fcntl.LOCK_UN)
        f.close()
    print(json.dumps({k:r.get(k) for k in [
        "status","source_sha","cohort","phase","native_exit_code","actual_case_counts",
        "tests_run","actual_xctest_nodes_observed","source_sdk_stable","native_binary_custody_complete",
        "runtime_result_qualified","all_owned_processes_and_device_closed","cache_reuse_safe",
        "lease_finished","controller_exit_code","error"
    ]}),flush=True)
sys.exit(exit_code)
