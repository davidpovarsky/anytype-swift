#!/usr/bin/env python3
"""Four fixed Runtime18 native phases in this foreground process; no child launcher."""
from __future__ import annotations
import argparse
import hashlib
import json
import os
from pathlib import Path
import re
import shutil
import signal
import stat
import sys
import time
import types

sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent
CONTROLS = Path("/Users/m1/builds/pinkha-native64-device-resource-controls-20261129-1")
PARENT = Path("/Users/m1/development/anytype-d-active-20261125/native64-apple-20261128")
MANIFEST_SHA = "e30582913f15cecee4732b9cc41ad23662c8d38832b97389ea991ad17d01fb07"
OVERLAY_SHA = "38028c6869f6654989dd0033d7311241b29571928efcccca9f6231a64c5d6bf1"
CONTROL_INDEX_SHA = "e41112b0d12db7ebb1c7f8487f99ab55b4d99208a104ffa6b20b1414ca050b37"
FLOOR = 2 * 1024**3
ALLOWANCE = 8 * 1024**2
INNER = {"materialize-simulator": 120, "materialize-device": 120, "simulator": 3000, "device": 3000}
SSH_SECONDS = {"materialize-simulator": 240, "materialize-device": 240, "simulator": 3300, "device": 3300}
ORACLE_SECONDS = {"materialize-simulator": 360, "materialize-device": 360, "simulator": 3600, "device": 3600}
STATUSES = {role: ("PASS_RUNTIME18_MATERIALIZE_WRAPPER_NOT_BUILT" if role.startswith("materialize-")
                   else "PASS_RUNTIME18_NATIVE_WRAPPER_NOT_ACCEPTED") for role in INNER}
OWNER_MODULES = ("native_resource_budget", "runtime18_physical_inputs", "runtime18_inputs", "runtime18_commands",
                 "runtime_identity", "native_dependencies", "native_http_qualification", "native_gateway",
                 "native_closed_preparation")

def require(value, message):
    if not value:
        raise ValueError(message)

def error(exc):
    return {"type": type(exc).__name__, "message": str(exc)}

def raw(path, expected=None, maximum=2 * 1024**2):
    path = Path(path)
    require(path.is_absolute() and path.resolve(strict=True) == path
            and not any(p.is_symlink() for p in (path, *path.parents)),
            "exact_physical_wrapper_input_required")
    fd = os.open(path, os.O_RDONLY | os.O_NOFOLLOW)
    keys = ("st_dev", "st_ino", "st_mode", "st_uid", "st_gid", "st_size", "st_mtime_ns", "st_ctime_ns", "st_nlink")
    with os.fdopen(fd, "rb") as f:
        before = os.fstat(f.fileno())
        require(stat.S_ISREG(before.st_mode) and before.st_uid == 501 and before.st_nlink == 1
                and before.st_size <= maximum, "bounded_owned_wrapper_input_required")
        data = f.read(maximum + 1)
        after = os.fstat(f.fileno())
    named = path.lstat()
    require(all(getattr(before, k) == getattr(after, k) == getattr(named, k) for k in keys)
            and len(data) == before.st_size
            and (expected is None or hashlib.sha256(data).hexdigest() == expected),
            "wrapper_input_identity_or_hash_changed")
    return data

def ref(path, maximum=2 * 1024**2):
    data = raw(path, maximum=maximum)
    return {"path": str(path), "bytes": len(data), "sha256": hashlib.sha256(data).hexdigest()}

def exact_reference(row, path, maximum=2 * 1024**2):
    require(isinstance(row, dict) and set(row) == {"path", "bytes", "sha256"}
            and row["path"] == str(path) and type(row["bytes"]) is int
            and 0 < row["bytes"] <= maximum
            and re.fullmatch("[0-9a-f]{64}", row["sha256"]) is not None,
            "exact_fixed_reference_required")
    data = raw(path, row["sha256"], maximum)
    require(len(data) == row["bytes"], "exact_reference_length_changed")
    return data

