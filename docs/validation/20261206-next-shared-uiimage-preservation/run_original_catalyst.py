#!/usr/bin/env python3
"""Run the full original SharedContentManager package on its native Catalyst destination.
No replacement UIKit/types, package edits, simulator, SDK producer, global cleanup or
process-count gate. Baseline and candidate use this identical controller.
"""
import argparse, datetime, fcntl, hashlib, json, os, pathlib, re, shutil
import signal, stat, subprocess, sys, time, traceback

P = pathlib.Path
GIB = 1024 ** 3
MIB = 1024 ** 2
AGENT = "agent-3f0aa566e5f5467cb3a39b8f30884658"
CONVERSATION = "conv-255b921ab603498188a57fe1ea49dfdb"
RUN = "chat-f5a7a372d31b4181a25a185af4a8ccc8"
WORK = P("/Users/m1/builds/pinkha-next-shared-image-255b921a")
STATE = P("/Users/m1/.local/state/mac-storage")
DEV = "/Applications/Xcode.app/Contents/Developer"
DESTINATION = "platform=macOS,variant=Mac Catalyst,arch=arm64,id=00006020-001C403E2233C01E"
PREFIXES = ["Modules/SharedContentManager", "Modules/AnytypeCore", "Modules/AppTarget", "Modules/Logger"]
PINS = {
    "pulse": "c102aaa266ac69a26d08ee6861da710283988e3b",
    "swift-log": "96a2f8a0fa41e9e09af4585e2724c4e825410b91",
    "swift-protobuf": "c6fe6442e6a64250495669325044052e113e990c",
}
parser = argparse.ArgumentParser()
parser.add_argument("--source", required=True)
parser.add_argument("--attempt", required=True)
parser.add_argument("--cohort", choices=["baseline10", "candidate36"], required=True)
args = parser.parse_args()
assert re.fullmatch(r"[0-9a-f]{40}", args.source)
assert re.fullmatch(r"[a-z0-9][a-z0-9-]{1,60}", args.attempt)
repo = P(__file__).resolve().parents[3]
assert repo == WORK / "source", "Use only the allocated isolated source worktree"
package = repo / "Modules/SharedContentManager"
phase = WORK / "evidence" / args.attempt
phase.mkdir(exist_ok=False)
env = dict(os.environ, DEVELOPER_DIR=DEV)
r = {
    "schema": "pinkha-original-shared-uiimage-native-v1",
    "agent_id": AGENT, "conversation_id": CONVERSATION, "run": RUN,
    "source_sha": args.source, "cohort": args.cohort,
    "expected_method_count": 10 if args.cohort == "baseline10" else 36,
    "scope": "Full original SharedContentManager Catalyst unit behavior; not App, extension/device, middleware PNG ACK, ICC bytes, HDR or original encoded UIImage bytes",
    "process_policy": "Counts and old EAGAIN are diagnostic only; no headcount, spare-process, simulator-count or load gate",
    "status": "PREFLIGHT", "native_tests_claimed": 0,
}
locks = []
lease = None
leasepath = None
active_child = None
owned_children = []
cache_owner_path = WORK / "native-cache-owner.json"
exit_code = 125

def now():
    return datetime.datetime.now(datetime.timezone.utc).isoformat()

def sha(path):
    h = hashlib.sha256()
    with P(path).open("rb") as f:
        for chunk in iter(lambda: f.read(4 * MIB), b""):
            h.update(chunk)
    return h.hexdigest()

def write_json(path, value):
    path = P(path)
    temporary = path.with_name(path.name + ".new-" + str(os.getpid()))
    with temporary.open("x") as f:
        json.dump(value, f, indent=2, sort_keys=True)
        f.write("\n")
        f.flush()
        os.fsync(f.fileno())
    os.replace(temporary, path)

def save():
    write_json(phase / "receipt.json", r)

def lease_save():
    if lease is not None:
        write_json(leasepath, lease)

def read_command(command, timeout=30, cwd=None):
    p = subprocess.run(command, cwd=cwd, env=env, capture_output=True, text=True, timeout=timeout)
    if p.returncode:
        raise RuntimeError(json.dumps({"command": command, "exit": p.returncode,
                                       "stdout": p.stdout[-4000:], "stderr": p.stderr[-4000:]}))
    return p.stdout.strip()

