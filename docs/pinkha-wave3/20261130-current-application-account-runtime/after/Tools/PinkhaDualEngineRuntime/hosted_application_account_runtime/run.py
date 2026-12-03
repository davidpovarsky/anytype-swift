#!/usr/bin/env python3
"""Original finite component profiles on genuine prebuilt Application products.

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
import traceback
import types
import uuid
COMMON_DIRECTORY = Path(__file__).resolve().parents[3] / "Tools/PinkhaDualEngineRuntime/hosted_application_components"
if not COMMON_DIRECTORY.is_dir() or COMMON_DIRECTORY.resolve() != COMMON_DIRECTORY:
    raise ValueError("Exact installed Common directory required")
sys.path.insert(0, str(COMMON_DIRECTORY))
import account_context as C
import application_admission as A
import materialize as M
import current_native_ui_materialize as N
from account_profile import ApplicationBindings
from execution import (DescriptorShared, HostedBudget, HostedCommands, reference,
                       clone_current_products, qualify_fixture, actual_toolchain)

SUCCESS = "PASS_ORIGINAL_CURRENT_APPLICATION_ACCOUNT_RUNTIME4_CASES5"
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
            "privateWitnessCaps", "sourceAndControlCap", "receiptAndTransportCap", "currentNativeUIInputs")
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

def selected_runtime(controls, spec, scope, pulse):
    """Compile only seven whole original declarations, with explicit new input bindings."""
    raw = C.checked_source(controls, scope["originalRoute"], spec, pulse)
    tree = ast.parse(raw)
    module = types.ModuleType("current_application_original_component_execution")
    module.__file__ = str(controls / scope["originalRoute"])
    C.require(module.__name__ not in sys.modules, "Foreign original execution module already exists")
    module.__dict__.update(require=C.require, Path=Path, time=time, json=json,
        LANES=tuple(scope["lanes"]), LANE_SCOPE={k:tuple(v) for k,v in scope["laneScope"].items()},
        DEVICE_TYPE="com.apple.CoreSimulator.SimDeviceType.iPad-Pro-13-inch-M5-16GB",
        profile_binding=types.SimpleNamespace(ORIGINAL_TARGETS=scope["originalTargets"]),
        admission=types.SimpleNamespace(ref=reference), source_contract_for_lane=source_contract_for_lane)
    nodes=[]
    for name in scope["runtimeMethods"]:
        found=[n for n in tree.body if isinstance(n,(ast.ClassDef,ast.FunctionDef)) and n.name == name]
        C.require(len(found)==1, "Exact original runtime declaration missing")
        n=found[0]
        start=min([n.lineno,*[d.lineno for d in n.decorator_list]])
        body="".join(raw.decode().splitlines(keepends=True)[start-1:n.end_lineno]).encode()
        C.require({"bytes":len(body),"sha256":C.sha(body),"gitBlob":C.git_blob(body)}
                  == scope["originalRuntimeDeclarations"][name], "Whole original runtime declaration changed")
        nodes.append(n)
    exec(compile(ast.fix_missing_locations(ast.Module(body=[ast.ImportFrom(module="__future__",
        names=[ast.alias(name="annotations")],level=0),*nodes],type_ignores=[])),module.__file__,"exec"),module.__dict__)
    sys.modules[module.__name__]=module
    return module

def source_contract_for_lane(consumer, lane, originals, producer_pin):
    C.require(consumer.profile_bindings.originals is originals, "Exact original component loader required")
    return consumer.profile_bindings.source_contract(lane, source_commit=consumer.binding["sourceSHA"],
                                                     native_compilation_proof=producer_pin)

def inspect(args):
    observed=C.environment()
    controls=C.physical(Path(observed["workspace"])/"controls-source",True)
    C.require(Path(__file__).resolve()==controls/C.PREFIX/"run.py", "Exact admitted executable path required")
    request,raw,_=C.request_input(args.request,controls)
    output=Path(os.environ["GITHUB_OUTPUT"])
    C.require(output.is_absolute() and output.parent.is_dir(), "Exact Actions output path required")
    with output.open("a") as stream:
        stream.write("app-source="+request["appSource"]["commit"]+"\n")
    print(json.dumps({"status":"REVIEWED_CURRENT_REQUEST_NO_PRODUCT_OR_RUNTIME", "requestSHA256":C.sha(raw),
        "sourceCommit":request["appSource"]["commit"], "cohort":request["cohort"], "childrenStarted":0}),flush=True)
    return 0

def run(args):
    observed=C.environment()
    controls=C.physical(Path(observed["workspace"])/"controls-source",True)
    C.require(Path(__file__).resolve()==controls/C.PREFIX/"run.py", "Exact admitted executable path required")
    request,request_raw,spec=C.request_input(args.request,controls)
    scope=spec["profiles"][request["cohort"]]
    fixture=C.physical(Path(observed["workspace"])/"app-source",True)
    C.require(fixture!=controls,"Actual original source and executing controls need separate clean checkouts")
    root=Path(observed["runnerTemp"])/("pinkha-current-account-runtime-"+observed["runID"]+"-"+observed["runAttempt"])
    C.require(root.parent.resolve()==root.parent and not os.path.lexists(root),"Fresh exclusive hosted owner root required")
    maximum=allocation_envelope(request)
    memory=C.mac_memory(); free=shutil.disk_usage(root.parent).free
    numeric={"freeBytes":free,"requiredFreeBytes":C.FLOOR+C.RESERVE+maximum,"memory":memory,
        "requiredMemoryBytes":request["resources"]["memoryAdmissionBytes"],"at":time.time(),"downloads":0}
    print(json.dumps({"numericAdmission":numeric},sort_keys=True),flush=True)
    C.require(free>=numeric["requiredFreeBytes"] and memory["availableBytes"]>=numeric["requiredMemoryBytes"],
              "Fresh original floors/full owned envelope refused before download or mkdir")
    original_module=C.source_module(controls,ORIGINALS,spec,"component_original_loader")
    originals=original_module.Originals(fixture)
    budget_module=C.source_module(controls,BUDGET,spec,"component_original_mounted_controls")
    budget=HostedBudget(budget_module.Budget(root,request["resources"]),observed)
    root.mkdir(mode=0o700); (root/"evidence").mkdir(mode=0o700)
    budget.owned.extend([controls,fixture])
    outcome={"schema":"pinkha-current-application-account-runtime-v1","status":"FAIL",
        "context":observed,"rootWindow":request["rootWindow"],"cohort":request["cohort"],
        "requestSHA256":C.sha(request_raw),"appSource":request["appSource"],"startedAt":time.time(),
        "scope":request["scope"],"series":{lane:{"status":"NOT_RUN"} for lane in scope["lanes"]},"errors":[],
        "qualifiedMethodsPassed":0,"qualifiedCasesPassed":0,"compilerInvocations":0,"packageResolution":0,
        "nativeGeneration":0,"companionInvocations":0,"legacySameJobReceiptClaimed":False,
        "currentNativeUIRuntimeAccepted":False,"actualNativeACLAccepted":False,"actualNativePersistenceAccepted":False,
        "fullCThroughFOrT2ThroughT6Accepted":False,"physicalDeviceAccepted":False,"releaseAccepted":False}
    current=bindings=commands=runtime_module=native_reader=None
    native_binding=None
    control_before=native_before=None
    built={}; final_verified=False
    for number in (signal.SIGTERM,signal.SIGINT): signal.signal(number,interrupted)
    signal.signal(signal.SIGALRM,deadline)
    signal.setitimer(signal.ITIMER_REAL,max(1,budget.deadline-time.monotonic()))
    try:
        C.put(root/"evidence/request.original.json",request_raw,budget.pulse)
        C.write(root/"evidence/numeric-admission.json",numeric,budget.pulse)
        C.write(root/"owner.json",{**observed,"rootWindow":request["rootWindow"],"ownerKind":"O_EXCL_SAME_RUN_JOB_DIRECTORY",
            "cancelInProgress":False,"activeSeconds":14400,"cleanupSeconds":600,"commands":256},budget.pulse)
        control_before=retained_controls(request,controls,spec,budget.pulse)
        C.write(root/"evidence/control-source-before.json",control_before,budget.pulse)
        base=C.source_module(controls,A.BASE_PATH,spec,"component_materialization_original_base",budget.pulse)
        owner_pin=request["productContract"]["controls"]["owner"]
        owner=base.load_control(dict(owner_pin,path=str(controls/owner_pin["repositoryPath"])),
                                base.OWNER_SHA,"component_original73bb_materializer",budget.pulse)
        input_deadline=min(budget.deadline,time.monotonic()+request["resources"]["inputSeconds"])
        def input_pulse(role):
            C.require(time.monotonic()<input_deadline,"Complete current input materialization deadline")
            return budget.pulse(role)
        M.configure(root,input_pulse,input_deadline)
        contract_ref,materialization=M.materialize(request,controls,fixture,root,owner)
        outcome["materialization"]=materialization
        if scope["currentNativeUIRequired"]:
            native_binding,native_materialization=N.materialize_current_native_ui(
                request,controls,fixture,root,owner,input_pulse,input_deadline)
            outcome["currentNativeUIMaterialization"]=native_materialization
        outcome["credentialEnvironmentRemovedBeforeAnyChild"]=C.safe_environment()
        M.DEADLINE=time.monotonic()
        N.DEADLINE=time.monotonic()
        current=A.admit(contract_ref["path"],contract_ref["sha256"],budget.pulse,controls,spec,request["cohort"])
        C.require(current["receipt"]["sourceCommit"]==request["appSource"]["commit"]
                  and current["receipt"]["sourceTree"]==request["appSource"]["tree"],"Actual whole product source differs")
        outcome["productAdmission"]=C.write(root/"evidence/current-product-admission.json",current["proof"],budget.pulse)
        allocation=request["allocationEvidence"]["productAllocationOriginal"]
        fact=current["custody"].json(allocation)
        C.require(fact["completeProductsAllocatedBytes"]==request["allocationEvidence"]["observedCompleteProductsAllocatedBytes"],
                  "Actual allocation receipt disagrees with bound numeric envelope")
        if scope["currentNativeUIRequired"]:
            allocation=request["allocationEvidence"]["currentNativeUIAllocationOriginal"]
            local=native_binding["custody"]["entries"][allocation["path"]]["local"]
            native_fact=C.decode(C.stable(local["path"],allocation,budget.pulse,2*C.MIB))
            C.require(native_fact["completeProductsAllocatedBytes"]
                      == request["allocationEvidence"]["observedNativeUIProductsAllocatedBytes"]
                      and native_fact["productsInventory"] == native_binding["productInventory"]
                      and native_fact["productsArchive"] == native_binding["productsArchive"]
                      and native_fact["artifactIdentities"] == request["allocationEvidence"]["nativeUIArtifactIdentities"],
                      "Actual separate NativeUI allocation original disagrees with the bound envelope")
            native_reader=C.native_ui_reader(request,controls,budget.pulse)
            native_before=native_reader.admit_current_native_ui(native_binding,current,fixture,budget.pulse)
            C.require(type(native_before) is dict,"Current NativeUI admission must return only retained proof data")
            C.decode(json.dumps(native_before,allow_nan=False).encode())
            outcome["currentNativeUIAdmission"]=C.write(root/"evidence/current-native-ui-admission.json",native_before,budget.pulse)
        originals.install()
        runtime_module=selected_runtime(controls,spec,scope,budget.pulse)
        calls=budget_module.Calls(current["owner"],root,budget)
        command_adapter=HostedCommands(calls,budget,observed,"components",fixture,set())
        commands=runtime_module.CommandAdmission(command_adapter,fault)
        source_before=qualify_fixture(fixture,current,commands,budget)
        inventory,toolchain=actual_toolchain(current,commands,originals,request["runtime"])
        runtime,device=runtime_module.select_runtime(inventory)
        C.require(runtime["identifier"]==request["runtime"]["identifier"] and runtime["version"]=="27.0",
                  "Original selected runtime differs from bound current one")
        initial={str(row["udid"]) for rows in inventory["devices"].values() for row in rows}
        command_adapter.initial_devices.update(x.lower() for x in initial)
        outcome["runtimeDiscovery"]={"runtime":runtime,"deviceType":device,"actualToolchain":toolchain}
        C.write(root/"evidence/fixture-source-before.json",source_before,budget.pulse)
        log,_=commands.run(["xcodebuild","-help"],"xcode-help",30)
        help_text=Path(log).read_text()
        C.require("-collect-test-diagnostics" in help_text and "never" in help_text,
                  "Original documented bounded diagnostics option unavailable")
        built,app=clone_current_products(current,root,commands,current["owner"])
        originals.configure_runtime(runtime=runtime,bundle_id="io.anytype.app")
        shared=DescriptorShared(originals.shared,budget_module,built)
        bindings=ApplicationBindings(originals,controls,spec,request["cohort"],current,commands,
                                     request["currentSupport"],shared,budget_module)
        C.write(root/"evidence/original-source-binding.json",bindings.proof,budget.pulse)
        nonce=uuid.uuid4().hex
        identity={"sourceSHA":current["receipt"]["sourceCommit"],"runID":observed["runID"],
                  "runAttempt":observed["runAttempt"],"nonce":nonce}
        settings={"sourceRoot":str(fixture),"deviceType":device["identifier"],"deviceFamily":"ipad",
                  "appLanguage":"en","appearance":"light"}
        consumer=bindings.host.Consumer(root,settings,commands,built,app,originals.helpers,identity)
        consumer.profile_bindings=bindings; consumer.source_admission=source_before
        # This is a typed adapter argument containing the literal original ref,
        # not a rewritten build16/9b producer receipt.
        original_context={"schema":"CURRENT_APPLICATION_RETAINED_COMPILER_REFERENCE",
            "originalReceipt":current["contract"]["app"]["receipt"],
            "build":{"nativeCompilationProof":current["receipt"]["compilerInputRetention"]["native"]}}
        for lane in scope["lanes"]:
            C.require(commands.is_open and budget.blocked is None,"Prior unresolved ownership blocks a later lane")
            contract=bindings.source_contract(lane,source_commit=identity["sourceSHA"],
                                               native_compilation_proof=bindings.native_pin)
            selectors=contract.get("compiled_identifiers",contract.get("expected_compiled_identifiers"))
            invocation=bindings.invocation_selectors(selectors,contract)
            command_adapter.selection={"lane":lane,"ownedName":"F-Combined-"+nonce+"-"+lane,
                "deviceType":device["identifier"],"runtime":runtime["identifier"],"appearance":"light",
                "clonedApp":str(app),"invocationSelectors":invocation}
            outcome["series"][lane]={"status":"STARTED"}; actual=None
            try:
                actual=runtime_module.execute_lane(consumer,lane,originals,original_context,runtime,device)
            finally:
                outcome["series"][lane]=runtime_module.lane_summary(root/"evidence/lanes"/lane,originals,execution=actual)
                if actual and "firstFailure" in actual: outcome.setdefault("firstFailure",{"lane":lane,**actual["firstFailure"]})
                outcome["qualifiedMethodsPassed"]=sum(x.get("qualifiedMethods",0) for x in outcome["series"].values())
                outcome["qualifiedCasesPassed"]=sum(x.get("qualifiedCases",0) for x in outcome["series"].values())
                saved=runtime_module.retain_receipt(originals.shared,root/"evidence"/(lane+"-checkpoint.json"),outcome,"lane-checkpoint")
            C.require(saved and outcome["series"][lane]["status"]==scope["laneSuccessStatus"],
                      "Original lane or its custody failed; no later lane admitted")
        C.require(outcome["qualifiedMethodsPassed"]==scope["methods"] and outcome["qualifiedCasesPassed"]==scope["cases"],
                  "Every exact original selected method and literal case must actually pass")
        outcome["status"]=SUCCESS
    except BaseException as error:
        outcome.setdefault("firstFailure",(commands.first_exception if commands else None) or fault(error))
        if outcome["firstFailure"]!=fault(error): outcome["laterFailure"]=fault(error)
        outcome["status"]="FAIL"
    finally:
        signal.setitimer(signal.ITIMER_REAL,max(1,budget.cleanup_deadline-time.monotonic()))
        cleanup_pulse=lambda role:budget.pulse(role,cleanup=True)
        try:
            if commands is not None:
                cleanup=originals.host_functions.observe_owned_groups(commands)
                runtime_module.include_lane_cleanup(cleanup,outcome["series"])
                if commands.blocked is not None:
                    cleanup["status"]="FAIL"; cleanup["errors"].append({"phase":"owned-admission",**commands.blocked})
                outcome["cleanup"]=cleanup
                C.require(cleanup["status"]=="PASS","Original owned process/device/private evidence closure failed")
            if current is not None:
                # The rechecks read originals only; no late command can bypass a
                # failed original owner or consume the active phase allowance.
                current["pulse"]=cleanup_pulse
                outcome["productReadback"]=A.recheck(current)
                outcome["custodyReadback"]=current["custody"].recheck()
                for name,item in built.items():
                    outcome.setdefault("clonedProductsAfter",{})[name]=originals.shared.product_integrity(item)
                for name,row in current["before"]["files"].items():
                    C.stable(fixture/name,row,cleanup_pulse,max(row["bytes"],1),keep=False)
                originals.unchanged()
                if native_reader is not None:
                    C.require(native_reader.admit_current_native_ui(native_binding,current,fixture,cleanup_pulse)==native_before,
                              "Separate genuine current NativeUI originals changed")
            if control_before is not None:
                after=retained_controls(request,controls,spec,cleanup_pulse)
                C.require(after==control_before,"Executing source bytes or metadata changed")
                C.write(root/"evidence/control-source-after.json",after,cleanup_pulse)
            final_verified=current is not None and commands is not None
        except BaseException as error:
            outcome["errors"].append({"phase":"original-final-custody",**fault(error)})
            outcome.setdefault("firstFailure",fault(error)); outcome["status"]="FAIL"
        outcome.update(finishedAt=time.time(),activeAndCleanupSeconds=time.monotonic()-budget.started,
            commands=budget.direct,commandBudget=budget.command_rows,
            allKnownGroupsClosed=all(set(a.groups)<=set(a.absent_groups) for a in budget.adapters),
            unresolvedOwner=budget.blocked,maximumAllocatedBytes=budget.max_allocated,minimumFreeBytes=budget.minimum,
            minimumMemoryAvailableBytes=budget.minimum_memory,actualMemoryObservations=budget.memory_observations,
            allAdmittedOriginalsRequalified=final_verified,
            createdBeforeConsumerReturn=commands.original.created if commands else {})
        if (outcome["errors"] or not outcome["allKnownGroupsClosed"] or budget.blocked is not None
                or outcome["activeAndCleanupSeconds"]>15000 or not final_verified): outcome["status"]="FAIL"
        try:
            outcome["originalControlDeclarations"]=originals.proof
            receipt=C.write(root/"receipt.json",outcome,cleanup_pulse)
            print(json.dumps({"status":outcome["status"],"receipt":receipt,"firstFailure":outcome.get("firstFailure"),
                "qualifiedMethodsPassed":outcome["qualifiedMethodsPassed"],"qualifiedCasesPassed":outcome["qualifiedCasesPassed"],
                "allKnownGroupsClosed":outcome["allKnownGroupsClosed"],"commands":budget.direct},sort_keys=True),flush=True)
        except BaseException as error:
            outcome["status"]="FAIL"
            print(json.dumps({"status":"FAIL_TERMINAL_RETENTION","originalFailure":outcome.get("firstFailure"),
                              "retentionFailure":fault(error)}),flush=True)
        if bindings is not None: bindings.close()
        originals.close()
        if runtime_module is not None: sys.modules.pop(runtime_module.__name__,None)
        signal.setitimer(signal.ITIMER_REAL,0)
    return 0 if outcome["status"]==SUCCESS else 1

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--request",type=Path,required=True)
    parser.add_argument("--inspect-request",action="store_true")
    args=parser.parse_args()
    return inspect(args) if args.inspect_request else run(args)

if __name__=="__main__":
    try: raise SystemExit(main())
    except Exception as error:
        print(json.dumps({"status":"FAIL_ADMISSION_OR_SETUP","failure":fault(error),
                          "traceback":traceback.format_exc(),"compilerInvocations":0}),flush=True)
        raise SystemExit(1)
