#!/usr/bin/env python3
"""Source conservation only. Does not invoke Swift, Mac, Native or Git."""
import collections
import datetime
import hashlib
import json
import pathlib
import re

E = pathlib.Path("/mnt/development/projects/evidence/pinkha-next-255b921a/research-original-outline-focus-preclaim-r1")
S = E / "source-r1"
D = S / "docs"
BASE = "371e34edfcc7fb66072a44a0444850750700f5f2"
SIDEBAR = "Anytype/Sources/Pinkha/Authoring/Navigation/PinkhaAuthoringSidebar.swift"
CORE = "Modules/PinkhaKit/Sources/PinkhaKit/Authoring/Navigation/PinkhaDocumentOutlineFocus.swift"
CORE_TEST = "Modules/PinkhaKit/Tests/PinkhaKitTests/Authoring/PinkhaDocumentOutlineFocusTests.swift"
APP_TEST = "AnytypeTests/Pinkha/Authoring/PinkhaDocumentOutlineFocusTests.swift"
BRANCH = "codex/chatgpt-wave15-next-original-outline-focus-20261209"

def digest(b):
    return {"bytes": len(b), "sha256": hashlib.sha256(b).hexdigest(),
            "gitBlob": hashlib.sha1(b"blob " + str(len(b)).encode() + b"\0" + b).hexdigest()}

def descriptor(p, relative=None):
    return {"path": str(p), **({"repositoryPath": relative} if relative else {}), **digest(p.read_bytes())}

def save(name, obj):
    p = D / name
    b = (json.dumps(obj, ensure_ascii=False, indent=2, sort_keys=True) + "\n").encode()
    with p.open("xb") as f:
        f.write(b)
    return descriptor(p)

def masked_swift(source):
    # A lexical span locator for byte conservation, not a Swift syntax/type checker.
    chars = list(source)
    i = 0
    while i < len(source):
        if source.startswith("//", i):
            end = source.find("\n", i)
            end = len(source) if end < 0 else end
        elif source.startswith("/*", i):
            depth, end = 1, i + 2
            while end < len(source) and depth:
                if source.startswith("/*", end):
                    depth += 1; end += 2
                elif source.startswith("*/", end):
                    depth -= 1; end += 2
                else:
                    end += 1
            assert depth == 0
        elif source[i] == '"':
            triple = source.startswith('"""', i)
            end = i + (3 if triple else 1)
            while end < len(source):
                if source[end] == "\\":
                    end += 2
                elif triple and source.startswith('"""', end):
                    end += 3; break
                elif not triple and source[end] == '"':
                    end += 1; break
                else:
                    end += 1
        else:
            i += 1; continue
        for j in range(i, min(end, len(source))):
            if chars[j] != "\n": chars[j] = " "
        i = end
    return "".join(chars)

def functions(source):
    mask = masked_swift(source)
    pattern = re.compile(r"(?m)^([ \t]*(?:(?:private|public|internal|fileprivate|static|class|nonisolated|mutating)\s+)*(?:func\s+(\w+)|init\??|deinit))\s*(?:\(|\{)")
    result, occurrences = {}, collections.Counter()
    for m in pattern.finditer(mask):
        pos, parens = m.start(), 0
        while pos < len(mask):
            ch = mask[pos]
            if ch == "(": parens += 1
            elif ch == ")": parens -= 1
            elif ch == "{" and parens == 0: break
            pos += 1
        assert pos < len(mask)
        start_brace = pos
        depth, pos = 1, pos + 1
        while pos < len(mask) and depth:
            if mask[pos] == "{": depth += 1
            elif mask[pos] == "}": depth -= 1
            pos += 1
        assert depth == 0
        header = source[m.start():start_brace].strip()
        occurrences[header] += 1
        key = header + " #" + str(occurrences[header])
        result[key] = {"name": m.group(2) or ("deinit" if "deinit" in m.group(1) else "init"),
                       "body": source[m.start():pos]}
    return result

before = (E / "preimages" / SIDEBAR).read_bytes()
assert digest(before)["sha256"] == "7f24bee8db2c2108e9fdae39b386a482173b198a6cbf835f5e62b51ef041da74"
ops = json.loads((S / "sidebar-complete-source-operations-r1.json").read_bytes())
for name in ["prepublication-source-corrections-r1.json", "raw-identity-and-fixture-source-operations-r1.json",
             "explicit-tuple-source-operation-r1.json"]:
    ops += [o for o in json.loads((S / name).read_bytes()) if o["path"] == SIDEBAR]
current = before.decode()
for index, op in enumerate(ops):
    assert current.count(op["before"]) == 1, ("forward", index)
    current = current.replace(op["before"], op["after"], 1)
after = (S / "candidate" / SIDEBAR).read_bytes()
assert current.encode() == after
for index, op in reversed(list(enumerate(ops))):
    assert current.count(op["after"]) == 1, ("reverse", index)
    current = current.replace(op["after"], op["before"], 1)