def git(*arguments):
    return read_command(["git", "-C", str(repo), *arguments])

def source_inputs():
    names = git("ls-files", "-z", "--", *PREFIXES).split("\0")
    result = {}
    for name in names:
        if not name:
            continue
        path = repo / name
        if path.is_symlink():
            result[name] = {"type": "symlink", "target": os.readlink(path)}
        else:
            assert path.is_file(), "Missing original source: " + name
            result[name] = {"type": "file", "bytes": path.stat().st_size, "sha256": sha(path)}
    return result

def tree_inputs(root):
    root = P(root)
    rows = {}
    for directory, dirs, files in os.walk(root, followlinks=False):
        for name in sorted(dirs + files):
            path = P(directory) / name
            rel = str(path.relative_to(root))
            s = path.lstat()
            if stat.S_ISLNK(s.st_mode):
                rows[rel] = {"type": "symlink", "target": os.readlink(path)}
            elif stat.S_ISREG(s.st_mode):
                rows[rel] = {"type": "file", "bytes": s.st_size, "sha256": sha(path)}
            elif stat.S_ISDIR(s.st_mode):
                rows[rel] = {"type": "directory"}
            else:
                raise RuntimeError("Unexpected retained product node: " + str(path))
    return rows

def acquire(path):
    f = P(path).open("a+")
    fcntl.flock(f.fileno(), fcntl.LOCK_EX | fcntl.LOCK_NB)
    locks.append(f)
    return str(path)

def freebytes():
    return shutil.disk_usage("/System/Volumes/Data").free

def live_allocations():
    result = []
    for path in sorted((STATE / "leases").glob("*.json")):
        if path == leasepath:
            continue
        value = json.loads(path.read_text())
        if str(value.get("state", value.get("status", ""))).lower() not in ["running", "building", "queued", "reserved"]:
            continue
        disk = value.get("estimate_incremental_bytes")
        device_only = (
            value.get("schema") == "cherri-app109-owned-device-reservation/1"
            and value.get("exclusiveDeviceScope") is True
            and re.fullmatch(r"[0-9A-Fa-f-]{36}", str(value.get("uuid", ""))) is not None
            and isinstance(value.get("runtime"), str)
            and isinstance(value.get("workspace"), str)
        )
        if disk is None and device_only:
            # This original schema reserves only the named device. Preserve its
            # ownership and UNKNOWN growth; do not reinterpret it as a zero-byte
            # build lease or a blanket hold on unrelated native Catalyst work.
            result.append({"path": str(path), "lease": value,
                           "allocation_type": "original_exclusive_device_reservation",
                           "disk_forecast": None, "memory_forecast": None,
                           "missing_memory": "UNKNOWN, not zero",
                           "device_ownership_preserved": True,
                           "our_destination_uses_this_device": False})
            continue
        assert isinstance(disk, int) and disk >= 0, "Cannot quantify a declared live build allocation: " + str(path)
        memory = value.get("estimate_memory_bytes", value.get("estimate_incremental_memory_bytes"))
        assert memory is None or (isinstance(memory, int) and memory >= 0)
        # No lease is released based on age, process-count inference or missing optional RAM.
        result.append({"path": str(path), "lease": value, "disk_forecast": disk,
                       "memory_forecast": memory,
                       "missing_memory": "UNKNOWN, not zero" if memory is None else None})
    return result

