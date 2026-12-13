"""Explicit current Application-v3 inputs for the original owner Release phases.

The old application-v1/Common route is unchanged. Current Debug proof is a
prerequisite; the original device/archive/profile/IPA/ASC operations still run.
No input defaults to qualified, and this module does not create activation.
"""
from __future__ import annotations

import ast
import copy
from datetime import datetime, timezone
import hashlib
import json
import os
from pathlib import Path
import plistlib
import re
import stat
import time
import types

MIB, GIB = 1024**2, 1024**3
BASE_APP = "c821f0c60a640cb2f6e8771919edcc700461caa9"
MODE = "application-v3"
CURRENT_PATH = "Tools/PinkhaV3UIAcceptance/current_ui.py"
CURRENT_SHA = "b7c415ecc61179f45837444db31e3e8eba6e309e134deb3b3488738a39a40c88"
CONTRACTS_SHA = "73ba567963ebc07caa4e4438e6bbb6fb434847d7bb1d13966ba87296e3f58a59"
PROFILE_CONTRACTS_SHA = "63bbaa81f86fa5e67e16c552859b06fc1ecbbf46a7c9caafdebca3a9f90219b5"
PROFILE_VERIFIER_KIND = "associated-domains-scalar-wildcard-v1"
OWNER_SIGNING_SHA = "9676deff98252a367a15c0bbcb27e335889d8834ca75b657ba391df9824a5b40"
APPLICATION_SHA = "12e5128b926870453fc34097185aa6d16d7c8e82d33deadaf0a40f44cfe45fb2"
HELPER_SHA = "f005662be106c377b2c28df25854b45469fb52226b04b4ea9339d905c315cf74"
NATIVE_CONTROLLER_SHA = "3cb8351c71472beeb2da8bef3ea53f7702816206ea3c12b586656b81a43d2bb1"
NATIVE_COUNTS = {"app71": 71, "home88": 88, "settings5": 5, "creation10": 10}
UI_CONFIGURATIONS = {
    "iphone-en-light": ("iphone", "en", "light"),
    "iphone-he-dark": ("iphone", "he", "dark"),
    "ipad-en-light": ("ipad", "en", "light"),
    "ipad-he-dark": ("ipad", "he", "dark"),
}
CONTEXT_FIELDS = ("sourceMode", "toolchain", "releaseApplication", "controls", "ownerProof", "productScope", "v3MemoryLimits", "profileVerifier")


def require(value, message):
    if not value:
        raise ValueError(message)


def context(request):
    """All new semantic fields are inside the original qualifiedProducts hash."""
    return {key: copy.deepcopy(request[key]) for key in CONTEXT_FIELDS}


def profile_verifier_identity(request):
    """A new semantic verifier is an explicit hashed input, never old proof."""
    selected = request.get("profileVerifier")
    require(isinstance(selected, dict) and set(selected) == {"kind", "contracts", "originalContractsSHA256"}
            and selected["kind"] == PROFILE_VERIFIER_KIND
            and selected["originalContractsSHA256"] == CONTRACTS_SHA
            and isinstance(selected["contracts"], dict)
            and set(selected["contracts"]) == {"path", "bytes", "sha256"}
            and selected["contracts"].get("sha256") == PROFILE_CONTRACTS_SHA
            and selected["contracts"].get("bytes") == 42225,
            "Explicit reviewed V3 profile-verifier selection required")
    return {"kind": PROFILE_VERIFIER_KIND, "sha256": PROFILE_CONTRACTS_SHA,
            "originalContractsSHA256": CONTRACTS_SHA}


def validate_request(runner, application, request):
    K = runner.K
    K.ready_request(request)
    runner.bound_native_environment(request)
    require(request.get("sourceMode") == MODE and request.get("toolchain") == application.TOOLCHAIN,
            "Explicit current V3 input mode and unchanged original device toolchain required")
    require(request.get("productScope") == "full-current-product", "Explicit complete product scope required")
    profile_verifier_identity(request)
    products = request.get("qualifiedProducts")
    require(isinstance(products, dict) and set(products) == {"contract", "v3Context"}
            and products["v3Context"] == context(request),
            "Original Release binding must contain every current V3 semantic input")
    release = request.get("releaseApplication")
    require(isinstance(release, dict) and set(release) == {"markerRelocation", "packageApprovalFiles"}
            and set(release["packageApprovalFiles"]) == {"macros", "plugins"},
            "Exact SDK relocation and existing public approval references required")
    proof = request.get("ownerProof")
    require(isinstance(proof, dict) and set(proof) == {"kind", "qualification", "sourceContract"}
            and proof["kind"] == "existing-pinned-ssh-current-cms-v1",
            "Explicit actual local CMS proof kind required; no fabricated CI identity")
    memory = request.get("v3MemoryLimits")
    require(isinstance(memory, dict) and set(memory) == {"minimumHostFreeRAMBytes", "maximumOwnedProcessRSSBytes"}
            and all(type(value) is int and value > 0 for value in memory.values()),
            "Actual positive finite current memory limits required")
    require(request["controls"]["currentUI"]["sha256"] == CURRENT_SHA
            and request["controls"]["internalDelivery"]["sha256"] == runner.POST_UPLOAD_SHA
            and request["controls"]["owner"]["sha256"] == runner.OWNER_SHA,
            "Original current/owner/internal-delivery control identity differs")


