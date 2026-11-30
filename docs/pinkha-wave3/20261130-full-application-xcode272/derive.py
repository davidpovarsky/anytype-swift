#!/usr/bin/env python3
"""Create inactive source successors; never import or run a producer."""
from pathlib import Path
import ast
import hashlib
import json

ROOT = Path(__file__).resolve().parent
BEFORE = ROOT / "before"
AFTER = ROOT / "after"
PAIRS = []

def identity(raw):
    return {"bytes": len(raw), "sha256": hashlib.sha256(raw).hexdigest(),
            "gitBlob": hashlib.sha1(b"blob " + str(len(raw)).encode() + b"\0" + raw).hexdigest()}

def save(path, raw):
    path.parent.mkdir(parents=True, exist_ok=True)
    if path.exists():
        assert path.read_bytes() == raw, str(path)
    else:
        with path.open("xb") as stream:
            stream.write(raw)

def derive(source, target, operations, *, addition=False):
    old = (BEFORE / source).read_bytes()
    new = old
    steps = []
    for label, before, after in operations:
        before, after = before.encode(), after.encode()
        assert before != after and new.count(before) == 1, (target, label, new.count(before))
        offset = new.index(before)
        new = new[:offset] + after + new[offset + len(before):]
        steps.append({"label": label, "offset": offset,
                      "before": before.decode(), "after": after.decode()})
    restored = new
    for row in reversed(steps):
        offset = row["offset"]
        a, b = row["after"].encode(), row["before"].encode()
        assert restored[offset:offset + len(a)] == a
        restored = restored[:offset] + b + restored[offset + len(a):]
    assert restored == old
    save(AFTER / target, new)
    PAIRS.append({"basisPath": source, "targetPath": target,
                  "publication": "add-derived-file-retain-basis" if addition else "modify-existing-file",
                  "mode": "100644", "before": identity(old), "after": identity(new),
                  "operations": steps, "forwardAndInverseWholeBytes": True})
    return old, new

SWIFT_27 = (ROOT.parent / "full-application-original-custody-2/critical-originals/commands/swift-version/original.log").read_text()
SWIFT_272 = (ROOT / "evidence/swift642.original").read_text()
XCODE_272 = (ROOT / "evidence/xcode272.original").read_text().strip()
assert XCODE_272 == "Xcode 27.2\nBuild version 27B52"
assert hashlib.sha256(SWIFT_272.encode()).hexdigest() == "448e3f9c46706640fe62ea0140ecfccbb330baba2076b2916c0423af9642ee06"
assert "swiftlang-6.4.0.34.1" in SWIFT_27
TOOLCHAIN = {
    "developerDir": "/Applications/Xcode_27.2.app/Contents/Developer",
    "xcodeVersion": XCODE_272,
    "swiftVersion": SWIFT_272,
    "swiftCompilerVersion": SWIFT_272,
    "sdkSelector": "iphonesimulator",
}

