"""Source derivation fragments only; never a runtime entry point."""

def contract():
    path = Path(__file__).with_name(CONTRACT_NAME).resolve()
    require(regular(path)["sha256"] == CONTRACT_SHA256, "Exact reviewed current Native UI build contract required")
    value = json.loads(path.read_bytes())
    require(value["schema"] == "pinkha-current-application-native-ui-compiler-contract-v1"
            and value["runtimeAdmission"] is False and value["testsExecuted"] == 0
            and len(value["sourcePathPins"]) == 28 and len(value["swiftSources"]) == 2
            and len(value["declaredOriginalLaunchMethods"]) == 27
            and len(value["declaredOriginalHistoryMethods"]) == 1
            and value["declaredOriginalLaunchMethods"][-1] == "testNativeBookmarkCancelCreateEditOpenAndColdReopen",
            "Complete current two-source/28-declaration compiler scope changed")
    return value


def declared_plan():
    value = contract()
    return {"schema": "pinkha-current-application-native-ui-build-plan-v1", "contractSHA256": CONTRACT_SHA256,
            "target": TARGET, "swiftSources": value["swiftSources"],
            "resourcePolicy": value["resourcePolicy"], "runtimeAdmission": False,
            "testsExecuted": 0, "applicationBuildTargetsInThisPhase": 0, "nativeLibraryBuildsInThisPhase": 0,
            "declaredLaunchMethods": 27, "declaredHistoryMethods": 1,
            "bookmarkCombinedAppRuntimeAdmitted": False}


def preflight(request, control, source, root, current, context, queries, pulse):
    """Admit the exact compiler source independently of the original App build."""
    value = contract()
    require(request["compilerPlan"] == declared_plan(), "Exact Root-admitted current Native UI compiler plan required")
    require(Path(__file__).resolve() == control / PREFIX / "native_ui_build.py",
            "The compiler must execute from its actual separate controls checkout")
    require(current["receipt"]["sourceCommit"] == request["appSource"]["commit"]
            and current["receipt"]["sourceTree"] == request["appSource"]["tree"],
            "Actual successful Application source must equal the declared compiler fixture source")
    source_identity = N.git_identity(source, request["appSource"]["commit"], request["appSource"]["tree"],
                                     queries, "fixture-before")
    for name, row in current["before"]["files"].items():
        pulse("whole-committed-fixture")
        N.read(source / N.relative(name), row, max(1, row["bytes"]))
    rows = source_rows(source, value)
    for name, row in rows.items():
        if name.endswith(".swift"):
            require(current["before"]["files"][name] == row
                    and current["effective"]["files"][name] == row,
                    "Current test/support Swift must match both actual producer source maps: " + name)
    for key in ("originalSupervisor", "originalLifecycle"):
        item = value[key]
        require(regular(control / item["path"])["sha256"] == item["sha256"], "Original compiler ownership source differs")
    output = root / "native-ui"
    require(not os.path.lexists(output), "Fresh disjoint current Native UI compiler output required")
    result = {"schema": "pinkha-current-application-native-ui-compiler-inputs-v1", "status": "PASS_SOURCE_INPUTS_NOT_COMPILED",
              "compilerSource": request["appSource"], "controlSource": context["controlSource"],
              "contract": ref(control / PREFIX / CONTRACT_NAME), "helper": ref(Path(__file__).resolve()),
              "request": ref(root / "evidence/request.original.json"), "sourceInputs": rows,
              "fixtureSource": source_identity, "originalCommittedSource": current["receipt"]["sourceBefore"],
              "originalEffectiveSource": current["receipt"]["sourceAfter"],
              "resolvedLockAppliedToFixture": False, "sourceMutation": False,
              "output": str(output), "resourcePolicy": value["resourcePolicy"],
              "testsExecuted": 0, "runtimeAdmission": False}
    write(root / "evidence/native-ui-source-intake.json", result)
    return result


