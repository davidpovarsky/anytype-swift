#!/usr/bin/env python3
"""Follow exact receiver source pins in all nine inactive installed profiles."""
import hashlib
import json
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
PREFIX = "Tools/PinkhaHostedMiniApps/"
BASE = ROOT / "receiver-scoped-transport-prepared1/after" / PREFIX


def pin(raw):
    return {"bytes": len(raw), "sha256": hashlib.sha256(raw).hexdigest(),
            "gitBlob": hashlib.sha1(b"blob " + str(len(raw)).encode() + b"\0" + raw).hexdigest()}


def clone(value):
    return json.loads(json.dumps(value, ensure_ascii=False))


def write(path, value):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(value, ensure_ascii=False, indent=2) + "\n")


selection = json.loads((HERE / "upstream-source-selection.json").read_text())
assert selection["anytypeBase"] == "98a978523f89b780f3f87c9b74835083fe9da215"
upstream = {row["path"]: row for row in selection["wholePrimarySources"]}
proof19_raw = (HERE / "originals/companion-diagnostic-follower.json").read_bytes()
proof9e_raw = (HERE / "originals/application-native-source-follower.json").read_bytes()
source_contract_raw = (HERE / "originals/application-source.9e.original.json").read_bytes()
assert pin(proof19_raw)["gitBlob"] == "899449bff40ea54336d6f1251d7524c5c7af52b5"
assert pin(proof9e_raw)["gitBlob"] == "f1d9d64a5e88d1ca553f03bf5b3b576881913157"
assert pin(source_contract_raw)["gitBlob"] == "b36916fe01c82557ecc58aa928cd587d4164c93c"
proof19, proof9e = json.loads(proof19_raw), json.loads(proof9e_raw)
source_contract = json.loads(source_contract_raw)
assert source_contract["revision"] == selection["application"]["commit"]
controls = {PREFIX + name: pin((HERE / "after" / PREFIX / name).read_bytes()) for name in (
    "application_product_admission.py", "companion_reuse_admission.py",
    "current_mounted_admission.py", "current_file_isolation_admission.py")}


def source_followers(value):
    if isinstance(value, dict):
        name = value.get("repositoryPath")
        if name in controls:
            assert all(key in value for key in ("bytes", "sha256", "gitBlob"))
            value.update(controls[name])
        for child in value.values():
            source_followers(child)
    elif isinstance(value, list):
        for child in value:
            source_followers(child)


def upstream_pin(reference, name):
    selected = upstream[name]
    reference.update({key: selected[key] for key in ("bytes", "sha256", "gitBlob")})
    assert reference["path"] is None


