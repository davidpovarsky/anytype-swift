"""Capture and admit CURRENT original products for the existing properties-set lane.

This is an evidence collector/consumer, never a build, SDK or fixture producer.
The existing producer runs its original two build-for-testing commands. Capture
their real inputs/results, then seal only after their actual Sentinel jobs close.
An admitted product is NOT a native, UI, managed-runtime or release acceptance.
"""
from __future__ import annotations

import argparse
from dataclasses import dataclass, field
from datetime import datetime, timezone
import hashlib
import importlib.util
import json
import os
from pathlib import Path
import plistlib
import re
import shlex
import shutil
import subprocess
from types import SimpleNamespace

import local_properties_origin as origin

CONFIGURATION = "Release-Anytype"
PROFILE = "current-original-properties-products-v1"
INPUT_SCHEMA = "pinkha-current-properties-product-inputs-v1"
BUILD_SCHEMA = "pinkha-current-properties-product-build-v1"
COMMAND_SCHEMA = "pinkha-current-properties-build-command-v1"
SEAL_SCHEMA = "pinkha-current-properties-products-v1"
MARKER = "PINKHA_CURRENT_PROPERTIES_BUILD_V1 "
BUILD_SETTINGS = frozenset({"SWIFT_ACTIVE_COMPILATION_CONDITIONS", "ENABLE_TESTABILITY", "ONLY_ACTIVE_ARCH",
    "SWIFT_OPTIMIZATION_LEVEL", "CODE_SIGN_IDENTITY", "CODE_SIGNING_ALLOWED", "CODE_SIGNING_REQUIRED",
    "PROVISIONING_PROFILE_SPECIFIER", "ARCHS", "COMPILER_INDEX_STORE_ENABLE"})
CURRENT_DEFINES = frozenset({"PINKHA_DUAL_ENGINE_RUNTIME", "PINKHA_NATIVE_DERIVED", "PINKHA_NATIVE_T5_LOOKUP_V1",
    "PINKHA_NATIVE_T2_AUTHORIZED_READ_V1", "PINKHA_NATIVE_SEMANTIC_ANCHOR_PAGE154_V1"})
PROFILE_PATH = "Tools/ManagedDocuments/ProductNative/managed-complete-rich-profile.json"
LOCK_PATH = "Anytype.xcodeproj/project.xcworkspace/xcshareddata/swiftpm/Package.resolved"
SDK_ROOT = "Dependencies/Hanlin"
SDK_INTERPRETER = "/opt/homebrew/bin/python3.12"
UI_PROJECT = "PinkhaStage1Acceptance/PinkhaPrebuiltUI.xcodeproj"
NATIVE_SOURCE = "AnyTypeTests/Pinkha/TorahNativeDerivedProductIntegrationTests.swift"
APP_SOURCE = "Anytype/Sources/Pinkha/Diagnostics/PinkhaTypePreservationLaunchProof.swift"
UI_SOURCE = "PinkhaStage1Acceptance/Tests/PinkhaStage1AcceptanceUITests.swift"
NATIVE_CUSTODY = "docs/validation/20261203-final02-c14-current-inputs/mac1-native-custody.json"
PREPARATION = "TorahNativeDerivedProductIntegrationTests/originalProductPipeline"
POSTFLIGHT = "TorahStage2TypePreservationTests/verifyExistingTypeRoundtrip"
UI_METHODS = (
    "PinkhaNativeDerivedAcceptanceUITests/testRemainingNativeSourceFilterEditing",
    "PinkhaNativeDerivedAcceptanceUITests/testRemainingUniversalTypePickersAndMixedSet",
)

require = origin.require
decode = origin.decode
canonical = origin.canonical


def timestamp(value):
    require(isinstance(value, str), "Missing actual producer timestamp")
    result = datetime.fromisoformat(value)
    require(result.tzinfo is not None, "Producer timestamp lost its timezone")
    return result


def now():
    return datetime.now(timezone.utc).isoformat()


def physical(path, *, directory=False):
    path = Path(path).absolute()
    require(not path.is_symlink() and path.resolve(strict=True) == path,
            "Missing or redirected original product input")
    require(path.is_dir() if directory else path.is_file(), "Wrong original input kind")
    return path


def reference(path):
    path = physical(path)
    before = path.stat()
    value = hashlib.sha256()
    with path.open("rb") as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b""):
            value.update(block)
    after = path.stat()
    require((before.st_dev, before.st_ino, before.st_size, before.st_mtime_ns)
            == (after.st_dev, after.st_ino, after.st_size, after.st_mtime_ns),
            "Original file changed during capture")
    return dict(path=str(path), bytes=after.st_size, sha256=value.hexdigest())


def original(ref, *, maximum=64 * 1024 * 1024):
    require(isinstance(ref, dict) and set(ref) == {"path", "bytes", "sha256"}
            and type(ref["bytes"]) is int and 0 < ref["bytes"] <= maximum
            and re.fullmatch(r"[0-9a-f]{64}", ref["sha256"] or ""),
            "Malformed original artifact reference")
    raw = origin.read(Path(ref["path"]), maximum)
    require(len(raw) == ref["bytes"] and origin.digest(raw) == ref["sha256"],
            "Original evidence bytes changed")
    return raw


def exclusive(path, value):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    raw = json.dumps(value, indent=2, sort_keys=True).encode() + b"\n"
    with path.open("xb") as stream:
        stream.write(raw)
    return reference(path)


def retained(source, directory, name):
    source = physical(source)
    before = reference(source)
    destination = directory / name
    destination.parent.mkdir(parents=True, exist_ok=True)
    with source.open("rb") as incoming, destination.open("xb") as outgoing:
        shutil.copyfileobj(incoming, outgoing)
    result = reference(destination)
    require(reference(source) == before and result["sha256"] == before["sha256"]
            and result["bytes"] == before["bytes"], "Original capture changed while retaining it")
    return dict(original=before, retained=result)


def retained_bytes(pair, *, maximum=64 * 1024 * 1024):
    require(isinstance(pair, dict) and set(pair) == {"original", "retained"},
            "Original evidence custody pair is missing")
    raw = original(pair["retained"], maximum=maximum)
    require(pair["original"]["bytes"] == len(raw)
            and pair["original"]["sha256"] == origin.digest(raw),
            "Retained bytes no longer match their original compiler evidence")
    return raw


def inventory(root):
    # The existing original bundle reader includes all files/resources/internal
    # symlinks and rejects missing/external dependencies. Add directory modes.
    from wave15_batch import bundle_manifest
    root = physical(root, directory=True)
    value = bundle_manifest(root)
    value["rootMode"] = root.stat().st_mode & 0o7777
    value["directories"] = {p.relative_to(root).as_posix(): p.stat().st_mode & 0o7777
                            for p in sorted(root.rglob("*")) if p.is_dir() and not p.is_symlink()}
    return value


def git(app, *args):
    return subprocess.check_output(["git", "-C", str(app), *args], text=True, timeout=60).strip()


def pin_revision(raw, identity):
    value = decode(raw)
    rows = [row for row in value.get("pins", []) if row.get("identity", "").casefold() == identity.casefold()]
    require(len(rows) == 1 and re.fullmatch(r"[0-9a-f]{40}", rows[0].get("state", {}).get("revision", "")),
            "Missing, duplicate or invalid effective package revision")
    return rows[0]["state"]["revision"]


