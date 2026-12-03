#!/usr/bin/env python3
"""Source-only explicit 27.2 consumer followers over whole primary originals."""
from pathlib import Path
import ast
import hashlib
import json

ROOT = Path(__file__).resolve().parent
BEFORE, AFTER = ROOT/'before', ROOT/'after'
COMMON = 'Tools/PinkhaDualEngineRuntime/hosted_application_components/'
NATIVE = 'Tools/PinkhaHostedNativeUI/'
READER_PATH = 'Tools/PinkhaDualEngineRuntime/hosted_native23/current_application_receipts.py'
PAIRS = []

def ident(raw):
    return {'bytes':len(raw), 'sha256':hashlib.sha256(raw).hexdigest(),
            'gitBlob':hashlib.sha1(b'blob '+str(len(raw)).encode()+b'\0'+raw).hexdigest()}

def encode(value):
    return (json.dumps(value,indent=2,sort_keys=True,ensure_ascii=False)+'\n').encode()

def body(name):
    return (AFTER/name if (AFTER/name).exists() else BEFORE/name).read_bytes()

def function(text,name):
    lines=text.splitlines(keepends=True)
    rows=[n for n in ast.parse(text).body if isinstance(n,(ast.FunctionDef,ast.ClassDef)) and n.name==name]
    assert len(rows)==1
    return ''.join(lines[rows[0].lineno-1:rows[0].end_lineno])

def derive(name,ops):
    original=(BEFORE/name).read_bytes(); current=original; entries=[]
    for label,old,new in ops:
        old,new=old.encode(),new.encode()
        assert old!=new and current.count(old)==1,(name,label,current.count(old))
        at=current.index(old);current=current[:at]+new+current[at+len(old):]
        entries.append({'label':label,'offset':at,'before':old.decode(),'after':new.decode()})
    inverse=current
    for row in reversed(entries):
        old,new=row['before'].encode(),row['after'].encode();at=row['offset']
        assert inverse[at:at+len(new)]==new
        inverse=inverse[:at]+old+inverse[at+len(new):]
    assert inverse==original
    if name.endswith('.py'):ast.parse(current)
    elif name.endswith('.json'):json.loads(current)
    target=AFTER/name;target.parent.mkdir(parents=True,exist_ok=True)
    if target.exists():assert target.read_bytes()==current,'Never silently replace a frozen afterimage'
    else:target.write_bytes(current)
    PAIRS.append({'path':name,'before':ident(original),'after':ident(current),'operations':entries})
    return ident(current)

def replace_json(name,new,label):
    original=(BEFORE/name).read_text()
    return derive(name,[(label,original,encode(new).decode())])

app_path='Tools/PinkhaHostedMiniApps/application_product_admission.py'
stage_path='Tools/PinkhaHostedMiniApps/application_stage_custody.py'
base_path='Tools/PinkhaHostedMiniApps/current_mounted_admission.py'
shared={name:ident(body(name)) for name in (app_path,stage_path,base_path)}
toolchain=next(ast.literal_eval(n.value) for n in ast.parse(body(app_path)).body
               if isinstance(n,ast.Assign) and any(isinstance(t,ast.Name) and t.id=='APPLICATION_TOOLCHAIN' for t in n.targets))
assert shared[app_path]['gitBlob']=='9612e8076847075914d1ba6332e3f8afff5680b0'

manifest=json.loads((BEFORE/(COMMON+'original_sources.json')).read_bytes())
for name,pin in shared.items():
    assert set(manifest['sources'][name])==set(pin)
    manifest['sources'][name]=pin
manifest_pin=replace_json(COMMON+'original_sources.json',manifest,'exact-three-current-application-reader-pins')

ctx_name=COMMON+'context.py';ctx=(BEFORE/ctx_name).read_text()
old_controls=ctx[ctx.index('APPLICATION_CONTROLS = {'):ctx.index('\n\ndef require')]
new_controls='APPLICATION_CONTROLS = '+repr({name:shared[name] for name in (app_path,stage_path)})+'\n'
context_pin=derive(ctx_name,[
    ('explicit-selected-272-developer-and-versions','DEVELOPER = "/Applications/Xcode_27.app/Contents/Developer"',
     'DEVELOPER = "/Applications/Xcode_27.2.app/Contents/Developer"\nAPPLICATION_TOOLCHAIN = '+repr(toolchain)),
    ('exact-source-manifest-follower','MANIFEST_SHA = "2ca4934a60d4ceb3cbcd4bf3e8040ff357a8a0ba213ab593ed3b172a3255aaea"',
     'MANIFEST_SHA = "'+manifest_pin['sha256']+'"'),
    ('two-whole-application-controls',old_controls,new_controls),
    ('closed-toolchain-request-predicate','    scope = spec["profiles"][value["cohort"]]\n',
     '    require(value.get("toolchain") == APPLICATION_TOOLCHAIN, "Explicit current 27.2 Application consumer toolchain required")\n    scope = spec["profiles"][value["cohort"]]\n'),
    ('exact-parent-selection-before-any-child','    developer = physical(DEVELOPER, True)\n',
     '    developer = physical(DEVELOPER, True)\n    require(os.environ.get("DEVELOPER_DIR") == DEVELOPER, "Parent must select the exact 27.2 developer directory")\n'),
])

