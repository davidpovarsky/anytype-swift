#!/usr/bin/env python3
"""Derive a current-original renderer framework and inert UIKit probe project.

This edits only a generated project beside the input project. It neither builds
nor launches an engine. The original application project and source stay intact.
"""
from __future__ import annotations
import argparse
import copy
import hashlib
import json
import os
from pathlib import Path
import plistlib
import re
import subprocess
import xml.etree.ElementTree as ET

HISTORICAL_SOURCE_BINDINGS = {
    "complete-v1-source-bindings-v1": {
        "state": "HISTORICAL_SOURCE_TUPLE_NON_EXECUTABLE",
        "sourceCommit": "ca191d161de1267aa33ff16ca6cc5b7de8a3dc45",
        "generatorSHA256": "5f63cca967e4a3362b2332b5013a1e0eafc270c61611b60569b027f320425cb4",
        "profilePath": "Modules/ProtobufMessages/Sources/PinkhaUnifiedManagedCompleteRuntimeProfile.swift",
        "profileSHA256": "5511c205806f2badc325bc54f243469174544030d71635b8f5e4ab3b7736cd88",
        "sourceBindings": [
            {
                "path": "Modules/ProtobufMessages/Package.swift",
                "sha256": "657e81b6080842b246889feca5abd5cf6b5baa1d3d7f467bcef6cfb76ff577e3"
            },
            {
                "path": "Modules/PinkhaAnyRuntime/Package.swift",
                "sha256": "0254047ac77de82589f320d5196730410d998589566cc9d406d387cc2a08dc9d"
            },
            {
                "path": "Modules/ProtobufMessages/Sources/PinkhaAnyEmbeddedBridge.swift",
                "sha256": "998103f52d8c40f4979391045900a709bb569df63c5fc964b7b8122bd11df453"
            }
        ]
    },
    "complete-rich-v1-source-bindings-v1": {
        "profilePath": "Modules/ProtobufMessages/Sources/PinkhaUnifiedManagedCompleteRichRuntimeProfile.swift",
        "profileType": "PinkhaUnifiedManagedCompleteRichRuntimeProfile",
        "compilationCondition": "PINKHA_MANAGED_COMPLETE_RICH_RUNTIME",
        "nativeSourceCommit": "7fa218901fd30d56931903bb315c35dce34517b5",
        "nativeSourceManifestSHA256": "1c6acffd0185350a20be86e2d1c0991fc976336b70ec074899fd47623e40e1d7",
        "nativeSourceProfileSHA256": "ef29d0c74faec4d3b95cdf4bbc207461a593627a5e84943d53898447a87839c6",
        "nativeArtifactPath": "Dependencies/ManagedCompleteMiddleware/Lib.xcframework",
        "nativeBinaryOwner": "ProtobufMessages.Lib",
        "nativeEntryPoint": "MobileStartBoundWithManagedReadPolicy",
        "nativeEntryPointArgumentCount": 8,
        "abiCompilationCondition": "PINKHA_MANAGED_NETWORK_RUNTIME",
        "expectedProfileSHA256": "1a4ddddf237f82663cfbd9f7221f59e2337dba737cca39f835918baf443240cd",
        "sourceBindings": [
            {
                "path": "Modules/ProtobufMessages/Package.swift",
                "sha256": "9ac1380db42b2f23a16e204fd9dd017ba92d20edf301fe271d448ed8ebb1a734"
            },
            {
                "path": "Modules/PinkhaAnyRuntime/Package.swift",
                "sha256": "3b5eadcb4eac681423a96f2ebaf28509df65aca1e05e71051fede36baea8480e"
            },
            {
                "path": "Modules/ProtobufMessages/Sources/PinkhaAnyEmbeddedBridge.swift",
                "sha256": "e9be88f6ebdb075c3e855c7a4f3fb6bbd147a541e10edd1bda504938f7ac4105"
            }
        ],
        "sourceBindingsVersion": "complete-rich-v1-source-bindings-v1",
        "state": "HISTORICAL_SOURCE_TUPLE_NON_EXECUTABLE",
        "sourceCommit": "b4dddb3fea197885007cd41565407c36a63bc3bd",
        "generatorSHA256": "f651728b1d8c6490b16f8cc90683b5452fe16bc4fb8755d64907ce27d8e37596"
    }
}

