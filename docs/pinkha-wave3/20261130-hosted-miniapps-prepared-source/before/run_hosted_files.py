#!/usr/bin/env python3
"""Run one exact fresh file/isolation profile on admitted original products.

This is separate from the unchanged mounted-eight route. Each profile owns a
genuinely new simulator and installs the same qualified App/UI and companion
products. Only the original Heart preparation creates native fixture state.
No compilation, package resolution, native generation, device reset, registry
mutation, synthetic return or artifact download is performed.
"""
from __future__ import annotations
import argparse
import base64
import copy
import fcntl
import hashlib
import importlib.util
import json
import os
from pathlib import Path
import platform
import plistlib
import pwd
import re
import shutil
import signal
import stat
import subprocess
import sys
import time
import traceback
import uuid

sys.dont_write_bytecode = True
GIB, MIB = 1024 ** 3, 1024 ** 2
FLOOR, RESERVE = 2 * GIB, 128 * MIB
PROTECTED_DEVICE = "2F225B23-3149-4384-906F-8865483CBE41"
LOCKS = ("/Users/m1/caches/hanlin-two-wave-native-app.lock",
         "/Users/m1/caches/.scaleway-cache-maintenance.lock")
BUNDLE, COMPANION = "io.anytype.app", "com.itorah.hanlinminiapps"
NATIVE_GROUP, SHARED_GROUP = "group.io.anytype.app.dev", "group.com.itorah.shared"
PINNED_HELPERS = {
    "receipt_admission": "0290645de02ecbc9511af9b647e2f70befad79d7805de617476d6ddb84cc4285",
    "original_results": "2ac119a3504fd27a8c628c37eb5e29f4fb66c2dcaa4b2021c39ec9eb1bc00251",
    "acceptance_profile": "a59b175d5e8fcd000224bc2399207557f60b64e5955e76f57ebe4a1e14264de6",
    "native_ui_transition_contract": "42d56e2193643fde5ae6f329b63a123fee89a2ef22d858e3bea8aeb94cd0d3d5",
    "selection": "b4a6477977e7aca2896accd5d794f7c7760c55ee8458c76f4a0b759376486d08",
    "simulator_entitlements": "aa1cfcd4f371dd25a637bc56ab281ef94f8bcdcc2bb415b9125dd0b0aa0b27a8",
    "consumer_runtime_boundary": "dded54e5c5dda69a68215d1872ce8c6ad01873e11b49a806b4d78a2acc57d807",
    "file_acceptance": "56d5a19adb4ce7c2b945e8becab5808357dff9c12933f518e6a9c5e31af5e5e9",
    "isolation_acceptance": "72def94c96f36902439ccde96335a6bc4fa2bddb44615bf5ac84249cb2676015",
    "current_file_isolation_results": "f94525689fe5dcd8955b68a8167012f07724ecbabb3344263907fe3895368470",
}
gate = None

def require(ok, reason):
    if not ok:
        raise ValueError(reason)

def raw(path, maximum=32 * MIB):
    path = Path(path)
    value = path.lstat()
    require(path.is_absolute() and path.resolve(strict=True) == path and stat.S_ISREG(value.st_mode)
            and value.st_size <= maximum, "Bounded unaliased original file required")
    fd = os.open(path, os.O_RDONLY | os.O_NOFOLLOW)
    try:
        before = os.fstat(fd)
        with os.fdopen(fd, "rb", closefd=False) as stream:
            data = stream.read(maximum + 1)
        after, named = os.fstat(fd), path.lstat()
        require(len(data) == before.st_size <= maximum
                and all(getattr(before, key) == getattr(after, key) == getattr(named, key)
                        for key in ("st_dev", "st_ino", "st_mode", "st_uid", "st_gid", "st_nlink",
                                    "st_size", "st_mtime_ns", "st_ctime_ns")),
                "Original bytes or metadata changed during whole read")
        return data
    finally:
        os.close(fd)

def sha(data):
    return hashlib.sha256(data).hexdigest()

def write_bytes(path, data):
    path = Path(path)
    path.parent.mkdir(parents=True, mode=0o700, exist_ok=True)
    with path.open("xb") as stream:
        stream.write(data)
        stream.flush()
        os.fsync(stream.fileno())
    os.chmod(path, 0o600)
    return {"path": str(path), "bytes": len(data), "sha256": sha(data)}

def write(path, value):
    return write_bytes(path, (json.dumps(value, indent=2, sort_keys=True) + "\n").encode())

def load(path, name, expected):
    data = raw(path)
    require(sha(data) == expected, "Exact original helper differs: " + name)
    require(name not in sys.modules, "An earlier module already owns this controlled import name")
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    sys.modules[name] = module
    try:
        spec.loader.exec_module(module)
    except BaseException:
        del sys.modules[name]
        raise
    require(Path(module.__file__).resolve() == Path(path), "Imported helper path differs")
    return module

def lock_pair():
    values = []
    try:
        for name in LOCKS:
            path = Path(name)
            require(path.resolve(strict=True) == path, "Existing lock path is aliased")
            fd = os.open(path, os.O_RDWR | os.O_NOFOLLOW)
            try:
                before = os.fstat(fd)
                require(stat.S_ISREG(before.st_mode) and before.st_size == 0
                        and before.st_uid == 501 and before.st_gid == 20 and before.st_nlink == 1,
                        "Original existing lock identity differs")
                fcntl.flock(fd, fcntl.LOCK_EX | fcntl.LOCK_NB)
            except BaseException:
                os.close(fd)
                raise
            values.append((fd, path, before))
        return values
    except BaseException:
        unlock_pair(values)
        raise

def unlock_pair(values):
    result = []
    first = None
    for fd, path, before in reversed(values):
        failure = None
        try:
            after, named = os.fstat(fd), path.lstat()
            fields = ("st_dev", "st_ino", "st_size", "st_mode", "st_uid", "st_gid", "st_nlink",
                      "st_mtime_ns", "st_ctime_ns")
            require(all(getattr(before, key) == getattr(after, key) == getattr(named, key) for key in fields),
                    "Original lock metadata changed")
            result.append({"path": str(path), "unchanged": True, "released": False,
                           "metadata": {key: getattr(before, key) for key in fields}})
        except BaseException as error:
            failure = error
        finally:
            try:
                fcntl.flock(fd, fcntl.LOCK_UN)
            finally:
                os.close(fd)
        if result and result[-1]["path"] == str(path):
            result[-1]["released"] = True
        if failure is not None and first is None:
            first = failure
    if first is not None:
        raise first
    return result

