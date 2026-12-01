#!/usr/bin/env python3
"""Compose two verified native source deltas into a fresh owned directory."""
from __future__ import annotations
import argparse
import hashlib
import json
from pathlib import Path
import shutil
import stat
import tarfile

MANIFEST_SHA = "d17898cb6e5c5e88b82d96982a806c9958f643898221d34f5bb13204e25bb852"
BASE_MANIFEST_SHA = "e30582913f15cecee4732b9cc41ad23662c8d38832b97389ea991ad17d01fb07"
INTERMEDIATE_MANIFEST_SHA = "ece2c7c6ceb309733d8338133b45fec50ea2871bfaea7adcb18e80315e5e6cf1"
DELTA_SHA = "97a7daaf4a4943106dcf0c293769c1391e25c7bdc559a5cc41b398b241f26836"
OVERLAY_SHA = "a9f55e3e148e0a30694f4fe366e76765716310683ad1399c49a33c122803fc67"

def require(ok, reason):
    if not ok:
        raise ValueError(reason)

def digest(path):
    result = hashlib.sha256()
    with Path(path).open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            result.update(chunk)
    return result.hexdigest()

def write_json(path, value):
    with Path(path).open("x") as stream:
        json.dump(value, stream, sort_keys=True, indent=2)
        stream.write("\n")

def safe_name(name):
    return (isinstance(name, str) and not name.startswith("/") and "\\" not in name
            and all(part not in ("", ".", "..") for part in name.split("/")))

def regular(root, name):
    require(safe_name(name), "unsafe_source_name")
    path = root / name
    require(path.resolve() == path and path.is_relative_to(root), "source_symlink:" + name)
    require(stat.S_ISREG(path.lstat().st_mode), "non_regular_source:" + name)
    return path

def valid_manifest(manifest, count):
    require(manifest["profile"] == "verified-unified-managed-v1"
            and manifest["sourceFiles"] == len(manifest["files"]) == count,
            "exact_managed_source_profile_required")
    require(manifest["sourceBytes"] == sum(row["bytes"] for row in manifest["files"].values()),
            "manifest_total_bytes_changed")
    for name, row in manifest["files"].items():
        require(safe_name(name) and row["mode"] in ("0600", "0644", "0664", "0700", "0755")
                and isinstance(row["bytes"], int) and row["bytes"] >= 0, "invalid_source_entry")

def load_manifest():
    path = Path(__file__).with_name("source-manifest.json")
    require(digest(path) == MANIFEST_SHA, "controller_source_manifest_changed")
    manifest = json.loads(path.read_bytes())
    valid_manifest(manifest, 5158)
    return manifest

def verify_source(root, manifest, extras=None, expected_sha=MANIFEST_SHA):
    extras = extras or {}
    expected = {**manifest["files"], **extras}
    actual = set()
    for path in root.rglob("*"):
        require(not path.is_symlink(), "source_tree_symlink")
        if path.is_file():
            actual.add(str(path.relative_to(root)))
    require(actual == set(expected) | {"source-manifest.json"}, "source_inventory_changed")
    require(digest(root / "source-manifest.json") == expected_sha, "source_manifest_changed")
    for name, row in expected.items():
        path = regular(root, name)
        require(path.stat().st_size == row["bytes"] and digest(path) == row["sha256"],
                "source_body_changed:" + name)
        if "mode" in row:
            require(stat.S_IMODE(path.stat().st_mode) == int(row["mode"], 8),
                    "source_mode_changed:" + name)
        require(path.stat().st_nlink == 1, "source_hardlink:" + name)
    return {"sourceFiles": len(manifest["files"]), "sourceBytes": manifest["sourceBytes"],
            "nativeDependencyFiles": len(extras), "allBodiesSizesModesVerified": True,
            "noSymlinksOrHardlinks": True}

def checked_delta(archive, original, base_sha, result_sha, result_count):
    members = archive.getmembers()
    # Named inventory is checked before extracting any file to disk.
    require(all(m.isfile() and safe_name(m.name) for m in members)
            and len({m.name for m in members}) == len(members), "delta_regular_inventory_required")
    require("source-manifest.json" in {m.name for m in members}
            and "delta-manifest.json" in {m.name for m in members}, "delta_metadata_missing")
    raw = archive.extractfile("source-manifest.json").read()
    require(hashlib.sha256(raw).hexdigest() == result_sha, "delta_result_manifest_changed")
    result = json.loads(raw)
    valid_manifest(result, result_count)
    require(set(original["files"]).issubset(result["files"]), "delta_removes_retained_source")
    changed = {name for name, row in result["files"].items()
               if name not in original["files"] or any(
                   original["files"][name][key] != row[key] for key in ("bytes", "sha256"))}
    expected = {"source-manifest.json", "delta-manifest.json"} | {"files/" + n for n in changed}
    require(len(members) == len(expected) and {m.name for m in members} == expected,
            "delta_inventory_changed")
    delta = json.loads(archive.extractfile("delta-manifest.json").read())
    require(delta["schema"] == "pinkha-unified-managed-source-delta-v1"
            and delta["baseManifestSHA256"] == base_sha
            and delta["resultManifestSHA256"] == result_sha
            and delta["baseFiles"] == len(original["files"])
            and delta["resultFiles"] == result_count
            and delta["removedFiles"] == []
            and set(delta["changedFiles"]) == changed
            and all(delta["changedFiles"][n] == result["files"][n] for n in changed),
            "delta_contract_changed")
    for name in changed:
        require(archive.getmember("files/" + name).size == result["files"][name]["bytes"],
                "delta_member_size_changed:" + name)
    return result, changed, raw

