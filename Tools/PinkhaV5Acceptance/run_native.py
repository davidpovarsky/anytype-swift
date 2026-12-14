#!/usr/bin/env python3
"""Run original native fixtures against an actual V5 build and its retained inputs.

The V5 producer has a different receipt schema from V3. This consumer validates
that schema explicitly; it does not manufacture a V3 terminal result. Original
source verification, simulator lifecycle, enumeration, result qualification,
private witness preservation and process cleanup are reused without alteration.
"""
from __future__ import annotations
import argparse
import fcntl
import hashlib
import importlib.util
import json
import os
import pathlib
import platform
import plistlib
import re
import shutil
import signal
import subprocess
import sys
import time
import uuid

sys.dont_write_bytecode = True
Path = pathlib.Path
EXPECTED = {"app71": 71, "home88": 88, "settings5": 5, "creation10": 10,
            "settingsProfile8": 8, "footnote28": 28, "settingsInvocation3": 3, "sidebar30": 30}
WRAPPER_SHA = "9bbe0d255c09446e5d4f5930f8314e3ff7b87e024d275bcb9965be8f4becab71"
API_COMMIT = "c34cde781f0d0d548450fb801d646d6d2bfc7c94"
API_PATH = "Tools/PinkhaV3UIAcceptance/current_ui.py"
SDK = "58a3ade7353cc083263124730e246560eeb14daa"
GIB = 1024 ** 3

def require(ok, message):
    if not ok:
        raise ValueError(message)

def sha(path):
    with Path(path).open("rb") as handle:
        return hashlib.file_digest(handle, "sha256").hexdigest()

def pin(path):
    path = Path(path)
    return {"path": str(path), "bytes": path.stat().st_size, "sha256": sha(path)}

def read(path):
    return json.loads(Path(path).read_bytes())

def write(path, value):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(value, indent=2, sort_keys=True) + "\n")

def git(source, *args):
    return subprocess.check_output(["git", *args], cwd=source)

def load_api(source, path):
    expected = git(source, "show", API_COMMIT + ":" + API_PATH)
    require(path.read_bytes() == expected, "Original lifecycle API differs from Git")
    spec = importlib.util.spec_from_file_location("pinkha_v5_original_lifecycle", path)
    api = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(api)
    return api

def current_source_proof(api, source, commit, before, after):
    # Adapt only the inventory representation. Every captured hash remains the
    # V5 producer's actual hash; the original validator independently computes
    # the current file's Git blob and byte hash against the immutable tree.
    require(before == after, "Actual V5 source captures differ")
    tree = api.tracked_tree(source, commit)
    require(set(before) == set(tree), "V5 inventory omits a tracked input")
    entries = []
    for name in sorted(before):
        item, immutable = before[name], tree[name]
        require(item["mode"] == immutable["mode"], "Captured Git mode differs")
        row = {"path": name, "mode": item["mode"], "blob": immutable["blob"]}
        if item["mode"] == "160000":
            require(item["object"] == immutable["blob"], "Captured gitlink differs")
            row["kind"] = "gitlink"
        else:
            row.update(size=item["bytes"], sha256=item["sha256"],
                       kind="symlink" if item["mode"] == "120000" else "file")
        entries.append(row)
    mapped = {"schema": "pinkha-v3-tracked-source-inventory-v1",
              "source": commit, "entries": entries, "count": len(entries),
              "bytes": sum(row.get("size", 0) for row in entries)}
    return api.source_inventory(source, commit, mapped, dict(mapped))

def closure_observation(process, observations):
    identities = {row["pid"]: row["started"]
                  for point in observations for row in point["owned"]}
    identities[process["controllerPID"]] = process["controllerBirth"]
    rows = subprocess.check_output(
        ["/bin/ps", "-axo", "pid=,pgid=,lstart=,command="], text=True).splitlines()
    matches = []
    for line in rows:
        fields = line.split(None, 7)
        if len(fields) != 8:
            continue
        pid, group = int(fields[0]), int(fields[1])
        birth = " ".join(fields[2:7])
        if (pid in identities and birth == identities[pid]) or group == process["pgid"]:
            matches.append(line)
    require(not matches, "Original build still owns live processes")
    return {"at": time.time(), "knownIdentities": len(identities), "present": matches}

