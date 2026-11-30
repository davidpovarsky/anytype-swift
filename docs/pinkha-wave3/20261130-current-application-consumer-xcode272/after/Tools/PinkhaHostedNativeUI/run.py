"""Separate inactive-by-default current Application Native UI compiler owner."""
from __future__ import annotations
import argparse
import json
import os
from pathlib import Path
import plistlib
import re
import signal
import sys
import time

import native_ui_context as N

sys.dont_write_bytecode = True


def interrupted(number, frame):
    raise RuntimeError("Owned hosted compiler interrupted: " + str(number))


def retain_controls(controls, state, root):
    originals = {}
    for name, pin in state.items():
        raw = N.read(controls / name, pin, 16*N.MIB if name.endswith("/requests/current-native-ui.json") else 4*N.MIB)
        target = root / "evidence/control-source-originals" / name
        target.parent.mkdir(mode=0o700, parents=True, exist_ok=True)
        copy = N.put(target, raw)
        originals[name] = {"original": {"path": str(controls / name), **{key: pin[key] for key in ("bytes", "sha256")}},
                           "gitBlob": pin["gitBlob"], "retained": copy}
    return N.write(root / "evidence/control-source-originals.json", originals)


def actual_toolchain(current, queries, runtime):
    evidence, output = {}, {}
    producer = current["applicationState"]["toolchain"]["observation"]
    N.require(current["applicationState"]["toolchain"]["reference"] == current["receipt"]["currentToolchain"]
              and producer["developerDir"] == N.APPLICATION_TOOLCHAIN["developerDir"] == N.DEVELOPER,
              "Whole admitted Application compiler identity required before current NativeUI observation")
    for role, argv in (("xcode", ["xcodebuild", "-version"]),
                       ("swift", ["swift", "--version"]),
                       ("sdk", ["xcrun", "--sdk", "iphonesimulator", "--show-sdk-build-version"]),
                       ("swiftc", ["xcrun", "swiftc", "--version"]),
                       *(("tool-" + name, ["xcrun", "--find", name]) for name in ("xcodebuild", "swift", "swiftc")),
                       ("sdk-path", ["xcrun", "--sdk", "iphonesimulator", "--show-sdk-path"]),
                       ("sdk-version", ["xcrun", "--sdk", "iphonesimulator", "--show-sdk-version"])):
        log, command = queries.run(argv, "toolchain-" + role, 60)
        raw = Path(log).read_bytes()
        output[role] = raw.decode("utf-8")
        evidence[role] = {"log": {"path": str(log), **{key: value for key, value in N.identity(raw).items() if key != "gitBlob"}},
                          "command": command}
    N.require(output["xcode"].strip() == current["receipt"]["toolchain"]["xcode"] == producer["xcode"] == N.APPLICATION_TOOLCHAIN["xcodeVersion"]
              and output["swift"] == output["swiftc"] == current["receipt"]["toolchain"]["swift"]
                  == producer["swift"] == producer["swiftc"] == N.APPLICATION_TOOLCHAIN["swiftVersion"],
              "Actual current NativeUI Xcode27.2/Swift6.4.2 must equal the separately compiled Application")
    selected = Path(N.DEVELOPER)
    physical = selected.resolve(strict=True)
    N.require(str(physical) == producer["physicalDeveloperDir"]
            and os.environ.get("DEVELOPER_DIR") == N.DEVELOPER
            and queries.original.environment.get("DEVELOPER_DIR") == N.DEVELOPER,
            "Parent, child and actual physical Xcode must agree with the admitted Application")
    suffixes = {"xcodebuild": "usr/bin/xcodebuild",
                "swift": "Toolchains/XcodeDefault.xctoolchain/usr/bin/swift",
                "swiftc": "Toolchains/XcodeDefault.xctoolchain/usr/bin/swiftc"}
    tools = {}
    fields = ("st_dev", "st_ino", "st_size", "st_mode", "st_uid", "st_gid", "st_nlink", "st_mtime_ns", "st_ctime_ns")
    for name, suffix in suffixes.items():
        text = output["tool-" + name].strip()
        N.require(text and "\n" not in text and len(text) <= 4096, "One literal current selected tool path required")
        actual, expected = Path(text), selected / suffix
        resolved = actual.resolve(strict=True)
        N.require(actual.is_absolute() and resolved == expected.resolve(strict=True)
                and str(resolved) == producer["tools"][name]["physicalPath"]
                and resolved.is_relative_to(physical) and resolved.is_file() and os.access(resolved, os.X_OK),
                "Current tool is not the same selected physical Xcode as the App: " + name)
        metadata = resolved.stat()
        tools[name] = {"xcrunPath": text, "selectedPath": str(expected), "physicalPath": str(resolved),
                       "metadata": {key: str(getattr(metadata, key)) for key in fields}}
    sdk = producer["sdk"]
    path_text, version, build = output["sdk-path"].strip(), output["sdk-version"].strip(), output["sdk"].strip()
    N.require(path_text and "\n" not in path_text and len(path_text) <= 4096
            and version == sdk["version"] and build == sdk["buildVersion"]
            and re.fullmatch(r"27(?:\.[0-9]+){1,2}", version),
            "Current actual SDK version/build differs from the App compiler")
    sdk_path = Path(path_text)
    sdk_physical = sdk_path.resolve(strict=True)
    sdk_parent = (selected / "Platforms/iPhoneSimulator.platform/Developer/SDKs").resolve(strict=True)
    N.require(sdk_path.is_absolute() and sdk_physical.is_dir() and sdk_physical.parent == sdk_parent
            and sdk_parent.is_relative_to(physical) and str(sdk_physical) == sdk["physicalPath"]
            and sdk_physical.name in ("iPhoneSimulator.sdk", "iPhoneSimulator" + version + ".sdk"),
            "Current actual SDK physical path differs from the App compiler")
    for row in tools.values():
        actual = Path(row["xcrunPath"]).resolve(strict=True)
        N.require(str(actual) == row["physicalPath"] and all(str(getattr(actual.stat(), key)) == value
                for key, value in row["metadata"].items()), "A current selected tool changed during observation")
    N.require(selected.resolve(strict=True) == physical and sdk_path.resolve(strict=True) == sdk_physical,
            "Current selected developer/SDK changed during observation")
    selected_proof = {"schema": "pinkha-current-product-toolchain-identity-v1",
        "applicationOriginal": current["applicationState"]["toolchain"]["reference"],
        "developerDir": N.DEVELOPER, "physicalDeveloperDir": str(physical),
        "parentDeveloperDir": os.environ["DEVELOPER_DIR"], "childDeveloperDir": queries.original.environment["DEVELOPER_DIR"],
        "tools": tools, "sdk": {"selector": "iphonesimulator", "path": path_text,
            "physicalPath": str(sdk_physical), "version": version, "buildVersion": build},
        "xcodeAliasesCreated": False, "historicalTypecheckRecredited": False}
    info = plistlib.loads((current["app"] / "Info.plist").read_bytes())
    N.require(info.get("DTXcodeBuild") == "27B52" and info.get("DTSDKName") == "iphonesimulator" + version
              and info.get("DTSDKBuild") == build, "Exact producer App SDK identity differs")
    evidence["producerSDK"] = {key: info[key] for key in ("DTXcodeBuild", "DTSDKName", "DTSDKBuild")}
    evidence["selectedToolchain"] = selected_proof
    log, command = queries.run(["xcrun", "simctl", "list", "--json"], "runtime-inventory", 120)
    raw = Path(log).read_bytes()
    inventory = json.loads(raw)
    selected = [row for row in inventory["runtimes"] if row.get("identifier") == runtime["identifier"]
                and row.get("version") == runtime["version"] == "27.0" and row.get("isAvailable") is True
                and (runtime["build"] is None or row.get("buildversion") == runtime["build"])]
    N.require(runtime["buildBinding"] == "ACTUAL_PRECREATION_ORIGINAL_INVENTORY" and len(selected) == 1
              and isinstance(selected[0].get("buildversion"), str) and selected[0]["buildversion"],
              "One actual available iOS27 runtime is required; no simulator is created or booted")
    evidence["runtime"] = {"selected": selected[0], "log": {"path": str(log),
        **{key: value for key, value in N.identity(raw).items() if key != "gitBlob"}}, "command": command,
        "devicesCreated": 0, "devicesBooted": 0, "runtimeAccepted": False}
    return evidence