physical_body='''    selected = Path(DEVELOPER)
    physical = selected.resolve(strict=True)
    require(str(physical) == producer["physicalDeveloperDir"]
            and os.environ.get("DEVELOPER_DIR") == DEVELOPER
            and CHILD_ENVIRONMENT.get("DEVELOPER_DIR") == DEVELOPER,
            "Parent, child and actual physical Xcode must agree with the admitted Application")
    suffixes = {"xcodebuild": "usr/bin/xcodebuild",
                "swift": "Toolchains/XcodeDefault.xctoolchain/usr/bin/swift",
                "swiftc": "Toolchains/XcodeDefault.xctoolchain/usr/bin/swiftc"}
    tools = {}
    fields = ("st_dev", "st_ino", "st_size", "st_mode", "st_uid", "st_gid", "st_nlink", "st_mtime_ns", "st_ctime_ns")
    for name, suffix in suffixes.items():
        text = output["tool-" + name].strip()
        require(text and "\\n" not in text and len(text) <= 4096, "One literal current selected tool path required")
        actual, expected = Path(text), selected / suffix
        resolved = actual.resolve(strict=True)
        require(actual.is_absolute() and resolved == expected.resolve(strict=True)
                and str(resolved) == producer["tools"][name]["physicalPath"]
                and resolved.is_relative_to(physical) and resolved.is_file() and os.access(resolved, os.X_OK),
                "Current tool is not the same selected physical Xcode as the App: " + name)
        metadata = resolved.stat()
        tools[name] = {"xcrunPath": text, "selectedPath": str(expected), "physicalPath": str(resolved),
                       "metadata": {key: str(getattr(metadata, key)) for key in fields}}
    sdk = producer["sdk"]
    path_text, version, build = output["sdk-path"].strip(), output["sdk-version"].strip(), output["sdk"].strip()
    require(path_text and "\\n" not in path_text and len(path_text) <= 4096
            and version == sdk["version"] and build == sdk["buildVersion"]
            and re.fullmatch(r"27(?:\\.[0-9]+){1,2}", version),
            "Current actual SDK version/build differs from the App compiler")
    sdk_path = Path(path_text)
    sdk_physical = sdk_path.resolve(strict=True)
    sdk_parent = (selected / "Platforms/iPhoneSimulator.platform/Developer/SDKs").resolve(strict=True)
    require(sdk_path.is_absolute() and sdk_physical.is_dir() and sdk_physical.parent == sdk_parent
            and sdk_parent.is_relative_to(physical) and str(sdk_physical) == sdk["physicalPath"]
            and sdk_physical.name in ("iPhoneSimulator.sdk", "iPhoneSimulator" + version + ".sdk"),
            "Current actual SDK physical path differs from the App compiler")
    for row in tools.values():
        actual = Path(row["xcrunPath"]).resolve(strict=True)
        require(str(actual) == row["physicalPath"] and all(str(getattr(actual.stat(), key)) == value
                for key, value in row["metadata"].items()), "A current selected tool changed during observation")
    require(selected.resolve(strict=True) == physical and sdk_path.resolve(strict=True) == sdk_physical,
            "Current selected developer/SDK changed during observation")
    selected_proof = {"schema": "pinkha-current-product-toolchain-identity-v1",
        "applicationOriginal": current["applicationState"]["toolchain"]["reference"],
        "developerDir": DEVELOPER, "physicalDeveloperDir": str(physical),
        "parentDeveloperDir": os.environ["DEVELOPER_DIR"], "childDeveloperDir": CHILD_ENVIRONMENT["DEVELOPER_DIR"],
        "tools": tools, "sdk": {"selector": "iphonesimulator", "path": path_text,
            "physicalPath": str(sdk_physical), "version": version, "buildVersion": build},
        "xcodeAliasesCreated": False, "historicalTypecheckRecredited": False}
'''

