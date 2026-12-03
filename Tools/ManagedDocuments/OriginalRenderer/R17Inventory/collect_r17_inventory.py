#!/usr/bin/env python3
"""Source-only preparation: bounded normal-m1 R17 inventory, never a build admission.

Root must review this source and explicitly run it. It imports only the standard
library, reads the original source/caches/routes, briefly holds both existing
flocks, and writes only a fresh private evidence directory. No controller import,
source/cache restoration, resolver, compiler, test, cleanup, lease or peer action.
"""
from pathlib import Path, PurePosixPath
import argparse
import datetime
import fcntl
import hashlib
import json
import os
import platform
import pwd
import re
import resource
import shutil
import signal
import stat
import subprocess
import time

ROOT = Path("/Users/m1/builds/pro02-original-renderer-20261201")
BASE = Path("/Users/m1/validation/pinkha-managed-p1-a1076ca/pro02-native-editor")
DERIVED = Path("/Users/m1/caches/managed/derived/18941c25cfa2838a07d20239")
SOURCES = Path("/Users/m1/caches/managed/sources/18941c25cfa2838a07d20239")
PACKAGES = Path("/Users/m1/caches/managed/packages/77404701492c1775f316e0d0")
CHECKOUTS = SOURCES / "checkouts"
OWNER_LOCK = BASE / "original-framework-compile.lock"
WORKSPACE_LOCK = Path("/Users/m1/.local/state/mac-storage/locks/76c6f45835e630794208a188.workspace.lock")
MARKER = DERIVED / ".storage-pin"
SOURCE = "c629be50c471258497f9f166a47d159beaf99486"
EXPECTED_INPUT_SHA256 = "ec4a5a9fb3c8ed83f09e071b51e6818cd6bc14191a8077a62c2656443a4e99c2"
COLLECTION_SECONDS = 160
HARD_ALARM_SECONDS = 175
MAX_FILES = 2048
MAX_RECEIPT_BYTES = 4 * 1024 * 1024
DRIVERS = {"xcodebuild", "swift-build", "swift-test"}
COMPILERS = {"swift-frontend", "clang", "clang++", "ld", "ld64"}
HANLIN_VERIFIER_SHA256 = 'd2675724bc9d3aa66ccd5a3a6d8ba2bc32405990636aad324886c026454b368c'
HANLIN_CONTRACT_SHA256 = 'ee17f604cbec9b93cad1a785d06281764a8ea0a935442f1dfb10a46190ee8ec1'
EXPECTED_CONTROLLER_SHA256 = '0f9889be97f70290b6151f1d81b9eebf42341b195606fcf01b7f68706622f5d8'
ENV = os.environ.copy()
ENV.update(GIT_OPTIONAL_LOCKS="0", GIT_TERMINAL_PROMPT="0", LC_ALL="C", LANG="C")
START = None
RECEIPT = None
FILES = {}
FILE_STATES = {}
COMMANDS = []

class Refusal(Exception):
    pass

def require(ok, reason):
    if not ok:
        raise Refusal(reason)

def utc():
    return datetime.datetime.now(datetime.timezone.utc).isoformat()

def digest(data):
    return hashlib.sha256(data).hexdigest()

def check_time():
    require(START is not None and time.monotonic() - START < COLLECTION_SECONDS,
            "bounded-collection-window-ended")

def alarm_handler(signum, frame):
    raise Refusal("hard-collection-deadline")

def canonical_directory(path, owners=(501,)):
    check_time()
    require(path.is_absolute() and path.resolve() == path, "noncanonical-directory")
    s = path.lstat()
    require(stat.S_ISDIR(s.st_mode) and s.st_uid in owners, "directory-owner-or-type")
    return s

def safe_relative(value):
    p = PurePosixPath(value)
    require(value and not p.is_absolute() and ".." not in p.parts and str(p) == value,
            "relative-input-path-refused")
    return p

def file_state(s):
    return {"device": s.st_dev, "inode": s.st_ino, "uid": s.st_uid,
            "gid": s.st_gid, "bytes": s.st_size, "mode": stat.S_IMODE(s.st_mode),
            "mtimeNS": s.st_mtime_ns, "ctimeNS": s.st_ctime_ns}

def observe_file(path, role, expected=None, owners=(501,), maximum=1024 * 1024 * 1024,
                 retain_body=False):
    check_time()
    require(path.is_absolute() and path.resolve() == path, "noncanonical-file:" + role)
    before = path.lstat()
    require(stat.S_ISREG(before.st_mode) and before.st_uid in owners and
            0 <= before.st_size <= maximum, "file-type-owner-bound:" + role)
    fd = os.open(path, os.O_RDONLY | os.O_NOFOLLOW)
    chunks = [] if retain_body else None
    h = hashlib.sha256()
    try:
        opened = os.fstat(fd)
        require(file_state(opened) == file_state(before), "file-open-race:" + role)
        while True:
            check_time()
            data = os.read(fd, 1 << 20)
            if not data:
                break
            h.update(data)
            if chunks is not None:
                chunks.append(data)
        after = os.fstat(fd)
    finally:
        os.close(fd)
    require(file_state(before) == file_state(after) == file_state(path.lstat()),
            "file-changed-during-hash:" + role)
    row = {"path": str(path), "bytes": before.st_size, "sha256": h.hexdigest(),
           "mode": stat.S_IMODE(before.st_mode)}
    if expected:
        if expected.get("bytes") is not None:
            require(row["bytes"] == expected["bytes"], "original-size-drift:" + role)
        if expected.get("sha256") is not None:
            require(row["sha256"] == expected["sha256"], "original-body-drift:" + role)
        if expected.get("expectedUID") is not None:
            require(before.st_uid == expected["expectedUID"], "original-owner-drift:" + role)
        if expected.get("expectedMode") is not None:
            require(row["mode"] == expected["expectedMode"], "original-mode-drift:" + role)
    old = FILES.get(str(path))
    if old is not None:
        require(old == row and FILE_STATES[str(path)]["stat"] == file_state(after),
                "repeated-input-observation-drift:" + role)
        if role not in FILE_STATES[str(path)]["roles"]:
            FILE_STATES[str(path)]["roles"].append(role)
    else:
        require(len(FILES) < MAX_FILES, "file-inventory-bound")
        FILES[str(path)] = row
        FILE_STATES[str(path)] = {"stat": file_state(after), "roles": [role]}
    return (row, b"".join(chunks)) if retain_body else row

