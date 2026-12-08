"""Private copy-on-write package inputs from one actually qualified Debug owner.

This is a cache input only. The original strict resolver, source checks, compiler,
binary ownership, signing, API, and platform acceptance still execute.
"""
from __future__ import annotations
import ctypes
import hashlib
import json
import os
from pathlib import Path
import shutil
import stat
import subprocess
import sys

HERE = Path(__file__).resolve().parent
POLICY = HERE / "application-split-release-package-cache.json"
POLICY_SHA256 = "94bde5fa027ef023fc70aef1e68edbc41c691e0828fe9a0bc0cb5fed40393f07"
SOURCE = "917570b6e00a86235f62261ea31e4f0277f0a42d"
DEBUG_OWNER = "local-ee2fdc2e-75c0-4631-8535-a05bed8266fc"
HANLIN = "284b54803ab9708526cb19afcd5b89f36b72b141"


def require(value, message):
    if not value:
        raise RuntimeError(message)


def sha(path):
    with Path(path).open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def exact_path(path, *, directory):
    path = Path(path)
    require(path.is_absolute() and path.resolve(strict=True) == path and not path.is_symlink(),
            "Package cache path is missing or aliased")
    require(path.is_dir() if directory else path.is_file(),
            "Package cache path has the wrong physical kind")
    return path


def read_policy():
    exact_path(POLICY, directory=False)
    require(sha(POLICY) == POLICY_SHA256, "Package cache policy differs from its exact source")
    policy = json.loads(POLICY.read_bytes())
    require(policy["schema"] == "otzaria.original-application-release-package-cache/1"
            and policy["source_sha"] == SOURCE
            and policy["debug_owner"] == DEBUG_OWNER
            and policy["hanlin_source"] == HANLIN
            and policy["cache_only"] is True
            and policy["new_native_acceptance"] is False,
            "Unreviewed original package cache cohort")
    return policy


def validate_metadata(policy, before, qualification, lock, state):
    require(before["head_sha"] == policy["source_sha"]
            and before["run_id"] == policy["debug_owner"]
            and before["execution_identity"]["run_id"] == policy["debug_owner"]
            and before["assistant_dependency_source"]["hanlin_source"] == policy["hanlin_source"]
            and before["assistant_dependency_source"]["application_sdk"]["mode"] == "application-v1",
            "Package cache belongs to a different source or Debug owner")
    require({key: qualification.get(key) for key in policy["qualification_fields"]}
                == policy["qualification_fields"]
            and qualification["phase"] == "COMPLETE",
            "Package cache lacks the exact actually qualified Debug source")
    pins = lock["pins"]
    require(len(pins) == 79
            and {row["identity"]: row for row in pins} == policy["pins"],
            "Package cache lock changed")
    expected = {row["identity"].lower(): row["state"]["revision"] for row in pins}
    actual = {}
    for dependency in state["object"]["dependencies"]:
        reference = dependency["packageRef"]
        name = reference["identity"].lower()
        kind = dependency["state"]["name"]
        if kind == "fileSystem":
            require(dependency in policy["local_dependencies"],
                    "Unreviewed local dependency in package cache")
            continue
        require(kind == "sourceControlCheckout" and name in expected and name not in actual,
                "Unpinned or repeated cached dependency")
        revision = dependency["state"].get("checkoutState", {}).get("revision")
        require(revision == expected[name], "Cached dependency revision differs: " + name)
        subpath = Path(dependency["subpath"])
        require(not subpath.is_absolute() and ".." not in subpath.parts and len(subpath.parts) == 1,
                "Cached checkout escapes its private namespace")
        actual[name] = revision
    require(actual == expected, "The complete original 79-pin cache is required")
    require(state == policy["workspace_state"]
            and len(state["object"]["artifacts"]) == 47
            and sum(row["source"] == {"type": "local"} for row in state["object"]["artifacts"]) == 17
            and state["object"]["prebuilts"] == [],
            "Original 47-artifact workspace metadata differs")
    return {"pin_count": len(actual), "artifact_count": 47, "remote_artifacts": 30,
            "original_local_artifacts": 17, "grants_product_acceptance": False}


def verify_helpers(root, policy):
    for relative, expected in policy["original_helpers"].items():
        path = exact_path(root / relative, directory=False)
        require(sha(path) == expected, "Original cache helper differs")
        committed = subprocess.check_output(["git", "--no-replace-objects", "-C", str(root),
                                              "show", SOURCE + ":" + relative])
        require(path.read_bytes() == committed, "Original cache helper is not its committed source")


