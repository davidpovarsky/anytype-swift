import ast
import difflib
import hashlib
import json
import re
from pathlib import Path

HERE = Path(__file__).resolve().parent
data = json.loads((HERE / "proof-inputs.json").read_text())
OUT = HERE / "prepared2"
OUT.mkdir(exist_ok=False)

def identity(value):
    raw = value.encode() if isinstance(value, str) else value
    return {"bytes": len(raw), "sha256": hashlib.sha256(raw).hexdigest(),
            "gitBlob": hashlib.sha1(b"blob " + str(len(raw)).encode() + b"\0" + raw).hexdigest()}

def save(path, value):
    text = value if isinstance(value, str) else json.dumps(value, ensure_ascii=False, indent=2) + "\n"
    target = OUT / path
    target.parent.mkdir(parents=True, exist_ok=True)
    with target.open("x") as output:
        output.write(text)
    assert target.read_bytes() == text.encode()
    return identity(text)

def inverse(path, before, after):
    if before is None:
        return {"path": path, "mode": "100644", "before": None,
                "after": identity(after), "operation": "whole-addition", "inverse": "remove-exact-added-leaf"}
    a = before.splitlines(keepends=True)
    b = after.splitlines(keepends=True)
    pa, pb = [0], [0]
    for line in a: pa.append(pa[-1] + len(line.encode()))
    for line in b: pb.append(pb[-1] + len(line.encode()))
    spans = []
    for tag, i, j, k, l in difflib.SequenceMatcher(None, a, b, autojunk=False).get_opcodes():
        if tag == "equal": continue
        spans.append({"beforeOffset": pa[i], "afterOffset": pb[k],
                      "before": "".join(a[i:j]), "after": "".join(b[k:l])})
    forward = before.encode()
    for span in reversed(spans):
        old, new, start = span["before"].encode(), span["after"].encode(), span["beforeOffset"]
        assert forward[start:start+len(old)] == old
        forward = forward[:start] + new + forward[start+len(old):]
    assert forward == after.encode()
    reverse = after.encode()
    for span in reversed(spans):
        old, new, start = span["after"].encode(), span["before"].encode(), span["afterOffset"]
        assert reverse[start:start+len(old)] == old
        reverse = reverse[:start] + new + reverse[start+len(old):]
    assert reverse == before.encode()
    return {"path": path, "mode": "100644", "before": identity(before), "after": identity(after),
            "splices": spans, "forwardWholeExact": True, "reverseWholeExact": True}

rows, pairs, diff = [], [], []
for file in data["files"]:
    if file["before"] is not None:
        save("before/" + file["path"], file["before"])
    save("after/" + file["path"], file["after"])
    pair = inverse(file["path"], file["before"], file["after"])
    pairs.append(pair)
    rows.append({key: pair[key] for key in ("path", "mode", "before", "after")})
    diff.extend(difflib.unified_diff((file["before"] or "").splitlines(keepends=True),
                                   file["after"].splitlines(keepends=True),
                                   fromfile="before/" + file["path"], tofile="after/" + file["path"]))

scene_before, scene_after = data["files"][0]["before"], data["files"][0]["after"]
reconstructed = scene_before
for splice in data["authoredSplices"]:
    assert reconstructed.count(splice["before"]) == 1
    reconstructed = reconstructed.replace(splice["before"], splice["after"])
assert reconstructed == scene_after
for splice in reversed(data["authoredSplices"]):
    assert reconstructed.count(splice["after"]) == 1
    reconstructed = reconstructed.replace(splice["after"], splice["before"])
assert reconstructed == scene_before

def owner_methods(source):
    owner = source.split("final class PinkhaEngineSceneOwner {", 1)[1].split("\n@MainActor\nstruct PinkhaEngineSceneView", 1)[0]
    result = {}
    for match in re.finditer(r"^    (?:(?:private|static) )*func ([A-Za-z0-9_]+)\(", owner, re.M):
        opened = owner.index("{", match.start())
        first_line_end = owner.index("\n", opened)
        if owner[opened:first_line_end].rstrip().endswith("}"):
            end = first_line_end + 1
        else:
            closing = re.search(r"^    }\n", owner[opened:], re.M)
            assert closing
            end = opened + closing.end()
        text = owner[match.start():end]
        header = text[:text.index("{")].strip()
        assert header not in result
        result[header] = text
    return result

