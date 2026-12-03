"""Original bounded owners and simulator methods in a new explicit component route."""
from __future__ import annotations
import copy, hashlib, json, os, plistlib, re, shutil, time
from pathlib import Path
from types import SimpleNamespace
from context import require, physical, stable, write, MIB, GIB, FLOOR, RESERVE, PROTECTED, DEVELOPER, APPLICATION_TOOLCHAIN, mac_memory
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
        return self.binder.bind_descriptor(item, app, target, "original-component-method",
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
        require(self.direct < self.policy["maximumCommandsPerJob"] == 256, "Explicit hosted per-job command ceiling")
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
        self.environment["DEVELOPER_DIR"] = DEVELOPER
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
        if argv in (["xcodebuild", "-version"], ["swift", "--version"], ["xcodebuild", "-help"]):
            return
        if argv in (["xcrun", "swiftc", "--version"],
                     ["xcrun", "--find", "xcodebuild"], ["xcrun", "--find", "swift"], ["xcrun", "--find", "swiftc"],
                     ["xcrun", "--sdk", "iphonesimulator", "--show-sdk-path"],
                     ["xcrun", "--sdk", "iphonesimulator", "--show-sdk-version"],
                     ["xcrun", "--sdk", "iphonesimulator", "--show-sdk-build-version"]):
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
            require(wanted == self.selection["invocationSelectors"],
                    "Only this exact original component lane may enumerate or execute")
            return
        if argv[:2] == ["xcrun", "xcresulttool"]:
            require((argv[2:4] == ["get", "test-results"] or argv[2:4] == ["export", "attachments"])
                    and "--path" in argv, "Only original result/attachment reads")
            path = physical(Path(argv[argv.index("--path") + 1]), True)
            require(path.is_relative_to(self.cwd / "evidence/lanes") and path.name == "original.xcresult",
                    "Only this owned original result bundle")
            return
        require(argv[:2] == ["xcrun", "simctl"] and len(argv) >= 3, "No compiler, resolver or arbitrary command permitted")
        if argv[2] == "list":
            require(argv in (["xcrun", "simctl", "list", "--json"],
                             ["xcrun", "simctl", "list", "devices", "--json"]), "Finite simulator inventory only")
            return
        require(self.selection is not None, "Simulator mutations require an exact admitted cell")
        if argv[2] == "create":
            require(len(argv) == 6 and not any(v.get("ownedName") == self.selection["ownedName"] for v in self.created.values()) and argv[3] == self.selection["ownedName"]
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
                ["defaults", "write", "-g", "AppleLanguages", "-array", "en"],
                ["defaults", "write", "-g", "AppleLocale", "-string", "en_US"],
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
        label = self.selection["lane"] + "-created-before-first-boot"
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
        self.created[udid].update(qualified=True, path=str(directory), ownedName=argv[3],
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
    producer = current["applicationState"]["toolchain"]["observation"]
    require(current["applicationState"]["toolchain"]["reference"] == receipt["currentToolchain"]
            and producer["developerDir"] == APPLICATION_TOOLCHAIN["developerDir"] == DEVELOPER,
            "Whole admitted Application compiler identity required before current observation")
    observed, output = [], {}
    probes = [
        (["xcodebuild", "-version"], "xcode"), (["swift", "--version"], "swift"),
        (["xcrun", "--sdk", "iphonesimulator", "--show-sdk-build-version"], "simulator-sdk-build"),
        (["xcrun", "swiftc", "--version"], "swiftc"),
        *[(["xcrun", "--find", name], "tool-" + name) for name in ("xcodebuild", "swift", "swiftc")],
        (["xcrun", "--sdk", "iphonesimulator", "--show-sdk-path"], "sdk-path"),
        (["xcrun", "--sdk", "iphonesimulator", "--show-sdk-version"], "sdk-version"),
    ]
    for argv, role in probes:
        log, command = commands.run(argv, "hosted-current-" + role, 60)
        output["sdk" if role == "simulator-sdk-build" else role] = Path(log).read_bytes().decode("utf-8")
        observed.append({"role": role, "originalLog": reference(log), "command": command})
    require(output["xcode"].strip() == receipt["toolchain"]["xcode"] == producer["xcode"] == APPLICATION_TOOLCHAIN["xcodeVersion"]
            and output["swift"] == output["swiftc"] == receipt["toolchain"]["swift"]
                == producer["swift"] == producer["swiftc"] == APPLICATION_TOOLCHAIN["swiftVersion"],
            "Actual current Xcode27.2/Swift6.4.2 must equal the separately compiled Application")
    selected = Path(DEVELOPER)
    physical = selected.resolve(strict=True)
    require(str(physical) == producer["physicalDeveloperDir"]
            and os.environ.get("DEVELOPER_DIR") == DEVELOPER
            and commands.environment.get("DEVELOPER_DIR") == DEVELOPER,
            "Parent, child and actual physical Xcode must agree with the admitted Application")
    suffixes = {"xcodebuild": "usr/bin/xcodebuild",
                "swift": "Toolchains/XcodeDefault.xctoolchain/usr/bin/swift",
                "swiftc": "Toolchains/XcodeDefault.xctoolchain/usr/bin/swiftc"}
    tools = {}
    fields = ("st_dev", "st_ino", "st_size", "st_mode", "st_uid", "st_gid", "st_nlink", "st_mtime_ns", "st_ctime_ns")
    for name, suffix in suffixes.items():
        text = output["tool-" + name].strip()
        require(text and "\n" not in text and len(text) <= 4096, "One literal current selected tool path required")
        actual, expected = Path(text), selected / suffix
        resolved = actual.resolve(strict=True)
        require(actual.is_absolute() and resolved == expected.resolve(strict=True)
                and str(resolved) == producer["tools"][name]["physicalPath"]
                and resolved.is_relative_to(physical) and resolved.is_file() and os.access(resolved, os.X_OK),
                "Current tool is not the same selected physical Xcode as the App: " + name)
        metadata = resolved.stat()
        tools[name] = {"xcrunPath": text, "selectedPath": str(expected), "physicalPath": str(resolved),
                       "metadata": {key: str(getattr(metadata, key)) for key in fields}}
    sdk = producer["sdk"]
    path_text, version, build = output["sdk-path"].strip(), output["sdk-version"].strip(), output["sdk"].strip()
    require(path_text and "\n" not in path_text and len(path_text) <= 4096
            and version == sdk["version"] and build == sdk["buildVersion"]
            and re.fullmatch(r"27(?:\.[0-9]+){1,2}", version),
            "Current actual SDK version/build differs from the App compiler")
    sdk_path = Path(path_text)
    sdk_physical = sdk_path.resolve(strict=True)
    sdk_parent = (selected / "Platforms/iPhoneSimulator.platform/Developer/SDKs").resolve(strict=True)
    require(sdk_path.is_absolute() and sdk_physical.is_dir() and sdk_physical.parent == sdk_parent
            and sdk_parent.is_relative_to(physical) and str(sdk_physical) == sdk["physicalPath"]
            and sdk_physical.name in ("iPhoneSimulator.sdk", "iPhoneSimulator" + version + ".sdk"),
            "Current actual SDK physical path differs from the App compiler")
    for row in tools.values():
        actual = Path(row["xcrunPath"]).resolve(strict=True)
        require(str(actual) == row["physicalPath"] and all(str(getattr(actual.stat(), key)) == value
                for key, value in row["metadata"].items()), "A current selected tool changed during observation")
    require(selected.resolve(strict=True) == physical and sdk_path.resolve(strict=True) == sdk_physical,
            "Current selected developer/SDK changed during observation")
    selected_proof = {"schema": "pinkha-current-product-toolchain-identity-v1",
        "applicationOriginal": current["applicationState"]["toolchain"]["reference"],
        "developerDir": DEVELOPER, "physicalDeveloperDir": str(physical),
        "parentDeveloperDir": os.environ["DEVELOPER_DIR"], "childDeveloperDir": commands.environment["DEVELOPER_DIR"],
        "tools": tools, "sdk": {"selector": "iphonesimulator", "path": path_text,
            "physicalPath": str(sdk_physical), "version": version, "buildVersion": build},
        "xcodeAliasesCreated": False, "historicalTypecheckRecredited": False}
    info = plistlib.loads((current["app"] / "Info.plist").read_bytes())
    require(info.get("DTXcodeBuild") == "27B52" and info.get("DTSDKName") == "iphonesimulator" + version
            and info.get("DTSDKBuild") == build, "Actual SDK must match the original compiled App Info.plist")
    observed.append({"role": "producer-sdk-identity", "origin": reference(current["app"] / "Info.plist"),
                     **{key: info[key] for key in ("DTSDKBuild", "DTSDKName", "DTXcodeBuild")}})
    observed.append({"role": "selected-physical-toolchain", **selected_proof})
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
    return inventory, observed

