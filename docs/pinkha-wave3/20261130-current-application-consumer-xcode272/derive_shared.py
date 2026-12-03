#!/usr/bin/env python3
"""Derive explicit Application 27.2 source readers; execute no candidate code."""
from pathlib import Path
import ast
import hashlib
import json

ROOT = Path(__file__).resolve().parent
APP_ROOT = ROOT.parent / 'full-application-xcode272-prepared1'
BEFORE, AFTER = ROOT / 'before', ROOT / 'after'
PAIRS = []

def identity(raw):
    return {'bytes': len(raw), 'sha256': hashlib.sha256(raw).hexdigest(),
            'gitBlob': hashlib.sha1(b'blob ' + str(len(raw)).encode() + b'\0' + raw).hexdigest()}

def encoded(value):
    return (json.dumps(value, indent=2, ensure_ascii=False, sort_keys=True) + '\n').encode()

def derive(name, operations):
    original = (BEFORE / name).read_bytes()
    body = original
    entries = []
    for label, old, new in operations:
        old, new = old.encode(), new.encode()
        assert old != new and body.count(old) == 1, (name, label, body.count(old))
        at = body.index(old)
        body = body[:at] + new + body[at + len(old):]
        entries.append({'label': label, 'offset': at, 'before': old.decode(), 'after': new.decode()})
    backward = body
    for row in reversed(entries):
        at, old, new = row['offset'], row['before'].encode(), row['after'].encode()
        assert backward[at:at + len(new)] == new
        backward = backward[:at] + old + backward[at + len(new):]
    assert backward == original
    if name.endswith('.py'):
        ast.parse(body)
    target = AFTER / name
    target.parent.mkdir(parents=True, exist_ok=True)
    if target.exists():
        assert target.read_bytes() == body, 'Never silently replace a frozen afterimage'
    else:
        target.write_bytes(body)
    PAIRS.append({'path': name, 'before': identity(original), 'after': identity(body), 'operations': entries})
    return identity(body)

caller_raw = (APP_ROOT / 'after/Tools/PinkhaHostedAcceptance/build_application.py').read_bytes()
reader_raw = (APP_ROOT / 'after/Tools/PinkhaHostedAcceptance/application_current_inputs.py').read_bytes()
CALLER, READER = identity(caller_raw), identity(reader_raw)
assert CALLER['gitBlob'] == '6dfcc96ff0ceeb2650a96f664fd60695f04e81c9'
assert READER['gitBlob'] == 'ff2a763cb5380af894a8e3543e4a09522388c17e'
toolchain = next(ast.literal_eval(n.value) for n in ast.parse(caller_raw).body
                 if isinstance(n, ast.Assign) and any(isinstance(t, ast.Name) and t.id == 'APPLICATION_TOOLCHAIN' for t in n.targets))
historical_swift = (APP_ROOT / 'evidence/historical-app2-swift.original.log').read_text()
assert len(historical_swift.encode()) == 128

STAGE_PATH = 'Tools/PinkhaHostedMiniApps/application_stage_custody.py'
APP_PATH = 'Tools/PinkhaHostedMiniApps/application_product_admission.py'
BASE_PATH = 'Tools/PinkhaHostedMiniApps/current_mounted_admission.py'

stage = derive(STAGE_PATH, [('exact-current-caller-only',
    'APP_CALLER_SHA256 = "a36a39bc0eb80e485129ffe6063f1da4ff8d44deae76ea16037e27586e4dd4d8"',
    'APP_CALLER_SHA256 = "' + CALLER['sha256'] + '"')])

