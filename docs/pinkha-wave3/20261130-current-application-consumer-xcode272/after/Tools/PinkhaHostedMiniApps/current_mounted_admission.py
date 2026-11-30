"""Admit current, genuinely built App/UI and paired MiniApps products.

New current-origin admission. Historical warm/cache receipts are not adapted.
The caller supplies the SHA256 of an independently reviewed, ready input
contract. Original hosted paths are resolved only through its explicit custody
map; original JSON is never rewritten to make hosted paths look local.
"""
from __future__ import annotations
import copy
import hashlib
import importlib.util
import json
import os
from pathlib import Path, PurePosixPath
import plistlib
import re
import shlex
import stat
import time

GIB = 1024 ** 3
MIB = 1024 ** 2
SCHEMA = "pinkha-current-mounted-product-input-v1"
APP_STATUS = "PASS_HOSTED_CURRENT_MAIN_AND_COMPLETE_UI_BUILD_NOT_ACCEPTANCE"
APP_CALLER_SHA = "37e13ad4e1913d8ee9fa139243a21865eb414cd7ad7cc8d747bc1579ccd8675a"
APP_READER_SHA = "db63f0e3aa0baab5ed0f2c0fc58aad1b0824e31814861bfcf98eec47c868634d"
OWNER_SHA = "73bb6a4f6dde58faa723c38fddd322b6a6ff356fbbee44ecdeb949a77d358e1a"
RUNTIME_SHA = "780bf72cf3c3671351261e25f8f7325f1853aea60e4d1e714e86bf925579aa48"
NATIVE_SHA = "49d16088d17372efa88a26c6415013e65fdc6dd8932331bf42c606fa81d73b35"
BRIDGE_SHA = "a10c42ed1ad21521b47ef45a4d1773fb1f62e0e1863918b2b92a616eae94d90e"
BRIDGE_PATH = "Modules/ProtobufMessages/Sources/PinkhaAnyEmbeddedBridge.swift"
SDK_COMMIT = "2aeabcff4035ae1c2b2171a884e977faea7005c5"
SDK_MARKER = "e37fdae17371773f0238f4e4bcd6975ad49b9e8410c5c265a07674cd2dc9bb90"
SDK_MAP_SHA = "8bfa9f1bb98b3611a7f3ea74568e216c9e6a6c6c22c7fb53e54d6fdbdb82f42b"
SDK_SOURCE_SHA = "f15ee2c5f36f23ebf310261e7df8a6f45ba8ef4cbd689ee0b131d696ae34a9b0"
SDK_IMPORTER_SHA = "234f597c629da30045392f74e2b6d204f2bbc6349b70bdccd5562dc0db491fe2"
MAIN56_SHA = "f40a85ca81aff02fb0f1dc14a1d1e1ab07c6e30a1e42c2f8d507c15c255d316a"
LOCK_PATH = "Anytype.xcodeproj/project.xcworkspace/xcshareddata/swiftpm/Package.resolved"
LOCK_SEED_SHA = "01be58812e6f2c0bd6c8da464f8242a2d986d39db51cf85f8febe721ef83a11f"
MEMBERSHIP_SHA = "ffd88b515e649ae6b35a9749bf33ec182cd9898fed4324934a1b322fe1581d0f"
UI_GENERATOR_SHA = "7bf69636b42875aa7dd0fa39c11393e02e6760ef502cf68ef47b740f3bd066c0"
APPLICATION_ADMISSION_SHA = "3cadd42d641da7aff1d4fd714a69f9f9da93d7d9a997bc50e1b5018124e1f4aa"
APPLICATION_TOOLCHAIN = {'developerDir': '/Applications/Xcode_27.2.app/Contents/Developer', 'xcodeVersion': 'Xcode 27.2\nBuild version 27B52', 'swiftVersion': 'swift-driver version: 1.168.6 Apple Swift version 6.4.2 (swiftlang-6.4.2.1.9 clang-2100.4.1.1)\nTarget: arm64-apple-macosx27.0.0\n', 'swiftCompilerVersion': 'swift-driver version: 1.168.6 Apple Swift version 6.4.2 (swiftlang-6.4.2.1.9 clang-2100.4.1.1)\nTarget: arm64-apple-macosx27.0.0\n', 'sdkSelector': 'iphonesimulator'}
HISTORICAL_SWIFT = 'swift-driver version: 1.168.6 Apple Swift version 6.4 (swiftlang-6.4.0.34.1 clang-2100.3.34.1)\nTarget: arm64-apple-macosx27.0.0\n'
COMPANION_REUSE_SHA = "60d887b2d2052ff7e66d1697895a4a82d30f1e3aa0784fc630f042290a23d201"
STAT_FIELDS = ("st_dev", "st_ino", "st_mode", "st_uid", "st_gid", "st_nlink",
               "st_size", "st_mtime_ns", "st_ctime_ns")
METHODS = (
    ("heart-prepare", "AnytypeTests", "PinkhaMiniAppsNativePreparationTests/prepareMiniAppsDocument", 600),
    ("heart-return-ui", "PinkhaStage1AcceptanceUITests", "MiniAppsNativeAcceptanceUITests/testNativeEditorPickerTextStudioReturnAndColdReopen", 600),
    ("heart-replay-ui", "PinkhaStage1AcceptanceUITests", "MiniAppsNativeAcceptanceUITests/testDuplicateCallbackDoesNotInsertAgain", 600),
    ("heart-native-readback", "AnytypeTests", "PinkhaMiniAppsNativePreparationTests/verifyReturnedNativeDocument", 600),
    ("heart-native-adapter", "AnytypeTests", "PinkhaMiniAppsNativePreparationTests/applySelectedTextAndPreserveNewerNativeContent", 600),
    ("any-mounted-r2", "AnytypeTests", "NativeDocumentPublicationTests/testMountedMiniAppsLatestCallbackDrainsOlderResultBeforeItsOwnAcknowledgement", 300),
    ("any-mounted-pending", "AnytypeTests", "NativeDocumentPublicationTests/testMountedMiniAppsSingleConsumptionDrainsBothAlreadyPendingResults", 300),
    ("any-real-warm-cold", "PinkhaStage1AcceptanceUITests", "MiniAppsNativeAcceptanceUITests/testAnyTextStudioWarmReturnAndColdReturnAfterOriginalAccountReopen", 1200),
)
REQUIRED_MOUNTED_SOURCES = {
    "Modules/PinkhaAnyNative/Tests/PinkhaAnyNativeTests/NativeDocumentPublicationTests.swift":
        "3cbc365d3d156da89978e05b806ec659176344a387b2bc937918e70367484ebb",
    "PinkhaStage1Acceptance/Tests/MiniAppsNativeAcceptanceUITests.swift":
        "634e077779b5222069388be45f40a81adfffeb1e9e4c06fbdc0a31c7b728b5b7",
}

def require(ok, message):
    if not ok:
        raise ValueError(message)

def digest(data):
    return hashlib.sha256(data).hexdigest()

def git_blob(data):
    return hashlib.sha1(b"blob " + str(len(data)).encode() + b"\0" + data).hexdigest()

def relative(name):
    require(isinstance(name, str) and name and "\\" not in name and "\0" not in name,
            "A literal POSIX relative path is required")
    path = PurePosixPath(name)
    require(not path.is_absolute() and path.as_posix() == name and
            all(part not in ("", ".", "..") for part in path.parts), "Unsafe relative path")
    return name

def original_path(name):
    require(isinstance(name, str) and name.startswith("/") and "\0" not in name and "\\" not in name,
            "Exact original absolute path required")
    require(PurePosixPath(name).as_posix() == name and ".." not in PurePosixPath(name).parts,
            "Noncanonical original path")
    return name

def physical(path, directory=False):
    path = Path(path)
    require(path.is_absolute() and path.resolve(strict=True) == path and not path.is_symlink(),
            "Physical unaliased absolute input required")
    value = path.lstat()
    require(stat.S_ISDIR(value.st_mode) if directory else stat.S_ISREG(value.st_mode),
            "Unexpected input file type")
    return path

def pin(ref):
    require(isinstance(ref, dict) and isinstance(ref.get("path"), str)
            and type(ref.get("bytes")) is int and ref["bytes"] >= 0
            and re.fullmatch(r"[0-9a-f]{64}", ref.get("sha256", "")), "Whole original reference required")
    original_path(ref["path"])
    return {key: ref[key] for key in ("path", "bytes", "sha256")}

def stable_read(path, expected, pulse, limit=16 * MIB, keep=True):
    path = physical(path)
    require(expected["bytes"] <= limit, "Original input exceeds its explicit read bound")
    fd = os.open(path, os.O_RDONLY | os.O_NOFOLLOW)
    try:
        before = os.fstat(fd)
        require(stat.S_ISREG(before.st_mode) and before.st_size == expected["bytes"],
                "Original size or type changed")
        hash_value, count, chunks = hashlib.sha256(), 0, []
        with os.fdopen(fd, "rb", closefd=False) as stream:
            while True:
                pulse("original-read")
                chunk = stream.read(MIB)
                if not chunk:
                    break
                count += len(chunk)
                require(count <= expected["bytes"], "Original grew during read")
                hash_value.update(chunk)
                if keep:
                    chunks.append(chunk)
        after = os.fstat(fd)
        named = path.lstat()
        require(all(getattr(before, key) == getattr(after, key) == getattr(named, key)
                    for key in STAT_FIELDS), "Original metadata changed during whole read")
        require(count == expected["bytes"] and hash_value.hexdigest() == expected["sha256"],
                "Whole original bytes differ")
        return b"".join(chunks) if keep else None
    finally:
        os.close(fd)

