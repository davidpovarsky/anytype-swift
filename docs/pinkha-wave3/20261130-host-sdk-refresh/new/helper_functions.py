def host_refresh_policy(value):
    """Only the source-only direct48 child may replace its stale Host fingerprint."""
    cfg = value["preparationEvidenceReuse"]
    refresh = cfg["hostRefresh"]
    require(refresh["schema"] == "hanlin-original-host-sdk-refresh-v1"
            and refresh["source"] == {
                "commit": "48a0f040c6fa9c63c6c81946dee8586da55b3339",
                "tree": "61b2df3697b4445570d6b6a6b5222be0d71e257f",
                "parent": "19a2914573ae281f2cb41510abd78e4543d63734"}
            and refresh["originalFailure"]["runID"] == "46432367634"
            and refresh["originalFailure"]["runAttempt"] == "2"
            and refresh["originalFailure"]["jobID"] == 141926850489
            and refresh["originalFailure"]["status"] == "FAIL"
            and refresh["originalFailure"]["message"] ==
                "Hanlin native artifacts: Node Host support differs from pinned source: MiniApp SDK differs from current host source inputs\n"
            and refresh["counts"] == {"host": 191, "lifecycle": 7, "relocatedCLI": 1}
            and refresh["hostMaximumSeconds"] == 3600
            and refresh["regeneratedArchiveTargets"] == ["HanlinNodeHostSupport"]
            and refresh["nativeInputSHA256"] == value["nativeInputs"]
            and len(refresh["nativeInputSHA256"]) == 16,
            "Only the exact failed48 source and original fresh Host contract are admissible")
    expected = {
        "Scripts/Runtime/prepare-runtime-host-sdk-mini-composition.sh",
        "Scripts/Runtime/host_test_proof_sdk_mini.py",
        "Scripts/Runtime/runtime_host_archive.py",
        "Scripts/MiniApps/stage-sdk.mjs",
        "Scripts/Audit/audit-miniapp-sdk.mjs",
        "Scripts/Audit/audit_miniapp_reachability.py",
        "Scripts/SDK/native_artifacts.py",
    }
    require(set(refresh["originalProducers"]) == expected,
            "Every exact original SDK/Host/export validator source is required")
    for name, pin in refresh["originalProducers"].items():
        require(value["fixedSources"][name] == {key: pin[key] for key in ("bytes", "sha256")},
                "Original producer must also be a fixed physical input: " + name)
        raw = checked(ROOT / name, pin, 1024**2)
        require(hashlib.sha1(b"blob " + str(len(raw)).encode() + b"\0" + raw).hexdigest() == pin["gitBlob"],
                "Original producer Git identity differs: " + name)
    return refresh


def join_host_refresh_preparation_source(current, historical, value, head):
    refresh = host_refresh_policy(value)
    previous = current["hostRefreshPredecessor"]
    require({key: previous[key] for key in ("commit", "tree", "parent")} == refresh["source"]
            and "hostRefreshPredecessor" not in previous,
            "The literal failed48 predecessor must remain a separate whole source object")
    join_shared_assistant_preparation_source(previous, historical, value, previous["commit"])
    require(set(current) == set(previous) | {"hostRefreshPredecessor"}
            and current["commit"] == head and current["commit"] != previous["commit"]
            and re.fullmatch(r"[0-9a-f]{40}", current["tree"])
            and current["parent"] == previous["commit"],
            "The fresh Host route must be the explicit direct child of48")
    for key in set(previous) - {"commit", "tree", "parent"}:
        require(current[key] == previous[key], "A prior source lineage field changed: " + key)