new_function = '''def actual_application_toolchain(custody, contract, receipt, base):
    """Join literal 27.2 identity originals; do not recredit the old typecheck."""
    app = contract["app"]
    root, source = app["originalEvidenceRoot"], app["originalSourceRoot"]
    reference = receipt["currentToolchain"]
    require(set(reference) == {"path", "bytes", "sha256"}
            and reference["path"] == root + "/application-toolchain.json"
            and type(reference["bytes"]) is int and 0 < reference["bytes"] <= 65536,
            "Literal current Application toolchain original required")
    observed = custody.json(reference, 65536)
    require(set(observed) == {"schema", "status", "sourceCommit", "workflowRun", "workflowAttempt",
                "developerDir", "physicalDeveloperDir", "parentDeveloperDir", "childDeveloperDir",
                "xcode", "swift", "swiftc", "tools", "physicalToolsInSelectedDeveloper", "sdk", "commands",
                "compilerInvocations", "generationInvocations", "sourceModified", "xcodeAliasesCreated",
                "globalSelectionChanged", "historical27_0AcceptanceRecredited"}
            and observed["schema"] == "pinkha-actual-application-toolchain-v1"
            and observed["status"] == "PASS_ACTUAL_SELECTED_TOOLCHAIN_NOT_COMPILATION"
            and observed["sourceCommit"] == receipt["sourceCommit"]
            and observed["workflowRun"] == receipt["workflowRun"]
            and observed["workflowAttempt"] == receipt["workflowAttempt"]
            and observed["developerDir"] == observed["parentDeveloperDir"] == observed["childDeveloperDir"]
                == APPLICATION_TOOLCHAIN["developerDir"]
            and observed["xcode"] == receipt["toolchain"]["xcode"] == APPLICATION_TOOLCHAIN["xcodeVersion"]
            and observed["swift"] == observed["swiftc"] == receipt["toolchain"]["swift"]
                == APPLICATION_TOOLCHAIN["swiftVersion"] == APPLICATION_TOOLCHAIN["swiftCompilerVersion"]
            and observed["physicalToolsInSelectedDeveloper"] is True
            and type(observed["compilerInvocations"]) is int and observed["compilerInvocations"] == 0
            and type(observed["generationInvocations"]) is int and observed["generationInvocations"] == 0
            and all(observed[key] is False for key in ("sourceModified", "xcodeAliasesCreated",
                "globalSelectionChanged", "historical27_0AcceptanceRecredited")),
            "Exact independently observed Application 27.2 compiler provenance differs")
    selected = PurePosixPath(base["original_path"](observed["developerDir"]))
    physical = PurePosixPath(base["original_path"](observed["physicalDeveloperDir"]))
    tool_suffixes = {"xcodebuild": "usr/bin/xcodebuild",
                    "swift": "Toolchains/XcodeDefault.xctoolchain/usr/bin/swift",
                    "swiftc": "Toolchains/XcodeDefault.xctoolchain/usr/bin/swiftc"}
    query_argv = {
        "xcode-version": ["xcodebuild", "-version"],
        "xcode-sdks": ["xcodebuild", "-showsdks"],
        "swift-version": ["swift", "--version"],
        "swiftc-version": ["xcrun", "swiftc", "--version"],
        **{"selected-tool-" + name: ["xcrun", "--find", name] for name in tool_suffixes},
        "selected-simulator-sdk-path": ["xcrun", "--sdk", "iphonesimulator", "--show-sdk-path"],
        "selected-simulator-sdk-version": ["xcrun", "--sdk", "iphonesimulator", "--show-sdk-version"],
        "selected-simulator-sdk-build": ["xcrun", "--sdk", "iphonesimulator", "--show-sdk-build-version"],
    }
    require(set(observed["commands"]) == set(query_argv), "All ten original identity queries are required")
    initial_fields = ("name", "argv", "cwd", "sourceCommit", "pid", "pgid", "startedAt", "timeoutSeconds",
                      "overallRemainingSecondsAtAdmission", "admissionFreeBytes", "phaseAllowanceBytes", "environment")
    output = {}
    for name, argv in query_argv.items():
        originals = observed["commands"][name]
        require(set(originals) == {"command", "result", "processExit", "log"},
                "Every identity query must retain its four whole original files")
        directory = root + "/commands/" + name
        for role, filename in (("command", "command.json"), ("result", "result.json"),
                               ("processExit", "process-exit.json"), ("log", "original.log")):
            pin = originals[role]
            require(set(pin) == {"path", "bytes", "sha256"} and pin["path"] == directory + "/" + filename
                    and type(pin["bytes"]) is int and 0 <= pin["bytes"] <= 65536,
                    "Original identity file path or bounded body differs")
        row = base["command"](custody, receipt, name, root, exact=argv)
        require(row == custody.json(originals["result"], 65536)
                and row["sourceCommit"] == receipt["sourceCommit"] and row["cwd"] == source
                and row["timeoutSeconds"] == 60 and row["phaseAllowanceBytes"] == 64 * MIB
                and row["termination"] == []
                and row["environment"] == {"DEVELOPER_DIR": str(selected),
                    "PINKHA_ANY_NATIVE_ARTIFACT": "verified-unified-v1", "PINKHA_NATIVE_T2_AUTHORIZED_READ_V1": "1"},
                "Original identity command scope, source, environment or closure differs")
        require(custody.json(originals["command"], 65536) == {key: row[key] for key in initial_fields}
                and custody.json(originals["processExit"], 65536) == {
                    key: value for key, value in row.items()
                    if key not in ("logBytes", "logSHA256", "processExitReceiptSHA256")},
                "The complete original command or terminal record was rewritten")
        raw = custody.read(originals["log"], 65536)
        require(len(raw) == row["logBytes"] and base["digest"](raw) == row["logSHA256"]
                and originals["processExit"]["sha256"] == row["processExitReceiptSHA256"],
                "Whole original identity logs or terminal receipt differ")
        output[name] = raw.decode("utf-8")
    require(output["xcode-version"].strip() == observed["xcode"]
            and output["swift-version"] == observed["swift"]
            and output["swiftc-version"] == observed["swiftc"],
            "Reported compiler versions differ from the literal original query outputs")
    metadata_fields = {"st_dev", "st_ino", "st_size", "st_mode", "st_uid", "st_gid", "st_nlink",
                       "st_mtime_ns", "st_ctime_ns"}
    require(set(observed["tools"]) == set(tool_suffixes), "All three selected physical tools are required")
    for name, suffix in tool_suffixes.items():
        tool = observed["tools"][name]
        require(set(tool) == {"xcrunPath", "selectedPath", "physicalPath", "metadata"}
                and tool["xcrunPath"] == output["selected-tool-" + name].strip()
                and tool["selectedPath"] == str(selected / suffix),
                "Reported selected tool differs from its original xcrun result")
        base["original_path"](tool["xcrunPath"])
        actual = PurePosixPath(base["original_path"](tool["physicalPath"]))
        metadata = tool["metadata"]
        require(actual.is_relative_to(physical) and actual != physical
                and set(metadata) == metadata_fields
                and all(isinstance(value, str) and re.fullmatch(r"[0-9]+", value) for value in metadata.values())
                and stat.S_ISREG(int(metadata["st_mode"])) and int(metadata["st_mode"]) & 0o111
                and int(metadata["st_ino"]) > 0 and int(metadata["st_size"]) > 0 and int(metadata["st_nlink"]) > 0,
                "Original observed physical tool metadata is incomplete or outside selected Xcode")
    sdk = observed["sdk"]
    require(set(sdk) == {"selector", "path", "physicalPath", "version", "buildVersion", "physicalPathInSelectedDeveloper"}
            and sdk["selector"] == APPLICATION_TOOLCHAIN["sdkSelector"]
            and sdk["physicalPathInSelectedDeveloper"] is True
            and sdk["path"] == output["selected-simulator-sdk-path"].strip()
            and sdk["version"] == output["selected-simulator-sdk-version"].strip()
            and sdk["buildVersion"] == output["selected-simulator-sdk-build"].strip()
            and re.fullmatch(r"27(?:\\.[0-9]+){1,2}", sdk["version"])
            and re.fullmatch(r"[A-Za-z0-9.]{1,128}", sdk["buildVersion"]),
            "Actual original simulator SDK version/build/path evidence differs")
    base["original_path"](sdk["path"])
    sdk_physical = PurePosixPath(base["original_path"](sdk["physicalPath"]))
    require(sdk_physical.is_relative_to(physical) and sdk_physical != physical
            and sdk_physical.name in ("iPhoneSimulator.sdk", "iPhoneSimulator" + sdk["version"] + ".sdk")
            and re.search(r"(?m)\\s-sdk\\s+iphonesimulator" + re.escape(sdk["version"]) + r"\\s*$", output["xcode-sdks"]),
            "Original physical SDK is outside selected Xcode or absent from its actual SDK listing")
    return {"reference": reference, "observation": observed}


'''