def inspect(args):
    observed = N.environment()
    controls = N.physical(Path(observed["workspace"]) / "controls-source", True)
    N.require(Path(__file__).resolve() == controls / N.PREFIX / "run.py", "Exact separately selected controls checkout required")
    request, raw, specification = N.request_input(args.request, controls, observed)
    output = Path(os.environ["GITHUB_OUTPUT"])
    N.require(output.is_absolute() and output.parent.is_dir(), "Actual Actions output file required")
    with output.open("a") as stream:
        stream.write("app-source=" + request["appSource"]["commit"] + "\n")
    print(json.dumps({"status": "ROOT_BOUND_INPUTS_INSPECTED_NO_BUILD", "requestSHA256": N.identity(raw)["sha256"],
        "sourceCommit": request["appSource"]["commit"], "childrenStarted": 0}), flush=True)
    return 0


def run(args):
    observed = N.environment()
    controls = N.physical(Path(observed["workspace"]) / "controls-source", True)
    fixture = N.physical(Path(observed["workspace"]) / "app-source", True)
    N.require(Path(__file__).resolve() == controls / N.PREFIX / "run.py" and controls != fixture,
              "Distinct actual controls and original Application source checkouts required")
    request, raw, specification = N.request_input(args.request, controls, observed)
    common, materialize, admission = N.load_common(controls, specification)
    maximum = N.allocation_envelope(request)
    root = Path(observed["runnerTemp"]) / ("pinkha-current-native-ui-" + observed["runID"] + "-" + observed["runAttempt"])
    N.require(root.parent.resolve(strict=True) == root.parent and not os.path.lexists(root), "Create-only run-owned compiler namespace required")
    memory = common.mac_memory()
    free = __import__("shutil").disk_usage(root.parent).free
    numeric = {"freeBytes": free, "requiredFreeBytes": N.POLICY["liveFloorBytes"] + N.POLICY["concurrentReserveBytes"] + maximum,
               "memory": memory, "requiredMemoryBytes": N.POLICY["memoryAdmissionBytes"],
               "allocationBasis": request["resources"]["allocationBasis"], "at": time.time(),
               "downloads": 0, "compilerInvocations": 0}
    print(json.dumps({"numericAdmission": numeric}, sort_keys=True), flush=True)
    N.require(free >= numeric["requiredFreeBytes"] and memory["availableBytes"] >= numeric["requiredMemoryBytes"],
              "Fresh measured original floor, complete input allocation and compiler allowance refused before mkdir/download")
    budget = N.Budget(root, controls, fixture, request, observed, common)
    root.mkdir(mode=0o700)
    (root / "evidence").mkdir(mode=0o700)
    outcome = {"schema": "pinkha-hosted-current-native-ui-job-v1", "status": "FAIL", "context": observed,
               "rootWindow": request["rootWindow"], "requestSHA256": N.identity(raw)["sha256"],
               "compilerReceipt": None, "startedAt": time.time(), "errors": [], "testsExecuted": 0,
               "runtimeAdmission": False, "applicationBuilds": 0, "nativeLibraryBuilds": 0,
               "simulatorsCreated": 0, "releaseArchive": False, "testFlightUploaded": False}
    queries = current = before = None
    for number in (signal.SIGTERM, signal.SIGINT, signal.SIGALRM):
        signal.signal(number, interrupted)
    signal.setitimer(signal.ITIMER_REAL, max(0.001, budget.deadline - time.monotonic()))
    try:
        N.put(root / "evidence/request.original.json", raw)
        N.write(root / "evidence/numeric-admission.json", numeric)
        N.write(root / "evidence/owner.json", {**observed, "rootWindow": request["rootWindow"],
                "ownerKind": "EXCLUSIVE_SAME_RUN_DIRECTORY", "policy": N.POLICY})
        N.require((controls / N.PREFIX / "requests/current-native-ui.json").read_bytes() == raw,
                  "Root-bound activation request changed before retention")
        before = N.controls_state(request, controls, specification)
        N.write(root / "evidence/controls-before.json", before)
        outcome["controlSourceOriginals"] = retain_controls(controls, before, root)
        base = common.source_module(controls, admission.BASE_PATH, specification, "native_ui_original_product_gate", budget.pulse)
        pin = request["productContract"]["controls"]["owner"]
        owner = base.load_control(dict(pin, path=str(controls / pin["repositoryPath"])), base.OWNER_SHA,
                                  "native_ui_materializer_original73bb", budget.pulse)
        # This is the unchanged original owner module, not the workflow context.
        input_deadline = min(budget.deadline, time.monotonic() + N.POLICY["inputSeconds"])
        def input_pulse(label):
            N.require(time.monotonic() < input_deadline, "Original1800-second complete materialization deadline: " + label)
            budget.pulse(label)
        materialize.configure(root, input_pulse, input_deadline)
        bound, proof = materialize.materialize(request, controls, fixture, root, owner)
        outcome["materialization"] = proof
        outcome["credentialEnvironmentRemovedBeforeAnyChild"] = common.safe_environment()
        materialize.DEADLINE = time.monotonic()
        current = admission.admit(bound["path"], bound["sha256"], budget.pulse, controls, specification, "native-ui-compiler-input")
        N.require(current["receipt"]["sourceCommit"] == request["appSource"]["commit"]
                  and current["receipt"]["sourceTree"] == request["appSource"]["tree"], "Actual admitted Application source differs")
        allocation = current["custody"].json(request["allocationEvidence"]["productAllocationOriginal"])
        N.require(allocation["completeProductsAllocatedBytes"] == request["allocationEvidence"]["observedCompleteProductsAllocatedBytes"],
                  "Bound whole original product allocation disagrees with its actual receipt")
        product_proof = N.write(root / "evidence/current-application-admission.json", current["proof"])
        outcome["applicationAdmission"] = product_proof
        queries = N.Queries(current["owner"], root / "evidence/owned-queries", fixture, budget, observed)
        control = N.git_identity(controls, observed["workflowSourceCommit"], None, queries, "controls-before")
        observed["controlSource"] = {"commit": control["commit"], "tree": control["tree"]}
        N.write(root / "evidence/actual-control-source.json", observed["controlSource"])
        outcome["actualToolchain"] = N.write(root / "evidence/actual-toolchain.json", actual_toolchain(current, queries, request["runtime"]))
        # All four producer controls were whole-read before this private import.
        import native_ui_build as compiler
        intake = compiler.preflight(request, controls, fixture, root, current, observed, queries, budget.pulse)
        outcome["compilerReceipt"] = compiler.build(request, root, controls, fixture, observed, current,
            admission, queries, budget, intake, product_proof)
        outcome["status"] = "PASS_ORIGINAL_NATIVE_UI_RUNNER_BUILD_NOT_RUNTIME_ACCEPTANCE"
    except BaseException as exc:
        outcome.setdefault("firstFailure", {"type": type(exc).__name__, "message": str(exc)})
    finally:
        budget.finish()
        signal.setitimer(signal.ITIMER_REAL, max(0.001, budget.cleanup_deadline - time.monotonic()))
        try:
            actual_receipt = root / "native-ui/evidence/receipt.json"
            if actual_receipt.is_file() and not actual_receipt.is_symlink():
                original = actual_receipt.read_bytes()
                outcome["compilerReceipt"] = {"path": str(actual_receipt),
                    **{key: value for key, value in N.identity(original).items() if key != "gitBlob"}}
                outcome["compilerReceiptStatus"] = json.loads(original)["status"]
            if queries is not None:
                queries.closed()
                if "controlSource" in observed:
                    outcome["controlIdentityAfter"] = N.git_identity(controls, observed["controlSource"]["commit"],
                        observed["controlSource"]["tree"], queries, "controls-after")
            if current is not None:
                current["pulse"] = budget.pulse
                outcome["applicationReadback"] = admission.recheck(current)
                outcome["originalCustodyReadback"] = current["custody"].recheck()
                for name, row in current["before"]["files"].items():
                    budget.pulse("final-whole-fixture-source")
                    N.read(fixture / N.relative(name), row, max(row["bytes"], 1))
            if before is not None:
                after = N.controls_state(request, controls, specification)
                N.require(after == before, "Every executing/source control changed during compiler custody")
                outcome["controlsAfter"] = N.write(root / "evidence/controls-after.json", after)
            budget.pulse("final-custody", True)
        except BaseException as exc:
            outcome["errors"].append({"phase": "final-original-custody", "type": type(exc).__name__, "message": str(exc)})
            outcome.setdefault("firstFailure", outcome["errors"][-1])
            outcome["status"] = "FAIL"
        outcome.update(finishedAt=time.time(), resources=budget.proof(),
                       readOnlyCommands=queries.rows if queries is not None else [],
                       readOnlyCommandGroupsClosed=(set(queries.original.groups) <= queries.original.absent_groups) if queries is not None else True)
        if not outcome["readOnlyCommandGroupsClosed"] or outcome["compilerReceipt"] is None:
            outcome["status"] = "FAIL"
        try:
            receipt = N.write(root / "evidence/job-receipt.json", outcome)
            print(json.dumps({"status": outcome["status"], "receipt": receipt, "compilerReceipt": outcome["compilerReceipt"],
                              "firstFailure": outcome.get("firstFailure"), "testsExecuted": 0}, sort_keys=True), flush=True)
        except BaseException as exc:
            outcome["status"] = "FAIL"
            print(json.dumps({"status": "FAIL_TERMINAL_RETENTION", "firstFailure": outcome.get("firstFailure"),
                              "retentionFailure": {"type": type(exc).__name__, "message": str(exc)}}), flush=True)
        signal.setitimer(signal.ITIMER_REAL, 0)
    return 0 if outcome["status"] == "PASS_ORIGINAL_NATIVE_UI_RUNNER_BUILD_NOT_RUNTIME_ACCEPTANCE" else 1


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--request", type=Path, required=True)
    parser.add_argument("--inspect-request", action="store_true")
    args = parser.parse_args()
    return inspect(args) if args.inspect_request else run(args)


if __name__ == "__main__":
    raise SystemExit(main())
