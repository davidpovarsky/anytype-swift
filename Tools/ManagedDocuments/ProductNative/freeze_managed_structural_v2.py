#!/usr/bin/env python3
"""Freeze the joined style/peer candidate using the retained original closure.

This additive descriptor performs no test, runtime build, profile selection or
activation. The original 061/088 manifests, v1 freezer and receipts are immutable.
"""
import argparse
import copy
import datetime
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

base = original.base
logical = original.logical
require = original.require
safe_name = original.safe_name
valid_manifest = original.valid_manifest
raw_json = original.raw_json
sha = original.sha
artifact = original.artifact
git = original.git
text_git = original.text_git

SOURCE = "5807ad5d23e7c842bb4c92e58dbee44f4823f2d7"
SOURCE_TREE = "c4e2308f4019f7ec8110160e0428c02cea28eb10"
EXECUTED = "b763c03fb6f435b6e43fefb9c4a0246bfc7f00b7"
EXECUTED_TREE = "dd934d03cd8eb734a7da8c209fb7ecd69be69235"
STYLE_SOURCE = "fe19b86dadaa3c5f118476a82b88affcd486b4cb"
STYLE_EVIDENCE = "10d0338113b89eb744df36468814040e8e7a9997"
PEER_SOURCE = "701d5174a5774acb68abb0b6fef09d3f3de5de33"
PEER_EVIDENCE = "0ff3d46f6ca820bf41c4a9ead48765a031f3ec04"
PEER_TEST = "any/internal/server/unified_managed_source_structural_peer_test.go"
PEER_TEST_SHA = "baae3b8516fbd130c6759d4a56339174bd2d8c99c75ecf18ef050a7f131d4c6e"
CONTROLLER_BASE = "787502b4f9633318c551756f1f029066eb42f80e"
ORIGINAL_HELPER_SHA = "49973ac1a5202af982396362676058666aa6ea3abead4a6bb28f23241e5bf213"
ORIGINAL_088_QUALIFICATION = "f16b1c015c2af74ef6132571c45949a2cf12177db238d89712eae4d549e54083"
BASE = original.BASE
BASE_TREE = original.BASE_TREE
BASE_MANIFEST = original.BASE_MANIFEST

STYLE_PREFIX = "Tools/ManagedDocuments/StructuralStyleProjection/evidence/native-style/"
PEER_PREFIX = "Tools/ManagedDocuments/Native/ManagedStructuralStylePeers/evidence/"
OLD_PEER_PREFIX = "Tools/ManagedDocuments/Native/ManagedSourceStructuralPeers/"
STYLE_METHODS = [
    "TestStructuralParagraphStyleDisplayProjectionBoundsAndCorruption",
    "TestStructuralParagraphStyleReadUsesCurrentNativeContent",
    "TestStructuralParagraphStylePublicWireOwnsObjectAndNull",
]
PEER_METHODS = ["TestUnifiedManagedSourceStructuralOfflinePeers"]


def retain(bodies, name, raw):
    require(safe_name(name) and name not in bodies, "duplicate_or_unsafe_evidence:" + name)
    bodies[name] = raw
    return artifact(raw, relativePath=name)


def retain_git_directory(root, pin, prefix, destination, bodies):
    """Keep exact original proof/runner/failed-preparation bytes, without replay."""
    paths = text_git(root, "ls-tree", "-r", "--name-only", pin, "--", prefix).splitlines()
    require(paths and all(path.startswith(prefix) for path in paths), "missing_git_evidence_directory")
    entries = []
    for path in paths:
        name = destination + path[len(prefix):]
        raw = git(root, "show", pin + ":" + path)
        entries.append({"gitPath": path, "gitCommit": pin, **retain(bodies, name, raw)})
    return entries