app_before = (BEFORE / APP_PATH).read_text()
old_caller = '''CALLER = (80232, "a36a39bc0eb80e485129ffe6063f1da4ff8d44deae76ea16037e27586e4dd4d8",
          "15b0f09c7b9560ee363934d567b88719aac53f49")'''
new_caller = f'''CALLER = ({CALLER['bytes']}, "{CALLER['sha256']}",
          "{CALLER['gitBlob']}")
GENERATED_INPUT_READER = ({READER['bytes']}, "{READER['sha256']}",
                          "{READER['gitBlob']}")
APPLICATION_TOOLCHAIN = {toolchain!r}'''
app = derive(APP_PATH, [
    ('metadata-type-only-import', 'import re\nimport types\n', 'import re\nimport stat\nimport types\n'),
    ('exact-application-caller-reader-toolchain', old_caller, new_caller),
    ('six-copy-caller-follower', 'STAGE_CUSTODY_SHA = "0172b78e14ddddfa28935656426e6ed4fbe9d3791c05866881a34165399abc97"',
     'STAGE_CUSTODY_SHA = "' + stage['sha256'] + '"'),
    ('independent-original-toolchain-reader', 'def begin(custody, contract, receipt, pulse, base):\n',
     new_function + 'def begin(custody, contract, receipt, pulse, base):\n'),
    ('read-whole-application-generation-helper', '    whole(custody.read(app["builderSource"], 2 * MIB), CALLER)\n',
     '    whole(custody.read(app["builderSource"], 2 * MIB), CALLER)\n    whole(custody.read(app["inputReaderSource"], 2 * MIB), GENERATED_INPUT_READER)\n'),
    ('explicit-application-reader-role',
     '            and app["inputReaderSource"]["sha256"] == base["APP_READER_SHA"]\n            and base["digest"](custody.read(app["inputReaderSource"])) == base["APP_READER_SHA"]\n',
     '            and app["inputReaderSource"]["repositoryPath"] == "Tools/PinkhaHostedAcceptance/application_current_inputs.py"\n            and app["inputReaderSource"]["sha256"] == GENERATED_INPUT_READER[1]\n'),
    ('application-reader-scope-description',
     '            "Exact Application producer, unchanged current-input reader and workflow required")\n',
     '            "Exact Application producer, separate generation-provenance reader and workflow required")\n'),
    ('return-literal-current-toolchain',
     '    generation(custody, receipt, app, specification, materialization, base)\n    return {"helper": helper, "specification": specification, "sourceContract": source_contract,\n            "materialization": materialization, "inputJoin": joined, "stageCopies": copies}\n',
     '    generation(custody, receipt, app, specification, materialization, base)\n    toolchain = actual_application_toolchain(custody, contract, receipt, base)\n    return {"helper": helper, "specification": specification, "sourceContract": source_contract,\n            "materialization": materialization, "inputJoin": joined, "stageCopies": copies, "toolchain": toolchain}\n'),
])

