#!/usr/bin/env python3
"""Run current V3 editor acceptance with original test/fixture/startup validators.

This controller has its own current producer admission. Historical controllers,
their pins, original preparations, test assertions and startup guards are inputs,
never rewritten. An admission-only run does not create/install/launch a simulator.
"""
from __future__ import annotations

import argparse
import ast
import copy
from datetime import datetime
from decimal import Decimal
import hashlib
import io
import json
import os
from pathlib import Path, PurePosixPath
import plistlib
import platform
import re
import shutil
import signal
import stat
import subprocess
import sys
import threading
import time
import types
import uuid
import xml.etree.ElementTree as ET

sys.dont_write_bytecode = True
NATIVE = "AnytypeTests"
UI = "PinkhaStage1AcceptanceUITests"
BUNDLE = "io.anytype.app"
RUNTIME = "com.apple.CoreSimulator.SimRuntime.iOS-27-0"
OS_VERSION, OS_BUILD = "27.0", "24A434"
PREPARATION = "PinkhaStage1AcceptancePreparationTests/prepareRealApplicationState"
FIXTURE = "pinkha-stage1-acceptance-state.json"
EDITOR_METHODS = (
    "testAppWideDirectionPersistenceAndInteractiveBack",
    "testMultiBlockEnterCreationAndTypingLifecycle",
    "testDocumentSourcesEntryOpensExistingSearch",
    "testUnifiedEngineSwitchRetainsHeartDocumentAndColdReopen",
)
FLAGS = (
    "DEBUG", "PINKHA_DUAL_ENGINE_RUNTIME", "PINKHA_NATIVE_DERIVED",
    "PINKHA_NATIVE_T5_LOOKUP_V1", "PINKHA_NATIVE_T2_AUTHORIZED_READ_V1",
    "PINKHA_NATIVE_SEMANTIC_ANCHOR_PAGE154_V1",
)
COMPILER_SUFFIXES = {
    ".swift", ".m", ".mm", ".h", ".c", ".cpp", ".pbxproj", ".xcconfig",
    ".xcscheme", ".xctestplan", ".plist", ".entitlements",
}
SHARED = "Tools/CurrentAppleValidation/combined_heart_semantics/build14/combined_heart_semantics_current.py"
HOST = "Tools/CurrentAppleValidation/combined_heart_semantics/build14/combined_host_acceptance_current.py"
STARTUP = "Tools/CurrentAppleValidation/combined_heart_semantics/wave2/torah_ui_profile.py"
STAGE1 = "PinkhaStage1Acceptance/Tests/PinkhaStage1AcceptanceUITests.swift"
COMPILER_SETUP = "PinkhaStage1Acceptance/Tests/HanlinSaveMessageSetupUITests.swift"
COMPILER_GEOMETRY = "PinkhaStage1Acceptance/Tests/AnytypeComprehensiveAcceptanceUITests.swift"
COMPILER_AUTHORING = "PinkhaStage1Acceptance/Tests/PinkhaAuthoringAcceptanceUITests.swift"
XCODE_WORKSPACE_DIRECTORIES = (
    "project.xcworkspace", "project.xcworkspace/xcshareddata",
    "project.xcworkspace/xcshareddata/swiftpm",
    "project.xcworkspace/xcshareddata/swiftpm/configuration",
)
MANAGED_LAUNCHERS = {"/opt/homebrew/bin/mac-storage", "/Users/m1/.local/bin/mac-storage"}
MANAGED_SOURCE = "/Users/m1/.local/share/mac-storage/mac_storage.py"
MANAGED_SOURCE_BYTES = 33379
MANAGED_SOURCE_SHA256 = "612cb6b337fb1d7dca01f2d9bf361cc7d6462c6297431c2717528918a20bc2b9"
MANAGED_LEASES = Path("/Users/m1/.local/state/mac-storage/leases")
MANAGED_CACHE = Path("/Users/m1/caches/managed")


def require(value, reason):
    if not value:
        raise ValueError(reason)


def sha(value):
    return hashlib.sha256(value).hexdigest()


def digest(path):
    checksum = hashlib.sha256()
    with Path(path).open("rb") as stream:
        for block in iter(lambda: stream.read(1024**2), b""):
            checksum.update(block)
    return checksum.hexdigest()


def raw(path, maximum=64 * 1024**2):
    path = Path(path)
    before = path.lstat()
    require(stat.S_ISREG(before.st_mode) and before.st_size <= maximum, "bounded regular file required: " + str(path))
    value = path.read_bytes()
    after = path.lstat()
    require((before.st_ino, before.st_dev, before.st_mtime_ns, before.st_size) ==
            (after.st_ino, after.st_dev, after.st_mtime_ns, after.st_size), "input changed during read")
    return value


def decode(value):
    def unique(rows):
        result = {}
        for key, item in rows:
            require(key not in result, "duplicate JSON key")
            result[key] = item
        return result
    return json.loads(value, object_pairs_hook=unique,
                      parse_constant=lambda _: (_ for _ in ()).throw(ValueError("nonfinite JSON")))


def write_bytes(path, value):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True, mode=0o700)
    with path.open("xb") as stream:
        stream.write(value)
    path.chmod(0o600)


def write(path, value):
    write_bytes(path, (json.dumps(value, ensure_ascii=False, sort_keys=True, indent=2, allow_nan=False) + "\n").encode())


def pinned(row):
    require(isinstance(row, dict) and set(row) == {"path", "bytes", "sha256"}, "exact file pin required")
    path = Path(row["path"])
    require(path.is_absolute() and path.resolve() == path, "unaliased file pin required")
    value = raw(path)
    require(type(row["bytes"]) is int and len(value) == row["bytes"] and sha(value) == row["sha256"],
            "pinned evidence changed: " + str(path))
    return value


def git(source, *arguments):
    return subprocess.check_output(["git", "-C", str(source), *arguments],
                                   env=dict(os.environ, GIT_OPTIONAL_LOCKS="0"), timeout=60)


def tracked_bytes(source, commit, relative):
    value = raw(source / relative)
    require(value == git(source, "show", commit + ":" + relative), "original helper differs from admitted Git source: " + relative)
    return value


def extract(source_text, names, namespace, filename):
    tree = ast.parse(source_text)
    nodes = [n for n in tree.body if isinstance(n, (ast.FunctionDef, ast.ClassDef)) and n.name in names]
    require({n.name for n in nodes} == set(names), "missing original declaration: " + filename)
    exec(compile(ast.Module(body=nodes, type_ignores=[]), filename, "exec"), namespace)
    return namespace