original_gate = '''    require(receipt["toolchain"]["xcode"].strip() == "Xcode 27.0\\nBuild version 27A266a"
            and receipt["toolchain"]["swift"] == current_swift
            and receipt["hostedToolchainRelocation"]["compilerIdentityExact"] is True
            and receipt["hostedToolchainRelocation"]["moduleIdentityRewritten"] is False,
            "Actual App toolchain must match the genuine generation compiler")
'''
new_gate = '''    # This is a source-provenance transfer, not reuse of a 27.0 binary module
    # or a claim that the old 692-file typecheck accepted the new compiler.
    require(receipt["toolchain"]["xcode"].strip() == "Xcode 27.0\\nBuild version 27A266a"
            and receipt["toolchain"]["swift"] == HISTORICAL_SWIFT
            and receipt["hostedToolchainRelocation"]["compilerIdentityExact"] is True
            and receipt["hostedToolchainRelocation"]["moduleIdentityRewritten"] is False,
            "Whole historical 27.0 generation/typecheck compiler identity required")
    consumer_path = Path(current_toolchain["path"])
    require(consumer_path == EVIDENCE / "application-toolchain.json",
            "This Application run's literal toolchain observation path required")
    consumer_raw = API["read_regular"](consumer_path, 65536)
    body_matches(consumer_raw, current_toolchain)
    consumer = decoded(consumer_raw)
    require(consumer["schema"] == "pinkha-actual-application-toolchain-v1"
            and consumer["status"] == "PASS_ACTUAL_SELECTED_TOOLCHAIN_NOT_COMPILATION"
            and consumer["sourceCommit"] == snapshot["commit"]
            and consumer["developerDir"] == "/Applications/Xcode_27.2.app/Contents/Developer"
            and consumer["xcode"] == "Xcode 27.2\\nBuild version 27B52"
            and consumer["swift"] == consumer["swiftc"] == current_swift == APPLICATION_SWIFT
            and consumer["physicalToolsInSelectedDeveloper"] is True
            and consumer["sdk"]["selector"] == "iphonesimulator"
            and consumer["sdk"]["physicalPathInSelectedDeveloper"] is True
            and consumer["compilerInvocations"] == 0
            and consumer["generationInvocations"] == 0,
            "Independent exact 27.2 Application compiler identity required")
'''
helper_ops = [
    ("separate-explicit-historical-and-consumer-swift-identities", 'SWIFT_LABELS = (',
     'HISTORICAL_SWIFT = ' + repr(SWIFT_27) + '\nAPPLICATION_SWIFT = ' + repr(SWIFT_272) + '\nSWIFT_LABELS = ('),
    ("application-only-toolchain-observation-argument",
     'def admit_generated_swift(path, owner_path, origin, owner_origin, manifest_raw, runtime, snapshot, current_swift):',
     'def admit_generated_swift(path, owner_path, origin, owner_origin, manifest_raw, runtime, snapshot, current_swift, *, current_toolchain):'),
    ("explicit-source-transfer-original-toolchain-preserved", original_gate, new_gate),
    ("source-provenance-not-new-compiler-acceptance", '''        "allOriginalGeneratorRowsRetained": True, "sourceModifiedByThisReader": False,
''', '''        "compilerScope": {
            "historicalGenerationAndTypecheck": {
                "status": "SOURCE_PROVENANCE_REUSED",
                "toolchain": receipt["toolchain"], "typecheckRunId": origin["runId"],
                "acceptanceOnConsumerCompilerClaimed": False,
            },
            "currentApplicationCompiler": {
                "status": "IDENTITY_OBSERVED_FULL_APP_COMPILATION_PENDING",
                "observation": current_toolchain,
                "generatedSourceBytesAndDependenciesChanged": False,
                "historicalTypecheckRecredited": False,
                "generatorInvocations": 0,
            },
        },
        "allOriginalGeneratorRowsRetained": True, "sourceModifiedByThisReader": False,
'''),
]
helper_old, helper_new = derive(
    "Tools/PinkhaHostedAcceptance/current_inputs.py",
    "Tools/PinkhaHostedAcceptance/application_current_inputs.py", helper_ops, addition=True)
HELPER_SHA = identity(helper_new)["sha256"]

