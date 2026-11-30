#!/usr/bin/env python3
"""Whole-byte, inverse and source-only checks; no SDK imports or compilers."""
from pathlib import Path
import ast
import hashlib
import json
import re

ROOT = Path(__file__).resolve().parents[1]

def identity(raw):
    return {"bytes": len(raw), "sha256": hashlib.sha256(raw).hexdigest(),
            "gitBlob": hashlib.sha1(b"blob " + str(len(raw)).encode() + b"\0" + raw).hexdigest()}

def whole(raw, expected):
    assert identity(raw) == expected

def splice(raw, operation, reverse=False):
    offset = operation["offset"]
    old = operation["after" if reverse else "before"].encode()
    new = operation["before" if reverse else "after"].encode()
    assert raw[offset:offset + len(old)] == old
    return raw[:offset] + new + raw[offset + len(old):]

inverse = json.loads((ROOT / "evidence/full-inverse-final.json").read_bytes())
rows = []
for pair in inverse["pairs"]:
    sdk = pair["repository"] == "davidpovarsky/hanlin-ai"
    after = (ROOT / ("after-sdk" if sdk else "after") / pair["path"]).read_bytes()
    whole(after, pair["after"])
    if pair["before"] is not None:
        before = (ROOT / ("before-sdk" if sdk else "before") / pair["path"]).read_bytes()
        whole(before, pair["before"])
        value = before
        for operation in pair["operations"]:
            value = splice(value, operation)
        assert value == after
        value = after
        for operation in reversed(pair["operations"]):
            value = splice(value, operation, True)
        assert value == before
    else:
        assert pair["operation"] == "ADD_EXACT_WHOLE_BODY"
        assert pair["wholeAfter"].encode() == after
    rows.append({"repository": pair["repository"], "path": pair["path"],
                 **identity(after), "wholeForwardInverse": "PASS"})

def read(side, path):
    return (ROOT / side / path).read_text()

ast_rows = []
for path in ("Tools/Hanlin/prepare_sdk.py", "Tools/Hanlin/application_source.py"):
    raw = (ROOT / "after" / path).read_bytes()
    tree = ast.parse(raw)
    ast_rows.append({"path": path, **identity(raw), "nodes": sum(1 for _ in ast.walk(tree))})

old_importer = read("before", "Tools/Hanlin/prepare_sdk.py")
new_importer = read("after", "Tools/Hanlin/prepare_sdk.py")
def python_declarations(source):
    return {node.name: ast.get_source_segment(source, node)
            for node in ast.parse(source).body if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef))}
old_defs, new_defs = python_declarations(old_importer), python_declarations(new_importer)
for name in ("git", "hashes", "verify", "materialize"):
    assert old_defs[name] == new_defs[name]
assert 'default="packages-v1"' in new_importer
assert 'if options.mode == "application-v1":' in new_importer

catalog_path = "Modules/PinkhaAnyHanlin/Sources/PinkhaHanlinUI/Resources/PinkhaHanlin.xcstrings"
old_catalog = json.loads(read("before", catalog_path))
new_catalog = json.loads(read("after", catalog_path))
for key, value in old_catalog["strings"].items():
    assert new_catalog["strings"][key] == value
added_keys = sorted(set(new_catalog["strings"]) - set(old_catalog["strings"]))
assert len(old_catalog["strings"]) == 28 and len(added_keys) == 7
for key in added_keys:
    for language in ("en", "he"):
        unit = new_catalog["strings"][key]["localizations"][language]["stringUnit"]
        assert unit["state"] == "translated" and unit["value"]

project_path = "Anytype.xcodeproj/project.pbxproj"
old_project, new_project = read("before", project_path), read("after", project_path)
for section in ("PBXBuildFile", "PBXFrameworksBuildPhase", "PBXNativeTarget",
                "PBXFileReference", "PBXSourcesBuildPhase", "PBXResourcesBuildPhase"):
    pattern = r"/\* Begin " + section + r" section \*/(.*?)/\* End " + section + r" section \*/"
    assert re.search(pattern, old_project, re.S)[0] == re.search(pattern, new_project, re.S)[0]
