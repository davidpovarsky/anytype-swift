"""Mechanical source comparison only; no candidate import, AST parse or invocation."""
from pathlib import Path
import hashlib
import json
import re

ROOT = Path(__file__).resolve().parent
PREFIX = "Tools/PinkhaCurrentProductEditor"
BASE = "202d977d536f23aa90cf691c530ec26b510570cd"
inverse = json.loads((ROOT / "full-source-inverse.json").read_text())
pairs = {row["path"].removeprefix(PREFIX + "/"): row for row in inverse["pairs"]}

def identity(body):
    body = body.encode() if isinstance(body, str) else body
    return {"bytes": len(body), "sha256": hashlib.sha256(body).hexdigest(),
            "gitBlob": hashlib.sha1(b"blob " + str(len(body)).encode() + b"\0" + body).hexdigest()}

def declarations(text):
    # Finite physical source-line spans. This is not an AST or syntax/compile claim.
    lines = text.splitlines(keepends=True)
    result = {}
    owners = []
    for i, line in enumerate(lines):
        match = re.match(r"^( *)(class|def) ([A-Za-z_][A-Za-z_0-9]*)\b", line)
        if not match:
            continue
        indent, kind, name = len(match[1]), match[2], match[3]
        owners = [(depth, owner) for depth, owner in owners if depth < indent]
        if kind == "class":
            owners.append((indent, name))
            continue
        key = ".".join([name for _, name in owners] + [name])
        first = i
        while first and lines[first - 1].startswith(" " * indent + "@"):
            first -= 1
        end = i + 1
        while end < len(lines):
            candidate = lines[end]
            if candidate.strip() and not candidate.lstrip().startswith("#"):
                depth = len(candidate) - len(candidate.lstrip(" "))
                if depth <= indent:
                    break
            end += 1
        while end > first and not lines[end - 1].strip():
            end -= 1
        assert key not in result, key
        raw = "".join(lines[first:end])
        result[key] = {"firstLine": first + 1, "lastLine": end, "text": raw, **identity(raw)}
    return result

expected_changed = {
    "hosted_editor_context.py": ["environment"],
    "hosted_editor_runtime.py": ["HostedCommands.__init__", "actual_toolchain"],
    "hosted_editor_profile.py": ["RuntimeBindings.__init__"],
    "hosted_editor_startup.py": ["reviewed_original_ui_inverse", "reviewed_ui_sources"],
    "hosted_editor_originals.py": ["Originals.__init__"],
    "run_hosted_current_editor.py": ["inspect", "run"],
    "current_editor_admission.py": ["native_and_generated"],
}
expected_new = {
    "hosted_editor_context.py": ["bind_product_environment"],
    "hosted_editor_startup.py": ["application_stage1_inverse", "bind_application_source"],
}
method_rows = []
for name, row in pairs.items():
    for role in ("before", "after"):
        assert identity(row[role + "Text"]) == row[role]
        assert (ROOT / role / PREFIX / name).read_text() == row[role + "Text"]
    if not name.endswith(".py"):
        continue
    old, new = declarations(row["beforeText"]), declarations(row["afterText"])
    assert not set(old) - set(new), name
    changed = sorted(key for key in old if old[key]["text"] != new[key]["text"])
    added = sorted(set(new) - set(old))
    assert changed == sorted(expected_changed[name]), (name, changed)
    assert added == sorted(expected_new.get(name, [])), (name, added)
    for key in new:
        status = "ADDED" if key not in old else ("CHANGED" if key in changed else "WHOLE_UNCHANGED")
        method_rows.append({"path": PREFIX + "/" + name, "declaration": key, "status": status,
            "before": {k: v for k, v in old.get(key, {}).items() if k != "text"} if key in old else None,
            "after": {k: v for k, v in new[key].items() if k != "text"}})

legacy_before = json.loads(pairs["requests/current-editor.inactive.json"]["beforeText"])
legacy_after = json.loads(pairs["requests/current-editor.inactive.json"]["afterText"])
assert {k: v for k, v in legacy_before.items() if k != "controlFiles"} == {k: v for k, v in legacy_after.items() if k != "controlFiles"}
app_before = json.loads(pairs["requests/current-editor.application.inactive.json"]["beforeText"])
app_after = json.loads(pairs["requests/current-editor.application.inactive.json"]["afterText"])
for name in ("ready", "rootWindow", "family", "languages", "appearances", "builds", "packageResolution",
             "nativeGeneration", "continuationRequired", "appSource", "nativeManifestSHA256", "runtime",
             "selection", "resources", "inputs"):
    assert app_before[name] == app_after[name], name
assert app_after["ready"] is False and app_after["rootWindow"] is None
for request in (legacy_after, app_after):
    assert len(request["controlFiles"]) == 16
    for name, reference in request["controlFiles"].items():
        if name in pairs:
            assert reference == pairs[name]["after"], name
    assert request["productContract"]["ready"] is False
    assert request["appSource"] == {"commit": None, "tree": None}
    for key in ("receipt", "artifactOrigin", "moduleTrees", "productsArchive"):
        assert request["productContract"]["app"][key] is None
    assert request["resources"]["maximumOwnedBytes"] is None
    assert request["runtime"]["identifier"] == "com.apple.CoreSimulator.SimRuntime.iOS-27-0"
    assert request["runtime"]["version"] == "27.0" and request["runtime"]["build"] is None

