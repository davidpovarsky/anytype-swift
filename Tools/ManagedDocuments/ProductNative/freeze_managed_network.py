#!/usr/bin/env python3
"""Seal immutable managed-network source and existing scoped evidence; no builds.

The original 5807 closure, archive algorithm and checked delta parser remain
unchanged. All new bodies come from exact native Git objects, never a dirty
checkout. A descriptor does not qualify an Apple artifact or a live network.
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
import zipfile

sys.dont_write_bytecode = True
import freeze_managed_structural as original
import materialize_managed_structural as retained

logical = original.logical
require, raw_json, sha = original.require, original.raw_json, original.sha
git, text_git, artifact = original.git, original.text_git, original.artifact
SOURCE = "2d52239d1e6fce1a76c3eaee5cfd4ec283f8bffb"
TREE = "aa0aabccc24d121c776c9d595eb8ea88e4044826"
BASE = "5807ad5d23e7c842bb4c92e58dbee44f4823f2d7"
BASE_TREE = "c4e2308f4019f7ec8110160e0428c02cea28eb10"
BASE_MANIFEST = "f25296bad3cd81466cc809f1267abc40297132549a050f63a215f1fd9e0eb8f8"
BASE_QUALIFICATION = "9a3efb3d7096661789c46fce79e4a197c8cb2656ec0fee70bf500bc539a057b4"
ORIGINAL_HELPER = "49973ac1a5202af982396362676058666aa6ea3abead4a6bb28f23241e5bf213"
LIFECYCLE_EVIDENCE = "8cef4ee92c1cf9b0d8143a398f013810b5b54ec3"
TRANSPORT_ARCHIVE = "80e0483130bfd491f0a71c471f6f1f2d7ba0d44a2e609b979b2703c64c2631f3"
PREFIX = "Tools/ManagedDocuments/Native/ManagedNetworkAuthorization/"
TRANSPORT_PREFIX = "Tools/ManagedDocuments/Native/ManagedTransportProof/evidence/20261202-r1-r2/"
POLICY = "pinkha-managed-read-acl-v1"
MODULE_LOCKS = ["go.work", "go.work.sum", *[p + "/" + f
    for p in ("any", "heart", "sync", "any/.runtime-artifacts/sdk-source")
    for f in ("go.mod", "go.sum")]]


def retain(bodies, name, raw):
    require(logical.safe_name(name) and name not in bodies, "duplicate_or_unsafe_evidence:" + name)
    bodies[name] = raw
    return artifact(raw, relativePath=name)


def git_directory(root, pin, prefix, destination, bodies):
    paths = text_git(root, "ls-tree", "-r", "--name-only", pin, "--", prefix).splitlines()
    require(paths and all(p.startswith(prefix) for p in paths), "missing_evidence_directory")
    return [{"gitCommit": pin, "gitPath": p,
             **retain(bodies, destination + p[len(prefix):], git(root, "show", pin + ":" + p))}
            for p in paths]


def pass_methods(raw):
    """Read actual original Go text or JSON event output, never a status summary."""
    text = raw.decode()
    if text.lstrip().startswith("{"):
        events = [json.loads(line) for line in text.splitlines() if line.strip()]
        require(not any(e.get("Action") in ("fail", "skip") for e in events), "failed_or_skipped_event")
        return [e["Test"] for e in events if e.get("Action") == "pass"
                and e.get("Test") and "/" not in e["Test"]]
    require(not re.search(r"^--- (FAIL|SKIP):", text, re.MULTILINE), "failed_or_skipped_method")
    return re.findall(r"^--- PASS: ([^ (]+)", text, re.MULTILINE)


def cohort(root, bodies, identifier, pin, prefix, log_name, expected_source, result_sha, log_sha,
           expected_methods=None, expected_count=None):
    inputs_raw = git(root, "show", pin + ":" + prefix + "input.json")
    result_raw = git(root, "show", pin + ":" + prefix + "result.json")
    log_raw = git(root, "show", pin + ":" + prefix + log_name)
    inputs, result = json.loads(inputs_raw), json.loads(result_raw)
    source = inputs.get("sourceCommit", inputs.get("source"))
    require(source == expected_source == result.get("sourceCommit", result.get("source")), "cohort_source_changed")
    require(sha(result_raw) == result_sha and sha(log_raw) == log_sha == result["logSHA256"], "cohort_hash_changed")
    require(result["status"] == "PASS" and result["exitCode"] == 0
            and result.get("sourceUnchanged", result.get("sourceStillClean")) is True,
            "cohort_not_passed_unchanged")
    require(sha(inputs_raw) == result["inputSHA256"], "cohort_input_changed")
    methods = pass_methods(log_raw)
    if expected_methods is not None:
        require(methods == expected_methods, "cohort_selection_changed")
    if expected_count is not None:
        require(len(methods) == expected_count and len(set(methods)) == expected_count,
                "cohort_method_count_changed")
    row = {"id": identifier, "receiptGitCommit": pin, "sourceCommit": source,
           "sourceTree": text_git(root, "rev-parse", source + "^{tree}"),
           "executedAtFrozenSource": source == SOURCE, "status": "PASS_REUSED_AT_RECORDED_INPUT",
           "acceptedSelections": methods, "actualCommandExitCode": 0, "noNewExecutionByFreezer": True,
           "recordedResult": result}
    for role, leaf, raw in (("inputReceipt", "input.json", inputs_raw),
                            ("receipt", "result.json", result_raw), ("log", log_name, log_raw)):
        row[role] = {"gitPath": prefix + leaf,
                     **retain(bodies, "cohorts/" + identifier + "/" + leaf, raw)}
    return row


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--native-git", type=Path, required=True)
    parser.add_argument("--baseline-evidence", type=Path, required=True)
    parser.add_argument("--transport-archive", type=Path, required=True)
    parser.add_argument("--evidence", type=Path, required=True)
    parser.add_argument("--controller-commit", required=True)
    args = parser.parse_args()
    root, controller = args.native_git.resolve(strict=True), Path(__file__).resolve().parent
    controller_root = Path(text_git(controller, "rev-parse", "--show-toplevel"))
    require(text_git(controller_root, "rev-parse", "HEAD") == args.controller_commit
            and not git(controller_root, "status", "--porcelain"), "exact_clean_controller_required")
    require(sha((controller / "freeze_managed_structural.py").read_bytes()) == ORIGINAL_HELPER,
            "original_archive_helper_changed")
    require(text_git(root, "rev-parse", SOURCE + "^{tree}") == TREE
            and text_git(root, "rev-parse", BASE + "^{tree}") == BASE_TREE, "native_git_identity_changed")
    require(retained.MANIFEST_SHA == BASE_MANIFEST, "original5807_manifest_changed")
    previous = retained.load_manifest()
    require(previous["sourceAuthority"]["aggregateGitCommit"] == BASE
            and previous["sourceFiles"] == 5332 and previous["sourceBytes"] == 99612517,
            "original5807_closure_changed")
    baseline_path = args.baseline_evidence.resolve(strict=True)
    baseline_raw = (baseline_path / "qualified-native-structural-source-v2.json").read_bytes()
    require(sha(baseline_raw) == BASE_QUALIFICATION, "baseline_qualification_changed")
    baseline = json.loads(baseline_raw)
    require(baseline["sourceCommit"] == BASE and len(baseline["cohorts"]) == 15,
            "baseline_cohort_identity_changed")
    bodies = {}
    baseline_ref = retain(bodies, "baseline/qualified-native-structural-source-v2.json", baseline_raw)
    # Retain exact original relative receipt paths; do not relabel old executions.
    baseline_files = []
    for leaf in ("baseline-061-qualified-native-source-v2.json",
                 "retained-088-qualified-native-structural-source-v1.json",
                 "structural-native-freeze-receipt-v2.json"):
        path = baseline_path / leaf
        require(path.is_file() and not path.is_symlink(), "missing_original_baseline_metadata")
        baseline_files.append(retain(bodies, "baseline/" + leaf, path.read_bytes()))
    for directory in ("cohorts", "retained"):
        for path in sorted((baseline_path / directory).rglob("*")):
            if path.is_file():
                require(not path.is_symlink() and path.resolve().is_relative_to(baseline_path), "baseline_evidence_symlink")
                name = "baseline/" + str(path.relative_to(baseline_path))
                baseline_files.append(retain(bodies, name, path.read_bytes()))
    for row in baseline["cohorts"]:
        for role in ("receipt", "inputReceipt", "log", "sourceManifest", "runner"):
            item = row.get(role)
            if item:
                raw = bodies.get("baseline/" + item["relativePath"])
                require(raw is not None and sha(raw) == item["sha256"] and len(raw) == item["bytes"],
                        "baseline_receipt_missing_or_changed:" + row["id"])

    original_files, _ = original.archive_tree(root, BASE, previous, False)
    require(original_files == previous["files"], "original5807_full_git_body_changed")
    files, changed = original.archive_tree(root, SOURCE, previous, True)
    require(set(previous["files"]).issubset(files), "source_removal_not_supported")
    changes = []
    for line in text_git(root, "diff", "--name-status", "--no-renames", BASE, SOURCE).splitlines():
        status, name = line.split("\t")
        require(status in ("A", "M") and name in changed, "unsupported_or_missing_native_delta")
        mode, kind, blob = text_git(root, "ls-tree", SOURCE, "--", name).split("\t")[0].split()
        raw = changed[name]
        require(kind == "blob" and mode in ("100644", "100755")
                and hashlib.sha1(b"blob " + str(len(raw)).encode() + b"\0" + raw).hexdigest() == blob,
                "native_blob_or_mode_changed")
        row = {"status": status, "path": name, "mode": mode, "executable": mode == "100755",
               "gitBlob": blob, "bytes": len(raw), "sha256": sha(raw)}
        if status == "M":
            before = git(root, "show", BASE + ":" + name)
            require(sha(before) == previous["files"][name]["sha256"], "baseline_changed_body_mismatch")
            row["beforeSHA256"] = sha(before)
        changes.append(row)
    require({r["path"] for r in changes} == set(changed), "complete_native_delta_required")
    module_files = {n for n in files if n.startswith(("any/", "heart/", "sync/"))}
    # NUL output retains non-ASCII original fixture names without Git C quoting.
    # Match the whole set, not only a count or a sparse working-tree inventory.
    native_paths = {n.decode() for n in git(root, "ls-tree", "-rz", "--name-only", SOURCE,
                                          "--", "any", "heart", "sync").split(b"\0") if n}
    require(module_files == native_paths and len(module_files) == 5258,
            "complete_original_four_module_source_required")
    locks = {}
    for name in MODULE_LOCKS:
        before, after = git(root, "show", BASE + ":" + name), git(root, "show", SOURCE + ":" + name)
        require(before == after, "unreviewed_native_dependency_change:" + name)
        locks[name] = sha(after)

    # The transport log is kept in the original closed evidence archive.
    archive_raw = args.transport_archive.read_bytes()
    require(sha(archive_raw) == TRANSPORT_ARCHIVE, "transport_archive_changed")
    transport = {}
    with zipfile.ZipFile(io.BytesIO(archive_raw)) as archive:
        require(archive.testzip() is None and len(archive.namelist()) == len(set(archive.namelist())) == 14,
                "transport_archive_integrity_changed")
        for name in archive.namelist():
            require(logical.safe_name(name) and not archive.getinfo(name).is_dir(), "invalid_transport_archive_member")
            transport[name] = archive.read(name)
            retain(bodies, "retained/transport/" + name, transport[name])
    t_input, t_result, t_log = (transport["transport-r2." + name] for name in ("input.json", "result.json", "jsonl"))
    result, inputs = json.loads(t_result), json.loads(t_input)
    require(sha(t_result) == "da0fe3561b43e075543279a597a235095ec0cbb65adc509b479d1c30d57a29f0"
            and sha(t_log) == result["logSHA256"] == "7cb624e33dabba09d243d271562032ed7dbbd3154ca7c9f59ba2a941d9c8c929"
            and sha(t_input) == result["inputSHA256"] and result["status"] == "PASS" and result["exitCode"] == 0
            and result["sourceStillClean"] is True and result["locksUnchanged"] is True,
            "transport_actual_receipt_changed")
    require(result["source"] == inputs["source"] == "297b926fd94e38c9c23d6c139157387aa5397682",
            "transport_source_changed")
    methods = pass_methods(t_log)
    require(len(methods) == len(set(methods)) == 19, "transport19_changed")
    require(not git(root, "diff", "--name-only", result["source"], SOURCE, "--",
                    "sync/net/secureservice", "sync/net/transport"), "qualified_transport_code_changed")
    cohorts = [{"id": "transport-r2", "sourceCommit": result["source"],
                "sourceTree": text_git(root, "rev-parse", result["source"] + "^{tree}"),
                "status": "PASS_REUSED_AT_RECORDED_INPUT", "executedAtFrozenSource": False,
                "acceptedSelections": methods, "actualCommandExitCode": 0, "noNewExecutionByFreezer": True,
                "receipt": artifact(t_result, relativePath="retained/transport/transport-r2.result.json"),
                "inputReceipt": artifact(t_input, relativePath="retained/transport/transport-r2.input.json"),
                "log": artifact(t_log, relativePath="retained/transport/transport-r2.jsonl"),
                "scope": "actual original authenticated encrypted transports; no Space/live-node authority claim"}]
    rows = [
        ("raw-fence-r1", SOURCE, PREFIX + "evidence/raw-fence-r1/", "test.log", "3a5f43baab4f7dd63b9898e29196b32cf298ce66",
         "ff92de57115cf229388effe3e427bc292c55e75c4511f4f2f3980a19597679f8", "6d1a38043ac62c72ed1c384777fc818090fd57615f01b5785d6f20d562cca53a",
         ["TestManagedTreeNativeTransportACLDeliveryFences"]),
        ("node-configuration-r1", SOURCE, PREFIX + "evidence/node-configuration-r1/", "test.log", "3dcb04a223429f8a5b25c7163225a2f89924091e",
         "1b46f4adbf79e337c856e3f54fd71b9566c80f466519c59eaa113e330c1e51b0", "6e7ba0e9d03481ef29501b7a45612f668a093214e5af78541f187d5b4b1dd920",
         ["TestManagedTreeNativeNodeConfigurationFences"]),
        ("sdk-peer-r1", SOURCE, PREFIX + "evidence/sdk-peer-r1/", "stdout.jsonl", "3c5db06f3f262898f6926b1c5dd30b005470ab4e",
         "35f74a25793f4afcab8a8c29b189d7e58842216d3b8653a212c27f3102443a7c", "e775ef015112645eaecdcf119bc407f7aee1141fa36c4ea9cb3aeda4df3e117a",
         ["TestUnifiedSignedReceiptsAndLargeAssetsAcrossPeers", "TestUnifiedManagedSourceStructuralOfflinePeers"]),
        ("native-policy-lifecycle-r2", LIFECYCLE_EVIDENCE, PREFIX + "evidence/native-policy-lifecycle/native-r2/", "stdout.jsonl",
         "cebf6e653cf00c712c2e665c288688738b33f8c7", "48df289a43f85c23130b3f38e5cbeaf5c91581db5d293aa5f06d7f286b0e4f1e",
         "5cd30e993084d7afb708f270aefcecfd384eb2a9b94b2b493202be066b20068e", ["TestBoundManagedReadPolicyLifecycle"]),
    ]
    for identifier, pin, prefix, log_name, source, result_hash, log_hash, selection in rows:
        cohorts.append(cohort(root, bodies, identifier, pin, prefix, log_name, source,
                              result_hash, log_hash, expected_methods=selection))
        git_directory(root, pin, prefix, "retained/" + identifier + "/", bodies)
    require(len(cohorts) == 5, "new_cohort_count_changed")
    raw_paths = ["sync/commonspace/object/acl/managedread", "sync/commonspace/object/acl/syncacl/request.go",
                 "sync/commonspace/object/tree/synctree", "sync/commonspace/sync/objectsync/objectmessages",
                 "sync/commonspace/sync/objectsync/synchandler.go", "sync/net/streampool"]
    require(not git(root, "diff", "--name-only", rows[0][4], SOURCE, "--", *raw_paths),
            "qualified_raw_fence_code_changed")
    require(not git(root, "diff", "--name-only", rows[1][4], SOURCE, "--", "sync"),
            "qualified_node_configuration_input_changed")
    peer_delta = text_git(root, "diff", "--name-only", rows[2][4], SOURCE,
                          "--", "any", "heart", "sync", "go.work", "go.work.sum").splitlines()
    require(peer_delta == ["sync/commonspace/sync/objectsync/managed_read_node_configuration_test.go"],
            "qualified_composed_sdk_product_input_changed")
    lifecycle_prefix = PREFIX + "evidence/native-policy-lifecycle/"
    lifecycle_raw = git(root, "show", LIFECYCLE_EVIDENCE + ":" + lifecycle_prefix + "qualification.json")
    require(sha(lifecycle_raw) == "e23d00faa64771a0b4c636b2a73ed6149b8598153009a6b439f6f854e32552b7",
            "lifecycle_qualification_changed")
    lifecycle = json.loads(lifecycle_raw)
    actual_delta = text_git(root, "diff", "--name-only", lifecycle["testedSource"], SOURCE,
                           "--", "any", "heart", "sync", "go.work", "go.work.sum").splitlines()
    require(actual_delta == lifecycle["unselectedTestOnlyDifferences"]
            and all(n.endswith("_test.go") for n in actual_delta), "lifecycle_product_bytes_changed")
    lifecycle_proof = retain(bodies, "retained/lifecycle-qualification.json", lifecycle_raw)
    git_directory(root, LIFECYCLE_EVIDENCE, lifecycle_prefix + "native-r1/",
                  "retained/lifecycle-failed-r1/", bodies)
    require(json.loads(bodies["retained/lifecycle-failed-r1/result.json"])["exitCode"] != 0,
            "prior_fixture_failure_not_retained")
    qualification = {
        "schema": "pinkha-managed-network-native-source-qualification-v1",
        "status": "SOURCE_CANDIDATE_WITH_SCOPED_NATIVE_EVIDENCE",
        "sourceCommit": SOURCE, "sourceTree": TREE, "nativePolicy": POLICY,
        "baseline": {"sourceCommit": BASE, "sourceTree": BASE_TREE,
                     "sourceManifestSHA256": BASE_MANIFEST, "reuseOnly": True,
                     "qualification": baseline_ref, "cohorts": baseline["cohorts"],
                     "retainedFiles": baseline_files},
        "cohorts": cohorts, "lifecycleQualification": lifecycle_proof,
        "changedFiles": changes, "unchangedOriginalModuleLocks": locks,
        "fourModuleSourceFiles": len(module_files),
        "rootWorkspaceFiles": ["go.work", "go.work.sum"],
        "affectedSDKUnselectedTestOnlyDelta": peer_delta,
        "sourceFreezePerformsNoTests": True, "allEvidenceUsesActualExecutionSource": True,
        "appleBuildAcceptance": "NOT_RUN", "swiftRuntimeAcceptance": "NOT_RUN",
        "liveCoordinatorACLRevocationAcceptance": "NOT_RUN",
        "productionDefaultPolicy": "disabled", "sourceCandidateOnly": True,
        "runtimeQualified": False, "keyboardActivated": False,
        "threeApplicationAcceptance": False, "remoteAcknowledgementClaim": False,
    }
    qualification_raw = raw_json(qualification)
    expected = copy.deepcopy(previous)
    expected["files"] = files
    expected["sourceFiles"], expected["sourceBytes"] = len(files), sum(r["bytes"] for r in files.values())
    expected["runtimeBuildDate"] = "2026-12-02"
    expected["sourcePins"] = {k: SOURCE for k in expected["sourcePins"]}
    expected["sourceAuthority"].update(aggregateGitCommit=SOURCE, aggregateGitTree=TREE,
        managedNetworkBaseCommit=BASE, managedNetworkBaseManifestSHA256=BASE_MANIFEST,
        managedNetworkQualificationSHA256=sha(qualification_raw), managedReadPolicy=POLICY)
    logical.valid_manifest(expected, len(files))
    manifest_raw = raw_json(expected)
    manifest_sha = sha(manifest_raw)
    delta = {"schema": "pinkha-unified-managed-source-delta-v1", "baseManifestSHA256": BASE_MANIFEST,
             "resultManifestSHA256": manifest_sha, "baseFiles": len(previous["files"]),
             "resultFiles": len(files), "removedFiles": [], "changedFiles": {n: files[n] for n in sorted(changed)}}
    evidence = args.evidence
    require(evidence.is_absolute() and evidence.resolve() == evidence and not evidence.exists(), "fresh_evidence_required")
    evidence.mkdir(mode=0o700, parents=True)
    overlay = evidence / "native-2d52239d-managed-network-overlay.tar.gz"
    archive_bodies = {"source-manifest.json": manifest_raw, "delta-manifest.json": raw_json(delta),
                      **{"files/" + n: b for n, b in changed.items()}}
    with overlay.open("xb") as output, gzip.GzipFile(filename="", mode="wb", fileobj=output, mtime=0) as compressed:
        with tarfile.open(fileobj=compressed, mode="w", format=tarfile.PAX_FORMAT) as archive:
            for name, body in sorted(archive_bodies.items()):
                info = tarfile.TarInfo(name)
                info.size, info.mode, info.mtime = len(body), 0o600, 0
                archive.addfile(info, io.BytesIO(body))
    with tarfile.open(overlay, "r:gz") as archive:
        actual, seen, readback = logical.checked_delta(archive, previous, BASE_MANIFEST, manifest_sha, len(files))
        require(actual == expected and seen == set(changed) and readback == manifest_raw, "original_delta_parser_rejected")
        for name in seen:
            require(sha(archive.extractfile("files/" + name).read()) == files[name]["sha256"], "overlay_body_changed")
    profile = {"schema": "pinkha-managed-network-native-source-profile-v1", "aggregateGitCommit": SOURCE,
               "aggregateGitTree": TREE, "baseCommit": BASE, "baseManifestSHA256": BASE_MANIFEST,
               "resultManifestSHA256": manifest_sha, "qualificationSHA256": sha(qualification_raw),
               "overlaySHA256": logical.digest(overlay), "sourceFiles": len(files),
               "sourceBytes": expected["sourceBytes"], "runtimeBuildDate": expected["runtimeBuildDate"],
               "managedReadPolicy": POLICY, "changes": {n: files[n] for n in sorted(changed)},
               "appleRuntimeAcceptance": "NOT_RUN", "sourceCandidateOnly": True,
               "runtimeQualified": False, "keyboardActivated": False}
    bodies.update({"source-manifest.json": manifest_raw, "delta-manifest.json": raw_json(delta),
                   "qualified-native-managed-network-source-v1.json": qualification_raw,
                   "managed-network-profile.json": raw_json(profile)})
    for name, raw in sorted(bodies.items()):
        path = evidence / name
        path.parent.mkdir(mode=0o700, parents=True, exist_ok=True)
        with path.open("xb") as stream:
            stream.write(raw)
        path.chmod(0o600)
    receipt = {"schema": "pinkha-managed-network-native-freeze-v1", "status": "SOURCE_FROZEN_NO_BUILD_OR_RUNTIME_EXECUTED",
               "sourceCommit": SOURCE, "sourceTree": TREE, "controllerCommit": args.controller_commit,
               "controllerSHA256": logical.digest(Path(__file__)), "originalHelperSHA256": ORIGINAL_HELPER,
               "sourceManifestSHA256": manifest_sha, "profileSHA256": sha(raw_json(profile)),
               "qualificationSHA256": sha(qualification_raw), "overlaySHA256": logical.digest(overlay),
               "sourceFiles": len(files), "sourceBytes": expected["sourceBytes"], "changedFiles": len(changed),
               "retainedBaselineCohorts": 15, "newScopedCohorts": 5,
               "allSourceBodiesFromImmutableGit": True, "originalCheckedDeltaReadback": True,
               "evidenceFiles": {n: artifact(b) for n, b in sorted(bodies.items())},
               "appleBuildAcceptance": "NOT_RUN", "liveNetworkAcceptance": "NOT_RUN"}
    logical.write_json(evidence / "managed-network-freeze-receipt.json", receipt)
    print(json.dumps({k: receipt[k] for k in ("status", "sourceCommit", "sourceManifestSHA256", "profileSHA256",
                                            "qualificationSHA256", "overlaySHA256", "sourceFiles", "sourceBytes", "changedFiles")}))


if __name__ == "__main__":
    main()
