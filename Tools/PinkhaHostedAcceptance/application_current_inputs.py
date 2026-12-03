"""Admit actual current native and generated Swift originals for the full App build.

This module never compiles, executes a native product, selects an account, changes
source, or converts historical receipts. Its caller retains the original hosted
owner, deadlines, build flags, source checks and complete compiler/product custody.
"""
from __future__ import annotations

import hashlib
import io
import json
import os
from pathlib import Path, PurePosixPath
import re
import shutil
import stat
import tarfile
import time
import zipfile

MIB = 1024 ** 2
GIB = 1024 ** 3
MANIFEST_SHA = "49d16088d17372efa88a26c6415013e65fdc6dd8932331bf42c606fa81d73b35"
MODES_SHA = "3fd4ab804dbeaf0538deaa23a3bbe97b773edbca7d872461626628ea5e135239"
HEART_TREE = "dad635461d6f3b178e34ce89ebae585b2fc45167"
NATIVE_PREFIX = "Tools/AnyEngineValidation/w3_current_heart_native_hosted_20261129"
MANIFEST_PATH = NATIVE_PREFIX + "/inputs/current-manifest.json"
MODES_PATH = NATIVE_PREFIX + "/inputs/current-modes.json"
IDENTITY_SHA = "780bf72cf3c3671351261e25f8f7325f1853aea60e4d1e714e86bf925579aa48"
BRIDGE_PATH = "Modules/ProtobufMessages/Sources/PinkhaAnyEmbeddedBridge.swift"
BRIDGE_BEFORE_SHA = "061d3c976311b80560490a0bcee97cba56200adcd97a09987e60c05017559785"
BRIDGE_AFTER_SHA = "a10c42ed1ad21521b47ef45a4d1773fb1f62e0e1863918b2b92a616eae94d90e"
SWIFT_CALLER_SHA = "1aa54035f9bf1117a0e8479935d9f7a6d41183a4f20659a5fc22216d51ff6f3d"
SWIFT_COMPLETED_HELPER_SHA = "6f800c93a99abaf697dd493c5e6574d309ad34bc0fd92d7945f7292f34b145b1"
SWIFT_COMPLETED_SPEC_SHA = "5883ec4ecf61492ee95c369b80bc73d0a7a80031e33a7cf232fc3bf0864fb25f"
SWIFT_HELPER_SHA = "60c0f765960b43a7ccd3d487efe0aac089357f8b0b9dbb2ba2ecb62e93a8b124"
SWIFT_INPUTS_SHA = "31bec4d255db08119909bb8212ab91c1822314374358c99b24819fa102aa8ac3"
OWNER_SHA = "73bb6a4f6dde58faa723c38fddd322b6a6ff356fbbee44ecdeb949a77d358e1a"
SWIFT_CUSTODY_SHA = "b4068a581f2c30af7e185cc46f63832fb033fc8df08170612af4bfd124291837"
PHASES = ("native-materialize", "native-prepare", "native-simulator",
          "native-device", "native-assemble")
HISTORICAL_SWIFT = 'swift-driver version: 1.168.6 Apple Swift version 6.4 (swiftlang-6.4.0.34.1 clang-2100.3.34.1)\nTarget: arm64-apple-macosx27.0.0\n'
APPLICATION_SWIFT = 'swift-driver version: 1.168.6 Apple Swift version 6.4.2 (swiftlang-6.4.2.1.9 clang-2100.4.1.1)\nTarget: arm64-apple-macosx27.0.0\n'
SWIFT_LABELS = (
    "original-xcode-version", "original-swift-version", "original-swift-target",
    "original-generated-swift-typecheck",
)
SCOPES = (
    "Modules/ProtobufMessages/Sources/Protocol",
    "Modules/ProtobufMessages/Sources/Generated/CommandsInvocation",
    "Modules/ProtobufMessages/Sources/Generated/service+invocation.swift",
    "Modules/ProtobufMessages/Sources/Loc/Generated/Error+Localization.swift",
    "Modules/Services/Sources/Generated/BundledPropertyKey.swift",
    "Modules/Services/Sources/Generated/BundledPropertiesValueProvider.swift",
    "Modules/Services/Sources/Generated/BundledPropertyKey+SystemKeys.swift",
    "Modules/Services/Sources/Generated/BundledPropertyKey+internalKeys.swift",
    "Modules/Services/Sources/Generated/ObjectTypeUniqueKey+Bundled.swift",
)
MODULE_ROOTS = (
    "Modules/AnytypeCore",
    "Modules/AppTarget",
    "Modules/Assets",
    "Modules/AsyncTools",
    "Modules/DeepLinks",
    "Modules/DesignKit",
    "Modules/LayoutKit",
    "Modules/Loc",
    "Modules/Logger",
    "Modules/NotificationsCore",
    "Modules/PinkhaAnyEngine",
    "Modules/PinkhaAnyHanlin",
    "Modules/PinkhaAnyHost",
    "Modules/PinkhaAnyIntegration",
    "Modules/PinkhaAnyNative",
    "Modules/PinkhaAnyRuntime",
    "Modules/PinkhaAnyUI",
    "Modules/PinkhaEngineHost",
    "Modules/PinkhaHeart",
    "Modules/PinkhaHeartEngine",
    "Modules/PinkhaHeartNative",
    "Modules/PinkhaKit",
    "Modules/PinkhaSharing",
    "Modules/PinkhaTorahPresentation",
    "Modules/ProtobufMessages",
    "Modules/SecureService",
    "Modules/Services",
    "Modules/SharedContentManager",
    "Modules/StoredHashMacro",
)
API = None
SOURCE = EVIDENCE = None
RETAINED_BYTES = 0
MAX_RETAINED_BYTES = 96 * MIB
INPUT_DEADLINE = None


def configure(api):
    global API, SOURCE, EVIDENCE, RETAINED_BYTES, INPUT_DEADLINE
    API = api
    SOURCE, EVIDENCE = api["SOURCE"], api["EVIDENCE"]
    RETAINED_BYTES = 0
    INPUT_DEADLINE = min(api["DEADLINE"], time.monotonic() + 600)


def require(ok, reason):
    if not ok:
        raise ValueError(reason)


def pulse(role):
    API["remaining"]("current-input:" + role, limit=INPUT_DEADLINE)
    require(shutil.disk_usage(API["ROOT"]).free >= API["FLOOR"],
            "Original hosted live floor during current input admission")


def digest(raw):
    return hashlib.sha256(raw).hexdigest()


def decoded(raw):
    def pairs(items):
        result = {}
        for key, value in items:
            require(key not in result, "Duplicate JSON key in original evidence")
            result[key] = value
        return result
    return json.loads(raw, object_pairs_hook=pairs,
                      parse_constant=lambda value: (_ for _ in ()).throw(
                          ValueError("Nonfinite original JSON value")))


def relative(name):
    require(isinstance(name, str) and name and "\\" not in name and "\0" not in name,
            "Literal relative evidence member required")
    path = PurePosixPath(name)
    require(not path.is_absolute() and path.as_posix() == name
            and all(part not in ("", ".", "..") for part in name.split("/")),
            "Unsafe original evidence member")
    return name


def simple(ref):
    require(isinstance(ref, dict) and {"path", "bytes", "sha256"} <= set(ref)
            and isinstance(ref["path"], str) and type(ref["bytes"]) is int and ref["bytes"] >= 0
            and re.fullmatch(r"[0-9a-f]{64}", ref["sha256"]) is not None,
            "Whole original reference required")
    return {key: ref[key] for key in ("path", "bytes", "sha256")}


def body_matches(raw, ref):
    simple(ref)
    require(len(raw) == ref["bytes"] and digest(raw) == ref["sha256"],
            "Whole original body differs from its source reference")
    return raw


def retain(name, raw):
    global RETAINED_BYTES
    relative(name)
    require(isinstance(raw, bytes) and len(raw) <= 16 * MIB
            and RETAINED_BYTES + len(raw) <= MAX_RETAINED_BYTES,
            "Bounded current input original retention")
    target = EVIDENCE / "current-input-originals" / name
    target.parent.mkdir(parents=True, exist_ok=True)
    API["physical"](target)
    pulse("retain:" + name)
    fd = os.open(target, os.O_WRONLY | os.O_CREAT | os.O_EXCL | os.O_NOFOLLOW, 0o600)
    with os.fdopen(fd, "wb") as stream:
        view = memoryview(raw)
        while view:
            pulse("write:" + name)
            count = stream.write(view[:MIB])
            require(count is not None and count > 0, "Short original retention write")
            view = view[count:]
        stream.flush()
        os.fsync(stream.fileno())
    require(API["read_regular"](target, 16 * MIB) == raw, "Whole original retention readback differs")
    RETAINED_BYTES += len(raw)
    return {"path": str(target), "bytes": len(raw), "sha256": digest(raw)}


