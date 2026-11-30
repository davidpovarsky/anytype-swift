"""Pure source/JSON/AST proof. Never imports any candidate or starts a child."""
import ast
import copy
import hashlib
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent
OUT = ROOT / "prepared2"


def ident(raw):
    return {"bytes": len(raw), "sha256": hashlib.sha256(raw).hexdigest(),
        "gitBlob": hashlib.sha1(b"blob " + str(len(raw)).encode() + b"\0" + raw).hexdigest()}


def read(name):
    return (OUT / name).read_bytes()


def write(name, value):
    raw = value if isinstance(value, bytes) else (json.dumps(value, indent=2, ensure_ascii=False) + "\n").encode()
    path = OUT / name
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("xb") as stream:
        stream.write(raw)
    return ident(raw)


def tree_hash(rows):
    ordered = sorted(rows, key=lambda row: (row["path"] + ("/" if row["type"] == "tree" else "")).encode())
    raw = b"".join((row["mode"].lstrip("0") + " " + row["path"]).encode() + b"\0" + bytes.fromhex(row["sha"])
                   for row in ordered)
    return hashlib.sha1(b"tree " + str(len(raw)).encode() + b"\0" + raw).hexdigest()


def assignment(source, name):
    nodes = [node for node in ast.parse(source).body if isinstance(node, ast.Assign)
             and any(isinstance(target, ast.Name) and target.id == name for target in node.targets)]
    assert len(nodes) == 1
    return ast.literal_eval(nodes[0].value)


def function(source, name):
    nodes = [node for node in ast.walk(ast.parse(source)) if isinstance(node, ast.FunctionDef) and node.name == name]
    assert len(nodes) == 1
    return ast.get_source_segment(source, nodes[0])


inverse = json.loads(read("whole-source-inverse.json"))
rows = inverse["selectedTreeElements"]
assert len(rows) == 8 and all(row["change"] == "add" and row["mode"] == "100644" for row in rows)
for row in rows:
    assert ident(read("after/" + row["path"])) == {key: row[key] for key in ("bytes", "sha256", "gitBlob")}
for pair in inverse["pairs"]:
    left = read("before/" + pair["beforePath"])
    right = read("after/" + pair["afterPath"])
    assert ident(left) == pair["before"] and ident(right) == pair["after"]
    forward, backward = left, right
    for op in reversed(pair["operations"]):
        a, b = op["before"].encode(), op["after"].encode()
        ai, bi = op["beforeOffset"], op["afterOffset"]
        assert forward[ai:ai+len(a)] == a and backward[bi:bi+len(b)] == b
        forward = forward[:ai] + b + forward[ai+len(a):]
        backward = backward[:bi] + a + backward[bi+len(b):]
    assert forward == right and backward == left

primary = {}
for key in ("root-tree", "tools-tree", "miniapps-tree", "hosted-tree"):
    value = json.loads((ROOT / "primary" / (key + ".json")).read_bytes())
    assert value["truncated"] is False and tree_hash(value["tree"]) == value["sha"]
    primary[key] = value
    write("original-primary/" + key + ".json", (ROOT / "primary" / (key + ".json")).read_bytes())
root_rows, tools_rows, mini_rows = (primary[key]["tree"] for key in ("root-tree", "tools-tree", "miniapps-tree"))
assert next(row["sha"] for row in root_rows if row["path"] == "Tools") == primary["tools-tree"]["sha"]
assert next(row["sha"] for row in tools_rows if row["path"] == "MiniApps") == primary["miniapps-tree"]["sha"]
assert next(row["sha"] for row in tools_rows if row["path"] == "PinkhaHostedAcceptance") == primary["hosted-tree"]["sha"]
selected_names = {Path(row["path"]).name for row in rows}
assert not selected_names.intersection(row["path"] for row in mini_rows)
after_mini = copy.deepcopy(mini_rows) + [dict(path=Path(row["path"]).name, mode=row["mode"], type="blob", sha=row["gitBlob"])
                                      for row in rows]
