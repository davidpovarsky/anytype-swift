from pathlib import Path
import hashlib
import json

R = Path(__file__).resolve().parent
A, B = R / "after", R / "before"
P = R.parent / "full_application_proposal1"

def pin(path):
    body = path.read_bytes()
    return {"gitBlob": hashlib.sha1(b"blob " + str(len(body)).encode() + b"\0" + body).hexdigest(),
            "bytes": len(body), "sha256": hashlib.sha256(body).hexdigest()}

def write(name, value):
    (A / name).write_text(json.dumps(value, indent=2, ensure_ascii=False) + "\n")

old_graph = json.loads((B / "current-main56-inputs.json").read_bytes())
control_paths = ("Tools/Hanlin/prepare_sdk.py", "Tools/Hanlin/application_source.py")
manifests = ("Anytype.xcodeproj/project.pbxproj", "Modules/PinkhaAnyNative/Package.swift",
             "Modules/PinkhaAnyHanlin/Package.swift", "Modules/PinkhaAnyUI/Package.swift")
specification = {
    "schema": "pinkha-hosted-application-inputs-v1", "ready": False,
    "sourceMode": "application-v1", "sdkSourceCommit": None,
    "sourceContract": None, "sourceContractBefore": pin(B / "application-source.json"),
    "basis": {"consumerCommit": "cabc41e3897a2b4f44ba43520897f679e74e885f",
              "consumerTree": "426bd4fcf0d556229a5bb2394bcf7dbac4f64e0c",
              "sdkSourceCandidate": "2819de8802adb6a658c2f9289fcb2c423bddee6f",
              "ordinaryPackagesModeSDK": "2aeabcff4035ae1c2b2171a884e977faea7005c5"},
    "sourceControls": {p: pin(P / "after" / p) for p in control_paths},
    "consumerManifests": {p: pin(P / "after" / p) for p in manifests},
    "owner": pin(A / "application_installer_owner.py"), "monitor": pin(A / "application_descendants.py"),
    "normalGeneration": {
        "status": None, "sourceCommit": None,
        "generationSourceCommit": "2819de8802adb6a658c2f9289fcb2c423bddee6f",
        "generationSourceTree": "81e9d8f4a0950744a70eb2ff2be2b913a615fc0d",
        "originalReceipt": None, "committedOutputs": None,
        "installerProfileClaimed": False,
        "sourceContractGit": "9386108118e5aef15a20b3aaa72cc345a9e07b86",
        "historicalSourceContractGit": "ccf5397c1bf7e634329a72588e4e91be53b89200",
        "actualRun": None,
    },
    "nativeCatalog": None,
    "expectedApplicationSourceCount": 533,
    "originalSeed": old_graph["originalSeed"],
    "authoredInputSeed": None, "seedOperations": None, "seedPinChanges": None,
    "approvedPins": None, "expectedRemoteIdentities": None, "expectedLocalPackages": None,
    "resolverInvocations": 1,
    "installationBudgetSeconds": 1800, "checkBudgetSeconds": 300,
    "installationAllowanceBytes": 5 * 1024**3, "checkAllowanceBytes": 512 * 1024**2,
    "runtimeAcceptance": False,
    "activationRequirements": [
        "Root review/adoption of the actual original full52 generation outputs; pin exact committed successor and full original receipt",
        "Exact activated original application-source.json for the selected13 installer; no historical packages-v1 marker reuse",
        "Whole original published native catalog compatible with unchanged16-input and actual Node/Host source validators; no bypass or relabel",
        "Complete reviewed remote and local dependency identity tables, whole authored seed and complete sequential inverse to original01be",
        "Root-selected descendant monitor and original owner; no Darwin qualification inferred from pure boundary tests",
        "Fresh numeric30GiB cold workspace admission within the original20400-second clock; selected13 installation and all checks are real work",
        "Actual clean App source, original64 native/10 UI compiler membership and genuine current products; no runtime credit from source-only preparation",
    ],
    "remainingProductScope": ["Original localLLM provider adapter", "Original agent-preset adapter", "Genuine models/providers UI and account/Space transition acceptance"],
}
write("application-inputs.json", specification)

request = json.loads((B / "request.json").read_bytes())
request["schema"] = "pinkha-hosted-original-application-build-request-v1"
request["readyForBuild"] = False
request["rootWindow"] = None
request["sdkRevision"] = None
request.pop("sdkMarkerSHA256")
request["applicationInputsSHA256"] = pin(A / "application-inputs.json")["sha256"]
request["sourceMode"] = "application-v1"
tree = json.loads((B / "module-tree.json").read_bytes())
assert tree["sha"] == "831d05a4de7f25ba8698085b7ea1959d7e72ce9b" and not tree["truncated"]
all_modules = {"Modules/" + row["path"]: row["sha"] for row in tree["tree"] if row["type"] == "tree"}
request["moduleTrees"] = {name: all_modules[name] for name in request["moduleTrees"]}
assert len(request["moduleTrees"]) == 29
write("application-request.json", request)