def new_cohort(root, identifier, receipt_pin, prefix, directory, expected_source, methods, log_sha, bodies):
    def read(name):
        return git(root, "show", receipt_pin + ":" + prefix + directory + "/" + name)

    input_raw, result_raw, log_raw = read("input.json"), read("result.json"), read("go-test.log")
    inputs, result = json.loads(input_raw), json.loads(result_raw)
    require(inputs["sourceCommit"] == result["sourceCommit"] == expected_source, "new_cohort_source_changed:" + identifier)
    require(result["accepted"] is True and result["exitCode"] == 0 and result["testStarted"] is True,
            "new_cohort_not_accepted:" + identifier)
    require(result["sourceUnchanged"] is True and result["fullSourceBytesUnchanged"] is True,
            "new_cohort_source_mutated:" + identifier)
    require(sha(input_raw) == result["inputSHA256"] and sha(log_raw) == log_sha == result["logSHA256"],
            "new_cohort_evidence_hash_changed:" + identifier)
    accepted = re.findall(r"^--- PASS: ([^ (]+)", log_raw.decode(), re.MULTILINE)
    require(accepted == methods == inputs["selectedMethods"] == result["selectedMethods"] == result["passedMethods"],
            "new_cohort_selection_changed:" + identifier)
    require(not re.search(r"^--- (FAIL|SKIP):", log_raw.decode(), re.MULTILINE), "new_cohort_failed_or_skipped")
    require(inputs["runtimeQualified"] is False and inputs["keyboardActivated"] is False
            and result["runtimeQualified"] is False and result["keyboardActivated"] is False,
            "unqualified_runtime_activation")
    source_tree = text_git(root, "rev-parse", expected_source + "^{tree}")
    require(inputs["sourceTree"] == source_tree, "new_cohort_source_tree_changed")
    manifest_raw = read("source-manifest.json")
    require(sha(manifest_raw) == inputs["sourceManifestSHA256"], "new_cohort_source_manifest_changed")
    manifest = json.loads(manifest_raw)
    require(manifest["sourceCommit"] == expected_source and manifest["sourceTree"] == source_tree,
            "new_cohort_manifest_scope_changed")
    runner_path = prefix + directory + "-runner.py"
    runner_raw = git(root, "show", receipt_pin + ":" + runner_path)
    require(sha(runner_raw) == inputs["runnerSHA256"], "new_cohort_runner_changed")
    row = {
        "id": identifier, "receiptGitCommit": receipt_pin,
        "executionWitness": {"kind": "git_commit", "sourceCommit": expected_source, "sourceTree": source_tree},
        "executedAtFrozenSource": expected_source == SOURCE,
        "qualification": "PASS", "actualCommandExitCode": 0,
        "acceptedSelections": methods, "command": inputs["command"], "recordedResult": result,
        "compileOnlyPackagesAreNotTestMethods": True, "noNewExecutionByFreezer": True,
    }
    for role, name, raw in (("inputReceipt", "input.json", input_raw), ("receipt", "result.json", result_raw),
                            ("log", "go-test.log", log_raw), ("sourceManifest", "source-manifest.json", manifest_raw),
                            ("runner", "runner.py", runner_raw)):
        row[role] = {"gitPath": runner_path if role == "runner" else prefix + directory + "/" + name,
                     **retain(bodies, "cohorts/" + identifier + "/" + name, raw)}
    return row


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--native-root", required=True, type=Path)
    parser.add_argument("--baseline-qualification", required=True, type=Path)
    parser.add_argument("--original-structural-qualification", required=True, type=Path)
    parser.add_argument("--evidence", required=True, type=Path)
    parser.add_argument("--controller-commit", required=True)
    args = parser.parse_args()
    root = args.native_root.resolve(strict=True)
    controller = Path(__file__).resolve().parent
    controller_root = Path(text_git(controller, "rev-parse", "--show-toplevel"))
    require(sha((controller / "freeze_managed_structural.py").read_bytes()) == ORIGINAL_HELPER_SHA,
            "original_v1_freezer_changed")
    require(text_git(root, "rev-parse", "HEAD") == SOURCE and not git(root, "status", "--porcelain"),
            "native_pin_or_clean_state_changed")
    require(text_git(controller_root, "rev-parse", "HEAD") == args.controller_commit
            and not git(controller_root, "status", "--porcelain"), "controller_pin_or_clean_state_changed")
    require(text_git(root, "rev-parse", SOURCE + "^{tree}") == SOURCE_TREE
            and text_git(root, "rev-parse", EXECUTED + "^{tree}") == EXECUTED_TREE
            and text_git(root, "rev-parse", BASE + "^{tree}") == BASE_TREE, "source_git_tree_changed")
    require(base.MANIFEST_SHA == BASE_MANIFEST, "original061_manifest_changed")
    previous = base.load_manifest()
    require(previous["sourceAuthority"]["aggregateGitCommit"] == BASE
            and previous["sourceFiles"] == 5203 and previous["sourceBytes"] == 93323404,
            "original061_closure_identity_changed")
    base_raw = args.baseline_qualification.read_bytes()
    require(sha(base_raw) == original.BASE_QUALIFICATION, "original061_qualification_changed")
    baseline = json.loads(base_raw)
    require(baseline["sourceCommit"] == BASE and baseline["sourceTree"] == BASE_TREE, "baseline_source_changed")
    for cohort in baseline["cohorts"]:
        for role in ("receipt", "inputReceipt", "log"):
            item = cohort.get(role)
            if item:
                raw = Path(item["path"]).read_bytes()
                require(len(raw) == item["bytes"] and sha(raw) == item["sha256"],
                        "missing_or_changed_baseline_receipt:" + cohort["id"])
    prior_raw = args.original_structural_qualification.read_bytes()
    require(sha(prior_raw) == ORIGINAL_088_QUALIFICATION, "original088_qualification_changed")
    prior_qualification = json.loads(prior_raw)
    require(prior_qualification["sourceCommit"] == original.SOURCE
            and prior_qualification["sourceTree"] == original.SOURCE_TREE,
            "original088_source_identity_changed")

    base_files, _ = original.archive_tree(root, BASE, previous, False)
    require(base_files == previous["files"], "original061_full_git_bodies_changed")
    files, changed = original.archive_tree(root, SOURCE, previous, True)
    require(set(previous["files"]).issubset(files), "source_removal_not_qualified")
    changes = []
    for line in text_git(root, "diff", "--name-status", "--no-renames", BASE, SOURCE).splitlines():
        status, name = line.split("\t")
        require(status in ("A", "M") and safe_name(name), "unqualified_native_change_kind")
        body = changed.get(name)
        require(body is not None, "native_delta_membership_changed:" + name)
        mode, kind, blob = text_git(root, "ls-tree", SOURCE, "--", name).split("\t")[0].split()
        require(kind == "blob" and mode in ("100644", "100755"), "native_mode_changed")
        require(hashlib.sha1(b"blob " + str(len(body)).encode() + b"\0" + body).hexdigest() == blob,
                "native_git_body_changed")
        row = {"status": status, "path": name, "mode": mode, "executable": mode == "100755",
               "gitBlob": blob, "bytes": len(body), "sha256": sha(body)}
        if status == "M":
            before = git(root, "show", BASE + ":" + name)
            before_mode, _, before_blob = text_git(root, "ls-tree", BASE, "--", name).split("\t")[0].split()
            require(sha(before) == previous["files"][name]["sha256"], "baseline_body_changed")
            row.update(beforeSHA256=sha(before), beforeMode=before_mode, beforeGitBlob=before_blob)
        changes.append(row)
    require({row["path"] for row in changes} == set(changed), "complete_delta_membership_changed")
    require(sha(git(root, "show", SOURCE + ":" + PEER_TEST)) == PEER_TEST_SHA
            == sha(git(root, "show", PEER_SOURCE + ":" + PEER_TEST)), "original_peer_test_changed")
    require(text_git(root, "diff", "--name-only", STYLE_SOURCE, EXECUTED, "--", "any", "heart", "sync", "go.work", "go.work.sum").splitlines()
            == [PEER_TEST], "unqualified_production_join")
    doc_delta = text_git(root, "diff", "--name-only", EXECUTED, SOURCE).splitlines()
    require(len(doc_delta) == 10 and all(path.startswith("Tools/ManagedDocuments/Native/ManagedStructuralStylePeers/")
                                        for path in doc_delta), "executed_to_freeze_evidence_delta_changed")
    require(not git(root, "diff", "--name-only", EXECUTED, SOURCE, "--", "any", "heart", "sync", "go.work", "go.work.sum"),
            "unexecuted_native_code_delta")

    cohorts, evidence_bodies = original.collect_cohorts(root)
    require(len(cohorts) == 13 and cohorts == prior_qualification["cohorts"], "original13_cohort_mapping_changed")
    cohorts.append(new_cohort(root, "paragraph-style-r2", STYLE_EVIDENCE, STYLE_PREFIX, "style-r2", STYLE_SOURCE,
                              STYLE_METHODS, "a04c69646400e82f26c0e0563178ea3d148cdf99a3ea755e62d9e2c4c77f6452", evidence_bodies))
    cohorts.append(new_cohort(root, "structural-peer-style-r1", SOURCE, PEER_PREFIX, "peer-style-r1", EXECUTED,
                              PEER_METHODS, "de2040f842769045cef11a40c6973844e43b36b4fbc6320e7af3ad06d92a8df0", evidence_bodies))
    require(len(cohorts) == 15, "joined_qualification_cohort_count_changed")
    style_retained = retain_git_directory(root, STYLE_EVIDENCE, STYLE_PREFIX,
                                          "retained/style-preparation-and-inputs/", evidence_bodies)
    prep_raw = git(root, "show", STYLE_EVIDENCE + ":" + STYLE_PREFIX + "style-r1/result.json")
    prep = json.loads(prep_raw)
    require(prep["testStarted"] is False and prep["accepted"] is False and prep["exitCode"] is None,
            "preparation_failure_reclassified")
    old_peer_retained = retain_git_directory(root, PEER_EVIDENCE, OLD_PEER_PREFIX,
                                             "retained/original-peer701/", evidence_bodies)
    old_peer_result = json.loads(git(root, "show", PEER_EVIDENCE + ":" + OLD_PEER_PREFIX + "peer-r3/result.json"))
    old_peer_log = git(root, "show", PEER_EVIDENCE + ":" + OLD_PEER_PREFIX + "peer-r3/go-test.log")
    require(old_peer_result["exitCode"] == 0 and old_peer_result["source"] == PEER_SOURCE
            and sha(old_peer_log) == old_peer_result["logSHA256"]
            == "e3b076a260a6f41692a1de8319b92d49c1524764fae58b85491d1b65fae1f287",
            "original_peer_receipt_changed")

    patch_name = "native-061-to-5807-structural-style.patch"
    patch = git(root, "diff", "--binary", "--full-index", "--no-renames", BASE, SOURCE)
    qualification = {
        "schema": "pinkha-qualified-native-structural-source-v2/1", "schemaVersion": 2,
        "assembledAtUTC": datetime.datetime.now(datetime.timezone.utc).isoformat(),
        "sourceCommit": SOURCE, "sourceTree": SOURCE_TREE, "baseline": BASE, "baselineTree": BASE_TREE,
        "embeddedSDK": {"path": "any/.runtime-artifacts/sdk-source",
                        "sourceTree": text_git(root, "rev-parse", SOURCE + ":any/.runtime-artifacts/sdk-source")},
        "qualificationState": "NATIVE_SCOPED_STRUCTURAL_STYLE_AND_PEER_ACCEPTED_APPLE_RUNTIME_AND_UI_PENDING",
        "changedFilePolicy": "Complete immutable Git A/M inventory; original baseline modes and executable bits; no working-tree bodies.",
        "changedFiles": changes, "deletions": [], "renames": [],
        "sourcePatch": artifact(patch, relativePath=patch_name, baseline=BASE, sourceCommit=SOURCE),
        "baselineQualification": {"reuseOnly": True, "sourceCommit": BASE, "fullManifestSHA256": BASE_MANIFEST,
            "manifest": artifact(base_raw, relativePath="baseline-061-qualified-native-source-v2.json"),
            "allReferencedReceiptHashesVerified": True, "baselineNotReexecuted": True},
        "priorStructuralQualification": {"sourceCommit": original.SOURCE, "unchangedOriginalCohorts": 13,
            "manifest": artifact(prior_raw, relativePath="retained-088-qualified-native-structural-source-v1.json"),
            "originalFreezeUnchanged": True, "noPriorReceiptRelabeledAsExecutionAtThisSource": True},
        "cohorts": cohorts,
        "retainedPreparation": {"testExecuted": False, "originalResult": prep, "files": style_retained,
            "correction": "Only controller-added go.work.sum checksum entries were restored from the original tracked bytes before actual style R2."},
        "priorPeerQualification": {"sourceCommit": PEER_SOURCE, "evidenceCommit": PEER_EVIDENCE,
            "status": "ORIGINAL_PASS_RETAINED_NOT_FINAL_STYLE_QUALIFICATION", "originalResult": old_peer_result,
            "reason": "Complete public read DTO changed. The joined candidate received the one affected peer selection above.",
            "files": old_peer_retained},
        "executedToFreezeDelta": {"executedSourceCommit": EXECUTED, "sourceCommit": SOURCE, "paths": doc_delta,
            "nativeCodeChanged": False, "scope": "Ten evidence/document files only; the actual joined peer execution remains pinned to b763."},
        "evidencePolicy": {"allTestsExecutedAtFrozenCommit": False, "noUnchangedPassingGateReplayed": True,
            "affectedPeerRequalified": True, "partialCommandsKeepOriginalExitCode": True,
            "preCommitInputsRetainBaseAndFileHashes": True, "componentTestsAreNotAppleOrThreeAppAcceptance": True,
            "syntheticDataOnly": True, "remoteReplicatedAcknowledgement": False,
            "fullThreeApplicationAcceptance": "PRO03_PENDING"},
        "candidateGates": {"runtimeQualified": False, "keyboardActivated": False, "appleRuntimeAccepted": False,
            "newNativeRuntimeBuilt": False, "genuineOriginalRendererAccepted": False,
            "structuralPeerMergeAccepted": True, "structuralPeerMergeScope": "One original native synthetic offline-fork transport scenario with explicit group conflict and cold database reopen."},
        "controller": {"baseCommit": CONTROLLER_BASE, "commit": args.controller_commit,
            "helper": "Tools/ManagedDocuments/ProductNative/freeze_managed_structural_v2.py",
            "helperSHA256": sha(Path(__file__).read_bytes()), "originalHelperSHA256": ORIGINAL_HELPER_SHA},
    }
    qraw = raw_json(qualification)
    expected = copy.deepcopy(previous)
    expected["files"] = files
    expected["sourceFiles"] = len(files)
    expected["sourceBytes"] = sum(row["bytes"] for row in files.values())
    expected["sourceAuthority"].update(aggregateGitCommit=SOURCE, aggregateGitTree=SOURCE_TREE,
        managedStructuralBaseCommit=BASE, managedStructuralBaseManifestSHA256=BASE_MANIFEST,
        managedStructuralQualificationSHA256=sha(qraw))
    expected["sourcePins"] = {name: SOURCE for name in expected["sourcePins"]}
    valid_manifest(expected, len(files))
    mraw = raw_json(expected)
    delta = {"schema": "pinkha-unified-managed-source-delta-v1", "baseManifestSHA256": BASE_MANIFEST,
             "resultManifestSHA256": sha(mraw), "baseFiles": len(previous["files"]), "resultFiles": len(files),
             "removedFiles": [], "changedFiles": {name: files[name] for name in sorted(changed)}}
    evidence = args.evidence.resolve()
    require(not evidence.exists(), "preserve_existing_v2_structural_freeze")
    evidence.mkdir(mode=0o700, parents=True)
    archive_path = evidence / "native-5807ad5d-structural-style-overlay.tar.gz"
    bodies = {"source-manifest.json": mraw, "delta-manifest.json": raw_json(delta)}
    bodies.update({"files/" + name: body for name, body in changed.items()})
    with archive_path.open("xb") as output:
        with gzip.GzipFile(filename="", mode="wb", fileobj=output, mtime=0) as compressed:
            with tarfile.open(fileobj=compressed, mode="w", format=tarfile.PAX_FORMAT) as archive:
                for name, body in sorted(bodies.items()):
                    info = tarfile.TarInfo(name)
                    info.size, info.mode, info.mtime = len(body), 0o600, 0
                    archive.addfile(info, io.BytesIO(body))
    with tarfile.open(archive_path, "r:gz") as archive:
        checked, names, checked_raw = logical.checked_delta(archive, previous, BASE_MANIFEST, sha(mraw), len(files))
        require(checked == expected and names == set(changed) and checked_raw == mraw, "original_delta_readback_changed")
        for name in names:
            raw = archive.extractfile("files/" + name).read()
            require(raw == changed[name] and sha(raw) == files[name]["sha256"], "delta_body_readback_changed:" + name)
    profile = {"schema": "pinkha-managed-structural-native-source-profile-v1", "freezeRevision": 2,
        "sourceCandidateOnly": True, "aggregateGitCommit": SOURCE, "aggregateGitTree": SOURCE_TREE,
        "baseCommit": BASE, "baseManifestSHA256": BASE_MANIFEST, "resultManifestSHA256": sha(mraw),
        "changes": delta["changedFiles"], "sourceFiles": len(files), "sourceBytes": expected["sourceBytes"],
        "overlaySHA256": logical.digest(archive_path), "qualificationSHA256": sha(qraw),
        "qualificationReceiptSchema": qualification["schema"], "nativeQualificationCohorts": cohorts,
        "baselineQualification": qualification["baselineQualification"],
        "priorStructuralQualification": qualification["priorStructuralQualification"],
        "appleRuntimeAcceptance": "NOT_RUN_FOR_THIS_NATIVE_CANDIDATE", "newNativeRuntimeBuilt": False,
        "productAcceptance": "PENDING", "runtimeQualified": False, "keyboardActivated": False,
        "structuralPeerMergeAccepted": True,
        "requiredNextGate": "Sole Apple owner pins this distinct v2 source closure in a new materializer/controller and qualifies actual original consumers; no replacement of 088/061 artifacts."}
    praw = raw_json(profile)
    for name, raw in (("qualified-native-structural-source-v2.json", qraw),
                      ("baseline-061-qualified-native-source-v2.json", base_raw),
                      ("retained-088-qualified-native-structural-source-v1.json", prior_raw),
                      (patch_name, patch), ("source-manifest.json", mraw),
                      ("delta-manifest.json", raw_json(delta)), ("structural-source-candidate-profile-v2.json", praw)):
        retain(evidence_bodies, name, raw)
    for name, raw in evidence_bodies.items():
        require(safe_name(name), "unsafe_evidence_path")
        target = evidence / name
        target.parent.mkdir(mode=0o700, parents=True, exist_ok=True)
        with target.open("xb") as output:
            output.write(raw)
        require(target.read_bytes() == raw, "evidence_readback_changed")
    require(text_git(root, "rev-parse", "HEAD") == SOURCE and not git(root, "status", "--porcelain"),
            "native_source_changed_during_freeze")
    require(text_git(controller_root, "rev-parse", "HEAD") == args.controller_commit
            and not git(controller_root, "status", "--porcelain"), "controller_changed_during_freeze")
    receipt = {"schema": "pinkha-managed-structural-native-freeze-receipt-v2", "sourceCommit": SOURCE,
        "executedPeerSourceCommit": EXECUTED, "executedStyleSourceCommit": STYLE_SOURCE,
        "sourceTree": SOURCE_TREE, "baselineCommit": BASE, "baseManifestSHA256": BASE_MANIFEST,
        "sourceManifestSHA256": sha(mraw), "qualificationSHA256": sha(qraw), "profileSHA256": sha(praw),
        "sourceFiles": len(files), "sourceBytes": expected["sourceBytes"], "changedFiles": sorted(changed),
        "archivePath": str(archive_path), "archiveBytes": archive_path.stat().st_size,
        "archiveSHA256": profile["overlaySHA256"], "cohortCount": len(cohorts),
        "files": {name: artifact(raw) for name, raw in sorted(evidence_bodies.items())},
        "original061FullGitBodiesVerified": True, "originalBodyModeInventoryRetained": True,
        "original13CohortMappingRetained": True, "original088FreezeUnchanged": True,
        "originalDeltaParserReadback": True, "allChangedBodyReadbackSHA256Verified": True,
        "noSourceBodiesReadFromUncommittedWorkingTree": True, "nativeOrAppleBuildDispatched": False,
        "oldProductsAndRuntimeProfilesUnchanged": True, "runtimeQualified": False, "keyboardActivated": False,
        "controllerCommit": args.controller_commit}
    with (evidence / "structural-native-freeze-receipt-v2.json").open("xb") as output:
        output.write(raw_json(receipt))
    print(json.dumps({key: value for key, value in receipt.items() if key not in ("files", "changedFiles")}, indent=2))


if __name__ == "__main__":
    main()
