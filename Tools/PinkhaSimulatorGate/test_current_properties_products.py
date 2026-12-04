"""Synthetic controller controls only; no accepted App/product/native fixture.

These exercise refusals and parser contracts. They never seal/admit a fabricated
product, invoke an Apple command, or count as native/Properties/UI acceptance.
"""
import argparse
import copy
import json
import os
from pathlib import Path
import plistlib
import tempfile
import unittest
from unittest import mock

import current_properties_products as current


class CurrentPropertiesProductControls(unittest.TestCase):
    def setUp(self):
        self.temporary = tempfile.TemporaryDirectory()
        self.addCleanup(self.temporary.cleanup)
        self.root = Path(self.temporary.name).resolve()
        self.app = self.root / "source"
        self.derived = self.root / "derived"
        self.flags = ["ARCHS=arm64", "ONLY_ACTIVE_ARCH=YES", "ENABLE_TESTABILITY=YES",
            "SWIFT_OPTIMIZATION_LEVEL=-Onone", "CODE_SIGNING_ALLOWED=YES", "CODE_SIGNING_REQUIRED=YES",
            "CODE_SIGN_IDENTITY=-", "PROVISIONING_PROFILE_SPECIFIER=",
            "SWIFT_ACTIVE_COMPILATION_CONDITIONS=$(inherited) " + " ".join(sorted(current.CURRENT_DEFINES))]
        self.host = "host_1111111111111111"
        self.job = "job_111111111111"

    def argv(self, role="native"):
        derived = self.derived if role == "native" else self.derived.with_name(self.derived.name + "-ui")
        return ["xcodebuild", "build-for-testing", "-project",
            str(self.app / ("Anytype.xcodeproj" if role == "native" else current.UI_PROJECT)),
            "-scheme", "Anytype" if role == "native" else "PinkhaPrebuiltUI",
            "-configuration", "Release-Anytype", "-destination", "generic/platform=iOS Simulator",
            "-parallel-testing-enabled", "NO", "-derivedDataPath", str(derived),
            "-disableAutomaticPackageResolution", "-onlyUsePackageVersionsFromResolvedFile",
            *(["-only-testing:AnytypeTests/TorahNativeDerivedProductIntegrationTests",
               "-only-testing:AnytypeTests/TorahStage2TypePreservationTests"] if role == "native" else
              ["-only-testing:PinkhaStage1AcceptanceUITests/" + method for method in current.UI_METHODS]),
            *self.flags]

    def test_actual_declared_native_and_ui_argv_contract(self):
        self.assertEqual(current.validate_argv(self.argv(), "native", self.app, self.derived), self.flags)
        self.assertEqual(current.validate_argv(self.argv("ui"), "ui", self.app,
            self.derived.with_name(self.derived.name + "-ui")), self.flags)

    def test_missing_postflight_or_one_ui_method_is_rejected(self):
        for role, missing in (("native", "TorahStage2TypePreservationTests"),
                              ("ui", "testRemainingUniversalTypePickersAndMixedSet")):
            argv = [value for value in self.argv(role) if missing not in value]
            derived = self.derived if role == "native" else self.derived.with_name(self.derived.name + "-ui")
            with self.subTest(role=role), self.assertRaises(ValueError):
                current.validate_argv(argv, role, self.app, derived)

    def test_conflicting_duplicate_or_alternate_conditions_fail(self):
        for extra in ("ENABLE_TESTABILITY=NO", "ENABLE_TESTABILITY=YES", "OTHER_SWIFT_FLAGS=-D FIXTURE",
                      "TEST_HOST=/different/App", "SWIFT_EXEC=/different/swiftc", "EXCLUDED_SOURCE_FILE_NAMES=*.swift"):
            with self.subTest(extra=extra), self.assertRaises(ValueError):
                current.validate_argv([*self.argv(), extra], "native", self.app, self.derived)
        for suffix in (" DEBUG", " PINKHA_MANAGED_UNIFIED_ACCEPTANCE", " PINKHA_NATIVE_T2_AUTHORIZED_READ_FIXTURE"):
            argv = self.argv(); argv[-1] += suffix
            with self.subTest(suffix=suffix), self.assertRaises(ValueError):
                current.validate_argv(argv, "native", self.app, self.derived)

    def test_xcconfig_missing_lock_and_foreign_scheme_fail(self):
        variants = [[*self.argv(), "-xcconfig", "/tmp/override.xcconfig"],
                    [v for v in self.argv() if v != "-onlyUsePackageVersionsFromResolvedFile"],
                    ["Other" if v == "Anytype" else v for v in self.argv()],
                    [*self.argv(), "-skip-testing:AnytypeTests/TorahStage2TypePreservationTests"]]
        for argv in variants:
            with self.subTest(argv=argv), self.assertRaises(ValueError):
                current.validate_argv(argv, "native", self.app, self.derived)

    def test_inherited_compiler_or_fixture_environment_fails(self):
        base = dict(DEVELOPER_DIR="/Applications/Xcode.app/Contents/Developer",
                    PINKHA_ANY_NATIVE_ARTIFACT="verified-unified-managed-complete-rich-v1")
        current.validate_environment(base, base["DEVELOPER_DIR"], base["PINKHA_ANY_NATIVE_ARTIFACT"])
        for key, value in (("GITHUB_RUN_ID", "123"), ("SWIFT_ACTIVE_COMPILATION_CONDITIONS", "DEBUG"),
                           ("XCODE_XCCONFIG_FILE", "/tmp/x"), ("PINKHA_NATIVE_T2_AUTHORIZED_READ_FIXTURE", "1"),
                           ("PINKHA_MANAGED_UNIFIED_ACCEPTANCE", "1"), ("TORAH_INSPECTOR_KIT_ROOT", "/other")):
            with self.subTest(key=key), self.assertRaises(ValueError):
                current.validate_environment(dict(base, **{key: value}), base["DEVELOPER_DIR"], base["PINKHA_ANY_NATIVE_ARTIFACT"])

    def test_actual_environment_capture_cannot_hide_other_swift_flags(self):
        environment = dict(DEVELOPER_DIR="/Applications/Xcode.app/Contents/Developer",
            PINKHA_ANY_NATIVE_ARTIFACT="verified-unified-managed-complete-rich-v1",
            OTHER_SWIFT_FLAGS="-D PINKHA_MANAGED_UNIFIED_ACCEPTANCE")
        with mock.patch.dict(os.environ, environment, clear=True):
            captured = current.observed_environment()
        self.assertEqual(captured["OTHER_SWIFT_FLAGS"], environment["OTHER_SWIFT_FLAGS"])
        with self.assertRaises(ValueError):
            current.validate_environment(captured, environment["DEVELOPER_DIR"], environment["PINKHA_ANY_NATIVE_ARTIFACT"])

    def test_sdk_check_admits_only_canonical_default_or_explicit_contract(self):
        argv = [current.SDK_INTERPRETER, str(self.app / "Tools/Hanlin/prepare_sdk.py"), "--mode", "application-v1", "--check"]
        self.assertTrue(current.validate_sdk_argv(argv, self.app)["--check"])
        current.validate_sdk_argv([*argv, "--application-contract", "Tools/Hanlin/application-source.json"], self.app)
        current.validate_sdk_argv([*argv, "--source", "/original/read-only/source", "--application-cache", "/original/cache"], self.app)
        for extra in (["--application-contract", "/tmp/alternate.json"],
                      ["--application-contract", "Tools/Hanlin/application-source.json", "--application-contract", "Tools/Hanlin/application-source.json"],
                      ["--mode", "packages-v1"], ["--help"], ["--source-cache", "/other"], ["--check"]):
            with self.subTest(extra=extra), self.assertRaises(ValueError):
                current.validate_sdk_argv([*argv, *extra], self.app)

    def test_compiler_sdk_and_app_metadata_must_match_actual_toolchain(self):
        # Empty directories model path equality only; no SDK or compiler runs.
        sdk = self.root / "selected-sdk"; sdk.mkdir()
        other = self.root / "other-sdk"; other.mkdir()
        toolchain = dict(developerDirectory="/selected/Developer", simulatorSDK=str(sdk),
                         simulatorSDKVersion="27.2", xcode="Xcode 27.2\nBuild version 27B52")
        line = "/selected/Developer/usr/bin/swiftc -target arm64-apple-ios27.0-simulator -sdk " + str(sdk)
        line += " " + " ".join("-D " + name for name in sorted(current.CURRENT_DEFINES | {"RELEASE_ANYTYPE"}))
        self.assertIn("RELEASE_ANYTYPE", current.compiler_toolchain({"line": line}, "Anytype", toolchain)["effectiveSwiftConditions"])
        with self.assertRaises(ValueError):
            current.compiler_toolchain({"line": line.replace(str(sdk), str(other))}, "Anytype", toolchain)
        info = dict(DTSDKName="iphonesimulator27.2", DTXcodeBuild="27B52")
        self.assertEqual(current.app_toolchain(info, toolchain), info)
        for changed in (dict(info, DTSDKName="iphonesimulator27.0"), dict(info, DTXcodeBuild="old")):
            with self.subTest(changed=changed), self.assertRaises(ValueError):
                current.app_toolchain(changed, toolchain)

    def test_old_minimal_or_failed_build_receipt_cannot_qualify(self):
        old = dict(schema="pinkha-current-original-app-build-v1", status="FAILED", exitCode=65,
                   sourceCommit="1" * 40, sourceTree="2" * 40)
        for receipt in (old, dict(old, status="PASS", exitCode=0), {"returncode": 0}):
            with self.subTest(receipt=receipt), self.assertRaises(ValueError):
                current.validate_build_command(receipt, "native", {}, self.derived, b"** TEST BUILD SUCCEEDED **")

    def test_package_pin_is_unique_and_exact_revision(self):
        row = dict(identity="torahinspectorkit", state={"revision": "1" * 40})
        self.assertEqual(current.pin_revision(json.dumps({"pins": [row]}), "torahinspectorkit"), "1" * 40)
        for rows in ([], [row, row], [dict(identity="torahinspectorkit", state={"version": "1.0"})]):
            with self.subTest(rows=rows), self.assertRaises(ValueError):
                current.pin_revision(json.dumps({"pins": rows}), "torahinspectorkit")

    def test_sdk_file_change_after_check_cannot_become_new_baseline(self):
        before = dict(entries={"Sources/Original.swift": {"bytes": 12, "sha256": "1" * 64}})
        raw = current.canonical(before)
        check = dict(physicalSDKBefore={"sha256": current.origin.digest(raw)},
                     physicalSDKAfterSHA256=current.origin.digest(raw))
        current.validate_checked_sdk(check, raw, before)
        changed = copy.deepcopy(before); changed["entries"]["Sources/Original.swift"]["sha256"] = "2" * 64
        with self.assertRaises(ValueError):
            current.validate_checked_sdk(check, raw, changed)
        with self.assertRaises(ValueError):
            current.validate_checked_sdk(dict(check, physicalSDKAfterSHA256="3" * 64), raw, before)

    def test_descriptor_paths_cannot_escape_or_select_another_host_or_bundle(self):
        # Parser-only metadata in a plain directory; this is not a compiled App
        # and cannot pass capture-build, signature, product or source admission.
        products = self.root / "descriptor-control"; host = products / "host"; host.mkdir(parents=True)
        (host / "Info.plist").write_bytes(plistlib.dumps({"CFBundleExecutable": "control"}))
        bundle = host / "PlugIns/AnytypeTests.xctest"
        item = dict(BlueprintName="AnytypeTests", TestHostPath="__TESTROOT__/host",
                    TestBundlePath="__TESTHOST__/PlugIns/AnytypeTests.xctest", DependentProductPaths=[])
        result = current.descriptor_binding(plistlib.dumps({"target": item}), products, "AnytypeTests", host, bundle)
        self.assertEqual(result["testBundleRelativePath"], "host/PlugIns/AnytypeTests.xctest")
        for changes in ({"TestHostPath": "__TESTROOT__/other-host"},
                        {"TestBundlePath": "__TESTROOT__/different.xctest"},
                        {"TestHostPath": "__TESTROOT__/../foreign"},
                        {"TestHostPath": str(host)}, {"UseDestinationArtifacts": True},
                        {"DependentProductPaths": ["__TESTROOT__/missing-product"]}):
            with self.subTest(changes=changes), self.assertRaises(ValueError):
                current.descriptor_binding(plistlib.dumps({"target": dict(item, **changes)}),
                                           products, "AnytypeTests", host, bundle)

    def project(self):
        return dict(rootObject="project", objects={
            "project": dict(mainGroup="main"),
            "main": dict(isa="PBXGroup", children=["sync", "module"], sourceTree="<group>"),
            "sync": dict(isa="PBXFileSystemSynchronizedRootGroup", path="AnytypeTests", sourceTree="<group>", exceptions=["exc"]),
            "exc": dict(isa="PBXFileSystemSynchronizedBuildFileExceptionSet", target="tests", membershipExceptions=["Helpers/Old.swift"]),
            "module": dict(isa="PBXFileReference", path="Modules/Original/Retained.swift", sourceTree="SOURCE_ROOT"),
            "tests": dict(isa="PBXNativeTarget", name="AnytypeTests", fileSystemSynchronizedGroups=["sync"],
                          buildPhases=["sources"], buildConfigurationList="configs"),
            "sources": dict(isa="PBXSourcesBuildPhase", files=["moduleBuild"]),
            "moduleBuild": dict(isa="PBXBuildFile", fileRef="module"),
            "configs": dict(buildConfigurations=["release"]),
            "release": dict(buildSettings={}),
        })

    def test_membership_keeps_explicit_modules_excludes_only_original_exception_and_matches_git_case(self):
        tracked = ["AnyTypeTests/Pinkha/Current.swift", "AnyTypeTests/Helpers/Old.swift", "Modules/Original/Retained.swift"]
        self.assertEqual(current.target_membership(self.project(), self.app, self.app / "Anytype.xcodeproj", tracked,
            "AnytypeTests"), ["AnyTypeTests/Pinkha/Current.swift", "Modules/Original/Retained.swift"])

    def test_membership_rejects_case_aliases_missing_explicit_source_and_conditional_exclusion(self):
        tracked = ["AnyTypeTests/Pinkha/Current.swift", "Modules/Original/Retained.swift"]
        with self.assertRaises(ValueError):
            current.target_membership(self.project(), self.app, self.app / "Anytype.xcodeproj",
                [*tracked, "anytypetests/pinkha/current.swift"], "AnytypeTests")
        with self.assertRaises(ValueError):
            current.target_membership(self.project(), self.app, self.app / "Anytype.xcodeproj", tracked[:1], "AnytypeTests")
        value = self.project(); value["objects"]["release"]["buildSettings"]["EXCLUDED_SOURCE_FILE_NAMES"] = "*"
        with self.assertRaises(ValueError):
            current.target_membership(value, self.app, self.app / "Anytype.xcodeproj", tracked, "AnytypeTests")

    def test_filelist_handles_quoted_paths_and_rejects_duplicate_case_or_multiple_tokens(self):
        self.assertEqual(current.parse_filelist(b'"/source with spaces/Whole.swift"\n/source/Other.swift\n'),
                         ["/source with spaces/Whole.swift", "/source/Other.swift"])
        for raw in (b"", b"relative.swift\n", b"/source/Whole.swift /source/Other.swift\n",
                    b"/source/Whole.swift\n/source/whole.swift\n"):
            with self.subTest(raw=raw), self.assertRaises(ValueError):
                current.parse_filelist(raw)

    def test_actual_compiler_line_requires_exact_module_list_and_unique_invocation(self):
        filelist = Path("/original/AnytypeTests.SwiftFileList")
        line = "/Xcode/usr/bin/swiftc -module-name AnytypeTests @" + str(filelist)
        value = current.compiler_invocation(("prefix\n" + line + "\n").encode(), "AnytypeTests", filelist)
        self.assertEqual(value["lineNumber"], 2)
        self.assertEqual(value["lineSHA256"], current.origin.digest(line.encode()))
        for raw in ((line + "\n" + line).encode(), line.replace("AnytypeTests", "OtherTarget").encode(), b"write-file-list only"):
            with self.subTest(raw=raw), self.assertRaises(ValueError):
                current.compiler_invocation(raw, "AnytypeTests", filelist)

    def witness(self, role="native"):
        return dict(schema=current.BUILD_SCHEMA, status="PRODUCT_CAPTURED_TESTS_NOT_RUN", role=role,
            sourceSHA="1" * 40, inputs={"sha256": "2" * 64}, testsExecuted=0,
            startedAt="2026-12-04T00:01:00+00:00", commandStartedAt="2026-12-04T00:01:00+00:00",
            commandFinishedAt="2026-12-04T00:02:00+00:00", captureStartedAt="2026-12-04T00:03:00+00:00",
            finishedAt="2026-12-04T00:04:00+00:00")

    def terminal(self, output, **changes):
        job = dict(id=self.job, type="job_result", tool="script_run", source="script_run@" + self.host, host=self.host,
            status="succeeded", exit_code=0, error=None, output_truncated=False,
            started_at="2026-12-04T00:00:00+00:00", finished_at="2026-12-04T00:05:00+00:00", output=output)
        job.update(changes)
        return current.canonical(dict(ok=True, job=job))

    def test_one_or_two_actual_markers_have_exact_role_and_byte_binding(self):
        raw = current.canonical(self.witness())
        marker = current.marker_for(raw)
        self.assertEqual(current.authenticated_build(raw, self.terminal(marker), self.job, self.host)["id"], self.job)
        other = current.marker_for(current.canonical(self.witness("ui")))
        current.authenticated_build(raw, self.terminal(marker + "\n" + other), self.job, self.host,
                                    expected_markers=[marker, other])
        for output in (marker + "\n" + marker, other, marker + "\n" + other):
            with self.subTest(output=output), self.assertRaises(ValueError):
                current.authenticated_build(raw, self.terminal(output), self.job, self.host)

    def test_replayed_changed_or_out_of_window_capture_fails(self):
        for changes in ({"captureStartedAt": "2026-12-04T00:01:30+00:00"},
                        {"finishedAt": "2026-12-04T00:06:00+00:00"},
                        {"startedAt": "2026-12-03T23:59:00+00:00"}):
            raw = current.canonical(dict(self.witness(), **changes))
            with self.subTest(changes=changes), self.assertRaises(ValueError):
                current.authenticated_build(raw, self.terminal(current.marker_for(raw)), self.job, self.host)
        original = current.canonical(self.witness())
        changed = current.canonical(dict(self.witness(), sourceSHA="3" * 40))
        with self.assertRaises(ValueError):
            current.authenticated_build(changed, self.terminal(current.marker_for(original)), self.job, self.host)
        with self.assertRaises(ValueError):
            current.authenticated_build(original, self.terminal(current.marker_for(original),
                started_at="2026-12-04T00:06:00+00:00", finished_at="2026-12-04T00:07:00+00:00"), self.job, self.host)

    def test_failed_truncated_wrong_host_or_missing_error_terminal_fails(self):
        raw = current.canonical(self.witness()); marker = current.marker_for(raw)
        for changes in ({"status": "failed"}, {"exit_code": 1}, {"output_truncated": True},
                        {"host": "host_2222222222222222"}, {"error": ""}):
            with self.subTest(changes=changes), self.assertRaises(ValueError):
                current.authenticated_build(raw, self.terminal(marker, **changes), self.job, self.host)
        value = current.decode(self.terminal(marker)); del value["job"]["error"]
        with self.assertRaises(ValueError):
            current.authenticated_build(raw, current.canonical(value), self.job, self.host)

    def test_partial_or_nonlocal_current_intake_is_rejected_before_file_access(self):
        for values in ((Path("/missing.json"), None, None, None),
                       (Path("/missing.json"), "1" * 64, self.job, "job_222222222222")):
            args = argparse.Namespace(current_properties_products=values[0], current_properties_products_sha256=values[1],
                current_native_job_id=values[2], current_ui_job_id=values[3], lane="properties-set", language="en")
            with self.subTest(values=values), self.assertRaises(ValueError):
                current.from_arguments(args, self.app, self.root, None, None)
        self.assertIsNone(current.from_arguments(argparse.Namespace(), self.app, self.root, None, None))

    def test_original_reference_is_single_snapshot_and_detects_replacement(self):
        path = self.root / "original.json"; path.write_bytes(b'{"original":1}')
        reference = current.reference(path)
        self.assertEqual(current.original(reference), b'{"original":1}')
        path.write_bytes(b'{"original":2}')
        with self.assertRaises(ValueError):
            current.original(reference)

    def test_retained_command_log_and_filelist_must_still_exist_with_original_bytes(self):
        for role in ("command", "log", "filelist"):
            path = self.root / (role + ".raw"); path.write_bytes(b"original retained bytes\n")
            ref = current.reference(path); pair = dict(original=ref, retained=ref)
            self.assertEqual(current.retained_bytes(pair), b"original retained bytes\n")
            path.write_bytes(b"changed retained bytes\n")
            with self.subTest(role=role, change="modified"), self.assertRaises(ValueError):
                current.retained_bytes(pair)
            path.unlink()
            with self.subTest(role=role, change="missing"), self.assertRaises(ValueError):
                current.retained_bytes(pair)

    def test_readback_rejects_a_filelist_witness_from_another_target(self):
        path = self.root / "target.SwiftFileList"; path.write_bytes(b"/source/Whole.swift\n")
        ref = current.reference(path)
        record = dict(fileList=dict(original=ref, retained=ref), invocation={}, sources={})
        raw_log = ("/Xcode/swiftc -module-name DifferentTarget @" + str(path) + "\n").encode()
        with self.assertRaises(ValueError):
            current.verify_compiler_record("AnytypeTests", record, raw_log, self.app, self.derived,
                                           {"AnytypeTests": ["Whole.swift"]}, {})

    def test_seal_readback_rejects_missing_target_evidence_before_product_access(self):
        value = dict(schema=current.BUILD_SCHEMA, status="PRODUCT_CAPTURED_TESTS_NOT_RUN", role="native",
            testsExecuted=0, nativeAcceptance=False, uiAcceptance=False, releaseAcceptance=False,
            products=str(self.derived / "Build/Products"), sourceSHA="1" * 40)
        inputs = dict(source={"appPath": str(self.app), "sourceSHA": "1" * 40}, derived=str(self.derived))
        for compiler in (None, {"Anytype": {}}, {"DifferentTarget": {}}):
            candidate = dict(value)
            if compiler is not None:
                candidate["compiler"] = compiler
            with self.subTest(compiler=compiler), self.assertRaises(ValueError):
                current.verify_build_witness(candidate, inputs)


if __name__ == "__main__":
    unittest.main()
