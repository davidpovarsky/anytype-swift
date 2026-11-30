import ast
import copy
import difflib
import hashlib
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent
OUT = ROOT / "prepared2"
OUT.mkdir(exist_ok=False)


def identity(data):
    if isinstance(data, str):
        data = data.encode()
    return {"bytes": len(data), "sha256": hashlib.sha256(data).hexdigest(),
            "gitBlob": hashlib.sha1(b"blob " + str(len(data)).encode() + b"\0" + data).hexdigest()}


def write(name, value):
    if isinstance(value, str):
        value = value.encode()
    path = OUT / name
    path.parent.mkdir(exist_ok=True, parents=True)
    with path.open("xb") as stream:
        stream.write(value)
    return identity(value)


def dump(value):
    return json.dumps(value, indent=2, ensure_ascii=False) + "\n"


def replace(source, before, after):
    assert source.count(before) == 1, (before[:140], source.count(before))
    return source.replace(before, after, 1)


before_runner = (ROOT / "before/run_current_mounted_acceptance.py").read_text()
before_admission = (ROOT / "before/current_mounted_admission.py").read_text()
before_selection = (ROOT / "before/selection.py").read_text()
before_contract = (ROOT / "before/input-contract.json").read_text()
results = (ROOT / "authored/current_file_isolation_results.py").read_text()
boundary_tests = (ROOT / "authored/test_current_file_isolation_results.py").read_text()
results_id = identity(results)
profiles = {
    "heart-files-and-isolation": [
        ["heart-prepare", "AnytypeTests", "PinkhaMiniAppsNativePreparationTests/prepareMiniAppsDocument", 600],
        ["heart-return-ui", "PinkhaStage1AcceptanceUITests", "MiniAppsNativeAcceptanceUITests/testNativeEditorPickerTextStudioReturnAndColdReopen", 600],
        ["heart-file-ui", "PinkhaStage1AcceptanceUITests", "MiniAppsNativeAcceptanceUITests/testNativeFilesRoundTripColdReopenCancelAndReplay", 720],
        ["isolation-ui", "PinkhaStage1AcceptanceUITests", "MiniAppsNativeAcceptanceUITests/testPendingReturnsRespectEngineAndAccountAcrossColdReopen", 1620],
        ["isolation-native", "AnytypeTests", "PinkhaMiniAppsNativePreparationTests/verifyEngineAccountIsolationNativeHeartReadback", 600],
    ],
    "any-files-and-account-isolation": [
        ["heart-prepare", "AnytypeTests", "PinkhaMiniAppsNativePreparationTests/prepareMiniAppsDocument", 600],
        ["any-file-ui", "PinkhaStage1AcceptanceUITests", "MiniAppsNativeAcceptanceUITests/testAnyFileWorkshopRoundTripKeepsPendingForeignAccountAndNativeFiles", 1620],
    ],
}
methods = profiles["heart-files-and-isolation"] + profiles["any-files-and-account-isolation"][1:]
method_text = "METHODS = (\n" + "".join("    " + repr(tuple(row)) + ",\n" for row in methods) + ")\n"
method_text += 'PROFILE_METHODS = {\n    "heart-files-and-isolation": METHODS[:5],\n    "any-files-and-account-isolation": (METHODS[0], METHODS[5]),\n}\n'
method_text += 'PROFILE_STATUS = {\n    "heart-files-and-isolation": "PASS_CURRENT_FRESH_HEART_FILES_AND_ISOLATION_FIVE",\n    "any-files-and-account-isolation": "PASS_CURRENT_FRESH_ANY_FILES_AND_ISOLATION_TWO",\n}\n'
original_method_block = before_admission[before_admission.index("METHODS = ("):before_admission.index("REQUIRED_MOUNTED_SOURCES = {")]
admission = replace(before_admission, original_method_block, method_text)
admission = replace(admission, 'SCHEMA = "pinkha-current-mounted-product-input-v1"',
                    'SCHEMA = "pinkha-current-files-isolation-product-input-v1"')
