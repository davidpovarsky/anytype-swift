#!/usr/bin/env python3
"""Source-integrity controls only: temporary Git fixtures, no SDK installation.

The unchanged canonical install/native helper bytes are loaded for their pure
path/catalog calculations. The original installer boundary is mocked explicitly;
these controls cannot establish native-artifact, resolver, app or runtime PASS.
"""
from __future__ import annotations

import copy
import hashlib
import importlib.util
import io
import json
import os
from pathlib import Path
import subprocess
import tempfile
import unittest
import zipfile
from unittest import mock

HERE = Path(__file__).resolve().parent
SPEC = importlib.util.spec_from_file_location("pinkha_application_integrity_under_test",
                                              HERE / "application_source.py")
APP = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(APP)
REVISION = "99cee455f07354153d12e5213e0be68b5bfc37ca"
ORIGINAL_HASHES = {
    "Scripts/SDK/install.py": "a3d48015fe40ac67c3e375fbfdf0404cd77c83ae17fdb6e01f975d5c868b4463",
    "Scripts/SDK/native_artifacts.py": "7aff0e079a3aa88bf68ff25323adae910fb15e43494754b4cf66caf412774334",
    "Scripts/SDK/generate_manifest.py": "95dfa6dfad00e006649f2db6e966d785ae5f89377d5fc12ffd397df9ac68ba23",
    "docs/native-artifacts.json": "da5eaca19ca815eea02a232593d5ab2201864577fbf36dd1ae1617a37c3ad4cb",
    "Scripts/SDK/generate_app_intents_resources.py":
        "91dda2e2969fb77bfb15ed597277b6430bb1c42cfb7413e2078dd38af6acb93b",
}
SELECTED16_HASHES = {
    "Package.swift": "c9c7e587d40e72059eef9d0ffd759b47186cd1f4a1ce4b516bd44e580bb38cf2",
    "docs/agent-sdk/unified-package-manifest.json":
        "594d3444b9c624f359853a2096efe24e61e417875cb01e5ca44459f95681d891",
}


def identity_row(body):
    return {"gitBlob": APP.git_blob(body), "bytes": len(body), "sha256": APP.digest(body)}


class ApplicationSourceIntegrityTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        repository = os.environ.get("PINKHA_HANLIN_CONTROL_REPOSITORY")
        if not repository:
            raise unittest.SkipTest("Set PINKHA_HANLIN_CONTROL_REPOSITORY to the canonical offline Git object source")
        cls.originals = {}
        for name, expected in ORIGINAL_HASHES.items():
            body = subprocess.run(
                ["git", "--no-replace-objects", "-C", repository, "show", REVISION + ":" + name],
                check=True, stdout=subprocess.PIPE, stderr=subprocess.PIPE,
                env={**os.environ, "GIT_NO_LAZY_FETCH": "1", "GIT_OPTIONAL_LOCKS": "0"},
            ).stdout
            if APP.digest(body) != expected:
                raise AssertionError("The source control would use altered canonical helper bytes: " + name)
            cls.originals[name] = body

        source = os.environ.get("PINKHA_WIDGET_CONTROL_QUALIFICATION")
        if not source:
            raise RuntimeError("Set PINKHA_WIDGET_CONTROL_QUALIFICATION to the shared original archive proof")
        raw = Path(source).read_bytes()
        if APP.digest(raw) != "00836c46486e0aad42d4235387f8f5d3b0d1cef3d0f2ceb6d985cde059711b51":
            raise AssertionError("The original widget archive proof changed")
        cls.widgetProof = json.loads(raw)
        archive = (Path(source).parent / cls.widgetProof["archive"]["filename"]).read_bytes()
        if len(archive) != 40472 or APP.digest(archive) != cls.widgetProof["archive"]["sha256"]:
            raise AssertionError("The shared original widget archive changed")
        cls.widgetBodies = {}
        with zipfile.ZipFile(io.BytesIO(archive)) as original:
            for name, row in cls.widgetProof["preparedSourceFiles"].items():
                body = original.read(row["archiveMember"])
                if len(body) != row["bytes"] or APP.digest(body) != row["sha256"]:
                    raise AssertionError("An original widget member differs from the independent proof")
                cls.widgetBodies[name] = body

    def setUp(self):
        self.temp = tempfile.TemporaryDirectory(prefix="pinkha-source-integrity-control-")
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        self.checkout = self.root / "Dependencies/Hanlin"
        self.checkout.mkdir(parents=True)
        self.git("init", "-q")
        self.git("remote", "add", "origin", APP.REPOSITORY)
        self.write(".gitignore", ".hanlin-sdk/\n.build/\n.swiftpm/\n")
        self.write(".gitattributes", "* -text\n")
        for name, body in self.originals.items():
            self.write(name, body)
        self.write("Package.swift", "// ORIGINAL FIXTURE SOURCE; NEVER COMPILED\n")
        self.write("docs/agent-sdk/unified-package-manifest.json", '{"fixture":"original source"}\n')
        self.write("Packages/Fixture/Package.swift", "// SOURCE CONTROL ONLY\n")
        self.write("AI_HLY/Fixture.swift", "// immutable original fixture\n")
        self.write("AI_HLY/Downstream/SDK/HanlinApplicationContext.swift", "// fixture API identity\n")
        self.write("SharedHeaders/fixture.h", "/* immutable source control */\n")
        self.write("Unselected/unused.swift", "// intentionally unselected sparse source\n")
        self.git("add", "--all")
        self.git("-c", "user.name=Source Integrity Fixture", "-c", "user.email=fixture@localhost",
                 "commit", "-q", "-m", "Source control fixture, not an SDK release")
        revision = self.git("rev-parse", "HEAD").strip()
        tree = self.git("rev-parse", "HEAD^{tree}").strip()
        self.description = {
            "name": "HanlinSDK",
            "products": [{"name": "HanlinApplication", "targets": ["AI_Hanlin"]}],
            "targets": [
                {"name": "AI_Hanlin", "type": "regular", "path": "AI_HLY",
                 "settings": [{"kind": {"headerSearchPath": {"_0": "../SharedHeaders"}}}]},
                {"name": "Libffi", "type": "binary",
                 "path": "Packages/HanlinExpoNativeAPI/Artifacts/Libffi.xcframework"},
            ],
        }
        self.contract = {
            "repository": APP.REPOSITORY, "revision": revision, "tree": tree,
            "destination": "Dependencies/Hanlin", "products": ["HanlinApplication"],
            "bootstrap": {name: identity_row(self.originals[name]) for name in APP.BOOTSTRAP},
            "generator": identity_row(self.originals[APP.GENERATOR]),
            "nativeCatalog": identity_row(self.originals[APP.NATIVE_CATALOG]),
            "manifestInputs": {"Packages/Fixture/Package.swift":
                               APP.digest((self.checkout / "Packages/Fixture/Package.swift").read_bytes())},
            "requiredOriginalSource": {
                "AI_HLY/Downstream/SDK/HanlinApplicationContext.swift":
                    identity_row((self.checkout / "AI_HLY/Downstream/SDK/HanlinApplicationContext.swift").read_bytes())
            },
        }
        self.installer, self.native = APP.original_helpers(self.checkout, self.contract)
        generated = {
            "Package.swift": b"// QUALIFIED FIXTURE PROFILE; NEVER COMPILED\n",
            "docs/agent-sdk/unified-package-manifest.json": APP.canonical_json({
                "applicationModule": "AI_Hanlin", "selectedProducts": self.contract["products"],
                "localPackageEdgesRemaining": 0, "inputs": self.contract["manifestInputs"],
                "applicationSourceCount": 2,
            }),
        }
        for name, body in generated.items():
            self.write(name, body)
        binaries = [self.description["targets"][1]]
        self.contract["profileQualification"] = {
            "status": "QUALIFIED_ORIGINAL_GENERATOR", "sourceRevision": revision, "sourceTree": tree,
            "selectedProducts": self.contract["products"],
            "generatedSHA256": {name: APP.digest(body) for name, body in generated.items()},
            "description": self.description,
            "descriptionSHA256": APP.digest(APP.canonical_json(self.description)),
            "originalDescriptionSHA256": APP.digest(APP.canonical_json(self.description)),
            "targetCount": 2, "binaryTargets": binaries, "managedNativeTargets": ["Libffi"],
            "sourcePaths": self.installer.selected_source_paths(self.checkout, self.description),
            "receiptSHA256": "0" * 64,
            "nativePreparedSourceQualification": {
                "status": "QUALIFIED_ORIGINAL_PUBLISHED_SUPPORT",
                "target": "HanlinExpoWidgetRuntimeSupport",
                "sourceRevision": revision, "sourceTree": tree,
                "archiveSHA256": self.widgetProof["archive"]["sha256"],
                "archiveBytes": self.widgetProof["archive"]["bytes"],
                "filesSHA256": self.widgetProof["preparedSourceSHA256"],
                "bindingSHA256": "00836c46486e0aad42d4235387f8f5d3b0d1cef3d0f2ceb6d985cde059711b51",
            },
        }
        self.closure = APP.profile_closure(self.checkout, self.contract, self.installer, self.native)
        self.receipt = {
            "state": "installed", "repository": APP.REPOSITORY, "revision": revision,
            "products": self.contract["products"], "packageName": "HanlinSDK",
            "hostRelativePath": "Dependencies/Hanlin", "checkoutMode": "sparse",
            "generatedSHA256": self.closure["profile"]["generatedSHA256"],
            "binaryTargets": self.closure["binaryTargets"],
            "managedNativeTargets": self.closure["managedNativeTargets"],
            "sourcePaths": self.closure["sourcePaths"], "sparsePatterns": self.closure["sparsePatterns"],
        }
        self.save_receipt()
        self.write(APP.NATIVE_INSTALLATION, json.dumps({
            "paths": self.closure["nativePaths"],
            "preparedSourceSHA256": {},
            "fixture": "SOURCE CONTROL ONLY; NO NATIVE ASSETS INSTALLED",
        }))

    def git(self, *arguments):
        return subprocess.run(
            ["git", "--no-replace-objects", "-C", str(self.checkout), *arguments],
            check=True, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True,
            env={**os.environ, "GIT_NO_LAZY_FETCH": "1", "GIT_TERMINAL_PROMPT": "0"},
        ).stdout

    def write(self, name, value):
        path = self.checkout / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(value.encode() if isinstance(value, str) else value)

    def save_receipt(self):
        self.write(APP.INSTALLATION, json.dumps(self.receipt))

    def inspect(self):
        with mock.patch.object(APP, "invoke_original", return_value=copy.deepcopy(self.receipt)) as delegate:
            result = APP.inspect_application(self.root, self.contract, APP.canonical_json(self.contract),
                                             Path("unused-fixture-installer"), Path("unused-fixture-lock"))
        return result, delegate

    def denied(self, *, before_delegate=False):
        with mock.patch.object(APP, "invoke_original", return_value=copy.deepcopy(self.receipt)) as delegate:
            with self.assertRaises(ValueError):
                APP.inspect_application(self.root, self.contract, APP.canonical_json(self.contract),
                                        Path("unused-fixture-installer"), Path("unused-fixture-lock"))
            if before_delegate:
                delegate.assert_not_called()


    def refresh_fixture_scope(self):
        """Bind newly committed fixture inputs using the original pure helpers."""
        revision = self.git("rev-parse", "HEAD").strip()
        tree = self.git("rev-parse", "HEAD^{tree}").strip()
        self.contract.update(revision=revision, tree=tree)
        profile = self.contract["profileQualification"]
        profile["nativePreparedSourceQualification"].update(sourceRevision=revision, sourceTree=tree)
        binaries = [target for target in self.description["targets"] if target["type"] == "binary"]
        catalog = self.native.load_catalog(self.checkout / APP.NATIVE_CATALOG)
        profile.update({
            "sourceRevision": revision, "sourceTree": tree,
            "description": self.description,
            "descriptionSHA256": APP.digest(APP.canonical_json(self.description)),
            "originalDescriptionSHA256": APP.digest(APP.canonical_json(self.description)),
            "targetCount": len(self.description["targets"]), "binaryTargets": binaries,
            "managedNativeTargets": sorted(target["name"] for target in binaries
                                            if target["name"] in catalog["requiredTargets"]),
            "sourcePaths": self.installer.selected_source_paths(self.checkout, self.description),
        })
        self.closure = APP.profile_closure(self.checkout, self.contract, self.installer, self.native)
        self.receipt.update(revision=revision)
        for name in ("binaryTargets", "managedNativeTargets", "sourcePaths", "sparsePatterns"):
            self.receipt[name] = self.closure[name]
        self.save_receipt()
        previous = json.loads((self.checkout / APP.NATIVE_INSTALLATION).read_bytes())
        previous["paths"] = self.closure["nativePaths"]
        self.write(APP.NATIVE_INSTALLATION, json.dumps(previous))

    def test_valid_fixture_uses_original_pure_helpers_and_existing_entry(self):
        self.assertEqual(self.closure["sourcePaths"], ["AI_HLY", "SharedHeaders"])
        result, delegate = self.inspect()
        self.assertTrue(result["sourceIntegrity"]["indexEqualsHead"])
        self.assertTrue(result["sourceIntegrity"]["requiredCoverageChecked"])
        self.assertEqual(result["sourceIntegrity"]["observedTrackedFiles"],
                         len(APP.committed_entries(self.checkout)))
        self.assertEqual(result["acceptance"], "ORIGINAL_INSTALLATION_AND_PHYSICAL_SOURCE_INVENTORY_ONLY")
        delegate.assert_called_once()
        self.assertTrue(delegate.call_args.kwargs["check"])

    def test_paired_generated_output_and_receipt_forgery_is_denied_before_delegate(self):
        original_receipt = copy.deepcopy(self.receipt)
        for name in APP.GENERATED:
            with self.subTest(output=name):
                body = (self.checkout / name).read_bytes()
                self.write(name, body + b"\n")
                self.receipt["generatedSHA256"] = dict(original_receipt["generatedSHA256"])
                self.receipt["generatedSHA256"][name] = APP.digest(body + b"\n")
                self.save_receipt()
                self.denied(before_delegate=True)
                self.write(name, body)
                self.receipt = copy.deepcopy(original_receipt)
                self.save_receipt()

    def test_empty_changed_and_duplicate_native_target_lists_are_denied(self):
        original = copy.deepcopy(self.receipt)
        for field in ("binaryTargets", "managedNativeTargets"):
            for value in ([], ["UnknownNativeTarget"], ["Libffi", "Libffi"]):
                with self.subTest(field=field, value=value):
                    self.receipt = copy.deepcopy(original)
                    self.receipt[field] = value
                    self.save_receipt()
                    self.denied(before_delegate=True)

    def test_missing_native_installation_membership_is_denied(self):
        self.write(APP.NATIVE_INSTALLATION, json.dumps({"paths": {}, "preparedSourceSHA256": {}}))
        self.denied(before_delegate=True)

    def test_mutable_source_paths_and_sparse_patterns_cannot_drop_original_coverage(self):
        original = copy.deepcopy(self.receipt)
        for field in ("sourcePaths", "sparsePatterns"):
            with self.subTest(field=field):
                self.receipt = copy.deepcopy(original)
                self.receipt[field] = []
                self.save_receipt()
                self.denied(before_delegate=True)

    def test_assume_unchanged_cannot_hide_modified_selected_body(self):
        name = "AI_HLY/Fixture.swift"
        self.git("update-index", "--assume-unchanged", "--", name)
        self.write(name, "// changed but hidden from status\n")
        self.assertEqual(self.git("status", "--porcelain", "--", name), "")
        self.denied()

    def test_skip_worktree_cannot_hide_missing_selected_source(self):
        name = "AI_HLY/Fixture.swift"
        self.git("update-index", "--skip-worktree", "--", name)
        (self.checkout / name).unlink()
        self.assertEqual(self.git("status", "--porcelain", "--", name), "")
        self.denied()

    def test_original_header_search_path_is_required(self):
        name = "SharedHeaders/fixture.h"
        self.git("update-index", "--skip-worktree", "--", name)
        (self.checkout / name).unlink()
        self.assertEqual(self.git("status", "--porcelain", "--", name), "")
        self.denied()

    def test_index_blob_cannot_replace_committed_source_authority(self):
        self.write("AI_HLY/Fixture.swift", "// staged substitute\n")
        self.git("add", "--", "AI_HLY/Fixture.swift")
        self.denied()

    def test_index_mode_cannot_replace_committed_source_mode(self):
        self.git("update-index", "--chmod=+x", "--", "AI_HLY/Fixture.swift")
        self.denied()

    def test_assume_unchanged_cannot_hide_physical_executable_change(self):
        name = "AI_HLY/Fixture.swift"
        self.git("update-index", "--assume-unchanged", "--", name)
        path = self.checkout / name
        path.chmod(path.stat().st_mode | 0o111)
        self.assertEqual(self.git("status", "--porcelain", "--", name), "")
        self.denied()

    def test_unselected_sparse_source_may_be_absent_but_materialized_edits_are_rejected(self):
        name = "Unselected/unused.swift"
        self.git("update-index", "--skip-worktree", "--", name)
        (self.checkout / name).unlink()
        result, _ = self.inspect()
        self.assertTrue(result["sourceIntegrity"]["requiredCoverageChecked"])
        self.write(name, "// unselected but materialized changed source\n")
        self.denied()

    def test_independent_checkout_policy_rejects_a_git_file(self):
        gitdir = self.checkout / ".git"
        moved = self.root / "fixture-git-directory"
        gitdir.rename(moved)
        gitdir.write_text("gitdir: " + str(moved) + "\n")
        self.denied(before_delegate=True)

    def test_incomplete_description_remains_a_closed_gate(self):
        for state in ("PENDING_ORIGINAL_DESCRIPTION", "PENDING_ORIGINAL_GENERATOR"):
            with self.subTest(state=state):
                self.contract["profileQualification"]["status"] = state
                self.denied(before_delegate=True)

    def test_original_native_scope_is_not_relabelled_as_runtime_acceptance(self):
        result, _ = self.inspect()
        self.assertNotIn("runtimeAcceptance", result)
        self.assertNotIn("nativeAcceptance", result)
        self.assertEqual(result["mode"], "application-v1")
        self.assertEqual(result["products"], self.contract["products"])

    def test_retained_actual_selected16_output_hashes_are_accepted_without_execution(self):
        source = os.environ.get("PINKHA_SELECTED16_CONTROL_EXPORT")
        if not source:
            self.skipTest("Set PINKHA_SELECTED16_CONTROL_EXPORT to the already closed graph exports")
        for name, expected in SELECTED16_HASHES.items():
            path = Path(source) / Path(name).name
            body = path.read_bytes()
            self.assertEqual(APP.digest(body), expected)
            self.write(name, body)
        closure = {"profile": {"generatedSHA256": SELECTED16_HASHES}}
        APP.verify_generated_profile(self.checkout, closure)
        self.write("Package.swift", (self.checkout / "Package.swift").read_bytes() + b"\n")
        with self.assertRaises(ValueError):
            APP.verify_generated_profile(self.checkout, closure)

    def test_hidden_original_app_intents_generator_is_rejected_before_any_delegate(self):
        selected = self.installer.APP_INTENTS_HOST_RESOURCES
        target = "Packages/HanlinWidgetSDK/Sources/HanlinScriptingWidgets"
        self.write(target + "/Fixture.swift", "// source control only\n")
        self.write(selected + "/fixture.json", '{"fixture":true}\n')
        self.git("add", "--", target, selected)
        self.git("-c", "user.name=Source Integrity Fixture", "-c", "user.email=fixture@localhost",
                 "commit", "-q", "-m", "Add selected fixture paths for the original App Intents check")
        self.description["targets"].append({
            "name": "HanlinScriptingWidgets", "type": "regular", "path": target,
        })
        self.refresh_fixture_scope()
        self.assertIn(selected, self.closure["sourcePaths"])
        name = "Scripts/SDK/generate_app_intents_resources.py"
        self.assertEqual(APP.digest((self.checkout / name).read_bytes()), ORIGINAL_HASHES[name])
        self.git("update-index", "--assume-unchanged", "--", name)
        self.write(name, 'raise SystemExit("ALTERED SOURCE MUST NEVER EXECUTE")\n')
        self.assertEqual(self.git("status", "--porcelain", "--", name), "")
        self.denied(before_delegate=True)

    def test_original_check_cannot_change_source_after_the_authenticated_inventory(self):
        name = "Scripts/SDK/generate_app_intents_resources.py"
        self.git("update-index", "--assume-unchanged", "--", name)
        def delegate(*_arguments, **_options):
            self.write(name, "# changed during mocked original check; never executed\n")
            return copy.deepcopy(self.receipt)
        with mock.patch.object(APP, "invoke_original", side_effect=delegate) as original:
            with self.assertRaises(ValueError):
                APP.inspect_application(self.root, self.contract, APP.canonical_json(self.contract),
                                        Path("unused-fixture-installer"), Path("unused-fixture-lock"))
            original.assert_called_once()

    def prepare_native_widget_fixture(self):
        paths = sorted(self.native.PREPARED_WIDGET_FILES)
        for name in paths:
            self.write(name, "TRACKED ORIGINAL FIXTURE; NO NATIVE ACCEPTANCE\n")
        self.git("add", "--", *paths)
        self.git("-c", "user.name=Source Integrity Fixture", "-c", "user.email=fixture@localhost",
                 "commit", "-q", "-m", "Add original managed widget path fixture")
        self.description["targets"].append({
            "name": "ExpoUI", "type": "binary",
            "path": "Packages/HanlinExpoRuntime/Artifacts/ExpoUI.xcframework",
            "dependencies": [], "settings": [], "resources": [], "packageAccess": False,
        })
        self.refresh_fixture_scope()
        # The real installer retains description order, while the qualification
        # binds managed membership in sorted order. Both include exactly two.
        self.receipt["managedNativeTargets"] = ["Libffi", "ExpoUI"]
        self.save_receipt()
        native_receipt = json.loads((self.checkout / APP.NATIVE_INSTALLATION).read_bytes())
        owned = {}
        for name in paths:
            # Read-only original archive payload used only as temporary test data.
            body = self.widgetBodies[name]
            self.write(name, body)
            owned[name] = APP.digest(body)
        native_receipt["preparedSourceSHA256"] = owned
        self.write(APP.NATIVE_INSTALLATION, json.dumps(native_receipt))
        return paths, native_receipt, owned

    def test_original_widget_exception_requires_exact_files_hashes_and_selected_owner(self):
        paths, native_receipt, owned = self.prepare_native_widget_fixture()
        result, delegate = self.inspect()
        self.assertEqual(result["sourceIntegrity"]["nativeManagedSourceSHA256"], owned)
        delegate.assert_called_once()

        with self.subTest(denied="changed-original-managed-file"):
            name = paths[0]
            before = (self.checkout / name).read_bytes()
            self.write(name, before + b"altered")
            self.denied(before_delegate=True)
            self.write(name, before)
        with self.subTest(denied="extra-unrelated-receipt-permission"):
            altered = copy.deepcopy(native_receipt)
            altered["preparedSourceSHA256"]["AI_HLY/Fixture.swift"] = APP.digest(
                (self.checkout / "AI_HLY/Fixture.swift").read_bytes())
            self.write(APP.NATIVE_INSTALLATION, json.dumps(altered))
            self.denied(before_delegate=True)
            self.write(APP.NATIVE_INSTALLATION, json.dumps(native_receipt))
        with self.subTest(denied="unselected-original-native-owner"):
            self.description["targets"] = [target for target in self.description["targets"]
                                           if target["name"] != "ExpoUI"]
            self.refresh_fixture_scope()
            self.write(APP.NATIVE_INSTALLATION, json.dumps(native_receipt))
            self.denied(before_delegate=True)

    def test_genuine_selected16_description_supports_independent_install_destinations(self):
        source = os.environ.get("PINKHA_SELECTED16_CONTROL_BINDING")
        if not source:
            self.skipTest("Set PINKHA_SELECTED16_CONTROL_BINDING to the genuine root-dump binding")
        raw = Path(source).read_bytes()
        self.assertEqual(APP.digest(raw),
                         "6df600de0ad5b8fbbab95392cccdc2931d2233cb0605f960b00c6cb47e5a2c82")
        binding = json.loads(raw)
        contract, _ = APP.read_contract(HERE / "application-source.json")
        profile, description = APP.qualified_description(contract)
        self.assertEqual(description, binding["description"])
        self.assertEqual(profile["binaryTargets"], binding["binaryTargets"])
        self.assertEqual(profile["managedNativeTargets"], binding["managedNativeTargets"])
        self.assertEqual(profile["receiptSHA256"], APP.digest(raw))
        self.assertEqual(APP.digest(APP.canonical_json(description)),
                         "460bb3666004fa4e2189f91563d5bce53d658c99e3cb7ceec820f58a710e9668")
        for destination in (self.checkout, self.root / "another legitimate host" / "Dependencies/Hanlin"):
            with self.subTest(destination=str(destination)):
                paths = self.installer.selected_source_paths(destination, description)
                self.assertEqual(paths, binding["sourcePaths"])
                self.assertEqual(self.installer.source_patterns(paths), binding["sparsePatterns"])
                self.assertNotEqual(str(destination), binding["root"])
        # Provenance is retained exactly; it never becomes an installation path.
        self.assertEqual(profile["captureProvenance"]["actualStagingRoot"], binding["root"])

    def test_paired_widget_body_and_receipt_forgery_is_rejected_before_delegate(self):
        paths, receipt, _ = self.prepare_native_widget_fixture()
        name = paths[0]
        self.write(name, self.widgetBodies[name] + b"paired edit; never executed")
        receipt["preparedSourceSHA256"][name] = APP.digest((self.checkout / name).read_bytes())
        self.write(APP.NATIVE_INSTALLATION, json.dumps(receipt))
        # This establishes the precise old weakness without executing an installer.
        self.assertEqual(self.native.managed_source_outputs(self.checkout),
                         receipt["preparedSourceSHA256"])
        self.denied(before_delegate=True)

    def test_materialized_tracked_file_cannot_be_replaced_by_a_directory(self):
        for name in ("AI_HLY/Fixture.swift", "Unselected/unused.swift"):
            with self.subTest(path=name):
                path = self.checkout / name
                original = path.read_bytes()
                self.git("update-index", "--skip-worktree", "--", name)
                path.unlink()
                path.mkdir()
                self.denied(before_delegate=True)
                path.rmdir()
                self.write(name, original)
                self.git("update-index", "--no-skip-worktree", "--", name)


if __name__ == "__main__":
    unittest.main()