def capacity(label):
    live = live_allocations()
    pressure = read_command(["memory_pressure", "-Q"])
    m = re.search(r"System-wide memory free percentage:\s*(\d+(?:\.\d+)?)%", pressure)
    assert m, "Unrecognized native memory-pressure result"
    total = int(read_command(["sysctl", "-n", "hw.memsize"]))
    available = int(total * float(m.group(1)) / 100)
    # Root, research and PDF have individually announced source-only work on this host.
    # Count those small forecasts even if a future matching lease also exists: conservative.
    peer_disk = (32 + 64 + 64) * MIB
    peer_ram = 3 * 128 * MIB
    other_disk = sum(item["disk_forecast"] for item in live if item["disk_forecast"] is not None)
    other_ram = sum(item["memory_forecast"] for item in live if item["memory_forecast"] is not None)
    required_disk = 3 * GIB + 4 * GIB + peer_disk + other_disk
    required_ram = 2 * GIB + 2 * GIB + peer_ram + other_ram
    observation = {
        "at": now(), "available_disk": freebytes(), "available_memory_estimate": available,
        "memory_pressure": pressure, "physical_memory": total,
        "own_incremental_disk": 3 * GIB, "own_memory": 2 * GIB,
        "shared_disk_os_margin": 4 * GIB, "dynamic_memory_os_margin": 2 * GIB,
        "peer_source_disk": peer_disk, "peer_source_memory": peer_ram,
        "live_allocations": live, "required_disk": required_disk, "required_memory": required_ram,
        "memory_accounting": "Measured availability includes current resident use; all positive explicit future forecasts retained. Legacy optional missing RAM remains unknown, not an invented zero or universal hold.",
        "swap": read_command(["sysctl", "vm.swapusage"]),
    }
    r[label] = observation
    save()
    assert observation["available_disk"] > required_disk, "NO_DISPATCH: actual phase disk does not fit"
    assert available > required_ram, "NO_DISPATCH: actual phase memory does not fit"

def group_closed(pid):
    try:
        os.killpg(pid, 0)
        return False
    except ProcessLookupError:
        return True

def stop_owned(child):
    # Signal only while the exact Popen parent is still ours and unreaped.
    # A reaped parent with a live group is retained as CLOSURE_PENDING; do not
    # signal a numeric old PGID without a separate proven member identity.
    actions = []
    if child.poll() is None:
        try:
            os.killpg(child.pid, signal.SIGTERM)
            actions.append("SIGTERM_OWN_LIVE_PARENT_GROUP")
        except ProcessLookupError:
            actions.append("GROUP_ESRCH_DURING_TERM_RACE")
        try:
            child.wait(timeout=10)
        except subprocess.TimeoutExpired:
            if child.poll() is None:
                try:
                    os.killpg(child.pid, signal.SIGKILL)
                    actions.append("SIGKILL_OWN_LIVE_PARENT_GROUP")
                except ProcessLookupError:
                    actions.append("GROUP_ESRCH_DURING_KILL_RACE")
            try:
                child.wait(timeout=10)
            except subprocess.TimeoutExpired:
                actions.append("OWN_PARENT_WAIT_TIMEOUT")
    return {"parent_exit": child.poll(), "group_closed": group_closed(child.pid),
            "actions": actions}

def observe_owned_closure():
    observations = []
    for label, child in owned_children:
        parent_exit = child.poll()
        observations.append({"phase": label, "pid": child.pid, "pgid": child.pid,
                             "parent_reaped": parent_exit is not None,
                             "parent_exit": parent_exit,
                             "group_closed": group_closed(child.pid), "observed_at": now()})
    return observations

def bounded(label, command, timeout):
    global active_child
    r[label] = {"command": command, "cwd": str(package), "timeout_seconds": timeout,
                "started_at": now()}
    save()
    with (phase / (label + ".log")).open("xb") as log:
        active_child = subprocess.Popen(command, cwd=package, env=env, stdout=log,
                                        stderr=subprocess.STDOUT, start_new_session=True)
        owned_children.append((label, active_child))
        r[label]["pid"] = active_child.pid
        r[label]["pgid"] = active_child.pid
        lease.setdefault("owned_children", []).append({"phase": label, "pid": active_child.pid, "pgid": active_child.pid})
        lease["child_pid"] = active_child.pid
        lease["phase"] = label
        lease_save()
        save()
        try:
            code = active_child.wait(timeout=timeout)
        except subprocess.TimeoutExpired:
            r[label]["timeout_cleanup"] = stop_owned(active_child)
            code = active_child.poll()
            r[label]["timed_out"] = True
        r[label].update(exit_code=code, finished_at=now(),
                        group_closed=group_closed(active_child.pid),
                        log_sha256=sha(phase / (label + ".log")))
        save()
        if not r[label]["group_closed"]:
            raise RuntimeError("Owned process group not yet closed: " + label)
        active_child = None
        lease.pop("child_pid", None)
        lease_save()
        if r[label].get("timed_out"):
            raise RuntimeError("Owned phase timeout: " + label)
        return code

