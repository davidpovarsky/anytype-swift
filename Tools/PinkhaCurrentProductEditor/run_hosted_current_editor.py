#!/usr/bin/env python3
"""Run only original editor methods against one genuinely qualified current App/UI build.

Two sequential two-cell jobs form one device-family window. There is no compiler,
resolver, native generator, simulator installer, existing-account adoption or Mac
lock emulation. Root must bind actual products and one inactive request first.
"""
from __future__ import annotations
import sys
sys.dont_write_bytecode = True
import argparse
import hashlib
import json
import os
from pathlib import Path
import re
import shutil
import signal
import time
import traceback
import uuid
from types import SimpleNamespace
from hosted_editor_context import (
    require, decode, sha, physical, stable, write, put, environment, request_input,
    safe_environment, mac_memory, PREFIX, FLOOR, RESERVE, MIB, GIB, PROTECTED, application_control_rows,
    bind_product_environment)
import hosted_editor_inputs as inputs
from hosted_editor_originals import Originals
from hosted_editor_profile import RuntimeBindings
from hosted_editor_runtime import (
    HostedBudget, HostedCommands, reference, clone_current_products, qualify_fixture, actual_toolchain)
import current_editor_admission as admission

SUCCESS = "PASS_ORIGINAL_EDITOR_TWO_CELLS_VISUAL_PENDING"
MINIMUM_CELL_SECONDS = 5940

def fault(error):
    return {"type": type(error).__name__, "message": str(error)}

def signal_failure(number, _frame):
    raise InterruptedError("Hosted original owner interrupted by signal " + str(number))

def deadline_failure(number, _frame):
    raise TimeoutError("Explicit hosted phase or cleanup deadline")

def allocation_envelope(request):
    p = request["resources"]
    basis = p["allocationBasis"]
    keys = ("originalPackedArtifacts", "originalExpandedEvidence", "originalInnerProductsArchive",
            "completeProductsAndTwoClones", "twoOwnedSimulatorCaps", "twoXCResultAndAttachmentCaps",
            "twoPrivateWitnessCaps", "sourceAndControlCap", "receiptAndTransportCap")
    require(set(basis) == set(keys) and all(type(basis[k]) is int and basis[k] > 0 for k in keys),
            "Exact complete source/product/runtime allocation envelope is unbound")
    artifacts = request["inputs"]["artifacts"]
    require(basis["originalPackedArtifacts"] >= sum(r["download"]["bytes"] for r in artifacts.values()) + 2 * MIB,
            "All two original ZIPs plus bounded continuation must fit")
    expanded = sum(row.get("bytes", 0) for r in artifacts.values() for row in r["members"])
    require(basis["originalExpandedEvidence"] + basis["originalInnerProductsArchive"] >= expanded,
            "Complete original member retention must fit")
    require(basis["twoPrivateWitnessCaps"] >= 2 * 200 * 16 * MIB,
            "Original complete private witness maximum must remain accounted")
    require(basis["sourceAndControlCap"] >= 64 * MIB and basis["receiptAndTransportCap"] >= 64 * MIB,
            "Original controls, cloned source, receipts and transition allowance required")
    require(sum(basis.values()) == p["maximumOwnedBytes"], "Declared whole owned cap arithmetic differs")
    require(p["inputSeconds"] == 1800 and p["minimumCellSeconds"] == MINIMUM_CELL_SECONDS
            and p["allocationFactsAreActualProductsAndExplicitRuntimeCaps"] is True,
            "Explicit full original-time and allocation scope required")
    return sum(basis.values())

