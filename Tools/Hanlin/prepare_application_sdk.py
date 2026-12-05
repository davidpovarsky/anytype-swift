#!/usr/bin/env python3
"""Prepare the original selected application SDK for the original editor.

This intake reuses the immutable SDK installer and the authenticated original
Maktabah source validator. It grants source/native-input custody only. The
original Debug and both Release producer gates remain separate and mandatory.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
from pathlib import Path
import runpy
import subprocess
import sys
from types import SimpleNamespace

ROOT = Path(__file__).resolve().parents[2]
HERE = Path(__file__).resolve().parent
INPUT = HERE / "application-sdk50b.inputs.json"
LOCK = HERE / "application-sdk50b.lock.json"
CONTRACT = HERE / "application-sdk50b.source-contract.json"
DESTINATION = "Dependencies/Hanlin"


def require(value, message):
    if not value:
        raise ValueError(message)


def sha(path):
    path = Path(path)
    require(path.is_file() and not path.is_symlink(), "Missing or aliased source input")
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def git(root, *args):
    return subprocess.check_output(
        ["git", "--no-replace-objects", "-C", str(root), *args],
        env={**os.environ, "GIT_OPTIONAL_LOCKS": "0"}, timeout=120,
    ).strip()


def write(path, value):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(value, indent=2, sort_keys=True) + "\n")


def canonical(value):
    return hashlib.sha256(
        json.dumps(value, sort_keys=True, separators=(",", ":"), ensure_ascii=False).encode()
    ).hexdigest()


def inputs(validator_path, original_proof, sdk_source):
    pin = json.loads(INPUT.read_bytes())
    require(pin["schema"] == "anytype.original-hanlin-application-intake/1"
            and pin["scope"] == "SOURCE_AND_ORIGINAL_NATIVE_INPUTS_ONLY"
            and pin["nativeEditorAcceptance"] is False
            and pin["fullApplicationAcceptance"] is False,
            "Intake scope must not claim native editor or app acceptance")
    validator_path, original_proof, sdk_source = (
        Path(p).absolute() for p in (validator_path, original_proof, sdk_source))
    require(all(p.resolve() == p for p in (validator_path, original_proof, sdk_source)),
            "An original intake input is aliased")
    require(sha(validator_path) == pin["sourceValidator"]["sha256"],
            "Original source validator bytes differ")
    validator_root = validator_path.parents[2]
    require(git(validator_root, "show", pin["sourceValidator"]["commit"] + ":" +
                pin["sourceValidator"]["path"]) == validator_path.read_bytes().strip(),
            "Original source validator is not the reviewed public input")
    require(sha(CONTRACT) == pin["sourceContractSHA256"]
            and sha(original_proof) == pin["originalApplicationProofSHA256"],
            "Original source contract or complete proof differs")
    validator = runpy.run_path(str(validator_path))
    contract = json.loads(CONTRACT.read_bytes())
    proof = json.loads(original_proof.read_bytes())
    lock = json.loads(LOCK.read_bytes())
    require(lock == {"revision": pin["revision"], "products": pin["products"]}
            and contract["revision"] == proof["revision"] == pin["revision"]
            and contract["tree"] == proof["tree"] == pin["tree"]
            and contract["products"] == proof["products"] == pin["products"]
            and proof["contractSHA256"] == pin["sourceContractSHA256"]
            and proof["nativeAcceptance"] is False
            and proof["originalAppAdmission"] is False,
            "Original application source/profile tuple differs")
    profile = validator["qualified_profile"](contract)
    require(proof["profileQualification"] == profile,
            "Complete original qualification profile differs")
    installer = sdk_source / "Scripts/SDK/install.py"
    require(git(sdk_source, "rev-parse", "HEAD").decode() == pin["revision"]
            and git(sdk_source, "rev-parse", "HEAD^{tree}").decode() == pin["tree"]
            and sha(installer) == pin["originalInstallerSHA256"]
            and git(sdk_source, "show", "HEAD:Scripts/SDK/install.py") ==
                installer.read_bytes().strip(),
            "Original installer source or immutable SDK differs")
    original = SimpleNamespace(**runpy.run_path(str(installer)))
    return pin, contract, profile, proof, validator, original, installer


def verified_snapshot(host, relative, context):
    pin, contract, profile, proof, validator, original, _ = context
    host = Path(host).resolve(strict=True)
    sdk = host / relative
    require(sdk.is_dir() and not sdk.is_symlink() and sdk.resolve() == sdk,
            "Original SDK must be an independent physical checkout")
    installation = original.check(host, LOCK, relative)
    head = validator["head_index"](sdk, contract)
    for name, row in validator["source_rows"](contract).items():
        validator["verify_blob"](validator["regular_bytes"](validator["owned_path"](sdk, name)), row, name)
    for name, digest in contract["manifestInputs"].items():
        require(sha(sdk / name) == digest, "Original manifest input changed: " + name)
    graph, patterns = validator["inspect_package_graph"](sdk, contract, profile, original)
    require(graph["sourcePaths"] == profile["sourcePaths"]
            and graph["binaryTargets"] == profile["binaryTargets"]
            and patterns == installation["sparsePatterns"],
            "Actual selected graph differs from the original qualification")
    native = json.loads((sdk / ".hanlin-sdk/native-artifacts-installed.json").read_bytes())
    require(sha(sdk / "docs/native-artifacts.json") == pin["nativeCatalogSHA256"],
            "Original published catalog changed")
    inventory, snapshots = validator["installed_inventory"](
        sdk, head, profile, original.BOOTSTRAP_PATTERNS,
        native["paths"], native.get("preparedSourceSHA256", {}))
    require(inventory == proof["inventory"],
            "Complete physical producer inventory differs from the original application proof")
    require(all(validator["identity"](sdk / name) == observed
                for name, observed in snapshots.items()),
            "Original physical input changed during its verification")
    files = {name: row["sha256"] for name, row in inventory.items() if row["kind"] == "file"}
    record = {
        "revision": pin["revision"], "files": files,
        "applicationSDK": {
            "mode": "application-v1", "products": pin["products"],
            "sourceContractSHA256": pin["sourceContractSHA256"],
            "originalApplicationProofSHA256": pin["originalApplicationProofSHA256"],
            "sourceValidator": pin["sourceValidator"],
            "completePhysicalInventorySHA256": canonical(inventory),
            "completePhysicalInventoryEntries": len(inventory),
            "regularFileCount": len(files),
            "originalInstallationSHA256": sha(sdk / ".hanlin-sdk/installation.json"),
            "originalNativeInstallationSHA256": sha(sdk / ".hanlin-sdk/native-artifacts-installed.json"),
            "hostRelativePath": relative,
            "newNativeOrEditorAcceptance": False,
        },
        "nativeInputs": {
            "releaseTag": native["releaseTag"], "catalogSHA256": pin["nativeCatalogSHA256"],
            "paths": native["paths"],
            "preparedSourceSHA256": native.get("preparedSourceSHA256", {}),
        },
    }
    return record



def materialize_original_native_source(host, context, evidence):
    """Restore only canonical tracked Libffi inputs lost by sparse rebootstrap.

    The original installer can retain its cached native receipt while bootstrap
    sparsity removes tracked headers. This does not repair or rewrite that
    installer/receipt. It materializes only five authenticated HEAD source blobs;
    the complete original physical inventory must still pass afterward.
    """
    pin, _, _, proof, _, _, _ = context
    sdk = Path(host).resolve(strict=True) / DESTINATION
    native_root = "Packages/HanlinExpoNativeAPI/Artifacts/Libffi.xcframework"
    names = [native_root + "/" + suffix for suffix in (
        "Info.plist", "ios-arm64/Headers/ffi.h", "ios-arm64/Headers/ffitarget.h",
        "ios-arm64_x86_64-simulator/Headers/ffi.h",
        "ios-arm64_x86_64-simulator/Headers/ffitarget.h")]
    require(sdk.is_dir() and not sdk.is_symlink() and sdk.resolve() == sdk,
            "Materialization requires the independent producer SDK")
    require(git(sdk, "rev-parse", "HEAD").decode() == pin["revision"]
            and git(sdk, "rev-parse", "HEAD^{tree}").decode() == pin["tree"],
            "Materialization requires the exact immutable SDK source")
    receipt_path = sdk / ".hanlin-sdk/native-artifacts-installed.json"
    receipt_sha = sha(receipt_path)
    native = json.loads(receipt_path.read_bytes())
    require(native_root in native["paths"]
            and sha(sdk / "docs/native-artifacts.json") == pin["nativeCatalogSHA256"],
            "Materialization must remain within the original native receipt")
    rows = []
    missing = []
    for name in names:
        row = proof["inventory"][name]
        require(row["kind"] == "file" and row["mode"] == 0o644
                and row["originalSource"]["mode"] == "100644",
                "Materialization source is not an original regular file")
        line = git(sdk, "ls-tree", "HEAD", "--", name).decode()
        require(line == "100644 blob " + row["originalSource"]["gitBlob"] + "\t" + name,
                "Materialization HEAD blob does not match the complete proof")
        blob = subprocess.check_output(
            ["git", "--no-replace-objects", "-C", str(sdk), "cat-file", "blob",
             row["originalSource"]["gitBlob"]], timeout=120)
        require(len(blob) == row["bytes"] and hashlib.sha256(blob).hexdigest() == row["sha256"],
                "Materialization HEAD bytes differ from the complete proof")
        target = sdk / name
        require(all(not parent.is_symlink() for parent in target.parents
                    if parent != sdk and sdk in parent.parents),
                "Native source parent is aliased")
        require(not target.is_symlink(), "Native source input is aliased")
        exists = target.exists()
        if exists:
            require(target.is_file() and sha(target) == row["sha256"]
                    and target.stat().st_mode & 0o777 == row["mode"],
                    "Existing native source bytes or mode differ; do not overwrite")
        else:
            missing.append(name)
        rows.append({"path": name, "presentBefore": exists, **row})
    argv = []
    if missing:
        argv = ["git", "--no-replace-objects", "-C", str(sdk), "restore",
                "--source=HEAD", "--worktree", "--ignore-skip-worktree-bits", "--", *missing]
        subprocess.run(argv, check=True, timeout=120)
    for row in rows:
        target = sdk / row["path"]
        require(target.is_file() and not target.is_symlink()
                and sha(target) == row["sha256"]
                and target.stat().st_size == row["bytes"]
                and target.stat().st_mode & 0o777 == row["mode"],
                "Original source materialization did not preserve the authenticated file")
    require(sha(receipt_path) == receipt_sha
            and git(sdk, "rev-parse", "HEAD").decode() == pin["revision"],
            "Materialization changed native receipt or source identity")
    record = {"status": "PASS_ORIGINAL_TRACKED_SOURCE_MATERIALIZATION",
              "sourceRevision": pin["revision"], "sourceTree": pin["tree"],
              "originalNativeReceiptSHA256": receipt_sha,
              "files": rows, "materializedFiles": len(missing), "argv": argv,
              "nativeReceiptModified": False, "nativeEditorAcceptance": False,
              "completePhysicalInventoryRequiredAfterward": True}
    write(Path(evidence) / "original-tracked-native-materialization.json", record)
    return record


def prepare(args):
    evidence = Path(args.evidence).absolute()
    require(evidence.resolve() == evidence and evidence.is_relative_to(ROOT / "build")
            and not evidence.exists(), "Evidence must be a fresh owned producer directory")
    evidence.mkdir(parents=True)
    result = {"status": "FAIL", "scope": "SOURCE_AND_ORIGINAL_NATIVE_INPUTS_ONLY",
              "nativeEditorAcceptance": False, "fullApplicationAcceptance": False}
    try:
        context = inputs(args.validator, args.original_proof, args.sdk_source)
        toolchain = context[0]["toolchain"]
        actual_xcode = subprocess.check_output(["xcodebuild", "-version"], text=True).strip()
        actual_sdks = {name: subprocess.check_output(
            ["xcrun", "--sdk", name, "--show-sdk-version"], text=True).strip()
            for name in ("iphoneos", "iphonesimulator")}
        require(actual_xcode == toolchain["xcode"]
                and all(actual_sdks[name] == toolchain[name + "SDK"] for name in actual_sdks)
                and os.environ.get("DEVELOPER_DIR") == toolchain["developerDirectory"],
                "Actual application SDK toolchain differs from this explicit cohort")
        write(evidence / "actual-toolchain.json", {"xcode": actual_xcode, "sdks": actual_sdks,
              "developerDirectory": os.environ["DEVELOPER_DIR"], "nativeBuilds": 0})
        if args.check:
            snapshot = verified_snapshot(ROOT, DESTINATION, context)
        else:
            source_host = Path(args.seed_host).absolute()
            seed = source_host / args.seed_relative
            require(source_host.resolve() == source_host
                    and seed.is_dir() and not seed.is_symlink()
                    and not (ROOT / DESTINATION).exists(),
                    "A verified seed and fresh independent destination are required")
            before = verified_snapshot(source_host, args.seed_relative, context)
            write(evidence / "seed-source-snapshot.json", before)
            (ROOT / DESTINATION).parent.mkdir(parents=True, exist_ok=True)
            command = ["/bin/cp", "-cR", str(seed), str(ROOT / DESTINATION)]
            subprocess.run(command, check=True)
            # This marker belongs to the original Maktabah installation only.
            # Its authenticated original remains at the seed; the new producer
            # receives its own unmodified installer's installation receipt.
            copied_host_marker = ROOT / DESTINATION / ".hanlin-sdk/maktabah-application-source.json"
            if copied_host_marker.exists():
                require(copied_host_marker.is_file() and not copied_host_marker.is_symlink(),
                        "Copied consumer marker changed type")
                copied_host_marker.unlink()
            argv = [sys.executable, str(context[-1]), "--host-root", str(ROOT),
                    "--lock", str(LOCK), "--destination", DESTINATION,
                    "--cache", str(Path(args.native_cache).absolute()),
                    "--source-cache", str(Path(args.sdk_source).absolute())]
            write(evidence / "original-installer-command.json", {"argv": argv, "cowCopy": command})
            with (evidence / "original-installer.stdout").open("wb") as out, (
                    evidence / "original-installer.stderr").open("wb") as err:
                completed = subprocess.run(argv, stdout=out, stderr=err)
            require(completed.returncode == 0, "Original SDK installer failed; retain raw evidence")
            materialize_original_native_source(ROOT, context, evidence)
            snapshot = verified_snapshot(ROOT, DESTINATION, context)
            require(snapshot["files"] == before["files"],
                    "COW intake changed an original compiled-source member")
        write(evidence / "original-hanlin-snapshot.json", snapshot)
        result.update(status="PASS_ORIGINAL_APPLICATION_SDK_INTAKE",
                      sourceRevision=context[0]["revision"],
                      sourceTree=context[0]["tree"],
                      sourceSnapshotSHA256=sha(evidence / "original-hanlin-snapshot.json"),
                      regularFiles=len(snapshot["files"]),
                      physicalEntries=snapshot["applicationSDK"]["completePhysicalInventoryEntries"],
                      originalInstallerSHA256=context[0]["originalInstallerSHA256"])
        return result
    except BaseException as error:
        result.update(errorType=type(error).__name__, error=str(error))
        raise
    finally:
        write(evidence / "RESULT.json", result)


def main():
    parser = argparse.ArgumentParser(__doc__)
    for name in ("validator", "original-proof", "sdk-source", "evidence"):
        parser.add_argument("--" + name, required=True, type=Path)
    parser.add_argument("--seed-host", type=Path)
    parser.add_argument("--seed-relative", default="Vendor/HanlinSDK")
    parser.add_argument("--native-cache", type=Path)
    parser.add_argument("--check", action="store_true")
    args = parser.parse_args()
    require(args.check or (args.seed_host is not None and args.native_cache is not None),
            "Preparation requires an explicit seed and native cache")
    print(json.dumps(prepare(args), indent=2, sort_keys=True))


if __name__ == "__main__":
    main()