def original_apis(source, commit, output):
    """Load selected exact original declarations, not historical main/intake."""
    recorded = {}
    base = dict(Path=Path, PurePosixPath=PurePosixPath, ET=ET, os=os, stat=stat, json=json, copy=copy, plistlib=plistlib,
                hashlib=hashlib, re=re, time=time, shutil=shutil, signal=signal,
                subprocess=subprocess, require=require, raw=raw, digest=digest,
                sha=sha, decode=decode, write=write, write_bytes=write_bytes, NATIVE=NATIVE, UI=UI,
                SUPPORT=Path("Library/Application Support"))

    def text(relative):
        value = tracked_bytes(source, commit, relative)
        recorded[relative] = {"bytes": len(value), "sha256": sha(value)}
        write_bytes(output / relative, value)
        return value.decode()

    common = dict(base)
    extract(text("Tools/CurrentAppleValidation/contracts.py"), ["product_path"], common, "original-product-path")
    common_module = types.SimpleNamespace(product_path=common["product_path"])
    shared_ns = dict(base, common=common_module, FLOOR=2 * 1024**3)
    extract(text(SHARED), ["error", "inventory", "product_integrity", "bind_descriptor", "Commands"],
            shared_ns, "original-shared-ui-functions")
    shared = types.SimpleNamespace(**{k: shared_ns[k] for k in
        ("error", "inventory", "product_integrity", "bind_descriptor", "Commands")})
    shared.BUNDLE, shared.RUNTIME, shared.OS_VERSION, shared.OS_BUILD = BUNDLE, RUNTIME, OS_VERSION, OS_BUILD

    ui27 = dict(base)
    ui_text = text("Tools/PinkhaSimulatorGate/run_ui27.py")
    constants = []
    for node in ast.parse(ui_text).body:
        if isinstance(node, ast.Assign) and any(isinstance(n, ast.Name) and n.id in
                {"DEFAULT_METHOD_SECONDS", "PROPERTIES_METHOD_SECONDS", "LONG_PROPERTIES_METHODS"} for n in node.targets):
            constants.append(node)
    require(len(constants) == 3, "original UI timing constants changed")
    exec(compile(ast.Module(body=constants, type_ignores=[]), "original-ui-budgets", "exec"), ui27)
    extract(ui_text, ["selection_time_budget", "code_carriers", "test_configuration"], ui27, "original-ui27-functions")
    extract(text("Tools/PinkhaSimulatorGate/validate_release.py"), ["method_results"], ui27, "original-method-results")
    t5 = dict(base)
    extract(text("Tools/PinkhaSimulatorGate/t5_native_ui_evidence.py"), ["validate_selection"], t5, "original-result-selection")
    r08 = dict(base, core=types.SimpleNamespace(require=require))
    extract(text("Tools/PinkhaSimulatorGate/t5_native_ui_r08.py"), ["actual_setting"], r08, "original-presentation-observation")
    wave = dict(base)
    extract(text("Tools/PinkhaSimulatorGate/run_wave15_acceptance.py"),
            ["nonempty", "fixture_environment", "validate_device_language"], wave, "original-fixture-environment")
    helpers = {"run_ui27": types.SimpleNamespace(**ui27),
               "t5_native_ui_evidence": types.SimpleNamespace(**t5),
               "t5_native_ui_r08": types.SimpleNamespace(**r08),
               "run_wave15_acceptance": types.SimpleNamespace(**wave)}
    host = dict(base, shared=shared)
    host_text = text(HOST)
    extract(host_text, ["invocation_selectors", "scoped_descriptor", "exact_enumeration",
                        "result_selection", "observe_owned_groups"], host, "original-host-functions")
    owner = next(n for n in ast.parse(host_text).body if isinstance(n, ast.ClassDef) and n.name == "Consumer")
    method_names = {"command", "container", "installed", "create", "appearance", "stage", "read_private", "preserve"}
    methods = [n for n in owner.body if isinstance(n, ast.FunctionDef) and n.name in method_names]
    require({n.name for n in methods} == method_names, "original lifecycle methods absent")
    hooks = ast.ClassDef(name="OriginalConsumerHooks", bases=[], keywords=[], body=methods, decorator_list=[])
    if hasattr(owner, "type_params"):
        hooks.type_params = []
    exec(compile(ast.fix_missing_locations(ast.Module(body=[hooks], type_ignores=[])),
                 "original-consumer-lifecycle", "exec"), host)
    startup = types.ModuleType("pinkha_v3_original_startup")
    startup.__file__ = str(source / STARTUP)
    exec(compile(text(STARTUP), startup.__file__, "exec"), startup.__dict__)
    generator = dict(base)
    extract(text("Tools/PinkhaNativeDerived/rerun_original_ui.py"), ["ui_only_project"],
            generator, "original-ui-project-generator")

    sdk = types.ModuleType("pinkha_v3_original_hanlin_application_source")
    sdk.__file__ = str(source / "Tools/Hanlin/application_source.py")
    exec(compile(text("Tools/Hanlin/application_source.py"), sdk.__file__, "exec"), sdk.__dict__)
    helpers["hanlin_application_source"] = sdk
    write(output / "declaration-provenance.json", {
        "sourceCommit": commit, "files": recorded,
        "historicalIntakeOrMainExecuted": False,
        "originalLifecycleMethods": sorted(method_names),
    })
    return shared, helpers, host, startup, generator["ui_only_project"]


def validate_managed_producer(process, result):
    """Bind the original wrapper to its separately observed live Xcode child.

    This is the current BFT07 contract. A wrapper argv/PID never becomes an
    invented direct producer. Its original command, source snapshot and running
    lease remain evidence, alongside the KERN_PROCARGS2 child capture.
    """
    wrapper = process["command"]
    require(wrapper[0] in MANAGED_LAUNCHERS and wrapper.count("--") == 1,
            "explicit original managed wrapper required")
    split = wrapper.index("--")
    head, arguments = wrapper[:split], wrapper[split + 1:]
    require(len(head) == 12 and head[1] == "build"
            and head[2::2] == ["--workspace", "--project", "--profile", "--need-gib", "--margin-gib"]
            and all(head[index] for index in (3, 5, 7, 9, 11))
            and arguments and arguments[0] == "build-for-testing",
            "unreviewed managed wrapper invocation")
    for name in ("-derivedDataPath", "-clonedSourcePackagesDirPath", "-packageCachePath"):
        require(not any(value == name or value.startswith(name + "=") for value in arguments),
                "managed wrapper must own cache arguments")
    for number in (head[9], head[11]):
        require(re.fullmatch(r"(?:0|[1-9]\d*)(?:\.\d+)?", number) is not None,
                "finite original managed resource estimate required")
    need, margin = Decimal(head[9]), Decimal(head[11])
    for name in ("estimateNewGiB", "maximumNewGiB", "osMarginGiB", "peerReservedGiB", "maximumOwnedRSSGiB"):
        require(type(process.get(name)) in (int, float) and process[name] >= 0,
                "managed resource declaration missing: " + name)
    require(need > 0 and margin >= 2
            and Decimal(str(process["estimateNewGiB"])) == Decimal(str(process["maximumNewGiB"])) == need
            and Decimal(str(process["osMarginGiB"])) + Decimal(str(process["peerReservedGiB"])) == margin
            and process["maximumOwnedRSSGiB"] > 0
            and type(process.get("secondsLimit")) is int and process["secondsLimit"] > 0,
            "managed resource declaration differs from the original wrapper")

    capture_pin = process.get("actualXcodebuild")
    capture = decode(pinned(capture_pin))
    require(capture.get("schema") == "pinkha-v3-managed-xcodebuild-identity-v1"
            and capture.get("method") == "Darwin sysctl KERN_PROCARGS2",
            "actual live managed child observation required")
    require(result.get("actualXcodebuildCaptured") is True
            and result.get("actualXcodebuild") == {key: capture_pin[key] for key in ("path", "sha256")}
            and result.get("ownedCompilerReturnComplete") is True
            and result.get("ownedCompilerObservations") == [[], []],
            "managed producer child binding or compiler closure differs")
    require(type(capture.get("pid")) is int and capture["pid"] > 0 and capture["pid"] != process["pid"]
            and all(type(capture.get(key)) is int and capture[key] == process["pid"]
                    for key in ("ppid", "pgid", "wrapperPID"))
            and capture.get("wrapperCommand") == wrapper,
            "managed child is not the captured wrapper's child/group")
    require(isinstance(capture.get("started"), str)
            and re.fullmatch(r"(?:Mon|Tue|Wed|Thu|Fri|Sat|Sun) (?:Jan|Feb|Mar|Apr|May|Jun|Jul|Aug|Sep|Oct|Nov|Dec) \d{1,2} \d{2}:\d{2}:\d{2} \d{4}", capture["started"]) is not None,
            "managed child process birth observation missing")
    require(all(type(value) in (int, float) for value in
                (process.get("started"), capture.get("capturedAt"), result.get("finished")))
            and process["started"] <= capture["capturedAt"] <= result["finished"],
            "managed child capture is outside its actual producer lifetime")

    code = capture.get("wrapperSource")
    require(isinstance(code, dict) and set(code) == {"path", "snapshot", "bytes", "sha256"}
            and code["path"] == MANAGED_SOURCE and code["bytes"] == MANAGED_SOURCE_BYTES
            and code["sha256"] == MANAGED_SOURCE_SHA256,
            "unreviewed original mac-storage source")
    source_pin = {key: code[key] for key in ("path", "bytes", "sha256")}
    require(pinned(source_pin) == pinned(dict(source_pin, path=code["snapshot"])),
            "original managed wrapper source/snapshot differs")
    lease_path, snapshot = Path(capture["leasePath"]), Path(capture["leaseSnapshot"])
    require(snapshot.is_absolute() and snapshot.resolve() == snapshot,
            "unaliased original managed lease snapshot required")
    lease_raw = raw(snapshot, 1024**2)
    require(sha(lease_raw) == capture["leaseSHA256"], "original running lease snapshot changed")
    lease = decode(lease_raw)
    require(re.fullmatch(r"[0-9a-f]{24}", lease.get("job_key", "")) is not None
            and re.fullmatch(r"[0-9a-f]{24}", lease.get("package_key", "")) is not None
            and lease_path == MANAGED_LEASES / (lease["job_key"] + ".json")
            and lease.get("state") == "running" and lease.get("ephemeral") is False
            and type(lease.get("pid")) is int and lease["pid"] == process["pid"]
            and type(lease.get("child_pid")) is int and lease["child_pid"] == capture["pid"]
            and lease.get("workspace") == head[3] and lease.get("project") == head[5]
            and lease.get("profile") == head[7]
            and type(lease.get("estimate_incremental_bytes")) is int
            and lease["estimate_incremental_bytes"] == int(need * 1024**3)
            and type(lease.get("before_bytes")) is int and lease["before_bytes"] >= int((need + margin) * 1024**3),
            "running managed lease differs from the captured wrapper/child")
    try:
        lease_time = datetime.fromisoformat(lease["started"])
    except (KeyError, TypeError, ValueError) as error:
        raise ValueError("original managed lease timestamp missing") from error
    require(lease_time.tzinfo is not None
            and process["started"] <= lease_time.timestamp() <= capture["capturedAt"],
            "managed lease was not captured during this producer lifetime")
    for name, directory, key in (("derived", "derived", "job_key"), ("sources", "sources", "job_key"),
                                 ("packages", "packages", "package_key")):
        require(lease.get(name) == str(MANAGED_CACHE / directory / lease[key]),
                "original managed cache binding differs: " + name)
    directory = Path(capture["developerDirectory"])
    executable = str(directory / "usr/bin/xcodebuild")
    require(directory.is_absolute() and directory.resolve() == directory and directory.name == "Developer"
            and capture.get("executable") == executable,
            "managed child is outside the captured Developer directory")
    expected = [executable, *arguments, "-derivedDataPath", lease["derived"],
                "-clonedSourcePackagesDirPath", lease["sources"], "-packageCachePath", lease["packages"]]
    require(capture.get("argv") == expected, "actual managed xcodebuild differs from original wrapper expansion")
    require(expected.count("-project") == 1 and expected.index("-project") + 1 < len(expected)
            and Path(expected[expected.index("-project") + 1]).parent == Path(head[3]),
            "managed build project escaped its original workspace")
    return expected, {
        "kind": "original-mac-storage-with-observed-xcodebuild", "wrapperPID": process["pid"],
        "wrapperPGID": process["pgid"], "wrapperCommand": wrapper, "actualXcodebuild": capture_pin,
        "childPID": capture["pid"], "childPPID": capture["ppid"], "childPGID": capture["pgid"],
        "childBirthObservation": capture["started"], "capturedAt": capture["capturedAt"],
        "captureMethod": capture["method"], "developerDirectory": str(directory),
        "wrapperSource": code, "leaseSnapshot": {"path": str(snapshot), "bytes": len(lease_raw), "sha256": sha(lease_raw)},
        "workspace": head[3], "cachePaths": {key: lease[key] for key in ("derived", "sources", "packages")},
        "wrapperIdentityRewritten": False,
    }


