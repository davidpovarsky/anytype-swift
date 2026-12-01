#!/usr/bin/env python3
"""Freeze the reviewed PRO-02 native Git tree against the exact retained source."""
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
import materialize_assets as base
from materialize_source import require, safe_name, valid_manifest

SOURCE_COMMIT = "d5279d963e2ae43d554956981fd7e484e19bdfe4"
BASE_COMMIT = "fe2c7b8f8260df70af170dd1842938dda761e444"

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
    profile_path = controller / "pro02-profile.json"
    require(not profile_path.exists(), "preserve_existing_source_freeze")
    def git(*argv):
        return subprocess.check_output(["git", "-C", str(source), *argv])
    require(git("rev-parse", "HEAD").decode().strip() == SOURCE_COMMIT, "native_pin_changed")
    require(not git("status", "--porcelain", "--untracked-files=no"), "native_tracked_source_dirty")
    tree = git("rev-parse", SOURCE_COMMIT + "^{tree}").decode().strip()
    qualification_raw = args.qualification.read_bytes()
    qualification = json.loads(qualification_raw)
    require(qualification["sourceCommit"] == SOURCE_COMMIT
            and qualification["baseline"] == BASE_COMMIT
            and qualification["focusedNewTests"]["status"] == "PASSED"
            and qualification["focusedNewTests"]["count"] == 3,
            "qualified_source_receipt_changed")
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
    require(set(changed_bodies) == set(qualification["qualifiedCodeFiles"]),
            "changed_native_input_outside_qualified_receipt")
    for name, digest in qualification["qualifiedCodeFiles"].items():
        require(files[name]["sha256"] == digest, "qualified_native_body_changed:" + name)
    expected["files"] = files
    expected["sourceFiles"] = len(files)
    expected["sourceBytes"] = sum(row["bytes"] for row in files.values())
    expected["sourceAuthority"].update(
        aggregateGitCommit=SOURCE_COMMIT, aggregateGitTree=tree,
        unifiedDocumentsBaseCommit=BASE_COMMIT,
        unifiedDocumentsBaseManifestSHA256=base.MANIFEST_SHA,
        unifiedDocumentsQualificationSHA256=sha(qualification_raw))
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
        "schema": "pinkha-unified-documents-native-source-profile-v1",
        "aggregateGitCommit": SOURCE_COMMIT, "aggregateGitTree": tree,
        "baseCommit": BASE_COMMIT, "baseManifestSHA256": base.MANIFEST_SHA,
        "resultManifestSHA256": manifest_sha,
        "changes": delta["changedFiles"], "sourceFiles": len(files),
        "sourceBytes": expected["sourceBytes"],
        "overlaySHA256": base.digest(archive_path),
        "qualificationSHA256": sha(qualification_raw),
        "nativeTests": qualification["focusedNewTests"],
        "legacyCASRegression": qualification["legacyCASRegression"],
        "newNativeRuntimeBuilt": False, "productAcceptance": "PENDING"
    }
    profile_raw = raw_json(profile)
    profile_path.write_bytes(profile_raw)
    (evidence / "qualified-native-source.original.json").write_bytes(qualification_raw)
    receipt = {
        "sourceCommit": SOURCE_COMMIT, "sourceTree": tree, "sourceManifestSHA256": manifest_sha,
        "profileSHA256": sha(profile_raw), "sourceFiles": len(files),
        "sourceBytes": expected["sourceBytes"], "changedFiles": sorted(changed_bodies),
        "archivePath": str(archive_path), "archiveBytes": archive_path.stat().st_size,
        "archiveSHA256": profile["overlaySHA256"],
        "exactQualifiedCodeHashes": True, "originalBodyModeInventoryRetained": True,
        "noSourceBodiesReadFromUncommittedWorkingTree": True
    }
    (evidence / "native-source-freeze.json").write_bytes(raw_json(receipt))
    print(json.dumps(receipt, indent=2))

if __name__ == "__main__":
    main()
