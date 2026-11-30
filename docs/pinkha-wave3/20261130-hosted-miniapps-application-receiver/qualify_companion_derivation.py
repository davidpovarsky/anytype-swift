#!/usr/bin/env python3
"""Read source as data only; close the derived source-selector's exact inverses."""
from pathlib import Path
import ast
import difflib
import hashlib
import json

ROOT = Path(__file__).resolve().parent


def identity(body):
    raw = body.encode("utf-8")
    return {"bytes": len(raw), "sha256": hashlib.sha256(raw).hexdigest(),
            "gitBlob": hashlib.sha1(b"blob " + str(len(raw)).encode() + b"\0" + raw).hexdigest()}


def definition(body, name):
    tree = ast.parse(body)
    selected = [n for n in tree.body if isinstance(n, ast.FunctionDef) and n.name == name]
    assert len(selected) == 1
    return ast.get_source_segment(body, selected[0]) + "\n"


def main():
    record = json.loads((ROOT / "companion-selection.derivation.json").read_text())
    prior_path = ROOT / "before/Tools/PinkhaHostedMiniApps/current_mounted_admission.py"
    prior = prior_path.read_text()
    final_path = ROOT / "after/Tools/PinkhaHostedMiniApps/companion_reuse_admission.py"
    final = final_path.read_text()
    assert identity(prior)["gitBlob"] == "bf7d7aba3169c6d3e77cdbd7fa1baf2c2d314dd6"
    assert identity(final)["gitBlob"] == "4f5c3112640c32cd0cbb0406436b249a71872d9d"
    start = definition(prior, "companion_repository_selection")
    assert start == record["beforeDefinition"]
    current = start
    operations = record["sequentialOperations"]
    assert len(operations) == 11
    for row in operations:
        offset, before, after = row["offset"], row["before"], row["after"]
        assert current[offset:offset + len(before)] == before
        current = current[:offset] + after + current[offset + len(before):]
    assert current == record["afterDefinition"]
    derived = current
    for row in reversed(operations):
        offset, before, after = row["offset"], row["before"], row["after"]
        assert current[offset:offset + len(after)] == after
        current = current[:offset] + before + current[offset + len(after):]
    assert current == start
    selected = definition(final, "repository_selection")
    spans = []
    for tag, a, b, c, d in difflib.SequenceMatcher(None, derived, selected, autojunk=False).get_opcodes():
        if tag != "equal":
            spans.append({"beforeOffset": a, "afterOffset": c,
                          "before": derived[a:b], "after": selected[c:d]})
    assert len(spans) == 1 and spans[0]["before"] == ""
    addition = spans[0]
    assert 'continuation = approved["companionContinuation"]' in addition["after"]
    assert 'continuation["source"] == binding["source"]["companionPredecessor"]' in addition["after"]
    assert 'history["companionPredecessor"]' in addition["after"]
    assert derived[:addition["beforeOffset"]] + addition["after"] + derived[addition["beforeOffset"]:] == selected
    assert selected[:addition["afterOffset"]] + selected[addition["afterOffset"] + len(addition["after"]):] == derived
    result = {"schema": "pinkha-companion-selector-complete-derivation-v1",
        "status": "PASS_SOURCE_DATA_FORWARD_REVERSE_ONLY", "originalFile": identity(prior),
        "selectedFile": identity(final), "originalDefinition": identity(start),
        "firstDerivedDefinition": identity(derived), "selectedDefinition": identity(selected),
        "originalSequentialOperations": operations, "preservingSourceHistoryAddition": addition,
        "wholeForwardReverse": True, "original63bcAndAa992HistoricalAssertionsPreserved": True,
        "newCompanion4fOriginRemainsSeparate": True,
        "remainderOfNewModule": "NEW_SOURCE_NOT_CLAIMED_AS_UNCHANGED_ORIGINAL",
        "candidateImports": 0, "functionalTests": 0, "runtimeOrArtifactInvocations": 0}
    output = ROOT / "companion-selection.complete-derivation.json"
    output.write_text(json.dumps(result, ensure_ascii=False, indent=2) + "\n")
    print(json.dumps({"status": result["status"], "originalOperations": len(operations),
                      "historyAdditionOperations": len(spans), "output": identity(output.read_text())}))


if __name__ == "__main__":
    main()
