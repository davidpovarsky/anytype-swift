#!/usr/bin/env python3
"""Materialize the exact managed combined source into a fresh owned directory."""
from __future__ import annotations
import argparse
import hashlib
import json
import os
from pathlib import Path
import shutil
import stat
import tarfile

MANIFEST_SHA = "ece2c7c6ceb309733d8338133b45fec50ea2871bfaea7adcb18e80315e5e6cf1"
BASE_MANIFEST_SHA = "e30582913f15cecee4732b9cc41ad23662c8d38832b97389ea991ad17d01fb07"
DELTA_SHA = "97a7daaf4a4943106dcf0c293769c1391e25c7bdc559a5cc41b398b241f26836"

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

def load_manifest():
    path = Path(__file__).with_name("source-manifest.json")
    require(digest(path) == MANIFEST_SHA, "controller_source_manifest_changed")
    manifest = json.loads(path.read_bytes())
    require(manifest["profile"] == "verified-unified-managed-v1"
            and manifest["sourceFiles"] == len(manifest["files"]) == 5146,
            "exact_managed_source_profile_required")
    for name, row in manifest["files"].items():
        require(safe_name(name) and row["mode"] in ("0600", "0644", "0664", "0700", "0755")
                and isinstance(row["bytes"], int) and row["bytes"] >= 0, "invalid_source_entry")
    return manifest

def verify_source(root, manifest, extras=None):
    extras = extras or {}
    expected = {**manifest["files"], **extras}
    actual = set()
    for path in root.rglob("*"):
        require(not path.is_symlink(), "source_tree_symlink")
        if path.is_file():
            actual.add(str(path.relative_to(root)))
    require(actual == set(expected) | {"source-manifest.json"}, "source_inventory_changed")
    require(digest(root / "source-manifest.json") == MANIFEST_SHA, "source_manifest_changed")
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

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--base", required=True, type=Path)
    parser.add_argument("--delta", required=True, type=Path)
    parser.add_argument("--destination", required=True, type=Path)
    args = parser.parse_args()
    base, destination = args.base, args.destination
    require(base.is_absolute() and base.resolve() == base and base.is_dir(), "canonical_base_required")
    require(destination.is_absolute() and destination.resolve() == destination
            and not destination.exists() and not destination.is_relative_to(base)
            and not base.is_relative_to(destination), "fresh_separate_destination_required")
    require(digest(base / "source-manifest.json") == BASE_MANIFEST_SHA, "retained_base_manifest_changed")
    require(digest(args.delta) == DELTA_SHA, "source_delta_archive_changed")
    manifest = load_manifest()
    original = json.loads((base / "source-manifest.json").read_bytes())
    require(len(original["files"]) == 4930, "retained_base_inventory_changed")
    # Verify all named retained bodies, but never modify the retained tree or copy
    # its unlisted native libraries, build products, caches, or metadata.
    for name, row in original["files"].items():
        path = regular(base, name)
        require(path.stat().st_size == row["bytes"] and digest(path) == row["sha256"],
                "retained_base_body_changed:" + name)
    changed = {name for name, row in manifest["files"].items()
               if name not in original["files"] or any(
                   original["files"][name][key] != row[key] for key in ("bytes", "sha256"))}
    with tarfile.open(args.delta, "r:gz") as archive:
        members = archive.getmembers()
        expected = {"source-manifest.json", "delta-manifest.json"} | {"files/" + n for n in changed}
        require(len(members) == len(expected) and {m.name for m in members} == expected
                and all(m.isfile() and safe_name(m.name) for m in members), "delta_inventory_changed")
        raw = archive.extractfile("source-manifest.json").read()
        require(hashlib.sha256(raw).hexdigest() == MANIFEST_SHA, "delta_result_manifest_changed")
        delta = json.loads(archive.extractfile("delta-manifest.json").read())
        require(delta["schema"] == "pinkha-unified-managed-source-delta-v1"
                and delta["baseManifestSHA256"] == BASE_MANIFEST_SHA
                and delta["resultManifestSHA256"] == MANIFEST_SHA
                and delta["resultFiles"] == 5146
                and delta["removedFiles"] == []
                and set(delta["changedFiles"]) == changed
                and all(delta["changedFiles"][n] == manifest["files"][n] for n in changed),
                "delta_contract_changed")
        for name in changed:
            require(archive.getmember("files/" + name).size == manifest["files"][name]["bytes"],
                    "delta_member_size_changed:" + name)
        destination.mkdir(mode=0o700, parents=True)
        for name, row in manifest["files"].items():
            target = destination / name
            target.parent.mkdir(mode=0o700, parents=True, exist_ok=True)
            incoming = archive.extractfile("files/" + name) if name in changed else (base / name).open("rb")
            with incoming, target.open("xb") as outgoing:
                shutil.copyfileobj(incoming, outgoing)
            target.chmod(int(row["mode"], 8))
        with (destination / "source-manifest.json").open("xb") as stream:
            stream.write(raw)
        (destination / "source-manifest.json").chmod(0o600)
    check = verify_source(destination, manifest)
    receipt = {**check, "status": "EXACT_MANAGED_UNIFIED_SOURCE_MATERIALIZED",
               "sourceManifestSHA256": MANIFEST_SHA, "baseManifestSHA256": BASE_MANIFEST_SHA,
               "sourceDeltaSHA256": DELTA_SHA, "copiedUnchangedFiles": 5146 - len(changed),
               "deltaFiles": len(changed), "base": str(base), "destination": str(destination),
               "baseModified": False, "nativeCompilation": "NOT_RUN", "productAcceptance": "NOT_RUN"}
    write_json(destination.parent / "managed-materialization.json", receipt)
    print(json.dumps(receipt, sort_keys=True))

if __name__ == "__main__":
    main()