def validate_terminal_build(process, result, *, commit, kind):
    """The actual V3 process.json / RESULT.json contract, never a synthetic PASS."""
    require(kind in {"app", "ui"}, "one actual build kind required")
    require(process.get("source") == result.get("source") == commit, "build source identity differs")
    require(type(process.get("pid")) is int and process["pid"] > 0
            and type(process.get("pgid")) is int and process.get("pgid") == process["pid"], "actual owned producer group required")
    require(result.get("exit") == 0 and type(result.get("exit")) is int and result.get("stopReason") is None,
            "producer did not finish successfully")
    require(result.get("headUnchanged") is True and result.get("trackedClean") is True,
            "producer source changed or is dirty")
    require(result.get("groupObservations") == [[], []], "producer group was not empty in both observations")
    descriptors = result.get("xctestrun")
    require(isinstance(descriptors, list) and descriptors and all(isinstance(p, str) and p for p in descriptors),
            "producer has no actual xctestrun")
    require(result.get("appExists") is True, "producer has no actual app/runner")
    argv = process.get("command")
    require(isinstance(argv, list) and argv and all(isinstance(a, str) for a in argv), "actual build argv missing")
    managed = None
    if argv[0] in MANAGED_LAUNCHERS:
        require(kind == "app", "managed producer admission is explicit for App only")
        argv, managed = validate_managed_producer(process, result)
    else:
        require("actualXcodebuild" not in process, "direct producer cannot borrow a managed child receipt")
    require((managed is not None or argv[0] in {"xcodebuild", "/usr/bin/xcodebuild"}) and argv.count("build-for-testing") == 1,
            "original build-for-testing command required")
    def argument(name):
        require(argv.count(name) == 1 and argv.index(name) + 1 < len(argv), "one build argument required: " + name)
        return argv[argv.index(name) + 1]
    require(argument("-configuration") == "Debug-Anytype"
            and argument("-scheme") == ("Anytype" if kind == "app" else "PinkhaPrebuiltUI")
            and argument("-destination") == "generic/platform=iOS Simulator",
            "original scheme/configuration/destination differs")
    require(argument("-jobs").isdigit() and int(argument("-jobs")) > 0, "actual admitted job count missing")
    flags = [value for value in argv if value.startswith("OTHER_SWIFT_FLAGS=")]
    expected_flags = ["$(inherited)"] + [item for name in FLAGS for item in ("-D", name)]
    require(len(flags) == 1 and flags[0].split("=", 1)[1].split() == expected_flags,
            "original combined compile conditions differ")
    for expected in ("ENABLE_TESTABILITY=YES", "ARCHS=arm64", "ONLY_ACTIVE_ARCH=YES",
                     "SWIFT_OPTIMIZATION_LEVEL=-Onone", "CODE_SIGN_IDENTITY=-",
                     "CODE_SIGNING_ALLOWED=YES", "CODE_SIGNING_REQUIRED=YES"):
        require(argv.count(expected) == 1, "original signed Debug build setting missing: " + expected)
    if kind == "app":
        require("-onlyUsePackageVersionsFromResolvedFile" in argv and "-disableAutomaticPackageResolution" in argv,
                "source-pinned dependency resolution required")
    observed = {"argv": argv, "derivedData": argument("-derivedDataPath"),
                "project": argument("-project"), "resultBundle": argument("-resultBundlePath")}
    if managed is not None:
        observed["managedProducer"] = managed
    return observed


def tracked_tree(source, commit, *paths):
    rows = {}
    for item in git(source, "ls-tree", "-rz", commit, "--", *paths).split(b"\0"):
        if not item:
            continue
        metadata, name = item.split(b"\t", 1)
        mode, kind, blob = metadata.decode().split(" ")
        name = name.decode()
        require(name not in rows and not Path(name).is_absolute()
                and all(part not in {"", ".", ".."} for part in name.split("/")),
                "invalid or repeated managed input path")
        rows[name] = {"mode": mode, "blob": blob, "kind": kind}
    require(rows, "empty tracked source tree")
    return rows


