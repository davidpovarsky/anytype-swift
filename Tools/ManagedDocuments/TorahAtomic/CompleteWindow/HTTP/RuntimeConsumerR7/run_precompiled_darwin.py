#!/usr/bin/env python3
"""SOURCE-ONLY: one already compiled cumulative6843 XCTest, no build or resolver."""
import argparse
from datetime import datetime, timezone
import fcntl
import hashlib
import importlib.util
import json
import os
from pathlib import Path
import plistlib
import re
import select
import signal
import stat
import sys
import threading
import time

WORKSPACE = Path("/Users/m1/builds/pro02-unified-documents-sdk-20261201")
EVIDENCE_PARENT = Path("/Users/m1/validation/pinkha-managed-p1-a1076ca/pro02-native-editor")
SOURCE = "6843cf2a012940d9048c97e52dbc99b5640eb812"
NATIVE = "884f17a5450f3d2a384a9572fafb6a0f2a36ad61"
SELECTOR = "NativeStructuralCompleteHTTPTests/testActualCompleteStatusAndOwnerDrainRetainFirstACK"
C9_SHA = "ba688a791cc5d5a0c3c6008cc4a90cd2132805b83e9a0f0571682951883f21ef"
R1_SHA = "0790a48f3eeb5915fd4c22a0dce57a9ac8a50df1a5e69cc252c61826e45cb7f2"
PRECOMPILE_SHA = "e4db5ad45cc9b41dc91222cb7ba84d029051b6ed652e38ba2c4f1fffafad4341"
SCHEMA_SHA = "734d677aaf366e93ba44a72fbe53c503ae5d66165de7e456eafa4dd7031ddb00"
INVENTORY_FORMATS_SHA = "280b3c33cec4e694b435077c827d679f0d899065165b50fdba84e90e07873638"
SOURCE_MANIFEST_SHA = "8c782bf95bb94f073c97f971e7bf5b17e628f9e7e22ed5127a926c619413f6fc"
CONTRACT = "pinkha-complete-darwin-runtime-v1"
MAX_META = 8 << 20
PYTHON = ("/opt/homebrew/Cellar/python@3.12/3.12.16/Frameworks/Python.framework/Versions/3.12/bin/python3.12",
          34640, "ab825fde913c394f6fb8dc57da39108ad98e1827a5404119993de3d3bc6d8fb7")
# Exec replaces this one owned metadata process; xcrun argv is unchanged.
# C9 keeps stdout in its original log. Only stderr gets a fresh private file.
VERSION_STDERR_EXEC = ("import os,sys;"
    "fd=os.open(sys.argv[1],os.O_WRONLY|os.O_CREAT|os.O_EXCL|os.O_NOFOLLOW|os.O_CLOEXEC,0o600);"
    "os.dup2(fd,2);os.close(fd);"
    "os.execv('/usr/bin/xcrun',['/usr/bin/xcrun','swift','--version'])")
LOCK = "Modules/PinkhaAnyIntegration/Package.resolved"
OBJECT_PATHS = {
    "Modules/PinkhaAnyHost/Sources/PinkhaAnyHost/AnyStructuralDocumentStore.swift": "/Users/m1/builds/pro02-unified-documents-sdk-20261201/.build-sdk/out/Intermediates.noindex/PinkhaAnyHost.build/Debug/PinkhaAnyHost-t.build/Objects-normal/arm64/AnyStructuralDocumentStore.o",
    "Modules/PinkhaAnyHost/Tests/PinkhaAnyHostTests/NativeStructuralCompleteHTTPBridge.swift": "/Users/m1/builds/pro02-unified-documents-sdk-20261201/.build-sdk/out/Intermediates.noindex/PinkhaAnyHost.build/Debug/PinkhaAnyHostTests-p.build/Objects-normal/arm64/NativeStructuralCompleteHTTPBridge.o",
    "Modules/PinkhaAnyHost/Tests/PinkhaAnyHostTests/NativeStructuralCompleteHTTPTests.swift": "/Users/m1/builds/pro02-unified-documents-sdk-20261201/.build-sdk/out/Intermediates.noindex/PinkhaAnyHost.build/Debug/PinkhaAnyHostTests-p.build/Objects-normal/arm64/NativeStructuralCompleteHTTPTests.o"
}


R7_SERIALIZATION_EXCEPTION = {'contract': 'pinkha-complete-r7-receipt-serialization-exception-v1',
 'precompileController': {'bytes': 82977,
                          'sha256': 'c4d8aab626e040ffd4b35c21fc65677b9fb781bf0f842a5314280c1c44a49c23'},
 'retainedFinalResult': {'bytes': 54365,
                         'sha256': 'a834af402fd49af83b16ede8981b6c102ed12fa8a653b08322a8faf5b8350c09'},
 'retainedFinalState': 'FAIL_RETAINED_NO_RETRY',
 'exactErrors': [{'type': 'RuntimeError', 'message': 'original-process-receipt-changed'},
                 {'type': 'RuntimeError', 'message': 'original-process-receipt-changed'}],
 'canonicalProcessJSON': {'encoding': 'UTF-8 json.dumps ensure_ascii=False sort_keys=True compact '
                                      'separators allow_nan=False then LF',
                          'buildSHA256': '8f0c032d4f1a424d3d32bf092179c1aff8b2228f794357ba092d0aef89c1fb51',
                          'binPathSHA256': '3121d19cc8863262de43d147c57ebc8813e0af98636577f8810da9cbeee0b866'},
 'rootIntake': {'path': '/mnt/development/projects/evidence/pro02-structural-complete-status-drain-http-20261202/swift-precompile-actual-r7-root-intake-r1/root-intake.json',
                'bytes': 8816,
                'sha256': 'e336dda92084690a7e288e3c8af29b4240e0c8c689adb4b5f9a5986bc3cbba06'},
 'independentReview': {'path': '/mnt/development/projects/evidence/pro02-structural-complete-status-drain-http-20261202/swift-precompile-actual-r7-contracts-audit-review-r1/review.json',
                       'bytes': 23647,
                       'sha256': '7dc009936eadfb0b17f915c45b15d7f4c7eb20dcfe74ef8fc706d01db70c28d0'},
 'rootLiveRead': {'path': '/mnt/development/projects/evidence/pro02-structural-complete-status-drain-http-20261202/swift-precompile-actual-r7-root-live-read-r1/live-read.json',
                  'bytes': 4858,
                  'sha256': '25f4175bbb883047b0aeaee74bcb6937ff6b0012f29d74bb038e884d2772e83b'}}


