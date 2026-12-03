"""Source-data and AST inspection only; no candidate import or execution."""
from pathlib import Path
import ast
import copy
import hashlib
import json
import re

ROOT = Path(__file__).parent
AFTER = ROOT / "after/Tools/OwnerRelease"
BASE = "9b2d9f1e49812fb3cbdb64fac7dd2d7cfd7148bd"
TREE = "a5998e6b3f9e05973287788dec2b99ea27030361"


def pin(raw):
    return {"bytes": len(raw), "sha256": hashlib.sha256(raw).hexdigest(),
            "gitBlob": hashlib.sha1(b"blob " + str(len(raw)).encode() + b"\0" + raw).hexdigest()}


def save(name, value):
    (ROOT / name).write_text(json.dumps(value, indent=2) + "\n")


def declarations(raw):
    text = raw.decode(); lines = text.splitlines(keepends=True)
    tree = ast.parse(text); result = {}
    def walk(items, prefix=""):
        for node in items:
            if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)):
                start = min([node.lineno] + [d.lineno for d in node.decorator_list])
                body = "".join(lines[start-1:node.end_lineno]).encode()
                result[prefix + node.name] = {"body": body, "line": start, "endLine": node.end_lineno,
                    "kind": type(node).__name__, **pin(body)}
                if isinstance(node, ast.ClassDef):
                    walk(node.body, prefix + node.name + ".")
    walk(tree.body)
    return tree, result


inverse = json.loads((ROOT / "full-source-inverse.json").read_bytes())
pair_proofs = []
for pair in inverse["pairs"]:
    name = Path(pair["path"]).name
    before = (ROOT / "originals" / name).read_bytes()
    after = (AFTER / name).read_bytes()
    assert pin(before) == pair["before"] and pin(after) == pair["after"]
    forward = before.decode()
    for row in pair["operations"]:
        assert forward.count(row["before"]) == 1
        forward = forward.replace(row["before"], row["after"], 1)
    assert forward.encode() == after
    backward = after.decode()
    for row in reversed(pair["operations"]):
        assert backward.count(row["after"]) == 1
        backward = backward.replace(row["after"], row["before"], 1)
    assert backward.encode() == before
    _, a = declarations(before); _, b = declarations(after)
    assert set(a) == set(b)
    same = sorted(k for k in a if a[k]["body"] == b[k]["body"])
    changed = sorted(k for k in a if a[k]["body"] != b[k]["body"])
    pair_proofs.append({"path": pair["path"], "before": pin(before), "after": pin(after),
        "splices": len(pair["operations"]), "forwardWhole": True, "reverseWhole": True,
        "declarationCount": len(a), "wholeUnchangedDeclarations": same,
        "changedDeclarations": changed,
        "declarationRows": {k: {"before": {x:y for x,y in a[k].items() if x != "body"},
                                   "after": {x:y for x,y in b[k].items() if x != "body"},
                                   "wholeEqual": k in same} for k in sorted(a)}})

runner_tree, runner = declarations((AFTER / "run_owner_release.py").read_bytes())
asc_tree, asc = declarations((AFTER / "asc_internal_delivery.py").read_bytes())
runner_binding = next(n for n in runner_tree.body if isinstance(n, ast.FunctionDef) and n.name == "binding")
asc_binding = next(n for n in asc_tree.body if isinstance(n, ast.FunctionDef) and n.name == "release_binding")
assert ast.dump(ast.Module(body=runner_binding.body, type_ignores=[]), include_attributes=False) == ast.dump(
    ast.Module(body=asc_binding.body, type_ignores=[]), include_attributes=False)
original_fields = ast.literal_eval(runner_binding.body[0].value)
assert len(original_fields) == 15
current_fields = ast.literal_eval(runner_binding.body[1].body[0].value)
assert current_fields == ("sourceMode", "toolchain", "releaseApplication", "controls")

requests = [json.loads((AFTER / name).read_bytes()) for name in
    ("request.application.inactive.json", "request.application.internal-delivery.inactive.json")]
assert requests[0]["controls"] == requests[1]["controls"]
for request in requests:
    assert request["ready"] is False and not any(request["authorization"].values())
    assert request["version"] is None and request["build"] is None
    assert request["ownerDecision"]["confirmed"] is False
    assert all(x is None for x in request["ownerDecision"]["bundleIDs"].values())
    assert all(x["qualified"] is False and x["installed"] is False for x in request["profiles"].values())
    assert request["qualifiedProducts"]["contract"] is None
    assert request["controls"]["releaseRunner"] == {"path": None, **pin((AFTER / "run_owner_release.py").read_bytes())}
    assert request["controls"]["internalDelivery"] == {"path": None, **pin((AFTER / "asc_internal_delivery.py").read_bytes())}

helper_tree = ast.parse((AFTER / "release_application_inputs.py").read_text())
helper_toolchain = next(ast.literal_eval(n.value) for n in helper_tree.body
    if isinstance(n, ast.Assign) and any(isinstance(t, ast.Name) and t.id == "TOOLCHAIN" for t in n.targets))