def supervisor(owner, control, source, root, output, plan, value, lifecycle, custody, environment, pulse):
    policy = value["resourcePolicy"]
    env = dict(environment, DEVELOPER_DIR=owner.DEVELOPER, PYTHONDONTWRITEBYTECODE="1",
               PINKHA_ANY_NATIVE_ARTIFACT="verified-unified-v1", PINKHA_NATIVE_T2_AUTHORIZED_READ_V1="1")
    def observed_disk(path):
        pulse("original-compiler-resource-observation")
        return shutil.disk_usage(path)
    namespace = {"pathlib": __import__("pathlib"), "os": os, "json": json, "time": time,
                 "hashlib": hashlib, "shutil": SimpleNamespace(disk_usage=observed_disk),
                 "subprocess": SimpleNamespace(Popen=custody.popen, run=custody.readonly_run, STDOUT=subprocess.STDOUT),
                 "SOURCE": source, "ROOT": root, "EVIDENCE": output / "evidence",
                 "EXPECTED": plan["appSource"]["commit"], "FLOOR": policy["emergencyFloorBytes"],
                 "PHASE_GROWTH": {PHASE: policy["phaseGrowthAllowanceBytes"]},
                 "CONCURRENT_GROWTH": policy["concurrentGrowthAllowanceBytes"],
                 "LIFECYCLE": custody, "ENV": env}
    item = value["originalSupervisor"]
    proof = original_functions(control / item["path"], item["sha256"], item["extractedFunctions"], namespace)
    write(output / "evidence/original-supervisor-declarations.json", proof)
    return namespace


def application_products(current):
    """Read complete already-admitted products; never translate a build16 receipt."""
    result = {}
    for role, row in current["built"].items():
        actual = current["owner"].inventory(row["products"])
        require(actual == row["inventory"] and stat.S_IMODE(row["products"].stat().st_mode) == row["rootMode"],
                "An original Application product family changed")
        result[role] = {"originalProductsPath": row["originalProductsPath"], "materializedProductsPath": str(row["products"]),
                        "entries": actual, "rootMode": row["rootMode"], "descriptorRelativePath": row["descriptorRelativePath"]}
    require(set(result) == {"app-derived", "ui-derived"}, "Both original whole App/UI product families are required")
    return result


def application_originals(current, admission_proof):
    receipt = current["receipt"]
    return {"receipt": current["contract"]["app"]["receipt"],
            "sourceCommit": receipt["sourceCommit"], "sourceTree": receipt["sourceTree"],
            "sdkRevision": receipt["sdkRevision"], "workflowRun": receipt["workflowRun"],
            "workflowAttempt": receipt["workflowAttempt"], "productsInventory": receipt["productsInventory"],
            "productsArchive": receipt["productsArchive"], "stageCopies": current["applicationState"]["stageCopies"],
            "admissionProof": admission_proof}


def retain_source_inputs(source, output, rows):
    retained = {}
    for name, row in sorted(rows.items()):
        raw = N.read(source / N.relative(name), row, max(row["bytes"], 1))
        path = output / "evidence/source-input-originals" / name
        path.parent.mkdir(mode=0o700, parents=True, exist_ok=True)
        copied = N.put(path, raw)
        retained[name] = {"original": ref(source / name), "retained": copied}
    write(output / "evidence/source-input-originals.json", retained)
    return ref(output / "evidence/source-input-originals.json")