def dependency_inputs(plan):
    result = {}
    repositories = {}
    root = P(plan["sources"]) / "checkouts"
    assert root.is_dir(), "Real original dependency checkouts missing"
    for path in sorted(root.iterdir()):
        if not path.is_dir():
            continue
        revision = read_command(["git", "-C", str(path), "rev-parse", "HEAD"])
        assert revision in PINS.values(), "Unexpected original dependency revision"
        assert revision not in repositories, "Duplicate dependency checkout"
        assert not read_command(["git", "-C", str(path), "status", "--porcelain", "--untracked-files=all"])
        repositories[revision] = str(path)
        names = read_command(["git", "-C", str(path), "ls-files", "-z"]).split("\0")
        for name in names:
            if not name:
                continue
            p = path / name
            if p.is_symlink():
                result[str(p)] = {"type": "symlink", "target": os.readlink(p)}
            else:
                assert p.is_file()
                result[str(p)] = {"type": "file", "bytes": p.stat().st_size, "sha256": sha(p)}
    assert set(repositories) == set(PINS.values()), "Original package graph mismatch"
    return repositories, result

def result_tool(subcommand, result):
    command = ["xcrun", "xcresulttool", "get", "test-results", subcommand, "--path", str(result)]
    p = subprocess.run(command, env=env, capture_output=True, text=True, timeout=60)
    (phase / ("xcresult-" + subcommand + ".json")).write_text(p.stdout)
    (phase / ("xcresult-" + subcommand + ".stderr")).write_text(p.stderr)
    r["xcresult_" + subcommand] = {
        "command": command, "exit_code": p.returncode,
        "sha256": sha(phase / ("xcresult-" + subcommand + ".json")),
    }
    save()
    return json.loads(p.stdout) if p.returncode == 0 else None

def retain_native_products(plan):
    products = P(plan["derived"]) / "Build/Products"
    if not products.exists():
        r["native_products"] = {"present": False}
        return
    before = tree_inputs(products)
    destination = phase / "native-products"
    shutil.copytree(products, destination, symlinks=True)
    copied = tree_inputs(destination)
    assert before == copied, "Actual native product copy mismatch"
    assert tree_inputs(products) == before, "Actual native products changed during sealing"
    write_json(phase / "native-products-manifest.json", before)
    r["native_products"] = {"present": True, "source": str(products),
                           "copy": str(destination), "members": len(before),
                           "manifest_sha256": sha(phase / "native-products-manifest.json")}

def retain_failed_fixtures():
    log = phase / "native.log"
    if not log.exists():
        return
    paths = sorted(set(re.findall(r"PINKHA_SHARED_IMAGE_RETAINED (/[^\r\n]+)", log.read_text(errors="replace"))))
    retained = []
    for text in paths:
        reported = P(text)
        assert reported.is_absolute()
        path = reported.resolve(strict=True)
        assert os.path.samefile(reported, path), "Reported fixture is not the observed real path"
        assert (reported.stat().st_dev, reported.stat().st_ino) == (path.stat().st_dev, path.stat().st_ino)
        assert re.fullmatch(r"pinkha-uiimage-[0-9A-Fa-f-]{36}", path.name)
        assert str(path).startswith("/private/var/folders/") or str(path).startswith("/private/tmp/"), "Unexpected fixture root"
        assert path.is_dir() and not path.is_symlink()
        marker = path / "fixture-owner"
        assert marker.is_file() and re.fullmatch(r"[0-9A-Fa-f-]{36}", marker.read_text())
        before = tree_inputs(path)
        target = phase / "retained-fixtures" / path.name
        target.parent.mkdir(exist_ok=True)
        shutil.copytree(path, target, symlinks=True)
        assert before == tree_inputs(target) == tree_inputs(path)
        retained.append({"reported_path": str(reported), "original": str(path), "copy": str(target),
                         "same_filesystem_object": True,
                         "marker_sha256": sha(marker), "members": before,
                         "original_not_deleted": True})
    write_json(phase / "retained-fixtures.json", retained)
    r["retained_failed_fixture_count"] = len(retained)

