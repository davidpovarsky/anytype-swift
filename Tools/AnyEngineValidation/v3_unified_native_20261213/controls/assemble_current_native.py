"""Assemble the two genuine same-run ARM slices with the original inventory gates."""
from pathlib import Path
import hashlib
import json
import os
import plistlib
import shutil
import stat
import zipfile
import hosted_native_inputs as I
import runtime_identity as RI

FLOOR=2*1024**3
CONCURRENT=512*1024**2
BINDING=None
OUTPUT=None
IDENTITY_HELPER_SHA="3aa481a9ba9813bf3c5bf1963fbafe6cc1a7b4ba005ff1a200f35df026a64c0f"

def require(ok, reason):
    if not ok:
        raise ValueError(reason)

def digest(path):
    h = hashlib.sha256()
    with path.open("rb") as stream:
        for data in iter(lambda: stream.read(1024**2), b""):
            h.update(data)
    return h.hexdigest()

def write(path, value):
    with path.open("x") as stream:
        os.chmod(path, 0o600)
        json.dump(value, stream, sort_keys=True, indent=2)
        stream.write("\n")
        stream.flush()
        os.fsync(stream.fileno())

def inventory(root):
    out = {}
    for path in sorted(root.rglob("*")):
        require(not path.is_symlink(), "unexpected_framework_symlink")
        if path.is_file():
            out[str(path.relative_to(root))] = {"bytes": path.stat().st_size, "sha256": digest(path)}
    return out

def verify_original_source(root, manifest):
    for relative, expected in manifest["files"].items():
        path = root / relative
        require(path.is_file() and not path.is_symlink() and path.resolve() == path
                and path.stat().st_size == expected["bytes"] and digest(path) == expected["sha256"],
                "original_native_source_changed:" + relative)

def metadata(path):
    info = path.lstat()
    require(stat.S_ISREG(info.st_mode) and not path.is_symlink(), "physical_regular_original_required")
    return {"device": info.st_dev, "inode": info.st_ino, "uid": info.st_uid, "gid": info.st_gid,
            "mode": stat.S_IMODE(info.st_mode), "bytes": info.st_size, "mtimeNS": info.st_mtime_ns,
            "ctimeNS": info.st_ctime_ns, "nlink": info.st_nlink}

def read_bound(row, body=False):
    require(isinstance(row, dict) and set(row) == {"path", "bytes", "sha256"}, "exact_bound_file_reference_required")
    path = Path(row["path"])
    require(path.is_absolute() and path.resolve() == path, "physical_bound_original_path_required")
    before = metadata(path)
    require(before["bytes"] == row["bytes"], "bound_original_length_changed")
    require(not body or row["bytes"] <= 16 * 1024**2, "bounded_control_body_required")
    h = hashlib.sha256()
    chunks = []
    descriptor = os.open(path, os.O_RDONLY | os.O_NOFOLLOW)
    with os.fdopen(descriptor, "rb") as stream:
        for block in iter(lambda: stream.read(1024**2), b""):
            h.update(block)
            if body:
                chunks.append(block)
    require(metadata(path) == before and h.hexdigest() == row["sha256"], "bound_original_identity_or_hash_changed")
    return b"".join(chunks) if body else before

def verify_collection(phase):
    item = BINDING["slices"][phase]
    bound = item["collection"]
    raw = read_bound(bound["index"], body=True)
    collection = json.loads(raw)
    require(collection["schema"] == bound["schema"] and collection["status"] == "PASS_ORIGINAL_COLLECTION"
            and collection["childrenStarted"] == 0 and collection["sourceAndProductsModified"] is False
            and collection["fileCount"] == bound["fileCount"] == len(collection["sourceFiles"])
            and collection["wholeOriginalBytes"] == bound["wholeOriginalBytes"],
            "complete_actual_original_collection_required")
    require({key: collection["sourceReceipt"][key] for key in ("path", "bytes", "sha256")} == item["receipt"],
            "original_collection_receipt_identity_differs")
    require(collection["archive"] == bound["archive"], "complete_original_archive_reference_differs")
    root = Path(item["root"])
    actual = {}
    for row in collection["sourceFiles"]:
        path = Path(row["path"])
        require(path.is_relative_to(root) or str(path) in bound["externalOriginalPaths"], "unbound_original_collection_path")
        require(str(path) not in actual, "duplicate_original_collection_member")
        fixed = {key: row[key] for key in ("path", "bytes", "sha256")}
        observed = read_bound(fixed)
        require(observed == {key: row[key] for key in observed}, "original_collection_member_metadata_changed")
        actual[str(path)] = dict(fixed, metadata=observed)
    require(sum(row["bytes"] for row in actual.values()) == bound["wholeOriginalBytes"], "complete_original_collection_size_differs")
    product_refs = {row["path"]: row for row in collection["productsRehashed"]}
    require(set(product_refs) == {item["library"]["path"], item["archive"]["path"]}, "exact_original_binary_and_archive_required")
    for fixed in (item["library"], item["archive"]):
        row = product_refs[fixed["path"]]
        require({key: row[key] for key in ("path", "bytes", "sha256")} == fixed, "original_product_reference_differs")
        observed = read_bound(fixed)
        require(observed == {key: row[key] for key in observed}, "original_product_metadata_changed")
    read_bound(bound["archive"])
    return {"indexSHA256": bound["index"]["sha256"], "archiveSHA256": bound["archive"]["sha256"],
            "members": len(actual), "wholeOriginalBytes": bound["wholeOriginalBytes"], "actualOriginals": actual,
            "originalProducts": product_refs}