NATIVE_PROFILES = {
    "verified-unified-managed-v1": {
        "profilePath": "Modules/ProtobufMessages/Sources/PinkhaUnifiedManagedRuntimeProfile.swift",
        "profileType": "PinkhaUnifiedManagedRuntimeProfile",
        "compilationCondition": "PINKHA_MANAGED_UNIFIED_RUNTIME",
        "nativeSourceCommit": "d5279d963e2ae43d554956981fd7e484e19bdfe4",
        "nativeSourceManifestSHA256": "33cf4cfc3822cd314033e01c3e20a50e830b4bd4f3f90e051e487cbec6127601"
    },
    "verified-unified-managed-source-v1": {
        "profilePath": "Modules/ProtobufMessages/Sources/PinkhaUnifiedManagedSourceRuntimeProfile.swift",
        "profileType": "PinkhaUnifiedManagedSourceRuntimeProfile",
        "compilationCondition": "PINKHA_MANAGED_SOURCE_RUNTIME",
        "nativeSourceCommit": "061dde6aa875bd275e1f45ce0763bee6de0d59b1",
        "nativeSourceManifestSHA256": "bb18b8efe025eb47360d02f53ab2446fd5f708c1f63930452d6fcc46c876035a"
    },
    "verified-unified-managed-complete-v1": {
        "profilePath": "Modules/ProtobufMessages/Sources/PinkhaUnifiedManagedCompleteRuntimeProfile.swift",
        "profileType": "PinkhaUnifiedManagedCompleteRuntimeProfile",
        "compilationCondition": "PINKHA_MANAGED_COMPLETE_RUNTIME",
        "nativeSourceCommit": "884f17a5450f3d2a384a9572fafb6a0f2a36ad61",
        "nativeSourceManifestSHA256": "9b78060cf3e5ff4163716e17838fbd6af6d7e03840295f0c5c4016f129ab9e3f",
        "nativeSourceProfileSHA256": "8a4ccc44cecbe0feb25186421b3adcad6785b7ad7dc720a37b580bc5a026c8ba",
        "nativeArtifactPath": "Dependencies/ManagedCompleteMiddleware/Lib.xcframework",
        "nativeBinaryOwner": "ProtobufMessages.Lib",
        "nativeEntryPoint": "MobileStartBoundWithManagedReadPolicy",
        "nativeEntryPointArgumentCount": 8,
        "abiCompilationCondition": "PINKHA_MANAGED_NETWORK_RUNTIME",
        "expectedProfileSHA256": "5511c205806f2badc325bc54f243469174544030d71635b8f5e4ab3b7736cd88",
        "sourceBindings": [
            {
                "path": "Modules/ProtobufMessages/Package.swift",
                "sha256": "9ac1380db42b2f23a16e204fd9dd017ba92d20edf301fe271d448ed8ebb1a734"
            },
            {
                "path": "Modules/PinkhaAnyRuntime/Package.swift",
                "sha256": "3b5eadcb4eac681423a96f2ebaf28509df65aca1e05e71051fede36baea8480e"
            },
            {
                "path": "Modules/ProtobufMessages/Sources/PinkhaAnyEmbeddedBridge.swift",
                "sha256": "e9be88f6ebdb075c3e855c7a4f3fb6bbd147a541e10edd1bda504938f7ac4105"
            }
        ],
        "sourceBindingsVersion": "complete-v1-source-bindings-v2",
        "sourceBindingsCompatibility": "Explicit new shared-source tuple; historical runtime identity is unchanged. No old runtime/UI qualification is transferred."
    },
    "verified-unified-managed-complete-rich-v1": {
        "profilePath": "Modules/ProtobufMessages/Sources/PinkhaUnifiedManagedCompleteRichRuntimeProfile.swift",
        "profileType": "PinkhaUnifiedManagedCompleteRichRuntimeProfile",
        "compilationCondition": "PINKHA_MANAGED_COMPLETE_RICH_RUNTIME",
        "nativeSourceCommit": "7fa218901fd30d56931903bb315c35dce34517b5",
        "nativeSourceManifestSHA256": "1c6acffd0185350a20be86e2d1c0991fc976336b70ec074899fd47623e40e1d7",
        "nativeSourceProfileSHA256": "ef29d0c74faec4d3b95cdf4bbc207461a593627a5e84943d53898447a87839c6",
        "nativeArtifactPath": "Dependencies/ManagedCompleteMiddleware/Lib.xcframework",
        "nativeBinaryOwner": "ProtobufMessages.Lib",
        "nativeEntryPoint": "MobileStartBoundWithManagedReadPolicy",
        "nativeEntryPointArgumentCount": 8,
        "abiCompilationCondition": "PINKHA_MANAGED_NETWORK_RUNTIME",
        "expectedProfileSHA256": "1a4ddddf237f82663cfbd9f7221f59e2337dba737cca39f835918baf443240cd",
        "sourceBindings": [
            {
                "path": "Modules/ProtobufMessages/Package.swift",
                "sha256": "9ac1380db42b2f23a16e204fd9dd017ba92d20edf301fe271d448ed8ebb1a734"
            },
            {
                "path": "Modules/PinkhaAnyRuntime/Package.swift",
                "sha256": "3b5eadcb4eac681423a96f2ebaf28509df65aca1e05e71051fede36baea8480e"
            },
            {
                "path": "Modules/ProtobufMessages/Sources/PinkhaAnyEmbeddedBridge.swift",
                "sha256": "93ddf5f6330f1aefc3fb509f67aa3508668a1e99ea8b289ca9e25adc3f143f2c"
            }
        ],
        "sourceBindingsVersion": "complete-rich-v1-source-bindings-v2",
        "sourceBindingsCompatibility": "Exact current shared bridge source; its nine-input ABI remains conditional and undefined by this selector. The historical sevenfa native artifact/profile and active eight-input entry are unchanged. No runtime/UI qualification is transferred."
    }
}
MODULE = "PinkhaAnyOriginalEditor"
HOST = MODULE + "Probe"
TESTS = MODULE + "Tests"
HEART_COMPONENT_TEST_SOURCE = "AnytypeTests/ManagedOriginalEditor/HeartOriginalTableEditorTests.swift"

class OpenStep:
    """Small strict reader for the existing text PBX property list."""
    def __init__(self, text: str):
        self.text, self.i = text, 0

    def skip(self):
        while self.i < len(self.text):
            if self.text[self.i].isspace():
                self.i += 1
            elif self.text.startswith("//", self.i):
                end = self.text.find("\n", self.i)
                self.i = len(self.text) if end < 0 else end
            elif self.text.startswith("/*", self.i):
                end = self.text.find("*/", self.i + 2)
                if end < 0:
                    raise ValueError("unterminated PBX comment")
                self.i = end + 2
            else:
                return

    def token(self):
        self.skip()
        if self.i >= len(self.text):
            raise ValueError("unexpected PBX EOF")
        c = self.text[self.i]
        self.i += 1
        if c in "{}()=;,":
            return c
        if c == '"':
            result = []
            while self.i < len(self.text):
                c = self.text[self.i]
                self.i += 1
                if c == '"':
                    return "".join(result)
                if c == "\\":
                    if self.i >= len(self.text):
                        raise ValueError("unterminated PBX escape")
                    c = self.text[self.i]
                    self.i += 1
                    c = {"n": "\n", "r": "\r", "t": "\t"}.get(c, c)
                result.append(c)
            raise ValueError("unterminated PBX string")
        start = self.i - 1
        while self.i < len(self.text) and not self.text[self.i].isspace() and self.text[self.i] not in '{}()=;,"':
            self.i += 1
        return self.text[start:self.i]

    def value(self, token):
        if token == "{":
            result = {}
            while True:
                key = self.token()
                if key == "}":
                    return result
                if key in result or self.token() != "=":
                    raise ValueError("duplicate key or invalid PBX assignment")
                result[key] = self.value(self.token())
                if self.token() != ";":
                    raise ValueError("missing PBX semicolon")
        if token == "(":
            result = []
            while True:
                self.skip()
                if self.text[self.i:self.i+1] == ")":
                    self.i += 1
                    return result
                result.append(self.value(self.token()))
                separator = self.token()
                if separator == ")":
                    return result
                if separator != ",":
                    raise ValueError("missing PBX array comma")
        return token

    def parse(self):
        result = self.value(self.token())
        self.skip()
        if self.i != len(self.text):
            raise ValueError("unexpected PBX suffix")
        return result

