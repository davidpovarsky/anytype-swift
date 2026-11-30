#!/usr/bin/env python3
"""One complete original MiniApps journey on actual qualified hosted products.

This entry is inactive until Root binds the exact source, App/UI, companion,
cross-repository read authority, runtime, timing and allocation observations.
It never compiles, resolves packages, manufactures callbacks or resumes a
previous simulator. Each of the three profiles has a separate fresh owner.
"""
from __future__ import annotations
import sys
sys.dont_write_bytecode = True
import argparse
import importlib.util
import json
import os
from pathlib import Path
import re
import shutil
import signal
import time
import traceback
from types import SimpleNamespace
from hosted_context import require, decode, sha, git_blob, physical, stable, write, put, environment, request_input, mac_memory, PREFIX, FLOOR, RESERVE, MIB
import hosted_inputs as inputs
from hosted_runtime import HostedBudget, HostedCalls, Runtime, allocation_admission, timing_admission

def fault(error):
    return {"type":type(error).__name__,"message":str(error)}

def interrupted(number,_frame):
    raise InterruptedError("Original hosted owner interrupted by signal "+str(number))

def deadline(number,_frame):
    raise TimeoutError("Exact hosted phase or cleanup deadline")

def module(path,reference,name):
    body=stable(path,reference,maximum=2*MIB)
    require(git_blob(body)==reference["gitBlob"] and name not in sys.modules,"One exact source-qualified control import required")
    spec=importlib.util.spec_from_file_location(name,path)
    value=importlib.util.module_from_spec(spec)
    sys.modules[name]=value
    try:
        spec.loader.exec_module(value)
    except BaseException:
        del sys.modules[name]
        raise
    return value

def control_snapshot(request,source,pulse):
    rows={}
    for name,row in request["controlFiles"].items():
        path=physical(source/name)
        stable(path,row,pulse,2*MIB,keep=False)
        meta=path.lstat()
        rows[name]={**row,"path":str(path),"metadata":{k:getattr(meta,k) for k in
            ("st_dev","st_ino","st_mode","st_uid","st_gid","st_nlink","st_size","st_mtime_ns","st_ctime_ns")}}
    return rows

def request(args):
    # Read only the bounded request before selecting the declared installed
    # developer directory. Never infer a Mac account or toolchain from old logs.
    path=physical(args.request)
    require(path.stat().st_size<=32*MIB,"Bounded original request required")
    preview=decode(path.read_bytes())
    selected_developer=preview["toolchain"]["developerDirectory"]
    require(isinstance(selected_developer,str) and "\n" not in selected_developer and "\0" not in selected_developer,
            "Exact request-bound developer path is unbound")
    os.environ["DEVELOPER_DIR"]=selected_developer
    context=environment(preview["toolchain"]["developerDirectory"])
    source=physical(Path(context["workspace"])/"controls-source",True)
    require(Path(__file__).resolve()==source/PREFIX/"run_hosted_miniapps.py","Exact executing hosted entry path required")
    value,body,_=request_input(path,source)
    require(value==preview,"Request changed between whole reads")
    return value,body,context,source

def inspect(args):
    value,body,context,_=request(args)
    timing=timing_admission(value)
    allocation_admission(value)
    require(value["companionTransport"]["credentialAuthority"]=="ROOT_QUALIFIED_EXISTING_HANLIN_READ_ROUTE"
            and isinstance(value["companionTransport"]["credentialSourceReference"],dict),
            "No existing qualified Hanlin artifact credential route has been bound")
    output=Path(os.environ["GITHUB_OUTPUT"])
    require(output.is_absolute() and output.parent.is_dir(),"Actual owned action output required")
    with output.open("a") as stream:
        stream.write("app-source="+value["appSource"]["commit"]+"\n")
        stream.write("profile="+value["profile"]+"\n")
    print(json.dumps({"status":"SOURCE_REQUEST_ADMITTED_PRODUCTS_NOT_READ","requestSHA256":sha(body),
          "profile":value["profile"],"timing":timing,"childrenStarted":0,"context":context}),flush=True)
    return 0