def validate_local_profile_claim(K, claim, request, app_commit):
    """A failed current Apple observation can never become a local grant."""
    require(claim.get("schema") == "pinkha-v3-current-apple-profile-qualification-v2"
            and claim.get("source") == app_commit and claim.get("passed") is True
            and claim.get("executionKind") == "existing-pinned-SSH-normal-m1"
            and claim.get("githubRunID") is None
            and claim.get("profileVerifier") == profile_verifier_identity(request)
            and claim.get("sourceFilesChanged") is False and claim.get("profileMutation") is False
            and claim.get("identityExit") == 0 and claim.get("expectedIdentityPresent") is True,
            "Complete actual current local Apple qualification is absent or failed")
    observed = datetime.fromisoformat(claim["observedAt"].replace("Z", "+00:00"))
    require(observed.tzinfo is not None and observed <= datetime.now(timezone.utc),
            "Actual local Apple observation time required")
    owner = {key: request["ownerDecision"][key]
             for key in ("teamID", "bundleIDs", "nativeAppGroup", "sharedAppGroup")}
    require(claim.get("owner") == owner and set(claim.get("profiles", {})) == set(K.TARGETS),
            "All four actual owner profile identities must agree")
    for target, row in claim["profiles"].items():
        require(row.get("source") == app_commit and row.get("status") == "PASS_V3_PROFILE_CHECK"
                and row.get("profileVerifier") == profile_verifier_identity(request)
                and row.get("decoderExit") == 0 and "error" not in row
                and row.get("installedCMS") == request["profiles"][target]["installedCMS"]
                and isinstance(row.get("actualEntitlements"), dict)
                and K.CERTIFICATE in row.get("certificateSHA1", [])
                and re.fullmatch(r"[0-9a-f]{64}", row.get("decodedPlistSHA256", "")),
                "Original successful per-target CMS proof required: " + target)
        required = K.required_entitlements(owner, target)
        grants = row["actualEntitlements"]
        require(all(key in grants and K.permits_entitlement(key, grants[key], value) for key, value in required.items()),
                "Current local CMS omits an original required grant: " + target)
        check = row.get("profileCheck", {})
        selected = request["profiles"][target]
        require(check.get("uuid", "").lower() == selected["uuid"].lower()
                and check.get("name") == selected["name"]
                and check.get("bundleID") == selected["bundleID"]
                and check.get("teamID") == owner["teamID"]
                and check.get("capabilities") == required
                and check.get("certificateSHA1") == K.CERTIFICATE
                and check.get("profileKind") == "IOS_APP_STORE",
                "Actual selected V3 profile_check result differs: " + target)
    return claim


def load_inputs(runner, source, request):
    K, pulse = runner.K, lambda: None
    original = K.json_ref(request["qualifiedProducts"]["contract"], pulse, 64*MIB)
    require(original.get("schema") == "pinkha-v3-owner-release-product-inputs-v1"
            and original.get("ready") is True
            and set(original) == {"schema", "ready", "sourceRoot", "sourceCommit", "uiSourceCommit",
                                  "sdkRevision", "appBuild", "dependencies", "sdkQualification",
                                  "producerToolchain", "acceptance"},
            "Complete activated current V3 product inputs required, not historical Common")
    app_commit, ui_commit = original["sourceCommit"], original["uiSourceCommit"]
    require(all(isinstance(value, str) and re.fullmatch(r"[0-9a-f]{40}", value)
                for value in (app_commit, ui_commit, original["sdkRevision"])),
            "Actual full current App/UI/SDK revisions required")
    require(K.physical(original["sourceRoot"], directory=True) == source,
            "Current product source differs from the explicit original source root")
    control = request["controls"]["currentUI"]
    K.exact_ref(control, pulse, 2*MIB)
    current = runner.module(control["path"], CURRENT_SHA, "current_v3_release_api")
    current.require_current_python()
    require(current.git(source, "rev-parse", "HEAD").decode().strip() == app_commit
            and not current.git(source, "status", "--porcelain", "--untracked-files=no").strip(),
            "Actual compiled App source is not the exact clean current commit")
    current.git(source, "merge-base", "--is-ancestor", BASE_APP, app_commit)
    require(current.raw(Path(control["path"])) == current.git(source, "show", ui_commit + ":" + CURRENT_PATH),
            "Current API differs from the actual UI commit")
    pairing = current.validate_ui_pairing(source, app_commit, source, ui_commit)
    modules = {}
    for name, relative, sha in (
        ("application", "Tools/OwnerRelease/release_application_inputs.py", APPLICATION_SHA),
        ("helper", "Tools/PinkhaHostedAcceptance/application_inputs.py", HELPER_SHA),
        ("signer", "Tools/MiniApps/owner_signing.py", OWNER_SIGNING_SHA)):
        path = source / relative
        value = K.read(K.physical(path), 2*MIB)
        require(value == current.git(source, "show", app_commit + ":" + relative),
                "Original Release component differs from admitted current Git source")
        modules[name] = runner.module(path, sha, "v3_original_" + name)
    return original, current, modules, pairing