def command(argv, label, timeout=6, cwd=BASE, maximum=2 * 1024 * 1024,
            accepted=(0,), permit_stderr=True):
    check_time()
    remaining = COLLECTION_SECONDS - (time.monotonic() - START)
    require(remaining > 1, "no-command-time-left")
    t = time.monotonic()
    require(len(COMMANDS) < 400, "read-command-count-bound")
    record = {"label": label, "executable": Path(argv[0]).name, "startedUTC": utc()}
    COMMANDS.append(record)
    try:
        p = subprocess.run(argv, cwd=cwd, env=ENV, capture_output=True,
                           timeout=min(timeout, max(0.25, remaining - 0.5)))
    except subprocess.TimeoutExpired as error:
        record.update(state="READ_COMMAND_TIMED_OUT", seconds=time.monotonic() - t)
        raise Refusal("read-command-timeout:" + label) from error
    except BaseException:
        record.update(state="READ_COMMAND_INTERRUPTED", seconds=time.monotonic() - t)
        raise
    record.update(exit=p.returncode, seconds=time.monotonic() - t,
                  stdoutBytes=len(p.stdout), stdoutSHA256=digest(p.stdout),
                  stderrBytes=len(p.stderr), stderrSHA256=digest(p.stderr))
    require(len(p.stdout) <= maximum and len(p.stderr) <= 65536,
            "read-command-output-bound:" + label)
    require(p.returncode in accepted, "read-command-failed:" + label)
    require(permit_stderr or not p.stderr, "read-command-incomplete:" + label)
    return p

def git_status(path, label, expected_revision=None, untracked=False):
    # Porcelain-v2's branch.oid and changed rows give HEAD + tracked cleanliness
    # in one original read-only Git command. No index refresh or fsmonitor hook.
    canonical_directory(path)
    require(os.path.lexists(path / ".git"), "original-git-root-required:" + label)
    git_entry = (path / ".git").lstat()
    require(not stat.S_ISLNK(git_entry.st_mode) and
            (stat.S_ISREG(git_entry.st_mode) or stat.S_ISDIR(git_entry.st_mode)),
            "git-entry-type:" + label)
    p = command(["/usr/bin/git", "-c", "core.fsmonitor=false", "-c", "core.untrackedCache=false",
                 "-C", str(path), "status", "--porcelain=v2", "--branch",
                 "--untracked-files=all" if untracked else "--untracked-files=no",
                 "--ignore-submodules=none"],
                "git-status:" + label, timeout=4)
    lines = p.stdout.decode("utf-8", "strict").splitlines()
    heads = [x[len("# branch.oid "):] for x in lines if x.startswith("# branch.oid ")]
    require(len(heads) == 1 and re.fullmatch(r"[0-9a-f]{40}", heads[0]) is not None,
            "original-git-head-missing:" + label)
    tracked = [x for x in lines if not x.startswith("# ") and not x.startswith("? ")]
    require(not tracked, "tracked-git-drift:" + label)
    if expected_revision is not None:
        require(heads[0] == expected_revision, "original-git-revision-drift:" + label)
    return {"revision": heads[0], "trackedStatus": "",
            "untracked": [x[2:] for x in lines if x.startswith("? ")]}

def process_snapshot(label):
    p = command(["/bin/ps", "-axo", "pid=,ppid=,pgid=,uid=,lstart=,state=,comm="],
                "process-identities:" + label, timeout=5)
    rows = []
    for line in p.stdout.decode("utf-8", "replace").splitlines():
        fields = line.split(None, 10)
        require(len(fields) == 11, "process-identity-row-shape")
        rows.append({"pid": int(fields[0]), "ppid": int(fields[1]), "pgid": int(fields[2]),
                     "uid": int(fields[3]), "start": " ".join(fields[4:9]),
                     "state": fields[9], "basename": Path(fields[10]).name})
    require(len(rows) <= 20000, "process-census-bound")
    return rows

def path_scope(value):
    # APFS may display the same original /Users path with the Data prefix.
    if value.startswith("/System/Volumes/Data/Users/m1/"):
        value = value[len("/System/Volumes/Data"):]
    if value.endswith(" (deleted)"):
        value = value[:-len(" (deleted)")]
    for role, path in [("owner-lock", OWNER_LOCK), ("workspace-lock", WORKSPACE_LOCK)]:
        if value == str(path):
            return role
    for role, path in [("workspace", ROOT), ("derived", DERIVED),
                       ("sources", SOURCES), ("packages", PACKAGES)]:
        if value == str(path) or value.startswith(str(path) + "/"):
            return role
    return None