def transported_producer(api, source, commit, bft, path):
    """Bind a closed M4 producer to an independently verified Mac2 import.

    Producer process identities are qualified on the producer host. They are
    never interpreted as consumer-host PIDs. Source, SDK, Heart, Products and
    the original native lifecycle are still verified on the consumer host.
    """
    if path is None:
        return None
    manifest = read(path)
    require(manifest.get("schema") == "pinkha-v5-cross-host-products-v1"
            and manifest.get("source") == commit
            and manifest.get("producerHostId") == "host_ad3ff7114858ff16"
            and manifest.get("consumerHostId") == "host_a7a5c99a2800101b"
            and manifest.get("consumerHostname") == platform.node()
            and manifest.get("producerHostname") != platform.node(),
            "Explicit observed producer and consumer hosts required")
    require(manifest["producerResult"] == pin(bft / "RESULT.json"),
            "Transport belongs to another producer result")
    closed = json.loads(api.pinned(manifest["producerIndependentReturn"]))
    require(closed.get("schema") == "pinkha-v5-independent-build-return-v1"
            and closed.get("source") == commit
            and closed.get("producerHostname") == manifest["producerHostname"]
            and closed.get("originalResult") == pin(bft / "RESULT.json")
            and closed.get("originalExit") == 0 and closed.get("returned") is True
            and closed.get("workspaceLockFree") is True
            and closed.get("observedIdentities", 0) >= 3
            and len(closed.get("observations", [])) >= 2
            and all(point.get("present") == [] and point.get("sourceCompilers") == []
                    for point in closed["observations"]),
            "Producer-host independent physical return required")
    require(manifest["producerFinishedLease"]["path"] == str(bft / "lease-finished.json"),
            "Retained producer-host lease required")
    lease = json.loads(api.pinned(manifest["producerFinishedLease"]))
    require(closed["lease"]["sha256"] == manifest["producerFinishedLease"]["sha256"]
            and closed["lease"]["bytes"] == manifest["producerFinishedLease"]["bytes"],
            "Independent return and retained lease differ")
    imported = json.loads(api.pinned(manifest["transportImportReceipt"]))
    require(imported.get("schema") == "pinkha-v5-products-import-v1"
            and imported.get("status") == "IMPORTED_AND_VERIFIED"
            and imported.get("source") == commit
            and imported.get("consumerHostname") == platform.node()
            and imported.get("producerHostname") == manifest["producerHostname"]
            and imported.get("artifactSHA256") == manifest["artifact"]["sha256"]
            and imported.get("artifactBytes") == manifest["artifact"]["bytes"]
            and closed["at"] <= imported["startedAt"] <= imported["finishedAt"] <= time.time(),
            "Actual verified cross-host import receipt required")
    original = Path(manifest["originalProductsRoot"])
    products = Path(manifest["importedProductsRoot"])
    require(original == Path(lease["derived"]) / "Build/Products"
            and products.is_absolute() and products.resolve() == products
            and products.is_relative_to(bft.parent)
            and products != original and products.is_dir()
            and imported["importedProductsRoot"] == str(products),
            "Scoped unaliased imported Products required")
    require(manifest["importedProductInventory"] == imported["productInventory"],
            "Imported inventory reference differs")
    inventory = json.loads(api.pinned(manifest["importedProductInventory"]))
    process = read(bft / "process.json")
    require(process.get("producerHostname") == manifest["producerHostname"]
            and lease["state"] == "finished" and lease["pid"] == process["pid"]
            and lease["workspace"] == str(source)
            and closed["at"] >= read(bft / "RESULT.json")["productReturnCapture"]["capturedAt"],
            "Producer identity, source or return chronology differs")
    controller_path = str(bft.parent / (bft.name + "-producer.py"))
    require(process["controller"]["path"] == controller_path,
            "Original producer controller path differs")
    mapped = {
        controller_path: bft / "producer.py",
        "/Users/m1/.local/share/mac-storage/mac_storage.py": bft / "original-mac-storage.py",
    }
    def pinned(record):
        original_path = Path(record["path"])
        target = mapped.get(str(original_path))
        if target is None and original_path.is_relative_to(original):
            target = products / original_path.relative_to(original)
        if target is None:
            return api.pinned(record)
        require(target.is_file() and target.stat().st_size == record["bytes"]
                and sha(target) == record["sha256"], "Transported producer bytes differ")
        return target.read_bytes()
    return {"pinned": pinned, "manifest": pin(path), "receipt": manifest,
            "closed": closed, "lease": lease, "products": products,
            "inventory": inventory,
            "wrapperSHA256": "612cb6b337fb1d7dca01f2d9bf361cc7d6462c6297431c2717528918a20bc2b9"}

