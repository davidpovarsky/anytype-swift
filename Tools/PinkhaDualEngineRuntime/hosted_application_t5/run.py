#!/usr/bin/env python3
"""Original fresh T5 plans on genuine prebuilt current Application products.

This is a separately admitted current-origin consumer. Legacy same-job routes,
Swift tests, assertions, original per-lane owners and cleanup bodies stay whole.
Root alone binds an actual product/allocation request. No compilation occurs.
"""
from __future__ import annotations
import sys
sys.dont_write_bytecode = True
import argparse
import ast
import copy
import json
import os
from pathlib import Path
import re
import shutil
import signal
import time
import types
import uuid
COMMON_DIRECTORY = Path(__file__).resolve().parents[3] / "Tools/PinkhaDualEngineRuntime/hosted_application_components"
if not COMMON_DIRECTORY.is_dir() or COMMON_DIRECTORY.resolve() != COMMON_DIRECTORY:
    raise ValueError("Exact installed Common directory required")
sys.path.insert(0, str(COMMON_DIRECTORY))
import t5_context as C
import application_admission as A
import materialize as M
import current_native_ui_materialize as N
import t5_profile as P
import t5_originals
import publication
from t5_bridge import T5Commands, consumer_type, crypto_pulse
from execution import (DescriptorShared, HostedBudget, HostedCommands, reference,
                       clone_current_products, qualify_fixture, actual_toolchain)

SUCCESS = "PASS_ORIGINAL_FRESH_T5_WITH_ENCRYPTED_CUSTODY_RESTORE_PENDING"
ORIGINALS = "Tools/PinkhaDualEngineRuntime/hosted_core13/originals.py"
BUDGET = "Tools/PinkhaCurrentProductEditor/basis/mounted_runner.original.py"
STAT_FIELDS = ("st_dev", "st_ino", "st_mode", "st_uid", "st_gid", "st_nlink", "st_size", "st_mtime_ns", "st_ctime_ns")

def fault(error):
    return {"type": type(error).__name__, "message": str(error)}


def interrupted(number, _frame):
    raise InterruptedError("Current component owner interrupted: " + str(number))


def deadline(number, _frame):
    raise TimeoutError("Current component original phase/cleanup deadline")