old_methods, new_methods = owner_methods(scene_before), owner_methods(scene_after)
changed = {header for header in old_methods if old_methods[header] != new_methods.get(header)}
assert len(changed) == 4
assert {re.search(r"func (\w+)", header).group(1) for header in changed} == {"restore", "select", "releaseWindow"}
preserved = [{"signature": header, **identity(body)} for header, body in old_methods.items() if header not in changed]
assert all(new_methods[row["signature"]] == old_methods[row["signature"]] for row in preserved)
private_select = next(header for header in old_methods if header.startswith("private func select("))
normalized_select = new_methods[private_select].replace(
    "        var completed = false\n        defer { finishEngineTransition(succeeded: completed) }\n",
    "        defer { switching = false }\n").replace("            completed = true\n", "")
assert normalized_select == old_methods[private_select]
release = next(header for header in old_methods if "func releaseWindow(" in header)
normalized_release = new_methods[release].replace("        callbackSelection.discard(for: scene)\n", "").replace(
    "        defer { finishEngineTransition(succeeded: problem == nil) }\n", "        defer { switching = false }\n")
assert normalized_release == old_methods[release]
classifier = "            let target: PinkhaAppEngine = PinkhaEmbeddedAnyMiniAppsReturnRouter.shared.receive(url) ? .any : .heart\n"
assert scene_before.count(classifier) == scene_after.count(classifier) == 1
assert scene_after.count("Task { await owner.selectForOpenURL(target, for: scene) }") == 1
assert len(re.findall(r"^        switching = false$", scene_after, re.M)) == 1

caller_before, caller_after = data["files"][3]["before"], data["files"][3]["after"]
before_ast = ast.parse(caller_before)
after_ast = ast.parse(caller_after)
def declarations(source, tree):
    lines = source.splitlines(keepends=True)
    return {node.name: "".join(lines[node.lineno-1:node.end_lineno]) for node in tree.body
            if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef))}
old_decls, new_decls = declarations(caller_before, before_ast), declarations(caller_after, after_ast)
assert old_decls.keys() == new_decls.keys()
assert [name for name in old_decls if old_decls[name] != new_decls[name]] == ["main"]
constant_before = {node.targets[0].id: ast.get_source_segment(caller_before, node) for node in before_ast.body
                   if isinstance(node, ast.Assign) and len(node.targets) == 1 and isinstance(node.targets[0], ast.Name)}
constant_after = {node.targets[0].id: ast.get_source_segment(caller_after, node) for node in after_ast.body
                  if isinstance(node, ast.Assign) and len(node.targets) == 1 and isinstance(node.targets[0], ast.Name)}
assert constant_before.keys() == constant_after.keys()
assert [name for name in constant_before if constant_before[name] != constant_after[name]] == ["CURRENT_MEMBERSHIP_SHA"]
old_member, new_member = [json.loads(data["files"][2][key]) for key in ("before", "after")]
test_path = data["files"][1]["path"]
assert new_member["native"] == sorted(old_member["native"] + [test_path])
assert new_member["addedNativePaths"] == [test_path] + old_member["addedNativePaths"]
assert len(new_member["native"]) == 64 and len(new_member["ui"]) == 10
assert {k:v for k,v in old_member.items() if k not in ("native", "addedNativePaths")} == {k:v for k,v in new_member.items() if k not in ("native", "addedNativePaths")}
assert identity(data["files"][2]["after"])["sha256"] in caller_after