def scope_argument_observation(rows, label):
    selected = [r for r in rows if r["basename"] in DRIVERS | COMPILERS]
    require(len(selected) <= 512, "scope-argument-process-bound")
    if not selected:
        return {"candidateCount": 0, "matches": [], "rawArgumentsRetained": False}
    p = command(["/bin/ps", "-ww", "-p", ",".join(str(r["pid"]) for r in selected),
                 "-o", "pid=,command="], "scope-arguments:" + label, timeout=5,
                accepted=(0, 1), maximum=8 * 1024 * 1024)
    identities = {r["pid"]: r for r in selected}
    matches = []
    tokens = {"workspace": str(ROOT), "derived": str(DERIVED),
              "sources": str(SOURCES), "packages": str(PACKAGES),
              "original-project": "PinkhaAnyOriginalEditor.xcodeproj",
              "original-scheme": "PinkhaAnyOriginalEditor",
              "original-profile": "18941c25cfa2838a07d20239"}
    for line in p.stdout.decode("utf-8", "replace").splitlines():
        fields = line.strip().split(None, 1)
        if len(fields) != 2:
            continue
        pid = int(fields[0])
        require(pid in identities, "unexpected-scope-process")
        roles = sorted(k for k, value in tokens.items() if value in fields[1])
        if roles:
            matches.append({"process": identities[pid], "roles": roles})
    return {"candidateCount": len(selected), "matches": matches,
            "rawArgumentsRetained": False,
            "meaning": "Only selected driver/compiler argument strings were inspected for fixed owned scope tokens; no all-holder conclusion follows from absence."}

def lsof_scope(label):
    lsof = Path("/usr/sbin/lsof")
    if not lsof.is_file():
        return {"state": "UNAVAILABLE", "completeForSelectedNormalUID": False,
                "holders": [], "rawOutputRetained": False}
    p = command([str(lsof), "-nP", "-a", "-u", "501", "-F0pfn"],
                "normal-user-scope-handles:" + label, timeout=8,
                maximum=8 * 1024 * 1024, accepted=(0, 1))
    if p.returncode != 0 or p.stderr:
        return {"state": "INCOMPLETE", "completeForSelectedNormalUID": False,
                "exit": p.returncode, "stderrBytes": len(p.stderr),
                "stderrSHA256": digest(p.stderr), "holders": [],
                "rawOutputRetained": False}
    pid = None
    fd_kind = None
    hits = set()
    saw_process = False
    for token in p.stdout.split(b"\0"):
        token = token.lstrip(b"\n")
        if not token:
            continue
        kind, value = token[:1], token[1:].decode("utf-8", "surrogateescape")
        if kind == b"p":
            require(value.isdigit(), "lsof-process-field")
            pid, fd_kind, saw_process = int(value), None, True
        elif kind == b"f":
            fd_kind = value if value in {"cwd", "txt", "mem", "rtd"} else "descriptor"
        elif kind == b"n":
            require(pid is not None, "lsof-name-without-process")
            scope = path_scope(value)
            if scope:
                if pid == os.getpid() and scope in {"owner-lock", "workspace-lock"}:
                    continue  # The collector's two proven original flock descriptors.
                hits.add((pid, scope, fd_kind or "unknown"))
    require(saw_process, "lsof-empty-normal-user-census")
    require(len(hits) <= 512, "scope-handle-bound")
    return {"state": "COMPLETE_FOR_SELECTED_NORMAL_UID",
            "completeForSelectedNormalUID": True,
            "holders": [{"pid": p, "role": r, "handleKind": f} for p, r, f in sorted(hits)],
            "rawOutputRetained": False, "allUsersOrAliasesProvenAbsent": False,
            "meaning": "Completed normal-user UID501 lsof selection filtered to the exact named scope. This is not a system-wide visibility or alternate-hardlink proof."}

def holder_observation(label):
    rows = process_snapshot(label)
    drivers = [r for r in rows if r["basename"] in DRIVERS]
    require(len(drivers) <= 256, "driver-inventory-bound")
    scoped = scope_argument_observation(rows, label)
    handles = lsof_scope(label)
    return {"observedUTC": utc(), "drivers": drivers,
            "relevantCompilerCount": sum(r["basename"] in COMPILERS for r in rows),
            "scopeArguments": scoped, "scopeHandles": handles}

def package_manifests(path, role, dependency_rows, git_root, required=True):
    canonical_directory(path)
    names = sorted(p for p in path.iterdir()
                   if p.name.startswith("Package") and p.name.endswith(".swift"))
    require(len(names) <= 16 and (names or not required), "package-manifest-bound:" + role)
    if names:
        require(all(p.is_relative_to(git_root) for p in names), "manifest-git-owner:" + role)
        relatives = [str(p.relative_to(git_root)) for p in names]
        tracked = command(["/usr/bin/git", "-C", str(git_root), "ls-files", "-z",
                           "--error-unmatch", "--", *relatives],
                          "manifest-membership:" + role, timeout=4, maximum=65536)
        observed = set(tracked.stdout.decode("utf-8", "strict").rstrip("\0").split("\0"))
        require(observed == set(relatives), "untracked-package-manifest:" + role)
    for p in names:
        row = observe_file(p, "package-manifest:" + role, maximum=2 * 1024 * 1024)
        dependency_rows[str(p)] = row
    return [str(p) for p in names]