class OriginalArchive:
    """Read the exact original artifact without extracting arbitrary members."""
    def __init__(self, role, path, origin, *, embedded=None):
        require(set(origin) == {"repository", "runId", "runAttempt", "workflowSourceCommit",
                               "job", "artifactId", "artifactName", "artifactBytes",
                               "artifactSHA256", "memberPrefix", "originalRunRoot"},
                "Closed actual artifact origin required")
        require(origin["repository"] == "davidpovarsky/anytype-swift"
                and all(isinstance(origin[key], str) and re.fullmatch(r"[1-9][0-9]*", origin[key])
                        for key in ("runId", "runAttempt"))
                and type(origin["artifactId"]) is int and origin["artifactId"] > 0
                and re.fullmatch(r"[0-9a-f]{40}", origin["workflowSourceCommit"]) is not None
                and isinstance(origin["job"], str)
                and re.fullmatch(r"[A-Za-z0-9_-]+", origin["job"]) is not None,
                "Actual GitHub run, attempt, job and source identity required")
        prefixes = {"native": "pinkha-current-heart-native-evidence-",
                    "native-products": "pinkha-current-heart-native-products-",
                    "swift": "pinkha-current-original-swift-",
                    "swift-owner": "pinkha-current-original-swift-owner-"}
        require(role in prefixes, "Fixed original artifact role required")
        expected_name = prefixes[role] + origin["runId"] + "-" + origin["runAttempt"]
        require(origin["artifactName"] == expected_name,
                "Exact current original artifact role required")
        if embedded is None:
            require(path is not None and path.stat().st_size == origin["artifactBytes"]
                    and API["sha"](path) == origin["artifactSHA256"],
                    "Artifact must remain the whole original GitHub ZIP")
        else:
            require(path is None and isinstance(embedded, bytes) and len(embedded) <= 64 * MIB
                    and len(embedded) == origin["artifactBytes"]
                    and digest(embedded) == origin["artifactSHA256"],
                    "Whole bounded predecessor ZIP inside the actual current artifact required")
        prefix = origin["memberPrefix"]
        require(isinstance(prefix, str) and (prefix == "" or prefix.endswith("/")),
                "Observed original ZIP member prefix required")
        if prefix:
            relative(prefix[:-1])
        root = PurePosixPath(origin["originalRunRoot"])
        require(root.is_absolute() and root.as_posix() == origin["originalRunRoot"]
                and ".." not in root.parts
                and root.name == "pinkha-current-native-" + MANIFEST_SHA[:12] + "-"
                    + origin["runId"] + "-" + origin["runAttempt"],
                "Exact original hosted run-root operand required")
        self.role, self.path, self.origin = role, path, origin
        self.prefix, self.root = prefix, root
        self.zip = zipfile.ZipFile(path if embedded is None else io.BytesIO(embedded))
        self.members = {}
        folded, total = set(), 0
        for item in self.zip.infolist():
            pulse("zip-inventory:" + role)
            name = item.filename[:-1] if item.is_dir() else item.filename
            relative(name)
            require(item.filename not in self.members and name.casefold() not in folded,
                    "Duplicate or case-ambiguous original artifact member")
            folded.add(name.casefold())
            mode = item.external_attr >> 16
            require(not item.flag_bits & 1 and not stat.S_ISLNK(mode)
                    and stat.S_IFMT(mode) in (0, stat.S_IFREG, stat.S_IFDIR),
                    "Encrypted or nonregular original artifact entry")
            require((not item.is_dir() or item.file_size == 0)
                    and (stat.S_IFMT(mode) != stat.S_IFDIR or item.is_dir()),
                    "Original artifact directory metadata differs")
            require(0 <= item.file_size <= 512 * MIB, "Original artifact member length bound")
            total += item.file_size
            require(len(self.members) < 50000 and total <= 4 * GIB,
                    "Complete original artifact inventory bound")
            self.members[item.filename] = item
        require(self.members, "Empty original artifact refused")

    def member(self, name):
        key = self.prefix + relative(name)
        require(key in self.members and not self.members[key].is_dir(),
                "Named original artifact member absent: " + name)
        return self.members[key]

    def read(self, name, maximum=16 * MIB):
        item = self.member(name)
        require(item.file_size <= maximum, "Bounded original member read required")
        data = bytearray()
        with self.zip.open(item) as stream:
            while True:
                pulse("zip-read:" + self.role + ":" + name)
                block = stream.read(MIB)
                if not block:
                    break
                data.extend(block)
                require(len(data) <= item.file_size and len(data) <= maximum,
                        "Original member exceeded declared length")
        require(len(data) == item.file_size, "Incomplete original member")
        return bytes(data)

    def hash(self, name, ref):
        item = self.member(name)
        simple(ref)
        require(item.file_size == ref["bytes"], "Original member length differs")
        h, count = hashlib.sha256(), 0
        with self.zip.open(item) as stream:
            while True:
                pulse("zip-hash:" + self.role + ":" + name)
                block = stream.read(MIB)
                if not block:
                    break
                count += len(block)
                require(count <= ref["bytes"], "Original member exceeded frozen bound")
                h.update(block)
        require(count == ref["bytes"] and h.hexdigest() == ref["sha256"],
                "Whole archived original identity differs")
        return {"member": self.prefix + name, **simple(ref)}

    def extract_one(self, name, ref, target):
        """Preserve one already-bound whole payload, without unpacking its members."""
        item = self.member(name)
        simple(ref)
        require(item.file_size == ref["bytes"] and 0 < item.file_size <= 512 * MIB,
                "Exact bounded original payload required")
        target = Path(target)
        require(target.is_relative_to(EVIDENCE / "input-artifacts"),
                "Owned input payload destination required")
        target.parent.mkdir(parents=True, exist_ok=True)
        API["physical"](target)
        fd = os.open(target, os.O_WRONLY | os.O_CREAT | os.O_EXCL | os.O_NOFOLLOW, 0o600)
        h, count = hashlib.sha256(), 0
        with os.fdopen(fd, "wb") as output, self.zip.open(item) as stream:
            while True:
                pulse("payload-retention:" + self.role + ":" + name)
                block = stream.read(MIB)
                if not block:
                    break
                count += len(block)
                require(count <= ref["bytes"], "Original payload exceeded its bound")
                h.update(block)
                output.write(block)
            output.flush()
            os.fsync(output.fileno())
        require(count == ref["bytes"] and h.hexdigest() == ref["sha256"]
                and target.stat().st_size == count and API["sha"](target) == ref["sha256"],
                "Whole original payload retention differs")
        return target

    def original_name(self, ref):
        path = PurePosixPath(simple(ref)["path"])
        require(path.is_absolute() and path.as_posix() == ref["path"] and ".." not in path.parts
                and path.is_relative_to(self.root), "Original reference escaped its exact producer root")
        return relative(path.relative_to(self.root).as_posix())

    def original(self, ref, maximum=16 * MIB):
        return body_matches(self.read(self.original_name(ref), maximum), ref)

    def reference(self, name, maximum=16 * MIB):
        raw = self.read(name, maximum)
        return raw, {"path": str(self.root / name), "bytes": len(raw), "sha256": digest(raw)}

    def record(self):
        require(self.path is not None, "Nested original custody is bound through its containing artifact")
        return {"origin": self.origin, "retainedOriginalArtifact": {
            "path": str(self.path), "bytes": self.path.stat().st_size,
            "sha256": self.origin["artifactSHA256"]},
            "wholeArchiveRetained": True, "historicalPathsAreProvenanceOnly": True}


def closed_owner_command(archive, directory, expected=None):
    result_raw, result_ref = archive.reference(directory + "/result.json")
    result = decoded(result_raw)
    require(result["status"] == "PASS_COMMAND" and result["commandStatus"] == "PASS_COMMAND"
            and type(result["exitCode"]) is int and result["exitCode"] == 0
            and result["ownedGroupObservationStatus"] == "ABSENT_ESRCH"
            and result["ownedGroupPresentAfterExit"] is False and result["cleanupErrors"] == []
            and result["termination"] == [] and type(result["pgid"]) is int
            and result["pgid"] == result["pid"], "Actual original command did not close successfully")
    if expected is not None:
        require(result == expected, "Original owner result differs from producer receipt")
    exit_raw = archive.original(result["processExitReceipt"])
    require(archive.original_name(result["processExitReceipt"]) == directory + "/process-exit.json",
            "Original process-exit path differs")
    exited = decoded(exit_raw)
    started_raw = archive.read(directory + "/started.json")
    started = decoded(started_raw)
    for key in ("argv", "cwd", "startedAt", "timeoutSeconds", "pid", "pgid"):
        require(started[key] == exited[key] == result[key], "Original command generation identity differs")
    require(exited["exitCode"] == 0 and exited["commandStatus"] == "PASS_COMMAND",
            "Original pre-observation exit differs")
    archive.hash(directory + "/original.log",
                 {"path": str(archive.root / directory / "original.log"),
                  "bytes": result["logBytes"], "sha256": result["logSHA256"]})
    return result, result_ref


def verify_collection(archive, phase, closure, receipt_ref, context):
    binding = closure["collection"]
    index_raw = archive.original(binding["index"])
    index = decoded(index_raw)
    require(index["schema"] == binding["schema"] == "pinkha-current-hosted-native-original-collection-v1"
            and index["status"] == "PASS_ORIGINAL_COLLECTION"
            and index["childrenStarted"] == 0 and index["sourceAndProductsModified"] is False
            and index["archiveWholeReadback"] is True and index["allKnownGroupsClosed"] is True
            and index["phase"] == phase and index["sourceManifestSHA256"] == MANIFEST_SHA
            and index["sameRun"] == {"runId": context["runId"], "attempt": context["runAttempt"],
                                    "job": context["job"]}
            and simple(index["sourceReceipt"]) == simple(receipt_ref)
            and index["fileCount"] == binding["fileCount"] == len(index["sourceFiles"])
            and index["wholeOriginalBytes"] == binding["wholeOriginalBytes"]
            and index["archive"] == binding["archive"], "Complete current original collection scope differs")
    expected = {}
    paths = set()
    for row in index["sourceFiles"]:
        member = relative(row["archiveMember"])
        require(member not in expected and row["path"] not in paths,
                "Duplicate collected original")
        archive.original_name(row)
        expected[member] = row
        paths.add(row["path"])
    require(len(expected) <= 10000 and sum(row["bytes"] for row in expected.values())
            == index["wholeOriginalBytes"] <= 288 * MIB,
            "Original collection total differs")
    tar_name = archive.original_name(binding["archive"])
    archive.hash(tar_name, binding["archive"])
    seen = set()
    with archive.zip.open(archive.member(tar_name)) as compressed:
        with tarfile.open(fileobj=compressed, mode="r|gz") as bundle:
            for member in bundle:
                pulse("original-collection:" + phase)
                require(member.isfile() and member.name in expected and member.name not in seen,
                        "Unknown, repeated or nonregular collected original")
                seen.add(member.name)
                row = expected[member.name]
                require(member.size == row["bytes"] and member.mode == row["mode"],
                        "Original collection member mode or length differs")
                h, count = hashlib.sha256(), 0
                with bundle.extractfile(member) as stream:
                    while True:
                        pulse("original-collection-body:" + phase)
                        block = stream.read(MIB)
                        if not block:
                            break
                        count += len(block)
                        require(count <= member.size, "Collected original exceeded frozen size")
                        h.update(block)
                require(count == row["bytes"] and h.hexdigest() == row["sha256"],
                        "Collected original whole body differs")
    require(seen == set(expected), "Incomplete original collection")
    local = retain("native/" + phase + "/source-index.original.json", index_raw)
    return index, local