assert current.encode() == before

old_functions, new_functions = functions(before.decode()), functions(after.decode())
allowed_changed = {"rebuildOutlineFilter", "invalidate", "rebuild", "restoreOutlineScroll"}
protected, changed = [], []
for key, old in old_functions.items():
    assert key in new_functions, ("original declaration missing", key)
    new = new_functions[key]
    a, b = old["body"].encode(), new["body"].encode()
    item = {"header": key, "name": old["name"], "original": digest(a), "current": digest(b)}
    if a == b:
        protected.append(item)
    else:
        assert old["name"] in allowed_changed, ("unallocated original function change", key)
        changed.append(item)
assert {x["name"] for x in changed} == allowed_changed
assert any(x["name"] == "navigate" for x in protected)
assert any(x["name"] == "init" for x in protected)

originals = []
for path, expected in [
    ("Modules/PinkhaKit/Sources/PinkhaKit/Authoring/Navigation/PinkhaDocumentOutline.swift",
     "6df1c23b812d92d05d040d2e783b4544946b7f7e6a6e1197b638d9da0ffe2d0f"),
    ("Modules/PinkhaKit/Sources/PinkhaKit/Authoring/Navigation/PinkhaDocumentOutlineFilter.swift",
     "a26e5ee0b9c9216213bba9ba10662eb85ed40fbe45de13feaae080e52eb224b2")]:
    p = E / "preimages" / path
    assert digest(p.read_bytes())["sha256"] == expected
    assert not (S / "candidate" / path).exists()
    originals.append(descriptor(p, path))
for p in sorted((E / "contracts").rglob("*.swift")):
    originals.append(descriptor(p, str(p.relative_to(E / "contracts"))))

product_files = [descriptor(S / "candidate" / p, p) for p in [SIDEBAR, CORE, CORE_TEST, APP_TEST]]
assert sorted(str(p.relative_to(S / "candidate")) for p in (S / "candidate").rglob("*.swift")) == sorted([SIDEBAR, CORE, CORE_TEST, APP_TEST])
test_rows = []
for p, expected, target in [(CORE_TEST, 13, "PinkhaKitTests"), (APP_TEST, 11, "AnytypeTests")]:
    source = (S / "candidate" / p).read_text()
    methods = re.findall(r"(?m)^\s+func (test\w+)\(", source)
    assert len(methods) == len(set(methods)) == expected
    test_rows.append({"path": p, "originalTarget": target, "methods": methods,
                      "methodCount": len(methods),
                      "assertionCalls": len(re.findall(r"\bXCTAssert\w*\(", masked_swift(source))),
                      "execution": "NOT_RUN"})
assert all(marker in after.decode() for marker in [
    "model.navigateDisplayedOutline(row.id, presentedBy: presentationID)",
    "model.rememberDisplayedOutlineScrollAnchor($0, presentedBy: presentationID)",
    ".accessibilityRotorEntry(id: row.id, in: rotorNamespace)",
    ".pinkhaSidebarKeyboardRow(id: row.id, orderedIDs: ids, focus: $keyboardFocusedID)",
    'text("סינון בתוך הפרק", "Filter within chapter")',
    'text("מיקוד בפרק", "Focus on chapter")',
    'text("כל תוכן העניינים", "Full outline")'
])
assert ".sink" not in (S / "candidate" / CORE).read_text()
assert before.decode().count("PinkhaSidebarUpdatePublisher.coalesced(document.syncPublisher)") == after.decode().count("PinkhaSidebarUpdatePublisher.coalesced(document.syncPublisher)") == 1

