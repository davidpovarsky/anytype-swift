#!/usr/bin/env python3
"""Inactive Application-v1 input seam for the existing OwnerRelease runner.

No installer, generator, archive, signer, upload or alternative process owner is
implemented here. The runner still owns every command. Original Common product
admission and ApplicationInputs.checkouts are called with explicit Release roles.
"""
from __future__ import annotations

import copy
import hashlib
import json
from pathlib import Path
import re
import stat
import types

MIB = 1024 ** 2
GIB = 1024 ** 3
PURPOSE = "release-archive-input"
SCOPE = {"lanes": [], "laneScope": {}, "methods": 0, "cases": 0}
PREFIX = "Tools/PinkhaDualEngineRuntime/hosted_application_components/"
CONTEXT = (16846, "219ecd15c9fa940833717284152e036f11150f38164659df5b4000bc384f9e31",
           "28e12f0e3e6abda3e6f280be1bebafeaab3b4198")
COMMON = (9351, "83ca44cb65049699bbfc01705c1aeac4513395a488e184f74231ded1a2e89173",
          "64ab040622c7579a1caf87e244b5dc8a33bc9ac7")
MANIFEST = (109914, "52cd264d93d3fbc8cc35b43c2b900a69c479f0c7feb898e2a9eb5937774d7962",
            "6c063e168b15f96cf0c656c095c447e7b9f3a857")
HELPER = (51709, "f005662be106c377b2c28df25854b45469fb52226b04b4ea9339d905c315cf74",
          "d82f216013eabf51c275fa38e5ecde51e914f0c3")
BUILDER = (87363, "e11d86e69b302acbe798190ae9437e9cdf3aeaaa4721681ed1898673c0d9d6b8",
           "6dfcc96ff0ceeb2650a96f664fd60695f04e81c9")
APPLICATION = (61434, "3cadd42d641da7aff1d4fd714a69f9f9da93d7d9a997bc50e1b5018124e1f4aa",
               "9612e8076847075914d1ba6332e3f8afff5680b0")
STAGE = (7366, "ccbe7947e1361590693f242a3d2b9fed5ba0e77b589f153bdb3502389591b7aa",
         "db690e00c67ff5a4275223c3de84f25710710cfd")
TOOLCHAIN = {
    "developerDir": "/Applications/Xcode_27.2.app/Contents/Developer",
    "xcodeVersion": "Xcode 27.2\nBuild version 27B52\n",
    "swiftVersion": "swift-driver version: 1.168.6 Apple Swift version 6.4.2 (swiftlang-6.4.2.1.9 clang-2100.4.1.1)\nTarget: arm64-apple-macosx27.0.0\n",
    "sdkSelector": "iphoneos",
}
CONTEXT_IMPORT = "from context import require, physical, stable, sha, relative, checked_source, source_module, decode, MIB\n"
LOCK = "Anytype.xcodeproj/project.xcworkspace/xcshareddata/swiftpm/Package.resolved"
SDK = "Dependencies/Hanlin"
MARKER = ".hanlin-sdk/pinkha-application-source.json"


def require(value, message):
    if not value:
        raise ValueError(message)


def whole(raw, pin):
    observed = (len(raw), hashlib.sha256(raw).hexdigest(),
                hashlib.sha1(b"blob " + str(len(raw)).encode() + b"\0" + raw).hexdigest())
    require(observed == pin, "Whole existing Application control differs")
    return raw


def validate_request(request):
    require(request.get("sourceMode") == "application-v1" and request.get("toolchain") == TOOLCHAIN,
            "Explicit current Application/device-toolchain request required")
    value = request.get("releaseApplication")
    require(isinstance(value, dict) and set(value) == {
        "controlsRoot", "admissionPurpose", "markerRelocation", "packageApprovalFiles"}
        and value["admissionPurpose"] == PURPOSE
        and isinstance(value["controlsRoot"], str) and value["controlsRoot"].startswith("/")
        and isinstance(value["markerRelocation"], dict)
        and isinstance(value["packageApprovalFiles"], dict)
        and set(value["packageApprovalFiles"]) == {"macros", "plugins"},
        "Current product custody, explicit marker relocation and existing public approvals are unbound")
    for name, pin in (("currentProductAdmission", COMMON), ("appHelper", HELPER),
                      ("applicationContext", CONTEXT)):
        row = request["controls"][name]
        require((row["bytes"], row["sha256"], row["gitBlob"]) == pin,
                "Fixed current Application control identity differs: " + name)
    require(request["controls"]["currentProductAdmission"]["path"] == value["controlsRoot"] + "/" + PREFIX + "application_admission.py"
            and request["controls"]["applicationContext"]["path"] == value["controlsRoot"] + "/" + PREFIX + "context.py",
            "Literal common control paths differ")


