"""Current Application products for original C–F component profiles.

This explicit path consumes the literal 6dfc/d82f receipt and six stage copies.
It does not turn that receipt into build16, 9b, packages-v1 or a NativeUI build.
"""
from __future__ import annotations
import json
from pathlib import Path
import plistlib
import stat
from context import require, physical, stable, sha, relative, checked_source, source_module, decode, MIB

BASE_PATH = "Tools/PinkhaHostedMiniApps/current_mounted_admission.py"
APPLICATION_PATH = "Tools/PinkhaHostedMiniApps/application_product_admission.py"
SCHEMA = "pinkha-current-application-component-product-input-v1"

def admit(contract_path, expected_sha, pulse, controls, specification, cohort):
    path = physical(contract_path)
    raw = stable(path, {"bytes": path.stat().st_size, "sha256": expected_sha}, pulse, 32*MIB)
    contract = decode(raw)
    scopes = {**specification["profiles"], **specification["inputPurposes"]}
    require(cohort in scopes, "One explicitly declared component or compiler-input purpose required")
    scope = scopes[cohort]
    require(contract["schema"] == SCHEMA and contract["ready"] is True
            and contract["profile"] == cohort and contract["companion"] is None
            and contract["execution"] == {"builds": 0, "sourceMutation": False,
                "callbackDrivenAccountSelection": False, "companionInvocations": 0}
            and contract["componentScope"] == {k: scope[k] for k in ("lanes", "laneScope", "methods", "cases")},
            "Exact current component scope and product-only admission required")
    base = source_module(controls, BASE_PATH, specification, "component_current_original_product_gate", pulse)
    custody = base.Originals(contract, pulse)
    owner = base.load_control(contract["controls"]["owner"], base.OWNER_SHA, "component_original73bb", pulse)
    runtime = base.load_control(contract["controls"]["runtime"], base.RUNTIME_SHA, "component_native_identity780", pulse)
    receipt = custody.json(contract["app"]["receipt"])
    require(contract["app"].get("sourceMode") == "application-v1"
            and set(contract["controls"]["sourceAdmissions"]) == {"application", "applicationStageCustody"},
            "A separate current Application receipt mode and complete source controls are mandatory")
    application = base.load_control(contract["controls"]["sourceAdmissions"]["application"],
        base.APPLICATION_ADMISSION_SHA, "component_current_application_admission", pulse)
    expected = contract["componentSourceWitnesses"]
    require(isinstance(expected, dict) and (expected or cohort == "native-ui-compiler-input") and all(isinstance(k, str) and isinstance(v, str)
            for k,v in expected.items()), "Exact original selected Swift source witnesses required")
    bindings = dict(vars(base), REQUIRED_MOUNTED_SOURCES=expected)
    state = application.begin(custody, contract, receipt, pulse, bindings)
    origin = base.artifact_origin(custody, contract["app"]["artifactOrigin"],
                                  contract["app"]["source"]["commit"], allow_failure=False)
    require(str(receipt["workflowRun"]) == origin["runID"] and int(receipt["workflowAttempt"]) == origin["attempt"]
            and receipt["workflowSourceCommit"] == receipt["sourceCommit"]
            and receipt["workflowFile"]["sha256"] == contract["app"]["workflow"]["sha256"],
            "Actual successful whole Application workflow origin differs")
    custody.read(contract["app"]["workflow"])
    command_root = contract["app"]["originalEvidenceRoot"]
    require(contract["app"]["receipt"]["path"] == command_root + "/receipt.json", "Literal original evidence root required")
    application.original_commands(custody, receipt, contract["app"], state, bindings)
    before, effective, resolution = application.sources_and_graph(custody, contract, receipt, state, bindings)
    modules = custody.json(receipt["currentModuleInputs"])
    require(modules["schema"] == "pinkha-current-hosted-app-module-inputs-v1"
            and modules["sourceCommit"] == receipt["sourceCommit"] and modules["moduleCount"] == 29
            and modules["moduleTrees"] == modules["expectedModuleTrees"] == contract["app"]["moduleTrees"]
            and len(modules["moduleTrees"]) == 29 and modules["testsExecuted"] == 0
            and modules["runtimeAcceptance"] is False, "All current 29 compiled module trees must match")
    compiler = base.compiler_inputs(custody, receipt, effective, command_root)
    native = base.native_and_generated(custody, contract, receipt, effective, runtime)
    product_rows = custody.json(receipt["productsInventory"], 32*MIB)
    require(set(product_rows) == set(contract["app"]["products"]) == {"app-derived", "ui-derived"},
            "Both complete original Application product families are mandatory")
    built = {}
    for role, record in product_rows.items():
        require(record["base"] == contract["app"]["originalRunRoot"] + "/" + role + "/Build/Products",
                "Literal original product family root differs")
        selected = contract["app"]["products"][role]
        root = physical(selected["root"], True)
        expected_rows = {}
        for row in record["entries"]:
            name = relative(row["path"])
            require(name not in expected_rows, "Repeated original product inventory member")
            expected_rows[name] = {k:v for k,v in row.items() if k != "path"}
        require(owner.inventory(root) == expected_rows, "Complete materialized product content/modes/links differ")
        name = relative(selected["descriptor"])
        descriptor = physical(root / name)
        require(expected_rows[name]["kind"] == "file" and descriptor.suffix == ".xctestrun",
                "Actual original compiled descriptor required")
        built[role] = {"products": root, "originalProductsPath": record["base"], "inventory": expected_rows,
            "copies": {}, "descriptor": descriptor, "descriptorRelativePath": name,
            "rootMode": stat.S_IMODE(root.stat().st_mode)}
    require(receipt["productsArchive"] == contract["app"]["productsArchive"], "Whole original product archive replaced")
    custody.read(receipt["productsArchive"], receipt["productsArchive"]["bytes"], keep=False)
    app = physical(built["app-derived"]["products"] / relative(contract["app"]["appRelativePath"]), True)
    require(app.name.endswith(".app") and not app.name.endswith("-Runner.app"), "Actual original App host required")
    info = plistlib.loads((app / "Info.plist").read_bytes())
    require(info["CFBundleIdentifier"] == "io.anytype.app" and "iPhoneSimulator" in info["CFBundleSupportedPlatforms"],
            "Actual original App platform/bundle differs")
    proof = {"schema": "pinkha-current-application-component-product-admission-v1",
        "status": "ADMITTED_CURRENT_ORIGINAL_PRODUCTS_NO_RUNTIME_ACCEPTANCE", "contractSHA256": expected_sha,
        "appOrigin": origin, "sourceCommit": receipt["sourceCommit"], "sourceTree": receipt["sourceTree"],
        "moduleTrees": modules["moduleTrees"], "sourceMode": "application-v1", "applicationResolution": resolution,
        "stageCopies": state["stageCopies"], "compilerInputs": compiler, "nativeAndGenerated": native,
        "toolchain": state["toolchain"],
        "sdk": {"revision": receipt["sdkRevision"], "originalInputJoin": state["inputJoin"],
                "materialization": receipt["currentApplicationMaterialization"],
                "originalOwnedCommands": state["originalOwnedCommands"]},
        "componentScope": contract["componentScope"], "admissionPurpose": cohort,
        "productsInventory": receipt["productsInventory"],
        "legacySameJobBuild16Claimed": False, "legacy9bReceiptClaimed": False, "historicalMain56Claimed": False,
        "sourceAndReceiptJSONRewritten": False, "nativeUIProductAdmitted": False,
        "companionAccepted": False, "testsExecutedNow": 0, "fullCThroughFOrT2ThroughT6Accepted": False}
    return {"contract": contract, "custody": custody, "owner": owner, "receipt": receipt,
        "before": before, "effective": effective, "built": built, "app": app, "proof": proof,
        "application": application, "applicationState": state, "base": base, "controls": Path(controls),
        "specification": specification, "pulse": pulse}

def recheck(current):
    """Reauthenticate admitted originals without producing or rerunning anything."""
    custody, receipt = current["custody"], current["receipt"]
    require(custody.json(current["contract"]["app"]["receipt"]) == receipt, "Original build receipt changed")
    for role, record in current["built"].items():
        require(current["owner"].inventory(record["products"]) == record["inventory"],
                "Whole original input products changed: " + role)
    for key in ("sourceBefore", "sourceAfterResolve", "sourceAfter"):
        expected = current["before"] if key == "sourceBefore" else current["effective"]
        require(custody.json(receipt[key], 32*MIB) == expected, "Whole actual compiler source changed")
    current["base"].compiler_inputs(custody, receipt, current["effective"],
        current["contract"]["app"]["originalEvidenceRoot"])
    return {"originalProductsUnchanged": True, "originalSourceUnchanged": True, "compilerOriginalsUnchanged": True}
