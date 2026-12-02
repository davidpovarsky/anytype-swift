#!/usr/bin/env python3
"""Delegate the explicit application profile to Hanlin's unchanged original installer.

This mode uses one canonical root package. It neither installs a second copy of
the four historical packages nor turns an application installation into their
old .pinkha-source.json receipt. An outer build owner must admit and retain the
original installer's real generator, resolver and native-artifact commands.
"""
from __future__ import annotations

import hashlib
import fnmatch
import json
import os
from pathlib import Path, PurePosixPath
import re
import stat
import subprocess
import sys
import tempfile
import types

REPOSITORY = "https://github.com/davidpovarsky/hanlin-ai.git"
SCHEMA = "pinkha-hanlin-original-application-source-v1"
MARKER = ".hanlin-sdk/pinkha-application-source.json"
INSTALLATION = ".hanlin-sdk/installation.json"
BOOTSTRAP = ("Scripts/SDK/install.py", "Scripts/SDK/native_artifacts.py")
GENERATED = ("Package.swift", "docs/agent-sdk/unified-package-manifest.json")
CACHE_NAMES = frozenset((".build", ".swiftpm"))
GENERATOR = "Scripts/SDK/generate_manifest.py"
NATIVE_CATALOG = "docs/native-artifacts.json"
NATIVE_INSTALLATION = ".hanlin-sdk/native-artifacts-installed.json"


def require(condition: bool, message: str) -> None:
    if not condition:
        raise ValueError(message)


