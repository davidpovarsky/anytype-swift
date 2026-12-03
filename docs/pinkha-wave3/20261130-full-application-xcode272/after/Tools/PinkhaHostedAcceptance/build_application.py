#!/usr/bin/env python3
"""Build the current complete simulator app and UI runner on an owned hosted runner.

This fresh-workspace route reuses already-qualified native products. It does not
confer runtime, physical-device, Distribution, Archive, or TestFlight acceptance.
"""
from __future__ import annotations

import argparse
import ast
import base64
import hashlib
import importlib.util
import json
import os
from pathlib import Path, PurePosixPath
import plistlib
import pwd
import re
import shlex
import shutil
import signal
import stat
import subprocess
import sys
import time
import traceback
import urllib.parse
import urllib.request
import xml.etree.ElementTree as ET
import zipfile

sys.dont_write_bytecode = True

GIB = 1024 ** 3
FLOOR = 2 * GIB
RESERVE = 512 * 1024 ** 2
COLD_ALLOWANCE = 30 * GIB
JOBS = 2
OVERALL_SECONDS = 20400
TERMINAL_EVIDENCE_SECONDS = 300
MANIFEST_SHA = "49d16088d17372efa88a26c6415013e65fdc6dd8932331bf42c606fa81d73b35"
CURRENT_MANIFEST_PATH = "Tools/AnyEngineValidation/w3_current_heart_native_hosted_20261129/inputs/current-manifest.json"
CURRENT_MODES_PATH = "Tools/AnyEngineValidation/w3_current_heart_native_hosted_20261129/inputs/current-modes.json"
CURRENT_MODES_SHA = "3fd4ab804dbeaf0538deaa23a3bbe97b773edbca7d872461626628ea5e135239"
CURRENT_INPUT_HELPER_SHA = "9c18eeb54afc0c24023c803ac2f4269560685dedc7798d66f0c212e7ec3d28fc"
CURRENT_MEMBERSHIP_PATH = "Tools/PinkhaHostedAcceptance/current-source-membership.json"
CURRENT_MEMBERSHIP_SHA = "ffd88b515e649ae6b35a9749bf33ec182cd9898fed4324934a1b322fe1581d0f"
APPLICATION_TOOLCHAIN = {'developerDir': '/Applications/Xcode_27.2.app/Contents/Developer', 'xcodeVersion': 'Xcode 27.2\nBuild version 27B52', 'swiftVersion': 'swift-driver version: 1.168.6 Apple Swift version 6.4.2 (swiftlang-6.4.2.1.9 clang-2100.4.1.1)\nTarget: arm64-apple-macosx27.0.0\n', 'swiftCompilerVersion': 'swift-driver version: 1.168.6 Apple Swift version 6.4.2 (swiftlang-6.4.2.1.9 clang-2100.4.1.1)\nTarget: arm64-apple-macosx27.0.0\n', 'sdkSelector': 'iphonesimulator'}
SDK_IMPORTER_SHA = "61de77144b53886136569d916395f61a9fa6a5c9facb5e780f24c97e8c36ff25"
SDK_SOURCE_SHA = "f15ee2c5f36f23ebf310261e7df8a6f45ba8ef4cbd689ee0b131d696ae34a9b0"
RUNTIME_HELPER_SHA = "780bf72cf3c3671351261e25f8f7325f1853aea60e4d1e714e86bf925579aa48"
BRIDGE_SHA = "a10c42ed1ad21521b47ef45a4d1773fb1f62e0e1863918b2b92a616eae94d90e"
SDK_PIN = "2aeabcff4035ae1c2b2171a884e977faea7005c5"
SDK_MARKER_SHA = "e37fdae17371773f0238f4e4bcd6975ad49b9e8410c5c265a07674cd2dc9bb90"
LOCK_SHA = "01be58812e6f2c0bd6c8da464f8242a2d986d39db51cf85f8febe721ef83a11f"
MAIN56_LOCK_PATH = "Anytype.xcodeproj/project.xcworkspace/xcshareddata/swiftpm/Package.resolved"
MAIN56_INPUT_PATH = "Tools/PinkhaHostedAcceptance/current-main56-inputs.json"
MAIN56_INPUT_SHA = "f40a85ca81aff02fb0f1dc14a1d1e1ab07c6e30a1e42c2f8d507c15c255d316a"
MAIN56_INPUTS = None
RESOLVED_LOCK_SHA = None
UI_GENERATOR_SHA = "7bf69636b42875aa7dd0fa39c11393e02e6760ef502cf68ef47b740f3bd066c0"
ORIGINAL_APP_CALLER_SHA = "617b163951a9692909bef38a4991ded8c53e8c21ad9278a9564222fce1a57a68"
FLAGS = "$(inherited) -D DEBUG -D PINKHA_DUAL_ENGINE_RUNTIME -D PINKHA_NATIVE_DERIVED -D PINKHA_NATIVE_T5_LOOKUP_V1 -D PINKHA_NATIVE_T2_AUTHORIZED_READ_V1 -D PINKHA_NATIVE_SEMANTIC_ANCHOR_PAGE154_V1"
REQUIRED_TESTS = {
    "AnyTypeTests/Pinkha/TextBlockFocusLifecycleTests.swift": "2b1d3dbe3ad8c1e6e262eeea15a99e0c292dd693118f926c893f7bf9dfc8ac0b",
    "AnyTypeTests/Pinkha/TextViewLinkGestureArbitrationTests.swift": "75a75277870bedb564a5015e1c1f33b17369f179db1802620016b63c563dd1fd",
    "PinkhaStage1Acceptance/Tests/SemanticAnchorPage154MountedUITests.swift": "8834541f5a47da80b460ecb96b20c930813b743d94f285fc1efba8a93f65ee4d",
}
SOURCE = ROOT = EVIDENCE = APP_DERIVED = None
ENV = None
EXPECTED = None
INITIAL_FREE = None
DEADLINE = None
COMMANDS = []
APPLICATION = None
APPLICATION_HELPER_PATH = "Tools/PinkhaHostedAcceptance/application_inputs.py"
APPLICATION_HELPER_SHA = "f005662be106c377b2c28df25854b45469fb52226b04b4ea9339d905c315cf74"


def load_application_inputs(request):
    path = SOURCE / APPLICATION_HELPER_PATH
    raw = read_regular(path)
    require(hashlib.sha256(raw).hexdigest() == APPLICATION_HELPER_SHA,
            "Exact original Application input reader required")
    namespace = {"__name__": "pinkha_application_inputs", "__file__": str(path)}
    exec(compile(raw, str(path), "exec"), namespace)
    return namespace["ApplicationInputs"](globals(), request)



def require(condition, reason):
    if not condition:
        raise RuntimeError(reason)


def remaining(stage, *, limit=None):
    deadline = DEADLINE if limit is None else limit
    require(isinstance(deadline, (int, float)), "Overall deadline has not been bound")
    value = deadline - time.monotonic()
    require(value > 0, "Overall deadline exhausted during " + stage)
    return value


def sha(path, *, deadline=None):
    remaining("hash-open:" + str(path), limit=deadline)
    h = hashlib.sha256()
    with Path(path).open("rb") as f:
        while True:
            remaining("hash-read:" + str(path), limit=deadline)
            block = f.read(1024 * 1024)
            if not block:
                break
            h.update(block)
    remaining("hash-complete:" + str(path), limit=deadline)
    return h.hexdigest()


def write(path, value):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    body = (json.dumps(value, indent=2, sort_keys=True) + "\n").encode()
    with path.open("xb") as f:
        f.write(body)
        f.flush()
        os.fsync(f.fileno())
    return {"path": str(path), "bytes": len(body), "sha256": hashlib.sha256(body).hexdigest()}


def group_absent(pgid):
    try:
        os.killpg(pgid, 0)
        return False
    except ProcessLookupError:
        return True


def terminate_owned(process, signals):
    # Signal only this phase's fresh process group. A naturally absent group
    # is recorded; no other host process is selected or terminated.
    for number, duration in ((signal.SIGTERM, 5), (signal.SIGKILL, 5)):
        if group_absent(process.pid):
            break
        try:
            os.killpg(process.pid, number)
            signals.append({"signal": int(number), "time": time.time()})
        except ProcessLookupError:
            break
        deadline = time.monotonic() + duration
        while time.monotonic() < deadline:
            process.poll()
            if group_absent(process.pid):
                break
            time.sleep(0.1)


