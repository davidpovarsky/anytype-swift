#!/usr/bin/env python3
"""Exact-source consumer import repair; retain the real Hanlin schema validator."""
import argparse
from datetime import datetime, timezone
import hashlib
import json
import os
from pathlib import Path
import shutil

REVISION = "9e35545895e5da16fc7f8e961ee6d42cc75e2140"
SOURCE = "AI_HLY/Downstream/Scripting/HanlinScriptCanonicalAdapter.swift"
ORIGINAL = "a32cbddfd97b65f61cf9b741058b71bb4d8ece313aba15f5e74a558e5caf3483"
BEFORE = b"import Foundation\nimport HanlinPlatformContracts\n"
AFTER = b"import Foundation\nimport HanlinAgentCore\nimport HanlinPlatformContracts\n"
VALIDATOR = "Packages/HanlinAgentSDK/Sources/HanlinAgentCore/HanlinHostSchemaValidation.swift"
VALIDATOR_SHA256 = "622c7380bb066002a48bb46e6c76a6f919c41060392d891ac17c34f411b1a040"

def digest(data):
    return hashlib.sha256(data).hexdigest()

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--sdk-root", required=True, type=Path)
    parser.add_argument("--evidence", required=True, type=Path)
    args = parser.parse_args()
    root = args.sdk_root.resolve(strict=True)
    target = root / SOURCE
    if digest((root / VALIDATOR).read_bytes()) != VALIDATOR_SHA256:
        raise SystemExit("Validator differs from pinned original; no file changed.")
    evidence = args.evidence.resolve()
    evidence.mkdir(parents=True, exist_ok=True)
    backup = evidence / "HanlinScriptCanonicalAdapter.original.swift"
    current = target.read_bytes()
    if digest(current) == ORIGINAL:
        if current.count(BEFORE) != 1:
            raise SystemExit("Unexpected import count; no file changed.")
        original = current
        corrected = original.replace(BEFORE, AFTER, 1)
        if backup.exists() and backup.read_bytes() != original:
            raise SystemExit("Original backup differs; no file changed.")
        if not backup.exists():
            backup.write_bytes(original)
        staged = target.with_name(target.name + ".pro02-schema-import-overlay.tmp")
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
        "change": "Import the existing HanlinAgentCore target into HanlinScriptCanonicalAdapter",
        "reason": "AI_Hanlin already depends on HanlinAgentCore; the original validator is public in that module.",
        "validatorSource": VALIDATOR, "validatorSHA256": VALIDATOR_SHA256,
        "sourceStatus": "Patched consumer source; not unchanged supplier-source acceptance.",
        "canonicalIntegration": "Required in Hanlin producer before clean distribution claim."
    }
    (evidence / "hanlin-script-schema-import-overlay.json").write_text(json.dumps(receipt, indent=2) + "\n")
    print(json.dumps(receipt, indent=2))

if __name__ == "__main__":
    main()
