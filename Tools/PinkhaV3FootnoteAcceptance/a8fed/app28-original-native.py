#!/usr/bin/env python3
"""Execute the original Footnote App28 through the unchanged native lifecycle.

This selects the original presentation-state tests on a8fed, which contains
the f424 editor bridge. These tests do not establish editor/UI behavior,
Core30, physical-device behavior or a release.
"""
from __future__ import annotations
import argparse, hashlib, importlib.util, json, os, plistlib, platform, re, signal, stat, sys, time, uuid
from pathlib import Path
sys.dont_write_bytecode = True
EXPECTED = {"footnote28": 28}
APP = 'a8fed5eafe7cf4095d087ed4ef913debdba51c3f'
UI = 'c34cde781f0d0d548450fb801d646d6d2bfc7c94'
API_SHA = 'b7c415ecc61179f45837444db31e3e8eba6e309e134deb3b3488738a39a40c88'
SOURCE_TRANSITION_SHA256 = '902582278d2f10a1901cd14a66ce1bad8829ac891ef1ab73f9691313313b7d18'

def load_api(path, expected_sha):
    data = path.read_bytes()
    if hashlib.sha256(data).hexdigest() != expected_sha:
        raise ValueError("Admitted V3 API bytes differ")
    spec = importlib.util.spec_from_file_location("pinkha_original_v3_units_api", path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module

def load_source_transition(api):
    path = Path(__file__).resolve().with_name("sdk_source_transition.py")
    return load_api(path, SOURCE_TRANSITION_SHA256)

def source_contracts(api, source, commit, plan):
    """Read the 13 current protected inputs and five original component inputs."""
    rows = plan["protectedContracts"]
    api.require(len(rows) == 18 and len({row["path"] for row in rows}) == 18,
                "The complete original/current Footnote contract set is required")
    api.require(api.git(source, "rev-parse", "HEAD").decode().strip() == commit
                and not api.git(source, "status", "--porcelain", "--untracked-files=no").strip(),
                "The actual compiled App source is no longer unchanged")
    observed = []
    for row in rows:
        relative = row["path"]
        api.require(isinstance(relative, str)
                    and relative.startswith(("Anytype/", "AnytypeTests/", "Modules/"))
                    and all(part not in {"", ".", ".."} for part in relative.split("/")),
                    "Original relative Footnote input required")
        path = source / relative
        api.require(path.parent.resolve().is_relative_to(source) and not path.is_symlink(),
                    "Footnote contract escaped its original source")
        before = path.lstat()
        api.require(stat.S_ISREG(before.st_mode) and row["mode"] == "100644"
                    and not bool(before.st_mode & stat.S_IXUSR), "Original Footnote mode differs")
        raw = api.raw(path)
        after = path.lstat()
        api.require((before.st_dev, before.st_ino, before.st_size, before.st_mtime_ns) ==
                    (after.st_dev, after.st_ino, after.st_size, after.st_mtime_ns),
                    "Footnote input changed during its physical read")
        api.require(raw == api.git(source, "show", commit + ":" + relative)
                    and len(raw) == row["bytes"] and api.sha(raw) == row["sha256"],
                    "Original/current Footnote contract bytes differ: " + relative)
        tree_row = row["mode"] + " blob " + row["blob"] + "\t" + relative
        api.require(api.git(source, "ls-tree", commit, "--", relative).decode().strip() == tree_row,
                    "Original/current Footnote Git input differs: " + relative)
        observed.append(dict(row))
    return observed

def execute(admission, raw_admission, plan, api, root):
    require = api.require
    require(platform.system() == "Darwin" and platform.machine() == "arm64", "Apple Silicon Mac required")
    require(admission.get("schema") == "pinkha-v3-existing-app-units-admission-v1", "Explicit App unit admission required")
    source, commit = Path(admission["sourceRoot"]), admission["sourceCommit"]
    require(re.fullmatch(r"[0-9a-f]{64}", SOURCE_TRANSITION_SHA256) is not None,
            "Actual a8fed SDK transition controller is not yet bound")
    require(commit == APP and admission["apiCommit"] == UI and admission["apiSHA256"] == API_SHA,
            "Exact a8fed App and original current API are required")
    require(plan.get("schema") == "pinkha-v3-existing-app-unit-plan-v1"
            and plan.get("source") == commit and plan.get("testTarget") == api.NATIVE
            and plan.get("total") == 28, "Exact original 28-test source plan required")
    require(admission["groups"] == ["footnote28"]
            and [group["name"] for group in plan["groups"]] == ["footnote28"],
            "Only the complete original Footnote App28 selection is admitted")
    require(api.raw(Path(api.__file__).resolve()) ==
            api.git(source, "show", admission["apiCommit"] + ":Tools/PinkhaV3UIAcceptance/current_ui.py"),
            "Controller API must be exact original Git bytes")
    require(not root.exists() and root.is_absolute() and root.parent.resolve() == root.parent,
            "Fresh private evidence root required")
    root.mkdir(mode=0o700)
    evidence = root / "evidence"
    api.write_bytes(evidence / "admission.json", raw_admission)
    api.write(evidence / "selection-plan.json", plan)
    shared, helpers, hooks, _startup, _generator = api.original_apis(source, commit, root / "originals")
    toolchain = api.validate_toolchain(admission["toolchain"])
    commands = api.current_commands(shared.Commands, root / "commands", source, admission["resourceLimits"],
                                    toolchain["developerDirectory"])
    result = {"status": "FAIL", "sourceCommit": commit, "appBuilds": 0, "uiBuilds": 0,
              "groups": {}, "releaseAccepted": False, "fullMatrixAccepted": False,
              "historicalIntakeModified": False, "physicalDevice": "NOT_RUN"}
    consumer, built = None, {}
    contracts_before, source_qualification = None, None
    previous = {s: signal.getsignal(s) for s in (signal.SIGTERM, signal.SIGINT)}
    def interrupted(number, _frame):
        raise KeyboardInterrupt("owned native controller interrupted: " + str(number))
    for number in previous:
        signal.signal(number, interrupted)
    try:
        row = admission["build"]
        terminal = api.decode(api.pinned(row["result"]))
        process = api.decode(api.pinned(row["process"]))
        api.validate_terminal_build(process, terminal, commit=commit, kind="app")
        source_qualification = load_source_transition(api).validate(
            api, source, Path(row["result"]["path"]).parent, process, terminal)
        require(source_qualification == admission["currentSourceQualification"],
                "Current SDK consumer transition differs from the composed admission")
        result["currentSourceQualification"] = source_qualification
        contracts_before = source_contracts(api, source, commit, plan)
        result["protectedContractsBefore"] = contracts_before
        require(terminal.get("a2uiOriginalInputsUnchanged") is True, "Generated original A2UI inputs changed")
        result["actualToolchain"] = api.observe_toolchain(commands, toolchain)
        result["dependencies"] = api.validate_dependency_files(admission, source, helpers)
        result["dependencyProducerBinding"] = api.bind_dependency_producer(result["dependencies"], terminal)
        selections = {}
        provenance = []
        for group in plan["groups"]:
            name = group["name"]
            require(name in EXPECTED and len(group["methods"]) == EXPECTED[name]
                    and len(set(group["methods"])) == EXPECTED[name], "Exact existing group count differs")
            observed = []
            for item in group["sourceFiles"]:
                relative = item["path"]
                require(relative.startswith("AnytypeTests/") and relative.endswith(".swift"), "Native test file required")
                raw = api.git(source, "show", commit + ":" + relative)
                require(raw == api.raw(source / relative) and len(raw) == item["bytes"] and api.sha(raw) == item["sha256"], "Original native fixture differs")
                if "testClasses" not in item:
                    class_name = Path(relative).stem
                    methods = re.findall(r"\bfunc\s+(test\w+)\s*\(", raw.decode())
                    observed.extend(class_name + "/" + method for method in methods)
                else:
                    text = raw.decode()
                    declarations = list(re.finditer(
                        r"(?m)^(?:(?:private|fileprivate|internal|public|open|final)\s+)*class\s+"
                        r"([A-Za-z_]\w*)\b([^\n{]*)\{", text))
                    cases = [(index, value) for index, value in enumerate(declarations)
                             if re.search(r"\bXCTestCase\b", value.group(2))]
                    require([value.group(1) for _, value in cases] == item["testClasses"],
                            "Exact original XCTest classes differ")
                    file_methods = []
                    for index, declaration in cases:
                        end = declarations[index + 1].start() if index + 1 < len(declarations) else len(text)
                        names = re.findall(r"\bfunc\s+(test\w+)\s*\(",
                                           text[declaration.end():end])
                        file_methods.extend(declaration.group(1) + "/" + name for name in names)
                    require(len(file_methods) == len(re.findall(r"\bfunc\s+(test\w+)\s*\(", text)),
                            "A native test method is outside its declared XCTest class")
                    observed.extend(file_methods)
                provenance.append({"path": relative, "bytes": len(raw), "sha256": api.sha(raw)})
            require(set(observed) == set(group["methods"]) and len(observed) == EXPECTED[name],
                    "Exact original native method set differs")
            if name in admission["groups"]:
                selections[name] = group["methods"]
        api.write(evidence / "original-test-provenance.json", provenance)
        built["app"] = api.admit_build(row, kind="app", source=source, commit=commit,
                                      shared=shared, commands=commands, root=root)
        app = built["app"]["products"] / "Debug-Anytype-iphonesimulator/Anytype.app"
        require(plistlib.loads(api.raw(app / "Info.plist"))["CFBundleIdentifier"] == api.BUNDLE,
                "Original App bundle identity differs")
        commands.run(["/usr/bin/codesign", "--verify", "--deep", "--strict", str(app)],
                     "verify-original-app", 120)
        result["originalSDKCheck"] = api.check_original_sdk(commands, source)
        log, _ = commands.run(["xcrun", "simctl", "list", "--json"], "actual-simulator-inventory", 60)
        inventory = api.decode(api.raw(log))
        runtimes = [r for r in inventory["runtimes"] if r.get("identifier") == api.RUNTIME]
        devices = [d for d in inventory["devicetypes"] if d.get("identifier") == admission["deviceType"]]
        require(len(runtimes) == len(devices) == 1 and runtimes[0].get("isAvailable") is True
                and runtimes[0].get("version") == api.OS_VERSION
                and runtimes[0].get("buildversion") == api.OS_BUILD, "Exact original iOS 27.0 runtime required")
        family = "iphone" if devices[0]["name"].startswith("iPhone") else "ipad" if devices[0]["name"].startswith("iPad") else None
        require(family == admission["deviceFamily"], "Device family differs")
        supported = {d["identifier"] if isinstance(d, dict) else d for d in runtimes[0].get("supportedDeviceTypes", [])}
        require(not supported or admission["deviceType"] in supported, "Unsupported runtime device")
        result["actualConfiguration"] = {"runtime": runtimes[0], "device": devices[0]}
        binding = {"sourceSHA": commit, "runID": str(time.time_ns() // 1000), "runAttempt": "1", "nonce": uuid.uuid4().hex}
        result["binding"] = binding
        result["bindingIdentityKind"] = "unique local receipt identity, not a GitHub Actions run ID"
        consumer = hooks["OriginalConsumerHooks"]()
        consumer.root, consumer.source, consumer.admission = root, source, admission
        consumer.commands, consumer.built, consumer.app = commands, built, app
        consumer.binding, consumer.helpers = binding, helpers
        consumer.carriers = helpers["run_ui27"].code_carriers(app)
        consumer.devices, consumer.invoked_devices, consumer.current = [], set(), None
        directory = evidence / "lanes/app-units"
        directory.mkdir(parents=True, mode=0o700)
        udid, _ = consumer.create("app-units", directory, editor=False)
        for name in admission["groups"]:
            outcome, _ = consumer.stage(directory, name, udid,
                                        [method + "()" for method in selections[name]], {},
                                        target=api.NATIVE, allowance=300)
            require(outcome.get("status") == "PASS", "Original native stage failed: " + name)
            result["groups"][name] = outcome
            api.write(evidence / ("PROGRESS-" + name + ".json"), result)
        require(set(result["groups"]) == set(admission["groups"]), "Missing actual native group")
        result["status"] = "PASS_SELECTED_EXISTING_APP_NATIVE_TESTS"
        result["passedSelectedCount"] = sum(EXPECTED[name] for name in admission["groups"])
    except BaseException as exc:
        result["firstFailure"] = shared.error(exc)
    finally:
        errors = []
        if consumer:
            for udid in consumer.devices:
                try:
                    result["retainedPrivateWitnesses"] = consumer.preserve(
                        udid, evidence / "lanes/app-units", "app-units")
                except BaseException as exc:
                    errors.append({"phase": "preserve", **shared.error(exc)})
                try:
                    commands.run(["xcrun", "simctl", "shutdown", udid], "app-units-final-shutdown", 60, capacity=False)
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
        if contracts_before is not None:
            try:
                result["protectedContractsAfter"] = source_contracts(api, source, commit, plan)
                require(result["protectedContractsAfter"] == contracts_before,
                        "Footnote source contracts changed during native execution")
                current_qualification = load_source_transition(api).validate(
                    api, source, Path(row["result"]["path"]).parent, process, terminal)
                require(current_qualification == source_qualification,
                        "Current SDK producer/consumer bindings changed during execution")
            except BaseException as exc:
                errors.append({"phase": "footnote-contracts-after", **shared.error(exc)})
        if errors or result["ownedGroups"]["status"] != "PASS":
            result["status"] = "FAIL"
        result["cleanupErrors"], result["finishedAt"] = errors, time.time()
        api.write(evidence / "RESULT.json", result)
        for number, handler in previous.items():
            signal.signal(number, handler)
    return result

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--admission", type=Path, required=True)
    parser.add_argument("--admission-sha256", required=True)
    parser.add_argument("--plan", type=Path, required=True)
    parser.add_argument("--api", type=Path, required=True)
    parser.add_argument("--root", type=Path, required=True)
    args = parser.parse_args()
    raw = args.admission.read_bytes()
    if hashlib.sha256(raw).hexdigest() != args.admission_sha256:
        raise ValueError("Original dispatched admission hash differs")
    admission = json.loads(raw)
    api = load_api(args.api, admission["apiSHA256"])
    plan_raw = args.plan.read_bytes()
    api.require(api.sha(plan_raw) == admission["planSHA256"], "Selection plan hash differs")
    result = execute(admission, raw, json.loads(plan_raw), api, args.root)
    print(json.dumps({k: result.get(k) for k in ["status", "sourceCommit", "passedSelectedCount", "firstFailure", "cleanupErrors"]}))
    return 0 if result["status"] == "PASS_SELECTED_EXISTING_APP_NATIVE_TESTS" else 1

if __name__ == "__main__":
    raise SystemExit(main())