r["started_at"] = now()
save()
try:
    assert git("rev-parse", "HEAD") == args.source
    assert not git("status", "--porcelain"), "Source is not clean"
    r["controller_sha256"] = sha(__file__)
    r["policy_inputs"] = {}
    for path in [P("/Users/m1/AGENTS.md"), P("/Users/m1/builds/AGENTS.md")]:
        policy = path.read_text()
        assert "mac-process-admission-policy-20261202" in policy
        r["policy_inputs"][str(path)] = sha(path)
    r["xcode_version"] = read_command([DEV + "/usr/bin/xcodebuild", "-version"])
    assert r["xcode_version"].startswith("Xcode 27.0\n"), "Original Catalyst toolchain changed"
    r["swift_version"] = read_command(["xcrun", "swift", "--version"])
    r["macos_version"] = read_command(["sw_vers"])
    r["architecture"] = os.uname().machine
    assert r["architecture"] == "arm64"
    lockfile = package / "Package.resolved"
    assert sha(package / "Package.swift") == "16b8f3160b32bb74c3e05f7d51e1bf3a5719732398d2d4046df5cacf2370d173"
    assert sha(lockfile) == "b98b7d902e9638dbbc187ece5e08357ad15bfdc10ce5fbe9d146de4f32f9c693"
    assert {x["identity"]: x["state"]["revision"] for x in json.loads(lockfile.read_text())["pins"]} == PINS
    source_before = source_inputs()
    write_json(phase / "source-inputs-before.json", source_before)
    r["source_input_count"] = len(source_before)
    r["source_inputs_before_sha256"] = sha(phase / "source-inputs-before.json")
    tests = ["SharedImagePreservationTests"]
    if args.cohort == "candidate36":
        tests += ["SharedContentPreservationTests", "SharedTextRepresentationTests", "SharedItemProviderCancellationTests"]
    expected = []
    for cls in tests:
        body = (package / "Tests/SharedContentManagerTests" / (cls + ".swift")).read_text()
        expected += [cls + "/" + n for n in re.findall(r"^\s+func (test[A-Za-z0-9_]+)\(", body, re.M)]
    assert len(expected) == r["expected_method_count"], "Frozen fixture inventory does not match named cohort"
    r["expected_case_names"] = expected
    plan_command = [
        "/Users/m1/.local/bin/mac-storage", "plan", "--workspace", str(package),
        "--project", "Anytype / Pinkha", "--profile", "original-shared-uiimage-catalyst27",
        "--dependency-file", str(lockfile),
    ]
    plan = json.loads(read_command(plan_command))
    r["storage_plan_command"] = plan_command
    r["storage_plan"] = plan
    assert plan["job_key"] == "c1e9153a0bf5f62ab05a635e"
    assert plan["package_key"] == "a8409caad6c0a033a3180356"
    r["lock_paths"] = [
        acquire(STATE / "locks" / plan["workspace_lock_key"]),
        acquire(WORK / "native-cache.lock"),
        acquire(STATE / "locks" / (plan["package_key"] + ".packages.lock")),
    ]
    identity = {"agent_id": AGENT, "conversation_id": CONVERSATION, "run": RUN,
                "workspace": str(package), "profile": plan["profile"],
                **{k: plan[k] for k in ["derived", "sources", "packages", "package_key", "job_key"]}}
    if any(P(plan[k]).exists() for k in ["derived", "sources", "packages"]):
        assert cache_owner_path.is_file(), "NO_DISPATCH: cache already exists without own proof"
        owner = json.loads(cache_owner_path.read_text())
        assert owner["identity"] == identity, "NO_DISPATCH: another cache owner"
        assert not owner.get("active_phase"), "NO_DISPATCH: prior cache owner phase is not retired"
        prior = owner.get("last_sealed_phase")
        assert prior and (P(prior) / "receipt.json").is_file(), "Prior cache use is not fully sealed"
        prior_receipt = json.loads((P(prior) / "receipt.json").read_text())
        assert prior_receipt.get("cache_reuse_safe") is True, "Prior native custody/closure incomplete"
    elif cache_owner_path.exists():
        assert json.loads(cache_owner_path.read_text())["identity"] == identity
    capacity("capacity_before")
    if not cache_owner_path.exists():
        write_json(cache_owner_path, {"identity": identity, "first_admitted_at": now()})
    owner = json.loads(cache_owner_path.read_text())
    owner["active_phase"] = str(phase)
    write_json(cache_owner_path, owner)
    for k in ["derived", "sources", "packages"]:
        P(plan[k]).mkdir(parents=True, exist_ok=True)
    leasepath = STATE / "leases" / ("pinkha-next-shared-image-255b921a-" + args.attempt + ".json")
    assert not leasepath.exists(), "Attempt lease already exists"
    lease = {
        **plan, "state": "running", "pid": os.getpid(), "started": now(),
        "agent_id": AGENT, "conversation_id": CONVERSATION, "run": RUN,
        "source_head": args.source, "estimate_incremental_bytes": 3 * GIB,
        "estimate_memory_bytes": 2 * GIB, "before_bytes": freebytes(),
        "simulator": False, "cohort": args.cohort, "ephemeral": False,
    }
    lease_save()
    r["lease_path"] = str(leasepath)
    r["status"] = "ORIGINAL_PACKAGE_RESOLUTION"
    save()
    flags = [
        "-scheme", "SharedContentManager", "-derivedDataPath", plan["derived"],
        "-clonedSourcePackagesDirPath", plan["sources"], "-packageCachePath", plan["packages"],
        "-disableAutomaticPackageResolution", "-onlyUsePackageVersionsFromResolvedFile",
    ]
    code = bounded("resolve", [DEV + "/usr/bin/xcodebuild", "-resolvePackageDependencies", *flags], 240)
    r["resolve_exit_code"] = code
    assert code == 0, "Original dependency resolution failed"
    assert sha(lockfile) == "b98b7d902e9638dbbc187ece5e08357ad15bfdc10ce5fbe9d146de4f32f9c693"
    repositories, dependency_before = dependency_inputs(plan)
    write_json(phase / "dependency-inputs-before.json", dependency_before)
    r["dependency_repositories"] = repositories
    r["dependency_input_count"] = len(dependency_before)
    r["dependency_inputs_before_sha256"] = sha(phase / "dependency-inputs-before.json")
    code = bounded("destinations", [DEV + "/usr/bin/xcodebuild", "-showdestinations", *flags], 90)
    assert code == 0
    destinations = (phase / "destinations.log").read_text()
    assert "Mac Catalyst" in destinations and "00006020-001C403E2233C01E" in destinations
    r["destination"] = DESTINATION
    capacity("capacity_before_native")
    result = phase / "SharedImagePreservation.xcresult"
    command = [
        DEV + "/usr/bin/xcodebuild", "test", *flags, "-destination", DESTINATION,
        "-jobs", "1", "-parallel-testing-enabled", "NO", "-test-timeouts-enabled", "YES",
        "-default-test-execution-time-allowance", "30",
        "-maximum-test-execution-time-allowance", "60",
        *["-only-testing:SharedContentManagerTests/" + cls for cls in tests],
        "-resultBundlePath", str(result), "CODE_SIGNING_ALLOWED=NO",
    ]
    r["status"] = "NATIVE_RUNNING"
    save()
    code = bounded("native", command, 900)
    r["native_exit_code"] = code
    summary = result_tool("summary", result) if result.exists() else None
    if result.exists():
        result_tool("tests", result)
    if summary:
        r["actual_counts"] = {k: summary.get(k) for k in ["totalTestCount", "passedTests", "failedTests", "skippedTests"]}
    after = source_inputs()
    write_json(phase / "source-inputs-after.json", after)
    assert source_before == after, "Original source changed during native gate"
    _, dependency_after = dependency_inputs(plan)
    write_json(phase / "dependency-inputs-after.json", dependency_after)
    assert dependency_before == dependency_after, "Original dependencies changed during native gate"
    assert not git("status", "--porcelain"), "Native altered tracked source or pins"
    r["source_and_dependencies_stable"] = True
    retain_native_products(plan)
    retain_failed_fixtures()
    if result.exists():
        result_before = tree_inputs(result)
        write_json(phase / "xcresult-manifest.json", result_before)
        assert result_before == tree_inputs(result), "Actual xcresult changed during sealing"
        r["xcresult_custody"] = {"path": str(result), "members": len(result_before),
                                "manifest_sha256": sha(phase / "xcresult-manifest.json"),
                                "location_outside_reused_caches": True}
    else:
        r["xcresult_custody"] = {"present": False, "reason": "Native command emitted no xcresult"}
    r["custody_sealed"] = True
    r["cache_reuse_safe"] = False  # Only final verified process closure may release it.
    # Detailed original runtime case names are reconciled from the retained xcresult
    # tree before any broader qualification. A compiler exit is never a test pass.
    if args.cohort == "candidate36" and code == 0:
        assert summary and summary.get("totalTestCount") == 36
        assert summary.get("passedTests") == 36 and summary.get("failedTests") == 0 and summary.get("skippedTests") == 0
        r["status"] = "CANDIDATE_36_NATIVE_PASS_PENDING_CASE_TREE_REVIEW"
    else:
        r["status"] = "BASELINE_NATIVE_RESULT_RETAINED" if args.cohort == "baseline10" else "CANDIDATE_NATIVE_FAILURE_RETAINED"
    exit_code = code
