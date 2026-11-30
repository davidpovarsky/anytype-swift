#!/usr/bin/env python3
"""Derive inactive exact-source receiver followers. No candidate imports or tests."""
import ast
import hashlib
import json
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
PREFIX = "Tools/PinkhaHostedMiniApps/"
APP_BASE = ROOT / "receiver-application-prepared1/after" / PREFIX
DATA_BASE = ROOT / "receiver-scoped-transport-prepared1/after" / PREFIX


def identity(raw):
    return {"bytes": len(raw), "sha256": hashlib.sha256(raw).hexdigest(),
            "gitBlob": hashlib.sha1(b"blob " + str(len(raw)).encode() + b"\0" + raw).hexdigest()}


def original(name, expected):
    raw = (APP_BASE / name).read_bytes()
    assert identity(raw)["gitBlob"] == expected, (name, identity(raw))
    target = HERE / "before" / PREFIX / name
    target.parent.mkdir(parents=True, exist_ok=True)
    if target.exists():
        assert target.read_bytes() == raw
    else:
        target.write_bytes(raw)
    return raw.decode()


def once(body, old, new):
    assert body.count(old) == 1, (old[:150], body.count(old))
    return body.replace(old, new, 1)


def save(name, body):
    raw = body.encode()
    ast.parse(raw, filename=name)
    path = HERE / "after" / PREFIX / name
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(raw)
    return identity(raw)


app = original("application_product_admission.py", "3328637a628cc93d35c57357c7e683cd5f6c558d")
app = once(app,
    '    """Admit only the original SDK or its exact one-path installer successor."""\n',
    '    """Admit only the original SDK and the two explicitly reviewed one-path successors."""\n')
app = once(app,
'''    reference = contract.get("sourceCompatibilityInstallerFollower")
    if selected == original:
        require(reference is None, "An unused source follower cannot change the original SDK scope")
        return {"originalSDK": original, "selectedSDK": selected, "installerOnlyFollower": None}
    require(selected == "31e2b2e15ed7498cf9555235290abed8d5cb616f" and isinstance(reference, dict),
            "A different Application SDK requires its own exact reviewed compatibility proof")
''',
'''    reference = contract.get("sourceCompatibilityInstallerFollower")
    native_reference = contract.get("sourceCompatibilityNativePreparationFollower")
    if selected == original:
        require(reference is None and native_reference is None,
                "An unused source follower cannot change the original SDK scope")
        return {"originalSDK": original, "selectedSDK": selected, "installerOnlyFollower": None,
                "nativePreparationFollower": None}
    installer_selected = "31e2b2e15ed7498cf9555235290abed8d5cb616f"
    require(selected in (installer_selected, "9e35545895e5da16fc7f8e961ee6d42cc75e2140")
            and isinstance(reference, dict),
            "A different Application SDK requires its own exact reviewed compatibility proof")
''')
app = once(app, '                "commit": selected, "tree": "8676e2e6629a29be658ae6a2667eb297e41f8ffc", "parents": [original]}',
               '                "commit": installer_selected, "tree": "8676e2e6629a29be658ae6a2667eb297e41f8ffc", "parents": [original]}')
