#!/usr/bin/env python3
"""Reconstruct exact current1742, then apply the isolated managed overlay.

The verified base is read only. The destination must not exist. Git packets are
read from the pinned Pinkha source commit; no privileged source access is used.
"""
import argparse
import base64
import hashlib
import json
import os
import subprocess
from pathlib import Path, PurePosixPath

PINKHA_BASE = "a3874d3fa8ae368761d5b4a3614dc3663490f470"
MAP_PATH = "Tools/AnyEngineValidation/any904_current1742_metadata_source_20261129/maps/combined1742.json"
MAP_SHA = "42a84362fc5cbc9dac3ce4862c0df8d2774215a5835657d854e187ba927e0d16"
PACKETS = [
    ("Tools/AnyEngineValidation/native_structural_metadata787_20261129/source-packet.json",
     "f613d75b1da9c6131392c7b6654b0f9ede2cb196c55ec776f738cfb037a9ca9d", True),
    ("Tools/AnyEngineValidation/sdk838_current1742_metadata_source_20261129/before/source-packet827.json",
     "96df5d46af15f9d9147f5a6e4d80def942ac8a841a72e127c5005a17f09d7e1d", True),
    ("Tools/AnyEngineValidation/sdk838_current1742_metadata_source_20261129/current/source-packet.json",
     "679091c49aa87758a369e5f3190346fe2a39abb8ab0ed339e11e91405f4f87f9", True),
    ("Tools/AnyEngineValidation/any904_current1742_metadata_source_20261129/current/source-packet.json",
     "06bf6643b6ed449cf3c92b71f907803a5abb8ca7d583b5d4a401ef11bb8d2d7a", False),
]


def sha(data):
    return hashlib.sha256(data).hexdigest()


def safe_relative(value):
    path = PurePosixPath(value)
    if path.is_absolute() or any(part in ("", ".", "..") for part in path.parts):
        raise RuntimeError("Unsafe source path")
    return path


def git_body(repo, path, digest):
    data = subprocess.check_output(["git", "-C", str(repo), "show", PINKHA_BASE + ":" + path])
    if sha(data) != digest:
        raise RuntimeError("Source packet hash mismatch: " + path)
    return json.loads(data)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--pinkha-root", type=Path, required=True)
    parser.add_argument("--verified-base", type=Path, required=True)
    parser.add_argument("--destination", type=Path, required=True)
    parser.add_argument("--base-only", action="store_true")
    args = parser.parse_args()
    if args.destination.exists() or args.destination.is_symlink():
        raise SystemExit("Destination must be a new isolated directory")
    manifest = git_body(args.pinkha_root, MAP_PATH, MAP_SHA)
    supplies = {}
    for name, digest, sdk in PACKETS:
        packet = git_body(args.pinkha_root, name, digest)
        for row in packet["files"]:
            if not row["path"].startswith("candidate/"):
                raise RuntimeError("Unexpected packet path")
            relative = row["path"][len("candidate/"):]
            if sdk:
                relative = ".runtime-artifacts/sdk-source/" + relative
            safe_relative(relative)
            data = base64.b64decode(row["base64"], validate=True)
            if sha(data) != row["sha256"] or len(data) != row["bytes"]:
                raise RuntimeError("Packet body digest mismatch")
            supplies[(relative, sha(data))] = data
    resolved = {}
    base_count = 0
    for relative, expected in manifest["files"].items():
        safe_relative(relative)
        data = supplies.get((relative, expected["sha256"]))
        if data is None:
            source = args.verified_base / relative
            if source.is_symlink() or not source.is_file():
                raise RuntimeError("Missing exact source: " + relative)
            if not source.resolve().is_relative_to(args.verified_base.resolve()):
                raise RuntimeError("Source escapes verified base")
            data = source.read_bytes()
            base_count += 1
        if sha(data) != expected["sha256"] or len(data) != expected["bytes"]:
            raise RuntimeError("Exact current1742 source unavailable: " + relative)
        resolved[relative] = data
    if len(resolved) != 1742 or sum(map(len, resolved.values())) != 18652385:
        raise RuntimeError("Current1742 source closure changed")
    # Validate everything before creating output. Existing sources remain untouched.
    args.destination.mkdir(parents=True, exist_ok=False)
    for relative, data in resolved.items():
        output = args.destination / relative
        output.parent.mkdir(parents=True, exist_ok=True)
        output.write_bytes(data)
        output.chmod(manifest["modes"][relative])
    if not args.base_only:
        patch = Path(__file__).with_name("current1742-managed.patch")
        receipt = json.loads(Path(__file__).with_name("current1742-source-receipt.json").read_text())
        if sha(patch.read_bytes()) != receipt["patchSHA256"]:
            raise RuntimeError("Managed overlay digest mismatch")
        subprocess.run(["git", "apply", "--check", str(patch)], cwd=args.destination, check=True)
        subprocess.run(["git", "apply", str(patch)], cwd=args.destination, check=True)
        for relative, expected in receipt["files"].items():
            output = args.destination / safe_relative(relative)
            data = output.read_bytes()
            if sha(data) != expected["sha256"] or len(data) != expected["bytes"]:
                raise RuntimeError("Final overlay mismatch: " + relative)
    print(json.dumps({"mapSHA256": MAP_SHA, "files": len(resolved),
                      "baseFiles": base_count, "packetFiles": len(resolved)-base_count,
                      "overlayApplied": not args.base_only, "destination": str(args.destination)}, sort_keys=True))


if __name__ == "__main__":
    main()