def fresh_host_admission(value, cfg, current_source, *, write):
    """Admit actual original199 execution and SDK bytes; never rewrite old Host evidence."""
    refresh = host_refresh_policy(value)
    evidence = physical(Path(os.environ["SPLIT_EVIDENCE"]))
    reader = load_module(ROOT / "Scripts/Runtime/host_test_proof_sdk_mini.py",
                         "original_current_host191_refresh")
    command_path = evidence / "composition-restore-current-original-host191.command.json"
    command = json.loads(checked(command_path, ref(command_path)))
    require(command["argv"] == ["bash", "Scripts/Runtime/prepare-runtime-host-sdk-mini-composition.sh"]
            and command["timeoutSeconds"] == 3600 and command["exitCode"] == 0
            and command["closed"] is True and command["signals"] == []
            and command["descendantClosure"]["closed"] is True
            and command["descendantClosure"]["failures"] == [],
            "The fresh original Host command needs actual direct and witnessed descendant closure")
    checked(evidence / "composition-restore-current-original-host191.log", command["original"])
    metadata_path = ROOT / "build/runtime-host/host-metadata.json"
    metadata = json.loads(checked(metadata_path, ref(metadata_path, 1024**2), 1024**2))
    executed_path = evidence / "host-test-evidence.json"
    executed = json.loads(checked(executed_path, ref(executed_path, 4 * 1024**2), 4 * 1024**2))
    verification = reader.verify_metadata(metadata_path)
    binding = reader.current_binding()
    require(verification["status"] == "EXECUTED_PASS"
            and executed["status"] == metadata["hostTests"] == "EXECUTED_PASS"
            and executed["executedCurrentHostTests"] is True
            and executed["cohort"] == "sdk-mini-191-v1"
            and binding == executed["currentSourceBinding"]
            and binding["sourceCommit"] == current_source["commit"] == os.environ["GITHUB_SHA"]
            and binding["sourceTree"] == current_source["tree"]
            and binding["runID"] == os.environ["GITHUB_RUN_ID"]
            and binding["runAttempt"] == os.environ["GITHUB_RUN_ATTEMPT"]
            and len(binding["sourceInputs"]) == 151,
            "Genuine current original Host151 input and199 test provenance is required")
    for name, count in refresh["counts"].items():
        require(executed["results"][name]["counts"]["tests"] == count,
                "An original fresh Host cohort count changed")
    archive = ROOT / "build/runtime-host/RuntimeHostResources.zip"
    shipping = ROOT / "AI_HLY/RuntimeHostResources.zip"
    archive_ref, shipping_ref = ref(archive), ref(shipping)
    require(archive_ref["sha256"] == shipping_ref["sha256"] == metadata["archiveSha256"]
            and archive_ref["bytes"] == shipping_ref["bytes"]
            and archive_ref["sha256"] != cfg["originalMemberPins"]["runtime-host/RuntimeHostResources.zip"]["sha256"],
            "Current generated shipping/build Host archives must join and differ from the stale original")
    policy = load_module(ROOT / "Scripts/Runtime/runtime_host_archive.py", "original_host_refresh_archive_policy")
    source = ROOT / reader.HOST
    actual_runtime = reader.runtime()
    require(actual_runtime == executed["runtime"], "Current Host runtime changed after its original tests")
    fingerprint = policy.input_hash(source, json.dumps(actual_runtime["node"]))
    require(fingerprint == metadata["sourceInputsHash"]
            and not policy.validate_archive(archive, source, check_sources=True),
            "Unchanged original current Host/source/archive validator refused the generated archive")
    with zipfile.ZipFile(archive) as packed:
        names = packed.namelist()
        require(len(names) == len(set(names)), "Current Host archive has duplicate members")
        body = packed.read("MiniAppSDK/miniapp-sdk.json")
        require(len(body) <= 16 * 1024**2, "Current whole SDK manifest exceeds its original bound")
        sdk = json.loads(body)
        previous_name = "app-split-evidence/host191-sdk-comparison/current.miniapp-sdk.original.json"
        old_sdk = original_json(previous_name, cfg)
        old_inputs = {row["path"]: row["sha256"] for row in old_sdk["sourceInputs"]}
        new_inputs = {row["path"]: row["sha256"] for row in sdk["sourceInputs"]}
        require(len(old_inputs) == len(old_sdk["sourceInputs"]) ==
                len(new_inputs) == len(sdk["sourceInputs"]) == 404 and set(old_inputs) == set(new_inputs),
                "The original complete404 SDK input membership must remain exact")
        encoded = json.dumps(sdk["sourceInputs"], ensure_ascii=False, separators=(",", ":")).encode()
        require(hashlib.sha256(encoded).hexdigest() == sdk["inputSHA256"],
                "The actual original stage-sdk fingerprint differs from its complete input list")
        documents = value["generatedEffectiveInputs"]["preparedDocumentationPaths"]
        require(len(documents) == len(set(documents)) == 4 and set(documents) == {
            "docs/miniapp-sdk/source-inventory.json", "docs/miniapp-sdk/MANIFEST_REFERENCE.md",
            "docs/miniapp-sdk/extension-reachability.json", "docs/miniapp-sdk/extension-reachability.md"},
            "Only the original four generated documentation outputs may change")
        generated = {}
        for name in documents:
            raw = checked(ROOT / name, ref(ROOT / name, 8 * 1024**2), 8 * 1024**2)
            require(raw == packed.read("MiniAppSDK/" + name)
                    and hashlib.sha256(raw).hexdigest() == new_inputs[name],
                    "Actual generated SDK documentation does not join the physical source: " + name)
            generated[name] = {"bytes": len(raw), "sha256": hashlib.sha256(raw).hexdigest(),
                "gitBlob": hashlib.sha1(b"blob " + str(len(raw)).encode() + b"\0" + raw).hexdigest(),
                "mode": "100755" if (ROOT / name).stat().st_mode & 0o111 else "100644"}
            require(generated[name]["mode"] == cfg["generatedSourceOutputs"][name]["mode"],
                    "Original generated documentation mode changed")
        changes = {row["path"]: row for row in shared_assistant_correction(cfg)["rows"]}
        for name, delta in changes.items():
            require(old_inputs[name] == delta["before"]["sha256"]
                    and new_inputs[name] == delta["after"]["sha256"],
                    "SDK source inventory must contain only the exact whole validator relocation")
        for name in set(old_inputs) - set(documents) - set(changes):
            require(new_inputs[name] == old_inputs[name], "An unrelated SDK input changed: " + name)
        inventory = json.loads((ROOT / "docs/miniapp-sdk/source-inventory.json").read_text())
        require(inventory["sourceCommit"] == current_source["commit"],
                "Genuine audit output must retain its actual current source identity")
    held_sdk = evidence / "host-refresh/miniapp-sdk.original.json"
    if write:
        create(held_sdk, body)
    checked(held_sdk, {"bytes": len(body), "sha256": hashlib.sha256(body).hexdigest()}, 16 * 1024**2)
    return {"status": "EXECUTED_PASS", "origin": {
        "repository": os.environ["GITHUB_REPOSITORY"], "sourceCommit": current_source["commit"],
        "sourceTree": current_source["tree"], "runID": os.environ["GITHUB_RUN_ID"],
        "runAttempt": os.environ["GITHUB_RUN_ATTEMPT"]},
        "preparationOrigin": cfg["origin"], "historicalHostOrigin": {
            key: value["hostEvidenceReuse"][key] for key in
            ("runID", "runAttempt", "jobID", "sourceCommit", "sourceTree", "artifactID", "artifactSHA256")},
        "currentSourceCommit": current_source["commit"], "currentSourceBinding": binding,
        "runtime": actual_runtime, "counts": verification["counts"],
        "executedCurrentHostTests": True, "currentArchive": archive_ref,
        "sourceInputsHash": fingerprint, "packedArchiveValidation": "EXECUTED_PASS",
        "packedJitless": "EXECUTED_PASS", "originalCommand": ref(command_path),
        "originalLog": ref(evidence / "composition-restore-current-original-host191.log"),
        "originalEvidence": ref(executed_path, 4 * 1024**2),
        "originalMetadata": ref(metadata_path, 1024**2), "originalSDKManifest": ref(held_sdk, 16 * 1024**2),
        "originalSDKBefore": ref(original_path(previous_name), 16 * 1024**2),
        "sdkInputCount": 404, "changedSDKInputPaths": sorted(name for name in old_inputs if old_inputs[name] != new_inputs[name]),
        "preparedDocumentOutputs": generated, "historicalEvidenceRewritten": False,
        "nativeFrameworkCompilation": False, "currentAppABIOrDeviceAcceptance": "NOT_RUN"}