app = once(app,
'''    return {"originalSDK": original, "selectedSDK": selected, "installerOnlyFollower": reference,
            "genericDescendantAcceptance": False, "compiledRowException": False}
''',
'''    native_lineage = None
    if selected == installer_selected:
        require(native_reference is None, "An unused native-preparation follower is not admitted")
    else:
        require(isinstance(native_reference, dict)
                and isinstance(contract.get("sourceCompatibilityCompanionFollower"), dict),
                "The exact native-preparation and companion diagnostic followers must both be retained")
        native = json.loads(whole(custody.read(native_reference, MIB),
            (5031, "4a2abd80a70230b8089bca7243ae8bb79d6b2b8e585fcdabdc9d3bae1aa10da3",
             "f1d9d64a5e88d1ca553f03bf5b3b576881913157")))
        require(native["schema"] == "hanlin-cross-app-native-source-batch-follower-v1"
                and native["status"] == "PASS_SOURCE_SCOPED_NATIVE_INSTALLER_FOLLOWER"
                and native["applicationSDK"] == {"originalCommit": installer_selected,
                    "originalTree": "8676e2e6629a29be658ae6a2667eb297e41f8ffc",
                    "commit": selected, "tree": "72a88a9a39b3d17939a0c264fcfc7cf44fb032bb",
                    "parents": [installer_selected]}
                and native["originalCompatibility"] == follower["originalCompatibility"]
                and native["declaredMembership"]["gitBlob"] == "d99d8b0ca43a77e68db1cff338bfc774883c1fbd"
                and native["exactPredecessorFollowers"] == {
                    "SDKInstaller": "77e9e45e7e0b09559f9ba3ff3a02806325086e8e",
                    "companionDiagnostic": "899449bff40ea54336d6f1251d7524c5c7af52b5"}
                and native["companion"] == {**contract["companion"]["source"],
                    "productSourceCommit": proof["sourceBases"]["companionProductSource"]}
                and native["allowedScopes"] == proof["allowedScopes"]
                and native["disallowedClaims"] == proof["disallowedClaims"],
                "The exact one-parent native-source follower has another source or scope")
        changes = native["changes"]
        require(len(changes) == 1 and changes[0]["path"] == "Scripts/SDK/native_artifacts.py"
                and changes[0]["mode"] == "100755"
                and changes[0]["before"] == {"gitBlob": "22f7dd65008f82310aff83d623d51065906cb7f5",
                    "bytes": 51056, "sha256": "7077bb4a58244fd9655af78a91b10faf889521a4a30c1584734a7d8c1c809065"}
                and changes[0]["after"] == {"gitBlob": "a76e16ea0f318955da8ba92416b93384dfa19be3",
                    "bytes": 53764, "sha256": "a6b7fde371e7268b2ce38d88a926c6715ca63ff8560099489eaeaf09c7f23164"}
                and changes[0]["classification"] == "EXACT_NATIVE_SOURCE_OBJECT_TRANSPORT_ONLY"
                and native["preserved"]["receiverJoinRows"] == 18
                and native["preserved"]["pairedPhysicalRows"] == 16
                and native["preserved"]["companionPrimaryOnlyRows"] == 2
                and all(native["preserved"][key] == 0 for key in
                    ("changedCompiledOrRuntimeRows", "changedPublicProtocolRows", "changedManifestRows", "changedSDKTestRows"))
                and native["runtime"]["sourceOnly"] is True
                and all(value is None for key, value in native["runtime"].items() if key != "sourceOnly"),
                "The native-source follower cannot replace source rows, product evidence or runtime acceptance")
        native_lineage = {"reference": native_reference, "source": native["applicationSDK"],
            "repositoryPath": changes[0]["path"], "mode": changes[0]["mode"],
            "selectedSource": changes[0]["after"], "originalSource": changes[0]["before"],
            "actualInstalledGraphProductRuntimeConferred": False}
    return {"originalSDK": original, "selectedSDK": selected, "installerOnlyFollower": reference,
            "installerFollowerSDK": installer_selected, "nativePreparationFollower": native_lineage,
            "genericDescendantAcceptance": False, "compiledRowException": False}
''')