def source_controls():
    data = raw(HERE / "native-control-files.json", CONTROL_INDEX_SHA, 65536)
    index = json.loads(data)
    require(index["schema"] == "runtime18-exact-native-control-files-v1"
            and index["sourceManifestSHA256"] == MANIFEST_SHA
            and index["sourceOverlaySHA256"] == OVERLAY_SHA,
            "fixed_native_control_index_required")
    names = set()
    captured = {}
    for row in index["files"]:
        name = row["relativePath"]
        require(name not in names and not name.startswith("/") and "\\" not in name
                and all(p not in ("", ".", "..") for p in name.split("/")),
                "unique_fixed_native_control_name_required")
        names.add(name)
        body = raw(CONTROLS / name, row["sha256"], 2 * 1024**2)
        require(len(body) == row["bytes"], "native_control_size_changed")
        captured[name] = body
    require(all(name + ".py" in captured for name in OWNER_MODULES)
            and "build_apple_runtime18.py" in captured
            and "owned73bb.py" in captured,
            "complete_original_native_controls_required")
    return captured

def admit(plan_path, plan_sha):
    require(sys.platform == "darwin" and os.getuid() == 501
            and HERE == CONTROLS, "fixed_private_mac_native_controls_required")
    own = ref(Path(__file__), 65536)
    plan_ref = ref(plan_path, 65536)
    require(plan_ref["sha256"] == plan_sha, "exact_wrapper_plan_required")
    plan = json.loads(raw(plan_path, plan_sha, 65536))
    role = plan["role"]
    require(role == "device", "resource_successor_device_role_only")
    require(role in INNER and plan["schema"] == "runtime18-native-foreground-wrapper-plan-v1"
            and plan["readyToExecute"] is True and plan["controllerSHA256"] == own["sha256"]
            and plan["sourceManifestSHA256"] == MANIFEST_SHA and plan["sourceOverlaySHA256"] == OVERLAY_SHA
            and plan["innerDeadlineSeconds"] == INNER[role]
            and plan["sshTimeoutSeconds"] == SSH_SECONDS[role]
            and plan["oracleExecutionTimeoutSeconds"] == ORACLE_SECONDS[role]
            and plan["runtimeAcceptance"] is False and plan["applicationBuilds"] == 0
            and plan["finalNativeTuple"] is None, "fixed_unaccepted_native_wrapper_phase_required")
    kind = role.removeprefix("materialize-")
    native_root = PARENT / ("pinkha-dual-native-v1-" + MANIFEST_SHA[:12] + "-" + kind)
    output = Path("/Users/m1/builds") / ("pinkha-native64-" + role + "-owner-resource-20261129-1")
    require(plan["outputRoot"] == str(output) and plan["nativeRoot"] == str(native_root)
            and not output.exists() and not output.is_symlink(),
            "fresh_exact_native_phase_wrapper_namespace_required")
    source = source_controls()
    controller_name = "runtime18_inputs.py" if role.startswith("materialize-") else "build_apple_runtime18.py"
    controller = plan["nativeController"]
    exact_reference(controller, CONTROLS / controller_name, 65536)
    require(controller["sha256"] == hashlib.sha256(source[controller_name]).hexdigest(),
            "selected_original_native_controller_changed")
    phase = json.loads(exact_reference(plan["nativeAdmission"], CONTROLS / (role + ".phase.json"), 65536))
    require(phase["schema"] == "pinkha-runtime18-apple-phase-v1" and phase["ready"] is True
            and phase["phase"] == role and phase["controllerSHA256"] == controller["sha256"]
            and phase["sourceManifestSHA256"] == MANIFEST_SHA and phase["sourceOverlaySHA256"] == OVERLAY_SHA
            and phase["targetRoot"] == str(native_root)
            and phase["runtimeAcceptance"] is False and phase["applicationBuilds"] == 0,
            "unchanged_actual_native_phase_admission_required")
    window_raw = exact_reference(plan["rootWindow"], CONTROLS / (role + ".window.json"), 65536)
    window = json.loads(window_raw)
    require(phase["rootWindow"]["path"] == plan["rootWindow"]["path"]
            and phase["rootWindow"]["sha256"] == plan["rootWindow"]["sha256"]
            and window["status"] == "AUTHORIZED_RUNTIME18_C13_NATIVE_PHASE"
            and window["phase"] == role and window["controllerSHA256"] == controller["sha256"]
            and window["sourceManifestSHA256"] == MANIFEST_SHA and window["targetRoot"] == str(native_root)
            and window["foregroundWrapperSHA256"] == own["sha256"]
            and window["foregroundOutputRoot"] == str(output)
            and window["activeSeconds"] == INNER[role]
            and window["sshTimeoutSeconds"] == SSH_SECONDS[role]
            and window["oracleExecutionTimeoutSeconds"] == ORACLE_SECONDS[role]
            and window["originalLiveFloorBytes"] == FLOOR
            and window["maxInvocations"] == 1 and window["applicationBuilds"] == 0
            and window["runtimeAcceptance"] is False,
            "exact_root_native_and_whole_operation_window_required")
    if role.startswith("materialize-"):
        require(phase["materializationReceipt"] is None and not native_root.exists(),
                "fresh_materialization_only")
    else:
        require(isinstance(phase["controllerCommit"], str)
                and re.fullmatch("[0-9a-f]{40}", phase["controllerCommit"])
                and type(phase["goJobs"]) is int and phase["goJobs"] > 0
                and isinstance(phase["materializationReceipt"], dict),
                "actual_controller_and_materialization_binding_required")
    return own, plan_ref, plan, phase, window, source, output, native_root, controller_name