def admit_native(path, products_path, origin, products_origin, manifest_raw, runtime):
    archive = OriginalArchive("native", path, origin)
    products_archive = OriginalArchive("native-products", products_path, products_origin)
    for key in ("repository", "runId", "runAttempt", "workflowSourceCommit", "job", "originalRunRoot"):
        require(origin[key] == products_origin[key],
                "Native evidence and Products must be from the same actual original run")
    context_raw, context_ref = archive.reference("context.json")
    context = decoded(context_raw)
    binding_raw, binding_ref = archive.reference("binding.json")
    binding = decoded(binding_raw)
    job_raw, _ = archive.reference("job-receipt.json")
    job = decoded(job_raw)
    require(context["schema"] == "pinkha-current-native-hosted-context-v1"
            and context["sourceManifestSHA256"] == MANIFEST_SHA
            and context["runRoot"] == str(archive.root)
            and context["runId"] == origin["runId"] and context["runAttempt"] == origin["runAttempt"]
            and context["job"] == origin["job"]
            and context["workflowSourceCommit"] == origin["workflowSourceCommit"]
            and context["platform"] == "Darwin" and context["architecture"] == "arm64"
            and context["developerDir"] == "/Applications/Xcode_27.app/Contents/Developer"
            and context["expectedXcodeVersion"] == "Xcode 27.0\nBuild version 27A266a",
            "Actual current native source/runner/context differs")
    require(binding["readyToExecute"] is True
            and binding["workflowSourceCommit"] == context["workflowSourceCommit"]
            and binding["source"]["manifest"]["sha256"] == MANIFEST_SHA
            and binding["source"]["modes"]["sha256"] == MODES_SHA
            and binding["source"]["heartTree"] == HEART_TREE,
            "Actual current native source binding differs")
    require(job["status"] == "PASS_CURRENT_TWO_ARM_NATIVE_SEQUENCE_NOT_APP_ACCEPTANCE"
            and job["sourceManifestSHA256"] == MANIFEST_SHA
            and job["runId"] == origin["runId"] and job["runAttempt"] == origin["runAttempt"]
            and job["job"] == origin["job"] and job["allKnownGroupsClosed"] is True
            and simple(job["context"]) == context_ref and simple(job["binding"]) == binding_ref
            and job["x86_64SimulatorBuilt"] is False and job["generatedInvocationLinked"] is False
            and job["currentNativeHTTPAcceptance"] is False
            and job["applicationAcceptanceClaimed"] is False,
            "Actual complete current native sequence required")
    owner_name = relative(binding["ownerRef"]["relativePath"])
    owner_raw = body_matches(archive.read(owner_name), dict(binding["ownerRef"],
                              path=str(archive.root / owner_name)))
    owner = decoded(owner_raw)
    require(owner["runId"] == origin["runId"] and owner["runAttempt"] == origin["runAttempt"]
            and owner["job"] == origin["job"]
            and owner["workflowSourceCommit"] == origin["workflowSourceCommit"]
            and owner["sourceManifestSHA256"] == MANIFEST_SHA
            and owner["nativePhaseOrder"] == list(PHASES) and owner["maximumNativeSequences"] == 1
            and owner["cancelInProgress"] is False
            and owner["deadlineAt"] - owner["startedAt"] == 20400,
            "Original one-sequence owner differs")
    require(set(binding["controls"]) == set(binding["requiredControlNames"]),
            "Complete native source control table required")
    controls = {}
    for name, ref in binding["controls"].items():
        relative(name)
        require("/" not in name, "One native control leaf required")
        raw = archive.read("controls/" + name)
        require(len(raw) == ref["bytes"] and digest(raw) == ref["sha256"]
                and raw == API["read_regular"](SOURCE / NATIVE_PREFIX / "controls" / name, 16 * MIB),
                "Current native control differs from actual original: " + name)
        controls[name] = {"bytes": len(raw), "sha256": digest(raw)}
    require(controls["runtime_identity.py"]["sha256"] == IDENTITY_SHA
            and controls["owned73bb.py"]["sha256"] == OWNER_SHA,
            "Original identity and command-owner sources required")
    expected_status = {
        "native-materialize": "SOURCE_MATERIALIZED_NOT_BUILT",
        "native-prepare": "PASS_CURRENT_NATIVE_PREPARATION_NOT_APP_ACCEPTANCE",
        "native-simulator": "SOURCE_VERIFIED_SINGLE_GO_RUNTIME_APPLE_SLICE_BUILT_NOT_ACCEPTED",
        "native-device": "SOURCE_VERIFIED_SINGLE_GO_RUNTIME_APPLE_SLICE_BUILT_NOT_ACCEPTED",
        "native-assemble": "PASS_ASSEMBLED_TWO_QUALIFIED_SLICES_NOT_APP_ACCEPTANCE",
    }
    require([row["phase"] for row in job["completedPhases"]] == list(PHASES),
            "Every original native phase must be present in order")
    receipts, closures, indexes, retained = {}, {}, {}, {}
    for phase, completed in zip(PHASES, job["completedPhases"]):
        root = "phases/" + phase
        closure_raw, closure_ref = archive.reference(root + "/phase-closure.json")
        require(simple(completed) == closure_ref, "Original job/phase closure identity differs")
        closure = decoded(closure_raw)
        require(closure["status"] == "PASS_NATIVE_PHASE_AND_ORIGINAL_COLLECTION"
                and closure["phase"] == phase and closure["bindingSHA256"] == digest(binding_raw)
                and closure["ownerRef"] == binding["ownerRef"]
                and closure["allKnownGroupsClosed"] is True and closure["firstFailure"] is None,
                "Actual phase and collection are not both closed")
        receipt_raw = archive.original(closure["producerReceipt"])
        require(archive.original_name(closure["producerReceipt"]) == root + "/evidence/receipt.json",
                "Exact original producer receipt role required")
        receipt = decoded(receipt_raw)
        require(receipt["schema"] == "pinkha-current-hosted-native-phase-receipt-v1"
                and receipt["status"] == expected_status[phase] and receipt["phase"] == phase
                and receipt["sourceManifestSHA256"] == MANIFEST_SHA
                and receipt["controllerCommit"] == origin["workflowSourceCommit"]
                and receipt["controllerSHA256"] == controls["run_current_native.py"]["sha256"]
                and receipt["bindingSHA256"] == digest(binding_raw)
                and receipt["contextSHA256"] == digest(context_raw)
                and receipt["ownerRef"] == binding["ownerRef"]
                and receipt["runId"] == origin["runId"] and receipt["runAttempt"] == origin["runAttempt"]
                and receipt["job"] == origin["job"] and receipt["allKnownGroupsClosed"] is True
                and receipt["firstFailure"] is None and receipt["secondaryErrors"] == []
                and receipt["applicationAcceptanceClaimed"] is False
                and receipt["currentNativeHTTPAcceptance"] is False
                and receipt["x86_64SimulatorBuilt"] is False and receipt["generatedInvocationLinked"] is False,
                "Current producer identity, closure or acceptance scope differs")
        groups = []
        names = []
        for command in receipt["commands"]:
            name = command["name"]
            require(isinstance(name, str) and re.fullmatch(r"[a-z0-9-]+", name)
                    and name not in names, "One original command per phase label required")
            names.append(name)
            require(command["status"] == "PASS_EXIT_0" and command["exitCode"] == 0
                    and command["ownedGroupObservationStatus"] == "ABSENT_ESRCH"
                    and command["ownedGroupPresentAfterExit"] is False,
                    "Native original command was not a closed PASS")
            require(decoded(archive.read(root + "/evidence/" + name + ".command.json")) == command,
                    "Actual native command row differs")
            result, _ = closed_owner_command(
                archive, root + "/evidence/owned-commands/" + name, command["originalOwnerResult"])
            require(result["logSHA256"] == command["logSHA256"], "Original native log binding differs")
            archive.hash(root + "/evidence/" + name + ".log",
                         {"path": str(archive.root / root / "evidence" / (name + ".log")),
                          "bytes": result["logBytes"], "sha256": command["logSHA256"]})
            groups.append(result["pgid"])
        require(groups == receipt["ownedGroups"]
                and set(groups) <= set(receipt["positivelyAbsentGroups"]),
                "Every original native process group must be positively closed")
        index, local_index = verify_collection(archive, phase, closure, closure["producerReceipt"], context)
        require(index["originalOwnedGroups"] == groups and index["commandJoinsVerified"] == len(groups),
                "Collection command ownership differs")
        retained[phase] = {
            "receipt": retain("native/" + phase + "/receipt.original.json", receipt_raw),
            "closure": retain("native/" + phase + "/phase-closure.original.json", closure_raw),
            "index": local_index,
        }
        receipts[phase], closures[phase], indexes[phase] = receipt, closure, index
    prepared = decoded(archive.original(closures["native-prepare"]["phaseProducts"]))
    require(prepared["schema"] == "pinkha-current-native-preparation-products-v1"
            and prepared["sourceManifestSHA256"] == MANIFEST_SHA
            and prepared["historicalGraphReused"] is False and prepared["currentGatewayMethodsExecuted"] == 3
            and prepared["nativeLibraryBuilds"] == 0 and prepared["ownerRef"] == binding["ownerRef"],
            "Genuine current MVS/tool/gateway preparation required")
    prep = receipts["native-prepare"]
    require(prep["sourceFilesVerified"] == 5133 and prep["sourceUnchanged"] is True
            and prep["actualModuleGraphSHA256"] == prepared["moduleGraph"]["sha256"]
            and prep["nativeLibraryBuildInvocations"] == 0,
            "Actual current preparation does not match selected native source")
    graph = archive.original(prepared["moduleGraph"], 32 * MIB)
    authentication = archive.original(prepared["moduleAuthentication"], 32 * MIB)
    authentication_record = decoded(authentication)
    graph_rows = [decoded(line) for line in graph.splitlines() if line.strip()]
    require(digest(graph) == prep["actualModuleGraphSHA256"]
            and authentication_record["schema"] == "pinkha-current-native-module-authentication-v1"
            and authentication_record["status"] == "PASS_ACTUAL_CURRENT_MVS_AND_AUTHENTICATED_DOWNLOADS"
            and authentication_record["sourceManifestSHA256"] == MANIFEST_SHA
            and authentication_record["originalSourceSumsModified"] is False
            and authentication_record["historicalModuleCountOrOmissionsUsed"] is False
            and authentication_record["moduleGraph"] == prepared["moduleGraph"]
            and len(graph_rows) == authentication_record["moduleCount"]
            and len({row["Path"] for row in graph_rows}) == len(graph_rows)
            and {row["Path"] for row in graph_rows} == set(authentication_record["selection"])
            and authentication_record["remoteModuleCount"] == len(authentication_record["downloads"])
            and archive.original(authentication_record["originalVerifyLog"]).strip() == b"all modules verified",
            "Current actual authenticated MVS/whole-cache verification differs")
    retained["preparation"] = {
        "moduleGraph": retain("native/module-graph.original.json", graph),
        "moduleAuthentication": retain("native/module-authentication.original.json", authentication),
        "products": retain("native/preparation-products.original.json",
                           archive.original(closures["native-prepare"]["phaseProducts"])),
    }
    product_raw = archive.original(closures["native-assemble"]["phaseProducts"])
    require(archive.original_name(closures["native-assemble"]["phaseProducts"])
            == "phases/native-assemble/assembly-products.json", "Exact actual assembly product role required")
    product = decoded(product_raw)
    assembly = receipts["native-assemble"]
    require(product["schema"] == "pinkha-current-hosted-two-arm-native-products-v1"
            and product["sourceManifestSHA256"] == MANIFEST_SHA
            and product["controllerCommit"] == origin["workflowSourceCommit"]
            and product["sameRun"] == {"runId": origin["runId"], "attempt": origin["runAttempt"], "job": origin["job"]}
            and product["architectures"] == {"iphoneos": ["arm64"], "iphonesimulator": ["arm64"]}
            and product["inputFrameworksUnchanged"] is True
            and product["originalCollectionsBefore"] == product["originalCollectionsAfter"]
            and product["x86_64SimulatorBuilt"] is False and product["generatedInvocationLinked"] is False
            and product["currentNativeHTTPAcceptance"] is False and product["applicationAcceptanceClaimed"] is False,
            "Actual two-ARM assembly product required; other acceptance remains separate")
    product_members = (
        "phases/native-assemble/assembly-products.json",
        "phases/native-assemble/framework-files.json",
        "phases/native-assemble/phase-closure.json",
        "phases/native-assemble/Lib.xcframework.zip",
    )
    require({name for name, item in products_archive.members.items() if not item.is_dir()}
            == {products_archive.prefix + name for name in product_members},
            "Complete original four-member native Products archive required")
    for name in product_members[:-1]:
        require(products_archive.read(name) == archive.read(name),
                "Products/evidence original assembly member differs: " + name)
    require(archive.original_name(product["archive"]) == product_members[-1],
            "Actual original combined archive role required")
    framework = products_archive.extract_one(product_members[-1], product["archive"],
                                             EVIDENCE / "input-artifacts/Lib.xcframework.zip")
    require(simple(product["archive"])["bytes"] == framework.stat().st_size
            and product["archive"]["sha256"] == API["sha"](framework) == assembly["archiveSHA256"]
            and product["archive"]["bytes"] == assembly["archiveBytes"],
            "Actual assembled framework archive differs")
    inventory_raw = archive.original(product["frameworkInventory"])
    expected = decoded(inventory_raw)
    require(digest(inventory_raw) == assembly["frameworkInventorySHA256"]
            and set(product["slices"]) == {"simulator", "device"},
            "Complete actual assembly inventory and both slices required")
    inputs = {}
    for kind in ("simulator", "device"):
        phase = "native-" + kind
        item = product["slices"][kind]
        require(item["collection"] == closures[phase]["collection"]
                and simple(item["receipt"]) == simple(closures[phase]["producerReceipt"])
                and product["originalCollectionsBefore"][kind]["indexSHA256"]
                    == closures[phase]["collection"]["index"]["sha256"],
                "Assembly original slice/collection join differs")
        raw = archive.original(item["receipt"])
        command = archive.original(item["command"])
        log = archive.original(item["log"])
        receipt = receipts[phase]
        require(decoded(command) == next(row for row in receipt["commands"] if row["name"] == "combined-gomobile-bind")
                and receipt["sourceFilesVerified"] == 5133 and receipt["sourceUnchanged"] is True
                and receipt["independentGoRuntimeCount"] == 1 and receipt["nativeLibraryBuildInvocations"] == 1
                and receipt["actualModuleGraphSHA256"] == prepared["moduleGraph"]["sha256"]
                and receipt["currentPreparationReceiptSHA256"]
                    == closures["native-prepare"]["producerReceipt"]["sha256"]
                and receipt["generatedSwiftEntryProof"]["wholeOriginalPreserved"] is True,
                "Current native build, MVS and original generated ABI joins differ")
        require(any(row["name"] == "generated-actual-swift-entry-typecheck" for row in receipt["commands"])
                and any(row["name"] == "verify-current-module-cache-after-bind" for row in receipt["commands"]),
                "Original current slice ABI and module-cache recheck commands required")
        inputs[kind] = {"receipt": raw, "command": command, "log": log,
                        "expectedReceiptSHA256": item["receipt"]["sha256"],
                        "expectedCommandSHA256": item["command"]["sha256"]}
        retained[phase]["bindCommand"] = retain("native/" + phase + "/bind.command.original.json", command)
        retained[phase]["bindLog"] = retain("native/" + phase + "/bind.original.log", log)
    manifest = decoded(manifest_raw)
    identity = runtime.qualify_application(
        manifest_raw, manifest["runtimeBuildDate"],
        API["read_regular"](SOURCE / BRIDGE_PATH), inputs)
    require(identity["identity"] == product["runtimeIdentity"] == assembly["runtimeIdentity"],
            "Actual native assembly and current Swift profile differ")
    for kind, proof in identity["slices"].items():
        item = product["slices"][kind]
        require(proof["binaryBytes"] == item["library"]["bytes"]
                and proof["binarySHA256"] == item["library"]["sha256"],
                "Actual native binary identity differs")
    native_product_ref = retain("native/assembly-products.original.json", product_raw)
    inventory_ref = retain("native/framework-files.original.json", inventory_raw)
    proof_ref = API["write"](EVIDENCE / "current-native-input-admission.json", {
        "schema": "pinkha-current-hosted-app-native-input-admission-v1",
        "status": "PASS_CURRENT_TWO_ARM_ORIGINALS_AND_CONSUMER_IDENTITY_NOT_RUNTIME_ACCEPTANCE",
        "artifact": archive.record(), "productsArtifact": products_archive.record(),
        "retainedFrameworkArchive": {"path": str(framework), "bytes": framework.stat().st_size,
                                     "sha256": product["archive"]["sha256"]},
        "currentNativeProduct": native_product_ref,
        "frameworkInventory": inventory_ref, "phases": retained,
        "sourceManifest": API["file_ref"](SOURCE / MANIFEST_PATH),
        "sourceModes": API["file_ref"](SOURCE / MODES_PATH),
        "nativeIdentity": identity, "testsExecutedNow": 0,
        "x86_64SimulatorAccepted": False, "InvocationLinked": False,
        "currentNativeHTTPAccepted": False, "applicationAcceptanceClaimed": False,
    })
    archive.zip.close()
    products_archive.zip.close()
    return framework, expected, identity, native_product_ref, proof_ref