def producer_toolchain(current, K, product, developer, pulse):
    process = current.decode(current.pinned(product["appBuild"]["process"]))
    terminal = current.decode(current.pinned(product["appBuild"]["result"]))
    pin = product["producerToolchain"]
    capture = K.json_ref(pin, pulse, 2*MIB)
    require(process.get("actualToolchainBeforeBuild") == pin
            and terminal.get("actualToolchainBeforeBuild") == pin
            and capture.get("schema") == "pinkha-v3-actual-toolchain-before-build-v1"
            and capture.get("source") == product["sourceCommit"]
            and capture.get("capturePhase") == "BEFORE_POPEN"
            and capture.get("developerDirectory") == developer
            and capture.get("sdkQualificationBindingSHA256") == process.get("sdkQualificationBindingSHA256"),
            "Actual before-build compiler capture is not bound to this producer")
    times = [capture.get("startedAt"), capture.get("finishedAt"), process.get("started")]
    require(all(type(value) in (int, float) for value in times) and 0 < times[0] <= times[1] <= times[2],
            "Compiler capture was not completed before the actual build")
    expected = {"xcode-version": ["/usr/bin/xcodebuild", "-version"],
                "swiftc-path": ["/usr/bin/xcrun", "--find", "swiftc"],
                "swiftc-version": ["/usr/bin/xcrun", "swiftc", "--version"]}
    rows = capture.get("commands", {})
    require(set(rows) == set(expected), "Complete original compiler observations required")
    for name, argv in expected.items():
        row = rows[name]
        require(row.get("argv") == argv and row.get("exit") == 0
                and type(row.get("observedAt")) in (int, float)
                and times[0] <= row["observedAt"] <= times[1], "Actual compiler command differs")
        stdout = current.pinned(row["stdout"])
        current.pinned(row["stderr"])
        require(stdout and stdout.decode("utf-8") == row.get("text"),
                "Actual retained compiler output differs")
    root = K.physical(developer, directory=True)
    swiftc = root / "Toolchains/XcodeDefault.xctoolchain/usr/bin/swiftc"
    require(Path(rows["swiftc-path"]["text"].strip()).resolve(strict=True) == swiftc.resolve(strict=True),
            "Producer compiler was not the original selected Xcode Swift compiler")
    executables = capture.get("executables")
    require(isinstance(executables, list) and len(executables) == 2, "Both original compiler executable pins required")
    for row, expected_path in zip(executables, (root / "usr/bin/xcodebuild", swiftc)):
        actual = K.physical(expected_path.resolve(strict=True))
        require(Path(row["path"]).resolve(strict=True) == actual
                and row["resolvedPath"] == str(actual) and actual.is_relative_to(root)
                and actual.stat().st_mode & 0o111,
                "Original compiler executable identity differs")
        got = K.file_ref(actual, 2*GIB, pulse)
        require(got["bytes"] == row["bytes"] and got["sha256"] == row["sha256"],
                "Compiler executable changed after the admitted build")
    return {"original": pin, "observation": {"xcode": rows["xcode-version"]["text"].strip(),
                                              "swift": rows["swiftc-version"]["text"]}}


def acceptance_receipts(current, K, product, pulse):
    """Join actual original runtime receipts to this exact App build input row."""
    acceptance = product.get("acceptance", {})
    require(set(acceptance) == {"native", "ui"}
            and isinstance(acceptance["native"], list) and acceptance["native"]
            and isinstance(acceptance["ui"], dict) and set(acceptance["ui"]) == set(UI_CONFIGURATIONS),
            "Actual current native and all four UI configurations required")
    groups, originals = set(), []
    for row in acceptance["native"]:
        admission = K.json_ref(row["admission"], pulse, 64*MIB)
        result = K.json_ref(row["result"], pulse, 64*MIB)
        plan = K.json_ref(row["plan"], pulse, 4*MIB)
        K.exact_ref(row["controller"], pulse, 2*MIB)
        require(row["controller"]["sha256"] == NATIVE_CONTROLLER_SHA,
                "Whole reviewed App174 controller required")
        require(admission.get("schema") == "pinkha-v3-existing-app-units-admission-v1"
                and admission.get("sourceRoot") == product["sourceRoot"]
                and admission.get("sourceCommit") == product["sourceCommit"]
                and admission.get("build") == product["appBuild"]
                and admission.get("dependencies") == product["dependencies"]
                and admission.get("apiSHA256") == CURRENT_SHA
                and admission.get("planSHA256") == row["plan"]["sha256"]
                and plan.get("source") == product["sourceCommit"] and plan.get("total") == 174,
                "Actual original App174 input identity differs")
        selected = admission.get("groups")
        require(isinstance(selected, list) and selected and len(selected) == len(set(selected))
                and set(selected) <= set(NATIVE_COUNTS) and not groups.intersection(selected),
                "Native acceptance groups are missing, repeated or outside the current scope")
        require(result.get("status") == "PASS_SELECTED_EXISTING_APP_NATIVE_TESTS"
                and result.get("sourceCommit") == product["sourceCommit"]
                and result.get("passedSelectedCount") == sum(NATIVE_COUNTS[name] for name in selected)
                and set(result.get("groups", {})) == set(selected)
                and all(value.get("status") == "PASS" for value in result["groups"].values()),
                "Actual current native acceptance did not pass every selected group")
        require(result.get("cleanupErrors") == [] and result.get("ownedGroups", {}).get("status") == "PASS"
                and result.get("releaseAccepted") is False, "Native scope/physical return differs")
        groups.update(selected)
        originals.extend([row["admission"], row["result"], row["plan"], row["controller"]])
    require(groups == set(NATIVE_COUNTS), "All 174 original current App methods are required")
    for name, row in acceptance["ui"].items():
        admission = K.json_ref(row["admission"], pulse, 64*MIB)
        result = K.json_ref(row["result"], pulse, 64*MIB)
        K.exact_ref(row["controller"], pulse, 2*MIB)
        require(row["controller"]["sha256"] == CURRENT_SHA, "Original current UI controller required")
        require(admission.get("schema") == "pinkha-combined-host-acceptance-admission-v1"
                and admission.get("producerKind") == "PINKHA_SHIRA_V3"
                and admission.get("sourceRoot") == product["sourceRoot"]
                and admission.get("sourceCommit") == product["sourceCommit"]
                and admission.get("uiSourceCommit") == product["uiSourceCommit"]
                and admission.get("builds", {}).get("app") == product["appBuild"]
                and admission.get("dependencies") == product["dependencies"]
                and tuple(admission.get(key) for key in ("deviceFamily", "appLanguage", "appearance")) == UI_CONFIGURATIONS[name]
                and isinstance(admission.get("methods"), list)
                and len(admission["methods"]) == len(set(admission["methods"])) == 4
                and set(admission["methods"]) == set(current.EDITOR_METHODS),
                "Exact current four-method UI configuration differs: " + name)
        require(result.get("status") == "PASS_SELECTED_CURRENT_V3_FUNCTIONAL_METHODS"
                and result.get("sourceCommit") == product["sourceCommit"]
                and result.get("uiSourceCommit") == product["uiSourceCommit"]
                and result.get("cleanupErrors") == [] and result.get("ownedGroups", {}).get("status") == "PASS"
                and result.get("releaseAccepted") is False
                and result.get("preparation", {}).get("status") == "PASS"
                and result.get("ui", {}).get("status") == "PASS",
                "Actual current UI preparation/runtime/closure failed: " + name)
        originals.extend([row["admission"], row["result"], row["controller"]])
    return originals