common_toolchain='''def actual_toolchain(current, commands, originals, expected_runtime):
    receipt, custody = current["receipt"], current["custody"]
    producer = current["applicationState"]["toolchain"]["observation"]
    require(current["applicationState"]["toolchain"]["reference"] == receipt["currentToolchain"]
            and producer["developerDir"] == APPLICATION_TOOLCHAIN["developerDir"] == DEVELOPER,
            "Whole admitted Application compiler identity required before current observation")
    observed, output = [], {}
    probes = [
        (["xcodebuild", "-version"], "xcode"), (["swift", "--version"], "swift"),
        (["xcrun", "--sdk", "iphonesimulator", "--show-sdk-build-version"], "simulator-sdk-build"),
        (["xcrun", "swiftc", "--version"], "swiftc"),
        *[(["xcrun", "--find", name], "tool-" + name) for name in ("xcodebuild", "swift", "swiftc")],
        (["xcrun", "--sdk", "iphonesimulator", "--show-sdk-path"], "sdk-path"),
        (["xcrun", "--sdk", "iphonesimulator", "--show-sdk-version"], "sdk-version"),
    ]
    for argv, role in probes:
        log, command = commands.run(argv, "hosted-current-" + role, 60)
        output["sdk" if role == "simulator-sdk-build" else role] = Path(log).read_bytes().decode("utf-8")
        observed.append({"role": role, "originalLog": reference(log), "command": command})
    require(output["xcode"].strip() == receipt["toolchain"]["xcode"] == producer["xcode"] == APPLICATION_TOOLCHAIN["xcodeVersion"]
            and output["swift"] == output["swiftc"] == receipt["toolchain"]["swift"]
                == producer["swift"] == producer["swiftc"] == APPLICATION_TOOLCHAIN["swiftVersion"],
            "Actual current Xcode27.2/Swift6.4.2 must equal the separately compiled Application")
''' + physical_body.replace('CHILD_ENVIRONMENT','commands.environment') + '''    info = plistlib.loads((current["app"] / "Info.plist").read_bytes())
    require(info.get("DTXcodeBuild") == "27B52" and info.get("DTSDKName") == "iphonesimulator" + version
            and info.get("DTSDKBuild") == build, "Actual SDK must match the original compiled App Info.plist")
    observed.append({"role": "producer-sdk-identity", "origin": reference(current["app"] / "Info.plist"),
                     **{key: info[key] for key in ("DTSDKBuild", "DTSDKName", "DTXcodeBuild")}})
    observed.append({"role": "selected-physical-toolchain", **selected_proof})
    log, _ = commands.run(["xcrun", "simctl", "list", "--json"], "hosted-current-runtime-inventory", 120)
    inventory = originals.shared.decode(originals.shared.raw(log))
    runtime_rows = [row for row in inventory["runtimes"] if row.get("identifier") == expected_runtime["identifier"]
                    and row.get("version") == expected_runtime["version"]
                    and (expected_runtime["build"] is None or row.get("buildversion") == expected_runtime["build"])
                    and re.fullmatch(r"[0-9]+[A-Za-z][0-9A-Za-z]+", row.get("buildversion", ""))
                    and row.get("isAvailable") is True]
    require(expected_runtime["buildBinding"] == "ACTUAL_PRECREATION_ORIGINAL_INVENTORY"
            and len(runtime_rows) == 1 and expected_runtime["version"] == "27.0",
            "Exact actually installed available iOS27 runtime required")
    return inventory, observed
'''
execution_name=COMMON+'execution.py';execution=(BEFORE/execution_name).read_text()
derive(execution_name,[
    ('closed-272-profile-import','PROTECTED, DEVELOPER, mac_memory\n','PROTECTED, DEVELOPER, APPLICATION_TOOLCHAIN, mac_memory\n'),
    ('six-finite-read-only-identity-queries',
     '        if argv == ["xcrun", "--sdk", "iphonesimulator", "--show-sdk-build-version"]:\n            return\n',
     '''        if argv in (["xcrun", "swiftc", "--version"],
                     ["xcrun", "--find", "xcodebuild"], ["xcrun", "--find", "swift"], ["xcrun", "--find", "swiftc"],
                     ["xcrun", "--sdk", "iphonesimulator", "--show-sdk-path"],
                     ["xcrun", "--sdk", "iphonesimulator", "--show-sdk-version"],
                     ["xcrun", "--sdk", "iphonesimulator", "--show-sdk-build-version"]):
            return
'''),
    ('current-tools-and-sdk-original-join',function(execution,'actual_toolchain'),common_toolchain),
])
admission_name=COMMON+'application_admission.py'
derive(admission_name,[
    ('truthful-current-caller-description','This explicit path consumes the literal 15b0/d82f receipt and six stage copies.',
     'This explicit path consumes the literal 6dfc/d82f receipt and six stage copies.'),
    ('retain-authenticated-application-toolchain-in-proof',
     '        "stageCopies": state["stageCopies"], "compilerInputs": compiler, "nativeAndGenerated": native,\n',
     '        "stageCopies": state["stageCopies"], "compilerInputs": compiler, "nativeAndGenerated": native,\n        "toolchain": state["toolchain"],\n'),
])
common_workflow=COMMON+'registration/pinkha-current-application-components.yml.inactive'
derive(common_workflow,[('explicit-parent-272-environment','    timeout-minutes: 360\n    steps:\n',
    '    timeout-minutes: 360\n    env:\n      DEVELOPER_DIR: /Applications/Xcode_27.2.app/Contents/Developer\n    steps:\n')])