def adopted_source_bytes(name, selected, raw, runtime, identity):
    """One separately reviewed profile follower; no generator output is rewritten."""
    if name != BRIDGE_PATH:
        return raw, False
    require(selected["selection"] == "PRESERVE_CURRENT_WHOLE_BYTES"
            and digest(raw) == BRIDGE_BEFORE_SHA, "Exact protected bridge beforeimage required")
    after = runtime.replacing_swift_profile(raw, identity)
    require(digest(after) == BRIDGE_AFTER_SHA, "Only the reviewed current full identity profile is admitted")
    runtime.qualify_consumer(after, identity)
    return after, True


def git_mode(value):
    if isinstance(value, str):
        require(re.fullmatch(r"100(644|755)", value), "Original Git source mode required")
        value = int(value, 8) & 0o7777
    require(type(value) is int and value in (0o644, 0o755), "Exact regular source mode required")
    return value


def in_generated_scope(name):
    return any(name == scope or name.startswith(scope + "/") for scope in SCOPES)


def verify_generated_checkout(archive, result, inputs, before, runtime, manifest_raw, snapshot):
    require(result["beforeGeneratedFiles"] == len(inputs["currentGeneratedRows"]) == 696
            and len(inputs["currentProtectedRows"]) == 19
            and result["actualGeneratedFiles"] == len(result["generated"])
            and result["historical733UsedAsGate"] is False and result["sourcePromoted"] is False
            and result["genuineGeneratedOriginalsUnmodified"] is True,
            "Actual generated source map scope differs")
    original_rows = {}
    for row in inputs["currentGeneratedRows"] + inputs["currentProtectedRows"]:
        name = relative(row["path"])
        if name in original_rows:
            prior = original_rows[name]
            require(prior["bytes"] == row["bytes"] and prior["gitBlob"] == row["gitBlob"]
                    and git_mode(prior["mode"]) == git_mode(row["mode"]),
                    "Original selected/protected beforeimage conflicts")
        original_rows[name] = row
    require(len(original_rows) == len(before) == 712, "Complete current beforeimage union required")
    retained_before = {}
    for fact in before:
        name = relative(fact["relativePath"])
        require(name in original_rows and name not in retained_before, "Unknown or duplicate current beforeimage")
        row = original_rows[name]
        raw = archive.original(fact["retained"], 2 * MIB)
        require(len(raw) == row["bytes"] == fact["original"]["bytes"]
                and digest(raw) == fact["original"]["sha256"]
                and hashlib.sha1(b"blob " + str(len(raw)).encode() + b"\0" + raw).hexdigest()
                    == row["gitBlob"] == fact["gitBlob"]
                and stat.S_IMODE(fact["metadata"]["st_mode"]) == git_mode(row["mode"]),
                "Complete immutable generated-source beforeimage differs")
        if "sha256" in row:
            require(digest(raw) == row["sha256"], "Protected original SHA differs")
        retained_before[name] = fact
    generated = {}
    for row in result["generated"]:
        name = relative(row["relativePath"])
        require(name not in generated and in_generated_scope(name), "Duplicate or out-of-scope generator output")
        archive.original(row, 2 * MIB)
        git_mode(row["mode"])
        generated[name] = row
    selected = {}
    protected_names = {row["path"] for row in inputs["currentProtectedRows"]}
    require(len(protected_names) == 19, "Nineteen unique protected source paths required")
    identity = runtime.identity(manifest_raw, decoded(manifest_raw)["runtimeBuildDate"])
    follows = []
    selected_identity = {}
    for row in result["selectedSource"]:
        name = relative(row["relativePath"])
        require(name not in selected and (in_generated_scope(name) or name in protected_names),
                "Unknown or duplicate selected generated source")
        raw = archive.original(row, 2 * MIB)
        if row["selection"] == "GENUINE_ORIGINAL_GENERATOR":
            require(name in generated and row == dict(generated[name], selection="GENUINE_ORIGINAL_GENERATOR"),
                    "Selected genuine generator record differs")
        else:
            require(row["selection"] == "PRESERVE_CURRENT_WHOLE_BYTES" and name in protected_names
                    and simple(row) == simple(retained_before[name]["retained"]),
                    "Only exact protected current source may be selected")
        actual = SOURCE / name
        observed = API["read_regular"](actual, 2 * MIB)
        expected, followed = adopted_source_bytes(name, row, raw, runtime, identity)
        actual_mode = stat.S_IMODE(actual.lstat().st_mode)
        require(observed == expected and actual_mode == git_mode(row["mode"]),
                "Committed generated source/mode differs from actual generation and approved profile")
        require(snapshot["files"].get(name) == {"bytes": len(observed), "sha256": digest(observed)},
                "Generated committed source is missing from the clean source snapshot")
        selected_identity[name] = {"bytes": len(observed), "sha256": digest(observed), "mode": actual_mode,
                                   "generationSelection": row["selection"]}
        if followed:
            follows.append({"repositoryPath": name,
                            "before": retain("swift/profile-bridge.before.original.swift", raw),
                            "after": retain("swift/profile-bridge.after.source.swift", observed),
                            "helperSHA256": IDENTITY_SHA,
                            "sourceManifestSHA256": MANIFEST_SHA})
        selected[name] = row
    require(set(generated) <= set(selected)
            and protected_names <= set(selected) and len(follows) == 1,
            "Complete original generated and protected source selection required")
    require(result["protected"] == [selected[row["path"]] for row in inputs["currentProtectedRows"]],
            "Protected selected rows changed or were normalized")
    expected_delta = []
    before_generated = {row["path"] for row in inputs["currentGeneratedRows"]}
    for name in sorted(before_generated | set(selected)):
        old, new = retained_before.get(name), selected.get(name)
        if old and new and old["original"]["sha256"] == new["sha256"] and old["original"]["bytes"] == new["bytes"]:
            continue
        expected_delta.append({
            "relativePath": name, "before": None if old is None else old["retained"],
            "after": None if new is None else simple(new),
            "wholeBeforePreserved": old is not None, "sourcePromoted": False,
        })
    require(result["wholeFileInverse"] == expected_delta, "Complete original generated whole inverse differs")
    expected_paths = set(selected)
    actual_paths = {name for name in snapshot["files"] if in_generated_scope(name) or name in protected_names}
    require(actual_paths == expected_paths, "Committed generated source membership is incomplete or contains stale output")
    protocol = [name for name in selected if name.startswith("Modules/ProtobufMessages/Sources/Protocol/")
                and name.endswith(".swift")]
    require(len(protocol) == result["protocolFiles"] and protocol, "Complete genuine Protocol source family required")
    return {"selectedSource": selected_identity, "wholeInverseRows": len(expected_delta),
            "protectedCurrentSourcePaths": sorted(protected_names), "runtimeProfileFollower": follows[0],
            "selectedSourceCount": len(selected), "protectedCurrentCount": len(protected_names),
            "actualProtocolFiles": len(protocol), "originalGeneratorRowsUnmodified": True,
            "checkoutAdoptedByThisReader": False}