external_before = json.loads(pairs["external_sources.json"]["beforeText"])
external_after = json.loads(pairs["external_sources.json"]["afterText"])
assert set(external_before) == set(external_after)
assert len(external_after["files"]) == 5
assert [key for key in external_before["files"] if external_before["files"][key] != external_after["files"][key]] == ["hosted_editor_startup.py"]
assert external_after["files"]["hosted_editor_startup.py"] == pairs["hosted_editor_startup.py"]["after"]

startup_old = pairs["hosted_editor_startup.py"]["beforeText"]
startup_new = pairs["hosted_editor_startup.py"]["afterText"]
old_map = startup_old[startup_old.index("UI_SOURCE_HASHES = {"):startup_old.index("LANES = {")]
assert startup_new.count(old_map) == 1
native_branch = (ROOT / "dependencies/application-native-branch.original.txt").read_text()
assert pairs["current_editor_admission.py"]["afterText"].count(native_branch) == 1
old_generation = '''    require(gen["generationOrigin"] == phase["generationOrigin"] == admission["generationOrigin"]
            and gen["completedGeneration"] == phase["completedGeneration"]
            and gen["sourceManifestSHA256"] == phase["sourceManifestSHA256"] == job["sourceManifestSHA256"] == NATIVE_SHA
            and gen["toolchain"]["xcode"].strip() == receipt["toolchain"]["xcode"].strip()
            and gen["toolchain"]["swift"] == receipt["toolchain"]["swift"],
            "Genuine generation/typecheck/App compiler identity differs")
'''
assert "".join("    " + line for line in old_generation.splitlines(keepends=True)) in native_branch

# All original runtime/source/simulator selection from the inventory onward is whole.
runtime_old = pairs["hosted_editor_runtime.py"]["beforeText"]
runtime_new = pairs["hosted_editor_runtime.py"]["afterText"]
inventory_anchor = '    log, _ = commands.run(["xcrun", "simctl", "list", "--json"], "hosted-current-runtime-inventory", 120)\n'
assert runtime_new[runtime_new.index(inventory_anchor):] == runtime_old[runtime_old.index(inventory_anchor):]
original_probes = '''    probes = [
        (["xcodebuild", "-version"], "xcode"),
        (["swift", "--version"], "swift"),
        (["xcrun", "--sdk", "iphonesimulator", "--show-sdk-build-version"], "simulator-sdk-build"),
    ]
'''
assert original_probes in runtime_old and original_probes in runtime_new

ui02 = json.loads((ROOT / "ui02-stage1-inverse.original.json").read_text())
full_ui02 = json.loads((ROOT.parent / "ui02-content-alignment-prepared1/full-source-inverse.json").read_text())
original_pair = next(row for row in full_ui02["pairs"] if row["path"] == ui02["path"])
restored = original_pair["afterText"].encode()
for row in reversed(ui02["operations"]):
    offset, selected, original = row["afterByteStart"], row["after"].encode(), row["before"].encode()
    assert restored[offset:offset + len(selected)] == selected
    restored = restored[:offset] + original + restored[offset + len(selected):]
assert identity(restored) == ui02["before"]
assert hashlib.sha256(restored[:86201]).hexdigest() == "d4ffc25ee659e03bd4dd76b7847faf4fecf343630edf094c0bc02fe060f00850"
assert hashlib.sha256(restored[86201:]).hexdigest() == "68ad800228afbbb8520151fd9991cd68f52dd3442a5b6984e1e9c5012adc7332"

proof = {
    "schema": "pinkha-editor-application272-source-qualification-v1",
    "status": "PASS_MECHANICAL_SOURCE_ONLY_NOT_RUNTIME", "baseCommit": BASE,
    "selectedPaths": len(pairs), "wholeInverseSpans": inverse["spliceCount"],
    "allWholeForwardsAndInverses": True,
    "declarationComparison": {"method": "Physical source-line spans, not AST; complete file inverses authoritative",
        "unchanged": sum(row["status"] == "WHOLE_UNCHANGED" for row in method_rows),
        "changed": sum(row["status"] == "CHANGED" for row in method_rows),
        "added": sum(row["status"] == "ADDED" for row in method_rows), "rows": method_rows},
    "legacyRequestNonControlFieldsWhole": True,
    "originalRuntimeSelectionAndInventoryTailWhole": True,
    "originalCommandQueryListAndTimeoutsWhole": True,
    "applicationSelectionResourcesInputsAndNullProductsWhole": True,
    "exactExecutingControlCount": 16, "separateApplicationControlCount": 2,
    "externalOriginals": {"count": 5, "unchanged": 4, "changed": "hosted_editor_startup.py"},
    "ui02SourceInverse": {"before": ui02["before"], "after": ui02["after"],
        "spans": len(ui02["operations"]), "wholeInverseAndOriginalPrefixSuffixPass": True,
        "actualSourceModified": False, "candidateInverseFunctionExecuted": False},
    "applicationNativeBranchWholeFromApple": identity(native_branch),
    "legacyNativeCompilerEqualityWholeUnderElse": True,
    "testsExecuted": 0, "candidateImports": 0, "ASTParses": 0,
    "compilerInvocations": 0, "runtimeInvocations": 0, "refChanges": 0,
    "productReferencesBound": False, "requestActivation": False,
}
(ROOT / "source-qualification.json").write_text(json.dumps(proof, indent=2) + "\n")
print(json.dumps({key: proof[key] for key in ("status", "selectedPaths", "wholeInverseSpans", "testsExecuted", "ASTParses")}
                 | {"declarations": {key: proof["declarationComparison"][key] for key in ("unchanged", "changed", "added")}}))
