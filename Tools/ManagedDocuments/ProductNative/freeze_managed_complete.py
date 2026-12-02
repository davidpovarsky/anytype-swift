#!/usr/bin/env python3
"""Freeze exact complete-window source with retained scoped evidence; no builds.

Only immutable Git and already closed public proof files are read. This uses
the original archive/mode algorithm and checked-delta parser. It never imports
a producer, invokes Go, materializes a runtime, or promotes old acceptance.
"""
import argparse
import copy
import gzip
import hashlib
import io
import json
from pathlib import Path
import re
import sys
import tarfile

sys.dont_write_bytecode = True
import freeze_managed_structural as original
import materialize_managed_network as retained

logical = original.logical
require, raw_json, sha = original.require, original.raw_json, original.sha
git, text_git, artifact = original.git, original.text_git, original.artifact
INPUT_SHA256 = "f509398f90b259ee09bada5cde43f21e0122b5f8af80304262f3fc55fb11ae8a"


def checked_file(path, expected):
    path = Path(path)
    require(path.is_absolute() and path.resolve() == path and path.is_file()
            and not path.is_symlink(), "exact_regular_evidence_required:" + str(path))
    require(path.stat().st_size == expected["bytes"], "evidence_size_changed:" + str(path))
    body = path.read_bytes()
    require(sha(body) == expected["sha256"], "evidence_hash_changed:" + str(path))
    return body


def retain(bodies, name, body):
    require(logical.safe_name(name) and name not in bodies, "unsafe_or_duplicate_packet_member")
    bodies[name] = body
    return artifact(body, relativePath=name)


