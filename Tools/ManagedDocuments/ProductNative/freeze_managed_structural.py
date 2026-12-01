#!/usr/bin/env python3
"""Freeze the qualified structural candidate; never build or select a runtime.

The original 061 source closure and delta parser remain the authority. Every
source body comes from immutable native Git objects; individual execution
receipts retain their actual source, partial outcomes and earlier input hashes.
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
import subprocess
import sys
import tarfile

sys.dont_write_bytecode = True
import materialize_source_binding as base
import materialize_source as logical
from materialize_source import require, safe_name, valid_manifest

SOURCE = "088f1f67c064cd0218b6490150ad098628f802ce"
EXECUTED = "691b85bb5590e8b87ab4f821de73494df6db7f86"
SOURCE_TREE = "c9d5b60b9c607e3287102b5236a04b549ef96eb7"
BASE = "061dde6aa875bd275e1f45ce0763bee6de0d59b1"
BASE_TREE = "523d4a37945e7e5ee9ea1b808104faed8d524eb7"
BASE_MANIFEST = "bb18b8efe025eb47360d02f53ab2446fd5f708c1f63930452d6fcc46c876035a"
BASE_QUALIFICATION = "490b60039e0068ede98f83481ef08aa52de0c0a8a04a9951db754e590dd4d918"
CONTROLLER_BASE = "1f47806a8c4a9a1b437f1e35631691987578dcfc"
PREFIX = "Tools/ManagedDocuments/Native/"

# id, Git receipt owner, input, result, log, expected log digest, accepted count.
COHORTS = [
    ("managed-foundation-r1", SOURCE, "ManagedStructural/component-r1-input.json", "ManagedStructural/component-r1-result.json", "ManagedStructural/component-r1-go-test.log", "2964d7607a04f070039def1d8e3cc25641e4e898133aa7dadb660332bd0fcabe", 11),
    ("managed-mode-r2", SOURCE, "ManagedStructural/component-r2-input.json", "ManagedStructural/component-r2-result.json", "ManagedStructural/component-r2-go-test.log", "27a45bafa416b0b0f8158f3d420db0a9ba08847c47bf2c7a64262211a0048b7a", 7),
    ("creation-store-r1", SOURCE, "ManagedStructural/store-r1-input.json", "ManagedStructural/store-r1-result.json", "ManagedStructural/store-r1-go-test.log", "7249b9e46c51a001bce62282f9b9378f059aedc1ac5f07e8d15e73c8bb09b128", 3),
    ("source-typed-proof-r1", "8aac0bfa08948c06592c1b61d9d28ddfc60a36c0", None, "ManagedSourceStructural/source-structural-r1.result.json", "ManagedSourceStructural/source-structural-r1.log", "302839a076141266d36a074000f2d8767573ee6af060105a88a62785b9891eba", 4),
    ("source-generic-fence-r1", SOURCE, "ManagedStructural/source-generic-fence-r1/input.json", "ManagedStructural/source-generic-fence-r1/result.json", "ManagedStructural/source-generic-fence-r1/go-test.log", "3f182f27e163ffefc2dcd15f82e2ffc426cf284942e216e04d459cef436f63b1", 1),
    ("source-codec-proof-r2", "1592616eecefc1d1c714841a646ffb961548b6c7", None, "ManagedSourceStructural/source-structural-r2.result.json", "ManagedSourceStructural/source-structural-r2.log", "42b1113d8bae2df4cb8ca3b064121e8fb9320bfc04d283f8c25a962ba477072c", 9),
    ("source-prepared-guard-r1", SOURCE, "ManagedStructural/source-prepared-guard-r1/input.json", "ManagedStructural/source-prepared-guard-r1/result.json", "ManagedStructural/source-prepared-guard-r1/go-test.log", "7aac9e45c022d1421d94d8f8e4b943299688f1794bad3e0cd33cd6e31c2ed1a0", 6),
    ("source-prepared-capacity-r2", SOURCE, "ManagedStructural/source-prepared-capacity-r2/input.json", "ManagedStructural/source-prepared-capacity-r2/result.json", "ManagedStructural/source-prepared-capacity-r2/go-test.log", "7fc5fd4cd88dfc181483262529a91eb3bc4df36fccb00b6d964b2de7c2a6d325", 1),
    ("source-prepared-capacity-r3", SOURCE, "ManagedStructural/source-prepared-capacity-r3/input.json", "ManagedStructural/source-prepared-capacity-r3/result.json", "ManagedStructural/source-prepared-capacity-r3/go-test.log", "b9649f212cb9a725c53836e13844ba5c4c96fd26f4e404fa325379b628ce660b", 2),
    ("source-store-r1", SOURCE, "ManagedStructural/source-store-r1/input.json", "ManagedStructural/source-store-r1/result.json", "ManagedStructural/source-store-r1/go-test.log", "86ca6667e0df90c1cdbe5c6086f8bdee2cbfb2a5101c5f20ea6875dc91546957", 1),
    ("mode-http-r1", SOURCE, "ManagedEditorMode/input.json", "ManagedEditorMode/result.json", "ManagedEditorMode/go-test.log", "252a2ee7c97ae1c0f46a363bdb73c65256ff1c4bae51c66808799b55e3d293a1", 3),
    ("mode-query-r2", SOURCE, "ManagedEditorMode/query-r2/input.json", "ManagedEditorMode/query-r2/result.json", "ManagedEditorMode/query-r2/test.log", "5a6e32b532e5abe8f88e183942f122fe185f0881b0eb1c4d5940092a9420daba", 1),
    ("source-structural-http-r1", SOURCE, "ManagedSourceStructuralHTTP/input.json", "ManagedSourceStructuralHTTP/result.json", "ManagedSourceStructuralHTTP/go-test.log", "83a85371899b398c8a8a1f0c24ba6a279836c9be36b56b73a1e94d713cb2f32d", 1),
]


def raw_json(value):
    return (json.dumps(value, sort_keys=True, indent=2) + "\n").encode()


def sha(data):
    return hashlib.sha256(data).hexdigest()


def artifact(data, **fields):
    return {**fields, "bytes": len(data), "sha256": sha(data)}


def git(root, *arguments):
    return subprocess.check_output(["git", "-C", str(root), *arguments])


def text_git(root, *arguments):
    return git(root, *arguments).decode().strip()


def archive_tree(root, pin, original, retain_changes):
    """Original regular-file Git export and mode-preserving closure algorithm."""
    files, bodies = {}, {}
    process = subprocess.Popen(["git", "-C", str(root), "archive", "--format=tar", pin], stdout=subprocess.PIPE)
    try:
        with tarfile.open(fileobj=process.stdout, mode="r|") as incoming:
            for member in incoming:
                if member.isdir():
                    continue
                require(member.isfile() and safe_name(member.name) and member.name not in files,
                        "native_tree_requires_unique_regular_files")
                with incoming.extractfile(member) as body:
                    content = body.read()
                previous = original["files"].get(member.name)
                executable = bool(member.mode & 0o111)
                mode = previous["mode"] if previous is not None else ("0755" if executable else "0644")
                require(bool(int(mode, 8) & 0o111) == executable, "unreviewed_executable_mode_change:" + member.name)
                row = {"bytes": len(content), "mode": mode, "sha256": sha(content)}
                files[member.name] = row
                if retain_changes and previous != row:
                    bodies[member.name] = content
        require(process.wait() == 0, "git_archive_failed")
    finally:
        if process.poll() is None:
            process.terminate()
            process.wait()
        process.stdout.close()
    return files, bodies


def collect_cohorts(root):
    rows, bodies = [], {}
    for identifier, pin, input_name, result_name, log_name, log_sha, count in COHORTS:
        result_raw = git(root, "show", pin + ":" + PREFIX + result_name)
        log_raw = git(root, "show", pin + ":" + PREFIX + log_name)
        result = json.loads(result_raw)
        require(sha(log_raw) == log_sha == result["logSHA256"], "cohort_log_changed:" + identifier)
        accepted = re.findall(r"^--- PASS: ([^ (]+)", log_raw.decode(), re.MULTILINE)
        require(len(accepted) == count and len(set(accepted)) == count, "cohort_selection_changed:" + identifier)
        partial = identifier == "source-prepared-capacity-r2"
        require(result["exitCode"] == (1 if partial else 0), "cohort_exit_changed:" + identifier)
        require(not re.search(r"^--- SKIP:", log_raw.decode(), re.MULTILINE), "cohort_was_skipped:" + identifier)
        inputs = json.loads(git(root, "show", pin + ":" + PREFIX + input_name)) if input_name else result
        source = inputs.get("source", inputs.get("sourceCommit"))
        if source:
            require(re.fullmatch(r"[0-9a-f]{40}", source), "invalid_cohort_source")
            source_tree = text_git(root, "rev-parse", source + "^{tree}")
            witness = {"kind": "git_commit", "sourceCommit": source, "sourceTree": source_tree}
        else:
            # These original pre-commit component runs recorded a base and exact
            # per-file hashes. Never invent a clean executed commit for them.
            require(inputs.get("base") and inputs.get("files"), "cohort_source_witness_missing")
            witness = {"kind": "base_and_recorded_file_hashes", "base": inputs["base"],
                       "files": inputs["files"], "cleanExecutedCommitKnown": False}
        row = {"id": identifier, "receiptGitCommit": pin, "executionWitness": witness,
               "executedAtFrozenSource": source == SOURCE, "qualification": "PARTIAL_REUSED" if partial else "PASS",
               "actualCommandExitCode": result["exitCode"], "acceptedSelections": accepted,
               "command": inputs.get("command", inputs.get("selection")), "recordedResult": result,
               "compileOnlyPackagesAreNotTestMethods": True, "noNewExecutionByFreezer": True}
        for role, name, raw in [("receipt", result_name, result_raw), ("log", log_name, log_raw)]:
            relative = "cohorts/" + identifier + "/" + ("result.json" if role == "receipt" else "go-test.log")
            bodies[relative] = raw
            row[role] = artifact(raw, gitPath=PREFIX + name, relativePath=relative)
        if input_name:
            raw = git(root, "show", pin + ":" + PREFIX + input_name)
            if result.get("inputSHA256"):
                require(sha(raw) == result["inputSHA256"], "cohort_input_changed:" + identifier)
            relative = "cohorts/" + identifier + "/input.json"
            bodies[relative] = raw
            row["inputReceipt"] = artifact(raw, gitPath=PREFIX + input_name, relativePath=relative)
        if partial:
            row["retainedFailure"] = "Object Status referenced an unavailable request variable; Object/Store packages did not compile. Only the native prospective guard method passed. The original exit 1 is preserved."
            row["correction"] = "179009b9fdd37e679389f6f62b44474487626383"
        rows.append(row)
    require(rows[-1]["executionWitness"]["sourceCommit"] == EXECUTED
            and rows[-1]["acceptedSelections"] == ["TestManagedSourceStructuralHTTPOriginalLifecycle"],
            "actual_final_source_http_gate_missing")
    return rows, bodies


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--native-root", required=True, type=Path)
    parser.add_argument("--baseline-qualification", required=True, type=Path)
    parser.add_argument("--evidence", required=True, type=Path)
    parser.add_argument("--controller-commit", required=True)
    args = parser.parse_args()
    root = args.native_root.resolve(strict=True)
    controller = Path(__file__).resolve().parent
    controller_root = Path(text_git(controller, "rev-parse", "--show-toplevel"))
    require(text_git(root, "rev-parse", "HEAD") == SOURCE and not git(root, "status", "--porcelain"), "native_pin_or_clean_state_changed")
    require(text_git(controller_root, "rev-parse", "HEAD") == args.controller_commit
            and not git(controller_root, "status", "--porcelain"), "controller_pin_or_clean_state_changed")
    require(text_git(root, "rev-parse", SOURCE + "^{tree}") == SOURCE_TREE
            and text_git(root, "rev-parse", BASE + "^{tree}") == BASE_TREE, "native_git_tree_changed")
    require(base.MANIFEST_SHA == BASE_MANIFEST, "original061_manifest_changed")
    original = base.load_manifest()
    require(original["sourceAuthority"]["aggregateGitCommit"] == BASE
            and original["sourceFiles"] == 5203 and original["sourceBytes"] == 93323404,
            "original061_closure_identity_changed")
    base_raw = args.baseline_qualification.read_bytes()
    require(sha(base_raw) == BASE_QUALIFICATION, "original061_qualification_changed")
    baseline = json.loads(base_raw)
    require(baseline["sourceCommit"] == BASE and baseline["sourceTree"] == BASE_TREE, "baseline_source_changed")
    # Check every old receipt still exists byte-exactly, without rerunning or
    # relabeling any old PASS/partial result as a structural candidate execution.
    for cohort in baseline["cohorts"]:
        for key in ("receipt", "inputReceipt", "log"):
            entry = cohort.get(key)
            if entry:
                old = Path(entry["path"]).read_bytes()
                require(len(old) == entry["bytes"] and sha(old) == entry["sha256"], "missing_or_changed_baseline_evidence:" + cohort["id"])
    base_files, _ = archive_tree(root, BASE, original, False)
    require(base_files == original["files"], "original061_full_git_bodies_do_not_match_retained_closure")
    files, changed = archive_tree(root, SOURCE, original, True)
    require(set(original["files"]).issubset(files), "source_removal_not_qualified")
    changes = []
    for line in text_git(root, "diff", "--name-status", "--no-renames", BASE, SOURCE).splitlines():
        status, name = line.split("\t")
        require(status in ("A", "M") and safe_name(name), "unqualified_native_change_kind")
        body = changed.get(name)
        require(body is not None, "native_delta_membership_changed:" + name)
        mode, kind, blob = text_git(root, "ls-tree", SOURCE, "--", name).split("\t")[0].split()
        require(kind == "blob" and mode in ("100644", "100755"), "native_mode_changed")
        require(hashlib.sha1(b"blob " + str(len(body)).encode() + b"\0" + body).hexdigest() == blob, "native_git_body_changed")
        row = {"status": status, "path": name, "mode": mode, "executable": mode == "100755",
               "gitBlob": blob, "bytes": len(body), "sha256": sha(body)}
        if status == "M":
            before = git(root, "show", BASE + ":" + name)
            before_mode, _, before_blob = text_git(root, "ls-tree", BASE, "--", name).split("\t")[0].split()
            require(sha(before) == original["files"][name]["sha256"], "baseline_body_changed")
            row.update(beforeSHA256=sha(before), beforeMode=before_mode, beforeGitBlob=before_blob)
        changes.append(row)
    require({x["path"] for x in changes} == set(changed), "complete_diff_membership_changed")
    doc_delta = text_git(root, "diff", "--name-only", EXECUTED, SOURCE).splitlines()
    require(len(doc_delta) == 5 and all(x.startswith(PREFIX + "ManagedSourceStructuralHTTP/") for x in doc_delta), "executed_to_freeze_code_delta_changed")
    require(not git(root, "diff", "--name-only", EXECUTED, SOURCE, "--", "any", "heart", "sync", "go.work"), "unexecuted_native_code_delta")
    cohorts, evidence_bodies = collect_cohorts(root)
    patch = git(root, "diff", "--binary", "--full-index", "--no-renames", BASE, SOURCE)
    qualification = {
        "schema": "pinkha-qualified-native-structural-source-v1/1", "schemaVersion": 1,
        "assembledAtUTC": datetime.datetime.now(datetime.timezone.utc).isoformat(),
        "sourceCommit": SOURCE, "sourceTree": SOURCE_TREE, "baseline": BASE, "baselineTree": BASE_TREE,
        "embeddedSDK": {"path": "any/.runtime-artifacts/sdk-source", "sourceTree": text_git(root, "rev-parse", SOURCE + ":any/.runtime-artifacts/sdk-source")},
        "qualificationState": "NATIVE_SCOPED_STRUCTURAL_COHORTS_ACCEPTED_APPLE_AND_UI_PENDING",
        "changedFilePolicy": "Complete immutable Git A/M body inventory, original baseline modes and executable bits; no working-tree bodies.",
        "changedFiles": changes, "deletions": [], "renames": [],
        "sourcePatch": artifact(patch, relativePath="native-061-to-088f-structural.patch", baseline=BASE, sourceCommit=SOURCE),
        "baselineQualification": {"reuseOnly": True, "sourceCommit": BASE, "fullManifestSHA256": BASE_MANIFEST,
            "manifest": artifact(base_raw, relativePath="baseline-061-qualified-native-source-v2.json"),
            "allReferencedReceiptHashesVerified": True, "baselineNotReexecuted": True},
        "cohorts": cohorts,
        "executedToFreezeDelta": {"executedSourceCommit": EXECUTED, "sourceCommit": SOURCE, "paths": doc_delta,
            "nativeCodeChanged": False, "scope": "Five evidence/document files only; the actual HTTP execution remains pinned to691b."},
        "evidencePolicy": {"allTestsExecutedAtFrozenCommit": False, "noUnchangedPassingGateReplayed": True,
            "partialCommandsKeepOriginalExitCode": True, "preCommitInputsRetainBaseAndFileHashes": True,
            "componentTestsAreNotAppleOrThreeAppAcceptance": True, "syntheticDataOnly": True,
            "remoteReplicatedAcknowledgement": False, "fullThreeApplicationAcceptance": "PRO03_PENDING"},
        "candidateGates": {"runtimeQualified": False, "keyboardActivated": False, "appleRuntimeAccepted": False,
            "newNativeRuntimeBuilt": False, "genuineOriginalRendererAccepted": False, "structuralPeerMergeAccepted": False},
        "controller": {"baseCommit": CONTROLLER_BASE, "commit": args.controller_commit,
            "helper": "Tools/ManagedDocuments/ProductNative/freeze_managed_structural.py", "helperSHA256": sha(Path(__file__).read_bytes())},
    }
    qraw = raw_json(qualification)
    expected = copy.deepcopy(original)
    expected["files"] = files
    expected["sourceFiles"] = len(files)
    expected["sourceBytes"] = sum(x["bytes"] for x in files.values())
    expected["sourceAuthority"].update(aggregateGitCommit=SOURCE, aggregateGitTree=SOURCE_TREE,
        managedStructuralBaseCommit=BASE, managedStructuralBaseManifestSHA256=BASE_MANIFEST,
        managedStructuralQualificationSHA256=sha(qraw))
    expected["sourcePins"] = {name: SOURCE for name in expected["sourcePins"]}
    valid_manifest(expected, len(files))
    mraw = raw_json(expected)
    delta = {"schema": "pinkha-unified-managed-source-delta-v1", "baseManifestSHA256": BASE_MANIFEST,
             "resultManifestSHA256": sha(mraw), "baseFiles": len(original["files"]), "resultFiles": len(files),
             "removedFiles": [], "changedFiles": {name: files[name] for name in sorted(changed)}}
    evidence = args.evidence.resolve()
    require(not evidence.exists(), "preserve_existing_structural_freeze")
    evidence.mkdir(mode=0o700, parents=True)
    archive_path = evidence / "native-088f1f67-structural-overlay.tar.gz"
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
        checked, names, checked_raw = logical.checked_delta(archive, original, BASE_MANIFEST, sha(mraw), len(files))
        require(checked == expected and names == set(changed) and checked_raw == mraw, "original_delta_readback_changed")
        # The original parser checks inventory/size; verify exact bodies too.
        for name in names:
            raw = archive.extractfile("files/" + name).read()
            require(raw == changed[name] and sha(raw) == files[name]["sha256"], "delta_body_readback_changed:" + name)
    profile = {"schema": "pinkha-managed-structural-native-source-profile-v1", "sourceCandidateOnly": True,
        "aggregateGitCommit": SOURCE, "aggregateGitTree": SOURCE_TREE, "baseCommit": BASE,
        "baseManifestSHA256": BASE_MANIFEST, "resultManifestSHA256": sha(mraw), "changes": delta["changedFiles"],
        "sourceFiles": len(files), "sourceBytes": expected["sourceBytes"], "overlaySHA256": logical.digest(archive_path),
        "qualificationSHA256": sha(qraw), "qualificationReceiptSchema": qualification["schema"],
        "nativeQualificationCohorts": cohorts, "baselineQualification": qualification["baselineQualification"],
        "appleRuntimeAcceptance": "NOT_RUN", "newNativeRuntimeBuilt": False, "productAcceptance": "PENDING",
        "runtimeQualified": False, "keyboardActivated": False,
        "requiredNextGate": "Sole Apple owner derives a distinct materializer/controller and actual original consumer acceptance; no existing profile/artifact substitution."}
    praw = raw_json(profile)
    evidence_bodies.update({"qualified-native-structural-source-v1.json": qraw,
        "baseline-061-qualified-native-source-v2.json": base_raw,
        "native-061-to-088f-structural.patch": patch,
        "source-manifest.json": mraw, "delta-manifest.json": raw_json(delta),
        "structural-source-candidate-profile.json": praw})
    for name, raw in evidence_bodies.items():
        require(safe_name(name), "unsafe_evidence_path")
        target = evidence / name
        target.parent.mkdir(mode=0o700, parents=True, exist_ok=True)
        with target.open("xb") as output:
            output.write(raw)
        require(target.read_bytes() == raw, "evidence_readback_changed")
    require(text_git(root, "rev-parse", "HEAD") == SOURCE and not git(root, "status", "--porcelain"), "native_source_changed_during_freeze")
    require(text_git(controller_root, "rev-parse", "HEAD") == args.controller_commit
            and not git(controller_root, "status", "--porcelain"), "controller_changed_during_freeze")
    receipt = {"schema": "pinkha-managed-structural-native-freeze-receipt-v1", "sourceCommit": SOURCE,
        "executedHTTPSourceCommit": EXECUTED, "sourceTree": SOURCE_TREE, "baselineCommit": BASE,
        "baseManifestSHA256": BASE_MANIFEST, "sourceManifestSHA256": sha(mraw), "qualificationSHA256": sha(qraw),
        "profileSHA256": sha(praw), "sourceFiles": len(files), "sourceBytes": expected["sourceBytes"],
        "changedFiles": sorted(changed), "archivePath": str(archive_path), "archiveBytes": archive_path.stat().st_size,
        "archiveSHA256": profile["overlaySHA256"], "cohortCount": len(cohorts),
        "files": {name: artifact(raw) for name, raw in sorted(evidence_bodies.items())},
        "original061FullGitBodiesVerified": True, "originalBodyModeInventoryRetained": True,
        "originalDeltaParserReadback": True, "allChangedBodyReadbackSHA256Verified": True,
        "noSourceBodiesReadFromUncommittedWorkingTree": True, "nativeOrAppleBuildDispatched": False,
        "oldProductsAndRuntimeProfilesUnchanged": True, "runtimeQualified": False, "keyboardActivated": False,
        "controllerCommit": args.controller_commit}
    with (evidence / "structural-native-freeze-receipt.json").open("xb") as output:
        output.write(raw_json(receipt))
    print(json.dumps({k: v for k, v in receipt.items() if k not in ("files", "changedFiles")}, indent=2))


if __name__ == "__main__":
    main()
