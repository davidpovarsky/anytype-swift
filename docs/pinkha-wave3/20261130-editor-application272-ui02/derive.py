"""Source-text derivation only. Does not import or execute any candidate control."""
from pathlib import Path
import difflib
import hashlib
import json
import re

ROOT = Path(__file__).resolve().parent
PREFIX = "Tools/PinkhaCurrentProductEditor"
BASE = "202d977d536f23aa90cf691c530ec26b510570cd"
BEFORE = ROOT / "before" / PREFIX
AFTER = ROOT / "after" / PREFIX
before = {p.relative_to(BEFORE).as_posix(): p.read_text() for p in BEFORE.rglob("*") if p.is_file()}
after = dict(before)
changes = []

def ref(raw):
    raw = raw.encode() if isinstance(raw, str) else raw
    return {"bytes": len(raw), "sha256": hashlib.sha256(raw).hexdigest(),
            "gitBlob": hashlib.sha1(b"blob " + str(len(raw)).encode() + b"\0" + raw).hexdigest()}

def replace(name, old, new, label, count=1):
    assert after[name].count(old) == count, (name, label, after[name].count(old), count)
    after[name] = after[name].replace(old, new)
    changes.append({"path": PREFIX + "/" + name, "label": label, "occurrences": count,
                    "before": old, "after": new})

def json_update(name, value):
    assert json.dumps(json.loads(before[name]), indent=2) + "\n" == before[name], name
    after[name] = json.dumps(value, indent=2) + "\n"

application_reader = (ROOT / "dependencies/application_product_admission.original.py").read_text()
application_stage = (ROOT / "dependencies/application_stage_custody.original.py").read_text()
mounted = (ROOT / "dependencies/current_mounted_admission.original.py").read_text()
toolchain_line = next(line for line in application_reader.splitlines() if line.startswith("APPLICATION_TOOLCHAIN = "))
toolchain = json.loads(toolchain_line.split(" = ", 1)[1].replace("'", '"'))
app_controls = {
    "Tools/PinkhaHostedMiniApps/application_product_admission.py": ref(application_reader),
    "Tools/PinkhaHostedMiniApps/application_stage_custody.py": ref(application_stage),
}
assert app_controls["Tools/PinkhaHostedMiniApps/application_product_admission.py"]["gitBlob"] == "9612e8076847075914d1ba6332e3f8afff5680b0"
assert app_controls["Tools/PinkhaHostedMiniApps/application_stage_custody.py"]["gitBlob"] == "db690e00c67ff5a4275223c3de84f25710710cfd"

# Host identity is checked before request/source reads. The compiler selection is
# deferred only until that exact request and all its control bodies authenticate.
name = "hosted_editor_context.py"
replace(name, 'DEVELOPER = "/Applications/Xcode_27.app/Contents/Developer"\n',
        'DEVELOPER = "/Applications/Xcode_27.app/Contents/Developer"\n' + toolchain_line + "\n",
        "add exact separate Application compiler selection")
old_controls = next(line for line in before[name].splitlines() if line.startswith("APPLICATION_CONTROLS = "))
replace(name, old_controls, "APPLICATION_CONTROLS = " + repr(app_controls), "two shared Application control pins")
replace(name, "def environment():\n", "def environment(*, defer_developer=False):\n    require(type(defer_developer) is bool, \"Explicit compiler-selection phase required\")\n",
        "host admission before authenticated compiler selection")
replace(name, "    developer = physical(Path(DEVELOPER), True)\n",
        "    developer = None if defer_developer else physical(Path(DEVELOPER), True)\n",
        "defer only developer directory observation")
replace(name, '"runnerTemp": str(temporary), "developerDir": str(developer),',
        '"runnerTemp": str(temporary), "developerDir": None if developer is None else str(developer),',
        "unbound developer cannot appear as a selected path")