observation_function = '''def observe_application_toolchain(expected):
    """Observe one selected installed Xcode; no aliases or global selection writes."""
    require(expected == APPLICATION_TOOLCHAIN,
            "Explicit reviewed Application 27.2 toolchain request required")
    developer = Path(expected["developerDir"])
    require(os.environ.get("DEVELOPER_DIR") == str(developer)
            and ENV["DEVELOPER_DIR"] == str(developer)
            and developer.is_dir(), "Parent and child must select the installed 27.2 developer directory")
    developer_physical = developer.resolve(strict=True)
    require(developer_physical.is_dir(), "Selected physical developer directory absent")
    version = text_command("xcode-version", ["xcodebuild", "-version"]).strip()
    require(version == expected["xcodeVersion"], "Exact actual Xcode27.2/27B52 required")
    sdks = text_command("xcode-sdks", ["xcodebuild", "-showsdks"])
    swift = text_command("swift-version", ["swift", "--version"])
    swiftc = text_command("swiftc-version", ["xcrun", "swiftc", "--version"])
    require(swift == expected["swiftVersion"] and swiftc == expected["swiftCompilerVersion"]
            and swift == swiftc, "Exact independently observed Swift6.4.2 identities required")
    tool_suffixes = {
        "xcodebuild": "usr/bin/xcodebuild",
        "swift": "Toolchains/XcodeDefault.xctoolchain/usr/bin/swift",
        "swiftc": "Toolchains/XcodeDefault.xctoolchain/usr/bin/swiftc",
    }
    tools = {}
    for name, suffix in tool_suffixes.items():
        output = text_command("selected-tool-" + name, ["xcrun", "--find", name]).strip()
        require(output and "\\n" not in output and len(output) <= 4096,
                "One bounded selected tool path required")
        actual = Path(output)
        expected_path = developer / suffix
        physical_path = actual.resolve(strict=True)
        require(actual.is_absolute() and physical_path == expected_path.resolve(strict=True)
                and physical_path.is_relative_to(developer_physical)
                and physical_path.is_file() and os.access(physical_path, os.X_OK),
                "Selected tool belongs to a different physical Xcode: " + name)
        metadata = physical_path.stat()
        tools[name] = {
            "xcrunPath": output, "selectedPath": str(expected_path), "physicalPath": str(physical_path),
            "metadata": {key: str(getattr(metadata, key)) for key in (
                "st_dev", "st_ino", "st_size", "st_mode", "st_uid", "st_gid", "st_nlink",
                "st_mtime_ns", "st_ctime_ns")},
        }
    sdk_path_text = text_command("selected-simulator-sdk-path", [
        "xcrun", "--sdk", "iphonesimulator", "--show-sdk-path"]).strip()
    sdk_version = text_command("selected-simulator-sdk-version", [
        "xcrun", "--sdk", "iphonesimulator", "--show-sdk-version"]).strip()
    sdk_build = text_command("selected-simulator-sdk-build", [
        "xcrun", "--sdk", "iphonesimulator", "--show-sdk-build-version"]).strip()
    require(re.fullmatch(r"27(?:\\.[0-9]+){1,2}", sdk_version) is not None
            and re.fullmatch(r"[A-Za-z0-9.]{1,128}", sdk_build) is not None
            and sdk_path_text and "\\n" not in sdk_path_text and len(sdk_path_text) <= 4096,
            "Actual selected simulator SDK identity required")
    sdk_path = Path(sdk_path_text)
    sdk_physical = sdk_path.resolve(strict=True)
    sdk_parent = (developer / "Platforms/iPhoneSimulator.platform/Developer/SDKs").resolve(strict=True)
    require(sdk_path.is_absolute() and sdk_physical.is_dir()
            and sdk_parent.is_relative_to(developer_physical)
            and sdk_physical.parent == sdk_parent
            and sdk_physical.name in ("iPhoneSimulator.sdk", "iPhoneSimulator" + sdk_version + ".sdk")
            and re.search(r"(?m)\\s-sdk\\s+iphonesimulator" + re.escape(sdk_version) + r"\\s*$", sdks),
            "Actual SDK path/version must belong to the selected Xcode and its original SDK listing")
    for row in tools.values():
        actual = Path(row["xcrunPath"])
        physical_path = actual.resolve(strict=True)
        require(str(physical_path) == row["physicalPath"] and all(
            str(getattr(physical_path.stat(), key)) == value for key, value in row["metadata"].items()),
            "Selected physical tool changed during identity observation")
    require(developer.resolve(strict=True) == developer_physical
            and sdk_path.resolve(strict=True) == sdk_physical,
            "Selected developer or SDK physical identity changed during observation")
    labels = ("xcode-version", "xcode-sdks", "swift-version", "swiftc-version",
              "selected-tool-xcodebuild", "selected-tool-swift", "selected-tool-swiftc",
              "selected-simulator-sdk-path", "selected-simulator-sdk-version", "selected-simulator-sdk-build")
    commands = {label: {name: file_ref(EVIDENCE / "commands" / label / filename)
                       for name, filename in (("command", "command.json"), ("result", "result.json"),
                                              ("processExit", "process-exit.json"), ("log", "original.log"))}
                for label in labels}
    observed = {
        "schema": "pinkha-actual-application-toolchain-v1",
        "status": "PASS_ACTUAL_SELECTED_TOOLCHAIN_NOT_COMPILATION",
        "sourceCommit": EXPECTED, "workflowRun": os.environ["GITHUB_RUN_ID"],
        "workflowAttempt": os.environ["GITHUB_RUN_ATTEMPT"],
        "developerDir": str(developer), "physicalDeveloperDir": str(developer_physical),
        "parentDeveloperDir": os.environ["DEVELOPER_DIR"], "childDeveloperDir": ENV["DEVELOPER_DIR"],
        "xcode": version, "swift": swift, "swiftc": swiftc, "tools": tools,
        "physicalToolsInSelectedDeveloper": True,
        "sdk": {"selector": "iphonesimulator", "path": sdk_path_text, "physicalPath": str(sdk_physical),
                "version": sdk_version, "buildVersion": sdk_build, "physicalPathInSelectedDeveloper": True},
        "commands": commands, "compilerInvocations": 0, "generationInvocations": 0,
        "sourceModified": False, "xcodeAliasesCreated": False, "globalSelectionChanged": False,
        "historical27_0AcceptanceRecredited": False,
    }
    return observed, write(EVIDENCE / "application-toolchain.json", observed)


'''
caller_ops = [
    ("separate-Application-current-input-reader-hash",
     'CURRENT_INPUT_HELPER_SHA = "db63f0e3aa0baab5ed0f2c0fc58aad1b0824e31814861bfcf98eec47c868634d"',
     'CURRENT_INPUT_HELPER_SHA = "' + HELPER_SHA + '"'),
    ("explicit-selected-toolchain-data", 'SDK_IMPORTER_SHA = ',
     'APPLICATION_TOOLCHAIN = ' + repr(TOOLCHAIN) + '\nSDK_IMPORTER_SHA = '),
    ("retain-legacy-reader-and-pin-Application-reader",
     '        "Tools/PinkhaHostedAcceptance/current_inputs.py": CURRENT_INPUT_HELPER_SHA,',
     '        "Tools/PinkhaHostedAcceptance/current_inputs.py": "db63f0e3aa0baab5ed0f2c0fc58aad1b0824e31814861bfcf98eec47c868634d",\n'
     '        "Tools/PinkhaHostedAcceptance/application_current_inputs.py": CURRENT_INPUT_HELPER_SHA,'),
    ("load-separate-Application-reader",
     '    helper = SOURCE / "Tools/PinkhaHostedAcceptance/current_inputs.py"',
     '    helper = SOURCE / "Tools/PinkhaHostedAcceptance/application_current_inputs.py"'),
    ("bounded-actual-selected-toolchain-observation", '\ndef main():\n', '\n' + observation_function + 'def main():\n'),
    ("closed-request-explicit-toolchain-field",
     '                             "sourceMode", "appBuildAccepted", "releaseAccepted"}',
     '                             "sourceMode", "appBuildAccepted", "releaseAccepted", "toolchain"}'),
    ("parent-and-child-explicit-27.2-selection",
     '    ENV = dict(os.environ, DEVELOPER_DIR="/Applications/Xcode_27.app/Contents/Developer",',
     '    require(request["toolchain"] == APPLICATION_TOOLCHAIN\n'
     '            and os.environ.get("DEVELOPER_DIR") == APPLICATION_TOOLCHAIN["developerDir"],\n'
     '            "Explicit request and parent environment must select reviewed Xcode27.2")\n'
     '    ENV = dict(os.environ, DEVELOPER_DIR=APPLICATION_TOOLCHAIN["developerDir"],'),
    ("original-identity-queries-plus-physical-SDK-joins",
     '    version = text_command("xcode-version", ["xcodebuild", "-version"]).strip()\n'
     '    require(version == "Xcode 27.0\\nBuild version 27A266a", "Exact Xcode27A266a required")\n'
     '    text_command("xcode-sdks", ["xcodebuild", "-showsdks"])\n'
     '    actual_swift_version = text_command("swift-version", ["swift", "--version"])\n',
     '    observed_toolchain, toolchain_ref = observe_application_toolchain(request["toolchain"])\n'
     '    version, actual_swift_version = observed_toolchain["xcode"], observed_toolchain["swift"]\n'),
    ("bind-literal-current-toolchain-observation-to-source-transfer",
     '        read_regular(SOURCE / CURRENT_MANIFEST_PATH), runtime, before, actual_swift_version)',
     '        read_regular(SOURCE / CURRENT_MANIFEST_PATH), runtime, before, actual_swift_version,\n'
     '        current_toolchain=toolchain_ref)'),
    ("retain-current-toolchain-proof-on-success",
     '        "toolchain": {"xcode": version, "swift": actual_swift_version},',
     '        "toolchain": {"xcode": version, "swift": actual_swift_version},\n'
     '        "currentToolchain": toolchain_ref,'),
]
caller_old, caller_new = derive("Tools/PinkhaHostedAcceptance/build_application.py",
                                "Tools/PinkhaHostedAcceptance/build_application.py", caller_ops)