def run(name, argv, timeout=60, allowance=64 * 1024 ** 2):
    require(re.fullmatch(r"[a-z0-9-]+", name) is not None, "Invalid owned phase name")
    admitted_remaining = remaining("command-admission:" + name)
    phase = EVIDENCE / "commands" / name
    phase.mkdir(parents=True, exist_ok=False)
    available = shutil.disk_usage(ROOT).free
    require(available >= FLOOR + RESERVE + allowance, "Insufficient measured capacity for " + name)
    log = phase / "original.log"
    start = time.time()
    monotonic_start = time.monotonic()
    minimum = available
    stop = None
    sent = []
    cleanup = []
    pending = None
    command = {
        "name": name, "argv": list(argv), "cwd": str(SOURCE),
        "sourceCommit": EXPECTED, "pid": None, "pgid": None,
        "startedAt": start, "timeoutSeconds": timeout,
        "overallRemainingSecondsAtAdmission": admitted_remaining,
        "admissionFreeBytes": available, "phaseAllowanceBytes": allowance,
        "environment": {k: ENV[k] for k in (
            "DEVELOPER_DIR", "PINKHA_ANY_NATIVE_ARTIFACT",
            "PINKHA_NATIVE_T2_AUTHORIZED_READ_V1")},
    }
    f = log.open("xb")
    try:
        remaining("command-launch:" + name)
        process = subprocess.Popen(
            argv, cwd=SOURCE, env=ENV, stdout=f, stderr=subprocess.STDOUT,
            start_new_session=True,
        )
    except BaseException:
        f.close()
        raise
    try:
        command.update(pid=process.pid, pgid=process.pid)
        # Every operation after a successful Popen is now protected.
        write(phase / "command.json", command)
        while process.poll() is None:
            free = shutil.disk_usage(ROOT).free
            minimum = min(minimum, free)
            now = time.monotonic()
            if free < FLOOR:
                stop = "RESOURCE_DISK_FLOOR"
            elif INITIAL_FREE - free > COLD_ALLOWANCE:
                stop = "COLD_WORKSPACE_ALLOWANCE_EXCEEDED"
            elif now - monotonic_start > timeout:
                stop = "TIMEOUT"
            elif now >= DEADLINE:
                stop = "OVERALL_DEADLINE"
            if stop:
                terminate_owned(process, sent)
                break
            with (phase / "samples.jsonl").open("a") as sample:
                sample.write(json.dumps({
                    "time": time.time(), "elapsedSeconds": now - monotonic_start,
                    "freeBytes": free, "minimumFreeBytes": minimum,
                }, sort_keys=True) + "\n")
            time.sleep(min(2, max(0.001, DEADLINE - time.monotonic())))
    except BaseException as error:
        stop = stop or "CONTROLLER_INTERRUPTION"
        pending = error
        try:
            terminate_owned(process, sent)
        except BaseException as cleanup_error:
            cleanup.append({"phase": "owned-interruption-close", "error": str(cleanup_error)})
    finally:
        try:
            code = process.wait(timeout=1)
        except BaseException as error:
            try:
                terminate_owned(process, sent)
            except BaseException as cleanup_error:
                cleanup.append({"phase": "owned-final-terminate", "error": str(cleanup_error)})
            try:
                code = process.wait(timeout=1)
            except BaseException as final_error:
                code = None
                cleanup.append({"phase": "owned-final-wait", "error": str(final_error)})
            cleanup.append({"phase": "initial-final-wait", "error": str(error)})
        absent = False
        try:
            absent = group_absent(process.pid)
            if not absent:
                stop = stop or "OWNED_DESCENDANTS_SURVIVED"
                terminate_owned(process, sent)
                absent = group_absent(process.pid)
        except BaseException as error:
            cleanup.append({"phase": "owned-group-closure", "error": str(error)})
        try:
            f.flush()
        except BaseException as error:
            cleanup.append({"phase": "original-log-flush", "error": str(error)})
        try:
            f.close()
        except BaseException as error:
            cleanup.append({"phase": "original-log-close", "error": str(error)})
        try:
            free_after = shutil.disk_usage(ROOT).free
        except BaseException as error:
            free_after = None
            cleanup.append({"phase": "terminal-resource-observation", "error": str(error)})
        if stop is None and time.monotonic() >= DEADLINE:
            stop = "OVERALL_DEADLINE"
        result = dict(command, exitCode=code, finishedAt=time.time(),
                      elapsedSeconds=time.monotonic() - monotonic_start,
                      minimumFreeBytes=minimum, freeBytesAfter=free_after,
                      stopReason=stop, termination=sent, cleanupErrors=cleanup,
                      ownedGroupAbsent=absent,
                      controllerError=None if pending is None else {
                          "type": type(pending).__name__, "message": str(pending)},
                      status="PASS_EXIT_0" if code == 0 and stop is None and absent and not cleanup and pending is None else "FAIL")
        # Terminal evidence has a finite budget inside the workflow's
        # 1200-second post-controller cleanup and upload interval.
        terminal_deadline = min(time.monotonic() + TERMINAL_EVIDENCE_SECONDS,
                                DEADLINE + TERMINAL_EVIDENCE_SECONDS)
        try:
            write(phase / "process-exit.json", result)
        except BaseException as error:
            cleanup.append({"phase": "process-exit-receipt", "error": str(error)})
    try:
        result["logBytes"] = log.stat().st_size
        result["logSHA256"] = sha(log, deadline=terminal_deadline)
        if (phase / "process-exit.json").is_file():
            result["processExitReceiptSHA256"] = sha(phase / "process-exit.json", deadline=terminal_deadline)
    except BaseException as error:
        cleanup.append({"phase": "original-terminal-identity", "error": str(error)})
    if cleanup:
        result["status"] = "FAIL"
    try:
        write(phase / "result.json", result)
    except BaseException as error:
        cleanup.append({"phase": "terminal-result-receipt", "error": str(error)})
        result["status"] = "FAIL"
        print(json.dumps({"ownedCommandTerminal": result}, sort_keys=True), flush=True)
    COMMANDS.append(result)
    if pending is not None:
        raise pending
    require(result["status"] == "PASS_EXIT_0", name + " failed; original evidence retained")
    return log


def text_command(name, argv, timeout=60):
    log = run(name, argv, timeout)
    require(log.stat().st_size <= 16 * 1024 ** 2, "Unexpected command output size")
    remaining("command-output:" + name)
    result = log.read_text()
    remaining("command-output-complete:" + name)
    return result


def git(stage, *arguments):
    return text_command(stage, [
        "git", "-c", "core.fsmonitor=false", "-c", "core.trustctime=true",
        "--no-replace-objects", "-C", str(SOURCE), *arguments,
    ])


def source_state(stage, *, resolved_lock=None):
    head = git(stage + "-head", "rev-parse", "HEAD").strip()
    tree = git(stage + "-tree", "rev-parse", "HEAD^{tree}").strip()
    status = git(stage + "-status", "status", "--porcelain")
    expected_status = "" if resolved_lock is None else " M " + MAIN56_LOCK_PATH + "\n"
    require(head == EXPECTED and status == expected_status,
            "Checkout identity or tracked/untracked source differs outside the explicit resolved lock")
    if resolved_lock is not None:
        require(re.fullmatch(r"[0-9a-f]{64}", resolved_lock)
                and sha(SOURCE / MAIN56_LOCK_PATH) == resolved_lock,
                "Actual generated lock changed after its genuine resolver closure")
    names = git(stage + "-files", "ls-files", "-z").split("\0")
    suffixes = {".swift", ".m", ".mm", ".h", ".c", ".cpp", ".pbxproj",
                ".xcconfig", ".xcscheme", ".xctestplan", ".plist", ".entitlements"}
    rows = {}
    for name in names:
        if not name:
            continue
        p = SOURCE / name
        if p.suffix in suffixes or name.endswith("Package.resolved"):
            require(p.is_file() and not p.is_symlink(), "Unexpected source member " + name)
            rows[name] = {"bytes": p.stat().st_size, "sha256": sha(p)}
    result = {"commit": head, "tree": tree, "status": status, "files": rows}
    write(EVIDENCE / ("source-" + stage + ".json"), result)
    return result


def verify_source_contract():
    checks = {
        CURRENT_MANIFEST_PATH: MANIFEST_SHA,
        CURRENT_MODES_PATH: CURRENT_MODES_SHA,
        CURRENT_MEMBERSHIP_PATH: CURRENT_MEMBERSHIP_SHA,
        APPLICATION_HELPER_PATH: APPLICATION_HELPER_SHA,
        "Tools/PinkhaHostedAcceptance/current_inputs.py": "db63f0e3aa0baab5ed0f2c0fc58aad1b0824e31814861bfcf98eec47c868634d",
        "Tools/PinkhaHostedAcceptance/application_current_inputs.py": CURRENT_INPUT_HELPER_SHA,
        "Tools/Hanlin/prepare_sdk.py": SDK_IMPORTER_SHA,
        "Tools/Hanlin/source.json": SDK_SOURCE_SHA,
        "Tools/PinkhaDualEngineRuntime/runtime_identity.py": RUNTIME_HELPER_SHA,
        "Modules/ProtobufMessages/Sources/PinkhaAnyEmbeddedBridge.swift": BRIDGE_SHA,
        "Tools/PinkhaDualEngineRuntime/build_main_permission.py": ORIGINAL_APP_CALLER_SHA,
        "Tools/PinkhaNativeDerived/rerun_original_ui.py": UI_GENERATOR_SHA,
        "Anytype.xcodeproj/project.xcworkspace/xcshareddata/swiftpm/Package.resolved": LOCK_SHA,
        **REQUIRED_TESTS,
    }
    for relative, expected in checks.items():
        require(sha(SOURCE / relative) == expected, "Frozen source differs: " + relative)
    manifest = json.loads((SOURCE / CURRENT_MANIFEST_PATH).read_bytes())
    modes = json.loads((SOURCE / CURRENT_MODES_PATH).read_bytes())
    require(len(manifest["files"]) == 5133 and set(modes) == set(manifest["files"]),
            "Complete current native source and mode profile required")
    historical_sdk = json.loads((SOURCE / "Tools/Hanlin/source.json").read_bytes())
    sdk = historical_sdk
    require(sdk["repository"] == "https://github.com/davidpovarsky/hanlin-ai.git"
            and sdk["revision"] == SDK_PIN
            and sdk["packages"] == ["Packages/HanlinAgentSDK", "Packages/HanlinPlatform", "Packages/HanlinPresentationSDK", "Packages/HanlinMiniAppsBridge"]
            and sdk["swiftAISDKRevision"] == "abf0921c6e89e6521cc2b510ff11016b45a0ef08",
            "Canonical Hanlin source contract differs")
    lock = json.loads((SOURCE / "Anytype.xcodeproj/project.xcworkspace/xcshareddata/swiftpm/Package.resolved").read_bytes())
    require(len(lock["pins"]) == 56, "Main56 dependency count differs")
    write(EVIDENCE / "source-contract.json", {
        "checks": checks, "nativeSourceFiles": 5133, "currentManifestPath": CURRENT_MANIFEST_PATH, "historicalPackagesSource": sdk,
        "applicationSource": APPLICATION.contract,
        "pins": lock["pins"], "testsExecuted": 0,
    })
    return APPLICATION.verify_source()


def download_artifact(role, row, origin):
    require(set(row) == {"url", "bytes", "sha256"}, "Closed artifact binding required")
    require(type(row["bytes"]) is int and 0 < row["bytes"] <= 512 * 1024 ** 2, "Artifact length bound")
    require(re.fullmatch(r"[0-9a-f]{64}", row["sha256"]) is not None, "Artifact digest required")
    require(role in ("nativeProducts", "nativeEvidence", "swiftEvidence", "swiftOwner"),
            "Fixed current input artifact role required")
    require(isinstance(origin, dict) and origin.get("repository") == "davidpovarsky/anytype-swift"
            and type(origin.get("artifactId")) is int and origin["artifactId"] > 0
            and row["bytes"] == origin["artifactBytes"] and row["sha256"] == origin["artifactSHA256"],
            "Whole actual original artifact metadata must bind the request")
    expected_url = ("https://api.github.com/repos/davidpovarsky/anytype-swift/actions/artifacts/"
                    + str(origin["artifactId"]) + "/zip")
    require(row["url"] == expected_url, "Only the exact same-repository original artifact is permitted")
    token = os.environ.get("GH_TOKEN") or os.environ.get("GITHUB_TOKEN")
    require(isinstance(token, str) and token and "\n" not in token and "\r" not in token,
            "Existing Actions read credential required for actual original artifacts")
    def safe_redirect(url):
        value = urllib.parse.urlparse(url)
        host = value.hostname or ""
        return (value.scheme == "https" and not value.username and not value.password
                and value.port in (None, 443) and not value.fragment
                and (host == "github.com" or host.endswith(".githubusercontent.com")
                     or host.endswith(".blob.core.windows.net") or host.endswith(".actions.githubusercontent.com")))
    class ArtifactRedirect(urllib.request.HTTPRedirectHandler):
        def redirect_request(self, request, response, code, message, headers, newurl):
            require(safe_redirect(newurl), "Unexpected original artifact redirect")
            redirected = super().redirect_request(request, response, code, message, headers, newurl)
            require(redirected is not None, "Artifact redirect was not a read request")
            redirected.remove_header("Authorization")
            return redirected
    target = EVIDENCE / "input-artifacts" / (role + ".download")
    target.parent.mkdir(parents=True, exist_ok=True)
    physical(target)
    deadline = min(time.monotonic() + 900, DEADLINE)
    remaining("artifact-download:" + role, limit=deadline)
    count = 0
    digest = hashlib.sha256()
    request = urllib.request.Request(row["url"], headers={
        "User-Agent": "Pinkha-Current-Native-CI",
        "Authorization": "Bearer " + token, "Accept": "application/vnd.github+json",
        "X-GitHub-Api-Version": "2022-11-28"})
    opener = urllib.request.build_opener(ArtifactRedirect())
    with opener.open(request, timeout=min(30, remaining("artifact-open:" + role, limit=deadline))) as response:
        require(response.status == 200 and (response.geturl() == expected_url or safe_redirect(response.geturl())),
                "Unexpected final original artifact response")
        fd = os.open(target, os.O_WRONLY | os.O_CREAT | os.O_EXCL | os.O_NOFOLLOW, 0o600)
        with os.fdopen(fd, "wb") as stream:
            while True:
                require(time.monotonic() < deadline, "Artifact download deadline")
                require(shutil.disk_usage(ROOT).free >= FLOOR, "Artifact download emergency floor")
                block = response.read(1024 * 1024)
                if not block:
                    break
                count += len(block)
                require(count <= row["bytes"], "Artifact exceeds frozen length")
                digest.update(block)
                require(stream.write(block) == len(block), "Complete artifact original write required")
            stream.flush()
            os.fsync(stream.fileno())
    require(count == row["bytes"] and digest.hexdigest() == row["sha256"], "Downloaded artifact identity differs")
    write(EVIDENCE / (role + "-download.json"), dict(row, localPath=str(target),
          origin=origin, wholeBytesVerified=True, credentialRetained=False))
    return target