binding = '''def bind_product_environment(context, request):
    """Choose only the authenticated product mode before any owned child starts."""
    require(context["developerDir"] is None, "Compiler selection may be bound only once")
    mode = request["productContract"]["app"].get("sourceMode", "packages-v1")
    require(mode in ("packages-v1", "application-v1")
            and request.get("sourceMode", "packages-v1") == mode,
            "Top-level and product compiler source modes differ")
    if mode == "application-v1":
        require(request.get("consumerToolchain") == APPLICATION_TOOLCHAIN,
                "The exact reviewed Application 27.2 compiler input is required")
        developer = physical(Path(APPLICATION_TOOLCHAIN["developerDir"]), True)
    else:
        require("consumerToolchain" not in request,
                "The original packages-v1 compiler selection cannot be replaced")
        developer = physical(Path(DEVELOPER), True)
    return {**context, "developerDir": str(developer), "sourceMode": mode}

'''
replace(name, "def application_control_rows(request):\n", binding + "def application_control_rows(request):\n",
        "explicit source-mode-bound environment admission")

name = "run_hosted_current_editor.py"
replace(name, "safe_environment, mac_memory, PREFIX, FLOOR, RESERVE, MIB, GIB, PROTECTED, application_control_rows)",
        "safe_environment, mac_memory, PREFIX, FLOOR, RESERVE, MIB, GIB, PROTECTED, application_control_rows,\n    bind_product_environment)",
        "import explicit compiler binding")
replace(name, "    context = environment()\n", "    context = environment(defer_developer=True)\n",
        "preserve hosted admission before the request-specific compiler selection", count=2)
replace(name, "    request, raw, _ = request_input(args.request, controls_source)\n",
        "    request, raw, _ = request_input(args.request, controls_source)\n    context = bind_product_environment(context, request)\n",
        "inspect request binds its authenticated compiler")
replace(name, "    request, request_raw, _ = request_input(args.request, controls_source)\n",
        "    request, request_raw, _ = request_input(args.request, controls_source)\n    context = bind_product_environment(context, request)\n",
        "runtime request binds compiler before capacity, files, or children")

name = "hosted_editor_runtime.py"
replace(name, "MIB, FLOOR, RESERVE, PROTECTED, DEVELOPER\n",
        "MIB, FLOOR, RESERVE, PROTECTED, DEVELOPER, APPLICATION_TOOLCHAIN\n", "import exact Application toolchain")