class Originals:
    """One explicit hosted-original to retained-local binding; never basename search."""
    def __init__(self, contract, pulse):
        self.pulse = pulse
        self.entries = contract["custody"]["entries"]
        require(isinstance(self.entries, dict) and 0 < len(self.entries) <= 20000,
                "Finite complete original custody map required")
        self.seen = {}
        physical_names = set()
        for name, row in self.entries.items():
            original_path(name)
            ref = pin(row["local"])
            require(row["originKind"] in ("github-artifact-member", "primary-git-body",
                                          "qualified-original-file"), "Explicit original origin required")
            local = physical(ref["path"])
            require(str(local) not in physical_names, "Ambiguous retained original alias")
            physical_names.add(str(local))
            require(row["originalPath"] == name and row["bytes"] == ref["bytes"]
                    and row["sha256"] == ref["sha256"], "Original/retained custody identity differs")

    def local(self, reference):
        reference = pin(reference)
        row = self.entries.get(reference["path"])
        require(row is not None and row["bytes"] == reference["bytes"]
                and row["sha256"] == reference["sha256"], "Unbound or changed original reference")
        return physical(row["local"]["path"])

    def read(self, reference, limit=16 * MIB, keep=True):
        ref = pin(reference)
        path = self.local(ref)
        data = stable_read(path, ref, self.pulse, limit, keep)
        previous = self.seen.setdefault(ref["path"], ref)
        require(previous == ref, "A repeated original path acquired a new identity")
        return data

    def json(self, reference, limit=16 * MIB):
        return json.loads(self.read(reference, limit))

    def recheck(self):
        for reference in list(self.seen.values()):
            self.read(reference, max(reference["bytes"], 1), keep=False)
        return {"wholeOriginalsRechecked": len(self.seen), "originalJSONRewritten": False}

def load_control(reference, expected_sha, name, pulse):
    reference = pin(reference)
    require(reference["sha256"] == expected_sha, "Unreviewed control body")
    raw = stable_read(reference["path"], reference, pulse)
    path = physical(reference["path"])
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    require(digest(raw) == expected_sha, "Imported control body differs")
    return module

def command(custody, receipt, name, original_root, *, prefix=None, exact=None):
    matches = [row for row in receipt["commands"] if row.get("name") == name]
    require(len(matches) == 1, "One actual original command is required: " + name)
    row = matches[0]
    directory = original_root + "/commands/" + name
    result_ref = {"path": directory + "/result.json", **custody.entries[directory + "/result.json"]["local"]}
    result_ref["path"] = directory + "/result.json"
    result = custody.json(result_ref)
    require(row == result and row["status"] == "PASS_EXIT_0" and row["exitCode"] == 0
            and row["ownedGroupAbsent"] is True and not row["cleanupErrors"]
            and row["stopReason"] is None and row.get("controllerError") is None,
            "Actual build/input command is not a closed original PASS: " + name)
    require(type(row["pgid"]) is int and row["pgid"] > 1 and row["pid"] == row["pgid"],
            "Original owned process identity required")
    argv = row["argv"]
    require(isinstance(argv, list) and all(isinstance(value, str) for value in argv),
            "Original command argv is malformed")
    if prefix is not None:
        require(argv[:len(prefix)] == prefix, "Original command prefix changed: " + name)
    if exact is not None:
        require(argv == exact, "Original command argv changed: " + name)
    log_ref = {"path": directory + "/original.log", "bytes": row["logBytes"], "sha256": row["logSHA256"]}
    custody.read(log_ref, 512 * MIB, keep=False)
    exit_name = directory + "/process-exit.json"
    exit_row = custody.entries.get(exit_name)
    require(exit_row is not None and row["processExitReceiptSHA256"] == exit_row["sha256"],
            "Original process-exit receipt is missing")
    exit_result = custody.json({"path": exit_name, "bytes": exit_row["bytes"], "sha256": exit_row["sha256"]})
    require(all(exit_result.get(key) == row.get(key) for key in
                ("name", "argv", "cwd", "sourceCommit", "pid", "pgid", "exitCode", "ownedGroupAbsent",
                 "cleanupErrors", "status", "stopReason")), "Original terminal/result identity differs")
    return row

def artifact_origin(custody, role, source, allow_failure):
    run = custody.json(role["run"])
    artifact = custody.json(role["metadata"])
    require(str(run["id"]) == str(role["runID"]) and run["head_sha"] == source
            and run["status"] == "completed" and run["run_attempt"] == role["attempt"],
            "Original workflow identity/terminal differs")
    require(allow_failure or run["conclusion"] == "success", "Required original workflow did not succeed")
    require(str(artifact["id"]) == str(role["artifactID"])
            and str(artifact["workflow_run"]["id"]) == str(run["id"])
            and artifact["workflow_run"]["head_sha"] == source and artifact["expired"] is False
            and artifact["size_in_bytes"] == role["archive"]["bytes"]
            and artifact["digest"] == "sha256:" + role["archive"]["sha256"],
            "Exact original artifact/provider identity differs")
    custody.read(role["archive"], role["archive"]["bytes"], keep=False)
    return {"runID": str(run["id"]), "attempt": run["run_attempt"], "sourceCommit": source,
            "workflowConclusion": run["conclusion"], "artifactID": str(artifact["id"]),
            "artifactSHA256": role["archive"]["sha256"]}

def full56(raw, specification):
    value = json.loads(raw)
    require(value.get("version") == 3 and re.fullmatch(r"[0-9a-f]{64}", value.get("originHash", "")),
            "Genuine full Main56 lock structure required")
    rows = value.get("pins")
    require(isinstance(rows, list) and len(rows) == 56
            and len({row["identity"] for row in rows}) == 56, "Exactly 56 unique remote pins required")
    actual = {row["identity"]: row for row in rows}
    require(set(actual) == set(specification["approvedPins"]), "Generated full App identity set differs")
    for identity, row in actual.items():
        expected = specification["approvedPins"][identity]
        require(row["kind"] == "remoteSourceControl" and row["location"] in expected["locations"]
                and row["state"] == expected["state"], "Generated full App pin differs: " + identity)
    return value, actual