class Refused(Exception):
    pass


class LeaseCancelled(BaseException):
    pass


def require(ok, code):
    if not ok:
        raise Refused(code)


def sha(raw):
    return hashlib.sha256(raw).hexdigest()


def parse_json(raw):
    def pairs(items):
        result = {}
        for k, v in items:
            require(k not in result, "duplicate-json-key")
            result[k] = v
        return result
    return json.loads(raw, object_pairs_hook=pairs,
                      parse_constant=lambda _: (_ for _ in ()).throw(Refused("nonfinite-json")))


def canonical(path):
    p = Path(path)
    require(p.is_absolute() and p.resolve() == p, "canonical-path-required")
    return p


def file_body(path, maximum, owner=None):
    p = canonical(path)
    s = p.lstat()
    require(stat.S_ISREG(s.st_mode) and 0 <= s.st_size <= maximum and
            (owner is None or s.st_uid == owner), "bounded-regular-file-required")
    fd = os.open(p, os.O_RDONLY | os.O_NOFOLLOW | os.O_CLOEXEC)
    try:
        before = os.fstat(fd)
        require((before.st_dev, before.st_ino, before.st_size) ==
                (s.st_dev, s.st_ino, s.st_size), "file-open-race")
        raw = bytearray()
        while len(raw) < before.st_size:
            part = os.read(fd, min(1 << 20, before.st_size - len(raw)))
            require(bool(part), "short-read")
            raw.extend(part)
        require(os.read(fd, 1) == b"", "file-grew")
        after = os.fstat(fd)
        require((before.st_dev, before.st_ino, before.st_size, before.st_mtime_ns, before.st_ctime_ns) ==
                (after.st_dev, after.st_ino, after.st_size, after.st_mtime_ns, after.st_ctime_ns),
                "file-changed")
        return bytes(raw)
    finally:
        os.close(fd)


def pin(row, maximum=MAX_META):
    require(isinstance(row, dict) and set(row) == {"path", "bytes", "sha256"} and
            type(row["bytes"]) is int and 0 < row["bytes"] <= maximum and
            re.fullmatch(r"[0-9a-f]{64}", row["sha256"]) is not None, "closed-file-pin")
    raw = file_body(row["path"], maximum)
    require(len(raw) == row["bytes"] and sha(raw) == row["sha256"], "pinned-file-changed")
    return raw


def private_directory(path):
    p = canonical(path)
    s = p.lstat()
    require(stat.S_ISDIR(s.st_mode) and s.st_uid == 501 and
            stat.S_IMODE(s.st_mode) & 0o077 == 0, "owned-private-directory-required")
    return p


def schema_check(value, schema, root):
    """Only the frozen small JSON-schema vocabulary, not an external parser/install."""
    if "$ref" in schema:
        require(schema["$ref"] == "#/$defs/filePin", "unsupported-frozen-schema-ref")
        schema_check(value, root["$defs"]["filePin"], root)
        return
    if "type" in schema:
        kind = schema["type"]
        types = {"object": dict, "array": list, "string": str, "integer": int,
                 "null": type(None), "boolean": bool}
        require(kind in types and type(value) is types[kind], "artifact-schema-type")
    if "const" in schema:
        require(type(value) is type(schema["const"]) and value == schema["const"], "artifact-schema-const")
    if "enum" in schema:
        require(any(type(value) is type(v) and value == v for v in schema["enum"]), "artifact-schema-enum")
    if isinstance(value, dict):
        require(set(schema.get("required", [])).issubset(value), "artifact-schema-required")
        if schema.get("additionalProperties") is False:
            require(set(value).issubset(schema.get("properties", {})), "artifact-schema-unknown-key")
        for key, part in schema.get("properties", {}).items():
            if key in value:
                schema_check(value[key], part, root)
    if isinstance(value, list):
        require(len(value) >= schema.get("minItems", 0) and
                len(value) <= schema.get("maxItems", 100000), "artifact-schema-array-bound")
        for part in value:
            if "items" in schema:
                schema_check(part, schema["items"], root)
    if isinstance(value, str):
        require(len(value) >= schema.get("minLength", 0), "artifact-schema-string-bound")
        if "pattern" in schema:
            require(re.search(schema["pattern"], value) is not None, "artifact-schema-pattern")
    if type(value) is int:
        require(value >= schema.get("minimum", value), "artifact-schema-minimum")
    for item in schema.get("allOf", []):
        schema_check(value, item, root)
    if "if" in schema:
        matched = True
        try:
            schema_check(value, schema["if"], root)
        except Refused:
            matched = False
        if matched and "then" in schema:
            schema_check(value, schema["then"], root)


