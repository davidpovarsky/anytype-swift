"""Compile only the current two-source Native UI runner from original Application products.

The genuine Application receipt, complete products and resolved source remain
separate inputs. Original Native23 projection, argv, ownership and compiler
witness functions are reused; no historical App/build16 receipt is synthesized.
"""
from __future__ import annotations

import ast
import hashlib
import importlib.util
import json
import os
from pathlib import Path, PurePosixPath
import plistlib
import re
import shlex
import shutil
import subprocess
import sys
import time
import signal
import stat
import tarfile
import native_ui_context as N
from types import SimpleNamespace

sys.dont_write_bytecode = True
PREFIX = "Tools/PinkhaHostedNativeUI/"
CONTRACT_NAME = "native_ui_build_contract.json"
CONTRACT_SHA256 = "008d64d8b9ca9fd364294cf8ecd41f9dfda22ebfaeec3e70173d9d1b0973c10b"
TARGET = "PinkhaAnyNativeUITests"
PHASE = "native23-ui"
LOCK = "Anytype.xcodeproj/project.xcworkspace/xcshareddata/swiftpm/Package.resolved"
SDK_MARKER = "Dependencies/Hanlin/.pinkha-source.json"
NATIVE_BINARY = "Dependencies/Middleware/Lib.xcframework/ios-arm64-simulator/Lib.framework/Lib"


def require(value, reason):
    if not value:
        raise ValueError(reason)


def sha(path):
    with Path(path).open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def regular(path):
    path = Path(path)
    require(path.is_absolute() and path.resolve(strict=True) == path and path.is_file()
            and not path.is_symlink(), "Physical original regular input required: " + str(path))
    return {"bytes": path.stat().st_size, "sha256": sha(path)}


def ref(path):
    row = regular(path)
    return {"path": str(path), **row}


def write(path, value):
    with Path(path).open("x") as stream:
        json.dump(value, stream, indent=2, sort_keys=True, allow_nan=False)
        stream.write("\n")
        stream.flush()
        os.fsync(stream.fileno())


def error(value):
    return {"type": type(value).__name__, "message": str(value)}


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


def source_rows(source, value):
    expected = dict(value["sourcePathPins"])
    for key in ("originalCompilerProfile", "originalProjection", "originalDescriptorHelper", "originalUIBuilder"):
        expected[value[key]["path"]] = value[key]["sha256"]
    rows = {}
    for relative, digest in sorted(expected.items()):
        row = regular(source / relative)
        require(row["sha256"] == digest, "Original Native23 source differs: " + relative)
        rows[relative] = row
    for relative, expected_row in value["swiftSources"].items():
        require(rows[relative] == expected_row, "Complete original Swift source differs")
    return rows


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


def original_module(path, digest, name):
    require(regular(path)["sha256"] == digest and name not in sys.modules,
            "Original module differs or an imported name is occupied")
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    sys.modules[name] = module
    spec.loader.exec_module(module)
    return module


def original_functions(path, digest, names, namespace):
    require(regular(path)["sha256"] == digest, "Original declaration source changed")
    source = path.read_text()
    nodes = [node for node in ast.parse(source).body if isinstance(node, ast.FunctionDef) and node.name in names]
    require(len(nodes) == len(names) and {node.name for node in nodes} == set(names), "Exact original functions missing")
    proof = []
    for node in nodes:
        raw = ast.get_source_segment(source, node).encode()
        proof.append({"name": node.name, "lineStart": node.lineno, "lineEnd": node.end_lineno,
                      "bytes": len(raw), "sha256": hashlib.sha256(raw).hexdigest()})
    # No original top-level build, closed profile gate or fixture loader executes.
    exec(compile(ast.Module(body=nodes, type_ignores=[]), str(path), "exec"), namespace)
    return {"source": ref(path), "declarations": proof}