def resource_check(start_free):
    current = shutil.disk_usage(OUTPUT.parent).free
    require(current >= FLOOR, "assembly_live_2GiB_floor")
    require(start_free - current <= BINDING["resource"]["incrementBytes"] + CONCURRENT, "assembly_shared_increment_exceeded")
    return current


def simple(path,pulse=lambda:None):
    ref=I.file_ref(path,pulse=pulse)
    return {key:ref[key] for key in ("path","bytes","sha256")}

def input_slice(context,binding,phase,budget):
    root=Path(context["phasesRoot"])/("native-"+phase)
    closure_path=root/"phase-closure.json"
    closure=I.decode(closure_path.read_bytes())
    require(closure["status"]=="PASS_NATIVE_PHASE_AND_ORIGINAL_COLLECTION"
            and closure["bindingSHA256"]==binding["_bindingSHA256"]
            and closure["ownerRef"]==binding["ownerRef"] and closure["allKnownGroupsClosed"] is True,
            "actual_same_run_slice_collection_closure")
    receipt_path=root/"evidence/receipt.json"
    receipt_ref=simple(receipt_path,budget.check_live)
    require(receipt_ref=={k:closure["producerReceipt"][k] for k in receipt_ref},
            "actual_slice_terminal_receipt_join")
    receipt=I.decode(receipt_path.read_bytes())
    require(receipt["status"]=="SOURCE_VERIFIED_SINGLE_GO_RUNTIME_APPLE_SLICE_BUILT_NOT_ACCEPTED"
            and receipt["sourceManifestSHA256"]==context["sourceManifestSHA256"]
            and receipt["controllerCommit"]==context["workflowSourceCommit"]
            and receipt["controllerSHA256"]==binding["controls"]["run_current_native.py"]["sha256"]
            and receipt["bindingSHA256"]==binding["_bindingSHA256"]
            and receipt["sourceUnchanged"] is True and receipt["sourceFilesVerified"]==binding["source"]["expectedFiles"]==5199
            and receipt["independentGoRuntimeCount"]==1 and receipt["nativeLibraryBuildInvocations"]==1
            and receipt["slicePhase"]==phase and receipt["firstFailure"] is None
            and receipt["allKnownGroupsClosed"] is True
            and receipt["currentNativeHTTPAcceptance"] is False
            and receipt["x86_64SimulatorBuilt"] is False and receipt["generatedInvocationLinked"] is False,
            "actual_current_slice_scope")
    abi=receipt["publicABI"]
    require(abi["status"]=="PASS_ORIGINAL_PUBLIC_DECLARATIONS_AND_CONSUMERS_NOT_RUNTIME"
            and abi["sourceManifestSHA256"]==context["sourceManifestSHA256"]
            and abi["contractSHA256"]==binding["source"]["abiContract"]["sha256"]
            and abi["helperSHA256"]==binding["controls"]["native_abi.py"]["sha256"]
            and abi["originalNativeExports"]==377
            and abi["allOriginalPublicDeclarationsRetained"] is True
            and abi["newExports"]==["ServiceAccountGlobalP2PSet","MobileSetDiscoveryProxy"]
            and abi["actualConsumerCommit"]=="4728c190ce6372abf673cd24cdbaf3549c01c282"
            and abi["runtimeAcceptance"] is False and abi["lanParity"] is False,
            "same_run_original_public_abi_and_consumer_typecheck")
    require(receipt["commands"] and all(row["exitCode"]==0 and row["status"]=="PASS_EXIT_0"
            and row["ownedGroupObservationStatus"]=="ABSENT_ESRCH" for row in receipt["commands"]),
            "every_original_native_command_closed_pass")
    identifier="ios-arm64-simulator" if phase=="simulator" else "ios-arm64"
    item={"root":str(root),"receipt":receipt_ref,
          "command":simple(root/"evidence/combined-gomobile-bind.command.json",budget.check_live),
          "log":simple(root/"evidence/combined-gomobile-bind.log",budget.check_live),
          "frameworkInventory":simple(root/"framework-files.json",budget.check_live),
          "library":simple(root/"Lib.xcframework"/identifier/"Lib.framework/Lib",budget.check_live),
          "archive":simple(root/"Lib.xcframework.zip",budget.check_live),
          "collection":closure["collection"],"evidenceRelativePath":"evidence"}
    return item,receipt