def load_original(row, expected, name):
    raw = pin(row)
    require(sha(raw) == expected, "original-controller-hash")
    spec = importlib.util.spec_from_file_location(name, row["path"])
    module = importlib.util.module_from_spec(spec)
    # Only at an admitted runtime; no main/materialize/resolver/compiler invocation.
    exec(compile(raw, row["path"], "exec"), module.__dict__)
    return module


def source_inventory(c9, source_manifest, derived_lock):
    entries = source_manifest["entries"]
    require(source_manifest["sourceCommit"] == SOURCE and source_manifest["entryCount"] == 498 and
            len(entries) == 498 and len({x["path"] for x in entries}) == 498,
            "exact-cumulative622-source-closure")
    expected = {r["path"]: {k: r[k] for k in ("path", "mode", "bytes", "sha256")} for r in entries}
    actual_lock = file_body(WORKSPACE / LOCK, 1 << 20, 501)
    require(actual_lock == derived_lock, "actual-generated-integration-lock-changed")
    expected[LOCK] = {"path": LOCK, "mode": "100644", "bytes": len(derived_lock), "sha256": sha(derived_lock)}
    actual = c9.inventory()  # Original four-root enumeration, not c9's old 496-file report.
    require({x["path"]: x for x in actual} == expected, "source-or-mode-drift")
    return actual


def member_inventory(bundle, name, manifest):
    require(set(manifest) == {"contract", "bundlePath", "testProductName", "directories",
                             "entries", "entryCount", "regularFileBytes"} and
            manifest["contract"] == "pinkha-structural-complete-swift-xctest-members-v1" and
            manifest["bundlePath"] == str(bundle) and manifest["testProductName"] == name,
            "actual-xctest-member-format")
    wanted, actual, actual_dirs, total = {}, [], [], 0
    require(manifest["entryCount"] == len(manifest["entries"]) and
            0 < manifest["entryCount"] <= 16384, "xctest-member-count")
    for row in manifest["entries"]:
        require(row["kind"] in ("regular", "symlink") and
                set(row) == ({"path", "kind", "mode", "bytes", "sha256"} |
                             ({"linkTarget"} if row["kind"] == "symlink" else set())),
                "xctest-member-fields")
        relative = Path(row["path"])
        require(not relative.is_absolute() and relative.parts and
                all(x not in ("", ".", "..") for x in relative.parts) and
                len(row["path"].encode()) <= 4096 and row["path"] not in wanted,
                "xctest-member-path")
        wanted[row["path"]] = row
    require(manifest["entries"] == sorted(manifest["entries"], key=lambda x: x["path"]),
            "xctest-member-order")
    for current, dirs, names in os.walk(bundle, followlinks=False):
        here = Path(current)
        s = here.lstat()
        require(here.resolve() == here and stat.S_ISDIR(s.st_mode) and s.st_uid == 501,
                "xctest-directory-escape")
        actual_dirs.append({"path": str(here.relative_to(bundle)), "mode": format(stat.S_IMODE(s.st_mode), "04o")})
        require(len(actual_dirs) <= 16384, "xctest-directory-count-bound")
        for directory in dirs:
            require(not (here / directory).is_symlink(), "xctest-directory-link-refused")
        for filename in names:
            p = here / filename
            s = p.lstat()
            require(s.st_uid == 501, "xctest-member-owner")
            relative = str(p.relative_to(bundle))
            row = {"path": relative, "mode": format(stat.S_IMODE(s.st_mode), "04o")}
            if stat.S_ISLNK(s.st_mode):
                link = os.readlink(p)
                require(link and not Path(link).is_absolute() and ".." not in Path(link).parts,
                        "xctest-link-domain")
                destination = p.resolve(strict=True)
                require(bundle in destination.parents and destination.is_file() and
                        str(destination.relative_to(bundle)) in wanted, "xctest-link-target")
                raw = os.fsencode(link)
                row.update(kind="symlink", linkTarget=link)
            else:
                require(stat.S_ISREG(s.st_mode), "xctest-special-member")
                raw = file_body(p, 256 << 20, 501)
                total += len(raw)
                require(total <= 512 << 20, "xctest-total-bound")
                row["kind"] = "regular"
            row.update(bytes=len(raw), sha256=sha(raw))
            actual.append(row)
            require(len(actual) <= 16384, "xctest-actual-entry-bound")
    actual.sort(key=lambda x: x["path"])
    actual_dirs.sort(key=lambda x: x["path"])
    require(actual == manifest["entries"] and actual_dirs == manifest["directories"] and
            total == manifest["regularFileBytes"], "actual-xctest-bundle-drift")
    return {"files": len(actual), "bytes": total,
            "manifestSHA256": sha(json.dumps(manifest, ensure_ascii=True, sort_keys=True,
                                            indent=2).encode() + b"\n")}