def clone_file(source, target):
    source, target = Path(source), Path(target)
    require(sys.platform == "darwin", "Native APFS clone operation requires macOS")
    old = source.lstat()
    require(stat.S_ISREG(old.st_mode) and not source.is_symlink()
            and not target.exists() and not target.is_symlink(), "Unsafe private clone member")
    libc = ctypes.CDLL(None, use_errno=True)
    operation = libc.clonefile
    operation.argtypes = [ctypes.c_char_p, ctypes.c_char_p, ctypes.c_int]
    operation.restype = ctypes.c_int
    # NOFOLLOW | ACL | NOFOLLOW_ANY. clonefile fails instead of copying data.
    result = operation(os.fsencode(source), os.fsencode(target), 1 | 4 | 8)
    require(result == 0, "Native package clone failed, no copy fallback: errno "
            + str(ctypes.get_errno()))
    new = target.lstat()
    require(new.st_ino != old.st_ino and new.st_nlink == 1
            and new.st_size == old.st_size, "Private cache clone is aliased")
    return str(target)


def stage(root, seed, derived, evidence, work, before, qualification, qualification_sha256):
    policy = read_policy()
    root, seed, evidence, work = [exact_path(value, directory=True)
                                  for value in (root, seed, evidence, work)]
    derived = Path(derived)
    require(root == Path(policy["source_root"])
            and seed == root / policy["seed_relative_path"]
            and derived == work / "producer-derived"
            and derived.resolve() == derived and not derived.exists()
            and not derived.is_symlink() and work.is_relative_to(root / "build")
            and evidence.is_relative_to(root / "build")
            and not work.is_relative_to(seed) and not seed.is_relative_to(work),
            "Package cache requires the exact original owner and a fresh private destination")
    original_before = exact_path(root / policy["source_before"]["path"], directory=False)
    original_q = exact_path(Path(qualification), directory=False)
    require(original_q == root / policy["qualification"]["path"]
            and qualification_sha256 == policy["qualification"]["sha256"]
            and sha(original_q) == qualification_sha256
            and sha(original_before) == policy["source_before"]["sha256"]
            and json.loads(original_before.read_bytes()) == before,
            "Qualified cache receipt bytes or paths differ")
    lock_path = exact_path(root / policy["lock"]["path"], directory=False)
    metadata = exact_path(seed / "SourcePackages/workspace-state.json", directory=False)
    require(sha(lock_path) == policy["lock"]["sha256"]
            and sha(metadata) == policy["workspace_sha256"], "Original lock or workspace bytes differ")
    proof = validate_metadata(policy, before, json.loads(original_q.read_bytes()),
                              json.loads(lock_path.read_bytes()), json.loads(metadata.read_bytes()))
    verify_helpers(root, policy)
    from relocate_seed_artifacts import inventory
    from qualified_cache_seed import relocate_git
    from application_split_relocate_package_cache import relocate
    donor = seed / "SourcePackages"
    old_files = inventory(donor)
    require(old_files, "Original package cache is empty")
    (evidence / "qualified-package-cache.original.json").write_text(
        json.dumps(old_files, indent=2, sort_keys=True) + "\n")
    derived.mkdir()
    shutil.copytree(donor, derived / "SourcePackages", symlinks=True, copy_function=clone_file)
    require(inventory(derived / "SourcePackages") == old_files,
            "Private package clone does not equal all original files, modes and symlinks")
    git_proof = relocate_git(seed, derived, evidence)
    artifact_proof = relocate(root, seed, derived, evidence, work)
    require(inventory(donor) == old_files, "Original package cache changed during private preparation")
    require(sha(metadata) == policy["workspace_sha256"]
            and sha(lock_path) == policy["lock"]["sha256"]
            and sha(original_q) == qualification_sha256,
            "Original owner receipt, lock or cache metadata changed")
    proof.update(status="QUALIFIED_PRIVATE_PACKAGE_INPUTS_ONLY",
                 source_root=str(root), seed=str(seed), private_derived=str(derived),
                 source_packages_entries=len(old_files), cloned_files=sum(row["kind"] == "file" for row in old_files),
                 original_inventory_sha256=sha(evidence / "qualified-package-cache.original.json"),
                 source_donor_unchanged=True, copied_compiler_outputs=0,
                 cloned_only_source_packages=True, clone_fallback_allowed=False,
                 git_relocation=git_proof, artifact_relocation=artifact_proof)
    (evidence / "qualified-package-cache.json").write_text(
        json.dumps(proof, indent=2, sort_keys=True) + "\n")
    return proof
