#!/usr/bin/env python3
"""Inactive-by-default V3 input mode for the original owner Release operations.

No old runner/template is modified. The exact original run_phase body is used
with only its sourceMode label changed; its original helpers and all device,
profile lifecycle, signature, archive/export, IPA and ASC checks remain authoritative.
The V3-only profile matcher is explicitly selected and independently pinned.
"""
from __future__ import annotations

import argparse
import fcntl
import hashlib
import json
import os
from pathlib import Path
import platform
import resource
import signal
import stat
import sys
import time
import traceback
import types

sys.dont_write_bytecode = True
ORIGINAL_SHA = "2124a8bd0b835e05e7872c0b0d30e8adae1565e59608610dbcee8ceee0ddf1a7"
CONTRACTS_SHA = "73ba567963ebc07caa4e4438e6bbb6fb434847d7bb1d13966ba87296e3f58a59"
MODE_SHA = "e011ac390bfecce809ea520d0a3ab1b8ecc229426afee0a3e6a648c168fb6a03"
MIB, GIB = 1024**2, 1024**3


def original_module(path):
    path = Path(path)
    if not path.is_absolute() or path.resolve(strict=True) != path:
        raise ValueError("Physical original owner runner required")
    descriptor = os.open(path, os.O_RDONLY | getattr(os, "O_NOFOLLOW", 0))
    try:
        before = os.fstat(descriptor)
        if not stat.S_ISREG(before.st_mode) or before.st_size > 2*MIB:
            raise ValueError("Bounded regular original owner runner required")
        with os.fdopen(descriptor, "rb", closefd=False) as stream:
            value = stream.read(2*MIB+1)
        after, named = os.fstat(descriptor), path.lstat()
        fields = ("st_dev", "st_ino", "st_mode", "st_uid", "st_gid", "st_nlink", "st_size", "st_mtime_ns", "st_ctime_ns")
        if len(value) != before.st_size or not all(getattr(before, key) == getattr(after, key) == getattr(named, key) for key in fields):
            raise ValueError("Original owner control changed during whole read")
    finally:
        os.close(descriptor)
    if hashlib.sha256(value).hexdigest() != ORIGINAL_SHA:
        raise ValueError("Original complete owner runner SHA differs")
    result = types.ModuleType("pinkha_v3_whole_original_owner_runner")
    result.__file__ = str(path)
    exec(compile(value, str(path), "exec"), result.__dict__)
    return result


def selected_profile_contracts(original, mode, request):
    """Select only the reviewed V3 successor; keep the original module intact."""
    original_contracts = original.K
    identity = mode.profile_verifier_identity(request)
    reference = request["profileVerifier"]["contracts"]
    path = Path(__file__).resolve().with_name("v3_release_contracts.py")
    original_contracts.exact_ref(reference, maximum=2*MIB)
    original.require(Path(reference["path"]) == path,
                     "Actual explicit V3 profile-verifier file must be selected")
    selected = original.module(path, identity["sha256"], "v3_selected_release_contracts")
    original.require(selected.ORIGINAL_CONTRACTS_SHA256 == CONTRACTS_SHA
                     and selected.PROFILE_VERIFIER_KIND == identity["kind"],
                     "Selected V3 verifier parent or semantics differ")
    return selected