workflow_old, workflow_new = derive(".github/workflows/pinkha-application-build.yml",
                                    ".github/workflows/pinkha-application-build.yml", [
    ("same-workflow-explicit-parent-27.2",
     '          DEVELOPER_DIR: /Applications/Xcode_27.app/Contents/Developer',
     '          DEVELOPER_DIR: /Applications/Xcode_27.2.app/Contents/Developer')])

request_path = "Tools/PinkhaHostedAcceptance/application-request.json"
request_old = (BEFORE / request_path).read_bytes()
original_request = json.loads(request_old)
request = json.loads(request_old)
request["readyForBuild"] = False
request["toolchain"] = TOOLCHAIN
request_new = (json.dumps(request, indent=2) + "\n").encode()
save(AFTER / request_path, request_new)
PAIRS.append({"basisPath": request_path, "targetPath": request_path, "mode": "100644",
              "publication": "modify-existing-file", "before": identity(request_old), "after": identity(request_new),
              "typedOperations": [
                  {"path": ["readyForBuild"], "before": True, "after": False},
                  {"path": ["toolchain"], "beforeAbsent": True, "after": TOOLCHAIN}],
              "wholeOriginalUTF8": request_old.decode(), "wholeAfterUTF8": request_new.decode(),
              "forwardAndInverseWholeBytes": True})
