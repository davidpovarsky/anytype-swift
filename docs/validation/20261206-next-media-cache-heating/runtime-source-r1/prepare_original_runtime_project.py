#!/usr/bin/env python3
"""Prepare a genuine original-editor host for original MediaCacheHeating XCTest.

SOURCE ONLY until called by an admitted owned controller. This script does not
build, boot a simulator, load an SDK image or modify the original distribution.
The native controller must separately qualify compilation, linking, execution,
full before/after SDK custody and every actual child/process-group closure.
"""
import argparse
import copy
import datetime
import hashlib
import json
import os
from pathlib import Path
import plistlib
import re
import selectors
import signal
import socket
import stat
import subprocess
import time
import xml.etree.ElementTree as ET

AGENT = "agent-3f0aa566e5f5467cb3a39b8f30884658"
CONVERSATION = "conv-255b921ab603498188a57fe1ea49dfdb"
RUN = "chat-f5a7a372d31b4181a25a185af4a8ccc8"
WORKSPACE = Path("/Users/m1/builds/pinkha-next-media-cache-heating-255b921a")
DIST = Path("/Users/m1/builds/otz-integration-sdk-82e3b3e5/original-editor-producer/build/application50b-debug02-work/distribution")
ORIGINAL = DIST.parent / "external-consumer"
DEV = Path("/Applications/Xcode_27.2.app/Contents/Developer")
POLICY_SHA = "0638a5b2a5d5d52aa3c8f7ebe53e87af1fc16eea2e02d9c485c032f36814ef7b"
DOCS = Path("docs/validation/20261206-next-media-cache-heating/runtime-source-r1")
COMPONENT = "OriginalMediaCacheHeatingComponent"
HOST = "OriginalMediaCacheHeatingHost"
TESTS = "OriginalMediaCacheHeatingTests"
PROJECT = "OriginalMediaCacheHeating.xcodeproj"
PRODUCT_PATHS = {
    "Anytype/Sources/ServiceLayer/MediaCacheHeating/MediaCacheHeatingService.swift",
}
FIXTURE_PATH = "AnyTypeTests/Services/MediaCacheHeatingServiceTests.swift"
RECIPE_SHA = "cf21bbdd85e82a2a12744c688a5f7fd47e0a3aab7668a408f6df2cea519a4649"
ORIGINAL_SOURCE = "f34d0ffecf613c1219ac5bab00ae2bde2ca03507"
NO_COMPILE_STATUS = "ORIGINAL_HOST_PROJECT_PREPARED_ZERO_COMPILERS_ZERO_TESTS"

def now():
    return datetime.datetime.now(datetime.timezone.utc).isoformat()

def digest(data):
    return hashlib.sha256(data).hexdigest()

def sha(path):
    h = hashlib.sha256()
    with Path(path).open("rb") as f:
        for chunk in iter(lambda: f.read(1024 * 1024), b""):
            h.update(chunk)
    return h.hexdigest()

def plain_file(path, maximum=4 * 1024 * 1024):
    path = Path(path)
    st = path.lstat()
    assert stat.S_ISREG(st.st_mode) and not path.is_symlink()
    assert st.st_uid == 501 and 0 <= st.st_size <= maximum
    assert path.resolve() == path
    return path.read_bytes()

def exact_file(path, expected):
    raw = plain_file(path)
    assert len(raw) == expected["bytes"] and digest(raw) == expected["sha256"], str(path)
    return raw

def within(path, root):
    path, root = Path(path), Path(root)
    assert path.is_absolute() and root.is_absolute()
    assert path.resolve() == path and root.resolve() == root
    assert path.is_relative_to(root)
    return path

def write_new(path, data):
    path = Path(path)
    if isinstance(data, str):
        data = data.encode()
    with path.open("xb") as f:
        f.write(data)
        f.flush()
        os.fsync(f.fileno())
    assert path.read_bytes() == data

def json_bytes(value):
    return (json.dumps(value, indent=2, sort_keys=True) + "\n").encode()

def process_absent(pid, group=False):
    try:
        (os.killpg if group else os.kill)(pid, 0)
        return False
    except ProcessLookupError:
        return True
    except PermissionError:
        return False

