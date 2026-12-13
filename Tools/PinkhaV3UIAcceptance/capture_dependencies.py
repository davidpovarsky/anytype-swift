#!/usr/bin/env python3
"""Capture current SDK/Heart inputs using their original source contracts."""
from pathlib import Path
import argparse
import json
import sys
sys.dont_write_bytecode = True
import current_ui as current


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source-root", type=Path, required=True)
    parser.add_argument("--source-commit", required=True)
    parser.add_argument("--root", type=Path, required=True)
    parser.add_argument("--heart-receipt", type=Path, required=True)
    args = parser.parse_args()
    current.require(args.root.is_absolute() and args.root.parent.resolve() == args.root.parent
                    and not args.root.exists(), "fresh dependency observation root required")
    current.require(current.git(args.source_root, "rev-parse", "HEAD").decode().strip() == args.source_commit,
                    "capture source does not match the actual App producer")
    args.root.mkdir(mode=0o700)
    _, helpers, _, _, _ = current.original_apis(args.source_root, args.source_commit, args.root / "originals")
    sdk = helpers["hanlin_application_source"].installed_inventory(args.source_root / "Dependencies/Hanlin")
    heart = current.heart_input_inventory(args.source_root)
    current.write(args.root / "sdk-inventory.json", sdk)
    current.write(args.root / "heart-inventory.json", heart)
    current.write_bytes(args.root / "sdk-receipt.json", current.raw(
        args.source_root / "Dependencies/Hanlin/.hanlin-sdk/pinkha-application-source.json"
    ))
    current.write_bytes(args.root / "heart-receipt.json", current.raw(args.heart_receipt))
    pins = {}
    for kind in ("sdk", "heart"):
        for label in ("inventory", "receipt"):
            path = args.root / (kind + "-" + label + ".json")
            value = current.raw(path)
            pins[kind + "-" + label] = {"path": str(path), "bytes": len(value), "sha256": current.sha(value)}
    # This is a physical input observation, not a native/SDK acceptance claim.
    current.write(args.root / "capture.json", {
        "schema": "pinkha-v3-dependency-input-observation-v1", "source": args.source_commit,
        "capturedAt": current.time.time(), "pins": pins, "sdkCheckPerformed": False,
        "nativeTestsRun": 0,
    })
    print(json.dumps({"root": str(args.root), "sdkEntries": len(sdk), "heartFiles": len(heart),
                      "captureSHA256": current.digest(args.root / "capture.json"),
                      "sdkAcceptance": "NOT_CLAIMED", "nativeTestsRun": 0}))
    return 0


if __name__ == "__main__":
    sys.exit(main())