def original_bytes(row):
    require(set(row) == {"bytes", "sha256", "base64"}, "Closed original-byte record required")
    require(type(row["bytes"]) is int and 0 <= row["bytes"] <= 4 * 1024 ** 2, "Original size limit")
    data = base64.b64decode(row["base64"], validate=True)
    require(len(data) == row["bytes"] and hashlib.sha256(data).hexdigest() == row["sha256"],
            "Original evidence body differs")
    return data


def load_current_input_reader():
    helper = SOURCE / "Tools/PinkhaHostedAcceptance/application_current_inputs.py"
    require(sha(helper) == CURRENT_INPUT_HELPER_SHA, "Exact current original-input reader required")
    spec = importlib.util.spec_from_file_location("hosted_current_original_inputs", helper)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def verify_current_module_trees(expected, module_roots):
    require(isinstance(expected, dict) and set(expected) == set(module_roots)
            and len(expected) == 29 and all(isinstance(value, str)
                and re.fullmatch(r"[0-9a-f]{40}", value) is not None for value in expected.values()),
            "Complete reviewed current 29-module tree binding required")
    raw = git("current-module-trees", "ls-tree", "-r", "-d", "-z", EXPECTED, "--", *sorted(expected))
    actual = {}
    for record in raw.split("\0"):
        if not record:
            continue
        header, path = record.split("\t", 1)
        mode, kind, tree = header.split()
        if path in expected:
            require(path not in actual and mode == "040000" and kind == "tree",
                    "One original current module tree required")
            actual[path] = tree
    require(actual == expected, "Whole current module trees differ from the reviewed source binding")
    return write(EVIDENCE / "current-module-trees.json", {
        "schema": "pinkha-current-hosted-app-module-inputs-v1", "sourceCommit": EXPECTED,
        "moduleTrees": actual, "expectedModuleTrees": expected, "moduleCount": 29,
        "testsExecuted": 0, "runtimeAcceptance": False})


def load_native_provenance(path, products, origin, products_origin, reader):
    helper = SOURCE / "Tools/PinkhaDualEngineRuntime/runtime_identity.py"
    require(sha(helper) == RUNTIME_HELPER_SHA, "Original full runtime identity helper required")
    spec = importlib.util.spec_from_file_location("hosted_exact_runtime_identity", helper)
    runtime = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(runtime)
    framework, expected, identity, product_ref, admission = reader.admit_native(
        path, products, origin, products_origin, read_regular(SOURCE / CURRENT_MANIFEST_PATH), runtime)
    write(EVIDENCE / "native-original-identity.json", identity)
    return framework, expected, identity, product_ref, admission, runtime


def unpack_native(archive, expected):
    remaining("native-archive-open")
    destination = SOURCE / "Dependencies/Middleware/Lib.xcframework"
    require(not destination.exists() and not destination.is_symlink(), "Fresh hosted native destination required")
    allowed = {}
    total = 0
    with zipfile.ZipFile(archive) as bundle:
        for member in bundle.infolist():
            remaining("native-archive-inventory")
            relative = PurePosixPath(member.filename)
            require(not relative.is_absolute() and ".." not in relative.parts
                    and relative.parts and relative.parts[0] == "Lib.xcframework",
                    "Unsafe native archive member")
            require(member.filename not in allowed, "Duplicate native archive member")
            mode = member.external_attr >> 16
            require(not stat.S_ISLNK(mode) and (stat.S_IFMT(mode) in (0, stat.S_IFREG, stat.S_IFDIR)),
                    "Nonregular native archive member")
            allowed[member.filename] = member
            if not member.is_dir():
                path = "/".join(relative.parts[1:])
                require(path in expected and member.file_size == expected[path]["bytes"],
                        "Native archive member absent from actual inventory")
                total += member.file_size
        require(total == sum(v["bytes"] for v in expected.values()) and total <= 2 * GIB,
                "Native archive total differs or exceeds bound")
        require({"/".join(PurePosixPath(k).parts[1:]) for k, v in allowed.items() if not v.is_dir()} == set(expected),
                "Native archive inventory is incomplete")
        for name, member in allowed.items():
            remaining("native-archive-extract:" + name)
            target = destination.parent.joinpath(*PurePosixPath(name).parts)
            if member.is_dir():
                target.mkdir(parents=True, exist_ok=True)
                continue
            target.parent.mkdir(parents=True, exist_ok=True)
            with bundle.open(member) as source, target.open("xb") as output:
                while True:
                    remaining("native-archive-copy:" + name)
                    block = source.read(1024 * 1024)
                    if not block:
                        break
                    output.write(block)
            require(sha(target) == expected[str(target.relative_to(destination))]["sha256"],
                    "Extracted native member identity differs")
            os.chmod(target, 0o755 if member.external_attr >> 16 & 0o111 else 0o644)
    info = plistlib.loads((destination / "Info.plist").read_bytes())
    libraries = {r["LibraryIdentifier"]: r for r in info["AvailableLibraries"]}
    require(set(libraries) == {"ios-arm64", "ios-arm64-simulator"}, "Exactly two arm64 Apple slices required")
    for identifier, row in libraries.items():
        require(row["SupportedArchitectures"] == ["arm64"] and row["SupportedPlatform"] == "ios"
                and row["LibraryPath"] == "Lib.framework", "Apple framework platform/ABI differs")
        require(row.get("SupportedPlatformVariant") == ("simulator" if identifier.endswith("simulator") else None),
                "Apple framework platform variant differs")
    return destination


def physical(path, directory=False):
    p = Path(path)
    require(p.is_absolute() and str(p) == os.path.normpath(str(p)), "Canonical absolute path required")
    for q in [*list(p.parents)[::-1], p]:
        if not os.path.lexists(q):
            continue
        require(not q.is_symlink(), "Symbolic controller/input path refused: " + str(q))
    if directory:
        require(p.is_dir(), "Physical directory absent: " + str(p))
    return p


def read_regular(path, limit=4 * 1024 ** 2):
    remaining("dependency-read:" + str(path))
    p = physical(path)
    fd = os.open(p, os.O_RDONLY | os.O_NOFOLLOW)
    try:
        before = os.fstat(fd)
        require(stat.S_ISREG(before.st_mode) and before.st_size <= limit, "Bounded regular file required")
        with os.fdopen(fd, "rb", closefd=False) as stream:
            data = stream.read(limit + 1)
        after = os.fstat(fd)
        named = p.lstat()
        fields = ("st_dev", "st_ino", "st_size", "st_mtime_ns", "st_ctime_ns",
                  "st_mode", "st_uid", "st_gid", "st_nlink")
        require(len(data) == before.st_size
                and all(getattr(before, k) == getattr(after, k) == getattr(named, k) for k in fields),
                "Input changed while read")
        remaining("dependency-read-complete:" + str(path))
        return data
    finally:
        os.close(fd)


def file_ref(path):
    data = read_regular(path)
    return {"path": str(path), "bytes": len(data), "sha256": hashlib.sha256(data).hexdigest()}


def package_rows(raw):
    return APPLICATION.graph(raw)[1]


def retained_resolution_body(name, raw):
    require(re.fullmatch(r"[a-z0-9.-]+", name) is not None and isinstance(raw, bytes)
            and len(raw) <= 1024 ** 2, "Bounded whole resolver input/output required")
    target = EVIDENCE / "main56-originals" / name
    target.parent.mkdir(parents=True, exist_ok=True)
    physical(target)
    fd = os.open(target, os.O_WRONLY | os.O_CREAT | os.O_EXCL | os.O_NOFOLLOW, 0o600)
    with os.fdopen(fd, "wb") as stream:
        require(stream.write(raw) == len(raw), "Complete resolver original write required")
        stream.flush()
        os.fsync(stream.fileno())
    require(read_regular(target) == raw, "Whole resolver original readback differs")
    return file_ref(target)


def validate_application_graph(raw):
    return APPLICATION.graph(raw)


def stage_application_seed():
    return APPLICATION.stage_seed()


def finish_application_resolution(seed, original_source):
    return APPLICATION.finish_resolution(seed, original_source)


def checkout_proof(stage):
    return APPLICATION.checkouts(stage)


def verify_dependencies(stage, expected_native, identity):
    native = SOURCE / "Dependencies/Middleware/Lib.xcframework"
    actual = {}
    for path in sorted(native.rglob("*")):
        require(not path.is_symlink(), "Unexpected native symlink")
        if path.is_file():
            actual[str(path.relative_to(native))] = {"bytes": path.stat().st_size, "sha256": sha(path)}
    require(actual == expected_native, "Complete installed native framework changed")
    for kind, identifier in (("simulator", "ios-arm64-simulator"), ("device", "ios-arm64")):
        binary = native / identifier / "Lib.framework/Lib"
        require(sha(binary) == identity["slices"][kind]["binarySHA256"]
                and binary.stat().st_size == identity["slices"][kind]["binaryBytes"],
                "Installed native slice differs")
    application_check = APPLICATION.verify(stage)
    expected_lock = LOCK_SHA if stage == "before" else RESOLVED_LOCK_SHA
    require(expected_lock is not None and sha(SOURCE / MAIN56_LOCK_PATH) == expected_lock,
            "Original seed or genuine full Application resolution changed")
    dependency_proof = None if stage == "before" else checkout_proof(stage)
    write(EVIDENCE / ("dependencies-" + stage + ".json"), {
        "applicationCheckoutProof": dependency_proof, "applicationCheck": application_check,
        "nativeFiles": len(actual), "sdkMarkerSHA256": hashlib.sha256(APPLICATION.marker_raw).hexdigest(),
        "lockSHA256": expected_lock, "nativeIdentity": identity["identity"], "testsExecuted": 0,
    })


