#!/usr/bin/env python3
"""Prepare or capture original Stage1 UI inputs without building or changing App HEAD."""
from pathlib import Path
import argparse
import sys
sys.dont_write_bytecode = True
import current_ui as current


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source-root", required=True, type=Path)
    parser.add_argument("--app-source", required=True)
    parser.add_argument("--ui-source", required=True)
    parser.add_argument("--destination", required=True, type=Path)
    parser.add_argument("--receipt", required=True, type=Path)
    parser.add_argument("--capture", action="store_true")
    args = parser.parse_args()
    current.require(not args.receipt.exists() and args.receipt.is_absolute(),
                    "fresh absolute UI input receipt required")
    # This copies and loads the exact original helpers but never their historical
    # intake/main. The application checkout and every historical receipt remain as-is.
    originals = args.receipt.parent / (args.receipt.stem + "-originals")
    shared, _, _, _, generator = current.original_apis(
        args.source_root, args.app_source, originals
    )
    current.validate_ui_pairing(args.source_root, args.app_source, args.source_root, args.ui_source)
    if args.capture:
        result = current.capture_ui_copy(args.source_root, args.app_source, args.ui_source,
                                         args.destination, shared.inventory)
    else:
        result = current.prepare_ui_copy(args.source_root, args.app_source, args.ui_source,
                                         args.destination, generator, shared.inventory)
    current.write(args.receipt, result)
    print(current.json.dumps({"receipt": str(args.receipt), "sha256": current.digest(args.receipt),
                              "source": args.ui_source, "appSource": args.app_source,
                              "files": len(result["copiedFiles"]),
                              "generatedProject": result["generatedProject"]}))
    return 0


if __name__ == "__main__":
    sys.exit(main())