class Budget:
    def __init__(self, root, policy):
        require(policy["liveFloorBytes"] == FLOOR and policy["concurrentReserveBytes"] == RESERVE
                and type(policy["maximumOwnedBytes"]) is int and policy["maximumOwnedBytes"] > 0
                and 600 <= policy["phaseSeconds"] <= 30000
                and policy["cleanupSeconds"] == 600 and policy["maximumDirectCommands"] == 256,
                "Reviewed bounded prebuilt resource profile differs")
        self.root, self.policy = root, policy
        self.started = time.monotonic()
        self.deadline = self.started + policy["phaseSeconds"]
        self.cleanup_deadline = self.deadline + policy["cleanupSeconds"]
        self.minimum = shutil.disk_usage(root.parent).free
        self.owned = [root]
        self.max_allocated = 0
        self.last_inventory = 0
        require(self.minimum >= FLOOR + RESERVE + policy["maximumOwnedBytes"],
                "Fresh original floor/reserve and full owned allowance do not fit")

    def pulse(self, label, cleanup=False):
        now = time.monotonic()
        require(now < (self.cleanup_deadline if cleanup else self.deadline), "Owned phase deadline: " + label)
        free = shutil.disk_usage(self.root.parent).free
        self.minimum = min(self.minimum, free)
        require(cleanup or free >= FLOOR + RESERVE, "Original live floor/concurrent reserve: " + label)
        if now - self.last_inventory >= 5:
            count, allocated = 0, 0
            for root in self.owned:
                if not root.exists():
                    continue
                require(root.is_dir() and root.resolve() == root, "Owned resource root changed")
                pending = [root]
                while pending:
                    parent = pending.pop()
                    with os.scandir(parent) as stream:
                        for entry in stream:
                            count += 1
                            require(count <= 500000, "Finite owned resource inventory exceeded")
                            meta = entry.stat(follow_symlinks=False)
                            allocated += meta.st_blocks * 512
                            if stat.S_ISDIR(meta.st_mode):
                                pending.append(Path(entry.path))
                require(time.monotonic() < self.cleanup_deadline, "Resource inventory exceeded phase bound")
            self.max_allocated = max(self.max_allocated, allocated)
            self.last_inventory = now
            require(cleanup or allocated <= self.policy["maximumOwnedBytes"],
                    "Explicit owned allocation exceeded")
        return free

class DiskGuard:
    """Local adapter around the unchanged original owner's two disk probes."""
    def __init__(self, budget):
        self.budget = budget
        self.cleanup = False
    def disk_usage(self, path):
        self.budget.pulse("original-owner-sample", self.cleanup)
        return shutil.disk_usage(path)
    def __getattr__(self, name):
        return getattr(shutil, name)

class Calls:
    def __init__(self, owner, root, budget):
        self.owner, self.budget = owner, budget
        self.guard = DiskGuard(budget)
        owner.shutil = self.guard
        self.commands = owner.Commands(root / "commands", root)
        self.count = 0
        self.names = set()
    def run(self, argv, label, timeout=120, *, checked=True, cleanup=False):
        require(label not in self.names, "Repeated owned command label")
        require(self.count < self.budget.policy["maximumDirectCommands"], "Owned direct-command ceiling")
        self.budget.pulse("command-admission:" + label, cleanup)
        remaining = (self.budget.cleanup_deadline if cleanup else self.budget.deadline) - time.monotonic()
        require(remaining > 25, "No bounded owner cleanup interval remains")
        self.count += 1
        self.names.add(label)
        self.guard.cleanup = cleanup
        try:
            return self.commands.run(argv, label, min(timeout, remaining - 25),
                                     checked=checked, capacity=not cleanup)
        finally:
            self.guard.cleanup = False

class OriginalHelperCommands:
    """Only the original helper's enumerated, owned read-only commands."""
    def __init__(self, calls, role, source, udid=None, binary_paths=()):
        self.calls, self.role, self.source, self.udid = calls, role, source, udid
        self.binary_paths = set(map(str, binary_paths))
        self.count = 0
    def execute(self, argv, timeout):
        argv = list(map(str, argv))
        allowed = False
        if self.role == "file":
            if len(argv) == 5 and argv[:4] == ["git", "-C", str(self.source), "show"]:
                allowed = argv[4].startswith("HEAD:MiniApps/FileWorkshop/") and ".." not in argv[4]
            if len(argv) == 6 and argv[:4] == ["xcrun", "simctl", "get_app_container", self.udid]:
                allowed = argv[4] in (BUNDLE, COMPANION) and argv[5] in ("data", SHARED_GROUP)
        elif self.role == "boundary":
            allowed = len(argv) == 3 and argv[0:2] in (["otool", "-L"], ["nm", "-gU"]) \
                and argv[2] in self.binary_paths
        require(allowed, "Original helper attempted an unadmitted child command")
        label = self.role + "-original-" + str(self.count)
        self.count += 1
        log, result = self.calls.run(argv, label, timeout)
        return raw(log, 128 * MIB), result
    def check_output(self, argv, *, text=False, timeout=120, **kwargs):
        require(not kwargs, "Original helper check_output options changed")
        data, _ = self.execute(argv, timeout)
        return data.decode() if text else data
    def run(self, argv, *, capture_output=False, text=False, timeout=120, **kwargs):
        require(capture_output is True and text is True and not kwargs,
                "Original boundary helper subprocess options changed")
        data, result = self.execute(argv, timeout)
        return subprocess.CompletedProcess(argv, result["exitCode"], data.decode(), "")

def target_entry(data, target):
    version = data.get("__xctestrun_metadata__", {}).get("FormatVersion")
    if version == 2:
        configurations = data.get("TestConfigurations")
        require(isinstance(configurations, list) and len(configurations) == 1
                and configurations[0].get("IsEnabled", True) is True, "One original enabled configuration required")
        matches = [(index, row) for index, row in enumerate(configurations[0].get("TestTargets", []))
                   if row.get("BlueprintName") == target]
        require(len(matches) == 1, "One original selected target required")
        index, result = matches[0]
        path = ["TestConfigurations", 0, "TestTargets", index]
    elif version == 1:
        matches = [(key, row) for key, row in data.items() if key != "__xctestrun_metadata__"
                   and isinstance(row, dict) and (row.get("BlueprintName") == target or key == target)]
        require(len(matches) == 1, "One original UI target required")
        key, result = matches[0]
        path = [key]
    else:
        raise ValueError("Unsupported genuine original xctestrun format")
    require(result.get("IsEnabled", True) is True and result.get("TestBundlePath"),
            "Selected original target is disabled or missing")
    return result, path, version

def set_at(value, path, replacement, remove=False):
    current = value
    for key in path[:-1]:
        current = current[key]
    if remove:
        del current[path[-1]]
    else:
        current[path[-1]] = copy.deepcopy(replacement)