def exact_function(relative, name, expected_sha, namespace):
    path = SOURCE / relative
    require(sha(path) == expected_sha, "Original function owner changed")
    text = path.read_text()
    nodes = [n for n in ast.parse(text).body if isinstance(n, ast.FunctionDef) and n.name == name]
    require(len(nodes) == 1, "One exact original function required")
    function = ast.get_source_segment(text, nodes[0])
    exec(compile(function, str(path), "exec"), namespace)
    return namespace[name]


def product_inventory(base):
    remaining("product-inventory:" + str(base))
    rows = []
    for path in sorted(base.rglob("*")):
        remaining("product-member:" + str(path))
        relative = str(path.relative_to(base))
        meta = path.lstat()
        if path.is_symlink():
            target = os.readlink(path)
            require(not os.path.isabs(target)
                    and path.resolve().is_relative_to(base.resolve()), "Escaping product symlink")
            rows.append({"path": relative, "kind": "symlink", "target": target, "mode": stat.S_IMODE(meta.st_mode)})
        elif path.is_file():
            rows.append({"path": relative, "kind": "file", "mode": stat.S_IMODE(meta.st_mode),
                         "bytes": meta.st_size, "sha256": sha(path)})
        elif path.is_dir():
            rows.append({"path": relative, "kind": "directory", "mode": stat.S_IMODE(meta.st_mode)})
        else:
            raise RuntimeError("Unexpected product member " + relative)
    return rows


def retain_compiler_file(path, destination, allowed_root, state):
    """Retain one actual small input; the original path remains provenance."""
    remaining("compiler-retention:" + str(path), limit=state["deadline"])
    require(shutil.disk_usage(ROOT).free >= FLOOR, "Compiler retention emergency floor")
    path, allowed_root = Path(path), physical(allowed_root, directory=True)
    require(path.is_absolute() and path.is_relative_to(allowed_root) and path != allowed_root,
            "Compiler original is outside its exact permitted subtree")
    data = read_regular(path, 4 * 1024 ** 2)
    state["files"] += 1
    state["bytes"] += len(data)
    require(state["files"] <= 4096 and state["bytes"] <= 32 * 1024 ** 2,
            "Finite compiler-original retention bound exceeded")
    destination = Path(destination)
    require(destination.is_relative_to(EVIDENCE / "compiler-originals"),
            "Compiler retention destination escaped evidence")
    destination.parent.mkdir(parents=True, exist_ok=True)
    physical(destination.parent, directory=True)
    fd = os.open(destination, os.O_WRONLY | os.O_CREAT | os.O_EXCL | os.O_NOFOLLOW, 0o600)
    try:
        with os.fdopen(fd, "wb", closefd=False) as stream:
            require(stream.write(data) == len(data), "Incomplete compiler-original write")
            stream.flush()
            os.fsync(stream.fileno())
    finally:
        os.close(fd)
    retained = read_regular(destination, 4 * 1024 ** 2)
    require(retained == data, "Retained compiler-original bytes differ")
    original_mode = stat.S_IMODE(path.lstat().st_mode)
    remaining("compiler-retention-complete:" + str(path), limit=state["deadline"])
    return {"originalPath": str(path), "bytes": len(data),
            "sha256": hashlib.sha256(data).hexdigest(), "originalMode": original_mode,
            "retained": {"path": str(destination), "bytes": len(retained),
                         "sha256": hashlib.sha256(retained).hexdigest()}}, data


def retain_generated_ui_project(project, stage):
    """Copy the finite generated project before/after without rewriting it."""
    require(stage in ("before", "after"), "Fixed UI project retention role required")
    project = physical(project, directory=True)
    require(project == ROOT / "ui-source/PinkhaStage1Acceptance/PinkhaPrebuiltUI.xcodeproj",
            "Only the actual original-generator project is retained")
    state = {"deadline": min(DEADLINE, time.monotonic() + 120), "files": 0, "bytes": 0}
    rows, directories, pending, visits = [], [], [project], 0
    while pending:
        parent = pending.pop()
        physical(parent, directory=True)
        remaining("ui-project-directory", limit=state["deadline"])
        with os.scandir(parent) as stream:
            entries = sorted(stream, key=lambda item: item.name)
        visits += len(entries)
        require(visits <= 4096, "Generated project entry bound exceeded")
        for entry in entries:
            remaining("ui-project-entry", limit=state["deadline"])
            path = Path(entry.path)
            meta = entry.stat(follow_symlinks=False)
            relative = path.relative_to(project).as_posix()
            require(not stat.S_ISLNK(meta.st_mode), "Generated project symlink refused")
            if stat.S_ISDIR(meta.st_mode):
                directories.append({"path": relative, "mode": stat.S_IMODE(meta.st_mode)})
                pending.append(path)
            else:
                require(stat.S_ISREG(meta.st_mode), "Generated project nonregular input refused")
                row, _ = retain_compiler_file(path,
                    EVIDENCE / "compiler-originals" / ("ui-project-" + stage) / relative,
                    project, state)
                rows.append({"path": relative, **row})
    require(any(row["path"] == "project.pbxproj" for row in rows)
            and any(row["path"] == "xcshareddata/xcschemes/PinkhaPrebuiltUI.xcscheme" for row in rows),
            "Original generated project and scheme must both be present")
    result = {"schema": "pinkha-hosted-generated-ui-project-originals-v1",
              "status": "RETAINED_ORIGINAL_BYTES_NOT_RUNTIME_ACCEPTANCE",
              "sourceCommit": EXPECTED, "originalRoot": str(project), "stage": stage,
              "generatorSHA256": UI_GENERATOR_SHA, "files": sorted(rows, key=lambda row: row["path"]),
              "directories": sorted(directories, key=lambda row: row["path"]),
              "retainedBytes": state["bytes"], "testsExecuted": 0}
    return write(EVIDENCE / ("generated-ui-project-" + stage + ".json"), result), result


def retain_actual_compiler_inputs(label, derived, compiled_root, required_paths, source_snapshot):
    """Preserve whole target FileLists reached by actual original swiftc lines."""
    require(label in ("app", "ui"), "Fixed compiler retention role required")
    module = "AnytypeTests" if label == "app" else "PinkhaStage1AcceptanceUITests"
    derived, compiled_root = physical(derived, directory=True), physical(compiled_root, directory=True)
    require(derived == (APP_DERIVED if label == "app" else ROOT / "ui-derived")
            and compiled_root == (SOURCE if label == "app" else ROOT / "ui-source"),
            "Actual compiler/source subtree differs")
    require(required_paths and len(required_paths) == len(set(required_paths)),
            "Complete unique selected source paths required")
    required_sources = []
    for name in sorted(required_paths):
        relative = PurePosixPath(name)
        require(not relative.is_absolute() and relative.as_posix() == name
                and ".." not in relative.parts and name.endswith(".swift"),
                "Unsafe selected compiler source")
        original, actual = SOURCE / name, compiled_root / name
        original_data, actual_data = read_regular(original), read_regular(actual)
        pin = {"bytes": len(actual_data), "sha256": hashlib.sha256(actual_data).hexdigest()}
        require(original_data == actual_data and pin == source_snapshot["files"][name],
                "Actual selected compiler input differs from the immutable source snapshot")
        required_sources.append({"repositoryPath": name, "compiledPath": str(actual), **pin})
    state = {"deadline": min(DEADLINE, time.monotonic() + 120), "files": 0, "bytes": 0}
    log = EVIDENCE / "commands" / label / "original.log"
    physical(log)
    outcomes = [row for row in COMMANDS if row["name"] == label]
    require(len(outcomes) == 1 and outcomes[0]["status"] == "PASS_EXIT_0"
            and outcomes[0]["ownedGroupAbsent"] is True and not outcomes[0]["cleanupErrors"],
            "Actual successful closed target compiler command required")
    outcome = outcomes[0]
    require(0 < outcome["logBytes"] <= 512 * 1024 ** 2, "Original compiler log bound")
    fd = os.open(log, os.O_RDONLY | os.O_NOFOLLOW)
    lists, log_hash, log_bytes = {}, hashlib.sha256(), 0
    try:
        before_log = os.fstat(fd)
        require(stat.S_ISREG(before_log.st_mode) and before_log.st_size == outcome["logBytes"],
                "Actual compiler log identity differs")
        with os.fdopen(fd, "rb", closefd=False) as stream:
            line_number = 0
            while True:
                remaining("compiler-log-line", limit=state["deadline"])
                line = stream.readline(1024 * 1024 + 1)
                if not line:
                    break
                require(len(line) <= 1024 * 1024, "Compiler log line bound")
                line_number += 1
                log_bytes += len(line)
                require(log_bytes <= outcome["logBytes"], "Compiler log grew while inspected")
                log_hash.update(line)
                if b"swiftc" not in line or b"-module-name" not in line or module.encode() not in line:
                    continue
                tokens = shlex.split(line.decode("utf-8"))
                if not (any(Path(token).name == "swiftc" for token in tokens)
                        and any(tokens[index:index + 2] == ["-module-name", module]
                                for index in range(len(tokens) - 1))):
                    continue
                invocation = {"lineNumber": line_number,
                              "lineSHA256": hashlib.sha256(line.rstrip(b"\r\n")).hexdigest(),
                              "moduleName": module}
                for token in tokens:
                    if not (token.startswith("@") and token.endswith(".SwiftFileList")):
                        continue
                    original_path = token[1:]
                    path = Path(original_path)
                    require(path.is_absolute() and path.is_relative_to(derived / "Build/Intermediates.noindex")
                            and module + ".build" in path.parts,
                            "Actual target FileList escaped its compiled target subtree")
                    lists.setdefault(original_path, []).append(invocation)
                    require(len(lists) <= 128, "Compiler FileList count bound")
        after_log = os.fstat(fd)
        named_log = log.lstat()
        fields = ("st_dev", "st_ino", "st_size", "st_mtime_ns", "st_ctime_ns",
                  "st_mode", "st_uid", "st_gid", "st_nlink")
        require(all(getattr(before_log, key) == getattr(after_log, key) == getattr(named_log, key)
                    for key in fields)
                and log_bytes == outcome["logBytes"] and log_hash.hexdigest() == outcome["logSHA256"],
                "Original compiler log changed during retention")
    finally:
        os.close(fd)
    require(lists, "Actual original target swiftc FileList invocation absent")
    retained_lists = []
    for index, (name, invocations) in enumerate(sorted(lists.items())):
        record, data = retain_compiler_file(Path(name),
            EVIDENCE / "compiler-originals" / label / (str(index) + ".SwiftFileList"),
            derived / "Build/Intermediates.noindex", state)
        listed = []
        for raw_line in data.decode("utf-8").splitlines():
            if raw_line.strip():
                values = shlex.split(raw_line)
                require(len(values) == 1, "Ambiguous compiler FileList line")
                listed.append(values[0])
        selected = []
        for row in required_sources:
            expected = row["compiledPath"]
            matches = [name for name in listed if name.casefold() == expected.casefold()]
            require(len(matches) == 1, "Required original source is absent or repeated in the actual FileList")
            actual = physical(matches[0])
            require(actual.samefile(expected) and file_ref(actual)["sha256"] == row["sha256"],
                    "Compiler case spelling names a different source input")
            selected.append(expected)
        retained_lists.append({**record, "compilerInvocations": invocations,
                               "requiredSourcePaths": selected})
    result = {"schema": "pinkha-hosted-actual-compiler-input-originals-v1",
              "status": "RETAINED_ACTUAL_COMPILER_INPUTS_NOT_TEST_EXECUTION",
              "sourceCommit": EXPECTED, "target": module, "compiledRoot": str(compiled_root),
              "buildLog": {"path": str(log), "bytes": log_bytes, "sha256": log_hash.hexdigest()},
              "requiredSources": required_sources, "actualCompilerFileLists": retained_lists,
              "retainedBytes": state["bytes"], "testsExecuted": 0,
              "legacyWarmProducerSchemaClaimed": False}
    return write(EVIDENCE / (label + "-compiler-input-originals.json"), result)


