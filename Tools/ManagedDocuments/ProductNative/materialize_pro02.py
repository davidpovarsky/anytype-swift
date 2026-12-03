#!/usr/bin/env python3
"""Materialize only the reviewed PRO-02 delta on the verified fe2 native source."""
import argparse
import hashlib
import json
from pathlib import Path
import shutil
import tarfile
import materialize_assets as retained
import materialize_source as logical
from materialize_source import digest, require, write_json

PROFILE_SHA = "462845419473b5e18e79ea0292d8915923dc85b1bea9e462e41489ae08a0504f"
profile_path = Path(__file__).with_name("pro02-profile.json")
require(digest(profile_path) == PROFILE_SHA, "pro02_source_profile_changed")
profile = json.loads(profile_path.read_bytes())
require(profile["schema"] == "pinkha-unified-documents-native-source-profile-v1", "pro02_source_schema_changed")
MANIFEST_SHA = profile["resultManifestSHA256"]

def load_manifest():
    manifest = retained.load_manifest()
    require(retained.MANIFEST_SHA == profile["baseManifestSHA256"]
            and manifest["sourceAuthority"]["aggregateGitCommit"] == profile["baseCommit"],
            "pro02_retained_base_changed")
    manifest["files"].update(profile["changes"])
    manifest["sourceAuthority"].update(
        aggregateGitCommit=profile["aggregateGitCommit"], aggregateGitTree=profile["aggregateGitTree"],
        unifiedDocumentsBaseCommit=profile["baseCommit"],
        unifiedDocumentsBaseManifestSHA256=retained.MANIFEST_SHA,
        unifiedDocumentsQualificationSHA256=profile["qualificationSHA256"])
    manifest["sourcePins"] = {name: profile["aggregateGitCommit"] for name in manifest["sourcePins"]}
    manifest["sourceFiles"], manifest["sourceBytes"] = profile["sourceFiles"], profile["sourceBytes"]
    logical.valid_manifest(manifest, profile["sourceFiles"])
    raw = (json.dumps(manifest, sort_keys=True, indent=2) + "\n").encode()
    require(hashlib.sha256(raw).hexdigest() == MANIFEST_SHA, "pro02_manifest_derivation_changed")
    return manifest

def verify_source(root, manifest, extras=None):
    return logical.verify_source(root, manifest, extras, expected_sha=MANIFEST_SHA)

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--retained-source", required=True, type=Path)
    parser.add_argument("--overlay", required=True, type=Path)
    parser.add_argument("--destination", required=True, type=Path)
    args = parser.parse_args()
    source, destination = args.retained_source, args.destination
    require(source.resolve() == source and destination.resolve() == destination and source.is_dir()
            and not destination.exists() and not destination.is_relative_to(source)
            and not source.is_relative_to(destination), "fresh_sibling_source_required")
    require(digest(source / "source-manifest.json") == retained.MANIFEST_SHA,
            "retained_full_source_manifest_changed")
    require(digest(args.overlay) == profile["overlaySHA256"], "pro02_overlay_changed")
    original = retained.load_manifest()
    logical.verify_bodies(original, lambda name: logical.regular(source, name).open("rb"), "retained_base")
    expected = load_manifest()
    with tarfile.open(args.overlay, "r:gz") as archive:
        actual, changes, raw = logical.checked_delta(archive, original, retained.MANIFEST_SHA,
                                                    MANIFEST_SHA, profile["sourceFiles"])
        require(actual == expected and changes == set(profile["changes"]), "pro02_delta_contract_changed")
        destination.mkdir(mode=0o700, parents=True)
        for name, info in expected["files"].items():
            target = destination / name
            target.parent.mkdir(mode=0o700, parents=True, exist_ok=True)
            body = archive.extractfile("files/" + name) if name in changes else logical.regular(source, name).open("rb")
            with body, target.open("xb") as output:
                shutil.copyfileobj(body, output)
            target.chmod(int(info["mode"], 8))
        (destination / "source-manifest.json").write_bytes(raw)
        (destination / "source-manifest.json").chmod(0o600)
    proof = verify_source(destination, expected)
    write_json(destination.parent / "pro02-materialization.json", {
        **proof, "sourceCommit": profile["aggregateGitCommit"], "sourceManifestSHA256": MANIFEST_SHA,
        "baseCommit": profile["baseCommit"], "baseManifestSHA256": retained.MANIFEST_SHA,
        "overlaySHA256": profile["overlaySHA256"], "oldArtifactReusedAsNew": False})
    print(json.dumps(proof, sort_keys=True))

if __name__ == "__main__":
    main()