D.mkdir(exist_ok=True)
manifest = save("SOURCE_MANIFEST.json", {
    "schema": "pinkha-original-outline-focus-source-manifest/1", "task": "1221335966851575",
    "baseCommit": BASE, "baseTree": "084301062bd97251682b6dfa0f1abe4c8a35b09e",
    "branch": BRANCH, "files": product_files, "totalBytes": sum(x["bytes"] for x in product_files),
    "productPathCount": 4, "execution": "NOT_RUN", "sharedRootRefMutation": False
})
inverse = save("whole-original-outline-focus-inverse-r1.json", {
    "schema": "pinkha-original-outline-focus-complete-inverse/1",
    "original": {"repositoryPath": SIDEBAR, "commit": BASE, **digest(before)},
    "current": {"repositoryPath": SIDEBAR, **digest(after)},
    "completeForwardAndReverseVerified": True, "operations": ops,
    "newBodies": [x for x in product_files if x["repositoryPath"] != SIDEBAR],
    "protectedOriginalOutlineAndFilter": originals[:2]
})
inventory = save("genuine-original-core-and-app-fixture-inventory-r1.json", {
    "schema": "pinkha-original-outline-focus-genuine-fixture-inventory/1", "fixtures": test_rows,
    "totalNewMethods": 24, "coreMethods": 13, "appMethods": 11,
    "originalFixtureEdits": 0, "native": "NOT_RUN", "swift": "NOT_RUN",
    "mountedKeyboardRotorRTLDevice": "NOT_RUN", "timing": "NOT_MEASURED"
})
mechanics = save("complete-original-source-conservation-r1.json", {
    "schema": "pinkha-original-outline-focus-source-conservation/1",
    "atUTC": datetime.datetime.now(datetime.timezone.utc).isoformat(),
    "sourceOnlyActualPythonCheck": "PASS", "wholeSidebarOperations": len(ops),
    "originalFunctions": len(old_functions), "byteExactOriginalFunctions": len(protected),
    "scopedChangedOriginalFunctions": changed, "protectedCompleteOriginalFunctions": protected,
    "newFunctionHeaders": [key for key in new_functions if key not in old_functions],
    "fullOriginalContractBodies": originals, "actualProductFiles": product_files,
    "originalStreamCount": 1, "newDocumentStreams": 0, "newDocumentWrites": 0,
    "currentRoot151NotWritten": True, "native": "NOT_RUN", "swift": "NOT_RUN",
    "limit": "Lexical span conservation and exact whole-file inverse, not Swift syntax/type checking or runtime acceptance."
})
entry = save("source-review-entry-r1.json", {
    "schema": "pinkha-original-outline-focus-source-review-entry/1",
    "task": "1221335966851575", "parentTask": "1220172423938123",
    "owner": {"agent": "agent-30674a23edc04dc3b3771c6d255c64dd", "run": "chat-b7578f4c020e43849da5337f9fd906ab"},
    "base": {"commit": BASE, "tree": "084301062bd97251682b6dfa0f1abe4c8a35b09e"},
    "branch": BRANCH, "sourceFrozenForPeer": True,
    "grant": {"path": "/mnt/development/projects/evidence/pinkha-next-255b921a/root-original-outline-focus-allocation-r1/EXACT_FOUR_FILE_ORIGINAL_OUTLINE_FOCUS_SOURCE_GRANT_R1.json",
              "bytes": 6332, "sha256": "7b5f5aae1ccb7e7afd0bd6224587c67a896bad3083ce06326910595b008d353d"},
    "claim": descriptor(E / "EXACT_SOURCE_CLAIM_R1.json"),
    "manifest": manifest, "wholeInverse": inverse, "sourceConservation": mechanics,
    "fixtures": inventory, "completeCurrentBodies": product_files,
    "completeOriginalSidebar": descriptor(E / "preimages" / SIDEBAR, SIDEBAR),
    "completeOriginalContracts": originals,
    "behavior": [
        "Focus a current original heading branch; current ancestor breadcrumbs, up and return.",
        "Original title matcher restricted to the branch; explicit focused/full-document scope labels.",
        "Branch query, collapse and scroll are transient; full-outline query/preferences are retained.",
        "Exact UTF8 IDs/titles survive current native refresh. Unicode-only raw changes cannot reuse a stale presentation.",
        "Removed/demoted focus retires with a visible document-outline fallback; rename/reparent uses current original rows.",
        "Late focus/query/scroll/selection callbacks require the current presentation and original owner/open-document gate.",
        "Original navigate method, native visibility check, jump, Context and producer actions remain byte-exact.",
        "Original keyboard/rotor IDs and controls receive the current original row subset; mounted behavior remains unexecuted."
    ],
    "noEdits": ["original Outline/Filter", "original native providers/Context/editor/Coordinator", "all original fixtures",
                "Heart/SDK/Kit producers", "Root candidate/ref/ledger", "Native400/source406"],
    "reviewRequests": [
        "Core branch membership, skipped levels, raw identity, scoped matcher and stale presentation behavior.",
        "Original Sidebar model integration and genuine InfoContainer/coalesced publisher test seams.",
        "Swift source/type review for the actual four bodies; no compiled acceptance is inferred.",
        "UI scope/breadcrumb labels, full-outline restoration and pending mounted keyboard/rotor/RTL behavior."
    ],
    "execution": {"core13": "NOT_RUN", "app11": "NOT_RUN", "swift": "NOT_RUN",
                  "native": "NOT_RUN", "mounted": "NOT_RUN", "device": "NOT_RUN", "performance": "NOT_MEASURED"},
    "classification": "Public-safe own source and exact original Git body descriptors. Raw canonical heartbeat/task/server ownership packets remain private."
})
print(json.dumps({"sourceCheck": "PASS", "originalFunctions": len(old_functions), "byteExactOriginalFunctions": len(protected),
                  "changedOriginalFunctions": [x["name"] for x in changed], "wholeOperations": len(ops),
                  "files": product_files, "coreMethods": 13, "appMethods": 11, "entry": entry,
                  "swift": "NOT_RUN", "native": "NOT_RUN"}, ensure_ascii=False))