def equatable_macro_approval(stage, original=None):
    """Reuse only the owner's exact, commit-bound public macro approval."""
    require(stage in ("before-app", "after-app", "after-ui"),
            "Fixed Equatable macro approval stage required")
    require((stage == "before-app") == (original is None),
            "Initial approval and read-only rechecks must remain separate")
    remaining("equatable-macro-approval:" + stage)
    expected = {"fingerprint": "597c2bb34af0c51331eb3b5e705f942d8ee20daa",
                "packageIdentity": "equatable", "targetName": "EquatableMacros"}
    expected_pin = {"identity": "equatable", "kind": "remoteSourceControl",
                    "location": "https://github.com/ordo-one/equatable",
                    "state": {"revision": expected["fingerprint"], "version": "1.4.1"}}
    lock_path = SOURCE / "Anytype.xcodeproj/project.xcworkspace/xcshareddata/swiftpm/Package.resolved"
    lock_raw = read_regular(lock_path)
    require(RESOLVED_LOCK_SHA is not None
            and hashlib.sha256(lock_raw).hexdigest() == RESOLVED_LOCK_SHA
            and package_rows(lock_raw)["equatable"] == expected_pin,
            "Only the exact original Equatable1.4.1 pin in the genuine Application graph may be approved")
    checkout_stage = "after-resolve" if stage == "before-app" else stage
    checkout_path = EVIDENCE / ("application-checkouts-" + checkout_stage + ".json")
    checkout = json.loads(read_regular(checkout_path))["checkouts"]["equatable"]
    checkout_root = physical(Path(checkout["path"]), directory=True)
    require(checkout_root.parent == APP_DERIVED / "SourcePackages/checkouts"
            and checkout["revision"] == expected["fingerprint"]
            and checkout["packageRef"]["identity"] == "equatable"
            and checkout["packageRef"]["location"] == expected_pin["location"],
            "Actual resolved Equatable checkout or source location differs")
    manifest = read_regular(checkout_root / "Package.swift")
    require(hashlib.sha256(manifest).hexdigest() == "21f122fb50207cf54b2177b6fcf85841ad40371769ba0d6587828748cc8b60f3",
            "Exact original manifest declaring EquatableMacros differs")
    approval_raw = (json.dumps([expected], indent=2, sort_keys=True) + "\n").encode()
    require(len(approval_raw) == 147 and hashlib.sha256(approval_raw).hexdigest()
            == "7d1821befdef1327439a77047600813d40a3da350f4d1ab7cd6be01f1eebc39c",
            "Whole previously approved public macro record differs")
    home = physical(Path(pwd.getpwuid(os.getuid()).pw_dir), directory=True)
    require(home == Path.home() and home.stat().st_uid == os.getuid(),
            "Actual hosted runner's unchanged physical home required")
    security = home / "Library/org.swift.swiftpm/security"
    created = []
    for directory in (home / "Library", home / "Library/org.swift.swiftpm", security):
        if not os.path.lexists(directory):
            require(stage == "before-app", "Approval parent disappeared after admission")
            os.mkdir(directory, 0o700)
            created.append(str(directory))
        physical(directory, directory=True)
        meta = directory.lstat()
        require(meta.st_uid == os.getuid() and stat.S_IMODE(meta.st_mode) & 0o022 == 0,
                "Per-user macro security parent ownership or permissions differ")
    target = security / "macros.json"
    existed = os.path.lexists(target)
    prior = None
    if existed:
        raw = read_regular(target, 65536)
        require(raw == approval_raw,
                "Existing macro approvals differ; no approval is overwritten or broadened")
        prior = {"path": str(target), "bytes": len(raw),
                 "sha256": hashlib.sha256(raw).hexdigest()}
    else:
        require(stage == "before-app", "Previously admitted macro approval disappeared")
        require(shutil.disk_usage(home).free >= FLOOR,
                "Original live floor required for the bounded approval record")
        physical(target)
        fd = os.open(target, os.O_WRONLY | os.O_CREAT | os.O_EXCL | os.O_NOFOLLOW, 0o600)
        try:
            view = memoryview(approval_raw)
            while view:
                remaining("equatable-macro-write")
                written = os.write(fd, view)
                require(written > 0, "Short macro approval write")
                view = view[written:]
            os.fsync(fd)
        finally:
            os.close(fd)
        directory_fd = os.open(security, os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW)
        try:
            os.fsync(directory_fd)
        finally:
            os.close(directory_fd)
        raw = read_regular(target, 65536)
        require(raw == approval_raw, "New macro approval readback differs")
    meta = target.lstat()
    require(stat.S_ISREG(meta.st_mode) and meta.st_uid == os.getuid()
            and stat.S_IMODE(meta.st_mode) == 0o600 and meta.st_nlink == 1,
            "One private physical macro approval file required")
    approval = {"path": str(target), "bytes": len(raw),
                "sha256": hashlib.sha256(raw).hexdigest()}
    if original is not None:
        require(approval == original["approval"] and json.loads(raw) == [expected]
                and created == [], "Admitted per-macro approval changed during compilation")
    proof = write(EVIDENCE / ("equatable-macro-approval-" + stage + ".json"), {
        "schema": "pinkha-exact-equatable-macro-approval-v1",
        "status": "EXACT_COMMIT_BOUND_APPROVAL_NOT_MACRO_VALIDATION_BYPASS",
        "stage": stage, "sourceCommit": EXPECTED, "record": expected,
        "originalApprovedMacFileSHA256": hashlib.sha256(approval_raw).hexdigest(),
        "lock": file_ref(lock_path), "pin": expected_pin,
        "actualCheckoutProof": file_ref(checkout_path), "actualCheckout": checkout,
        "originalPackageManifest": file_ref(checkout_root / "Package.swift"),
        "approval": approval, "approvalOriginalUTF8": raw.decode("utf-8"),
        "approvalMetadata": {key: getattr(meta, key) for key in (
            "st_dev", "st_ino", "st_size", "st_mode", "st_uid", "st_gid",
            "st_nlink", "st_mtime_ns", "st_ctime_ns")},
        "existingFileBefore": prior, "createdDirectories": created,
        "createdApprovalFile": not existed, "otherApprovalRecords": 0,
        "skipMacroValidationAdded": False, "globalDefaultsChanged": False,
        "originalBuildFlagsChanged": False, "testsExecuted": 0,
    })
    remaining("equatable-macro-approval-complete:" + stage)
    return {"approval": approval, "evidence": proof}


