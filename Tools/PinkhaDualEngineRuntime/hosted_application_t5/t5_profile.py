"""Separate current Application T5 inputs; original legacy T5 stays closed and whole."""
from __future__ import annotations

import hashlib
import json
from pathlib import Path
import re

PREFIX = "Tools/PinkhaDualEngineRuntime/hosted_application_t5/"
MANIFEST_SHA256 = '338d7aaf4ef8233560a6fd1693221299dfe9c1e4b52bb2bf7ca89104f5b55963'
SOURCE_MANIFEST_SHA256 = "49d16088d17372efa88a26c6415013e65fdc6dd8932331bf42c606fa81d73b35"
ASSEMBLY_SHA256 = "50c5c1ab53d41f666520796222fd2703009aef226a3c4e6d40d16205f8c3871d"
CAPABILITY_SHA256 = '35cfd4208fad3dee1f181d4ace2b5d81c2f23109826b59a17813b4f9f5d6bb4f'
CRYPTO_SHA256 = "469ec4884cb377972265b2b58bc6fd1ef7db757a050b5204019ae00b64f3af0a"
PROFILE = "dual-engine-runtime-v1"
CAPABILITY = "Modules/PinkhaKit/Sources/PinkhaKit/Torah/T5NativeRelatedLookupCapability.swift"
T5_UI = "PinkhaStage1Acceptance/Tests/PinkhaT5NativeAcceptanceUITests.swift"
PREPARATION = "AnyTypeTests/Pinkha/TorahT5UIAcceptancePreparationTests.swift"
FRESHNESS = "AnyTypeTests/Pinkha/TorahT5RuntimePairTests.swift"
PLANS = (
    ("t5-native-ui-only", "t5-native-ui", "native_ui"),
    ("t5-remaining-freshness-only", "t5-remaining-freshness", "freshness"),
)
METHODS = (
    "AnytypeTests/TorahT5UIAcceptancePreparationTests/prepareFreshNativeUIFixture()",
    "PinkhaStage1AcceptanceUITests/PinkhaT5NativeAcceptanceUITests/testCurrentSpaceRowsAndExactBlockNavigation",
    "PinkhaStage1AcceptanceUITests/PinkhaT5NativeAcceptanceUITests/testAddNoteEditOpenUnlinkAndRetainAfterRelaunch",
    "PinkhaStage1AcceptanceUITests/PinkhaT5NativeAcceptanceUITests/testHebrewRelatedRowsLongTitlesAndReadOnlyNavigation",
    "AnytypeTests/TorahT5RemainingFreshnessTests/nativeQuoteMoveAndBlockDeletion()",
)


def require(value, message):
    if not value:
        raise ValueError(message)