class OwnerCommandAdapter:
    """Current admission uses the one original73bb owner, not a second runner."""
    def __init__(self, execution):
        self.execution = execution
        self.environment = execution.commands.environment

    def run(self, argv, label, timeout=120, *, checked=True, capacity=True):
        return self.execution.run(argv, "v3-current-" + label, timeout, checked=checked)


class ActualAppPackageDirectory:
    """Bind the original helper's two package paths to the actual managed root.

    mac-storage's observed -clonedSourcePackagesDirPath ends in a job key, not
    'SourcePackages'. This is an explicit parameter projection, not a symlink,
    copy, physical-path waiver or changed checker body.
    """
    def __init__(self, root):
        self.root = root

    def __truediv__(self, relative):
        require(relative in {"SourcePackages/workspace-state.json", "SourcePackages/checkouts"},
                "Unreviewed original checkout API path")
        return self.root / relative.removeprefix("SourcePackages/")


class CurrentApplication:
    """Current inputs for whole original graph, approval and toolchain methods."""
    def __init__(self, runner, execution, request, product, current, modules, toolchain, observed_build):
        self.r, self.e, self.q, self.K = runner, execution, request, runner.K
        self.product, self.api = product, current
        self.app_source = Path(product["sourceRoot"])
        self.original_application, self.helper = modules["application"], modules["helper"]
        self.evidence = execution.root / "release-application"
        self.originals = self.evidence / "originals"
        self.originals.mkdir(parents=True, mode=0o700)
        lock = self.app_source / self.K.LOCK_PATH
        self.lock_raw = self.K.read(lock, 4*MIB, execution.budget.pulse)
        require(self.lock_raw == current.git(self.app_source, "show", product["sourceCommit"] + ":" + self.K.LOCK_PATH),
                "Actual current App lock differs from its committed full graph")
        pins = self.helper.decode(self.lock_raw)["pins"]
        require(len(pins) == 80 and len({row["identity"] for row in pins}) == 80,
                "The current complete 80-remote graph is required")
        approved = {row["identity"]: {"locations": [row["location"]], "state": row["state"]} for row in pins}
        self.helper.graph_rows(self.lock_raw, approved)
        self.resolved_lock_sha = hashlib.sha256(self.lock_raw).hexdigest()
        argv = observed_build["argv"]
        flag = "-clonedSourcePackagesDirPath"
        require(argv.count(flag) == 1 and argv.index(flag) + 1 < len(argv),
                "Actual App resolver package root must be present in its observed compiler argv")
        package_root = self.K.physical(argv[argv.index(flag) + 1], directory=True)
        workspace = self.helper.decode(self.K.read(package_root / "workspace-state.json", 64*MIB, execution.budget.pulse))
        dependencies = workspace.get("object", {}).get("dependencies")
        require(isinstance(dependencies, list), "Actual App dependency workspace state required")
        local = {}
        for dependency in dependencies:
            package = dependency.get("packageRef", {})
            identity = package.get("identity")
            if identity in approved:
                continue
            require(isinstance(identity, str) and identity and identity not in local
                    and package.get("kind") in {"fileSystem", "localSourceControl"},
                    "Actual App local graph contains another remote or duplicate identity")
            actual = self.K.physical(package["location"], directory=True)
            require(actual.is_relative_to(self.app_source) and actual != self.app_source,
                    "Actual App local dependency escapes its admitted source")
            relative = actual.relative_to(self.app_source).as_posix()
            require(not relative.startswith("Dependencies/Hanlin/"), "Nested Hanlin package identity is forbidden")
            if relative != "Dependencies/Hanlin":
                manifest = relative + "/Package.swift"
                require(current.raw(self.app_source / manifest) == current.git(
                    self.app_source, "show", product["sourceCommit"] + ":" + manifest),
                    "Current local package manifest is not a tracked admitted source input")
            local[identity] = relative
        require(local and list(local.values()).count("Dependencies/Hanlin") == 1,
                "One canonical original Hanlin local package is required")
        self.state = {"specification": {"approvedPins": approved, "expectedLocalPackages": local},
                      "toolchain": toolchain}
        # This view passes actual before-build observations to the unmodified
        # device checker. It is not a historical Common receipt or acceptance.
        self.current = {"applicationState": {"toolchain": toolchain}}
        self.toolchain, self.checks = None, {}
        app_graph = self.evidence / "current-app-graph"
        app_graph.mkdir(mode=0o700)
        view = types.SimpleNamespace(source=self.app_source, evidence=app_graph,
            spec=self.state["specification"], resolved_lock_sha=self.resolved_lock_sha,
            retain=lambda name, raw: self.r.write(app_graph / "originals" / name, raw))
        view.h = self._graph_hooks(ActualAppPackageDirectory(package_root), "v3-app-")
        self.app_graph = self.helper.ApplicationInputs.checkouts(view, "after-app")
        self.r.write(self.evidence / "current-graph-binding.json", {
            "schema": "pinkha-v3-actual-app-graph-binding-v1",
            "sourceCommit": product["sourceCommit"], "remoteCount": 80,
            "committedLockSHA256": self.resolved_lock_sha,
            "actualCompilerPackageRoot": str(package_root),
            "originalAPIPathBinding": "APP_DERIVED / SourcePackages -> actual observed clonedSourcePackagesDirPath",
            "approvedPins": approved, "observedLocalPackages": local,
            "originalCheckouts": self.K.file_ref(app_graph / "application-checkouts-after-app.json", 64*MIB),
            "historicalCommonClaimed": False})

    def _graph_hooks(self, dependency_work, prefix):
        return {"MAIN56_LOCK_PATH": self.K.LOCK_PATH, "APP_DERIVED": dependency_work,
                "read_regular": lambda path, maximum=64*MIB: self.K.read(path, maximum, self.e.budget.pulse),
                "physical": self.K.physical,
                "text_command": lambda label, argv: self.e.text(argv, prefix + label, 60),
                "file_ref": lambda path: self.K.file_ref(path, 64*MIB, self.e.budget.pulse),
                "write": self.r.write}

    def retain(self, name, raw):
        return self.original_application.Application.retain(self, name, raw)

    def checkouts(self, stage):
        return self.original_application.Application.checkouts(self, stage)

    def actual_toolchain(self, xcode_version):
        return self.original_application.Application.actual_toolchain(self, xcode_version)

    def public_approvals(self, stage):
        return self.original_application.Application.public_approvals(self, stage)

    def check_sdk(self, label):
        """Original current SDK check, with exact original four-path relocation."""
        source, pulse = self.e.source, self.e.budget.pulse
        for relative in ("Tools/Hanlin/prepare_sdk.py", "Tools/Hanlin/application_source.py"):
            require(self.K.read(source / relative, 2*MIB, pulse) == self.api.git(
                self.app_source, "show", self.product["sourceCommit"] + ":" + relative),
                "Release installer control changed from the admitted current App")
        before_raw = self.api.pinned(self.product["dependencies"]["sdk"]["receipt"])
        before = self.api.decode(before_raw)
        original_root = self.app_source / "Dependencies/Hanlin"
        root = source / "Dependencies/Hanlin"
        marker = root / ".hanlin-sdk/pinkha-application-source.json"
        selected_raw = self.K.read(marker, 64*MIB, pulse)
        selected = self.api.decode(selected_raw)
        selected_ref = self.K.file_ref(marker, 64*MIB, pulse)
        relocation_ref = self.q["releaseApplication"]["markerRelocation"]
        if root == original_root:
            require(relocation_ref is None and selected_raw == before_raw,
                    "Unrelocated current SDK marker must remain byte-exact")
        else:
            relocation = self.K.json_ref(relocation_ref, pulse, 4*MIB)
            require(relocation.get("schema") == "pinkha-release-application-marker-relocation-v1"
                    and relocation.get("status") == "ROOT_QUALIFIED_EXACT_FOUR_PATH_RELOCATION"
                    and relocation.get("originalMarker") == self.product["dependencies"]["sdk"]["receipt"]
                    and relocation.get("selectedMarker") == selected_ref
                    and relocation.get("originalSDKRoot") == str(original_root)
                    and relocation.get("selectedSDKRoot") == str(root),
                    "Exact actual current SDK relocation proof required")
            expected, changes = copy.deepcopy(before), []
            for pointer, name in ((("originalInstallation",), ".hanlin-sdk/installation.json"),
                    (("originalNativeInstallation",), ".hanlin-sdk/native-artifacts-installed.json"),
                    (("generated", "Package.swift"), "Package.swift"),
                    (("generated", "docs/agent-sdk/unified-package-manifest.json"),
                     "docs/agent-sdk/unified-package-manifest.json")):
                old, changed = before, expected
                for key in pointer:
                    old, changed = old[key], changed[key]
                require(old["path"] == str(original_root / name), "Original SDK marker role path differs")
                original = self.api.pinned(old)
                actual = self.K.file_ref(root / name, 64*MIB, pulse)
                require(self.K.read(root / name, 64*MIB, pulse) == original
                        and actual["bytes"] == old["bytes"] and actual["sha256"] == old["sha256"],
                        "Relocated original SDK receipt/generated bytes changed")
                changes.append({"pointer": list(pointer) + ["path"], "before": old["path"], "after": actual["path"]})
                changed["path"] = actual["path"]
            require(selected == expected and relocation.get("pathChanges") == changes,
                    "SDK relocation changed more than the four literal paths")
        contract = source / "Tools/Hanlin/application-source.json"
        require(self.K.read(contract, 4*MIB, pulse) == self.api.git(
            self.app_source, "show", self.product["sourceCommit"] + ":Tools/Hanlin/application-source.json"),
            "Release SDK source contract differs from the actual App")
        self.retain(label + ".producer-marker.original.json", before_raw)
        self.retain(label + ".selected-marker.original.json", selected_raw)
        runtime = self.api.require_current_python()
        self.e.run([runtime["executable"], "-B", source / "Tools/Hanlin/prepare_sdk.py", "--mode", "application-v1",
                    "--check", "--application-contract", contract], label + "-application-sdk-check", 300)
        require(self.K.read(marker, 64*MIB, pulse) == selected_raw,
                "Original SDK checker changed the exact selected current marker")