def projected_source(source, output, value, lifecycle):
    item = value["originalProjection"]
    module = original_module(source / item["path"], item["sha256"], "native23_exact_project_projection")
    require(module.PROJECT_NAME == value["projectName"] and module.SCHEME_NAME == value["scheme"]
            and module.TARGET == TARGET, "Original UI-only target identity differs")
    project, inverse = module.project_bytes((source / "NativeApp/AnyNative.xcodeproj/project.pbxproj").read_bytes())
    scheme = module.scheme_bytes((source / "NativeApp/AnyNative.xcodeproj/xcshareddata/xcschemes/PinkhaAnyNativeApp.xcscheme").read_bytes())
    files = {module.PROJECT_NAME + "/project.pbxproj": project,
             module.PROJECT_NAME + "/xcshareddata/xcschemes/" + module.SCHEME_NAME + ".xcscheme": scheme}
    for relative in value["swiftSources"]:
        files["UITests/" + Path(relative).name] = (source / relative).read_bytes()
    directory = output / "source"
    directory.mkdir(mode=0o700)
    for relative, raw in files.items():
        path = directory / relative
        path.parent.mkdir(parents=True, exist_ok=True)
        with path.open("xb") as stream:
            stream.write(raw)
            stream.flush()
            os.fsync(stream.fileno())
        require(path.read_bytes() == raw, "Original Native23 generated copy differs")
    state = lifecycle.inventory(directory)
    write(output / "evidence/generated-inputs-before.json", state)
    write(output / "evidence/projection.json", {"originalGenerator": ref(source / item["path"]),
          "exactOriginalProjectProjection": inverse, "originalSchemeSHA256": module.SCHEME_SHA,
          "generatedSchemeSHA256": hashlib.sha256(scheme).hexdigest(), "sourceFiles": value["swiftSources"],
          "applicationBuildTargets": 0, "targetDependencies": 0, "packageReferences": 0,
          "testsExecuted": 0, "runtimeAdmission": False})
    return module, directory / module.PROJECT_NAME, state


def original_argv(source, output, project, projection, value):
    item = value["originalUIBuilder"]
    path = source / item["path"]
    require(regular(path)["sha256"] == item["sha256"], "Original Native23 build declaration changed")
    text = path.read_text()
    main = [node for node in ast.parse(text).body if isinstance(node, ast.FunctionDef) and node.name == "main"]
    require(len(main) == 1, "Original builder main declaration missing")
    nodes = [node for node in ast.walk(main[0]) if isinstance(node, ast.Assign)
             and len(node.targets) == 1 and isinstance(node.targets[0], ast.Name)
             and node.targets[0].id == "argv" and isinstance(node.value, ast.List)
             and len(node.value.elts) > 2 and all(isinstance(e, ast.Constant) for e in node.value.elts[:2])
             and [e.value for e in node.value.elts[:2]] == ["xcodebuild", "build-for-testing"]]
    require(len(nodes) == 1, "One original UI-only compiler argv declaration required")
    raw = ast.get_source_segment(text, nodes[0]).encode()
    namespace = {"str": str, "project": project, "projection": projection, "output": output}
    exec(compile(ast.Module(body=nodes, type_ignores=[]), str(path), "exec"), namespace)
    argv = namespace["argv"]
    require(argv[argv.index("-derivedDataPath") + 1] == str(output / "derived")
            and argv[argv.index("-resultBundlePath") + 1] == str(output / "Build.xcresult")
            and argv[argv.index("-scheme") + 1] == value["scheme"]
            and argv[argv.index("-destination") + 1] == "generic/platform=iOS Simulator"
            and argv[argv.index("-jobs") + 1] == str(value["resourcePolicy"]["jobs"]),
            "Original fixed UI-only compiler arguments differ")
    return argv, {"source": ref(path), "lineStart": nodes[0].lineno, "lineEnd": nodes[0].end_lineno,
                  "bytes": len(raw), "sha256": hashlib.sha256(raw).hexdigest()}