native_ctx_name=NATIVE+'native_ui_context.py'
derive(native_ctx_name,[
    ('explicit-current-native-ui-272','DEVELOPER = "/Applications/Xcode_27.app/Contents/Developer"',
     'DEVELOPER = "/Applications/Xcode_27.2.app/Contents/Developer"\nAPPLICATION_TOOLCHAIN = '+repr(toolchain)),
    ('closed-current-toolchain-request','    require(value["testsExecuted"] == 0 and value["applicationBuilds"] == 0 and value["nativeLibraryBuilds"] == 0\n',
     '    require(value.get("toolchain") == APPLICATION_TOOLCHAIN, "Explicit current 27.2 NativeUI compiler toolchain required")\n    require(value["testsExecuted"] == 0 and value["applicationBuilds"] == 0 and value["nativeLibraryBuilds"] == 0\n'),
])

# One subsequently Root-adopted UI02 production file is among the 28 compiler
# fixture witnesses. Preserve the historical six-pin record as historical data;
# this separately named successor binds the one actual current whole afterimage.
policy_path='Modules/PinkhaKit/Sources/PinkhaKit/RTL/PinkhaWritingDirectionPolicy.swift'
policy_before=ident((ROOT/'evidence/writing-policy.before.original.swift').read_bytes())
policy_after=ident((ROOT/'evidence/writing-policy.current.original.swift').read_bytes())
assert policy_before['gitBlob']=='a2cbf6045e2276f96ddb18de3743d32ca4482b8e'
assert policy_after['gitBlob']=='2afd860b5918fcf2a62bfcd4ada7db1fdf864abc'
ui02_rows=json.loads((ROOT/'evidence/ui02-seven-primary-rows.original.json').read_bytes())
assert ident((ROOT/'evidence/ui02-seven-primary-rows.original.json').read_bytes())['gitBlob']=='e2431f03620dc103ced610102acf60cb73059e9d'
assert next(x for x in ui02_rows if x['path']==policy_path)=={
    'path':policy_path,'mode':'100644','type':'blob','sha':policy_after['gitBlob'],
    'bytes':policy_after['bytes'],'sha256':policy_after['sha256']}
contract_name=NATIVE+'native_ui_build_contract.json'
native_contract=json.loads((BEFORE/contract_name).read_bytes())
assert set(native_contract['sourcePathPins']).intersection(x['path'] for x in ui02_rows)=={policy_path}
assert native_contract['sourcePathPins'][policy_path]==policy_before['sha256']
native_contract['sourcePathPins'][policy_path]=policy_after['sha256']
rows=native_contract['sourceReview']['physicalCurrentSourceWitnesses']
selected=[x for x in rows if x['path']==policy_path];assert len(selected)==1
assert selected[0]=={'path':policy_path,**policy_before}
selected[0].update(policy_after)
native_contract['applicationSourceFollower']={
    'status':'ROOT_ADOPTED_UI02_SOURCE_ONLY_NEW_COMPILATION_REQUIRED',
    'sourceCommit':'202d977d536f23aa90cf691c530ec26b510570cd',
    'sourceTree':'d090555d7cd6676398b79932ce00470add554691',
    'originalContract':ident((BEFORE/contract_name).read_bytes()),
    'sourcePublicationRowsGitBlob':'e2431f03620dc103ced610102acf60cb73059e9d',
    'sourceHandoffGitBlob':'9cdc891f8bf9b877a3840c735882e3a0b2919f16',
    'changes':[{'path':policy_path,'mode':'100644','before':policy_before,'after':policy_after}],
    'other27SourcePathPinsUnchanged':True,'historicalSixPinRecordRetainedWhole':True,
    'bothSwiftCompilerInputsUnchanged':True,'all28TestDeclarationsUnchanged':True,
    'runtimeAdmission':False,'actualCompilationClaimed':False}