replace(name, '        self.environment["DEVELOPER_DIR"] = DEVELOPER\n', '''        mode = context.get("sourceMode", "packages-v1")
        require(mode in ("packages-v1", "application-v1"), "Explicit original product source mode required")
        developer = APPLICATION_TOOLCHAIN["developerDir"] if mode == "application-v1" else DEVELOPER
        require(context["developerDir"] == developer, "Owned command compiler selection differs from admission")
        self.environment["DEVELOPER_DIR"] = developer
''', "owned commands use only the authenticated mode-specific compiler")
replace(name, '    receipt, custody = current["receipt"], current["custody"]\n', '''    receipt, custody = current["receipt"], current["custody"]
    source_mode = current["contract"]["app"].get("sourceMode", "packages-v1")
    require(source_mode in ("packages-v1", "application-v1")
            and commands.original.context["sourceMode"] == source_mode,
            "The observed consumer compiler must match the admitted product mode")
    application_toolchain = None
    if source_mode == "application-v1":
        # The shared reader has already joined all ten original compiler queries.
        # This consumer compares its new queries to those retained exact originals.
        application_toolchain = custody.json(receipt["currentToolchain"], 65536)
        require(application_toolchain["sourceCommit"] == receipt["sourceCommit"]
                and application_toolchain["workflowRun"] == receipt["workflowRun"]
                and application_toolchain["workflowAttempt"] == receipt["workflowAttempt"]
                and application_toolchain["developerDir"] == commands.original.context["developerDir"]
                    == APPLICATION_TOOLCHAIN["developerDir"]
                and application_toolchain["xcode"] == receipt["toolchain"]["xcode"]
                    == APPLICATION_TOOLCHAIN["xcodeVersion"]
                and application_toolchain["swift"] == receipt["toolchain"]["swift"]
                    == APPLICATION_TOOLCHAIN["swiftVersion"],
                "Current Application compiler observation differs from the admitted original")
''', "retain actual Application compiler source/run/original reference")
old = '''            require(data.decode().strip() == receipt["toolchain"]["xcode"].strip()
                    == "Xcode 27.0\\nBuild version 27A266a", "Actual current Xcode identity differs")
'''
new = '''            if source_mode == "application-v1":
                require(data.decode().strip() == application_toolchain["xcode"]
                        == APPLICATION_TOOLCHAIN["xcodeVersion"], "Actual Application Xcode identity differs")
            else:
''' + "".join("    " + line for line in old.splitlines(keepends=True))
replace(name, old, new, "separate current Application Xcode equality; original package equality remains")
old = '''            require(isinstance(info.get("DTSDKBuild"), str) and info["DTSDKBuild"]
                    and info.get("DTSDKName") == "iphonesimulator27.0"
                    and info.get("DTXcodeBuild") == "27A266a"
                    and data.decode().strip() == info["DTSDKBuild"],
                    "Actual SDK must match the original compiled App Info.plist")
'''
new = '''            if source_mode == "application-v1":
                sdk = application_toolchain["sdk"]
                require(sdk["selector"] == "iphonesimulator" and sdk["physicalPathInSelectedDeveloper"] is True
                        and re.fullmatch(r"27(?:\\.[0-9]+){1,2}", sdk["version"])
                        and isinstance(sdk["buildVersion"], str) and sdk["buildVersion"]
                        and info.get("DTSDKName") == "iphonesimulator" + sdk["version"]
                        and info.get("DTXcodeBuild") == "27B52"
                        and data.decode().strip() == info.get("DTSDKBuild") == sdk["buildVersion"],
                        "Live SDK must match the whole actual Application SDK and App Info.plist")
            else:
''' + "".join("    " + line for line in old.splitlines(keepends=True))
replace(name, old, new, "actual Application SDK origin/live build/plist join without runtime inference")
replace(name, '    observed = []\n    original_rows = receipt["commands"]\n', '''    observed = []
    if application_toolchain is not None:
        observed.append({"role": "producer-application-toolchain", "origin": receipt["currentToolchain"],
                         "sdk": application_toolchain["sdk"], "historicalTypecheckRecredited": False})
    original_rows = receipt["commands"]
''', "retain distinct producer toolchain observation")

# The startup inverse admits exactly UI02. It never mutates the current source,
# copies old Swift into the fixture, or silently changes the legacy witness set.
ui02 = json.loads((ROOT.parent / "ui02-content-alignment-prepared1/full-source-inverse.json").read_text())
stage = next(row for row in ui02["pairs"] if row["path"].endswith("PinkhaStage1AcceptanceUITests.swift"))
assert stage["before"]["gitBlob"] == "9e1766d81529f1716f13ffb8a5f146dc4ade8e43"
assert stage["after"]["gitBlob"] == "8f1c652879662a21f8f2f275830a499afb133c09"
assert len(stage["operations"]) == 11
inverse_rows = [(row["afterByteStart"], row["after"].encode(), row["before"].encode()) for row in stage["operations"]]
restored = stage["afterText"].encode()
for offset, selected, original in reversed(inverse_rows):
    assert restored[offset:offset + len(selected)] == selected
    restored = restored[:offset] + original + restored[offset + len(selected):]
assert restored == stage["beforeText"].encode() and ref(restored) == stage["before"]
name = "hosted_editor_startup.py"
constants = ("APPLICATION_SOURCE_COMMIT = None\nAPPLICATION_STAGE1_PATH = " + repr(stage["path"]) + "\n"
    + "APPLICATION_STAGE1_INVERSE = (\n" + "".join("    " + repr(row) + ",\n" for row in inverse_rows) + ")\n")