def verify_exact_r7_processes(final_raw, build_raw, metadata_raw):
    """Validate only the immutable R7 serialized DATA; this grants no authority."""
    for raw, count, digest in (
        (final_raw, 54365, "a834af402fd49af83b16ede8981b6c102ed12fa8a653b08322a8faf5b8350c09"),
        (build_raw, 24705, "35d0656ba217e1a22d6e25107afa4add1b29a5c8abe4a74d89020c1bf88f7530"),
        (metadata_raw, 6874, "ae2251acbe95858c7ad003560c1511c61d2edf28a6eb78bc7da9f788440dd61c"),
    ):
        require(type(raw) is bytes and len(raw) == count and sha(raw) == digest,
                "exact-r7-serialized-receipt-required")
    final, build, metadata = (json.loads(raw) for raw in (final_raw, build_raw, metadata_raw))
    require(final["state"] == "FAIL_RETAINED_NO_RETRY" and
            final["runnerSHA256"] == "c4d8aab626e040ffd4b35c21fc65677b9fb781bf0f842a5314280c1c44a49c23" and
            final["sourceCommit"] == "6843cf2a012940d9048c97e52dbc99b5640eb812" and
            final["processReceiptErrors"] == [
                {"type": "RuntimeError", "message": "original-process-receipt-changed"},
                {"type": "RuntimeError", "message": "original-process-receipt-changed"}] and
            not any(k in final for k in ("failure", "finalObservationError",
                                          "stateBeforeFinalObservationRefusal")),
            "only-exact-r7-retained-serialization-failure")
    require(final["build"] == build and final["binPath"] == metadata,
            "complete-original-process-json-equality-required")
    for process, digest in (
        (build, "8f0c032d4f1a424d3d32bf092179c1aff8b2228f794357ba092d0aef89c1fb51"),
        (metadata, "3121d19cc8863262de43d147c57ebc8813e0af98636577f8810da9cbeee0b866"),
    ):
        canonical = (json.dumps(process, ensure_ascii=False, sort_keys=True,
                                separators=(",", ":"), allow_nan=False) + "\n").encode()
        require(sha(canonical) == digest, "complete-r7-process-canonical-digest")
        require(process["exitCode"] == 0 and process["ownedGroupGone"] is True and
                process["timedOut"] is False and not process["termination"] and
                process["executionError"] is None and not process["executionErrors"] and
                process["resources"], "exact-r7-process-or-drain-refused")
    require(final["buildCommands"] == final["binPathCommands"] == 1 and
            final["resolverInvocations"] == final["testProcessInvocations"] ==
            final["nativeRuntimeInvocations"] == 0 and
            all(final[k] is False for k in ("runtimeQualified", "keyboardActivated",
                                            "uiAcceptance", "protectedIdentityAccepted")),
            "exact-r7-compile-only-accounting-required")
    return final, build, metadata


def require_exact_r7_root(root, artifact, artifact_pin):
    """A separate root receipt is mandatory; no FAIL result qualifies itself."""
    require(set(root) == {"contract", "state", "sourceCommit", "artifactManifest",
                          "actualCompileResult", "actualBinPathResult", "actualFinalResult",
                          "receiptSerializationException"} and
            root["contract"] == "pinkha-complete-darwin-compile-root-qualification-v2" and
            root["state"] == "QUALIFIED_EXACT_R7_COMPILE_ONLY_WRAPPER_FAILURE_RETAINED" and
            root["sourceCommit"] == "6843cf2a012940d9048c97e52dbc99b5640eb812" and
            root["artifactManifest"] == artifact_pin and
            root["actualCompileResult"] == artifact["compileResult"] and
            root["actualBinPathResult"] == artifact["binPathResult"] and
            root["actualFinalResult"]["bytes"] == 54365 and
            root["actualFinalResult"]["sha256"] ==
                "a834af402fd49af83b16ede8981b6c102ed12fa8a653b08322a8faf5b8350c09",
            "separate-exact-r7-root-compile-qualification-required")
    require(root["receiptSerializationException"] == R7_SERIALIZATION_EXCEPTION,
            "closed-root-r7-serialization-provenance-required")