def verify_swift_predecessor(archive, plan, receipt, mapping, inputs_raw, before):
    selected = plan["completedGeneration"]
    require(set(selected) == {"spec", "archives"} and set(selected["archives"]) == {"owner", "swift"},
            "Exact two whole predecessor artifacts required")
    spec_raw = archive.original(selected["spec"], 128 * 1024)
    require(digest(spec_raw) == SWIFT_COMPLETED_SPEC_SHA
            and archive.original_name(selected["spec"]) == "inputs/swift-completed/completed-generation.json",
            "Exact reviewed original-generation specification required")
    spec = decoded(spec_raw)
    expected_origin = {
        "runID": spec["runID"], "runAttempt": spec["runAttempt"], "jobID": spec["jobID"],
        "workflowSourceCommit": spec["workflowSourceCommit"], "priorPhaseStatus": "FAIL",
        "priorFailureRelabelled": False, "sameRunGenerationClaimed": False,
    }
    require(spec["sourceManifestSHA256"] == MANIFEST_SHA and spec["heartTree"] == HEART_TREE
            and spec["sourceGenerationInvocationsPermitted"] == 0
            and spec["priorFailureRelabelled"] is False
            and receipt["generationOrigin"] == mapping["generationOrigin"] == expected_origin
            and mapping["actualTypecheckRunID"] == archive.origin["runId"]
            and archive.origin["runId"] != spec["runID"]
            and simple(mapping["genuineGenerationPredecessor"]) == simple(receipt["completedGeneration"]),
            "Original generation and current typecheck must remain separate actual runs")
    bodies = {}
    for role, row in spec["archives"].items():
        reference = selected["archives"][role]
        require(archive.original_name(reference) == "inputs/" + relative(row["relativePath"]),
                "Frozen nested original archive role differs")
        bodies[role] = body_matches(archive.original(reference, 64 * MIB), dict(row["artifact"], path=reference["path"]))
    with zipfile.ZipFile(io.BytesIO(bodies["owner"])) as probe:
        item = probe.getinfo(spec["prefix"] + "context.json")
        require(not item.is_dir() and item.file_size <= 65536, "Bounded original context required")
        old_context = decoded(probe.read(item))
    legacy = {}
    for role, row in spec["archives"].items():
        artifact_id = int(row["artifact"]["url"].split("/")[-2])
        origin = {
            "repository": "davidpovarsky/anytype-swift", "runId": spec["runID"],
            "runAttempt": spec["runAttempt"], "workflowSourceCommit": spec["workflowSourceCommit"],
            "job": old_context["job"], "artifactId": artifact_id,
            "artifactName": ("pinkha-current-original-swift-owner-" if role == "owner"
                             else "pinkha-current-original-swift-") + spec["runID"] + "-" + spec["runAttempt"],
            "artifactBytes": row["artifact"]["bytes"], "artifactSHA256": row["artifact"]["sha256"],
            "memberPrefix": spec["prefix"], "originalRunRoot": spec["root"],
        }
        reader = OriginalArchive("swift-owner" if role == "owner" else "swift", None,
                                 origin, embedded=bodies[role])
        require(len(reader.members) == row["members"]
                and sum(item.file_size for item in reader.members.values()) == row["expandedBytes"],
                "Complete original predecessor inventory differs")
        legacy[role] = reader
    old, old_owner = legacy["swift"], legacy["owner"]
    old_receipt_raw = body_matches(old.read(spec["phaseReceipt"]["member"]), dict(spec["phaseReceipt"], path=str(old.root / spec["phaseReceipt"]["member"])))
    old_failure_raw = body_matches(old_owner.read(spec["jobFailure"]["member"]), dict(spec["jobFailure"], path=str(old_owner.root / spec["jobFailure"]["member"])))
    prior, failed = decoded(old_receipt_raw), decoded(old_failure_raw)
    old_context_raw = old_owner.read("context.json")
    old_binding_raw = old_owner.read("binding.json")
    body_matches(old_context_raw, failed["context"])
    body_matches(old_binding_raw, failed["binding"])
    old_binding = decoded(old_binding_raw)
    require(prior["status"] == failed["status"] == "FAIL" and prior["error"] == spec["phaseError"]
            and prior["allKnownGroupsClosed"] is True and failed["allKnownGroupsClosed"] is True
            and prior["sourceGenerationInvoked"] is True and prior["sourcePromoted"] is False
            and prior["nativeCompilation"] is False and prior["InvocationNativeLink"] is False
            and prior["currentAppAcceptance"] is False and prior["sourceManifestSHA256"] == MANIFEST_SHA
            and prior["sourceTree"] == HEART_TREE and prior["sourceCount"] == 2809
            and prior["compilerToolBuilds"] == 0 and prior["resolverInvocations"] == 0
            and failed["workflowSourceCommit"] == spec["workflowSourceCommit"]
            and str(failed["runId"]) == spec["runID"] and str(failed["runAttempt"]) == spec["runAttempt"]
            and failed["currentNativeTerminal"]["sha256"] == spec["phaseReceipt"]["sha256"]
            and old_context["runRoot"] == spec["root"]
            and old_context["sourceManifestSHA256"] == MANIFEST_SHA
            and old_context["workflowSourceCommit"] == spec["workflowSourceCommit"]
            and old_binding["source"]["manifest"]["sha256"] == MANIFEST_SHA
            and old_binding["source"]["heartTree"] == HEART_TREE,
            "The complete literal original generation refusal must remain FAIL")
    for role in ("originalCaller", "originalBridge"):
        body_matches(old.read(spec[role]["member"]), dict(spec[role], path=str(old.root / spec[role]["member"])))
    require(old.read("inputs/swift23/source-inputs.json") == inputs_raw
            and digest(inputs_raw) == spec["originalInputsSHA256"],
            "All original generation inputs must remain whole identical")
    custody_raw = archive.original(receipt["completedGeneration"])
    proof = decoded(custody_raw)
    require(proof["schema"] == "pinkha-genuine-Swift-generation-predecessor-custody-v1"
            and proof["generationRunID"] == spec["runID"]
            and proof["generationRunAttempt"] == spec["runAttempt"]
            and proof["generationWorkflowSourceCommit"] == spec["workflowSourceCommit"]
            and proof["generationJobID"] == spec["jobID"]
            and proof["sourceManifestSHA256"] == MANIFEST_SHA and proof["heartTree"] == HEART_TREE
            and proof["originalArtifacts"] == selected["archives"]
            and proof["currentBeforeimagesRequalified"] == 712 and proof["HeartInputsRequalified"] == 15
            and proof["priorPhaseStatus"] == "FAIL" and proof["priorFailureRelabelled"] is False
            and proof["generatorInvocationsInCurrentContinuation"] == 0
            and proof["sameRunGenerationClaimed"] is False
            and proof["oldPostExecutionPhysicalMetadataClaimedForMissingMembers"] is False,
            "Actual completed-generation custody is not the reviewed split-origin contract")
    for role, reader in legacy.items():
        expected_index = decoded(archive.original(proof["completeOriginalMemberIndexes"][role]))
        observed_index = []
        for name, item in reader.members.items():
            pulse("original-generation-member:" + name)
            if item.is_dir():
                observed_index.append({"member": name, "directory": True, "mode": item.external_attr >> 16})
            else:
                require(name.startswith(reader.prefix), "Original generation member escaped its namespace")
                raw = reader.read(name[len(reader.prefix):])
                observed_index.append({"member": name, "bytes": len(raw), "sha256": digest(raw),
                                       "mode": item.external_attr >> 16})
        require(observed_index == expected_index, "Whole nested original member inventory differs")
    require(archive.original(proof["literalOriginals"]["phase-receipt.original.json"]) == old_receipt_raw
            and archive.original(proof["literalOriginals"]["job-failure.original.json"]) == old_failure_raw,
            "Literal original failure copies changed")
    old_before = decoded(old.original(prior["currentConsumerBefore"]))
    fresh_before = {row["relativePath"]: row for row in before}
    require(len(old_before) == len(fresh_before) == 712
            and {row["relativePath"] for row in old_before} == set(fresh_before),
            "Complete original/current 712 beforeimage closure differs")
    for row in old_before:
        current = fresh_before[row["relativePath"]]
        raw = old.original(row["retained"], 2 * MIB)
        body_matches(raw, row["original"])
        require(raw == archive.original(current["retained"], 2 * MIB)
                and row["gitBlob"] == current["gitBlob"],
                "Generation reuse changed an immutable current beforeimage")
    old_heart_raw = old.original(prior["selectedHeartInputsBefore"])
    current_heart_raw = archive.original(receipt["selectedHeartInputsBefore"])
    old_heart, current_heart = decoded(old_heart_raw), decoded(current_heart_raw)
    old_map_raw, current_map_raw = old.original(prior["sourceMap"]), archive.original(receipt["sourceMap"])
    source_maps = {}
    for reader, raw in ((old, old_map_raw), (archive, current_map_raw)):
        mapping_original = decoded(raw)
        table = {row["path"]: row for row in mapping_original["files"]}
        require(mapping_original["schema"] == "pinkha-hosted-Heart-original-schema-selection-v1"
                and mapping_original["fullNativeManifestSHA256"] == MANIFEST_SHA
                and mapping_original["virtualTreeAfterGeneration"] == HEART_TREE
                and len(mapping_original["files"]) == len(table) == 2809,
                "Complete original 2809 Heart source map required")
        source_maps[reader.origin["runId"]] = table
    literal_inputs = decoded(inputs_raw)
    literal_heart = {}
    for row in literal_inputs["rawProtos"] + literal_inputs["flatProtos"] + literal_inputs["bundleJSON"]:
        name = relative(row["path"])
        if name in literal_heart:
            require(row == literal_heart[name], "Consistent literal Heart input required")
        literal_heart[name] = row
    heart_by_path = {row["relativePath"]: row for row in current_heart}
    require(len(old_heart) == len(current_heart) == len(heart_by_path) == len(literal_heart) == 15
            and {row["relativePath"] for row in old_heart} == set(heart_by_path) == set(literal_heart),
            "Complete original Heart generator input set required")
    heart_copy_rows = []
    def original_candidate_heart_copy(reader, row):
        name = relative(row["relativePath"])
        original_ref = simple(row["reference"])
        expected_source = str(reader.root / "source/heart" / name)
        source_row = source_maps[reader.origin["runId"]][name]
        literal = literal_heart[name]
        require(original_ref["path"] == expected_source
                and source_row == row["sourceMapRow"] and source_row["path"] == name
                and source_row["wholeBodyPath"] == expected_source
                and all(source_row[key] == literal[key] for key in ("bytes", "sha256", "mode", "gitBlob"))
                and original_ref["bytes"] == source_row["bytes"]
                and original_ref["sha256"] == source_row["sha256"],
                "Exact original source reference, full-map row and literal Heart input required")
        member = "phases/swift-generation/candidate-heart/" + name
        raw = body_matches(reader.read(member, 2 * MIB), original_ref)
        mode = stat.S_IMODE(reader.member(member).external_attr >> 16)
        require(mode == git_mode(source_row["mode"])
                and hashlib.sha1(b"blob " + str(len(raw)).encode() + b"\0" + raw).hexdigest()
                    == source_row["gitBlob"],
                "Whole original candidate Heart copy bytes, Git blob and mode required")
        return raw, {
            "runID": reader.origin["runId"], "originalSourceReference": original_ref,
            "originalSourceMapRow": source_row, "originalSelectedInputMetadata": row["metadata"],
            "archivedCopyMember": reader.prefix + member, "archivedCopyMode": mode,
            "archivedCopyReference": {"path": str(reader.root / member), "bytes": len(raw), "sha256": digest(raw)},
            "originalSourcePathRewritten": False, "sourcePathClaimedPresentInZIP": False,
        }
    for row in old_heart:
        fresh = heart_by_path[row["relativePath"]]
        old_raw, old_copy = original_candidate_heart_copy(old, row)
        fresh_raw, fresh_copy = original_candidate_heart_copy(archive, fresh)
        require(old_raw == fresh_raw
                and all(row["sourceMapRow"][key] == fresh["sourceMapRow"][key]
                        for key in ("bytes", "sha256", "mode", "gitBlob")),
                "Actual Heart generator source changed")
        heart_copy_rows.append({"relativePath": row["relativePath"], "generation": old_copy, "typecheck": fresh_copy})
    heart_copy_proof = {
        "schema": "pinkha-original-Heart-input-authenticated-candidate-copy-join-v1",
        "rows": heart_copy_rows, "count": 15,
        "originalGenerationCaller": spec["originalCaller"],
        "currentContinuationCallerSHA256": SWIFT_CALLER_SHA,
        "producerCopyContract": "for every selected_before row, exact_copy(reference, candidate-heart/relativePath, sourceMapRow.mode)",
        "originalSourceRefsPreserved": True, "missingSourcePathsRelabelled": False,
        "wholeSourceMaps": {
            "generation": retain("swift/generation-heart-source-map.original.json", old_map_raw),
            "typecheck": retain("swift/typecheck-heart-source-map.original.json", current_map_raw),
        },
        "wholeSelectedInputRecords": {
            "generation": retain("swift/generation-heart-inputs.original.json", old_heart_raw),
            "typecheck": retain("swift/typecheck-heart-inputs.original.json", current_heart_raw),
        },
    }
    heart_copy_ref = retain("swift/heart-input-copy-join.json",
                            (json.dumps(heart_copy_proof, sort_keys=True, indent=2) + "\n").encode())
    old_staged = decoded(old.original(prior["stagedGeneratorInputsBefore"]))
    joins = proof["stagedInputJoins"]
    require(len(old_staged) == len(joins) == 23
            and {row["relativePath"] for row in old_staged} == {row["path"] for row in joins},
            "Complete staged generator input join required")
    old_staged_by_path = {row["relativePath"]: row for row in old_staged}
    for row in joins:
        original = old_staged_by_path[row["path"]]["copy"]
        if row["actualOldBodyRetained"]:
            require(row["before"] == original, "Original staged input reference changed")
            old_raw, fresh_raw = old.original(original), archive.original(row["after"])
            if old_raw != fresh_raw:
                require(row["path"] in ("Modules/ProtobufMessages/sourcery.yml",
                                        "Modules/ProtobufMessages/Scripts/Loc/sourcery.yml"),
                        "Only exact owned Sourcery cache path relocation is permitted")
                a = (str(old.root) + "/phases/swift-generation/sourcery-cache").encode()
                b = (str(archive.root) + "/phases/swift-generation/sourcery-cache").encode()
                require(old_raw.count(a) == 1 and old_raw.replace(a, b, 1) == fresh_raw,
                        "Only the one same-role cache operand may differ")
        else:
            require(row["originalBeforeRecord"] == original
                    and all(row["freshOriginalBody"][key] == original[key] for key in ("bytes", "sha256"))
                    and row["oldPostExecutionPhysicalMetadataClaimed"] is False,
                    "Absent old staged members cannot be relabeled as current observations")
    def tools_by_role(reader, record):
        base = str(reader.root) + "/phases/swift-generation/"
        result = {}
        for row in record:
            name = row["reference"]["path"]
            require(name.startswith(base), "Owned accepted tool role required")
            name = relative(name[len(base):])
            require(name not in result, "Duplicate accepted tool role")
            result[name] = {key: row["reference"][key] for key in ("bytes", "sha256")}
        return result
    old_tools = tools_by_role(old, decoded(old.original(prior["copiedToolsBefore"])))
    new_tools = tools_by_role(archive, decoded(archive.original(receipt["copiedToolsBefore"])))
    require(old_tools == new_tools and sorted(old_tools) == proof["acceptedToolAndModuleRolesRequalified"],
            "Exact accepted compiler tool/module bytes must be unchanged")
    outcomes = proof["originalCommandOutcomes"]
    require([row["label"] for row in outcomes] == spec["completedLabels"] and len(outcomes) == 10,
            "Exactly ten genuine original commands required")
    groups = []
    for row in outcomes:
        label = row["label"]
        directory = "phases/swift-generation/commands/" + label
        result, _ = closed_owner_command(old, directory, row["actualOriginalOutcome"])
        require(row["historicalGroupReprobed"] is False and row["invokedInCurrentContinuation"] is False,
                "Historical command must not be represented as a fresh invocation")
        require(set(row["originals"]) == {"started.json", "process-exit.json", "result.json", "original.log"},
                "Complete original command evidence required")
        for name, ref in row["originals"].items():
            require(archive.original(ref) == old.read(directory + "/" + name),
                    "Retained original generation command differs")
        groups.append(result["pgid"])
    require(len(set(groups)) == 10 and set(groups) == set(prior["ownedGroups"]) == set(prior["absentGroups"]),
            "Ten actual original groups must be positively closed")
    copies_raw = archive.original(receipt["completedGenerationOutputCopies"])
    copies = decoded(copies_raw)
    seen, generated = set(), set()
    prefix = spec["prefix"]
    for row in copies:
        require(row["role"] in ("raw", "middleware", "generated")
                and row["originalArtifactMember"].startswith(prefix),
                "Exact genuine completed output role required")
        name = relative(row["originalArtifactMember"][len(prefix):])
        require(name not in seen, "Duplicate genuine completed output")
        seen.add(name)
        raw = old.read(name)
        body_matches(raw, dict(row["original"], path=str(old.root / name)))
        require(stat.S_IMODE(old.member(name).external_attr >> 16) == row["originalMode"]
                and archive.original(row["copy"]) == raw
                and archive.original_name(row["copy"]) == name,
                "Genuine generated output copy changed bytes, mode or source role")
        if row["role"] == "generated":
            stem = "phases/swift-generation/candidate-swift/"
            require(name.startswith(stem), "Genuine selected output namespace differs")
            generated.add(name[len(stem):])
    require(generated == {row["relativePath"] for row in mapping["generated"]},
            "Every selected generated output must join the original actual generation")
    for reader in legacy.values():
        reader.zip.close()
    return {
        "generationOrigin": expected_origin, "currentTypecheckRunID": archive.origin["runId"],
        "originalSpecification": retain("swift/completed-generation.spec.original.json", spec_raw),
        "custody": retain("swift/completed-generation.custody.original.json", custody_raw),
        "outputCopies": retain("swift/completed-generation.outputs.original.json", copies_raw),
        "originalPhaseFailure": retain("swift/generation-phase.FAIL.original.json", old_receipt_raw),
        "originalJobFailure": retain("swift/generation-job.FAIL.original.json", old_failure_raw),
        "originalGenerationCommands": 10, "currentGeneratorInvocations": 0,
        "originalHeartInputCopyJoin": heart_copy_ref,
        "priorFailureRelabelled": False, "sameRunGenerationClaimed": False,
    }