def source_and_resolution(custody, contract, receipt, command_root):
    before_raw = custody.read(receipt["sourceBefore"], 32 * MIB)
    resolve_raw = custody.read(receipt["sourceAfterResolve"], 32 * MIB)
    final_raw = custody.read(receipt["sourceAfter"], 32 * MIB)
    after_app_raw = custody.read(receipt["intermediateSourceSnapshots"]["afterApp"], 32 * MIB)
    require(resolve_raw == final_raw == after_app_raw
            and receipt["intermediateSourceSnapshots"]["afterResolve"] == receipt["sourceAfterResolve"],
            "Effective App/UI compiler source snapshots differ")
    before, effective = json.loads(before_raw), json.loads(resolve_raw)
    source = contract["app"]["source"]
    require(before["commit"] == effective["commit"] == receipt["sourceCommit"] == source["commit"]
            and before["tree"] == effective["tree"] == receipt["sourceTree"] == source["tree"]
            and before["status"] == "" and effective["status"] == " M " + LOCK_PATH + "\n",
            "Clean Git source versus explicit effective lock identity differs")
    require(set(before["files"]) == set(effective["files"]) and len(before["files"]) > 1000,
            "Complete unchanged source membership required")
    differences = sorted(name for name in before["files"] if before["files"][name] != effective["files"][name])
    require(differences == [LOCK_PATH], "Source differs outside the genuine resolved workspace lock")
    for name, expected in REQUIRED_MOUNTED_SOURCES.items():
        require(effective["files"].get(name, {}).get("sha256") == expected,
                "The actual mounted test source was not compiled: " + name)
    resolution = custody.json(receipt["main56Resolution"])
    require(resolution["schema"] == "pinkha-hosted-genuine-current-main56-resolution-v1"
            and resolution["status"] == "PASS_GENUINE_FULL_RESOLUTION_AND_UNCHANGED_COMPILER_INPUTS"
            and resolution["genuineResolverInvocations"] == 1
            and resolution["changedSourcePaths"] == [LOCK_PATH]
            and resolution["changedPinIdentities"] == ["swift-asn1", "torahinspectorkit"]
            and resolution["authoredSeedIsResolverOutput"] is False
            and resolution["authoredOriginHashRecomputed"] is False
            and resolution["compiledWithAuthoredSeedClaimed"] is False
            and resolution["sourceFilesOtherThanLockUnchanged"] is True
            and resolution["sourceBefore"] == receipt["sourceBefore"]
            and resolution["sourceAfterResolve"] == receipt["sourceAfterResolve"]
            and resolution["sourceAfter"] == receipt["sourceAfter"], "Main56 execution/effective-source proof differs")
    spec_raw = custody.read(resolution["approvedInputSpecification"])
    require(digest(spec_raw) == MAIN56_SHA, "Unreviewed full56 approved specification")
    specification = json.loads(spec_raw)
    original_raw = custody.read(resolution["originalSeed"])
    authored_raw = custody.read(resolution["authoredInputSeed"])
    generated_raw = custody.read(resolution["generatedLock"])
    require(digest(original_raw) == LOCK_SEED_SHA == before["files"][LOCK_PATH]["sha256"],
            "Authentic whole Main56 seed differs")
    current = original_raw
    require(len(specification["operations"]) == 2, "Exactly two authored seed operations required")
    for operation in specification["operations"]:
        old, new = operation["before"].encode(), operation["after"].encode()
        require(current.count(old) == 1, "Authored seed operation has no unique original preimage")
        current = current.replace(old, new, 1)
    require(current == authored_raw
            and digest(authored_raw) == specification["authoredInputSeed"]["sha256"],
            "Authored input is not the exact two-pin follower")
    old, new = json.loads(original_raw), json.loads(authored_raw)
    require(old["originHash"] == new["originHash"]
            and {key: value for key, value in old.items() if key != "pins"}
                == {key: value for key, value in new.items() if key != "pins"}
            and [row["identity"] for row in old["pins"]] == [row["identity"] for row in new["pins"]],
            "Authored seed changed originHash, order or unrelated metadata")
    require([a["identity"] for a, b in zip(old["pins"], new["pins"]) if a != b]
            == specification["changedPinIdentities"], "Authored input changed another pin")
    _, pins = full56(generated_raw, specification)
    require(digest(generated_raw) == receipt["lockSHA256"]
            == effective["files"][LOCK_PATH]["sha256"]
            and len(generated_raw) == effective["files"][LOCK_PATH]["bytes"],
            "Actual full resolver output differs from the compiler inputs")
    source_root = contract["app"]["originalSourceRoot"]
    derived = contract["app"]["originalRunRoot"] + "/app-derived"
    resolver = command(custody, receipt, "resolve-current-main56", command_root, exact=[
        "xcodebuild", "-resolvePackageDependencies", "-project", source_root + "/Anytype.xcodeproj",
        "-scheme", "Anytype", "-clonedSourcePackagesDirPath", derived + "/SourcePackages"])
    require(resolver["logSHA256"] == resolution["resolverLog"]["sha256"]
            and pin(resolution["resolverCommand"])["path"] == command_root + "/commands/resolve-current-main56/result.json",
            "Resolver original command/log lineage differs")
    checkout_refs = resolution["checkoutProofs"]
    require(set(checkout_refs) == {"after-resolve", "after-app", "after-ui"}, "All three checkout stages required")
    checkout_summary = {}
    for stage in ("after-resolve", "after-app", "after-ui"):
        proof = custody.json(checkout_refs[stage])
        require(proof["actualResolvedLock"]["sha256"] == digest(generated_raw)
                and proof["actualResolvedLock"]["bytes"] == len(generated_raw)
                and proof["actualResolvedLock"]["path"] == source_root + "/" + LOCK_PATH
                and set(proof["checkouts"]) == set(pins), "Actual complete56 checkout membership differs")
        used = set()
        for identity, row in proof["checkouts"].items():
            expected = pins[identity]
            require(row["revision"] == expected["state"]["revision"]
                    and row["packageRef"]["identity"] == identity
                    and row["packageRef"]["location"] == expected["location"]
                    and row["packageRef"]["kind"] == expected["kind"]
                    and PurePosixPath(row["path"]).parent.as_posix() == derived + "/SourcePackages/checkouts",
                    "Actual package checkout/revision/location differs: " + identity)
            names = [item["name"] for item in receipt["commands"]
                     if item["name"].startswith("main56-" + stage + "-")
                     and item["argv"][-2:] == ["rev-parse", "HEAD"]
                     and ["-C", row["path"]] in [item["argv"][n:n + 2] for n in range(len(item["argv"]) - 1)]]
            require(len(names) == 1 and names[0] not in used, "Unique original checkout head command required")
            used.add(names[0])
            head = command(custody, receipt, names[0], command_root)
            head_log = {"path": command_root + "/commands/" + names[0] + "/original.log",
                        "bytes": head["logBytes"], "sha256": head["logSHA256"]}
            require(custody.read(head_log).decode().strip() == row["revision"], "Actual checkout HEAD log differs")
            status_name = names[0].removesuffix("-head") + "-status"
            status = command(custody, receipt, status_name, command_root)
            require(status["argv"][:-3] == head["argv"][:-2]
                    and status["argv"][-3:] == ["status", "--porcelain=v1", "--untracked-files=all"]
                    and status["logBytes"] == 0
                    and status["logSHA256"] == digest(b""), "Actual checkout was not clean")
        checkout_summary[stage] = {"checkouts": len(used), "originalProof": checkout_refs[stage],
                                  "workspaceState": proof["workspaceState"],
                                  "workspaceStateWholeCopyInAppEvidenceClaimed": False}
    return before, effective, {"originalSeed": resolution["originalSeed"],
        "authoredInputSeed": resolution["authoredInputSeed"], "generatedLock": resolution["generatedLock"],
        "changedPins": specification["changedPinIdentities"], "checkouts": checkout_summary,
        "genuineResolverInvocations": 1, "onlyEffectiveSourceDelta": LOCK_PATH}

def compiler_inputs(custody, receipt, effective, command_root):
    retention = receipt["compilerInputRetention"]
    require(retention["schema"] == "pinkha-hosted-runtime-compiler-originals-v1"
            and retention["testsExecuted"] == 0, "Original complete compiler retention required")
    membership_raw = custody.read(retention["sourceMembership"]["retained"])
    require(digest(membership_raw) == MEMBERSHIP_SHA, "Complete reviewed compiler membership differs")
    membership = json.loads(membership_raw)
    require(len(membership["native"]) == 64 and len(membership["ui"]) == 10,
            "All original 62+2 native and 10 UI sources required")
    result = {}
    for role, target, label in (("native", "AnytypeTests", "app"), ("ui", "PinkhaStage1AcceptanceUITests", "ui")):
        proof = custody.json(retention[role])
        require(proof["schema"] == "pinkha-hosted-actual-compiler-input-originals-v1"
                and proof["status"] == "RETAINED_ACTUAL_COMPILER_INPUTS_NOT_TEST_EXECUTION"
                and proof["sourceCommit"] == receipt["sourceCommit"] and proof["target"] == target
                and proof["testsExecuted"] == 0, "Actual target compiler identity differs")
        rows = proof["requiredSources"]
        require(sorted(row["repositoryPath"] for row in rows) == sorted(membership[role]),
                "Original target source membership was reduced or replaced")
        for row in rows:
            require({key: row[key] for key in ("bytes", "sha256")} == effective["files"][row["repositoryPath"]]
                    and row["compiledPath"] == proof["compiledRoot"] + "/" + row["repositoryPath"],
                    "Actual compiler source differs from the committed effective inputs")
        build = command(custody, receipt, label, command_root, prefix=["xcodebuild", "build-for-testing"])
        require(build["logSHA256"] == proof["buildLog"]["sha256"], "Actual compiler log binding differs")
        log = custody.read(proof["buildLog"], 512 * MIB)
        lines = log.splitlines()
        require(proof["actualCompilerFileLists"], "Actual target swiftc FileLists are absent")
        for item in proof["actualCompilerFileLists"]:
            data = custody.read(item["retained"], 4 * MIB)
            require(len(data) == item["bytes"] and digest(data) == item["sha256"],
                    "Retained original compiler FileList differs")
            listed = []
            for line in data.decode().splitlines():
                if line.strip():
                    words = shlex.split(line)
                    require(len(words) == 1, "Ambiguous actual FileList entry")
                    listed.append(words[0])
            require(item["requiredSourcePaths"] == [row["compiledPath"] for row in rows],
                    "Actual FileList required-source mapping differs")
            for row in rows:
                require(sum(path.casefold() == row["compiledPath"].casefold() for path in listed) == 1,
                        "Original selected source is absent/repeated in actual FileList")
            require(item["compilerInvocations"], "Original swiftc use of the FileList is missing")
            for invocation in item["compilerInvocations"]:
                line_number = invocation["lineNumber"]
                require(type(line_number) is int and 1 <= line_number <= len(lines),
                        "Original compiler line number is out of bounds")
                line = lines[line_number - 1]
                require(digest(line) == invocation["lineSHA256"] and invocation["moduleName"] == target,
                        "Actual compiler invocation text differs")
                words = shlex.split(line.decode())
                require(any(Path(word).name == "swiftc" for word in words)
                        and ["-module-name", target] in [words[n:n + 2] for n in range(len(words) - 1)]
                        and "@" + item["originalPath"] in words, "The actual compiler did not use this target/FileList")
        result[role] = {"target": target, "requiredSources": len(rows),
                        "actualFileLists": len(proof["actualCompilerFileLists"]), "testsExecuted": 0}
    generated = custody.json(retention["generatedUI"])
    require(generated["schema"] == "pinkha-hosted-generated-ui-input-originals-v1"
            and generated["status"] == "RETAINED_ACTUAL_GENERATED_INPUTS_NOT_RUNTIME_ACCEPTANCE"
            and generated["sourceCommit"] == receipt["sourceCommit"]
            and generated["generatorSHA256"] == UI_GENERATOR_SHA
            and generated["originalFilesUnchanged"] is True and generated["wholeInventoryUnchanged"] is True
            and generated["compilerInputs"] == retention["ui"] and generated["testsExecuted"] == 0,
            "Actual complete original generated UI project proof differs")
    projects = []
    for key in ("generatedProjectBefore", "generatedProjectAfter"):
        project = custody.json(generated[key])
        require(project["schema"] == "pinkha-hosted-generated-ui-project-originals-v1"
                and project["sourceCommit"] == receipt["sourceCommit"]
                and project["generatorSHA256"] == UI_GENERATOR_SHA, "Original generated UI project identity differs")
        identity = {}
        for row in project["files"]:
            data = custody.read(row["retained"])
            require(len(data) == row["bytes"] and digest(data) == row["sha256"],
                    "Whole generated project original differs")
            require(row["path"] not in identity, "Repeated original UI project file")
            identity[row["path"]] = {key: row[key] for key in ("bytes", "sha256", "originalMode")}
        require("project.pbxproj" in identity
                and "xcshareddata/xcschemes/PinkhaPrebuiltUI.xcscheme" in identity,
                "Actual original generated project and scheme are required")
        projects.append((identity, project["directories"]))
    require(projects[0] == projects[1], "Generated UI files or directory modes changed during compilation")
    custody.read(generated["originalUICopy"])
    result["generatedUI"] = {"generatorSHA256": UI_GENERATOR_SHA,
        "wholeBeforeAfterEqual": True, "originalDescriptorAppBinding": "UNBOUND_BY_ORIGINAL_GENERATOR",
        "relocatedRunnerMustBindAdmittedApp": True}
    return result