replace(name, "LANES = {\n", constants + "LANES = {\n", "exact UI02 whole-source inverse and initially unbound Application origin")
helper = '''def bind_application_source(source_commit):
    """One actual admitted Application origin in this isolated startup namespace."""
    global APPLICATION_SOURCE_COMMIT
    require(APPLICATION_SOURCE_COMMIT is None
            and re.fullmatch(r"[0-9a-f]{40}", source_commit or "") is not None,
            "Application startup source may be bound only once to its actual commit")
    APPLICATION_SOURCE_COMMIT = source_commit


def application_stage1_inverse(raw):
    """Reconstruct only the exact UI02 predecessor in memory for old preservation checks."""
    require(APPLICATION_SOURCE_COMMIT is not None and len(raw) == 104568
            and sha(raw) == "4a88371fc0f14ac24b55cbf7270a227434385468abca6d8b235cdd17cc38dd1f",
            "Whole current UI02 Stage1 source is required")
    restored = raw
    for offset, selected, original in reversed(APPLICATION_STAGE1_INVERSE):
        require(restored[offset:offset + len(selected)] == selected, "Literal UI02 inverse span differs")
        restored = restored[:offset] + original + restored[offset + len(selected):]
    require(len(restored) == 103720
            and sha(restored) == "c1e37371ce061cfec1ec6d30fc2f55a0df0e477f9727ffd96d635f46e91e0906",
            "Whole original Stage1 source was not restored")
    return restored, {"sourceCommit": APPLICATION_SOURCE_COMMIT, "path": APPLICATION_STAGE1_PATH,
        "selectedBytes": len(raw), "selectedSHA256": sha(raw), "originalBytes": len(restored),
        "originalSHA256": sha(restored), "exactInverseSpans": 11,
        "originalWholeInverseGitBlob": "64b299fd2377e9051277e9e2e3c1ad9f7a89fc4c",
        "reconstructedOnlyInMemory": True, "sourceModified": False, "testsExecuted": 0}


'''
replace(name, "def reviewed_original_ui_inverse(app):\n", helper + "def reviewed_original_ui_inverse(app):\n",
        "explicit admitted Application-only UI02 inverse")
replace(name, '    stage1 = (app / "PinkhaStage1Acceptance/Tests/PinkhaStage1AcceptanceUITests.swift").read_bytes()\n',
        '    stage1 = (app / "PinkhaStage1Acceptance/Tests/PinkhaStage1AcceptanceUITests.swift").read_bytes()\n'
        '    application_inverse = None\n'
        '    if APPLICATION_SOURCE_COMMIT is not None:\n'
        '        stage1, application_inverse = application_stage1_inverse(stage1)\n',
        "preserve old whole prefix/suffix predicates after the exact current inverse")
replace(name, '            "sourceOnly": True, "testsExecuted": 0}\n\n\ndef reviewed_ui_sources',
        '            "sourceOnly": True, "testsExecuted": 0,\n'
        '            **({"currentApplicationStage1": application_inverse} if application_inverse is not None else {})}\n\n\ndef reviewed_ui_sources',
        "retained current lineage is distinct from the original preservation proof")
replace(name, '    for relative, expected in UI_SOURCE_HASHES.items():\n', '''    source_hashes = UI_SOURCE_HASHES
    if APPLICATION_SOURCE_COMMIT is not None:
        require(APPLICATION_SOURCE_COMMIT == source_commit, "Startup and admitted Application sources differ")
        source_hashes = {**UI_SOURCE_HASHES, APPLICATION_STAGE1_PATH:
            "4a88371fc0f14ac24b55cbf7270a227434385468abca6d8b235cdd17cc38dd1f"}
    for relative, expected in source_hashes.items():
''', "exact current Application Stage1 witness; legacy hash map remains whole")
replace(name, 'return {"source_commit": source_commit, "source_hashes": UI_SOURCE_HASHES, "tests_executed": 0,',
        'return {"source_commit": source_commit, "source_hashes": source_hashes, "tests_executed": 0,',
        "return literal current source witnesses")