def qualify_build(api, helpers, source, commit, bft, root, transport_path=None):
    transport = transported_producer(api, source, commit, bft, transport_path)
    producer_pinned = transport['pinned'] if transport else api.pinned
    process, result = read(bft / "process.json"), read(bft / "RESULT.json")
    require(result["schema"] == "pinkha-v5-original-app-build-v1", "Actual V5 result required")
    require(result["source"] == process["source"] == commit and result["sdk"] == SDK,
            "Actual producer/source/SDK identities differ")
    require(type(result["exit"]) is int and result["exit"] == 0 and result["stopReason"] is None,
            "Original build did not finish successfully")
    require(all(result.get(k) is True for k in
                ["buildPassed", "actualXcodebuildCaptured", "headUnchanged", "trackedClean",
                 "untrackedUnchanged", "sourceInventoryMatched", "sdkInventoryMatched",
                 "heartInventoryMatched", "a2uiInputsUnchanged"]), "Producer conservation failed")
    require(result["ownedProcessObservations"] == [[], []] and not result["closureReadErrors"],
            "Producer's physical return is incomplete")
    require(result["xctestrun"], "No generated test descriptor")
    require(type(process["pid"]) is int and process["pid"] == process["pgid"] > 0,
            "Actual producer group identity absent")
    producer = producer_pinned(process["controller"])
    require(producer == (bft / "producer.py").read_bytes(), "Original producer code changed")
    require(process["wrapper"]["sha256"] == (transport["wrapperSHA256"] if transport else WRAPPER_SHA)
            and producer_pinned(process["wrapper"]) == (bft / "original-mac-storage.py").read_bytes(),
            "Original managed wrapper changed")

    capture = json.loads(api.pinned(process["actualXcodebuild"]))
    require(capture["schema"] == "pinkha-v5-managed-xcodebuild-identity-v1"
            and capture["method"] == "Darwin sysctl KERN_PROCARGS2",
            "Actual managed child capture required")
    require(capture["pid"] != process["pid"]
            and capture["ppid"] == capture["pgid"] == capture["wrapperPID"] == process["pid"]
            and capture["wrapperCommand"] == process["command"],
            "Captured child is not this producer's child")
    require(process["started"] <= capture["capturedAt"] <= result["finished"],
            "Child observation outside producer lifetime")
    lease = json.loads(Path(capture["leaseSnapshot"]).read_bytes())
    require(sha(capture["leaseSnapshot"]) == capture["leaseSHA256"]
            and lease["state"] == "running" and lease["pid"] == process["pid"]
            and lease["child_pid"] == capture["pid"] and lease["workspace"] == str(source),
            "Original running lease differs")
    require((transport["lease"] if transport else read(capture["leasePath"]))["state"] == "finished",
            "Managed producer not returned")
    wrapper = process["command"]
    require(wrapper[0] == "/opt/homebrew/bin/mac-storage" and wrapper.count("--") == 1,
            "Original managed build required")
    arguments = wrapper[wrapper.index("--") + 1:]
    developer = "/Applications/Xcode_27.2.app/Contents/Developer"
    expected = [developer + "/usr/bin/xcodebuild", *arguments,
                "-derivedDataPath", lease["derived"], "-clonedSourcePackagesDirPath",
                lease["sources"], "-packageCachePath", lease["packages"]]
    require(capture["argv"] == expected and capture["developerDirectory"] == developer,
            "Captured xcodebuild arguments differ")
    require(arguments[0] == "build-for-testing"
            and arguments.count("-configuration") == arguments.count("-scheme") == 1
            and arguments[arguments.index("-configuration") + 1] == "Debug-Anytype"
            and arguments[arguments.index("-scheme") + 1] == "Anytype"
            and arguments[arguments.index("-destination") + 1] == "generic/platform=iOS Simulator"
            and arguments[arguments.index("-project") + 1] == str(source / "Anytype.xcodeproj"),
            "Original App build settings differ")
    flags = [s for s in arguments if s.startswith("OTHER_SWIFT_FLAGS=")]
    require(len(flags) == 1 and flags[0].split("=", 1)[1].split()
            == ["$(inherited)"] + [v for name in api.FLAGS for v in ("-D", name)],
            "Original combined compile conditions differ")
    for setting in ["ENABLE_TESTABILITY=YES", "ONLY_ACTIVE_ARCH=YES", "ARCHS=arm64",
                    "SWIFT_OPTIMIZATION_LEVEL=-Onone", "CODE_SIGN_IDENTITY=-",
                    "CODE_SIGNING_ALLOWED=YES", "CODE_SIGNING_REQUIRED=YES",
                    "-onlyUsePackageVersionsFromResolvedFile", "-disableAutomaticPackageResolution"]:
        require(arguments.count(setting) == 1, "Original setting absent: " + setting)
    env = read(bft / "build-environment.json")
    require(env["DEVELOPER_DIR"] == developer and env["PINKHA_ANY_NATIVE_ARTIFACT"] == "verified-unified-v1"
            and env["PINKHA_NATIVE_T2_AUTHORIZED_READ_V1"] == "1"
            and env["PYTHONDONTWRITEBYTECODE"] == "1", "Original build environment differs")
    require((bft / "build-environment.json").stat().st_mtime <= process["started"],
            "Build environment was not captured before entry")
    require(b"** TEST BUILD SUCCEEDED **" in api.pinned(result["log"]),
            "Actual successful build stdout absent")
    require(Path(arguments[arguments.index("-resultBundlePath") + 1]).is_dir(),
            "Original build result bundle absent")
    before, after = read(bft / "source-inventory-before.json"), read(bft / "source-inventory-after.json")
    source_proof = current_source_proof(api, source, commit, before, after)
    require(source_proof["managedFiles"] == result["sourceInventoryFiles"], "Source count differs")

    bindings = read(bft / "original-source-bindings.json")
    intake = json.loads(api.pinned(bindings["sourceIntake"]))
    require(intake["candidate"] == commit and intake["sourceTransitionPassed"] is True
            and intake["sdkUnchanged"] is True
            and intake["status"] == "PASS_SOURCE_AND_ORIGINAL_SDK_CHECK", "Actual source intake failed")
    qualification = json.loads(api.pinned(bindings["sdkQualification"]))
    require(qualification["sdkRevision"] == SDK, "Original SDK qualification differs")
    for record in qualification["receiptFiles"]:
        api.pinned(record)
    sdk = source / "Dependencies/Hanlin"
    require(git(sdk, "rev-parse", "HEAD").decode().strip() == SDK, "Current SDK commit differs")
    marker = sdk / ".hanlin-sdk/pinkha-application-source.json"
    require(sha(marker) == intake["sdkMarkerSHA256"], "Original installer marker differs")
    sdk_before, sdk_after = read(bft / "sdk-inventory-before.json"), read(bft / "sdk-inventory-after.json")
    require(sdk_before == sdk_after == read(marker)["inventory"],
            "Actual SDK input bytes differ")
    heart_before, heart_after = read(bft / "heart-inventory-before.json"), read(bft / "heart-inventory-after.json")
    require(heart_before == heart_after and heart_before, "Original Heart captures differ or are empty")
    normalized_heart = {}
    heart_root = source / "Dependencies/Middleware/Lib.xcframework"
    for name, record in heart_before.items():
        require(isinstance(name, str) and all(part not in {"", ".", ".."} for part in name.split("/"))
                and record["path"] == str(heart_root / name), "Unscoped captured Heart file")
        api.pinned(record)
        normalized_heart[name] = {"bytes": record["bytes"], "sha256": record["sha256"]}
    normalized_before = root / "evidence/v5-heart-before-adapter.json"
    normalized_after = root / "evidence/v5-heart-after-adapter.json"
    write(normalized_before, normalized_heart)
    write(normalized_after, normalized_heart)
    dependencies = {"sdk": {"before": pin(bft / "sdk-inventory-before.json"),
                              "after": pin(bft / "sdk-inventory-after.json"), "receipt": pin(marker)},
                    "heart": {"before": pin(normalized_before), "after": pin(normalized_after),
                              "receipt": pin(source.parent / "native-heart-copy.json")}}
    dependency_proof = api.validate_dependency_files({"dependencies": dependencies}, source, helpers)
    write(root / "evidence/v5-dependency-adapter-provenance.json",
          {"heartBefore": pin(bft / "heart-inventory-before.json"),
           "heartAfter": pin(bft / "heart-inventory-after.json"),
           "representationOnly": True, "originalValidation": dependency_proof})
    for record in bindings["a2ui"]["inputPins"] + bindings["a2ui"]["products"]:
        api.pinned(record)
    observations = read(bft / "resource-observations.json")
    if transport:
        returned = transport["closed"]["observations"]
    else:
        returned = [closure_observation(process, observations)]
        time.sleep(0.3)
        returned.append(closure_observation(process, observations))
    original_products = Path(lease["derived"]) / "Build/Products"
    products = transport["products"] if transport else original_products
    product_return = result.get("productReturnCapture")
    require(isinstance(product_return, dict)
            and product_return.get("schema") == "pinkha-v5-products-at-producer-return-v1"
            and product_return.get("source") == commit
            and product_return.get("producerPID") == process["pid"]
            and product_return.get("productsRoot") == str(original_products)
            and product_return.get("workspaceLockHeld") is True
            and result["finished"] <= product_return["startedAt"] <= product_return["capturedAt"] <= time.time(),
            "Actual producer-return Products capture required")
    retained_inventory = json.loads(api.pinned(product_return["inventory"]))
    inventory_function = product_return["originalInventoryFunction"]
    require(inventory_function["source"] == commit
            and hashlib.sha256(git(source, "show", commit + ":" + inventory_function["path"])).hexdigest()
            == inventory_function["sha256"], "Original inventory implementation differs")
    descriptor_pins = product_return["descriptors"]
    require({p["path"] for p in descriptor_pins} == set(result["xctestrun"])
            and len(descriptor_pins) == len(result["xctestrun"]), "Retained descriptor set differs")
    for record in descriptor_pins:
        producer_pinned(record)
    if transport:
        require(transport["inventory"] == retained_inventory,
                "Imported Products differ from retained producer-return inventory")
    descriptor = [products / Path(p).name for p in result["xctestrun"]
                  if Path(p).parent == original_products]
    require(len(descriptor) == 1 and descriptor[0].is_file(), "One actual App descriptor required")
    proof = {"schema": "pinkha-v5-native-build-consumer-proof-v1",
             "producerResult": pin(bft / "RESULT.json"), "producerProcess": pin(bft / "process.json"),
             "originalBuildCode": pin(bft / "producer.py"), "actualXcodebuild": process["actualXcodebuild"],
             "sourceBefore": pin(bft / "source-inventory-before.json"),
             "sourceAfter": pin(bft / "source-inventory-after.json"), "sourceProof": source_proof,
             "originalSDKMarker": pin(marker), "heartFiles": len(heart_before),
             "dependencyProof": dependency_proof, "productsAtProducerReturn": product_return,
             "physicalReturn": returned, "buildReceiptRewritten": False,
             "crossHostTransport": transport["manifest"] if transport else None}
    write(root / "evidence/build-consumer-proof.json", proof)
    return products, descriptor[0], before, retained_inventory, dependencies