def verify_artifact(a, c9):
    require(sha(pin(a["precompileContract"])) == PRECOMPILE_SHA and
            sha(pin(a["artifactSchema"])) == SCHEMA_SHA and
            sha(pin(a["sourceManifest"])) == SOURCE_MANIFEST_SHA and
            sha(pin(a["inventoryFormats"])) == INVENTORY_FORMATS_SHA, "frozen-precompile-packet")
    schema = parse_json(pin(a["artifactSchema"]))
    artifact = parse_json(pin(a["artifactManifest"]))
    schema_check(artifact, schema, schema)  # Null draft cannot pass.
    require(artifact["rootCompileQualification"] is None, "artifact-cannot-self-qualify")
    root = parse_json(pin(a["rootCompileQualification"]))
    # R6 remains frozen for ordinary PASS. This successor admits only the
    # separately qualified immutable R7 serialization case, preserving its FAIL.
    require_exact_r7_root(root, artifact, a["artifactManifest"])
    final, build, metadata = verify_exact_r7_processes(
        pin(root["actualFinalResult"]), pin(artifact["compileResult"]), pin(artifact["binPathResult"]))
    producer = parse_json(pin(artifact["producerInput"]))
    require(final["contract"] == "pinkha-complete-status-swift-precompile-result-v1" and
            final["sourceCommit"] == SOURCE and final["sourceTree"] == artifact["sourceTree"] and
            final["artifactManifest"] == a["artifactManifest"] and
            final["sourceManifestSHA256"] == artifact["sourceManifestSHA256"] and
            final["sourceArchiveSHA256"] == artifact["sourceArchiveSHA256"] and
            final["admissionSHA256"] == artifact["producerInput"]["sha256"] and
            final["runnerSHA256"] == producer["runnerSHA256"] and
            final["priorFoundation"] == artifact["priorFoundation"] and
            final["toolchain"] == artifact["toolchain"] and
            final["build"] == build and final["binPath"] == metadata and
            final["buildCommands"] == final["binPathCommands"] == 1 and
            final["resolverInvocations"] == final["testProcessInvocations"] ==
            final["nativeRuntimeInvocations"] == 0 and
            all(final[k] is False for k in ("runtimeQualified", "keyboardActivated",
                                            "uiAcceptance", "protectedIdentityAccepted")),
            "actual-final-precompile-receipt-required")
    require(build["command"] == artifact["compileArgv"] and
            metadata["command"] == artifact["binPathArgv"], "actual-original-compile-command")
    for process in (build, metadata):
        require(process["exitCode"] == 0 and process["ownedGroupGone"] is True and
                process["timedOut"] is False and not process["termination"] and
                process["executionError"] is None and not process["executionErrors"] and
                process["resources"], "compile-process-or-drain-refused")
        for resource in process["resources"]:
            c9.require_resource_observation(resource)
    for key in ("resourcesBefore", "resourcesBeforeArtifactReceipt", "resourcesAfter"):
        c9.require_resource_observation(final[key])
    for key in ("producerInput", "compileResult", "binPathResult", "sourceBefore", "sourceAfter",
                "locksBefore", "locksAfter", "dependenciesBefore", "dependenciesAfter"):
        pin(artifact[key])
    prior = artifact["priorFoundation"]
    for key in ("resolverResult", "resolverRootQualification", "componentsResult",
                "componentsRootQualification", "derivedIntegrationLock", "originalFailedComponentsResult",
                "originalEnginePhase", "enginePartialRootQualification", "failedIntegrationResult",
                "failedIntegrationProcess", "failedIntegrationLog", "integrationPartialRootQualification",
                "correctedIntegrationResult", "correctedIntegrationProcess", "correctedIntegrationLog",
                "correctedIntegrationPartialRootQualification", "remainingControllerSourceReview",
                "runtimeAdmission", "actualEffectiveSourceInventory", "failedHostResult",
                "failedHostProcess", "failedHostLog", "hostPartialRootQualification",
                "hostSourceImpactReview"):
        pin(prior[key])
    # Producer serializations are finite original observations, separately pinned
    # and joined by the root compile receipt; they are not authority from a label.
    expected_deps = parse_json(pin(artifact["dependenciesAfter"]))
    require(pin(artifact["dependenciesBefore"]) == pin(artifact["dependenciesAfter"]),
            "compile-dependency-inventory-drift")
    require(isinstance(expected_deps, list), "original-dependency-inventory-list-required")
    actual_deps = c9.dependency_inventory()
    require(actual_deps == expected_deps, "live-original-dependency-drift")
    source = source_inventory(c9, parse_json(pin(a["sourceManifest"])),
                              pin(prior["derivedIntegrationLock"], 1 << 20))
    expected_source = {"contract": "pinkha-structural-complete-swift-effective-source-v1",
                       "sourceCommit": SOURCE, "sourceManifestSHA256": SOURCE_MANIFEST_SHA,
                       "derivedIntegrationLock": prior["derivedIntegrationLock"], "entries": source}
    require(pin(artifact["sourceBefore"]) == pin(artifact["sourceAfter"]) and
            parse_json(pin(artifact["sourceAfter"])) == expected_source,
            "actual-compile-source-inventory-drift")
    locks = [row for row in source if row["path"].endswith("/Package.resolved")]
    expected_locks = parse_json(pin(artifact["locksAfter"]))
    require(pin(artifact["locksBefore"]) == pin(artifact["locksAfter"]) and expected_locks == locks,
            "compile-or-live-lock-inventory-drift")
    tool = artifact["toolchain"]
    tool_pin = {k: tool[k] for k in ("path", "bytes", "sha256")}
    pin(tool_pin, 512 << 20)
    # No xcrun --show-bin-path or compiler command is run here; its original
    # actual observation is a pinned compile prerequisite.
    bindir = canonical(artifact["binDirectory"])
    require(bindir == WORKSPACE / ".build-sdk/out/Products/Debug" and bindir.is_dir(),
            "actual-observed-swiftbuild-bin-directory")
    bundle = canonical(artifact["xctestBundle"]["path"])
    require(bundle.parent == bindir and bundle.name == artifact["testProductName"] + ".xctest",
            "actual-selected-test-product")
    require(artifact["buildSystem"] == "swiftbuild", "only-observed-original-build-backend")
    name = "PinkhaAnyHostTests"
    executable = bundle / "Contents/MacOS" / name
    require(artifact["testProductName"] == name and
            Path(artifact["xctestBundle"]["executable"]["path"]) == executable,
            "no-test-layout-fallback")
    pin(artifact["xctestBundle"]["executable"], 256 << 20)
    plist = parse_plist(pin(artifact["xctestBundle"]["infoPlist"], 1 << 20))
    require(Path(artifact["xctestBundle"]["infoPlist"]["path"]) == bundle / "Contents/Info.plist" and
            plist.get("CFBundleExecutable") == name, "actual-xctest-plist")
    members = member_inventory(bundle, name, parse_json(pin(artifact["xctestBundle"]["memberManifest"])))
    object_paths = set()
    for row in artifact["objectWitnesses"]:
        require(row["sourceRelativePath"] not in object_paths, "duplicate-compiled-object-witness")
        object_paths.add(row["sourceRelativePath"])
        require(row["sourceRelativePath"] in OBJECT_PATHS and
                str(canonical(row["object"]["path"])) == OBJECT_PATHS[row["sourceRelativePath"]],
                "compiled-object-not-at-explicit-original-backend-path")
        pin(row["object"], 128 << 20)
    require(object_paths == set(OBJECT_PATHS), "three-original-object-witnesses")
    return artifact, {"sourceFiles": len(source),
                      "sourceInventorySHA256": sha(json.dumps(source, sort_keys=True).encode()),
                      "lockInventorySHA256": sha(json.dumps(locks, sort_keys=True).encode()),
                      "dependencyInventorySHA256": sha(json.dumps(actual_deps, sort_keys=True).encode()),
                      "testBundle": members, "artifactSHA256": a["artifactManifest"]["sha256"]}


