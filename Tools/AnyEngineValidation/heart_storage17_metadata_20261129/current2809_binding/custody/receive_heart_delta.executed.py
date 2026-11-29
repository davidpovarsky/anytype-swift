#!/usr/bin/env python3
"""One reviewed source-only SSH carrier, with original metadata-owner cleanup."""
import sys
sys.dont_write_bytecode = True
import argparse
import hashlib
import json
import os
from pathlib import Path
import selectors
import shutil
import signal
import stat
import subprocess
import tarfile
import time

BASE = Path("/var/lib/pinkha-heart-current-storage17-source-transfer-20261129-prepared1")
OUTPUT = Path("/var/lib/pinkha-heart-current-storage17-source-20261129-1")
MIB = 1024**2
FLOOR = 640 * MIB
ADMISSION = 960 * MIB
OWNED_CAP = 192 * MIB
ARCHIVE_CAP = 96 * MIB
BODY_BYTES = 68707094
TERMINAL_RESERVE = MIB
CLEANING = False
SIGNAL_HANDLERS = {}
TIMER_ARMED = False
START = time.monotonic()
END = START + 240
FIELDS = ("st_dev", "st_ino", "st_size", "st_mode", "st_uid", "st_gid",
          "st_nlink", "st_mtime_ns", "st_ctime_ns")
R = {"schema": "pinkha-current-heart-source-carrier-receipt-v1",
     "status": "FAIL", "startedUnix": time.time(), "requests": [],
     "allKnownGroupsClosed": True, "firstFailure": None, "secondaryErrors": [],
     "nativeBuilds": 0, "testsExecuted": 0, "sourceActivations": 0,
     "sourceAccountDataRead": False, "macFilesCreated": 0}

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
        require(count <= 8192, "source_output_entry_bound")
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

def check(phase=None):
    require(not R.get("interruptions"), "source_carrier_interrupted")
    require(time.monotonic() < END, "source_carrier_240s_deadline")
    if phase is not None:
        require(time.monotonic() - phase < 180, "source_ssh_180s_deadline")
    free = shutil.disk_usage("/").free
    require(free >= FLOOR, "source_carrier_640MiB_live_floor")
    allocated = owned_allocated()
    require(allocated <= OWNED_CAP - TERMINAL_RESERVE,
            "source_carrier_192MiB_aggregate_with_terminal_reserve")
    R["minimumFreeBytes"] = min(free, R.get("minimumFreeBytes", free))
    R["peakOwnedAllocatedBytes"] = max(allocated, R.get("peakOwnedAllocatedBytes", 0))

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