def validate_scoped_proof(bodies, spec):
    def document(name):
        return json.loads(bodies["evidence/" + name])
    root = document("r12/root-qualification.json")
    result = document("r12/actualResult.json")
    inputs = document("r12/actualInput.json")
    source = spec["source"]
    require(root["state"] == "QUALIFIED_AFFECTED_NATIVE_METHODS_ONLY"
            and root["sourceCommit"] == result["source"] == inputs["source"] == source["sdkCommit"]
            and root["sdkSubtree"] == source["sdkTree"]
            and result["state"] == "PASS_REQUIRES_ROOT_REVIEW"
            and result["inputSHA256"] == sha(bodies["evidence/r12/actualInput.json"])
            and result["runnerSHA256"] == sha(bodies["evidence/r12/actualRunner.py"])
            and result["sourceAndAllTenLocksUnchanged"] is True
            and result["exactSelectionPassed"] is True
            and result["allFailureAndSkipMarkersAbsent"] is True
            and result["unexecutedPhases"] == [], "r12_exact_actual_result_required")
    coverage = {"aggregateParentWholeMethodQualified": False, "partialParents": 2,
                "protectedCursorParentWholeMethodQualified": False,
                "requiredNestedCases": 17, "topLevelMarkerCount": 14, "wholeTopLevelMethods": 12}
    require(root["coverage"] == result["coverage"] == coverage
            and root["newDataExports"] == 0
            and root["currentAggregateGateResolvedForThisSource"] is True
            and root["AppleNativeArtifactQualified"] is False
            and root["HTTPRuntimeQualified"] is False
            and root["SwiftACKQualified"] is False, "r12_scope_changed")
    expected_ids = ["01-sdk-aggregate-budget-only", "02-sdk-prefix-affected-twelve",
                    "03-sdk-protected-cursor-only"]
    require([p["id"] for p in root["phases"]] == expected_ids
            and [p["id"] for p in result["phases"]] == expected_ids
            and len(root["qualifiedWholeMethods"]) == 12
            and len(root["qualifiedPartialParentChildren"]) == 2, "r12_phase_scope_changed")
    for frozen, actual in zip(root["phases"], result["phases"]):
        identity = frozen["id"]
        phase = document("r12/" + identity + "-result.json")
        raw = bodies["evidence/r12/" + identity + "-log.log"]
        require(phase == actual and actual["state"] == "PASS" and actual["exitCode"] == 0
                and actual["timedOut"] is False and actual["dataRaceReported"] is False
                and actual["sourceAndLocksUnchanged"] is True
                and actual["ownedGroupDrain"]["drained"] is True
                and actual["ownedGroupDrain"]["liveMembers"] == 0
                and actual["ownedGroupDrain"]["actions"] == []
                and sha(raw) == frozen["log"]["sha256"], "r12_phase_result_changed")
        text = raw.decode()
        require(not re.search(r"^\s*--- (FAIL|SKIP):", text, re.MULTILINE)
                and "WARNING: DATA RACE" not in text, "r12_failure_skip_or_race")
        whole = re.findall(r"^--- PASS: ([^ (]+)", text, re.MULTILINE)
        nested = re.findall(r"^\s+--- PASS: ([^ (]+)", text, re.MULTILINE)
        expected_whole = frozen["wholeMethods"] or [x.split("/", 1)[0] for x in frozen["selectedChildren"]]
        require(whole == expected_whole and sorted(nested) == sorted(frozen["selectedChildren"]),
                "r12_actual_log_scope_changed")
    http = document("http-compile/root-qualification.json")
    compiled = document("http-compile/actualResult.json")
    require(http["state"] == "QUALIFIED_COMPILE_ONLY_NOT_EXECUTED"
            and http["sourceCommit"] == compiled["sourceCommit"] == source["commit"]
            and compiled["status"] == "PASS_COMPILE_ONLY_NOT_EXECUTED"
            and compiled["inputSHA256"] == sha(bodies["evidence/http-compile/actualInput.json"])
            and compiled["sourceAndOriginalLocksUnchanged"] is True
            and compiled["compile"]["completedSuccessfully"] is True
            and compiled["compile"]["exitCode"] == 0
            and http["sixHTTPFixturePathsByteAndModeExactToE308"] is True
            and http["testsExecuted"] == compiled["testsExecuted"] == 0
            and http["sdkStarts"] == compiled["sdkStarts"] == 0
            and http["serviceStarts"] == compiled["serviceStarts"] == 0
            and http["runtimeQualified"] is False and compiled["liveAcceptance"] is False,
            "compile_only_scope_changed")
    require(bodies["evidence/http-compile/sourceBefore.json"] ==
            bodies["evidence/http-compile/sourceAfter.json"], "compile_source_changed")
    return root, http


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--native-git", required=True, type=Path)
    parser.add_argument("--baseline-packet", required=True, type=Path)
    parser.add_argument("--evidence", required=True, type=Path)
    parser.add_argument("--controller-commit", required=True)
    args = parser.parse_args()
    controller = Path(__file__).resolve().parent
    input_raw = (controller / "managed-complete-source-inputs.json").read_bytes()
    require(sha(input_raw) == INPUT_SHA256, "complete_freeze_input_changed")
    spec = json.loads(input_raw)
    require(spec["schema"] == "pinkha-managed-complete-source-freeze-input-v1",
            "complete_freeze_schema_changed")
    source, base, identity = spec["source"], spec["baseline"], spec["identity"]
    for name, expected in spec["originalHelpers"].items():
        require(sha((controller / name).read_bytes()) == expected, "original_helper_changed:" + name)
    root = args.native_git.resolve(strict=True)
    controller_root = Path(text_git(controller, "rev-parse", "--show-toplevel"))
    require(text_git(root, "rev-parse", "HEAD") == source["commit"]
            and not git(root, "status", "--porcelain"), "exact_clean_native_checkout_required")
    require(text_git(controller_root, "rev-parse", "HEAD") == args.controller_commit
            and not git(controller_root, "status", "--porcelain"), "exact_clean_controller_required")
    require(text_git(root, "rev-parse", source["commit"] + "^{tree}") == source["tree"]
            and text_git(root, "rev-parse", base["commit"] + "^{tree}") == base["tree"]
            and text_git(root, "show", "-s", "--format=%P", source["commit"]).split() == source["parents"],
            "native_git_provenance_changed")
    for pin in (source["commit"], source["sdkCommit"]):
        require(text_git(root, "rev-parse", pin + ":any/.runtime-artifacts/sdk-source") == source["sdkTree"],
                "exact_qualified_sdk_subtree_changed")
    delta_paths = git(root, "diff", "--name-only", "-z", source["sdkCommit"], source["commit"]).split(b"\0")
    require([p.decode() for p in delta_paths if p] == source["httpPaths"], "exact_six_http_delta_changed")
    for path in source["httpPaths"]:
        require(git(root, "ls-tree", source["httpCommit"], "--", path) ==
                git(root, "ls-tree", source["commit"], "--", path)
                and git(root, "show", source["httpCommit"] + ":" + path) ==
                git(root, "show", source["commit"] + ":" + path), "http_body_or_mode_changed:" + path)
    require(retained.MANIFEST_SHA == base["manifestSHA256"], "retained2d_manifest_changed")
    previous = retained.load_manifest()
    require(previous["sourceAuthority"]["aggregateGitCommit"] == base["commit"]
            and previous["sourceFiles"] == base["sourceFiles"]
            and previous["sourceBytes"] == base["sourceBytes"], "retained2d_source_identity_changed")
    baseline_path = args.baseline_packet
    require(baseline_path.is_absolute() and baseline_path.resolve() == baseline_path,
            "exact_baseline_packet_path_required")
    freeze_body = (baseline_path / "managed-network-freeze-receipt.json").read_bytes()
    require(sha(freeze_body) == base["freezeReceiptSHA256"], "baseline_freeze_receipt_changed")
    freeze = json.loads(freeze_body)
    require(freeze["sourceCommit"] == base["commit"]
            and freeze["sourceManifestSHA256"] == base["manifestSHA256"]
            and len(freeze["evidenceFiles"]) == base["evidenceFiles"], "baseline_packet_identity_changed")
    bodies = {}
    retain(bodies, "baseline/managed-network-freeze-receipt.json", freeze_body)
    for name, row in sorted(freeze["evidenceFiles"].items()):
        require(logical.safe_name(name), "unsafe_baseline_member")
        retain(bodies, "baseline/" + name, checked_file(baseline_path / name, row))
    require(sha(bodies["baseline/source-manifest.json"]) == base["manifestSHA256"]
            and json.loads(bodies["baseline/source-manifest.json"]) == previous
            and sha(bodies["baseline/managed-network-profile.json"]) == base["profileSHA256"]
            and sha(bodies["baseline/qualified-native-managed-network-source-v1.json"]) ==
            base["qualificationSHA256"], "baseline_descriptor_changed")
    baseline_qualification = json.loads(bodies["baseline/qualified-native-managed-network-source-v1.json"])
    require(baseline_qualification["sourceCommit"] == base["commit"]
            and len(baseline_qualification["cohorts"]) == 5
            and len(baseline_qualification["baseline"]["cohorts"]) == 15,
            "historical_cohort_scope_changed")
    for row in spec["evidence"]:
        retain(bodies, "evidence/" + row["id"], checked_file(row["path"], row))
    r12, http = validate_scoped_proof(bodies, spec)
    old_files, _ = original.archive_tree(root, base["commit"], previous, False)
    require(old_files == previous["files"], "original2d_git_body_or_mode_changed")
    files, changed = original.archive_tree(root, source["commit"], previous, True)
    require(set(previous["files"]).issubset(files), "source_removal_not_supported")
    changes = []
    parts = git(root, "diff", "--name-status", "--no-renames", "-z",
                base["commit"], source["commit"]).split(b"\0")
    require(parts[-1] == b"" and (len(parts) - 1) % 2 == 0, "invalid_exact_git_delta")
    for index in range(0, len(parts) - 1, 2):
        status, name = parts[index].decode(), parts[index + 1].decode()
        require(status in ("A", "M") and name in changed, "unsupported_native_change")
        mode, kind, blob = text_git(root, "ls-tree", source["commit"], "--", name).split("\t")[0].split()
        body = changed[name]
        require(kind == "blob" and mode in ("100644", "100755")
                and hashlib.sha1(b"blob " + str(len(body)).encode() + b"\0" + body).hexdigest() == blob,
                "native_git_blob_changed")
        row = {"status": status, "path": name, "gitMode": mode, "gitBlob": blob,
               "bytes": len(body), "sha256": sha(body), "materializedMode": files[name]["mode"]}
        if status == "M":
            before = git(root, "show", base["commit"] + ":" + name)
            require(sha(before) == previous["files"][name]["sha256"], "baseline_body_mismatch")
            row["beforeSHA256"] = sha(before)
        changes.append(row)
    require({r["path"] for r in changes} == set(changed), "incomplete_source_delta")
    native_paths = {p.decode() for p in git(root, "ls-tree", "-rz", "--name-only", source["commit"],
                                          "--", "sync", "heart", "any").split(b"\0") if p}
    require(native_paths == {p for p in files if p.startswith(("sync/", "heart/", "any/"))},
            "complete_original_four_module_membership_required")
    locks = {}
    for name, expected_sha in spec["unchangedModuleLocks"].items():
        require(git(root, "show", base["commit"] + ":" + name) ==
                git(root, "show", source["commit"] + ":" + name), "module_lock_changed:" + name)
        locks[name] = sha(git(root, "show", source["commit"] + ":" + name))
        require(locks[name] == expected_sha, "original_module_lock_hash_changed:" + name)
    require(len(locks) == 10, "all_original_ten_locks_required")
    qualification = {
        "schema": "pinkha-managed-complete-native-source-qualification-v1",
        "status": "SOURCE_CANDIDATE_WITH_SEPARATE_SCOPED_EVIDENCE",
        "sourceCommit": source["commit"], "sourceTree": source["tree"],
        "sourceParents": source["parents"], "sdkSubtree": source["sdkTree"],
        "baseline": {"sourceCommit": base["commit"], "sourceTree": base["tree"],
                     "sourceManifestSHA256": base["manifestSHA256"],
                     "qualification": artifact(bodies["baseline/qualified-native-managed-network-source-v1.json"],
                        relativePath="baseline/qualified-native-managed-network-source-v1.json"),
                     "unchangedHistoricalQualificationBody": True,
                     "historicalStructuralCohorts": 15, "historicalNetworkCohorts": 5,
                     "allHistoricalInputsRetainActualSourceAttribution": True,
                     "noAutomaticPromotionToChangedSDK": True},
        "affectedSDKQualification": {"sourceCommit": r12["sourceCommit"], "sdkSubtree": r12["sdkSubtree"],
                     "rootQualification": artifact(bodies["evidence/r12/root-qualification.json"],
                        relativePath="evidence/r12/root-qualification.json"),
                     "coverage": r12["coverage"], "qualifiedWholeMethods": r12["qualifiedWholeMethods"],
                     "qualifiedPartialParentChildren": r12["qualifiedPartialParentChildren"],
                     "newDataExports": 0, "sameSDKSubtreeAtCandidate": True},
        "httpCompositionCompile": {"sourceCommit": http["sourceCommit"], "testsExecuted": 0,
                     "rootQualification": artifact(bodies["evidence/http-compile/root-qualification.json"],
                        relativePath="evidence/http-compile/root-qualification.json"),
                     "scope": "Linux compile only; no Swift/HTTP/Apple runtime promotion"},
        "changedFiles": changes, "unchangedOriginalModuleLocks": locks,
        "fourModuleSourceFiles": len(native_paths), "sourceFreezePerformsNoTests": True,
        "productionDefaultPolicy": "disabled", "sourceCandidateOnly": True,
        "appleBuildAcceptance": "NOT_RUN", "swiftRuntimeAcceptance": "NOT_RUN",
        "runtimeQualified": False, "keyboardActivated": False, "threeApplicationAcceptance": False,
        "futureAppleBinarySHA256": None, "oldArtifactReusedAsNew": False}
    qualification_raw = raw_json(qualification)
    expected = copy.deepcopy(previous)
    expected["files"] = files
    expected["sourceFiles"], expected["sourceBytes"] = len(files), sum(x["bytes"] for x in files.values())
    expected["runtimeBuildDate"] = identity["runtimeBuildDate"]
    expected["sourcePins"] = {k: source["commit"] for k in expected["sourcePins"]}
    expected["sourceAuthority"].update(aggregateGitCommit=source["commit"], aggregateGitTree=source["tree"],
        managedCompleteBaseCommit=base["commit"], managedCompleteBaseManifestSHA256=base["manifestSHA256"],
        managedCompleteQualificationSHA256=sha(qualification_raw), managedCompleteSDKSubtree=source["sdkTree"])
    logical.valid_manifest(expected, len(files))
    manifest_raw = raw_json(expected)
    manifest_sha = sha(manifest_raw)
    delta = {"schema": "pinkha-unified-managed-source-delta-v1", "baseManifestSHA256": base["manifestSHA256"],
             "resultManifestSHA256": manifest_sha, "baseFiles": len(previous["files"]),
             "resultFiles": len(files), "removedFiles": [], "changedFiles": {n: files[n] for n in sorted(changed)}}
    evidence = args.evidence
    require(evidence.is_absolute() and evidence.resolve() == evidence and not evidence.exists(),
            "fresh_evidence_required")
    evidence.mkdir(mode=0o700, parents=True)
    overlay = evidence / "native-884f17a5-managed-complete-overlay.tar.gz"
    archive_bodies = {"source-manifest.json": manifest_raw, "delta-manifest.json": raw_json(delta),
                      **{"files/" + n: b for n, b in changed.items()}}
    with overlay.open("xb") as output, gzip.GzipFile(filename="", mode="wb", fileobj=output, mtime=0) as compressed:
        with tarfile.open(fileobj=compressed, mode="w", format=tarfile.PAX_FORMAT) as archive:
            for name, body in sorted(archive_bodies.items()):
                entry = tarfile.TarInfo(name)
                entry.size, entry.mode, entry.mtime = len(body), 0o600, 0
                archive.addfile(entry, io.BytesIO(body))
    with tarfile.open(overlay, "r:gz") as archive:
        actual, seen, readback = logical.checked_delta(archive, previous, base["manifestSHA256"],
                                                      manifest_sha, len(files))
        require(actual == expected and seen == set(changed) and readback == manifest_raw,
                "original_checked_delta_rejected")
        for name in seen:
            require(sha(archive.extractfile("files/" + name).read()) == files[name]["sha256"],
                    "overlay_body_changed")
    profile = {"schema": "pinkha-managed-complete-native-source-profile-v1", **identity,
               "aggregateGitCommit": source["commit"], "aggregateGitTree": source["tree"],
               "baseCommit": base["commit"], "baseManifestSHA256": base["manifestSHA256"],
               "resultManifestSHA256": manifest_sha, "qualificationSHA256": sha(qualification_raw),
               "sdkSubtree": source["sdkTree"], "overlaySHA256": logical.digest(overlay),
               "sourceFiles": len(files), "sourceBytes": expected["sourceBytes"],
               "changes": {n: files[n] for n in sorted(changed)}, "appleRuntimeAcceptance": "NOT_RUN",
               "sourceCandidateOnly": True, "runtimeQualified": False, "keyboardActivated": False,
               "futureBinarySHA256": None}
    bodies.update({"source-manifest.json": manifest_raw, "delta-manifest.json": raw_json(delta),
                   "qualified-native-managed-complete-source-v1.json": qualification_raw,
                   "managed-complete-profile.json": raw_json(profile),
                   "managed-complete-source-inputs.json": input_raw})
    for name, body in sorted(bodies.items()):
        path = evidence / name
        path.parent.mkdir(mode=0o700, parents=True, exist_ok=True)
        with path.open("xb") as output:
            output.write(body)
        path.chmod(0o600)
    require(text_git(root, "rev-parse", "HEAD") == source["commit"] and not git(root, "status", "--porcelain")
            and text_git(controller_root, "rev-parse", "HEAD") == args.controller_commit
            and not git(controller_root, "status", "--porcelain"), "source_or_controller_state_changed")
    receipt = {"schema": "pinkha-managed-complete-native-freeze-v1",
               "status": "SOURCE_FROZEN_NO_BUILD_OR_RUNTIME_EXECUTED",
               "sourceCommit": source["commit"], "sourceTree": source["tree"],
               "controllerCommit": args.controller_commit, "controllerSHA256": logical.digest(Path(__file__)),
               "inputSHA256": INPUT_SHA256, "originalHelperSHA256": spec["originalHelpers"],
               "sourceManifestSHA256": manifest_sha, "profileSHA256": sha(raw_json(profile)),
               "qualificationSHA256": sha(qualification_raw), "overlaySHA256": logical.digest(overlay),
               "sourceFiles": len(files), "sourceBytes": expected["sourceBytes"], "changedFiles": len(changed),
               "fourModuleSourceFiles": len(native_paths), "unchangedOriginalModuleLocks": locks,
               "allSourceBodiesFromImmutableGit": True, "originalCheckedDeltaReadback": True,
               "sourceAndControllerUnchanged": True, "historicalCohortsRetainTheirOriginalSource": True,
               "evidenceFiles": {n: artifact(b) for n, b in sorted(bodies.items())},
               "appleBuildAcceptance": "NOT_RUN", "futureBinarySHA256": None}
    logical.write_json(evidence / "managed-complete-freeze-receipt.json", receipt)
    print(json.dumps({k: receipt[k] for k in ("status", "sourceCommit", "sourceManifestSHA256",
        "profileSHA256", "qualificationSHA256", "overlaySHA256", "sourceFiles", "sourceBytes",
        "changedFiles", "fourModuleSourceFiles")}, sort_keys=True))


if __name__ == "__main__":
    main()