def collect_resources():
    result = {"observedUTC": utc(), "diskFreeBytes": shutil.disk_usage("/System/Volumes/Data").free,
              "inheritedProcessLimit": list(resource.getrlimit(resource.RLIMIT_NPROC)),
              "remainingPeerGrowthBytes": None,
              "peerReservationInference": "NOT_MADE_BY_COLLECTOR"}
    for key, argv in [("memory", ["/usr/bin/memory_pressure", "-Q"]),
                      ("swap", ["/usr/sbin/sysctl", "vm.swapusage"])]:
        p = command(argv, "resources:" + key, timeout=5, maximum=8192)
        result[key] = {"exit": p.returncode, "output": p.stdout.decode("utf-8", "replace")[-1500:]}
    return result

def allocated_roots():
    roots = (DERIVED, SOURCES, PACKAGES)
    p = command(["/usr/bin/du", "-sk", *(str(x) for x in roots)],
                "three-owned-cache-allocations", timeout=12, maximum=8192)
    rows = {}
    for line in p.stdout.decode("utf-8", "strict").splitlines():
        fields = line.split("\t", 1)
        require(len(fields) == 2 and fields[1] in {str(x) for x in roots},
                "allocated-cache-row")
        require(fields[1] not in rows and fields[0].isdigit(), "allocated-cache-duplicate")
        rows[fields[1]] = int(fields[0]) * 1024
    require(set(rows) == {str(x) for x in roots}, "allocated-cache-incomplete")
    return rows