def retained_controls(request, controls, pulse):
    result = {}
    for name, row in request["controlFiles"].items():
        path = controls / name
        stable(path, row, pulse, 2 * MIB, keep=False)
        m = path.lstat()
        result[name] = {"reference": {"path": str(path), **row},
                       "metadata": {k: str(getattr(m, k)) for k in admission.STAT_FIELDS}}
    repository_root = physical(controls.parent.parent, True)
    require(controls == repository_root / PREFIX, "Exact editor namespace root required")
    for name, row in application_control_rows(request).items():
        path = repository_root / name
        data = stable(path, row, pulse, 2 * MIB)
        require(admission.git_blob(data) == row["gitBlob"], "Shared Application admission source changed")
        m = path.lstat()
        require(name not in result, "Repeated executing control identity")
        result[name] = {"reference": {"path": str(path), **row},
                       "metadata": {k: str(getattr(m, k)) for k in admission.STAT_FIELDS}}
    return result

def make_commands(owner, budget_module, budget, lifecycle, root, context, name, source, devices, selection=None):
    calls = budget_module.Calls(owner, root, budget)
    adapter = HostedCommands(calls, budget, context, name, source, devices, selection)
    return lifecycle.CommandAdmission(adapter, fault)

def inspect(args):
    context = environment(defer_developer=True)
    controls_source = physical(Path(context["workspace"]) / "controls-source", True)
    require(Path(__file__).resolve() == controls_source / PREFIX / "run_hosted_current_editor.py",
            "Exact executing isolated controls path required")
    request, raw, _ = request_input(args.request, controls_source)
    context = bind_product_environment(context, request)
    require(context["job"] == "editor_en", "Only first job may prepare the workflow source output")
    value = request["appSource"]["commit"]
    out = Path(os.environ["GITHUB_OUTPUT"])
    require(out.is_absolute() and out.parent.is_dir() and re.fullmatch(r"[0-9a-f]{40}", value),
            "Exact safe immutable source output")
    with out.open("a") as stream:
        stream.write("app-source=" + value + "\n")
        stream.write("family=" + request["family"] + "\n")
    print(json.dumps({"status": "REVIEWED_REQUEST_ONLY_NO_PRODUCT_OR_RUNTIME",
        "requestSHA256": sha(raw), "appSource": value, "family": request["family"],
        "workflowSourceCommit": context["workflowSourceCommit"], "childrenStarted": 0}), flush=True)
    return 0