def source_inventory(source, commit, before, after):
    """Consume the actual root V3 managed-input inventory, with distinct capture times."""
    require(re.fullmatch("[0-9a-f]{40}", commit or "") is not None, "full source SHA required")
    require(source.is_absolute() and source.resolve() == source, "unaliased source root required")
    for capture in (before, after):
        require(capture.get("schema") == "pinkha-v3-tracked-source-inventory-v1"
                and capture.get("source") == commit and isinstance(capture.get("entries"), list),
                "actual managed source inventory schema/source differs")
    entries = before["entries"]
    require(entries == after["entries"] and before["count"] == after["count"] == len(entries)
            and before["bytes"] == after["bytes"], "producer managed input inventory changed")
    require(git(source, "rev-parse", "HEAD").decode().strip() == commit
            and not git(source, "status", "--porcelain", "--untracked-files=no").strip(),
            "source is no longer the clean compiled commit")
    tracked = tracked_tree(source, commit)
    require(len(entries) == len(tracked) and {r["path"] for r in entries} == set(tracked),
            "inventory must contain every managed Git input exactly once")
    total = 0
    for row in entries:
        name, mode = row["path"], str(row["mode"])
        expected = tracked[name]
        require(mode == expected["mode"] and row["blob"] == expected["blob"],
                "captured input differs from immutable Git tree: " + name)
        path = source / name
        if mode == "160000":
            require(row.get("kind") == "gitlink" and expected["kind"] == "commit",
                    "managed gitlink identity differs")
            continue
        require(path.parent.resolve().is_relative_to(source), "managed source parent escaped")
        if mode == "120000":
            require(path.is_symlink(), "original managed symlink missing")
            value = os.fsencode(os.readlink(path))
            length, value_sha = len(value), sha(value)
            blob = hashlib.sha1(b"blob " + str(length).encode() + b"\0" + value).hexdigest()
        else:
            info = path.lstat()
            require(mode in {"100644", "100755"} and stat.S_ISREG(info.st_mode)
                    and bool(info.st_mode & stat.S_IXUSR) == (mode == "100755"),
                    "original managed input mode changed: " + name)
            length = info.st_size
            byte_digest = hashlib.sha256()
            git_digest = hashlib.sha1(b"blob " + str(length).encode() + b"\0")
            with path.open("rb") as stream:
                for chunk in iter(lambda: stream.read(1024**2), b""):
                    byte_digest.update(chunk)
                    git_digest.update(chunk)
            after_info = path.lstat()
            require((info.st_dev, info.st_ino, info.st_mtime_ns, info.st_size) ==
                    (after_info.st_dev, after_info.st_ino, after_info.st_mtime_ns, after_info.st_size),
                    "managed input changed during validation: " + name)
            value_sha, blob = byte_digest.hexdigest(), git_digest.hexdigest()
        require(length == row["size"] and value_sha == row["sha256"] and blob == expected["blob"],
                "current compiled source bytes differ from producer/Git: " + name)
        total += length
    require(total == before["bytes"], "managed inventory byte count differs")
    return {"commit": commit, "tree": git(source, "rev-parse", commit + "^{tree}").decode().strip(),
            "managedFiles": len(entries), "bytes": total,
            "entriesSHA256": sha(json.dumps(entries, sort_keys=True).encode())}

def validate_compiler_setup_scope(original, selected):
    """Permit only isolation annotations on the two existing pure helpers."""
    if selected == original:
        return {"changed": False, "testBodiesUnchanged": True}
    expected = original
    for name in (b"require", b"setupError"):
        before = b"    private func " + name + b"("
        after = b"    nonisolated private func " + name + b"("
        require(expected.count(before) == 1, "original pure setup helper is ambiguous")
        expected = expected.replace(before, after, 1)
    require(selected == expected, "UI compiler setup changed beyond pure-helper isolation")
    return {"changed": True, "testBodiesUnchanged": True, "pureNonisolatedHelpers": ["require", "setupError"]}


def validate_compiler_geometry_scope(original, selected):
    """Admit the SDK-identified CGRect formatter rename with every gate intact."""
    if selected == original:
        return {"changed": False, "geometryAndCancellationGatesUnchanged": True}
    before, after = b"NSStringFromCGRect($0.frame)", b"NSCoder.string(for: $0.frame)"
    require(original.count(before) == 1
            and selected == original.replace(before, after, 1),
            "UI geometry helper changed beyond SDK formatter rename")
    return {"changed": True, "geometryAndCancellationGatesUnchanged": True,
            "replacement": "NSCoder.string(for:)"}


def validate_compiler_authoring_scope(original, selected):
    """Keep the original evidence body on XCTest's MainActor async teardown."""
    if selected == original:
        return {"changed": False, "evidenceAndTestBodiesUnchanged": True}
    before = b'    override func tearDownWithError() throws {\n        attachEvidence("authoring-final-state")\n    }'
    after = b'    @MainActor\n    override func tearDown() async throws {\n        attachEvidence("authoring-final-state")\n    }'
    require(original.count(before) == 1 and selected == original.replace(before, after, 1),
            "UI authoring lifecycle changed beyond MainActor async teardown")
    return {"changed": True, "evidenceAndTestBodiesUnchanged": True,
            "hook": "@MainActor tearDown() async throws"}


def validate_ui_pairing(app_source, app_commit, ui_source, ui_commit):
    require(git(ui_source, "merge-base", "--is-ancestor", app_commit, ui_commit) == b"", "UI source must preserve App ancestry")
    changed = git(ui_source, "diff", "--name-only", app_commit, ui_commit).decode().splitlines()
    allowed_prefixes = ("Tools/PinkhaV3UIAcceptance/", "docs/validation/20261213-v3-stage1-settings/")
    require(all(name in {STAGE1, COMPILER_SETUP, COMPILER_GEOMETRY, COMPILER_AUTHORING} or name.startswith(allowed_prefixes) for name in changed),
            "UI-only pairing contains an App/fixture/dependency change")
    original = git(app_source, "show", app_commit + ":" + STAGE1)
    selected = git(ui_source, "show", ui_commit + ":" + STAGE1)
    marker = b"enum PinkhaDisposableStartupWarning"
    require(original.count(marker) == selected.count(marker) == 1
            and original.split(marker, 1)[1] == selected.split(marker, 1)[1],
            "original disposable startup guard changed")
    setup_scope = validate_compiler_setup_scope(
        git(app_source, "show", app_commit + ":" + COMPILER_SETUP),
        git(ui_source, "show", ui_commit + ":" + COMPILER_SETUP),
    )
    geometry_scope = validate_compiler_geometry_scope(
        git(app_source, "show", app_commit + ":" + COMPILER_GEOMETRY),
        git(ui_source, "show", ui_commit + ":" + COMPILER_GEOMETRY),
    )
    authoring_scope = validate_compiler_authoring_scope(
        git(app_source, "show", app_commit + ":" + COMPILER_AUTHORING),
        git(ui_source, "show", ui_commit + ":" + COMPILER_AUTHORING),
    )
    return {"appCommit": app_commit, "uiCommit": ui_commit, "changedPaths": changed,
            "originalStartupGuardUnchanged": True, "productSourceDelta": [],
            "compilerSetupScope": setup_scope, "compilerGeometryScope": geometry_scope,
            "compilerAuthoringScope": authoring_scope}


def validate_limits(value):
    expected = {"maximumElapsedSeconds", "minimumFreeDiskBytes", "maximumNewDiskBytes",
                "minimumHostFreeRAMBytes", "maximumOwnedProcessRSSBytes"}
    require(isinstance(value, dict) and set(value) == expected
            and all(type(n) is int and n > 0 for n in value.values()), "complete current resource limits required")
    require(value["minimumFreeDiskBytes"] >= 2 * 1024**3, "original 2 GiB disk floor must remain")
    return value


def available_memory():
    output = subprocess.check_output(["vm_stat"], text=True, timeout=15)
    page = re.search(r"page size of (\d+) bytes", output)
    require(page is not None, "actual VM page size unavailable")
    counts = {}
    for name in ("Pages free", "Pages inactive", "Pages speculative"):
        match = re.search(r"^" + re.escape(name) + r":\s+(\d+)\.", output, re.M)
        require(match is not None, "actual VM observation unavailable: " + name)
        counts[name] = int(match.group(1))
    return int(page.group(1)) * sum(counts.values())


