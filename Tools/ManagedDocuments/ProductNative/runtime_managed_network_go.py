#!/usr/bin/env python3
"""Keep gomobile's generated bridge inside the exact original four-module MVS."""
from __future__ import annotations
import json
import os
from pathlib import Path
import subprocess
import sys
import uuid

sys.dont_write_bytecode = True
import materialize_managed_network as source_packet
import module_graph

NATIVE_LIBRARIES = {
    "heart/deps/libs/ios-arm64/libtantivy_go.a": "598f4d40afa384f5364a234bffd07133a31f80c2bb4228491382fd95ff6e3e0e",
    "heart/deps/libs/ios-arm64-sim/libtantivy_go.a": "aafce3613a1ec63a0cca3fa2acf08cf56cb5ebefe6dc03a88f5702cdc4981652",
}

def check_source(source, manifest, packet=source_packet):
    extras = {name: {"sha256": sha, "bytes": (source / name).stat().st_size}
              for name, sha in NATIVE_LIBRARIES.items()}
    return packet.verify_source(source, manifest, extras)

def pinned_gomobile_init_args(argv, *, cwd, source, mobile_version, manifest_version,
                              environment, tools, workspace, require):
    """Admit only upstream init's observed helper install inside the frozen workspace."""
    if argv != ["install", "golang.org/x/mobile/cmd/gobind@latest"]:
        return None
    require(cwd == source and cwd.resolve() == cwd,
            "pinned_init_requires_original_source_cwd")
    require(mobile_version == manifest_version and bool(mobile_version),
            "pinned_init_mobile_version_changed")
    require(environment.get("GOWORK") == str(workspace / "go.work") and
            environment.get("GOBIN") == str(tools), "pinned_init_workspace_or_destination_changed")
    require(environment.get("GOPROXY") == "off" and
            environment.get("GOTOOLCHAIN") == "local" and
            environment.get("GOFLAGS") in ("-mod=readonly -p=1", "-mod=readonly -p=2") and
            environment.get("GOSUMDB", "sum.golang.org") not in ("", "off") and
            environment.get("GONOSUMDB", "") == "" and environment.get("GOPRIVATE", "") == "",
            "pinned_init_offline_readonly_checksum_policy_required")
    # An unversioned package install uses this verified original workspace MVS.
    # No @latest/version query, dependency change, skipped command or fake success.
    return ["install", "golang.org/x/mobile/cmd/gobind"]

