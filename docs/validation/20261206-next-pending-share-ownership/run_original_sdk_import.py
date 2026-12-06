#!/usr/bin/env python3
"""Bounded same-toolchain import/typecheck of exact original PendingShare source.
Consumes the enabled-testing original f34 AnytypeOriginalEditor SDK, not copied
models or a replacement producer. This phase runs ZERO tests and never boots
a simulator, links an app, rebuilds the SDK, or accepts SpaceShareViewModel/ServicesDI/App behavior.
"""
import argparse, datetime, fcntl, hashlib, json, os, pathlib, plistlib, re
import shutil, signal, socket, stat, subprocess, sys, traceback

P = pathlib.Path
GIB = 1024 ** 3
MIB = 1024 ** 2
AGENT = "agent-3f0aa566e5f5467cb3a39b8f30884658"
CONVERSATION = "conv-255b921ab603498188a57fe1ea49dfdb"
RUN = "chat-f5a7a372d31b4181a25a185af4a8ccc8"
ROOT_AGENT = "agent-47d24eb4e77347f6a89ad79ed46edd17"
EXPECTED_HOST = "b9c3396a-d75c-4700-870e-9cb7387c97ae"
HOME_POLICY_SHA = "0638a5b2a5d5d52aa3c8f7ebe53e87af1fc16eea2e02d9c485c032f36814ef7b"
WORK = P("/Users/m1/builds/pinkha-next-pending-share-255b921a")
DIST = P("/Users/m1/builds/otz-integration-sdk-82e3b3e5/original-editor-producer/build/application50b-debug02-work/distribution")
DEV = "/Applications/Xcode_27.2.app/Contents/Developer"
LEDGER = P("/Users/m1/.local/state/mac-storage")
DOC_PATH = "docs/validation/20261206-next-pending-share-ownership"
QUALIFICATION_SHA = "dd0a210540d3056170c30f07aa524012e5e906cad64ed98f1bc580ef9fd4198c"
ORIGINAL_MODULE_SHA = "542104afa15a87fce72c5ef7632a31b4f4648d1097db46f889cfdc03ef778612"
a = argparse.ArgumentParser()
a.add_argument("--source", required=True)
a.add_argument("--attempt", required=True)
a.add_argument("--cohort", choices=["baseline", "candidate"], required=True)
args = a.parse_args()
assert re.fullmatch(r"[0-9a-f]{40}", args.source)
assert re.fullmatch(r"[a-z0-9][a-z0-9-]{1,60}", args.attempt)
repo = P(__file__).resolve().parents[3]
assert repo == WORK / "source"
assert sys.platform == "darwin" and socket.gethostname() == EXPECTED_HOST
assert os.getuid() == 501 and os.geteuid() == 501
home_policy = P("/Users/m1/AGENTS.md").read_bytes()
assert hashlib.sha256(home_policy).hexdigest() == HOME_POLICY_SHA
assert b"mac-process-admission-policy-20261202" in home_policy
phase = WORK / "evidence" / args.attempt
phase.mkdir(exist_ok=False)
env = dict(os.environ, DEVELOPER_DIR=DEV)
locks = []
children = []
lease = None
leasepath = None
exit_code = 125
r = {"schema": "pinkha-original-pending-share-sdk-import-v1", "source_sha": args.source,
     "agent_id": AGENT, "conversation_id": CONVERSATION, "run": RUN,
     "cohort": args.cohort, "status": "PREFLIGHT", "tests_run": 0,
     "scope": "Actual original testable SDK import, whole State/Storage/Retry module emission and unchanged-fixture-body typecheck only; no runtime/App/consumer/DI/RPC/unstructured-creation-lifetime acceptance"}

def now():
    return datetime.datetime.now(datetime.timezone.utc).isoformat()

def sha(path):
    h = hashlib.sha256()
    with P(path).open("rb") as f:
        for data in iter(lambda: f.read(4 * MIB), b""):
            h.update(data)
    return h.hexdigest()

def put(path, value):
    path = P(path)
    temporary = path.with_name(path.name + ".new-" + str(os.getpid()))
    with temporary.open("x") as f:
        json.dump(value, f, indent=2, sort_keys=True)
        f.write("\n")
        f.flush()
        os.fsync(f.fileno())
    os.replace(temporary, path)

