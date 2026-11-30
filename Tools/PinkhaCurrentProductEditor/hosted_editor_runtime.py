"""Adapters around unchanged original Consumer, owner, descriptor and lane bodies."""
from __future__ import annotations
import copy
import hashlib
import os
from pathlib import Path
import plistlib
import re
import time
from types import SimpleNamespace
from hosted_editor_context import require, physical, stable, write, mac_memory, MIB, FLOOR, RESERVE, PROTECTED, DEVELOPER, APPLICATION_TOOLCHAIN

class DescriptorShared:
    """Use the exact current relocated descriptor binder in an isolated namespace."""
    def __init__(self, original, binder, products):
        self.original, self.binder, self.products = original, binder, products
    def __getattr__(self, name):
        return getattr(self.original, name)
    def bind_descriptor(self, item, app, selector, environment):
        target, selected = selector.split("/", 1)
        require(target in ("AnytypeTests", "PinkhaStage1AcceptanceUITests"), "Original editor target required")
        value = plistlib.loads(self.original.raw(item["descriptor"]))
        _, path, version = self.binder.target_entry(value, target)
        require(path == (["TestConfigurations", 0, "TestTargets", 0] if target == "AnytypeTests"
                         else ["PinkhaStage1AcceptanceUITests"]),
                "The unchanged original multi-selector adapter requires its exact selected-target position")
        return self.binder.bind_descriptor(item, app, target, "original-editor-method",
                                            selected, environment, self.products)

def reference(path):
    path = physical(path)
    meta = path.stat()
    h = hashlib.sha256()
    with path.open("rb") as stream:
        for block in iter(lambda: stream.read(MIB), b""):
            h.update(block)
    ref = {"path": str(path), "bytes": meta.st_size, "sha256": h.hexdigest()}
    stable(path, ref, maximum=max(meta.st_size, 1), keep=False)
    return ref

class HostedBudget:
    """The original Budget remains unchanged; hosted memory and per-job ceilings add predicates."""
    def __init__(self, original, context):
        self.original, self.context = original, context
        self.direct = 0
        self.command_rows = []
        self.adapters = []
        self.blocked = None
        self.last_memory = 0
        self.minimum_memory = None
        self.memory_observations = []
    def __getattr__(self, name):
        return getattr(self.original, name)
    def pulse(self, label, cleanup=False):
        value = self.original.pulse(label, cleanup)
        now = time.monotonic()
        if now - self.last_memory >= 5:
            memory = mac_memory()
            self.last_memory = now
            available = memory["availableBytes"]
            self.minimum_memory = available if self.minimum_memory is None else min(self.minimum_memory, available)
            self.memory_observations.append({"at": time.time(), "role": label, **memory})
            require(len(self.memory_observations) <= 4000, "Finite hosted memory sample bound")
            require(cleanup or available >= self.policy["memoryLiveBytes"], "Hosted memory live floor")
        return value
    def admit_command(self, namespace, label, timeout, cleanup):
        require(self.blocked is None, "An unresolved original command closed the whole hosted job")
        require(self.direct < self.policy["maximumCommandsPerJob"] == 128, "Explicit hosted per-job command ceiling")
        self.pulse("command:" + namespace + ":" + label, cleanup)
        end = self.cleanup_deadline if cleanup else self.deadline
        require(time.monotonic() + timeout + 26 < end,
                "Full original timeout and original cleanup interval must fit; no timeout shortening")
        self.direct += 1
        self.command_rows.append({"namespace": namespace, "label": label, "timeout": timeout, "cleanup": cleanup})
    def latch(self, adapter):
        unresolved = sorted(set(adapter.groups).difference(adapter.absent_groups))
        if unresolved and self.blocked is None:
            self.blocked = {"namespace": adapter.namespace, "groups": unresolved,
                            "status": "UNRESOLVED_ORIGINAL_OWNER_NO_LATER_COMMAND", "at": time.time()}