def allocation_envelope(request):
    policy, facts = request["resources"], request["allocationEvidence"]
    basis = policy["allocationBasis"]
    keys = ("originalPackedArtifacts", "originalExpandedEvidence", "originalInnerProductsArchive",
            "completeProductsAndOneClone", "ownedSimulatorCaps", "xcresultAndAttachmentCaps",
            "privateWitnessCaps", "sourceAndControlCap", "receiptAndTransportCap", "currentNativeUIInputs",
            "encryptedPrivateCustody")
    C.require(set(basis) == set(keys) and all(type(basis[k]) is int and basis[k] >= 0 for k in keys),
              "Complete actual product plus explicit runtime allocation caps are unbound")
    artifacts = request["inputs"]["artifacts"]
    C.require(set(artifacts) == {"appEvidence", "appProducts"}
              and facts["artifactIdentities"] == {k:r["download"] for k,r in artifacts.items()},
              "Allocation evidence must name both actual original artifact identities")
    C.require(basis["originalPackedArtifacts"] >= sum(r["download"]["bytes"] for r in artifacts.values())
              and basis["originalExpandedEvidence"] + basis["originalInnerProductsArchive"]
                  >= sum(x.get("bytes", 0) for r in artifacts.values() for x in r["members"]),
              "All whole packed and expanded originals must fit")
    n = len(request["scope"]["lanes"])
    C.require(facts["retainedOwnedSimulatorCount"] == n and facts["completeProductCopies"] == 2
              and type(facts["observedCompleteProductsAllocatedBytes"]) is int
              and facts["observedCompleteProductsAllocatedBytes"] > 0
              and isinstance(facts["productAllocationOriginal"], dict)
              and basis["completeProductsAndOneClone"] >= 2*facts["observedCompleteProductsAllocatedBytes"],
              "Whole original product plus one full clone and all retained devices must be budgeted")
    C.require(basis["ownedSimulatorCaps"] >= n*4*C.GIB
              and basis["xcresultAndAttachmentCaps"] >= n*2*C.GIB
              and basis["privateWitnessCaps"] >= n*200*16*C.MIB
              and basis["sourceAndControlCap"] >= C.GIB and basis["receiptAndTransportCap"] >= 64*C.MIB,
              "Original per-lane simulator/result/private witness and source caps cannot be omitted")
    if request["scope"]["currentNativeUIRequired"]:
        native=request["nativeUIInputs"]
        native_bytes=facts["observedNativeUIProductsAllocatedBytes"]
        C.require(type(native_bytes) is int and native_bytes > 0
                  and isinstance(facts["currentNativeUIAllocationOriginal"], dict)
                  and facts["nativeUIArtifactIdentities"] == {k:r["download"] for k,r in native["artifacts"].items()},
                  "Separate genuine third-product inputs need their own exact retained allocation")
        native_minimum=(sum(r["download"]["bytes"] for r in native["artifacts"].values())
            + sum(x.get("bytes",0) for r in native["artifacts"].values() for x in r["members"])
            + sum(x["bytes"] for x in native["custody"] if x["mechanism"] == "primary-source")
            + native_bytes + 64*C.MIB)
        C.require(basis["currentNativeUIInputs"] >= native_minimum,
                  "Both original NativeUI archives, complete members, one product family and custody must fit")
    else:
        C.require(basis["currentNativeUIInputs"] == 0 and facts["currentNativeUIAllocationOriginal"] is None,
                  "Core13 has no third-product admission or allocation claim")
    C.require(n == 2 and request["privacy"]["plaintextMaximumBytes"] == 8*C.GIB
              and request["privacy"]["manifestMaximumBytes"] == 16*C.MIB
              and request["privacy"]["cryptoConcurrentReserveBytes"] == 512*C.MIB
              and basis["encryptedPrivateCustody"] >= 8*C.GIB+16*C.MIB+65536,
              "Original whole private plaintext maximum plus separate ciphertext allocation required")
    C.require(sum(basis.values()) == policy["maximumOwnedBytes"]
              and policy["allocationFactsAreActualProductsAndExplicitRuntimeCaps"] is True,
              "Whole bound resource arithmetic differs")
    return sum(basis.values())


def retained_controls(request, controls, spec, pulse):
    rows = dict(spec["sources"])
    for name,pin in request["controlFiles"].items():
        C.require(name not in rows, "Executing control repeats an original source")
        rows[name] = pin
    if request["scope"]["currentNativeUIRequired"]:
        pin = request["nativeUIReader"]
        C.require(pin["repositoryPath"] == C.NATIVE_UI_READER and C.NATIVE_UI_READER not in rows,
                  "One distinct fixed NativeUI reader required")
        rows[C.NATIVE_UI_READER] = pin
    result = {}
    for name,pin in rows.items():
        path = controls / C.relative(name)
        raw = C.stable(path, pin, pulse, 4*C.MIB)
        C.require(C.git_blob(raw) == pin["gitBlob"], "Executing original/control Git body differs")
        meta = path.stat()
        result[name] = {"reference": {"path":str(path), "bytes":len(raw), "sha256":C.sha(raw),
                                      "gitBlob":pin["gitBlob"]},
                        "metadata":{k:str(getattr(meta,k)) for k in STAT_FIELDS}}
    return result