def bounded_read_command(argv, evidence, progress, timeout=30):
    """Finite original read; retain the leader until the owned wait4 retirement."""
    started = time.monotonic()
    handled = {signal.SIGALRM, signal.SIGHUP, signal.SIGINT, signal.SIGTERM}
    p = None
    selector = None
    retired = False
    out, err = bytearray(), bytearray()
    row = {"argv": argv, "started": now(), "timeoutSeconds": timeout,
           "parentReaped": False, "signalAuthorityRetired": False}
    masks = []

    def block():
        previous = signal.pthread_sigmask(signal.SIG_BLOCK, handled)
        masks.append(previous)
        return previous

    def unblock(previous):
        assert masks and masks[-1] == previous
        masks.pop()
        signal.pthread_sigmask(signal.SIG_SETMASK, previous)

    def reap():
        nonlocal retired
        if p is None or retired:
            return retired
        previous = block()
        try:
            pid, status, usage = os.wait4(p.pid, os.WNOHANG)
            if pid == p.pid:
                # No poll(), wait() or communicate() may reap this identity.
                # Permanent retirement precedes delivery of any pending signal.
                p.returncode = os.waitstatus_to_exitcode(status)
                retired = True
                row.update({"parentReaped": True, "signalAuthorityRetired": True,
                            "waitStatus": status, "exitCode": p.returncode,
                            "childMaxRSSBytes": int(usage.ru_maxrss)})
                return True
            assert pid == 0
            return False
        finally:
            unblock(previous)

    def stop_unreaped():
        if p is None or retired:
            return
        for sig, grace in [(signal.SIGTERM, 3), (signal.SIGKILL, 3)]:
            if retired:
                break
            # The exact retained leader has not been reaped by this process,
            # so its numeric PID/PGID cannot have been reused by another owner.
            try:
                os.killpg(p.pid, sig)
            except ProcessLookupError:
                pass
            row.setdefault("cleanupSignals", []).append(int(sig))
            end = time.monotonic() + grace
            while time.monotonic() < end:
                if reap():
                    break
                time.sleep(0.025)
            if retired:
                break

    try:
        previous = block()
        try:
            inherited = sorted(int(x) for x in previous)
            bootstrap = ("import os,signal,sys; "
                         "signal.pthread_sigmask(signal.SIG_SETMASK," + repr(inherited) + "); "
                         "os.execvpe(sys.argv[1],sys.argv[1:],os.environ)")
            command = ["/usr/bin/python3", "-c", bootstrap, *argv]
            p = subprocess.Popen(command, stdin=subprocess.DEVNULL,
                                 stdout=subprocess.PIPE, stderr=subprocess.PIPE,
                                 start_new_session=True,
                                 env={**os.environ, "DEVELOPER_DIR": str(DEV)})
            row.update({"pid": p.pid, "pgid": p.pid,
                        "samePIDExecEnvelope": True, "inheritedSignalMask": inherited})
            evidence.append(row)
            progress()
        finally:
            unblock(previous)
        selector = selectors.DefaultSelector()
        for pipe, target, maximum in [(p.stdout, out, 4 * 1024 * 1024),
                                       (p.stderr, err, 256 * 1024)]:
            os.set_blocking(pipe.fileno(), False)
            selector.register(pipe, selectors.EVENT_READ, (target, maximum))
        deadline = started + timeout
        while True:
            if time.monotonic() >= deadline:
                raise TimeoutError("Original read exceeded its finite deadline")
            for key, events in selector.select(0.025):
                chunk = os.read(key.fileobj.fileno(), 65536)
                if not chunk:
                    selector.unregister(key.fileobj)
                else:
                    target, maximum = key.data
                    target.extend(chunk)
                    if len(target) > maximum:
                        raise RuntimeError("Original read exceeded its retained output bound")
            if not selector.get_map() and reap():
                break
    except BaseException as error:
        row["interrupted"] = True
        row["error"] = {"type": type(error).__name__, "message": str(error)}
        raise
    finally:
        previous = block()
        try:
            # The cleanup scope also covers Popen registration and every pipe
            # setup failure. Receipt-derived numeric identities are never used.
            try:
                stop_unreaped()
            finally:
                close_errors = []
                if selector is not None:
                    try:
                        selector.close()
                    except BaseException as error:
                        close_errors.append(type(error).__name__)
                if p is not None:
                    for pipe in [p.stdout, p.stderr]:
                        if pipe is not None:
                            try:
                                pipe.close()
                            except BaseException as error:
                                close_errors.append(type(error).__name__)
                    row.update({"finished": now(), "elapsedSeconds": time.monotonic() - started,
                                "exitCode": p.returncode, "parentReaped": retired,
                                "signalAuthorityRetired": retired,
                                "pidAbsent": process_absent(p.pid),
                                "groupAbsent": process_absent(p.pid, True),
                                "stdoutBytes": len(out), "stderrBytes": len(err),
                                "stdoutSHA256": digest(out), "stderrSHA256": digest(err),
                                "pipeCloseErrors": close_errors})
                    progress()
        finally:
            unblock(previous)
    assert p is not None and retired and p.returncode == 0 and not err
    assert row["pidAbsent"] and row["groupAbsent"] and not row["pipeCloseErrors"], row
    return bytes(out)