def run(args):
    selected,request_raw,context,controls=request(args)
    timing=timing_admission(selected)
    maximum=allocation_admission(selected)
    require(selected["companionTransport"]["credentialAuthority"]=="ROOT_QUALIFIED_EXISTING_HANLIN_READ_ROUTE"
            and isinstance(selected["companionTransport"]["credentialSourceReference"],dict)
            and bool(os.environ.get("PINKHA_COMPANION_ACTIONS_READ_TOKEN")),
            "Separate existing Hanlin artifact-read authority is unbound; no same-repository token fallback")
    fixture=physical(Path(context["workspace"])/"app-source",True)
    require(fixture!=controls,"Actual compiled fixture and workflow checkouts must be distinct")
    root=Path(context["runnerTemp"])/("pinkha-hosted-miniapps-"+context["runID"]+"-"+context["runAttempt"]+"-"+selected["profile"])
    require(not os.path.lexists(root) and root.parent.resolve()==root.parent,"Fresh exclusive hosted root required")
    free=shutil.disk_usage(root.parent).free
    memory=mac_memory()
    admission={"freeBytes":free,"requiredFreeBytes":FLOOR+RESERVE+maximum,"memory":memory,
               "requiredMemoryBytes":512*MIB,"liveFloorBytes":FLOOR,"concurrentReserveBytes":RESERVE,
               "ownedCapBytes":maximum,"at":time.time(),"artifactDownloads":0}
    print(json.dumps({"numericAdmission":admission},sort_keys=True),flush=True)
    require(free>=admission["requiredFreeBytes"] and memory["availableBytes"]>=512*MIB,
            "Whole hosted admission refused before any download, child or simulator")
    controls_map=selected["controlFiles"]
    runner_name="run_hosted_mounted.py" if selected["profile"]=="mounted-eight" else "run_hosted_files.py"
    gate_name="current_mounted_admission.py" if selected["profile"]=="mounted-eight" else "current_file_isolation_admission.py"
    runner=module(controls/PREFIX/runner_name,controls_map[PREFIX+"/"+runner_name],"hosted_selected_original_runner")
    gate=module(controls/PREFIX/gate_name,controls_map[PREFIX+"/"+gate_name],"hosted_materialization_schema")
    original_budget=runner.Budget(root,selected["resources"])
    budget=HostedBudget(original_budget)
    root.mkdir(mode=0o700)
    (root/"evidence").mkdir(mode=0o700)
    (root/"tmp").mkdir(mode=0o700)
    budget.owned.extend([controls,fixture])
    policy_ref=write(root/"owner.json",{**context,"rootWindow":selected["rootWindow"],"profile":selected["profile"],
        "requestSHA256":sha(request_raw),"root":str(root),"ownerKind":"EXCLUSIVE_SAME_RUN_JOB_DIRECTORY",
        "phaseSeconds":19800,"cleanupSeconds":600,"directCommandCap":256,
        "historicalMacLocksUsed":False,"startedAt":time.time()},budget.pulse)
    put(root/"evidence/request.original.json",request_raw,budget.pulse)
    write(root/"evidence/numeric-admission.json",admission,budget.pulse)
    write(root/"evidence/timing-admission.json",timing,budget.pulse)
    outcome={"schema":"pinkha-hosted-miniapps-execution-v1","status":"FAIL","owner":policy_ref,
        "profile":selected["profile"],"context":context,"rootWindow":selected["rootWindow"],
        "sourceApp":selected["appSource"],"sourceCompanion":selected["productContract"]["companion"]["source"],
        "requestSHA256":sha(request_raw),"startedAt":time.time(),"errors":[],"methodsExecuted":0,
        "builds":0,"packageResolution":0,"nativeGeneration":0,"otherOwnerSuitesReplayed":False,
        "fullProductMatrixClaimed":False,"physicalDeviceAccepted":False,"productRefsWereBound":True,
        "ephemeralSimulatorAndCheckoutLifetime":True,"privateOriginalsUploadedByPrivateArtifactAction":True}
    calls=None; before=None; completed=False; primary=None
    for number in (signal.SIGINT,signal.SIGTERM):
        signal.signal(number,interrupted)
    signal.signal(signal.SIGALRM,deadline)
    signal.setitimer(signal.ITIMER_REAL,max(.01,budget.deadline-time.monotonic()))
    try:
        before=control_snapshot(selected,controls,budget.pulse)
        write(root/"evidence/hosted-controls-before.json",before,budget.pulse)
        owner_ref=selected["productContract"]["controls"]["owner"]
        owner=gate.load_control(dict(owner_ref,path=str(controls/owner_ref["repositoryPath"])),gate.OWNER_SHA,
                                "hosted_materializer_original73bb",budget.pulse)
        methods=tuple(tuple(row) for row in selected["productContract"]["methods"])
        expected=gate.METHODS if selected["profile"]=="mounted-eight" else gate.PROFILE_METHODS[selected["profile"]]
        require(methods==expected,"All selected original methods/order/timeouts must remain exact")
        def command_factory(original_owner):
            nonlocal calls
            require(calls is None,"One original command owner for materialization and runtime")
            original=runner.Calls(original_owner,root,budget)
            calls=HostedCalls(original,budget,root,fixture,methods,context["developerDir"])
            outcome["originalOwnerHostedEnvironmentBinding"]=calls.environmentBinding
            return calls
        inputs.configure(root,budget.pulse,min(budget.deadline,time.monotonic()+selected["resources"]["inputSeconds"]))
        contract_ref,materialization,calls=inputs.materialize(selected,controls,fixture,root,owner,command_factory)
        outcome["materialization"]=materialization
        inputs.DEADLINE=time.monotonic()  # No artifact/network phase is available during native/UI execution.
        runtime=Runtime(selected,context,root,budget,calls,fixture)
        run_args=SimpleNamespace(contract=Path(contract_ref["path"]),contract_sha256=contract_ref["sha256"],
            admission=controls/PREFIX/gate_name,admission_sha256=controls_map[PREFIX+"/"+gate_name]["sha256"],root=root)
        runner.run_hosted(run_args,runtime)
        original_result=root/"evidence/execution.json"
        body=original_result.read_bytes()
        original=decode(body)
        expected_status=("PASS_CURRENT_MOUNTED_EIGHT_SCOPED_METHODS" if selected["profile"]=="mounted-eight"
                         else gate.PROFILE_STATUS[selected["profile"]])
        require(original["status"]==expected_status and original["testCommandsInvoked"]==original["testMethodsExecuted"]==len(methods)
                and not original["errors"] and not original["ownedGroupsRemaining"],"Original complete journey did not pass")
        outcome.update(status="PASS_HOSTED_ORIGINAL_SELECTED_JOURNEY",methodsExecuted=len(methods),
            originalJourneyStatus=expected_status,originalJourneyReceipt={"path":str(original_result),"bytes":len(body),"sha256":sha(body)})
        completed=True
    except BaseException as error:
        primary=error
        outcome["firstFailure"]=fault(error)
        try:
            put(root/"evidence/hosted-failure.original.txt",traceback.format_exc().encode(),lambda label:budget.pulse(label,True))
        except BaseException as secondary:
            outcome["errors"].append({"phase":"first-failure-retention",**fault(secondary)})
    finally:
        budget.begin_cleanup()
        original_result=root/"evidence/execution.json"
        if original_result.is_file():
            try:
                require(original_result.stat().st_size<=16*MIB,"Bounded whole original journey result required")
                body=original_result.read_bytes()
                original=decode(body)
                outcome.update(methodsExecuted=original["testMethodsExecuted"],
                    testCommandsInvoked=original["testCommandsInvoked"],
                    originalJourneyStatus=original["status"],
                    originalJourneyReceipt={"path":str(original_result),"bytes":len(body),"sha256":sha(body)})
            except BaseException as error:
                outcome["errors"].append({"phase":"partial-original-result",**fault(error)})
        if before is not None:
            try:
                after=control_snapshot(selected,controls,lambda label:budget.pulse(label,True))
                write(root/"evidence/hosted-controls-after.json",after,lambda label:budget.pulse(label,True))
                require(after==before,"Whole hosted controls or their metadata changed")
                outcome["hostedControlBytesAndMetadataUnchanged"]=True
            except BaseException as error:
                outcome["errors"].append({"phase":"hosted-source-closure",**fault(error)})
        groups=[] if calls is None else calls.commands.groups
        absent=[] if calls is None else sorted(calls.commands.absent_groups)
        remaining=[g for g in groups if g not in absent]
        outcome.update(ownedGroups=groups,positivelyAbsentGroups=absent,ownedGroupsRemaining=remaining,
            allKnownGroupsClosed=not remaining,directOwnerCalls=0 if calls is None else calls.count,
            minimumFreeBytes=budget.minimum,maximumObservedOwnedBytes=budget.max_allocated,
            minimumObservedAvailableMemory=budget.minimum_memory,finishedAt=time.time(),
            elapsedSeconds=time.monotonic()-budget.started)
        if remaining or outcome["errors"] or not completed:
            outcome["status"]="FAIL"
        ref=write(root/"evidence/hosted-execution.json",outcome,lambda label:budget.pulse(label,True))
        signal.setitimer(signal.ITIMER_REAL,0)
        print(json.dumps({"status":outcome["status"],"receipt":ref,"actualMethods":outcome["methodsExecuted"],
                          "allKnownGroupsClosed":not remaining,"builds":0}),flush=True)
    require(primary is None and outcome["status"]=="PASS_HOSTED_ORIGINAL_SELECTED_JOURNEY",
            "Hosted journey failed; literal original results and first failure remain retained")
    return 0

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("mode",choices=("inspect","run"))
    parser.add_argument("--request",type=Path,required=True)
    args=parser.parse_args()
    return inspect(args) if args.mode=="inspect" else run(args)

if __name__=="__main__":
    raise SystemExit(main())