def admit(runner, execution, request):
    """Reuse the whole Common admission body for a declared zero-runtime purpose."""
    K, pulse = runner.K, lambda _: execution.budget.pulse()
    controls = K.physical(request["releaseApplication"]["controlsRoot"], directory=True)
    context_path = controls / PREFIX / "context.py"
    context_raw = whole(K.read(context_path, 2*MIB, execution.budget.pulse), CONTEXT)
    context = runner.module(context_path, CONTEXT[1], "release_current_common_context")
    original_manifest = whole(K.read(controls / PREFIX / "original_sources.json", 2*MIB,
                                    execution.budget.pulse), MANIFEST)
    specification = context.manifest(controls)
    require(context.decode(original_manifest) == specification and PURPOSE not in specification["inputPurposes"],
            "Whole original Common manifest differs or already owns the new purpose")
    # This private source selection adds no executable source or runtime method.
    # The original manifest and all of its source pins remain unchanged on disk.
    specification = copy.deepcopy(specification)
    specification["inputPurposes"][PURPOSE] = dict(SCOPE)
    raw = whole(K.read(controls / PREFIX / "application_admission.py", 2*MIB,
                       execution.budget.pulse), COMMON)
    require(raw.decode().count(CONTEXT_IMPORT) == 1, "Original Common import seam differs")
    body = raw.decode().replace(CONTEXT_IMPORT, "", 1)
    shared = types.ModuleType("release_current_original_product_admission")
    shared.__file__ = str(controls / PREFIX / "application_admission.py")
    shared.__dict__.update({name: getattr(context, name) for name in
        ("require", "physical", "stable", "sha", "relative", "checked_source", "source_module", "decode", "MIB")})
    exec(compile(body, shared.__file__, "exec"), shared.__dict__)
    product = request["qualifiedProducts"]["contract"]
    K.exact_ref(product, execution.budget.pulse, 32*MIB)
    selected = context.decode(K.read(product["path"], 32*MIB, execution.budget.pulse))
    require(selected["profile"] == PURPOSE and selected["componentScope"] == SCOPE
            and isinstance(selected["componentSourceWitnesses"], dict) and selected["componentSourceWitnesses"],
            "An explicit Release product-input contract with actual source witnesses is required")
    accepted = shared.admit(product["path"], product["sha256"], pulse, controls, specification, PURPOSE)
    require(accepted["proof"]["sourceMode"] == "application-v1"
            and accepted["proof"]["admissionPurpose"] == PURPOSE
            and accepted["proof"]["componentScope"] == SCOPE,
            "Release input admission acquired another cohort's runtime scope")
    accepted["releaseInputDerivation"] = {
        "schema": "pinkha-release-application-input-derivation-v1", "commonControl": COMMON,
        "commonContext": CONTEXT, "commonManifest": MANIFEST,
        "addedPrivatePurpose": {PURPOSE: SCOPE}, "originalAdmissionBodyUnchanged": True,
        "onlyImportBindingReplaced": CONTEXT_IMPORT.rstrip(),
        "sourceFilesWritten": 0, "originalReceiptsRewritten": False, "runtimeMethods": 0,
    }
    execution.release_application = Application(runner, execution, request, accepted)
    helper_raw = K.read(Path(__file__), 2*MIB, execution.budget.pulse)
    require(hashlib.sha256(helper_raw).hexdigest() == runner.APPLICATION_RELEASE_SHA,
            "Executing Release Application helper differs from the runner pin")
    accepted["releaseInputDerivation"]["originalControls"] = {
        "context": execution.release_application.retain("common-context.original.py", context_raw),
        "admission": execution.release_application.retain("common-admission.original.py", raw),
        "manifest": execution.release_application.retain("common-manifest.original.json", original_manifest),
        "releaseHelper": execution.release_application.retain("release-application-inputs.original.py", helper_raw),
    }
    return accepted