def main(*, packet=source_packet):
    # One original generated-module/MVS path, with an explicit source packet.
    source_packet = packet
    require = source_packet.require
    real = Path(os.environ["PINKHA_MANAGED_REAL_GO"])
    source = Path(os.environ["PINKHA_MANAGED_SOURCE"])
    root = Path(os.environ["PINKHA_MANAGED_BUILD"])
    phase = Path(os.environ["PINKHA_MANAGED_PHASE"])
    require(real == Path("/Users/m1/toolchains/anytapy-go1.27.4/go/bin/go")
            and source.resolve() == source and source == root / "source"
            and phase.parent == root / "slices" and phase.name in ("simulator", "device")
            and phase.resolve() == phase, "exact_owned_runtime_paths_required")
    require(source_packet.digest(source / "source-manifest.json") == source_packet.MANIFEST_SHA,
            "native_source_manifest_changed")
    env, argv, cwd = dict(os.environ), sys.argv[1:], Path.cwd()
    if argv == ["install", "golang.org/x/mobile/cmd/gobind@latest"]:
        tools = Path(__file__).resolve().parent
        graph_path = tools / "qualified-mvs.json"
        qualified_sum = tools / "qualified-workspace.sum"
        require(module_graph.digest(graph_path) == module_graph.GRAPH_SHA and
                module_graph.digest(qualified_sum) == module_graph.WORKSPACE_SUM_SHA,
                "pinned_init_qualified_graph_or_checksums_changed")
        manifest = source_packet.load_manifest()
        pins = {m["Path"]: m for m in json.loads(graph_path.read_bytes())["modules"]}
        workspace = root / "workspace"
        expected_work = "go 1.27.4\n\nuse (\n" + "".join(
            "\t" + str(source / prefix) + "\n" for prefix in module_graph.NATIVE_PREFIXES.values()) + ")\n"
        require(workspace.resolve() == workspace and
                (workspace / "go.work").read_text() == expected_work and
                module_graph.digest(workspace / "go.work.sum") == module_graph.WORKSPACE_SUM_SHA,
                "pinned_init_original_workspace_changed")
        admitted = pinned_gomobile_init_args(argv, cwd=cwd, source=source,
            mobile_version=pins["golang.org/x/mobile"]["Version"],
            manifest_version=manifest["gomobileVersion"], environment=env,
            tools=tools, workspace=workspace, require=require)
        before = check_source(source, manifest, packet=source_packet)
        audit = phase / "evidence/pinned-gomobile-init-install.json"
        require(not audit.exists(), "pinned_init_install_replay")
        source_packet.write_json(audit, {
            "state": "DISPATCHED_REAL_PINNED_INSTALL_NOT_A_SUCCESS_RECEIPT",
            "sourceManifestSHA256": source_packet.MANIFEST_SHA,
            "originalArgv": argv, "actualArgv": admitted,
            "mobileVersion": manifest["gomobileVersion"],
            "qualifiedGraphSHA256": module_graph.GRAPH_SHA,
            "qualifiedWorkspaceSumSHA256": module_graph.WORKSPACE_SUM_SHA,
            "sourceBefore": before, "cwd": str(cwd), "tools": str(tools),
            "nativeSourceModified": False, "networkResolutionEnabled": False,
            "successRequiresOriginalGomobileCommandReceipt": True})
        os.execve(real, [str(real), *admitted], env)
    mod = cwd / "go.mod"
    if not mod.is_file() or not mod.read_text().startswith("module gobind\n"):
        os.execve(real, [str(real), *argv], env)
    require(cwd.resolve() == cwd and cwd.is_relative_to(phase / "tmp")
            and cwd.name == "src-arm64" and cwd.parent.name in ("ios", "iossimulator")
            and (cwd / "gobind").is_dir(), "foreign_generated_binding_module")
    tools = Path(__file__).resolve().parent
    graph_path, qualified_sum = tools / "qualified-mvs.json", tools / "qualified-workspace.sum"
    manifest = source_packet.load_manifest()
    before = check_source(source, manifest, packet=source_packet)
    pins = {m["Path"]: m for m in json.loads(graph_path.read_bytes())["modules"]}
    require(module_graph.digest(graph_path) == module_graph.GRAPH_SHA, "qualified_graph_changed")
    native = {name: source / prefix for name, prefix in module_graph.NATIVE_PREFIXES.items()}
    mobile_version = pins["golang.org/x/mobile"]["Version"]
    require(mobile_version == manifest["gomobileVersion"], "mobile_tool_source_version_changed")
    effective_mod = "module gobind\n\ngo 1.27.4\n\nrequire golang.org/x/mobile " + mobile_version + "\n"
    effective_work = ("go 1.27.4\n\nuse (\n" + "".join("\t" + str(p) + "\n" for p in native.values())
                      + "\t" + str(cwd) + "\n)\n")
    work = cwd / ".pinkha-managed.work"
    audit = phase / "evidence/generated-modules" / uuid.uuid4().hex
    audit.mkdir(mode=0o700, parents=True)
    (audit / "gomobile-go.mod").write_bytes(mod.read_bytes())
    receipt = {"status": "FAIL", "cwd": str(cwd), "argv": argv,
               "sourceBefore": before, "sourceManifestSHA256": source_packet.MANIFEST_SHA,
               "nativeModulesModified": None, "independentGoRuntimeCount": 1}
    try:
        if argv[:2] == ["mod", "tidy"]:
            require(not work.exists(), "generated_tidy_replay")
            tidy_env = {**env, "GOWORK": "off"}
            declarations = json.loads(subprocess.check_output(
                [str(real), "mod", "edit", "-json"], env=tidy_env, text=True))
            replacements = {r["Old"]["Path"]: r["New"] for r in declarations.get("Replace", [])}
            for name, path in native.items():
                require(replacements.get(name) == {"Path": str(path)}, "generated_source_replacement_changed:" + name)
            subprocess.run([str(real), "mod", "edit", "-go=1.27.4",
                            *["-require=" + name + "@v0.0.0" for name in native]], env=tidy_env, check=True)
            result = subprocess.run([str(real), *argv], env=tidy_env)
            receipt["actualTidyExitCode"] = result.returncode
            (audit / "actual-tidy-go.mod").write_bytes(mod.read_bytes())
            if (cwd / "go.sum").exists():
                (audit / "actual-tidy-go.sum").write_bytes((cwd / "go.sum").read_bytes())
            require(result.returncode == 0, "actual_generated_tidy_failed")
            # Only gomobile's owned generated files are derived. The unchanged
            # native modules remain main modules, preserving their real MVS.
            mod.write_text(effective_mod)
            with work.open("x") as stream:
                stream.write(effective_work)
            require(module_graph.digest(qualified_sum) == module_graph.WORKSPACE_SUM_SHA,
                    "qualified_original_checksums_changed")
            (cwd / ".pinkha-managed.work.sum").write_bytes(qualified_sum.read_bytes())
        require(mod.read_text() == effective_mod and work.read_text() == effective_work
                and not work.is_symlink(), "generated_effective_workspace_changed")
        env["GOWORK"] = str(work)
        actual = subprocess.check_output([str(real), "list", "-m", "-json", "all"], env=env, text=True)
        (audit / "actual-module-graph.jsonstream").write_text(actual)
        receipt["graph"] = module_graph.qualify(graph_path, actual, source, qualified_sum, generated=cwd)
        receipt["sourceAfterDerivation"] = check_source(source, manifest, packet=source_packet)
        receipt.update(status="EXACT_MVS_WITH_OWNED_GENERATED_BRIDGE",
                       effectiveGoModSHA256=source_packet.digest(mod),
                       effectiveWorkspaceSHA256=source_packet.digest(work),
                       observedGraphSHA256=source_packet.digest(audit / "actual-module-graph.jsonstream"))
    except BaseException as error:
        receipt["failure"] = {"type": type(error).__name__, "message": str(error)}
        raise
    finally:
        final_source_error = None
        try:
            receipt["sourceAfterAttempt"] = check_source(source, manifest, packet=source_packet)
            receipt["nativeModulesModified"] = False
        except BaseException as error:
            receipt["nativeModulesModified"] = None
            receipt["status"] = "FAIL"
            receipt["sourceVerificationFailure"] = {"type": type(error).__name__, "message": str(error)}
            if "failure" not in receipt:
                receipt["failure"] = receipt["sourceVerificationFailure"]
                final_source_error = error
        source_packet.write_json(audit / "receipt.json", receipt)
        if final_source_error is not None:
            raise final_source_error
    if argv[:2] != ["mod", "tidy"]:
        os.execve(real, [str(real), *argv], env)

if __name__ == "__main__":
    main()
