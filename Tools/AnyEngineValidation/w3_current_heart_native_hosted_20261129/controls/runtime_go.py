#!/usr/bin/env python3
"""Compile gomobile's owned bridge inside the unchanged native workspace."""
from __future__ import annotations
import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys
import uuid
import stat

def require(ok, reason):
    if not ok:
        raise RuntimeError(reason)

def stream_json(raw):
    decoder, values, offset = json.JSONDecoder(), [], 0
    while offset < len(raw):
        while offset < len(raw) and raw[offset].isspace():
            offset += 1
        if offset == len(raw):
            break
        value, offset = decoder.raw_decode(raw, offset)
        values.append(value)
    return values

def digest(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()

def read_policy(build):
    path = Path(os.environ["PINKHA_DUAL_GENERATED_POLICY"])
    require(path == build / "generated-runtime-policy.json" and path.resolve() == path
            and stat.S_ISREG(path.lstat().st_mode) and path.stat().st_uid == os.getuid()
            and path.stat().st_size <= 1024**2
            and digest(path) == os.environ["PINKHA_DUAL_GENERATED_POLICY_SHA256"],
            "same_run_generated_module_policy")
    policy = json.loads(path.read_text())
    require(policy["schema"] == "pinkha-current-generated-native-bridge-v1"
            and policy["buildRoot"] == str(build)
            and policy["sourceManifestSHA256"] == os.environ["PINKHA_DUAL_MANIFEST"],
            "exact_generated_bridge_policy_role")
    return policy


def read_authentication(policy):
    path = Path(policy["authentication"]["path"])
    require(path.resolve() == path and path.is_file() and not path.is_symlink()
            and path.stat().st_uid == os.getuid() and path.stat().st_nlink == 1
            and path.stat().st_size <= 8*1024**2
            and digest(path) == policy["authentication"]["sha256"],
            "current_actual_authentication_changed")
    raw = path.read_bytes()
    require(hashlib.sha256(raw).hexdigest() == policy["authentication"]["sha256"],
            "current_actual_authentication_body_changed")
    proof = json.loads(raw)
    require(proof["status"] == "PASS_ACTUAL_CURRENT_MVS_AND_AUTHENTICATED_DOWNLOADS"
            and proof["sourceManifestSHA256"] == policy["sourceManifestSHA256"]
            and proof["historicalModuleCountOrOmissionsUsed"] is False,
            "genuine_current_authentication_required")
    proof["_downloadsByIdentity"] = {(row["path"],row["version"]):row for row in proof["downloads"]}
    require(len(proof["_downloadsByIdentity"]) == len(proof["downloads"]),
            "unique_actual_authenticated_downloads")
    return proof


def qualify_omitted_checksum(build, name, expected, actual, policy, proof):
    canonical = proof["canonical"][name]
    row = proof["_downloadsByIdentity"][(canonical["effectivePath"],canonical["effectiveVersion"])]
    require(expected["Path"] == actual["Path"] == row["path"]
            and expected["Version"] == actual["Version"] == row["version"]
            and actual.get("GoModSum") is None
            and expected.get("GoMod") == actual.get("GoMod") == row["files"]["GoMod"]["path"]
            and expected.get("GoModSum") in (None,row["goModSum"])
            and digest(actual["GoMod"]) == row["files"]["GoMod"]["sha256"],
            "current_authenticated_lazy_metadata_field_only")
    return {"path":name,"version":row["version"],"goModSum":row["goModSum"],
            "goModSHA256":row["files"]["GoMod"]["sha256"],
            "proofReceiptSHA256":policy["authentication"]["sha256"]}


def canonical_graph_module(name, actual, policy, proof):
    row = proof["canonical"][name]
    effective = actual.get("Replace",actual)
    if row.get("Main"):
        require(actual.get("Main") is True and actual.get("Dir") == row["Dir"]
                and actual.get("GoMod") == row["GoMod"] and not actual.get("Replace"),
                "generated_main_source_identity")
        return
    require(actual["Path"] == row["Path"] and actual.get("Version") == row["Version"]
            and ({"Path":actual["Replace"]["Path"],"Version":actual["Replace"]["Version"]}
                 if "Replace" in actual else None) == row.get("Replace")
            and effective["Path"] == row["effectivePath"]
            and effective["Version"] == row["effectiveVersion"]
            and effective.get("Dir") == row["Dir"] and effective.get("GoMod") == row["GoMod"],
            "actual_generated_current_mvs_identity")
    authenticated = proof["_downloadsByIdentity"][(row["effectivePath"],row["effectiveVersion"])]
    for key in ("Sum","GoModSum"):
        require(effective.get(key) in (None,row[key]),"actual_generated_checksum_conflict")
    for ref in (authenticated["files"]["GoMod"],authenticated["zipHashFile"]):
        path = Path(ref["path"])
        require(path.resolve() == path and path.is_file()
                and path.stat().st_size == ref["bytes"] and digest(path) == ref["sha256"],
                "current_generated_authenticated_cache_evidence")
    require(Path(authenticated["zipHashFile"]["path"]).read_text().strip() == row["Sum"],
            "current_generated_go_zip_checksum")


def main():
    real = Path(os.environ["PINKHA_DUAL_REAL_GO"])
    source = Path(os.environ["PINKHA_DUAL_SOURCE"])
    build = Path(os.environ["PINKHA_DUAL_BUILD"])
    policy = read_policy(build)
    require(real == Path(policy["goExecutable"]["path"]) and real.resolve() == real
            and digest(real) == policy["goExecutable"]["sha256"]
            and source == Path(policy["sourceRoot"]) and source.resolve() == source
            and build == Path(policy["buildRoot"]) and build.resolve() == build,
            "current_pinned_real_go_and_source_required")
    require(digest(source / "source-manifest.json") == os.environ["PINKHA_DUAL_MANIFEST"],
            "runtime_source_manifest_changed")
    cwd, env, argv = Path.cwd(), dict(os.environ), sys.argv[1:]
    mod = cwd / "go.mod"
    if not mod.exists() or not mod.read_text().startswith("module gobind\n"):
        os.execve(real, [str(real), *argv], env)
    require(cwd.resolve() == cwd and cwd.is_relative_to(build / "tmp")
            and cwd.name == "src-arm64" and cwd.parent.name in ("ios", "iossimulator")
            and (cwd / "gobind").is_dir(), "foreign_generated_binding_module")
    pins = {m["Path"]: m for m in stream_json(Path(os.environ["PINKHA_DUAL_GRAPH"]).read_text())}
    native = {
        "github.com/anyproto/anytype-heart": source / "heart",
        "github.com/anyproto/any": source / "any",
        "github.com/anyproto/any-sync-sdk": source / "any/.runtime-artifacts/sdk-source",
        "github.com/anyproto/any-sync": source / "sync",
    }
    require({m["Path"]: m["Dir"] for m in pins.values() if m.get("Main")}
            == {k: str(v) for k, v in native.items()}, "source_workspace_members_changed")
    effective_mod = ("module gobind\n\ngo 1.27.4\n\nrequire golang.org/x/mobile "
                     + pins["golang.org/x/mobile"]["Version"] + "\n")
    effective_work = ("go 1.27.4\n\nuse (\n"
                      + "".join("\t" + str(p) + "\n" for p in native.values())
                      + "\t" + str(cwd) + "\n)\n")
    work = cwd / ".pinkha-runtime.work"
    audit_root = Path(env.get("PINKHA_DUAL_GENERATED_AUDIT", str(build / "evidence/generated-modules")))
    require(audit_root.resolve() == audit_root and audit_root.is_relative_to(build)
            and audit_root.name == "generated-modules", "owned_generated_audit_required")
    audit = audit_root / uuid.uuid4().hex
    audit.mkdir(mode=0o700, parents=True)
    (audit / "gomobile-go.mod").write_bytes(mod.read_bytes())
    receipt = {"status": "FAIL", "cwd": str(cwd), "argv": argv,
               "sourceModulesModified": False, "independentGoRuntimeCount": 1,
               "nativeSourcePaths": {k: str(v) for k, v in native.items()}}
    try:
        if argv[:2] == ["mod", "tidy"]:
            require(not work.exists(), "generated_module_tidy_replay")
            tidy_env = {**env, "GOWORK": "off"}
            declarations = json.loads(subprocess.check_output(
                [str(real), "mod", "edit", "-json"], env=tidy_env, text=True))
            replacements = {x["Old"]["Path"]: x["New"] for x in declarations.get("Replace", [])}
            for name, path in native.items():
                require(replacements.get(name) == {"Path": str(path)},
                        "generated_native_replacement_changed:" + name)
            subprocess.run([str(real), "mod", "edit", "-go=1.27.4",
                            *["-require=" + name + "@v0.0.0" for name in native]],
                           env=tidy_env, check=True)
            # Keep the actual tidy output. Its standalone pruning is not the
            # compile authority: the four original modules remain main modules.
            result = subprocess.run([str(real), *argv], env=tidy_env)
            receipt["actualTidyExitCode"] = result.returncode
            (audit / "actual-tidy-go.mod").write_bytes(mod.read_bytes())
            if (cwd / "go.sum").exists():
                (audit / "actual-tidy-go.sum").write_bytes((cwd / "go.sum").read_bytes())
            require(result.returncode == 0, "actual_generated_module_tidy_failed")
            mod.write_text(effective_mod)
            with work.open("x") as output:
                output.write(effective_work)
            # A private derived workspace absorbs checksum hydration. Original
            # source go.mod/go.sum/go.work files are never edited by this shim.
            checksum = Path(policy["privateWorkspaceSum"]["path"])
            require(checksum.resolve() == checksum
                    and digest(checksum) == policy["privateWorkspaceSum"]["sha256"],
                    "current_authenticated_workspace_sum")
            (cwd / ".pinkha-runtime.work.sum").write_bytes(checksum.read_bytes())
        require(mod.read_text() == effective_mod and work.read_text() == effective_work
                and not work.is_symlink(), "effective_generated_workspace_changed")
        env["GOWORK"] = str(work)
        observed_raw = subprocess.check_output([str(real), "list", "-m", "-json", "all"],
                                               env=env, text=True)
        (audit / "observed-module-graph.jsonstream").write_text(observed_raw)
        observed = {m["Path"]: m for m in stream_json(observed_raw)}
        require(set(observed) == set(pins) | {"gobind"}, "actual_generated_graph_inventory_changed")
        require(digest(Path(env["PINKHA_DUAL_GRAPH"])) == policy["moduleGraph"]["sha256"],
                "same_run_module_graph_changed")
        require(observed["gobind"].get("Main") is True and observed["gobind"].get("Dir") == str(cwd),
                "generated_bridge_not_owned_workspace_main")
        authentication = read_authentication(policy)
        for name, expected_module in pins.items():
            actual_module = observed[name]
            canonical_graph_module(name, actual_module, policy, authentication)
            if name in native:
                require(actual_module.get("Main") is True and actual_module.get("Dir") == str(native[name]),
                        "actual_native_source_changed:" + name)
            expected = expected_module.get("Replace", expected_module)
            actual = actual_module.get("Replace", actual_module)
            delta = {key: {"expected": expected.get(key), "actual": actual.get(key)}
                     for key in ("Path", "Version", "Sum", "GoModSum", "Dir")
                     if (key in ("Path", "Version") or expected.get(key) is not None)
                     and actual.get(key) != expected.get(key)}
            if "GoModSum" in delta and actual.get("GoModSum") is None:
                receipt.setdefault("authenticatedMetadataOmissions", []).append(
                    qualify_omitted_checksum(build, name, expected, actual, policy, authentication))
                del delta["GoModSum"]
            require(not delta, "actual_generated_dependency_changed:" + name + ":" + json.dumps(delta))
        require(digest(Path(policy["authentication"]["path"])) == policy["authentication"]["sha256"],
                "whole_authentication_unchanged_after_generated_graph")
        receipt.update(status="ORIGINAL_NATIVE_GRAPH_VERIFIED_WITH_OWNED_GENERATED_BRIDGE",
                       checkedModuleCount=len(pins),
                       effectiveGoModSHA256=digest(mod), effectiveWorkspaceSHA256=digest(work),
                       observedGraphSHA256=digest(audit / "observed-module-graph.jsonstream"),
                       completeOriginalGraphPreserved=True)
    except BaseException as error:
        receipt["error"] = str(error)
        raise
    finally:
        (audit / "receipt.json").write_text(json.dumps(receipt, sort_keys=True, indent=2) + "\n")
    if argv[:2] != ["mod", "tidy"]:
        os.execve(real, [str(real), *argv], env)

if __name__ == "__main__":
    main()