contract_pin=replace_json(contract_name,native_contract,'one-exact-root-adopted-ui02-writing-policy-fixture')
derive(NATIVE+'native_ui_build.py',[
    ('exact-one-fixture-contract-hash-follower',
     'CONTRACT_SHA256 = "008d64d8b9ca9fd364294cf8ecd41f9dfda22ebfaeec3e70173d9d1b0973c10b"',
     'CONTRACT_SHA256 = "'+contract_pin['sha256']+'"')])
native_toolchain='''def actual_toolchain(current, queries, runtime):
    evidence, output = {}, {}
    producer = current["applicationState"]["toolchain"]["observation"]
    N.require(current["applicationState"]["toolchain"]["reference"] == current["receipt"]["currentToolchain"]
              and producer["developerDir"] == N.APPLICATION_TOOLCHAIN["developerDir"] == N.DEVELOPER,
              "Whole admitted Application compiler identity required before current NativeUI observation")
    for role, argv in (("xcode", ["xcodebuild", "-version"]),
                       ("swift", ["swift", "--version"]),
                       ("sdk", ["xcrun", "--sdk", "iphonesimulator", "--show-sdk-build-version"]),
                       ("swiftc", ["xcrun", "swiftc", "--version"]),
                       *(("tool-" + name, ["xcrun", "--find", name]) for name in ("xcodebuild", "swift", "swiftc")),
                       ("sdk-path", ["xcrun", "--sdk", "iphonesimulator", "--show-sdk-path"]),
                       ("sdk-version", ["xcrun", "--sdk", "iphonesimulator", "--show-sdk-version"])):
        log, command = queries.run(argv, "toolchain-" + role, 60)
        raw = Path(log).read_bytes()
        output[role] = raw.decode("utf-8")
        evidence[role] = {"log": {"path": str(log), **{key: value for key, value in N.identity(raw).items() if key != "gitBlob"}},
                          "command": command}
    N.require(output["xcode"].strip() == current["receipt"]["toolchain"]["xcode"] == producer["xcode"] == N.APPLICATION_TOOLCHAIN["xcodeVersion"]
              and output["swift"] == output["swiftc"] == current["receipt"]["toolchain"]["swift"]
                  == producer["swift"] == producer["swiftc"] == N.APPLICATION_TOOLCHAIN["swiftVersion"],
              "Actual current NativeUI Xcode27.2/Swift6.4.2 must equal the separately compiled Application")
''' + physical_body.replace('CHILD_ENVIRONMENT','queries.original.environment').replace('DEVELOPER','N.DEVELOPER').replace('require(', 'N.require(') + '''    info = plistlib.loads((current["app"] / "Info.plist").read_bytes())
    N.require(info.get("DTXcodeBuild") == "27B52" and info.get("DTSDKName") == "iphonesimulator" + version
              and info.get("DTSDKBuild") == build, "Exact producer App SDK identity differs")
    evidence["producerSDK"] = {key: info[key] for key in ("DTXcodeBuild", "DTSDKName", "DTSDKBuild")}
    evidence["selectedToolchain"] = selected_proof
    log, command = queries.run(["xcrun", "simctl", "list", "--json"], "runtime-inventory", 120)
    raw = Path(log).read_bytes()
    inventory = json.loads(raw)
    selected = [row for row in inventory["runtimes"] if row.get("identifier") == runtime["identifier"]
                and row.get("version") == runtime["version"] == "27.0" and row.get("isAvailable") is True
                and (runtime["build"] is None or row.get("buildversion") == runtime["build"])]
    N.require(runtime["buildBinding"] == "ACTUAL_PRECREATION_ORIGINAL_INVENTORY" and len(selected) == 1
              and isinstance(selected[0].get("buildversion"), str) and selected[0]["buildversion"],
              "One actual available iOS27 runtime is required; no simulator is created or booted")
    evidence["runtime"] = {"selected": selected[0], "log": {"path": str(log),
        **{key: value for key, value in N.identity(raw).items() if key != "gitBlob"}}, "command": command,
        "devicesCreated": 0, "devicesBooted": 0, "runtimeAccepted": False}
    return evidence
'''
# Replace identifiers only, not the literal environment-variable key.
native_toolchain=native_toolchain.replace('"N.DEVELOPER_DIR"','"DEVELOPER_DIR"')
native_run=(BEFORE/(NATIVE+'run.py')).read_text()
derive(NATIVE+'run.py',[
    ('physical-sdk-version-expression-import','import plistlib\nimport signal\n','import plistlib\nimport re\nimport signal\n'),
    ('actual-nine-query-native-ui-toolchain',function(native_run,'actual_toolchain'),native_toolchain),
])
derive(NATIVE+'workflow.proposal.yml',[
    ('explicit-parent-current-native-ui-272','DEVELOPER_DIR: /Applications/Xcode_27.app/Contents/Developer',
     'DEVELOPER_DIR: /Applications/Xcode_27.2.app/Contents/Developer')])