companion_function = '''def compatibility_companion_source(custody, contract, proof):
    """Keep the failed39a source and exact19a diagnostic sibling distinct."""
    original = proof["companionControlCandidate"]
    selected = contract["companion"]["source"]
    reference = contract.get("sourceCompatibilityCompanionFollower")
    if selected == {"commit": original["sourceCommit"], "tree": original["sourceTree"]}:
        require(reference is None, "An unused companion source follower is not admitted")
        return original, None
    require(selected == {"commit": "19a2914573ae281f2cb41510abd78e4543d63734",
                "tree": "3b9d810aa94619e679911d0cf54eee212a8d1ec5"} and isinstance(reference, dict),
            "A different companion requires its own exact reviewed compatibility proof")
    follower = json.loads(whole(custody.read(reference, MIB),
        (9878, "237d06883df462071aa12d6566145a16f8a311632ed994fe39bd0fc96bc479dc",
         "899449bff40ea54336d6f1251d7524c5c7af52b5")))
    source = follower["companion"]
    require(follower["schema"] == "hanlin-cross-app-companion-diagnostic-source-follower-v1"
            and follower["status"] == "PASS_SOURCE_SCOPED_DIAGNOSTIC_ONLY_FOLLOWER"
            and source == {"previousCommit": original["sourceCommit"], "previousTree": original["sourceTree"],
                **selected, "parents": [original["soleParent"]],
                "productSourceCommit": proof["sourceBases"]["companionProductSource"],
                "relationship": "EXACT_SIBLINGS_OF_4F_NOT_ANCESTRY_WAIVER"}
            and follower["originalCompatibility"]["gitBlob"] == "664373089cd693ddd1cdb871544235b565c55d57"
            and follower["installerFollower"]["gitBlob"] == "77e9e45e7e0b09559f9ba3ff3a02806325086e8e"
            and follower["declaredMembership"]["gitBlob"] == "d99d8b0ca43a77e68db1cff338bfc774883c1fbd"
            and follower["allowedScopes"] == proof["allowedScopes"]
            and follower["disallowedClaims"] == proof["disallowedClaims"]
            and follower["preserved"]["receiverJoinRows"] == 18
            and follower["preserved"]["pairedPhysicalRows"] == 16
            and follower["preserved"]["companionPrimaryOnlyWitnesses"] == 2
            and all(follower["preserved"][key] == 0 for key in
                ("changedCompiledOrRuntimeRows", "changedPublicProtocolRows", "changedManifestRows", "changedSDKTestRows"))
            and follower["runtime"]["product"] is follower["runtime"]["crossAppAcceptance"] is None
            and follower["runtime"]["actualNewDiagnosticResult"] is None
            and follower["runtime"]["original39aOverall"] == "FAIL"
            and follower["runtime"]["original39aPairedWitnessedClosure"] is False,
            "Diagnostic source classification cannot become product, closure or runtime acceptance")
    replacements = {
        "Scripts/ProductSplit/sdk_mini_composition.py": (153911,
            "a6abe65d6e2a65c61deb998aa090a0e8558ae064d891d3180a7e836e118c0183",
            "eadeaec40d2cb23f772896ed3cae910ddda4cb34"),
        "Scripts/ProductSplit/sdk_mini_composition_inputs.json": (1509228,
            "afa230da11b2d66ac1ca27a720ff7eba01146a2c7e8225ef3c9e479213c5997e",
            "9d8e1c56f712136cb626d5de8293782f52eb106f"),
        "Scripts/Runtime/current_preparation_reuse.py": (76042,
            "60c43d0165228b71a93809f0a9d0904a31d5f8951f61ee4336c53c3fbe5902c9",
            "80614bbe5ec2f03caef946360f2ce96468f5b8dc"),
    }
    diagnostic = follower["processDiagnosticDifference"]
    require(diagnostic == follower["processDiagnosticCorrection"]["runner"]
            and diagnostic["path"] == "Scripts/ProductSplit/run_paired_acceptance.py"
            and diagnostic["mode"] == "100644"
            and diagnostic["before"] == {"bytes": 123158,
                "sha256": "d13dd6305374a9bfa585d5eaabdbee6ab48c64a4dee708d1b233a83b70dded95",
                "gitBlob": "cc704a7cee2302a15ef3b0b00824dddceec9fdf2"}
            and diagnostic["after"] == {"bytes": 128139,
                "sha256": "e8f80814d5894a9075b4830d0727cdc133fdee9b84cc38e52e3ff8364f72c0c7",
                "gitBlob": "cf55338be9916c667c51536e63f0079bff65f730"},
            "Only the exact diagnostic-only paired runner source is admitted")
    original_rows = {row["path"]: row for row in original["sourcePaths"]}
    changes = {row["path"]: row for row in follower["selectedChanges"]}
    require(len(original_rows) == 7 and len(changes) == len(follower["selectedChanges"]) == 4
            and set(changes) == set(replacements) | {diagnostic["path"]}
            and diagnostic["path"] not in original_rows,
            "The exact three control replacements and separate diagnostic row are required")
    rows = []
    for row in original["sourcePaths"]:
        name = row["path"]
        if name in replacements:
            size, sha256, git = replacements[name]
            change = changes[name]
            require(change["mode"] == row["mode"] == "100644"
                    and change["beforeGitBlob"] == row["identity"]["gitBlob"]
                    and change["afterGitBlob"] == git
                    and change["classification"] == "EXACT_CONTROL_SOURCE_AND_RECEIPT_BINDING",
                    "A companion control change lacks its exact before/after source identity")
            rows.append({**row, "identity": {"bytes": size, "sha256": sha256, "gitBlob": git}})
        else:
            rows.append(row)
    change = changes[diagnostic["path"]]
    require(change["mode"] == diagnostic["mode"]
            and change["beforeGitBlob"] == diagnostic["before"]["gitBlob"]
            and change["afterGitBlob"] == diagnostic["after"]["gitBlob"]
            and change["classification"] == "DIAGNOSTIC_ONLY_PROCESS_OBSERVATION",
            "The paired diagnostic source cannot become a general control-path exception")
    rows.append({"path": diagnostic["path"], "mode": diagnostic["mode"], "change": "M",
                 "identity": diagnostic["after"]})
    active = follower["activeSpecification"]
    require(active["gitBlob"] == replacements["Scripts/ProductSplit/sdk_mini_composition_inputs.json"][2]
            and active["approvedInactiveGitBlob"] == "5476de6318efcba9ac05be82e2819e3165809373"
            and active["onlyActivationDifference"] == {"path": "/ready", "before": False, "after": True},
            "The new companion specification must retain its original one-Boolean activation")
    candidate = {"sourceCommit": selected["commit"], "sourceTree": selected["tree"],
        "soleParent": original["soleParent"], "sourcePaths": rows,
        "changedProductionPaths": [], "changedTestMethods": [], "runtimeResult": None}
    lineage = {"reference": reference, "source": source, "selectedControlPaths": len(rows),
        "processDiagnosticDifference": diagnostic,
        "originalFailure": follower["processDiagnosticCorrection"]["originalFailure"],
        "genericDescendantAcceptance": False, "oldFailurePromoted": False,
        "productOrRuntimeAcceptanceConferred": False}
    return candidate, lineage


'''
app = once(app, 'def source_compatibility(custody, contract, receipt, state, producer, base):\n',
           companion_function + 'def source_compatibility(custody, contract, receipt, state, producer, base):\n')