semantic = []
paths = sorted((BASE / "profiles").glob("*.json"))
assert len(paths) == 9
for path in paths:
    raw = path.read_bytes()
    value = json.loads(raw)
    before = clone(value)
    name = PREFIX + "profiles/" + path.name
    target = HERE / "before" / name
    target.parent.mkdir(parents=True, exist_ok=True)
    if target.exists():
        assert target.read_bytes() == raw
    else:
        target.write_bytes(raw)
    source_followers(value)
    for key, selected in controls.items():
        if key in value["controlFiles"]:
            value["controlFiles"][key] = clone(selected)
    c = value["productContract"]
    application = value.get("sourceMode") == "application-v1"
    if application:
        assert c["sdk"]["applicationRevision"] == "31e2b2e15ed7498cf9555235290abed8d5cb616f"
        assert c["companion"]["source"]["commit"] == "39a9301028d07a2fcc5f9d9d496d482501e985c3"
        value["sourceProposalBasis"].update({
            "consumerCommit": "9ef53cdef655003cdbf59888d911e64dc93c6992",
            "receiverBeforeimageCommit": selection["anytypeBase"],
            "applicationSDK": selection["application"]["commit"],
            "actualProductAndGraphInputsMustBeRootBound": True,
            "compiledProductSourceClaimed": False,
            "currentSourceContractProposal": {**pin(source_contract_raw),
                "repositoryPath": "Tools/Hanlin/application-source.json",
                "revision": source_contract["revision"],
                "observedSourceOnly": True, "actualFullAppGraphOrProductConferred": False},
        })
        c["sdk"]["applicationRevision"] = selection["application"]["commit"]
        companion = c["companion"]
        companion["source"] = {key: selection["companion"][key] for key in ("commit", "tree")}
        upstream_pin(companion["approvedCompositionSpecification"],
                     "Scripts/ProductSplit/sdk_mini_composition_inputs.json.approved")
        upstream_pin(companion["executedCompositionSpecification"],
                     "Scripts/ProductSplit/sdk_mini_composition_inputs.json.active")
        companion["executedCompositionSpecification"]["sourceCommit"] = selection["companion"]["commit"]
        upstream_pin(companion["preparationSourceHelper"], "Scripts/Runtime/current_preparation_reuse.py")
        upstream_pin(companion["compositionControllerSource"], "Scripts/ProductSplit/sdk_mini_composition.py")
        qualification = companion["sourceQualification"]
        qualification["currentSourceOutcome"] = (
            "Published exact diagnostic-only companion sibling19a; no actual companion product is bound.")
        qualification["originalDiagnosticFailure"] = clone(proof19["processDiagnosticCorrection"]["originalFailure"])
        qualification["processDiagnosticDifference"] = clone(proof19["processDiagnosticDifference"])
        qualification["actualPreparationCensusMustMatchDiagnosticDifference"] = True
        qualification["diagnosticChangeAllowedInsideOriginalTenControls"] = False
        c["sourceCompatibilityNativePreparationFollower"] = None
        c["sourceCompatibilityCompanionFollower"] = None
        authority = c["sourceCompatibilityAuthority"]
        authority["exactNativePreparationFollower"] = {
            **pin(proof9e_raw), "applicationSDK": selection["application"]["commit"],
            "sourceTree": selection["application"]["tree"],
            "soleParent": selection["application"]["parents"][0],
            "changedPath": "Scripts/SDK/native_artifacts.py", "mode": "100755",
            "changedCompiledRows": 0, "actualInstalledGraphProductRuntimeClaimed": False}
        authority["exactCompanionDiagnosticFollower"] = {
            **pin(proof19_raw), "companionSource": selection["companion"]["commit"],
            "sourceTree": selection["companion"]["tree"],
            "soleParent": selection["companion"]["parents"][0],
            "previousSibling": proof19["companion"]["previousCommit"],
            "relationship": proof19["companion"]["relationship"],
            "relativeControlChanges": 4, "changedCompiledRows": 0,
            "actualProductOrRuntimeClaimed": False}
        for required in (value["activationRequirements"], c["activationRequirements"]):
            paired = [i for i, text in enumerate(required) if text.startswith("Bind the genuinely built paired39a companion")]
            source = [i for i, text in enumerate(required) if text.startswith("Bind exact source compatibility664373")]
            assert len(paired) == len(source) == 1
            required[paired[0]] = required[paired[0]].replace("paired39a companion", "paired19a companion") + (
                " The separate failed39a diagnostic observation remains FAIL with witnessed closure false and no product; "
                "the new preparation census must bind the exact diagnostic runner difference outside the original ten control paths.")
            required[source[0]] = (
                "Bind exact source compatibility664373, d07-to-31e installer-only follower77e9, "
                "31e-to-9e native-source followerf1d9, and exact39a/19a diagnostic-sibling follower899449. "
                "Retain both primary-source-only companion witnesses. All18 Application rows require actual selected13 "
                "sourcePaths and physical trackedSourceJoin/inventory at five stages; 16 companion rows require actual "
                "paired before/after snapshots. Never infer missing custody, generic descendant compatibility, "
                "full SDK/ABI equality or either product from a source proof.")
        assert c["sourceCompatibilityProof"] is c["sourceCompatibilityInstallerFollower"] is None
        assert c["app"]["application"]["inputSpecification"] is c["app"]["application"]["sourceContract"] is None
        assert c["app"]["application"]["sourceWitnesses"] is None
    assert value["ready"] is c["ready"] is False
    assert value["appSource"] == before["appSource"]
    if application:
        assert value["appSource"] == {"commit": None, "tree": None}
    assert value["rootWindow"] is None and value["qualifiedAppMachOInventory"] is None
    assert value["inputs"] == before["inputs"] and value["resources"] == before["resources"]
    assert value["companionTransport"] == before["companionTransport"]
    assert c["methods"] == before["productContract"]["methods"]
    for key in ("runtime", "native", "swift", "scopeExclusions", "sharedBuiltProductSelection"):
        assert c[key] == before["productContract"][key], (path.name, key)
    for key in ("artifactOrigin", "manifest", "buildReceipt", "buildLog", "archive", "appRoot", "signatureLog",
                "originalDerivedData", "originalSourceRoot", "originalPairedEvidence"):
        assert c["companion"][key] is None
    write(HERE / "after" / name, value)
    semantic.append({"path": name, "sourceMode": value.get("sourceMode", "packages-v1"),
        "before": pin(raw), "after": pin((HERE / "after" / name).read_bytes()),
        "ready": False, "originalMethodsAndTimeoutsUnchanged": True,
        "actualArtifactsGraphsProductsAndAllocationsUnbound": True,
        "originalTransportUnchanged": True, "legacySourceSelectionUnchanged": not application})

write(HERE / "profile-followers.json", {"schema": "pinkha-explicit-source-profile-followers-v1",
    "beforeimageCommit": selection["anytypeBase"], "actualCurrentNonoverlapCommit": "9ef53cdef655003cdbf59888d911e64dc93c6992",
    "profiles": semantic, "currentSourceContractProposal": pin(source_contract_raw),
    "candidateImports": 0, "testsExecuted": 0, "runtimeExecution": False})
print(json.dumps({"profiles": len(semantic), "applicationProfiles": sum(x["sourceMode"] == "application-v1" for x in semantic),
    "readyProfiles": 0, "transportInputsChanged": False, "productClaims": False}))