def selected_originals(controls, specification, scope, pulse):
    """Execute only pinned original declarations in separate private namespaces."""
    def selected(path, names, expected, role, bindings):
        raw = C.checked_source(controls, path, specification, pulse)
        tree = ast.parse(raw, filename=str(controls/path))
        nodes = []
        for name in names:
            found = [n for n in tree.body if isinstance(n, (ast.ClassDef, ast.FunctionDef)) and n.name == name]
            C.require(len(found) == 1, "One exact original owner/runtime declaration required")
            node = found[0]
            first = min([node.lineno, *[d.lineno for d in node.decorator_list]])
            body = "".join(raw.decode().splitlines(keepends=True)[first-1:node.end_lineno]).encode()
            C.require({"bytes": len(body), "sha256": C.sha(body), "gitBlob": C.git_blob(body)} == expected[name],
                      "Original owner/runtime declaration changed: " + name)
            nodes.append(node)
        module = types.ModuleType(role)
        C.require(role not in sys.modules, "A foreign runtime module already exists")
        module.__file__ = str(controls/path)
        module.__dict__.update(require=C.require, Path=Path, time=time, json=json, **bindings)
        exec(compile(ast.fix_missing_locations(ast.Module(body=[ast.ImportFrom(module="__future__",
            names=[ast.alias(name="annotations")], level=0), *nodes], type_ignores=[])), module.__file__, "exec"), module.__dict__)
        sys.modules[role] = module
        return module
    lifetime = selected(scope["lifetimeSource"], scope["lifetimeMethods"], scope["originalLifetimeDeclarations"],
        "t5_current_original_lifetime", {"admission": types.SimpleNamespace(ref=reference),
         "DEVICE_TYPE": "com.apple.CoreSimulator.SimDeviceType.iPad-Pro-13-inch-M5-16GB"})
    runtime = selected(scope["originalRoute"], scope["runtimeMethods"], scope["originalRuntimeDeclarations"],
        "t5_current_original_two_plan_execution", {"profile": P, "publication": publication})
    return lifetime, runtime


def inspect(args):
    observed = C.environment()
    controls = C.physical(Path(observed["workspace"])/"controls-source", True)
    C.require(Path(__file__).resolve() == controls/C.PREFIX/"run.py", "Exact source-bound T5 entrypoint required")
    request, raw, _ = C.request_input(args.request, controls)
    output = Path(os.environ["GITHUB_OUTPUT"])
    C.require(output.is_absolute() and output.parent.is_dir(), "Exact Actions output required")
    with output.open("a") as stream:
        stream.write("app-source=" + request["appSource"]["commit"] + "\n")
    print(json.dumps({"status": "REVIEWED_CURRENT_T5_REQUEST_NO_RUNTIME", "requestSHA256": C.sha(raw),
                     "sourceCommit": request["appSource"]["commit"], "childrenStarted": 0}), flush=True)
    return 0