admission = replace(admission, 'REQUIRED_MOUNTED_SOURCES = {\n',
    'REQUIRED_MOUNTED_SOURCES = {\n'
    '    "AnyTypeTests/Pinkha/PinkhaMiniAppsNativePreparationTests.swift":\n'
    '        "fbf92e77900cd402e070d53cb280e681967193a56461288d27d23ba9f61bb6eb",\n'
    '    "Anytype/Sources/Pinkha/Bootstrap/PinkhaEngineSceneView.swift":\n'
    '        "d0404dace85948e5f51f82a415b699ed544a35f7b47367cc4dc5e5bb06561775",\n')
admission = replace(admission,
    '    require(contract["schema"] == SCHEMA and contract["ready"] is True\n'
    '            and contract["methods"] == [list(row) for row in METHODS],\n'
    '            "Exact reviewed ready eight-method contract is required")',
    '    require(contract["schema"] == SCHEMA and contract["ready"] is True\n'
    '            and contract.get("profile") in PROFILE_METHODS\n'
    '            and contract["methods"] == [list(row) for row in PROFILE_METHODS[contract["profile"]]]\n'
    '            and contract["execution"]["freshDeviceAndCompanionRequired"] is True\n'
    '            and contract["execution"]["resumeExistingSimulator"] is False\n'
    '            and contract["execution"]["priorRuntimePassClaimed"] is False,\n'
    '            "Exact reviewed fresh-state profile and original method sequence required")')
admission = replace(admission, '"schema": "pinkha-current-mounted-product-admission-v1"',
                    '"schema": "pinkha-current-files-isolation-product-admission-v1"')

old_selection = before_selection[before_selection.index("MOUNTED_NATIVE_METHODS = ("):before_selection.index("\n\ndef require")]
new_selection = '''ISOLATION_NATIVE = "PinkhaMiniAppsNativePreparationTests/verifyEngineAccountIsolationNativeHeartReadback"
HEART_FILES = "MiniAppsNativeAcceptanceUITests/testNativeFilesRoundTripColdReopenCancelAndReplay"
ISOLATION_UI = "MiniAppsNativeAcceptanceUITests/testPendingReturnsRespectEngineAndAccountAcrossColdReopen"
ANY_FILES = "MiniAppsNativeAcceptanceUITests/testAnyFileWorkshopRoundTripKeepsPendingForeignAccountAndNativeFiles"
SWIFT_TESTING_METHODS = (PREPARE, ISOLATION_NATIVE)
TARGET_METHODS = {
    "AnytypeTests": (PREPARE, ISOLATION_NATIVE),
    "PinkhaStage1AcceptanceUITests": (UI_RETURN, HEART_FILES, ISOLATION_UI, ANY_FILES),
}
'''
selection = replace(before_selection, old_selection, new_selection)
selection = replace(selection,
    'Semantic method identities remain those in the original five-method profile.',
    'This separate source selects only the two fresh file/isolation profiles.\n'
    'The original mounted-eight selector remains unchanged.')
selection_id = identity(selection)
admission_id = identity(admission)

runner = replace(before_runner,
    before_runner[before_runner.index('"""'):before_runner.index('from __future__')],
    '"""Run one exact fresh file/isolation profile on admitted original products.\n\n'
    'This is separate from the unchanged mounted-eight route. Each profile owns a\n'
    'genuinely new simulator and installs the same qualified App/UI and companion\n'
    'products. Only the original Heart preparation creates native fixture state.\n'
    'No compilation, package resolution, native generation, device reset, registry\n'
    'mutation, synthetic return or artifact download is performed.\n"""\n')
runner = replace(runner, '"selection": "97365cb9c31bd54222e4696ded79c8919511a94c271806bc7ac987967ee39951"',
                 '"selection": "' + selection_id["sha256"] + '"')
runner = replace(runner, '    "file_acceptance": "56d5a19adb4ce7c2b945e8becab5808357dff9c12933f518e6a9c5e31af5e5e9",\n',
    '    "file_acceptance": "56d5a19adb4ce7c2b945e8becab5808357dff9c12933f518e6a9c5e31af5e5e9",\n'
    '    "isolation_acceptance": "72def94c96f36902439ccde96335a6bc4fa2bddb44615bf5ac84249cb2676015",\n'
    '    "current_file_isolation_results": "' + results_id["sha256"] + '",\n')