def phase_signature(objects, target, isa):
    result = []
    for phase_id in target["buildPhases"]:
        phase = objects[phase_id]
        if phase["isa"] != isa:
            continue
        rows = []
        for build_id in phase["files"]:
            build = objects[build_id]
            assert build["isa"] == "PBXBuildFile" and "productRef" not in build
            ref = objects[build["fileRef"]]
            rows.append({"fileRef": build["fileRef"], "path": ref["path"],
                         "name": ref.get("name"), "settings": build.get("settings")})
        result.append({"id": phase_id, "isa": isa, "name": phase.get("name"),
                       "dstPath": phase.get("dstPath"),
                       "dstSubfolderSpec": phase.get("dstSubfolderSpec"),
                       "files": rows, "shellScript": phase.get("shellScript")})
    return result

def build_project(pbx, recipe, product_refs, fixture_refs, output, host_source, host_info):
    """Pure project metadata transformation; all product/fixture bodies prebound."""
    graph = copy.deepcopy(pbx)
    objects = graph["objects"]
    project_id = graph["rootObject"]
    project = objects[project_id]
    assert project["isa"] == "PBXProject"
    assert len(project["targets"]) == 1 and not project.get("packageReferences")
    assert not any(x.get("isa") in ["PBXShellScriptBuildPhase", "XCRemoteSwiftPackageReference",
                                   "XCLocalSwiftPackageReference", "XCSwiftPackageProductDependency"]
                   for x in objects.values())
    host_id = project["targets"][0]
    host = objects[host_id]
    assert host["isa"] == "PBXNativeTarget" and host["name"] == "OriginalEditorConsumer"
    assert host["productType"] == "com.apple.product-type.application"
    assert not host.get("dependencies") and not host.get("packageProductDependencies")
    original_phases = []
    for isa, count in [("PBXResourcesBuildPhase", 60), ("PBXFrameworksBuildPhase", 41),
                       ("PBXCopyFilesBuildPhase", 41)]:
        actual = phase_signature(objects, host, isa)
        expected = [x for x in recipe["original_phases"] if x["isa"] == isa]
        assert actual == expected and len(actual) == 1 and len(actual[0]["files"]) == count
        original_phases.extend(copy.deepcopy(actual))
    links = original_phases[1]["files"]
    copies = original_phases[2]["files"]
    assert [x["fileRef"] for x in links] == [x["fileRef"] for x in copies]
    assert all(x["settings"] is None for x in copies)
    assert str(original_phases[2]["dstSubfolderSpec"]) == "10"
    sources = phase_signature(objects, host, "PBXSourcesBuildPhase")
    assert len(sources) == 1 and len(sources[0]["files"]) == 1
    host_source_ref = sources[0]["files"][0]["fileRef"]
    assert Path(objects[host_source_ref]["path"]).name == "ConsumerApp.swift"
    cfg_ids = objects[host["buildConfigurationList"]]["buildConfigurations"]
    debug_ids = [i for i in cfg_ids if objects[i]["name"] == "Debug"]
    assert len(debug_ids) == 1
    original_settings = objects[debug_ids[0]]["buildSettings"]
    assert original_settings == recipe["original_debug_settings"]
    assert original_settings["SWIFT_VERSION"] == "5.0"
    assert original_settings["SWIFT_OBJC_INTEROP_MODE"] == "objcxx"
    assert original_settings["CLANG_CXX_LANGUAGE_STANDARD"] == "gnu++20"
    assert original_settings["IPHONEOS_DEPLOYMENT_TARGET"] == "27.0"
    assert original_settings["SWIFT_STRICT_CONCURRENCY"] == "complete"
    assert "OTHER_LDFLAGS" not in original_settings
    assert original_settings["LD_RUNPATH_SEARCH_PATHS"] == ["$(inherited)", "@executable_path/Frameworks"]

    uid = lambda name: hashlib.sha256(("pinkha-media-cache-heating-original-host/" + name).encode()).hexdigest()[:24].upper()
    def add(name, isa, **values):
        key = uid(name)
        assert key not in objects
        objects[key] = {"isa": isa, **values}
        return key
    def build(name, ref):
        return add("build/" + name, "PBXBuildFile", fileRef=ref)
    def phase(name, isa, files, **values):
        return add("phase/" + name, isa, buildActionMask="2147483647", files=files,
                   runOnlyForDeploymentPostprocessing="0", **values)
    def config(name, settings):
        c = add("config/" + name, "XCBuildConfiguration", name="Debug", buildSettings=settings)
        return add("configs/" + name, "XCConfigurationList", buildConfigurations=[c],
                   defaultConfigurationIsVisible="0", defaultConfigurationName="Debug")
    def relocate(value):
        if isinstance(value, str):
            # Original flags continue to refer only to the original sealed distribution.
            return value.replace("$(PROJECT_DIR)/../distribution", str(DIST))
        if isinstance(value, list):
            return [relocate(x) for x in value]
        if isinstance(value, dict):
            return {k: relocate(v) for k, v in value.items()}
        return value

    copied_refs = {x["fileRef"] for p in original_phases for x in p["files"]}
    for ref_id in copied_refs:
        ref = objects[ref_id]
        rel = Path(ref["path"])
        assert rel.parts[:2] == ("..", "distribution") and len(rel.parts) == 4
        assert rel.parts[2] in ["Frameworks", "Bundles"]
        actual = DIST.joinpath(*rel.parts[2:])
        assert actual.exists() and actual.resolve().is_relative_to(DIST)
        ref["path"] = str(actual)
        ref["sourceTree"] = "<absolute>"
    objects[host_source_ref].update(path=str(host_source), sourceTree="<absolute>")
    host_product_ref = host["productReference"]
    objects[host_product_ref]["path"] = HOST + ".app"
    info_refs = []
    allowed_refs = copied_refs | {host_source_ref, host_product_ref}
    for key, obj in list(objects.items()):
        if obj.get("isa") != "PBXFileReference" or key in allowed_refs:
            continue
        if Path(obj.get("path", "")).name == "Info.plist":
            obj.update(path=str(host_info), sourceTree="<absolute>")
            info_refs.append(key)
        else:
            raise AssertionError("Unbound original PBX file reference: " + key + " " + repr(obj))
    for obj in objects.values():
        if obj.get("isa") == "XCBuildConfiguration":
            obj["buildSettings"] = relocate(obj["buildSettings"])
    changes = {}
    for cfg_id in cfg_ids:
        settings = objects[cfg_id]["buildSettings"]
        before = copy.deepcopy(settings)
        settings.update({
            "PRODUCT_NAME": HOST, "PRODUCT_MODULE_NAME": HOST,
            "PRODUCT_BUNDLE_IDENTIFIER": "org.pinkha.acceptance.originalmediacacheheating.host",
            "INFOPLIST_FILE": str(host_info), "ARCHS": "arm64", "ONLY_ACTIVE_ARCH": "YES",
        })
        changes[cfg_id] = {k: {"before": before.get(k), "after": v}
                           for k, v in settings.items() if before.get(k) != v}
    host["name"] = HOST
    host["productName"] = HOST

    framework_refs = [x["fileRef"] for x in links]
    model_product = add("model-product", "PBXFileReference", explicitFileType="wrapper.framework",
                        includeInIndex="0", path=COMPONENT + ".framework", sourceTree="BUILT_PRODUCTS_DIR")
    test_product = add("test-product", "PBXFileReference", explicitFileType="wrapper.cfbundle",
                       includeInIndex="0", path=TESTS + ".xctest", sourceTree="BUILT_PRODUCTS_DIR")
    model_id, test_id = uid("model-target"), uid("test-target")
    new_source_refs = []
    def source_phase(name, inputs):
        refs = []
        for relative, full in inputs.items():
            ref = add(name + "/ref/" + relative, "PBXFileReference",
                      lastKnownFileType="sourcecode.swift", name=Path(full).name,
                      path=str(full), sourceTree="<absolute>")
            refs.append(build(name + "/source/" + relative, ref))
            new_source_refs.append(ref)
        return phase(name + "/sources", "PBXSourcesBuildPhase", refs)
    model_sources = source_phase("model", product_refs)
    test_sources = source_phase("tests", fixture_refs)
    model_links = phase("model/links", "PBXFrameworksBuildPhase",
                        [build("model/link/" + str(i), ref) for i, ref in enumerate(framework_refs)])
    test_links = phase("tests/links", "PBXFrameworksBuildPhase",
                       [build("tests/component", model_product)] +
                       [build("tests/link/" + str(i), ref) for i, ref in enumerate(framework_refs)])
    # Retain all original framework embed build files and attributes exactly.
    original_link_phase_id = original_phases[1]["id"]
    objects[original_link_phase_id]["files"].append(build("host/component-link", model_product))
    own_embed = phase("host/component-embed", "PBXCopyFilesBuildPhase",
                      [build("host/component-embed", model_product)], dstPath="",
                      dstSubfolderSpec="10", name="Embed owned original-source validation framework")
    host["buildPhases"].append(own_embed)
    def dependency(name, target, target_name):
        proxy = add(name + "/proxy", "PBXContainerItemProxy", containerPortal=project_id,
                    proxyType="1", remoteGlobalIDString=target, remoteInfo=target_name)
        return add(name + "/dependency", "PBXTargetDependency", target=target, targetProxy=proxy)
    host["dependencies"].append(dependency("host/model", model_id, COMPONENT))
    test_dependencies = [dependency("tests/model", model_id, COMPONENT),
                         dependency("tests/host", host_id, HOST)]

    # Keep the actual original import/header/module-map/Clang/link settings.
    base = relocate(copy.deepcopy(original_settings))
    for key in ["INFOPLIST_FILE", "INFOPLIST_KEY_CFBundleDisplayName",
                "INFOPLIST_KEY_UILaunchScreen_Generation", "INFOPLIST_KEY_LSRequiresIPhoneOS"]:
        base.pop(key, None)
    base.update({
        "GENERATE_INFOPLIST_FILE": "YES", "ARCHS": "arm64", "ONLY_ACTIVE_ARCH": "YES",
        "ENABLE_TESTABILITY": "YES", "CLANG_ENABLE_MODULES": "YES", "SKIP_INSTALL": "YES",
        "LD_RUNPATH_SEARCH_PATHS": ["$(inherited)", "@loader_path/Frameworks", "@executable_path/Frameworks"],
    })
    model_settings = {**base, "PRODUCT_NAME": COMPONENT, "PRODUCT_MODULE_NAME": COMPONENT,
                      "PRODUCT_BUNDLE_IDENTIFIER": "org.pinkha.acceptance.originalmediacacheheating.model",
                      "DEFINES_MODULE": "YES", "MACH_O_TYPE": "mh_dylib",
                      "INSTALL_PATH": "$(LOCAL_LIBRARY_DIR)/Frameworks"}
    assert "SWIFT_ACTIVE_COMPILATION_CONDITIONS" not in original_settings
    test_settings = {**base, "PRODUCT_NAME": TESTS, "PRODUCT_MODULE_NAME": TESTS,
                     "SWIFT_ACTIVE_COMPILATION_CONDITIONS": "$(inherited) ORIGINAL_MEDIA_CACHE_HEATING_COMPONENT",
                     "PRODUCT_BUNDLE_IDENTIFIER": "org.pinkha.acceptance.originalmediacacheheating.tests",
                     "TEST_HOST": "$(BUILT_PRODUCTS_DIR)/" + HOST + ".app/" + HOST,
                     "BUNDLE_LOADER": "$(TEST_HOST)", "ALWAYS_EMBED_SWIFT_STANDARD_LIBRARIES": "NO"}
    objects[model_id] = {"isa": "PBXNativeTarget", "buildConfigurationList": config("model", model_settings),
                         "buildPhases": [model_sources, model_links], "buildRules": [], "dependencies": [],
                         "name": COMPONENT, "productName": COMPONENT, "productReference": model_product,
                         "productType": "com.apple.product-type.framework"}
    objects[test_id] = {"isa": "PBXNativeTarget", "buildConfigurationList": config("tests", test_settings),
                        "buildPhases": [test_sources, test_links], "buildRules": [],
                        "dependencies": test_dependencies, "name": TESTS, "productName": TESTS,
                        "productReference": test_product, "productType": "com.apple.product-type.bundle.unit-test"}
    objects[project["productRefGroup"]]["children"].extend([model_product, test_product])
    group = add("generated-sources", "PBXGroup", name="Original source and import-only adapters",
                sourceTree="<group>", children=new_source_refs)
    objects[project["mainGroup"]]["children"].append(group)
    project["targets"].extend([model_id, test_id])
    project["attributes"]["BuildIndependentTargetsInParallel"] = "NO"
    project["attributes"].setdefault("TargetAttributes", {})[test_id] = {"TestTargetID": host_id}
    project["projectDirPath"] = ""
    project["projectRoot"] = ""
    # Reconcile every original source/link/embed/resource edge after relocation.
    inverse = copy.deepcopy(graph)
    inv_objects = inverse["objects"]
    for phase in original_phases:
        for row in phase["files"]:
            inv_objects[row["fileRef"]]["path"] = row["path"]
            if row["name"] is None:
                inv_objects[row["fileRef"]].pop("name", None)
            else:
                inv_objects[row["fileRef"]]["name"] = row["name"]
    inv_objects[original_link_phase_id]["files"].remove(uid("build/host/component-link"))
    inv_objects[host_id]["buildPhases"].remove(own_embed)
    for expected in original_phases:
        assert phase_signature(inv_objects, inv_objects[host_id], expected["isa"]) == [expected]
    return graph, {"host": host_id, "model": model_id, "tests": test_id}, {
        "originalPhaseSignatures": original_phases, "originalPhaseInverseExact": True,
        "hostSettingsChanges": changes, "originalHostBodyChanged": False,
        "originalInfoPlistBytesChanged": False, "originalFrameworkCopyAttributesChanged": False,
        "additionalSwiftPackageProducers": 0, "frameworkLinks": 41, "frameworkCopies": 41,
        "mainBundleResourceCopies": 60,
    }