app = once(app,
'''    candidate = proof["companionControlCandidate"]
    companion = contract["companion"]
    application_source = compatibility_application_source(custody, contract, receipt, proof)
''',
'''    candidate, companion_source = compatibility_companion_source(custody, contract, proof)
    companion = contract["companion"]
    application_source = compatibility_application_source(custody, contract, receipt, proof)
    native_follower = application_source["nativePreparationFollower"]
    if native_follower is not None:
        require(state["sourceContract"]["bootstrap"][native_follower["repositoryPath"]]
                == native_follower["selectedSource"],
                "The actual Application source contract did not select the exact native-preparation follower")
''')
app = once(app, '        "applicationSourceLineage": application_source,\n',
               '        "applicationSourceLineage": application_source, "companionSourceLineage": companion_source,\n')
app_pin = save("application_product_admission.py", app)

reuse = original("companion_reuse_admission.py", "4f5c3112640c32cd0cbb0406436b249a71872d9d")
literal_changes = [
    ('CONTROLLER = (153793, "5dc7384dc945ef8cb3d2d775c9acf349abe5fb566ba0a55bf82aba2151c76ab9", "d815e555ed2dab84581fae80c7b5a2c500663f1b")',
     'CONTROLLER = (153911, "a6abe65d6e2a65c61deb998aa090a0e8558ae064d891d3180a7e836e118c0183", "eadeaec40d2cb23f772896ed3cae910ddda4cb34")'),
    ('len(approved_raw) == 1506899', 'len(approved_raw) == 1509229'),
    ('3657312492b99b116dcda3c596bd3d0f41a328da6b563781eaeec9f54aaf4c78', 'd06d589145eb82ce6365ed04a0fb4d654f99dec83aca8df339722d0c6689f267'),
    ('031b435cd6c09070aab8a2d86bc8768795bc4733', '5476de6318efcba9ac05be82e2819e3165809373'),
    ('len(executed_raw) == 1506898', 'len(executed_raw) == 1509228'),
    ('544578560477934b38c1fa51a24d315486026609c56d615a9b3cab26b214dce1', 'afa230da11b2d66ac1ca27a720ff7eba01146a2c7e8225ef3c9e479213c5997e'),
    ('bd26fdc9c3988201287f84cfe6629c3b7e626e49', '9d8e1c56f712136cb626d5de8293782f52eb106f'),
    ('len(helper_raw) == 75092', 'len(helper_raw) == 76042'),
    ('3b406035769274323ef994a91672ce965a52467520150fc2bfe4bfe080167758', '60c43d0165228b71a93809f0a9d0904a31d5f8951f61ee4336c53c3fbe5902c9'),
    ('73a5c66576aa0e9b51a69e708b8c00c830464522', '80614bbe5ec2f03caef946360f2ce96468f5b8dc'),
]
for old, new in literal_changes:
    reuse = once(reuse, old, new)