def source_snapshot(runner, execution, request, label):
    """Full original Git snapshot semantics plus explicit tracked-link custody.

    c821 contains 26 mode-120000 Git entries. Their Git object is the link text,
    not the referent. Keep every entry and reject replacements/escaped parents;
    regular files retain the original blob, executable-mode and size checks.
    """
    K, source, pulse = runner.K, execution.source, execution.budget.pulse
    head = execution.text(["git", "-C", source, "rev-parse", "HEAD"], label + "-head")
    tree = execution.text(["git", "-C", source, "rev-parse", "HEAD^{tree}"], label + "-tree")
    state = execution.text(["git", "-C", source, "status", "--porcelain=v1", "--untracked-files=all"], label + "-status")
    require(head == request["source"]["commit"] and tree == request["source"]["tree"] and not state,
            "Exact clean committed Release source is required")
    log, _ = execution.run(["git", "-C", source, "ls-files", "--stage", "-z"], label + "-index", 60)
    rows = {}
    for value in K.read(log, 64*MIB, pulse).split(b"\0"):
        if not value:
            continue
        meta, path = value.split(b"\t", 1)
        mode, blob, stage = meta.decode().split()
        name = path.decode()
        K.relative(name)
        require(mode in {"100644", "100755", "120000"} and stage == "0" and name not in rows,
                "No unmerged, submodule or repeated source entry")
        actual = source / name
        if mode == "120000":
            K.physical(actual.parent, directory=True)
            before = runner.metadata(actual)
            require(stat.S_ISLNK(before["st_mode"]), "Tracked link was replaced by a regular source file")
            link = os.readlink(actual)
            raw = os.fsencode(link)
            require(raw and len(raw) <= 4096 and not Path(link).is_absolute()
                    and Path(os.path.abspath(actual.parent / link)).is_relative_to(source),
                    "Tracked source link escapes its source root")
            require(before == runner.metadata(actual), "Tracked source link changed during custody")
            require(hashlib.sha1(b"blob " + str(len(raw)).encode() + b"\0" + raw).hexdigest() == blob,
                    "Actual link text differs from its whole Git blob")
            row = {"bytes": len(raw), "sha256": hashlib.sha256(raw).hexdigest(),
                   "gitBlob": blob, "mode": mode, "linkTarget": link}
        else:
            pin = K.file_ref(K.physical(actual), request["limits"]["maxFileBytes"], pulse)
            git = hashlib.sha1(b"blob " + str(pin["bytes"]).encode() + b"\0")
            before = runner.metadata(actual)
            with actual.open("rb") as stream:
                while block := stream.read(MIB):
                    pulse()
                    git.update(block)
            require(before == runner.metadata(actual) and git.hexdigest() == blob
                    and bool(actual.stat().st_mode & 0o111) == (mode == "100755"),
                    "Actual source differs from its whole Git blob/mode")
            row = {"bytes": pin["bytes"], "sha256": pin["sha256"], "gitBlob": blob, "mode": mode}
        rows[name] = row
    require(len(rows) == request["source"]["fileCount"] and len(rows) > 1000,
            "Complete exact Release source count")
    snapshot = {"head": head, "tree": tree, "status": state, "count": len(rows), "files": rows}
    return runner.write(execution.root / (label + ".json"), snapshot), snapshot