def run(args):
    observed = C.environment()
    controls = C.physical(Path(observed["workspace"])/"controls-source", True)
    C.require(Path(__file__).resolve() == controls/C.PREFIX/"run.py", "Exact source-bound T5 entrypoint required")
    request, request_raw, specification = C.request_input(args.request, controls)
    scope = specification["profiles"][request["cohort"]]
    activation = P.activation(request)
    fixture = C.physical(Path(observed["workspace"])/"app-source", True)
    C.require(fixture != controls, "Separate clean actual App fixture and control checkouts required")
    root = Path(observed["runnerTemp"])/("pinkha-current-application-t5-"+observed["runID"]+"-"+observed["runAttempt"])
    C.require(root.parent.resolve() == root.parent and not os.path.lexists(root), "Exclusive fresh hosted T5 owner root required")
    maximum = allocation_envelope(request)
    memory, free = C.mac_memory(), shutil.disk_usage(root.parent).free
    numeric = {"freeBytes": free, "requiredFreeBytes": C.FLOOR+512*C.MIB+maximum,
        "memory": memory, "requiredMemoryBytes": request["resources"]["memoryAdmissionBytes"],
        "at": time.time(), "downloads": 0, "cryptoReserveBytes": 512*C.MIB}
    print(json.dumps({"numericAdmission": numeric}, sort_keys=True), flush=True)
    C.require(free >= numeric["requiredFreeBytes"] and memory["availableBytes"] >= numeric["requiredMemoryBytes"],
              "Fresh original floors/full T5 encrypted-custody envelope refused before mkdir or download")
    original_module = C.source_module(controls, ORIGINALS, specification, "t5_current_original_loader")
    originals = original_module.Originals(fixture)
    budget_module = C.source_module(controls, BUDGET, specification, "t5_current_original_mounted_controls")
    budget = HostedBudget(budget_module.Budget(root, request["resources"]), observed)
    root.mkdir(mode=0o700)
    for name in ("evidence", "private-control", "ciphertext", "input-custody"):
        (root/name).mkdir(mode=0o700)
    budget.owned.extend([controls, fixture])
    def pulse(role):
        return crypto_pulse(budget, role)
    result = {"schema": "pinkha-current-application-original-fresh-t5-runtime-v1", "status": "FAIL",
        "context": observed, "sourceIdentity": request["appSource"], "rootWindow": request["rootWindow"],
        "requestSHA256": C.sha(request_raw), "startedAt": time.time(),
        "plans": {row[0]: {"status": "NOT_RUN"} for row in P.PLANS},
        "uniqueMethods": 5, "executionInstances": 6, "actualExecutionInstancesPassed": 0,
        "historical36Replayed": False, "pending9Replayed": False,
        "appBuilds": 0, "nativeBuilds": 0, "currentNativeUIRuntimeAccepted": False,
        "legacySameJobReceiptRewritten": False, "releaseAccepted": False, "testFlightAccepted": False,
        "physicalDevice": "NOT_RUN", "voiceOver": "NOT_RUN", "fullSpaceReaderAccepted": False,
        "coverage": "indexedTargetsOnly", "limitation": "indexFreshnessUnverified"}
    current = commands = lifetime = runtime_module = writer = t5 = consumer = native_reader = None
    native_binding = native_before = control_before = public_binding = None
    built, account_scopes = {}, []
    receipt_retained = False
    for number in (signal.SIGTERM, signal.SIGINT): signal.signal(number, interrupted)
    signal.signal(signal.SIGALRM, deadline)
    signal.setitimer(signal.ITIMER_REAL, max(1, budget.deadline-time.monotonic()))
    try:
        C.put(root/"evidence/request.original.json", request_raw, pulse)
        C.write(root/"evidence/numeric-admission.json", numeric, pulse)
        C.write(root/"owner.json", {**observed, "rootWindow": request["rootWindow"],
            "ownerKind": "O_EXCL_SAME_RUN_JOB_DIRECTORY", "cancelInProgress": False,
            "activeSeconds": 14400, "cleanupSeconds": 600, "commands": 256}, pulse)
        control_before = retained_controls(request, controls, specification, pulse)
        C.write(root/"evidence/control-source-before.json", control_before, pulse)
        base = C.source_module(controls, A.BASE_PATH, specification, "t5_current_materialization_original_base", pulse)
        owner_pin = request["productContract"]["controls"]["owner"]
        owner = base.load_control(dict(owner_pin, path=str(controls/owner_pin["repositoryPath"])),
            base.OWNER_SHA, "t5_current_original73bb_materializer", pulse)
        input_deadline = min(budget.deadline, time.monotonic()+request["resources"]["inputSeconds"])
        def input_pulse(role):
            C.require(time.monotonic() < input_deadline, "Complete current input materialization deadline")
            return pulse(role)
        # Input artifacts have independent original custody. They are not native
        # account/runtime payload and do not consume the encryptor's8GiB scope.
        input_root = root/"input-custody"
        M.configure(input_root, input_pulse, input_deadline)
        contract_ref, materialization = M.materialize(request, controls, fixture, input_root, owner)
        result["materialization"] = materialization
        native_binding, native_materialization = N.materialize_current_native_ui(
            request, controls, fixture, input_root, owner, input_pulse, input_deadline)
        result["currentNativeUIMaterialization"] = native_materialization
        result["credentialEnvironmentRemovedBeforeAnyChild"] = C.safe_environment()
        M.DEADLINE = N.DEADLINE = time.monotonic()
        current = A.admit(contract_ref["path"], contract_ref["sha256"], pulse, controls, specification, request["cohort"])
        C.require(current["receipt"]["sourceCommit"] == request["appSource"]["commit"]
                  and current["receipt"]["sourceTree"] == request["appSource"]["tree"], "Actual whole App source differs")
        result["productAdmission"] = C.write(root/"evidence/current-product-admission.json", current["proof"], pulse)
        facts = request["allocationEvidence"]
        fact = current["custody"].json(facts["productAllocationOriginal"])
        C.require(fact["completeProductsAllocatedBytes"] == facts["observedCompleteProductsAllocatedBytes"],
                  "Original whole App allocation disagrees with the bound numeric envelope")
        allocation = facts["currentNativeUIAllocationOriginal"]
        local = native_binding["custody"]["entries"][allocation["path"]]["local"]
        native_fact = C.decode(C.stable(local["path"], allocation, pulse, 2*C.MIB))
        C.require(native_fact["completeProductsAllocatedBytes"] == facts["observedNativeUIProductsAllocatedBytes"]
                  and native_fact["productsInventory"] == native_binding["productInventory"]
                  and native_fact["productsArchive"] == native_binding["productsArchive"]
                  and native_fact["artifactIdentities"] == facts["nativeUIArtifactIdentities"],
                  "Separate actual NativeUI allocation original differs")
        native_reader = C.native_ui_reader(request, controls, pulse)
        native_before = native_reader.admit_current_native_ui(native_binding, current, fixture, pulse)
        C.require(type(native_before) is dict, "NativeUI admission is retained proof data, not a plugin")
        C.decode(json.dumps(native_before, allow_nan=False).encode())
        result["currentNativeUIAdmission"] = C.write(root/"evidence/current-native-ui-admission.json", native_before, pulse)
        originals.install()
        lifetime, runtime_module = selected_originals(controls, specification, scope, pulse)
        writer = runtime_module.FirstFailure(originals.shared)
        t5 = t5_originals.install(originals, controls, writer)
        result["finalProductAdmission"] = P.qualify_final(activation, current, fixture, originals, native_before, pulse)
        calls = budget_module.Calls(current["owner"], root, budget)
        adapter = T5Commands(calls, budget, observed, "t5-current", fixture, set(), control=controls, activation=activation)
        commands = lifetime.CommandAdmission(adapter, originals.shared.error)
        source_before = qualify_fixture(fixture, current, commands, budget)
        C.write(root/"evidence/fixture-source-before.json", source_before, pulse)
        public_binding = {"repository": observed["repository"], "runID": observed["runID"],
            "runAttempt": observed["runAttempt"], "job": observed["job"],
            "sourceCommit": current["receipt"]["sourceCommit"],
            "nativeManifestSHA256": activation["finalProducerTuple"]["nativeSourceManifestSHA256"],
            "runtimeVersion": activation["finalProducerTuple"]["nativeRuntimeVersion"],
            "rootPlanSHA256": C.sha(request_raw), "appBuildReceiptSHA256": current["contract"]["app"]["receipt"]["sha256"],
            "native23CompilerReceiptSHA256": native_before["receipt"]["sha256"]}
        adapter.crypto_phase = "preflight"
        result["cryptoPreflight"] = publication.preflight(controls, root, commands, originals.shared, activation, public_binding)
        inventory, toolchain = actual_toolchain(current, commands, originals, request["runtime"])
        runtime, device = lifetime.select_runtime(inventory)
        C.require(runtime["identifier"] == request["runtime"]["identifier"] and runtime["version"] == "27.0",
                  "Original T5 available runtime differs from its separately bound actual identity")
        adapter.initial_devices.update(str(row["udid"]).lower() for rows in inventory["devices"].values() for row in rows)
        result["runtimeDiscovery"] = {"runtime": runtime, "deviceType": device, "actualToolchain": toolchain}
        log, _ = commands.run(["xcodebuild", "-help"], "xcode-help", 30)
        C.require("-collect-test-diagnostics" in Path(log).read_text() and "never" in Path(log).read_text(),
                  "Original documented bounded diagnostics option unavailable")
        built, app = clone_current_products(current, root, commands, current["owner"])
        t5_originals.bind_runtime(originals, t5, runtime, "io.anytype.app", activation["finalProducerTuple"]["nativeRuntimeVersion"])
        current_consumer = consumer_type(t5, originals, adapter, budget_module, built)
        identity = {"sourceSHA": current["receipt"]["sourceCommit"], "runID": observed["runID"],
                    "runAttempt": observed["runAttempt"], "nonce": uuid.uuid4().hex}
        settings = {"sourceRoot": str(fixture), "deviceType": device["identifier"], "deviceFamily": "ipad",
                    "appLanguage": "en", "appearance": "light"}
        consumer = current_consumer(root, settings, commands, built, app, t5["helpers"], identity)
        consumer.shared_module = originals.shared
        consumer.t5_containers, consumer.t5_shutdown = {}, {}
        writer.write(root/"evidence/original-t5-controller-declarations.json", originals.proof)
        for plan_name, lane, action in P.PLANS:
            C.require(commands.is_open and budget.blocked is None, "Unresolved ownership blocks the next fresh plan")
            adapter.selection = {"lane": lane, "ownedName": "F-Combined-"+identity["nonce"]+"-"+lane,
                "deviceType": device["identifier"], "runtime": runtime["identifier"], "appearance": "light",
                "clonedApp": str(app), "invocationSelectors": []}
            actual, account_scope = runtime_module.execute_lane(consumer, lane, action, t5, lifetime, runtime, device, writer)
            result["plans"][plan_name] = actual
            if account_scope is not None: account_scopes.append(account_scope)
            result["actualExecutionInstancesPassed"] = sum(
                scope["laneScope"][row["lane"]][1] for row in result["plans"].values()
                if row.get("status") == "PASS_ORIGINAL_FRESH_T5_PLAN")
            C.require(writer.retain(root/"evidence"/(lane+"-checkpoint.json"), result, "plan-checkpoint"),
                      "Original first failure/receipt custody failed; no next fresh plan")
            C.require(actual["status"] == "PASS_ORIGINAL_FRESH_T5_PLAN", "Original fresh T5 plan failed")
        C.require(consumer.current_stage == 5 and len(consumer.current_invocation_proof) == 5
                  and all(row["status"] == "PASS_ORIGINAL_STAGE" for row in consumer.current_invocation_proof)
                  and result["actualExecutionInstancesPassed"] == 6,
                  "All five original invocations and six actual executions must pass")
        result["currentInvocationAdmission"] = consumer.current_invocation_proof
        result["status"] = "PASS_ORIGINAL_FRESH_T5_RUNTIME_PENDING_CUSTODY"
    except BaseException as error:
        if writer is not None:
            if commands is not None and commands.first_exception is not None:
                writer.observe(commands.first_exception, "original-command")
            writer.failure(error, "runtime")
            result["firstFailure"] = writer.first
        else:
            result.setdefault("firstFailure", fault(error))
        result["status"] = "FAIL"
    finally:
        signal.setitimer(signal.ITIMER_REAL, max(1, budget.cleanup_deadline-time.monotonic()))
        cleanup_pulse = lambda role: crypto_pulse(budget, role, cleanup=True)
        try:
            if commands is not None and t5 is not None:
                cleanup = t5["functions"].observe_owned_groups(commands)
                result["ownedProcessClosure"] = cleanup
                C.require(commands.is_open and cleanup["status"] == "PASS" and budget.blocked is None,
                          "Unresolved original custody prevents any new command")
            else:
                cleanup = {"status": "NO_RUNTIME_COMMAND_ADMITTED", "knownGroups": []}
            if current is not None:
                current["pulse"] = cleanup_pulse
                current["custody"].pulse = cleanup_pulse
                result["productReadback"] = A.recheck(current)
                result["custodyReadback"] = current["custody"].recheck()
                for name,item in built.items():
                    result.setdefault("clonedProductsAfter", {})[name] = originals.shared.product_integrity(item)
                for name,row in current["before"]["files"].items():
                    C.stable(fixture/name, row, cleanup_pulse, max(row["bytes"],1), keep=False)
                if t5 is not None: originals.unchanged()
                if native_reader is not None:
                    C.require(native_reader.admit_current_native_ui(native_binding,current,fixture,cleanup_pulse) == native_before,
                              "Separate genuine NativeUI originals changed")
            if control_before is not None:
                control_after = retained_controls(request, controls, specification, cleanup_pulse)
                C.require(control_after == control_before, "Whole executing source bytes or metadata changed")
                C.write(root/"evidence/control-source-after.json", control_after, cleanup_pulse)
            result["finalOriginalInputsRequalified"] = current is not None and t5 is not None
        except BaseException as error:
            if writer is not None: writer.failure(error, "final-original-inputs")
            result.setdefault("firstFailure", fault(error)); result["status"] = "FAIL"
        if writer is not None:
            if writer.first is not None: result["status"] = "FAIL"
            result["firstFailure"] = writer.first
            writer.retain(root/"evidence/runtime-before-private-custody.json", result, "original-pre-custody-receipt")
        try:
            C.require(commands is not None and t5 is not None and public_binding is not None
                      and commands.is_open and budget.blocked is None
                      and result["ownedProcessClosure"]["status"] == "PASS",
                      "Encryption requires closed actual original command ownership")
            C.require(consumer is None or consumer.invoked_devices.issubset(consumer.t5_shutdown),
                      "All invoked owned simulators must be observed shut down before custody")
            adapter.crypto_phase = "seal"
            result["privateCiphertext"] = publication.encrypt_private(
                controls, root, commands, originals.shared, activation, public_binding, account_scopes)
            if result["status"] == "PASS_ORIGINAL_FRESH_T5_RUNTIME_PENDING_CUSTODY" and writer.first is None:
                result["status"] = SUCCESS
        except BaseException as error:
            if writer is not None: writer.failure(error, "private-custody")
            result.setdefault("firstFailure", fault(error)); result["status"] = "FAIL"
        if commands is not None and t5 is not None:
            result["finalOwnedProcessClosure"] = t5["functions"].observe_owned_groups(commands)
            if not commands.is_open or result["finalOwnedProcessClosure"]["status"] != "PASS":
                if writer is not None: writer.observe(commands.blocked or result["finalOwnedProcessClosure"], "private-custody-process")
                result["status"] = "FAIL"
        if writer is not None:
            result["firstFailure"] = writer.first
            result["receiptFailures"] = writer.receipt_failures
        result.update(finishedAt=time.time(), activeAndCleanupSeconds=time.monotonic()-budget.started,
            commands=budget.direct, commandBudget=budget.command_rows,
            allKnownGroupsClosed=all(set(a.groups) <= set(a.absent_groups) for a in budget.adapters),
            unresolvedOwner=budget.blocked, maximumAllocatedBytes=budget.max_allocated,
            minimumFreeBytes=budget.minimum, minimumMemoryAvailableBytes=budget.minimum_memory,
            actualMemoryObservations=budget.memory_observations, originalDataDeleted=False,
            privateCustodyRestoreVerified=False)
        if (not result["allKnownGroupsClosed"] or budget.blocked is not None
                or result["activeAndCleanupSeconds"] > 15000 or not result.get("finalOriginalInputsRequalified")):
            result["status"] = "FAIL"
        try:
            if writer is not None:
                receipt_retained = writer.retain(root/"receipt.json", result, "terminal-runtime-receipt")
            else:
                C.write(root/"receipt.json", result, cleanup_pulse); receipt_retained = True
        except BaseException:
            result["status"] = "FAIL"
        public_status = {"schema": result["schema"], "status": result["status"],
            "sourceCommit": request["appSource"]["commit"], "privateCiphertextAvailable": "privateCiphertext" in result,
            "privateRestoreVerified": False, "originalDataDeleted": False, "receiptRetained": receipt_retained,
            "originalHistoriesReplayed": False, "releaseAccepted": False, "testFlightAccepted": False}
        if consumer is not None and t5 is not None:
            try: publication.publish(root, consumer, t5, public_status)
            except BaseException:
                public_status["publicOriginalEvidence"] = "WITHHELD_INCOMPLETE_OR_UNSAFE_CREDENTIAL_INVENTORY"
        print(json.dumps(public_status, sort_keys=True), flush=True)
        originals.close()
        for module in (lifetime, runtime_module):
            if module is not None: sys.modules.pop(module.__name__, None)
        signal.setitimer(signal.ITIMER_REAL, 0)
    return 0 if result["status"] == SUCCESS and receipt_retained else 1


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--request", type=Path, required=True)
    parser.add_argument("--inspect-request", action="store_true")
    args = parser.parse_args()
    try:
        return inspect(args) if args.inspect_request else run(args)
    except BaseException:
        # Raw native/account errors and paths remain in private local custody.
        print(json.dumps({"status": "CLOSED_OR_FAILED_CURRENT_APPLICATION_T5",
            "runtimeAcceptanceClaimed": False, "privateDataUploaded": False}), flush=True)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