runner = replace(runner, '    gate = load(args.admission, "current_mounted_admission", args.admission_sha256)\n',
    '    gate = load(args.admission, "current_file_isolation_admission", args.admission_sha256)\n'
    '    profile = contract.get("profile")\n'
    '    require(profile in gate.PROFILE_METHODS, "Only the reviewed fresh file/isolation profiles may run")\n'
    '    methods = gate.PROFILE_METHODS[profile]\n')
runner = replace(runner, '"schema": "pinkha-current-mounted-miniapps-eight-execution-v1"',
                 '"schema": "pinkha-current-fresh-file-isolation-execution-v1", "profile": profile')
runner = replace(runner, '"phase": "CURRENT_MOUNTED_ADMISSION"', '"phase": "CURRENT_FRESH_FILE_ISOLATION_ADMISSION"')
runner = replace(runner,
    '                    "consumer_runtime_boundary", "file_acceptance"):',
    '                    "consumer_runtime_boundary", "file_acceptance",\n'
    '                    "isolation_acceptance", "current_file_isolation_results"):')
runner = replace(runner, '            "Current exact eight-method source selector changed")',
                 '            "The exact separate file/isolation selector union changed")')
runner = replace(runner, '        name = "PinkhaCurrentMounted-" + str(uuid.uuid4())',
                 '        name = "PinkhaFreshFiles-" + profile + "-" + str(uuid.uuid4())')
runner = replace(runner, '            label, target, method, timeout = gate.METHODS[index]',
                 '            label, target, method, timeout = methods[index]')
runner = replace(runner, '            descriptor_path = item["products"] / ("CurrentMounted-" + label + ".xctestrun")',
                 '            descriptor_path = item["products"] / ("FreshFiles-" + label + ".xctestrun")')