def admit(runner, execution, request):
    K, pulse = runner.K, execution.budget.pulse
    product, current, modules, pairing = execution.v3_loaded
    app_source, commit = Path(product["sourceRoot"]), product["sourceCommit"]
    commands = OwnerCommandAdapter(execution)
    shared, helpers, _hooks, _startup, _generator = current.original_apis(
        app_source, commit, execution.root / "current-originals")
    execution.v3_product_shared = shared
    row = product["appBuild"]
    process, terminal = current.decode(current.pinned(row["process"])), current.decode(current.pinned(row["result"]))
    observed = current.validate_terminal_build(process, terminal, commit=commit, kind="app")
    require(terminal.get("a2uiOriginalInputsUnchanged") is True
            and terminal.get("ownedCompilerReturnComplete") is True
            and terminal.get("ownedCompilerObservations") == [[], []]
            and terminal.get("closureReadErrors") == [], "Actual complete App producer return required")
    sdk_qualification = K.json_ref(product["sdkQualification"], pulse, 16*MIB)
    require(process.get("sdkQualificationBindingSHA256") == product["sdkQualification"]["sha256"]
            and sdk_qualification.get("source") == commit
            and sdk_qualification.get("sdkRevision") == product["sdkRevision"]
            and all(sdk_qualification.get(key) is True for key in
                    ("originalInstallerPassed", "originalCheckPassed", "physicalReturnQualified", "sealedNativeMetadataQualified")),
            "Actual SDK qualification is not bound to this current App producer")
    require(sdk_qualification.get("receiptFiles"), "Original SDK qualification receipt files are absent")
    for pin in sdk_qualification["receiptFiles"]:
        K.exact_ref(pin, pulse, 64*MIB)
    dependencies = current.validate_dependency_files(product, app_source, helpers)
    dependency_binding = current.bind_dependency_producer(dependencies, terminal)
    require(dependencies["sdk"]["revision"] == product["sdkRevision"], "Current actual SDK revision differs")
    require(sdk_qualification.get("sdkMarkerSHA256") == dependencies["sdk"]["originalReceiptSHA256"]
            and sdk_qualification.get("sdkInventoryFiles") == dependencies["sdk"]["entries"],
            "SDK qualification inventory/marker differs from the actual App inputs")
    (execution.root / "current-products").mkdir(mode=0o700)
    execution.v3_built = current.admit_build(row, kind="app", source=app_source, commit=commit,
        shared=shared, commands=commands, root=execution.root / "current-products")
    built = execution.v3_built
    app = built["products"] / "Debug-Anytype-iphonesimulator/Anytype.app"
    require(plistlib.loads(current.raw(app / "Info.plist"))["CFBundleIdentifier"] == current.BUNDLE,
            "Actual original Debug App identity differs")
    _, descriptor = shared.bind_descriptor(built, app, current.NATIVE + "/" + current.PREPARATION + "()", {})
    runner.write(execution.root / "current-debug-descriptor-preflight.json", descriptor)
    execution.run(["/usr/bin/codesign", "--verify", "--deep", "--strict", app], "v3-current-app-signature", 120)
    original_sdk_check = current.check_original_sdk(commands, app_source)
    toolchain = producer_toolchain(current, K, product, request["toolchain"]["developerDir"], pulse)
    actual_acceptance = acceptance_receipts(current, K, product, pulse)
    qualification = K.json_ref(request["rootQualification"], pulse, 64*MIB)
    require(qualification.get("schema") == "pinkha-v3-owner-release-qualification-v1"
            and qualification.get("status") == "QUALIFIED_FOR_OWNER_RELEASE"
            and qualification.get("productContractSHA256") == request["qualifiedProducts"]["contract"]["sha256"]
            and qualification.get("qualifiedSourceCommit") == commit
            and qualification.get("sourceAcceptanceComplete") is True
            and qualification.get("unmetGates") == [] and qualification.get("waivers") == [],
            "Actual Root-qualified current source/runtime acceptance required")
    parity_ref = qualification.get("fullProductParityQualification")
    parity = K.json_ref(parity_ref, pulse, 16*MIB)
    require(parity.get("schema") == "pinkha-v3-full-product-parity-qualification-v1"
            and parity.get("status") == "QUALIFIED_CURRENT_FULL_PRODUCT_SCOPE"
            and parity.get("sourceCommit") == commit and parity.get("releaseSource") == request["source"]
            and parity.get("disabledOriginalFeatures") == [] and parity.get("waivers") == []
            and parity.get("localPeerDiscoveryScope") == "enabled-original-LAN"
            and parity.get("originalAcceptanceReceipts"),
            "Full current product and original local peer discovery are not qualified")
    for pin in parity["originalAcceptanceReceipts"]:
        K.exact_ref(pin, pulse, 64*MIB)
    actual_acceptance.extend([parity_ref, *parity["originalAcceptanceReceipts"]])
    receipts = qualification.get("originalAcceptanceReceipts")
    require(isinstance(receipts, list) and receipts
            and all(pin in receipts for pin in actual_acceptance), "Current original acceptance receipts are not all qualified")
    for pin in receipts:
        K.exact_ref(pin, pulse, 64*MIB)
    require(qualification.get("releaseSource") == request["source"]
            and qualification.get("effectiveInputs") == request["effectiveInputs"]
            and qualification.get("nativeBuildEnvironment") == runner.bound_native_environment(request)
            and qualification.get("qualifiedSourceSnapshot") == request["qualifiedSourceSnapshot"] == row["sourceAfter"]
            and qualification.get("ownerDecisionSHA256") == request["ownerDecisionReceipt"]["sha256"],
            "Exact current source, physical inputs and owner decision are not bound")
    original_snapshot = K.json_ref(row["sourceAfter"], pulse, 64*MIB)
    # admit_build already checked this complete tracked capture against both
    # producer sides and the actual Git source. Keep every tracked input here.
    before = {entry["path"]: {"bytes": entry["size"], "sha256": entry["sha256"]}
              for entry in original_snapshot["entries"]}
    require(len(before) == original_snapshot["count"]
            and all("kind" not in entry and entry["mode"] in {"100644", "100755", "120000"}
                    for entry in original_snapshot["entries"]),
            "Complete regular/executable/link source entries required; no missing or submodule inputs")
    source_ref, selected = source_snapshot(runner, execution, request, "source-before")
    selected_files = {name: {key: item[key] for key in ("bytes", "sha256")}
                      for name, item in selected["files"].items()}
    K.validate_source_delta(before, selected_files, qualification["approvedReleaseSourceFollowers"])
    require(all(entry["mode"] == selected["files"][entry["path"]]["mode"]
                for entry in original_snapshot["entries"] if entry["path"] in selected["files"]),
            "Owner Release source followers cannot change current Git file/link modes")
    require(K.read(execution.source / K.LOCK_PATH, 4*MIB, pulse) == current.git(
        app_source, "show", commit + ":" + K.LOCK_PATH), "Release source changed the genuine current resolved lock")
    K.exact_ref(request["ownerDecisionReceipt"], pulse, 16*MIB)
    K.exact_ref(request["exportOptions"], pulse, 4*MIB)
    K.export_options_check(plistlib.loads(K.read(request["exportOptions"]["path"], 4*MIB, pulse)), request)
    claim = validate_local_profile_claim(K, K.json_ref(request["ownerProof"]["qualification"], pulse, 16*MIB), request, commit)
    contract_ref = request["ownerProof"]["sourceContract"]
    require(Path(contract_ref["path"]) == execution.source / "Tools/OwnerRelease/current-owner-local-proof.json",
            "Explicit committed local owner-proof source follower required")
    source_contract = K.json_ref(contract_ref, pulse, 4*MIB)
    require(source_contract == {"schema": "pinkha-v3-local-owner-proof-source-v2",
            "kind": request["ownerProof"]["kind"], "qualifiedAppCommit": commit,
            "qualification": request["ownerProof"]["qualification"], "owner": claim["owner"],
            "profileVerifier": profile_verifier_identity(request)},
            "Local owner-proof source contract differs from the actual grant receipt")
    relative = "Tools/OwnerRelease/current-owner-local-proof.json"
    require(K.read(contract_ref["path"], 4*MIB, pulse) == current.git(execution.source, "show",
            request["source"]["commit"] + ":" + relative), "Local grant source follower is not committed")
    for target, profile in claim["profiles"].items():
        K.exact_ref(profile["installedCMS"], pulse, 2*MIB)
        K.exact_ref(request["profiles"][target]["qualification"], pulse, 16*MIB)
    # Local-v3 has a separate complete actual grant proof and a mandatory fresh
    # original CMS preflight before archive. This call checks the whole original
    # declaration/configuration; it neither invents nor relaxes a CI run ID.
    owner = modules["signer"].verify(execution.source, require_profile_grants=False)
    decision = request["ownerDecision"]
    require(owner["team_id"] == decision["teamID"] and owner["bundle_ids"] == decision["bundleIDs"]
            and owner["native_app_group"] == decision["nativeAppGroup"]
            and owner["shared_app_group"] == decision["sharedAppGroup"]
            and owner["release_configuration"] == "Release-MiniAppsOwner", "Actual owner declaration differs")
    K.verify_source_entitlements(execution.source, decision, request["expectedEntitlements"], pulse)
    execution.v3_owner_claim = claim
    execution.release_application = CurrentApplication(runner, execution, request, product, current, modules, toolchain, observed)
    (execution.root / "dependency-work").mkdir(mode=0o700)
    physical_inputs = runner.source_input_maps(execution, request, "before")
    proof = {"schema": "pinkha-v3-owner-release-input-admission-v1",
        "status": "CURRENT_SOURCE_RUNTIME_INPUTS_ADMITTED_DEVICE_PHASES_REQUIRED", "sourceMode": MODE,
        "qualifiedProductContract": request["qualifiedProducts"]["contract"],
        "rootQualification": request["rootQualification"], "source": source_ref,
        "pairing": pairing, "dependencies": dependencies, "dependencyProducerBinding": dependency_binding,
        "producerToolchain": toolchain, "originalSDKCheck": original_sdk_check,
        "ownerDeclaration": owner, "ownerProof": request["ownerProof"],
        "ownerGrantKind": "actual-local-CMS-no-CI-identity", "freshProfilePreflight": "NOT_RUN",
        "effectiveInputs": physical_inputs,
        "releaseSourceFollowers": qualification["approvedReleaseSourceFollowers"],
        "nativeBuildEnvironment": runner.bound_native_environment(request),
        "historicalCommonClaimed": False, "archiveSigningAcceptance": False}
    return runner.write(execution.root / "input-admission.json", proof), selected