def pack_products(products, output, inventory, lifecycle, pulse):
    """One gzip tar with exact whole current Native UI product inventory."""
    prefix = "native-ui/derived/Build/Products"
    archive = output / "native-ui-products.tar"
    require(not os.path.lexists(archive), "Fresh exclusive native UI archive required")
    root_mode = stat.S_IMODE(products.stat().st_mode)
    rows = {prefix: {"kind": "directory", "mode": root_mode}}
    rows.update({prefix + "/" + N.relative(name): row for name, row in inventory.items()})
    require(len(rows) <= 100001, "Original bounded native UI product member count required")
    class BoundedWriter:
        def __init__(self, stream):
            self.stream, self.count = stream, 0
        def write(self, data):
            pulse("native-ui-archive-write")
            self.count += len(data)
            require(self.count <= 512*N.MIB, "Native UI archive exceeds unchanged compiler allocation")
            written = self.stream.write(data)
            require(written == len(data), "Complete archive write required")
            return written
        def flush(self):
            self.stream.flush()
    with archive.open("xb") as stream:
        bounded = BoundedWriter(stream)
        with tarfile.open(fileobj=bounded, mode="w|gz", format=tarfile.PAX_FORMAT) as bundle:
            for name, row in rows.items():
                pulse("native-ui-archive-member")
                info = tarfile.TarInfo(name)
                info.mode, info.uid, info.gid, info.mtime = row["mode"], os.getuid(), os.getgid(), 0
                require(not info.mode & 0o7000, "Ordinary exact product modes required")
                if row["kind"] == "directory":
                    info.type = tarfile.DIRTYPE
                    bundle.addfile(info)
                elif row["kind"] == "symlink":
                    info.type, info.linkname = tarfile.SYMTYPE, row["target"]
                    require(not os.path.isabs(info.linkname), "Internal native product symlink required")
                    source = products / name[len(prefix)+1:]
                    require(source.resolve(strict=True).is_relative_to(products), "Native product link escaped")
                    bundle.addfile(info)
                else:
                    require(row["kind"] == "file", "Original product kind unsupported")
                    info.type, info.size = tarfile.REGTYPE, row["bytes"]
                    source = products / name[len(prefix)+1:]
                    require(regular(source) == {key: row[key] for key in ("bytes", "sha256")}, "Product changed before archive")
                    with source.open("rb") as member:
                        bundle.addfile(info, member)
        stream.flush()
        os.fsync(stream.fileno())
    seen, members = set(), []
    with tarfile.open(archive, mode="r|gz") as bundle:
        for info in bundle:
            pulse("native-ui-archive-readback")
            name = N.relative(info.name.rstrip("/"))
            require(name in rows and name not in seen, "Whole archived membership differs")
            seen.add(name)
            row = rows[name]
            kind = "directory" if info.isdir() else "file" if info.isfile() else "symlink" if info.issym() else "forbidden"
            require(kind == row["kind"] and info.mode == row["mode"], "Whole archived kind/mode differs")
            if kind == "file":
                require(info.size == row["bytes"], "Whole archived file length differs")
                digest, count = hashlib.sha256(), 0
                with bundle.extractfile(info) as member:
                    for block in iter(lambda: member.read(N.MIB), b""):
                        pulse("native-ui-archive-body-readback")
                        count += len(block)
                        require(count <= row["bytes"], "Expanded native product exceeds original")
                        digest.update(block)
                require(count == row["bytes"] and digest.hexdigest() == row["sha256"], "Whole archived file digest differs")
            else:
                require(info.size == 0 and (kind != "symlink" or info.linkname == row["target"]), "Whole archived link/directory differs")
            members.append({"name": name, "kind": kind, "bytes": info.size, "mode": info.mode,
                            "linkname": info.linkname, "paxHeaders": info.pax_headers})
    require(seen == set(rows) and lifecycle.inventory(products) == inventory, "All original native UI products must remain exact")
    write(output / "evidence/product-archive-members.json", {"prefix": prefix, "compression": "gzip",
          "rootMode": root_mode, "members": members, "archive": ref(archive), "wholeContentsVerified": True,
          "productFamilyCount": 1, "applicationProductFamiliesPacked": 0})
    return ref(archive), ref(output / "evidence/product-archive-members.json")