def stream(spec, producer_ref):
    global CLEANING
    check()
    require(not R["requests"], "one_source_ssh_invocation_only")
    argv = ["/usr/sbin/runuser", "-u", "ubuntu", "--", "/usr/bin/ssh", "-T",
            "-o", "StrictHostKeyChecking=yes", "-o", "BatchMode=yes",
            "-o", "ConnectTimeout=10", "-o", "ServerAliveInterval=5",
            "-o", "ServerAliveCountMax=2", "scaleway-mac",
            "env PYTHONDONTWRITEBYTECODE=1 /opt/homebrew/opt/python@3.12/bin/python3.12 -"]
    row = {"role": "stream-current-heart-source-delta", "argv": argv,
           "startedUnix": time.time(), "signals": [], "allKnownGroupsClosed": True,
           "sourceProducer": producer_ref, "stdoutBytes": 0, "stderrBytes": 0}
    R["requests"].append(row)
    row["startedRecord"] = write("source-stream.started.json",
        (json.dumps(row, sort_keys=True, indent=2) + "\n").encode(), 65536)
    producer = Path(producer_ref["path"])
    stable_read(producer, 2*MIB, producer_ref)
    descriptor = os.open(producer, os.O_RDONLY | os.O_NOFOLLOW | os.O_NOATIME)
    original = OUTPUT / "source-stream.stdout.original.tar.gz"
    error_path = OUTPUT / "source-stream.stderr.original.log"
    phase = time.monotonic()
    p = None
    failure = None
    out_hash, err_hash = hashlib.sha256(), hashlib.sha256()
    out_fd = err_fd = None
    try:
        out_fd = os.open(original, os.O_WRONLY | os.O_CREAT | os.O_EXCL | os.O_NOFOLLOW, 0o600)
        err_fd = os.open(error_path, os.O_WRONLY | os.O_CREAT | os.O_EXCL | os.O_NOFOLLOW, 0o600)
        p = subprocess.Popen(argv, cwd=OUTPUT, stdin=descriptor, stdout=subprocess.PIPE,
                             stderr=subprocess.PIPE, start_new_session=True)
        row["process"] = {"pid": p.pid, "pgid": p.pid}
        row["allKnownGroupsClosed"] = False
        selector = selectors.DefaultSelector()
        try:
            for pipe, tag in ((p.stdout, "stdout"), (p.stderr, "stderr")):
                os.set_blocking(pipe.fileno(), False)
                selector.register(pipe, selectors.EVENT_READ, tag)
            while selector.get_map():
                check(phase)
                for key, _mask in selector.select(.1):
                    tag = key.data
                    used = row[tag + "Bytes"]
                    cap = ARCHIVE_CAP if tag == "stdout" else 65536
                    require(used < cap, "source_stream_output_bound")
                    data = os.read(key.fileobj.fileno(), min(65536, cap - used))
                    if not data:
                        selector.unregister(key.fileobj)
                        continue
                    destination = out_fd if tag == "stdout" else err_fd
                    view = memoryview(data)
                    while view:
                        written = os.write(destination, view)
                        require(written > 0, "short_source_stream_disk_write")
                        view = view[written:]
                    (out_hash if tag == "stdout" else err_hash).update(data)
                    row[tag + "Bytes"] += len(data)
            p.wait(timeout=max(.01, min(180 - (time.monotonic() - phase), END - time.monotonic())))
            row["returncode"] = p.returncode
            require(p.returncode == 0, "source_ssh_nonzero")
        finally:
            selector.close()
    except BaseException as caught:
        failure = caught
        row["failure"] = err(caught)
        latch(caught, "source-stream")
    finally:
        CLEANING = True
        try:
            cleanup(p, row)
        except BaseException as caught:
            row["allKnownGroupsClosed"] = False
            row.setdefault("cleanupErrors", []).append(err(caught))
            latch(caught, "source-stream-owned-cleanup")
            if failure is None:
                failure = caught
        if p is not None:
            row["directChildReturnCode"] = p.poll()
            if p.poll() is None:
                row["allKnownGroupsClosed"] = False
                row["cleanupFailure"] = "owned_direct_child_not_reaped"
            for pipe in (p.stdout, p.stderr):
                if pipe is not None:
                    try:
                        pipe.close()
                    except BaseException as caught:
                        latch(caught, "source-stream-pipe-close")
                        if failure is None:
                            failure = caught
        for fd in (descriptor, out_fd, err_fd):
            if fd is not None:
                try:
                    if fd != descriptor:
                        os.fsync(fd)
                except BaseException as caught:
                    latch(caught, "source-stream-fsync")
                    if failure is None:
                        failure = caught
                finally:
                    try:
                        os.close(fd)
                    except BaseException as caught:
                        latch(caught, "source-stream-fd-close")
                        if failure is None:
                            failure = caught
        CLEANING = False
        row["elapsedSeconds"] = time.monotonic() - phase
        row["stdout"] = {"path": str(original), "bytes": row["stdoutBytes"], "sha256": out_hash.hexdigest()}
        row["stderr"] = {"path": str(error_path), "bytes": row["stderrBytes"], "sha256": err_hash.hexdigest()}
        R["allKnownGroupsClosed"] = R["allKnownGroupsClosed"] and row["allKnownGroupsClosed"]
        try:
            row["closureRecord"] = write("source-stream.closure.json",
                (json.dumps(row, sort_keys=True, indent=2) + "\n").encode(), 65536, terminal=True)
        except BaseException as caught:
            latch(caught, "source-stream-terminal-record")
            if failure is None:
                failure = caught
    if failure is not None:
        raise failure
    require(row["allKnownGroupsClosed"] and row["stderrBytes"] == 0
            and row["directChildReturnCode"] == 0, "positive_source_transport_closure_required")
    require(stable_read(producer, 2*MIB, producer_ref) is not None, "source_producer_after")
    return original, row

