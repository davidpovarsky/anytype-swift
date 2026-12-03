#!/usr/bin/env python3
"""Materialize exact rich source over the retained original 884 complete closure."""
import argparse
import hashlib
import json
from pathlib import Path
import shutil
import tarfile
import materialize_managed_complete as retained
import materialize_source as logical
from materialize_source import digest, require, write_json

PROFILE_SHA = "ef29d0c74faec4d3b95cdf4bbc207461a593627a5e84943d53898447a87839c6"
profile_path = Path(__file__).with_name("managed-complete-rich-profile.json")
require(digest(profile_path) == PROFILE_SHA, "managed_complete_profile_changed")
profile = json.loads(profile_path.read_bytes())
require(profile["schema"] == "pinkha-managed-complete-rich-native-source-profile-v1"
        and profile["aggregateGitCommit"] == "7fa218901fd30d56931903bb315c35dce34517b5"
        and profile["selector"] == "verified-unified-managed-complete-rich-v1"
        and profile["vendor"] == "Dependencies/ManagedCompleteMiddleware/Lib.xcframework"
        and profile["buildRootPrefix"] == "notebook-managed-complete-rich-v1-"
        and profile["heartVersionPrefix"] == "pinkha-unified-managed-complete-rich-v1-"
        and profile["anyVersionPrefix"] == "v0.6.0-pinkha.unified.managed.complete.rich.1-"
        and profile["futureBinarySHA256"] is None
        and profile["managedReadPolicy"] == "pinkha-managed-read-acl-v1"
        and profile["sourceCandidateOnly"] is True
        and profile["runtimeQualified"] is False and profile["keyboardActivated"] is False,
        "managed_complete_schema_or_scope_changed")
MANIFEST_SHA = profile["resultManifestSHA256"]


def load_manifest():
    manifest = retained.load_manifest()
    require(retained.MANIFEST_SHA == profile["baseManifestSHA256"]
            and manifest["sourceAuthority"]["aggregateGitCommit"] == profile["baseCommit"],
            "managed_complete_retained_base_changed")
    manifest["files"].update(profile["changes"])
    manifest["sourceAuthority"].update(
        aggregateGitCommit=profile["aggregateGitCommit"],
        aggregateGitTree=profile["aggregateGitTree"],
        managedCompleteRichBaseCommit=profile["baseCommit"],
        managedCompleteRichBaseManifestSHA256=retained.MANIFEST_SHA,
        managedCompleteRichQualificationSHA256=profile["qualificationSHA256"],
        managedCompleteRichSDKSubtree=profile["sdkSubtree"])
    manifest["sourcePins"] = {name: profile["aggregateGitCommit"] for name in manifest["sourcePins"]}
    manifest["sourceFiles"], manifest["sourceBytes"] = profile["sourceFiles"], profile["sourceBytes"]
    manifest["runtimeBuildDate"] = profile["runtimeBuildDate"]
    logical.valid_manifest(manifest, profile["sourceFiles"])
    raw = (json.dumps(manifest, sort_keys=True, indent=2) + "\n").encode()
    require(hashlib.sha256(raw).hexdigest() == MANIFEST_SHA, "managed_complete_manifest_derivation_changed")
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
            "retained_source884_full_source_manifest_changed")
    require(digest(args.overlay) == profile["overlaySHA256"], "managed_complete_overlay_changed")
    original = retained.load_manifest()
    logical.verify_bodies(original, lambda name: logical.regular(source, name).open("rb"),
                          "retained_source884_base")
    expected = load_manifest()
    with tarfile.open(args.overlay, "r:gz") as archive:
        actual, changes, raw = logical.checked_delta(
            archive, original, retained.MANIFEST_SHA, MANIFEST_SHA, profile["sourceFiles"])
        require(actual == expected and changes == set(profile["changes"]), "managed_complete_delta_contract_changed")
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
    write_json(destination.parent / "managed-complete-rich-materialization.json", {
        **proof, "sourceCommit": profile["aggregateGitCommit"], "sourceManifestSHA256": MANIFEST_SHA,
        "baseCommit": profile["baseCommit"], "baseManifestSHA256": retained.MANIFEST_SHA,
        "overlaySHA256": profile["overlaySHA256"], "oldArtifactReusedAsNew": False,
        "appleRuntimeAcceptance": "NOT_RUN", "liveNetworkAcceptance": "NOT_RUN"})
    print(json.dumps(proof, sort_keys=True))


if __name__ == "__main__":
    main()