def digest(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def git_blob(data: bytes) -> str:
    return hashlib.sha1(b"blob " + str(len(data)).encode("ascii") + b"\0" + data).hexdigest()


def git(root: Path, *arguments: str) -> bytes:
    return subprocess.run(
        ["git", "--no-replace-objects", "-C", str(root), *arguments],
        check=True, stdout=subprocess.PIPE, stderr=subprocess.PIPE,
    ).stdout


def safe_relative(value: str) -> PurePosixPath:
    require(isinstance(value, str) and value and "\\" not in value,
            "An application source path must be a nonempty POSIX path")
    path = PurePosixPath(value)
    require(not path.is_absolute() and all(p not in ("", ".", "..") for p in value.split("/")),
            "An application source path escapes its root")
    return path


def identity(path: Path) -> tuple:
    value = path.lstat()
    return (value.st_dev, value.st_ino, value.st_mode, value.st_nlink,
            value.st_uid, value.st_gid, value.st_size, value.st_mtime_ns, value.st_ctime_ns)


def regular_bytes(path: Path) -> bytes:
    before = identity(path)
    require(stat.S_ISREG(before[2]), "Expected a regular original source file: " + str(path))
    with path.open("rb") as stream:
        opened = os.fstat(stream.fileno())
        require((opened.st_dev, opened.st_ino) == before[:2], "Original source changed while opening")
        data = stream.read()
    require(identity(path) == before and len(data) == before[6], "Original source changed while reading")
    return data


def file_ref(path: Path) -> dict:
    data = regular_bytes(path)
    return {"path": str(path), "bytes": len(data), "sha256": digest(data)}


def verify_blob(data: bytes, row: dict, path: str) -> None:
    require(set(row) == {"gitBlob", "bytes", "sha256"},
            "Unsupported original source identity: " + path)
    require(len(data) == row["bytes"] and digest(data) == row["sha256"]
            and git_blob(data) == row["gitBlob"], "Original source identity mismatch: " + path)


def read_contract(path: Path) -> tuple[dict, bytes]:
    raw = regular_bytes(path)
    value = json.loads(raw)
    require(value.get("schema") == SCHEMA and value.get("ready") is True,
            "The original application profile is not activated")
    require(value.get("repository") == REPOSITORY
            and re.fullmatch(r"[0-9a-f]{40}", value.get("revision", "")) is not None,
            "The application profile requires its exact canonical source commit")
    require(value.get("packageName") == "HanlinSDK"
            and value.get("destination") == "Dependencies/Hanlin",
            "The application profile must use the single canonical root package")
    products = value.get("products")
    require(isinstance(products, list) and products == sorted(set(products))
            and "HanlinApplication" in products
            and all(isinstance(p, str) and re.fullmatch(r"[A-Za-z][A-Za-z0-9_]*", p) for p in products),
            "The application profile requires exact public product names")
    require(set(value.get("bootstrap", {})) == set(BOOTSTRAP),
            "Only the original installer and its unchanged native helper may bootstrap")
    require(isinstance(value.get("manifestInputs"), dict)
            and len(value["manifestInputs"]) == 22
            and "Scripts/SDK/application_products.json" in value["manifestInputs"]
            and sum(p.startswith("Packages/") and p.endswith("/Package.swift")
                    for p in value["manifestInputs"]) == 21,
            "The profile must retain all twenty-one original package manifests")
    for name, sha in value["manifestInputs"].items():
        safe_relative(name)
        require(isinstance(sha, str) and re.fullmatch(r"[0-9a-f]{64}", sha) is not None,
                "Invalid original manifest identity")
    required = value.get("requiredOriginalSource")
    require(isinstance(required, dict) and required,
            "The application profile requires its reviewed original SDK API source")
    for name, row in required.items():
        safe_relative(name)
        require(isinstance(row, dict) and set(row) == {"gitBlob", "bytes", "sha256"},
                "Invalid original SDK API source identity")
    require(re.fullmatch(r"[0-9a-f]{40}", value.get("tree", "")) is not None,
            "The canonical application source tree must be explicit")
    for field in ("generator", "nativeCatalog"):
        require(isinstance(value.get(field), dict)
                and set(value[field]) == {"gitBlob", "bytes", "sha256"},
                "An original profile input identity is missing: " + field)
    require(isinstance(value.get("profileQualification"), dict),
            "The original selected-profile qualification must be explicit")
    return value, raw


def verify_bootstrap(checkout: Path, contract: dict) -> None:
    for name in BOOTSTRAP:
        verify_blob(regular_bytes(checkout / name), contract["bootstrap"][name], name)


def verify_manifest_inputs(checkout: Path, contract: dict) -> None:
    for name, expected in contract["manifestInputs"].items():
        require(digest(regular_bytes(checkout / name)) == expected,
                "An original package or application dependency manifest changed: " + name)


def verify_repository(checkout: Path, contract: dict) -> None:
    require(checkout.is_dir() and not checkout.is_symlink()
            and (checkout / ".git").is_dir() and not (checkout / ".git").is_symlink(),
            "An application profile cannot overwrite an unmanaged historical package snapshot")
    require(not checkout.parent.is_symlink()
            and git(checkout, "rev-parse", "--show-toplevel").decode().strip() == str(checkout.resolve()),
            "The application destination is not its own independent canonical checkout")
    require(git(checkout, "rev-parse", "HEAD^{tree}").decode().strip() == contract["tree"],
            "The original application checkout has a different source tree")
    require(git(checkout, "rev-parse", "HEAD^{commit}").decode().strip() == contract["revision"],
            "The original application checkout has a different source commit")
    remote = git(checkout, "remote", "get-url", "origin").decode().strip()
    require(remote.removesuffix(".git").rstrip("/") == REPOSITORY.removesuffix(".git"),
            "The application checkout is not the canonical Hanlin repository")
    verify_bootstrap(checkout, contract)


def installed_inventory(checkout: Path) -> dict[str, dict]:
    return physical_inventory(checkout)[0]


def physical_inventory(checkout: Path) -> tuple[dict[str, dict], dict[str, tuple]]:
    """Retain the actual profile, source/resources and installed native members.

    Git internals, installer receipts and genuine SwiftPM caches are separate
    provenance. A tracked source may not hide behind one of those exclusions.
    Files are streamed and symlinks are recorded without following them.
    """
    tracked = {}
    for raw in git(checkout, "ls-files", "--stage", "-z").split(b"\0"):
        if not raw:
            continue
        head, name = raw.split(b"\t", 1)
        mode, blob, stage = head.decode("ascii").split(" ")
        name = name.decode("utf-8")
        relative = safe_relative(name)
        require(stage == "0", "The application checkout has unresolved source stages")
        require(relative.parts[0] not in (".git", ".hanlin-sdk")
                and not any(p in CACHE_NAMES for p in relative.parts),
                "Tracked source cannot be excluded as installation metadata")
        tracked[name] = {"mode": mode, "gitBlob": blob}

    rows = {}
    snapshots = {}
    def walk(directory: Path) -> None:
        before_directory = identity(directory)
        snapshots[directory.relative_to(checkout).as_posix()] = before_directory
        require(stat.S_ISDIR(before_directory[2]), "An inventory directory changed type")
        for path in sorted(directory.iterdir()):
            relative = path.relative_to(checkout).as_posix()
            if path.name in CACHE_NAMES or (directory == checkout and path.name in (".git", ".hanlin-sdk")):
                continue
            before = identity(path)
            snapshots[relative] = before
            mode = stat.S_IMODE(before[2])
            if stat.S_ISLNK(before[2]):
                target = os.readlink(path)
                require(not os.path.isabs(target) and (path.parent / target).resolve().is_relative_to(checkout.resolve()),
                        "An installed symlink escapes the canonical application root")
                raw = os.fsencode(target)
                row = {"kind": "symlink", "mode": mode, "bytes": len(raw),
                       "sha256": digest(raw), "target": target}
            elif stat.S_ISDIR(before[2]):
                row = {"kind": "directory", "mode": mode}
                rows[relative] = row
                walk(path)
                require(identity(path) == before, "An installed directory changed during inventory")
                continue
            else:
                require(stat.S_ISREG(before[2]), "Unsupported installed native or source file type")
                checksum = hashlib.sha256()
                size = 0
                with path.open("rb") as stream:
                    opened = os.fstat(stream.fileno())
                    require((opened.st_dev, opened.st_ino) == before[:2], "Installed file changed while opening")
                    while chunk := stream.read(1024 * 1024):
                        checksum.update(chunk)
                        size += len(chunk)
                require(size == before[6], "Installed file size changed during inventory")
                row = {"kind": "file", "mode": mode, "bytes": size, "sha256": checksum.hexdigest()}
            require(identity(path) == before, "Installed file changed during inventory")
            if relative in tracked:
                row["originalSource"] = tracked[relative]
            rows[relative] = row
        require(identity(directory) == before_directory, "Installation membership changed during inventory")
    walk(checkout)
    verify_inventory_snapshot(checkout, snapshots)
    return dict(sorted(rows.items())), snapshots


def verify_inventory_snapshot(checkout: Path, snapshots: dict[str, tuple]) -> None:
    """Fence the hashed inventory without rereading installed binary payloads."""
    for name, expected in snapshots.items():
        require(identity(checkout / name) == expected,
                "The physical installation changed during verification: " + name)


def invoke_original(installer: Path, root: Path, lock_path: Path,
                    cache: Path | None, *, check: bool) -> dict:
    argv = [sys.executable, str(installer), "--host-root", str(root),
            "--lock", str(lock_path), "--destination", "Dependencies/Hanlin"]
    if check:
        argv.append("--check")
    else:
        require(cache is not None and cache.is_absolute(), "The original installer requires an explicit owned cache")
        argv.extend(("--cache", str(cache)))
    environment = dict(os.environ)
    environment["PYTHONDONTWRITEBYTECODE"] = "1"
    result = subprocess.run(argv, check=True, stdout=subprocess.PIPE, env=environment)
    value = json.loads(result.stdout)
    require(value.get("state") == "installed" and value.get("packageName") == "HanlinSDK",
            "The unchanged original installer did not establish the application profile")
    return value



def canonical_json(value: object) -> bytes:
    return json.dumps(value, sort_keys=True, separators=(",", ":"), ensure_ascii=True).encode("utf-8")


def original_helpers(checkout: Path, contract: dict) -> tuple:
    """Load only the already authenticated original, unchanged helper bytes."""
    modules = []
    for name in BOOTSTRAP:
        body = regular_bytes(checkout / name)
        verify_blob(body, contract["bootstrap"][name], name)
        module = types.ModuleType("_pinkha_original_" + Path(name).stem)
        module.__file__ = str(checkout / name)
        exec(compile(body, module.__file__, "exec"), module.__dict__)
        modules.append(module)
    return tuple(modules)


def qualified_prepared_source_profile(contract: dict) -> dict:
    """Bind the original support payload independently of installed receipts."""
    value = contract.get("profileQualification", {}).get("nativePreparedSourceQualification", {})
    require(value.get("status") == "QUALIFIED_ORIGINAL_PUBLISHED_SUPPORT"
            and value.get("target") == "HanlinExpoWidgetRuntimeSupport"
            and value.get("sourceRevision") == contract["revision"]
            and value.get("sourceTree") == contract["tree"],
            "The original prepared-source archive qualification is missing or belongs to another source")
    require(re.fullmatch(r"[0-9a-f]{64}", value.get("archiveSHA256", "")) is not None
            and re.fullmatch(r"[0-9a-f]{64}", value.get("bindingSHA256", "")) is not None
            and type(value.get("archiveBytes")) is int and value["archiveBytes"] > 0,
            "The original prepared-source archive identity is incomplete")
    hashes = value.get("filesSHA256")
    require(isinstance(hashes, dict) and hashes
            and all(isinstance(name, str) and isinstance(sha, str)
                    and re.fullmatch(r"[0-9a-f]{64}", sha) for name, sha in hashes.items()),
            "The independent original prepared-source file hashes are incomplete")
    for name in hashes:
        safe_relative(name)
    return value


def qualified_description(contract: dict) -> tuple[dict, dict]:
    profile = contract.get("profileQualification", {})
    require(profile.get("status") == "QUALIFIED_ORIGINAL_GENERATOR",
            "The original profile description has not been qualified")
    require(profile.get("sourceRevision") == contract["revision"]
            and profile.get("sourceTree") == contract["tree"]
            and profile.get("selectedProducts") == contract["products"],
            "The qualified profile has a different immutable source/product scope")
    hashes = profile.get("generatedSHA256")
    require(isinstance(hashes, dict) and set(hashes) == set(GENERATED)
            and all(isinstance(v, str) and re.fullmatch(r"[0-9a-f]{64}", v) for v in hashes.values()),
            "Both original generated profile outputs must be independently qualified")
    description = profile.get("description")
    require(isinstance(description, dict)
            and digest(canonical_json(description)) == profile.get("descriptionSHA256")
            and re.fullmatch(r"[0-9a-f]{64}", profile.get("originalDescriptionSHA256", "")) is not None,
            "The genuine original package description is absent or changed")
    require(description.get("name") == "HanlinSDK"
            and sorted(p["name"] for p in description["products"]) == contract["products"]
            and len(description["targets"]) == profile.get("targetCount")
            and len({t["name"] for t in description["targets"]}) == len(description["targets"]),
            "The genuine description does not cover the exact selected profile")
    qualified_prepared_source_profile(contract)
    return profile, description


def profile_closure(checkout: Path, contract: dict, installer, native) -> dict:
    profile, description = qualified_description(contract)
    for name, row in ((GENERATOR, contract["generator"]), (NATIVE_CATALOG, contract["nativeCatalog"])):
        verify_blob(regular_bytes(checkout / name), row, name)
        require(git(checkout, "rev-parse", "HEAD:" + name).decode().strip() == row["gitBlob"],
                "An original profile/helper input is not committed: " + name)
    paths = installer.selected_source_paths(checkout, description)
    require(paths == profile.get("sourcePaths"),
            "The original selected source path closure differs from the qualified description")
    patterns = installer.source_patterns(paths)
    binaries = [target for target in description["targets"] if target["type"] == "binary"]
    require(binaries == profile.get("binaryTargets"),
            "The original binary target declarations differ from the qualified profile")
    catalog_bytes = regular_bytes(checkout / NATIVE_CATALOG)
    catalog = native.load_catalog(checkout / NATIVE_CATALOG)
    require(catalog == json.loads(catalog_bytes), "The original native catalog changed while reading")
    managed = sorted(target["name"] for target in binaries if target["name"] in catalog["requiredTargets"])
    require(managed == profile.get("managedNativeTargets"),
            "The managed native target closure differs from the original catalog")
    # Empty target arrays have a special default meaning in the original helper.
    records = native.selected_records(catalog, managed, support=True) if managed else []
    native_paths = {}
    for record in records:
        selected_paths = [record["installPath"]] if record["kind"] == "xcframework" else record["installPaths"]
        for name in selected_paths:
            safe_relative(name)
            require(name not in native_paths or native_paths[name] == record["checksum"],
                    "Original native install paths have conflicting owners")
            native_paths[name] = record["checksum"]
    prepared = {}
    widget = next((record for record in records
                   if record["target"] == "HanlinExpoWidgetRuntimeSupport"), None)
    if widget is not None:
        qualification = qualified_prepared_source_profile(contract)
        require(qualification["archiveSHA256"] == widget["checksum"]
                and qualification["archiveBytes"] == widget["bytes"]
                and set(qualification["filesSHA256"]) == native.PREPARED_WIDGET_FILES,
                "Independent prepared-source qualification differs from the original selected catalog/helper")
        prepared = qualification["filesSHA256"]
    return {"profile": profile, "description": description, "sourcePaths": paths,
            "sparsePatterns": patterns, "binaryTargets": [item["name"] for item in binaries],
            "managedNativeTargets": managed, "nativeRecords": records,
            "nativePaths": native_paths, "preparedSourceSHA256": prepared,
            "bootstrapPatterns": installer.BOOTSTRAP_PATTERNS}


def verify_generated_profile(checkout: Path, closure: dict) -> None:
    for name, expected in closure["profile"]["generatedSHA256"].items():
        require(digest(regular_bytes(checkout / name)) == expected,
                "Generated profile differs from the independently qualified original output: " + name)


def verify_installation_scope(checkout: Path, contract: dict, closure: dict) -> dict:
    receipt = json.loads(regular_bytes(checkout / INSTALLATION))
    expected = {"state": "installed", "repository": REPOSITORY, "revision": contract["revision"],
                "products": contract["products"], "packageName": "HanlinSDK",
                "hostRelativePath": contract["destination"], "checkoutMode": "sparse",
                "generatedSHA256": closure["profile"]["generatedSHA256"],
                "binaryTargets": closure["binaryTargets"],
                "sourcePaths": closure["sourcePaths"], "sparsePatterns": closure["sparsePatterns"]}
    for name, value in expected.items():
        require(receipt.get(name) == value, "Original installation scope differs: " + name)
    managed = receipt.get("managedNativeTargets")
    require(isinstance(managed, list) and all(isinstance(name, str) for name in managed)
            and sorted(managed) == closure["managedNativeTargets"],
            "Original installation scope differs: managedNativeTargets")
    if closure["nativePaths"]:
        native_receipt = json.loads(regular_bytes(checkout / NATIVE_INSTALLATION))
        for name, checksum in closure["nativePaths"].items():
            require(native_receipt.get("paths", {}).get(name) == checksum,
                    "An original native installation proof is missing: " + name)
    return receipt


def committed_entries(checkout: Path) -> dict[str, dict]:
    rows = {}
    for entry in git(checkout, "ls-tree", "-r", "-z", "--full-tree", "HEAD").split(b"\0"):
        if not entry:
            continue
        metadata, raw_name = entry.split(b"\t", 1)
        mode, kind, blob = metadata.decode("ascii").split()
        name = raw_name.decode("utf-8")
        safe_relative(name)
        require(mode in ("100644", "100755", "120000", "160000")
                and kind in ("blob", "commit"), "Unsupported committed source entry")
        rows[name] = {"mode": mode, "gitBlob": blob}
    index = {}
    for entry in git(checkout, "ls-files", "--stage", "-z").split(b"\0"):
        if not entry:
            continue
        metadata, raw_name = entry.split(b"\t", 1)
        mode, blob, stage = metadata.decode("ascii").split()
        name = raw_name.decode("utf-8")
        require(stage == "0" and name not in index, "Unresolved or duplicate source index entry")
        index[name] = {"mode": mode, "gitBlob": blob}
    require(index == rows, "The source index differs from immutable HEAD membership or modes")
    return rows


def selected_committed_paths(entries: dict, closure: dict) -> set[str]:
    """Inventory the original helper's paths and its anchored bootstrap rules."""
    selected = set()
    for name in entries:
        if any(name == root or name.startswith(root + "/") for root in closure["sourcePaths"]):
            selected.add(name)
            continue
        for pattern in closure["bootstrapPatterns"]:
            require(pattern.startswith("/") and not pattern.startswith("/!") and "**" not in pattern,
                    "Unsupported original bootstrap inventory rule")
            relative = pattern[1:]
            if relative.endswith("/"):
                match = name.startswith(relative)
            else:
                left, right = name.split("/"), relative.split("/")
                match = len(left) == len(right) and all(fnmatch.fnmatchcase(a, b) for a, b in zip(left, right))
            if match:
                selected.add(name)
                break
    return selected


def physical_source_record(path: Path) -> dict:
    before = identity(path)
    if stat.S_ISLNK(before[2]):
        data = os.fsencode(os.readlink(path))
        result = {"mode": "120000", "gitBlob": git_blob(data), "sha256": digest(data)}
    else:
        require(stat.S_ISREG(before[2]), "A committed source has a different physical type")
        blob = hashlib.sha1(b"blob " + str(before[6]).encode("ascii") + b"\0")
        checksum = hashlib.sha256()
        size = 0
        with path.open("rb") as stream:
            opened = os.fstat(stream.fileno())
            require((opened.st_dev, opened.st_ino) == before[:2], "Source changed while opening")
            while chunk := stream.read(1024 * 1024):
                blob.update(chunk)
                checksum.update(chunk)
                size += len(chunk)
        require(size == before[6], "Source size changed during immutable comparison")
        result = {"mode": "100755" if before[2] & 0o111 else "100644",
                  "gitBlob": blob.hexdigest(), "sha256": checksum.hexdigest()}
    require(identity(path) == before, "Source changed during immutable comparison")
    return result


def verify_source_inventory(checkout: Path, closure: dict, inventory: dict,
                            native_owned: dict, *, require_complete: bool = True,
                            allow_native: bool = True) -> dict:
    entries = committed_entries(checkout)
    expected = selected_committed_paths(entries, closure)
    files = {name: row for name, row in inventory.items() if row["kind"] in ("file", "symlink")}
    require(all(name not in entries or row["kind"] in ("file", "symlink")
                for name, row in inventory.items()),
            "A materialized original tracked file was replaced by a directory")
    if require_complete:
        require(expected.issubset(files), "A required original selected source is physically absent")
        for path in closure["sourcePaths"]:
            require(path in inventory, "An original selected source/header path is physically absent: " + path)
    generated = closure["profile"]["generatedSHA256"]
    permitted_native = closure["nativePaths"] if allow_native else {}
    observed = 0
    for name, row in files.items():
        if name not in entries:
            require(any(name == p or name.startswith(p + "/") for p in permitted_native),
                    "Unmanaged physical file in the canonical application checkout: " + name)
            continue
        actual = physical_source_record(checkout / name)
        require(actual["sha256"] == row["sha256"], "Source changed after physical inventory: " + name)
        require(actual["mode"] == entries[name]["mode"], "Original source mode differs: " + name)
        expected_blob = entries[name]["gitBlob"]
        allowed_hash = generated.get(name) or native_owned.get(name)
        require(actual["gitBlob"] == expected_blob
                or (allowed_hash is not None and actual["sha256"] == allowed_hash),
                "Original source bytes differ from immutable HEAD: " + name)
        observed += 1
    return {"head": git(checkout, "rev-parse", "HEAD").decode().strip(),
            "indexEqualsHead": True, "selectedTrackedFiles": len(expected),
            "observedTrackedFiles": observed, "requiredCoverageChecked": require_complete,
            "nativeManagedSourceSHA256": dict(sorted(native_owned.items()))}


def inspect_application(root: Path, contract: dict, contract_raw: bytes,
                        installer: Path, lock_path: Path) -> dict:
    checkout = root / "Dependencies/Hanlin"
    verify_repository(checkout, contract)
    original_installer, native = original_helpers(checkout, contract)
    closure = profile_closure(checkout, contract, original_installer, native)
    verify_generated_profile(checkout, closure)
    expected_receipt = verify_installation_scope(checkout, contract, closure)
    verify_manifest_inputs(checkout, contract)
    for name, row in contract["requiredOriginalSource"].items():
        verify_blob(regular_bytes(checkout / name), row, name)
        require(git(checkout, "rev-parse", "HEAD:" + name).decode().strip() == row["gitBlob"],
                "The reviewed original SDK API is not committed in the selected source")
    metadata = json.loads(regular_bytes(checkout / GENERATED[1]))
    require(metadata.get("applicationModule") == "AI_Hanlin"
            and metadata.get("selectedProducts") == contract["products"]
            and metadata.get("localPackageEdgesRemaining") == 0,
            "The genuine generated profile is not the single original application graph")
    require(metadata.get("inputs") == contract["manifestInputs"],
            "Genuine generation did not consume the exact twenty-one original manifests")
    require(isinstance(metadata.get("applicationSourceCount"), int)
            and metadata["applicationSourceCount"] > 0
            and (checkout / "AI_HLY/Downstream/SDK/HanlinApplicationContext.swift").is_file(),
            "The original application source/resources are absent")
    native_receipt = checkout / NATIVE_INSTALLATION
    native_owned = native.managed_source_outputs(checkout)
    require(native_owned == closure["preparedSourceSHA256"],
            "Native prepared source differs from the independent original published support qualification")
    # The original --check runs the original App Intents generator and native
    # source validator. Authenticate every materialized tracked input, selected
    # path and executable script before that delegation can execute any of them.
    inventory, snapshots = physical_inventory(checkout)
    source_integrity = verify_source_inventory(checkout, closure, inventory, native_owned)
    verify_inventory_snapshot(checkout, snapshots)
    proof_snapshots = {INSTALLATION: identity(checkout / INSTALLATION)}
    if native_receipt.exists():
        proof_snapshots[NATIVE_INSTALLATION] = identity(native_receipt)
    require(verify_installation_scope(checkout, contract, closure) == expected_receipt,
            "The original installation proof changed before verification")
    result = invoke_original(installer, root, lock_path, None, check=True)
    require(result == expected_receipt, "The original installation receipt changed during verification")
    verify_repository(checkout, contract)
    committed_entries(checkout)
    verify_inventory_snapshot(checkout, snapshots)
    verify_inventory_snapshot(checkout, proof_snapshots)
    verify_generated_profile(checkout, closure)
    require(native.managed_source_outputs(checkout) == native_owned,
            "The original native source ownership changed during verification")
    require(verify_installation_scope(checkout, contract, closure) == expected_receipt,
            "The original installation proof changed during verification")
    return {
        "schema": SCHEMA, "mode": "application-v1",
        "repository": contract["repository"], "revision": contract["revision"],
        "packageName": "HanlinSDK", "products": contract["products"],
        "contractSHA256": digest(contract_raw),
        "originalInstallation": file_ref(checkout / INSTALLATION),
        "originalNativeInstallation": file_ref(native_receipt) if result.get("managedNativeTargets") else None,
        "generated": {name: file_ref(checkout / name) for name in GENERATED},
        "applicationSourceCount": metadata["applicationSourceCount"],
        "inventory": inventory,
        "sourceIntegrity": source_integrity,
        "qualifiedProfileDescriptionSHA256": closure["profile"]["descriptionSHA256"],
        "excludedInstallationMetadata": [".git", ".hanlin-sdk", "**/.build", "**/.swiftpm"],
        "acceptance": "ORIGINAL_INSTALLATION_AND_PHYSICAL_SOURCE_INVENTORY_ONLY",
    }


def materialize_application(root: Path, source: Path | None, contract_path: Path,
                            cache: Path | None, *, check: bool) -> dict:
    root = root.resolve(strict=True)
    contract, raw = read_contract(contract_path)
    qualified_description(contract)
    checkout = root / "Dependencies/Hanlin"
    # The original installer must not make a previously unreviewed host-source
    # .gitignore edit merely to install its dependency.
    git(root, "check-ignore", "--quiet", "--", "Dependencies/Hanlin/")
    if checkout.exists():
        verify_repository(checkout, contract)
    require(check or source is not None, "Application preparation requires an immutable canonical source repository")
    if not check:
        source = source.resolve(strict=True)
        require(git(source, "rev-parse", contract["revision"] + "^{commit}").decode().strip()
                == contract["revision"], "The supplied source lacks the selected application commit")
        bootstrap = {name: git(source, "show", contract["revision"] + ":" + name) for name in BOOTSTRAP}
        for name, body in bootstrap.items():
            verify_blob(body, contract["bootstrap"][name], name)
    else:
        bootstrap = {name: regular_bytes(checkout / name) for name in BOOTSTRAP}
        for name, body in bootstrap.items():
            verify_blob(body, contract["bootstrap"][name], name)

    # No --source-cache: the original installer owns its independent canonical
    # checkout, without alternates borrowing this temporary bootstrap or source.
    with tempfile.TemporaryDirectory(prefix="pinkha-original-hanlin-installer-") as temporary:
        stage = Path(temporary)
        for name, body in bootstrap.items():
            path = stage / name
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_bytes(body)
        lock_path = stage / "HanlinSDK.lock.json"
        lock_path.write_text(json.dumps({"revision": contract["revision"], "products": contract["products"]},
                                        indent=2) + "\n", encoding="utf-8")
        installer = stage / BOOTSTRAP[0]
        marker = checkout / MARKER
        if marker.exists():
            previous = json.loads(regular_bytes(marker))
            observed = inspect_application(root, contract, raw, installer, lock_path)
            require(previous == observed, "The preserved application installation differs from its full inventory")
            return observed
        require(not check, "No actual original application installation marker exists")
        if checkout.exists():
            original_installer, native = original_helpers(checkout, contract)
            closure = profile_closure(checkout, contract, original_installer, native)
            if (checkout / NATIVE_INSTALLATION).exists():
                # Existing native ownership is admitted only by the complete
                # original proof; incomplete installations are preserved.
                inspect_application(root, contract, raw, installer, lock_path)
            else:
                verify_source_inventory(checkout, closure, installed_inventory(checkout), {},
                                        require_complete=False, allow_native=False)
        invoke_original(installer, root, lock_path, cache, check=False)
        observed = inspect_application(root, contract, raw, installer, lock_path)
        # Create only after both unchanged original validators and the complete
        # physical inventory succeed; interrupted installer receipts remain literal.
        with marker.open("x", encoding="utf-8") as stream:
            json.dump(observed, stream, indent=2, sort_keys=True)
            stream.write("\n")
        require(json.loads(regular_bytes(marker)) == observed, "Application inventory readback differs")
        return observed
