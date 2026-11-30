"""Derive inactive data only; no candidate imports or runtime invocation."""
from pathlib import Path
import copy
import hashlib
import json

ROOT = Path(__file__).parent
AFTER = ROOT / "after/Tools/OwnerRelease"
COMMON = Path("/workspace/scratch/ae335eba85e3/apple_release/current-application-toolchain272-prepared1/after/Tools/PinkhaDualEngineRuntime/hosted_application_components")


def pin(raw):
    return {"bytes": len(raw), "sha256": hashlib.sha256(raw).hexdigest(),
            "gitBlob": hashlib.sha1(b"blob " + str(len(raw)).encode() + b"\0" + raw).hexdigest()}


def body_pin(name):
    return pin((AFTER / name).read_bytes())


def data_ops(a, b, path=()):
    if a == b:
        return []
    if isinstance(a, dict) and isinstance(b, dict):
        rows = []
        for key in sorted(a.keys() | b.keys()):
            if key not in a:
                rows.append({"path": list(path + (key,)), "operation": "add", "after": b[key]})
            elif key not in b:
                rows.append({"path": list(path + (key,)), "operation": "remove", "before": a[key]})
            else:
                rows.extend(data_ops(a[key], b[key], path + (key,)))
        return rows
    return [{"path": list(path), "operation": "replace", "before": a, "after": b}]


def reverse(value, rows):
    value = copy.deepcopy(value)
    for row in reversed(rows):
        parent = value
        for key in row["path"][:-1]:
            parent = parent[key]
        key = row["path"][-1]
        if row["operation"] == "add":
            assert parent[key] == row["after"]
            del parent[key]
        elif row["operation"] == "remove":
            assert key not in parent
            parent[key] = row["before"]
        else:
            assert parent[key] == row["after"]
            parent[key] = row["before"]
    return value


toolchain = {
    "developerDir": "/Applications/Xcode_27.2.app/Contents/Developer",
    "xcodeVersion": "Xcode 27.2\nBuild version 27B52\n",
    "swiftVersion": "swift-driver version: 1.168.6 Apple Swift version 6.4.2 (swiftlang-6.4.2.1.9 clang-2100.4.1.1)\nTarget: arm64-apple-macosx27.0.0\n",
    "sdkSelector": "iphoneos",
}
controls = copy.deepcopy(json.loads((ROOT / "originals/request.internal-delivery.inactive.json").read_bytes())["controls"])
controls["currentProductAdmission"] = {"path": None, **pin((COMMON / "application_admission.py").read_bytes())}
controls["appHelper"] = {"path": None,
    "bytes": 51709, "sha256": "f005662be106c377b2c28df25854b45469fb52226b04b4ea9339d905c315cf74",
    "gitBlob": "d82f216013eabf51c275fa38e5ecde51e914f0c3"}
controls["applicationContext"] = {"path": None, **pin((COMMON / "context.py").read_bytes())}
controls["releaseRunner"] = {"path": None, **body_pin("run_owner_release.py")}
controls["internalDelivery"] = {"path": None, **body_pin("asc_internal_delivery.py")}

derivations = []
requests = []
for original_name, output_name in (
    ("request.inactive.json", "request.application.inactive.json"),
    ("request.internal-delivery.inactive.json", "request.application.internal-delivery.inactive.json"),
):
    original_raw = (ROOT / "originals" / original_name).read_bytes()
    original = json.loads(original_raw)
    value = copy.deepcopy(original)
    value["sourceMode"] = "application-v1"
    value["toolchain"] = toolchain
    value["controls"] = controls
    value["releaseApplication"] = {
        "controlsRoot": None,
        "admissionPurpose": "release-archive-input",
        "markerRelocation": None,
        "packageApprovalFiles": {"macros": None, "plugins": None},
    }
    value["notes"] = [line.replace(
        "The local phase reuses exact current graph pins and the original Main56 verifier; any genuine lock mutation stops before archive.",
        "The Application-only phase calls the unchanged d82f full remote/local checkout verifier. The genuine lock must already be committed; any mutation stops before archive.")
        for line in value["notes"]]
    value["notes"] += [
        "This Application-only request is inactive. Its complete controls are identical across all four phases; the legacy request and fifteen-field legacy binding remain unchanged.",
        "Fresh actual Scaleway Xcode 27.2/27B52, Swift 6.4.2, selected physical tools and the device SDK must pass preflight. Hosted evidence does not establish the Mac installation or free capacity.",
        "qualifiedProducts.contract must be the explicitly bound release-archive-input contract, with genuine successful full App/UI artifacts and all current source/graph/stage proofs. A resolution-only or failed receipt is insufficient.",
        "Root must independently qualify current acceptance, complete effective source, committed genuine lock, unchanged physical native/SDK inventories and only the four original Application marker path relocations.",
        "Existing exact Equatable/A2UI public approval files must be separately available and pinned. This route creates no approvals, aliases, profiles or source changes.",
        "Historical Xcode27.0 generation/typecheck remains source provenance; the genuine current App and this device archive have separate compiler acceptance.",
    ]
    assert value["ready"] is False and not any(value["authorization"].values())
    assert value["version"] is None and value["build"] is None
    assert value["ownerDecision"]["confirmed"] is False
    assert all(x is None for x in value["ownerDecision"]["bundleIDs"].values())
    assert all(x["qualified"] is False and x["installed"] is False for x in value["profiles"].values())
    assert value["limits"] == original["limits"]
    raw = (json.dumps(value, indent=2) + "\n").encode()
    (AFTER / output_name).write_bytes(raw)
    ops = data_ops(original, value)
    assert reverse(value, ops) == original
    derivations.append({"beforePath": "Tools/OwnerRelease/" + original_name,
        "afterPath": "Tools/OwnerRelease/" + output_name, "before": pin(original_raw),
        "after": pin(raw), "operations": ops, "oldFileChanged": False})
    requests.append(value)