def owned_rss(groups):
    output = subprocess.check_output(["ps", "-axo", "pgid=,rss="], text=True, timeout=15)
    return sum(int(parts[1]) * 1024 for line in output.splitlines()
               if len(parts := line.split()) == 2 and int(parts[0]) in groups)



def validate_toolchain(value):
    require(isinstance(value, dict) and set(value) == {"developerDirectory", "xcodeVersion"},
            "explicit current compiler/toolchain required")
    directory = Path(value["developerDirectory"])
    require(directory.is_absolute() and directory.name == "Developer"
            and directory.is_dir() and directory.resolve() == directory,
            "unaliased actual Developer directory required")
    require(re.fullmatch(r"\d+\.\d+(?:\.\d+)?", value["xcodeVersion"] or "") is not None,
            "actual selected Xcode version required")
    return value


def require_current_python():
    """Observe the interpreter already executing this current controller."""
    require(sys.version_info >= (3, 11), "current controller requires Python 3.11 or newer")
    require(callable(getattr(hashlib, "file_digest", None)),
            "current Python lacks the original SDK installer's hashlib.file_digest")
    executable = Path(sys.executable)
    require(executable.is_absolute() and executable.is_file(),
            "actual current Python executable is unavailable")
    probe = b"Pinkha original SDK installer Python capability"
    try:
        observed = hashlib.file_digest(io.BytesIO(probe), "sha256").hexdigest()
    except (AttributeError, OSError, TypeError, ValueError) as error:
        raise ValueError("current Python hashlib.file_digest is unusable") from error
    require(observed == hashlib.sha256(probe).hexdigest(),
            "current Python hashlib.file_digest produced a different digest")
    return {"schema": "pinkha-v3-current-python-runtime-v1", "observedAt": time.time(),
            "controllerPID": os.getpid(), "executable": str(executable),
            "resolvedExecutable": str(executable.resolve()), "version": sys.version,
            "versionInfo": list(sys.version_info[:3]), "implementation": platform.python_implementation(),
            "hashlibFileDigest": True, "capabilityProbeSHA256": observed}


def check_original_sdk(commands, source):
    """Run the unchanged installer with this observed, capable interpreter."""
    runtime = require_current_python()
    _, outcome = commands.run(
        [runtime["executable"], "-B", str(source / "Tools/Hanlin/prepare_sdk.py"),
         "--mode", "application-v1", "--check"], "original-sdk-check", 120)
    return {**outcome, "pythonRuntime": runtime}


def observe_toolchain(commands, configuration):
    expected = validate_toolchain(configuration)
    version_log, _ = commands.run(["xcodebuild", "-version"], "actual-xcode-version", 30)
    version = raw(version_log, 16384).decode().strip()
    require(re.fullmatch(r"Xcode " + re.escape(expected["xcodeVersion"]) +
                         r"\s+Build version [A-Za-z0-9.]+", version) is not None,
            "actual Xcode version differs from current producer admission")
    binary_log, _ = commands.run(["xcrun", "--find", "xcodebuild"], "actual-xcode-binary", 30)
    executable = Path(raw(binary_log, 16384).decode().strip())
    directory = Path(expected["developerDirectory"])
    require(executable.is_file() and executable.resolve().is_relative_to(directory),
            "xcrun resolved an executable outside the admitted Developer directory")
    return {**expected, "actualVersionOutput": version, "actualExecutable": str(executable),
            "versionObservationSHA256": digest(version_log), "executableObservationSHA256": digest(binary_log)}


def current_commands(original, root, cwd, limits, developer_directory):
    limits = validate_limits(limits)
    class V3Commands(original):
        def __init__(self):
            super().__init__(root, cwd)
            self.environment["DEVELOPER_DIR"] = developer_directory
            self.deadline = time.monotonic() + limits["maximumElapsedSeconds"]
            self.initial_free = shutil.disk_usage(root).free
            self.resource_failure = None

        def capacity(self):
            require(time.monotonic() < self.deadline, "current execution deadline reached")
            free = shutil.disk_usage(root).free
            require(free >= limits["minimumFreeDiskBytes"], "current free disk floor")
            require(self.initial_free - free <= limits["maximumNewDiskBytes"], "current NEW disk budget")
            require(available_memory() >= limits["minimumHostFreeRAMBytes"], "current free RAM floor")
            live = set(self.groups) - self.absent_groups
            require(owned_rss(live) <= limits["maximumOwnedProcessRSSBytes"], "current owned process RSS limit")

        def run(self, argv, label, timeout=120, *, checked=True, capacity=True):
            if capacity:
                self.capacity()
                timeout = min(timeout, max(1, int(self.deadline - time.monotonic())))
            finished = threading.Event()
            known = len(self.groups)
            failure = []
            def watch():
                while not finished.wait(1):
                    if not capacity:
                        continue
                    try:
                        self.capacity()
                    except BaseException as exc:
                        failure.append(str(exc))
                        self.resource_failure = str(exc)
                        while not finished.is_set() and len(self.groups) == known:
                            finished.wait(0.05)
                        for group in self.groups[known:]:
                            if group not in self.absent_groups:
                                self.stop(group)
                        return
            watcher = threading.Thread(target=watch, daemon=True)
            watcher.start()
            try:
                value = super().run(argv, label, timeout, checked=checked, capacity=capacity)
                require(not failure, "owned command stopped for current resource limit: " + str(failure))
                return value
            finally:
                finished.set()
                watcher.join(timeout=20)
                require(not watcher.is_alive(), "resource watcher has not returned")
    return V3Commands()



def validate_build_provenance(row, process, commit, developer_directory):
    producer_raw, environment_raw = pinned(row["producerCode"]), pinned(row["environment"])
    environment = decode(environment_raw)
    expected = {"DEVELOPER_DIR": developer_directory,
                "PINKHA_ANY_NATIVE_ARTIFACT": "verified-unified-v1",
                "PINKHA_NATIVE_T2_AUTHORIZED_READ_V1": "1"}
    require(environment.get("schema") == "pinkha-v3-build-environment-v1"
            and environment.get("source") == commit
            and environment.get("capturePhase") == "BEFORE_POPEN"
            and environment.get("values") == expected, "actual original build environment differs")
    require(type(environment.get("capturedAt")) in (int, float)
            and type(process.get("started")) in (int, float)
            and environment["capturedAt"] <= process["started"],
            "environment must be captured before the actual build process started")
    require(process.get("producerCodeSHA256") == sha(producer_raw)
            and process.get("environmentSHA256") == sha(environment_raw),
            "producer process receipt does not bind its original code/environment")
    if "actualXcodebuild" in process:
        capture = decode(pinned(process["actualXcodebuild"]))
        require(capture.get("developerDirectory") == developer_directory,
                "observed managed child used another producer Developer directory")
    if "ancillaryValues" in environment:
        ancillary = environment["ancillaryValues"]
        require(isinstance(ancillary, dict) and set(ancillary) == {"PATH", "PYTHONDONTWRITEBYTECODE"}
                and ancillary["PYTHONDONTWRITEBYTECODE"] == "1"
                and isinstance(ancillary["PATH"], str) and ancillary["PATH"] and "\0" not in ancillary["PATH"],
                "unreviewed producer ancillary environment")
    return {"producerCodeSHA256": sha(producer_raw), "environmentSHA256": sha(environment_raw),
            "capturePhase": environment["capturePhase"], "values": expected}