def digest(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def strict_json(data):
    def object_pairs(rows):
        value = {}
        for key, item in rows:
            require(key not in value, "Duplicate JSON key")
            value[key] = item
        return value
    def nonfinite(_):
        raise ValueError("Nonfinite JSON value")
    return json.loads(data, object_pairs_hook=object_pairs, parse_constant=nonfinite)


def activation(request):
    value = request["t5Activation"]
    require(isinstance(value, dict) and value["schema"] == "pinkha-current-application-t5-activation-v1",
            "Distinct source-reviewed current Application T5 activation required")
    require(value["readyForRuntime"] is True and value["finalProducerTuple"] is not None,
            "T5 is CLOSED: final native/product/runtime identity has not been selected")
    require(value["plans"] == [row[0] for row in PLANS]
            and value["startupSeconds"] == 120 and value["methodCount"] == 5
            and value["executionCount"] == 6 and value["compiledSourceCounts"] == [64, 10, 2],
            "Only the two original fresh plans and exact source counts may run")
    final = value["finalProducerTuple"]
    require(set(final) == {"appSourceSHA", "appSourceTree", "nativeRuntimeVersion", "nativeSourceManifestSHA256",
            "nativeBinarySHA256", "assemblyReceiptSHA256", "sdkRevision", "sdkReceiptSHA256", "packageResolvedSHA256",
            "capabilitySourceSHA256", "nodeIdentity"}, "Unknown or incomplete final producer tuple")
    for key in ("appSourceSHA", "appSourceTree", "sdkRevision"):
        require(re.fullmatch(r"[a-f0-9]{40}", final[key]), "Exact immutable source identity required")
    for key in ("nativeSourceManifestSHA256", "nativeBinarySHA256", "assemblyReceiptSHA256", "sdkReceiptSHA256",
                "packageResolvedSHA256", "capabilitySourceSHA256"):
        require(re.fullmatch(r"[a-f0-9]{64}", final[key]), "Exact original final digest required")
    require(final["nativeRuntimeVersion"] == "pinkha-dual-runtime-v1-" + final["nativeSourceManifestSHA256"],
            "Final runtime must be derived from the exact admitted original native manifest")
    node = final["nodeIdentity"]
    require(set(node) == {"executable", "executableSHA256", "nodeVersion", "opensslVersion", "platform", "machine", "macOS", "images"}
            and Path(node["executable"]).is_absolute() and re.fullmatch(r"[a-f0-9]{64}", node["executableSHA256"])
            and re.fullmatch(r"v[0-9]+\.[0-9]+\.[0-9]+", node["nodeVersion"])
            and isinstance(node["opensslVersion"], str) and node["opensslVersion"]
            and node["platform"] == "darwin" and node["machine"] == "arm64"
            and re.fullmatch(r"[0-9]+(?:\.[0-9]+){1,2}", node["macOS"])
            and isinstance(node["images"], list) and 0 < len(node["images"]) <= 128, "Actual pinned Node runtime required")
    require(node["images"] == sorted(node["images"], key=lambda row: row["path"])
            and len({row["path"] for row in node["images"]}) == len(node["images"])
            and all(set(row) == {"path", "resolvedPath", "bytes", "sha256"} and Path(row["path"]).is_absolute()
                    and row["path"] == row["resolvedPath"] and type(row["bytes"]) is int and row["bytes"] > 0
                    and re.fullmatch(r"[a-f0-9]{64}", row["sha256"]) for row in node["images"])
            and any(row["path"] == node["executable"] and row["sha256"] == node["executableSHA256"] for row in node["images"]),
            "Full actual non-system Node/libnode/libcrypto image closure required")
    return value


def qualify_final(value, current, fixture, originals, native_ui, pulse):
    """Join literal current compiler originals; never adapt a build16 receipt."""
    from compiler_witness import verify
    from context import stable
    final = value["finalProducerTuple"]
    receipt, custody = current["receipt"], current["custody"]
    fixture = Path(fixture)
    require((receipt["sourceCommit"], receipt["sourceTree"], receipt["sdkRevision"])
            == (final["appSourceSHA"], final["appSourceTree"], final["sdkRevision"]),
            "Actual current Application source/SDK differs from final T5 selection")
    require(current["before"]["commit"] == final["appSourceSHA"]
            and current["before"]["tree"] == final["appSourceTree"]
            and receipt["currentApplicationMaterialization"]["sha256"] == final["sdkReceiptSHA256"]
            and receipt["lockSHA256"] == final["packageResolvedSHA256"],
            "Genuine Application materialization and generated full graph lock are mandatory")
    native = current["proof"]["nativeAndGenerated"]
    require(native["nativeIdentity"]["slices"]["simulator"]["binarySHA256"] == final["nativeBinarySHA256"],
            "Actual compiled simulator native library differs from the exact final tuple")
    native_input = custody.json(receipt["currentNativeInputAdmission"])
    require(native_input["schema"] == "pinkha-current-hosted-app-native-input-admission-v1"
            and native_input["status"] == "PASS_CURRENT_TWO_ARM_ORIGINALS_AND_CONSUMER_IDENTITY_NOT_RUNTIME_ACCEPTANCE"
            and native_input["currentNativeProduct"] == receipt["currentNativeProduct"]
            and native_input["nativeIdentity"] == receipt["nativeIdentity"],
            "Original current compiler native-input admission is required")
    assembly_ref = native_input["phases"]["native-assemble"]["receipt"]
    require(assembly_ref["sha256"] == final["assemblyReceiptSHA256"] == ASSEMBLY_SHA256
            and assembly_ref["bytes"] == 354352, "Original qualified49d assembly receipt changed")
    assembly_raw = custody.read(assembly_ref)
    require(hashlib.sha1(b"blob " + str(len(assembly_raw)).encode() + b"\0" + assembly_raw).hexdigest()
            == "c2cc8af83c206d97113bd4ea372bc6b2a393c83f", "Whole original assembly body differs")
    assembly = strict_json(assembly_raw)
    product = custody.json(receipt["currentNativeProduct"])
    require(assembly["schema"] == "pinkha-current-hosted-native-phase-receipt-v1"
            and assembly["status"] == "PASS_ASSEMBLED_TWO_QUALIFIED_SLICES_NOT_APP_ACCEPTANCE"
            and assembly["allKnownGroupsClosed"] is True and assembly["phase"] == "native-assemble"
            and assembly["sourceManifestSHA256"] == product["sourceManifestSHA256"]
                == final["nativeSourceManifestSHA256"] == SOURCE_MANIFEST_SHA256
            and assembly["runtimeIdentity"] == product["runtimeIdentity"]
            and assembly["runtimeIdentity"]["sourceManifestSHA256"] == SOURCE_MANIFEST_SHA256
            and assembly["heartRuntimeVersion"] == assembly["runtimeIdentity"]["heartVersion"]
                == final["nativeRuntimeVersion"]
            and assembly["fullAnyRuntimeVersion"] == assembly["runtimeIdentity"]["anyRuntimeVersion"]
            and {"runId": str(assembly["runId"]), "attempt": str(assembly["runAttempt"]), "job": assembly["job"]}
                == product["sameRun"],
            "Actual Heart and full Any versions must retain their separate original meanings")
    capability_pin = originals.proof["files"][CAPABILITY]
    require(capability_pin["sha256"] == final["capabilitySourceSHA256"] == CAPABILITY_SHA256,
            "Exact previously promoted current T5 capability source required")
    capability_raw = stable(fixture / CAPABILITY, capability_pin, pulse)
    require(re.findall(r'public static let unifiedRuntimeVersion\s*=\s*"([^"\n]+)"', capability_raw.decode())
            == [final["nativeRuntimeVersion"]], "Product capability differs from actual native Heart identity")
    for name in (CAPABILITY, T5_UI, PREPARATION, FRESHNESS):
        expected = {k: originals.proof["files"][name][k] for k in ("bytes", "sha256")}
        require(current["before"]["files"][name] == current["effective"]["files"][name] == expected,
                "Whole current T5 source differs from original/effective compiler inputs: " + name)
        stable(fixture / name, expected, pulse)
    native_proof = verify(current, fixture,
        {p: originals.proof["files"][p]["sha256"] for p in (PREPARATION, FRESHNESS)},
        receipt["sourceCommit"], receipt["compilerInputRetention"]["native"], pulse)
    # The shared complete64/10 gate already authenticates actual swiftc command
    # lines and every FileList. This explicit target join retains its UI witness.
    ui_ref = receipt["compilerInputRetention"]["ui"]
    ui = custody.json(ui_ref)
    require(current["proof"]["compilerInputs"]["ui"]["requiredSources"] == 10
            and ui["target"] == "PinkhaStage1AcceptanceUITests" and ui["sourceCommit"] == receipt["sourceCommit"],
            "Actual complete Stage1 compiler target required")
    rows = [r for r in ui["requiredSources"] if r["repositoryPath"] == T5_UI]
    require(len(rows) == 1 and {k: rows[0][k] for k in ("bytes", "sha256")}
            == current["effective"]["files"][T5_UI] and ui["actualCompilerFileLists"],
            "The entire current T5 UI source, including W2 Notes additions, must actually compile")
    for item in ui["actualCompilerFileLists"]:
        require(rows[0]["compiledPath"] in item["requiredSourcePaths"]
                and item["compilerInvocations"]
                and all(r["moduleName"] == "PinkhaStage1AcceptanceUITests" for r in item["compilerInvocations"]),
                "Original Stage1 swiftc/FileList witness is missing")
    require(native_ui["status"] == "ADMITTED_ORIGINAL_CURRENT_NATIVE_UI_PRODUCTS_NO_RUNTIME_ACCEPTANCE"
            and native_ui["producerInputCounts"] == {"native": 64, "stage1UI": 10, "native23UI": 2},
            "Separate genuine current NativeUI admission remains a mandatory original T5 prerequisite")
    return {"status": "PASS_EXACT_CURRENT_APPLICATION_T5_PRODUCT_INPUTS_NOT_RUNTIME",
        "tuple": final, "originalApplicationReceipt": current["contract"]["app"]["receipt"],
        "currentGraph": current["proof"]["applicationResolution"], "sixStageCopies": current["proof"]["stageCopies"],
        "originalNativeAdmission": receipt["currentNativeInputAdmission"], "originalAssemblyReceipt": assembly_ref,
        "heartRuntimeVersion": assembly["heartRuntimeVersion"], "fullAnyRuntimeVersion": assembly["fullAnyRuntimeVersion"],
        "originalNativeSameRun": product["sameRun"], "nativeCompilerWitness": native_proof,
        "uiCompilerWitness": {"original": ui_ref, "selectedWholeSource": rows[0],
                              "actualFileLists": ui["actualCompilerFileLists"], "wholeBuildLog": ui["buildLog"]},
        "separateNativeUIReceipt": native_ui["receipt"], "freshFixtureRequired": True,
        "oldPreparedFixtureReused": False, "legacySameJobBuildReceiptClaimed": False,
        "originalNativeAcceptanceReplayed": False, "testsExecutedHere": 0}
