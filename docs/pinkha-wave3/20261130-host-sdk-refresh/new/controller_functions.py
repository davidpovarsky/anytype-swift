def retain_native_compiler_receipts(original, owner, evidence, catalog, assets):
    """Retain original archive-bound producer identity; this is not an ABI probe."""
    expected = {
        "ExpoUI": (1333, "e3c85dacbb839c7996413cabf171a928550aba702071bad84b496d0ab2e2dddb"),
        "ExpoAsset": (1353, "3efd8378d5e3a65ceccaeb478ac127cb4c5da1e513981456ee2005402a6dc1ff"),
    }
    rows = []
    for target, (size, checksum) in expected.items():
        selected = [row for row in catalog["artifacts"] if row["target"] == target]
        require(len(selected) == 1, "Exact original Swift framework catalog row is required")
        item = selected[0]
        archive_path = assets / item["archive"]
        archive_ref = original.record(archive_path)
        require(archive_ref["bytes"] == item["bytes"] and archive_ref["sha256"] == item["checksum"],
                "Original Swift framework archive changed")
        source = ROOT / item["installPath"] / ".source-build-receipt.json"
        before = file_identity(source, 64 * 1024, owner)
        require((before["bytes"], before["sha256"]) == (size, checksum),
                "Installed original Swift producer receipt differs from qualified source custody")
        member = item["root"] + "/.source-build-receipt.json"
        with zipfile.ZipFile(archive_path) as archive:
            interface_members = [{"path": entry.filename, "bytes": entry.file_size, "crc32": entry.CRC}
                for entry in archive.infolist() if entry.filename.endswith(".swiftinterface")]
            matches = [entry for entry in archive.infolist() if entry.filename == member]
            require(len(matches) == 1 and not matches[0].is_dir()
                    and stat.S_IFMT(matches[0].external_attr >> 16) == stat.S_IFREG
                    and matches[0].file_size == size and not matches[0].flag_bits & 1,
                    "Unique bounded regular original producer receipt ZIP member required")
            info = matches[0]
            body = archive.read(info)
            require(len(body) == size and hashlib.sha256(body).hexdigest() == checksum
                    and body == source.read_bytes()
                    and stat.S_IMODE(before["metadata"]["mode"]) == ((info.external_attr >> 16) & 0o777),
                    "Whole CRC-verified native producer member differs from its installed file")
        require(file_identity(source, 64 * 1024, owner) == before
                and original.record(archive_path) == archive_ref,
                "Original native producer receipt or archive changed while read")
        destination = evidence / "host-refresh/native-compiler-originals" / (target + ".source-build-receipt.json")
        copy_original_file(original, owner, source, destination, 64 * 1024)
        receipt = json.loads(body)
        require(receipt["schemaVersion"] == 1 and isinstance(receipt["xcode"], str) and receipt["xcode"]
                and re.fullmatch(r"[0-9a-f]{64}", receipt["inputSHA256"])
                and re.fullmatch(r"[0-9a-f]{64}", receipt["podLockSHA256"])
                and receipt["swiftModuleDistribution"] ==
                    "same-Xcode internal build input; exact compiler identity is part of inputSHA256",
                "Original same-Xcode producer receipt shape differs")
        rows.append({"target": target, "archive": archive_ref, "member": member,
            "crc32": info.CRC, "mode": before["mode"], "installed": before,
            "retainedOriginal": original.record(destination), "literalProducerXcode": receipt["xcode"],
            "swiftInterfaceMembers": interface_members,
            "sourceBuildInputSHA256": receipt["inputSHA256"], "podLockSHA256": receipt["podLockSHA256"],
            "originalPackage": receipt["originalPackage"], "slices": receipt["slices"]})
    return original.json_put(evidence / "host-refresh/native-compiler-identities.original.json", {
        "schemaVersion": 1, "status": "WHOLE_ORIGINAL_ARCHIVE_AND_INSTALLED_RECEIPTS_RETAINED",
        "rows": rows, "newNativeBuild": False, "consumerABIOrCompilerCompatibility": "NOT_RUN",
        "sourceCommit": os.environ["GITHUB_SHA"], "runID": os.environ["GITHUB_RUN_ID"],
        "runAttempt": os.environ["GITHUB_RUN_ATTEMPT"]})