def bind_descriptor(item, cloned_app, target, semantic, selected, environment, products):
    original_raw = raw(item["descriptor"])
    original = plistlib.loads(original_raw)
    modified = copy.deepcopy(original)
    entry, entry_path, version = target_entry(modified, target)
    native = target == "AnytypeTests"
    require(version == (2 if native else 1), "Original native/UI descriptor version differs")
    changes = []
    roots = [(record["originalProductsPath"], str(record["products"])) for record in products.values()]
    # __TESTROOT__ means the actual original descriptor directory, not a guessed
    # basename or a generated project checkout.
    original_descriptor_parent = item["originalProductsPath"]
    subdirectory = Path(item["descriptorRelativePath"]).parent.as_posix()
    if subdirectory != ".":
        original_descriptor_parent += "/" + subdirectory
    def relocated(text):
        text = text.replace("__TESTROOT__", original_descriptor_parent)
        # Rewrite only a complete absolute path component, including a
        # colon-separated DYLD entry. Never rewrite arbitrary source text.
        for old, new in roots:
            text = re.sub(r"(?<![^:])" + re.escape(old) + r"(?=/|$)", lambda _: new, text)
        return text
    def walk(value, path):
        if isinstance(value, dict):
            for key in list(value):
                walk(value[key], path + [key])
        elif isinstance(value, list):
            for index, child in enumerate(list(value)):
                walk(child, path + [index])
        elif isinstance(value, str):
            after = relocated(value)
            if after != value:
                changes.append({"path": path, "beforePresent": True, "before": value, "after": after,
                                "reason": "EXACT_ORIGINAL_PRODUCTS_ROOT_RELOCATION"})
                set_at(modified, path, after)
    walk(copy.deepcopy(modified), [])
    entry, entry_path, _ = target_entry(modified, target)
    def change(key, value, reason):
        was = key in entry
        before = copy.deepcopy(entry.get(key))
        entry[key] = copy.deepcopy(value)
        changes.append({"path": entry_path + [key], "beforePresent": was, "before": before,
                        "after": copy.deepcopy(value), "reason": reason})
    original_env = entry.get("EnvironmentVariables", {})
    require(isinstance(original_env, dict)
            and all(isinstance(key, str) and isinstance(value, str) for key, value in original_env.items())
            and not any(key.startswith(("PINKHA_", "TEST_RUNNER_PINKHA_")) for key in original_env),
            "Unreviewed stale runtime test environment")
    change("EnvironmentVariables", dict(original_env, **environment), "EXPLICIT_OWNED_CURRENT_TEST_ENVIRONMENT")
    change("OnlyTestIdentifiers", [selected], "ONE_EXACT_ORIGINAL_COMPILED_METHOD")
    if not native:
        require(entry.get("IsUITestBundle") is True and entry.get("UseUITargetAppProvidedByTests") is True
                and "UITargetAppPath" not in entry and "UITargetAppBundleIdentifier" not in entry,
                "The original generated UI descriptor no longer has its reviewed unbound App seam")
        change("UITargetAppPath", str(cloned_app), "ACTUAL_ADMITTED_APP_BOUND_ONLY_IN_RELOCATED_COPY")
    host = entry["TestHostPath"]
    require(isinstance(host, str) and "__" not in host and Path(host).is_dir()
            and Path(host).resolve() == Path(host)
            and (Path(host) == cloned_app if native else Path(host).name == target + "-Runner.app"),
            "The actual original test host does not match the admitted App/UI runner")
    bundle = entry["TestBundlePath"].replace("__TESTHOST__", host)
    require(Path(bundle) == Path(host) / "PlugIns" / (target + ".xctest")
            and Path(bundle).is_dir() and Path(bundle).resolve() == Path(bundle),
            "Actual compiled target test bundle differs")
    testing = entry.get("TestingEnvironmentVariables", {})
    require(isinstance(testing, dict), "Original testing environment is malformed")
    for token in testing.get("DYLD_INSERT_LIBRARIES", "").split(":"):
        if token.startswith("/"):
            require(Path(token).is_file(), "Original Xcode injection path is unavailable: " + token)
    reverse = copy.deepcopy(modified)
    for operation in reversed(changes):
        set_at(reverse, operation["path"], operation["before"], remove=not operation["beforePresent"])
    require(reverse == original, "Descriptor contains an undeclared mutation")
    original_entry, _, _ = target_entry(original, target)
    require(entry.get("SkipTestIdentifiers") == original_entry.get("SkipTestIdentifiers"),
            "Original skip filters were changed")
    # Every unrelated target/configuration is preserved. Xcode's original
    # -only-testing argument and exact actual enumeration qualify one method.
    rendered = plistlib.dumps(modified, sort_keys=False)
    return rendered, {"originalSHA256": sha(original_raw), "originalBytes": len(original_raw),
        "target": target, "semanticMethod": semantic, "actualSelector": target + "/" + selected,
        "wholeObjectInverseVerified": True, "operations": changes,
        "allOtherTargetsAndSettingsPreserved": True, "originalSkipFiltersPreserved": True,
        "originalRawDescriptorRetained": True, "currentAppPath": str(cloned_app)}

def owned_container(calls, udid, bundle, kind, label):
    log, _ = calls.run(["xcrun", "simctl", "get_app_container", udid, bundle, kind], label, 30)
    path = Path(raw(log, 4096).decode().strip())
    owned = Path.home() / "Library/Developer/CoreSimulator/Devices" / udid
    require(path.is_dir() and path.resolve() == path and owned in path.parents,
            "Actual container escaped the newly owned simulator")
    return path

def retain_report(source, destination, expected_status, source_sha, run_id):
    data = raw(source, 16 * MIB)
    value = json.loads(data)
    require(value["status"] == expected_status and value["sourceSHA"] == source_sha and value["runID"] == run_id,
            "Actual original runtime report identity differs")
    reference = write_bytes(destination, data)
    return value, reference

def qualify_mounted_report(path, destination, source_sha, run_id, native_archive):
    value, reference = retain_report(path, destination, "ACTUAL_MOUNTED_NATIVE_COORDINATOR_PASS", source_sha, run_id)
    require(value["engine"] == "any" and value["actualUIKitController"] == "AnyNativeEditorController"
            and value["nativeSourceManifestSHA256"] == gate.NATIVE_SHA
            and value["nativeProductsSHA256"] == native_archive
            and value["nativeVersionBefore"] != value["nativeVersionAfter"]
            and value["producerBoundaryFixtureRecords"] == 2 and value["companionExecutionClaim"] is False
            and value["physicalGestureClaim"] is False and value["callbackReplays"] == 2,
            "Mounted fixture/real editor/CAS scope differs")
    require(len(value["returnedTexts"]) == len(set(value["returnedTexts"])) == 2
            and len(value["actualReceipts"]) == 2
            and len({row["requestID"] for row in value["actualReceipts"]}) == 2,
            "Actual mounted pair identity differs")
    for row in value["actualReceipts"]:
        name = str(uuid.UUID(row["requestID"])).lower()
        body = base64.b64decode(row["wholeOriginalReceiptBase64"], validate=True)
        receipt = json.loads(body)
        require(sha(body) == row["receiptSHA256"] and receipt["plan"]["completed"] is True
                and len(row["nativeBlockIDs"]) == 1
                and set(receipt["plan"]["insertedBlocks"].values()) == set(row["nativeBlockIDs"]),
                "The real mounted CAS/ACK receipt is incomplete")
        write_bytes(destination.parent / (name + ".original-receipt.json"), body)
    return {"originalReport": reference, "producerFixtureRecords": 2,
            "actualMountedEditor": True, "realNativeCASAndACK": True,
            "companionRoundTripClaimed": False}