def acquire_original_locks(receipt, held):
    for name, path in [("owner", OWNER_LOCK), ("workspace", WORKSPACE_LOCK)]:
        check_time()
        require(path.resolve() == path, "noncanonical-original-lock")
        before = path.lstat()
        require(stat.S_ISREG(before.st_mode) and before.st_uid == 501, "original-lock-owner")
        fd = os.open(path, os.O_RDWR | os.O_NOFOLLOW)  # No create and no write.
        try:
            require(file_state(os.fstat(fd)) == file_state(before), "original-lock-open-race")
            fcntl.flock(fd, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except BaseException:
            os.close(fd)
            raise
        held.append((name, path, fd, file_state(before)))
        receipt["locks"].append({"role": name, "path": str(path), "state": "EXCLUSIVE_FLOCK_HELD",
                                 "acquiredUTC": utc(), "stat": file_state(before),
                                 "fileCreated": False, "fileWritten": False})

def release_original_locks(receipt, held):
    for name, path, fd, before in reversed(held):
        entry = next(x for x in receipt["locks"] if x["role"] == name)
        try:
            require(file_state(os.fstat(fd)) == before == file_state(path.lstat()),
                    "original-lock-file-changed")
            fcntl.flock(fd, fcntl.LOCK_UN)
            entry.update(state="RELEASED", releasedUTC=utc(), fileUnchanged=True)
        except BaseException as error:
            entry.update(state="RELEASE_UNCONFIRMED", failureType=type(error).__name__)
            receipt["lockReleaseFailed"] = True
        finally:
            os.close(fd)

def put_json(path, value):
    data = (json.dumps(value, ensure_ascii=True, sort_keys=True, indent=2) + "\n").encode("utf-8")
    require(len(data) <= MAX_RECEIPT_BYTES, "receipt-bound")
    fd = os.open(path, os.O_WRONLY | os.O_CREAT | os.O_EXCL | os.O_NOFOLLOW, 0o600)
    with os.fdopen(fd, "wb") as stream:
        stream.write(data)
        stream.flush()
        os.fsync(stream.fileno())
    require(path.read_bytes() == data, "receipt-readback")
    return {"path": str(path), "bytes": len(data), "sha256": digest(data)}

def load_hanlin_snapshot_verifier():
    """Load only the reviewed adjacent read-only verifier bytes; never a module path."""
    directory = Path(__file__).resolve().parent
    namespace = {"__name__": "pro02_hanlin_snapshot_verified_source"}
    rows = {}
    for name, expected_hash, maximum in (
            ("verify_hanlin_snapshot.py", HANLIN_VERIFIER_SHA256, 65536),
            ("hanlin-snapshot-inputs.json", HANLIN_CONTRACT_SHA256, 65536)):
        path = directory / name
        require(path.resolve() == path, "hanlin-shared-input-not-canonical")
        before = path.lstat()
        before_identity = (before.st_dev, before.st_ino, before.st_mode, before.st_uid,
                           before.st_gid, before.st_size, before.st_mtime_ns, before.st_ctime_ns)
        require(stat.S_ISREG(before.st_mode) and before.st_uid == 501 and
                stat.S_IMODE(before.st_mode) & 0o022 == 0 and
                0 < before.st_size <= maximum, "hanlin-shared-input-owner-mode-bound")
        fd = os.open(path, os.O_RDONLY | os.O_NOFOLLOW)
        try:
            opened = os.fstat(fd)
            require((opened.st_dev, opened.st_ino, opened.st_mode, opened.st_uid,
                     opened.st_gid, opened.st_size, opened.st_mtime_ns, opened.st_ctime_ns) ==
                    before_identity, "hanlin-shared-input-open-race")
            body = b""
            while len(body) <= maximum:
                chunk = os.read(fd, min(65536, maximum + 1 - len(body)))
                if not chunk:
                    break
                body += chunk
            after = os.fstat(fd)
        finally:
            os.close(fd)
        current = path.lstat()
        require(len(body) == before.st_size and hashlib.sha256(body).hexdigest() == expected_hash and
                (after.st_dev, after.st_ino, after.st_mode, after.st_uid, after.st_gid,
                 after.st_size, after.st_mtime_ns, after.st_ctime_ns) == before_identity and
                (current.st_dev, current.st_ino, current.st_mode, current.st_uid, current.st_gid,
                 current.st_size, current.st_mtime_ns, current.st_ctime_ns) == before_identity,
                "hanlin-shared-input-body-or-identity-drift")
        rows[name] = {"path": str(path), "bytes": len(body), "sha256": expected_hash,
                      "mode": stat.S_IMODE(before.st_mode)}
        if name == "verify_hanlin_snapshot.py":
            source = body
    # Executing these exact reviewed definitions writes no pyc and performs no
    # filesystem or process work. Actual reads occur only in verify_snapshot.
    exec(compile(source, str(directory / "verify_hanlin_snapshot.py"), "exec"), namespace)
    require(namespace["CONTRACT_SHA256"] == HANLIN_CONTRACT_SHA256,
            "hanlin-shared-contract-source-binding")
    return namespace["verify_snapshot"], rows

def collect(expected, inventory, receipt):
    source = git_status(ROOT, "original-source-before", SOURCE, untracked=True)
    allowed_untracked = set(expected["generatedProjectFiles"])
    require(set(source["untracked"]) <= allowed_untracked, "unexpected-source-untracked-input")
    receipt["sourceBefore"] = source
    receipt["holderBefore"] = holder_observation("before")

    source_rows = {}
    for item in expected["sourceFiles"]:
        p = ROOT / safe_relative(item["path"])
        row = observe_file(p, "source:" + item["path"], item)
        source_rows[str(p)] = row
    inventory["sourceFiles"] = sorted(source_rows.values(), key=lambda x: x["path"])
    input_path = ROOT / "PinkhaAnyOriginalEditor.xcodeproj/pro02-input.json"
    generated = json.loads(input_path.read_text())
    require(generated["declaredInputFiles"] == expected["declaredInputs"],
            "original-declared-input-list-drift")
    require(len(expected["declaredInputs"]) == 11 and len(expected["generatedProjectFiles"]) == 6,
            "original-generated-input-count")
    minimum = {str(ROOT / x["path"]) for x in expected["declaredInputs"]}
    minimum |= {str(ROOT / x) for x in expected["generatedProjectFiles"]}
    minimum |= {str(ROOT / x["path"]) for x in expected["sourceDelta"]}
    minimum.add(str(ROOT / "Dependencies/ManagedMiddleware/Lib.xcframework/ios-arm64-simulator/Lib.framework/Lib"))
    require(minimum <= set(source_rows), "original-source-closure-incomplete")
    receipt["sourceCounts"] = {"declared": 11, "generated": 6,
                              "sourceDelta": len(expected["sourceDelta"]),
                              "uniqueSourceRows": len(source_rows)}

    resolved_path = ROOT / expected["packageResolved"]["path"]
    lock = json.loads(resolved_path.read_text())
    actual_pins = [{"identity": x["identity"], "revision": x["state"]["revision"]} for x in lock["pins"]]
    require(actual_pins == expected["packagePins"] and len(actual_pins) == 78,
            "original-resolved78-drift")
    wanted = {x["identity"].casefold(): x for x in actual_pins}
    require(len(wanted) == 78, "casefold-pin-collision")
    canonical_directory(CHECKOUTS)
    children = list(CHECKOUTS.iterdir())
    require(len(children) <= 256, "original-checkout-directory-bound")
    candidate_map = {}
    for p in children:
        key = p.name.casefold()
        if key in wanted:
            require(key not in candidate_map, "casefold-checkout-collision")
            canonical_directory(p)
            candidate_map[key] = p
    require(set(candidate_map) == set(wanted), "missing-original-checkout")
    dependency_rows = {}
    checkout_paths = {}
    for key, item in sorted(wanted.items()):
        path = candidate_map[key]
        state = git_status(path, item["identity"], item["revision"])
        checkout_paths[item["identity"]] = path
        inventory["packageCheckouts"].append({"identity": item["identity"],
                                              "path": str(path), "revision": state["revision"]})
        manifest_paths = package_manifests(path, item["identity"], dependency_rows, path)
        if key == "a2ui":
            # This original dependency owns its products at repository root.
            # The later swift/core directory is a source subtree, not a package.
            roots = expected["a2ui"]["rootManifests"]
            require(len(roots) == 1 and roots[0]["path"] == "Package.swift" and
                    manifest_paths == [str(path / "Package.swift")],
                    "original-a2ui-root-package-membership")
            actual_root = dependency_rows[manifest_paths[0]]
            require(all(actual_root[field] == roots[0][field]
                        for field in ("bytes", "sha256")),
                    "original-a2ui-root-package-changed")
    for item in expected["localModuleManifests"]:
        path = ROOT / safe_relative(item["path"])
        dependency_rows[str(path)] = observe_file(path, "original-local-module-manifest", item,
                                                  maximum=2 * 1024 * 1024)
    # The original Hanlin dependency is an exact copied application snapshot,
    # not a separate Git checkout. Keep its full bounded proof separate.
    verify_snapshot, snapshot_files = load_hanlin_snapshot_verifier()
    snapshot = verify_snapshot(Path(snapshot_files["hanlin-snapshot-inputs.json"]["path"]),
                               deadline=START + COLLECTION_SECONDS, phase="collector")
    inventory["hanlinSnapshot"] = {
        "schema": "pro02-original-renderer-hanlin-snapshot-binding/1",
        "verifierSHA256": HANLIN_VERIFIER_SHA256,
        "contractSHA256": HANLIN_CONTRACT_SHA256, "proof": snapshot.proof}
    receipt["hanlinSharedInputs"] = snapshot_files
    for name, loaded_row in snapshot_files.items():
        require(observe_file(Path(loaded_row["path"]), "hanlin-shared-input:" + name,
                             loaded_row, maximum=65536) == loaded_row,
                "hanlin-shared-input-changed-after-load")
    hanlin = ROOT / "Dependencies/Hanlin"
    hanlin_names = sorted(name for name, row in snapshot.expected.items()
                          if "/" not in name and name.startswith("Package") and
                          name.endswith(".swift") and row["kind"] == "file")
    require(0 < len(hanlin_names) <= 16, "hanlin-root-package-manifest-bound")
    hmanifests = []
    for name in hanlin_names:
        row = snapshot.expected[name]
        p = hanlin / name
        dependency_rows[str(p)] = observe_file(p, "original-copied-hanlin-manifest",
                                               {"bytes": row["bytes"], "sha256": row["sha256"],
                                                "expectedMode": row["mode"]}, maximum=2 * 1024 * 1024)
        hmanifests.append(str(p))
    receipt["localHanlinObservation"] = {
        "path": str(hanlin), "sourceKind": snapshot.proof["sourceKind"],
        "currentGitRevision": None, "manifestPaths": hmanifests,
        "historicalSupplierRevision": snapshot.proof["supplierRevision"],
        "includedInResolved78": False, "rootReviewRequired": True}
    # Every other original PBX local package remains an actual c629 Git member.
    for relative in expected["localProjectReferences"]:
        if relative == "Dependencies/Hanlin":
            require(hmanifests, "hanlin-pbx-package-manifest-missing")
            continue
        package_manifests(ROOT / safe_relative(relative), "pbx-local:" + relative,
                          dependency_rows, ROOT)
    a2ui = checkout_paths["a2ui"]
    require(a2ui == CHECKOUTS / "a2ui", "original-a2ui-case-sensitive-route-drift")
    require(wanted["a2ui"]["revision"] == expected["a2ui"]["revision"], "original-a2ui-revision")
    core = a2ui / safe_relative(expected["a2ui"]["sourceSubtreeRoot"])
    core_manifests = package_manifests(core, "a2ui-swift-core", dependency_rows,
                                      a2ui, required=False)
    require(expected["a2ui"]["sourceSubtreeManifests"] == [] and core_manifests == [],
            "original-a2ui-core-is-source-subtree")
    receipt["originalA2UIPackageOwnership"] = {
        "revision": wanted["a2ui"]["revision"], "checkout": str(a2ui),
        "rootManifests": [dependency_rows[str(a2ui / row["path"])]
                          for row in expected["a2ui"]["rootManifests"]],
        "sourceSubtree": str(core), "sourceSubtreeManifests": [],
        "consumedProducts": expected["a2ui"]["consumedProducts"],
        "generatedSchemaAndCatalogBodiesAreSeparate": True}

    require(len(expected["a2ui"]["witnesses"]) == 13, "original-a2ui-witness-count")
    for item in expected["a2ui"]["witnesses"]:
        p = a2ui / safe_relative(item["path"])
        dependency_rows[str(p)] = observe_file(p, "original-a2ui-source-or-json", item,
                                               maximum=4 * 1024 * 1024)
    inventory["dependencyFiles"] = sorted(dependency_rows.values(), key=lambda x: x["path"])
    receipt["dependencyCounts"] = {"resolvedPins": 78, "packageCheckouts": len(checkout_paths),
                                  "trackedLocalModuleManifests": len(expected["localModuleManifests"]),
                                  "a2uiSourceAndJSONWitnesses": 13,
                                  "uniqueDependencyFiles": len(dependency_rows)}

    for item in expected["routeFiles"]:
        inventory["routeFiles"].append(observe_file(Path(item["path"]), "original-route", item,
                                                    owners=(0, 501), maximum=128 * 1024))
    require(len(inventory["routeFiles"]) == 4, "original-route-count")
    for path in expected["missingPaths"]:
        p = Path(path)
        require(p.resolve() == p and p.is_relative_to(DERIVED) and not os.path.lexists(p),
                "original-reconstruction-absence-drift")
    inventory["reconstructionPreimage"]["missingPaths"] = expected["missingPaths"]
    for item in expected["retainedFiles"]:
        p = Path(item["path"])
        require(p.is_relative_to(DERIVED), "retained-product-outside-derived")
        inventory["reconstructionPreimage"]["retainedFiles"].append(
            observe_file(p, "retained-original-product", item))
    if os.path.lexists(MARKER):
        row = observe_file(MARKER, "retention-marker", maximum=65536)
        inventory["reconstructionPreimage"]["retentionMarker"] = {**row, "state": "regular"}
    else:
        require(MARKER.resolve() == MARKER, "marker-absent-parent-alias")
        inventory["reconstructionPreimage"]["retentionMarker"] = {"path": str(MARKER), "state": "absent"}

    versions = {}
    for key, argv in [("xcodeVersion", ["/usr/bin/xcodebuild", "-version"]),
                      ("swiftVersion", ["/usr/bin/xcrun", "swift", "--version"]),
                      ("sdkVersion", ["/usr/bin/xcrun", "--sdk", "iphonesimulator", "--show-sdk-version"])]:
        versions[key] = command(argv, "toolchain:" + key, timeout=10, maximum=8192).stdout.decode().strip()
        require(versions[key] == expected["toolchain"][key], "original-r15-toolchain-drift:" + key)
    for tool in ("swift", "xcodebuild"):
        body = command(["/usr/bin/xcrun", "--find", tool], "toolchain-path:" + tool,
                       timeout=5, maximum=8192).stdout.decode().strip()
        require("\n" not in body and Path(body).is_absolute(), "toolchain-path-shape")
        path = Path(body).resolve()
        versions[tool + "Executable"] = observe_file(path, "original-toolchain:" + tool,
                                                    owners=(0, 501), maximum=1024 * 1024 * 1024)
    inventory["toolchain"] = versions
    receipt["resources"] = collect_resources()

    # Finish while both original locks remain held. No remote state is assumed frozen.
    receipt["sourceAfter"] = git_status(ROOT, "original-source-after", SOURCE, untracked=True)
    require(receipt["sourceAfter"] == receipt["sourceBefore"], "source-drift-during-collection")
    for item in inventory["packageCheckouts"]:
        git_status(Path(item["path"]), item["identity"] + ":after", item["revision"])
    snapshot.check_unchanged(START + COLLECTION_SECONDS)
    for path, item in FILE_STATES.items():
        check_time()
        require(file_state(Path(path).lstat()) == item["stat"], "input-stat-drift-during-collection")
    for path in expected["missingPaths"]:
        require(not os.path.lexists(path), "missing-path-became-present")
    require(os.path.lexists(MARKER) ==
            (inventory["reconstructionPreimage"]["retentionMarker"]["state"] == "regular"),
            "retention-marker-presence-drift")
    inventory["ownedAllocatedBytesByPath"] = allocated_roots()
    receipt["holderAfter"] = holder_observation("after")
    all_holders = [receipt["holderBefore"], receipt["holderAfter"]]
    handles_complete = all(x["scopeHandles"]["completeForSelectedNormalUID"] for x in all_holders)
    holders_found = any(x["scopeArguments"]["matches"] or x["scopeHandles"]["holders"]
                        for x in all_holders)
    inventory["ownedHolderObservation"] = (
        "OBSERVED_HOLDER_OF_EXACT_REVIEWED_SCOPE" if holders_found else
        "NO_HOLDER_OF_EXACT_REVIEWED_SCOPE" if handles_complete else
        "INCOMPLETE_EXACT_SCOPE_HOLDER_OBSERVATION")
    inventory["reviewedForeignBuildProcesses"] = receipt["holderAfter"]["drivers"]
    inventory["trackedStatus"] = ""
    inventory["state"] = "READ_ONLY_OBSERVED"
    inventory["observedUTC"] = utc()
    receipt["holderMeaning"] = {
        "basis": "Both existing exclusive nonblocking flocks held throughout the source collection; before/after selected scope-argument checks and completed normal-UID501 scope-filtered lsof are required for the no-holder value.",
        "allSystemUsersAndHardlinkAliasesObserved": False,
        "argumentAbsenceAloneUsedAsProof": False,
        "foreignDriverTuplesAreObservationsAwaitingRootReview": True,
        "peerRemainingGrowthInferred": False,
        "rootMustReviewBeforeAdmission": True}
    receipt["collectionCompleted"] = True

def main():
    global START, RECEIPT
    START = time.monotonic()
    parser = argparse.ArgumentParser()
    parser.add_argument("--expected-inputs", required=True)
    parser.add_argument("--expected-inputs-sha256", required=True)
    parser.add_argument("--output", required=True)
    args = parser.parse_args()
    require(platform.system() == "Darwin" and os.getuid() == os.geteuid() == 501 and
            pwd.getpwuid(501).pw_name == "m1", "original-normal-m1-required")
    for p in (ROOT, BASE, DERIVED, SOURCES, PACKAGES):
        canonical_directory(p)
    # Only a fresh direct child of the original owned evidence parent can be written.
    out = Path(args.output)
    require(out.parent == BASE and re.fullmatch(r"original-framework-r17-inventory-r[1-9][0-9]*", out.name)
            and out.resolve() == out and not os.path.lexists(out), "fresh-owned-evidence-path-required")
    expected_path = Path(args.expected_inputs)
    require(expected_path.is_absolute() and expected_path.resolve() == expected_path and
            expected_path.parent == Path(__file__).resolve().parent,
            "adjacent-exact-static-input-required")
    expected_row, expected_bytes = observe_file(expected_path, "collector-static-input",
                                                maximum=256 * 1024, retain_body=True)
    require(args.expected_inputs_sha256 == EXPECTED_INPUT_SHA256 == expected_row["sha256"],
            "collector-static-input-hash")
    expected = json.loads(expected_bytes)
    require(expected["schema"] == "pro02-original-renderer-r17-readonly-inventory-static-inputs/2" and
            expected["sourceCommit"] == SOURCE and
            expected["sourceControllerBaseCommit"] == "6c707882c09a8ee5f4c61ab903783fa60273e03c" and
            expected["sourceControllerSHA256"] == EXPECTED_CONTROLLER_SHA256 and
            expected["hanlinSnapshot"]["contractSHA256"] == HANLIN_CONTRACT_SHA256 and
            expected["hanlinSnapshot"]["verifierSHA256"] == HANLIN_VERIFIER_SHA256,
            "collector-static-source-contract")
    self_row = observe_file(Path(__file__).resolve(), "collector-source", maximum=128 * 1024)
    os.umask(0o077)
    out.mkdir(mode=0o700)
    os.chdir(BASE)
    inventory = {"schema": "pro02-original-renderer-reconstruction-current-inventory/2",
                 "state": "COLLECTION_INCOMPLETE_NOT_ADMISSIBLE", "observerUID": 501,
                 "observedUTC": None, "sourceCommit": SOURCE, "workspace": str(ROOT),
                 "derivedData": str(DERIVED), "originalWorkspaceLock": str(WORKSPACE_LOCK),
                 "trackedStatus": None, "ownedHolderObservation": None,
                 "ownedAllocatedBytesByPath": {}, "sourceFiles": [], "packageCheckouts": [],
                 "dependencyFiles": [], "routeFiles": [],
                 "reconstructionPreimage": {"missingPaths": [], "retainedFiles": [], "retentionMarker": None},
                 "reviewedForeignBuildProcesses": [], "toolchain": {}}
    receipt = {"schema": "pro02-original-renderer-r17-readonly-collector-receipt/2",
               "state": "COLLECTING", "startedUTC": utc(), "observerUID": 501,
               "collector": self_row, "staticInput": expected_row, "output": str(out),
               "sourceCommit": SOURCE, "controllerBaseCommit": expected["sourceControllerBaseCommit"],
               "controllerSHA256": expected["sourceControllerSHA256"],
               "locks": [], "lockReleaseFailed": False, "collectionCompleted": False,
               "collectionWindowSeconds": COLLECTION_SECONDS, "hardAlarmSeconds": HARD_ALARM_SECONDS,
               "requiredOuterJobDeadlineSeconds": 180, "peerRemainingGrowthBytes": None,
               "buildAdmitted": False, "sourceWrites": 0, "cacheWrites": 0,
               "restorationInvocations": 0, "controllerImports": 0,
               "macStorageInvocations": 0, "resolverInvocations": 0,
               "compilerBuildInvocations": 0, "testInvocations": 0, "cleanupInvocations": 0,
               "syntheticLeasesCreated": 0, "rawProcessArgumentsOrEnvironmentRetained": False}
    RECEIPT = receipt
    held = []
    old_alarm = signal.signal(signal.SIGALRM, alarm_handler)
    signal.setitimer(signal.ITIMER_REAL, max(0.25, HARD_ALARM_SECONDS - (time.monotonic() - START)))
    failure = None
    try:
        acquire_original_locks(receipt, held)
        collect(expected, inventory, receipt)
        receipt["state"] = "READ_ONLY_COLLECTION_COMPLETE_ROOT_REVIEW_REQUIRED"
    except BaseException as error:
        failure = error
        receipt.update(state="READ_ONLY_COLLECTION_REFUSED", failureType=type(error).__name__,
                       failureCode=str(error) if isinstance(error, Refusal) else type(error).__name__)
        inventory["state"] = "COLLECTION_INCOMPLETE_NOT_ADMISSIBLE"
    finally:
        signal.setitimer(signal.ITIMER_REAL, 0)
        signal.signal(signal.SIGALRM, old_alarm)
        release_original_locks(receipt, held)
        if receipt["lockReleaseFailed"]:
            receipt["state"] = "READ_ONLY_COLLECTION_REFUSED"
            inventory["state"] = "COLLECTION_INCOMPLETE_NOT_ADMISSIBLE"
        receipt["finishedUTC"] = utc()
        receipt["seconds"] = time.monotonic() - START
        receipt["commands"] = COMMANDS
        receipt["fileMetadata"] = FILE_STATES
        receipt["outputDirectoryMode"] = stat.S_IMODE(out.stat().st_mode)
        inventory_row = put_json(out / "inventory.json", inventory)
        receipt["inventory"] = inventory_row
        receipt_row = put_json(out / "collector-receipt.json", receipt)
        summary = {"schema": "pro02-original-renderer-r17-readonly-collector-summary/1",
                   "state": receipt["state"], "inventoryState": inventory["state"],
                   "inventory": inventory_row, "receipt": receipt_row,
                   "ownedHolderObservation": inventory["ownedHolderObservation"],
                   "sourceFiles": len(inventory["sourceFiles"]),
                   "packageCheckouts": len(inventory["packageCheckouts"]),
                   "dependencyFiles": len(inventory["dependencyFiles"]),
                   "foreignDriverCount": len(inventory["reviewedForeignBuildProcesses"]),
                   "seconds": receipt["seconds"], "peerRemainingGrowthBytes": None,
                   "buildAdmitted": False, "locksReleased": not receipt["lockReleaseFailed"]}
        summary_row = put_json(out / "summary.json", summary)
        print(json.dumps({**summary, "summary": summary_row}, sort_keys=True))
    return 0 if failure is None and not receipt["lockReleaseFailed"] else 1

if __name__ == "__main__":
    raise SystemExit(main())