assert all(q["toolchain"] == helper_toolchain for q in requests)

all_additions = [p for p in sorted(AFTER.iterdir()) if p.name not in ("run_owner_release.py", "asc_internal_delivery.py")]
inverse["additions"] = [{"path": "Tools/OwnerRelease/" + p.name, "mode": "100644", **pin(p.read_bytes())}
                        for p in all_additions]
inverse["dataDerivations"] = pin((ROOT / "inactive-data-derivations.json").read_bytes())
inverse["undoMeaning"] = "Reverse both exact existing-file pairs and remove only the four exact newly added afterimages; original requests and all other source remain unchanged. No undo was executed."
save("full-source-inverse.json", inverse)

source_rows = []
for p in sorted(AFTER.iterdir()):
    if not p.is_file(): continue
    if p.suffix == ".py": ast.parse(p.read_text())
    if p.suffix == ".json": json.loads(p.read_bytes())
    before_path = ROOT / "originals" / p.name
    source_rows.append({"path": "Tools/OwnerRelease/" + p.name, "mode": "100644",
        "operation": "modify" if before_path.is_file() else "add",
        "before": pin(before_path.read_bytes()) if before_path.is_file() else None,
        "after": pin(p.read_bytes()), "runtime": "NOT_RUN"})
assert sum(x["operation"] == "modify" for x in source_rows) == 2
assert sum(x["operation"] == "add" for x in source_rows) == 4
save("source-map.json", {"schema": "pinkha-owner-release-application-source-map-v1",
    "repository": "davidpovarsky/anytype-swift", "basisCommit": BASE, "basisTree": TREE,
    "operationalPaths": source_rows, "refMutation": False, "activation": False})

pbx = (ROOT / "originals/project.pbxproj.current").read_bytes()
text = pbx.decode(); blocks = []
ids = {"Anytype": "FAB500022F112300006805CC",
       "AnytypeNotificationServiceExtension": "FAB500042F112300006805CC",
       "AnytypeShareExtension": "FAB500052F112300006805CC",
       "AnytypeWidgetExtension": "FAB500062F112300006805CC"}
keys = ("CODE_SIGN_STYLE", "CODE_SIGN_IDENTITY", "PROVISIONING_PROFILE_SPECIFIER", "CURRENT_PROJECT_VERSION",
        "MARKETING_VERSION", "PRODUCT_BUNDLE_IDENTIFIER", "DEVELOPMENT_TEAM", "IPHONEOS_DEPLOYMENT_TARGET",
        "CODE_SIGN_ENTITLEMENTS", "SWIFT_ACTIVE_COMPILATION_CONDITIONS", "TARGETED_DEVICE_FAMILY")
for target, identifier in ids.items():
    match = re.search(r"\t\t" + identifier + r" /\*[^\n]+\*/ = \{.*?\n\t\t\};", text, re.S)
    assert match
    block = match.group(0)
    values = {}
    for key in keys:
        value = re.search(r"^\s*" + re.escape(key) + r" = ([^\n]+);$", block, re.M)
        values[key] = value.group(1) if value else None
    assert values["CODE_SIGN_STYLE"] == "Automatic" and values["PROVISIONING_PROFILE_SPECIFIER"] == '""'
    assert values["CURRENT_PROJECT_VERSION"] == "0" and values["MARKETING_VERSION"] == "0.49.0"
    blocks.append({"target": target, "configurationID": identifier, "values": values,
                   "wholeBlock": block, "blockPin": pin(block.encode())})
save("existing-release-settings.json", {"schema": "pinkha-existing-owner-release-settings-source-v1",
    "sourceBasis": BASE, "sourceUnchangedSincePrimaryReadAt": "709c30f05300fa7778ca4acb5cac329badcc091b",
    "sourceContinuityAuthority": "Root explicitly confirmed product/SDK/.github/fastlane roots unchanged at9b2d",
    "pbxPath": "Anytype.xcodeproj/project.pbxproj", "pbx": pin(pbx), "releaseTargets": blocks,
    "ownerDeclaration": {"path": "Tools/MiniApps/owner-signing.json",
        **pin((ROOT / "originals/owner-signing.current.json").read_bytes()),
        "body": json.loads((ROOT / "originals/owner-signing.current.json").read_bytes())},
    "upstreamExportOptions": {"path": "Distribution/ExportOptions.plist",
        **pin((ROOT / "originals/ExportOptions.upstream.original.plist").read_bytes()),
        "usableForOwnerActivation": False, "reason": "Literal MyTeam/app-store upstream template; original OwnerRelease requires owner team, manual four-profile UUID map and app-store-connect."},
    "newVersionSelected": None, "newBuildSelected": None, "manualProfilesApplied": False,
    "candidateBundleIsFinal": False, "runtime": "NOT_RUN"})