def target_membership(value, app, project, tracked, target_name):
    """Read original explicit/synchronized PBX membership using canonical Git case.

    The native target's synchronized root has historical membership exceptions
    and explicit module tests. A folder census or fixed 64/10 count loses those.
    """
    objects = value["objects"]
    targets = [(key, item) for key, item in objects.items()
               if item.get("isa") == "PBXNativeTarget" and item.get("name") == target_name]
    require(len(targets) == 1, "One original named PBX target required")
    target_id, target = targets[0]
    by_case = {}
    for name in tracked:
        require(name.casefold() not in by_case, "Ambiguous case aliases in original Git source")
        by_case[name.casefold()] = name
    paths = {}
    def walk(key, parent):
        item = objects[key]
        tree = item.get("sourceTree", "<group>")
        require(tree in ("<group>", "SOURCE_ROOT", "<absolute>", "BUILT_PRODUCTS_DIR", "SDKROOT"),
                "Unreviewed original PBX source tree")
        if tree in ("BUILT_PRODUCTS_DIR", "SDKROOT"):
            return
        base = project.parent if tree == "SOURCE_ROOT" else parent
        path = Path(os.path.normpath(str(base / item.get("path", ""))))
        paths[key] = path
        for child in item.get("children", []):
            walk(child, path)
    root = objects[value["rootObject"]]
    walk(root["mainGroup"], project.parent)
    selected = set()
    def canonical_name(path):
        require(path.is_relative_to(app), "Original target source escaped its repository")
        name = path.relative_to(app).as_posix()
        require(name.casefold() in by_case, "Original target source is untracked or missing")
        return by_case[name.casefold()]
    for key in target.get("fileSystemSynchronizedGroups", []):
        group = objects[key]
        require(group.get("isa") == "PBXFileSystemSynchronizedRootGroup" and key in paths,
                "Original synchronized source root is missing")
        prefix = paths[key].relative_to(app).as_posix().rstrip("/") + "/"
        excluded = set()
        for exception_id in group.get("exceptions", []):
            exception = objects[exception_id]
            require(exception.get("isa") == "PBXFileSystemSynchronizedBuildFileExceptionSet",
                    "Unreviewed synchronized membership exception")
            if exception.get("target") == target_id:
                excluded.update(str(name).rstrip("/").casefold() for name in exception.get("membershipExceptions", []))
        for name in tracked:
            if name.casefold().startswith(prefix.casefold()) and name.endswith(".swift"):
                relative = name[len(prefix):].casefold()
                if not any(relative == exc or relative.startswith(exc + "/") for exc in excluded):
                    selected.add(name)
    for phase_id in target["buildPhases"]:
        phase = objects[phase_id]
        if phase.get("isa") != "PBXSourcesBuildPhase":
            continue
        for build_id in phase.get("files", []):
            build = objects[build_id]
            require(not build.get("platformFilter") and not build.get("platformFilters"),
                    "Platform-filtered source membership requires explicit original admission")
            require(build.get("fileRef") in paths, "Original explicit source reference is missing")
            name = canonical_name(paths[build["fileRef"]])
            if name.endswith(".swift"):
                require(name not in selected, "Original target source was added twice")
                selected.add(name)
    for configuration_id in objects[target["buildConfigurationList"]]["buildConfigurations"]:
        settings = objects[configuration_id].get("buildSettings", {})
        require(not any(key.startswith(("EXCLUDED_SOURCE_FILE_NAMES", "INCLUDED_SOURCE_FILE_NAMES")) for key in settings),
                "Conditional source exclusion requires explicit original admission")
    require(selected, "Original target has no Swift source")
    return sorted(selected)


def source_memberships(app):
    tracked = git(app, "ls-files", "-z").rstrip("\0").split("\0")
    result = {}
    rows = (("Anytype", "Anytype.xcodeproj"), ("AnytypeTests", "Anytype.xcodeproj"),
            ("PinkhaStage1AcceptanceUITests", "PinkhaStage1Acceptance/PinkhaStage1Acceptance.xcodeproj"))
    for name, path in rows:
        project = app / path
        raw = subprocess.check_output(["plutil", "-convert", "json", "-o", "-", str(project / "project.pbxproj")], timeout=30)
        result[name] = target_membership(decode(raw), app, project, tracked, name)
    generated = app / UI_PROJECT
    raw = subprocess.check_output(["plutil", "-convert", "json", "-o", "-", str(generated / "project.pbxproj")], timeout=30)
    require(target_membership(decode(raw), app, generated, tracked, "PinkhaStage1AcceptanceUITests")
            == result["PinkhaStage1AcceptanceUITests"], "Original generated UI project lost or changed target sources")
    return result


def observed_environment():
    """Record only compiler/manifest inputs, never unrelated credentials."""
    keys = set(origin.GITHUB_KEYS) | BUILD_SETTINGS | {"DEVELOPER_DIR", "SDKROOT", "XCODE_XCCONFIG_FILE",
        "SWIFT_EXEC", "CC", "CXX", "LD", "SWIFT_DRIVER_SWIFT_FRONTEND_EXEC", "TORAH_INSPECTOR_KIT_ROOT",
        "OTHER_SWIFT_FLAGS"}
    keys.update(key for key in os.environ if key.startswith("PINKHA_"))
    require(not any(key.endswith(("_TOKEN", "_PASSWORD", "_SECRET", "_KEY")) for key in keys if key in os.environ),
            "Do not retain secret-bearing build inputs")
    return {key: os.environ[key] for key in sorted(keys) if key in os.environ}