class HostedCommands:
    """Finite command adapter; the original Commands still owns every Popen and cleanup."""
    def __init__(self, calls, budget, context, namespace, source, initial_devices, selection=None):
        self.calls, self.budget, self.context = calls, budget, context
        self.namespace, self.source, self.selection = namespace, Path(source), selection
        original = calls.commands
        self.root, self.cwd = original.root, original.cwd
        self.groups, self.absent_groups = original.groups, original.absent_groups
        self.environment = original.environment
        mode = context.get("sourceMode", "packages-v1")
        require(mode in ("packages-v1", "application-v1"), "Explicit original product source mode required")
        developer = APPLICATION_TOOLCHAIN["developerDir"] if mode == "application-v1" else DEVELOPER
        require(context["developerDir"] == developer, "Owned command compiler selection differs from admission")
        self.environment["DEVELOPER_DIR"] = developer
        for name in list(self.environment):
            if (name in ("GH_TOKEN", "GITHUB_TOKEN", "ACTIONS_RUNTIME_TOKEN", "ACTIONS_ID_TOKEN_REQUEST_TOKEN")
                    or name.endswith(("_TOKEN", "_PASSWORD", "_SECRET"))):
                self.environment.pop(name, None)
        self.initial_devices = {value.lower() for value in initial_devices}
        self.created = {}
        self.product_pairs = set()
        budget.adapters.append(self)

    @property
    def is_open(self):
        self.budget.latch(self)
        return self.budget.blocked is None
    def present(self, group):
        return self.calls.commands.present(group)

    def _allowed(self, argv, label):
        require(isinstance(argv, (tuple, list)) and argv and all(isinstance(x, str) for x in argv),
                "Literal original command argv required")
        if argv[0] == "git":
            require(list(argv) in (
                ["git", "-C", str(self.source), "rev-parse", "HEAD"],
                ["git", "-C", str(self.source), "rev-parse", "HEAD^{tree}"],
                ["git", "-C", str(self.source), "status", "--porcelain=v1", "--untracked-files=all"],
                ["git", "-C", str(self.source), "ls-files", "-z"]),
                "Only exact read-only original source queries")
            return
        if argv[0] == "cp":
            require(len(argv) == 4 and argv[1] == "-cR" and (argv[2], argv[3]) in self.product_pairs,
                    "Only exact whole original product clones")
            return
        if argv == ["xcodebuild", "-version"] or argv == ["swift", "--version"]:
            return
        if argv == ["xcrun", "--sdk", "iphonesimulator", "--show-sdk-build-version"]:
            return
        if argv[:2] == ["xcodebuild", "test-without-building"]:
            require(self.selection is not None and "-xctestrun" in argv and "-destination" in argv
                    and "-parallel-testing-enabled" in argv
                    and argv[argv.index("-parallel-testing-enabled") + 1] == "NO"
                    and sum(value.startswith("platform=iOS Simulator,id=") for value in argv) == 1,
                    "Only exact original prebuilt test invocation")
            udid = argv[argv.index("-destination") + 1].removeprefix("platform=iOS Simulator,id=")
            require(udid in self.created and self.created[udid]["qualified"], "Only the exact owned simulator may run")
            path = physical(Path(argv[argv.index("-xctestrun") + 1]))
            require(path.is_relative_to(self.cwd / "clones"), "Only scoped original descriptor copies")
            wanted = [value.removeprefix("-only-testing:") for value in argv if value.startswith("-only-testing:")]
            require(wanted == [self.selection["preparationSelector"]] or wanted == self.selection["selectors"],
                    "Exact original preparation or four editor methods required")
            return
        if argv[:2] == ["xcrun", "xcresulttool"]:
            require((argv[2:4] == ["get", "test-results"] or argv[2:4] == ["export", "attachments"])
                    and "--path" in argv, "Only original result/attachment reads")
            path = physical(Path(argv[argv.index("--path") + 1]), True)
            require(path.is_relative_to(self.cwd / "evidence/lanes/editor") and path.name == "original.xcresult",
                    "Only this owned original result bundle")
            return
        require(argv[:2] == ["xcrun", "simctl"] and len(argv) >= 3, "No compiler, resolver or arbitrary command permitted")
        if argv[2] == "list":
            require(argv in (["xcrun", "simctl", "list", "--json"],
                             ["xcrun", "simctl", "list", "devices", "--json"]), "Finite simulator inventory only")
            return
        require(self.selection is not None, "Simulator mutations require an exact admitted cell")
        if argv[2] == "create":
            require(len(argv) == 6 and not self.created and argv[3] == self.selection["ownedName"]
                    and argv[4] == self.selection["deviceType"] and argv[5] == self.selection["runtime"],
                    "One exact original disposable create per cell")
            return
        require(argv[2] in ("boot", "bootstatus", "shutdown", "spawn", "install", "get_app_container", "ui")
                and len(argv) >= 4 and argv[3] in self.created and self.created[argv[3]]["qualified"],
                "Only this positively qualified new owned simulator")
        require(argv[3].lower() != PROTECTED.lower() and argv[3].lower() not in self.initial_devices,
                "Existing or protected simulator refused")
        if argv[2] == "spawn":
            require(argv[4:] in (
                ["defaults", "write", "-g", "AppleLanguages", "-array", self.selection["deviceLanguage"]],
                ["defaults", "write", "-g", "AppleLocale", "-string", self.selection["deviceLocale"]],
                ["defaults", "export", "NSGlobalDomain", "-"]), "Only original scoped device language operations")
        elif argv[2] == "ui":
            require(argv[4:] in (["appearance", self.selection["appearance"]], ["appearance"],
                                ["content_size", "large"], ["content_size"]), "Only original appearance/size operations")
        elif argv[2] == "install":
            require(len(argv) == 5 and argv[4] == self.selection["clonedApp"], "Only exact whole cloned original App install")
        elif argv[2] == "get_app_container":
            require(len(argv) == 6 and argv[4] == "io.anytype.app" and argv[5] in ("app", "data"),
                    "Only original owned App containers")
        else:
            require(argv[4:] == (["-b"] if argv[2] == "bootstatus" else []), "Original owned device argv differs")

    def run(self, argv, label, timeout=120, *, checked=True, capacity=True):
        self._allowed(argv, label)
        cleanup = not capacity
        self.budget.admit_command(self.namespace, label, timeout, cleanup)
        try:
            result = self.calls.run(list(argv), label, timeout, checked=checked, cleanup=cleanup)
            require(result[1]["timeoutSeconds"] == timeout, "Original child timeout was shortened")
            if argv[:3] == ["xcrun", "simctl", "create"]:
                self._created(argv, result)
            return result
        finally:
            self.budget.latch(self)

    def _created(self, argv, result):
        path, command = result
        require(command["status"] == "PASS_COMMAND", "Actual create must close successfully")
        raw = Path(path).read_bytes()
        require(len(raw) <= 4096, "Bounded exact create response")
        udid = raw.decode().strip()
        require(re.fullmatch(r"[0-9A-Fa-f]{8}(?:-[0-9A-Fa-f]{4}){3}-[0-9A-Fa-f]{12}", udid)
                and udid.lower() not in self.initial_devices and udid.lower() != PROTECTED.lower()
                and udid not in self.created, "Actual create returned a foreign or protected UUID")
        self.created[udid] = {"qualified": False, "originalCreate": reference(path)}
        label = "editor-created-before-first-boot"
        self.budget.admit_command(self.namespace, label, 60, False)
        observed_path, observed_command = self.calls.run(
            ["xcrun", "simctl", "list", "devices", "--json"], label, 60)
        self.budget.latch(self)
        require(observed_command["timeoutSeconds"] == 60, "Original preboot observation timeout changed")
        import json
        value = json.loads(Path(observed_path).read_bytes())
        found = [(runtime, row) for runtime, rows in value["devices"].items() for row in rows
                 if str(row.get("udid", "")).lower() == udid.lower()]
        require(len(found) == 1, "Exact newly created simulator must exist once")
        runtime, row = found[0]
        require(runtime == argv[5] and row["name"] == argv[3] and row["deviceTypeIdentifier"] == argv[4]
                and row["state"] == "Shutdown" and row["isAvailable"] is True,
                "New simulator original name/type/runtime/state differs before first boot")
        directory = physical(Path(self.context["home"]) / "Library/Developer/CoreSimulator/Devices" / udid, True)
        require(directory.stat().st_uid == self.context["runnerUID"], "New simulator owner differs")
        require(directory not in self.budget.owned, "Owned simulator allocation was already counted")
        self.budget.owned.append(directory)
        self.created[udid].update(qualified=True, path=str(directory),
                                  originalObservation=reference(observed_path), originalDevice=row)