def qualify_any_report(path, destination, source_sha, run_id):
    value, reference = retain_report(path, destination, "REAL_ANY_WARM_COLD_MINIAPPS_UI_PASS", source_sha, run_id)
    require(value["coldRequiredUserInteraction"] == ["open original saved account", "open original Space"]
            and value["coldDocumentSelectionWasAutomaticAfterAuthentication"] is True
            and value["returnIntentJournalAbsentBeforeAuthentication"] is True
            and value["warmProcess"] != value["coldProcess"]
            and value["callbackReplays"] == value["sourceProcessRestarts"] == 2
            and value["syntheticRequests"] == value["syntheticResults"] == value["directNativeTestMutations"] == 0,
            "Actual OS cold return/authentication/mutation scope differs")
    request_ids = [str(uuid.UUID(value[key])).lower()
                   for key in ("warmRequestID", "coldRequestID", "nativeReadRequestID")]
    require(len(set(request_ids)) == 3, "Actual paired request identities must be distinct")
    pending_raw = value["coldPendingRecordJSON"].encode()
    pending = json.loads(pending_raw)
    require(sha(pending_raw) == value["coldPendingRecordSHA256"]
            and str(uuid.UUID(pending["request"]["id"])).lower() == request_ids[1]
            and pending["result"]["status"] == "success" and pending["acknowledged"] is False,
            "Real cold callback did not remain pending before authentication")
    for field in ("warmOriginalReceipt", "coldOriginalReceipt"):
        row = value[field]
        data = row["wholeOriginalJSON"].encode()
        require(sha(data) == row["sha256"] and json.loads(data)["plan"]["completed"] is True,
                "Actual Any warm/cold receipt lacks completed native handling")
        write_bytes(destination.parent / (field + ".json"), data)
    require(len(value["initialNativeBlocks"]) == 1
            and len(value["finalNativeBlocks"]) == len(set(value["finalNativeBlocks"])) == 3
            and set("any-native-block-" + item for item in value["finalNativeBlocks"]) == set(value["coldRows"])
            and len(value["warmRows"]) == 2
            and value["originalBlock"] in value["warmRows"]
            and value["originalBlock"] in value["coldRows"], "Actual original/native row preservation differs")
    blocks = json.loads(value["finalNativeBlocksJSON"])
    require(len(blocks) == 3 and {row["id"] for row in blocks} == set(value["finalNativeBlocks"])
            and {row["text"] for row in blocks}
                == {value["originalText"], value["warmText"], value["coldText"]},
            "The genuine FileWorkshop context read does not match the final native document")
    return {"originalReport": reference, "actualTextStudioReturns": 2,
            "actualFileWorkshopNativeContextReadAndCancel": 1, "OSColdCallbackObserved": True,
            "requiredRealUserInteraction": value["coldRequiredUserInteraction"],
            "callbackDrivenAccountSelectionClaimed": False, "physicalDeviceClaimed": False}