def a2ui_schema_plugin_approval(stage, original=None):
    """Approve only the reviewed schema plugin at the genuine resolved commit."""
    require(stage in ("before-app", "after-app", "after-ui"),
            "Fixed A2UI plugin approval stage required")
    require((stage == "before-app") == (original is None),
            "Initial plugin approval and read-only rechecks must remain separate")
    remaining("a2ui-plugin-approval:" + stage)
    expected = {"fingerprint": "3ed9601862ecc78027e20ac80ad8b1b98a5d9079",
                "packageIdentity": "a2ui", "targetName": "A2UISchemaGeneratorPlugin"}
    expected_pin = {"identity": "a2ui", "kind": "remoteSourceControl",
                    "location": "https://github.com/a2ui-project/a2ui",
                    "state": {"revision": expected["fingerprint"]}}
    lock_path = SOURCE / "Anytype.xcodeproj/project.xcworkspace/xcshareddata/swiftpm/Package.resolved"
    lock_raw = read_regular(lock_path)
    require(RESOLVED_LOCK_SHA is not None
            and hashlib.sha256(lock_raw).hexdigest() == RESOLVED_LOCK_SHA
            and package_rows(lock_raw)["a2ui"] == expected_pin,
            "Only the exact reviewed A2UI pin in the genuine Application graph may be approved")
    checkout_stage = "after-resolve" if stage == "before-app" else stage
    checkout_path = EVIDENCE / ("application-checkouts-" + checkout_stage + ".json")
    checkout = json.loads(read_regular(checkout_path))["checkouts"]["a2ui"]
    checkout_root = physical(Path(checkout["path"]), directory=True)
    require(checkout_root.parent == APP_DERIVED / "SourcePackages/checkouts"
            and checkout["revision"] == expected["fingerprint"]
            and checkout["packageRef"]["identity"] == "a2ui"
            and checkout["packageRef"]["location"] == expected_pin["location"],
            "Actual resolved A2UI checkout or source location differs")
    reviewed_sources = {
        "Package.swift": (4198, "28501404ddc90b9b9f6d753584e055a0a052b6d867b5688c6bc37d30ffbe55bb",
                          "0aee0fc535d6741406f004fd76474f502cd5a0ae"),
        "swift/core/Plugins/A2UISchemaGeneratorPlugin/A2UISchemaGeneratorPlugin.swift":
            (2566, "91601e8696f428eb2a088a8dc897ce7c30a2c843377b4822b2bd0b5b491e5a6a",
             "a17366587984bcd0a4d8b80d8d4a882ad1c08d8a"),
        "swift/core/Tools/A2UISchemaGenerator/A2UISchemaGenerator.swift":
            (23414, "0d39e7e6ebdf922847bb82679250dc2ac67132d0515002055e3a0563b1bea972",
             "2e3d883a9070451942875b0b63148d8b4b38c73a"),
    }
    source_proofs = {}
    for name, expected_source in reviewed_sources.items():
        remaining("a2ui-reviewed-source:" + name)
        path = checkout_root / name
        body = read_regular(path, 65536)
        observed = (len(body), hashlib.sha256(body).hexdigest(),
                    hashlib.sha1(b"blob " + str(len(body)).encode() + b"\0" + body).hexdigest())
        require(observed == expected_source,
                "Whole reviewed A2UI manifest, plugin or generator differs: " + name)
        source_proofs[name] = {"path": str(path), "bytes": observed[0],
                               "sha256": observed[1], "gitBlob": observed[2]}
    approval_raw = (json.dumps([expected], indent=2, sort_keys=True) + "\n").encode()
    require(len(approval_raw) == 152 and hashlib.sha256(approval_raw).hexdigest()
            == "c9339dadbb1a67ef7aa3c779a83d5bc9c8e1a9253b7ed1723b5e115f1d49899e",
            "Whole reviewed public plugin record differs")
    home = physical(Path(pwd.getpwuid(os.getuid()).pw_dir), directory=True)
    require(home == Path.home() and home.stat().st_uid == os.getuid(),
            "Actual hosted runner's unchanged physical home required")
    security = home / "Library/org.swift.swiftpm/security"
    created = []
    for directory in (home / "Library", home / "Library/org.swift.swiftpm", security):
        if not os.path.lexists(directory):
            require(stage == "before-app", "Plugin approval parent disappeared after admission")
            os.mkdir(directory, 0o700)
            created.append(str(directory))
        physical(directory, directory=True)
        meta = directory.lstat()
        require(meta.st_uid == os.getuid() and stat.S_IMODE(meta.st_mode) & 0o022 == 0,
                "Per-user plugin security parent ownership or permissions differ")
    target = security / "plugins.json"
    existed = os.path.lexists(target)
    prior = None
    if existed:
        raw = read_regular(target, 65536)
        require(raw == approval_raw,
                "Existing plugin approvals differ; no approval is overwritten or broadened")
        prior = {"path": str(target), "bytes": len(raw),
                 "sha256": hashlib.sha256(raw).hexdigest()}
    else:
        require(stage == "before-app", "Previously admitted plugin approval disappeared")
        require(shutil.disk_usage(home).free >= FLOOR,
                "Original live floor required for the bounded plugin approval record")
        physical(target)
        fd = os.open(target, os.O_WRONLY | os.O_CREAT | os.O_EXCL | os.O_NOFOLLOW, 0o600)
        try:
            view = memoryview(approval_raw)
            while view:
                remaining("a2ui-plugin-write")
                written = os.write(fd, view)
                require(written > 0, "Short plugin approval write")
                view = view[written:]
            os.fsync(fd)
        finally:
            os.close(fd)
        directory_fd = os.open(security, os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW)
        try:
            os.fsync(directory_fd)
        finally:
            os.close(directory_fd)
        raw = read_regular(target, 65536)
        require(raw == approval_raw, "New plugin approval readback differs")
    meta = target.lstat()
    require(stat.S_ISREG(meta.st_mode) and meta.st_uid == os.getuid()
            and stat.S_IMODE(meta.st_mode) == 0o600 and meta.st_nlink == 1,
            "One private physical plugin approval file required")
    approval = {"path": str(target), "bytes": len(raw),
                "sha256": hashlib.sha256(raw).hexdigest()}
    if original is not None:
        require(approval == original["approval"] and json.loads(raw) == [expected]
                and source_proofs == original["reviewedSources"] and created == [],
                "Admitted per-plugin approval or reviewed source changed during compilation")
    proof = write(EVIDENCE / ("a2ui-plugin-approval-" + stage + ".json"), {
        "schema": "pinkha-exact-a2ui-plugin-approval-v1",
        "status": "EXACT_REVIEWED_COMMIT_BOUND_PLUGIN_APPROVAL",
        "stage": stage, "sourceCommit": EXPECTED, "record": expected,
        "lock": file_ref(lock_path), "pin": expected_pin,
        "actualCheckoutProof": file_ref(checkout_path), "actualCheckout": checkout,
        "reviewedSources": source_proofs,
        "approval": approval, "approvalOriginalUTF8": raw.decode("utf-8"),
        "approvalMetadata": {key: getattr(meta, key) for key in (
            "st_dev", "st_ino", "st_size", "st_mode", "st_uid", "st_gid",
            "st_nlink", "st_mtime_ns", "st_ctime_ns")},
        "existingFileBefore": prior, "createdDirectories": created,
        "createdApprovalFile": not existed, "otherApprovalRecords": 0,
        "skipPackagePluginValidationAdded": False, "globalDefaultsChanged": False,
        "originalBuildFlagsChanged": False, "testsExecuted": 0,
    })
    remaining("a2ui-plugin-approval-complete:" + stage)
    return {"approval": approval, "reviewedSources": source_proofs, "evidence": proof}


def observe_application_toolchain(expected):
    """Observe one selected installed Xcode; no aliases or global selection writes."""
    require(expected == APPLICATION_TOOLCHAIN,
            "Explicit reviewed Application 27.2 toolchain request required")
    developer = Path(expected["developerDir"])
    require(os.environ.get("DEVELOPER_DIR") == str(developer)
            and ENV["DEVELOPER_DIR"] == str(developer)
            and developer.is_dir(), "Parent and child must select the installed 27.2 developer directory")
    developer_physical = developer.resolve(strict=True)
    require(developer_physical.is_dir(), "Selected physical developer directory absent")
    version = text_command("xcode-version", ["xcodebuild", "-version"]).strip()
    require(version == expected["xcodeVersion"], "Exact actual Xcode27.2/27B52 required")
    sdks = text_command("xcode-sdks", ["xcodebuild", "-showsdks"])
    swift = text_command("swift-version", ["swift", "--version"])
    swiftc = text_command("swiftc-version", ["xcrun", "swiftc", "--version"])
    require(swift == expected["swiftVersion"] and swiftc == expected["swiftCompilerVersion"]
            and swift == swiftc, "Exact independently observed Swift6.4.2 identities required")
    tool_suffixes = {
        "xcodebuild": "usr/bin/xcodebuild",
        "swift": "Toolchains/XcodeDefault.xctoolchain/usr/bin/swift",
        "swiftc": "Toolchains/XcodeDefault.xctoolchain/usr/bin/swiftc",
    }
    tools = {}
    for name, suffix in tool_suffixes.items():
        output = text_command("selected-tool-" + name, ["xcrun", "--find", name]).strip()
        require(output and "\n" not in output and len(output) <= 4096,
                "One bounded selected tool path required")
        actual = Path(output)
        expected_path = developer / suffix
        physical_path = actual.resolve(strict=True)
        require(actual.is_absolute() and physical_path == expected_path.resolve(strict=True)
                and physical_path.is_relative_to(developer_physical)
                and physical_path.is_file() and os.access(physical_path, os.X_OK),
                "Selected tool belongs to a different physical Xcode: " + name)
        metadata = physical_path.stat()
        tools[name] = {
            "xcrunPath": output, "selectedPath": str(expected_path), "physicalPath": str(physical_path),
            "metadata": {key: str(getattr(metadata, key)) for key in (
                "st_dev", "st_ino", "st_size", "st_mode", "st_uid", "st_gid", "st_nlink",
                "st_mtime_ns", "st_ctime_ns")},
        }
    sdk_path_text = text_command("selected-simulator-sdk-path", [
        "xcrun", "--sdk", "iphonesimulator", "--show-sdk-path"]).strip()
    sdk_version = text_command("selected-simulator-sdk-version", [
        "xcrun", "--sdk", "iphonesimulator", "--show-sdk-version"]).strip()
    sdk_build = text_command("selected-simulator-sdk-build", [
        "xcrun", "--sdk", "iphonesimulator", "--show-sdk-build-version"]).strip()
    require(re.fullmatch(r"27(?:\.[0-9]+){1,2}", sdk_version) is not None
            and re.fullmatch(r"[A-Za-z0-9.]{1,128}", sdk_build) is not None
            and sdk_path_text and "\n" not in sdk_path_text and len(sdk_path_text) <= 4096,
            "Actual selected simulator SDK identity required")
    sdk_path = Path(sdk_path_text)
    sdk_physical = sdk_path.resolve(strict=True)
    sdk_parent = (developer / "Platforms/iPhoneSimulator.platform/Developer/SDKs").resolve(strict=True)
    require(sdk_path.is_absolute() and sdk_physical.is_dir()
            and sdk_parent.is_relative_to(developer_physical)
            and sdk_physical.parent == sdk_parent
            and sdk_physical.name in ("iPhoneSimulator.sdk", "iPhoneSimulator" + sdk_version + ".sdk")
            and re.search(r"(?m)\s-sdk\s+iphonesimulator" + re.escape(sdk_version) + r"\s*$", sdks),
            "Actual SDK path/version must belong to the selected Xcode and its original SDK listing")
    for row in tools.values():
        actual = Path(row["xcrunPath"])
        physical_path = actual.resolve(strict=True)
        require(str(physical_path) == row["physicalPath"] and all(
            str(getattr(physical_path.stat(), key)) == value for key, value in row["metadata"].items()),
            "Selected physical tool changed during identity observation")
    require(developer.resolve(strict=True) == developer_physical
            and sdk_path.resolve(strict=True) == sdk_physical,
            "Selected developer or SDK physical identity changed during observation")
    labels = ("xcode-version", "xcode-sdks", "swift-version", "swiftc-version",
              "selected-tool-xcodebuild", "selected-tool-swift", "selected-tool-swiftc",
              "selected-simulator-sdk-path", "selected-simulator-sdk-version", "selected-simulator-sdk-build")
    commands = {label: {name: file_ref(EVIDENCE / "commands" / label / filename)
                       for name, filename in (("command", "command.json"), ("result", "result.json"),
                                              ("processExit", "process-exit.json"), ("log", "original.log"))}
                for label in labels}
    observed = {
        "schema": "pinkha-actual-application-toolchain-v1",
        "status": "PASS_ACTUAL_SELECTED_TOOLCHAIN_NOT_COMPILATION",
        "sourceCommit": EXPECTED, "workflowRun": os.environ["GITHUB_RUN_ID"],
        "workflowAttempt": os.environ["GITHUB_RUN_ATTEMPT"],
        "developerDir": str(developer), "physicalDeveloperDir": str(developer_physical),
        "parentDeveloperDir": os.environ["DEVELOPER_DIR"], "childDeveloperDir": ENV["DEVELOPER_DIR"],
        "xcode": version, "swift": swift, "swiftc": swiftc, "tools": tools,
        "physicalToolsInSelectedDeveloper": True,
        "sdk": {"selector": "iphonesimulator", "path": sdk_path_text, "physicalPath": str(sdk_physical),
                "version": sdk_version, "buildVersion": sdk_build, "physicalPathInSelectedDeveloper": True},
        "commands": commands, "compilerInvocations": 0, "generationInvocations": 0,
        "sourceModified": False, "xcodeAliasesCreated": False, "globalSelectionChanged": False,
        "historical27_0AcceptanceRecredited": False,
    }
    return observed, write(EVIDENCE / "application-toolchain.json", observed)