reader=(BEFORE/READER_PATH).read_text()
new_reader_function='''def toolchain_join(custody, record, current, output, source_root):
    require(ref(record["toolchain"])["path"] == str(output.parent / "evidence/actual-toolchain.json"),
            "The exact original current compiler toolchain role is required")
    evidence = custody.json(record["toolchain"], 16 * MIB)
    query_argv = {
        "xcode": ["xcodebuild", "-version"], "swift": ["swift", "--version"],
        "sdk": ["xcrun", "--sdk", "iphonesimulator", "--show-sdk-build-version"],
        "swiftc": ["xcrun", "swiftc", "--version"],
        **{"tool-" + name: ["xcrun", "--find", name] for name in ("xcodebuild", "swift", "swiftc")},
        "sdk-path": ["xcrun", "--sdk", "iphonesimulator", "--show-sdk-path"],
        "sdk-version": ["xcrun", "--sdk", "iphonesimulator", "--show-sdk-version"],
    }
    require(set(evidence) == set(query_argv) | {"producerSDK", "selectedToolchain", "runtime"},
            "The complete actual compiler and physical toolchain evidence is required")
    raw = {role: original_query(custody, evidence[role], output, "toolchain-" + role,
                               argv, 60, source_root).decode("utf-8") for role, argv in query_argv.items()}
    producer = current["applicationState"]["toolchain"]["observation"]
    selected = evidence["selectedToolchain"]
    require(raw["xcode"].strip() == current["receipt"]["toolchain"]["xcode"] == producer["xcode"] == APPLICATION_TOOLCHAIN["xcodeVersion"]
            and raw["swift"] == raw["swiftc"] == current["receipt"]["toolchain"]["swift"]
                == producer["swift"] == producer["swiftc"] == APPLICATION_TOOLCHAIN["swiftVersion"],
            "The current NativeUI compiler and original Application must both use actual Xcode27.2/Swift6.4.2")
    require(set(selected) == {"schema", "applicationOriginal", "developerDir", "physicalDeveloperDir",
                "parentDeveloperDir", "childDeveloperDir", "tools", "sdk", "xcodeAliasesCreated", "historicalTypecheckRecredited"}
            and selected["schema"] == "pinkha-current-product-toolchain-identity-v1"
            and selected["applicationOriginal"] == current["applicationState"]["toolchain"]["reference"]
                == current["receipt"]["currentToolchain"]
            and selected["developerDir"] == selected["parentDeveloperDir"] == selected["childDeveloperDir"]
                == APPLICATION_TOOLCHAIN["developerDir"]
            and selected["physicalDeveloperDir"] == producer["physicalDeveloperDir"]
            and selected["xcodeAliasesCreated"] is selected["historicalTypecheckRecredited"] is False,
            "Original NativeUI parent/child/physical compiler provenance differs")
    developer, physical = absolute(selected["developerDir"]), absolute(selected["physicalDeveloperDir"])
    suffixes = {"xcodebuild": "usr/bin/xcodebuild", "swift": "Toolchains/XcodeDefault.xctoolchain/usr/bin/swift",
                "swiftc": "Toolchains/XcodeDefault.xctoolchain/usr/bin/swiftc"}
    require(set(selected["tools"]) == set(suffixes), "All three original physical compiler-tool witnesses required")
    metadata_fields = {"st_dev", "st_ino", "st_size", "st_mode", "st_uid", "st_gid", "st_nlink", "st_mtime_ns", "st_ctime_ns"}
    for name, suffix in suffixes.items():
        tool = selected["tools"][name]
        require(set(tool) == {"xcrunPath", "selectedPath", "physicalPath", "metadata"}
                and tool["xcrunPath"] == raw["tool-" + name].strip()
                and tool["selectedPath"] == str(developer / suffix)
                and tool["physicalPath"] == producer["tools"][name]["physicalPath"]
                and absolute(tool["physicalPath"]).is_relative_to(physical),
                "Actual NativeUI selected tool path differs from the App")
        absolute(tool["xcrunPath"])
        metadata = tool["metadata"]
        require(set(metadata) == metadata_fields and all(isinstance(value, str) and re.fullmatch(r"[0-9]+", value)
                for value in metadata.values()) and stat.S_ISREG(int(metadata["st_mode"]))
                and int(metadata["st_mode"]) & 0o111 and int(metadata["st_ino"]) > 0
                and int(metadata["st_size"]) > 0 and int(metadata["st_nlink"]) > 0,
                "Whole original current tool metadata differs")
    sdk = selected["sdk"]
    require(set(sdk) == {"selector", "path", "physicalPath", "version", "buildVersion"}
            and sdk["selector"] == "iphonesimulator" and sdk["path"] == raw["sdk-path"].strip()
            and sdk["version"] == raw["sdk-version"].strip() == producer["sdk"]["version"]
            and sdk["buildVersion"] == raw["sdk"].strip() == producer["sdk"]["buildVersion"]
            and sdk["physicalPath"] == producer["sdk"]["physicalPath"]
            and absolute(sdk["physicalPath"]).is_relative_to(physical),
            "Actual NativeUI SDK physical/version/build identities differ from the App")
    absolute(sdk["path"])
    info = plistlib.loads((current["app"] / "Info.plist").read_bytes())
    require(evidence["producerSDK"] == {key: info[key] for key in ("DTXcodeBuild", "DTSDKName", "DTSDKBuild")}
            and info["DTXcodeBuild"] == "27B52" and info["DTSDKName"] == "iphonesimulator" + sdk["version"]
            and raw["sdk"].strip() == info["DTSDKBuild"],
            "The genuine App and current NativeUI compiler SDK build differ")
    runtime = evidence["runtime"]
    inventory = json.loads(original_query(custody, runtime, output, "runtime-inventory",
                            ["xcrun", "simctl", "list", "--json"], 120, source_root))
    request = custody.json(ref(record["request"]), 16 * MIB)
    plan = request["runtime"]
    selected_runtime = runtime["selected"]
    require(request["toolchain"] == APPLICATION_TOOLCHAIN
            and request["appSource"] == record["compilerSource"]
            and plan["buildBinding"] == "ACTUAL_PRECREATION_ORIGINAL_INVENTORY"
            and selected_runtime["identifier"] == plan["identifier"]
            and selected_runtime["version"] == plan["version"] == "27.0" and selected_runtime["isAvailable"] is True
            and isinstance(selected_runtime["buildversion"], str) and selected_runtime["buildversion"]
            and (plan["build"] is None or plan["build"] == selected_runtime["buildversion"])
            and [row for row in inventory["runtimes"] if row.get("identifier") == plan["identifier"]] == [selected_runtime]
            and runtime["devicesCreated"] == runtime["devicesBooted"] == 0 and runtime["runtimeAccepted"] is False,
            "The original runtime inventory must bind one actual available build without runtime credit")
    return {"original": record["toolchain"], "xcode": raw["xcode"], "swift": raw["swift"],
            "producerSDK": evidence["producerSDK"], "selectedToolchain": selected, "runtime": selected_runtime,
            "originalQueriesClosed": 10, "runtimeAcceptance": False}
'''
old_pins=reader[reader.index('COMPILER_PINS = {'):reader.index('\nORIGINAL_HELPER = {')]
native_controls={NATIVE+name:ident(body(NATIVE+name)) for name in ('native_ui_build.py','native_ui_build_contract.json','native_ui_context.py','run.py')}
reader_pin=derive(READER_PATH,[
    ('whole-current-two-followed-two-preserved-producer-pins',old_pins,'COMPILER_PINS = '+repr(native_controls)),
    ('closed-current-toolchain-source-profile','PRODUCT_PREFIX = "native-ui/derived/Build/Products"\n',
     'PRODUCT_PREFIX = "native-ui/derived/Build/Products"\nAPPLICATION_TOOLCHAIN = '+repr(toolchain)+'\n'),
    ('same-application-compiler-identity-proof','                 "applicationResolution", "stageCopies", "compilerInputs", "nativeAndGenerated",\n',
     '                 "applicationResolution", "stageCopies", "toolchain", "compilerInputs", "nativeAndGenerated",\n'),
    ('actual-current-compiler-tools-sdk-and-original-queries',function(reader,'toolchain_join'),new_reader_function),
    ('literal-current-ui-compiler-phase-environment','phase["environment"] == {"DEVELOPER_DIR": "/Applications/Xcode_27.app/Contents/Developer",',
     'phase["environment"] == {"DEVELOPER_DIR": "/Applications/Xcode_27.2.app/Contents/Developer",'),
])