startup_ref = ref(after[name])
name = "hosted_editor_profile.py"
replace(name, "        originals.install_runtime(commands, products)\n", '''        originals.install_runtime(commands, products)
        source_mode = current["contract"]["app"].get("sourceMode", "packages-v1")
        require(source_mode in ("packages-v1", "application-v1")
                and hosted_context["sourceMode"] == source_mode,
                "Startup source mode must match the already admitted product")
        if source_mode == "application-v1":
            originals.startup_profile.bind_application_source(current["receipt"]["sourceCommit"])
''', "bind UI02 startup only from the actual admitted Application")
replace(name, '"hostedStartupProfileSHA256": "65d0f8d37dbbb9f173dbb84f9718704125c18985001f242da2d9f3eb65c32fbe",',
        '"hostedStartupProfileSHA256": "' + startup_ref["sha256"] + '",', "whole startup source identity follower")

name = "external_sources.json"
value = json.loads(before[name])
value["files"]["hosted_editor_startup.py"] = startup_ref
json_update(name, value)
name = "hosted_editor_originals.py"
replace(name, "e9ac649711c3abb8961038d52a7a45e069bfaa712aee6131c7ae3dd99eb9e81f",
        ref(after["external_sources.json"])["sha256"], "exact one-row external startup manifest follower")

name = "current_editor_admission.py"
replace(name, 'APPLICATION_ADMISSION_SHA = "65ef57a32d07444c341679ff64cd0b0c99c843206d9a9b2b4bf9f46875caa023"',
        'APPLICATION_ADMISSION_SHA = "' + ref(application_reader)["sha256"] + '"\n' + toolchain_line + "\n"
        + next(line for line in mounted.splitlines() if line.startswith("HISTORICAL_SWIFT = ")),
        "exact shared Application 27.2 reader and distinct historical generator identity")
old = '''    require(gen["generationOrigin"] == phase["generationOrigin"] == admission["generationOrigin"]
            and gen["completedGeneration"] == phase["completedGeneration"]
            and gen["sourceManifestSHA256"] == phase["sourceManifestSHA256"] == job["sourceManifestSHA256"] == NATIVE_SHA
            and gen["toolchain"]["xcode"].strip() == receipt["toolchain"]["xcode"].strip()
            and gen["toolchain"]["swift"] == receipt["toolchain"]["swift"],
            "Genuine generation/typecheck/App compiler identity differs")
'''
branch = (ROOT / "dependencies/application-native-branch.original.txt").read_text()
assert branch.startswith('    if contract["app"].get("sourceMode") == "application-v1":\n')
replace(name, old, branch if branch.endswith("\n") else branch + "\n",
        "verbatim Apple-reviewed Application native/generator provenance branch")

# Keep the two distinct legacy/Application requests inactive and preserve every
# selector, fixture, budget, runtime, allocation and original-product binding.
for name in ("requests/current-editor.inactive.json", "requests/current-editor.application.inactive.json"):
    value = json.loads(before[name])
    assert value["ready"] is False and value["rootWindow"] is None
    for control in value["controlFiles"]:
        if control in after:
            value["controlFiles"][control] = ref(after[control])
    if name.endswith("current-editor.application.inactive.json"):
        value["applicationControlFiles"] = app_controls
        for key, path in (("application", "Tools/PinkhaHostedMiniApps/application_product_admission.py"),
                          ("applicationStageCustody", "Tools/PinkhaHostedMiniApps/application_stage_custody.py")):
            value["productContract"]["controls"]["sourceAdmissions"][key].update(app_controls[path])
        app = value["productContract"]["app"]
        app["builderSource"].update(bytes=87363,
            sha256="e11d86e69b302acbe798190ae9437e9cdf3aeaaa4721681ed1898673c0d9d6b8",
            gitBlob="6dfcc96ff0ceeb2650a96f664fd60695f04e81c9")
        app["inputReaderSource"].update(repositoryPath="Tools/PinkhaHostedAcceptance/application_current_inputs.py",
            bytes=83768, sha256="9c18eeb54afc0c24023c803ac2f4269560685dedc7798d66f0c212e7ec3d28fc",
            gitBlob="ff2a763cb5380af894a8e3543e4a09522388c17e")
        value["consumerToolchain"] = toolchain
        value["toolchain272SourceProposal"] = {
            "editorBeforeimageCommit": BASE, "sharedApplicationReader": ref(application_reader),
            "stageCustodyReader": ref(application_stage), "nativeAndGeneratedSource": ref(branch),
            "historicalGenerationAndTypecheck": "SOURCE_PROVENANCE_REUSED",
            "actualCurrentToolchainRequired": "Whole same-run receipt.currentToolchain and ten original closed queries",
            "runtimeSelection": "Original explicit iOS 27.0; actual availability remains mandatory and is not inferred from the SDK",
            "ui02OriginalInverseGitBlob": "64b299fd2377e9051277e9e2e3c1ad9f7a89fc4c",
            "actualProductOrRuntimeClaimed": False,
        }
    json_update(name, value)