save("source-qualification.json", {
    "schema": "pinkha-owner-release-current-application-source-qualification-v1",
    "status": "PASS_SOURCE_ONLY_PENDING_INDEPENDENT_PEER", "basisCommit": BASE, "basisTree": TREE,
    "pairs": pair_proofs, "fullInverse": pin((ROOT / "full-source-inverse.json").read_bytes()),
    "binding": {"originalFields": list(original_fields), "applicationOnlyAddedFields": list(current_fields),
        "runnerAndASCBodyASTEqual": True, "sameControlsAcrossInactivePhases": True,
        "firstProposalRefusalRetained": "superseded/application-binding-refusal1/finding.json"},
    "unchangedCriticalBodies": ["Budget", "closure", "source_snapshot", "archive_command", "verify_bundle",
        "qualify_prior", "asc_command", "complete_internal_delivery", "release_contracts.py whole",
        "ASC upload_facts/parent_admission/API/classification/internal-group operations whole"],
    "currentOriginalControlAuthority": {
        "CommonContext": "28e12f0e3e6abda3e6f280be1bebafeaab3b4198",
        "CommonAdmission": "64ab040622c7579a1caf87e244b5dc8a33bc9ac7",
        "CommonManifest": "6c063e168b15f96cf0c656c095c447e7b9f3a857",
        "ApplicationAdmission": "9612e8076847075914d1ba6332e3f8afff5680b0",
        "StageCustody": "db690e00c67ff5a4275223c3de84f25710710cfd",
        "ApplicationBuilder": "6dfcc96ff0ceeb2650a96f664fd60695f04e81c9",
        "CurrentGeneratedSourceReader": "ff2a763cb5380af894a8e3543e4a09522388c17e",
        "ApplicationCheckoutMethod": "d82f216013eabf51c275fa38e5ecde51e914f0c3",
        "OriginalApplicationSource": "6ee696cad110e9d867dc0a02420927bb2642575c",
    },
    "newAdmissionScope": {"sourceMode": "application-v1", "purpose": "release-archive-input",
        "methods": 0, "cases": 0, "remotePins": 78, "localPackages": {"hanlin": "Dependencies/Hanlin"},
        "productFamilyCount": 2, "nativeCompilerMembers": 64, "uiCompilerMembers": 10, "moduleTrees": 29,
        "historicalMain56Claimed": False, "historical1025Claimed": False,
        "newCommonRuntimeInvoked": False, "originalReceiptsTranslated": False},
    "toolchain": {"requiredActualMac": helper_toolchain,
        "actualMacObservationNow": None, "hostedEvidenceProvesMacInstallation": False,
        "freshDeviceSDKRequired": True, "globalSelectionOrAliasMutation": False,
        "historical27_0SourceProvenancePreserved": True, "historicalTypecheckRecreditedTo27_2": False},
    "resourceProfile": {"unchangedLiveFloorBytes": 2147483648, "unchangedConcurrentReserveBytes": 134217728,
        "unchangedOwnedGrowthCapBytes": 51539607552, "freshAdmissionDefaultBytes": 53821308928,
        "ownedGrowthEstimateMeasuredForRelease": False, "locksChanged": False, "originalOwnerChanged": False,
        "aggregateSeconds": 10800, "archiveSeconds": 7200, "resolverSeconds": 600, "maxCommands": 2048},
    "authorization": {"newRequestsReady": False, "archive": False, "export": False,
        "ascValidation": False, "testFlightUpload": False, "internalGroupAssociation": False,
        "profileMutation": False, "sourceMutation": False, "automaticVersioning": False},
    "validation": {"wholeForwardAndReverse": True, "AST": "PASS_SOURCE_PARSE_ONLY",
        "candidateImports": 0, "testsExecuted": 0, "original18Replayed": False,
        "hostProbes": 0, "portalReads": 0, "artifactDownloads": 0, "releaseCommands": 0,
        "builds": 0, "refMutations": 0, "dispatches": 0},
    "archiveCustody": {"policy": "Existing dev_archive_crypt archive-object.py route",
        "archiveTransfersNow": 0, "localRetirementsNow": 0,
        "oneOwnerPerObject": True, "prospectiveClosedHost441Owner": "Root",
        "requiredBeforeRetirement": ["whole unchanged source hash", "verified readback and new-path restore",
            "owner/lease/open-file checks", "retention and acceptance gates", "authorized exact local retirement"],
        "signedDirectoryContainers": "Metadata-preserving container and reviewed restore recipe required for xcarchive/xcresult/signed-app trees; ordinary object copy is not filesystem preservation."},
})
print(json.dumps({"sourceRows": len(source_rows), "splices": sum(x["splices"] for x in pair_proofs),
    "declarations": [{"path": x["path"], "same": len(x["wholeUnchangedDeclarations"]),
                      "changed": x["changedDeclarations"]} for x in pair_proofs],
    "bindingBodiesASTEqual": True, "candidateImports": 0, "testsExecuted": 0}))