# Only exact source/control tuples are followed. Future source/product/run and
# allocation operands remain null and every activation flag remains false.
builder_path='Tools/PinkhaHostedAcceptance/build_application.py'
new_input_path='Tools/PinkhaHostedAcceptance/application_current_inputs.py'
old_input_path='Tools/PinkhaHostedAcceptance/current_inputs.py'
full_root=ROOT.parent/'full-application-xcode272-prepared1/after'
producer={name:ident((full_root/name).read_bytes()) for name in (builder_path,new_input_path)}
common_pins={name:ident(body(name)) for name in manifest['executingControls']}

def follow(value):
    if isinstance(value,list):return [follow(item) for item in value]
    if not isinstance(value,dict):return value
    result={key:follow(item) for key,item in value.items()}
    path=result.get('repositoryPath') or result.get('path')
    chosen={**shared,**common_pins,**native_controls,READER_PATH:reader_pin,**producer}
    if path==old_input_path and {'bytes','sha256','gitBlob'}<=set(result):
        result['repositoryPath']=new_input_path; result.update(producer[new_input_path])
    elif path in chosen and {'bytes','sha256','gitBlob'}<=set(result):result.update(chosen[path])
    for key,pin in chosen.items():
        if key in result and isinstance(result[key],dict) and {'bytes','sha256','gitBlob'}<=set(result[key]):
            result[key]={**result[key],**pin}
    return result