start = runner.index('        execute_method(1, ui_environment)\n')
end = runner.index('    except BaseException as error:\n        primary = error\n', start)
route = '''        # Every profile starts on the new device through the unchanged real
        # Heart account/Space/document preparation. Never import an old fixture
        # report or assume Mini8's final installed-companion state is fresh.
        outcome["originalFixturePreparation"] = {
            "method": methods[0][2], "sameRun": True, "fixture": fixture,
            "newDevice": udid, "syntheticReturnedBlocks": 0,
            "preparationRepeatedForDistinctDeviceIsNotAcceptanceReuse": True}
        if profile == "heart-files-and-isolation":
            execute_method(1, ui_environment)
            # These are the genuine two companion returns required by the
            # unchanged file UI and native isolation readback. They cannot be
            # replaced with strings written by preparation or a prior receipt.
            journals = [json.loads(raw(path)) for path in (support / "MiniAppsReceipts").glob("*/*.json")]
            completed = [row for row in journals if row.get("completed")]
            require(len(completed) == 2, "Two actual same-device Heart warm/cold receipts required")
            ordered = []
            for key in ("returnedText", "coldReturnedText"):
                matches = [row for row in completed
                           if [item.get("text") for item in row.get("additions", [])] == [fixture[key]]]
                require(len(matches) == 1 and len(matches[0]["insertedBlocks"]) == 1,
                        "Genuine Heart prerequisite insertion is incomplete")
                ordered.append(matches[0])
            request_ids = [str(uuid.UUID(row["requestID"])) for row in ordered]
            require(len(set(request_ids)) == 2, "Distinct original Heart callback identities required")
            write(evidence / "private-heart-prerequisite-receipts.json", ordered)
            for request_id in request_ids:
                paths = list((support / "MiniAppsReceipts").glob("*/" + request_id + ".json"))
                require(len(paths) == 1, "Original Heart prerequisite receipt path is ambiguous")
                write_bytes(evidence / ("private-heart-prerequisite-" + request_id + ".json"), raw(paths[0]))
        helpers["file_acceptance"].subprocess = OriginalHelperCommands(calls, "file", fixture_source, udid)
        staged = helpers["file_acceptance"].stage(fixture_source, udid, BUNDLE, evidence, run_id)
        bridge = gate.physical(staged["bridge"], directory=True)
        require(device_root in bridge.parents, "Original shared Bridge escaped the owned simulator")
        file_environment = dict(ui_environment, PINKHA_MINIAPPS_SHARED_BRIDGE=str(bridge),
            PINKHA_MINIAPPS_SOURCE_DATA=str(source_data), PINKHA_MINIAPPS_FILE_ARCHIVE=staged["archive"],
            PINKHA_MINIAPPS_FILE_ARCHIVE_SHA256=staged["archive_sha256"],
            PINKHA_MINIAPPS_FILE_REPORT_NAME=staged["report_name"])
        outcome["freshInstallation"] = {
            "originalPackageSHA256": staged["archive_sha256"],
            "actualInstallRequiredBySelectedUI": True,
            "alreadyInstalledPackageMayBeReused": False,
            "registryOrBridgeMutatedByController": False}
        if profile == "heart-files-and-isolation":
            execute_method(2, file_environment)
            file_proof = helpers["file_acceptance"].verify(staged, source_data, fixture, BUNDLE, evidence)
            write_bytes(evidence / "private-heart-file-ui.original.json", raw(bridge / staged["report_name"]))
            isolation_name = "original-engine-account-ui-" + run_id.removeprefix("local-") + ".json"
            isolation_environment = dict(file_environment, PINKHA_MINIAPPS_ISOLATION_REPORT_NAME=isolation_name)
            execute_method(3, isolation_environment)
            execute_method(4, isolation_environment)
            isolation_proof = helpers["isolation_acceptance"].verify(
                source_data, bridge, fixture, BUNDLE, evidence, isolation_name)
            write_bytes(evidence / "private-isolation-ui.original.json", raw(bridge / isolation_name))
            write_bytes(evidence / "private-isolation-native.original.json",
                        raw(support / "miniapps-engine-account-native-readback.json"))
            outcome.update(genuineHeartWarmColdPrerequisites=2,
                actualCompanionInvocations=10, fileRoundTripStatus=file_proof["status"],
                engineAccountIsolationStatus=isolation_proof["status"],
                newAcceptanceMethods=3, originalFixturePrerequisiteMethods=2)
        else:
            execute_method(1, file_environment)
            any_file_proof = helpers["current_file_isolation_results"].verify_any_files(
                staged, source_data, fixture, BUNDLE, evidence, raw, write_bytes, write)
            outcome.update(actualAnyFileResult=any_file_proof,
                actualCompanionInvocations=8, newAcceptanceMethods=1,
                originalFixturePrerequisiteMethods=1)
        require(outcome["testCommandsInvoked"] == outcome["testMethodsExecuted"] == len(methods)
                and len(outcome["methods"]) == len(methods)
                and all(row["status"] == "PASS_ACTUAL_ORIGINAL_METHOD" for row in outcome["methods"]),
                "The exact fresh file/isolation method cohort did not finish")
        outcome.update(status=gate.PROFILE_STATUS[profile],
            originalMountedEightAcceptanceClaimed=False, priorRuntimePassReused=False,
            coldAnyRequiredUserInteraction=["open original saved account", "open original Space"],
            callbackDrivenAccountSelectionClaimed=False, nativeMutationAndBridgeACKAtomicClaimed=False)
'''
runner = runner[:start] + route + runner[end:]
runner = replace(runner,
    '    require(primary is None and outcome["status"] == "PASS_CURRENT_MOUNTED_EIGHT_SCOPED_METHODS",\n'
    '            "Current mounted execution failed; original failure and partial results are retained")',
    '    require(primary is None and outcome["status"] == gate.PROFILE_STATUS[profile],\n'
    '            "Fresh file/isolation execution failed; original failure and partial results are retained")')
runner_id = identity(runner)

operational = {
    "Tools/MiniApps/run_current_file_isolation_acceptance.py": runner,
    "Tools/MiniApps/current_file_isolation_admission.py": admission,
    "Tools/MiniApps/current_file_isolation_selection.py": selection,
    "Tools/MiniApps/current_file_isolation_results.py": results,
    "Tools/MiniApps/test_current_file_isolation_results.py": boundary_tests,
}
for path, body in operational.items():
    write("after/" + path, body)

source = {"commit": "e156736406627502d513aade9c91d5fbbb5666ad",
          "tree": "477e6de3edbcc69028a0359c9c64af00dcd97008"}