def clone_current_products(current, cell_root, commands, owner):
    root = cell_root / "clones"
    root.mkdir(mode=0o700)
    built = {}
    for name, role in (("app", "app-derived"), ("ui", "ui-derived")):
        original = current["built"][role]
        source = original["products"]
        require(owner.inventory(source) == original["inventory"], "Original complete product changed before cloning")
        destination = root / (name + "-products")
        require(not os.path.lexists(destination), "Fresh clone target required")
        commands.original.product_pairs.add((str(source), str(destination)))
        previous = os.umask(0)
        try:
            commands.run(["cp", "-cR", str(source), str(destination)], "clone-" + name + "-products", 180)
        finally:
            os.umask(previous)
        require(owner.inventory(destination) == original["inventory"]
                and (destination.stat().st_mode & 0o7777) == original["rootMode"], "Full cloned product bytes/modes differ")
        descriptor = physical(destination / original["descriptorRelativePath"])
        require(descriptor.parent == destination and descriptor.read_bytes() == original["descriptor"].read_bytes(),
                "Exact original direct-root descriptor required")
        built[name] = {**original, "products": destination, "descriptor": descriptor, "copies": {}}
    relative_app = current["app"].relative_to(current["built"]["app-derived"]["products"])
    app = physical(built["app"]["products"] / relative_app, True)
    info = plistlib.loads((app / "Info.plist").read_bytes())
    require(info["CFBundleIdentifier"] == "io.anytype.app" and info["CFBundleExecutable"] == "Anytype"
            and (app / "Anytype").is_file(), "Original cloned App identity differs")
    return built, app