def main():
    global gate
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--contract", type=Path, required=True)
    parser.add_argument("--contract-sha256", required=True)
    parser.add_argument("--admission", type=Path, required=True)
    parser.add_argument("--admission-sha256", required=True)
    parser.add_argument("--root", type=Path, required=True)
    args = parser.parse_args()
    require(platform.system() == "Darwin" and platform.machine() == "arm64"
            and os.getuid() == 501 and os.getgid() == 20 and sys.version_info[:2] == (3, 12),
            "Original owned ARM64 Mac and explicit Python 3.12 are required")
    require(Path(pwd.getpwuid(os.getuid()).pw_dir) == Path.home() == Path("/Users/m1"),
            "Actual unchanged original Mac account is required")
    require(args.root.is_absolute() and args.root.parent.resolve(strict=True) == args.root.parent
            and not os.path.lexists(args.root), "Fresh exact source-independent execution root required")
    contract_raw = raw(args.contract)
    require(sha(contract_raw) == args.contract_sha256, "Reviewed input contract changed")
    contract = json.loads(contract_raw)
    require(contract["ready"] is True and contract["controls"]["admission"]["sha256"] == args.admission_sha256
            and Path(contract["controls"]["admission"]["path"]) == args.admission
            and contract["controls"]["runner"]["sha256"] == sha(raw(Path(__file__).resolve()))
            and Path(contract["controls"]["runner"]["path"]) == Path(__file__).resolve(),
            "Exact executing runner/admission source binding required")
    gate = load(args.admission, "current_file_isolation_admission", args.admission_sha256)
    profile = contract.get("profile")
    require(profile in gate.PROFILE_METHODS, "Only the reviewed fresh file/isolation profiles may run")
    methods = gate.PROFILE_METHODS[profile]
    locks = lock_pair()
    budget = None
    root, evidence = args.root, args.root / "evidence"
    admitted = calls = None
    control_before = None
    built, producer, udid = None, None, None
    name = None
    primary = None
    outcome = {"schema": "pinkha-current-fresh-file-isolation-execution-v1", "profile": profile, "status": "FAIL",
        "executionOrigin": "local-mac", "githubRunID": None, "builds": 0,
        "testCommandsInvoked": 0, "testMethodsExecuted": 0, "methods": [], "errors": [],
        "startedAt": time.time(), "contractSHA256": args.contract_sha256,
        "fullFCFT2T6AcceptanceClaimed": False, "iPhoneAcceptanceClaimed": False,
        "languageAppearanceMatrixClaimed": False, "physicalDeviceAcceptanceClaimed": False,
        "otherOwnerW1W2CohortsReplayed": False, "package22Replayed": False}
    def interrupted(number, _frame):
        raise InterruptedError("Owned mounted phase interrupted by signal " + str(number))
    for number in (signal.SIGTERM, signal.SIGINT):
        signal.signal(number, interrupted)
    try:
        budget = Budget(root, contract["resources"])
        print(json.dumps({"phase": "CURRENT_FRESH_FILE_ISOLATION_ADMISSION", "freshFreeBytes": budget.minimum,
            "requiredAdmissionBytes": FLOOR + RESERVE + contract["resources"]["maximumOwnedBytes"],
            "builds": 0}), flush=True)
        root.mkdir(mode=0o700)
        evidence.mkdir(mode=0o700)
        write_bytes(evidence / "input-contract.original.json", contract_raw)
        source_controls = {name: contract["controls"][name]
                           for name in ("runner", "admission", "owner", "runtime")}
        source_controls.update({"helper:" + name: row for name, row in contract["controls"]["helpers"].items()})
        control_before = {}
        for name, reference in source_controls.items():
            budget.pulse("control-source-before:" + name)
            control_path = gate.physical(reference["path"])
            data = raw(control_path)
            require(len(data) == reference["bytes"] and sha(data) == reference["sha256"],
                    "Complete executing control identity differs: " + name)
            metadata = control_path.lstat()
            control_before[name] = {"path": str(control_path), "bytes": len(data), "sha256": sha(data),
                "metadata": {key: getattr(metadata, key) for key in gate.STAT_FIELDS}}
        write(evidence / "control-source-before.json", control_before)
        admitted = gate.admit(args.contract, args.contract_sha256, budget.pulse)
        require(admitted["contract"] == contract, "Input contract changed between original reads")
        owner, receipt = admitted["owner"], admitted["receipt"]
        calls = Calls(owner, root, budget)
        controls = contract["controls"]["helpers"]
        require(set(controls) == set(PINNED_HELPERS), "Complete exact original helper set required")
        # Admit every transitive nonstandard import before executing any helper.
        for key, expected in PINNED_HELPERS.items():
            require(controls[key]["sha256"] == expected
                    and sha(raw(controls[key]["path"])) == expected, "Original helper changed: " + key)
        helpers = {}
        for key in ("receipt_admission", "native_ui_transition_contract", "acceptance_profile",
                    "selection", "original_results", "simulator_entitlements",
                    "consumer_runtime_boundary", "file_acceptance",
                    "isolation_acceptance", "current_file_isolation_results"):
            helpers[key] = load(Path(controls[key]["path"]), key, PINNED_HELPERS[key])
        require(helpers["selection"].TARGET_METHODS == {
            "AnytypeTests": tuple(row[2] for row in gate.METHODS if row[1] == "AnytypeTests"),
            "PinkhaStage1AcceptanceUITests": tuple(row[2] for row in gate.METHODS if row[1] != "AnytypeTests")},
            "The exact separate file/isolation selector union changed")
        outcome.update(sourceCommit=receipt["sourceCommit"], sourceTree=receipt["sourceTree"],
                       originalBuildStatus=receipt["status"], originalCompanion=admitted["companion"]["proof"])
        write(evidence / "current-product-admission.json", admitted["proof"])
        xcode_log, _ = calls.run(["xcodebuild", "-version"], "xcode-version", 60)
        swift_log, _ = calls.run(["swift", "--version"], "swift-version", 60)
        require(raw(xcode_log).decode().strip() == receipt["toolchain"]["xcode"].strip()
                == "Xcode 27.0\nBuild version 27A266a"
                and raw(swift_log).decode() == receipt["toolchain"]["swift"],
                "Installed original Mac toolchain differs from the actual App/Swift producer")
        fixture_source = gate.physical(contract["fixtureCheckout"]["root"], directory=True)
        head_log, _ = calls.run(["git", "-C", str(fixture_source), "rev-parse", "HEAD"], "fixture-head", 60)
        status_log, _ = calls.run(["git", "-C", str(fixture_source), "status", "--porcelain=v1", "--untracked-files=all"],
                                  "fixture-status", 60)
        require(raw(head_log).decode().strip() == receipt["sourceCommit"] and raw(status_log) == b"",
                "Original FileWorkshop source checkout is not the exact clean App source")
        require(sha(raw(fixture_source / "Tools/Hanlin/source.json")) == gate.SDK_SOURCE_SHA,
                "Runtime-boundary source pin differs from the actual compiled import")
        built = {}
        for role, item in admitted["built"].items():
            budget.pulse("whole-products-before-copy")
            require(owner.inventory(item["products"]) == item["inventory"], "Original complete Products changed")
            destination = root / role
            calls.run(["cp", "-cRp", str(item["products"]), str(destination)], "clone-" + role, 180)
            require(owner.inventory(item["products"]) == owner.inventory(destination) == item["inventory"]
                    and stat.S_IMODE(destination.stat().st_mode) == item["rootMode"],
                    "Complete product clone changed original bytes/modes")
            built[role] = dict(item, products=destination, descriptor=destination / item["descriptorRelativePath"],
                               copies={}, originalRoot=item["products"])
        app = built["app-derived"]["products"] / contract["app"]["appRelativePath"]
        original_companion = admitted["companion"]
        companion_root = root / "HanlinMiniApps.app"
        calls.run(["cp", "-cRp", str(original_companion["app"]), str(companion_root)], "clone-companion", 180)
        require(owner.inventory(original_companion["app"]) == owner.inventory(companion_root)
                == original_companion["inventory"], "Complete original companion clone differs")
        producer = dict(original_companion, app=companion_root)
        for role, item in built.items():
            write_bytes(evidence / (role + "-descriptor.original.xctestrun"), raw(item["descriptor"]))
        app_info = plistlib.loads(raw(app / "Info.plist"))
        require(app_info["CFBundleIdentifier"] == BUNDLE and app_info.get("PinkhaNativeAppGroup") == ""
                and any("anytype" in row.get("CFBundleURLSchemes", []) for row in app_info.get("CFBundleURLTypes", [])),
                "Original App URL return/debug group identity differs")
        executable_name = app_info["CFBundleExecutable"]
        require(isinstance(executable_name, str) and Path(executable_name).name == executable_name,
                "App executable escaped its real bundle")
        entitlements = helpers["simulator_entitlements"].read_simulator_entitlements(app / executable_name)
        groups = entitlements["entitlements"].get("com.apple.security.application-groups", [])
        require(NATIVE_GROUP in groups and SHARED_GROUP in groups, "Actual App native/shared simulator groups required")
        write(evidence / "source-embedded-entitlements.json", entitlements)
        companion_info = plistlib.loads(raw(companion_root / "Info.plist"))
        companion_entitlements = helpers["simulator_entitlements"].read_simulator_entitlements(
            companion_root / companion_info["CFBundleExecutable"])
        require(SHARED_GROUP in companion_entitlements["entitlements"].get("com.apple.security.application-groups", []),
                "Actual companion common simulator group required")
        write(evidence / "companion-embedded-entitlements.json", companion_entitlements)
        signed = [app, app / "PlugIns/AnytypeTests.xctest", companion_root]
        ui_value = plistlib.loads(raw(built["ui-derived"]["descriptor"]))
        ui_target, _, _ = target_entry(ui_value, "PinkhaStage1AcceptanceUITests")
        ui_host_text = ui_target["TestHostPath"].replace("__TESTROOT__", str(built["ui-derived"]["descriptor"].parent))
        original_ui_base = built["ui-derived"]["originalProductsPath"]
        if ui_host_text.startswith(original_ui_base + "/"):
            ui_host_text = str(built["ui-derived"]["products"]) + ui_host_text[len(original_ui_base):]
        ui_host = gate.physical(ui_host_text, directory=True)
        require(ui_host.name == "PinkhaStage1AcceptanceUITests-Runner.app"
                and built["ui-derived"]["products"] in ui_host.parents, "Actual UI runner product is outside the admitted family")
        signed += [ui_host, ui_host / "PlugIns/PinkhaStage1AcceptanceUITests.xctest"]
        for index, bundle in enumerate(signed):
            calls.run(["codesign", "--verify", "--deep", "--strict", str(bundle)], "signature-" + str(index), 120)
        binary_paths = []
        seen = set()
        for item in sorted(app.rglob("*")):
            if item.is_file():
                actual = item.resolve()
                require(actual.is_relative_to(app), "Actual App binary escaped its admitted bundle")
                if actual in seen:
                    continue
                seen.add(actual)
                with actual.open("rb") as stream:
                    if stream.read(4) in helpers["consumer_runtime_boundary"].MACHO_MAGIC:
                        binary_paths.append(actual)
        require(0 < len(binary_paths) <= 80, "Actual consumer binary count exceeds the reviewed finite route")
        helpers["consumer_runtime_boundary"].subprocess = OriginalHelperCommands(
            calls, "boundary", fixture_source, binary_paths=binary_paths)
        boundary = helpers["consumer_runtime_boundary"].inspect(fixture_source, app, evidence)
        outcome["actualConsumerRuntimeBoundary"] = boundary["status"]
        runtime_log, _ = calls.run(["xcrun", "simctl", "list", "runtimes", "--json"], "runtimes", 120)
        runtime = contract["runtime"]
        require(runtime == {"identifier": "com.apple.CoreSimulator.SimRuntime.iOS-27-0",
                "version": "27.0", "build": "24A434", "architecture": "arm64", "family": "ipad",
                "deviceType": "com.apple.CoreSimulator.SimDeviceType.iPad-Pro-13-inch-M5-12GB"},
                "Original exact iPad runtime profile differs")
        matches = [row for row in json.loads(raw(runtime_log))["runtimes"]
                   if row.get("isAvailable") is True and row["identifier"] == runtime["identifier"]
                   and row["version"] == runtime["version"] and row["buildversion"] == runtime["build"]]
        require(len(matches) == 1, "Exact original available simulator runtime required")
        devices_log, _ = calls.run(["xcrun", "simctl", "list", "devices", "--json"], "devices-before", 120)
        prior_devices = {row["udid"].upper() for rows in json.loads(raw(devices_log))["devices"].values() for row in rows}
        name = "PinkhaFreshFiles-" + profile + "-" + str(uuid.uuid4())
        create_log, _ = calls.run(["xcrun", "simctl", "create", name, runtime["deviceType"], runtime["identifier"]],
                                   "create-device", 120)
        observed_udid = str(uuid.UUID(raw(create_log, 4096).decode().strip())).upper()
        require(observed_udid not in prior_devices and observed_udid != PROTECTED_DEVICE,
                "Only a genuinely new owned simulator may run")
        udid = observed_udid
        device_root = Path.home() / "Library/Developer/CoreSimulator/Devices" / udid
        budget.owned.append(device_root)
        write(evidence / "owned-simulator.json", {"udid": udid, "name": name, "deviceRoot": str(device_root),
            "runtime": runtime, "protectedDeviceUntouched": PROTECTED_DEVICE})
        calls.run(["xcrun", "simctl", "boot", udid], "boot", 120)
        calls.run(["xcrun", "simctl", "bootstatus", udid, "-b"], "bootstatus", 180)
        calls.run(["xcrun", "simctl", "install", udid, str(app)], "install-app", 120)
        calls.run(["xcrun", "simctl", "install", udid, str(companion_root)], "install-companion", 120)
        run_id = "local-" + str(uuid.uuid4())
        native_archive = contract["native"]["frameworkArchiveSHA256"]
        environment = {"PINKHA_SIMULATOR_UI_DISPOSABLE": "1", "PINKHA_MINIAPPS_NATIVE_TESTING": "1",
            "GITHUB_SHA": receipt["sourceCommit"], "GITHUB_RUN_ID": run_id, "GITHUB_RUN_ATTEMPT": "1",
            "PINKHA_MINIAPPS_SOURCE_SHA": receipt["sourceCommit"],
            "PINKHA_MINIAPPS_EXECUTION_ID": run_id,
            "PINKHA_CURRENT_NATIVE_SOURCE_MANIFEST_SHA256": gate.NATIVE_SHA,
            "PINKHA_CURRENT_NATIVE_PRODUCTS_SHA256": native_archive,
            "PINKHA_MINIAPPS_NATIVE_GROUP": NATIVE_GROUP, "PINKHA_MINIAPPS_SOURCE_BUNDLE": BUNDLE}
        outcome.update(localExecutionID=run_id, ownedSimulator=udid,
            originalRuntime=runtime, originalUIForcedLanguage="en", originalUILocale="en_US",
            appearanceOverrideApplied=False, appearanceMatrixAcceptanceClaimed=False)
        def execute_method(index, additions=None):
            label, target, method, timeout = methods[index]
            item = built["app-derived" if target == "AnytypeTests" else "ui-derived"]
            directory = evidence / label
            directory.mkdir(mode=0o700)
            stage = {"status": "FAIL", "target": target, "method": method, "testInvoked": False, "errors": []}
            first = None
            descriptor_path = item["products"] / ("FreshFiles-" + label + ".xctestrun")
            try:
                owner.product_integrity(item)
                selected = helpers["selection"].selector(target, method)
                descriptor, binding = bind_descriptor(item, app, target, method, selected,
                    dict(environment, **(additions or {})), built)
                with descriptor_path.open("xb") as stream:
                    stream.write(descriptor)
                os.chmod(descriptor_path, 0o600)
                item["copies"][descriptor_path.name] = {
                    "kind": "file", "bytes": len(descriptor), "mode": 0o600, "sha256": sha(descriptor)}
                write(directory / "descriptor-binding.json", binding)
                listing = directory / "enumeration.json"
                argv = ["xcodebuild", "test-without-building", "-xctestrun", str(descriptor_path),
                    "-destination", "platform=iOS Simulator,id=" + udid,
                    "-parallel-testing-enabled", "NO", "-only-testing:" + target + "/" + selected,
                    "-collect-test-diagnostics", "never"]
                calls.run(argv + ["-enumerate-tests", "-test-enumeration-style", "flat",
                    "-test-enumeration-format", "json", "-test-enumeration-output-path", str(listing)],
                    label + "-enumerate", 360)
                stage["enumeration"] = helpers["selection"].validate_enumeration(json.loads(raw(listing)), target, method)
                owner.product_integrity(item)
                require(sha(raw(descriptor_path)) == sha(descriptor), "Enumerated descriptor changed")
                log, result = calls.run(argv + ["-resultBundlePath", str(directory / "original.xcresult")],
                                        label + "-test", timeout, checked=False)
                stage["command"] = result
                require(result["status"] == "PASS_COMMAND", "Actual original selected method failed")
            except BaseException as error:
                first = error
                stage["firstFailure"] = {"type": type(error).__name__, "reason": str(error)}
            result_bundle = directory / "original.xcresult"
            if result_bundle.is_dir():
                for kind in ("summary", "tests"):
                    try:
                        log, _ = calls.run(["xcrun", "xcresulttool", "get", "test-results", kind,
                            "--path", str(result_bundle), "--format", "json"], label + "-" + kind, 120, cleanup=first is not None)
                        data = raw(log)
                        write_bytes(directory / (kind + ".json"), data)
                        if kind == "summary":
                            summary = json.loads(data)
                            stage["actualCounts"] = {key: summary.get(key)
                                for key in ("totalTestCount", "passedTests", "failedTests", "skippedTests")}
                    except BaseException as error:
                        stage["errors"].append({"phase": kind, "reason": str(error)})
                try:
                    calls.run(["xcrun", "xcresulttool", "export", "attachments", "--path", str(result_bundle),
                        "--output-path", str(directory / "private-attachments")], label + "-attachments", 180,
                        cleanup=first is not None)
                except BaseException as error:
                    stage["errors"].append({"phase": "attachments", "reason": str(error)})
            try:
                owner.product_integrity(item)
                if first is None and not stage["errors"]:
                    summary = json.loads(raw(directory / "summary.json"))
                    tests = json.loads(raw(directory / "tests.json"))
                    require(summary.get("result") == "Passed", "Original xcresult did not report Passed")
                    stage["actual"] = helpers["original_results"].verify_test_result(
                        summary, tests, target, method, udid, runtime)
                    require(b"** TEST EXECUTE SUCCEEDED **" in
                            raw(root / "commands" / (label + "-test") / "original.log", 64 * MIB),
                            "Original successful test execution stdout required")
                    stage["status"] = "PASS_ACTUAL_ORIGINAL_METHOD"
            except BaseException as error:
                stage["errors"].append({"phase": "original-result", "reason": str(error)})
            stage["testInvoked"] = (root / "commands" / (label + "-test") / "started.json").is_file()
            outcome["testCommandsInvoked"] += int(stage["testInvoked"])
            count = stage.get("actualCounts", {}).get("totalTestCount")
            if type(count) is int and count >= 0:
                outcome["testMethodsExecuted"] += count
            outcome["methods"].append(stage)
            write(directory / "result.json", stage)
            require(stage["status"] == "PASS_ACTUAL_ORIGINAL_METHOD", "Original selected method failed: " + label)
        execute_method(0)
        source_data = owned_container(calls, udid, BUNDLE, "data", "source-data-container")
        support = source_data / "Library/Application Support"
        fixture = json.loads(raw(support / "miniapps-native-fixture.json"))
        require(fixture["sourceSHA"] == receipt["sourceCommit"] and fixture["runID"] == run_id,
                "Original native Heart fixture identity differs")
        write_bytes(evidence / "private-native-fixture.original.json", raw(support / "miniapps-native-fixture.json"))
        ui_environment = {"PINKHA_MINIAPPS_FIXTURE_JSON": json.dumps(fixture, ensure_ascii=False),
                          "PINKHA_MINIAPPS_SOURCE_SCHEME": "anytype"}
        # Every profile starts on the new device through the unchanged real
        # Heart account/Space/document preparation. Never import an old fixture
        # report or assume Mini8's final installed-companion state is fresh.
        outcome["originalFixturePreparation"] = {
            "method": methods[0][2], "sameRun": True, "fixture": fixture,
            "newDevice": udid, "syntheticReturnedBlocks": 0,
            "preparationRepeatedForDistinctDeviceIsNotAcceptanceReuse": True}
        if profile == "heart-files-and-isolation":
            execute_method(1, ui_environment)
            # These are the genuine two companion returns required by the
            # unchanged file UI and native isolation readback. They cannot be
            # replaced with strings written by preparation or a prior receipt.
            journals = [json.loads(raw(path)) for path in (support / "MiniAppsReceipts").glob("*/*.json")]
            completed = [row for row in journals if row.get("completed")]
            require(len(completed) == 2, "Two actual same-device Heart warm/cold receipts required")
            ordered = []
            for key in ("returnedText", "coldReturnedText"):
                matches = [row for row in completed
                           if [item.get("text") for item in row.get("additions", [])] == [fixture[key]]]
                require(len(matches) == 1 and len(matches[0]["insertedBlocks"]) == 1,
                        "Genuine Heart prerequisite insertion is incomplete")
                ordered.append(matches[0])
            request_ids = [str(uuid.UUID(row["requestID"])) for row in ordered]
            require(len(set(request_ids)) == 2, "Distinct original Heart callback identities required")
            write(evidence / "private-heart-prerequisite-receipts.json", ordered)
            for request_id in request_ids:
                paths = list((support / "MiniAppsReceipts").glob("*/" + request_id + ".json"))
                require(len(paths) == 1, "Original Heart prerequisite receipt path is ambiguous")
                write_bytes(evidence / ("private-heart-prerequisite-" + request_id + ".json"), raw(paths[0]))
        helpers["file_acceptance"].subprocess = OriginalHelperCommands(calls, "file", fixture_source, udid)
        staged = helpers["file_acceptance"].stage(fixture_source, udid, BUNDLE, evidence, run_id)
        bridge = gate.physical(staged["bridge"], directory=True)
        require(device_root in bridge.parents, "Original shared Bridge escaped the owned simulator")
        file_environment = dict(ui_environment, PINKHA_MINIAPPS_SHARED_BRIDGE=str(bridge),
            PINKHA_MINIAPPS_SOURCE_DATA=str(source_data), PINKHA_MINIAPPS_FILE_ARCHIVE=staged["archive"],
            PINKHA_MINIAPPS_FILE_ARCHIVE_SHA256=staged["archive_sha256"],
            PINKHA_MINIAPPS_FILE_REPORT_NAME=staged["report_name"])
        outcome["freshInstallation"] = {
            "originalPackageSHA256": staged["archive_sha256"],
            "actualInstallRequiredBySelectedUI": True,
            "alreadyInstalledPackageMayBeReused": False,
            "registryOrBridgeMutatedByController": False}
        if profile == "heart-files-and-isolation":
            execute_method(2, file_environment)
            file_proof = helpers["file_acceptance"].verify(staged, source_data, fixture, BUNDLE, evidence)
            write_bytes(evidence / "private-heart-file-ui.original.json", raw(bridge / staged["report_name"]))
            isolation_name = "original-engine-account-ui-" + run_id.removeprefix("local-") + ".json"
            isolation_environment = dict(file_environment, PINKHA_MINIAPPS_ISOLATION_REPORT_NAME=isolation_name)
            execute_method(3, isolation_environment)
            execute_method(4, isolation_environment)
            isolation_proof = helpers["isolation_acceptance"].verify(
                source_data, bridge, fixture, BUNDLE, evidence, isolation_name)
            write_bytes(evidence / "private-isolation-ui.original.json", raw(bridge / isolation_name))
            write_bytes(evidence / "private-isolation-native.original.json",
                        raw(support / "miniapps-engine-account-native-readback.json"))
            outcome.update(genuineHeartWarmColdPrerequisites=2,
                actualCompanionInvocations=10, fileRoundTripStatus=file_proof["status"],
                engineAccountIsolationStatus=isolation_proof["status"],
                newAcceptanceMethods=3, originalFixturePrerequisiteMethods=2)
        else:
            execute_method(1, file_environment)
            any_file_proof = helpers["current_file_isolation_results"].verify_any_files(
                staged, source_data, fixture, BUNDLE, evidence, raw, write_bytes, write)
            outcome.update(actualAnyFileResult=any_file_proof,
                actualCompanionInvocations=8, newAcceptanceMethods=1,
                originalFixturePrerequisiteMethods=1)
        require(outcome["testCommandsInvoked"] == outcome["testMethodsExecuted"] == len(methods)
                and len(outcome["methods"]) == len(methods)
                and all(row["status"] == "PASS_ACTUAL_ORIGINAL_METHOD" for row in outcome["methods"]),
                "The exact fresh file/isolation method cohort did not finish")
        outcome.update(status=gate.PROFILE_STATUS[profile],
            originalMountedEightAcceptanceClaimed=False, priorRuntimePassReused=False,
            coldAnyRequiredUserInteraction=["open original saved account", "open original Space"],
            callbackDrivenAccountSelectionClaimed=False, nativeMutationAndBridgeACKAtomicClaimed=False)
    except BaseException as error:
        primary = error
        outcome["firstFailure"] = {"type": type(error).__name__, "reason": str(error)}
        if evidence.is_dir():
            write_bytes(evidence / "private-failure-traceback.txt", traceback.format_exc().encode())
    finally:
        if calls is not None and udid is not None:
            try:
                calls.run(["xcrun", "simctl", "shutdown", udid], "shutdown", 120, cleanup=True)
                log, _ = calls.run(["xcrun", "simctl", "list", "devices", "--json"], "shutdown-state", 30, cleanup=True)
                actual = [row for rows in json.loads(raw(log))["devices"].values() for row in rows if row["udid"].upper() == udid]
                require(len(actual) == 1 and actual[0]["name"] == name and actual[0]["state"] == "Shutdown",
                        "Exact owned simulator was not positively observed Shutdown")
                outcome["ownedSimulatorRetention"] = "SHUTDOWN_NOT_DELETED"
            except BaseException as error:
                outcome["errors"].append({"phase": "owned-simulator-close", "reason": str(error)})
        if admitted is not None:
            try:
                for role, item in admitted["built"].items():
                    require(admitted["owner"].inventory(item["products"]) == item["inventory"],
                            "Original full product family changed")
                if built is not None:
                    for item in built.values():
                        admitted["owner"].product_integrity(item)
                original = admitted["companion"]
                require(admitted["owner"].inventory(original["app"]) == original["inventory"],
                        "Original complete companion changed")
                if producer is not None:
                    require(admitted["owner"].inventory(producer["app"]) == producer["inventory"],
                            "Owned companion product clone changed")
                # A terminal timeout must not prevent the finite, read-only
                # original custody check during the separately bounded cleanup.
                admitted["custody"].pulse = lambda label: budget.pulse(label, cleanup=True)
                outcome["originalCustodyRecheck"] = admitted["custody"].recheck()
                outcome["sourceAndOriginalProductsUnchanged"] = True
            except BaseException as error:
                outcome["errors"].append({"phase": "original-product-custody", "reason": str(error)})
        if control_before is not None:
            try:
                control_after = {}
                for name, previous in control_before.items():
                    budget.pulse("control-source-after:" + name, cleanup=True)
                    control_path = gate.physical(previous["path"])
                    data = raw(control_path)
                    metadata = control_path.lstat()
                    control_after[name] = {"path": str(control_path), "bytes": len(data), "sha256": sha(data),
                        "metadata": {key: getattr(metadata, key) for key in gate.STAT_FIELDS}}
                write(evidence / "control-source-after.json", control_after)
                require(control_after == control_before, "Original controls changed during execution")
                outcome["completeControlSourcesUnchanged"] = True
            except BaseException as error:
                outcome["errors"].append({"phase": "original-control-source", "reason": str(error)})
        if calls is not None:
            # The original owner records positive ESRCH. Do not re-probe old,
            # already absent numeric PGIDs or signal an unrelated replacement.
            remaining = [group for group in calls.commands.groups if group not in calls.commands.absent_groups]
            outcome["ownedGroups"] = calls.commands.groups
            outcome["positivelyAbsentGroups"] = sorted(calls.commands.absent_groups)
            outcome["ownedGroupsRemaining"] = remaining
            outcome["directOwnerCalls"] = calls.count
            if remaining:
                outcome["errors"].append({"phase": "owned-group-closure", "groups": remaining})
        try:
            outcome["locks"] = unlock_pair(locks)
        except BaseException as error:
            outcome["errors"].append({"phase": "original-lock-release", "reason": str(error)})
        if budget is not None:
            outcome["resources"] = {"minimumFreeBytes": budget.minimum, "maximumObservedOwnedAllocatedBytes": budget.max_allocated,
                "liveFloorBytes": FLOOR, "concurrentReserveBytes": RESERVE,
                "phaseSeconds": budget.policy["phaseSeconds"], "elapsedSeconds": time.monotonic() - budget.started}
        if outcome["errors"]:
            outcome["status"] = "FAIL"
        outcome["finishedAt"] = time.time()
        if evidence.is_dir():
            reference = write(evidence / "execution.json", outcome)
            print(json.dumps({"status": outcome["status"], "receipt": reference,
                "actualMethods": outcome["testMethodsExecuted"], "builds": 0,
                "allKnownGroupsClosed": not outcome.get("ownedGroupsRemaining", [])}), flush=True)
        else:
            print(json.dumps(outcome), flush=True)
    require(primary is None and outcome["status"] == gate.PROFILE_STATUS[profile],
            "Fresh file/isolation execution failed; original failure and partial results are retained")

if __name__ == "__main__":
    main()