after_mini_sha = tree_hash(after_mini)
after_tools = copy.deepcopy(tools_rows)
next(row for row in after_tools if row["path"] == "MiniApps")["sha"] = after_mini_sha
after_tools_sha = tree_hash(after_tools)
after_root = copy.deepcopy(root_rows)
next(row for row in after_root if row["path"] == "Tools")["sha"] = after_tools_sha
after_root_sha = tree_hash(after_root)
restored_mini = [row for row in after_mini if row["path"] not in selected_names]
assert restored_mini == mini_rows and tree_hash(restored_mini) == primary["miniapps-tree"]["sha"]
restored_tools = copy.deepcopy(after_tools)
next(row for row in restored_tools if row["path"] == "MiniApps")["sha"] = tree_hash(restored_mini)
assert restored_tools == tools_rows and tree_hash(restored_tools) == primary["tools-tree"]["sha"]
restored_root = copy.deepcopy(after_root)
next(row for row in restored_root if row["path"] == "Tools")["sha"] = tree_hash(restored_tools)
assert restored_root == root_rows and tree_hash(restored_root) == primary["root-tree"]["sha"]
tree_proof = {"status": "PASS_VIRTUAL_FULL_TREE_FORWARD_AND_INVERSE_NO_GIT_MUTATION",
    "baseCommit": "e156736406627502d513aade9c91d5fbbb5666ad", "baseTree": primary["root-tree"]["sha"],
    "virtualCandidateTree": after_root_sha, "virtualCandidateToolsTree": after_tools_sha,
    "virtualCandidateMiniAppsTree": after_mini_sha,
    "allEightPathsAbsentInBase": True, "unchangedMiniAppsSiblings": len(mini_rows),
    "unchangedToolsSiblings": len(tools_rows) - 1, "unchangedRootSiblings": len(root_rows) - 1,
    "modifiedExistingPaths": 0, "deletedExistingPaths": 0,
    "restoredCompleteRootTree": tree_hash(restored_root), "existingModesChanged": False,
    "actualGitTreeCreated": False, "selectedTreeElements": rows}
write("tree-forward-inverse-proof.json", tree_proof)

runner = read("after/Tools/MiniApps/run_current_file_isolation_acceptance.py").decode()
old_runner = read("before/Tools/MiniApps/run_current_mounted_acceptance.py").decode()
admission = read("after/Tools/MiniApps/current_file_isolation_admission.py").decode()
selectors = read("after/Tools/MiniApps/current_file_isolation_selection.py").decode()
methods = assignment(admission, "METHODS")
assert len(methods) == 6
new_execute = function(runner, "execute_method")
new_execute = new_execute.replace("methods[index]", "gate.METHODS[index]").replace('"FreshFiles-"', '"CurrentMounted-"')
assert new_execute == function(old_runner, "execute_method")
final_start = '    finally:\n        if calls is not None and udid is not None:'
terminal_start = '    require(primary is None and outcome["status"] == '
old_final = old_runner[old_runner.index(final_start):old_runner.index(terminal_start)]
new_final = runner[runner.index(final_start):runner.index(terminal_start)]
assert old_final == new_final
native_methods = [row[2] for row in methods if row[1] == "AnytypeTests"]
assert native_methods == ["PinkhaMiniAppsNativePreparationTests/prepareMiniAppsDocument",
                          "PinkhaMiniAppsNativePreparationTests/verifyEngineAccountIsolationNativeHeartReadback"]
assert 'SWIFT_TESTING_METHODS = (PREPARE, ISOLATION_NATIVE)' in selectors
assert 'observed_udid not in prior_devices and observed_udid != PROTECTED_DEVICE' in runner
assert runner.index('udid = observed_udid') > runner.index('observed_udid not in prior_devices')

contracts = [json.loads(read("after/Tools/MiniApps/" + name)) for name in (
    "current_heart_files_and_isolation.ready-false.json", "current_any_files_and_account_isolation.ready-false.json")]
helpers = assignment(runner, "PINNED_HELPERS")
assert len(helpers) == 10
for contract in contracts:
    assert contract["ready"] is False and contract["app"]["source"] == inverse["baseSource"]
    assert contract["fixtureCheckout"]["requiredCommit"] == contract["app"]["source"]["commit"]
    assert all(contract["controls"]["helpers"][name]["sha256"] == value for name, value in helpers.items())
    assert set(contract["controls"]["helpers"]) == set(helpers)
    for field in ("artifactOrigin", "receipt", "productsArchive", "appRelativePath"):
        assert contract["app"][field] is None
    assert contract["companion"]["artifactOrigin"] is contract["companion"]["archive"] is None
    assert contract["resources"]["maximumOwnedBytes"] is None
    assert contract["resources"]["phaseSeconds"] == 30000 and contract["resources"]["cleanupSeconds"] == 600
    assert contract["resources"]["maximumDirectCommands"] == 256
    for name, relative in (("runner", "run_current_file_isolation_acceptance.py"),
                           ("admission", "current_file_isolation_admission.py")):
        assert {k: contract["controls"][name][k] for k in ("bytes", "sha256", "gitBlob")} == ident(read("after/Tools/MiniApps/" + relative))