request_names=[p['path'] for p in json.loads((ROOT/'template-primary-index.json').read_bytes()) if p['path'].endswith('.json')]
request_names.append(NATIVE+'requests/current-native-ui.json')
for name in request_names:
    value=json.loads((BEFORE/name).read_bytes());new=follow(value)
    if '/requests/' in name:
        new['toolchain']=toolchain
        assert new.get('ready') is False
    if name==NATIVE+'requests/current-native-ui.json':
        new['commonSourceManifest'].update(manifest_pin)
        new['workflow'].update(ident(body(NATIVE+'workflow.proposal.yml')))
        assert new['compilerPlan']['contractSHA256']=='008d64d8b9ca9fd364294cf8ecd41f9dfda22ebfaeec3e70173d9d1b0973c10b'
        new['compilerPlan']['contractSHA256']=contract_pin['sha256']
    assert value!=new
    replace_json(name,new,'exact-current-control-pins-and-explicit-272-inactive-profile')

proof={'schema':'pinkha-application272-current-consumer-source-proof-v1','status':'PASS_SOURCE_ONLY',
       'sourceBase':'f7ce4474e94c9afe9456c5a51f64f03d7347f6d5','toolchain':toolchain,
       'runtimeFamilyUnchanged':'com.apple.CoreSimulator.SimRuntime.iOS-27-0',
       'newReadOnlyQueriesPerCurrentConsumer':6,'queryTimeoutSeconds':60,
       'existingOwnerDeadlinesResourcesAndMaximumCommandsUnchanged':True,
       'newProductBuildsRun':0,'newTestsRun':0,'sourceGenerationInvocations':0,'allRequestsRemainInactive':True,
       'nativeUICompilerFunctionBodiesUnchanged':True,
       'nativeUIOriginalResourcePolicyUnchanged':True,
       'nativeUIOneRootAdoptedUI02FixtureFollower':native_contract['applicationSourceFollower'],
       'originalNativeQueryOwnerBodyUnchanged':True,'originalNativeReaderQueryBodyUnchanged':True,
       'sharedReaderSourceProof':ident((ROOT/'shared-reader-source-proof.json').read_bytes()),
       'pairs':[{'path':p['path'],'before':p['before'],'after':p['after'],'operations':len(p['operations'])} for p in PAIRS]}
assert function((BEFORE/(NATIVE+'native_ui_context.py')).read_text(),'Queries')==function((AFTER/(NATIVE+'native_ui_context.py')).read_text(),'Queries')
assert function(reader,'original_query')==function((AFTER/READER_PATH).read_text(),'original_query')
for node in ast.parse((BEFORE/(NATIVE+'native_ui_build.py')).read_text()).body:
    if isinstance(node,(ast.FunctionDef,ast.ClassDef)):
        assert function((BEFORE/(NATIVE+'native_ui_build.py')).read_text(),node.name)==function((AFTER/(NATIVE+'native_ui_build.py')).read_text(),node.name)
unchanged={}
for pair in PAIRS:
    if not pair['path'].endswith('.py'):continue
    name=pair['path'];old=(BEFORE/name).read_text();new=(AFTER/name).read_text()
    names=[n.name for n in ast.parse(old).body if isinstance(n,(ast.FunctionDef,ast.ClassDef))]
    unchanged[name]={'wholeOriginalDefinitions':[n for n in names if function(old,n)==function(new,n)],
                     'changedOriginalDefinitions':[n for n in names if function(old,n)!=function(new,n)]}
proof['originalDefinitions']=unchanged
(ROOT/'consumer-whole-inverse.json').write_bytes(encode({'schema':'whole-utf8-source-splices-v1','pairs':PAIRS}))
(ROOT/'consumer-source-proof.json').write_bytes(encode(proof))
print(json.dumps({'status':proof['status'],'pairs':proof['pairs'],'originalDefinitions':unchanged},indent=2))
