#!/usr/bin/env python3
"""Freeze source-v1 native changes against the immutable qualified d527 source.

This preserves individual qualification cohorts; it does not relabel prior
cohorts as executed at the combined freeze or claim Apple runtime acceptance.
"""
import argparse
import copy
import gzip
import hashlib
import io
import json
from pathlib import Path
import subprocess
import sys
import tarfile

sys.dont_write_bytecode = True
import materialize_pro02 as base
from materialize_source import require, safe_name, valid_manifest

SOURCE_COMMIT = "061dde6aa875bd275e1f45ce0763bee6de0d59b1"
BASE_COMMIT = "d5279d963e2ae43d554956981fd7e484e19bdfe4"
QUALIFICATION_SHA = "490b60039e0068ede98f83481ef08aa52de0c0a8a04a9951db754e590dd4d918"
SOURCE_TREE = "523d4a37945e7e5ee9ea1b808104faed8d524eb7"

def raw_json(value):
    return (json.dumps(value, sort_keys=True, indent=2) + "\n").encode()

def sha(data):
    return hashlib.sha256(data).hexdigest()

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--native-root", required=True, type=Path)
    parser.add_argument("--qualification", required=True, type=Path)
    parser.add_argument("--evidence", required=True, type=Path)
    args = parser.parse_args()
    source = args.native_root.resolve(strict=True)
    controller = Path(__file__).resolve().parent
    profile_path = controller / "source-binding-profile.json"
    require(not profile_path.exists(), "preserve_existing_source_freeze")
    def git(*argv):
        return subprocess.check_output(["git", "-C", str(source), *argv])
    require(git("rev-parse", "HEAD").decode().strip() == SOURCE_COMMIT, "native_pin_changed")
    require(not git("status", "--porcelain", "--untracked-files=no"), "native_tracked_source_dirty")
    tree = git("rev-parse", SOURCE_COMMIT + "^{tree}").decode().strip()
    qualification_raw = args.qualification.read_bytes()
    require(sha(qualification_raw) == QUALIFICATION_SHA, "qualified_source_receipt_changed")
    qualification = json.loads(qualification_raw)
    require(qualification["schema"] == "pinkha-qualified-native-source-v1/1"
            and qualification["sourceCommit"] == SOURCE_COMMIT
            and qualification["baseline"] == BASE_COMMIT
            and qualification["sourceTree"] == tree == SOURCE_TREE
            and not qualification["deletions"] and not qualification["renames"],
            "qualified_source_identity_changed")
    qualified = {row["path"]: row for row in qualification["changedFiles"]}
    require(len(qualified) == len(qualification["changedFiles"]) == 47,
            "qualified_source_path_membership_changed")
    discovery = [row for row in qualification["cohorts"]
                 if row["id"] == "source-host-capability-discovery"]
    require(len(qualification["cohorts"]) == 15 and len(discovery) == 1
            and discovery[0]["sourceCommit"] == SOURCE_COMMIT
            and discovery[0]["sourceTree"] == SOURCE_TREE
            and discovery[0]["qualification"] == "PASS"
            and discovery[0]["actualCommandExitCode"] == 0
            and discovery[0]["acceptedSelections"] ==
                ["TestUnifiedManagedSourceHostCapabilityDiscovery"],
            "actual_global_and_bound_discovery_gate_required")
    require(qualification["unexecutedFreezeDelta"]["appleRuntimeAccepted"] is False,
            "qualification_must_not_claim_unbuilt_apple_runtime")
    original = base.load_manifest()
    require(original["sourceAuthority"]["aggregateGitCommit"] == BASE_COMMIT,
            "retained_source_pin_changed")
    expected = copy.deepcopy(original)
    files, changed_bodies = {}, {}
    process = subprocess.Popen(["git", "-C", str(source), "archive", "--format=tar", SOURCE_COMMIT],
                               stdout=subprocess.PIPE)
    try:
        with tarfile.open(fileobj=process.stdout, mode="r|") as incoming:
            for member in incoming:
                if member.isdir():
                    continue
                require(member.isfile() and safe_name(member.name) and member.name not in files,
                        "native_git_tree_must_be_unique_regular_files")
                with incoming.extractfile(member) as body:
                    content = body.read()
                previous = original["files"].get(member.name)
                # Git binds executable bits. Retained file modes are preserved
                # inside a newly created private tree; no existing modes change.
                executable = bool(member.mode & 0o111)
                mode = previous["mode"] if previous is not None else ("0755" if executable else "0644")
                require(bool(int(mode, 8) & 0o111) == executable, "review_source_executable_mode_change")
                row = {"bytes": len(content), "mode": mode, "sha256": sha(content)}
                files[member.name] = row
                if previous != row:
                    changed_bodies[member.name] = content
        require(process.wait() == 0, "git_source_archive_failed")
    finally:
        if process.poll() is None:
            process.terminate()
            process.wait()
        process.stdout.close()
    require(set(original["files"]).issubset(files), "native_source_removal_not_qualified")
    require(set(changed_bodies) == set(qualified),
            "changed_native_input_outside_qualified_receipt")
    for name, row in qualified.items():
        require(row["status"] in ("A", "M") and row["mode"] in ("100644", "100755")
                and files[name]["sha256"] == row["sha256"]
                and files[name]["bytes"] == row["bytes"]
                and bool(int(files[name]["mode"], 8) & 0o111) == row["executable"]
                and row["executable"] == (row["mode"] == "100755"),
                "qualified_native_body_or_mode_changed:" + name)
        body = changed_bodies[name]
        blob = hashlib.sha1(b"blob " + str(len(body)).encode() + b"\0" + body).hexdigest()
        require(blob == row["gitBlob"], "qualified_native_git_blob_changed:" + name)
        if row["status"] == "M":
            require(name in original["files"]
                    and original["files"][name]["sha256"] == row["beforeSHA256"]
                    and bool(int(original["files"][name]["mode"], 8) & 0o111) ==
                        (row["beforeMode"] == "100755"),
                    "qualified_native_baseline_changed:" + name)
        else:
            require(name not in original["files"], "qualified_new_path_already_present:" + name)
    expected["files"] = files
    expected["sourceFiles"] = len(files)
    expected["sourceBytes"] = sum(row["bytes"] for row in files.values())
    expected["sourceAuthority"].update(
        aggregateGitCommit=SOURCE_COMMIT, aggregateGitTree=tree,
        managedSourceBaseCommit=BASE_COMMIT,
        managedSourceBaseManifestSHA256=base.MANIFEST_SHA,
        managedSourceQualificationSHA256=sha(qualification_raw))
    expected["sourcePins"] = {name: SOURCE_COMMIT for name in expected["sourcePins"]}
    valid_manifest(expected, len(files))
    manifest_raw = raw_json(expected)
    manifest_sha = sha(manifest_raw)
    delta = {
        "schema": "pinkha-unified-managed-source-delta-v1",
        "baseManifestSHA256": base.MANIFEST_SHA, "resultManifestSHA256": manifest_sha,
        "baseFiles": len(original["files"]), "resultFiles": len(files), "removedFiles": [],
        "changedFiles": {name: files[name] for name in sorted(changed_bodies)}
    }
    evidence = args.evidence.resolve()
    evidence.mkdir(mode=0o700, parents=True, exist_ok=True)
    archive_path = evidence / ("native-" + SOURCE_COMMIT[:8] + "-overlay.tar.gz")
    require(not archive_path.exists(), "preserve_existing_native_packet")
    bodies = {"source-manifest.json": manifest_raw, "delta-manifest.json": raw_json(delta)}
    bodies.update({"files/" + name: content for name, content in changed_bodies.items()})
    with archive_path.open("xb") as output:
        with gzip.GzipFile(filename="", mode="wb", fileobj=output, mtime=0) as compressed:
            with tarfile.open(fileobj=compressed, mode="w", format=tarfile.PAX_FORMAT) as archive:
                for name, body in sorted(bodies.items()):
                    info = tarfile.TarInfo(name)
                    info.size, info.mode, info.mtime = len(body), 0o600, 0
                    archive.addfile(info, io.BytesIO(body))
    archive_path.chmod(0o600)
    with tarfile.open(archive_path, "r:gz") as archive:
        checked, changed, checked_raw = base.logical.checked_delta(
            archive, original, base.MANIFEST_SHA, manifest_sha, len(files))
        require(checked == expected and changed == set(changed_bodies) and checked_raw == manifest_raw,
                "fresh_packet_readback_changed")
    profile = {
        "schema": "pinkha-managed-source-binding-native-profile-v1",
        "aggregateGitCommit": SOURCE_COMMIT, "aggregateGitTree": tree,
        "baseCommit": BASE_COMMIT, "baseManifestSHA256": base.MANIFEST_SHA,
        "resultManifestSHA256": manifest_sha,
        "changes": delta["changedFiles"], "sourceFiles": len(files),
        "sourceBytes": expected["sourceBytes"],
        "overlaySHA256": base.digest(archive_path),
        "qualificationSHA256": sha(qualification_raw),
        "nativeQualificationCohorts": qualification["cohorts"],
        "baselineQualification": qualification["baselineQualification"],
        "requiredPublicConsumer": qualification["requiredPublicConsumer"],
        "qualificationReceiptSchema": qualification["schema"],
        "appleRuntimeAcceptance": "NOT_RUN",
        "newNativeRuntimeBuilt": False, "productAcceptance": "PENDING"
    }
    profile_raw = raw_json(profile)
    profile_path.write_bytes(profile_raw)
    (evidence / "qualified-native-source-v2.original.json").write_bytes(qualification_raw)
    receipt = {
        "sourceCommit": SOURCE_COMMIT, "sourceTree": tree, "sourceManifestSHA256": manifest_sha,
        "profileSHA256": sha(profile_raw), "sourceFiles": len(files),
        "sourceBytes": expected["sourceBytes"], "changedFiles": sorted(changed_bodies),
        "archivePath": str(archive_path), "archiveBytes": archive_path.stat().st_size,
        "archiveSHA256": profile["overlaySHA256"],
        "exactQualifiedCodeHashes": True, "originalBodyModeInventoryRetained": True,
        "noSourceBodiesReadFromUncommittedWorkingTree": True
    }
    (evidence / "source-binding-native-freeze.json").write_bytes(raw_json(receipt))
    print(json.dumps(receipt, indent=2))

if __name__ == "__main__":
    main()