assert new_project.count('relativePath = Dependencies/Hanlin;') == 1
assert 'Dependencies/Hanlin/Packages/' not in new_project
for old_id in ("FA6100022F111800006805CC", "FA6100032F111800006805CC", "FAB100012F112300006805CC"):
    assert old_id not in new_project
original_products = re.findall(r"productName = ([^;]+);", old_project)
assert original_products == re.findall(r"productName = ([^;]+);", new_project)
for package in ("PinkhaAnyHanlin", "PinkhaAnyNative", "PinkhaAnyUI"):
    body = read("after", "Modules/" + package + "/Package.swift")
    assert body.count('.package(name: "HanlinSDK", path: "../../Dependencies/Hanlin")') == 1
    assert 'Dependencies/Hanlin/Packages/' not in body
    for old in ("HanlinAgentSDK", "HanlinPlatform", "HanlinPresentationSDK"):
        assert 'package: "' + old + '"' not in body
renderer_join = json.loads((ROOT / "evidence/renderer-source-join.json").read_bytes())
assert renderer_join["primaryCompare"]["aheadBy"] == 4 and renderer_join["primaryCompare"]["behindBy"] == 0
assert renderer_join["selectedOriginalH6Revision"] in read("after", "Modules/PinkhaAnyHanlin/Package.swift")

session_path = "Packages/HanlinAgentSDK/Sources/HanlinAgentCore/HanlinAgentSession.swift"
old_session, new_session = read("before-sdk", session_path), read("after-sdk", session_path)
session_pair = next(p for p in inverse["pairs"] if p["path"] == session_path)
assert len(session_pair["operations"]) == 2
assert new_session[new_session.index("    public func stream("):] == old_session[old_session.index("    public func stream("):]
assert 'guard !isRunning, producerTask == nil, toolExecutions.isEmpty' in new_session

test_rows = []
for path, count in (("Packages/HanlinAgentSDK/Tests/HanlinAgentCoreTests/AgentSessionTests.swift", 3),
                    ("AI_HLYTests/ProviderModelCatalogTests.swift", 2)):
    before = (ROOT / "before-sdk" / path).read_bytes()
    after = (ROOT / "after-sdk" / path).read_bytes()
    assert after.startswith(before)
    added = after[len(before):].decode()
    assert len(re.findall(r"@Test(?:\(|\s)", added)) == count
    selectors = re.findall(r"@Test[^\n]*\n\s*func (\w+)\(", added)
    assert len(selectors) == count
    test_rows.append({"path": path, "originalBytesPreserved": len(before),
                      "newMethods": selectors, "status": "NOT_RUN"})

contract = json.loads(read("after", "Tools/Hanlin/application-source.json"))
assert contract["ready"] is False and contract["revision"] is None and contract["runtimeAcceptance"] is False
assert len(contract["products"]) == 13 and contract["products"] == sorted(set(contract["products"]))
assert len(contract["manifestInputs"]) == 20
for path, expected in contract["requiredOriginalSource"].items():
    whole((ROOT / "after-sdk" / path).read_bytes(), expected)

result = {"schema": "pinkha-original-application-source-mechanical-proof-v1",
          "status": "PASS_SOURCE_ONLY", "sourceFiles": len(rows),
          "wholeInverse": {"existing": inverse["existingFiles"], "additions": inverse["addedFiles"],
                           "sequentialUTF8Splices": inverse["spliceCount"]},
          "rows": rows, "pythonAST": ast_rows,
          "originalImporterDeclarationsWhole": ["git", "hashes", "verify", "materialize"],
          "originalSessionStreamThroughEOFWhole": True,
          "sourceCatalog": {"originalEntriesWhole": 28, "newEnglishHebrewKeys": added_keys},
          "originalProjectBuildFilesAndTargetsWhole": True, "oldProductDeclarationsWhole": len(original_products),
          "canonicalRootIdentity": "HanlinSDK", "nestedHanlinLocalReferences": 0,
          "rendererSourceJoin": renderer_join["consumerFollower"],
          "newSwiftTestSources": test_rows,
          "originalInstallerInvoked": False, "generatorInvoked": False, "resolverInvoked": False,
          "swiftCompilerInvoked": False, "testsExecuted": 0, "runtimeAcceptance": False}
print(json.dumps(result, indent=2, sort_keys=True))