def operations(old, new):
    a, b = old.splitlines(keepends=True), new.splitlines(keepends=True)
    result = []
    for tag, a0, a1, b0, b1 in difflib.SequenceMatcher(None, a, b, autojunk=False).get_opcodes():
        if tag == "equal":
            continue
        result.append({"beforeByteStart": len("".join(a[:a0]).encode()),
                       "afterByteStart": len("".join(b[:b0]).encode()),
                       "beforeLines": [a0 + 1, a1], "afterLines": [b0 + 1, b1],
                       "before": "".join(a[a0:a1]), "after": "".join(b[b0:b1])})
    forward = old.encode()
    for row in reversed(result):
        offset, left, right = row["beforeByteStart"], row["before"].encode(), row["after"].encode()
        assert forward[offset:offset + len(left)] == left
        forward = forward[:offset] + right + forward[offset + len(left):]
    assert forward == new.encode()
    reverse = new.encode()
    for row in reversed(result):
        offset, left, right = row["afterByteStart"], row["before"].encode(), row["after"].encode()
        assert reverse[offset:offset + len(right)] == right
        reverse = reverse[:offset] + left + reverse[offset + len(right):]
    assert reverse == old.encode()
    return result

pairs, rows = [], []
for name in sorted(before):
    assert after[name] != before[name], name
    target = AFTER / name
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(after[name])
    ops = operations(before[name], after[name])
    pairs.append({"path": PREFIX + "/" + name, "modeBefore": "100644", "modeAfter": "100644",
                  "before": ref(before[name]), "after": ref(after[name]),
                  "beforeText": before[name], "afterText": after[name], "operations": ops,
                  "wholeForwardEqualsAfter": True, "wholeInverseEqualsBefore": True})
    rows.append({"path": PREFIX + "/" + name, "mode": "100644", **ref(after[name]), "operation": "M"})

inverse = {"schema": "pinkha-editor-application272-whole-source-inverse-v1",
    "repository": "davidpovarsky/anytype-swift", "baseCommit": BASE,
    "pairs": pairs, "pairCount": len(pairs), "spliceCount": sum(len(r["operations"]) for r in pairs),
    "completeBodiesIncluded": True, "allWholeForwardsAndInverses": True,
    "candidateControlsImportedOrExecuted": False, "sourceExecution": "NOT_RUN"}
(ROOT / "full-source-inverse.json").write_text(json.dumps(inverse, indent=2) + "\n")
(ROOT / "selected-tree-elements.json").write_text(json.dumps(rows, indent=2) + "\n")
(ROOT / "derivation-operations.json").write_text(json.dumps(changes, indent=2) + "\n")
(ROOT / "ui02-stage1-inverse.original.json").write_text(json.dumps({k: stage[k] for k in ("path", "before", "after", "operations")}, indent=2) + "\n")

print(json.dumps({"status": "WHOLE_TEXT_FORWARD_AND_INVERSE_PASS_NOT_RUNTIME",
    "paths": len(rows), "splices": inverse["spliceCount"], "rows": rows}, indent=2))