class PhaseCustody:
    """Observe one real Popen while retaining the original supervisor unchanged.

    An evidence-write exception inside the old supervisor must still drain its
    actual child.  Positive absence is latched; unresolved ownership prohibits
    post-build subprocesses.  This wrapper never signals a historical PID.
    """
    def __init__(self, lifecycle, directory, source):
        self.lifecycle = lifecycle.Commands(directory, source)
        self.process = None
        self.observation = None
        self.closed = False
        self.cleanup = {"cleanupErrors": [], "termination": []}

    def popen(self, *args, **kwargs):
        require(self.process is None and kwargs.get("start_new_session") is True,
                "Exactly one newly owned Native23 compiler is permitted")
        process = subprocess.Popen(*args, **kwargs)
        self.process = process
        return process

    def _terminate_owned_process(self, process, outcome):
        require(process is self.process and not self.closed, "Only the unreleased original child may be drained")
        return self.lifecycle._terminate_owned_process(process, outcome)

    def _observe_exited_group(self, pgid):
        require(self.process is not None and pgid == self.process.pid, "Only the actual owned compiler group is observed")
        if self.closed:
            return self.observation
        observed = self.lifecycle._observe_exited_group(pgid)
        self.observation = observed
        self.closed = observed["status"] == "ABSENT_ESRCH"
        return observed

    def require_closed(self):
        require(self.process is None or self.closed, "Native23 ownership unresolved; no further subprocesses are admitted")

    def readonly_run(self, *args, **kwargs):
        self.require_closed()
        return subprocess.run(*args, **kwargs)

    def finish(self):
        if self.process is not None and not self.closed:
            try:
                self._terminate_owned_process(self.process, self.cleanup)
            except BaseException as exc:
                self.cleanup["cleanupErrors"].append({"phase": "emergency-owned-drain", **error(exc)})
            try:
                self.process.wait(timeout=1)
            except BaseException as exc:
                self.cleanup["cleanupErrors"].append({"phase": "emergency-owned-reap", **error(exc)})
            try:
                self._observe_exited_group(self.process.pid)
            except BaseException as exc:
                self.cleanup["cleanupErrors"].append({"phase": "emergency-owned-observation", **error(exc)})
        return {"pid": self.process.pid if self.process is not None else None,
                "status": "NOT_SPAWNED" if self.process is None else "ABSENT_ESRCH" if self.closed else "UNRESOLVED",
                "observation": self.observation, **self.cleanup}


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


def compiler_proof(source, output, value, phase, lifecycle):
    item = value["originalCompilerProfile"]
    namespace = {"require": require, "Path": Path, "shlex": shlex}
    functions = original_functions(source / item["path"], item["sha256"], item["extractedFunctions"], namespace)
    expected = {str(output / "source/UITests" / Path(relative).name): row
                for relative, row in value["swiftSources"].items()}
    require(all(regular(Path(path)) == row for path, row in expected.items()), "Compiled original Swift bytes changed")
    log = output / "evidence" / PHASE / "original.log"
    require(sha(log) == phase["logSHA256"] and log.stat().st_size == phase["logBytes"], "Actual original compiler log differs")
    lists = []
    retained_root = output / "evidence/original-compiler-file-lists"
    retained_root.mkdir()
    for path in sorted((output / "derived/Build/Intermediates.noindex").rglob("*.SwiftFileList")):
        if not any(part.casefold() == "pinkhaanynativeuitests.build" for part in path.parts):
            continue
        original = regular(path)
        raw = path.read_bytes()
        lines = [line.strip('"') for line in raw.decode().splitlines() if line]
        require(set(lines) == set(expected) and len(lines) == len(expected), "Exactly the original two Swift inputs must compile")
        require(all(regular(Path(line)) == expected[line] for line in lines), "Actual compiler source bytes differ")
        witnesses = namespace["compiler_invocations"](lifecycle, log, path)
        retained = retained_root / (str(len(lists)) + ".SwiftFileList")
        with retained.open("xb") as stream:
            stream.write(raw)
        require(regular(retained) == original, "Retained original compiler list differs")
        lists.append({"originalPath": str(path), "retained": ref(retained),
                      "sourcePaths": lines, "compilerInvocations": witnesses})
    require(lists, "Actual original Native23 swiftc/FileList evidence is absent")
    proof = {"schema": "pinkha-original-native23-swiftc-inputs-v1",
             "status": "PASS_EXACT_TWO_ORIGINAL_SWIFT_COMPILER_INPUTS_NOT_TEST_EXECUTION",
             "originalCompilerWitness": functions, "buildLog": ref(log),
             "compiledSources": expected, "actualCompilerFileLists": lists,
             "declaredLaunchMethods": value["declaredOriginalLaunchMethods"],
             "declaredHistoryMethods": value["declaredOriginalHistoryMethods"],
             "compiledMethodEnumerationExecuted": False, "testsExecuted": 0, "runtimeAdmission": False}
    write(output / "evidence/compiler-inputs.json", proof)
    return proof