def sdk_inventory(app):
    # Reuse the original installation reader and its reviewed .git/.hanlin-sdk/
    # genuine-cache exclusions. Never hash mutable Git internals as product code.
    path = app / "Tools/Hanlin/application_source.py"
    spec = importlib.util.spec_from_file_location("_current_properties_original_application_source", path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    contract, contract_raw = module.read_contract(app / "Tools/Hanlin/application-source.json")
    sdk = app / SDK_ROOT
    module.verify_repository(sdk, contract)
    observed = module.installed_inventory(sdk)
    record = decode(origin.read(sdk / module.MARKER, 64 * 1024 * 1024))
    require(record.get("contractSHA256") == origin.digest(contract_raw)
            and record.get("revision") == contract["revision"] and record.get("inventory") == observed,
            "Actual installed SDK no longer matches its original complete physical inventory")
    return observed


def validate_sdk_argv(argv, app):
    """Mirror only the original prepare_sdk argument grammar in check mode.

    The original check ignores --source and --application-cache; retain their
    literal optional values, but never allow another application contract.
    """
    require(isinstance(argv, list) and len(argv) >= 5 and all(isinstance(value, str) for value in argv)
            and argv[0] == SDK_INTERPRETER and Path(argv[1]) == app / "Tools/Hanlin/prepare_sdk.py",
            "Actual original SDK interpreter/script required")
    options = {}
    index = 2
    while index < len(argv):
        key = argv[index]
        require(key not in options and key in ("--check", "--mode", "--source", "--application-contract", "--application-cache"),
                "Duplicate, unknown or redirected original SDK check option")
        if key == "--check":
            options[key] = True
            index += 1
        else:
            require(index + 1 < len(argv) and not argv[index + 1].startswith("--"), "Missing original SDK option value")
            options[key] = argv[index + 1]
            index += 2
    require(options.get("--check") is True and options.get("--mode") == "application-v1",
            "Only original application-v1 check mode is admitted")
    contract = Path(options.get("--application-contract", str(app / "Tools/Hanlin/application-source.json")))
    contract = Path(os.path.normpath(str(contract if contract.is_absolute() else app / contract)))
    require(contract == app / "Tools/Hanlin/application-source.json", "Original SDK check selected another contract")
    for key in ("--source", "--application-cache"):
        require(key not in options or Path(options[key]).is_absolute(), "Retain explicit absolute original optional SDK paths")
    return options


def start_sdk_check(app, output):
    """Call immediately before the producer's unchanged prepare_sdk.py --check.

    This reads files only. The caller still owns the original command/Popen.
    """
    app = physical(app, directory=True)
    origin.no_github(os.environ)
    return dict(startedAt=now(), source=origin.source_identity(app),
                physicalSDKBefore=exclusive(output, sdk_inventory(app)))


def record_sdk_check(app, started, completed, log, output):
    """Retain the real original check result without executing or replacing it."""
    require(isinstance(completed, subprocess.CompletedProcess) and isinstance(completed.args, list)
            and type(completed.returncode) is int, "Actual completed original command object required")
    app = physical(app, directory=True)
    validate_sdk_argv(completed.args, app)
    require(started["source"] == origin.source_identity(app), "Source changed during the original SDK check")
    before = decode(original(started["physicalSDKBefore"]))
    after = sdk_inventory(app)
    require(before == after, "Physical SDK changed during the original SDK check")
    sdk = app / SDK_ROOT
    value = dict(schema="pinkha-current-properties-sdk-check-command-v1", argv=completed.args, cwd=str(app),
        started_at=started["startedAt"], finished_at=now(), returncode=completed.returncode,
        log=reference(log), environment=observed_environment(),
        interpreter=reference(Path(SDK_INTERPRETER).resolve(strict=True)),
        sourceSHA=started["source"]["sourceSHA"], descriptorSHA256=reference(app / "Tools/Hanlin/application-source.json")["sha256"],
        applicationRecordSHA256=reference(sdk / ".hanlin-sdk/pinkha-application-source.json")["sha256"],
        nativeRecordSHA256=reference(sdk / ".hanlin-sdk/native-artifacts-installed.json")["sha256"],
        physicalSDKBefore=started["physicalSDKBefore"],
        physicalSDKAfterSHA256=origin.digest(original(started["physicalSDKBefore"])))
    return exclusive(output, value)


def record_build_command(app, role, started_at, completed, log, producer_script, output):
    """Call after the EXISTING producer command closes; no command is launched here.

    A failed command is retained too. It cannot pass capture-build or sealing.
    The actual Sentinel terminal later binds this exact script, log and interval.
    """
    require(isinstance(completed, subprocess.CompletedProcess) and isinstance(completed.args, list)
            and type(completed.returncode) is int and role in ("native", "ui"),
            "Actual original build result and role required")
    return exclusive(output, dict(schema=COMMAND_SCHEMA, role=role, argv=completed.args,
        cwd=str(physical(app, directory=True)), started_at=started_at, finished_at=now(),
        returncode=completed.returncode, log=reference(log), environment=observed_environment(),
        producerScript=reference(producer_script)))


def native_profile(app):
    path = app / PROFILE_PATH
    profile = decode(origin.read(path))
    require(profile.get("schema") == "pinkha-managed-complete-rich-native-source-profile-v1"
            and profile.get("selector") == "verified-unified-managed-complete-rich-v1"
            and profile.get("vendor") == "Dependencies/ManagedCompleteMiddleware/Lib.xcframework"
            and profile.get("runtimeQualified") is False and profile.get("keyboardActivated") is False
            and profile.get("sourceCandidateOnly") is True
            and profile.get("appleRuntimeAcceptance") == "NOT_RUN",
            "The unchanged original source profile and its open gates are required")
    for key, size in (("aggregateGitCommit", 40), ("resultManifestSHA256", 64)):
        require(re.fullmatch(r"[0-9a-f]{" + str(size) + "}", profile.get(key, "")),
                "Original native source identity is malformed")
    marker = ("any " + profile["anyVersionPrefix"] + profile["resultManifestSHA256"]
              + " (commit " + profile["aggregateGitCommit"] + ", built " + profile["runtimeBuildDate"] + ")")
    return profile, marker


def validate_environment(environment, developer, selector):
    require(isinstance(environment, dict) and all(isinstance(k, str) and isinstance(v, str)
            for k, v in environment.items()), "Actual producer environment is missing")
    require(environment.get("DEVELOPER_DIR") == developer
            and environment.get("PINKHA_ANY_NATIVE_ARTIFACT") == selector,
            "Actual compiler or manifest artifact selector differs")
    require(not any(k in environment for k in origin.GITHUB_KEYS)
            and "TORAH_INSPECTOR_KIT_ROOT" not in environment,
            "Current local producer cannot mix CI origin or replace the original Kit")
    require(not any(("FIXTURE" in k or k.startswith("PINKHA_MANAGED_")) and v not in ("", "0")
                    for k, v in environment.items()),
            "Current product capture cannot activate fixtures or managed qualification flags")
    require(not any(k in environment for k in ("XCODE_XCCONFIG_FILE", "SWIFT_EXEC", "CC", "CXX", "LD",
            "OTHER_SWIFT_FLAGS", "SWIFT_ACTIVE_COMPILATION_CONDITIONS", "SWIFT_DRIVER_SWIFT_FRONTEND_EXEC")),
            "Inherited environment must not override the actual compiler or Swift conditions")


def validate_argv(argv, role, app, derived):
    require(role in ("native", "ui") and isinstance(argv, list)
            and argv and all(isinstance(v, str) and v for v in argv)
            and Path(argv[0]).name == "xcodebuild" and argv.count("build-for-testing") == 1
            and not any(v in argv for v in ("test", "test-without-building", "archive", "-skip-testing", "-xcconfig"))
            and not any(v.startswith(("-skip-testing:", "-xcconfig=")) for v in argv),
            "Actual original build-for-testing command required")
    def option(name):
        require(argv.count(name) == 1 and argv.index(name) + 1 < len(argv), "Missing/duplicate build option " + name)
        return argv[argv.index(name) + 1]
    expected_project = app / ("Anytype.xcodeproj" if role == "native" else UI_PROJECT)
    project = Path(option("-project"))
    require((project if project.is_absolute() else app / project) == expected_project
            and option("-scheme") == ("Anytype" if role == "native" else "PinkhaPrebuiltUI")
            and option("-configuration") == CONFIGURATION
            and Path(option("-derivedDataPath")) == derived
            and option("-parallel-testing-enabled") == "NO", "Original project/scheme/configuration/destination differs")
    destination = option("-destination")
    require(destination == "generic/platform=iOS Simulator" or re.fullmatch(
        r"platform=iOS Simulator,id=[0-9A-Fa-f-]{36}", destination), "Actual Simulator build required")
    require("-disableAutomaticPackageResolution" in argv and "-onlyUsePackageVersionsFromResolvedFile" in argv,
            "Original effective lock must be enforced during both builds")
    require("ARCHS=arm64" in argv or ("-arch" in argv and option("-arch") == "arm64"),
            "The actual product compiler must target arm64")
    flags = [v for v in argv if "=" in v and not v.startswith("-") and v != destination]
    keys = [flag.split("=", 1)[0] for flag in flags]
    require(len(keys) == len(set(keys)) and set(keys) <= BUILD_SETTINGS,
            "Duplicate or unsupported build-setting channel can change original compilation")
    swift = [v for v in flags if v.startswith("SWIFT_ACTIVE_COMPILATION_CONDITIONS=")]
    require(len(swift) == 1, "One explicit actual Swift flag assignment required")
    tokens = shlex.split(swift[0].split("=", 1)[1])
    require(tokens.count("$(inherited)") == 1 and len(tokens) == len(CURRENT_DEFINES) + 1
            and set(tokens) - {"$(inherited)"} == CURRENT_DEFINES,
            "Actual current product conditions differ or introduce unqualified activation")
    for flag in ("ENABLE_TESTABILITY=YES", "ONLY_ACTIVE_ARCH=YES", "SWIFT_OPTIMIZATION_LEVEL=-Onone", "CODE_SIGN_IDENTITY=-",
                 "CODE_SIGNING_ALLOWED=YES", "CODE_SIGNING_REQUIRED=YES", "PROVISIONING_PROFILE_SPECIFIER="):
        require(flags.count(flag) == 1, "Actual original simulator build flag missing/duplicate: " + flag)
    selections = [v.removeprefix("-only-testing:") for v in argv if v.startswith("-only-testing:")]
    required = (["AnytypeTests/" + name.split("/")[0] for name in (PREPARATION, POSTFLIGHT)]
                if role == "native" else ["PinkhaStage1AcceptanceUITests/" + name for name in UI_METHODS])
    require(len(selections) == len(set(selections)) and set(required) <= set(selections),
            "Original preparation/postflight or both original UI methods were not built")
    return flags


def validate_build_command(command, role, inputs, derived, log_raw):
    required = {"schema", "role", "argv", "cwd", "started_at", "finished_at", "returncode",
                "log", "environment", "producerScript"}
    require(isinstance(command, dict) and set(command) == required and command["schema"] == COMMAND_SCHEMA
            and command["role"] == role and type(command["returncode"]) is int and command["returncode"] == 0,
            "Actual complete successful current build command required; minimal/failed receipts cannot qualify")
    app = Path(inputs["source"]["appPath"])
    require(command["cwd"] == str(app) and command["producerScript"] == inputs["producerScript"]["original"],
            "Build ran outside the admitted source or under a different producer script")
    require(timestamp(inputs["capturedAt"]) <= timestamp(command["started_at"])
            <= timestamp(command["finished_at"]), "Build did not follow its actual input capture")
    require(command["log"]["sha256"] == origin.digest(log_raw) and command["log"]["bytes"] == len(log_raw)
            and b"** TEST BUILD SUCCEEDED **" in log_raw and b"** TEST BUILD FAILED **" not in log_raw,
            "Original build log does not establish successful build-for-testing")
    validate_environment(command["environment"], inputs["toolchain"]["developerDirectory"], inputs["native"]["selector"])
    flags = validate_argv(command["argv"], role, app, derived)
    require(not any(flag.startswith(("SWIFT_EXEC=", "CC=", "CXX=", "LD=", "SWIFT_DRIVER_SWIFT_FRONTEND_EXEC="))
                    for flag in flags), "Actual selected Apple compiler must not be replaced")
    if role == "native":
        argv = command["argv"]
        require(argv.count("-clonedSourcePackagesDirPath") <= 1, "Ambiguous original package cache")
        cache = (Path(argv[argv.index("-clonedSourcePackagesDirPath") + 1])
                 if "-clonedSourcePackagesDirPath" in argv else derived / "SourcePackages")
        kit = Path(inputs["kit"]["path"])
        require(kit.parent == cache / "checkouts" and kit.name.casefold() == "torahinspectorkit",
                "Actual compiled Kit must come from this build's original package cache")
    return flags


def parse_filelist(raw):
    rows = []
    for line in raw.decode("utf-8").splitlines():
        tokens = shlex.split(line)
        require(len(tokens) == 1 and Path(tokens[0]).is_absolute(), "Original SwiftFileList row is ambiguous")
        rows.append(tokens[0])
    require(rows and len({name.casefold() for name in rows}) == len(rows), "Empty or duplicate original compiler source")
    return rows


def compiler_invocation(raw_log, module, filelist):
    matches = []
    for number, line in enumerate(raw_log.decode("utf-8").splitlines(), 1):
        try:
            tokens = shlex.split(line)
        except ValueError:
            continue
        if (any(Path(token).name == "swiftc" for token in tokens)
                and "-module-name" in tokens and tokens[tokens.index("-module-name") + 1:][:1] == [module]
                and "@" + str(filelist) in tokens):
            matches.append(dict(lineNumber=number, lineSHA256=origin.digest(line.encode()), line=line))
    require(len(matches) == 1, "Exactly one original target swiftc/FileList witness required")
    return matches[0]


def compiler_toolchain(invocation, target, toolchain):
    tokens = shlex.split(invocation["line"])
    compilers = [Path(token) for token in tokens if Path(token).name == "swiftc"]
    require(len(compilers) == 1 and compilers[0].is_absolute()
            and compilers[0].is_relative_to(Path(toolchain["developerDirectory"]))
            and tokens.count("-target") == 1
            and re.fullmatch(r"arm64-apple-ios[0-9.]+-simulator", tokens[tokens.index("-target") + 1]),
            "Actual target compiler/toolchain/Simulator architecture differs")
    require(tokens.count("-sdk") == 1
            and Path(tokens[tokens.index("-sdk") + 1]).resolve(strict=True)
                == Path(toolchain["simulatorSDK"]).resolve(strict=True),
            "Actual compiler SDK differs from the observed Apple toolchain")
    defines = {tokens[i + 1] for i, value in enumerate(tokens[:-1]) if value == "-D"}
    defines.update(value[2:] for value in tokens if value.startswith("-D") and value != "-D")
    require(CURRENT_DEFINES <= defines and "DEBUG" not in defines
            and not any("FIXTURE" in value or value.startswith("PINKHA_MANAGED_") for value in defines)
            and (target != "Anytype" or "RELEASE_ANYTYPE" in defines),
            "Actual compiler did not receive the original Release/current native conditions")
    return dict(compilerPath=str(compilers[0]), sdkPath=tokens[tokens.index("-sdk") + 1],
                effectiveSwiftConditions=sorted(defines))


def app_toolchain(info, toolchain):
    build = [line.removeprefix("Build version ") for line in toolchain["xcode"].splitlines()
             if line.startswith("Build version ")]
    require(len(build) == 1 and info.get("DTXcodeBuild") == build[0]
            and info.get("DTSDKName") == "iphonesimulator" + toolchain["simulatorSDKVersion"],
            "Actual App SDK/compiler metadata differs from the producer toolchain")
    return {key: info[key] for key in ("DTXcodeBuild", "DTSDKName")}


def descriptor_binding(raw, products, target, app_bundle, test_bundle):
    """Bind original XCTest paths before copying; never rewrite a producer plist."""
    value = plistlib.loads(raw)
    targets = []
    def visit(item):
        if isinstance(item, dict):
            if item.get("BlueprintName") == target or item.get("TestBundlePath", "").endswith(target + ".xctest"):
                targets.append(item)
            for child in item.values():
                visit(child)
        elif isinstance(item, list):
            for child in item:
                visit(child)
    visit(value)
    require(len(targets) == 1, "One original descriptor target required")
    item = targets[0]
    require(item.get("UseDestinationArtifacts") is not True, "Destination artifacts are not admitted original products")
    require(isinstance(item.get("TestHostPath"), str) and item["TestHostPath"].startswith("__TESTROOT__/")
            and isinstance(item.get("TestBundlePath"), str)
            and item["TestBundlePath"].startswith(("__TESTROOT__/", "__TESTHOST__/")),
            "Original descriptor must retain its standard relocatable XCTest product paths")
    executable = plistlib.loads((app_bundle / "Info.plist").read_bytes()).get("CFBundleExecutable")
    require(isinstance(executable, str) and executable and "/" not in executable, "Original host executable is missing")
    def expand(text, *, host=None):
        require(isinstance(text, str) and text, "Missing original XCTest product path")
        result = text.replace("__TESTROOT__", str(products))
        if host is not None:
            result = result.replace("__TESTHOST__", str(host))
        require("__" not in result and Path(result).is_absolute(), "Unresolved original XCTest path")
        path = Path(os.path.normpath(result))
        require(path.is_relative_to(products), "Original descriptor points outside complete captured products")
        return path
    host = expand(item.get("TestHostPath"))
    require(host in (app_bundle, app_bundle / executable), "Original descriptor uses another test host")
    resolved_test = expand(item.get("TestBundlePath"), host=app_bundle)
    require(resolved_test == test_bundle, "Original descriptor uses another native/UI test bundle")
    dependencies = item.get("DependentProductPaths", [])
    require(isinstance(dependencies, list), "Malformed original dependent products")
    for path in dependencies:
        require(expand(path, host=app_bundle).exists(), "Original descriptor dependency is absent")
    if target == "PinkhaStage1AcceptanceUITests":
        require(not item.get("UITargetAppPath") and not item.get("UITargetAppBundleIdentifier"),
                "Original generated UI descriptor must remain unbound until the existing selector injects the App")
    else:
        require(item.get("TestHostBundleIdentifier", "io.anytype.app") == "io.anytype.app",
                "Original native descriptor host identity differs")
    return dict(target=target, testHostRelativePath=str(host.relative_to(products)),
                testBundleRelativePath=str(resolved_test.relative_to(products)),
                descriptorUnmodified=True, useDestinationArtifacts=False)


def marker_for(raw):
    value = decode(raw)
    return MARKER + canonical(dict(schema=BUILD_SCHEMA, role=value["role"],
        sourceSHA=value["sourceSHA"], inputsSHA256=value["inputs"]["sha256"],
        witnessSHA256=origin.digest(raw))).decode()


def authenticated_build(raw, terminal_raw, expected_job, host, *, expected_markers=None):
    value = decode(raw)
    require(value.get("schema") == BUILD_SCHEMA and value.get("status") == "PRODUCT_CAPTURED_TESTS_NOT_RUN"
            and value.get("testsExecuted") == 0, "Not an original completed product capture")
    job = origin.job_record(terminal_raw, expected_job, host)
    markers = [line for line in job["output"].splitlines() if line.startswith(MARKER)]
    expected = list(expected_markers) if expected_markers is not None else [marker_for(raw)]
    require(1 <= len(expected) <= 2 and len(set(expected)) == len(expected)
            and marker_for(raw) in expected and sorted(markers) == sorted(expected),
            "Missing/replayed/ambiguous original build marker")
    require(timestamp(job["started_at"]) <= timestamp(value["startedAt"])
            <= timestamp(value["commandStartedAt"]) <= timestamp(value["commandFinishedAt"])
            <= timestamp(value["captureStartedAt"]) <= timestamp(value["finishedAt"])
            <= timestamp(job["finished_at"]),
            "Current product capture/build did not occur in the actual observed Sentinel job")
    return job


def native_inputs(app, receipt_path):
    profile, marker = native_profile(app)
    custody = decode(origin.read(app / NATIVE_CUSTODY))
    identity = custody["nativeIdentity"]
    require(identity["commit"] == profile["aggregateGitCommit"]
            and identity["profile"] == profile["selector"]
            and identity["sourceManifestSHA256"] == profile["resultManifestSHA256"]
            and identity["anyRuntimeVersion"] == marker, "Original native custody/profile differ")
    anchors = [row for row in custody["originalArtifacts"] if row["path"].endswith("/evidence/receipt.json")]
    require(len(anchors) == 1, "One retained original native producer receipt required")
    ref = reference(receipt_path)
    require(ref["sha256"] == anchors[0]["sha256"] and ref["bytes"] == anchors[0]["bytes"],
            "Native receipt is not the original source-bound producer")
    receipt = decode(original(ref))
    require(receipt.get("status") == "EXACT_SOURCE_SINGLE_GO_RUNTIME_APPLE_SLICE_BUILT_NOT_APP_ACCEPTED"
            and receipt.get("nativeSourceCommit") == profile["aggregateGitCommit"]
            and receipt.get("profile") == profile["selector"]
            and receipt.get("sourceManifestSHA256") == profile["resultManifestSHA256"]
            and receipt.get("slice") == "simulator" and receipt.get("independentGoRuntimeCount") == 1
            and receipt.get("nativeLibraryBuildInvocations") == 1 and receipt.get("sourceUnchanged") is True
            and receipt.get("runtimeAcceptance") == "NOT_RUN" and receipt.get("productAcceptance") == "NOT_RUN",
            "Original native producer identity/scope differs")
    vendor = physical(app / profile["vendor"], directory=True)
    members = custody["placedCopy"]["members"]
    require(members and len({row["path"] for row in members}) == len(members), "Original framework inventory is ambiguous")
    actual = inventory(vendor)
    expected = {row["path"]: dict(bytes=row["bytes"], sha256=row["sha256"]) for row in members}
    require(actual["entries"] == expected, "Installed complete original native framework differs")
    binary = reference(vendor / "ios-arm64-simulator/Lib.framework/Lib")
    require(binary["sha256"] == receipt["binarySHA256"] and binary["bytes"] == receipt["binaryBytes"],
            "Installed native binary is not the retained original producer binary")
    return dict(selector=profile["selector"], marker=marker, sourceSHA=profile["aggregateGitCommit"],
                sourceManifestSHA256=profile["resultManifestSHA256"], profile=reference(app / PROFILE_PATH),
                custody=reference(app / NATIVE_CUSTODY), producer=ref, binary=binary,
                vendor=str(vendor), inventory=actual, runtimeAcceptance="NOT_RUN", productAcceptance="NOT_RUN")


def snapshot(app, kit, native_receipt):
    source = origin.source_identity(app)
    lock = reference(app / LOCK_PATH)
    kit_revision = pin_revision(original(lock), "torahinspectorkit")
    require(git(kit, "rev-parse", "HEAD") == kit_revision
            and not git(kit, "status", "--porcelain", "--untracked-files=all", "--ignored"),
            "Actual current Kit checkout differs from the original effective lock")
    # These are the original installed SDK records, not replacement manifests.
    sdk = app / SDK_ROOT
    sdk_records = {name: reference(sdk / name) for name in (
        ".hanlin-sdk/pinkha-application-source.json", ".hanlin-sdk/native-artifacts-installed.json")}
    return dict(source=source, toolchain=origin.toolchain_identity(), effectiveLock=lock,
                kit=dict(path=str(kit), revision=kit_revision, tree=git(kit, "rev-parse", "HEAD^{tree}")),
                sdk=dict(root=str(sdk), descriptor=reference(app / "Tools/Hanlin/application-source.json"),
                         originalRecords=sdk_records, inventory=sdk_inventory(app)),
                native=native_inputs(app, native_receipt),
                generatedUI=dict(path=str(app / UI_PROJECT), inventory=inventory(app / UI_PROJECT)),
                targetSources=source_memberships(app))


def validate_checked_sdk(check, raw_before, physical_inventory):
    require(check["physicalSDKBefore"]["sha256"] == origin.digest(raw_before)
            and check["physicalSDKAfterSHA256"] == origin.digest(raw_before)
            and decode(raw_before) == physical_inventory,
            "Physical SDK differs from the original successful check's before/after inventory")


def capture_inputs(args):
    origin.no_github(os.environ)
    app, kit = physical(args.app, directory=True), physical(args.kit, directory=True)
    require(re.fullmatch(r"host_[0-9a-f]{16}", args.host_id or ""), "Actual Sentinel host required")
    output = args.output.absolute()
    require(not output.exists(), "Refuse stale producer input capture")
    output.mkdir(parents=True)
    producer = retained(args.producer_script, output, "producer-script.py")
    native = retained(args.native_receipt, output, "original-native-producer.json")
    sdk_check = retained(args.sdk_check, output, "original-sdk-check-command.json")
    check = decode(original(sdk_check["retained"]))
    require(check.get("schema") == "pinkha-current-properties-sdk-check-command-v1"
            and type(check.get("returncode")) is int and check["returncode"] == 0
            and check.get("cwd") == str(app), "Actual successful original SDK application check required")
    argv = check.get("argv", [])
    validate_sdk_argv(argv, app)
    require(check.get("interpreter") == reference(Path(SDK_INTERPRETER).resolve(strict=True)),
            "Actual original SDK check interpreter bytes changed")
    check_log = retained(Path(check["log"]["path"]), output, "original-sdk-check.log")
    require(check_log["original"] == check["log"], "Original SDK check log differs")
    value = snapshot(app, kit, Path(native["retained"]["path"]))
    checked_inventory = retained(Path(check["physicalSDKBefore"]["path"]), output, "original-sdk-before.json")
    require(checked_inventory["original"] == check["physicalSDKBefore"], "Original SDK before-inventory reference differs")
    validate_checked_sdk(check, original(checked_inventory["retained"]), value["sdk"]["inventory"])
    validate_environment(check.get("environment"), value["toolchain"]["developerDirectory"], value["native"]["selector"])
    require(timestamp(check["started_at"]) <= timestamp(check["finished_at"]) <= timestamp(now())
            and check.get("sourceSHA") == value["source"]["sourceSHA"]
            and check.get("descriptorSHA256") == value["sdk"]["descriptor"]["sha256"]
            and check.get("applicationRecordSHA256") == value["sdk"]["originalRecords"][".hanlin-sdk/pinkha-application-source.json"]["sha256"]
            and check.get("nativeRecordSHA256") == value["sdk"]["originalRecords"][".hanlin-sdk/native-artifacts-installed.json"]["sha256"],
            "Successful SDK check is not bound to these actual current source/installed records")
    value.update(schema=INPUT_SCHEMA, hostID=args.host_id, capturedAt=now(), producerScript=producer,
                 sdkCheck=sdk_check, sdkCheckLog=check_log, sdkCheckedInventory=checked_inventory, nativeReceipt=native,
                 derived=str(args.derived.absolute()), testsExecuted=0)
    ref = exclusive(output / "inputs.json", value)
    print(json.dumps(ref, sort_keys=True))
    return ref


def verify_inputs(inputs):
    require(inputs.get("schema") == INPUT_SCHEMA and inputs.get("testsExecuted") == 0,
            "Not an actual current original product input capture")
    original(inputs["producerScript"]["retained"])
    original(inputs["sdkCheck"]["retained"])
    original(inputs["sdkCheckLog"]["retained"])
    require(decode(original(inputs["sdkCheckedInventory"]["retained"])) == inputs["sdk"]["inventory"],
            "Original checked physical SDK inventory changed")
    app = Path(inputs["source"]["appPath"])
    require(Path(__file__).resolve() == app / "Tools/PinkhaSimulatorGate/current_properties_products.py",
            "Capture/intake must execute its actual committed original controller")
    current = snapshot(app, Path(inputs["kit"]["path"]), Path(inputs["nativeReceipt"]["retained"]["path"]))
    require(current == {key: inputs[key] for key in current},
            "Original source, Kit, SDK, native binary, toolchain, lock or generated project changed")
    return app


def compiler_inputs(app, derived, role, log_raw, output, memberships, toolchain):
    targets = (("Anytype", APP_SOURCE), ("AnytypeTests", NATIVE_SOURCE)) if role == "native" else (
        ("PinkhaStage1AcceptanceUITests", UI_SOURCE),)
    records = {}
    for target, required_source in targets:
        candidates = list((derived / "Build/Intermediates.noindex").rglob(target + ".SwiftFileList"))
        matched = []
        for path in candidates:
            if "/Objects-normal/arm64/" not in str(path):
                continue
            raw = origin.read(physical(path), 8 * 1024 * 1024)
            rows = parse_filelist(raw)
            if sum(name.casefold() == str(app / required_source).casefold() for name in rows) == 1:
                matched.append((path, rows, compiler_invocation(log_raw, target, path)))
        require(len(matched) == 1, "One actual arm64 compiler list with the complete original carrier required: " + target)
        path, rows, invocation = matched[0]
        invocation["toolchainBinding"] = compiler_toolchain(invocation, target, toolchain)
        sources = {}
        canonical_sources = {name.casefold(): name for name in memberships[target]}
        consumed = set()
        for name in rows:
            source_path = physical(name)
            item = reference(source_path)
            if source_path.is_relative_to(app):
                relative_case = source_path.relative_to(app).as_posix().casefold()
                require(relative_case in canonical_sources, "Compiler consumed a foreign original-target source")
                relative = canonical_sources[relative_case]
                require(git(app, "hash-object", str(source_path)) == git(app, "rev-parse", "HEAD:" + relative),
                        "Actual compiler source is not the complete committed original")
                item["repositoryPath"] = relative
                consumed.add(relative)
            else:
                require(source_path.is_relative_to(derived / "Build/Intermediates.noindex"),
                        "Compiler input is neither original source nor this build's real generated source")
                item["generated"] = True
                item["retainedSource"] = retained(source_path, output,
                    "generated-sources/" + target + "-" + str(len(sources)) + ".swift")
            sources[name] = item
        require(consumed == set(memberships[target]), "Compiler did not consume the complete current original target membership")
        records[target] = dict(fileList=retained(path, output, target + ".SwiftFileList"),
                               invocation=invocation, sources=sources)
    return records


def verify_compiler_record(target, record, log_raw, app, derived, memberships, toolchain):
    require(set(record) == {"fileList", "invocation", "sources"}, "Incomplete retained target compiler witness")
    rows = parse_filelist(retained_bytes(record["fileList"], maximum=8 * 1024 * 1024))
    invocation = compiler_invocation(log_raw, target, Path(record["fileList"]["original"]["path"]))
    invocation["toolchainBinding"] = compiler_toolchain(invocation, target, toolchain)
    require(record["invocation"] == invocation and set(record["sources"]) == set(rows),
            "Retained compiler invocation/whole source list changed or names another target")
    expected = {name.casefold(): name for name in memberships[target]}
    consumed = set()
    for name in rows:
        row = record["sources"][name]
        require(row.get("path") == name, "Retained compiler source path differs")
        path = Path(name)
        if "repositoryPath" in row:
            require(set(row) == {"path", "bytes", "sha256", "repositoryPath"}
                    and path.is_relative_to(app), "Malformed retained original repository source")
            canonical_name = expected.get(path.relative_to(app).as_posix().casefold())
            require(canonical_name is not None and row["repositoryPath"] == canonical_name,
                    "Retained compiler source is not in the exact original target")
            require(reference(path) == {key: row[key] for key in ("path", "bytes", "sha256")}
                    and git(app, "hash-object", str(path)) == git(app, "rev-parse", "HEAD:" + canonical_name),
                    "Retained compiled original source bytes changed")
            consumed.add(canonical_name)
        else:
            require(set(row) == {"path", "bytes", "sha256", "generated", "retainedSource"}
                    and row["generated"] is True and path.is_relative_to(derived / "Build/Intermediates.noindex"),
                    "Retained generated source is missing or outside the real compiler output")
            raw = retained_bytes(row["retainedSource"])
            require(row["retainedSource"]["original"] == {key: row[key] for key in ("path", "bytes", "sha256")}
                    and row["bytes"] == len(raw) and row["sha256"] == origin.digest(raw),
                    "Retained generated compiler source bytes changed")
    require(consumed == set(memberships[target]), "Retained compiler evidence lost part of the whole original target")


def verify_build_witness(value, inputs):
    """Revisit the ORIGINAL retained evidence at sealing AND later intake.

    The Sentinel terminal remains the execution authority. Keeping build.json
    alone is insufficient if its actual command/log/FileList/source bytes vanish.
    """
    require(value.get("schema") == BUILD_SCHEMA and value.get("status") == "PRODUCT_CAPTURED_TESTS_NOT_RUN"
            and type(value.get("testsExecuted")) is int and value["testsExecuted"] == 0
            and value.get("nativeAcceptance") is False and value.get("uiAcceptance") is False
            and value.get("releaseAcceptance") is False, "Incomplete or acceptance-inflated original build witness")
    role = value["role"]
    require(role in ("native", "ui"), "Unknown original product role")
    app = Path(inputs["source"]["appPath"])
    derived = Path(inputs["derived"])
    if role == "ui":
        derived = derived.with_name(derived.name + "-ui")
    require(value["products"] == str(derived / "Build/Products")
            and value["sourceSHA"] == inputs["source"]["sourceSHA"], "Retained original source/product location differs")
    targets = {"Anytype", "AnytypeTests"} if role == "native" else {"PinkhaStage1AcceptanceUITests"}
    require(set(value.get("compiler", {})) == targets, "Missing or foreign original target compiler evidence")
    command = decode(retained_bytes(value["command"]))
    log_raw = retained_bytes(value["log"], maximum=1024 * 1024 * 1024)
    require(command["log"] == value["log"]["original"]
            and value["flags"] == validate_build_command(command, role, inputs, derived, log_raw)
            and value["commandStartedAt"] == command["started_at"]
            and value["commandFinishedAt"] == command["finished_at"],
            "Retained original command/log/flags or observed times changed")
    for target in sorted(targets):
        verify_compiler_record(target, value["compiler"][target], log_raw, app, derived,
                               inputs["targetSources"], inputs["toolchain"])
    products = Path(value["products"])
    require(inventory(products) == value["inventory"], "Complete original products changed after capture")
    descriptor = Path(value["descriptor"]["path"])
    require(descriptor.parent == products, "Original descriptor is outside its captured product root")
    target = "AnytypeTests" if role == "native" else "PinkhaStage1AcceptanceUITests"
    built = products / value["bundleRelativePath"]
    require(descriptor_binding(original(value["descriptor"]), products, target, built,
                               products / value["testBundleRelativePath"]) == value["descriptorBinding"],
            "Retained original descriptor target/host/bundle binding changed")
    import run_ui27 as shared
    require(shared.code_carriers(built) == value["codeCarriers"], "Retained original product code carriers changed")


def capture_build(args):
    origin.no_github(os.environ)
    started = now()
    inputs_ref = reference(args.inputs)
    inputs = decode(original(inputs_ref))
    app = verify_inputs(inputs)
    derived = Path(inputs["derived"])
    if args.role == "ui":
        derived = derived.with_name(derived.name + "-ui")
    output = args.output.absolute()
    require(not output.exists(), "Refuse stale build capture")
    output.mkdir(parents=True)
    command = retained(args.command, output, "original-build-command.json")
    command_value = decode(original(command["retained"]))
    log = retained(Path(command_value["log"]["path"]), output, "original-build.log")
    require(log["original"] == command_value["log"], "Actual build log reference differs")
    raw_log = original(log["retained"], maximum=1024 * 1024 * 1024)
    flags = validate_build_command(command_value, args.role, inputs, derived, raw_log)
    compiler = compiler_inputs(app, derived, args.role, raw_log, output, inputs["targetSources"],
                               inputs["toolchain"])
    import run_ui27 as shared
    products = physical(derived / "Build/Products", directory=True)
    target = "AnytypeTests" if args.role == "native" else "PinkhaStage1AcceptanceUITests"
    descriptor = shared.test_configuration(products, target)
    bundles = sorted(products.rglob(target + ".xctest"))
    require(len(bundles) == 1, "Exactly one complete original target bundle is required")
    if args.role == "native":
        built = products / (CONFIGURATION + "-iphonesimulator/Anytype.app")
        shared.verify_signed_simulator(built, output)
        shared.verify_runtime_copies(built, inputs["native"]["marker"].encode(), output)
        plist = plistlib.loads((built / "Info.plist").read_bytes())
        require(plist.get("CFBundleIdentifier") == "io.anytype.app" and plist.get("CFBundleExecutable") == "Anytype",
                "Actual original App identity differs")
        app_toolchain(plist, inputs["toolchain"])
        carriers = shared.code_carriers(built)
    else:
        built = products / (CONFIGURATION + "-iphonesimulator/PinkhaStage1AcceptanceUITests-Runner.app")
        require(built.is_dir() and bundles[0].is_relative_to(built), "Original complete UI runner is missing")
        carriers = shared.code_carriers(built)
    descriptor_join = descriptor_binding(descriptor.read_bytes(), products, target, built, bundles[0])
    complete = inventory(products)
    verify_inputs(inputs)
    require(reference(args.inputs) == inputs_ref, "Input capture changed during original build capture")
    value = dict(schema=BUILD_SCHEMA, status="PRODUCT_CAPTURED_TESTS_NOT_RUN", role=args.role,
                 sourceSHA=inputs["source"]["sourceSHA"], inputs=inputs_ref,
                 # capture starts AFTER the real command; retain both independent intervals.
                 startedAt=command_value["started_at"], captureStartedAt=started,
                 commandStartedAt=command_value["started_at"], commandFinishedAt=command_value["finished_at"],
                 finishedAt=now(), command=command, log=log, flags=flags, compiler=compiler,
                 products=str(products), inventory=complete, descriptor=reference(descriptor),
                 bundleRelativePath=str(built.relative_to(products)),
                 testBundleRelativePath=str(bundles[0].relative_to(products)), codeCarriers=carriers,
                 descriptorBinding=descriptor_join,
                 testsExecuted=0, nativeAcceptance=False, uiAcceptance=False, releaseAcceptance=False)
    ref = exclusive(output / "build.json", value)
    print(marker_for(original(ref)))
    return ref


def seal(args):
    records = {}
    raw_builds = {role: origin.read(getattr(args, role + "_build"), 64 * 1024 * 1024) for role in ("native", "ui")}
    same_job = args.native_job_id == args.ui_job_id
    markers = [marker_for(raw) for raw in raw_builds.values()] if same_job else None
    for role in ("native", "ui"):
        path = getattr(args, role + "_build")
        ref = reference(path)
        raw = original(ref)
        require(raw == raw_builds[role], "Build witness changed during sealing")
        value = decode(raw)
        inputs = decode(original(value["inputs"]))
        terminal = reference(getattr(args, role + "_terminal"))
        require(terminal["sha256"] == getattr(args, role + "_terminal_sha256"), "Observed producer terminal bytes differ")
        job = authenticated_build(raw, original(terminal), getattr(args, role + "_job_id"), inputs["hostID"],
                                  expected_markers=markers)
        require(value["role"] == role, "Wrong original build role")
        records[role] = dict(build=ref, terminal=terminal, jobID=job["id"], finishedAt=job["finished_at"])
    native = decode(original(records["native"]["build"]))
    ui = decode(original(records["ui"]["build"]))
    require(native["inputs"] == ui["inputs"] and native["sourceSHA"] == ui["sourceSHA"]
            and native["flags"] == ui["flags"], "The two original builds did not use one source/input/flag cohort")
    inputs = decode(original(native["inputs"]))
    require(not same_job or records["native"]["terminal"] == records["ui"]["terminal"],
            "One actual producer job must retain one identical original terminal receipt")
    verify_inputs(inputs)
    for value in (native, ui):
        verify_build_witness(value, inputs)
    value = dict(schema=SEAL_SCHEMA, status="CURRENT_ORIGINAL_PRODUCTS_ONLY_TESTS_NOT_RUN",
                 sourceSHA=native["sourceSHA"], inputs=native["inputs"], producers=records,
                 testsExecuted=0, nativeAcceptance=False, uiAcceptance=False, releaseAcceptance=False)
    ref = exclusive(args.output, value)
    print(json.dumps(ref, sort_keys=True))
    return ref


_ADMITTED = object()


@dataclass
class CurrentPropertiesProducts:
    app: Path
    derived: Path
    ui_derived: Path
    local: origin.LocalExecution
    evidence: Path
    seal_reference: dict
    inputs: dict
    builds: dict
    shared: object
    device: dict
    candidate_hashes: dict
    clone_inventories: dict
    _admission: object
    fixtures: dict = field(default_factory=dict)
    profile: str = PROFILE

    @property
    def built(self):
        return self.derived / "Build/Products" / self.builds["native"]["bundleRelativePath"]

    @property
    def native_configuration(self):
        return self.derived / "Build/Products" / Path(self.builds["native"]["descriptor"]["path"]).name

    @property
    def ui_configuration(self):
        return self.ui_derived / "Build/Products" / Path(self.builds["ui"]["descriptor"]["path"]).name

    @property
    def kit_revision(self):
        return self.inputs["kit"]["revision"]

    def lane_build_flags(self, name, defaults, configuration):
        require(name == "properties-set" and configuration == CONFIGURATION,
                "Current product intake cannot widen the original Properties lane")
        require("OTHER_SWIFT_FLAGS=$(inherited) -D PINKHA_NATIVE_DERIVED" in defaults,
                "Original native carrier build contract changed")
        return self.builds["native"]["flags"]

    def record_build_mode(self):
        return "ACTUAL_CURRENT_ORIGINAL_PRODUCTS_NO_BUILDS_THIS_RUN"

    def record_fields(self):
        return dict(current_original_products=self.seal_reference, native_builds_this_run=0,
                    ui_runner_builds_this_run=0, producer_origins_preserved=True,
                    managed_runtime_acceptance_recredited=False)

    def runtime_binding(self):
        native = self.inputs["native"]
        return dict(runtime_profile=PROFILE, native_marker=native["marker"],
                    current_product_admission_sha256=self.seal_reference["sha256"],
                    current_native_source_sha=native["sourceSHA"],
                    current_native_source_manifest_sha256=native["sourceManifestSHA256"],
                    current_native_producer_receipt_sha256=native["producer"]["sha256"],
                    current_native_binary_sha256=native["binary"]["sha256"])

    def verify_runtime_binding(self, source):
        require(type(self) is CurrentPropertiesProducts and self._admission is _ADMITTED,
                "Only the admitted original current product context can verify this runtime")
        require(all(source.get(key) == value for key, value in self.runtime_binding().items())
                and source.get("source_sha") == self.inputs["source"]["sourceSHA"]
                and source.get("kit_sha") == self.kit_revision and source.get("local_origin") == self.local.origin,
                "Actual process lost its current source/native/Kit/local product binding")
        self.verify_current()
        return self.inputs["native"]["marker"]

    def verify_kit(self):
        kit = Path(self.inputs["kit"]["path"])
        require(git(kit, "rev-parse", "HEAD") == self.kit_revision
                and git(kit, "rev-parse", "HEAD^{tree}") == self.inputs["kit"]["tree"]
                and pin_revision((self.app / LOCK_PATH).read_bytes(), "torahinspectorkit") == self.kit_revision,
                "Actual current Kit differs from the compiled original cohort")
        return self.inputs["kit"]

    def verify(self, app, head, identity, flags, configuration):
        require(self._admission is _ADMITTED and app == self.app
                and head == self.inputs["source"]["sourceSHA"] and identity["hashes"] == self.candidate_hashes
                and flags == self.builds["native"]["flags"] and configuration == CONFIGURATION,
                "Current original product selection/source/flags changed")
        self.verify_current()

    def verify_current(self):
        require(self._admission is _ADMITTED, "Current product context was not admitted")
        original(self.seal_reference)
        self.local.verify(self.app, self.evidence)
        verify_inputs(self.inputs)
        for role, derived in (("native", self.derived), ("ui", self.ui_derived)):
            require(inventory(Path(self.builds[role]["products"])) == self.builds[role]["inventory"],
                    "Original producer products changed")
            require(inventory(derived / "Build/Products") == self.clone_inventories[role],
                    "Whole owned original product copy changed")

    def confirm_empty_container(self, udid, evidence):
        from wave15_batch import FrozenBuild
        return FrozenBuild.confirm_empty_container(self, udid, evidence)

    def observe_fixture(self, fixture, container, evidence):
        from wave15_batch import FrozenBuild
        # Keep the original preflight device receipt exact; the shared helper's
        # lane label only indexes its single native fixture observation.
        receiver = SimpleNamespace(device={**self.device, "lane": "properties-set"}, fixtures=self.fixtures)
        return FrozenBuild.observe_fixture(receiver, fixture, container, evidence)

    def run_selection(self, app, configuration, blueprint, udid, selections, environment, evidence, prefix, app_path=None):
        from wave15_batch import FrozenBuild
        expected = ([PREPARATION], [POSTFLIGHT]) if blueprint == "AnytypeTests" else (list(UI_METHODS),)
        require(list(selections) in expected, "Current product consumer may select only the unchanged original Properties sequence")
        self.verify_current()
        role = "native" if blueprint == "AnytypeTests" else "ui"
        derived = self.derived if role == "native" else self.ui_derived
        before = self.clone_inventories[role]
        result = FrozenBuild.run_selection(self, app, configuration, blueprint, udid, selections,
                                           environment, evidence, prefix, app_path)
        after = inventory(derived / "Build/Products")
        additions = set(after["entries"]) - set(before["entries"])
        require(len(additions) == 2 and all("/" not in name and name.startswith("UI27-")
                and name.endswith(".xctestrun") for name in additions)
                and all(after["entries"].get(name) == value for name, value in before["entries"].items())
                and after["directories"] == before["directories"] and after["rootMode"] == before["rootMode"],
                "Only the original selector's two private descriptor copies may be added")
        self.clone_inventories[role] = after
        return result


def add_arguments(parser):
    parser.add_argument("--current-properties-products", type=Path)
    parser.add_argument("--current-properties-products-sha256")
    parser.add_argument("--current-native-job-id")
    parser.add_argument("--current-ui-job-id")


def from_arguments(args, app, evidence, local, shared):
    values = [getattr(args, name, None) for name in ("current_properties_products",
        "current_properties_products_sha256", "current_native_job_id", "current_ui_job_id")]
    if all(value is None for value in values):
        return None
    require(all(value is not None for value in values) and type(local) is origin.LocalExecution
            and args.lane == "properties-set" and args.language == "en"
            and not getattr(args, "heart_source_run_id", "")
            and getattr(args, "runtime_profile", "r14") == "r14",
            "Complete explicit Sentinel-local current products admission required; historical profiles cannot mix")
    local.verify(app, evidence)
    ref = reference(values[0])
    require(ref["sha256"] == values[1], "Observed current product seal bytes differ")
    seal_value = decode(original(ref))
    require(set(seal_value) == {"schema", "status", "sourceSHA", "inputs", "producers", "testsExecuted",
                               "nativeAcceptance", "uiAcceptance", "releaseAcceptance"}
            and seal_value["schema"] == SEAL_SCHEMA
            and seal_value["status"] == "CURRENT_ORIGINAL_PRODUCTS_ONLY_TESTS_NOT_RUN"
            and seal_value["testsExecuted"] == 0 and seal_value["nativeAcceptance"] is False
            and seal_value["uiAcceptance"] is False and seal_value["releaseAcceptance"] is False
            and set(seal_value["producers"]) == {"native", "ui"}, "Unknown or acceptance-inflated current product seal")
    inputs = decode(original(seal_value["inputs"]))
    require(inputs["source"] == local.manifest["source"] and inputs["toolchain"] == local.manifest["toolchain"]
            and inputs["hostID"] == local.origin["hostID"] and seal_value["sourceSHA"] == inputs["source"]["sourceSHA"],
            "Current products and the actual local session are not the same source/toolchain/host")
    verify_inputs(inputs)
    builds = {}
    same_job = values[2] == values[3]
    witness_bytes = {role: original(seal_value["producers"][role]["build"]) for role in ("native", "ui")}
    markers = [marker_for(raw) for raw in witness_bytes.values()] if same_job else None
    for role, expected_job in zip(("native", "ui"), values[2:]):
        entry = seal_value["producers"][role]
        require(entry["jobID"] == expected_job and expected_job != local.origin["parentJobID"],
                "Actual observed producer job identity differs or reuses the local admission parent")
        raw = witness_bytes[role]
        value = decode(raw)
        job = authenticated_build(raw, original(entry["terminal"]), expected_job, inputs["hostID"],
                                  expected_markers=markers)
        require(timestamp(job["finished_at"]) <= timestamp(local.parent_finished_at)
                and value["inputs"] == seal_value["inputs"] and value["role"] == role,
                "Actual original products did not precede this local admission")
        verify_build_witness(value, inputs)
        builds[role] = value
    require((not same_job or seal_value["producers"]["native"]["terminal"] == seal_value["producers"]["ui"]["terminal"])
            and builds["native"]["flags"] == builds["ui"]["flags"],
            "Original product origins/flags are not a complete two-build cohort")
    preflight = decode(origin.read(evidence / "preflight/preflight.json"))
    require(preflight.get("status") == "PREFLIGHT_PASS_UI_NOT_RUN" and preflight.get("local_origin") == local.origin,
            "Actual local preflight is required before cloning current products")
    selected = preflight["selected"][args.device]
    require(selected["name"] == local.simulator_name(args.device), "Only the new local session's owned device may run")
    derived = args.derived.absolute()
    ui_derived = derived.with_name(derived.name + "-ui")
    copies = {}
    for role, target in (("native", derived), ("ui", ui_derived)):
        require(not target.exists() and not target.is_relative_to(Path(inputs["derived"]))
                and not target.is_relative_to(app), "Fresh independent owned product output required")
        products = target / "Build/Products"
        products.parent.mkdir(parents=True)
        previous = os.umask(0)
        try:
            subprocess.run(["cp", "-cR", builds[role]["products"], str(products)], check=True)
        finally:
            os.umask(previous)
        copies[role] = inventory(products)
        require(copies[role] == builds[role]["inventory"], "Whole original cloned products differ")
        descriptor = products / Path(builds[role]["descriptor"]["path"]).name
        target_name = "AnytypeTests" if role == "native" else "PinkhaStage1AcceptanceUITests"
        require(descriptor_binding(descriptor.read_bytes(), products, target_name,
                products / builds[role]["bundleRelativePath"], products / builds[role]["testBundleRelativePath"])
                == builds[role]["descriptorBinding"], "Original descriptor no longer binds the whole cloned products")
    matrix = decode(origin.read(app / "Tools/PinkhaSimulatorGate/required-coverage.json"))
    result = CurrentPropertiesProducts(app, derived, ui_derived, local, evidence, ref, inputs, builds, shared,
        selected, shared.candidate_identity(app, matrix)["hashes"], copies, _ADMITTED)
    result.verify_current()
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="mode", required=True)
    start = sub.add_parser("capture-inputs")
    for name in ("app", "derived", "kit", "native-receipt", "sdk-check", "producer-script", "output"):
        start.add_argument("--" + name, type=Path, required=True)
    start.add_argument("--host-id", required=True)
    build = sub.add_parser("capture-build")
    build.add_argument("--role", choices=("native", "ui"), required=True)
    for name in ("inputs", "command", "output"):
        build.add_argument("--" + name, type=Path, required=True)
    end = sub.add_parser("seal")
    for role in ("native", "ui"):
        for name in ("build", "terminal"):
            end.add_argument("--" + role + "-" + name, type=Path, required=True)
        end.add_argument("--" + role + "-terminal-sha256", required=True)
        end.add_argument("--" + role + "-job-id", required=True)
    end.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    {"capture-inputs": capture_inputs, "capture-build": capture_build, "seal": seal}[args.mode](args)


if __name__ == "__main__":
    main()