except BaseException as error:
    r.update(status="CONTROLLER_ERROR", error=repr(error), traceback=traceback.format_exc())
    exit_code = 125
finally:
    cleanup = []
    for label, child in owned_children:
        if child.poll() is None:
            try:
                cleanup.append({"phase": label, **stop_owned(child)})
            except BaseException as error:
                cleanup.append({"phase": label, "error": repr(error)})
    r["exception_owned_cleanup"] = cleanup
    closure = observe_owned_closure()
    r["owned_process_closure"] = closure
    all_closed = all(x["parent_reaped"] and x["group_closed"] for x in closure)
    r["all_owned_processes_closed"] = all_closed
    r["finished_at"] = now()
    r["controller_exit_code"] = exit_code
    r["free_after"] = freebytes()
    if lease is not None:
        lease["owned_process_closure"] = closure
        lease["exit_code"] = exit_code
        lease["after_bytes"] = r["free_after"]
        if all_closed:
            lease.update(state="finished", finished=now())
            lease.pop("child_pid", None)
            r["lease_finished"] = True
        else:
            # Keep this declared allocation visible to the original ledger.
            # Preserve child handles and existing running state; no false release.
            lease.update(state="running", phase="CLOSURE_PENDING",
                         closure_pending=True, controller_returned_at=now())
            r["lease_finished"] = False
            r["status"] = "CLOSURE_PENDING"
            r["cache_reuse_safe"] = False
            exit_code = 125
            r["controller_exit_code"] = exit_code
        lease_save()
    r["cache_reuse_safe"] = bool(all_closed and r.get("custody_sealed")
                                 and r.get("source_and_dependencies_stable"))
    if cache_owner_path.exists() and lease is not None:
        owner = json.loads(cache_owner_path.read_text())
        if r["cache_reuse_safe"]:
            owner["last_sealed_phase"] = str(phase)
            owner.pop("active_phase", None)
        else:
            owner["active_phase"] = str(phase)
        write_json(cache_owner_path, owner)
    save()
    for f in reversed(locks):
        fcntl.flock(f.fileno(), fcntl.LOCK_UN)
        f.close()
    print(json.dumps({k: r.get(k) for k in [
        "status", "source_sha", "cohort", "actual_counts", "native_exit_code",
        "controller_exit_code", "source_input_count", "dependency_input_count",
        "cache_reuse_safe", "finished_at", "error"
    ]}), flush=True)
sys.exit(exit_code)