assert contracts[0]["methods"] == [list(row) for row in methods[:5]]
assert contracts[1]["methods"] == [list(methods[0]), list(methods[5])]
assert contracts[0]["app"] == contracts[1]["app"] and contracts[0]["companion"] == contracts[1]["companion"]
hosted = {row["path"]: row for row in primary["hosted-tree"]["tree"]}
assert hosted["build_current.py"]["mode"] == "100755"
assert hosted["build_current.py"]["sha"] == contracts[0]["app"]["builderSource"]["gitBlob"]
assert hosted["current-source-membership.json"]["sha"] == "6afd7c53b4e00d3f177085b3cea1b5ee0177598b"
assert assignment(admission, "APP_CALLER_SHA") == contracts[0]["app"]["builderSource"]["sha256"]
assert assignment(admission, "MEMBERSHIP_SHA") == "ffd88b515e649ae6b35a9749bf33ec182cd9898fed4324934a1b322fe1581d0f"

resource_rows = []
for contract in contracts:
    selected = contract["methods"]
    n = len(selected)
    fixed = [
        {"role": "toolchain", "calls": 2, "seconds": 120},
        {"role": "fixture Git head/status", "calls": 2, "seconds": 120},
        {"role": "complete App/UI/companion clones", "calls": 3, "seconds": 540},
        {"role": "actual bundle signatures", "calls": 5, "seconds": 600},
        {"role": "runtime/devices/create/boot/bootstatus/installs", "calls": 7, "seconds": 900},
        {"role": "original source data container", "calls": 1, "seconds": 30},
        {"role": "original FileWorkshop five git reads + three container reads", "calls": 8, "seconds": 690},
        {"role": "owned shutdown + positive shutdown readback", "calls": 2, "seconds": 150},
    ]
    assert sum(row["calls"] for row in fixed) == 30 and sum(row["seconds"] for row in fixed) == 3150
    count = 30 + 80 * 2 + 5 * n
    seconds = 3150 + 80 * (60 + 120) + n * (360 + 120 + 120 + 180) + sum(row[3] for row in selected)
    assert count == contract["resources"]["derivedWorstCaseDirectCalls"] <= 256
    assert seconds == contract["resources"]["sumOfDeclaredChildTimeoutSeconds"] <= 30000
    resource_rows.append({"profile": contract["profile"], "fixed": fixed,
        "maximumActualAppBinaryCount": 80, "perBinaryOriginalCommands": {"otool-L": 60, "nm-gU": 120},
        "perMethod": {"enumerate": 360, "summary": 120, "testsTree": 120, "attachments": 180},
        "testCommands": selected, "derivedDirectCalls": count, "sumDeclaredChildTimeoutSeconds": seconds,
        "phaseSeconds": 30000, "cleanupSeconds": 600,
        "actualCallsRemainBoundByOriginalOwnerAndDeadline": True})
write("resource-derivation.json", {"status": "SOURCE_DERIVED_NOT_CAPACITY_OR_RUNTIME_ACCEPTANCE", "jobs": resource_rows,
    "aggregateSequentialCalls": sum(row["derivedDirectCalls"] for row in resource_rows),
    "aggregateChildTimeoutSeconds": sum(row["sumDeclaredChildTimeoutSeconds"] for row in resource_rows),
    "allocationBound": None, "capacityObserved": False})

source_files = {
    "AnyTypeTests/Pinkha/PinkhaMiniAppsNativePreparationTests.swift": ROOT / "original/PinkhaMiniAppsNativePreparationTests.swift",
    "PinkhaStage1Acceptance/Tests/MiniAppsNativeAcceptanceUITests.swift": ROOT / "original/MiniAppsNativeAcceptanceUITests.swift",
    "MiniApps/FileWorkshop/PACKAGE.json": ROOT / "primary/file-package.json",
    "MiniApps/FileWorkshop/source/nativescript/app/bundle.mjs": ROOT / "primary/file-bundle.mjs",
    "Tools/MiniApps/file_acceptance.py": ROOT / "original/file_acceptance.py",
    "Tools/MiniApps/isolation_acceptance.py": ROOT / "original/isolation_acceptance.py",
    "Tools/MiniApps/consumer_runtime_boundary.py": ROOT / "original/consumer_runtime_boundary.py",
}
source_rows = []
for name, path in source_files.items():
    raw = path.read_bytes()
    source_rows.append({"repositoryPath": name, "sourceCommit": inverse["baseSource"]["commit"], **ident(raw), "mode": "100644"})
    write("original-source/" + name, raw)