def run(args):
    context = environment(defer_developer=True)
    controls_source = physical(Path(context["workspace"]) / "controls-source", True)
    controls = physical(controls_source / PREFIX, True)
    require(Path(__file__).resolve() == controls / "run_hosted_current_editor.py",
            "Exact executing isolated controls path required")
    request, request_raw, _ = request_input(args.request, controls_source)
    context = bind_product_environment(context, request)
    language = "en" if context["job"] == "editor_en" else "he"
    require(args.language == language, "Exact job/language role required")
    fixture = physical(Path(context["workspace"]) / "app-source", True)
    require(fixture != controls_source, "Original fixture checkout and workflow controls must be distinct")
    root = Path(context["runnerTemp"]) / (
        "pinkha-current-editor-" + context["runID"] + "-" + context["runAttempt"] + "-" + context["job"])
    require(root.parent.resolve() == root.parent and not os.path.lexists(root), "Fresh exclusive hosted owner root")
    maximum = allocation_envelope(request)
    memory = mac_memory()
    free = shutil.disk_usage(root.parent).free
    numbers = {"freeBytes": free, "requiredFreeBytes": FLOOR + RESERVE + maximum,
               "memory": memory, "requiredMemoryBytes": request["resources"]["memoryAdmissionBytes"],
               "liveFloorBytes": FLOOR, "concurrentReserveBytes": RESERVE, "maximumOwnedBytes": maximum,
               "at": time.time(), "artifactDownloads": 0}
    print(json.dumps({"numericAdmission": numbers}, sort_keys=True), flush=True)
    require(free >= numbers["requiredFreeBytes"] and memory["availableBytes"] >= numbers["requiredMemoryBytes"],
            "Fresh whole current-product hosted admission refused before artifact download")
    originals = Originals(fixture, controls)
    budget_module = originals.selected("hosted_editor_original_budget", "basis/mounted_runner.original.py",
        ("Budget", "DiskGuard", "Calls"), bindings={"require": require, "FLOOR": FLOOR, "RESERVE": RESERVE})
    original_budget = budget_module.Budget(root, request["resources"])
    budget = HostedBudget(original_budget, context)
    root.mkdir(mode=0o700)
    (root / "evidence").mkdir(mode=0o700)
    budget.owned.extend([controls_source, fixture])
    owner_ref = write(root / "owner.json", {
        **context, "rootWindow": request["rootWindow"], "family": request["family"], "language": language,
        "requestSHA256": sha(request_raw), "ownerKind": "O_EXCL_SAME_RUN_JOB_DIRECTORY",
        "cancelInProgress": False, "startedAt": time.time(),
        "maximumActiveSeconds": 14400, "maximumCleanupSeconds": 600,
        "maximumCommands": 128, "windowMaximumCommands": 256, "windowMaximumSeconds": 30000}, budget.pulse)
    write(root / "evidence/request.original.json", request, budget.pulse)
    write(root / "evidence/numeric-admission.json", numbers, budget.pulse)
    write(root / "evidence/context.json", context, budget.pulse)
    outcome = {"schema": "pinkha-current-product-editor-hosted-execution-v1", "status": "FAIL",
        "runID": context["runID"], "runAttempt": context["runAttempt"], "job": context["job"],
        "workflowSourceCommit": context["workflowSourceCommit"], "appSource": request["appSource"],
        "rootWindow": request["rootWindow"], "family": request["family"], "language": language,
        "owner": owner_ref, "startedAt": time.time(), "cells": [], "errors": [],
        "compilerInvocations": 0, "packageResolution": 0, "nativeGeneration": 0,
        "physicalDeviceAccepted": False, "fullCThroughFOrT2ThroughT6Accepted": False,
        "nativeHTTPAcceptanceReplayed": False, "sdkOwnerAcceptanceReplayed": False,
        "visualReview": "PENDING", "performanceBenchmark": False,
        "hostedEphemeralSimulatorLifetime": True, "existingSimulatorsModified": False,
        "originalPrivateReceiptDescribesPreUploadRetention": True,
        "privateEvidenceWillBePreservedByPrivateRepositoryArtifactAction": True}
    current = None
    before_controls = None
    prior = None
    outer_commands = None
    lifecycle = None
    completed = False
    for number in (signal.SIGTERM, signal.SIGINT):
        signal.signal(number, signal_failure)
    signal.signal(signal.SIGALRM, deadline_failure)
    signal.setitimer(signal.ITIMER_REAL, max(1, budget.deadline - time.monotonic()))
    try:
        budget.pulse("initial-owned-source-and-root")
        before_controls = retained_controls(request, controls, budget.pulse)
        write(root / "evidence/control-source-before.json", before_controls, budget.pulse)
        inputs.configure(root, budget.pulse, min(budget.deadline, time.monotonic() + request["resources"]["inputSeconds"]))
        if language == "he":
            prior, original = inputs.previous_window(
                request, os.environ.get("PINKHA_PRIOR_ARTIFACT_ID"), os.environ.get("PINKHA_PRIOR_ARTIFACT_SHA256"))
            outcome["precedingWindow"] = original
        else:
            require(not os.environ.get("PINKHA_PRIOR_ARTIFACT_ID")
                    and not os.environ.get("PINKHA_PRIOR_ARTIFACT_SHA256"), "First job has no predecessor")
        owner_pin = request["productContract"]["controls"]["owner"]
        owner_path = controls_source / owner_pin["repositoryPath"]
        owner = admission.load_control(dict(owner_pin, path=str(owner_path)), admission.OWNER_SHA,
                                       "hosted_editor_materialization_original73bb", budget.pulse)
        contract_ref, materialization_ref = inputs.materialize(request, controls_source, fixture, root, owner)
        outcome["materialization"] = materialization_ref
        removed = safe_environment()
        outcome["credentialEnvironmentRemovedBeforeAnyChild"] = removed
        inputs.DEADLINE = time.monotonic()
        current = admission.admit(contract_ref["path"], contract_ref["sha256"], budget.pulse)
        require(current["receipt"]["sourceCommit"] == request["appSource"]["commit"]
                and current["receipt"]["sourceTree"] == request["appSource"]["tree"],
                "Genuine actual compiled product source differs")
        write(root / "evidence/complete-current-product-admission.json", current["proof"], budget.pulse)
        lifecycle = originals.selected("hosted_editor_original_lane_execution", "basis/warm_run.original.py",
            ("CommandAdmission", "retain_receipt", "verify_created_device", "execute_lane",
             "lane_summary", "include_lane_cleanup"),
            bindings={"require": require, "LANES": ("editor",), "admission": SimpleNamespace(ref=reference)})
        outer_commands = make_commands(current["owner"], budget_module, budget, lifecycle, root,
                                       context, "job", fixture, set())
        # Pure original helpers are needed for runtime inventory parsing and source proofs.
        originals.install()
        source_before = qualify_fixture(fixture, current, outer_commands, budget)
        runtime, devices, initial, toolchain = actual_toolchain(
            current, outer_commands, originals, request["runtime"])
        outer_commands.original.initial_devices.update(value.lower() for value in initial)
        write(root / "evidence/fresh-current-toolchain-runtime.json", toolchain, budget.pulse)
        write(root / "evidence/fixture-source-before.json", source_before, budget.pulse)
        # The job originals are closed before a fresh isolated copy of their module
        # names is installed for each cell; budget/lifecycle objects remain retained.
        originals.close()
        for appearance in ("light", "dark"):
            require(budget.blocked is None and outer_commands.is_open, "No later cell after unresolved ownership")
            require(budget.deadline - time.monotonic() >= MINIMUM_CELL_SECONDS + 30,
                    "Full remaining original cell time envelope does not fit")
            budget.pulse("next-cell-admission")
            cell_id = request["family"] + "-" + language + "-" + appearance
            cell_root = root / "cells" / cell_id
            cell_root.mkdir(parents=True, mode=0o700)
            (cell_root / "evidence").mkdir(mode=0o700)
            cell_originals = Originals(fixture, controls).install()
            cell_owner = admission.load_control(
                current["contract"]["controls"]["owner"], admission.OWNER_SHA,
                "hosted_editor_original73bb_" + cell_id.replace("-", "_"), budget.pulse)
            nonce = uuid.uuid4().hex
            selected = dict(request["selection"], ownedName="F-Combined-" + nonce + "-editor",
                deviceType=devices[request["family"]]["identifier"], runtime=runtime["identifier"],
                deviceLanguage="he" if language == "en" else "en",
                deviceLocale="he_IL" if language == "en" else "en_US", appearance=appearance, clonedApp=None)
            commands = make_commands(cell_owner, budget_module, budget, lifecycle, cell_root, context,
                                     cell_id, fixture, initial, selected)
            actual = None
            cell_record = {"id": cell_id, "status": "FAIL", "startedAt": time.time()}
            try:
                built, app = clone_current_products(current, cell_root, commands, cell_owner)
                selected["clonedApp"] = str(app)
                bindings = RuntimeBindings(cell_originals, commands, current, request["selection"], context, built)
                cell_originals.configure_runtime(runtime=runtime, bundle_id="io.anytype.app")
                binding = {"sourceSHA": current["receipt"]["sourceCommit"], "runID": context["runID"],
                           "runAttempt": context["runAttempt"], "nonce": nonce}
                settings = {"sourceRoot": str(fixture), "deviceType": selected["deviceType"],
                            "deviceFamily": request["family"], "appLanguage": language, "appearance": appearance}
                startup = bindings.startup_admission(settings, binding, contract_ref)
                write(cell_root / "evidence/admission.json", startup, budget.pulse)
                write(cell_root / "evidence/runtime-source-binding.json", bindings.proof, budget.pulse)
                consumer = bindings.host.Consumer(cell_root, startup, commands, built, app,
                                                   cell_originals.helpers, binding)
                consumer.profile_bindings = bindings
                actual = lifecycle.execute_lane(consumer, "editor", cell_originals, {},
                                                runtime, devices[request["family"]])
                summary = lifecycle.lane_summary(cell_root / "evidence/lanes/editor", cell_originals, execution=actual)
                cleanup = cell_originals.host_functions.observe_owned_groups(commands)
                lifecycle.include_lane_cleanup(cleanup, {"editor": summary})
                cell_record.update(status=actual["status"], summary=summary, cleanup=cleanup,
                    originalExecution=reference(cell_root / "evidence/lanes/editor/execution.json"),
                    freshCreatedDevices=commands.original.created, originalMethodsUnchanged=True)
                require(actual["status"] == "PASS_ORIGINAL_EDITOR_PREPARATION_AND_FOUR_UI_METHODS_VISUAL_PENDING"
                        and summary["qualifiedPreparationMethods"] == 1 and summary["qualifiedEditorUIMethods"] == 4
                        and cleanup["status"] == "PASS" and commands.is_open,
                        "Original cell execution or cleanup failed")
                bindings.unchanged()
                require(cell_originals.stage_result_writes.first_failure is None, "Original stage failure remained latched")
            except BaseException as error:
                cell_record.setdefault("firstFailure", (actual or {}).get("firstFailure") or commands.first_exception or fault(error))
                cell_record["status"] = "FAIL"
                raise
            finally:
                cell_record["finishedAt"] = time.time()
                cell_record["ownedCommandGroups"] = list(commands.groups)
                cell_record["allKnownGroupsClosed"] = set(commands.groups) <= set(commands.absent_groups)
                cell_record["createdBeforeConsumerReturn"] = commands.original.created
                cell_record["originalControlProof"] = cell_originals.proof
                outcome["cells"].append(cell_record)
                try:
                    write(cell_root / "evidence/cell-terminal.json", cell_record,
                          lambda role: budget.pulse(role, cleanup=True))
                except BaseException as error:
                    outcome["errors"].append({"phase": "cell-terminal-retention", **fault(error)})
                cell_originals.close()
            require(not outcome["errors"], "A prior original evidence-retention failure blocks another cell")
        require(len(outcome["cells"]) == 2 and all(row["status"].startswith("PASS_") for row in outcome["cells"]),
                "Both exact original cells required")
        require(all(a.is_open for a in budget.adapters), "Every actual original command group must be closed")
        # New label namespace, same read-only source predicate; no command repeats.
        final_owner = admission.load_control(current["contract"]["controls"]["owner"], admission.OWNER_SHA,
                                            "hosted_editor_final_original73bb", budget.pulse)
        final_root = root / "final-check"; final_root.mkdir(mode=0o700)
        final_commands = make_commands(final_owner, budget_module, budget, lifecycle, final_root,
                                      context, "final", fixture, initial)
        require(qualify_fixture(fixture, current, final_commands, budget) == source_before,
                "Original complete fixture source changed")
        for item in current["built"].values():
            require(current["owner"].inventory(item["products"]) == item["inventory"],
                    "Original complete App/UI products changed")
        outcome["originalCustodyAfter"] = current["custody"].recheck()
        after_controls = retained_controls(request, controls, budget.pulse)
        require(after_controls == before_controls, "Executing source bytes or metadata changed")
        write(root / "evidence/control-source-after.json", after_controls, budget.pulse)
        completed = True
        outcome["status"] = SUCCESS
    except BaseException as error:
        outcome.setdefault("firstFailure", next((row.get("firstFailure") for row in outcome["cells"]
                                                if row.get("firstFailure")), None) or fault(error))
        if outcome["firstFailure"] != fault(error):
            outcome["laterFailure"] = fault(error)
        outcome["status"] = "FAIL"
    finally:
        # No historical group is signalled or re-probed here. Every child is
        # already the original Commands.run owner's responsibility.
        signal.setitimer(signal.ITIMER_REAL, max(1, budget.cleanup_deadline - time.monotonic()))
        outcome["finishedAt"] = time.time()
        outcome["activeAndCleanupSeconds"] = time.monotonic() - budget.started
        outcome["commands"] = budget.direct
        outcome["commandBudget"] = budget.command_rows
        outcome["allKnownGroupsClosed"] = all(set(a.groups) <= set(a.absent_groups) for a in budget.adapters)
        outcome["unresolvedOwner"] = budget.blocked
        outcome["maximumAllocatedBytes"] = budget.max_allocated
        outcome["minimumFreeBytes"] = budget.minimum
        outcome["minimumMemoryAvailableBytes"] = budget.minimum_memory
        outcome["actualMemoryObservations"] = budget.memory_observations
        outcome["allOriginalProductsAndSourcesRequalified"] = completed
        outcome["qualifiedPreparations"] = sum(row.get("summary", {}).get("qualifiedPreparationMethods", 0)
                                                 for row in outcome["cells"] if row["status"].startswith("PASS_"))
        outcome["qualifiedUIMethods"] = sum(row.get("summary", {}).get("qualifiedEditorUIMethods", 0)
                                              for row in outcome["cells"] if row["status"].startswith("PASS_"))
        if (outcome["errors"] or not outcome["allKnownGroupsClosed"] or budget.blocked is not None
                or outcome["activeAndCleanupSeconds"] > 15000):
            outcome["status"] = "FAIL"
        if prior is not None:
            outcome["combinedWindowCommands"] = prior["commands"] + budget.direct
            outcome["combinedWindowActiveAndCleanupSeconds"] = prior["activeAndCleanupSeconds"] + outcome["activeAndCleanupSeconds"]
            if (outcome["combinedWindowCommands"] > 256 or outcome["combinedWindowActiveAndCleanupSeconds"] > 30000):
                outcome["status"] = "FAIL"
                outcome["errors"].append({"phase": "combined-window", "error": "Original four-cell aggregate bound exceeded"})
        try:
            receipt = write(root / "evidence/job-receipt.json", outcome, lambda role: budget.pulse(role, cleanup=True))
            if outcome["status"] == SUCCESS:
                continuation = {key: outcome[key] for key in (
                    "status", "runID", "runAttempt", "job", "workflowSourceCommit", "appSource",
                    "rootWindow", "family", "language", "commands", "activeAndCleanupSeconds",
                    "allKnownGroupsClosed", "qualifiedPreparations", "qualifiedUIMethods")}
                continuation.update(schema="pinkha-current-product-editor-hosted-continuation-v1",
                    originalJobReceipt=receipt, cellIDs=[row["id"] for row in outcome["cells"]],
                    visualReview="PENDING", fullMatrixAccepted=False)
                write(root / "continuation/continuation.json", continuation,
                      lambda role: budget.pulse(role, cleanup=True))
            print(json.dumps({"status": outcome["status"], "receipt": receipt,
                "firstFailure": outcome.get("firstFailure"), "allKnownGroupsClosed": outcome["allKnownGroupsClosed"],
                "commands": budget.direct, "compilerInvocations": 0}, sort_keys=True), flush=True)
        except BaseException as error:
            outcome["status"] = "FAIL"
            print(json.dumps({"status": "FAIL_TERMINAL_RETENTION", "originalFailure": outcome.get("firstFailure"),
                              "retentionFailure": fault(error), "allKnownGroupsClosed": outcome["allKnownGroupsClosed"]}), flush=True)
        originals.close()
        signal.setitimer(signal.ITIMER_REAL, 0)
    return 0 if outcome["status"] == SUCCESS else 1

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--request", type=Path, required=True)
    parser.add_argument("--language", choices=("en", "he"), default="en")
    parser.add_argument("--inspect-request", action="store_true")
    args = parser.parse_args()
    return inspect(args) if args.inspect_request else run(args)

if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except Exception as error:
        print(json.dumps({"status": "FAIL_ADMISSION_OR_SETUP", "failure": fault(error),
                          "compilerInvocations": 0, "traceback": traceback.format_exc()}), flush=True)
        raise SystemExit(1)