def admit_build(row, *, kind, source, commit, shared, commands, root):
    process_raw, result_raw, log = (pinned(row[k]) for k in ("process", "result", "log"))
    process, result = decode(process_raw), decode(result_raw)
    observed = validate_terminal_build(process, result, commit=commit, kind=kind)
    provenance = validate_build_provenance(row, process, commit, commands.environment["DEVELOPER_DIR"])
    if "managedProducer" in observed:
        require(observed["managedProducer"]["workspace"] == str(source),
                "managed wrapper used another frozen App source")
    require(b"** TEST BUILD SUCCEEDED **" in log, "actual successful BFT stdout missing")
    before_raw, after_raw = pinned(row["sourceBefore"]), pinned(row["sourceAfter"])
    if kind == "app":
        require(result.get("sourceInventoryBeforeSHA") == sha(before_raw)
                and result.get("sourceInventoryAfterSHA") == sha(after_raw)
                and result.get("sourceInventoryMatched") is True,
                "producer result must bind the actual managed input captures")
        proof = source_inventory(source, commit, decode(before_raw), decode(after_raw))
        require(result.get("sourceInventoryFiles") == proof["managedFiles"],
                "producer result managed file count differs")
    else:
        proof = {"commit": commit, "UIInputCopyValidatedSeparately": True,
                 "sourceBeforeSHA256": sha(before_raw), "sourceAfterSHA256": sha(after_raw)}
    derived = Path(observed["derivedData"])
    require(derived.is_absolute() and derived.resolve() == derived, "unaliased actual DerivedData required")
    if kind == "app":
        require(Path(observed["project"]) == source / "Anytype.xcodeproj", "App build used another source project")
    bundle = Path(observed["resultBundle"])
    require(bundle.is_dir(), "original build result bundle absent")
    products = derived / "Build/Products"
    manifest_raw = pinned(row["productInventory"])
    manifest = decode(manifest_raw)
    require(shared.inventory(products) == manifest, "current build Products differ from retained producer inventory")
    destination = root / (kind + "-products")
    previous_mask = os.umask(0)
    try:
        commands.run(["cp", "-cR", str(products), str(destination)], "clone-" + kind + "-products", 180)
    finally:
        os.umask(previous_mask)
    require(shared.inventory(destination) == manifest, "private original product clone differs")
    relative = Path(row["descriptorRelativePath"])
    require(len(relative.parts) == 1 and relative.suffix == ".xctestrun",
            "actual descriptor must be one Products-root file")
    actual_descriptor = products / relative
    require(str(actual_descriptor) in result["xctestrun"], "selected descriptor was not produced by this BFT")
    descriptor = destination / relative
    require(descriptor.parent == destination and descriptor.suffix == ".xctestrun"
            and digest(descriptor) == row["descriptorSHA256"], "actual producer descriptor differs")
    native = kind == "app"
    data = plistlib.loads(raw(descriptor))
    targets = data.get("TestConfigurations", [{}])[0].get("TestTargets", []) if native else [data.get(UI, {})]
    matches = [t for t in targets if t.get("BlueprintName", UI if not native else None) == (NATIVE if native else UI)]
    require(len(matches) == 1, "one exact compiled target required")
    original_selection = matches[0].get("OnlyTestIdentifiers", [])
    require(isinstance(original_selection, list) and not matches[0].get("SkipTestIdentifiers"), "compiled target excludes tests")
    built = {"products": destination, "inventory": manifest, "copies": {},
             "descriptor": descriptor, "originalSelection": original_selection}
    write(root / "evidence" / (kind + "-producer-proof.json"), {
        "source": proof, "processSHA256": sha(process_raw), "resultSHA256": sha(result_raw),
        "logSHA256": sha(log), "productInventorySHA256": sha(manifest_raw),
        "actualBuild": observed, "terminalCode": result["exit"], "producerProvenance": provenance,
    })
    return built



def heart_input_inventory(source):
    owner = source / "Dependencies/Middleware/Lib.xcframework"
    require(owner.is_dir() and owner.resolve() == owner, "actual combined Heart framework root missing")
    observed = {}
    for path in sorted(owner.rglob("*")):
        require(not path.is_symlink(), "unreviewed Heart framework symlink")
        if path.is_file():
            observed[path.relative_to(owner).as_posix()] = {
                "bytes": path.stat().st_size, "sha256": digest(path)
            }
    require(observed, "empty combined Heart framework")
    return observed


def validate_dependency_files(admission, source, helpers):
    """Use the actual full application SDK and original Heart-copy receipt."""
    dependencies = admission["dependencies"]
    require(isinstance(dependencies, dict) and set(dependencies) == {"sdk", "heart"},
            "separate SDK and Heart receipts required")
    proof = {}
    for kind, row in dependencies.items():
        before_raw, after_raw, receipt_raw = (pinned(row[key]) for key in ("before", "after", "receipt"))
        before, after, receipt = decode(before_raw), decode(after_raw), decode(receipt_raw)
        require(before == after and isinstance(before, dict) and before, "dependency inventory changed: " + kind)
        if kind == "sdk":
            marker = source / "Dependencies/Hanlin/.hanlin-sdk/pinkha-application-source.json"
            contract_raw = raw(source / "Tools/Hanlin/application-source.json")
            contract = decode(contract_raw)
            require(raw(marker) == receipt_raw
                    and receipt.get("schema") == "pinkha-hanlin-original-application-source-v2"
                    and receipt.get("contractSHA256") == sha(contract_raw)
                    and receipt.get("repository") == contract["repository"]
                    and receipt.get("revision") == contract["revision"],
                    "actual full Hanlin application marker differs from the admitted contract")
            # Exact original inventory exclusions and tracked-input rule. The
            # unchanged --mode application-v1 --check also validates both actual
            # installer receipts and all generated/native inputs before any UI.
            observed = helpers["hanlin_application_source"].installed_inventory(source / "Dependencies/Hanlin")
            require(observed == before == receipt["inventory"],
                    "actual complete Hanlin application/native inventory differs")
            details = {"revision": receipt["revision"], "contractSHA256": sha(contract_raw),
                       "originalInstallation": receipt["originalInstallation"],
                       "originalNativeInstallation": receipt["originalNativeInstallation"]}
        else:
            rows = receipt.get("files")
            require(isinstance(rows, list) and rows and len({r["path"] for r in rows}) == len(rows),
                    "actual original Heart-copy file receipt required")
            prefix = "Dependencies/Middleware/Lib.xcframework/"
            copied = {}
            for item in rows:
                name = item["path"]
                require(isinstance(name, str) and name.startswith(prefix)
                        and all(part not in {"", ".", ".."} for part in name.split("/")),
                        "original Heart-copy receipt contains an unrelated input")
                copied[name[len(prefix):]] = {"bytes": item["bytes"], "sha256": item["sha256"]}
            observed = heart_input_inventory(source)
            require(observed == before == copied, "actual Heart bytes differ from the original copy receipt")
            details = {"originalCapturedAt": receipt.get("at"), "originalSource": receipt.get("source"),
                       "originalDonor": receipt.get("donor")}
        proof[kind] = {"entries": len(before), "beforeSHA256": sha(before_raw), "afterSHA256": sha(after_raw),
                       "originalReceiptSHA256": sha(receipt_raw), **details}
    return proof


def bind_dependency_producer(proof, producer_result):
    """Join the physical dependency proof to this actual App producer's result."""
    require(isinstance(proof, dict) and set(proof) == {"sdk", "heart"},
            "complete physical SDK/Heart proof required for producer binding")
    require(producer_result.get("sdkInventoryMatched") is True
            and producer_result.get("heartInventoryMatched") is True
            and producer_result.get("dependencyInventoryError") is None,
            "actual App producer did not retain unchanged SDK/Heart inputs")
    hashes = {}
    for kind in ("sdk", "heart"):
        for phase in ("before", "after"):
            key = kind + "-inventory-" + phase + ".jsonSHA256"
            expected = proof[kind][phase + "SHA256"]
            require(isinstance(expected, str) and re.fullmatch(r"[0-9a-f]{64}", expected)
                    and producer_result.get(key) == expected,
                    "App producer dependency capture differs: " + key)
            hashes[key] = expected
    marker = proof["sdk"]["originalReceiptSHA256"]
    require(isinstance(marker, str) and re.fullmatch(r"[0-9a-f]{64}", marker)
            and producer_result.get("sdkMarkerSHA256") == marker,
            "App producer SDK marker differs from the current original receipt")
    return {"sdkInventoryMatched": True, "heartInventoryMatched": True,
            "inventorySHA256": hashes, "sdkMarkerSHA256": marker}


