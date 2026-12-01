#!/usr/bin/env python3
"""One exact-source Swift 6.4 consumer correction; supplier provenance stays unchanged."""
import argparse
from datetime import datetime, timezone
import hashlib
import json
import os
from pathlib import Path
import shutil

REVISION = "9e35545895e5da16fc7f8e961ee6d42cc75e2140"
SOURCE = "AI_HLY/Downstream/SDK/HanlinApplicationHostModel.swift"
ORIGINAL = "0b9688afaa8a6fc6c8647538119ab204f583412e012a6a0613d14595cfc629ef"
BEFORE = b"        init(_ row: AllModels) {"
AFTER = b"        @MainActor init(_ row: AllModels) {"

def digest(data):
    return hashlib.sha256(data).hexdigest()

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--sdk-root", required=True, type=Path)
    parser.add_argument("--evidence", required=True, type=Path)
    args = parser.parse_args()
    target = args.sdk_root.resolve(strict=True) / SOURCE
    evidence = args.evidence.resolve()
    evidence.mkdir(parents=True, exist_ok=True)
    backup = evidence / "HanlinApplicationHostModel.original.swift"
    current = target.read_bytes()
    if digest(current) == ORIGINAL:
        if current.count(BEFORE) != 1:
            raise SystemExit("Unexpected initializer count; no file changed.")
        original = current
        corrected = original.replace(BEFORE, AFTER, 1)
        if backup.exists() and backup.read_bytes() != original:
            raise SystemExit("Original backup differs; no file changed.")
        if not backup.exists():
            backup.write_bytes(original)
        staged = target.with_name(target.name + ".pro02-actor-overlay.tmp")
        if staged.exists():
            raise SystemExit("Unfinished overlay exists; inspect before retrying.")
        staged.write_bytes(corrected)
        shutil.copymode(target, staged)
        os.replace(staged, target)
        applied = True
    else:
        if not backup.exists() or digest(backup.read_bytes()) != ORIGINAL:
            raise SystemExit("Source does not match pinned original; no file changed.")
        original = backup.read_bytes()
        corrected = original.replace(BEFORE, AFTER, 1)
        if current != corrected:
            raise SystemExit("Source contains other changes; no file changed.")
        applied = False
    if target.read_bytes() != corrected:
        raise SystemExit("Overlay readback failed.")
    receipt = {
        "schema": "pinkha-hanlin-consumer-source-overlay-v1",
        "atUTC": datetime.now(timezone.utc).isoformat(),
        "supplierRevision": REVISION, "source": str(target),
        "originalSHA256": ORIGINAL, "patchedSHA256": digest(corrected),
        "originalBackup": str(backup), "appliedNow": applied,
        "change": "MainActor isolation on nested ModelState initializer",
        "reason": "Calls the existing MainActor-isolated model-capabilities initializer.",
        "sourceStatus": "Patched consumer source; not unchanged supplier-source acceptance.",
        "canonicalIntegration": "Required in Hanlin producer before clean distribution claim."
    }
    (evidence / "hanlin-host-model-actor-overlay.json").write_text(json.dumps(receipt, indent=2) + "\n")
    print(json.dumps(receipt, indent=2))

if __name__ == "__main__":
    main()