reuse = once(reuse,
'''    approved = json.loads(approved_raw)
    executed_ref = cfg["executedCompositionSpecification"]
''',
'''    approved = json.loads(approved_raw)
    require(cfg["source"] == {"commit": "19a2914573ae281f2cb41510abd78e4543d63734",
                "tree": "3b9d810aa94619e679911d0cf54eee212a8d1ec5"}
            and binding["source"]["commit"] == cfg["source"]["commit"]
            and binding["source"]["tree"] == cfg["source"]["tree"]
            and binding["source"]["parent"] == "4f1be30b4ee52e1d7836eea87464cf082382a4bf",
            "The diagnostic continuation is the exact reviewed direct4f sibling, not a descendant waiver")
    executed_ref = cfg["executedCompositionSpecification"]
''')
reuse = once(reuse,
'''    return approved, repository_join, fixture, history, executed_spec
''',
'''    diagnostic = approved["preparationEvidenceReuse"]["pairedProcessDiagnosticCorrection"]
    prior = diagnostic["originalFailure"]
    require(diagnostic["status"] == "EXACT_DIAGNOSTIC_SOURCE_BOUND_RUNTIME_PENDING"
            and prior["sourceCommit"] == "39a9301028d07a2fcc5f9d9d496d482501e985c3"
            and prior["sourceTree"] == "afceb1e338de5d6d79254fe3641c034d5a6a36d5"
            and prior["runID"] == "46410584428" and prior["overall"] == "FAIL"
            and prior["pairedWitnessedClosure"] is False and prior["product"] is None
            and diagnostic["globalProcessListingClaimed"] is False
            and diagnostic["unknownPIDSignalOrOwnershipAllowed"] is False,
            "The earlier diagnostic failure and unclosed observation cannot become product or closure credit")
    history["processDiagnosticPredecessor"] = {"originalFailure": prior,
        "selectedDiagnosticSource": diagnostic["runner"],
        "historicalFailurePromoted": False, "priorClosureClaimed": False,
        "newProductOrRuntimeAcceptanceConferred": False}
    return approved, repository_join, fixture, history, executed_spec
''')
reuse = once(reuse,
'''    paired_root = str(PurePosixPath(cfg["originalPairedEvidence"]).parent)
    phase_ref = path_ref(custody, paired_root + "/composition-paired.receipt.json")
''',
'''    paired_root = str(PurePosixPath(cfg["originalPairedEvidence"]).parent)
    adoption_ref = path_ref(custody, paired_root + "/composition-preparation-reuse-admission.json")
    adoption = custody.json(adoption_ref, 16 * MIB)
    diagnostic = approved["preparationEvidenceReuse"]["pairedProcessDiagnosticCorrection"]["runner"]
    census = adoption["sourceCensus"]
    require({key: prepared["currentPreparationAdmission"][key] for key in ("path", "bytes", "sha256")} == adoption_ref
            and adoption["schemaVersion"] == 1 and adoption["status"] == "REUSED_VERIFIED_CURRENT_PREPARATION"
            and adoption["currentSource"] == binding["source"]
            and str(adoption["currentRunID"]) == str(binding["runID"])
            and str(adoption["currentRunAttempt"]) == str(binding["runAttempt"])
            and adoption["currentContext"] == prepared["currentAdoptionContext"]
            and adoption["automaticTestFallback"] is False
            and adoption["completedAcceptanceReplayed"] is False
            and census["processDiagnosticDifference"] == diagnostic
            and census["reviewedControlPaths"] == sorted(approved["preparationEvidenceReuse"]["continuationSourcePaths"])
            and len(census["reviewedControlPaths"]) == 10
            and diagnostic["path"] not in census["reviewedControlPaths"]
            and census["testFixtureDifference"]["path"] != diagnostic["path"],
            "Actual preparation census must retain the separate exact diagnostic and fixture differences")
    for observed in (before, after):
        require({key: observed["rows"][diagnostic["path"]][key] for key in KEYS}
                == {**diagnostic["after"], "mode": diagnostic["mode"]},
                "The paired compiler did not use the exactly selected diagnostic runner source")
    phase_ref = path_ref(custody, paired_root + "/composition-paired.receipt.json")
''')
reuse = once(reuse,
'''        "pairedPhaseReceipt": phase_ref, "pairedPhaseStatus": phase["status"],
''',
'''        "pairedPhaseReceipt": phase_ref, "pairedPhaseStatus": phase["status"],
        "preparationSourceAdmission": adoption_ref, "processDiagnosticDifference": diagnostic,
        "globalProcessListingClaimed": False, "historicalDiagnosticFailurePromoted": False,
''')
reuse_pin = save("companion_reuse_admission.py", reuse)

for name, expected in (
        ("current_mounted_admission.py", "fdf1afe644d1f08adcaaa64675131a339cbaf25e"),
        ("current_file_isolation_admission.py", "a6474280f8b7bfd22743686145823f3cae9d8fb0")):
    body = original(name, expected)
    body = once(body, 'APPLICATION_ADMISSION_SHA = "cb033e2805f77db49dd979fd99b8028f335b8697989a2c0144a76bc8fd8a2762"',
                     'APPLICATION_ADMISSION_SHA = "' + app_pin["sha256"] + '"')
    body = once(body, 'COMPANION_REUSE_SHA = "7879e54efae04dd6c362ebcd907bab82af80334c839ca73241e670ad438ad035"',
                     'COMPANION_REUSE_SHA = "' + reuse_pin["sha256"] + '"')
    save(name, body)

print(json.dumps({"status": "SOURCE_DERIVED_AST_ONLY", "application": app_pin, "reuse": reuse_pin,
                  "candidateImports": 0, "testsExecuted": 0, "runtimeExecution": False}))