def preflight(runner, execution, request):
    """Original fresh signing-session/CMS checks; compare the genuine local proof."""
    reference = runner.preflight(execution, request)
    K, pulse = runner.K, execution.budget.pulse
    fresh = K.json_ref(reference, pulse, 8*MIB)
    claim = validate_local_profile_claim(K, K.json_ref(
        request["ownerProof"]["qualification"], pulse, 16*MIB), request, execution.v3_loaded[0]["sourceCommit"])
    require(claim == execution.v3_owner_claim, "Actual local grant proof changed during Release admission")
    for index, target in enumerate(K.TARGETS):
        row = claim["profiles"][target]
        profile = plistlib.loads(K.read(execution.root / "private-profile-plists" / (str(index) + ".plist"), 2*MIB, pulse))
        require(fresh[target] == row["profileCheck"]
                and profile["Entitlements"] == row["actualEntitlements"]
                and [hashlib.sha1(value).hexdigest().upper() for value in profile["DeveloperCertificates"]] == row["certificateSHA1"],
                "Fresh original CMS grants differ from the explicitly qualified local source proof")
    runner.write(execution.root / "current-local-owner-grant-binding.json", {
        "schema": "pinkha-v3-fresh-owner-grant-binding-v1", "sourceMode": MODE,
        "qualification": request["ownerProof"]["qualification"], "selectedVerifierFreshPreflight": reference,
        "profileVerifier": profile_verifier_identity(request),
        "allFourV3ProfileChecksPassed": True, "githubRunID": None,
        "profileMutation": False, "ownerDeclarationRewritten": False})
    return reference


