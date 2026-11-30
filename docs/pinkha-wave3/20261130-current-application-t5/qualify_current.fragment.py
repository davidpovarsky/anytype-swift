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