def native_and_generated(custody, contract, receipt, effective, runtime):
    manifest_raw = custody.read(contract["native"]["sourceManifest"], 2 * MIB)
    require(digest(manifest_raw) == NATIVE_SHA == receipt["nativeSourceManifestSHA256"],
            "Current 5,133-source manifest differs")
    bridge_raw = custody.read(contract["app"]["committedBridge"])
    require(digest(bridge_raw) == BRIDGE_SHA == effective["files"][BRIDGE_PATH]["sha256"],
            "Actual committed current runtime profile differs")
    native = custody.json(receipt["currentNativeInputAdmission"])
    require(native["schema"] == "pinkha-current-hosted-app-native-input-admission-v1"
            and native["status"] == "PASS_CURRENT_TWO_ARM_ORIGINALS_AND_CONSUMER_IDENTITY_NOT_RUNTIME_ACCEPTANCE"
            and native["currentNativeProduct"] == receipt["currentNativeProduct"]
            and native["sourceManifest"]["sha256"] == NATIVE_SHA
            and native["testsExecutedNow"] == 0
            and native["x86_64SimulatorAccepted"] is False and native["InvocationLinked"] is False
            and native["currentNativeHTTPAccepted"] is False and native["applicationAcceptanceClaimed"] is False,
            "Current native build/admission scope differs")
    product = custody.json(receipt["currentNativeProduct"])
    require(product["schema"] == "pinkha-current-hosted-two-arm-native-products-v1"
            and product["sourceManifestSHA256"] == NATIVE_SHA
            and product["architectures"] == {"iphoneos": ["arm64"], "iphonesimulator": ["arm64"]}
            and product["inputFrameworksUnchanged"] is True
            and product["originalCollectionsBefore"] == product["originalCollectionsAfter"]
            and product["currentNativeHTTPAcceptance"] is False
            and product["x86_64SimulatorBuilt"] is False and product["generatedInvocationLinked"] is False
            and product["applicationAcceptanceClaimed"] is False,
            "Actual current two-ARM product identity differs")
    require(product["archive"]["sha256"] == contract["native"]["frameworkArchiveSHA256"]
            and product["frameworkInventory"]["sha256"] == contract["native"]["frameworkInventorySHA256"]
            and product["sameRun"] == contract["native"]["sameRun"],
            "The App used another original native assembly")
    inventory = custody.json(native["frameworkInventory"])
    require(digest(custody.read(native["frameworkInventory"])) == product["frameworkInventory"]["sha256"],
            "Whole original native inventory differs")
    inputs = {}
    for kind in ("device", "simulator"):
        phase = native["phases"]["native-" + kind]
        inputs[kind] = {"receipt": custody.read(phase["receipt"]),
            "command": custody.read(phase["bindCommand"]), "log": custody.read(phase["bindLog"], 64 * MIB),
            "expectedReceiptSHA256": product["slices"][kind]["receipt"]["sha256"],
            "expectedCommandSHA256": product["slices"][kind]["command"]["sha256"]}
    identity = runtime.qualify_application(manifest_raw, json.loads(manifest_raw)["runtimeBuildDate"],
                                           bridge_raw, inputs)
    require(identity == native["nativeIdentity"] == receipt["nativeIdentity"]
            and identity["identity"] == product["runtimeIdentity"],
            "Original 780 consumer/linker identity join differs")
    for kind in ("device", "simulator"):
        require(identity["slices"][kind]["binarySHA256"] == product["slices"][kind]["library"]["sha256"]
                and identity["slices"][kind]["binaryBytes"] == product["slices"][kind]["library"]["bytes"],
                "Original native slice bytes differ")
    generated_refs = receipt["currentGeneratedSwift"]
    require(set(generated_refs) == {"receipt", "generatedSourceMap", "phaseClosure", "jobReceipt", "admission"},
            "Current split-origin Swift references differ")
    admission = custody.json(generated_refs["admission"])
    gen = custody.json(generated_refs["receipt"])
    phase = custody.json(generated_refs["phaseClosure"])
    job = custody.json(generated_refs["jobReceipt"])
    mapping = custody.json(generated_refs["generatedSourceMap"], 16 * MIB)
    require(admission["schema"] == "pinkha-current-hosted-app-generated-swift-admission-v1"
            and admission["status"] == "PASS_GENUINE_GENERATED_SOURCE_AND_COMMITTED_SELECTION_NOT_NATIVE_LINK"
            and admission["sourceManifestSHA256"] == NATIVE_SHA
            and admission["currentAppSourceCommit"] == admission["sourceCommit"] == receipt["sourceCommit"]
            and admission["currentAppSourceTree"] == receipt["sourceTree"]
            and admission["protectedCurrentCount"] == 19
            and admission["allOriginalGeneratorRowsRetained"] is True
            and admission["sourceModifiedByThisReader"] is False
            and admission["genuineGeneratorProtectedRowsNormalized"] is False
            and admission["testsExecutedNow"] == 0 and admission["InvocationNativeLink"] is False
            and admission["applicationAcceptanceClaimed"] is False,
            "Current generated source/adoption admission differs")
    require(gen["status"] == "PASS_REUSED_ORIGINAL_SWIFT_GENERATION_AND_CURRENT_PROTOCOL_TYPECHECK"
            and phase["status"] == "PASS_PRIOR_GENERATION_AND_CURRENT_PROTOCOL_TYPECHECK_NOT_NATIVE_LINK"
            and job["status"] == "PASS_PRIOR_GENERATION_CURRENT_TYPECHECK_SOURCE_ONLY_NO_NATIVE_COMPILER"
            and gen["allKnownGroupsClosed"] is phase["allKnownGroupsClosed"] is job["allKnownGroupsClosed"] is True
            and gen["sourceGenerationInvoked"] is phase["sourceGenerationInvoked"] is job["sourceGenerationInvoked"] is False
            and gen["generatorInvocationsInCurrentContinuation"] == admission["generatorInvocationsInCurrentContinuation"] == 0
            and gen["generatedMessageTypecheckPassed"] is True
            and phase["sameRunGenerationClaimed"] is False
            and job["genuineGenerationReused"] is True
            and job["originalGenerationRunId"] == "46315551150"
            and str(job["currentTypecheckRunId"]) == str(phase["actualTypecheckRunId"])
                == str(admission["actualTypecheckRunID"]) == str(contract["swift"]["actualTypecheckRunID"]),
            "Earlier failed generation and fresh typecheck origins were conflated")
    if contract["app"].get("sourceMode") == "application-v1":
        # The old typecheck is retained source provenance. Only the independently
        # authenticated current Application receipt can establish its new compile.
        require(gen["generationOrigin"] == phase["generationOrigin"] == admission["generationOrigin"]
                and gen["completedGeneration"] == phase["completedGeneration"]
                and gen["sourceManifestSHA256"] == phase["sourceManifestSHA256"] == job["sourceManifestSHA256"] == NATIVE_SHA
                and gen["toolchain"]["xcode"].strip() == "Xcode 27.0\nBuild version 27A266a"
                and gen["toolchain"]["swift"] == HISTORICAL_SWIFT,
                "Literal historical 27.0 generation/typecheck source provenance differs")
        reference = receipt["currentToolchain"]
        require(reference["path"] == contract["app"]["originalEvidenceRoot"] + "/application-toolchain.json",
                "This Application run's original toolchain record is required")
        observed = custody.json(reference, 65536)
        require(observed["schema"] == "pinkha-actual-application-toolchain-v1"
                and observed["status"] == "PASS_ACTUAL_SELECTED_TOOLCHAIN_NOT_COMPILATION"
                and observed["sourceCommit"] == receipt["sourceCommit"]
                and observed["workflowRun"] == receipt["workflowRun"]
                and observed["workflowAttempt"] == receipt["workflowAttempt"]
                and observed["developerDir"] == APPLICATION_TOOLCHAIN["developerDir"]
                and observed["xcode"] == receipt["toolchain"]["xcode"] == APPLICATION_TOOLCHAIN["xcodeVersion"]
                and observed["swift"] == observed["swiftc"] == receipt["toolchain"]["swift"] == APPLICATION_TOOLCHAIN["swiftVersion"]
                and observed["physicalToolsInSelectedDeveloper"] is True
                and observed["sdk"]["physicalPathInSelectedDeveloper"] is True,
                "Independent current 27.2 Application compiler provenance differs")
        require(admission["compilerScope"] == {
            "historicalGenerationAndTypecheck": {
                "status": "SOURCE_PROVENANCE_REUSED", "toolchain": gen["toolchain"],
                "typecheckRunId": str(contract["swift"]["actualTypecheckRunID"]),
                "acceptanceOnConsumerCompilerClaimed": False},
            "currentApplicationCompiler": {
                "status": "IDENTITY_OBSERVED_FULL_APP_COMPILATION_PENDING", "observation": reference,
                "generatedSourceBytesAndDependenciesChanged": False, "historicalTypecheckRecredited": False,
                "generatorInvocations": 0}},
            "Original generation-admission scope cannot become new-compiler typecheck acceptance")
    else:
        require(gen["generationOrigin"] == phase["generationOrigin"] == admission["generationOrigin"]
                and gen["completedGeneration"] == phase["completedGeneration"]
                and gen["sourceManifestSHA256"] == phase["sourceManifestSHA256"] == job["sourceManifestSHA256"] == NATIVE_SHA
                and gen["toolchain"]["xcode"].strip() == receipt["toolchain"]["xcode"].strip()
                and gen["toolchain"]["swift"] == receipt["toolchain"]["swift"],
                "Genuine generation/typecheck/App compiler identity differs")
    for key in ("receipt", "generatedSourceMap", "phaseClosure", "jobReceipt"):
        require(generated_refs[key] == admission["originals"][key], "Swift retained original reference differs")
    for key, reference in admission["originals"].items():
        custody.read(reference, 32 * MIB, keep=False)
    selected = admission["committedSelection"]
    protected = selected["protectedCurrentSourcePaths"]
    require(len(protected) == len(set(protected)) == 19
            and selected["protectedCurrentCount"] == 19
            and selected["selectedSourceCount"] == admission["selectedSourceCount"]
                == len(selected["selectedSource"]) == len(mapping["selectedSource"])
            and selected["originalGeneratorRowsUnmodified"] is True
            and selected["checkoutAdoptedByThisReader"] is False,
            "Complete genuine selected/protected source membership differs")
    mapped = {}
    for row in mapping["selectedSource"]:
        name = relative(row["relativePath"])
        require(name not in mapped, "Repeated original generated selection")
        mapped[name] = row
    require(set(mapped) == set(selected["selectedSource"]) and set(protected) <= set(mapped),
            "Committed/generated membership was reduced")
    follower = admission["runtimeProfileFollower"]
    require(follower == selected["runtimeProfileFollower"]
            and follower["repositoryPath"] == BRIDGE_PATH
            and follower["helperSHA256"] == RUNTIME_SHA and follower["sourceManifestSHA256"] == NATIVE_SHA,
            "Only the separately reviewed 780 runtime-profile follower is permitted")
    old_bridge = custody.read(follower["before"])
    new_bridge = custody.read(follower["after"])
    require(new_bridge == bridge_raw
            and runtime.replacing_swift_profile(old_bridge, identity["identity"]) == bridge_raw
            and mapped[BRIDGE_PATH]["sha256"] == digest(old_bridge)
            and mapped[BRIDGE_PATH]["selection"] == "PRESERVE_CURRENT_WHOLE_BYTES",
            "The genuine protected bridge map was rewritten or an extra source edit was admitted")
    for name, row in selected["selectedSource"].items():
        expected = effective["files"].get(name)
        require(expected == {key: row[key] for key in ("bytes", "sha256")},
                "Selected generated source is not an actual effective compiler input")
        original = mapped[name]
        require(row["generationSelection"] == original["selection"]
                and row["mode"] == (int(original["mode"], 8) & 0o7777 if isinstance(original["mode"], str) else original["mode"]),
                "Selected generator mode/selection differs")
        if name != BRIDGE_PATH:
            require(expected == {key: original[key] for key in ("bytes", "sha256")},
                    "Generated effective source differs outside the single reviewed profile")
        if name in protected:
            require(original["selection"] == "PRESERVE_CURRENT_WHOLE_BYTES",
                    "A protected source was replaced with generated output")
    return {"nativeIdentity": identity, "nativeProduct": receipt["currentNativeProduct"],
        "nativeFrameworkInventoryEntries": len(inventory), "nativeSameRun": product["sameRun"],
        "generatedSwift": {"actualTypecheckRunID": admission["actualTypecheckRunID"],
            "generationOrigin": admission["generationOrigin"], "selectedSourceCount": len(mapped),
            "protectedCurrentCount": 19, "runtimeProfileFollower": follower,
            **({"compilerScope": admission["compilerScope"]} if contract["app"].get("sourceMode") == "application-v1" else {})},
        "nativeHTTPAcceptanceReused": False, "InvocationNativeLinkClaimed": False}

