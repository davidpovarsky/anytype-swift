#!/usr/bin/env python3
"""Index the frozen source proposal; does not invoke any candidate."""
from pathlib import Path
import hashlib
import json

ROOT = Path(__file__).resolve().parent
PREFIX = "Tools/PinkhaHostedMiniApps/"


def identity(raw):
    return {"bytes": len(raw), "sha256": hashlib.sha256(raw).hexdigest(),
            "gitBlob": hashlib.sha1(b"blob " + str(len(raw)).encode() + b"\0" + raw).hexdigest()}


def main():
    selected = json.loads((ROOT / "selected-operational-tree-elements.json").read_text())
    profiles = [json.loads(p.read_text()) for p in sorted(
        (ROOT / "after" / PREFIX / "profiles").glob("*.application-v1.ready-false.json"))]
    controls = profiles[0]["controlFiles"]
    assert len(controls) == 25 and all(p["controlFiles"] == controls for p in profiles)
    for path, row in controls.items():
        local = ROOT / "after" / path
        if local.is_file():
            actual = identity(local.read_bytes())
            assert all(actual[key] == row[key] for key in actual), path
    closure = {"schema": "pinkha-hosted-miniapps-effective-control-closure-v1",
        "baselinePreparedIndexGit": "66525b0c9e49d3df1a28b63d2b3e3ac69e757633",
        "sourceMode": "application-v1", "requiredPhysicalControls": controls,
        "requiredPhysicalControlCount": len(controls), "selectedOperationalTreeElements": selected,
        "unchangedControlsAuthority": "Exact baseline prepared packet; retain whole original paths and identities",
        "producerAndCompanionSourceWitnesses": "Separate actual-artifact custody and primary-source references, not substitutions for physical controls",
        "profilesReady": False, "productRuntimeAcceptance": False}
    (ROOT / "effective-control-closure.json").write_text(json.dumps(closure, ensure_ascii=False, indent=2) + "\n")
    excluded = {"source-index.json", "handoff.json", "publication-receipt.json"}
    rows = []
    for path in sorted(ROOT.rglob("*")):
        if not path.is_file():
            continue
        relative = path.relative_to(ROOT).as_posix()
        if relative in excluded:
            continue
        assert not path.is_symlink() and "__pycache__" not in path.parts
        raw = path.read_bytes()
        raw.decode("utf-8")
        rows.append({"path": relative, "mode": "100644", "type": "blob", **identity(raw)})
    assert len(rows) == len({r["path"] for r in rows})
    index = {"schema": "pinkha-hosted-application-receiver-source-index-v1",
        "status": "FROZEN_SOURCE_RUNTIME_INACTIVE",
        "repository": "davidpovarsky/anytype-swift",
        "suggestedEvidencePrefix": "docs/pinkha-wave3/20261130-hosted-miniapps-application-receiver",
        "baselinePreparedIndexGit": "66525b0c9e49d3df1a28b63d2b3e3ac69e757633",
        "sourceBasis": "d717abdddce3f5e05b04d305d57a1934d99eb2a4",
        "latestRootReportedSource": "402bec6cc773626bce0769fd584b5bcbcee2070b",
        "packetFiles": len(rows), "packetBytes": sum(r["bytes"] for r in rows), "rows": rows,
        "selectedOperationalFiles": 15, "preparedBaselineModifications": 9, "additions": 6,
        "finalTreePublicationClaimed": False, "runtimeAcceptance": False}
    output = ROOT / "source-index.json"
    output.write_text(json.dumps(index, ensure_ascii=False, indent=2) + "\n")
    print(json.dumps({"packetFiles": len(rows), "packetBytes": index["packetBytes"],
                      "index": identity(output.read_bytes())}))


if __name__ == "__main__":
    main()