def admit_generated_swift(path, owner_path, origin, owner_origin, manifest_raw, runtime, snapshot, current_swift, *, current_toolchain):
    archive = OriginalArchive("swift", path, origin)
    owner_archive = OriginalArchive("swift-owner", owner_path, owner_origin)
    for key in ("repository", "runId", "runAttempt", "workflowSourceCommit", "job", "originalRunRoot"):
        require(origin[key] == owner_origin[key], "Swift output and owner artifacts are not from the same original run")
    context_raw, context_ref = owner_archive.reference("context.json")
    binding_raw, binding_ref = owner_archive.reference("binding.json")
    job_raw, _ = owner_archive.reference("job-receipt.json")
    context, binding, job = decoded(context_raw), decoded(binding_raw), decoded(job_raw)
    require(context["sourceManifestSHA256"] == MANIFEST_SHA and context["runRoot"] == str(archive.root)
            and context["runId"] == origin["runId"] and context["runAttempt"] == origin["runAttempt"]
            and context["job"] == origin["job"] and context["workflowSourceCommit"] == origin["workflowSourceCommit"]
            and context["platform"] == "Darwin" and context["architecture"] == "arm64"
            and context["developerDir"] == "/Applications/Xcode_27.app/Contents/Developer"
            and context["expectedXcodeVersion"] == "Xcode 27.0\nBuild version 27A266a"
            and binding["source"]["manifest"]["sha256"] == MANIFEST_SHA
            and binding["source"]["modes"]["sha256"] == MODES_SHA
            and binding["source"]["heartTree"] == HEART_TREE,
            "Actual current Swift/native source context differs")
    require(job["status"] == "PASS_PRIOR_GENERATION_CURRENT_TYPECHECK_SOURCE_ONLY_NO_NATIVE_COMPILER"
            and job["sourceManifestSHA256"] == MANIFEST_SHA and job["runId"] == origin["runId"]
            and job["runAttempt"] == origin["runAttempt"] and job["job"] == origin["job"]
            and simple(job["context"]) == context_ref and simple(job["binding"]) == binding_ref
            and job["allKnownGroupsClosed"] is True and job["nativeCompilerPhasesInvoked"] == 0
            and job["currentNativeProduct"] is False and job["generatedInvocationLinked"] is False
            and job["applicationAcceptanceClaimed"] is False
            and job["sourceGenerationInvoked"] is False and job["genuineGenerationReused"] is True
            and job["originalGenerationRunId"] == "46315551150"
            and job["currentTypecheckRunId"] == origin["runId"],
            "Actual source-generation-only job required")
    require(digest(archive.read("swift-controls/run_current_swift.py")) == SWIFT_CALLER_SHA
            and digest(archive.read("swift-controls/hosted_swift_inputs.py")) == SWIFT_HELPER_SHA
            and digest(archive.read("swift-controls/completed_swift_generation.py")) == SWIFT_COMPLETED_HELPER_SHA
            and digest(owner_archive.read("controls/owned73bb.py")) == OWNER_SHA,
            "Exact original Swift generator/helper/owner sources required")
    owner_name = relative(binding["ownerRef"]["relativePath"])
    owner_raw = body_matches(owner_archive.read(owner_name),
                             dict(binding["ownerRef"], path=str(archive.root / owner_name)))
    owner = decoded(owner_raw)
    require(owner["runId"] == origin["runId"] and owner["runAttempt"] == origin["runAttempt"]
            and owner["workflowSourceCommit"] == origin["workflowSourceCommit"]
            and owner["sourceManifestSHA256"] == MANIFEST_SHA and owner["cancelInProgress"] is False
            and owner["swiftPhaseOrder"] == ["swift-generation"] and owner["nativeSequenceAfterSwift"] is False
            and owner["executionPhaseOrder"] == ["native-materialize", "swift-generation"]
            and owner["deadlineAt"] - owner["startedAt"] == 20400,
            "Exact one-owner Swift sequence required")
    phase = "phases/swift-generation"
    closure_raw, closure_ref = archive.reference(phase + "/phase-closure.json")
    closure = decoded(closure_raw)
    require(closure["schema"] == "pinkha-current-hosted-Swift-generation-reuse-typecheck-closure-v1"
            and closure["status"] == "PASS_PRIOR_GENERATION_AND_CURRENT_PROTOCOL_TYPECHECK_NOT_NATIVE_LINK"
            and closure["sourceManifestSHA256"] == MANIFEST_SHA
            and closure["bindingSHA256"] == digest(binding_raw)
            and closure["ownerRef"] == binding["ownerRef"] and closure["allKnownGroupsClosed"] is True
            and closure["compilerToolBuilds"] == 0 and closure["sourcePromoted"] is False
            and closure["InvocationNativeLink"] is False and closure["currentAppAcceptance"] is False
            and closure["sourceGenerationInvoked"] is False and closure["sameRunGenerationClaimed"] is False
            and closure["actualTypecheckRunId"] == origin["runId"]
            and job["swiftGenerationPhaseClosure"]["path"] == closure_ref["path"]
            and job["swiftGenerationPhaseClosure"]["sha256"] == closure_ref["sha256"],
            "Actual Swift phase closure differs")
    plan = decoded(archive.original(closure["plan"]))
    require(plan["controllerSHA256"] == SWIFT_CALLER_SHA and plan["commandLabels"] == list(SWIFT_LABELS)
            and plan["hostedOwnerRequired"] is True and plan["outerOriginalLocksRequired"] is False
            and simple(plan["context"]) == context_ref and simple(plan["nativeBinding"]) == binding_ref,
            "Exact original Swift execution plan required")
    receipt_raw = archive.original(closure["producerReceipt"])
    receipt = decoded(receipt_raw)
    require(receipt["schema"] == "pinkha-completed-original-swift-generation-current-typecheck-v1"
            and receipt["status"] == "PASS_REUSED_ORIGINAL_SWIFT_GENERATION_AND_CURRENT_PROTOCOL_TYPECHECK"
            and receipt["phase"] == "swift-generation"
            and receipt["sourceManifestSHA256"] == MANIFEST_SHA and receipt["sourceTree"] == HEART_TREE
            and receipt["sourceCount"] == 2809 and receipt["bindingSHA256"] == digest(binding_raw)
            and receipt["ownerRef"] == binding["ownerRef"] and receipt["allKnownGroupsClosed"] is True
            and receipt["compilerToolBuilds"] == 0 and receipt["resolverInvocations"] == 0
            and receipt["sourceGenerationInvoked"] is False and receipt["generatedMessageTypecheckPassed"] is True
            and receipt["genuineGenerationReused"] is True and receipt["generatorInvocationsInCurrentContinuation"] == 0
            and receipt["generationOrigin"] == closure["generationOrigin"]
            and receipt["completedGeneration"] == closure["completedGeneration"]
            and receipt["originalInputsUnchanged"] is True and receipt["originalToolsUnchanged"] is True
            and receipt["allNineteenCurrentFilesPreserved"] is True
            and receipt["historical733UsedAsGate"] is False and receipt["sourcePromoted"] is False
            and receipt["nativeCompilation"] is False and receipt["InvocationNativeLink"] is False
            and receipt["currentAppAcceptance"] is False,
            "Actual original generation and complete Protocol typecheck required")
    # This is a source-provenance transfer, not reuse of a 27.0 binary module
    # or a claim that the old 692-file typecheck accepted the new compiler.
    require(receipt["toolchain"]["xcode"].strip() == "Xcode 27.0\nBuild version 27A266a"
            and receipt["toolchain"]["swift"] == HISTORICAL_SWIFT
            and receipt["hostedToolchainRelocation"]["compilerIdentityExact"] is True
            and receipt["hostedToolchainRelocation"]["moduleIdentityRewritten"] is False,
            "Whole historical 27.0 generation/typecheck compiler identity required")
    consumer_path = Path(current_toolchain["path"])
    require(consumer_path == EVIDENCE / "application-toolchain.json",
            "This Application run's literal toolchain observation path required")
    consumer_raw = API["read_regular"](consumer_path, 65536)
    body_matches(consumer_raw, current_toolchain)
    consumer = decoded(consumer_raw)
    require(consumer["schema"] == "pinkha-actual-application-toolchain-v1"
            and consumer["status"] == "PASS_ACTUAL_SELECTED_TOOLCHAIN_NOT_COMPILATION"
            and consumer["sourceCommit"] == snapshot["commit"]
            and consumer["developerDir"] == "/Applications/Xcode_27.2.app/Contents/Developer"
            and consumer["xcode"] == "Xcode 27.2\nBuild version 27B52"
            and consumer["swift"] == consumer["swiftc"] == current_swift == APPLICATION_SWIFT
            and consumer["physicalToolsInSelectedDeveloper"] is True
            and consumer["sdk"]["selector"] == "iphonesimulator"
            and consumer["sdk"]["physicalPathInSelectedDeveloper"] is True
            and consumer["compilerInvocations"] == 0
            and consumer["generationInvocations"] == 0,
            "Independent exact 27.2 Application compiler identity required")
    groups = []
    expected_current = {
        "original-xcode-version": ["xcodebuild", "-version"],
        "original-swift-version": ["xcrun", "swift", "--version"],
        "original-swift-target": ["xcrun", "swiftc", "-print-target-info"],
        "original-generated-swift-typecheck": [
            "xcrun", "swiftc", "-typecheck", "-module-name", "OtzariaGeneratedProtocolMessages",
            "-I", str(archive.root / phase / "swiftprotobuf-module"),
            "@" + receipt["protocolResponseFile"]["path"]],
    }
    for label in SWIFT_LABELS:
        result, _ = closed_owner_command(archive, phase + "/commands/" + label)
        require(result["argv"] == expected_current[label] and 0 < result["timeoutSeconds"]
                <= (900 if label == "original-generated-swift-typecheck" else 30),
                "Actual original identity/typecheck argv or bound differs")
        if label == "original-generated-swift-typecheck":
            require(result["cwd"] == str(archive.root / phase / "candidate-swift"),
                    "Original complete Protocol typecheck working source differs")
        groups.append(result["pgid"])
    require(groups == receipt["ownedGroups"] and set(groups) <= set(receipt["absentGroups"]),
            "All four current identity/typecheck command groups must be closed")
    require(receipt["generatedSourceMap"] == closure["generatedSourceMap"],
            "Original generated source map identity differs")
    map_raw = archive.original(receipt["generatedSourceMap"])
    mapping = decoded(map_raw)
    inputs_raw = archive.read("inputs/swift23/source-inputs.json")
    require(digest(inputs_raw) == SWIFT_INPUTS_SHA, "Whole immutable original Swift inputs differ")
    inputs = decoded(inputs_raw)
    before_raw = archive.original(receipt["currentConsumerBefore"])
    before = decoded(before_raw)
    predecessor = verify_swift_predecessor(archive, plan, receipt, mapping, inputs_raw, before)
    selected = verify_generated_checkout(archive, mapping, inputs, before, runtime, manifest_raw, snapshot)
    require(receipt["actualGeneratedProtocolFiles"] == selected["actualProtocolFiles"],
            "Original typecheck and selected Protocol membership differ")
    protocol_rows = [row for row in mapping["selectedSource"]
                     if row["relativePath"].startswith("Modules/ProtobufMessages/Sources/Protocol/")
                     and row["relativePath"].endswith(".swift")]
    response = "\n".join('"' + row["path"].replace("\\", "\\\\").replace('"', '\\"') + '"'
                         for row in protocol_rows) + "\n"
    require(archive.original(receipt["protocolResponseFile"]) == response.encode(),
            "Actual typecheck must consume the entire exact selected Protocol source family")
    custody = archive.read(phase + "/relocated-inputs/accepted-tools/source-custody.original.json")
    require(digest(custody) == SWIFT_CUSTODY_SHA, "Literal accepted tool source custody differs")
    required_refs = ("rawSwiftOutputs", "middlewareOutputs", "protocolResponseFile",
                     "hostedInputProjection", "hostedRelocationProof",
                     "originalToolCustodyBefore", "originalToolCustodyAfter",
                     "originalInputCustodyBefore", "originalInputCustodyAfter",
                     "copiedToolsBefore", "copiedToolsAfter",
                     "selectedHeartInputsBefore", "selectedHeartInputsAfter", "currentConsumerAfter")
    retained = {}
    for key in required_refs:
        raw = archive.original(receipt[key])
        retained[key] = retain("swift/" + key + ".original", raw)
    for before_key, after_key in (
        ("originalToolCustodyBefore", "originalToolCustodyAfter"),
        ("originalInputCustodyBefore", "originalInputCustodyAfter"),
        ("copiedToolsBefore", "copiedToolsAfter"),
        ("selectedHeartInputsBefore", "selectedHeartInputsAfter"),
    ):
        require(retained[before_key]["sha256"] == retained[after_key]["sha256"],
                "Original Swift source/tool identity changed during generation")
    require(decoded(archive.original(receipt["currentConsumerAfter"])) ==
            [{"reference": fact["original"], "metadata": fact["metadata"]} for fact in before],
            "All original current beforeimages must remain unchanged after generation")
    retained.update(
        jobReceipt=retain("swift/job-receipt.original.json", job_raw),
        receipt=retain("swift/receipt.original.json", receipt_raw),
        phaseClosure=retain("swift/phase-closure.original.json", closure_raw),
        generatedSourceMap=retain("swift/generated-source-map.original.json", map_raw),
        currentConsumerBefore=retain("swift/current-consumer-before.original.json", before_raw),
        literalInputs=retain("swift/source-inputs.original.json", inputs_raw),
        acceptedToolSourceCustody=retain("swift/source-custody.original.json", custody),
    )
    proof = API["write"](EVIDENCE / "current-generated-swift-admission.json", {
        "schema": "pinkha-current-hosted-app-generated-swift-admission-v1",
        "status": "PASS_GENUINE_GENERATED_SOURCE_AND_COMMITTED_SELECTION_NOT_NATIVE_LINK",
        "artifact": archive.record(), "ownerArtifact": owner_archive.record(),
        "generationOrigin": predecessor["generationOrigin"], "completedGeneration": predecessor,
        "actualTypecheckRunID": origin["runId"], "generatorInvocationsInCurrentContinuation": 0,
        "originals": retained, "committedSelection": selected,
        "sourceManifestSHA256": MANIFEST_SHA, "heartTree": HEART_TREE,
        "currentAppSourceCommit": snapshot["commit"], "currentAppSourceTree": snapshot["tree"],
        "sourceCommit": snapshot["commit"], "selectedSourceCount": selected["selectedSourceCount"],
        "protectedCurrentCount": selected["protectedCurrentCount"],
        "runtimeProfileFollower": selected["runtimeProfileFollower"],
        "compilerScope": {
            "historicalGenerationAndTypecheck": {
                "status": "SOURCE_PROVENANCE_REUSED",
                "toolchain": receipt["toolchain"], "typecheckRunId": origin["runId"],
                "acceptanceOnConsumerCompilerClaimed": False,
            },
            "currentApplicationCompiler": {
                "status": "IDENTITY_OBSERVED_FULL_APP_COMPILATION_PENDING",
                "observation": current_toolchain,
                "generatedSourceBytesAndDependenciesChanged": False,
                "historicalTypecheckRecredited": False,
                "generatorInvocations": 0,
            },
        },
        "allOriginalGeneratorRowsRetained": True, "sourceModifiedByThisReader": False,
        "genuineGeneratorProtectedRowsNormalized": False, "testsExecutedNow": 0,
        "InvocationNativeLink": False, "applicationAcceptanceClaimed": False,
    })
    archive.zip.close()
    owner_archive.zip.close()
    return {"receipt": retained["receipt"], "generatedSourceMap": retained["generatedSourceMap"],
            "phaseClosure": retained["phaseClosure"], "jobReceipt": retained["jobReceipt"],
            "admission": proof}