def main():
    global SOURCE, ROOT, EVIDENCE, APP_DERIVED, ENV, EXPECTED, INITIAL_FREE, DEADLINE, APPLICATION
    DEADLINE = time.monotonic() + OVERALL_SECONDS
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source", required=True, type=Path)
    parser.add_argument("--work", required=True, type=Path)
    parser.add_argument("--request", required=True, type=Path)
    parser.add_argument("--expected-source", required=True)
    args = parser.parse_args()
    require(os.environ.get("GITHUB_ACTIONS") == "true"
            and os.environ.get("RUNNER_OS") == "macOS"
            and os.environ.get("RUNNER_ARCH") == "ARM64", "Owned standard Apple hosted runner required")
    EXPECTED = args.expected_source
    require(re.fullmatch(r"[0-9a-f]{40}", EXPECTED) is not None
            and EXPECTED == os.environ.get("GITHUB_SHA"), "Exact dispatched source SHA required")
    SOURCE = args.source.resolve()
    ROOT = args.work.resolve()
    require(ROOT.is_relative_to(Path(os.environ["RUNNER_TEMP"]).resolve())
            and ROOT != Path(os.environ["RUNNER_TEMP"]).resolve()
            and not ROOT.exists(), "Fresh owned runner-temporary workspace required")
    ROOT.mkdir()
    EVIDENCE = ROOT / "evidence"
    EVIDENCE.mkdir()
    APP_DERIVED = ROOT / "app-derived"
    require(not args.request.is_symlink(), "Symlinked build request is forbidden")
    request_path = args.request.resolve()
    require(request_path.is_relative_to(SOURCE) and not request_path.is_symlink()
            and request_path.stat().st_size <= 65536, "Bounded checked-in request required")
    request = json.loads(request_path.read_bytes())
    require(set(request) == {"schema", "readyForBuild", "rootWindow", "nativeManifestSHA256",
                             "frameworkExpandedBytes", "frameworkArchiveBytes", "artifacts",
                             "nativeOrigin", "nativeProductsOrigin", "swiftOrigin",
                             "swiftOwnerOrigin", "moduleTrees", "sdkRevision", "applicationInputsSHA256",
                             "sourceMode", "appBuildAccepted", "releaseAccepted", "toolchain"}, "Closed current build request required")
    require(request["schema"] == "pinkha-hosted-original-application-build-request-v1"
            and request["readyForBuild"] is True and isinstance(request["rootWindow"], str)
            and 0 < len(request["rootWindow"]) <= 4096
            and request["nativeManifestSHA256"] == MANIFEST_SHA
            and request["sourceMode"] == "application-v1"
            and re.fullmatch(r"[0-9a-f]{40}", request["sdkRevision"] or "")
            and re.fullmatch(r"[0-9a-f]{64}", request["applicationInputsSHA256"] or "")
            and request["appBuildAccepted"] is False and request["releaseAccepted"] is False,
            "Explicit fresh original Application source/product build request required")
    require(set(request["artifacts"]) == {"nativeProducts", "nativeEvidence", "swiftEvidence", "swiftOwner"}
            and all(isinstance(row, dict) and set(row) == {"url", "bytes", "sha256"}
                    and type(row["bytes"]) is int and 0 < row["bytes"] <= 512 * 1024 ** 2
                    for row in request["artifacts"].values()), "Four frozen actual input artifacts required")
    require(type(request["frameworkExpandedBytes"]) is int and request["frameworkExpandedBytes"] > 0
            and type(request["frameworkArchiveBytes"]) is int
            and 0 < request["frameworkArchiveBytes"] <= 512 * 1024 ** 2
            and sum(row["bytes"] for row in request["artifacts"].values())
                + request["frameworkArchiveBytes"] + request["frameworkExpandedBytes"]
                + 96 * 1024 ** 2 <= 2 * GIB,
            "Current input archives, installed framework and bounded original retention must fit the original 2 GiB input estimate")
    require(os.environ.get("GITHUB_REPOSITORY") == "davidpovarsky/anytype-swift"
            and os.environ.get("GITHUB_JOB") == "current-app"
            and all(re.fullmatch(r"[1-9][0-9]*", os.environ.get(key, "")) is not None
                    for key in ("GITHUB_RUN_ID", "GITHUB_RUN_ATTEMPT")),
            "Actual original hosted App workflow identity required")
    require(request["toolchain"] == APPLICATION_TOOLCHAIN
            and os.environ.get("DEVELOPER_DIR") == APPLICATION_TOOLCHAIN["developerDir"],
            "Explicit request and parent environment must select reviewed Xcode27.2")
    ENV = dict(os.environ, DEVELOPER_DIR=APPLICATION_TOOLCHAIN["developerDir"],
               PINKHA_ANY_NATIVE_ARTIFACT="verified-unified-v1", PINKHA_NATIVE_T2_AUTHORIZED_READ_V1="1")
    # The existing Actions credential is used only by the bounded artifact reader;
    # no compiler, resolver, git child or receipt receives it.
    ENV.pop("GH_TOKEN", None)
    ENV.pop("GITHUB_TOKEN", None)
    INITIAL_FREE = shutil.disk_usage(ROOT).free
    require(INITIAL_FREE >= FLOOR + RESERVE + COLD_ALLOWANCE,
            "Fresh hosted capacity below the complete cold-workspace allowance")
    write(EVIDENCE / "admission.json", {
        "initialFreeBytes": INITIAL_FREE, "admissionRequiredBytes": FLOOR + RESERVE + COLD_ALLOWANCE,
        "liveFloorBytes": FLOOR, "concurrentReserveBytes": RESERVE, "coldWorkspaceAllowanceBytes": COLD_ALLOWANCE,
        "allocationEstimateBytes": {"nativeDownloadAndExtraction": 2 * GIB, "originalApplicationSDKAndSourcePackagesShared": 5 * GIB,
                                    "coldAppCompilationAndProducts": 20 * GIB, "uiCompilation": GIB,
                                    "evidenceAndProductTransport": 2 * GIB},
        "applicationPhaseBudgets": {"originalInstallationSeconds": 1800, "fourOriginalChecksSecondsEach": 300,
                                   "sharedSDKAndResolverAllowanceBytes": 5 * GIB, "overallCapUnchanged": True},
        "basis": "Fresh runner: no restored-cache or COW credit. Original App15 shared free-space drop was about 13.283 GB, not an exclusive own peak. The 20 GiB compiler allowance includes a cold-build margin; total 30 GiB is an explicit estimate, not an observed peak.",
        "scheduling": {"jobs": JOBS, "reason": "Existing standard xcode-27 arm64 runner has 3 cores and 7 GB RAM; two jobs retain all targets, flags and tests."},
        "overallDeadlineSeconds": OVERALL_SECONDS, "terminalEvidenceSeconds": TERMINAL_EVIDENCE_SECONDS,
        "workflowDeadlineSeconds": 21600, "cleanupAndUploadHeadroomSeconds": 1200,
        "sourceCommit": EXPECTED, "requestSHA256": sha(request_path),
        "workflowRun": os.environ.get("GITHUB_RUN_ID"), "workflowAttempt": os.environ.get("GITHUB_RUN_ATTEMPT"),
    })
    observed_toolchain, toolchain_ref = observe_application_toolchain(request["toolchain"])
    version, actual_swift_version = observed_toolchain["xcode"], observed_toolchain["swift"]
    text_command("host-cpus", ["sysctl", "-n", "hw.ncpu"])
    text_command("host-memory", ["sysctl", "-n", "hw.memsize"])
    before = source_state("before")
    APPLICATION = load_application_inputs(request)
    sdk = verify_source_contract()
    current_reader = load_current_input_reader()
    module_inputs = verify_current_module_trees(request["moduleTrees"], current_reader.MODULE_ROOTS)
    products = download_artifact("nativeProducts", request["artifacts"]["nativeProducts"], request["nativeProductsOrigin"])
    provenance = download_artifact("nativeEvidence", request["artifacts"]["nativeEvidence"], request["nativeOrigin"])
    swift_evidence = download_artifact("swiftEvidence", request["artifacts"]["swiftEvidence"], request["swiftOrigin"])
    swift_owner = download_artifact("swiftOwner", request["artifacts"]["swiftOwner"], request["swiftOwnerOrigin"])
    for credential in ("GH_TOKEN", "GITHUB_TOKEN"):
        os.environ.pop(credential, None)
    current_reader.configure(globals())
    framework, expected_native, identity, current_native_product, native_input_admission, runtime = load_native_provenance(
        provenance, products, request["nativeOrigin"], request["nativeProductsOrigin"], current_reader)
    require(framework.stat().st_size == request["frameworkArchiveBytes"],
            "Actual retained inner native archive exceeds or differs from its admitted allocation")
    require(sum(row["bytes"] for row in expected_native.values()) == request["frameworkExpandedBytes"],
            "Actual native inventory must equal the admitted input allocation")
    current_generated_swift = current_reader.admit_generated_swift(
        swift_evidence, swift_owner, request["swiftOrigin"], request["swiftOwnerOrigin"],
        read_regular(SOURCE / CURRENT_MANIFEST_PATH), runtime, before, actual_swift_version,
        current_toolchain=toolchain_ref)
    unpack_native(framework, expected_native)
    bare = ROOT / "canonical-hanlin.git"
    run("sdk-source-init", ["git", "init", "--bare", str(bare)])
    run("sdk-source-fetch", ["git", "--no-replace-objects", "-C", str(bare), "fetch", "--no-tags",
                             "--depth=1", sdk["repository"], sdk["revision"]], 600, GIB)
    APPLICATION.install(bare)
    verify_dependencies("before", expected_native, identity)
    resolver_seed = stage_application_seed()
    run("resolve-original-application-graph", ["xcodebuild", "-resolvePackageDependencies", "-project",
                                  str(SOURCE / "Anytype.xcodeproj"), "-scheme", "Anytype",
                                  "-clonedSourcePackagesDirPath", str(APP_DERIVED / "SourcePackages")],
        1800, 5 * GIB)
    effective, application_resolution = finish_application_resolution(resolver_seed, before)
    verify_dependencies("after-resolve", expected_native, identity)
    macro_approval = equatable_macro_approval("before-app")
    plugin_approval = a2ui_schema_plugin_approval("before-app")
    settings = ["OTHER_SWIFT_FLAGS=" + FLAGS, "ENABLE_TESTABILITY=YES", "ONLY_ACTIVE_ARCH=YES",
                "ARCHS=arm64", "SWIFT_OPTIMIZATION_LEVEL=-Onone", "CODE_SIGN_IDENTITY=-",
                "CODE_SIGNING_ALLOWED=YES", "CODE_SIGNING_REQUIRED=YES", "PROVISIONING_PROFILE_SPECIFIER="]
    app = ["xcodebuild", "build-for-testing", "-project", str(SOURCE / "Anytype.xcodeproj"),
           "-scheme", "Anytype", "-configuration", "Debug-Anytype", "-destination",
           "generic/platform=iOS Simulator", "-derivedDataPath", str(APP_DERIVED),
           "-clonedSourcePackagesDirPath", str(APP_DERIVED / "SourcePackages"),
           "-resultBundlePath", str(EVIDENCE / "App.xcresult"),
           "-onlyUsePackageVersionsFromResolvedFile", "-disableAutomaticPackageResolution", "-jobs", str(JOBS)] + settings
    run("app", app, 7200, 20 * GIB)
    compiler_check = exact_function(
        "Tools/PinkhaDualEngineRuntime/build_main_permission.py", "verify_new_test_compiler_inputs",
        ORIGINAL_APP_CALLER_SHA, {"SOURCE": SOURCE, "APP_DERIVED": APP_DERIVED,
                                  "EVIDENCE": EVIDENCE, "sha": sha, "write": write})
    compiler_check()
    original_membership_path = SOURCE / "Tools/PinkhaDualEngineRuntime/warm_focus_editor/source-membership.json"
    original_membership_raw = read_regular(original_membership_path)
    require(hashlib.sha256(original_membership_raw).hexdigest()
            == "cf0ef3114f0abc5ecdbd27fbf3f6e322ad8987a04d40b1d50b5ea8b647aa256d",
            "Exact complete original runtime membership remains required")
    original_membership = json.loads(original_membership_raw)
    membership_path = SOURCE / CURRENT_MEMBERSHIP_PATH
    membership_raw = read_regular(membership_path)
    require(hashlib.sha256(membership_raw).hexdigest() == CURRENT_MEMBERSHIP_SHA,
            "Frozen current complete compiler membership differs")
    membership = json.loads(membership_raw)
    extra_sources = [
        "AnyTypeTests/Pinkha/PinkhaEngineCallbackSelectionTests.swift",
        "Modules/PinkhaAnyUI/Tests/PinkhaAnyUITests/AnyStructuralUIKitBoundaryTests.swift",
    ]
    require(membership["schema"] == "pinkha-hosted-current-source-membership-v1"
            and membership["native"] == sorted(original_membership["native"] + extra_sources)
            and membership["ui"] == original_membership["ui"]
            and membership["addedNativePaths"] == extra_sources
            and len(membership["native"]) == 64 and len(membership["ui"]) == 10,
            "All original App62 and Stage1UI10 inputs plus the structural UIKit and callback navigation sources required")
    membership_record, _ = retain_compiler_file(membership_path,
        EVIDENCE / "compiler-originals/runtime-source-membership.json", SOURCE,
        {"deadline": min(DEADLINE, time.monotonic() + 120), "files": 0, "bytes": 0})
    native_compiler_originals = retain_actual_compiler_inputs(
        "app", APP_DERIVED, SOURCE, membership["native"], effective)
    verify_dependencies("after-app", expected_native, identity)
    macro_after_app = equatable_macro_approval("after-app", macro_approval)
    plugin_after_app = a2ui_schema_plugin_approval("after-app", plugin_approval)
    require(effective == source_state("after-app", resolved_lock=RESOLVED_LOCK_SHA),
            "Effective compiler source changed during App compilation")
    ui_source = ROOT / "ui-source"
    ui_source.mkdir()
    selected = [n for n in git("ui-source-files", "ls-files", "-z", "PinkhaStage1Acceptance").split("\0") if n]
    require(selected, "Complete original UI source required")
    for name in selected:
        remaining("original-ui-copy:" + name)
        source = SOURCE / name
        target = ui_source / name
        require(source.is_file() and not source.is_symlink(), "Unexpected original UI source member")
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(source, target)
        require(sha(source) == sha(target), "UI source copy differs")
    generate_ui = exact_function("Tools/PinkhaNativeDerived/rerun_original_ui.py", "ui_only_project",
                                 UI_GENERATOR_SHA, {"shutil": shutil, "re": re, "ET": ET})
    ui_project = generate_ui(ui_source)
    generated_before_ref, generated_before = retain_generated_ui_project(ui_project, "before")
    ui_copy_ref = write(EVIDENCE / "original-ui-copy.json", {
        "generatorSHA256": UI_GENERATOR_SHA, "generatedProject": str(ui_project),
        "copiedFiles": [{"path": n, "sha256": sha(SOURCE / n)} for n in selected],
    })
    ui = ["xcodebuild", "build-for-testing", "-project", str(ui_project), "-scheme", "PinkhaPrebuiltUI",
          "-configuration", "Debug-Anytype", "-destination", "generic/platform=iOS Simulator",
          "-derivedDataPath", str(ROOT / "ui-derived"), "-resultBundlePath", str(EVIDENCE / "UI.xcresult"),
          "-jobs", str(JOBS)] + settings
    run("ui", ui, 7200, GIB)
    generated_after_ref, generated_after = retain_generated_ui_project(ui_project, "after")
    required_ui = sorted(name for name in selected if name.endswith(".swift"))
    require(required_ui == sorted(membership["ui"]), "Complete original UI source membership differs")
    ui_compiler_originals = retain_actual_compiler_inputs(
        "ui", ROOT / "ui-derived", ui_source, required_ui, effective)
    generated_before_identity = {
        row["path"]: (row["bytes"], row["sha256"], row["originalMode"])
        for row in generated_before["files"]}
    generated_after_identity = {
        row["path"]: (row["bytes"], row["sha256"], row["originalMode"])
        for row in generated_after["files"]}
    generated_input_proof = write(EVIDENCE / "generated-ui-input-originals.json", {
        "schema": "pinkha-hosted-generated-ui-input-originals-v1",
        "status": "RETAINED_ACTUAL_GENERATED_INPUTS_NOT_RUNTIME_ACCEPTANCE",
        "sourceCommit": EXPECTED, "generatorSHA256": UI_GENERATOR_SHA,
        "originalUICopy": ui_copy_ref, "generatedProjectBefore": generated_before_ref,
        "generatedProjectAfter": generated_after_ref, "compilerInputs": ui_compiler_originals,
        "originalFilesUnchanged": all(generated_after_identity.get(name) == value
                                     for name, value in generated_before_identity.items()),
        "wholeInventoryUnchanged": (generated_before_identity == generated_after_identity
            and generated_before["directories"] == generated_after["directories"]),
        "testsExecuted": 0, "legacyWarmProducerSchemaClaimed": False})
    verify_dependencies("after-ui", expected_native, identity)
    macro_after_ui = equatable_macro_approval("after-ui", macro_approval)
    plugin_after_ui = a2ui_schema_plugin_approval("after-ui", plugin_approval)
    require(effective == source_state("after-ui", resolved_lock=RESOLVED_LOCK_SHA),
            "Effective compiler source changed during UI compilation")
    application_resolution["checkoutProofs"] = {
        stage: file_ref(EVIDENCE / ("application-checkouts-" + stage + ".json"))
        for stage in ("after-resolve", "after-app", "after-ui")}
    application_resolution["sourceAfter"] = file_ref(EVIDENCE / "source-after-ui.json")
    application_resolution["status"] = "PASS_GENUINE_FULL_APPLICATION_RESOLUTION_AND_UNCHANGED_COMPILER_INPUTS"
    application_resolution_ref = write(EVIDENCE / "application-resolution.json", application_resolution)
    sdk_materialization = APPLICATION.finish_materialization()
    inventories = {}
    for name in ("app-derived", "ui-derived"):
        base = ROOT / name / "Build/Products"
        require(base.is_dir(), "Missing actual build Products")
        inventories[name] = {"base": str(base), "entries": product_inventory(base)}
    inventory_ref = write(EVIDENCE / "products-all.json", inventories)
    archive = ROOT / "current-app-and-ui-products.tar.gz"
    run("package-products", ["/usr/bin/tar", "-czf", str(archive), "-C", str(ROOT),
                             "app-derived/Build/Products", "ui-derived/Build/Products"], 1200, 2 * GIB)
    receipt = {
        "status": "PASS_HOSTED_ORIGINAL_APPLICATION_AND_COMPLETE_UI_BUILD_NOT_ACCEPTANCE",
        "sourceMode": "application-v1", "legacy1025ScopeClaimed": False, "historicalMain56Claimed": False,
        "sourceCommit": EXPECTED, "sourceTree": before["tree"], "sourceUnchanged": False,
        "sourceFilesOtherThanResolvedLockUnchanged": True, "effectiveCompilerInputsUnchanged": True,
        "workflowRun": os.environ["GITHUB_RUN_ID"], "workflowAttempt": os.environ["GITHUB_RUN_ATTEMPT"],
        "workflowJob": os.environ["GITHUB_JOB"], "workflowSourceCommit": EXPECTED,
        "workflowFile": file_ref(SOURCE / ".github/workflows/pinkha-application-build.yml"),
        "sourceBefore": file_ref(EVIDENCE / "source-before.json"),
        "sourceAfter": file_ref(EVIDENCE / "source-after-ui.json"),
        "sourceAfterResolve": file_ref(EVIDENCE / "source-after-resolve.json"),
        "applicationResolution": application_resolution_ref,
        "intermediateSourceSnapshots": {
            "afterResolve": file_ref(EVIDENCE / "source-after-resolve.json"),
            "afterApp": file_ref(EVIDENCE / "source-after-app.json")},
        "currentModuleInputs": module_inputs, "currentNativeProduct": current_native_product,
        "currentNativeInputAdmission": native_input_admission,
        "currentGeneratedSwift": current_generated_swift,
        "currentApplicationMaterialization": sdk_materialization,
        "nativeSourceManifestSHA256": MANIFEST_SHA, "sdkRevision": sdk["revision"],
        "sdkMarkerSHA256": hashlib.sha256(APPLICATION.marker_raw).hexdigest(), "lockSHA256": RESOLVED_LOCK_SHA,
        "originalLockSeedSHA256": LOCK_SHA,
        "nativeIdentity": identity, "controllerSHA256": sha(Path(__file__)),
        "toolchain": {"xcode": version, "swift": actual_swift_version},
        "currentToolchain": toolchain_ref,
        "commands": COMMANDS, "productsInventory": inventory_ref,
        "equatableMacroApproval": {"beforeApp": macro_approval["evidence"],
                                   "afterApp": macro_after_app["evidence"],
                                   "afterUI": macro_after_ui["evidence"]},
        "a2uiPluginApproval": {"beforeApp": plugin_approval["evidence"],
                              "afterApp": plugin_after_app["evidence"],
                              "afterUI": plugin_after_ui["evidence"]},
        "compilerInputRetention": {
            "schema": "pinkha-hosted-runtime-compiler-originals-v1",
            "sourceMembership": membership_record,
            "native": native_compiler_originals, "ui": ui_compiler_originals,
            "generatedUI": generated_input_proof, "testsExecuted": 0},
        "productsArchive": {"path": str(archive), "bytes": archive.stat().st_size, "sha256": sha(archive)},
        "testsExecuted": 0, "runtimeAcceptance": False, "physicalDeviceAcceptance": False,
        "releaseArchive": False, "distributionSigned": False, "testFlightUploaded": False,
    }
    write(EVIDENCE / "receipt.json", receipt)
    print(json.dumps({k: receipt[k] for k in ("status", "sourceCommit", "sourceTree", "productsArchive", "testsExecuted")}), flush=True)


if __name__ == "__main__":
    try:
        main()
    except BaseException as error:
        if EVIDENCE is not None and EVIDENCE.is_dir():
            failure = {"status": "FAIL", "error": str(error), "type": type(error).__name__,
                       "traceback": traceback.format_exc(), "commands": COMMANDS,
                       "sourceCommit": EXPECTED, "time": time.time(),
                       "freeBytes": shutil.disk_usage(ROOT).free, "testsExecuted": 0}
            if not (EVIDENCE / "failure.json").exists():
                write(EVIDENCE / "failure.json", failure)
        raise