def prepare_ui_copy(git_root, app_commit, ui_commit, destination, ui_generator, inventory):
    """Copy actual Git Stage1 bytes and run the exact original project generator."""
    require(destination.is_absolute() and not destination.exists()
            and destination.parent.resolve() == destination.parent, "fresh unaliased UI copy root required")
    validate_ui_pairing(git_root, app_commit, git_root, ui_commit)
    destination.mkdir(mode=0o700)
    copied = []
    for name, row in sorted(tracked_tree(git_root, ui_commit, "PinkhaStage1Acceptance").items()):
        require(row["kind"] == "blob" and row["mode"] in {"100644", "100755"},
                "original Stage1 copy must contain regular managed files")
        value = git(git_root, "show", ui_commit + ":" + name)
        path = destination / name
        write_bytes(path, value)
        path.chmod(0o755 if row["mode"] == "100755" else 0o644)
        require(raw(path) == value, "original Stage1 copy readback differs")
        copied.append({"path": name, "mode": row["mode"], "blob": row["blob"],
                       "sha256": sha(value), "size": len(value)})
    generated = ui_generator(destination)
    # Xcode 27.2 creates these four empty workspace directories during BFT.
    # Stage them before the input snapshot; retain exact full inventory checks.
    # No generated/source file, scheme, compiler setting or fixture is modified.
    for relative in XCODE_WORKSPACE_DIRECTORIES:
        directory = generated / relative
        require(not directory.exists() and not directory.is_symlink(),
                "unexpected preexisting generated workspace path")
        directory.mkdir(mode=0o700)
    return {"schema": "pinkha-v3-ui-source-copy-v1", "source": ui_commit, "appSource": app_commit,
            "created": time.time(), "copiedFiles": copied, "generatedProject": str(generated),
            "generatedProjectInventory": inventory(generated)}



def capture_ui_copy(git_root, app_commit, ui_commit, destination, inventory):
    """Observe actual Stage1/generated-project input bytes before or after BFT."""
    generated = destination / "PinkhaStage1Acceptance/PinkhaPrebuiltUI.xcodeproj"
    require(generated.is_dir() and generated.resolve() == generated, "generated UI project absent")
    rows = []
    for name, expected in sorted(tracked_tree(git_root, ui_commit, "PinkhaStage1Acceptance").items()):
        path = destination / name
        value = raw(path)
        info = path.lstat()
        mode = "100755" if info.st_mode & stat.S_IXUSR else "100644"
        rows.append({"path": name, "mode": mode,
                     "blob": hashlib.sha1(b"blob " + str(len(value)).encode() + b"\0" + value).hexdigest(),
                     "sha256": sha(value), "size": len(value)})
    return {"schema": "pinkha-v3-ui-source-copy-v1", "source": ui_commit, "appSource": app_commit,
            "created": time.time(), "copiedFiles": rows, "generatedProject": str(generated),
            "generatedProjectInventory": inventory(generated)}


def validate_ui_copy(row, git_root, app_commit, ui_commit, output, ui_generator, inventory):
    before_raw, after_raw = pinned(row["sourceBefore"]), pinned(row["sourceAfter"])
    before, after = decode(before_raw), decode(after_raw)
    for capture in (before, after):
        require(capture.get("schema") == "pinkha-v3-ui-source-copy-v1"
                and capture.get("source") == ui_commit and capture.get("appSource") == app_commit,
                "original UI-copy producer identity differs")
    keys = ("copiedFiles", "generatedProject", "generatedProjectInventory")
    require(all(before.get(k) == after.get(k) for k in keys), "UI build input copy changed")
    generated = Path(before["generatedProject"])
    require(generated.name == "PinkhaPrebuiltUI.xcodeproj"
            and generated.parent.name == "PinkhaStage1Acceptance"
            and generated.is_dir() and generated.resolve() == generated,
            "actual original generated UI project missing")
    replay = prepare_ui_copy(git_root, app_commit, ui_commit, output, ui_generator, inventory)
    require(before["copiedFiles"] == replay["copiedFiles"]
            and before["generatedProjectInventory"] == replay["generatedProjectInventory"]
            and inventory(generated) == replay["generatedProjectInventory"],
            "UI input differs from exact Git copy/original project generator")
    ui_copy = generated.parent.parent
    expected = {r["path"]: r for r in replay["copiedFiles"]}
    for name, entry in expected.items():
        require(raw(ui_copy / name) == git(git_root, "show", ui_commit + ":" + name),
                "copied UI source changed: " + name)
    return {"sourceCommit": ui_commit, "appSourceCommit": app_commit,
            "copiedFiles": len(expected), "generatedProject": str(generated),
            "sourceBeforeSHA256": sha(before_raw), "sourceAfterSHA256": sha(after_raw),
            "originalGeneratorReplayedExactly": True}