def sdk_materialization(custody, receipt, contract, command_root):
    value = custody.json(receipt["currentSDKMaterialization"])
    require(value["schema"] == "pinkha-current-hosted-canonical-sdk-import-v1"
            and value["status"] == "PASS_ORIGINAL_IMPORTER_CURRENT_SOURCE_NOT_PRODUCT_ACCEPTANCE"
            and value["revision"] == receipt["sdkRevision"] == SDK_COMMIT
            and value["sourceFiles"] == 1025
            and value["marker"]["sha256"] == receipt["sdkMarkerSHA256"] == SDK_MARKER
            and value["sourcePin"]["sha256"] == SDK_SOURCE_SHA
            and value["originalImporter"]["sha256"] == SDK_IMPORTER_SHA
            and value["sdkProductAcceptanceClaimed"] is False and value["testsExecuted"] == 0,
            "Genuine complete canonical current import identity differs")
    source_root = contract["app"]["originalSourceRoot"]
    require(value["sourcePin"]["path"] == source_root + "/Tools/Hanlin/source.json"
            and value["originalImporter"]["path"] == source_root + "/Tools/Hanlin/prepare_sdk.py"
            and value["marker"]["path"] == source_root + "/Dependencies/Hanlin/.pinkha-source.json",
            "Original importer/source/marker paths differ")
    for name, expected in (("sourcePin", SDK_SOURCE_SHA), ("originalImporter", SDK_IMPORTER_SHA)):
        # These whole bodies are independent primary source witnesses, not
        # falsely described as copies retained by the current App builder.
        witness = contract["sdk"]["primaryWitnesses"][name]
        require(witness["sha256"] == expected and digest(custody.read(witness)) == expected,
                "Primary original import witness differs")
    materialize = command(custody, receipt, "sdk-materialize", command_root)
    require(materialize["argv"][-1] == source_root + "/Tools/Hanlin/prepare_sdk.py"
            and value["originalCommand"]["path"] == command_root + "/commands/sdk-materialize/result.json"
            and value["originalLog"]["sha256"] == materialize["logSHA256"],
            "Actual original canonical import command differs")
    for stage in ("before", "after-resolve", "after-app", "after-ui"):
        row = command(custody, receipt, "sdk-check-" + stage, command_root)
        require(row["argv"][-2:] == [source_root + "/Tools/Hanlin/prepare_sdk.py", "--check"],
                "Original complete canonical import check was replaced")
    original_raw = custody.read(contract["sdk"]["originalPhysicalMap"])
    require(digest(original_raw) == SDK_MAP_SHA
            and git_blob(original_raw) == "39a3f7a0cd314a45e3e85d617052da751cee4d3d",
            "Whole original actually imported 2ae map differs")
    original = json.loads(original_raw)
    require(original["revision"] == SDK_COMMIT and original["markerSHA256"] == SDK_MARKER
            and original["files"] == len(original["fileSHA256"]) == 1025
            and original["logicalBytes"] == 42061885, "Original full SDK map scope differs")
    return original, {"revision": SDK_COMMIT, "files": 1025, "markerSHA256": SDK_MARKER,
        "originalPhysicalMap": contract["sdk"]["originalPhysicalMap"], "genuineImportAndFourChecks": True,
        "newPhysicalSDKSnapshotInAppEvidenceClaimed": False,
        "wholeMarkerCopyInAppEvidenceClaimed": False,
        "sourcePinAndImporterWitnessOrigin": "INDEPENDENT_PRIMARY_GIT_BODIES"}