old_join = '''    require(gen["generationOrigin"] == phase["generationOrigin"] == admission["generationOrigin"]
            and gen["completedGeneration"] == phase["completedGeneration"]
            and gen["sourceManifestSHA256"] == phase["sourceManifestSHA256"] == job["sourceManifestSHA256"] == NATIVE_SHA
            and gen["toolchain"]["xcode"].strip() == receipt["toolchain"]["xcode"].strip()
            and gen["toolchain"]["swift"] == receipt["toolchain"]["swift"],
            "Genuine generation/typecheck/App compiler identity differs")'''
branch = '''    if contract["app"].get("sourceMode") == "application-v1":
        # The old typecheck is retained source provenance. Only the independently
        # authenticated current Application receipt can establish its new compile.
        require(gen["generationOrigin"] == phase["generationOrigin"] == admission["generationOrigin"]
                and gen["completedGeneration"] == phase["completedGeneration"]
                and gen["sourceManifestSHA256"] == phase["sourceManifestSHA256"] == job["sourceManifestSHA256"] == NATIVE_SHA
                and gen["toolchain"]["xcode"].strip() == "Xcode 27.0\\nBuild version 27A266a"
                and gen["toolchain"]["swift"] == HISTORICAL_SWIFT,
                "Literal historical 27.0 generation/typecheck source provenance differs")
        reference = receipt["currentToolchain"]
        require(reference["path"] == contract["app"]["originalEvidenceRoot"] + "/application-toolchain.json",
                "This Application run's original toolchain record is required")
        observed = custody.json(reference, 65536)
        require(observed["schema"] == "pinkha-actual-application-toolchain-v1"
                and observed["status"] == "PASS_ACTUAL_SELECTED_TOOLCHAIN_NOT_COMPILATION"
                and observed["sourceCommit"] == receipt["sourceCommit"]
                and observed["workflowRun"] == receipt["workflowRun"]
                and observed["workflowAttempt"] == receipt["workflowAttempt"]
                and observed["developerDir"] == APPLICATION_TOOLCHAIN["developerDir"]
                and observed["xcode"] == receipt["toolchain"]["xcode"] == APPLICATION_TOOLCHAIN["xcodeVersion"]
                and observed["swift"] == observed["swiftc"] == receipt["toolchain"]["swift"] == APPLICATION_TOOLCHAIN["swiftVersion"]
                and observed["physicalToolsInSelectedDeveloper"] is True
                and observed["sdk"]["physicalPathInSelectedDeveloper"] is True,
                "Independent current 27.2 Application compiler provenance differs")
        require(admission["compilerScope"] == {
            "historicalGenerationAndTypecheck": {
                "status": "SOURCE_PROVENANCE_REUSED", "toolchain": gen["toolchain"],
                "typecheckRunId": str(contract["swift"]["actualTypecheckRunID"]),
                "acceptanceOnConsumerCompilerClaimed": False},
            "currentApplicationCompiler": {
                "status": "IDENTITY_OBSERVED_FULL_APP_COMPILATION_PENDING", "observation": reference,
                "generatedSourceBytesAndDependenciesChanged": False, "historicalTypecheckRecredited": False,
                "generatorInvocations": 0}},
            "Original generation-admission scope cannot become new-compiler typecheck acceptance")
    else:
''' + '\n'.join('    ' + line for line in old_join.splitlines())
base = derive(BASE_PATH, [
    ('application-admission-pin',
     'APPLICATION_ADMISSION_SHA = "65ef57a32d07444c341679ff64cd0b0c99c843206d9a9b2b4bf9f46875caa023"',
     'APPLICATION_ADMISSION_SHA = "' + app['sha256'] + '"\nAPPLICATION_TOOLCHAIN = ' + repr(toolchain) + '\nHISTORICAL_SWIFT = ' + repr(historical_swift)),
    ('application-only-historical-source-current-compiler-split', old_join, branch),
    ('retain-explicit-compiler-scope-only-for-application',
     '            "protectedCurrentCount": 19, "runtimeProfileFollower": follower},\n',
     '            "protectedCurrentCount": 19, "runtimeProfileFollower": follower,\n            **({"compilerScope": admission["compilerScope"]} if contract["app"].get("sourceMode") == "application-v1" else {})},\n'),
])