def build_settings(runner, execution, request):
    """Keep the original settings check and reject a disabled original feature."""
    reference = runner.build_settings(execution, request)
    records = [row for row in execution.rows if row["label"] == "effective-release-settings"]
    require(len(records) == 1, "One actual original device build-settings observation required")
    raw = runner.K.read(records[0]["originalLog"]["path"], 16*MIB, execution.budget.pulse)
    rows = runner.K.build_settings_from_log(raw)
    main = [row["buildSettings"] for row in rows if row.get("target") == "Anytype"]
    require(len(main) == 1 and main[0].get("PINKHA_DISABLE_LOCAL_PEER_DISCOVERY") == "NO",
            "Full product Release cannot disable original local peer discovery")
    runner.write(execution.root / "current-full-product-settings.json", {
        "schema": "pinkha-v3-full-product-device-settings-v1", "source": request["source"],
        "originalSettingsVerification": reference, "originalSettingsLog": records[0]["originalLog"],
        "PINKHA_DISABLE_LOCAL_PEER_DISCOVERY": main[0]["PINKHA_DISABLE_LOCAL_PEER_DISCOVERY"],
        "archiveOrLANRuntimeAccepted": False})
    return reference


def project_original_phase(runner, admission, preflight, build_settings):
    """Reuse the whole original phase; only its sourceMode label changes."""
    original = runner.K.read(Path(runner.__file__), 2*MIB).decode()
    node = next(value for value in ast.parse(original).body
                if isinstance(value, ast.FunctionDef) and value.name == "run_phase")
    source = ast.get_source_segment(original, node)
    label = 'sourceMode="application-v1"'
    require(source.count(label) == 1, "Original phase source-mode label changed")
    selected = source.replace(label, 'sourceMode="application-v3"', 1)
    namespace = dict(runner.__dict__, admission=admission, preflight=preflight, build_settings=build_settings,
                     source_snapshot=lambda execution, request, label: source_snapshot(runner, execution, request, label))
    exec(compile(selected, "original-owner-phase-with-explicit-v3-label", "exec"), namespace)
    return namespace["run_phase"], {"originalSHA256": hashlib.sha256(source.encode()).hexdigest(),
                                    "selectedSHA256": hashlib.sha256(selected.encode()).hexdigest(),
                                    "onlySourceChange": {"before": label, "after": 'sourceMode="application-v3"'}}