def methods_from_file(text, file):
    if "testClasses" not in file:
        return [Path(file["path"]).stem + "/" + n
                for n in re.findall(r"\bfunc\s+(test\w+)\s*\(", text)]
    declarations = list(re.finditer(
        r"(?m)^(?:(?:private|fileprivate|internal|public|open|final)\s+)*class\s+"
        r"([A-Za-z_]\w*)\b([^\n{]*)\{", text))
    cases = [(i, d) for i, d in enumerate(declarations) if re.search(r"\bXCTestCase\b", d.group(2))]
    require([d.group(1) for _, d in cases] == file["testClasses"], "Original XCTest classes differ")
    found = []
    for i, d in cases:
        end = declarations[i + 1].start() if i + 1 < len(declarations) else len(text)
        found.extend(d.group(1) + "/" + n for n in re.findall(r"\bfunc\s+(test\w+)\s*\(", text[d.end():end]))
    require(len(found) == len(re.findall(r"\bfunc\s+(test\w+)\s*\(", text)), "Undeclared test method")
    return found

def main():
    parser = argparse.ArgumentParser()
    for name in ["source", "bft", "api", "plan", "root", "storage-plan"]:
        parser.add_argument("--" + name, type=Path, required=True)
    parser.add_argument("--cohort", action="append", required=True)
    parser.add_argument("--device-type", required=True)
    parser.add_argument("--producer-transport", type=Path)
    args = parser.parse_args()
    require(platform.system() == "Darwin" and platform.machine() == "arm64", "Apple Silicon required")
    require(not args.root.exists() and args.root.is_absolute()
            and args.root.parent.resolve() == args.root.parent, "Fresh private evidence root required")
    require(args.source.resolve() == args.source, "Unaliased source required")
    args.root.mkdir(mode=0o700)
    api = load_api(args.source, args.api)
    selection = read(args.plan)
    require(selection["schema"] == "pinkha-v5-original-native-plan-v1", "Explicit V5 selection plan required")
    commit = selection["source"]
    require(re.fullmatch(r"[0-9a-f]{40}", commit), "Full source commit required")
    require(args.cohort and len(set(args.cohort)) == len(args.cohort)
            and set(args.cohort) <= set(EXPECTED), "Known distinct cohorts required")
    storage = read(args.storage_plan)
    require(storage["workspace"] == str(args.source), "Workspace lock belongs to another source")
    lock = open(Path("/Users/m1/.local/state/mac-storage/locks") / storage["workspace_lock_key"], "a+")
    fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
    shared, helpers, hooks, _, _ = api.original_apis(args.source, commit, args.root / "originals")
    limits = {"maximumElapsedSeconds": 2400, "minimumFreeDiskBytes": int(5.25 * GIB),
              "maximumNewDiskBytes": int(2.5 * GIB), "minimumHostFreeRAMBytes": int(1.5 * GIB),
              "maximumOwnedProcessRSSBytes": 3 * GIB}
    commands = api.current_commands(shared.Commands, args.root / "commands", args.source, limits,
                                    "/Applications/Xcode_27.2.app/Contents/Developer")
    result = {"schema": "pinkha-v5-original-native-result-v1", "status": "FAIL",
              "source": commit, "cohorts": {}, "releaseAccepted": False, "physicalDevice": "NOT_RUN"}
    consumer, built, before, dependencies = None, {}, None, None
    previous = {s: signal.getsignal(s) for s in [signal.SIGINT, signal.SIGTERM]}
    def interrupted(number, _frame):
        raise KeyboardInterrupt("Owned native controller interrupted: " + str(number))
    for number in previous:
        signal.signal(number, interrupted)
    try:
        write(args.root / "evidence/controller.json", {"code": pin(__file__), "api": pin(args.api),
              "originalAPICommit": API_COMMIT, "selection": pin(args.plan), "resourceLimits": limits})
        available = api.available_memory()
        require(available >= int(3.625 * GIB), "2.125 GiB prospective RAM plus 1.5 GiB reserve required")
        require(shutil.disk_usage(args.root).free >= limits["minimumFreeDiskBytes"] + limits["maximumNewDiskBytes"],
                "Native NEW disk forecast does not fit")
        require(subprocess.check_output(["/usr/sbin/sysctl", "-n", "kern.memorystatus_vm_pressure_level"],
                                        text=True).strip() == "1", "Host memory pressure is not normal")
        require(subprocess.run(["launchctl", "print", "gui/" + str(os.getuid())],
                               capture_output=True).returncode == 0, "Original Aqua domain required")
        write(args.root / "evidence/fresh-entry.json", {"at": time.time(), "availableRAM": available,
              "prospectiveRAM": int(2.125 * GIB), "freeDisk": shutil.disk_usage(args.root).free,
              "pid": os.getpid(), "uid": os.getuid()})
        result["toolchain"] = api.observe_toolchain(commands, {
            "developerDirectory": "/Applications/Xcode_27.2.app/Contents/Developer", "xcodeVersion": "27.2"})
        products, actual_descriptor, before, inventory, dependencies = qualify_build(
            api, helpers, args.source, commit, args.bft, args.root, args.producer_transport)
        selections = {}
        for group in selection["groups"]:
            name = group["name"]
            require(name in EXPECTED and len(group["methods"]) == EXPECTED[name]
                    and len(set(group["methods"])) == EXPECTED[name], "Original cohort cardinality differs")
            observed = []
            for file in group["sourceFiles"]:
                path = file["path"]
                require(path.startswith("AnytypeTests/") and path.endswith(".swift"), "Native fixture path required")
                data = git(args.source, "show", commit + ":" + path)
                require(data == (args.source / path).read_bytes() and len(data) == file["bytes"]
                        and hashlib.sha256(data).hexdigest() == file["sha256"], "Original fixture bytes differ")
                observed.extend(methods_from_file(data.decode(), file))
            require(set(observed) == set(group["methods"]) and len(observed) == EXPECTED[name],
                    "Original fixture methods differ")
            selections[name] = group["methods"]
        require(set(args.cohort) <= set(selections), "Selected cohort absent from source plan")
        require(shared.inventory(products) == inventory, "Current Products differ from retained producer inventory")
        write(args.root / "evidence/product-inventory.json", inventory)
        destination = args.root / "app-products"
        old_mask = os.umask(0)
        try:
            commands.run(["cp", "-cR", str(products), str(destination)], "clone-original-products", 180)
        finally:
            os.umask(old_mask)
        require(shared.inventory(destination) == inventory, "Original product clone changed")
        descriptor = destination / actual_descriptor.name
        require(sha(descriptor) == sha(actual_descriptor), "Generated descriptor changed")
        data = plistlib.loads(descriptor.read_bytes())
        targets = data.get("TestConfigurations", [{}])[0].get("TestTargets", [])
        matches = [t for t in targets if t.get("BlueprintName") == api.NATIVE]
        require(len(matches) == 1 and not matches[0].get("SkipTestIdentifiers"), "Original test target excludes cases")
        built["app"] = {"products": destination, "inventory": inventory, "copies": {},
                        "descriptor": descriptor, "originalSelection": matches[0].get("OnlyTestIdentifiers", [])}
        app = destination / "Debug-Anytype-iphonesimulator/Anytype.app"
        require(plistlib.loads((app / "Info.plist").read_bytes())["CFBundleIdentifier"] == api.BUNDLE,
                "Original App identity differs")
        commands.run(["/usr/bin/codesign", "--verify", "--deep", "--strict", str(app)],
                     "verify-original-app", 120)
        result["originalSDKCheck"] = api.check_original_sdk(commands, args.source)
        log, _ = commands.run(["xcrun", "simctl", "list", "--json"], "actual-runtime-inventory", 60)
        runtimes = json.loads(Path(log).read_bytes())
        runtime = [r for r in runtimes["runtimes"] if r["identifier"] == api.RUNTIME]
        devices = [d for d in runtimes["devicetypes"] if d["identifier"] == args.device_type]
        require(len(runtime) == len(devices) == 1 and runtime[0]["isAvailable"] is True
                and runtime[0]["version"] == api.OS_VERSION and runtime[0]["buildversion"] == api.OS_BUILD,
                "Exact original iOS runtime required")
        require(devices[0]["name"].startswith("iPhone"), "Original App native iPhone family required")
        supported = {d["identifier"] if isinstance(d, dict) else d
                     for d in runtime[0].get("supportedDeviceTypes", [])}
        require(not supported or args.device_type in supported, "Unsupported original runtime device")
        result["runtime"] = runtime[0]
        binding = {"sourceSHA": commit, "runID": str(time.time_ns() // 1000),
                   "runAttempt": "1", "nonce": uuid.uuid4().hex}
        result["binding"] = binding
        result["bindingIdentityKind"] = "local unique evidence identity; not a hosted workflow ID"
        consumer = hooks["OriginalConsumerHooks"]()
        consumer.root, consumer.source = args.root, args.source
        consumer.admission = {"deviceType": args.device_type, "deviceFamily": "iphone",
                              "appLanguage": "en", "appearance": "light", "resourceLimits": limits}
        consumer.commands, consumer.built, consumer.app = commands, built, app
        consumer.binding, consumer.helpers = binding, helpers
        consumer.carriers = helpers["run_ui27"].code_carriers(app)
        consumer.devices, consumer.invoked_devices, consumer.current = [], set(), None
        directory = args.root / "evidence/lanes/app-units"
        directory.mkdir(parents=True, mode=0o700)
        udid, _ = consumer.create("app-units", directory, editor=False)
        for name in args.cohort:
            outcome, _ = consumer.stage(directory, name, udid,
                [method + "()" for method in selections[name]], {}, target=api.NATIVE, allowance=300)
            result["cohorts"][name] = outcome
            write(args.root / "evidence/PROGRESS.json", result)
        result["status"] = "PASS_SELECTED_ORIGINAL_NATIVE_TESTS"
        result["passedSelectedCount"] = sum(EXPECTED[name] for name in args.cohort)
    except BaseException as error:
        result["firstFailure"] = shared.error(error)
    finally:
        errors = []
        if consumer:
            for udid in consumer.devices:
                try:
                    result["retainedPrivateWitnesses"] = consumer.preserve(
                        udid, args.root / "evidence/lanes/app-units", "app-units")
                except BaseException as error:
                    errors.append({"phase": "preserve", **shared.error(error)})
                try:
                    commands.run(["xcrun", "simctl", "shutdown", udid],
                                 "owned-final-shutdown", 60, capacity=False)
                except BaseException as error:
                    errors.append({"phase": "owned-shutdown", **shared.error(error)})
        for group in commands.groups:
            try:
                if group not in commands.absent_groups and commands.present(group):
                    commands.stop(group)
            except BaseException as error:
                errors.append({"phase": "owned-process-return", "group": group, **shared.error(error)})
        try:
            result["ownedGroups"] = hooks["observe_owned_groups"](commands)
        except BaseException as error:
            result["ownedGroups"] = {"status": "FAIL", "observationError": shared.error(error)}
            errors.append({"phase": "owned-group-observation", **shared.error(error)})
        for value in built.values():
            try:
                shared.product_integrity(value)
            except BaseException as error:
                errors.append({"phase": "products", **shared.error(error)})
        if dependencies is not None:
            try:
                result["dependenciesAfter"] = api.validate_dependency_files(
                    {"dependencies": dependencies}, args.source, helpers)
            except BaseException as error:
                errors.append({"phase": "dependencies-after", **shared.error(error)})
        if before is not None:
            try:
                result["sourceAfter"] = current_source_proof(api, args.source, commit, before, before)
            except BaseException as error:
                errors.append({"phase": "source", **shared.error(error)})
        if errors or result["ownedGroups"]["status"] != "PASS":
            result["status"] = "FAIL"
        result.update(cleanupErrors=errors, finishedAt=time.time())
        write(args.root / "evidence/RESULT.json", result)
        for number, handler in previous.items():
            signal.signal(number, handler)
        fcntl.flock(lock, fcntl.LOCK_UN)
        lock.close()
    print(json.dumps({k: result.get(k) for k in
                      ["status", "source", "passedSelectedCount", "firstFailure", "cleanupErrors"]}))
    return 0 if result["status"] == "PASS_SELECTED_ORIGINAL_NATIVE_TESTS" else 1

if __name__ == "__main__":
    raise SystemExit(main())