def build(request, root, control, source, context, current, admission, queries, budget, intake, admission_proof):
    """Compile only the original current two-source UI runner from admitted inputs."""
    value = contract()
    require(request["compilerPlan"] == declared_plan()
            and json.loads((root / "evidence/native-ui-source-intake.json").read_bytes()) == intake
            and source_rows(source, value) == intake["sourceInputs"], "Current Native UI preflight changed")
    lifecycle = current["owner"]
    require(regular(Path(lifecycle.__file__))["sha256"] == value["originalLifecycle"]["sha256"],
            "The admitted whole original73bb owner is required")
    parents = application_originals(current, admission_proof)
    products_before = application_products(current)
    output = root / "native-ui"
    output.mkdir(mode=0o700, exist_ok=False)
    evidence = output / "evidence"
    evidence.mkdir(mode=0o700)
    record = {"schema": "pinkha-hosted-application-native-ui-compiler-v1", "status": "FAIL_OR_NOT_RUN",
              "compilerSource": request["appSource"], "controlSource": context["controlSource"],
              "workflowRun": context["runID"], "workflowAttempt": context["runAttempt"],
              "workflowSourceCommit": context["workflowSourceCommit"], "workflowPath": context["workflowPath"],
              "contract": ref(control / PREFIX / CONTRACT_NAME), "helper": ref(Path(__file__).resolve()),
              "owner": ref(control / PREFIX / "run.py"), "request": ref(root / "evidence/request.original.json"),
              "applicationOriginals": parents, "applicationInputContract": ref(root / "inputs/product-contract.bound.json"),
              "materializationProof": ref(root / "evidence/current-product-materialization.json"),
              "toolchain": ref(root / "evidence/actual-toolchain.json"),
              "resourcePolicy": value["resourcePolicy"], "started": time.time(),
              "declaredLaunchMethods": 27, "declaredHistoryMethods": 1,
              "testsExecuted": 0, "runtimeAdmission": False, "applicationBuildTargetsInThisPhase": 0,
              "nativeLibraryBuildsInThisPhase": 0, "releaseArchive": False, "testFlightUploaded": False,
              "bookmarkCombinedAppRuntimeAdmitted": False, "legacySameJobBuild16Claimed": False}
    record["compilerControls"] = {name: ref(control / name) for name in sorted(N.OWN_CONTROLS)}
    record["originalSupervisionInputs"] = {role: ref(control / value[role]["path"])
        for role in ("originalLifecycle", "originalSupervisor")}
    record["actualLifecycleModule"] = ref(Path(lifecycle.__file__))
    record["originalControlSources"] = ref(root / "evidence/control-source-originals.json")
    controls_before = N.controls_state(request, control, current["specification"])
    write(evidence / "control-inputs-before.json", controls_before)
    record["controlInputsBefore"] = ref(evidence / "control-inputs-before.json")
    record["compilerControlMap"] = record["controlInputsBefore"]
    custody = PhaseCustody(lifecycle, evidence / "owned-lifecycle", source)
    primary = None
    worker = source_before = generated = None
    try:
        write(evidence / "original-application-products-before.json", products_before)
        record["originalApplicationProductsBefore"] = ref(evidence / "original-application-products-before.json")
        record["sourceInputOriginals"] = retain_source_inputs(source, output, intake["sourceInputs"])
        projection, project, generated = projected_source(source, output, value, lifecycle)
        argv, declaration = original_argv(source, output, project, projection, value)
        write(evidence / "original-argv-declaration.json", declaration)
        worker = supervisor(SimpleNamespace(DEVELOPER=context["developerDir"]), control, source, root, output,
                            request, value, lifecycle, custody, queries.original.environment, budget.pulse)
        source_before = worker["source_state"]()
        require(source_before == current["before"],
                "The complete original compiler source snapshot must equal the actual producer committed source")
        write(evidence / "source-before.json", source_before)
        record["sourceBefore"] = ref(evidence / "source-before.json")
        require(budget.deadline - time.monotonic() >= value["resourcePolicy"]["phaseTimeoutSeconds"],
                "The complete original1200-second compiler phase must remain before invocation")
        queries.closed()
        phase = worker["run_phase"](PHASE, argv, value["resourcePolicy"]["phaseTimeoutSeconds"])
        custody.require_closed()
        record["compiler"] = phase
        N.git_identity(source, request["appSource"]["commit"], request["appSource"]["tree"], queries, "fixture-after")
        compiler_proof(source, output, value, phase, lifecycle)
        products = output / "derived/Build/Products"
        product_inventory = lifecycle.inventory(products)
        write(evidence / "products-with-modes.json", product_inventory)
        descriptor = descriptor_proof(source, products, value)
        write(evidence / "compiled-descriptor.json", descriptor)
        archive, archive_members = pack_products(products, output, product_inventory, lifecycle, budget.pulse)
        record.update(status="PASS_ORIGINAL_NATIVE_UI_RUNNER_BUILD_NOT_RUNTIME_ACCEPTANCE",
                      compilerProof=ref(evidence / "compiler-inputs.json"),
                      compiledDescriptor=ref(evidence / "compiled-descriptor.json"),
                      productInventory=ref(evidence / "products-with-modes.json"), productsRoot=str(products),
                      productsRootMode=stat.S_IMODE(products.stat().st_mode), productsArchive=archive,
                      productArchiveMembers=archive_members, productPrefix="native-ui/derived/Build/Products",
                      productCompression="gzip", productFamilyCount=1)
    except BaseException as exc:
        primary = exc
        record["firstFailure"] = error(exc)
    finally:
        budget.finish()
        signal.setitimer(signal.ITIMER_REAL, max(0.001, budget.cleanup_deadline - time.monotonic()))
        try:
            # This invokes the unchanged original owner on only its actual child.
            # Its positive absence is latched before any post-build Git query.
            observed = custody.finish()
            record["ownedCompilerCustody"] = observed
            custody.require_closed()
            require(not observed["cleanupErrors"], "Original compiler cleanup reported errors")
            final_phase = evidence / PHASE / "result.json"
            if final_phase.is_file():
                record["compilerResultOriginal"] = ref(final_phase)
                record.setdefault("compiler", json.loads(final_phase.read_bytes()))
            if worker is not None and source_before is not None:
                after = worker["source_state"]()
                write(evidence / "source-after.json", after)
                record["sourceAfter"] = ref(evidence / "source-after.json")
                require(after == source_before and source_rows(source, value) == intake["sourceInputs"],
                        "Complete fixture source changed during separate runner compilation")
                record["sourceUnchanged"] = True
            if generated is not None:
                after_generated = lifecycle.inventory(output / "source")
                write(evidence / "generated-inputs-after.json", after_generated)
                require(after_generated == generated, "Original project/scheme/two Swift copies changed")
                record["generatedInputsBefore"] = ref(evidence / "generated-inputs-before.json")
                record["generatedInputsAfter"] = ref(evidence / "generated-inputs-after.json")
            admission.recheck(current)
            after_products = application_products(current)
            write(evidence / "original-application-products-after.json", after_products)
            record["originalApplicationProductsAfter"] = ref(evidence / "original-application-products-after.json")
            require(after_products == products_before and application_originals(current, admission_proof) == parents,
                    "Original complete Application products or original identities changed")
            record["originalApplicationInputsUnchanged"] = True
            controls_after = N.controls_state(request, control, current["specification"])
            write(evidence / "control-inputs-after.json", controls_after)
            require(controls_after == controls_before, "Complete executed control identities or metadata changed")
            record["controlInputsAfter"] = ref(evidence / "control-inputs-after.json")
        except BaseException as exc:
            record.setdefault("finalizationErrors", []).append(error(exc))
            if primary is None:
                primary = exc
            else:
                primary.add_note("Current Native UI preservation also failed: " + repr(exc))
        primary = finish_record(custody, record, evidence, primary)
    if primary is not None:
        raise primary
    return ref(evidence / "receipt.json")