def parse_plist(raw):
    value = plistlib.loads(raw)
    require(isinstance(value, dict), "plist-object-required")
    return value


def private_handshake(a, expected):
    p = canonical(a["handshakePath"])
    private_directory(p.parent)
    s = p.lstat()
    require(s.st_uid == 501 and s.st_nlink == 1 and stat.S_IMODE(s.st_mode) & 0o077 == 0,
            "private-native-handshake-required")
    raw = file_body(p, 1 << 20, 501)
    require(sha(raw) == expected, "unchanged-native-handshake-required")
    value = parse_json(raw)
    require(value.get("protocol") == "pinkha-native-complete-status-drain-http-v1" and
            value.get("nativeSourceCommit") == NATIVE and
            value.get("gateInputSHA256") == a["nativeGateInputSHA256"], "native-provenance")
    # The original Swift loader validates all closed keys, URL, body and identity.
    return raw


def write_private(path, value):
    raw = (json.dumps(value, sort_keys=True, indent=2) + "\n").encode()
    require(len(raw) <= MAX_META, "runtime-receipt-bound")
    fd = os.open(path, os.O_WRONLY | os.O_CREAT | os.O_EXCL | os.O_NOFOLLOW, 0o600)
    with os.fdopen(fd, "wb") as f:
        f.write(raw)
        f.flush()
        os.fsync(f.fileno())


def toolchain_version_command(stderr_path):
    python = Path(sys.executable).resolve()
    require(str(python) == PYTHON[0], "same-pinned-runtime-python")
    body = file_body(python, 1 << 20)
    require((len(body), sha(body)) == PYTHON[1:], "pinned-runtime-python-drift")
    return [str(python), "-I", "-c", VERSION_STDERR_EXEC, str(canonical(stderr_path))]


def watch_stdin_lease(fd, stopped, deadline, lease_lost):
    # One reader, no Python buffered stdin lock, no new deadline allowance.
    try:
        while not stopped.is_set():
            left = deadline - time.monotonic()
            if left <= 0:
                break
            ready, _, _ = select.select([fd], [], [], min(0.1, left))
            if ready:
                os.read(fd, 1)  # Either EOF or one byte revokes the same lease.
                break
    finally:
        if not stopped.is_set():
            lease_lost()