unchanged = {}
for pair in PAIRS:
    name = pair['path']
    old, new = (BEFORE/name).read_text(), (AFTER/name).read_text()
    def declarations(text):
        lines = text.splitlines(keepends=True)
        return {node.name: ''.join(lines[node.lineno-1:node.end_lineno]) for node in ast.parse(text).body
                if isinstance(node, (ast.FunctionDef, ast.ClassDef))}
    left, right = declarations(old), declarations(new)
    changed = [key for key in left if left[key] != right.get(key)]
    expected = {'application_stage_custody.py': [], 'application_product_admission.py': ['begin'],
                'current_mounted_admission.py': ['native_and_generated']}[Path(name).name]
    assert changed == expected, (name, changed)
    unchanged[name] = {'wholeOriginalDefinitions': [key for key in left if left[key] == right.get(key)],
                       'changedOriginalDefinitions': changed, 'newDefinitions': [key for key in right if key not in left]}

proof = {'schema': 'pinkha-application272-shared-reader-source-proof-v1', 'status': 'PASS_SOURCE_ONLY',
         'sourceBase': 'f7ce4474e94c9afe9456c5a51f64f03d7347f6d5', 'fullApplicationCaller': CALLER,
         'separateApplicationGenerationReader': READER, 'toolchain': toolchain,
         'pairs': [{'path': p['path'], 'before':p['before'], 'after':p['after'], 'operations':len(p['operations'])} for p in PAIRS],
         'originalDefinitions': unchanged, 'wholeForwardAndReverse':True, 'ASTOnly':True,
         'candidateImported':False, 'runtimeOrTestsRun':False, 'legacyPackageCompilerEqualityPreserved':True,
         'historicalGenerationBytesRewritten':False, 'sourceGenerationInvocations':0,
         'currentAppCompilationRequired':True, 'allRequestsRemainInactive':True}
(ROOT/'shared-reader-whole-inverse.json').write_bytes(encoded({'schema':'whole-utf8-source-splices-v1','pairs':PAIRS}))
(ROOT/'shared-reader-source-proof.json').write_bytes(encoded(proof))
(ROOT/'application-only-native-and-generated-branch.txt').write_text(branch+'\n')
print(json.dumps({'status':proof['status'],'pairs':proof['pairs'],'originalDefinitions':unchanged},indent=2))