def qualify(original, spec, stream_row):
    check()
    archived = stable_read(original, ARCHIVE_CAP, stream_row["stdout"])
    expected = {}
    records, seen, custody = [], set(), None
    # Only the at-most96MiB original stream is in memory; extraction is create-only.
    original_map = None
    import io
    with tarfile.open(fileobj=io.BytesIO(archived), mode="r:gz") as tar:
        for item in tar:
            check()
            name = item.name
            if name == "whole-source-map.original.json":
                require(not seen and item.isfile() and item.mode == 0o600
                        and item.size == spec["sourceMap"]["bytes"] and item.size <= 2*MIB
                        and item.uid == item.gid == item.mtime == 0 and not item.pax_headers,
                        "first_exact_original_source_map")
                body = tar.extractfile(item).read(item.size + 1)
                require(len(body) == item.size and hashlib.sha256(body).hexdigest() == spec["sourceMapSHA256"],
                        "whole_original_source_map_pin")
                original_map_raw = body
                original_map = json.loads(body)
                require(original_map["virtualTreeAfterGeneration"] == spec["heartTree"]
                        and len(original_map["files"]) == 2809
                        and sum(r["bytes"] for r in original_map["files"]) == BODY_BYTES,
                        "complete_2809_source_map")
                spec["files"] = [{"path": "heart/" + r["path"], "sourcePath": r["wholeBodyPath"],
                                  "bytes": r["bytes"], "sha256": r["sha256"],
                                  "gitBlob": r["gitBlob"], "mode": r["mode"]}
                                 for r in original_map["files"]]
                expected = {r["path"]: r for r in spec["files"]}
                require(len(expected) == 2809, "unique_2809_source_rows")
                R["originalSourceMap"] = write(name, body, 2*MIB)
                seen.add(name)
                continue
            require(original_map is not None and item.isfile() and name not in seen
                    and (name in expected or name == "carrier-custody.original.json")
                    and not (set(item.pax_headers) - {"path"})
                    and ("path" not in item.pax_headers or item.pax_headers["path"] == name),
                    "exact_regular_carrier_inventory_required")
            seen.add(name)
            if name == "carrier-custody.original.json":
                require(item.size <= 8*MIB and item.mode == 0o600,
                        "bounded_source_custody_record")
                body = tar.extractfile(item).read(item.size + 1)
                require(len(body) == item.size, "source_custody_size")
                custody = json.loads(body)
                R["sourceCustody"] = write(name, body, 8*MIB)
                continue
            row = expected[name]
            require(item.size == row["bytes"] and item.mode == row["mode"]
                    and item.uid == item.gid == item.mtime == 0,
                    "source_carrier_member_identity")
            body = tar.extractfile(item).read(item.size + 1)
            require(len(body) == row["bytes"] and hashlib.sha256(body).hexdigest() == row["sha256"]
                    and hashlib.sha1(b"blob " + str(len(body)).encode() + b"\0" + body).hexdigest() == row["gitBlob"],
                    "source_carrier_whole_hash_or_git_blob_changed")
            ref = write(name, body, 12*MIB, mode=row["mode"])
            records.append({"relativePath": name, "mode": row["mode"], "gitBlob": row["gitBlob"], "reference": ref})
    require(seen == set(expected) | {"carrier-custody.original.json", "whole-source-map.original.json"},
            "complete_source_carrier_membership")
    require(isinstance(custody, dict)
            and custody["status"] == "PASS_WHOLE_CURRENT_HEART_SOURCE_TREE_ONLY"
            and custody["sourceManifestSHA256"] == spec["sourceManifestSHA256"]
            and custody["sourceMapSHA256"] == spec["sourceMapSHA256"]
            and custody["heartTree"] == spec["heartTree"]
            and custody["childrenStarted"] == custody["filesCreated"] == custody["nativeBuilds"] == custody["testsExecuted"] == 0
            and custody["fileCount"] == 2809 and custody["logicalBodyBytes"] == BODY_BYTES
            and [r["path"] for r in custody["files"]] == [r["path"] for r in spec["files"]],
            "actual_complete_source_only_producer_receipt")
    map_proof = custody["sourceMapOriginal"]
    require(map_proof["reference"] == spec["sourceMap"]
            and all(map_proof["before"][k] == map_proof["after"][k]
                    == map_proof["namedAfter"][k] == map_proof["final"][k] for k in FIELDS),
            "whole_source_map_final_custody")
    for row, proof in zip(spec["files"], custody["files"]):
        require(all(proof[k] == row[k] for k in ("path", "bytes", "sha256", "gitBlob", "mode"))
                and all(proof["before"][k] == proof["after"][k] == proof["namedAfter"][k] == proof["final"][k] for k in FIELDS)
                and proof["sourceLocatorSHA256"] == hashlib.sha256(row["sourcePath"].encode()).hexdigest(),
                "actual_source_before_after_identity_or_body_join")
    R["extractedSourceFiles"] = len(records)
    R["sourceBodies"] = write("source-bodies-index.json",
        (json.dumps(records, sort_keys=True, indent=2) + "\n").encode(), 2*MIB)
    oracle_map = json.loads(original_map_raw)
    location_ops = []
    for row in oracle_map["files"]:
        previous = row["wholeBodyPath"]
        target = str(OUTPUT / "heart" / row["path"])
        row["wholeBodyPath"] = target
        location_ops.append({"path": row["path"], "before": previous, "after": target})
    raw_oracle_map = (json.dumps(oracle_map, sort_keys=True, indent=2) + "\n").encode()
    R["oracleSourceMap"] = write("oracle-source-map.json", raw_oracle_map, 2*MIB)
    restored = json.loads(raw_oracle_map)
    for row, op in zip(restored["files"], location_ops):
        require(row["path"] == op["path"] and row["wholeBodyPath"] == op["after"],
                "oracle_location_inverse_after")
        row["wholeBodyPath"] = op["before"]
    require((json.dumps(restored, sort_keys=True, indent=2) + "\n").encode() == original_map_raw,
            "whole_original_source_map_location_inverse")
    R["oracleLocationInverse"] = write("oracle-location-inverse.json",
        (json.dumps({"before": R["originalSourceMap"], "after": R["oracleSourceMap"],
                     "operations": location_ops, "wholeBeforeRestored": True},
                    sort_keys=True, indent=2) + "\n").encode(), 2*MIB)
    R["sourceRoot"] = str(OUTPUT / "heart")
    R["sourceCarrier"] = stream_row["stdout"]
    R["remotePythonExitScope"] = "SSH_EXIT_ZERO_AFTER_ZERO_CHILD_PRODUCER_COMPLETED"
    return custody