sources = {row["repositoryPath"]: row for row in source_rows}
assert sources["AnyTypeTests/Pinkha/PinkhaMiniAppsNativePreparationTests.swift"]["sha256"] == "fbf92e77900cd402e070d53cb280e681967193a56461288d27d23ba9f61bb6eb"
assert sources["PinkhaStage1Acceptance/Tests/MiniAppsNativeAcceptanceUITests.swift"]["sha256"] == "634e077779b5222069388be45f40a81adfffeb1e9e4c06fbdc0a31c7b728b5b7"
bundle = (ROOT / "primary/file-bundle.mjs").read_bytes()
package = json.loads((ROOT / "primary/file-package.json").read_bytes())
assert ident(bundle)["sha256"] == package["files"]["nativescript/app/bundle.mjs"]
assert b"operation: 'insert', items: [prepared.item]" in bundle
assert package["sha256"] == "4b514641bae4700e6cc2a722eabad2f1316a6fb4558496b647a47c5a70a02c69"
for row in methods:
    name = row[2].split("/")[1]
    source_path = "AnyTypeTests/Pinkha/PinkhaMiniAppsNativePreparationTests.swift" if row[1] == "AnytypeTests" else "PinkhaStage1Acceptance/Tests/MiniAppsNativeAcceptanceUITests.swift"
    assert (source_files[source_path].read_text().count("func " + name + "(") == 1), name
write("source-inputs.json", {"schema": "pinkha-fresh-file-isolation-source-inputs-v1", "base": inverse["baseSource"],
    "originals": source_rows, "App8BuilderMode": "100755", "newPathsMode": "100644",
    "originalMountedEightRunner": inverse["pairs"][0]["before"],
    "App8PreparedAdmissionDonor": inverse["pairs"][1]["before"],
    "centralMountedAdmissionRemains": "a3a9aabee316e9960b5fa45e1e75ddc623404b6a",
    "centralMountedInputsRemain": "2a8e7b83ac60dcc5ba5862be0bfd3fa2888cba41",
    "donorIsReviewedUnactivatedFollowerNotExecutedSource": True,
    "originalOwner": {"gitBlob": "84d83377bf23fa25e7b4cd598bcf3a6fd9159187", "bytes": 63344,
                      "sha256": "73bb6a4f6dde58faa723c38fddd322b6a6ff356fbbee44ecdeb949a77d358e1a"},
    "nativeRuntimeIdentity": {"gitBlob": "240088b3db41016fde1b305168afcec3abd068da", "bytes": 10849,
                             "sha256": "780bf72cf3c3671351261e25f8f7325f1853aea60e4d1e714e86bf925579aa48"},
    "primaryTreeProof": tree_proof})
test_source = read("after/Tools/MiniApps/test_current_file_isolation_results.py").decode()
test_names = [node.name for node in ast.walk(ast.parse(test_source)) if isinstance(node, ast.FunctionDef) and node.name.startswith("test")]
assert len(test_names) == len(set(test_names)) == 5
qualification = {"schema": "pinkha-current-fresh-file-isolation-static-closure-v1",
    "status": "PASS_WHOLE_SOURCE_INVERSES_AND_STATIC_BINDINGS_RUNTIME_NOT_RUN",
    "sourceBase": inverse["baseSource"], "selectedPaths": len(rows),
    "wholeForwardReversePairs": len(inverse["pairs"]), "operations": sum(len(row["operations"]) for row in inverse["pairs"]),
    "fullTreeInverse": tree_proof, "originalMethodExecutorRestoresExactlyAfterTwoLiteralFollowers": True,
    "originalFinallyClosureWholeUnchanged": True, "originalObservedVersusOwnedSimulatorGuardPreserved": True,
    "originalOwnerChanged": False, "originalMountedEightChanged": False,
    "allTenRuntimeHelperBindingsClosed": True, "actualCurrentProductReferencesNull": True,
    "sourceFixtures": {"methods": test_names, "result": "NOT_RUN", "productAcceptanceClaimed": False},
    "childProcessesSpawned": 0, "candidateModulesImported": 0, "nativeOrUITestsExecuted": 0,
    "resourceDerivation": resource_rows}
write("source-qualification.json", qualification)
print(json.dumps({"status": qualification["status"], "treeInverse": after_root_sha,
    "selectedPaths": len(rows), "inversePairs": len(inverse["pairs"]), "operations": qualification["operations"],
    "newPureTests": len(test_names), "pureTestsExecuted": 0, "sourceBytes": sum(row["bytes"] for row in rows)}, indent=2))