workflow = (B / "workflow.yml").read_text()
for old, new in [
    ("name: Pinkha Current Native Build", "name: Pinkha Original Application Build"),
    ("  push:\n    branches: [codex/chatgpt-wave15-final-20261125]\n    paths: [Tools/PinkhaHostedAcceptance/request.json]\n", ""),
    ("pinkha-current-native-", "pinkha-application-"),
    ("Build current native App and complete UI runner", "Build original HanlinApplication App and complete UI runner"),
    ("Tools/PinkhaHostedAcceptance/build_current.py", "Tools/PinkhaHostedAcceptance/build_application.py"),
    ("--request Tools/PinkhaHostedAcceptance/request.json", "--request Tools/PinkhaHostedAcceptance/application-request.json"),
]:
    assert old in workflow, old
    workflow = workflow.replace(old, new)
(A / "pinkha-application-build.yml").write_text(workflow)

contract = {
    "schema": "pinkha-hosted-original-application-output-contract-v1", "ready": False,
    "actualBuild": None, "actualArtifacts": None,
    "sourceBasis": specification["basis"],
    "controller": pin(A / "build_application.py"), "inputReader": pin(A / "application_inputs.py"),
    "inputSpecification": pin(A / "application-inputs.json"), "request": pin(A / "application-request.json"),
    "scope": {"sourceMode": "application-v1", "historical1025Claimed": False, "historicalMain56Claimed": False,
              "runtimeAcceptance": False, "nativeCompilerSources": 64, "uiCompilerSources": 10},
    "receipt": "evidence/receipt.json",
    "success": "PASS_HOSTED_ORIGINAL_APPLICATION_AND_COMPLETE_UI_BUILD_NOT_ACCEPTANCE",
    "applicationMaterialization": {"receiptField": "currentApplicationMaterialization",
        "schema": "pinkha-hosted-original-application-materialization-v1",
        "marker": "Dependencies/Hanlin/.hanlin-sdk/pinkha-application-source.json",
        "physicalStages": ["installed", "before", "after-resolve", "after-app", "after-ui"],
        "contents": "Whole original selected13 installer/native receipts and generated profile; complete physical files/resources/directories/safe links; tracked Git beforeimages and exact original managed afterimages",
        "normalFull52Generation": "Separate actual provider receipt + committed two output byte joins; never claimed as selected13 installation",
        "currentInputs": "Actual source contract/revision, all19 manifests+application_products, selected native catalog and complete source predicates",
    },
    "applicationResolution": {"receiptField": "applicationResolution",
        "schema": "pinkha-hosted-genuine-application-resolution-v1",
        "required": ["whole original seed", "whole authored input with unchanged originHash/non-pin metadata", "every exact pin change", "one real full Xcode resolver", "whole genuine generated lock", "exact complete reviewed remote/local graph", "after-resolve/after-app/after-ui workspace/checkouts", "clean/effective source snapshots"],
        "expectedRemoteCount": None, "actualResolvedLock": None},
    "preserved": ["original App owner lifecycle/deadline/resource floor", "full native49d and split Swift original reader", "all64 native/10UI membership and complete actual FileLists", "exact Equatable1.4.1 macro approval", "whole Products inventories and archive", "original UI project/descriptors unchanged"],
    "newReceiverFunction": "application_inputs.admit_application_product_inputs: verifies only the new Application input seam; the full current product/native/Swift/compiler/signature receiver remains separately mandatory",
    "outerBudget": {"overallSeconds": 20400, "liveFloorBytes": 2*1024**3, "reserveBytes":512*1024**2, "coldAllowanceBytes":30*1024**3, "jobs":2},
    "sourceOnlyPhaseBudgets": {"selected13InstallerSeconds":1800, "checkSecondsEach":300, "installerAllowanceBytes":5*1024**3, "checkAllowanceBytes":512*1024**2,
        "aggregateClock": "All phases share original20400s; their individual maxima are not additive time grants", "observedPeak":None},
    "remainingGates": specification["activationRequirements"],
    "remainingProductScope": specification["remainingProductScope"],
}
write("application-output-contract.json", contract)
print(json.dumps({p.name:pin(p) for p in sorted(A.iterdir()) if p.is_file()}, sort_keys=True))