def qualify_fixture(source, current, commands, budget):
    before = current["before"]
    for suffix, arguments, expected in (
        ("head", ["rev-parse", "HEAD"], before["commit"]),
        ("tree", ["rev-parse", "HEAD^{tree}"], before["tree"]),
        ("status", ["status", "--porcelain=v1", "--untracked-files=all"], "")):
        log, _ = commands.run(["git", "-C", str(source), *arguments], "fixture-source-" + suffix, 60)
        require(Path(log).read_text().strip() == expected, "Clean exact actual compiled fixture Git identity differs")
    for name, ref in before["files"].items():
        budget.pulse("fixture-whole-source")
        path = Path(source) / name
        stable(path, ref, budget.pulse, max(ref["bytes"], 1), keep=False)
    return {"sourceCommit": before["commit"], "sourceTree": before["tree"],
            "wholeOriginalSourceFiles": len(before["files"]), "cleanIndependentCheckout": True,
            "compiledEffectiveLockDeltaRetainedSeparately": True, "sourceMutated": False}

def actual_toolchain(current, commands, originals, expected_runtime):
    receipt, custody = current["receipt"], current["custody"]
    source_mode = current["contract"]["app"].get("sourceMode", "packages-v1")
    require(source_mode in ("packages-v1", "application-v1")
            and commands.original.context["sourceMode"] == source_mode,
            "The observed consumer compiler must match the admitted product mode")
    application_toolchain = None
    if source_mode == "application-v1":
        # The shared reader has already joined all ten original compiler queries.
        # This consumer compares its new queries to those retained exact originals.
        application_toolchain = custody.json(receipt["currentToolchain"], 65536)
        require(application_toolchain["sourceCommit"] == receipt["sourceCommit"]
                and application_toolchain["workflowRun"] == receipt["workflowRun"]
                and application_toolchain["workflowAttempt"] == receipt["workflowAttempt"]
                and application_toolchain["developerDir"] == commands.original.context["developerDir"]
                    == APPLICATION_TOOLCHAIN["developerDir"]
                and application_toolchain["xcode"] == receipt["toolchain"]["xcode"]
                    == APPLICATION_TOOLCHAIN["xcodeVersion"]
                and application_toolchain["swift"] == receipt["toolchain"]["swift"]
                    == APPLICATION_TOOLCHAIN["swiftVersion"],
                "Current Application compiler observation differs from the admitted original")
    observed = []
    if application_toolchain is not None:
        observed.append({"role": "producer-application-toolchain", "origin": receipt["currentToolchain"],
                         "sdk": application_toolchain["sdk"], "historicalTypecheckRecredited": False})
    original_rows = receipt["commands"]
    probes = [
        (["xcodebuild", "-version"], "xcode"),
        (["swift", "--version"], "swift"),
        (["xcrun", "--sdk", "iphonesimulator", "--show-sdk-build-version"], "simulator-sdk-build"),
    ]
    for index, (argv, role) in enumerate(probes):
        log, command = commands.run(argv, "hosted-current-" + role, 60)
        data = Path(log).read_bytes()
        if role == "xcode":
            if source_mode == "application-v1":
                require(data.decode().strip() == application_toolchain["xcode"]
                        == APPLICATION_TOOLCHAIN["xcodeVersion"], "Actual Application Xcode identity differs")
            else:
                require(data.decode().strip() == receipt["toolchain"]["xcode"].strip()
                        == "Xcode 27.0\nBuild version 27A266a", "Actual current Xcode identity differs")
        elif role == "swift":
            require(data.decode() == receipt["toolchain"]["swift"], "Actual current Swift compiler identity differs")
        else:
            info = plistlib.loads((current["app"] / "Info.plist").read_bytes())
            if source_mode == "application-v1":
                sdk = application_toolchain["sdk"]
                require(sdk["selector"] == "iphonesimulator" and sdk["physicalPathInSelectedDeveloper"] is True
                        and re.fullmatch(r"27(?:\.[0-9]+){1,2}", sdk["version"])
                        and isinstance(sdk["buildVersion"], str) and sdk["buildVersion"]
                        and info.get("DTSDKName") == "iphonesimulator" + sdk["version"]
                        and info.get("DTXcodeBuild") == "27B52"
                        and data.decode().strip() == info.get("DTSDKBuild") == sdk["buildVersion"],
                        "Live SDK must match the whole actual Application SDK and App Info.plist")
            else:
                require(isinstance(info.get("DTSDKBuild"), str) and info["DTSDKBuild"]
                        and info.get("DTSDKName") == "iphonesimulator27.0"
                        and info.get("DTXcodeBuild") == "27A266a"
                        and data.decode().strip() == info["DTSDKBuild"],
                        "Actual SDK must match the original compiled App Info.plist")
            observed.append({"role": "producer-sdk-identity", "origin": reference(current["app"] / "Info.plist"),
                             "DTSDKBuild": info["DTSDKBuild"], "DTSDKName": info["DTSDKName"],
                             "DTXcodeBuild": info["DTXcodeBuild"]})
        observed.append({"role": role, "originalLog": reference(log), "command": command})
    log, _ = commands.run(["xcrun", "simctl", "list", "--json"], "hosted-current-runtime-inventory", 120)
    inventory = originals.shared.decode(originals.shared.raw(log))
    runtime_rows = [row for row in inventory["runtimes"] if row.get("identifier") == expected_runtime["identifier"]
                    and row.get("version") == expected_runtime["version"]
                    and (expected_runtime["build"] is None or row.get("buildversion") == expected_runtime["build"])
                    and re.fullmatch(r"[0-9]+[A-Za-z][0-9A-Za-z]+", row.get("buildversion", ""))
                    and row.get("isAvailable") is True]
    require(expected_runtime["buildBinding"] == "ACTUAL_PRECREATION_ORIGINAL_INVENTORY"
            and len(runtime_rows) == 1 and expected_runtime["version"] == "27.0",
            "Exact actually installed available iOS27 runtime required")
    selector = originals.selected("hosted_editor_pair_selector", "basis/preflight.original.py", ("select_pairs",))
    limited = {**inventory, "runtimes": runtime_rows}
    runtime, choices = selector.select_pairs(limited)
    supported = {row["identifier"] if isinstance(row, dict) else row
                 for row in runtime.get("supportedDeviceTypes", [])}
    require(supported and all(row["identifier"] in supported for row in choices.values()),
            "Actual runtime must explicitly support both selected ordinary families")
    existing = {row["udid"] for rows in inventory["devices"].values() for row in rows}
    return runtime, choices, existing, {"observations": observed, "inventory": reference(log),
                                      "runtime": runtime, "devices": choices}