def execution_types(original, mode, current):
    class CurrentBudget(original.Budget):
        def __init__(self, root, limits, memory):
            super().__init__(root, limits)
            self.memory, self.execution, self.last_memory = memory, None, 0

        def pulse(self, force=False):
            result = super().pulse(force)
            now = time.monotonic()
            if force or now-self.last_memory >= 1:
                current.require(current.available_memory() >= self.memory["minimumHostFreeRAMBytes"],
                                "Current owner host memory floor")
                groups = set() if self.execution is None else (
                    set(self.execution.commands.groups) - self.execution.commands.absent_groups)
                current.require(current.owned_rss(groups) <= self.memory["maximumOwnedProcessRSSBytes"],
                                "Current owner process RSS cap")
                self.last_memory = now
            return result

    class CurrentExecution(original.Execution):
        def bind_environment(self, request):
            super().bind_environment(request)
            original.require(request["sourceMode"] == mode.MODE,
                             "Explicit new current input mode required")
            original.require(os.environ.get("DEVELOPER_DIR") == request["toolchain"]["developerDir"],
                             "Explicit current Release parent developer selection required")
            # The original command transport uses this boolean to enforce its
            # exact current toolchain/environment checks, not to select intake.
            self.application_mode = True
            self.commands.environment.update(DEVELOPER_DIR=request["toolchain"]["developerDir"],
                                             PYTHONDONTWRITEBYTECODE="1")
    return CurrentBudget, CurrentExecution


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--original-source", required=True, type=Path)
    parser.add_argument("--request", required=True, type=Path)
    parser.add_argument("--request-sha256", required=True)
    args = parser.parse_args()
    original = original_module(args.original_source / "Tools/OwnerRelease/run_owner_release.py")
    K = original.module(args.original_source / "Tools/OwnerRelease/release_contracts.py", CONTRACTS_SHA,
                        "v3_original_release_contracts")
    original_contracts = K
    original.K = K
    request_raw = K.read(K.physical(args.request), 32*MIB)
    original.require(hashlib.sha256(request_raw).hexdigest() == args.request_sha256,
                     "Exact current activation request differs")
    request = K.ready_request(json.loads(request_raw))  # ready=false refuses before output/locks/children.
    mode_path = Path(__file__).resolve().with_name("v3_release_mode.py")
    mode = original.module(mode_path, MODE_SHA, "pinkha_explicit_v3_release_mode")
    K = selected_profile_contracts(original, mode, request)
    original.K = K  # Explicit V3 selection; no original module or caller is patched.
    application = original.module(args.original_source / "Tools/OwnerRelease/release_application_inputs.py",
                                  mode.APPLICATION_SHA, "v3_original_application_methods")
    mode.validate_request(original, application, request)
    source_original = K.physical(args.original_source, directory=True)
    loaded = mode.load_inputs(original, source_original, request)
    product, current, modules, _pairing = loaded
    mode.validate_local_profile_claim(K, K.json_ref(request["ownerProof"]["qualification"], maximum=16*MIB),
                                     request, product["sourceCommit"])
    original.require(platform.system() == "Darwin" and platform.machine() == "arm64"
                     and os.getuid() == 501 and os.getgid() == 20 and os.environ.get("SSH_CONNECTION"),
                     "Existing actual pinned-SSH normal-m1 Apple Silicon session required")
    source = K.physical(request["source"]["root"], directory=True)
    root = Path(request["outputRoot"])
    original.require(root.is_absolute() and not root.exists() and root.parent.resolve(strict=True) == root.parent
                     and root.name.startswith("pinkha-owner-release-"), "Fresh owned original Release namespace required")
    original.require(not root.is_relative_to(source) and not root.is_relative_to(source_original),
                     "Release evidence must not modify either source checkout")
    K.exact_ref(request["controls"]["releaseRunner"], maximum=2*MIB)
    original.require(Path(request["controls"]["releaseRunner"]["path"]) == Path(__file__).resolve(),
                     "Actual current source-controlled runner must be selected")
    K.exact_ref(request["controls"]["v3Mode"], maximum=2*MIB)
    original.require(request["controls"]["v3Mode"]["sha256"] == MODE_SHA
                     and Path(request["controls"]["v3Mode"]["path"]) == mode_path,
                     "Explicit current input-mode source binding differs")
    if request["phase"] == "asc-internal-delivery":
        post = original.module(args.original_source / "Tools/OwnerRelease/asc_internal_delivery.py",
                               original.POST_UPLOAD_SHA, "v3_original_internal_delivery")
        post.selection(request)
        original.require(post.release_binding(request) == original.binding(request)
                         == request["postUpload"]["releaseBindingSHA256"], "Original complete current Release binding differs")
    limits, memory = request["limits"], request["v3MemoryLimits"]
    fresh = original.shutil.disk_usage(root.parent).free
    required = limits["liveFloorBytes"] + limits["concurrentReserveBytes"] + limits["ownedGrowthBytes"]
    original.require(fresh >= required, "Current Release does not fit the original disk admission")
    original.require(current.available_memory() >= memory["minimumHostFreeRAMBytes"] + memory["maximumOwnedProcessRSSBytes"],
                     "Current Release does not fit the actual peer/OS memory admission")
    os.umask(0o077)
    root.mkdir(mode=0o700)
    (root / "temporary").mkdir(mode=0o700)
    Budget, Execution = execution_types(original, mode, current)
    budget = Budget(root, limits, memory)
    owner = original.module(request["controls"]["owner"]["path"], original.OWNER_SHA, "v3_original73bb_owner")
    execution = Execution(owner, budget, root, source)
    budget.execution = execution
    execution.application_module = application
    execution.bind_environment(request)
    execution.v3_loaded, execution.v3_built = loaded, None
    phase, projection = mode.project_original_phase(original,
        lambda execution, request: mode.admit(original, execution, request),
        lambda execution, request: mode.preflight(original, execution, request),
        lambda execution, request: mode.build_settings(original, execution, request))
    receipt = {"schema": "pinkha-owner-release-phase-receipt-v1", "status": "FAIL", "phase": request["phase"],
        "sourceMode": mode.MODE, "bindingSHA256": original.binding(request), "archiveSigningAcceptance": False,
        "testFlightProcessingAccepted": False, "publicAppStoreSubmission": False, "sourceUnchanged": False, "commands": []}
    receipt["request"] = original.write(root / "request.original.json", request_raw)
    receipt["controller"] = original.write(root / "run_v3_owner_release.original.py", K.read(Path(__file__), 2*MIB))
    receipt["contracts"] = original.write(root / "v3_release_contracts.selected.py", K.read(Path(K.__file__), 2*MIB))
    receipt["originalContracts"] = original.write(root / "release_contracts.original.py",
        K.read(Path(original_contracts.__file__), 2*MIB))
    receipt["profileVerifier"] = mode.profile_verifier_identity(request)
    receipt["originalOwnerRunner"] = original.write(root / "run_owner_release.original.py", K.read(Path(original.__file__), 2*MIB))
    receipt["currentInputMode"] = original.write(root / "v3_release_mode.original.py", K.read(mode_path, 2*MIB))
    receipt["originalPhaseProjection"] = projection
    locks = []
    def cancelled(number, frame):
        execution.commands.cancelled = True
        raise KeyboardInterrupt("Owned current Release phase cancelled: " + str(number))
    previous = {number: signal.signal(number, cancelled) for number in (signal.SIGTERM, signal.SIGINT)}
    resource.setrlimit(resource.RLIMIT_FSIZE, (limits["maxFileBytes"], limits["maxFileBytes"]))
    try:
        budget.pulse(force=True)
        for name in original.LOCKS:
            path = Path(name)
            before = original.metadata(path)
            original.require(stat.S_ISREG(before["st_mode"]) and before["st_uid"] == 501
                             and before["st_gid"] == 20 and before["st_size"] == 0,
                             "Original lock identity/shape required")
            descriptor = os.open(path, os.O_RDWR | getattr(os, "O_NOFOLLOW", 0))
            try:
                fcntl.flock(descriptor, fcntl.LOCK_EX | fcntl.LOCK_NB)
            except BaseException:
                os.close(descriptor)
                raise
            locks.append((path, descriptor, before))
        phase(execution, request, receipt)
    except BaseException as error:
        receipt["status"] = "FAIL"
        receipt["firstFailure"] = {"type": type(error).__name__, "message": str(error), "traceback": traceback.format_exc()}
    finally:
        receipt["commands"] = execution.rows
        receipt["cleanup"] = original.closure(execution)
        if execution.v3_built is not None:
            try:
                execution.v3_product_shared.product_integrity(execution.v3_built)
                receipt["currentDebugProductsUnchanged"] = True
            except BaseException as error:
                receipt["status"] = "FAIL"
                receipt["currentProductIntegrityError"] = {"type": type(error).__name__, "message": str(error)}
        receipt["locks"] = []
        for path, descriptor, before in reversed(locks):
            try:
                after = original.metadata(path)
                original.require(before == after, "Existing lock metadata changed")
                receipt["locks"].append({"path": str(path), "before": before, "after": after, "unchanged": True})
            except BaseException as error:
                receipt["cleanup"]["status"] = "FAIL"
                receipt["locks"].append({"path": str(path), "error": str(error)})
            finally:
                fcntl.flock(descriptor, fcntl.LOCK_UN)
                os.close(descriptor)
        for number, handler in previous.items():
            signal.signal(number, handler)
        if receipt["cleanup"]["status"] != "PASS":
            receipt["status"] = "FAIL"
        receipt["knownGroupsClosed"] = receipt["cleanup"]["status"] == "PASS"
        receipt["durationSeconds"] = time.monotonic()-budget.start
        receipt["minimumFreeBytes"], receipt["lastOwnedAllocatedBytes"] = budget.minimum, budget.allocated
        receipt["freeBytesAfter"] = original.shutil.disk_usage(root).free
        try:
            receipt["terminalResolvedLockOriginal"] = original.write(root / "terminal-resolved-lock.original.json",
                                                                     K.read(source / K.LOCK_PATH, 4*MIB))
        except BaseException as error:
            receipt["terminalLockRetentionError"] = {"type": type(error).__name__, "message": str(error)}
            receipt["status"] = "FAIL_TERMINAL_LOCK_RETENTION"
        receipt["archiveSigningAcceptance"] = receipt["status"] == "PASS_OWNER_RELEASE_LOCAL_ARCHIVE_AND_IPA"
        receipt["allArtifactsRetained"] = True
        reference = original.write(root / "receipt.json", receipt)
        print(json.dumps({"status": receipt["status"], "receipt": reference,
                          "knownGroupsClosed": receipt["knownGroupsClosed"]}), flush=True)
    return 0 if receipt["status"] in ("PASS_OWNER_RELEASE_LOCAL_ARCHIVE_AND_IPA", "PASS_OWNER_RELEASE_ASC_VALIDATION",
        "UPLOAD_AND_STATUS_COMMANDS_EXIT0_ROOT_PROCESSING_QUALIFICATION_PENDING", "PASS_OWNER_RELEASE_INTERNAL_TESTFLIGHT") else 1


if __name__ == "__main__":
    raise SystemExit(main())