class Application:
    def __init__(self, runner, execution, request, accepted):
        self.r, self.e, self.q, self.current = runner, execution, request, accepted
        self.K = runner.K
        self.state = accepted["applicationState"]
        self.helper = self.state["helper"]
        self.evidence = execution.root / "release-application"
        self.originals = self.evidence / "originals"
        self.originals.mkdir(parents=True, mode=0o700)
        self.generated_lock = accepted["proof"]["applicationResolution"]["generatedLock"]
        self.lock_raw = accepted["custody"].read(self.generated_lock, 4*MIB)
        self.helper.graph_rows(self.lock_raw, self.state["specification"]["approvedPins"])
        require(len(self.state["specification"]["approvedPins"]) == 78
                and self.state["specification"]["expectedLocalPackages"] == {"hanlin": SDK},
                "The genuine current 78-remote/one-Hanlin graph is required")
        self.resolved_lock_sha = hashlib.sha256(self.lock_raw).hexdigest()
        self.toolchain = None
        self.checks = {}

    def retain(self, name, raw):
        require(re.fullmatch(r"[a-z0-9.-]+", name) and isinstance(raw, bytes) and len(raw) <= 64*MIB,
                "Bounded create-only Release Application original required")
        return self.r.write(self.originals / name, raw)

    def checkouts(self, stage):
        require(stage in ("after-resolve", "after-app"), "Only actual Release resolver/archive graph stages")
        # Call the original method itself; no resolver, stage_seed, installer,
        # compiler, generation or full-build receipt constructor is called.
        view = types.SimpleNamespace(source=self.e.source, evidence=self.evidence,
            spec=self.state["specification"], resolved_lock_sha=self.resolved_lock_sha, retain=self.retain)
        view.h = {
            "MAIN56_LOCK_PATH": LOCK, "APP_DERIVED": self.e.root / "dependency-work",
            "read_regular": lambda p, maximum=64*MIB: self.K.read(p, maximum, self.e.budget.pulse),
            "physical": self.K.physical,
            "text_command": lambda label, argv: self.e.text(argv, "release-" + label, 60),
            "file_ref": lambda p: self.K.file_ref(p, 64*MIB, self.e.budget.pulse),
            "write": self.r.write,
        }
        value = self.helper.ApplicationInputs.checkouts(view, stage)
        self.checks[stage] = value
        return self.K.file_ref(self.evidence / ("application-checkouts-" + stage + ".json"), 64*MIB)

    def check_sdk(self, label):
        source, pulse, custody = self.e.source, self.e.budget.pulse, self.current["custody"]
        spec = self.state["specification"]
        for name in ("Tools/Hanlin/prepare_sdk.py", "Tools/Hanlin/application_source.py"):
            self.helper.full_pin(self.K.read(source / name, 2*MIB, pulse), spec["sourceControls"][name])
        original = self.state["materialization"]["checks"]["after-ui"]["originals"]
        original_marker_raw = custody.read(original["marker"], 64*MIB)
        before = self.helper.decode(original_marker_raw)
        root = source / SDK
        selected_marker_raw = self.K.read(root / MARKER, 64*MIB, pulse)
        selected = self.helper.decode(selected_marker_raw)
        relocation = self.K.json_ref(self.q["releaseApplication"]["markerRelocation"], pulse, 4*MIB)
        require(relocation["schema"] == "pinkha-release-application-marker-relocation-v1"
                and relocation["status"] == "ROOT_QUALIFIED_EXACT_FOUR_PATH_RELOCATION"
                and relocation["originalMarker"] == original["marker"]
                and relocation["selectedMarker"] == self.K.file_ref(root / MARKER, 64*MIB, pulse)
                and relocation["originalSDKRoot"] == self.current["contract"]["app"]["originalSourceRoot"] + "/" + SDK
                and relocation["selectedSDKRoot"] == str(root),
                "Literal original/selected marker custody and explicit relocation proof required")
        expected, rows = copy.deepcopy(before), []
        for pointer, name, role in (
            (("originalInstallation",), ".hanlin-sdk/installation.json", "installation"),
            (("originalNativeInstallation",), ".hanlin-sdk/native-artifacts-installed.json", "nativeInstallation"),
            (("generated", "Package.swift"), "Package.swift", "package"),
            (("generated", "docs/agent-sdk/unified-package-manifest.json"), "docs/agent-sdk/unified-package-manifest.json", "metadata")):
            old = before
            changed = expected
            for key in pointer:
                old, changed = old[key], changed[key]
            require(isinstance(old, dict) and old["path"] == relocation["originalSDKRoot"] + "/" + name,
                    "Exact four original marker role paths are required")
            actual = self.K.file_ref(root / name, 64*MIB, pulse)
            body = self.K.read(root / name, 64*MIB, pulse)
            require(body == custody.read(original[role], 64*MIB)
                    and actual["bytes"] == old["bytes"] and actual["sha256"] == old["sha256"],
                    "Selected SDK installation/generated original bytes changed")
            rows.append({"pointer": list(pointer) + ["path"], "before": old["path"], "after": actual["path"]})
            changed["path"] = actual["path"]
        require(selected == expected and relocation["pathChanges"] == rows and len(rows) == 4,
                "SDK relocation changed more than the four literal role paths")
        contract = source / self.helper.CONTRACT_PATH
        require(self.K.read(contract, 4*MIB, pulse) == custody.read(
            self.current["contract"]["app"]["application"]["sourceContract"], 4*MIB),
            "Current exact SDK source contract differs")
        self.retain(label + ".producer-marker.original.json", original_marker_raw)
        self.retain(label + ".selected-marker.original.json", selected_marker_raw)
        self.e.run([self.r.sys.executable, "-B", source / "Tools/Hanlin/prepare_sdk.py", "--mode", "application-v1",
                    "--check", "--application-contract", contract], label + "-application-sdk-check", 300)
        require(self.K.read(root / MARKER, 64*MIB, pulse) == selected_marker_raw,
                "Original SDK --check changed the selected physical marker")

    def actual_toolchain(self, xcode_version):
        pulse, e = self.e.budget.pulse, self.e
        declared = Path(TOOLCHAIN["developerDir"])
        selected = self.K.physical(declared.resolve(strict=True), directory=True)
        require(self.r.os.environ.get("DEVELOPER_DIR") == str(declared)
                and e.commands.environment["DEVELOPER_DIR"] == str(declared)
                and xcode_version + "\n" == TOOLCHAIN["xcodeVersion"]
                and self.state["toolchain"]["observation"]["xcode"] == xcode_version,
                "Physical selected 27.2 Xcode and parent/child declarations must agree")
        output, refs = {}, {}
        queries = {
            "swift-version": ["swift", "--version"], "swiftc-version": ["xcrun", "swiftc", "--version"],
            "xcode-sdks": ["xcodebuild", "-showsdks"],
            **{"selected-tool-" + name: ["xcrun", "--find", name] for name in ("xcodebuild", "swift", "swiftc")},
            "device-sdk-path": ["xcrun", "--sdk", "iphoneos", "--show-sdk-path"],
            "device-sdk-version": ["xcrun", "--sdk", "iphoneos", "--show-sdk-version"],
            "device-sdk-build": ["xcrun", "--sdk", "iphoneos", "--show-sdk-build-version"],
        }
        for name, argv in queries.items():
            log, row = e.run(argv, "release-" + name, 60)
            output[name] = self.K.read(log, 65536, pulse).decode()
            refs[name] = {"log": self.K.file_ref(log, 65536, pulse), "result": e.rows[-1]["originalResult"]}
        require(output["swift-version"] == output["swiftc-version"] == TOOLCHAIN["swiftVersion"]
                == self.current["applicationState"]["toolchain"]["observation"]["swift"],
                "Actual current Release/compiler identity differs from the genuine current App")
        tools = {}
        for name, suffix in {"xcodebuild": "usr/bin/xcodebuild", "swift": "Toolchains/XcodeDefault.xctoolchain/usr/bin/swift",
                             "swiftc": "Toolchains/XcodeDefault.xctoolchain/usr/bin/swiftc"}.items():
            observed = Path(output["selected-tool-" + name].strip())
            require(observed.is_absolute() and len(str(observed)) <= 4096
                    and "\n" not in str(observed), "Literal absolute xcrun tool path required")
            actual = self.K.physical(observed.resolve(strict=True))
            require(actual == (selected / suffix).resolve(strict=True) and actual.is_relative_to(selected)
                    and actual.stat().st_mode & 0o111, "Actual tool is outside the exact selected Xcode")
            tools[name] = {"xcrunPath": str(observed), "selectedPath": str(declared / suffix),
                           "physicalPath": str(actual), "metadata": self.r.metadata(actual)}
        sdk_observed = Path(output["device-sdk-path"].strip())
        require(sdk_observed.is_absolute() and len(str(sdk_observed)) <= 4096
                and "\n" not in str(sdk_observed), "Literal absolute device SDK path required")
        sdk = self.K.physical(sdk_observed.resolve(strict=True), directory=True)
        sdk_parent = (selected / "Platforms/iPhoneOS.platform/Developer/SDKs").resolve(strict=True)
        version, build = output["device-sdk-version"].strip(), output["device-sdk-build"].strip()
        require(sdk_parent.is_relative_to(selected) and sdk.parent == sdk_parent
                and re.fullmatch(r"27(?:\.[0-9]+){1,2}", version)
                and re.fullmatch(r"[A-Za-z0-9.]{1,128}", build)
                and sdk.name in ("iPhoneOS.sdk", "iPhoneOS" + version + ".sdk")
                and re.search(r"(?m)\s-sdk\s+iphoneos" + re.escape(version) + r"\s*$", output["xcode-sdks"]),
                "Actual device SDK must belong to the selected physical Xcode")
        for row in tools.values():
            actual = Path(row["xcrunPath"]).resolve(strict=True)
            require(str(actual) == row["physicalPath"] and self.r.metadata(actual) == row["metadata"],
                    "Selected physical tool changed during observation")
        require(declared.resolve(strict=True) == selected and sdk_observed.resolve(strict=True) == sdk,
                "Selected developer or device SDK changed during observation")
        value = {"schema": "pinkha-release-actual-application-device-toolchain-v1",
            "xcode": xcode_version, "swift": output["swift-version"], "swiftc": output["swiftc-version"],
            "developerDir": str(declared), "physicalDeveloperDir": str(selected),
            "parentDeveloperDir": self.r.os.environ["DEVELOPER_DIR"],
            "childDeveloperDir": e.commands.environment["DEVELOPER_DIR"], "tools": tools,
            "deviceSDK": {"selector": "iphoneos", "path": str(sdk_observed),
                          "physicalPath": str(sdk), "version": version, "buildVersion": build},
            "originalSimulatorCompiler": self.state["toolchain"], "commands": refs,
            "xcodeVersionCommand": next(row for row in e.rows if row["label"] == "xcode-version"),
            "historical27_0TypecheckRecredited": False, "currentDeviceCompilationAccepted": False,
            "globalSelectionChanged": False, "xcodeAliasesCreated": False}
        self.toolchain = self.r.write(self.evidence / "actual-device-toolchain.json", value)
        return self.toolchain

    def public_approvals(self, stage):
        """Read existing precise approvals; this Release seam cannot create trust."""
        require(stage in ("before-archive", "after-archive"), "Fixed Release approval checkpoints required")
        rows = {}
        for kind, name, size, sha, identity, target, revision in (
            ("macros", "macros.json", 147, "7d1821befdef1327439a77047600813d40a3da350f4d1ab7cd6be01f1eebc39c", "equatable", "EquatableMacros", "597c2bb34af0c51331eb3b5e705f942d8ee20daa"),
            ("plugins", "plugins.json", 152, "c9339dadbb1a67ef7aa3c779a83d5bc9c8e1a9253b7ed1723b5e115f1d49899e", "a2ui", "A2UISchemaGeneratorPlugin", "3ed9601862ecc78027e20ac80ad8b1b98a5d9079")):
            reference = self.q["releaseApplication"]["packageApprovalFiles"][kind]
            path = Path("/Users/m1/Library/org.swift.swiftpm/security") / name
            require(reference == {"path": str(path), "bytes": size, "sha256": sha},
                    "Only the existing exact public package approval is admitted")
            self.K.exact_ref(reference, self.e.budget.pulse, 65536)
            metadata = self.r.metadata(path)
            require(metadata["st_uid"] == 501 and metadata["st_gid"] == 20
                    and metadata["st_nlink"] == 1 and stat.S_IMODE(metadata["st_mode"]) == 0o600,
                    "Original owner public approval permissions differ")
            raw = self.K.read(path, 65536, self.e.budget.pulse)
            expected = {"fingerprint": revision, "packageIdentity": identity, "targetName": target}
            require(json.loads(raw) == [expected]
                    and self.state["specification"]["approvedPins"][identity]["state"]["revision"] == revision,
                    "Existing precise approval differs from the genuine graph")
            rows[kind] = {"original": reference, "retained": self.retain(stage + "." + name, raw),
                          "metadata": metadata, "record": expected}
        return self.r.write(self.evidence / (stage + "-existing-package-approvals.json"),
                            {"rows": rows, "created": 0, "modified": 0, "validationBypassFlags": []})