def companion_repository_selection(custody, cfg, binding):
    """Reuse the exact producer's pure source join; do not run its preparation."""
    import types
    approved_raw = custody.read(cfg["approvedCompositionSpecification"], 2 * MIB)
    require(len(approved_raw) == 1473281
            and digest(approved_raw) == "b1dc5236ad9c81bb522ab889a462c58beb2fac57487b97cf7c342a1dbbc8c6e9"
            and git_blob(approved_raw) == "b6d1d210b265cd4e300e2898a0958928b5a97346",
            "Exact reviewed fixture-source and six-pin specification required")
    approved = json.loads(approved_raw)
    executed_ref = cfg["executedCompositionSpecification"]
    executed_raw = custody.read(executed_ref, 2 * MIB)
    inactive = b'  "ready": false,\n'
    active = b'  "ready": true,\n'
    require(len(executed_raw) == 1473280
            and digest(executed_raw) == "15b65b5a2394a6f871121c3e5d87b278bc5369e83793eb65fb404e3c2ee71719"
            and git_blob(executed_raw) == "c12d720103449bb5335e746a6f1a2f8029bd8c03"
            and approved_raw.count(inactive) == 1
            and executed_raw == approved_raw.replace(inactive, active, 1)
            and executed_ref["sourceCommit"] == binding["source"]["commit"] == cfg["source"]["commit"],
            "Actual activated specification is not the exact reviewed one-boolean successor")
    executed_spec = {"bytes": len(executed_raw), "sha256": digest(executed_raw),
        "gitBlob": git_blob(executed_raw), "mode": "100644"}
    reference = cfg["preparationSourceHelper"]
    helper_raw = custody.read(reference, MIB)
    require(len(helper_raw) == 73198
            and digest(helper_raw) == "b03c6279122efe2ea31968dbee4e84f446a0b3c967b10a99f201b3e0f79f2386"
            and git_blob(helper_raw) == "b2dae74212c8e0e6d5970afee166dcf1b920edcb",
            "The whole original producer source-join helper differs")
    module = types.ModuleType("qualified_hanlin_family_source_join")
    module.__file__ = str(custody.local(reference))
    # Execute the authenticated bytes, not a second mutable filesystem read.
    # This name does not enter the original helper's __main__ runtime route.
    exec(compile(helper_raw, module.__file__, "exec"), module.__dict__)
    repository_join = module.fixture_source_selection(approved)
    module.join_family_preparation_source(binding["source"],
        approved["preparationEvidenceReuse"]["source"], approved,
        cfg["source"]["commit"])
    correction = approved["preparationEvidenceReuse"]["fixtureStartupCorrection"]
    family = approved["preparationEvidenceReuse"]["fixtureFamilyCorrection"]
    fixture = {**correction["fixture"], "after": family["fixture"]["after"]}
    historical_refs = {}
    historical_records = {}
    for name in ("restoreReceipt", "lifetimeReceipt", "lifetimeLog", "regressionLog"):
        record = correction["originals"][name]
        raw = record["body"].encode("utf-8")
        require(len(raw) == record["bytes"] and digest(raw) == record["sha256"]
                and git_blob(raw) == record["gitBlob"],
                "An original 63bc result body differs: " + name)
        historical_refs[name] = {key: record[key] for key in ("bytes", "sha256", "gitBlob")}
        if name.endswith("Receipt"):
            historical_records[name] = json.loads(raw)
    restore, failed = historical_records["restoreReceipt"], historical_records["lifetimeReceipt"]
    require(correction["origin"]["sourceCommit"] == "63bc8aa918cae7bf3ec0b6d2e6a868564afe39e5"
            and correction["origin"]["overall"] == correction["origin"]["lifetime"] == "FAIL"
            and correction["origin"]["paired"] == "NOT_RUN"
            and restore["status"] == "PASS_CURRENT_PREPARATION_REUSE"
            and restore["allKnownGroupsClosed"] is True and len(restore["commands"]) == 54
            and failed["status"] == "FAIL" and failed["allKnownGroupsClosed"] is True
            and correction["preservation"]["actualFiveStarts"] == 5
            and correction["preservation"]["actualFiveFailures"] == 5
            and correction["preservation"]["actualFivePasses"] == 0
            and correction["preservation"]["companionBuilt"] is False
            and correction["regressions"]["tests"] == len(correction["regressions"]["methods"]) == 4
            and correction["regressions"]["status"] == "ORIGINAL_63BC_EXECUTED_PASS_CURRENT_REUSE_ONLY",
            "Historical restoration, failed lifetime and absent product must stay distinct")
    history = {"origin": correction["origin"], "originals": historical_refs,
        "restoreCommands": 54, "originalRegressionPasses": 4,
        "originalFourRegressionStatus": correction["regressions"]["status"],
        "lifetimeStarts": 5, "lifetimeFailures": 5, "lifetimePasses": 0,
        "pairedBuilt": False, "historicalFailedRunPromoted": False,
        "currentAcceptanceDerivedFromHistoricalFailure": False}
    # Preserve aa992's one pass and four failures as a separate source-bound
    # historical observation. Its queued pass does not count toward the changed
    # systemLarge fixture. The actual current focused receipt is required below.
    outcomes = family["actualOutcomes"]
    require(family["origin"]["sourceCommit"] == "aa992d9685af97c45ab15891eed3f6ea3d17293a"
            and family["origin"]["sourceTree"] == "de81f1ca3f00653607129fdce34175b1f85f4275"
            and family["origin"]["overall"] == family["origin"]["lifetime"] == "FAIL"
            and family["origin"]["paired"] == "NOT_RUN"
            and outcomes["restoreCommands"] == 54 and outcomes["restoreAllKnownGroupsClosed"] is True
            and outcomes["lifetimeCommands"] == 3 and outcomes["lifetimeAllKnownGroupsClosed"] is True
            and outcomes["methodsStarted"] == 5 and outcomes["methodsPassed"] == 1
            and outcomes["methodsFailed"] == 4 and outcomes["issues"] == 7
            and outcomes["passedMethod"] == "scriptWidgetCancellationRejectsQueuedPreparationBeforeSideEffects"
            and outcomes["queuedPassReusedForSuccessor"] is False
            and outcomes["necessaryCurrentMethods"] == 5
            and outcomes["companionBuilt"] is False
            and repository_join["previousSelected"] == {**family["fixture"]["before"], "mode": fixture["mode"]}
            and repository_join["compiledFamily"] == family["fixture"]["compiledFamily"] == "systemLarge",
            "Historical family-fixture outcomes cannot become current acceptance")
    history["familyPredecessor"] = {
        "origin": family["origin"], "actualOutcomes": outcomes,
        "originals": family["originals"],
        "referenceAuthority": "EXACT_WHOLE_REVIEWED_COMPOSITION_SPECIFICATION",
        "originalArtifactReadAgain": False, "queuedPassReused": False,
        "currentAcceptanceDerivedFromHistoricalFailure": False}
    return approved, repository_join, fixture, history, executed_spec