def assemble(context,binding,root,run,budget,result):
    global BINDING,OUTPUT
    OUTPUT=root
    manifest_bytes,manifest,modes=I.source_contract(context,binding,budget.check_live)
    identity=RI.identity(manifest_bytes,manifest["runtimeBuildDate"])
    source=Path(context["sourceRoot"])
    prepare=Path(context["phasesRoot"])/"native-prepare"
    prep_closure=I.decode((prepare/"phase-closure.json").read_bytes())
    require(prep_closure["status"]=="PASS_NATIVE_PHASE_AND_ORIGINAL_COLLECTION"
            and prep_closure["bindingSHA256"]==binding["_bindingSHA256"],"same_run_preparation_closed")
    prep_ref=prep_closure["phaseProducts"]
    require(I.file_ref(prep_ref["path"],pulse=budget.check_live)==prep_ref,"same_run_preparation_record")
    prepared=I.decode(Path(prep_ref["path"]).read_bytes())
    I.verify_source(source,manifest,modes,context["sourceManifestSHA256"],
                    prepared["nativeFiles"],budget.check_live)
    BINDING={"slices":{},"resource":{}}
    proofs={}
    for phase in ("simulator","device"):
        item,proof=input_slice(context,binding,phase,budget)
        BINDING["slices"][phase]=item
        proofs[phase]=proof
    retained={phase:verify_collection(phase) for phase in ("simulator","device")}
    full_input_bytes=0
    for item in BINDING["slices"].values():
        rows=I.decode(read_bound(item["frameworkInventory"],body=True))
        full_input_bytes+=sum(row["bytes"] for row in rows.values())
    increment=2*full_input_bytes+256*1024**2
    BINDING["resource"]={"inputFrameworkBytes":full_input_bytes,"incrementBytes":increment}
    start_free=shutil.disk_usage(root).free
    require(start_free>=FLOOR+CONCURRENT+increment,"actual_original_assembly_increment_admission")
    result["assemblyResourceAdmission"]=dict(BINDING["resource"],freeBytes=start_free,
        liveFloorBytes=FLOOR,concurrentReserveBytes=CONCURRENT)
    frameworks=[]
    actual={}
    for phase in ("simulator","device"):
        item=BINDING["slices"][phase]
        proof=proofs[phase]
        phase_root=Path(item["root"])
        identifier="ios-arm64-simulator" if phase=="simulator" else "ios-arm64"
        command=read_bound(item["command"],body=True)
        rows=[row for row in proof["commands"] if row["name"]=="combined-gomobile-bind"]
        require(len(rows)==1 and I.decode(command)==rows[0],"original_actual_bind_row")
        runtime_proof=RI.qualify_slice(read_bound(item["receipt"],body=True),command,
                                      read_bound(item["log"],body=True),
                                      manifest_bytes,identity,phase)
        require(proof["runtimeIdentity"]==identity
                and proof["runtimeIdentityHelperSHA256"]==IDENTITY_HELPER_SHA
                and proof["fullAnyRuntimeVersion"]==identity["anyRuntimeVersion"],
                "complete_actual_native_runtime_identity")
        verify_original_source(source,manifest)
        for row in proof["commands"]:
            require(digest(phase_root/"evidence"/(row["name"]+".log"))==row["logSHA256"],
                    "all_original_slice_command_logs")
        expected=I.decode(read_bound(item["frameworkInventory"],body=True))
        require(proof["frameworkInventorySHA256"]==item["frameworkInventory"]["sha256"]
                and inventory(phase_root/"Lib.xcframework")==expected,
                "original_whole_framework_inventory")
        framework=phase_root/"Lib.xcframework"/identifier/"Lib.framework"
        require(digest(framework/"Lib")==item["library"]["sha256"],"actual_input_library")
        actual[phase]={"root":str(phase_root),"originalReceiptSHA256":item["receipt"]["sha256"],
            "binarySHA256":item["library"]["sha256"],"binaryBytes":item["library"]["bytes"],
            "frameworkFiles":inventory(framework),"runtimeIdentityQualification":runtime_proof}
        frameworks.append(framework)
    argv=["/usr/bin/xcodebuild","-create-xcframework"]
    for framework in frameworks:
        argv.extend(["-framework",str(framework)])
    argv.extend(["-output",str(root/"Lib.xcframework")])
    resource_check(start_free)
    (root/"tmp").mkdir(mode=0o700)
    run(argv,"create-xcframework",environment=dict(os.environ,DEVELOPER_DIR=context["developerDir"],
        TMPDIR=str(root/"tmp")),timeout=180)
    resource_check(start_free)
    info=plistlib.loads((root/"Lib.xcframework/Info.plist").read_bytes())
    rows={row["LibraryIdentifier"]:row for row in info["AvailableLibraries"]}
    require(set(rows)=={"ios-arm64","ios-arm64-simulator"},"exact_original_two_platforms")
    for phase in ("simulator","device"):
        identifier="ios-arm64-simulator" if phase=="simulator" else "ios-arm64"
        row=rows[identifier]
        require(row["LibraryPath"]=="Lib.framework" and row["SupportedArchitectures"]==["arm64"]
                and row["SupportedPlatform"]=="ios" and row.get("SupportedPlatformVariant","device")==phase,
                "original_assembled_platform_contract")
        require(inventory(root/"Lib.xcframework"/identifier/"Lib.framework")==actual[phase]["frameworkFiles"],
                "assembled_framework_bytes_changed")
    files=inventory(root/"Lib.xcframework")
    write(root/"framework-files.json",files)
    archive=root/"Lib.xcframework.zip"
    with zipfile.ZipFile(archive,"x",compression=zipfile.ZIP_DEFLATED,compresslevel=5) as zipped:
        for relative in files:
            budget.check_live()
            path=root/"Lib.xcframework"/relative
            zipped.write(path,str(path.relative_to(root)))
    I.verify_source(source,manifest,modes,context["sourceManifestSHA256"],
                    prepared["nativeFiles"],budget.check_live)
    for phase,item in BINDING["slices"].items():
        identifier="ios-arm64-simulator" if phase=="simulator" else "ios-arm64"
        require(digest(Path(item["receipt"]["path"]))==item["receipt"]["sha256"]
                and inventory(Path(item["root"])/"Lib.xcframework"/identifier/"Lib.framework")
                    ==actual[phase]["frameworkFiles"],"whole_original_slice_after_assembly")
    retained_after={phase:verify_collection(phase) for phase in ("simulator","device")}
    require(retained_after==retained,"complete_original_collections_unchanged")
    resource_check(start_free)
    product={
        "schema":"pinkha-current-hosted-two-arm-native-products-v1",
        "sourceManifestSHA256":context["sourceManifestSHA256"],"runtimeIdentity":identity,
        "controllerCommit":context["workflowSourceCommit"],"anytypeConsumerCommit":context["anytypeConsumerCommit"],
        "sameRun":{"runId":context["runId"],"attempt":context["runAttempt"],"job":context["job"]},
        "archive":simple(archive,budget.check_live),
        "frameworkInventory":simple(root/"framework-files.json",budget.check_live),
        "slices":BINDING["slices"],"originalCollectionsBefore":retained,
        "originalCollectionsAfter":retained_after,"inputFrameworksUnchanged":True,
        "architectures":{"iphoneos":["arm64"],"iphonesimulator":["arm64"]},
        "x86_64SimulatorBuilt":False,"generatedInvocationLinked":False,
        "currentNativeHTTPAcceptance":False,"applicationAcceptanceClaimed":False,
    }
    I.write_json(root/"assembly-products.json",product)
    return {"inputs":actual,"originalRetention":retained,"originalRetentionAfter":retained_after,
            "inputFrameworksUnchangedAfter":True,"archiveSHA256":product["archive"]["sha256"],
            "archiveBytes":product["archive"]["bytes"],"frameworkInventorySHA256":product["frameworkInventory"]["sha256"],
            "heartRuntimeVersion":identity["heartVersion"],"anyRuntimeVersion":identity["anyVersion"],
            "fullAnyRuntimeVersion":identity["anyRuntimeVersion"],"runtimeIdentity":identity,
            "assemblyProducts":I.file_ref(root/"assembly-products.json"),"nativeLibraryBuildsNow":0,
            "applicationBuilds":0,"testsExecutedNow":0,"sourceUnchanged":True}
