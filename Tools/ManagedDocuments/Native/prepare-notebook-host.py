#!/usr/bin/env python3
"""Materialize exact, receipt-pinned Notebook source for the isolated Apple host test."""
import argparse
import base64
import hashlib
import json
from pathlib import Path

EXPECTED = {
    "ManagedNotebookDocumentClient.swift": "a9550de37427b374e90159af8224ff593a946445cc624dda7fee444a51afba94",
    "ManagedNotebookDocumentController.swift": "212401094eeb59655ff4dd2f97bf89fe74c57ddcdc1ac7f0ae6eeb46214a6223",
}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--pinkha-root", type=Path,
                        default=Path(__file__).resolve().parents[3])
    args = parser.parse_args()
    packet = json.loads(Path(__file__).with_name("notebook-source-packet.json").read_text())
    if packet.get("schema") != "notebook-managed-host-exact-source-v1":
        raise SystemExit("Unsupported acceptance source packet")
    files = packet["files"]
    if len(files) != len(EXPECTED) or {f["name"] for f in files} != set(EXPECTED):
        raise SystemExit("Acceptance source set changed")
    validated = []
    for row in files:
        data = base64.b64decode(row["base64"], validate=True)
        digest = hashlib.sha256(data).hexdigest()
        if digest != EXPECTED[row["name"]] or digest != row["sha256"] or len(data) != row["bytes"]:
            raise SystemExit("Acceptance source digest mismatch: " + row["name"])
        validated.append((row["name"], data))
    target = args.pinkha_root.resolve() / "Modules/PinkhaAnyRuntime/Acceptance/NotebookManagedClient"
    if target.is_symlink():
        raise SystemExit("Refuse symlink acceptance source directory")
    target.mkdir(parents=True, exist_ok=True)
    allowed = set(EXPECTED)
    if any(p.name not in allowed or not p.is_file() or p.is_symlink() for p in target.iterdir()):
        raise SystemExit("Unknown acceptance source directory contents")
    for name, data in validated:
        output = target / name
        if output.exists():
            if output.read_bytes() != data:
                raise SystemExit("Refuse overwriting a different acceptance source: " + name)
        else:
            output.write_bytes(data)
    print(json.dumps({"schema": packet["schema"], "files": EXPECTED,
                      "destination": str(target), "validated": True}, sort_keys=True))


if __name__ == "__main__":
    main()
