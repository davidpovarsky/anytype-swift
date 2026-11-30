#!/usr/bin/env python3
"""Whole-byte source/inverse and inactive-data qualification; no candidate import."""
import ast
import difflib
import hashlib
import json
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
PREFIX = "Tools/PinkhaHostedMiniApps/"


def pin(raw):
    return {"bytes": len(raw), "sha256": hashlib.sha256(raw).hexdigest(),
            "gitBlob": hashlib.sha1(b"blob " + str(len(raw)).encode() + b"\0" + raw).hexdigest()}


def put(name, value):
    raw = (json.dumps(value, ensure_ascii=False, indent=2) + "\n").encode()
    (HERE / name).write_bytes(raw)
    return pin(raw)


def operations(before, after):
    a, b = before.decode().splitlines(keepends=True), after.decode().splitlines(keepends=True)
    ai, bi = [0], [0]
    for line in a:
        ai.append(ai[-1] + len(line.encode()))
    for line in b:
        bi.append(bi[-1] + len(line.encode()))
    result = []
    for tag, i, j, x, y in difflib.SequenceMatcher(a=a, b=b, autojunk=False).get_opcodes():
        if tag != "equal":
            result.append({"beforeOffset": ai[i], "afterOffset": bi[x],
                "before": "".join(a[i:j]), "after": "".join(b[x:y])})
    return result


def apply(raw, ops, reverse=False):
    prefix, offset, output = ("after", "afterOffset", "before") if reverse else ("before", "beforeOffset", "after")
    cursor, result = 0, []
    for op in ops:
        start, old, new = op[offset], op[prefix].encode(), op[output].encode()
        assert start >= cursor and raw[start:start + len(old)] == old
        result.extend((raw[cursor:start], new))
        cursor = start + len(old)
    result.append(raw[cursor:])
    return b"".join(result)


def declarations(raw, filename):
    text = raw.decode()
    lines = text.splitlines(keepends=True)
    tree = ast.parse(raw, filename=filename)
    result = {}
    for node in tree.body:
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)):
            start = min([node.lineno] + [v.lineno for v in getattr(node, "decorator_list", [])])
            result[node.name] = "".join(lines[start-1:node.end_lineno]).encode()
    return result


def pointer(text):
    return str(text).replace("~", "~0").replace("/", "~1")


def data_diff(a, b, path=""):
    if type(a) is not type(b):
        return [{"pointer": path, "before": a, "after": b}]
    if isinstance(a, dict):
        result = []
        for key in sorted(a.keys() | b.keys()):
            child = path + "/" + pointer(key)
            if key not in a:
                result.append({"pointer": child, "beforeAbsent": True, "after": b[key]})
            elif key not in b:
                result.append({"pointer": child, "before": a[key], "afterAbsent": True})
            else:
                result.extend(data_diff(a[key], b[key], child))
        return result
    if isinstance(a, list):
        if len(a) != len(b):
            return [{"pointer": path, "before": a, "after": b}]
        return [change for i, (x, y) in enumerate(zip(a, b)) for change in data_diff(x, y, path + "/" + str(i))]
    return [] if a == b else [{"pointer": path, "before": a, "after": b}]