def verify_bodies(manifest, incoming, label):
    for name, row in manifest["files"].items():
        size, checksum = 0, hashlib.sha256()
        with incoming(name) as stream:
            for block in iter(lambda: stream.read(1024 * 1024), b""):
                size += len(block)
                checksum.update(block)
        require(size == row["bytes"] and checksum.hexdigest() == row["sha256"],
                label + "_body_changed:" + name)

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--base", required=True, type=Path)
    parser.add_argument("--delta", required=True, type=Path)
    parser.add_argument("--overlay", required=True, type=Path)
    parser.add_argument("--destination", required=True, type=Path)
    args = parser.parse_args()
    base, destination = args.base, args.destination
    require(base.is_absolute() and base.resolve() == base and base.is_dir(), "canonical_base_required")
    require(destination.is_absolute() and destination.resolve() == destination
            and not destination.exists() and not destination.is_relative_to(base)
            and not base.is_relative_to(destination), "fresh_separate_destination_required")
    require(digest(base / "source-manifest.json") == BASE_MANIFEST_SHA, "retained_base_manifest_changed")
    require(digest(args.delta) == DELTA_SHA, "source_delta_archive_changed")
    require(digest(args.overlay) == OVERLAY_SHA, "logical_overlay_archive_changed")
    manifest = load_manifest()
    original = json.loads((base / "source-manifest.json").read_bytes())
    require(len(original["files"]) == 4930, "retained_base_inventory_changed")
    # Verify every retained named body. Never alter the retained tree or copy its
    # unlisted native libraries, products, caches or metadata.
    verify_bodies(original, lambda name: regular(base, name).open("rb"), "retained_base")
    with tarfile.open(args.delta, "r:gz") as first, tarfile.open(args.overlay, "r:gz") as second:
        intermediate, changed_first, _ = checked_delta(
            first, original, BASE_MANIFEST_SHA, INTERMEDIATE_MANIFEST_SHA, 5146)
        def first_body(name):
            return (first.extractfile("files/" + name) if name in changed_first
                    else regular(base, name).open("rb"))
        # Validate the COMPLETE accepted intermediate closure before overlay,
        # including any body the new delta subsequently replaces.
        verify_bodies(intermediate, first_body, "intermediate")
        final, changed_second, raw = checked_delta(
            second, intermediate, INTERMEDIATE_MANIFEST_SHA, MANIFEST_SHA, 5158)
        require(final == manifest, "overlay_and_controller_manifest_differ")
        def final_body(name):
            return (second.extractfile("files/" + name) if name in changed_second
                    else first_body(name))
        verify_bodies(final, final_body, "final")
        destination.mkdir(mode=0o700, parents=True)
        for name, row in manifest["files"].items():
            target = destination / name
            target.parent.mkdir(mode=0o700, parents=True, exist_ok=True)
            with final_body(name) as incoming, target.open("xb") as outgoing:
                shutil.copyfileobj(incoming, outgoing)
            target.chmod(int(row["mode"], 8))
        with (destination / "source-manifest.json").open("xb") as stream:
            stream.write(raw)
        (destination / "source-manifest.json").chmod(0o600)
    check = verify_source(destination, manifest)
    receipt = {**check, "status": "EXACT_MANAGED_UNIFIED_SOURCE_MATERIALIZED",
               "sourceManifestSHA256": MANIFEST_SHA, "baseManifestSHA256": BASE_MANIFEST_SHA,
               "intermediateManifestSHA256": INTERMEDIATE_MANIFEST_SHA,
               "intermediateSourceBodiesVerified": 5146, "sourceDeltaSHA256": DELTA_SHA,
               "logicalOverlaySHA256": OVERLAY_SHA, "sourceDeltaFiles": len(changed_first),
               "logicalOverlayFiles": len(changed_second), "base": str(base),
               "destination": str(destination), "baseModified": False,
               "nativeCompilation": "NOT_RUN", "productAcceptance": "NOT_RUN"}
    write_json(destination.parent / "managed-materialization.json", receipt)
    print(json.dumps(receipt, sort_keys=True))

if __name__ == "__main__":
    main()