def render(value, level=0):
    indent = "\t" * level
    if isinstance(value, dict):
        return "{\n" + "".join(
            "\t" * (level + 1) + json.dumps(k, ensure_ascii=False) + " = " +
            render(v, level + 1) + ";\n" for k, v in value.items()
        ) + indent + "}"
    if isinstance(value, list):
        return "(\n" + "".join("\t" * (level + 1) + render(v, level + 1) + ",\n" for v in value) + indent + ")"
    if not isinstance(value, str):
        raise ValueError("PBX scalar must retain original string semantics")
    return json.dumps(value, ensure_ascii=False)

def sha(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--repo", type=Path, required=True)
    parser.add_argument("--source-commit", required=True)
    parser.add_argument("--project-name", default=MODULE)
    parser.add_argument("--test-source", action="append", default=[])
    args = parser.parse_args()
    repo = args.repo.resolve()
    if not re.fullmatch(r"[a-f0-9]{40}", args.source_commit):
        raise SystemExit("an exact immutable source commit is required")
    if not re.fullmatch(r"[A-Za-z0-9_-]+", args.project_name) or args.project_name == "Anytype":
        raise SystemExit("choose a distinct generated project basename")
    selector = os.environ.get("PINKHA_ANY_NATIVE_ARTIFACT")
    if selector not in NATIVE_PROFILES:
        raise SystemExit("an explicit qualified managed artifact selector is required")
    complete_native_opt_in = os.environ.get("PINKHA_MANAGED_COMPLETE_EDITOR_NATIVE_ACCEPTANCE")
    rich_native_opt_in = os.environ.get("PINKHA_MANAGED_COMPLETE_RICH_EDITOR_NATIVE_ACCEPTANCE")
    if complete_native_opt_in not in (None, "0", "1"):
        raise SystemExit("PINKHA_MANAGED_COMPLETE_EDITOR_NATIVE_ACCEPTANCE must be absent, 0, or 1")
    if rich_native_opt_in not in (None, "0", "1"):
        raise SystemExit("PINKHA_MANAGED_COMPLETE_RICH_EDITOR_NATIVE_ACCEPTANCE must be absent, 0, or 1")
    rich_native_acceptance = rich_native_opt_in == "1"
    complete_native_acceptance = complete_native_opt_in == "1" or rich_native_acceptance
    if rich_native_acceptance and selector != "verified-unified-managed-complete-rich-v1":
        raise SystemExit("rich editor native acceptance requires the exact managed rich artifact")
    if complete_native_acceptance and selector != "verified-unified-managed-complete-v1" and not rich_native_acceptance:
        raise SystemExit("complete editor native acceptance requires its exact artifact or explicit rich fixture")
    if complete_native_acceptance and "AnytypeTests/ManagedOriginalEditor/ManagedAnyCompleteNativeEditorTests.swift" not in args.test_source:
        raise SystemExit("complete editor native acceptance requires its explicit original UIKit test source")
    # The original explicit test-source option also identifies this bounded
    # component-only graph. It does not enable a native acceptance fixture.
    heart_component_tests = HEART_COMPONENT_TEST_SOURCE in args.test_source
    if heart_component_tests:
        if args.test_source != [HEART_COMPONENT_TEST_SOURCE]:
            raise SystemExit("Heart component generation requires only its explicit original test source")
        if selector != "verified-unified-managed-complete-rich-v1":
            raise SystemExit("Heart component generation requires the exact retained rich artifact selector")
        if complete_native_acceptance:
            raise SystemExit("Heart component generation cannot enable native acceptance fixtures")
    native_profile = dict(NATIVE_PROFILES[selector])
    def git(*arguments):
        result = subprocess.run(["git", "-C", str(repo), *arguments],
                                capture_output=True)
        if result.returncode:
            raise SystemExit("source verification failed: git " +
                             " ".join(arguments[:2]) + ": " +
                             result.stderr.decode("utf-8", errors="replace")[-800:])
        return result.stdout
    if Path(git("rev-parse", "--show-toplevel").decode().strip()).resolve() != repo:
        raise SystemExit("generate from the actual isolated repository root")
    actual_head = git("rev-parse", "HEAD").decode().strip()
    if actual_head != args.source_commit:
        raise SystemExit("source commit differs from the actual checkout HEAD")
    git("diff", "--quiet", "HEAD", "--")
    # New untracked renderer source would otherwise enter a synchronized group.
    unexpected_sources = git("ls-files", "--others", "--exclude-standard", "--",
                             "Anytype/Sources",
                             "Tools/ManagedDocuments/OriginalRenderer/ProbeHost")
    if unexpected_sources.strip():
        raise SystemExit("commit the original-renderer/probe source before generation")
    verified_inputs = []
    def tracked_bytes(path):
        relative = path.relative_to(repo).as_posix()
        data = path.read_bytes()
        if git("show", "HEAD:" + relative) != data:
            raise SystemExit("declared source differs from HEAD: " + relative)
        verified_inputs.append({"path": relative, "bytes": len(data),
                                "sha256": sha(data)})
        return data
    if complete_native_acceptance:
        for path in (
            "Modules/PinkhaAnyHost/Package.swift",
            "Modules/PinkhaAnyHost/Sources/PinkhaAnyHost/AnyManagedCompleteNativeAcceptance.swift",
            "Modules/PinkhaAnyHost/Sources/PinkhaAnyHost/AnyStructuralDocumentStore.swift",
            "Modules/PinkhaAnyHost/Sources/PinkhaAnyHost/AnyStructuralEditorContract.swift",
            "Anytype/Sources/PresentationLayer/TextEditor/Managed/ManagedAnyCompleteNativeAcceptance.swift",
            "Anytype/Sources/PresentationLayer/TextEditor/Managed/ManagedAnyCompleteOperationProvider.swift",
            "Anytype/Sources/Models/Documents/Managed/ManagedAnyCompleteDocument.swift",
            "Anytype/Sources/PresentationLayer/TextEditor/Managed/AnyManagedCompleteOriginalEditorMount.swift",
        ):
            tracked_bytes(repo / path)
    if rich_native_acceptance:
        for path in (
            "Modules/PinkhaAnyHost/Sources/PinkhaAnyHost/AnyManagedCompleteRichNativeAcceptance.swift",
            "Modules/PinkhaAnyHost/Sources/PinkhaAnyHost/AnyStructuralRichRead.swift",
            "Modules/PinkhaAnyHost/Sources/PinkhaAnyHost/AnyStructuralRichOperation.swift",
            "Anytype/Sources/Models/Documents/Managed/ManagedAnyCompleteRichInput.swift",
        ):
            tracked_bytes(repo / path)
    # A source-v1 artifact is a separate profile, never an alias for the retained
    # creation-v2 binary. This checks source declarations only; the Apple owner
    # must still verify the exact native artifact and linked runtime separately.
    profile_bytes = tracked_bytes(repo / native_profile["profilePath"])
    profile_text = profile_bytes.decode("utf-8")
    expected_declarations = (
        "#if " + native_profile["compilationCondition"],
        "public enum " + native_profile["profileType"] + " {",
        'public static let anyCommit = "' + native_profile["nativeSourceCommit"] + '"',
        'public static let sourceManifestSHA256 = "' +
            native_profile["nativeSourceManifestSHA256"] + '"',
    )
    if any(declaration not in profile_text for declaration in expected_declarations):
        raise SystemExit("selected native profile source differs from the frozen contract")
    # The complete profile binds the reviewed single-Lib owner and eight-input
    # bridge source. This verifies source only, not an installed native binary.
    if "sourceBindings" in native_profile:
        if sha(profile_bytes) != native_profile["expectedProfileSHA256"]:
            raise SystemExit("selected native profile body differs from the frozen contract")
        actual_bindings = []
        for binding in native_profile["sourceBindings"]:
            actual_sha = sha(tracked_bytes(repo / binding["path"]))
            if actual_sha != binding["sha256"]:
                raise SystemExit("selected native profile binding differs: " + binding["path"])
            actual_bindings.append({"path": binding["path"], "sha256": actual_sha})
        native_profile["actualSourceBindings"] = actual_bindings
    native_profile["profileSHA256"] = sha(profile_bytes)
    native_profile["artifactAndRuntimeAcceptance"] = "NOT_VERIFIED_BY_GENERATOR"
    original = repo / "Anytype.xcodeproj/project.pbxproj"
    raw = tracked_bytes(original)
    project = OpenStep(raw.decode("utf-8")).parse()
    unchanged_original = copy.deepcopy(project)
    objects = project["objects"]
    root = objects[project["rootObject"]]
    apps = [(key, value) for key, value in objects.items()
            if value.get("isa") == "PBXNativeTarget" and value.get("name") == "Anytype"]
    if len(apps) != 1:
        raise SystemExit("expected the one current original Anytype application target")
    app_id, app = apps[0]
    original_objects = copy.deepcopy(objects)
    additions = {}
    def add(label, value):
        key = sha(("pro02.current-original-framework/v1\0" + label).encode())[:24].upper()
        if key in objects:
            raise ValueError("generated object collision: " + label)
        objects[key] = value
        additions[label] = key
        return key

    framework_id = sha(b"pro02.current-original-framework/v1\0framework-target")[:24].upper()
    host_id = sha(b"pro02.current-original-framework/v1\0host-target")[:24].upper()
    tests_id = sha(b"pro02.current-original-framework/v1\0test-target")[:24].upper()
    excluded_app_resources = []
    def clone_phase(old_id, label, exclude_app_resources=False):
        phase = copy.deepcopy(objects[old_id])
        phase["files"] = []
        for old_file in objects[old_id].get("files", []):
            build = copy.deepcopy(objects[old_file])
            ref = objects.get(build.get("fileRef"), {})
            path = ref.get("path", ref.get("name", ""))
            if exclude_app_resources and (path == "AppIcon.icon" or path == "InfoPlist.strings"):
                excluded_app_resources.append(path)
                continue
            phase["files"].append(add(label + "-file-" + old_file, build))
        return add(label, phase)

    phases = {}
    for old_id in app["buildPhases"]:
        kind = objects[old_id]["isa"]
        if kind in ("PBXSourcesBuildPhase", "PBXFrameworksBuildPhase", "PBXResourcesBuildPhase"):
            if kind in phases:
                raise ValueError("unexpected duplicate original build phase")
            phases[kind] = clone_phase(old_id, "framework-" + kind, kind == "PBXResourcesBuildPhase")
    if len(phases) != 3:
        raise ValueError("missing original source/framework/resource phase")
    products = copy.deepcopy(app["packageProductDependencies"])

    def product(name, relative_path=None):
        found = [key for key, value in objects.items()
                 if value.get("isa") == "XCSwiftPackageProductDependency" and value.get("productName") == name]
        if found:
            return found[0]
        if not relative_path:
            raise ValueError("original package product missing: " + name)
        package = add("package-" + name, {"isa": "XCLocalSwiftPackageReference", "relativePath": relative_path})
        root["packageReferences"].append(package)
        return add("product-" + name, {"isa": "XCSwiftPackageProductDependency", "package": package, "productName": name})

    for name, path in (("PinkhaAnyNative", "Modules/PinkhaAnyNative"),
                       ("UnifiedDocumentsSDK", "Modules/UnifiedDocumentsSDK")):
        key = product(name, path)
        if key not in products:
            products.append(key)
            objects[phases["PBXFrameworksBuildPhase"]]["files"].append(
                add("framework-link-" + name, {"isa": "PBXBuildFile", "productRef": key}))
    source_groups = [key for key in app["fileSystemSynchronizedGroups"]
                     if objects[key].get("path") == "Sources"]
    if len(source_groups) != 1:
        raise ValueError("expected original filesystem-synchronized Sources group")
    source_group = objects[source_groups[0]]
    excluded_entry = "ApplicationLayer/AppScene.swift"
    if not (repo / "Anytype/Sources" / excluded_entry).is_file():
        raise SystemExit("original sole @main source is unavailable")
    entry = tracked_bytes(repo / "Anytype/Sources" / excluded_entry).decode("utf-8")
    if "@main" not in entry or "@UIApplicationDelegateAdaptor(AppDelegate.self)" not in entry:
        raise SystemExit("original application entry changed; review extraction")
    exception = add("framework-no-app-entry", {
        "isa": "PBXFileSystemSynchronizedBuildFileExceptionSet",
        "membershipExceptions": [excluded_entry], "target": framework_id})
    source_group.setdefault("exceptions", []).append(exception)

    # The inert probe has its own explicit scene manifest. UIKit supplies the
    # real UIWindowScene; the probe never constructs a session or native owner.
    probe_entitlements_path = "NativeApp/TestHost/NativeTestHost.entitlements"
    probe_entitlements_bytes = tracked_bytes(repo / probe_entitlements_path)
    private_identity = "$(AppIdentifierPrefix)$(PRODUCT_BUNDLE_IDENTIFIER)"
    if plistlib.loads(probe_entitlements_bytes) != {
        "application-identifier": private_identity,
        "keychain-access-groups": [private_identity],
    }:
        raise SystemExit("original private test-host entitlements changed; review signing")
    native_info_path = "NativeApp/Info.plist"
    native_info_bytes = tracked_bytes(repo / native_info_path)
    native_ats = plistlib.loads(native_info_bytes).get("NSAppTransportSecurity")
    if native_ats != {"NSExceptionDomains": {
        "127.0.0.1": {"NSExceptionAllowsInsecureHTTPLoads": True}
    }}:
        raise SystemExit("original literal loopback transport policy changed; review host")
    probe_info_path = args.project_name + ".xcodeproj/ProbeHost-Info.plist"
    probe_info = {
        "CFBundleExecutable": "$(EXECUTABLE_NAME)",
        "CFBundleIdentifier": "$(PRODUCT_BUNDLE_IDENTIFIER)",
        "CFBundleInfoDictionaryVersion": "6.0",
        "CFBundleName": "$(PRODUCT_NAME)",
        "CFBundlePackageType": "APPL",
        "CFBundleShortVersionString": "1.0",
        "CFBundleVersion": "1",
        "LSRequiresIPhoneOS": True,
        "UILaunchScreen": {},
        "UIApplicationSupportsIndirectInputEvents": True,
        "NSAppTransportSecurity": copy.deepcopy(native_ats),
        "UIApplicationSceneManifest": {
            "UIApplicationSupportsMultipleScenes": False,
            "UISceneConfigurations": {
                "UIWindowSceneSessionRoleApplication": [{
                    "UISceneConfigurationName": "PRO02 Original Editor Probe",
                    "UISceneClassName": "UIWindowScene",
                    "UISceneDelegateClassName":
                        "$(PRODUCT_MODULE_NAME).PreparedEditorProbeSceneDelegate",
                }],
            },
        },
    }
    probe_info_bytes = plistlib.dumps(probe_info, fmt=plistlib.FMT_XML)
    if plistlib.loads(probe_info_bytes) != probe_info:
        raise AssertionError("probe Info.plist did not round-trip")

    configurations = objects[app["buildConfigurationList"]]["buildConfigurations"]
    def config_list(label, kind):
        ids = []
        for old in configurations:
            config = copy.deepcopy(objects[old])
            settings = config["buildSettings"]
            for key in list(settings):
                if key.startswith(("CODE_SIGN", "PROVISIONING_PROFILE", "GOOGLE_SERVICE", "ASSETCATALOG_COMPILER_APPICON")) or key in {
                    "INFOPLIST_FILE", "DEVELOPMENT_ASSET_PATHS", "DEVELOPMENT_TEAM",
                    "BUILD_APP_URL_SCHEME", "BUNDLE_NAME", "SENTRY_ENV"
                }:
                    del settings[key]
            debug = config["name"].startswith("Debug")
            settings.update({
                "PRODUCT_NAME": MODULE if kind == "framework" else HOST if kind == "host" else TESTS,
                "PRODUCT_MODULE_NAME": MODULE if kind == "framework" else HOST if kind == "host" else TESTS,
                "PRODUCT_BUNDLE_IDENTIFIER": "org.notebook.pro02." + (MODULE if kind == "framework" else HOST if kind == "host" else TESTS),
                "CODE_SIGNING_ALLOWED": "NO", "CODE_SIGNING_REQUIRED": "NO",
                "GENERATE_INFOPLIST_FILE": "YES", "SKIP_INSTALL": "YES",
                "SWIFT_ACTIVE_COMPILATION_CONDITIONS": ("DEBUG " if debug else "") + "PINKHA_PREPARED_EDITOR_SDK PINKHA_MANAGED_ORIGINAL_EDITOR",
                "ENABLE_TESTABILITY": "YES" if debug else "NO",
                "ENABLE_PREVIEWS": "NO",
                # The original native module is built with Swift C++ interoperability.
                # Its derived framework and importing probe/tests must match that mode.
                "SWIFT_OBJC_INTEROP_MODE": "objcxx",
                "FRAMEWORK_SEARCH_PATHS": ["$(inherited)", "$(BUILT_PRODUCTS_DIR)"],
                "LD_RUNPATH_SEARCH_PATHS": ["$(inherited)", "@executable_path/Frameworks", "@loader_path/Frameworks"],
            })
            if heart_component_tests and debug and kind in {"framework", "test"}:
                # Match the read-source condition already selected in the
                # original Protobuf package, without adding a generated ABI.
                settings["SWIFT_ACTIVE_COMPILATION_CONDITIONS"] += " PINKHA_NATIVE_T2_AUTHORIZED_READ_V1"
            if complete_native_acceptance and debug and kind in {"framework", "test"}:
                settings["SWIFT_ACTIVE_COMPILATION_CONDITIONS"] += " PINKHA_MANAGED_COMPLETE_EDITOR_NATIVE_ACCEPTANCE"
            if rich_native_acceptance and debug and kind in {"framework", "test"}:
                settings["SWIFT_ACTIVE_COMPILATION_CONDITIONS"] += " PINKHA_MANAGED_COMPLETE_RICH_EDITOR_NATIVE_ACCEPTANCE"
            if kind == "framework":
                settings.update({"MACH_O_TYPE": "mh_dylib", "DEFINES_MODULE": "YES",
                                 "SKIP_INSTALL": "NO", "BUILD_LIBRARY_FOR_DISTRIBUTION": "NO",
                                 "DYLIB_INSTALL_NAME_BASE": "@rpath"})
            if kind == "host":
                settings.update({
                    "GENERATE_INFOPLIST_FILE": "NO", "INFOPLIST_FILE": probe_info_path,
                    # The original native credential provider requires a sealed
                    # host with its own private Keychain identity. Only this
                    # simulator probe requests normal Xcode ad-hoc signing.
                    "CODE_SIGNING_ALLOWED[sdk=iphonesimulator*]": "YES",
                    "CODE_SIGNING_REQUIRED[sdk=iphonesimulator*]": "YES",
                    "CODE_SIGN_IDENTITY[sdk=iphonesimulator*]": "-",
                    "CODE_SIGN_STYLE": "Automatic",
                    "CODE_SIGN_ENTITLEMENTS[sdk=iphonesimulator*]": probe_entitlements_path,
                    "CODE_SIGN_INJECT_BASE_ENTITLEMENTS": "YES",
                })
            if kind == "test":
                settings.update({"TEST_HOST": "$(BUILT_PRODUCTS_DIR)/" + HOST + ".app/" + HOST,
                                 "BUNDLE_LOADER": "$(TEST_HOST)", "ENABLE_TESTING_SEARCH_PATHS": "YES"})
            ids.append(add(label + "-config-" + config["name"], config))
        return add(label + "-configurations", {"isa": "XCConfigurationList", "buildConfigurations": ids,
                    "defaultConfigurationIsVisible": "0", "defaultConfigurationName": "Debug"})

    framework_product = add("framework-product", {"isa": "PBXFileReference",
        "explicitFileType": "wrapper.framework", "includeInIndex": "0",
        "path": MODULE + ".framework", "sourceTree": "BUILT_PRODUCTS_DIR"})
    new_framework = copy.deepcopy(app)
    new_framework.update({"name": MODULE, "productName": MODULE,
        "productReference": framework_product, "productType": "com.apple.product-type.framework",
        "buildConfigurationList": config_list("framework", "framework"),
        "buildPhases": list(phases.values()), "dependencies": [],
        "packageProductDependencies": products})
    if add("framework-target", new_framework) != framework_id:
        raise AssertionError("framework target identity")
    probe_path = "Tools/ManagedDocuments/OriginalRenderer/ProbeHost/ProbeAppDelegate.swift"
    probe_bytes = tracked_bytes(repo / probe_path)
    if b"AppConfigurator" in probe_bytes or b"import Services" in probe_bytes:
        raise ValueError("probe must stay independent of original application bootstrap")

    def file_ref(label, path):
        return add(label, {"isa": "PBXFileReference", "lastKnownFileType": "sourcecode.swift",
                           "path": path, "sourceTree": "SOURCE_ROOT"})
    def phase(label, kind, files):
        return add(label, {"isa": kind, "buildActionMask": "2147483647", "files": files,
                           "runOnlyForDeploymentPostprocessing": "0"})
    def dependency(label, target):
        return add(label, {"isa": "PBXTargetDependency", "target": target})
    probe_ref = file_ref("probe-source", probe_path)
    host_source = add("probe-build-file", {"isa": "PBXBuildFile", "fileRef": probe_ref})
    host_link = add("probe-framework-link", {"isa": "PBXBuildFile", "fileRef": framework_product})
    host_embed = add("probe-framework-embed", {"isa": "PBXBuildFile", "fileRef": framework_product,
                                             "settings": {"ATTRIBUTES": ["CodeSignOnCopy", "RemoveHeadersOnCopy"]}})
    embed_files = [host_embed]
    for old_phase in app["buildPhases"]:
        original_phase = objects[old_phase]
        if original_phase.get("isa") == "PBXCopyFilesBuildPhase" and original_phase.get("name") == "Embed Frameworks":
            for old_file in original_phase["files"]:
                embed_files.append(add("probe-original-dynamic-" + old_file, copy.deepcopy(objects[old_file])))
    embed_phase = add("probe-embed", {"isa": "PBXCopyFilesBuildPhase", "buildActionMask": "2147483647",
        "dstPath": "", "dstSubfolderSpec": "10", "files": embed_files,
        "name": "Embed coherent original frameworks", "runOnlyForDeploymentPostprocessing": "0"})
    host_product = add("host-product", {"isa": "PBXFileReference", "explicitFileType": "wrapper.application",
        "includeInIndex": "0", "path": HOST + ".app", "sourceTree": "BUILT_PRODUCTS_DIR"})
    new_host = {"isa": "PBXNativeTarget", "name": HOST, "productName": HOST,
        "productReference": host_product, "productType": "com.apple.product-type.application",
        "buildConfigurationList": config_list("host", "host"), "buildRules": [],
        "dependencies": [dependency("host-framework-dependency", framework_id)],
        "buildPhases": [phase("host-sources", "PBXSourcesBuildPhase", [host_source]),
                        phase("host-frameworks", "PBXFrameworksBuildPhase", [host_link]),
                        phase("host-resources", "PBXResourcesBuildPhase", []), embed_phase],
        "packageProductDependencies": []}
    if add("host-target", new_host) != host_id:
        raise AssertionError("host target identity")

    test_sources, test_refs, test_files = [], [], []
    for path in args.test_source:
        source = (repo / path).resolve()
        source.relative_to(repo)
        data = tracked_bytes(source)
        if b"import Anytype\n" in data or b"import PinkhaAnyOriginalEditor" not in data:
            raise ValueError("tests must explicitly import the new original renderer module: " + path)
        ref = file_ref("test-source-" + path, path)
        test_refs.append(ref)
        test_files.append(add("test-build-" + path, {"isa": "PBXBuildFile", "fileRef": ref}))
        test_sources.append({"path": path, "bytes": len(data), "sha256": sha(data)})
    test_product = None
    if test_files:
        test_product = add("test-product", {"isa": "PBXFileReference", "explicitFileType": "wrapper.cfbundle",
            "includeInIndex": "0", "path": TESTS + ".xctest", "sourceTree": "BUILT_PRODUCTS_DIR"})
        test_link = add("test-framework-link", {"isa": "PBXBuildFile", "fileRef": framework_product})
        new_tests = {"isa": "PBXNativeTarget", "name": TESTS, "productName": TESTS,
            "productReference": test_product, "productType": "com.apple.product-type.bundle.unit-test",
            "buildConfigurationList": config_list("test", "test"), "buildRules": [],
            "dependencies": [dependency("tests-host-dependency", host_id), dependency("tests-framework-dependency", framework_id)],
            "buildPhases": [phase("test-sources", "PBXSourcesBuildPhase", test_files),
                            phase("test-frameworks", "PBXFrameworksBuildPhase", [test_link]),
                            phase("test-resources", "PBXResourcesBuildPhase", [])],
            "packageProductDependencies": products}
        if add("test-target", new_tests) != tests_id:
            raise AssertionError("test target identity")
    root["targets"] = [framework_id, host_id] + ([tests_id] if test_files else [])
    root["attributes"]["TargetAttributes"] = {
        framework_id: {"CreatedOnToolsVersion": "27.0"},
        host_id: {"CreatedOnToolsVersion": "27.0"},
        **({tests_id: {"CreatedOnToolsVersion": "27.0", "TestTargetID": host_id}} if test_files else {})}
    objects[root["productRefGroup"]]["children"] = [framework_product, host_product] + ([test_product] if test_product else [])
    objects[root["mainGroup"]]["children"].extend([probe_ref, *test_refs])
    output = repo / (args.project_name + ".xcodeproj")
    manifest_path = output / "pro02-input.json"
    if output.exists():
        old = json.loads(manifest_path.read_text())
        if old.get("schema") != "pro02.current-original-framework-project/1":
            raise SystemExit("refusing to replace a project not generated by this tool")
    else:
        output.mkdir()
    generated = ("// !$*UTF8*$!\n" + render(project) + "\n").encode()
    if OpenStep(generated.decode()).parse() != project:
        raise AssertionError("generated PBX did not round-trip")
    # Only the derived graph is changed. Original targets and their build settings
    # remain bit-for-bit objects; source-group membership gets one new exception.
    allowed_original_changes = {project["rootObject"], root["productRefGroup"], root["mainGroup"], source_groups[0]}
    for key, value in original_objects.items():
        if key not in allowed_original_changes and objects[key] != value:
            raise AssertionError("unexpected original graph edit: " + key)
    (output / "project.pbxproj").write_bytes(generated)
    (repo / probe_info_path).write_bytes(probe_info_bytes)
    workspace = output / "project.xcworkspace"
    workspace.mkdir(exist_ok=True)
    (workspace / "contents.xcworkspacedata").write_text('<?xml version="1.0" encoding="UTF-8"?><Workspace version="1.0"><FileRef location="self:"/></Workspace>\n')
    resolved = repo / "Anytype.xcodeproj/project.xcworkspace/xcshareddata/swiftpm/Package.resolved"
    resolved_record = None
    if resolved.is_file():
        target = workspace / "xcshareddata/swiftpm/Package.resolved"
        target.parent.mkdir(parents=True, exist_ok=True)
        resolved_bytes = tracked_bytes(resolved)
        target.write_bytes(resolved_bytes)
        resolved_record = {"original": str(resolved.relative_to(repo)), "sha256": sha(resolved_bytes)}
    schemes = output / "xcshareddata/xcschemes"
    schemes.mkdir(parents=True, exist_ok=True)
    scheme = ET.Element("Scheme", LastUpgradeVersion="2700", version="1.7")
    build = ET.SubElement(scheme, "BuildAction", parallelizeBuildables="YES", buildImplicitDependencies="YES")
    entries = ET.SubElement(build, "BuildActionEntries")
    def buildable(parent, target, name, product_name):
        return ET.SubElement(parent, "BuildableReference", BuildableIdentifier="primary",
            BlueprintIdentifier=target, BuildableName=product_name, BlueprintName=name,
            ReferencedContainer="container:" + output.name)
    for target, name, ext in [(framework_id, MODULE, ".framework"), (host_id, HOST, ".app")] + ([(tests_id, TESTS, ".xctest")] if test_files else []):
        item = ET.SubElement(entries, "BuildActionEntry", buildForTesting="YES",
                            buildForRunning="YES" if target == host_id else "NO",
                            buildForProfiling="NO", buildForArchiving="YES" if target == framework_id else "NO",
                            buildForAnalyzing="YES")
        buildable(item, target, name, name + ext)
    action = ET.SubElement(scheme, "TestAction", buildConfiguration="Debug", selectedDebuggerIdentifier="Xcode.DebuggerFoundation.Debugger.LLDB",
                           selectedLauncherIdentifier="Xcode.IDEFoundation.Launcher.LLDB", shouldUseLaunchSchemeArgsEnv="YES")
    testables = ET.SubElement(action, "Testables")
    if test_files:
        item = ET.SubElement(testables, "TestableReference", skipped="NO")
        buildable(item, tests_id, TESTS, TESTS + ".xctest")
    launch = ET.SubElement(scheme, "LaunchAction", buildConfiguration="Debug", selectedDebuggerIdentifier="Xcode.DebuggerFoundation.Debugger.LLDB",
                           selectedLauncherIdentifier="Xcode.IDEFoundation.Launcher.LLDB", launchStyle="0", useCustomWorkingDirectory="NO",
                           ignoresPersistentStateOnLaunch="NO", debugDocumentVersioning="YES", allowLocationSimulation="NO")
    runnable = ET.SubElement(launch, "BuildableProductRunnable", runnableDebuggingMode="0")
    buildable(runnable, host_id, HOST, HOST + ".app")
    ET.indent(scheme)
    scheme_bytes = ET.tostring(scheme, encoding="utf-8", xml_declaration=True) + b"\n"
    (schemes / (MODULE + ".xcscheme")).write_bytes(scheme_bytes)
    manifest = {
        "schema": "pro02.current-original-framework-project/1", "sourceCommit": actual_head,
        "sourceCommitVerifiedAgainstGitHEAD": True, "trackedWorktreeClean": True,
        "declaredInputFiles": verified_inputs, "completeExportClosureVerified": False,
        "sourceProject": str(original.relative_to(repo)), "sourceProjectSHA256": sha(raw),
        "generatedProject": output.name, "generatedProjectSHA256": sha(generated),
        "generatorSHA256": sha(Path(__file__).read_bytes()),
        "module": MODULE, "frameworkTarget": framework_id, "probeTarget": host_id,
        "testTarget": tests_id if test_files else None, "testSources": test_sources,
        "derivedSwiftInteroperability": {"mode": "objcxx",
            "targets": [MODULE, HOST] + ([TESTS] if test_files else [])},
        "schemeSHA256": sha(scheme_bytes), "resolvedInput": resolved_record,
        "requiredEnvironment": {"PINKHA_ANY_NATIVE_ARTIFACT": selector,
            **({"PINKHA_MANAGED_COMPLETE_EDITOR_NATIVE_ACCEPTANCE": "1"}
               if complete_native_acceptance else {}),
            **({"PINKHA_MANAGED_COMPLETE_RICH_EDITOR_NATIVE_ACCEPTANCE": "1"}
               if rich_native_acceptance else {})},
        "selectedNativeProfile": native_profile,
        **({"heartComponentCompilation": {
            "testSource": HEART_COMPONENT_TEST_SOURCE,
            "configuration": "Debug",
            "targets": [MODULE, TESTS],
            "addedSourceCondition": "PINKHA_NATIVE_T2_AUTHORIZED_READ_V1",
            "nativeAcceptanceFixturesEnabled": False,
            "componentBuildAndTests": "NOT_VERIFIED_BY_GENERATOR",
            "writerAndRecoveryABI": "NOT_VERIFIED_BY_GENERATOR",
        }} if heart_component_tests else {}),
        "excludedOriginalEntry": "Anytype/Sources/" + excluded_entry,
        "excludedApplicationResources": excluded_app_resources,
        "probeSource": {"path": probe_path, "sha256": sha(probe_bytes)},
        "probeInfoPlist": {"path": probe_info_path, "sha256": sha(probe_info_bytes),
            "sceneLifecycle": "UIKit-provided UIWindowScene",
            "sceneConfigurationName": "PRO02 Original Editor Probe",
            "sceneDelegateClass": HOST + ".PreparedEditorProbeSceneDelegate"},
        "probeSigning": {
            "requestedSDK": "iphonesimulator", "requestedIdentity": "-",
            "entitlementsSource": probe_entitlements_path,
            "entitlementsSHA256": sha(probe_entitlements_bytes),
            "privateIdentityTemplate": private_identity,
            "actualSignatureAcceptance": "NOT_VERIFIED_BY_GENERATOR",
        },
        "probeLoopbackTransport": {
            "source": native_info_path, "sourceSHA256": sha(native_info_bytes),
            "onlyHTTPException": "127.0.0.1", "arbitraryLoadsAllowed": False,
        },
        "sourceMembership": "original current filesystem-synchronized Sources minus sole application entry",
        "packageProducts": sorted({objects[key]["productName"] for key in products}),
        "originalApplicationEntryIncluded": False,
        "originalApplicationBootstrapSourceCompiled": True,
        "probeInvokesOriginalApplicationBootstrap": False,
        "newNativeBinaryCreated": False,
        "sourceBuildAccepted": False, "originalRendererUIAccepted": False,
        "distributionABIQualified": False,
    }
    manifest_path.write_text(json.dumps(manifest, ensure_ascii=False, indent=2) + "\n")
    if original.read_bytes() != raw or OpenStep(raw.decode()).parse() != unchanged_original:
        raise AssertionError("original application project changed")
    print(json.dumps({"project": str(output), "module": MODULE, "frameworkTarget": framework_id,
                      "testSources": len(test_sources), "manifestSHA256": sha(manifest_path.read_bytes()),
                      "originalProjectUnchanged": True, "nativeBuildStarted": False}))

if __name__ == "__main__":
    main()