def main():
    global TIMER_ARMED
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--plan", type=Path, required=True)
    parser.add_argument("--plan-sha256", required=True)
    args = parser.parse_args()
    try:
        require(os.geteuid() == 0 and sys.platform.startswith("linux"), "original_oracle_source_owner")
        require(args.plan.parent == BASE and len(args.plan_sha256) == 64, "fixed_source_plan_path")
        raw_plan = stable_read(args.plan, 2*MIB)
        require(hashlib.sha256(raw_plan).hexdigest() == args.plan_sha256, "source_plan_whole_hash")
        plan = json.loads(raw_plan)
        require(plan["schema"] == "pinkha-current-heart-source-carrier-plan-v1"
                and plan["readyToExecute"] is True
                and plan["rootWindow"]["status"] == "ROOT_AUTHORIZED_CURRENT_HEART_SOURCE_CARRIER"
                and plan["rootWindow"]["maxInvocations"] == 1
                and plan["outputRoot"] == str(OUTPUT)
                and plan["admissionBytes"] == ADMISSION and plan["liveFloorBytes"] == FLOOR
                and plan["ownedCapBytes"] == OWNED_CAP and plan["activeSeconds"] == 240
                and plan["sshCommandSeconds"] == 180 and plan["remoteProducerSeconds"] == 120
                and plan["nativeBuilds"] == plan["testsExecuted"] == plan["sourceActivations"] == 0,
                "exact_source_only_root_window_required")
        stable_read(Path(__file__), 65536, plan["receiver"])
        spec = json.loads(stable_read(BASE / "carrier-spec.json", 2*MIB, plan["spec"]))
        stable_read(BASE / "stream_heart_delta.py", 2*MIB, plan["producer"])
        require(plan["rootWindow"]["sourceManifestSHA256"] == spec["sourceManifestSHA256"]
                and plan["rootWindow"]["sourceMapSHA256"] == spec["sourceMapSHA256"]
                and plan["rootWindow"]["receiverSHA256"] == plan["receiver"]["sha256"]
                and plan["rootWindow"]["producerSHA256"] == plan["producer"]["sha256"]
                and plan["rootWindow"]["admissionBytes"] == ADMISSION
                and plan["rootWindow"]["liveFloorBytes"] == FLOOR
                and plan["rootWindow"]["ownedCapBytes"] == OWNED_CAP,
                "root_window_exact_source_and_resource_binding")
        R["plan"] = {"path": str(args.plan), "bytes": len(raw_plan), "sha256": args.plan_sha256}
        R["sourceManifestSHA256"] = spec["sourceManifestSHA256"]
        R["sourceMapSHA256"] = spec["sourceMapSHA256"]
        R["heartTree"] = spec["heartTree"]
        require(BASE.resolve() == BASE and not os.path.lexists(OUTPUT), "fresh_carrier_namespace")
        free = shutil.disk_usage("/").free
        print(json.dumps({"stage": "before_admission", "freeBytes": free,
                          "requiredBytes": ADMISSION, "output": str(OUTPUT)}), flush=True)
        require(free >= ADMISSION, "source_carrier_960MiB_fresh_admission")
        R["actualFreeBytesBefore"] = free
        require(signal.getitimer(signal.ITIMER_REAL) == (0.0, 0.0), "no_existing_source_timer")
        for signum in (signal.SIGALRM, signal.SIGTERM, signal.SIGINT):
            SIGNAL_HANDLERS[signum] = signal.getsignal(signum)
            signal.signal(signum, interrupted)
        signal.setitimer(signal.ITIMER_REAL, max(.001, END - time.monotonic()))
        TIMER_ARMED = True
        OUTPUT.mkdir(mode=0o700)
        R["executedSource"] = write("receive_heart_delta.executed.py",
            stable_read(Path(__file__), 65536, plan["receiver"]), 65536)
        original, stream_row = stream(spec, plan["producer"])
        qualify(original, spec, stream_row)
        stable_read(BASE / "carrier-spec.json", 2*MIB, plan["spec"])
        stable_read(BASE / "stream_heart_delta.py", 2*MIB, plan["producer"])
        stable_read(args.plan, 2*MIB, R["plan"])
        check()
        R["status"] = "PASS_EXACT_2809_HEART_SOURCE_CARRIER_NOT_ACTIVATED"
    except BaseException as caught:
        latch(caught, "source-carrier")
        R["status"] = "FAIL_RETAINED_NO_RETRY"
    finally:
        if TIMER_ARMED:
            signal.setitimer(signal.ITIMER_REAL, 0)
        for signum, previous in SIGNAL_HANDLERS.items():
            signal.signal(signum, previous)
        R["finishedUnix"] = time.time()
        R["elapsedSeconds"] = time.monotonic() - START
        R["freeBytesAfter"] = shutil.disk_usage("/").free
        receipt = None
        if OUTPUT.exists():
            try:
                R["ownedAllocatedBeforeReceipt"] = owned_allocated()
                receipt = write("receipt.json",
                    (json.dumps(R, sort_keys=True, indent=2) + "\n").encode(), MIB, terminal=True)
            except BaseException as caught:
                latch(caught, "carrier-final-receipt")
                R["status"] = "FAIL_RETAINED_NO_RETRY"
        print(json.dumps({"status": R["status"], "receipt": receipt,
                          "sourceCarrier": R.get("sourceCarrier"),
                          "extractedSourceFiles": R.get("extractedSourceFiles"),
                          "oracleSourceMap": R.get("oracleSourceMap"),
                          "sourceRoot": R.get("sourceRoot"),
                          "allKnownGroupsClosed": R["allKnownGroupsClosed"],
                          "firstFailure": R["firstFailure"], "secondaryErrors": R["secondaryErrors"],
                          "freeBytesAfter": R["freeBytesAfter"]}), flush=True)
    return 0 if R["status"] == "PASS_EXACT_2809_HEART_SOURCE_CARRIER_NOT_ACTIVATED" else 1

if __name__ == "__main__":
    raise SystemExit(main())