def descriptor_proof(source, products, value):
    descriptors = sorted(products.glob("*.xctestrun"))
    require(len(descriptors) == 1, "One real original Native23 xctestrun is required")
    descriptor = descriptors[0]
    regular(descriptor)
    data = plistlib.loads(descriptor.read_bytes())
    require(isinstance(data, dict) and set(data) == {"__xctestrun_metadata__", TARGET}
            and isinstance(data["__xctestrun_metadata__"], dict)
            and type(data["__xctestrun_metadata__"].get("FormatVersion")) is int
            and data["__xctestrun_metadata__"]["FormatVersion"] == 1,
            "Original single UI-only v1 descriptor required")
    target = data[TARGET]
    require(isinstance(target, dict) and target.get("IsUITestBundle") is True and target.get("UITargetAppPath", "") == ""
            and target.get("UITargetAppBundleIdentifier", "") == ""
            and target.get("OnlyTestIdentifiers", []) == [] and target.get("SkipTestIdentifiers", []) == []
            and isinstance(target.get("DependentProductPaths", []), list)
            and not any(key in group for group in (target, data["__xctestrun_metadata__"])
                        for key in ("TestPlans", "TestConfigurations", "TestPlanName")),
            "The compiled runner may not bind another App or filter its original methods")
    item = value["originalDescriptorHelper"]
    namespace = {"require": require, "PurePosixPath": PurePosixPath}
    original = original_functions(source / item["path"], item["sha256"], item["extractedFunctions"], namespace)
    path = namespace["product_path"]
    host = path(target.get("TestHostPath"), products)
    bundle = path(target.get("TestBundlePath"), products, host_path=host)
    require(host.name == TARGET + "-Runner.app" and bundle == host / "PlugIns" / (TARGET + ".xctest")
            and host.is_dir() and bundle.is_dir(), "Actual original runner/test bundle missing")
    for raw in target.get("DependentProductPaths", []):
        dependency = path(raw, products, host_path=host)
        require(dependency == host or dependency == bundle or dependency.is_relative_to(host),
                "UI-only descriptor contains a foreign dependent product")
    binaries = []
    for directory, executable in ((host, TARGET + "-Runner"), (bundle, TARGET)):
        info = plistlib.loads((directory / "Info.plist").read_bytes())
        require(info.get("CFBundleExecutable") == executable, "Original compiled executable identity differs")
        binaries.append(ref(directory / executable))
    return {"descriptor": ref(descriptor), "target": TARGET, "originalProductPathHelper": original,
            "testHostPath": str(host), "testBundlePath": str(bundle), "executables": binaries,
            "runtimeAppBindingAdded": False, "compiledMethodEnumerationExecuted": False}


def finish_record(custody, record, evidence, primary):
    """Close only the actual child and preserve the first failure through writes."""
    try:
        observed = custody.finish()
        record["ownedCompilerCustody"] = observed
        if observed["status"] == "UNRESOLVED" or observed["cleanupErrors"]:
            raise RuntimeError("Original Native23 compiler ownership is not safely closed")
    except BaseException as cleanup_error:
        record.setdefault("finalizationErrors", []).append(error(cleanup_error))
        if primary is None:
            primary = cleanup_error
        else:
            primary.add_note("Native23 owned cleanup also failed: " + repr(cleanup_error))
    if primary is not None:
        record["status"] = "FAIL_OR_NOT_RUN"
        record.setdefault("firstFailure", error(primary))
    record["finished"] = time.time()
    try:
        write(evidence / "receipt.json", record)
    except BaseException as receipt_error:
        if primary is None:
            primary = receipt_error
        else:
            primary.add_note("Native23 final receipt also failed: " + repr(receipt_error))
    return primary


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