def scheme(ids):
    root = ET.Element("Scheme", LastUpgradeVersion="2700", version="1.3")
    def ref(parent, key, name, suffix):
        return ET.SubElement(parent, "BuildableReference", BuildableIdentifier="primary",
                             BlueprintIdentifier=ids[key], BuildableName=name + suffix,
                             BlueprintName=name, ReferencedContainer="container:" + PROJECT)
    action = ET.SubElement(root, "BuildAction", parallelizeBuildables="NO", buildImplicitDependencies="YES")
    entries = ET.SubElement(action, "BuildActionEntries")
    for key, name, suffix in [("model", COMPONENT, ".framework"), ("host", HOST, ".app"),
                              ("tests", TESTS, ".xctest")]:
        e = ET.SubElement(entries, "BuildActionEntry", buildForTesting="YES",
                          buildForRunning="YES" if key == "host" else "NO",
                          buildForProfiling="NO", buildForArchiving="NO", buildForAnalyzing="YES")
        ref(e, key, name, suffix)
    tests = ET.SubElement(root, "TestAction", buildConfiguration="Debug",
                         selectedDebuggerIdentifier="Xcode.DebuggerFoundation.Debugger.LLDB",
                         selectedLauncherIdentifier="Xcode.IDEFoundation.Launcher.LLDB",
                         shouldUseLaunchSchemeArgsEnv="NO")
    expansion = ET.SubElement(tests, "MacroExpansion")
    ref(expansion, "host", HOST, ".app")
    testables = ET.SubElement(tests, "Testables")
    t = ET.SubElement(testables, "TestableReference", skipped="NO", parallelizable="NO")
    ref(t, "tests", TESTS, ".xctest")
    # No --original-editor-nonce: the unchanged original host returns before its probe.
    ET.SubElement(tests, "CommandLineArguments")
    launch = ET.SubElement(root, "LaunchAction", buildConfiguration="Debug",
                           selectedDebuggerIdentifier="Xcode.DebuggerFoundation.Debugger.LLDB",
                           selectedLauncherIdentifier="Xcode.IDEFoundation.Launcher.LLDB",
                           launchStyle="0", useCustomWorkingDirectory="NO")
    runnable = ET.SubElement(launch, "BuildableProductRunnable", runnableDebuggingMode="0")
    ref(runnable, "host", HOST, ".app")
    ET.SubElement(root, "AnalyzeAction", buildConfiguration="Debug")
    ET.SubElement(root, "ArchiveAction", buildConfiguration="Debug", revealArchiveInOrganizer="NO")
    return ET.tostring(root, encoding="utf-8", xml_declaration=True) + b"\n"

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--source", required=True)
    ap.add_argument("--source-sha", required=True)
    ap.add_argument("--cohort", choices=["baseline", "candidate"], required=True)
    ap.add_argument("--output", required=True)
    ap.add_argument("--admission", required=True)
    ap.add_argument("--recipe-sha256", required=True)
    ap.add_argument("--expected-generator-sha256", required=True)
    args = ap.parse_args()
    def interrupted(signum, frame):
        raise RuntimeError("Owned project preparation interrupted by signal " + str(signum))
    for sig in [signal.SIGALRM, signal.SIGHUP, signal.SIGTERM, signal.SIGINT]:
        signal.signal(sig, interrupted)
    signal.setitimer(signal.ITIMER_REAL, 90)
    assert socket.gethostname() == "b9c3396a-d75c-4700-870e-9cb7387c97ae"
    assert os.getuid() == os.geteuid() == 501
    assert sha("/Users/m1/AGENTS.md") == POLICY_SHA
    assert sha(Path(__file__).resolve()) == args.expected_generator_sha256
    repo = within(Path(args.source), WORKSPACE)
    output = within(Path(args.output), WORKSPACE)
    assert output.parent.is_dir() and not os.path.lexists(output)
    admission_path = within(Path(args.admission), WORKSPACE)
    admission = json.loads(plain_file(admission_path))
    assert admission["schema"] == "pinkha.original-media-cache-heating-native-admission/1"
    assert admission["agent_id"] == AGENT and admission["conversation_id"] == CONVERSATION
    assert admission["run"] == RUN and admission["source_sha"] == args.source_sha
    assert admission["cohort"] == args.cohort and admission["stage"] == "PREPARING_PROJECT"
    assert admission["controller_pid"] == os.getppid()
    assert admission["controller_pgid"] == os.getpgid(os.getppid())
    assert admission["original_producer_overlap"] is False
    assert admission["fresh_resource_guards_passed"] is True
    lease_path = Path(admission["lease_path"])
    assert lease_path.parent == Path("/Users/m1/.local/state/mac-storage/leases")
    lease = json.loads(plain_file(lease_path))
    assert lease["agent_id"] == AGENT and lease["conversation_id"] == CONVERSATION
    assert lease["run"] == RUN and lease["state"] == "running"
    assert lease["pid"] == os.getppid()
    assert lease["workspace"] == str(WORKSPACE)
    assert lease["phase"] == admission["phase"]
    recipe_path = repo / DOCS / "original-runtime-host-recipe.json"
    recipe_raw = plain_file(recipe_path)
    assert digest(recipe_raw) == args.recipe_sha256 == RECIPE_SHA
    recipe = json.loads(recipe_raw)
    binding_path = repo / DOCS / "genuine-sdk-source-binding.json"
    binding = json.loads(plain_file(binding_path))
    assert digest(plain_file(binding_path)) == admission["source_binding_sha256"]
    assert binding["schema"] == "pinkha.original-media-cache-heating-source-binding/1"
    assert binding["original_host_recipe_sha256"] == RECIPE_SHA
    assert binding["original_sdk"]["source"] == ORIGINAL_SOURCE == recipe["source_model"]
    assert binding["named_component"]["product"] == COMPONENT
    assert binding["named_component"]["source_adaptations"] == []
    assert binding["original_sdk"]["distribution"] == str(DIST)
    assert sha(DIST / "QUALIFICATION.json") == binding["original_sdk"]["qualification_sha256"]
    before = {}
    product = binding["product_inputs"][args.cohort]
    assert set(product) == PRODUCT_PATHS
    sources = {}
    fixtures = {}
    for path, expected in product.items():
        sources[path] = exact_file(repo / path, expected)
        before[str(repo / path)] = expected["sha256"]
    for path, expected in binding["fixture_inputs"].items():
        if args.cohort in expected["cohorts"]:
            raw = exact_file(repo / path, expected)
            assert len(re.findall(rb"    func test\w+\(", raw)) == expected["methods"]
            fixtures[path] = raw
            before[str(repo / path)] = expected["sha256"]
    assert set(fixtures) == {FIXTURE_PATH}
    assert binding["fixture_inputs"][FIXTURE_PATH]["methods"] == 14
    for path, expected in binding["metadata_inputs"].items():
        raw = exact_file(repo / path, expected)
        before[str(repo / path)] = digest(raw)
    original_pbx = ORIGINAL / "OriginalEditorConsumer.xcodeproj/project.pbxproj"
    pbx_bytes = exact_file(original_pbx, recipe["original_project"])
    host_bytes = exact_file(ORIGINAL / "ConsumerApp.swift", recipe["original_host"])
    info_bytes = exact_file(ORIGINAL / "Info.plist", recipe["original_info"])
    for path, raw in [(original_pbx, pbx_bytes), (ORIGINAL / "ConsumerApp.swift", host_bytes),
                      (ORIGINAL / "Info.plist", info_bytes), (recipe_path, recipe_raw),
                      (binding_path, plain_file(binding_path))]:
        before[str(path)] = digest(raw)
    output.mkdir(mode=0o700)
    receipt = {"schema": "pinkha.original-media-cache-heating-project-preparation/1",
               "started": now(), "agent_id": AGENT, "conversation_id": CONVERSATION,
               "run": RUN, "cohort": args.cohort, "sourceSHA": args.source_sha,
               "generatorSHA256": args.expected_generator_sha256, "recipeSHA256": args.recipe_sha256,
               "sourceBindingSHA256": sha(binding_path), "originalF34Source": ORIGINAL_SOURCE,
               "admissionPath": str(admission_path), "admissionSHA256": sha(admission_path),
               "status": "PREPARING", "commands": [], "compilers": 0, "tests": 0,
               "sourceInputs": before, "adaptations": {"products": {}, "fixtures": {}}}
    receipt_path = output / "project-preparation-receipt.json"
    def save_progress():
        temporary = output / ("project-preparation-receipt.next-" + str(os.getpid()))
        write_new(temporary, json_bytes(receipt))
        os.replace(temporary, receipt_path)
    save_progress()
    success = False
    try:
        head = bounded_read_command(["/usr/bin/git", "-C", str(repo), "rev-parse", "HEAD"],
                                    receipt["commands"], save_progress).decode().strip()
        assert head == args.source_sha and re.fullmatch("[a-f0-9]{40}", head)
        parsed = bounded_read_command(["/usr/bin/plutil", "-convert", "json", "-o", "-",
                                       str(original_pbx)], receipt["commands"], save_progress)
        original_graph = json.loads(parsed)
        original_dir = output / "OriginalHost"
        original_dir.mkdir()
        host_source, host_info = original_dir / "ConsumerApp.swift", original_dir / "Info.plist"
        write_new(host_source, host_bytes)
        write_new(host_info, info_bytes)
        adapter_dir = output / "OriginalSourceImports"
        adapter_dir.mkdir()
        product_refs, fixture_refs = {}, {}
        for path, raw in sources.items():
            dest = adapter_dir / Path(path).name
            write_new(dest, raw)
            product_refs[path] = dest
            receipt["adaptations"]["products"][path] = {
                "originalSHA256": digest(raw), "compiledSHA256": digest(raw),
                "prefix": "", "inverseBytesExact": True, "bytesChanged": 0}
        marker = b"#if ORIGINAL_MEDIA_CACHE_HEATING_COMPONENT\n@testable import OriginalMediaCacheHeatingComponent\n#else\n@testable import Anytype\n#endif\n"
        for path, raw in fixtures.items():
            assert raw.count(marker) == 1
            dest = adapter_dir / Path(path).name
            write_new(dest, raw)
            fixture_refs[path] = dest
            receipt["adaptations"]["fixtures"][path] = {
                "originalSHA256": digest(raw), "compiledSHA256": digest(raw),
                "compileCondition": "ORIGINAL_MEDIA_CACHE_HEATING_COMPONENT",
                "addedImportsAndAliases": "", "inverseBytesExact": True, "bytesChanged": 0}
        graph, ids, mapping = build_project(original_graph, recipe, product_refs, fixture_refs,
                                            output, host_source, host_info)
        project = output / PROJECT
        project.mkdir()
        project_data = plistlib.dumps(graph, fmt=plistlib.FMT_XML, sort_keys=False)
        write_new(project / "project.pbxproj", project_data)
        scheme_dir = project / "xcshareddata/xcschemes"
        scheme_dir.mkdir(parents=True)
        scheme_data = scheme(ids)
        write_new(scheme_dir / (COMPONENT + ".xcscheme"), scheme_data)
        workspace = project / "project.xcworkspace"
        workspace.mkdir()
        write_new(workspace / "contents.xcworkspacedata",
                  '<?xml version="1.0" encoding="UTF-8"?>\n<Workspace version="1.0"><FileRef location="self:"/></Workspace>\n')
        after = {path: sha(path) for path in before}
        assert before == after, "Original source, host or recipe changed during preparation"
        receipt.update({"projectSHA256": digest(project_data), "schemeSHA256": digest(scheme_data),
                        "sourceAfter": after, "sourceStable": True, "projectMapping": mapping,
                        "hostNonceArgumentSupplied": False, "targets": ids,
                        "status": NO_COMPILE_STATUS})
        success = True
    except BaseException as error:
        receipt["status"] = "PREPARATION_FAILURE_RETAINED"
        receipt["error"] = {"type": type(error).__name__, "message": str(error)}
        raise
    finally:
        receipt["finished"] = now()
        receipt["allOwnReadChildrenClosed"] = all(
            x.get("parentReaped") is True and x.get("signalAuthorityRetired") is True
            and x.get("pidAbsent") is True and x.get("groupAbsent") is True
            for x in receipt["commands"])
        if not receipt["allOwnReadChildrenClosed"]:
            receipt["status"] = "PREPARATION_CLOSURE_PENDING"
        receipt["cacheReuseOrNativeAcceptance"] = False
        receipt["successfulProjectPreparation"] = success and receipt["allOwnReadChildrenClosed"]
        save_progress()
        signal.setitimer(signal.ITIMER_REAL, 0)
        # The parent controller retains its RUNNING lease if any observed child
        # or group is unresolved. A prepared project never releases a cache lease.
        if not receipt["allOwnReadChildrenClosed"]:
            raise RuntimeError("PREPARATION_CLOSURE_PENDING: parent must retain its running lease")

if __name__ == "__main__":
    main()