tests = data["files"][1]["after"]
method_names = re.findall(r"^    func (\w+)\(\) async throws", tests, re.M)
assert len(method_names) == 8 and len(set(method_names)) == 8
assert len(re.findall(r"^    @Test\(", tests, re.M)) == 8
assert "CheckedContinuation<Void, Never>" in tests
assert "#if DEBUG && PINKHA_DUAL_ENGINE_RUNTIME && targetEnvironment(simulator)" in tests
assert "PINKHA_DUAL_ENGINE_RUNTIME" in caller_after and '"OTHER_SWIFT_FLAGS=" + FLAGS' in caller_after
test_tree = data["originals"]["upperTestTree"]
assert test_tree["truncated"] is False
case_names = {"AnyTypeTests/" + row["path"] for row in test_tree["tree"] if row["type"] == "blob"}
case_names.update(row["path"] for row in data["originals"]["lowerTestDirectory"] if row["type"] == "file")
case_names.update(row["path"] for row in data["originals"]["lowerPinkhaDirectory"] if row["type"] == "file")
assert test_path.casefold() not in {name.casefold() for name in case_names}
project = data["originals"]["project"]
assert 'path = AnytypeTests; sourceTree = "<group>";' in project
assert "fileSystemSynchronizedGroups = (\n\t\t\t\t3D0DC0E12DFC9BC000E555FD /* AnytypeTests */," in project
assert "PinkhaEngineCallbackSelectionTests.swift" not in project
assert "PinkhaEngineSceneView.swift" not in data["originals"]["sourceRetentionMap"]

save("whole-source-inverse.json", {"schema": "pinkha-engine-callback-whole-source-inverse-v1",
    "baseCommit": data["baseCommit"], "baseTree": data["baseTree"], "pairs": pairs,
    "modifiedPairs": 3, "wholeAdditions": 1, "allForwardReverseExact": True})
save("complete-source.diff", "".join(diff))
save("method-preservation.json", {"schema": "pinkha-engine-callback-original-method-preservation-v1",
    "originalOwnerMethodCount": len(old_methods), "unchangedOwnerMethods": preserved,
    "modifiedOwnerSignatures": sorted(changed),
    "originalPrivateTransitionWholeBodyExactAfterRemovingCompletionMarker": True,
    "originalReleaseWholeBodyExactAfterRemovingNavigationMarker": True,
    "originalURLAuthenticationAndClassificationWholeLineExact": True,
    "callerUnchangedDeclarations": [{"name": name, **identity(body)} for name,body in old_decls.items() if name != "main"],
    "callerChangedDeclarations": ["main"], "callerChangedConstants": ["CURRENT_MEMBERSHIP_SHA"]})
save("source-qualification.json", {"schema": "pinkha-engine-callback-source-qualification-v1",
    "status": "PASS_SOURCE_ONLY_RUNTIME_NOT_RUN", "baseCommit": data["baseCommit"], "baseTree": data["baseTree"],
    "rows": rows, "modifiedPairs": 3, "wholeAdditions": 1,
    "byteSplices": sum(len(pair.get("splices", [])) for pair in pairs), "authoredSceneSplices": len(data["authoredSplices"]),
    "wholeForwardReverseExact": True, "callerActualASTParses": 2,
    "swiftCompilation": "NOT_RUN", "newBoundaryMethods": method_names,
    "boundaryExecution": "NOT_RUN", "nativeMiniAppsAcceptance": "NOT_RUN",
    "existingMini8Selectors": "UNCHANGED; new eight navigation component methods are a separate scope",
    "nativeMembershipBefore": 63, "nativeMembershipAfter": 64, "uiMembership": 10,
    "newExactCasePath": test_path, "newPathAbsentUnderCaseFoldedPrimaryExistingLeaves": True,
    "synchronizedGroupIsOnlyDiscoveryProof": True, "actualCompilerFileListAndMemberHashStillRequired": True,
    "sourceRetentionMap": identity(data["originals"]["sourceRetentionMap"]), "sourceRetentionMapChanged": False,
    "moduleTrees": data["originals"]["app7Request"]["moduleTrees"], "all29ModuleRootsUnchanged": True,
    "sourceOrProductClaim": "No old App, companion, native response, store migration or 5000-record acceptance is relabeled."})
print(json.dumps({"status": "PASS_SOURCE_ONLY", "rows": rows,
    "byteSplices": sum(len(pair.get("splices", [])) for pair in pairs),
    "unchangedOwnerMethods": len(preserved), "unchangedCallerDeclarations": len(old_decls)-1,
    "newMethods": len(method_names), "actualCallerAST": 2, "output": str(OUT)}))