def stop_stdin_lease(watcher, stopped, deadline):
    stopped.set()
    if watcher is None:
        return True
    if watcher.ident is None:
        return False  # A failed/interrupted start is not proven joined.
    # This join consumes the existing invocation reserve, at most one second.
    watcher.join(max(0.0, min(1.0, deadline - time.monotonic())))
    return not watcher.is_alive()


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--admission", required=True)
    p.add_argument("--admission-sha256", required=True)
    p.add_argument("--handshake-sha256", required=True)
    p.add_argument("--native-deadline-utc", required=True)
    args = p.parse_args()
    require(sys.platform == "darwin" and os.getuid() == os.geteuid() == 501, "normal-original-mac-owner")
    os.umask(0o077)
    sys.dont_write_bytecode = True
    os.environ["GIT_OPTIONAL_LOCKS"] = "0"
    raw = file_body(args.admission, MAX_META, 501)
    require(sha(raw) == args.admission_sha256, "runtime-admission-pin")
    a = parse_json(raw)
    require(set(a) == {"contract", "state", "selfSHA256", "sourceCommit", "nativeSourceCommit",
                       "nativeGateInputSHA256", "precompileContract", "artifactSchema", "sourceManifest", "inventoryFormats",
                       "artifactManifest", "rootCompileQualification", "originalC9", "originalR1",
                       "reservation", "runtimeTimeoutSeconds", "handshakePath", "swiftResultPath",
                       "privateRoot", "evidencePath"}, "closed-runtime-admission")
    require(a["contract"] == "pinkha-complete-darwin-runtime-admission-v1" and
            a["state"] == "ADMITTED_RUNTIME_ONCE" and a["sourceCommit"] == SOURCE and
            a["nativeSourceCommit"] == NATIVE and
            sha(file_body(__file__, MAX_META, 501)) == a["selfSHA256"], "admitted-original-runtime-source")
    require(re.fullmatch(r"[0-9a-f]{64}", a["nativeGateInputSHA256"]) is not None and
            re.fullmatch(r"[0-9a-f]{64}", args.handshake_sha256) is not None,
            "exact-runtime-provenance-hashes")
    reserve = a["reservation"]
    require(set(reserve) == {"deadlineUTC", "incrementalDiskBytes", "systemMarginBytes",
                            "remainingPeerGrowthBytes", "ownerCoordinationReceipt"} and
            type(reserve["incrementalDiskBytes"]) is int and
            type(reserve["systemMarginBytes"]) is int and
            type(reserve["remainingPeerGrowthBytes"]) is int and
            type(a["runtimeTimeoutSeconds"]) is int and
            reserve["incrementalDiskBytes"] == 512 << 20 and
            reserve["systemMarginBytes"] == 5 << 30 and reserve["remainingPeerGrowthBytes"] == 2 << 30 and
            a["runtimeTimeoutSeconds"] == 120, "fresh-original-capacity-reservation")
    pin(reserve["ownerCoordinationReceipt"])
    deadline = datetime.fromisoformat(reserve["deadlineUTC"]).timestamp()
    require(time.time() + 125 < deadline <= datetime.fromisoformat(args.native_deadline_utc).timestamp()
            <= time.time() + 360, "original-native-context-runtime-deadline")
    private_root = private_directory(a["privateRoot"])
    for name, basename in (("handshakePath", "native-handshake.json"), ("swiftResultPath", "swift-result.json")):
        path = canonical(a[name])
        require(path.parent == private_root and path.name == basename, "fixed-original-private-role")
    require(not Path(a["swiftResultPath"]).exists(), "exclusive-original-swift-result")
    private_handshake(a, args.handshake_sha256)
    evidence = canonical(a["evidencePath"])
    require(evidence.parent == EVIDENCE_PARENT and
            re.fullmatch(r"complete-status-drain-runtime-r[0-9]+", evidence.name) is not None and
            not evidence.exists(), "fresh-scoped-runtime-evidence")
    # No new shared lock. Use the original component-workspace lock.
    lockfd = os.open(WORKSPACE / "pro02-source-component.lock", os.O_RDWR | os.O_NOFOLLOW)
    require(os.fstat(lockfd).st_uid == 501, "original-lock-owner")
    fcntl.flock(lockfd, fcntl.LOCK_EX | fcntl.LOCK_NB)
    evidence.mkdir(mode=0o700)
    result = {"contract": CONTRACT, "state": "FAILED_RETAINED", "sourceCommit": SOURCE,
              "nativeSourceCommit": NATIVE, "nativeGateInputSHA256": a["nativeGateInputSHA256"],
              "admissionSHA256": sha(raw), "handshakeSHA256": args.handshake_sha256,
              "artifactSHA256": a["artifactManifest"]["sha256"], "ownedGroupGone": False,
              "runtimeQualified": False, "keyboardActivated": False, "productionActivation": False,
              "nativeRuntimeInvocations": 0, "compilerInvocations": 0, "resolverInvocations": 0}
    c9 = None
    before = None
    invoked = False
    stopped = threading.Event()
    watcher = None
    lease_deadline = time.monotonic() + max(0.0, deadline - time.time())
    version_stderr = None
    cancellation = {"marked": False, "signal": None, "owned": False, "cleanup": False}
    cancellation_signals = (signal.SIGTERM, signal.SIGHUP, signal.SIGALRM, signal.SIGINT)
    entered_phases = []
    def disarm_cancellation():
        signal.setitimer(signal.ITIMER_REAL, 0)
        for sig in cancellation_signals:
            signal.signal(sig, signal.SIG_IGN)
    def cancel(signum, _frame):
        if cancellation["marked"]:
            return
        cancellation.update(marked=True, signal=signum)
        disarm_cancellation()
        # Never throw asynchronously into the ORIGINAL owned helper/drain.
        # Its unchanged resource sample is the safe cancellation boundary.
        if not cancellation["owned"] and not cancellation["cleanup"]:
            raise LeaseCancelled()
    def check_cancelled():
        if cancellation["marked"]:
            raise LeaseCancelled()
    def guarded_resources():
        check_cancelled()
        return r1.resources()
    def owned_phase(command, name, environment, timeout, budget):
        check_cancelled()
        entered_phases.append(name)
        cancellation["owned"] = True
        try:
            answer = c9.wait_owned_process(command, evidence, name, environment,
                                          timeout, guarded_resources, budget)
        finally:
            cancellation["owned"] = False
        check_cancelled()
        return answer
    try:
        for sig in cancellation_signals:
            signal.signal(sig, cancel)
        # Fixed absolute verification/runtime budget; c9 owns the 125s drain reserve.
        signal.setitimer(signal.ITIMER_REAL, deadline - time.time() - 125)
        watcher = threading.Thread(target=watch_stdin_lease,
            args=(sys.stdin.fileno(), stopped, lease_deadline,
                  lambda: os.kill(os.getpid(), signal.SIGTERM)), daemon=True)
        watcher.start()
        c9 = load_original(a["originalC9"], C9_SHA, "original_c9_runtime_helpers")
        r1 = load_original(a["originalR1"], R1_SHA, "original_r1_resources")
        artifact, before = verify_artifact(a, c9)
        budget = c9.OwnedDiskBudget(reserve, evidence)
        c9.require_resource_observation(c9.observed_resources(guarded_resources, budget, "precompiled-runtime-admission"))
        environment = dict(os.environ)
        for key in list(environment):
            if key.startswith(("PINKHA_TORAH_NATIVE_", "PINKHA_STRUCTURAL_COMPLETE_")) or key in (
                    "PINKHA_MANAGED_STRUCTURAL_NATIVE_ACCEPTANCE", "PINKHA_ANY_NATIVE_ARTIFACT"):
                del environment[key]
        environment.update({
            "PINKHA_STRUCTURAL_COMPLETE_SWIFT_HANDSHAKE": a["handshakePath"],
            "PINKHA_STRUCTURAL_COMPLETE_SWIFT_HANDSHAKE_SHA256": args.handshake_sha256,
            "PINKHA_STRUCTURAL_COMPLETE_SWIFT_NATIVE_SOURCE": NATIVE,
            "PINKHA_STRUCTURAL_COMPLETE_SWIFT_GATE_INPUT_SHA256": a["nativeGateInputSHA256"],
            "PINKHA_STRUCTURAL_COMPLETE_SWIFT_RESULT": a["swiftResultPath"],
            "PINKHA_STRUCTURAL_COMPLETE_SWIFT_EVIDENCE_DIR": str(private_root)})
        found, _ = owned_phase(["/usr/bin/xcrun", "--find", "swift"],
            "original-toolchain-path", environment, 15, budget)
        entry = Path(found.strip())
        require(entry.is_absolute(), "absolute-original-toolchain-entry")
        resolved = entry.resolve()
        require(str(resolved) == artifact["toolchain"]["path"], "selected-toolchain-path-drift")
        result["observedSwiftEntryPath"] = str(entry)
        result["resolvedSwiftPath"] = str(resolved)
        version_stderr = evidence / "original-toolchain-version-stderr.log"
        version, _ = owned_phase(toolchain_version_command(version_stderr),
            "original-toolchain-version", environment, 15, budget)
        require(version.strip() == artifact["toolchain"]["version"], "selected-toolchain-version-drift")
        invoked = True
        text, process = owned_phase(artifact["runtimeArgv"], "original-fe42",
            environment, a["runtimeTimeoutSeconds"], budget)
        result["ownedGroupGone"] = process["ownedGroupGone"]
        result["process"] = {k: process[k] for k in ("pid", "processGroup", "exitCode", "timedOut",
                             "termination", "ownedGroupGone", "seconds", "logSHA256", "logBytes")}
        result["methods"] = c9.selected_results(text, "xctest", (SELECTOR,))
        del text  # Raw original log stays private in the existing evidence directory.
        _, after = verify_artifact(a, c9)
        require(after == before, "precompiled-input-drift-after-runtime")
        require(sha(private_handshake(a, args.handshake_sha256)) == args.handshake_sha256,
                "handshake-changed-during-runtime")
        result["inputClosure"] = before
        check_cancelled()
        result["state"] = "PASS_PRECOMPILED_SWIFT_ONLY"
    except BaseException as error:
        result["failureType"] = type(error).__name__
        result["failureCode"] = str(error) if isinstance(error, Refused) else "original-runtime-refused"
        # wait_owned_process writes its process receipt even on ordinary failure.
        process_path = evidence / "original-fe42-process.json"
        if process_path.exists():
            process = parse_json(file_body(process_path, MAX_META, 501))
            result["ownedGroupGone"] = process.get("ownedGroupGone") is True
            result["process"] = {k: process.get(k) for k in ("pid", "processGroup", "exitCode",
                "timedOut", "termination", "ownedGroupGone", "seconds", "logSHA256", "logBytes")}
        else:
            result["ownedGroupGone"] = not invoked
            result["testProcessInvocationEntered"] = invoked
            # Missing receipt after invocation is UNKNOWN, never assumed drained.
    finally:
        cancellation["cleanup"] = True
        stopped.set()
        disarm_cancellation()
        joined = stop_stdin_lease(watcher, stopped, lease_deadline)
        result["leaseWatcher"] = {"started": watcher is not None and watcher.ident is not None, "joined": joined,
                                  "mechanism": "raw-fd-select-stop-join-original-deadline"}
        if not joined:
            result["state"] = "FAILED_RETAINED"
        if version_stderr is not None:
            try:
                stderr_raw = file_body(version_stderr, 64 << 10, 501)
                result["toolchainVersionStderr"] = {"path": str(version_stderr),
                    "bytes": len(stderr_raw), "sha256": sha(stderr_raw)}
            except BaseException:
                result["toolchainVersionStderr"] = {"state": "CUSTODY_UNAVAILABLE"}
                result["state"] = "FAILED_RETAINED"
        result["cancellation"] = {"marked": cancellation["marked"], "signal": cancellation["signal"],
                                  "mechanism": "one-shot-mark-original-resource-boundary"}
        if cancellation["marked"]:
            result["state"] = "FAILED_RETAINED"
        # All three known helper roles remain owned. A metadata failure before
        # the test starts is not evidence that an unobserved group drained.
        result["ownedPhaseReceipts"] = []
        all_gone = True
        for phase_name in entered_phases:
            try:
                receipt_path = evidence / (phase_name + "-process.json")
                raw_receipt = file_body(receipt_path, MAX_META, 501)
                receipt = parse_json(raw_receipt)
                gone = receipt.get("ownedGroupGone") is True
                all_gone = all_gone and gone
                result["ownedPhaseReceipts"].append({"phase": phase_name, "bytes": len(raw_receipt),
                    "sha256": sha(raw_receipt), "ownedGroupGone": gone})
            except BaseException:
                all_gone = False
                result["ownedPhaseReceipts"].append({"phase": phase_name, "state": "CUSTODY_UNAVAILABLE"})
        result["ownedGroupGone"] = all_gone
        if not all_gone:
            result["state"] = "FAILED_RETAINED"
        try:
            write_private(evidence / "runtime-result.json", result)
        finally:
            fcntl.flock(lockfd, fcntl.LOCK_UN)
            os.close(lockfd)
    # Only this allowlisted metadata is emitted. No private result/log/ACK body.
    sys.stdout.write(json.dumps(result, sort_keys=True) + "\n")
    return 0 if result["state"] == "PASS_PRECOMPILED_SWIFT_ONLY" else 1


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except Exception:
        sys.stderr.write(json.dumps({"contract": CONTRACT, "state": "REFUSED",
                                     "code": "precompiled-runtime-preflight-refused"}) + "\n")
        raise SystemExit(1)