contract_names = {}
for profile, selected in profiles.items():
    contract = json.loads(before_contract)
    contract["schema"] = "pinkha-current-files-isolation-product-input-v1"
    contract["profile"] = profile
    contract["ready"] = False
    contract["status"] = "INACTIVE_CURRENT_APP8_FRESH_PROFILE_PRODUCTS_AND_RESOURCE_WINDOW_UNBOUND"
    contract["methods"] = selected
    contract["execution"].update(freshDeviceAndCompanionRequired=True, resumeExistingSimulator=False,
                                 priorRuntimePassClaimed=False, originalMountedEightAcceptanceClaimed=False)
    for role, name, ident in (("runner", "run_current_file_isolation_acceptance.py", runner_id),
                              ("admission", "current_file_isolation_admission.py", admission_id)):
        contract["controls"][role] = {"path": None, "repository": "davidpovarsky/anytype-swift",
            "repositoryPath": "Tools/MiniApps/" + name, **ident}
    for key, name, ident in (("selection", "current_file_isolation_selection.py", selection_id),
                             ("current_file_isolation_results", "current_file_isolation_results.py", results_id),
                             ("isolation_acceptance", "isolation_acceptance.py", identity((ROOT / "original/isolation_acceptance.py").read_bytes()))):
        contract["controls"]["helpers"][key] = {"path": None, "repository": "davidpovarsky/anytype-swift",
            "repositoryPath": "Tools/MiniApps/" + name, **ident}
    count = len(selected)
    contract["resources"].update(derivedWorstCaseDirectCalls=190 + count * 5,
        sumOfDeclaredChildTimeoutSeconds=17550 + 780 * count + sum(row[3] for row in selected))
    contract["app"]["source"] = source
    contract["fixtureCheckout"]["requiredCommit"] = source["commit"]
    contract["app"]["sourceObservation"] = (
        "Exact App8 source selection only, including the callback drain fix and original64/10 compiler membership. "
        "No App8 successful product/receipt is claimed. All actual artifact/product/custody references remain null; "
        "Root must bind independently qualified same-product App/UI and genuine companion originals before activation.")
    contract["app"]["builderSource"].update(gitBlob="a3f081ecfee793922804b7720e3787164f53a37b", bytes=82873,
        sha256="37e13ad4e1913d8ee9fa139243a21865eb414cd7ad7cc8d747bc1579ccd8675a", mode="100755")
    contract["sharedBuiltProductSelection"].update({
        "relationship": "same qualified App8 App/UI and genuine current companion as the separate original Mini8 route",
        "originalMini8SelectorsOrSourceChanged": False,
        "productRefs": None, "priorRuntimePassUsedAsFreshFixture": False,
        "ownedState": "one new simulator per profile; no simulator erase, uninstall, registry rewrite or copied native store",
        "sourceCommit": source["commit"], "sourceTree": source["tree"]})
    contract["activationRequirements"] = [
        "Root reviewed exact controls and this complete ready input contract; all current App8/companion/product/physical custody references qualified",
        "Current original App/UI source snapshots,64/10 compiler FileLists, all29 modules, full56 dependencies/native/generated/SDK original checks remain strict",
        "Genuine current companion lifetime five PASS and complete1024+1/explicit Platform-lock physical source joins; current references are null",
        "Fresh actual original Mac toolchain/runtime and both original locks; protected2F225 device never selected or changed",
        "Measured full product clones + fresh simulator + test results/logs/temporary growth allowance fits2GiB live +128MiB concurrent reserve; maximumOwnedBytes remains null until qualified",
        "One Root-owned sequential invocation for this profile. The original selected UI itself must observe FileWorkshop absent before actual install",
        "Do not append to Mini8's installed state, copy a native store, manufacture Heart returns, or replay previously accepted unchanged methods as acceptance"]
    contract["scopeExclusions"] = [
        "Original Mini8 aggregate, mounted R1/R2 fixture tests and native adapter/replay cohorts are not executed by this route",
        "External Otzaria/SDK65bc/5000-record migration and W1/W2 owned cohorts are not executed or credited",
        "iPhone/iPad matrix, HE locale, light/dark matrix, physical device, sync/performance and fullC-F/T2-T6 are not implied",
        "The original Heart preparation is required separately on each new device; no historical execution result substitutes for fresh native state"]
    name = "Tools/MiniApps/current_" + profile.replace("-", "_") + ".ready-false.json"
    body = dump(contract)
    operational[name] = body
    write("after/" + name, body)
    contract_names[profile] = {"repositoryPath": name, **identity(body)}