def execute(admission, admission_raw, root, admission_only=False):
    require(platform.system() == "Darwin" and platform.machine() == "arm64", "actual Apple Silicon Mac required")
    require_current_python()
    require(admission.get("schema") == "pinkha-combined-host-acceptance-admission-v1"
            and admission.get("executionEnvironment") == "SentinelX-owned-Mac"
            and admission.get("producerKind") == "PINKHA_SHIRA_V3"
            and admission.get("buildConfiguration") == "Debug-Anytype", "current V3 functional admission required")
    require(admission.get("appLanguage") in {"en", "he"} and admission.get("appearance") in {"light", "dark"}
            and admission.get("deviceFamily") in {"iphone", "ipad"}, "explicit current UI configuration required")
    methods = admission.get("methods")
    require(isinstance(methods, list) and methods and len(methods) == len(set(methods))
            and set(methods) <= set(EDITOR_METHODS), "exact original editor methods required")
    source = Path(admission["sourceRoot"])
    ui_source = source  # UI-only commit is read from Git; the compiled App checkout stays frozen.
    commit, ui_commit = admission["sourceCommit"], admission["uiSourceCommit"]
    require(raw(Path(__file__).resolve()) == git(source, "show",
            ui_commit + ":Tools/PinkhaV3UIAcceptance/current_ui.py"),
            "current controller is not the admitted UI commit's original bytes")
    require(root.is_absolute() and root.parent.resolve() == root.parent and not root.exists(), "fresh private execution root required")
    root.mkdir(mode=0o700)
    evidence = root / "evidence"
    write_bytes(evidence / "admission.json", admission_raw)
    shared, helpers, hooks, startup, ui_generator = original_apis(source, commit, root / "originals")
    toolchain = validate_toolchain(admission["toolchain"])
    commands = current_commands(shared.Commands, root / "commands", source, admission["resourceLimits"],
                                toolchain["developerDirectory"])
    result = {"status": "FAIL", "sourceCommit": commit, "uiSourceCommit": ui_commit,
              "appBuilds": 0, "uiBuilds": 0, "releaseAccepted": False, "fullMatrixAccepted": False,
              "physicalDevice": "NOT_RUN", "historicalIntakeModified": False}
    consumer, built = None, {}
    previous_signals = {s: signal.getsignal(s) for s in (signal.SIGTERM, signal.SIGINT)}
    def interrupted(number, _frame):
        raise KeyboardInterrupt("owned controller interrupted: " + str(number))
    for number in previous_signals:
        signal.signal(number, interrupted)
    try:
        # Reject an unsuccessful producer before inspecting or cloning any Products.
        for kind, head in (("app", commit), ("ui", ui_commit)):
            row = admission["builds"][kind]
            validate_terminal_build(decode(pinned(row["process"])), decode(pinned(row["result"])),
                                    commit=head, kind=kind)
        result["actualToolchain"] = observe_toolchain(commands, toolchain)
        result["pairing"] = validate_ui_pairing(source, commit, ui_source, ui_commit)
        result["dependencies"] = validate_dependency_files(admission, source, helpers)
        result["dependencyProducerBinding"] = bind_dependency_producer(
            result["dependencies"], decode(pinned(admission["builds"]["app"]["result"])))
        for kind, src, head in (("app", source, commit), ("ui", ui_source, ui_commit)):
            built[kind] = admit_build(admission["builds"][kind], kind=kind, source=src, commit=head,
                                     shared=shared, commands=commands, root=root)
        result["uiCopy"] = validate_ui_copy(admission["builds"]["ui"], ui_source, commit, ui_commit,
            root / "ui-source-replay", ui_generator, shared.inventory)
        require(Path(result["uiCopy"]["generatedProject"]) ==
                Path(validate_terminal_build(decode(pinned(admission["builds"]["ui"]["process"])),
                     decode(pinned(admission["builds"]["ui"]["result"])), commit=ui_commit, kind="ui")["project"]),
                "UI build did not use the verified generated copy")
        app = built["app"]["products"] / "Debug-Anytype-iphonesimulator/Anytype.app"
        runner = built["ui"]["products"] / "Debug-Anytype-iphonesimulator/PinkhaStage1AcceptanceUITests-Runner.app"
        require(plistlib.loads(raw(app / "Info.plist"))["CFBundleIdentifier"] == BUNDLE
                and plistlib.loads(raw(runner / "Info.plist"))["CFBundleIdentifier"] ==
                    "com.gloiiire.PinkhaStage1AcceptanceUITests.xctrunner", "actual App/runner bundle differs")
        for kind, selector in (("app", NATIVE + "/" + PREPARATION + "()"),
                               ("ui", UI + "/PinkhaStage1AcceptanceUITests/" + methods[0])):
            _, descriptor_proof = shared.bind_descriptor(built[kind], app, selector, {})
            write(evidence / (kind + "-original-descriptor-preflight.json"), descriptor_proof)
        for kind, bundle in (("app", app), ("ui", runner)):
            commands.run(["/usr/bin/codesign", "--verify", "--deep", "--strict", str(bundle)],
                         "verify-" + kind + "-signature", 120)
        result["installedSDKCheck"] = check_original_sdk(commands, source)
        log, _ = commands.run(["xcrun", "simctl", "list", "--json"], "actual-simulator-inventory", 60)
        inventory = decode(raw(log))
        runtimes = [r for r in inventory["runtimes"] if r.get("identifier") == RUNTIME]
        devices = [d for d in inventory["devicetypes"] if d.get("identifier") == admission["deviceType"]]
        require(len(runtimes) == len(devices) == 1 and runtimes[0].get("isAvailable") is True
                and runtimes[0].get("version") == OS_VERSION and runtimes[0].get("buildversion") == OS_BUILD,
                "exact original iOS27.0/24A434 runtime required")
        family = "iphone" if devices[0]["name"].startswith("iPhone") else "ipad" if devices[0]["name"].startswith("iPad") else None
        require(family == admission["deviceFamily"], "actual device family differs")
        supported = {d["identifier"] if isinstance(d, dict) else d for d in runtimes[0].get("supportedDeviceTypes", [])}
        require(not supported or admission["deviceType"] in supported, "actual device is unsupported by runtime")
        result["actualConfiguration"] = {"runtime": runtimes[0], "device": devices[0]}
        if admission_only:
            result["status"] = "PASS_CURRENT_SOURCE_PRODUCTS_NOT_ACCEPTANCE"
            return result
        binding = {"sourceSHA": commit, "runID": str(time.time_ns() // 1000),
                   "runAttempt": "1", "nonce": uuid.uuid4().hex}
        result["binding"] = binding
        result["bindingIdentityKind"] = "unique local receipt identity, not a GitHub Actions run ID"
        consumer = hooks["OriginalConsumerHooks"]()
        consumer.root, consumer.source, consumer.admission = root, source, admission
        consumer.commands, consumer.built, consumer.app = commands, built, app
        consumer.binding, consumer.helpers = binding, helpers
        consumer.carriers = helpers["run_ui27"].code_carriers(app)
        consumer.devices, consumer.invoked_devices, consumer.current = [], set(), None
        directory = evidence / "lanes/editor"
        directory.mkdir(parents=True, mode=0o700)
        udid, language = consumer.create("editor", directory, editor=True)
        commands.run(["xcrun", "simctl", "install", udid, str(runner)], "editor-install-ui-runner", 120)
        # Existing original preparation, original method and original empty env.
        preparation, preparation_path = consumer.stage(directory, "preparation", udid, [PREPARATION + "()"], {})
        fixture_raw, _ = consumer.read_private(udid, Path("Library/Application Support") / FIXTURE,
                                              directory / "private", "editor-fixture", 65536)
        fixture = decode(fixture_raw)
        environment = helpers["run_wave15_acceptance"].fixture_environment(
            "editor", fixture, admission["appLanguage"], language["device_language"])
        environment.update(PINKHA_UI27_APP_LANGUAGE=admission["appLanguage"],
                           PINKHA_UI27_SELECTION_SCOPE="WAVE15_ACCEPTANCE")
        environment = startup.startup_environment(
            lane="editor", fixture_raw=fixture_raw, ui_environment=environment,
            preparation_raw=raw(preparation_path / "result.json"),
            invocation_raw=raw(preparation_path / "invocation.json"),
            admission_raw=admission_raw, owned_simulator_raw=raw(directory / "owned-simulator.json"),
            binding=binding, udid=udid, token=uuid.uuid4().hex,
            code_carriers_sha256=consumer.carriers["sha256"],
        )
        write(directory / "startup-controller-binding.json", decode(environment["PINKHA_UI27_STARTUP_BINDING_JSON"]))
        ui_result, _ = consumer.stage(directory, "ui", udid,
            ["PinkhaStage1AcceptanceUITests/" + name for name in methods], environment, target=UI)
        result.update(status="PASS_SELECTED_CURRENT_V3_FUNCTIONAL_METHODS",
                      preparation=preparation, ui=ui_result, fixtureSHA256=sha(fixture_raw))
        return result
    except BaseException as exc:
        result["firstFailure"] = shared.error(exc)
        raise
    finally:
        errors = []
        if consumer:
            for udid in consumer.devices:
                try:
                    result["retainedPrivateWitnesses"] = consumer.preserve(udid, evidence / "lanes/editor", "editor")
                except BaseException as exc:
                    errors.append({"phase": "preserve", **shared.error(exc)})
                try:
                    commands.run(["xcrun", "simctl", "shutdown", udid], "editor-final-shutdown", 60, capacity=False)
                except BaseException as exc:
                    errors.append({"phase": "owned-shutdown", **shared.error(exc)})
        for group in commands.groups:
            if group not in commands.absent_groups and commands.present(group):
                commands.stop(group)
        result["ownedGroups"] = hooks["observe_owned_groups"](commands)
        for kind, value in built.items():
            try:
                shared.product_integrity(value)
            except BaseException as exc:
                errors.append({"phase": kind + "-products", **shared.error(exc)})
        if errors or result["ownedGroups"]["status"] != "PASS":
            result["status"] = "FAIL"
        result["cleanupErrors"] = errors
        result["finishedAt"] = time.time()
        write(evidence / "RESULT.json", result)
        for number, previous in previous_signals.items():
            signal.signal(number, previous)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--admission", type=Path, required=True)
    parser.add_argument("--admission-sha256", required=True)
    parser.add_argument("--root", type=Path, required=True)
    parser.add_argument("--admission-only", action="store_true")
    args = parser.parse_args()
    value = raw(args.admission)
    require(sha(value) == args.admission_sha256, "current admission bytes changed")
    result = execute(decode(value), value, args.root, args.admission_only)
    print(json.dumps({key: result[key] for key in ("status", "sourceCommit", "uiSourceCommit",
                                                   "releaseAccepted", "fullMatrixAccepted")}))
    return 0 if result["status"].startswith("PASS_") else 1


if __name__ == "__main__":
    sys.exit(main())