before = HERE / "before"
after = HERE / "after"
names = sorted(p.relative_to(after).as_posix() for p in after.rglob("*") if p.is_file())
assert names == sorted(p.relative_to(before).as_posix() for p in before.rglob("*") if p.is_file())
assert len(names) == 13 and sum(n.endswith(".py") for n in names) == 4
pairs, changed, selected, json_rows = [], [], [], []
for name in names:
    a, b = (before / name).read_bytes(), (after / name).read_bytes()
    assert a != b
    ops = operations(a, b)
    assert apply(a, ops) == b and apply(b, ops, True) == a
    pairs.append({"repositoryPath": name, "modeBefore": "100644", "modeAfter": "100644",
        "before": {**pin(a), "packetPath": "before/" + name},
        "after": {**pin(b), "packetPath": "after/" + name}, "operations": ops,
        "wholeForward": "PASS", "wholeInverse": "PASS"})
    selected.append({"path": name, "mode": "100644", "type": "blob", "sha": pin(b)["gitBlob"],
                     "bytes": len(b), "sha256": pin(b)["sha256"], "before": pin(a), "change": "M"})
    if name.endswith(".py"):
        old, new = declarations(a, name), declarations(b, name)
        unchanged = [key for key in old.keys() & new.keys() if old[key] == new[key]]
        modified = [key for key in old.keys() & new.keys() if old[key] != new[key]]
        added, removed = sorted(new.keys() - old.keys()), sorted(old.keys() - new.keys())
        changed.append({"repositoryPath": name, "beforeDefinitions": len(old), "afterDefinitions": len(new),
            "wholeUnchanged": [{"name": key, **pin(old[key])} for key in sorted(unchanged)],
            "wholeChanged": [{"name": key, "before": pin(old[key]), "after": pin(new[key])} for key in sorted(modified)],
            "added": [{"name": key, **pin(new[key])} for key in added], "removed": removed})
        if name.endswith("application_product_admission.py"):
            assert set(modified) == {"compatibility_application_source", "source_compatibility"}
            assert added == ["compatibility_companion_source"] and not removed
        elif name.endswith("companion_reuse_admission.py"):
            assert set(modified) == {"repository_selection", "focused_acceptance"} and not added and not removed
        else:
            assert not modified and not added and not removed
    else:
        x, y = json.loads(a), json.loads(b)
        delta = data_diff(x, y)
        application = x.get("sourceMode") == "application-v1"
        allowed = ["/controlFiles/", "/productContract/controls/"]
        if application:
            allowed += ["/activationRequirements/", "/productContract/activationRequirements/", "/sourceProposalBasis/",
                "/productContract/sdk/applicationRevision", "/productContract/companion/",
                "/productContract/sourceCompatibilityNativePreparationFollower",
                "/productContract/sourceCompatibilityCompanionFollower", "/productContract/sourceCompatibilityAuthority/"]
        assert all(any(v["pointer"].startswith(prefix) for prefix in allowed) for v in delta)
        assert y["ready"] is y["productContract"]["ready"] is False
        for path in ("inputs", "resources", "runtime", "toolchain", "companionTransport", "originalMacProfile"):
            assert x[path] == y[path]
        for path in ("methods", "resources", "native", "swift", "runtime", "scopeExclusions", "sharedBuiltProductSelection"):
            assert x["productContract"][path] == y["productContract"][path]
        if application:
            assert y["sourceProposalBasis"]["compiledProductSourceClaimed"] is False
            assert y["productContract"]["sdk"]["applicationRevision"] == "9e35545895e5da16fc7f8e961ee6d42cc75e2140"
            for key in ("sourceCompatibilityProof", "sourceCompatibilityInstallerFollower",
                        "sourceCompatibilityNativePreparationFollower", "sourceCompatibilityCompanionFollower"):
                assert y["productContract"][key] is None
        else:
            assert x["productContract"]["companion"] == y["productContract"]["companion"]
            assert x["productContract"]["app"] == y["productContract"]["app"]
            assert x["productContract"]["sdk"] == y["productContract"]["sdk"]
        json_rows.append({"path": name, "sourceMode": "application-v1" if application else "packages-v1",
                          "operations": delta, "ready": False})

inverse_pin = put("full-source-inverse.json", {"schema": "pinkha-full-source-byte-inverse-v1",
    "repository": "davidpovarsky/anytype-swift", "beforeimageCommit": "98a978523f89b780f3f87c9b74835083fe9da215",
    "beforeimageTree": "41c4f2a28af20675329cbd65b13ce86f37ce83c6", "pairs": pairs,
    "operations": sum(len(p["operations"]) for p in pairs), "fullForwardAndReverse": "PASS"})
declarations_pin = put("changed-declarations.json", {"schema": "pinkha-whole-declaration-preservation-v1", "files": changed})
data_pin = put("json-data-inverse.json", {"schema": "pinkha-exact-inactive-profile-json-delta-v1", "files": json_rows})
selection_pin = put("selected-tree-elements.json", {"repository": "davidpovarsky/anytype-swift",
    "beforeimageCommit": "98a978523f89b780f3f87c9b74835083fe9da215", "elements": selected})