workflow = {"schema": "pinkha-current-fresh-file-isolation-two-job-workflow-v1", "ready": False,
    "owner": "Root", "status": "INACTIVE_ORIGINAL_MAC_OWNER_ROUTE", "source": source,
    "runner": {"repositoryPath": "Tools/MiniApps/run_current_file_isolation_acceptance.py", **runner_id},
    "admission": {"repositoryPath": "Tools/MiniApps/current_file_isolation_admission.py", **admission_id},
    "order": list(profiles), "runConcurrently": False,
    "originalMini8": {"runnerGitBlob": "ce0971472c24c526eb2bc3a0920c5045c09827b9",
        "sourceOrSelectorChanges": 0, "aggregateAcceptanceClaimedHere": False,
        "priorFixtureReuse": False,
        "scheduling": "This is a separate missing-file/isolation workflow, not an extra tail of Mini8. Root binds one schedule and preserves actual prior scope; no automatic Mini8 invocation occurs."},
    "jobs": [{"profile": profile, "input": contract_names[profile], "ready": False,
        "argv": ["/opt/homebrew/opt/python@3.12/bin/python3.12", "<exact-reviewed-runner>",
            "--contract", "<exact-activated-" + profile + "-contract>", "--contract-sha256", "<whole-contract-sha256>",
            "--admission", "<exact-reviewed-admission>", "--admission-sha256", admission_id["sha256"],
            "--root", "<new-owned-root-for-" + profile + ">"],
        "methodSelectors": [row[1] + "/" + row[2] + ("()" if row[1] == "AnytypeTests" else "") for row in selected],
        "newAcceptanceMethods": 3 if len(selected) == 5 else 1,
        "genuineFreshFixturePrerequisiteMethods": 2 if len(selected) == 5 else 1,
        "maximumDirectOwnerCalls": 256, "derivedWorstCaseDirectCalls": 190 + 5 * len(selected),
        "sumDeclaredChildTimeoutSeconds": 17550 + 780 * len(selected) + sum(row[3] for row in selected),
        "phaseSeconds": 30000, "cleanupSeconds": 600,
        "maximumOwnedBytes": None, "sameQualifiedProductReferences": True,
        "shutdownAndRetainOwnedDevice": True, "reusePreviousJobDevice": False,
        "activationOrDispatchPerformed": False} for profile, selected in profiles.items()],
    "aggregate": {"activeSecondsAtMost": 60000, "cleanupSecondsAtMost": 1200,
        "directOwnerCallsAtMost": 512, "derivedDirectCalls": 415,
        "sumDeclaredChildTimeoutSeconds": 46920, "freshDeviceCount": 2,
        "testInvocations": 7, "uniqueMethodIdentities": 6,
        "fixturePrerequisiteInvocations": 3, "newAcceptanceInvocations": 4,
        "oneOwner256CommandCapNotReinterpreted": True},
    "allocation": {"liveFloorBytes": 2147483648, "concurrentReserveBytes": 134217728,
        "formula": "fresh free >=2GiB +128MiB + separately-qualified maximumOwnedBytes for that job; second job free-space admission includes the retained first job/device without credit for undeleted data",
        "qualifiedMaximumOwnedBytes": None, "capacityClaimed": False,
        "includes": ["both complete App/UI product clones", "complete companion clone", "new owned simulator",
                     "all xcresult/attachments/logs/temporary growth", "private original state/receipt copies"]},
    "actualAppProducts": None, "actualCompanionProducts": None, "runtimeAcceptance": "NOT_RUN"}
workflow_body = dump(workflow)
workflow_path = "Tools/MiniApps/current_fresh_files_isolation_workflow.ready-false.json"
operational[workflow_path] = workflow_body
write("after/" + workflow_path, workflow_body)

pairs = [
    ("Tools/MiniApps/run_current_mounted_acceptance.py", "Tools/MiniApps/run_current_file_isolation_acceptance.py", before_runner, runner),
    ("Tools/MiniApps/current_mounted_admission.py", "Tools/MiniApps/current_file_isolation_admission.py", before_admission, admission),
    ("Tools/MiniApps/selection.py", "Tools/MiniApps/current_file_isolation_selection.py", before_selection, selection),
]
for profile, item in contract_names.items():
    pairs.append(("Tools/MiniApps/current_mounted_inputs.ready-false.json", item["repositoryPath"],
                  before_contract, operational[item["repositoryPath"]]))