def companion(custody, contract, imported, owner):
    cfg = contract["companion"]
    source = cfg["source"]
    origin = artifact_origin(custody, cfg["artifactOrigin"], source["commit"], allow_failure=True)
    manifest = custody.json(cfg["manifest"], 32 * MIB)
    require(manifest["schema_version"] == 1 and manifest["producer_origin"] == "paired-product"
            and manifest["execution_origin"] == "github-actions"
            and manifest["producer_sha"] == source["commit"]
            and str(manifest["run_id"]) == origin["runID"]
            and manifest["bundle_id"] == "com.itorah.hanlinminiapps"
            and manifest["architecture"] == "arm64" and manifest["build_status"] == "EXECUTED_PASS"
            and manifest["standalone_native_acceptance"] == "NOT_RUN_BY_THIS_PAIRED_EXPORT",
            "A genuine current paired MiniApps build is required")
    paired = manifest["paired_origin"]
    require(paired["kind"] == "paired-product" and paired["standaloneNativeReceiptSynthesized"] is False,
            "No standalone receipt adaptation is permitted")
    binding = custody.json(paired["binding"])
    require(binding["schemaVersion"] == 1 and binding["originKind"] == "paired-product"
            and str(binding["runID"]) == origin["runID"] and int(binding["runAttempt"]) == origin["attempt"]
            and binding["source"]["commit"] == source["commit"] and binding["source"]["tree"] == source["tree"]
            and binding["sourceBefore"] == paired["sourceBefore"]
            and binding["sourceAfter"] == paired["sourceAfter"]
            and binding["pairedOwnerCommand"] == paired["pairedOwnerCommand"],
            "Actual paired build/source/run binding differs")
    original = custody.json(paired["pairedReceipt"])
    require(original["sha"] == source["commit"] and original["test_scope"] == "cross_product"
            and original["mini_build"] == "EXECUTED_PASS"
            and original["status"] == paired["pairedAggregateStatus"] == manifest["native_acceptance_status"]
            and original["ui"] == paired["pairedUIStatus"]
            and original.get("summary") == paired["pairedSummary"],
            "Original paired outcome was rewritten")
    require(custody.read(cfg["buildReceipt"]) == custody.read(paired["pairedReceipt"])
            and cfg["buildReceipt"]["sha256"] == manifest["build_receipt_sha256"],
            "Frozen build receipt is not the literal paired original")
    owned = custody.json(paired["pairedOwnerCommand"])
    require(owned["closed"] is True and owned["signals"] == []
            and owned["argv"] == ["python3", "Scripts/ProductSplit/run_paired_acceptance.py"]
            and owned["exitCode"] in (0, 1), "Actual original paired process closure differs")
    if owned["exitCode"] == 0:
        require(original["status"] == original["ui"] == "EXECUTED_PASS"
                and original["summary"]["passedTests"] == 3
                and original["summary"].get("failedTests", 0) == original["summary"].get("skippedTests", 0) == 0,
                "Successful paired command lacks its actual three passes")
    else:
        require(original["status"] != "EXECUTED_PASS", "A failed paired owner was relabeled successful")
    commands = [json.loads(line) for line in custody.read(paired["commands"], 8 * MIB).splitlines() if line.strip()]
    events = [json.loads(line) for line in custody.read(paired["commandEvents"], 32 * MIB).splitlines() if line.strip()]
    builds = [row for row in commands if row.get("log") == "mini-build.log"]
    terminals = [row for row in events if row.get("log") == "mini-build.log" and row.get("completion_recorded") is True]
    require(len(builds) == len(terminals) == 1 and builds[0] == paired["miniBuild"]
            and terminals[0] == paired["miniBuildTerminal"], "Original Mini build event is ambiguous")
    build, terminal = builds[0], terminals[0]
    require(build["exit"] == terminal["exit"] == terminal["observed_returncode"] == 0
            and terminal["status"] == "completed"
            and terminal["command_id"] == original["build_commands"]["mini_build"]["command_id"]
            and terminal["argv"] == build["argv"], "Actual Mini compiler did not finish successfully")
    expected_argv = ["xcodebuild", "-project", "AI_HLY.xcodeproj",
        "-destination", "platform=iOS Simulator,id=" + original["simulator"],
        "-parallel-testing-enabled", "NO", "-derivedDataPath", cfg["originalDerivedData"],
        "-clonedSourcePackagesDirPath", cfg["originalSourceRoot"] + "/build/SourcePackages",
        "-skipPackagePluginValidation", "-skipMacroValidation",
        "CODE_SIGNING_ALLOWED=YES", "CODE_SIGNING_REQUIRED=YES", "CODE_SIGN_IDENTITY=-",
        "-scheme", "HanlinMiniApps", "build", "-resultBundlePath", cfg["originalPairedEvidence"] + "/MiniBuild.xcresult"]
    require(build["argv"] == expected_argv, "The original paired MiniApps compiler command changed")
    require(cfg["buildLog"]["sha256"] == build["sha256"] == manifest["build_log_sha256"],
            "Original successful Mini build log differs")
    custody.read(cfg["buildLog"], 512 * MIB, keep=False)
    source_identity = custody.json(manifest["source_identity_record"], 32 * MIB)
    require(source_identity == manifest["source_identity"]
            and source_identity["commit"] == source["commit"] and source_identity["tree"] == source["tree"]
            and source_identity["originKind"] == "paired-product", "Whole actual compiler source identity differs")
    before = custody.json(paired["sourceBefore"], 32 * MIB)
    after = custody.json(paired["sourceAfter"], 32 * MIB)
    require(before["head"] == after["head"] == source["commit"]
            and before["count"] == after["count"] == len(before["rows"]) == len(after["rows"])
            and set(before["rows"]) == set(after["rows"])
            and before["generatedOverrides"] == after["generatedOverrides"] == source_identity["generatedOverrides"]
            and before["generatedInputIdentities"] == after["generatedInputIdentities"]
                == source_identity["generatedInputIdentities"]
            and before["resolvedXcodeLock"] == after["resolvedXcodeLock"]
                == source_identity["resolvedXcodeLock"] == binding["resolvedLock"],
            "Effective generated source/lock identity changed during the paired build")
    identity_keys = ("bytes", "sha256", "gitBlob", "mode")
    for name, row in before["rows"].items():
        require({key: row[key] for key in identity_keys}
                == {key: after["rows"][name][key] for key in identity_keys}
                and source_identity["tracked_file_sha256"][name] == row["sha256"],
                "Paired compilation source changed: " + name)
    require(set(source_identity["tracked_file_sha256"]) == set(before["rows"]),
            "Compiled paired source identity omitted an input")
    sdk = manifest["complete_sdk_inputs"]
    require(sdk == source_identity["completeSDK"] and sdk["files"] == len(sdk["rows"]) == 1025
            and set(sdk["rows"]) == set(imported["fileSHA256"])
            and sdk["consumerRevision"] == SDK_COMMIT and sdk["consumerMarkerSHA256"] == SDK_MARKER
            and sdk["consumerOriginal"]["sha256"] == SDK_MAP_SHA
            and sdk["consumerOriginal"]["gitBlob"] == "39a3f7a0cd314a45e3e85d617052da751cee4d3d"
            and sdk["productionAndResourceDifferences"] == [], "Complete compiled SDK/import join differs")
    reuse = None
    if cfg.get("lifetimeAcceptanceMode", "current-five-v1") == "reused-unmodified-five-v1":
        reuse = load_control(contract["controls"]["sourceAdmissions"]["reusedFive"],
            COMPANION_REUSE_SHA, "current_original_five_reuse_admission", custody.pulse)
        approved, repository_join, fixture, history, executed_spec = reuse.repository_selection(custody, cfg, binding)
    else:
        approved, repository_join, fixture, history, executed_spec = companion_repository_selection(custody, cfg, binding)
    spec_path = "Scripts/ProductSplit/sdk_mini_composition_inputs.json"
    require({key: before["rows"][spec_path][key] for key in identity_keys} == executed_spec
            and {key: after["rows"][spec_path][key] for key in identity_keys} == executed_spec,
            "Actual paired control input is not its exact approved ready-only specification successor")
    expected_fixture = {key: fixture[key] for key in ("path", "before", "after", "mode")}
    selected_rows = {row["path"]: row for row in approved["sharedSourceRows"]}
    require(sdk["repositorySourceComparison"] == repository_join
            and sdk["testFixtureDifference"] == expected_fixture
            and sdk["full1025EqualityClaimed"] is False
            and imported["fileSHA256"][fixture["path"]] == fixture["before"]["sha256"]
            and set(selected_rows) == set(sdk["rows"]),
            "The exact 1024-unchanged plus one test-only repository join differs")
    differences = []
    platform_lock = "Packages/HanlinPlatform/Package.resolved"
    for name, row in sdk["rows"].items():
        require(row == {key: before["rows"][name][key] for key in identity_keys},
                "Actual compiled SDK row differs from its complete pre/post snapshots")
        if name != platform_lock:
            require({key: row[key] for key in ("bytes", "gitBlob", "mode")}
                    == {key: selected_rows[name][key] for key in ("bytes", "gitBlob", "mode")},
                    "Compiled SDK repository selection differs: " + name)
        if row["sha256"] != imported["fileSHA256"][name]:
            differences.append(name)
    require(fixture["path"] in differences
            and sorted(differences) == sdk["differencePaths"]
            and set(differences) <= {platform_lock, fixture["path"]}
            and sdk["onlyPermittedDifferences"] == sorted([platform_lock, fixture["path"]])
            and sdk["rows"][fixture["path"]] == {**fixture["after"], "mode": fixture["mode"]}
            and sdk["physicalRowsDifferentFromImported"] == len(differences)
            and sdk["physicalRowsEqualToImported"] == 1025 - len(differences)
            and sdk["logicalBytes"] == sum(row["bytes"] for row in sdk["rows"].values()),
            "Unapproved compiled SDK source/resource drift or false equality claim")
    lock_raw = custody.read(sdk["genuineFocusedLock"])
    lock = json.loads(lock_raw)
    pins = approved["lifetimePackage"]["resolvedPins"]
    require(len(lock["pins"]) == len(pins) == 6
            and {row["identity"]: row for row in lock["pins"]} == {row["identity"]: row for row in pins}
            and sdk["rows"][platform_lock] == {"bytes": len(lock_raw), "sha256": digest(lock_raw),
                "gitBlob": git_blob(lock_raw), "mode": "100644"}, "Genuine focused Platform lock differs")
    focused = custody.json(sdk["focusedReceipt"])
    focused_proof = None
    if reuse is not None:
        focused_proof = reuse.focused_acceptance(custody, cfg, binding, sdk, approved, before, after, focused)
    else:
        require(focused["status"] == "PASS_CURRENT_FIVE_LIFETIME_METHODS"
                and focused["allKnownGroupsClosed"] is True
                and focused["lifetime"]["source"] == binding["source"]
                and focused["lifetime"]["packageLockAfter"] == sdk["genuineFocusedLock"],
                "Current fixture/lock differences lack their actual focused resolver and five passes")
    require(cfg["archive"]["sha256"] == manifest["archive_sha256"], "Original companion archive identity differs")
    custody.read(cfg["archive"], cfg["archive"]["bytes"], keep=False)
    app = physical(cfg["appRoot"], directory=True)
    complete = owner.inventory(app)
    exporter_view = {name: {key: value for key, value in row.items()
                           if not (row["kind"] == "symlink" and key == "mode")}
                     for name, row in complete.items()}
    require(exporter_view == manifest["app_files"],
            "Whole built companion inventory differs from the original exporter")
    info = plistlib.loads((app / "Info.plist").read_bytes())
    executable = info.get("CFBundleExecutable")
    require(isinstance(executable, str) and Path(executable).name == executable
            and info["CFBundleIdentifier"] == "com.itorah.hanlinminiapps"
            and "iPhoneSimulator" in info["CFBundleSupportedPlatforms"]
            and executable == manifest["executable_name"]
            and complete[executable]["sha256"] == manifest["executable_sha256"],
            "Actual companion bundle/executable differs")
    with (app / executable).open("rb") as stream:
        header = stream.read(32)
    require(len(header) == 32 and header[:8] == b"\xcf\xfa\xed\xfe\x0c\x00\x00\x01"
            and paired["executableArchitecture"]["headerSHA256"] == digest(header),
            "Actual companion ARM64 architecture differs")
    require(manifest["codesign_verification"]["status"] == "EXECUTED_PASS"
            and manifest["codesign_verification"]["log_sha256"] == cfg["signatureLog"]["sha256"],
            "Original complete companion signature check is absent")
    custody.read(cfg["signatureLog"])
    return {"app": app, "inventory": complete, "manifest": manifest,
        "sourceBefore": before, "sourceAfter": after, "binding": binding,
        "proof": {"origin": origin, "producerOrigin": "paired-product",
            "actualMiniBuild": "EXECUTED_PASS", "originalPairedAggregateStatus": original["status"],
            "originalPairedUIStatus": original["ui"], "originalPairedOwnerExitCode": owned["exitCode"],
            "compiledSDKRows": 1025, "productionAndResourceDifferences": [],
            "repositorySourceComparison": repository_join,
            "approvedSpecification": cfg["approvedCompositionSpecification"],
            "executedSpecification": {**executed_spec, "sourceCommit": source["commit"]},
            "specificationActivationDelta": "EXACT_READY_FALSE_TO_TRUE_ONLY",
            "inactiveApprovedSpecificationClaimedExecuted": False,
            "testFixtureDifference": expected_fixture, "physicalDifferencePaths": sorted(differences),
            "physicalRowsEqualToImported": sdk["physicalRowsEqualToImported"],
            "physicalRowsDifferentFromImported": sdk["physicalRowsDifferentFromImported"],
            "full1025EqualityClaimed": False,
            "genuinePlatformLockDifferencePaths": [name for name in differences if name == platform_lock],
            "historicalFixtureFailure": history,
            "focusedAcceptance": focused_proof,
            "pairedUIAcceptanceReclassified": False, "standaloneNativeAcceptanceClaimed": False}}

