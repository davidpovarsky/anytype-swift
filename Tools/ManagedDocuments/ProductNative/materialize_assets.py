#!/usr/bin/env python3
"""Verify the frozen logical tree and apply only the reviewed asset overlay."""
import argparse
import hashlib
import json
from pathlib import Path
import shutil
import tarfile
import materialize_source as logical
from materialize_source import digest, require, write_json

profile_path = Path(__file__).with_name("assets-profile.json")
PROFILE_SHA = "2eb2776026181cdb59fffe480124635c5cfa608b44f8f355883299d4a16a40c5"
require(digest(profile_path) == PROFILE_SHA, "asset_source_profile_changed")
profile = json.loads(profile_path.read_bytes())
MANIFEST_SHA = profile["resultManifestSHA256"]

def load_manifest():
    manifest = logical.load_manifest()
    require(logical.MANIFEST_SHA == profile["baseManifestSHA256"], "asset_base_manifest_changed")
    manifest["files"].update(profile["changes"])
    manifest["sourceAuthority"].update(aggregateGitCommit=profile["aggregateGitCommit"],
        aggregateGitTree=profile["aggregateGitTree"], managedAssetsBaseCommit=profile["baseCommit"],
        managedAssetsBaseManifestSHA256=logical.MANIFEST_SHA,
        managedAssetsQualificationSHA256=profile["qualificationSHA256"])
    manifest["sourcePins"] = {name: profile["aggregateGitCommit"] for name in manifest["sourcePins"]}
    manifest["sourceFiles"], manifest["sourceBytes"] = profile["sourceFiles"], profile["sourceBytes"]
    logical.valid_manifest(manifest, profile["sourceFiles"])
    raw = (json.dumps(manifest, sort_keys=True, indent=2) + "\n").encode()
    require(hashlib.sha256(raw).hexdigest() == MANIFEST_SHA, "asset_manifest_derivation_changed")
    return manifest

def verify_source(root, manifest, extras=None):
    return logical.verify_source(root, manifest, extras, expected_sha=MANIFEST_SHA)

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--logical-source", type=Path, required=True)
    parser.add_argument("--overlay", type=Path, required=True)
    parser.add_argument("--destination", type=Path, required=True)
    args = parser.parse_args()
    base, dest = args.logical_source, args.destination
    require(base.resolve() == base and dest.resolve() == dest and base.is_dir() and not dest.exists()
            and not dest.is_relative_to(base) and not base.is_relative_to(dest), "fresh_sibling_source_required")
    require(digest(base / "source-manifest.json") == logical.MANIFEST_SHA, "logical_source_manifest_changed")
    require(digest(args.overlay) == profile["overlaySHA256"], "asset_overlay_modified")
    original = logical.load_manifest()
    logical.verify_bodies(original, lambda name: logical.regular(base, name).open("rb"), "logical_base")
    expected = load_manifest()
    with tarfile.open(args.overlay, "r:gz") as archive:
        actual, changes, raw = logical.checked_delta(archive, original, logical.MANIFEST_SHA, MANIFEST_SHA,
                                                    profile["sourceFiles"])
        require(actual == expected and changes == set(profile["changes"]), "asset_overlay_contract_changed")
        dest.mkdir(mode=0o700, parents=True)
        for name, info in expected["files"].items():
            target = dest / name
            target.parent.mkdir(mode=0o700, parents=True, exist_ok=True)
            body = (archive.extractfile("files/" + name) if name in changes else logical.regular(base,name).open("rb"))
            with body, target.open("xb") as out:
                shutil.copyfileobj(body,out)
            target.chmod(int(info["mode"],8))
        (dest / "source-manifest.json").write_bytes(raw)
        (dest / "source-manifest.json").chmod(0o600)
    proof = verify_source(dest, expected)
    write_json(dest.parent / "managed-assets-materialization.json", {**proof, "sourceManifestSHA256": MANIFEST_SHA,
        "baseManifestSHA256": logical.MANIFEST_SHA, "overlaySHA256":profile["overlaySHA256"]})
    print(json.dumps(proof,sort_keys=True))

if __name__ == "__main__":
    main()