inverse = {"schema": "pinkha-whole-original-derived-byte-inverses-v1", "baseSource": source,
    "sourceOriginalsModified": False, "pairs": []}
diffs = []
declarations = []
for before_path, after_path, before, after in pairs:
    left, right = before.encode(), after.encode()
    a, b = left.splitlines(keepends=True), right.splitlines(keepends=True)
    ao, bo = [0], [0]
    for line in a: ao.append(ao[-1] + len(line))
    for line in b: bo.append(bo[-1] + len(line))
    ops = [{"beforeOffset": ao[i], "afterOffset": bo[x],
            "before": b"".join(a[i:j]).decode(), "after": b"".join(b[x:y]).decode()}
           for tag, i, j, x, y in difflib.SequenceMatcher(a=a, b=b, autojunk=False).get_opcodes() if tag != "equal"]
    forward, reverse = left, right
    for op in reversed(ops):
        old, new = op["before"].encode(), op["after"].encode()
        assert forward[op["beforeOffset"]:op["beforeOffset"] + len(old)] == old
        forward = forward[:op["beforeOffset"]] + new + forward[op["beforeOffset"] + len(old):]
        assert reverse[op["afterOffset"]:op["afterOffset"] + len(new)] == new
        reverse = reverse[:op["afterOffset"]] + old + reverse[op["afterOffset"] + len(new):]
    assert forward == right and reverse == left
    inverse["pairs"].append({"beforePath": before_path, "afterPath": after_path,
        "before": identity(left), "after": identity(right), "operations": ops,
        "wholeForwardPASS": True, "wholeInversePASS": True})
    write("before/" + before_path, before) if not (OUT / "before" / before_path).exists() else None
    diffs.extend(difflib.unified_diff(before.splitlines(True), after.splitlines(True),
                                    fromfile=before_path, tofile=after_path))
    if after_path.endswith(".py"):
        def decls(text):
            lines = text.splitlines(keepends=True)
            return {n.name: "".join(lines[n.lineno-1:n.end_lineno]) for n in ast.parse(text).body
                    if isinstance(n, (ast.FunctionDef, ast.ClassDef, ast.AsyncFunctionDef))}
        old, new = decls(before), decls(after)
        declarations.append({"beforePath": before_path, "afterPath": after_path,
            "unchanged": [k for k in old if new.get(k) == old[k]],
            "changed": [k for k in old if k in new and new[k] != old[k]],
            "added": [k for k in new if k not in old], "removed": [k for k in old if k not in new]})
inverse["selectedTreeElements"] = [{"path": name, "mode": "100644", "type": "blob", **identity(body), "change": "add"}
                                    for name, body in operational.items()]
inverse["treeInverse"] = {"operation": "remove only these eight new paths; all existing paths unchanged",
                           "baseTree": source["tree"], "existingTreeModesChanged": False,
                           "baseBeforeimagesAbsentProof": "pending primary Tools/MiniApps subtree membership check"}
write("whole-source-inverse.json", dump(inverse))
write("whole-source.diff", "".join(diffs))
write("declaration-preservation.json", dump(declarations))
ast_rows = []
for path, body in operational.items():
    if path.endswith(".py"):
        ast.parse(body, filename=path)
        ast_rows.append({"path": path, **identity(body), "actualASTParse": "PASS", "sourceImported": False})
    else:
        json.loads(body)
write("local-static-qualification.json", dump({"schema": "pinkha-file-isolation-static-source-qualification-v1",
    "status": "PASS_SOURCE_COMPOSITION_AND_AST_RUNTIME_NOT_RUN", "ast": ast_rows,
    "wholeInversePairs": len(pairs), "wholeInverseOperations": sum(len(row["operations"]) for row in inverse["pairs"]),
    "originalOwnerChanged": False, "originalMini8Changed": False, "productOrUITestsExecuted": 0,
    "profiles": profiles, "newSelectedPaths": len(operational), "declarations": declarations}))
print(dump({"operational": {p: identity(s) for p, s in operational.items()},
            "inversePairs": len(pairs), "inverseOperations": sum(len(row["operations"]) for row in inverse["pairs"]),
            "declarations": declarations, "astParses": len(ast_rows)}))