unchanged_sources = [
    ("hosted_inputs.py", ROOT / "receiver-scoped-transport-prepared1/after" / PREFIX / "hosted_inputs.py",
     "69c2ced09128b1dac2af5d34e787adcf529e71cc"),
    ("hosted_context.py", ROOT / "receiver-application-prepared1/after" / PREFIX / "hosted_context.py",
     "8ab7123ccfa98f54357dfbe012b9bc427d8ac2bc"),
    ("test_scoped_artifact_capability.py", ROOT / "receiver-scoped-transport-prepared1/after" / PREFIX /
        "tests/test_scoped_artifact_capability.py", "5d39131c6c2e660d7afec205f9f8310a9cd67e98"),
]
retained = []
for name, path, expected in unchanged_sources:
    raw = path.read_bytes()
    assert pin(raw)["gitBlob"] == expected
    assert not (after / PREFIX / name).exists()
    retained.append({"name": name, "localOriginal": str(path), **pin(raw)})

proof = {"schema": "pinkha-exact-receiver-source-followers-qualification-v1",
    "status": "PASS_SOURCE_AND_FULL_INVERSE_RUNTIME_NOT_RUN",
    "sourceBeforeimage": {"commit": "98a978523f89b780f3f87c9b74835083fe9da215",
                         "tree": "41c4f2a28af20675329cbd65b13ce86f37ce83c6"},
    "currentNonoverlapCommit": "9ef53cdef655003cdbf59888d911e64dc93c6992",
    "sourceFilesModified": 4, "inactiveProfilesModified": 9, "wholePairs": len(pairs),
    "sourceByteSplices": sum(len(p["operations"]) for p in pairs if p["repositoryPath"].endswith(".py")),
    "allByteSplices": sum(len(p["operations"]) for p in pairs),
    "wholeUnchangedDefinitions": sum(len(x["wholeUnchanged"]) for x in changed),
    "wholeChangedDefinitions": sum(len(x["wholeChanged"]) for x in changed),
    "addedDefinitions": sum(len(x["added"]) for x in changed),
    "actualASTParses": 8, "ASTScope": "Before and after of exactly four source files; no candidate module imports",
    "testsExecutedHere": 0, "runtimeExecution": False, "workflowOrRefMutation": False,
    "inactiveReadyProfiles": 0, "wholeInverse": inverse_pin, "declarations": declarations_pin,
    "jsonDataInverse": data_pin, "selectedTreeElements": selection_pin,
    "preservedActualSix": {"handoff": "ec6783dac70919b3b1d055dc945dfb82c57e5b8b",
        "sourceIndex": "0d764d9e8d3449f0ade3f066961580f1bac5a5b3",
        "qualification": "eb5ff6dd12c0ad53f894062e08ff6f64f9033847",
        "completeThreeInputsUnchanged": retained, "replayed": False,
        "newSourceBranchesClaimedTestedByEarlierSix": False},
    "preservedEarlierSourceProofs": {"completeReceiver": "3e55725207ce7db9d36d54a3f305960f97ad90c8",
        "scopedTransport": "f52929756829c5dd104a28463b4282757e47d648",
        "rootReceiverReview": "de80d0b7fe7cd4af6d5641af80ec479c0af34659",
        "rootTransportReview": "e5c968a9dddf576d89aebca9de5011342938baeb"},
    "derivationRefusal": {"path": "diagnostics/profile-derivation-first-refusal.txt",
        "cause": "New source-only derivation incorrectly required the preserved three legacy source pins to be null; corrected only that derivation assertion to require original values unchanged.",
        "candidateRuntimeOccurred": False, "originalProfilesChangedByRefusal": False}}
proof_pin = put("static-qualification.json", proof)
print(json.dumps({"qualification": proof_pin, "pairs": len(pairs), "byteSplices": proof["allByteSplices"],
    "pythonSplices": proof["sourceByteSplices"], "unchangedDefinitions": proof["wholeUnchangedDefinitions"],
    "changedDefinitions": proof["wholeChangedDefinitions"], "addedDefinitions": proof["addedDefinitions"],
    "newTestsExecuted": 0, "actualProducts": None}))