restored_request = json.loads(request_new)
restored_request["readyForBuild"] = True
del restored_request["toolchain"]
assert restored_request == original_request
assert (json.dumps(restored_request, indent=2) + "\n").encode() == request_old

def declarations(raw):
    lines = raw.decode().splitlines(keepends=True)
    return {node.name: ''.join(lines[node.lineno - 1:node.end_lineno]).encode()
            for node in ast.parse(raw).body if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef))}

old_caller, new_caller = declarations(caller_old), declarations(caller_new)
old_helper, new_helper = declarations(helper_old), declarations(helper_new)
caller_changed = sorted(name for name in old_caller if old_caller[name] != new_caller[name])
helper_changed = sorted(name for name in old_helper if old_helper[name] != new_helper[name])
assert caller_changed == ['load_current_input_reader', 'main', 'verify_source_contract']
assert helper_changed == ['admit_generated_swift']
assert set(new_caller) - set(old_caller) == {'observe_application_toolchain'}
assert set(new_helper) == set(old_helper)
assert (BEFORE / 'Tools/PinkhaHostedAcceptance/current_inputs.py').read_bytes() == helper_old
for name in ('run', 'group_absent', 'terminate_owned', 'remaining', 'source_state', 'a2ui_schema_plugin_approval'):
    assert old_caller[name] == new_caller[name], name