def save():
    put(phase / "receipt.json", r)

def run(command, timeout=30):
    p = subprocess.run(command, env=env, capture_output=True, text=True, timeout=timeout)
    if p.returncode:
        raise RuntimeError(json.dumps({"command": command, "exit": p.returncode,
                                       "stdout": p.stdout[-3000:], "stderr": p.stderr[-3000:]}))
    return p.stdout.strip()

def git(*arguments):
    return run(["git", "-C", str(repo), *arguments])

def acquire(path):
    f = P(path).open("a+")
    fcntl.flock(f.fileno(), fcntl.LOCK_EX | fcntl.LOCK_NB)
    locks.append(f)
    return str(path)

def lease_save():
    if lease is not None:
        put(leasepath, lease)

def closed(pid):
    try:
        os.killpg(pid, 0)
        return False
    except ProcessLookupError:
        return True

def stop_owned(p):
    actions = []
    if p.poll() is None:
        try:
            os.killpg(p.pid, signal.SIGTERM)
            actions.append("TERM_OWN_LIVE_PARENT_GROUP")
        except ProcessLookupError:
            actions.append("ESRCH_TERM_RACE")
        try:
            p.wait(timeout=10)
        except subprocess.TimeoutExpired:
            if p.poll() is None:
                try:
                    os.killpg(p.pid, signal.SIGKILL)
                    actions.append("KILL_OWN_LIVE_PARENT_GROUP")
                except ProcessLookupError:
                    actions.append("ESRCH_KILL_RACE")
            try:
                p.wait(timeout=10)
            except subprocess.TimeoutExpired:
                actions.append("WAIT_TIMEOUT")
    return {"exit": p.poll(), "group_closed": closed(p.pid), "actions": actions}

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
    root_disk_addition = max(0, 32*MIB-matched_root_disk)
    root_memory_addition = max(0, 128*MIB-matched_root_memory)
    pressure = run(["memory_pressure", "-Q"])
    match = re.search(r"System-wide memory free percentage:\s*(\d+(?:\.\d+)?)%", pressure)
    assert match
    total = int(run(["sysctl", "-n", "hw.memsize"]))
    available = int(total * float(match.group(1)) / 100)
    # Mac2 original App's announced ten-GiB future reservation stays protected.
    # Its closed phases do not release ownership or invent an unreported RAM value.
    disk_required = (2 + 10 + 4) * GIB + root_disk_addition + sum(x["disk"] or 0 for x in live)
    memory_required = int(2.5 * GIB) + 2 * GIB + root_memory_addition + sum(x["memory"] or 0 for x in live)
    observation = {
        "at": now(), "free_disk": shutil.disk_usage("/System/Volumes/Data").free,
        "memory_pressure": pressure, "available_memory_estimate": available,
        "own_disk": 2 * GIB, "own_memory": int(2.5 * GIB),
        "original_app_future_disk": 10 * GIB, "os_disk": 4 * GIB,
        "dynamic_os_memory": 2 * GIB, "root_source_disk": 32 * MIB, "root_source_memory": 128 * MIB,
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
    assert observation["free_disk"] > disk_required, "NO_DISPATCH: actual original import phase disk does not fit"
    assert available > memory_required, "NO_DISPATCH: actual original import phase memory does not fit"

def sdk_inventory():
    # Conservatively bind ALL reachable sealed declaration/header/module files,
    # even if the compiler ultimately needs only a subset. No binary or resource
    # is linked/loaded by these two compile-only commands.
    roots = [DIST / "Modules", DIST / "Clang", DIST / "Include", DIST / "SourceProvenance"]
    for framework in sorted((DIST / "Frameworks").glob("*.framework")):
        for name in ["Modules", "Headers", "PrivateHeaders"]:
            path = framework / name
            if path.exists():
                roots.append(path)
    paths = {DIST / "QUALIFICATION.json"}
    for root in roots:
        assert root.is_dir()
        for directory, ds, fs in os.walk(root, followlinks=False):
            for name in ds + fs:
                p = P(directory) / name
                if p.is_symlink() or p.is_file():
                    paths.add(p)
    rows = {}
    for path in sorted(paths):
        rel = str(path.relative_to(DIST))
        if path.is_symlink():
            target = path.resolve()
            assert target.is_relative_to(DIST), "Original SDK contains an unbound external declaration symlink"
            rows[rel] = {"type": "symlink", "target": os.readlink(path)}
            if target.is_file():
                rows[rel]["resolved_sha256"] = sha(target)
        else:
            rows[rel] = {"type": "file", "bytes": path.stat().st_size, "sha256": sha(path)}
    return rows

def bounded(label, command):
    r[label] = {"command": command, "started_at": now(), "timeout_seconds": 240}
    save()
    with (phase / (label + ".log")).open("xb") as log:
        p = subprocess.Popen(command, cwd=phase, env=env, stdout=log, stderr=subprocess.STDOUT, start_new_session=True)
        children.append((label, p))
        r[label].update(pid=p.pid, pgid=p.pid)
        lease.setdefault("owned_children", []).append({"phase": label, "pid": p.pid, "pgid": p.pid})
        lease["child_pid"] = p.pid
        lease["phase"] = label
        lease_save()
        save()
        try:
            code = p.wait(timeout=240)
        except subprocess.TimeoutExpired:
            r[label]["timeout_cleanup"] = stop_owned(p)
            r[label]["timed_out"] = True
            code = p.poll()
        r[label].update(exit=code, finished_at=now(), group_closed=closed(p.pid),
                        log_sha256=sha(phase / (label + ".log")))
        save()
        assert r[label]["group_closed"], "CLOSURE_PENDING: original owned compiler group remains"
        if r[label].get("timed_out"):
            raise RuntimeError("Owned original import compiler timed out")
        lease.pop("child_pid", None)
        lease_save()
        return code

r["started_at"] = now()
save()
try:
    assert git("rev-parse", "HEAD") == args.source and not git("status", "--porcelain")
    r["controller_sha256"] = sha(__file__)
    r["policy_inputs"] = {}
    for path, required in [(P("/Users/m1/AGENTS.md"), True), (P("/Users/m1/builds/AGENTS.md"), False)]:
        try:
            policy = path.read_text()
        except FileNotFoundError as error:
            if required:
                raise
            r["policy_inputs"][str(path)] = {"present": False, "required": False,
                                            "exception": repr(error), "errno": error.errno}
            continue
        assert "mac-process-admission-policy-20261202" in policy
        if required: assert sha(path) == HOME_POLICY_SHA
        r["policy_inputs"][str(path)] = {"present": True, "required": required, "sha256": sha(path)}
    assert sha(DIST / "QUALIFICATION.json") == QUALIFICATION_SHA
    r["toolchain"] = run([DEV + "/usr/bin/xcodebuild", "-version"])
    assert r["toolchain"] == "Xcode 27.2\nBuild version 27B52"
    r["swift_version"] = run(["xcrun", "swift", "--version"])
    assert "swiftlang-6.4.2.1.9" in r["swift_version"]
    module = DIST / "Frameworks/AnytypeOriginalEditor.framework/Modules/AnytypeOriginalEditor.swiftmodule/arm64-apple-ios-simulator.swiftmodule"
    assert sha(module) == ORIGINAL_MODULE_SHA
    binding = json.loads((repo / DOC_PATH / "genuine-sdk-source-binding.json").read_text())
    assert binding["original_sdk"]["qualification_sha256"] == QUALIFICATION_SHA
    original = binding["original_sdk"]["consumer_flags"]
    pbx = P(original["pbx_path"])
    assert sha(pbx) == original["pbx_sha256"]
    assert sha(P(original["clang_context_path"])) == original["clang_context_sha256"]
    current = json.loads(run(["plutil", "-convert", "json", "-o", "-", str(pbx)]))
    settings = current["objects"]["E77B010E757E894D7463B8E4"]["buildSettings"]
    # Required original consumer flags must match their previously read immutable values.
    for key, value in original["configurations"][0]["settings"].items():
        assert settings[key] == value, "Original consumer flags changed: " + key
    assert binding["baseline"] == "a51b955c56954577a117e433afeec41f0e442a92"
    assert binding["candidate"] == "8ed945a5dc8c316e9624e779430498b62721f7da"
    product = binding["product_inputs"][args.cohort]
    assert set(product) == {
        "Anytype/Sources/ServiceLayer/PendingShare/PendingShareState.swift",
        "Anytype/Sources/ServiceLayer/PendingShare/PendingShareStorage.swift",
        "Anytype/Sources/ServiceLayer/PendingShare/PendingShareRetryService.swift"}
    sources = {}
    inputs = {}
    for path, expected in product.items():
        raw = (repo / path).read_bytes()
        assert len(raw) == expected["bytes"] and hashlib.sha256(raw).hexdigest() == expected["sha256"]
        sources[path] = raw
        inputs[path] = expected["sha256"]
    fixtures = {}
    for path, expected in binding["fixture_inputs"].items():
        if args.cohort not in expected["cohorts"]:
            continue
        raw = (repo / path).read_bytes()
        assert len(raw) == expected["bytes"] and hashlib.sha256(raw).hexdigest() == expected["sha256"]
        assert len(re.findall(rb"    func test\w+\(", raw)) == expected["methods"]
        fixtures[path] = raw
        inputs[path] = expected["sha256"]
    assert len(fixtures) == (1 if args.cohort == "baseline" else 2)
    for name in ["genuine-sdk-source-binding.json", "original-driver-flag-mapping.json",
                 "run_original_sdk_import.py", "compiler-plan.json"]:
        path = DOC_PATH + "/" + name
        inputs[path] = sha(repo / path)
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
    for declaration in binding["declarations"]:
        path = repo / declaration["path"]
        expected_blob = declaration.get("blob", declaration.get("current_blob"))
        assert git("rev-parse", args.source + ":" + declaration["path"]) == expected_blob
        if declaration.get("sha256"):
            assert sha(path) == declaration["sha256"]
        for fragment in declaration.get("fragments", []):
            raw = source_block(path.read_text(), fragment["symbol"])
            assert len(raw) == fragment["utf8_bytes"]
            assert hashlib.sha256(raw).hexdigest() == fragment["sha256"]
        inputs[declaration["path"]] = sha(path)
    r["source_inputs_before"] = inputs
    r["original_nominal_type_binding"] = binding["declarations"]
    plan_command = [
        "/Users/m1/.local/bin/mac-storage", "plan", "--workspace", str(repo),
        "--project", "Anytype / Pinkha", "--profile", "OriginalPendingShareImport-ios272-f34-Swift642",
        "--dependency-file", str(repo / DOC_PATH / "genuine-sdk-source-binding.json"),
    ]
    plan = json.loads(run(plan_command))
    r["storage_plan_command"] = plan_command
    r["storage_plan"] = plan
    r["lock_paths"] = [
        acquire(LEDGER / "locks" / plan["workspace_lock_key"]),
        acquire(WORK / "native-import.lock"),
        acquire(LEDGER / "locks" / (plan["job_key"] + ".pending-share-import.lock")),
    ]
    # Each unique attempt has its own actual compiler cache. No use of original SDK
    # writable caches or another accepted runtime cohort's generated modules.
    cache = P(plan["derived"]) / args.attempt
    assert not cache.exists(), "Attempt's owned compiler cache already exists"
    capacity("capacity_before")
    leasepath = LEDGER / "leases" / ("pinkha-next-pending-share-import-255b921a-" + args.attempt + ".json")
    assert not leasepath.exists()
    lease = {**plan, "state": "running", "pid": os.getpid(), "started": now(),
             "agent_id": AGENT, "conversation_id": CONVERSATION, "run": RUN,
             "source_head": args.source, "estimate_incremental_bytes": 2 * GIB,
             "estimate_memory_bytes": int(2.5 * GIB), "simulator": False,
             "scope": "Original sealed SDK import and source typecheck; no test or producer"}
    lease_save()
    r["lease_path"] = str(leasepath)
    cache.mkdir(parents=True, exist_ok=False)
    before = sdk_inventory()
    put(phase / "sdk-declarations-before.json", before)
    r["sdk_declaration_input_count"] = len(before)
    r["sdk_declarations_before_sha256"] = sha(phase / "sdk-declarations-before.json")
    # Imports and aliases only; every original byte is reversible.
    prefix = b"@testable import AnytypeOriginalEditor\n"
    adapted_sources = []
    adapted_fixtures = []
    adaptations = {"product": {}, "fixtures": {}, "copied_model_definitions": 0}
    for path, source in sources.items():
        adapted = phase / P(path).name
        adapted.write_bytes(prefix + source)
        assert adapted.read_bytes()[len(prefix):] == source
        adapted_sources.append(str(adapted))
        adaptations["product"][path] = {
            "original_sha256": hashlib.sha256(source).hexdigest(),
            "adapted_sha256": sha(adapted), "prefix": prefix.decode(),
            "inverse_bytes_exact": True}
    aliases = binding["named_component"]["explicit_local_aliases"]
    assert aliases == ["PendingShareState", "PendingIdentity", "PendingShareStorage",
                       "PendingShareStorageProtocol", "PendingShareService", "PendingShareServiceProtocol"]
    addition = "@testable import AnytypeOriginalEditor\n"
    addition += "".join("private typealias " + name + " = OriginalPendingShareValidation." + name + "\n"
                        for name in aliases)
    added = addition.encode()
    marker = b"@testable import OriginalPendingShareValidation\n"
    for path, fixture in fixtures.items():
        assert fixture.count(marker) == 1
        adapted = phase / P(path).name
        data = fixture.replace(marker, marker + added)
        adapted.write_bytes(data)
        assert data.replace(marker + added, marker) == fixture
        adapted_fixtures.append(str(adapted))
        adaptations["fixtures"][path] = {
            "original_sha256": hashlib.sha256(fixture).hexdigest(),
            "adapted_sha256": sha(adapted), "added_import_aliases": addition,
            "inverse_bytes_exact": True}
    r["import_only_adaptation"] = adaptations
    sdk = run(["xcrun", "--sdk", "iphonesimulator", "--show-sdk-path"])
    compiler = run(["xcrun", "--find", "swiftc"])
    assert compiler.startswith(DEV + "/Toolchains/")
    r["compiler_sha256"] = sha(compiler)
    r["sdk_path"] = sdk
    project_dir = pbx.parent.parent
    def expand(value):
        assert isinstance(value, str)
        value = value.replace("$(PROJECT_DIR)", str(project_dir))
        assert "$(" not in value, "Unresolved original flag: " + value
        return value
    mapping_path = repo / DOC_PATH / "original-driver-flag-mapping.json"
    mapping = json.loads(mapping_path.read_text())
    assert settings["SWIFT_VERSION"] == "5.0"
    assert settings["SWIFT_OBJC_INTEROP_MODE"] == "objcxx"
    assert settings["CLANG_CXX_LANGUAGE_STANDARD"] == "gnu++20"
    assert settings["CLANG_CXX_LIBRARY"] == "libc++"
    log_path = P(mapping["original_swift_invocations"]["path"])
    assert sha(log_path) == mapping["original_swift_invocations"]["sha256"]
    expected_lines = {x["line"]: x for x in mapping["original_swift_invocations"]["observed_swift_invocations"]}
    observed_lines = set()
    with log_path.open("rb") as log:
        for number, line in enumerate(log, 1):
            if number in expected_lines:
                assert hashlib.sha256(line).hexdigest() == expected_lines[number]["line_sha256"]
                observed_lines.add(number)
    assert observed_lines == set(expected_lines)
    # Xcode's original settings map to these exact retained original Swift
    # invocations. This changes no language mode, ABI or import requirement.
    flags = ["-sdk", sdk, "-target", "arm64-apple-ios27.0-simulator",
             "-swift-version", "5", "-strict-concurrency=complete",
             "-cxx-interoperability-mode=default", "-Xcc", "-std=gnu++20",
             "-module-cache-path", str(cache / "ModuleCache"), "-j1", "-Onone"]
    r["original_swift_driver_mapping"] = mapping
    for key, flag in [("SWIFT_INCLUDE_PATHS", "-I"), ("FRAMEWORK_SEARCH_PATHS", "-F"),
                      ("HEADER_SEARCH_PATHS", "-I")]:
        for value in settings[key]:
            if value == "$(inherited)":
                continue
            expanded = str(P(expand(value)).resolve())
            assert P(expanded).is_relative_to(DIST) and P(expanded).is_dir()
            if key == "HEADER_SEARCH_PATHS":
                flags += ["-Xcc", "-I" + expanded]
            else:
                flags += [flag, expanded]
    flags += [expand(x) for x in settings["OTHER_SWIFT_FLAGS"] if x != "$(inherited)"]
    r["original_clang_cxx_standard"] = settings["CLANG_CXX_LANGUAGE_STANDARD"]
    # The retained original Swift invocations explicitly pass this C++ standard
    # together with the original objcxx interoperability setting.
    r["effective_original_import_flags"] = flags
    capacity("capacity_before_compiler")
    module_out = phase / "OriginalPendingShareValidation.swiftmodule"
    emit = [compiler, *flags, "-parse-as-library", "-enable-testing",
            "-module-name", "OriginalPendingShareValidation", "-emit-module",
            "-emit-module-path", str(module_out), *adapted_sources]
    r["status"] = "ORIGINAL_PENDING_SHARE_MODULE_EMISSION"
    code = bounded("pending-share-module", emit)
    r["component_module_exit"] = code
    if code == 0:
        assert module_out.is_file()
        r["component_module_sha256"] = sha(module_out)
        testflags = [*flags, "-I", str(phase),
                     "-F", DEV + "/Platforms/iPhoneSimulator.platform/Developer/Library/Frameworks",
                     "-I", DEV + "/Platforms/iPhoneSimulator.platform/Developer/usr/lib"]
        check = [compiler, *testflags, "-typecheck", "-module-name",
                 "OriginalPendingShareTests", *adapted_fixtures]
        r["status"] = "ORIGINAL_FIXTURE_TYPECHECK"
        code = bounded("fixture-typecheck", check)
        r["fixture_typecheck_exit"] = code
    after = sdk_inventory()
    put(phase / "sdk-declarations-after.json", after)
    assert after == before, "Original SDK declaration closure changed"
    assert {p: sha(repo / p) for p in inputs} == inputs
    assert not git("status", "--porcelain")
    r["source_sdk_stable"] = True
    artifacts = {}
    for p in sorted(phase.iterdir()):
        if p.is_file() and p.name != "receipt.json":
            artifacts[p.name] = {"bytes": p.stat().st_size, "sha256": sha(p)}
    put(phase / "artifacts-manifest.json", artifacts)
    r["artifacts_manifest_sha256"] = sha(phase / "artifacts-manifest.json")
    r["status"] = "ORIGINAL_PENDING_SHARE_SDK_AND_FIXTURES_COMPILE_PASS_ZERO_TESTS" if code == 0 else "ORIGINAL_SDK_COMPILE_FAILURE_RETAINED"
    exit_code = code
except BaseException as error:
    r.update(status="CONTROLLER_ERROR", error=repr(error), traceback=traceback.format_exc())
    exit_code = 125
finally:
    cleanups = []
    for label, p in children:
        if p.poll() is None:
            try:
                cleanups.append({"phase": label, **stop_owned(p)})
            except BaseException as error:
                cleanups.append({"phase": label, "error": repr(error)})
    r["exception_owned_cleanup"] = cleanups
    closure = [{"phase": label, "pid": p.pid, "pgid": p.pid,
                "parent_reaped": p.poll() is not None, "parent_exit": p.poll(),
                "group_closed": closed(p.pid)} for label, p in children]
    r["owned_process_closure"] = closure
    all_closed = all(x["parent_reaped"] and x["group_closed"] for x in closure)
    r["all_owned_processes_closed"] = all_closed
    r["finished_at"] = now()
    r["free_after"] = shutil.disk_usage("/System/Volumes/Data").free
    if lease is not None:
        lease["owned_process_closure"] = closure
        lease["after_bytes"] = r["free_after"]
        lease["exit_code"] = exit_code
        if all_closed:
            lease.update(state="finished", finished=now())
            lease.pop("child_pid", None)
            r["lease_finished"] = True
        else:
            lease.update(state="running", phase="CLOSURE_PENDING", closure_pending=True,
                         controller_returned_at=now())
            r["lease_finished"] = False
            r["status"] = "CLOSURE_PENDING"
            exit_code = 125
        lease_save()
    r["controller_exit_code"] = exit_code
    save()
    for f in reversed(locks):
        fcntl.flock(f.fileno(), fcntl.LOCK_UN)
        f.close()
    print(json.dumps({k: r.get(k) for k in [
        "status", "source_sha", "component_module_exit", "fixture_typecheck_exit",
        "tests_run", "controller_exit_code", "sdk_declaration_input_count",
        "source_sdk_stable", "all_owned_processes_closed", "error"
    ]}), flush=True)
sys.exit(exit_code)