def write_receipt(path, value):
    body = (json.dumps(value, sort_keys=True, indent=2) + "\n").encode()
    require(len(body) <= 2 * 1024**2, "bounded_wrapper_receipt_required")
    fd = os.open(path, os.O_WRONLY | os.O_CREAT | os.O_EXCL | os.O_NOFOLLOW, 0o600)
    with os.fdopen(fd, "wb") as f:
        f.write(body)
        f.flush()
        os.fsync(f.fileno())
    directory = os.open(path.parent, os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW)
    try:
        os.fsync(directory)
    finally:
        os.close(directory)
    return ref(path)

def original_result(path, role, plan, native_controller):
    receipt_ref = ref(path)
    value = json.loads(raw(path, receipt_ref["sha256"]))
    require(value["sourceManifestSHA256"] == MANIFEST_SHA
            and value["sourceOverlaySHA256"] == OVERLAY_SHA
            and value["rootWindowSHA256"] == plan["rootWindow"]["sha256"],
            "actual_native_receipt_source_changed")
    if role.startswith("materialize-"):
        require(value["childrenStarted"] == 0 and value["nativeBuilds"] == 0
                and value["applicationBuilds"] == 0 and value["runtimeAcceptance"] is False,
                "source_materialization_scope_changed")
        closed = True
        success = (value["status"] == "SOURCE_MATERIALIZED_NOT_BUILT"
                   and value["sourceFiles"] == 4930 and value["firstFailure"] is None
                   and value["secondaryErrors"] == [])
    else:
        require(value["slicePhase"] == role and value["controllerSHA256"] == native_controller["sha256"]
                and value["rootWindowSHA256"] == plan["rootWindow"]["sha256"]
                and value["applicationBuilds"] == 0 and value["currentRuntime18AppleRuntimeAccepted"] is False,
                "native_product_scope_or_owner_changed")
        groups = value["ownedGroups"]
        closed = (value["allKnownGroupsClosed"] is True and value["commandCustodyBlocked"] is False
                  and set(groups) == set(value["positivelyAbsentGroups"]))
        success = (value["status"] == "SOURCE_VERIFIED_SINGLE_GO_RUNTIME_APPLE_SLICE_BUILT_NOT_ACCEPTED"
                   and value["sourceUnchanged"] is True and value["sourceFilesVerified"] == 4930
                   and value["nativeLibraryBuildInvocations"] == 1 and value["independentGoRuntimeCount"] == 1
                   and value["firstFailure"] is None and value["secondaryErrors"] == [] and closed)
        if success:
            require(value["preparationContinuation"]["predecessorReceiptSHA256"]
                    == "e6cdff1f58cc7909ec6608bef505cb80af07fe0a5a4f6c63787d4501c58d1735"
                    and value["preparationContinuation"]["predecessorStatus"]
                        == "SOURCE_VERIFIED_SINGLE_GO_RUNTIME_APPLE_SLICE_BUILT_NOT_ACCEPTED"
                    and value["mobileGatewayQualification"]["testsExecutedNow"] == 0
                    and value["mobileGatewayQualification"]["reusedActualMethods"] == 3
                    and value["preparationContinuationCustodyBefore"] == value["preparationContinuationCustodyAfter"],
                    "complete_current_predecessor_custody_required")
            require([row["name"] for row in value["commands"]] == [
                "go-version", "xcode-version", "iphoneos-version", "iphonesimulator-version",
                "combined-gomobile-bind", "tantivy-repack-ios-arm64", "symbols-ios-arm64",
                "slice-sdk-path", "generated-actual-swift-entry-typecheck"] and all(
                row["status"] == "PASS_EXIT_0" and row["exitCode"] == 0
                and row["originalOwnerResult"]["ownedGroupObservationStatus"] == "ABSENT_ESRCH"
                and row["originalOwnerResult"]["cleanupErrors"] == []
                and row["originalOwnerResult"]["termination"] == []
                for row in value["commands"]), "actual_native_original_command_closure_required")
    return receipt_ref, value, closed, success

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--plan", type=Path, required=True)
    parser.add_argument("--plan-sha256", required=True)
    args = parser.parse_args()
    own, plan_ref, plan, phase, window, source, output, native_root, controller_name = admit(args.plan, args.plan_sha256)
    require(shutil.disk_usage("/System/Volumes/Data").free >= FLOOR + ALLOWANCE,
            "original_wrapper_floor_and_receipt_allowance_unavailable")
    output.mkdir(mode=0o700)
    role = plan["role"]
    original_path = native_root / ("materialization.json" if role.startswith("materialize-") else "evidence-device-continuation-1/receipt.json")
    record = {
        "schema": "runtime18-native-foreground-wrapper-receipt-v1", "status": "FAIL",
        "controller": own, "plan": plan_ref, "role": role, "rootWindow": plan["rootWindow"],
        "sourceManifestSHA256": MANIFEST_SHA, "sourceOverlaySHA256": OVERLAY_SHA,
        "innerDeadlineSeconds": INNER[role], "sshTimeoutSeconds": SSH_SECONDS[role],
        "oracleExecutionTimeoutSeconds": ORACLE_SECONDS[role], "startedAt": time.time(),
        "firstFailure": None, "secondaryErrors": [], "allKnownGroupsClosed": True,
        "targetInvoked": False, "wholeOperationExpired": False,
        "originalNativeReceipt": None, "runtimeAcceptance": False, "applicationBuilds": 0,
        "current8acConsumerPromotion": False, "finalNativeTuple": None,
        "wrapperChildrenStarted": 0,
    }
    previous_handlers = {}
    previous_argv = list(sys.argv)
    previous_timer = signal.getitimer(signal.ITIMER_REAL)
    require(previous_timer == (0.0, 0.0), "no_existing_alarm_may_be_replaced")
    primary = None
    started = time.monotonic()
    def interrupt(signum, _frame):
        if signum == signal.SIGALRM:
            record["wholeOperationExpired"] = True
            raise TimeoutError("RUNTIME18_WHOLE_ACTIVE_OPERATION_EXPIRED_" + str(INNER[role]))
        raise InterruptedError("Runtime18 foreground phase interrupted: " + str(signum))
    try:
        for signum in (signal.SIGALRM, signal.SIGTERM, signal.SIGINT):
            previous_handlers[signum] = signal.getsignal(signum)
            signal.signal(signum, interrupt)
        signal.setitimer(signal.ITIMER_REAL, INNER[role])
        # All helper source is pinned before any selected module is loaded.
        for name in OWNER_MODULES:
            require(name not in sys.modules, "native_module_namespace_already_occupied")
            module = types.ModuleType(name)
            module.__file__ = str(CONTROLS / (name + ".py"))
            module.__package__ = ""
            sys.modules[name] = module
            exec(compile(source[name + ".py"], module.__file__, "exec"), module.__dict__)
        target = types.ModuleType("runtime18_exact_selected_phase")
        target.__file__ = str(CONTROLS / controller_name)
        target.__package__ = ""
        exec(compile(source[controller_name], target.__file__, "exec"), target.__dict__)
        native_ref = plan["nativeAdmission"]
        sys.argv = [target.__file__, "--admission", native_ref["path"], "--admission-sha", native_ref["sha256"]]
        if not role.startswith("materialize-"):
            sys.argv += ["--root", str(native_root), "--controller-sha", phase["controllerCommit"],
                         "--slice", role, "--go-jobs", str(phase["goJobs"])]
        record["targetInvoked"] = True
        record["allKnownGroupsClosed"] = role.startswith("materialize-")
        answer = target.main()
        require(answer is None or answer == 0, "original_native_main_did_not_return_successfully")
    except BaseException as exc:
        primary = exc
        record["firstFailure"] = error(exc)
    finally:
        # A one-shot expiry has already propagated through the original73bb
        # BaseException cleanup; never interrupt its cleanup with a second timer.
        signal.setitimer(signal.ITIMER_REAL, 0)
        sys.argv = previous_argv
        record["activeElapsedSeconds"] = time.monotonic() - started
        for signum, previous in previous_handlers.items():
            signal.signal(signum, previous)
    try:
        if record["targetInvoked"]:
            original_ref, actual, closed, success = original_result(original_path, role, plan, plan["nativeController"])
            record["originalNativeReceipt"] = original_ref
            record["allKnownGroupsClosed"] = closed
            original_failure = actual.get("firstFailure")
            if original_failure is not None:
                if record["firstFailure"] is not None and record["firstFailure"] != original_failure:
                    record["secondaryErrors"].append({"phase": "selected-phase-exception", **record["firstFailure"]})
                record["firstFailure"] = original_failure
            require(success and closed and primary is None and not record["wholeOperationExpired"],
                    "actual_original_native_phase_did_not_qualify")
        else:
            require(False, "selected_native_phase_not_invoked")
        require(ref(Path(__file__), 65536) == own and ref(args.plan, 65536) == plan_ref,
                "wrapper_or_plan_changed")
        source_controls()
        require(shutil.disk_usage("/System/Volumes/Data").free >= FLOOR, "original_terminal_floor_unavailable")
        record["status"] = STATUSES[role]
    except BaseException as exc:
        if record["firstFailure"] is None:
            record["firstFailure"] = error(exc)
        elif error(exc) != record["firstFailure"]:
            record["secondaryErrors"].append({"phase": "original-file-only-terminal-qualification", **error(exc)})
    record["finishedAt"] = time.time()
    receipt_ref = None
    try:
        receipt_ref = write_receipt(output / "receipt.json", record)
    except BaseException as exc:
        record["status"] = "FAIL"
        if record["firstFailure"] is None:
            record["firstFailure"] = error(exc)
        else:
            record["secondaryErrors"].append({"phase": "wrapper-exclusive-receipt-write", **error(exc)})
    print(json.dumps({"status": record["status"], "receipt": receipt_ref,
                      "firstFailure": record["firstFailure"],
                      "allKnownGroupsClosed": record["allKnownGroupsClosed"]}, sort_keys=True), flush=True)
    return 0 if record["status"] == STATUSES[role] else 1

if __name__ == "__main__":
    raise SystemExit(main())