proof = {
    "schema": "pinkha-application27.2-source-successor-proof-v1", "status": "PASS_SOURCE_ONLY_NOT_RUN",
    "basisCommit": "e8d6a83ef292b31a9f3c5de7efff3bbb87860393",
    "originalFailedAppRun": "46437443045", "selectedSDK": "9e35545895e5da16fc7f8e961ee6d42cc75e2140",
    "changedExistingCallerDeclarations": caller_changed,
    "wholeUnchangedCallerDeclarations": sorted(name for name in old_caller if name not in caller_changed),
    "changedDerivedHelperDeclarations": helper_changed,
    "wholeUnchangedDerivedHelperDeclarations": sorted(name for name in old_helper if name not in helper_changed),
    "historicalHelperFileRemainsExact": identity(helper_old),
    "originalGeneratedSwiftEqualityPredicate": original_gate,
    "historicalSwift": SWIFT_27, "selectedToolchain": TOOLCHAIN,
    "historicalTypecheckAcceptanceOn27_2": False,
    "newCompilerAcceptance": "PENDING_GENUINE_FULL_APP_COMPILATION",
    "independentIdentityQueriesAdded": 7, "queryTimeoutSecondsEach": 60,
    "maximumAdditionalIdentityQuerySecondsInsideUnchangedOverallBudget": 420,
    "overallSeconds": 20400, "workflowSeconds": 21600, "coldAllowanceBytes": 30 * 1024**3,
    "liveFloorBytes": 2 * 1024**3, "concurrentReserveBytes": 512 * 1024**2,
    "nativeArchiveRebuilds": 0, "sourceGenerationReplays": 0, "testsExecuted": 0,
    "sourceImportsExecuted": 0, "workflowsDispatched": 0,
    "existingApplicationInputsUnchanged": identity((BEFORE / 'Tools/PinkhaHostedAcceptance/application-inputs.json').read_bytes()),
    "requestModuleTreesUnchangedPendingRootHE18UI02Followers": request['moduleTrees'],
    "futureSDKVersion": "FRESH_ORIGINAL_XCRUN_OBSERVATION_JOINED_TO_SELECTED_PHYSICAL_XCODE_AND_SHOWSDKS",
    "noXcodeAppAliasRequiredByThisApplicationCaller": True,
    "currentConsumerFollowers": "SEPARATE_PENDING_LITERAL_27.2_SOURCE_REVIEW",
}
save(ROOT / 'source-proof.json', (json.dumps(proof, indent=2, sort_keys=True) + '\n').encode())
save(ROOT / 'whole-source-inverse.json', (json.dumps({"schema": "pinkha-whole-source-inverse-v1", "pairs": PAIRS}, indent=2, sort_keys=True) + '\n').encode())
print(json.dumps({"status": proof['status'], "pairs": len(PAIRS),
                  "literalOperations": sum(len(row.get('operations', [])) for row in PAIRS),
                  "typedOperations": 2, "after": {row['targetPath']: row['after'] for row in PAIRS},
                  "wholeCallerDeclarations": len(proof['wholeUnchangedCallerDeclarations']),
                  "wholeHelperDeclarations": len(proof['wholeUnchangedDerivedHelperDeclarations'])}, indent=2))