assert requests[0]["controls"] == requests[1]["controls"]
for field in ("sourceMode", "toolchain", "releaseApplication"):
    assert requests[0][field] == requests[1][field]

native_raw = (COMMON / "contracts/native-ui-compiler-application-input.inactive.json").read_bytes()
native = json.loads(native_raw)
contract = copy.deepcopy(native["productContract"])
contract["profile"] = "release-archive-input"
contract["status"] = "INACTIVE_GENUINE_FULL_APPLICATION_RELEASE_INPUTS_REQUIRED"
contract["componentSourceWitnesses"] = None
contract["sdk"]["scope"] = "GENUINE_FULL_APPLICATION_RELEASE_INPUTS_ONLY"
contract["activationRequirements"] = [
    "Bind the literal successful current full Application producer and complete App/UI product families, unchanged original commands, source/29 modules, native49d/split generated source, selected13 physical inventory, genuine full78/one-Hanlin graph and all six stage copies.",
    "Bind a nonempty exact current compiled Swift source-witness map; the original Common admission remains authoritative. This explicit input purpose executes zero component methods or cases.",
    "Root must separately qualify complete source acceptance before Release. This input contract confers no C–F/T2–T6, editor, MiniApps, physical-device, Release-signing or TestFlight acceptance.",
    "Preserve all original absolute paths in custody; never translate a failed or resolution-only receipt into a successful product receipt. The Release source has its own complete source snapshot and actual device SDK observation.",
    "The existing OwnerRelease runner alone consumes this bound product-only contract. It does not call the component runtime, create a simulator or compile new test products.",
]
contract["releasePurposeDefinition"] = {
    "schema": "pinkha-release-application-input-purpose-v1",
    "source": "Tools/OwnerRelease/release_application_inputs.py",
    "sourcePin": body_pin("release_application_inputs.py"),
    "originalCommonManifest": {"path": "Tools/PinkhaDualEngineRuntime/hosted_application_components/original_sources.json",
        "bytes": 109914, "sha256": "52cd264d93d3fbc8cc35b43c2b900a69c479f0c7feb898e2a9eb5937774d7962",
        "gitBlob": "6c063e168b15f96cf0c656c095c447e7b9f3a857"},
    "privateAddedInputPurpose": {"release-archive-input": {"lanes": [], "laneScope": {}, "methods": 0, "cases": 0}},
    "originalManifestWritten": False,
    "componentRuntimeCalled": False,
}
assert contract["ready"] is False and contract["app"]["receipt"] is None
assert contract["companion"] is None and contract["componentScope"] == {"lanes": [], "laneScope": {}, "methods": 0, "cases": 0}
contract_raw = (json.dumps(contract, indent=2) + "\n").encode()
(AFTER / "application-product-input.inactive.json").write_bytes(contract_raw)
ops = data_ops(native["productContract"], contract)
assert reverse(contract, ops) == native["productContract"]
derivations.append({"beforePath": "Tools/PinkhaDualEngineRuntime/hosted_application_components/contracts/native-ui-compiler-application-input.inactive.json",
    "before": pin(native_raw), "selectionPointer": ["productContract"],
    "afterPath": "Tools/OwnerRelease/application-product-input.inactive.json", "after": pin(contract_raw),
    "operations": ops, "oldFileChanged": False})
(ROOT / "inactive-data-derivations.json").write_text(json.dumps({
    "schema": "pinkha-owner-release-application-inactive-data-derivations-v1",
    "derivations": derivations, "reverseTypedEquality": True,
    "allExecutionRequestsInactive": True, "currentProductBindings": None,
    "finalBundleDecision": None, "version": None, "build": None,
    "profileBindings": None, "runtime": "NOT_RUN",
}, indent=2) + "\n")
print(json.dumps({"outputs": [{"path": str(p.relative_to(ROOT)), **pin(p.read_bytes())}
    for p in sorted(AFTER.glob("*.json"))], "typedOperations": sum(len(x["operations"]) for x in derivations)}))