def verify_fixture_source(admitted, source_root):
    """Bind the original runtime fixtures to their exact admitted SDK source mode."""
    contract, custody = admitted["contract"], admitted["custody"]
    source_root = physical(source_root, directory=True)
    historical = source_root / "Tools/Hanlin/source.json"
    require(digest(stable_read(historical, {"bytes": historical.stat().st_size, "sha256": SDK_SOURCE_SHA},
                               custody.pulse, MIB)) == SDK_SOURCE_SHA,
            "Original packages source declaration changed")
    if contract["app"].get("sourceMode", "packages-v1") == "application-v1":
        reference = contract["app"]["application"]["sourceContract"]
        expected = custody.read(reference, 4 * MIB)
        candidate = source_root / "Tools/Hanlin/application-source.json"
        require(stable_read(candidate, {"bytes": len(expected), "sha256": digest(expected)},
                            custody.pulse, 4 * MIB) == expected,
                "Runtime fixture checkout does not carry the actual compiled Application contract")


def admit(contract_path, expected_sha, pulse):
    path = physical(contract_path)
    raw = stable_read(path, {"bytes": path.stat().st_size, "sha256": expected_sha}, pulse, 32 * MIB)
    contract = json.loads(raw)
    require(contract["schema"] == SCHEMA and contract["ready"] is True
            and contract["methods"] == [list(row) for row in METHODS],
            "Exact reviewed ready eight-method contract is required")
    require(contract["execution"]["builds"] == 0
            and contract["execution"]["sourceMutation"] is False
            and contract["execution"]["callbackDrivenAccountSelection"] is False,
            "Only the reviewed prebuilt/runtime scope is admitted")
    custody = Originals(contract, pulse)
    owner = load_control(contract["controls"]["owner"], OWNER_SHA, "current_mounted_original73bb", pulse)
    runtime = load_control(contract["controls"]["runtime"], RUNTIME_SHA, "current_mounted_identity780", pulse)
    receipt = custody.json(contract["app"]["receipt"])
    source_mode = contract["app"].get("sourceMode", "packages-v1")
    require(source_mode in ("packages-v1", "application-v1"), "Explicit admitted SDK source mode required")
    reuse_mode = contract["companion"].get("lifetimeAcceptanceMode", "current-five-v1")
    require(reuse_mode in ("current-five-v1", "reused-unmodified-five-v1"), "Explicit focused acceptance origin required")
    extra = set()
    if source_mode == "application-v1":
        extra.update(("application", "applicationStageCustody"))
    if reuse_mode == "reused-unmodified-five-v1":
        extra.add("reusedFive")
    require(set(contract["controls"].get("sourceAdmissions", {})) == extra,
            "Exact transitive source-admission controls required")
    application = application_state = None
    if source_mode == "application-v1":
        application = load_control(contract["controls"]["sourceAdmissions"]["application"],
            APPLICATION_ADMISSION_SHA, "current_original_application_admission", pulse)
        application_state = application.begin(custody, contract, receipt, pulse, globals())
    else:
        require(receipt["status"] == APP_STATUS and receipt["controllerSHA256"] == APP_CALLER_SHA
                and receipt["testsExecuted"] == 0 and receipt["runtimeAcceptance"] is False
                and receipt["physicalDeviceAcceptance"] is False
                and receipt["sourceUnchanged"] is False
                and receipt["sourceFilesOtherThanResolvedLockUnchanged"] is True
                and receipt["effectiveCompilerInputsUnchanged"] is True,
                "Current original App/UI build receipt is required, without runtime credit")
        require(contract["app"]["builderSource"]["sha256"] == APP_CALLER_SHA
                and digest(custody.read(contract["app"]["builderSource"])) == APP_CALLER_SHA
                and contract["app"]["inputReaderSource"]["sha256"] == APP_READER_SHA
                and digest(custody.read(contract["app"]["inputReaderSource"])) == APP_READER_SHA,
                "The actual current builder/reader source differs")
    app_origin = artifact_origin(custody, contract["app"]["artifactOrigin"],
                                 contract["app"]["source"]["commit"], allow_failure=False)
    require(str(receipt["workflowRun"]) == app_origin["runID"]
            and int(receipt["workflowAttempt"]) == app_origin["attempt"]
            and receipt["workflowSourceCommit"] == receipt["sourceCommit"], "App workflow source/origin differs")
    require(receipt["workflowFile"]["sha256"] == contract["app"]["workflow"]["sha256"],
            "Actual reviewed App workflow differs")
    custody.read(contract["app"]["workflow"])
    command_root = contract["app"]["originalEvidenceRoot"]
    require(contract["app"]["receipt"]["path"] == command_root + "/receipt.json",
            "Actual build evidence root is not explicit")
    if source_mode == "application-v1":
        application.original_commands(custody, receipt, contract["app"], application_state, globals())
        before, effective, resolution = application.sources_and_graph(custody, contract, receipt,
                                                                       application_state, globals())
    else:
        labels = [row["name"] for row in receipt["commands"]]
        require(len(labels) == len(set(labels)) and 0 < len(labels) <= 1024,
                "Complete bounded unique original App command set required")
        for label in labels:
            row = command(custody, receipt, label, command_root)
            require(row["sourceCommit"] == receipt["sourceCommit"]
                    and row["cwd"] == contract["app"]["originalSourceRoot"], "Original command source identity differs")
        before, effective, resolution = source_and_resolution(custody, contract, receipt, command_root)
    modules = custody.json(receipt["currentModuleInputs"])
    require(modules["schema"] == "pinkha-current-hosted-app-module-inputs-v1"
            and modules["sourceCommit"] == receipt["sourceCommit"] and modules["moduleCount"] == 29
            and modules["moduleTrees"] == modules["expectedModuleTrees"] == contract["app"]["moduleTrees"]
            and len(modules["moduleTrees"]) == 29 and modules["testsExecuted"] == 0
            and modules["runtimeAcceptance"] is False, "Current complete 29-module compilation identity differs")
    compiler = compiler_inputs(custody, receipt, effective, command_root)
    native = native_and_generated(custody, contract, receipt, effective, runtime)
    if source_mode == "application-v1":
        imported, sdk = application.sdk_inputs(custody, contract, receipt, application_state, globals())
    else:
        imported, sdk = sdk_materialization(custody, receipt, contract, command_root)
    product_raw = custody.read(receipt["productsInventory"], 32 * MIB)
    product_rows = json.loads(product_raw)
    require(set(product_rows) == set(contract["app"]["products"]) == {"app-derived", "ui-derived"},
            "Both complete original product families are required")
    built = {}
    for role, record in product_rows.items():
        require(record["base"] == contract["app"]["originalRunRoot"] + "/" + role + "/Build/Products",
                "Original product role/path differs")
        selected = contract["app"]["products"][role]
        root = physical(selected["root"], directory=True)
        expected = {}
        for row in record["entries"]:
            name = relative(row["path"])
            require(name not in expected, "Repeated product inventory member")
            expected[name] = {key: value for key, value in row.items() if key != "path"}
        require(owner.inventory(root) == expected, "Complete original App/UI product content or modes differ")
        descriptor_name = relative(selected["descriptor"])
        descriptor = physical(root / descriptor_name)
        require(expected[descriptor_name]["kind"] == "file"
                and descriptor.name.endswith(".xctestrun"), "Actual original xctestrun is missing")
        built[role] = {"products": root, "originalProductsPath": record["base"],
            "inventory": expected, "copies": {}, "descriptor": descriptor,
            "descriptorRelativePath": descriptor_name, "rootMode": stat.S_IMODE(root.stat().st_mode)}
    require(receipt["productsArchive"] == contract["app"]["productsArchive"],
            "The complete original App/UI archive was replaced")
    custody.read(receipt["productsArchive"], receipt["productsArchive"]["bytes"], keep=False)
    app_relative = relative(contract["app"]["appRelativePath"])
    app = physical(built["app-derived"]["products"] / app_relative, directory=True)
    require(app.name.endswith(".app") and not app.name.endswith("-Runner.app"),
            "Actual original App bundle required")
    info = plistlib.loads((app / "Info.plist").read_bytes())
    require(info["CFBundleIdentifier"] == "io.anytype.app"
            and "iPhoneSimulator" in info["CFBundleSupportedPlatforms"], "Actual original App platform differs")
    producer = companion(custody, contract, imported, owner)
    compatibility = None
    if source_mode == "application-v1":
        compatibility = application.source_compatibility(custody, contract, receipt, application_state,
                                                         producer, globals())
    proof = {"schema": "pinkha-current-mounted-product-admission-v1",
        "status": "ADMITTED_CURRENT_ORIGINAL_PRODUCTS_NO_RUNTIME_ACCEPTANCE",
        "contractSHA256": expected_sha, "appOrigin": app_origin,
        "sourceCommit": receipt["sourceCommit"], "sourceTree": receipt["sourceTree"],
        "moduleTrees": modules["moduleTrees"], "sourceMode": source_mode,
        **({"applicationResolution": resolution, "sourceCompatibility": compatibility}
           if source_mode == "application-v1" else {"main56": resolution}),
        "compilerInputs": compiler, "nativeAndGenerated": native, "sdk": sdk,
        "companion": producer["proof"], "productsInventory": receipt["productsInventory"],
        "productArchivesRetained": True, "sourceAndReceiptJSONRewritten": False,
        "testsExecutedNow": 0, "allFinalMatrixAcceptanceClaimed": False}
    return {"contract": contract, "custody": custody, "owner": owner, "receipt": receipt,
            "before": before, "effective": effective, "built": built, "app": app,
            "companion": producer, "proof": proof}