def refresh_host_support(original, native, value, owner, evidence, private, donor, donor_assets, cache):
    """Generate only current SDK/Host support over nineteen exact native archives."""
    helper = original.module(ROOT / PREPARATION_REUSE_HELPER, "host_refresh_configuration")
    refresh = helper.host_refresh_policy(value)
    selected = [row["target"] for row in donor["artifacts"] if row["target"] != "NodeMobile"]
    require(len(selected) == 14 and len(set(selected)) == 14,
            "Exactly fourteen non-Node native selections are required")
    records = native.selected_records(donor, selected, True)
    node_records = native.selected_records(donor, ["NodeMobile"], False)
    require(len(records) == 18 and len(node_records) == 1
            and {row["target"] for row in records + node_records} == set(refresh["reusedArchiveTargets"])
            and "HanlinNodeHostSupport" not in {row["target"] for row in records + node_records},
            "Original selective installers must materialize precisely the nineteen unchanged archives")
    donor_path = evidence / "prepared-native/native-artifacts.json"
    owner.run(["python3", "Scripts/SDK/native_artifacts.py", "install", "--catalog", str(donor_path),
               "--root", str(ROOT), "--cache", str(cache), "--targets", *selected],
              "original-current-nineteen-partial-install", 1200)
    owner.run(["python3", "Scripts/SDK/native_artifacts.py", "install", "--catalog", str(donor_path),
               "--root", str(ROOT), "--cache", str(cache), "--targets", "NodeMobile", "--without-host-support"],
              "original-current-node-native-only-install", 1200)
    partial_path = ROOT / ".hanlin-sdk/native-artifacts-installed.json"
    partial = json.loads(partial_path.read_text())
    expected_paths = {name: row["checksum"] for row in records + node_records
        for name in ([row["installPath"]] if row["kind"] == "xcframework" else row["installPaths"])}
    require(partial["paths"] == expected_paths
            and partial["releaseTag"] == donor["releaseTag"],
            "The original partial installation receipt must name all and only the nineteen real inputs")
    partial_ref = original.put(evidence / "host-refresh/native-nineteen-install.original.json",
                               partial_path.read_bytes())
    for row in donor["artifacts"]:
        require(native.framework_libraries(ROOT / row["installPath"], row["target"]) == row["libraries"],
                "A materialized original native slice differs before the Host producer")
    signed_targets = sorted(row["target"] for row in donor["artifacts"]
        if (ROOT / row["installPath"] / "_CodeSignature/CodeResources").is_file())
    require(signed_targets == refresh["signedTargets"] and len(signed_targets) == 10,
            "The unchanged original ten signed roots are required within the existing60-call bound")
    native_compilers = retain_native_compiler_receipts(original, owner, evidence, donor, donor_assets)
    work = Path(os.environ["RUNNER_TEMP"]).resolve() / "hanlin-runtime-host"
    for path in (work, Path(str(work) + "-grammar-tools"), ROOT / "build/runtime-host",
                 ROOT / "AI_HLY/RuntimeHostResources.zip"):
        require(not path.exists() and not path.is_symlink(), "Original fresh Host path is already occupied")
    before_documents = {}
    for name in GENERATED_DOCUMENTS:
        before_documents[name] = file_identity(ROOT / name, 8 * 1024**2, owner)
        copy_original_file(original, owner, ROOT / name,
                           evidence / "host-refresh/before-current-generation" / name, 8 * 1024**2)
    expected_monitor = value["fixedSources"][DESCENDANT_MONITOR]
    actual_monitor = original.record(ROOT / DESCENDANT_MONITOR)
    require({key: actual_monitor[key] for key in ("bytes", "sha256")} == expected_monitor
            and getattr(owner, "diagnostic_descendants", None) is None,
            "One exact original ownership monitor must cover the complete fresh Host command")
    monitor = original.module(ROOT / DESCENDANT_MONITOR, "host_refresh_descendants")
    owner.diagnostic_descendants = monitor.DescendantMonitor(
        evidence / "composition-restore-current-original-host191.descendants.jsonl", live=owner.live)
    try:
        host_log = owner.run(["bash", "Scripts/Runtime/prepare-runtime-host-sdk-mini-composition.sh"],
                             "current-original-host191", 3600)
    finally:
        owner.diagnostic_descendants = None
    require(owner.rows[-1]["closed"] is True and owner.rows[-1]["descendantClosure"]["closed"] is True
            and owner.rows[-1]["descendantClosure"]["failures"] == [],
            "Original fresh Host process ownership did not close")
    # The unchanged producer's bind-metadata command already invokes its full
    # original verify_metadata(). Retain those actual outputs here; the later
    # owned admission invokes the same original validator again before credit.
    metadata_path = ROOT / "build/runtime-host/host-metadata.json"
    executed_path = evidence / "host-test-evidence.json"
    metadata_identity = file_identity(metadata_path, 1024**2, owner)
    executed_identity = file_identity(executed_path, 4 * 1024**2, owner)
    metadata_value = json.loads(metadata_path.read_bytes())
    executed = json.loads(executed_path.read_bytes())
    require(file_identity(metadata_path, 1024**2, owner) == metadata_identity
            and file_identity(executed_path, 4 * 1024**2, owner) == executed_identity
            and metadata_value["hostTestEvidence"] == {
                "path": executed_path.relative_to(ROOT).as_posix(),
                "bytes": executed_identity["bytes"], "sha256": executed_identity["sha256"]}
            and metadata_value["hostTests"] == executed["status"] == "EXECUTED_PASS"
            and metadata_value["tests"] == metadata_value["jitlessArchiveSmoke"] == "passed"
            and executed["executedCurrentHostTests"] is True
            and executed["currentSourceBinding"]["sourceCommit"] == os.environ["GITHUB_SHA"]
            and executed["currentSourceBinding"]["runID"] == os.environ["GITHUB_RUN_ID"]
            and executed["currentSourceBinding"]["runAttempt"] == os.environ["GITHUB_RUN_ATTEMPT"]
            and {key: row["counts"]["tests"] for key, row in executed["results"].items()} == refresh["counts"],
            "Original Host191/lifecycle7/CLI1 outputs must retain genuine current execution")
    host = ROOT / "build/runtime-host/RuntimeHostResources.zip"
    shipping = ROOT / "AI_HLY/RuntimeHostResources.zip"
    copied = copy_original_file(original, owner, host, shipping, 128 * 1024**2)
    shipping_identity = file_identity(shipping, 128 * 1024**2, owner)
    assets = private / "host-refreshed-native-assets"
    require(not assets.exists() and not assets.is_symlink(), "Fresh complete export root required")
    owner.run(["python3", "Scripts/SDK/native_artifacts.py", "export", "--root", str(ROOT),
               "--prepared-root", str(ROOT), "--output", str(assets)],
              "original-host-refreshed-complete-native-export", 1200)
    catalog_path = assets / "native-artifacts.json"
    prepared_raw = catalog_path.read_bytes()
    current = native.load_catalog(catalog_path)
    require(current["state"] == "prepared" and current["scope"] == "full" and not current["missingTargets"]
            and current["sourceCommit"] == os.environ["GITHUB_SHA"]
            and current["inputSHA256"] == value["nativeInputs"]
            and len(current["artifacts"]) == 15 and len(current["supportArtifacts"]) == 5
            and current["releaseTag"] != donor["releaseTag"],
            "Only a genuine complete current Host/native export is admissible")
    rows = current["artifacts"] + current["supportArtifacts"]
    require(sum(row["bytes"] for row in rows) <= MAX_ASSET_BYTES,
            "Original complete archive capacity allowance exceeded")
    old = {row["target"]: row for row in donor["artifacts"] + donor["supportArtifacts"]}
    reused = []
    for row in rows:
        prior = old[row["target"]]
        if row["target"] == "HanlinNodeHostSupport":
            require(row["checksum"] != prior["checksum"]
                    and {key: row[key] for key in row if key not in ("bytes", "checksum", "url")} ==
                        {key: prior[key] for key in prior if key not in ("bytes", "checksum", "url")},
                    "Only actual Node Host payload bytes may change their support record")
        else:
            require({key: row[key] for key in row if key != "url"} ==
                    {key: prior[key] for key in prior if key != "url"},
                    "A declared unchanged native/support archive changed: " + row["target"])
            require(original.record(donor_assets / row["archive"])["sha256"] ==
                    original.record(assets / row["archive"])["sha256"] == row["checksum"],
                    "Whole re-export and whole original archive do not join")
            reused.append(row["target"])
    require(sorted(reused) == sorted(refresh["reusedArchiveTargets"]) and len(reused) == 19,
            "All fifteen native and four unchanged support archives must remain exact")
    sealed = original.verify_sealed_archive_resources(owner, ROOT, current, assets, native)
    prepared_ref = original.put(evidence / "host-refresh/native-catalog.prepared.original.json", prepared_raw)
    owner.run(["python3", "Scripts/SDK/native_artifacts.py", "verify", "--catalog", str(catalog_path),
               "--assets", str(assets)], "original-host-refreshed-native-verify", 600)
    owner.run(["python3", "Scripts/SDK/native_artifacts.py", "publish", "--catalog", str(catalog_path),
               "--assets", str(assets)], "original-host-refreshed-native-publish", 1200)
    published_raw = catalog_path.read_bytes()
    published = native.load_catalog(catalog_path)
    require(published["state"] == "published"
            and {key: published[key] for key in published if key != "state"} ==
                {key: current[key] for key in current if key != "state"},
            "Only the original complete publish/readback may change catalog state")
    # The export-only shipping copy has never been recorded as installed.
    # Retain it exactly before the original installer takes ownership itself.
    require(partial_path.read_bytes() == Path(partial_ref["path"]).read_bytes()
            and file_identity(shipping, 128 * 1024**2, owner) == shipping_identity,
            "The partial installer receipt or owned temporary export copy changed")
    held = private / "host-for-export.original.zip"
    require(not held.exists() and not held.is_symlink()
            and held.parent.stat().st_dev == shipping.stat().st_dev,
            "The original generated export copy must stay on its owned volume")
    shipping.rename(held)
    require({key: file_identity(held, 128 * 1024**2, owner)[key] for key in ("bytes", "sha256", "gitBlob", "mode")} ==
            {key: shipping_identity[key] for key in ("bytes", "sha256", "gitBlob", "mode")}
            and not shipping.exists(), "Owned export-copy retention failed")
    published_ref = original.put(evidence / "host-refresh/native-catalog.published.original.json", published_raw)
    before_catalog = file_identity(donor_path, MAX_CATALOG_BYTES, owner)
    original.put(evidence / "host-refresh/native-catalog.before.original.json", donor_path.read_bytes())
    copy_original_file(original, owner, catalog_path, donor_path, MAX_CATALOG_BYTES, replacement=before_catalog)
    node = next(row for row in rows if row["target"] == "HanlinNodeHostSupport")
    cached = cache / (node["checksum"] + "-" + node["archive"])
    require(not cached.exists() and not cached.is_symlink(), "Fresh Host cache member already exists")
    os.link(assets / node["archive"], cached)
    return published, {
        "status": "ORIGINAL_HOST_EXECUTED_AND_ORIGINAL_CATALOG_PUBLISHED",
        "originalDonorCatalog": original.record(evidence / "host-refresh/native-catalog.before.original.json"),
        "preparedCatalog": prepared_ref, "publishedCatalog": published_ref,
        "originalHostCommand": original.record(host_log),
        "originalHostMetadata": original.record(metadata_path),
        "originalHostEvidence": original.record(executed_path),
        "metadataVerification": "ORIGINAL_PRODUCER_BIND_METADATA; FULL_ORIGINAL_ADMISSION_REQUIRED_BEFORE_CREDIT",
        "partialInstallerReceipt": partial_ref, "shippingExportCopy": copied,
        "nativeCompilerOriginals": native_compilers,
        "signedTargets": signed_targets,
        "retainedExportCopy": original.record(held), "originalGeneratedDocumentBefore": before_documents,
        "reusedArchiveTargets": sorted(reused), "regeneratedArchiveTargets": ["HanlinNodeHostSupport"],
        "sealedArchiveResources": sealed, "frameworkConstructionRequested": False,
        "nativeBinaryOrAppABIRequalified": False, "originalHostCounts": refresh["counts"],
        "sourceCommit": os.environ["GITHUB_SHA"], "runID": os.environ["GITHUB_RUN_ID"],
        "runAttempt": os.environ["GITHUB_RUN_ATTEMPT"]}


