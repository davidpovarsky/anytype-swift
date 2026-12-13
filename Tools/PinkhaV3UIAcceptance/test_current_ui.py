#!/usr/bin/env python3
"""Portable controller tests. Fabricated unit controls are never product receipts."""
from pathlib import Path
import copy
import dis
import importlib.util
import json
import os
import plistlib
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

sys.dont_write_bytecode = True
import current_ui as current

SOURCE = Path(__file__).resolve().parents[2]
BASE = "3c232feb1853b3dbe1ee8e47b6eaaf9dacae3915"


def pin(path):
    value = path.read_bytes()
    return {"path": str(path), "bytes": len(value), "sha256": current.sha(value)}


def build_control(kind="app"):
    """Solely an in-memory schema control; it points at no claimed real build."""
    argv = ["xcodebuild", "build-for-testing", "-project", "/unit/Anytype.xcodeproj",
            "-scheme", "Anytype" if kind == "app" else "PinkhaPrebuiltUI",
            "-configuration", "Debug-Anytype", "-destination", "generic/platform=iOS Simulator",
            "-jobs", "3", "-derivedDataPath", "/unit/DerivedData",
            "-resultBundlePath", "/unit/App.xcresult",
            "OTHER_SWIFT_FLAGS=$(inherited) " + " ".join("-D " + x for x in current.FLAGS),
            "ENABLE_TESTABILITY=YES", "ARCHS=arm64", "ONLY_ACTIVE_ARCH=YES",
            "SWIFT_OPTIMIZATION_LEVEL=-Onone", "CODE_SIGN_IDENTITY=-",
            "CODE_SIGNING_ALLOWED=YES", "CODE_SIGNING_REQUIRED=YES"]
    if kind == "app":
        argv.extend(["-onlyUsePackageVersionsFromResolvedFile", "-disableAutomaticPackageResolution"])
    process = {"source": BASE, "pid": 100, "pgid": 100, "command": argv}
    result = {"source": BASE, "exit": 0, "stopReason": None, "headUnchanged": True,
              "trackedClean": True, "groupObservations": [[], []],
              "xctestrun": ["/unit/DerivedData/Build/Products/Anytype.xctestrun"], "appExists": True}
    return process, result


class TerminalProducerTests(unittest.TestCase):
    def test_actual_failed_bft_shape_is_rejected_before_products(self):
        process, result = build_control()
        # These terminal values are the retained actual V3 BFT01 failure shape.
        # The control process above is intentionally not presented as that producer.
        result.update(exit=65, xctestrun=[], appExists=False)
        with self.assertRaisesRegex(ValueError, "did not finish successfully"):
            current.validate_terminal_build(process, result, commit=BASE, kind="app")

    def test_schema_control_only_does_not_claim_a_product(self):
        for kind in ("app", "ui"):
            process, result = build_control(kind)
            observation = current.validate_terminal_build(process, result, commit=BASE, kind=kind)
            self.assertEqual(observation["derivedData"], "/unit/DerivedData")
            self.assertFalse(Path(observation["derivedData"]).exists())

    def test_rejects_nonterminal_or_foreign_producer(self):
        cases = [
            ("source", "f" * 40), ("exit", False), ("stopReason", "OWNED_TIMEOUT"),
            ("headUnchanged", False), ("trackedClean", False),
            ("groupObservations", [[100], []]), ("groupObservations", [[]]),
            ("xctestrun", []), ("appExists", False)
        ]
        for key, value in cases:
            with self.subTest(key=key, value=value):
                process, result = build_control()
                result[key] = value
                with self.assertRaises(ValueError):
                    current.validate_terminal_build(process, result, commit=BASE, kind="app")

    def test_rejects_changed_configuration_and_compile_conditions(self):
        for old, new in [
            ("Debug-Anytype", "Release-Anytype"), ("Anytype", "Unrelated"),
            ("-D DEBUG ", "-D DEBUG_EXTRA "), ("CODE_SIGNING_ALLOWED=YES", "CODE_SIGNING_ALLOWED=NO"),
            ("-disableAutomaticPackageResolution", "-resolvePackageDependencies")
        ]:
            with self.subTest(old=old):
                process, result = build_control()
                process["command"] = [part.replace(old, new) for part in process["command"]]
                with self.assertRaises(ValueError):
                    current.validate_terminal_build(process, result, commit=BASE, kind="app")


class EvidenceBoundaryTests(unittest.TestCase):
    def test_rejects_ambiguous_json(self):
        for raw in (b'{"source":1,"source":2}', b'{"seconds":NaN}', b'{"seconds":Infinity}'):
            with self.subTest(raw=raw):
                with self.assertRaises(ValueError):
                    current.decode(raw)

    def test_pin_rejects_changed_bytes_and_symlink(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp).resolve()
            path = root / "receipt.json"
            path.write_text("{}")
            original = pin(path)
            self.assertEqual(current.pinned(original), b"{}")
            path.write_text('{"changed":true}')
            with self.assertRaises(ValueError):
                current.pinned(original)
            alias = root / "alias.json"
            alias.symlink_to(path)
            with self.assertRaises(ValueError):
                current.pinned(dict(original, path=str(alias)))

    def test_original_disk_floor_and_complete_resource_limit_contract(self):
        limits = dict(maximumElapsedSeconds=600, minimumFreeDiskBytes=2 * 1024**3,
                      maximumNewDiskBytes=1024**3, minimumHostFreeRAMBytes=1024**3,
                      maximumOwnedProcessRSSBytes=2 * 1024**3)
        self.assertEqual(current.validate_limits(limits), limits)
        for change in ({"minimumFreeDiskBytes": 1024**3}, {"maximumElapsedSeconds": 0},
                       {"maximumNewDiskBytes": True}):
            with self.assertRaises(ValueError):
                current.validate_limits(dict(limits, **change))
        with self.assertRaises(ValueError):
            current.validate_limits({})


    def test_producer_code_and_actual_environment_must_be_bound_before_popen(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp).resolve()
            producer, environment = root / "producer.py", root / "environment.json"
            producer.write_text("# in-memory unit-control producer; never invoked\n")
            payload = {
                "schema": "pinkha-v3-build-environment-v1", "source": BASE,
                "capturedAt": 1.0, "capturePhase": "BEFORE_POPEN",
                "values": {"DEVELOPER_DIR": "/Applications/Xcode_27.2.app/Contents/Developer",
                           "PINKHA_ANY_NATIVE_ARTIFACT": "verified-unified-v1",
                           "PINKHA_NATIVE_T2_AUTHORIZED_READ_V1": "1"},
            }
            environment.write_text(json.dumps(payload))
            process = {"started": 2.0, "producerCodeSHA256": current.digest(producer),
                       "environmentSHA256": current.digest(environment)}
            row = {"producerCode": pin(producer), "environment": pin(environment)}
            proof = current.validate_build_provenance(row, process, BASE,
                                                        "/Applications/Xcode_27.2.app/Contents/Developer")
            self.assertEqual(proof["capturePhase"], "BEFORE_POPEN")
            for mutation in ("late", "different-source", "different-artifact", "unbound-hash"):
                with self.subTest(mutation=mutation):
                    changed = copy.deepcopy(payload)
                    p = dict(process)
                    if mutation == "late":
                        changed["capturedAt"] = 3.0
                    elif mutation == "different-source":
                        changed["source"] = "0" * 40
                    elif mutation == "different-artifact":
                        changed["values"]["PINKHA_ANY_NATIVE_ARTIFACT"] = "verified-v1"
                    environment.write_text(json.dumps(changed))
                    p["environmentSHA256"] = current.digest(environment)
                    if mutation == "unbound-hash":
                        p["environmentSHA256"] = "0" * 64
                    with self.assertRaises(ValueError):
                        current.validate_build_provenance(
                            {"producerCode": pin(producer), "environment": pin(environment)}, p, BASE,
                            "/Applications/Xcode_27.2.app/Contents/Developer"
                        )


class ManagedSourceTests(unittest.TestCase):
    def test_real_git_bytes_symlink_and_distinct_capture_times(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp).resolve()
            subprocess.run(["git", "init", "-q", str(root)], check=True)
            (root / "Main.swift").write_text("let retained = 1\n")
            (root / "Link.swift").symlink_to("Main.swift")
            subprocess.run(["git", "-C", str(root), "add", "."], check=True)
            subprocess.run(["git", "-C", str(root), "-c", "user.name=Unit Control",
                            "-c", "user.email=unit-control.invalid@example.invalid",
                            "commit", "-qm", "isolated schema control"], check=True)
            head = current.git(root, "rev-parse", "HEAD").decode().strip()
            rows = []
            total = 0
            for name, entry in sorted(current.tracked_tree(root, head).items()):
                path = root / name
                value = os.fsencode(os.readlink(path)) if path.is_symlink() else path.read_bytes()
                rows.append(dict(path=name, mode=entry["mode"], blob=entry["blob"],
                                 sha256=current.sha(value), size=len(value)))
                total += len(value)
            before = dict(schema="pinkha-v3-tracked-source-inventory-v1", source=head,
                          created=1, count=len(rows), bytes=total, entries=rows)
            after = dict(before, created=2)
            self.assertEqual(current.source_inventory(root, head, before, after)["managedFiles"], 2)
            changed = copy.deepcopy(after)
            changed["entries"][0]["sha256"] = "0" * 64
            with self.assertRaises(ValueError):
                current.source_inventory(root, head, before, changed)
            omitted = copy.deepcopy(before)
            omitted["entries"] = omitted["entries"][:1]
            omitted["count"] = 1
            with self.assertRaises(ValueError):
                current.source_inventory(root, head, omitted, dict(omitted, created=2))
            (root / "Main.swift").write_text("let retained = 2\n")
            with self.assertRaises(ValueError):
                current.source_inventory(root, head, before, after)


class ExactOriginalAdapterTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.temp = tempfile.TemporaryDirectory(prefix="pinkha-v3-original-controls-")
        cls.root = Path(cls.temp.name).resolve()
        cls.shared, cls.helpers, cls.host, cls.startup, generator = current.original_apis(
            SOURCE, BASE, cls.root / "originals"
        )
        cls.generator = staticmethod(generator)
        # Portable adapter controls use the immutable original source fixture.
        # Actual current App/UI pairing is separately checked by the intake and
        # the publication's Git/source scope proof.
        cls.ui_commit = BASE

    @classmethod
    def tearDownClass(cls):
        cls.temp.cleanup()

    def test_actual_original_declarations_and_generator_are_retained(self):
        provenance = current.decode((self.root / "originals/declaration-provenance.json").read_bytes())
        self.assertEqual(provenance["sourceCommit"], BASE)
        self.assertFalse(provenance["historicalIntakeOrMainExecuted"])
        self.assertIn("Tools/PinkhaNativeDerived/rerun_original_ui.py", provenance["files"])
        for name, row in provenance["files"].items():
            original = current.git(SOURCE, "show", BASE + ":" + name)
            self.assertEqual(row, {"bytes": len(original), "sha256": current.sha(original)})

    def test_original_generator_copy_and_after_capture_replay(self):
        destination = self.root / "copy"
        before = current.prepare_ui_copy(SOURCE, BASE, self.ui_commit, destination,
                                          self.generator, self.shared.inventory)
        after = current.capture_ui_copy(SOURCE, BASE, self.ui_commit, destination, self.shared.inventory)
        self.assertEqual(before["copiedFiles"], after["copiedFiles"])
        self.assertEqual(len(before["copiedFiles"]), 15)
        left, right = self.root / "ui-before.json", self.root / "ui-after.json"
        current.write(left, before)
        current.write(right, after)
        row = dict(sourceBefore=pin(left), sourceAfter=pin(right))
        proof = current.validate_ui_copy(row, SOURCE, BASE, self.ui_commit, self.root / "replay",
                                          self.generator, self.shared.inventory)
        self.assertTrue(proof["originalGeneratorReplayedExactly"])
        target = destination / current.STAGE1
        target.write_bytes(target.read_bytes() + b"\n// changed control\n")
        with self.assertRaises(ValueError):
            current.validate_ui_copy(row, SOURCE, BASE, self.ui_commit, self.root / "reject-replay",
                                      self.generator, self.shared.inventory)

    def test_pure_setup_helpers_are_the_only_admitted_compile_change(self):
        original = current.git(SOURCE, "show", BASE + ":" + current.COMPILER_SETUP)
        selected = original
        for name in (b"require", b"setupError"):
            selected = selected.replace(b"    private func " + name + b"(",
                                        b"    nonisolated private func " + name + b"(", 1)
        proof = current.validate_compiler_setup_scope(original, selected)
        self.assertTrue(proof["testBodiesUnchanged"])
        self.assertEqual(proof["pureNonisolatedHelpers"], ["require", "setupError"])
        for changed in (selected + b"\n", selected.replace(b"timeout: 15", b"timeout: 1"),
                        selected.replace(b"app.state == .runningForeground", b"true")):
            with self.assertRaisesRegex(ValueError, "beyond pure-helper isolation"):
                current.validate_compiler_setup_scope(original, changed)

    def test_sdk_geometry_rename_cannot_change_ambiguity_or_cancel_gates(self):
        original = current.git(SOURCE, "show", BASE + ":" + current.COMPILER_GEOMETRY)
        selected = original.replace(b"NSStringFromCGRect($0.frame)", b"NSCoder.string(for: $0.frame)", 1)
        proof = current.validate_compiler_geometry_scope(original, selected)
        self.assertTrue(proof["geometryAndCancellationGatesUnchanged"])
        for changed in (selected + b"\n", selected.replace(b"frames.count == 1", b"frames.count >= 1"),
                        selected.replace(b"timeout: 20", b"timeout: 2")):
            with self.assertRaisesRegex(ValueError, "beyond SDK formatter rename"):
                current.validate_compiler_geometry_scope(original, changed)

    def test_async_authoring_teardown_retains_the_original_evidence_call(self):
        original = current.git(SOURCE, "show", BASE + ":" + current.COMPILER_AUTHORING)
        selected = original.replace(b"    override func tearDownWithError() throws {",
                                    b"    @MainActor\n    override func tearDown() async throws {", 1)
        proof = current.validate_compiler_authoring_scope(original, selected)
        self.assertTrue(proof["evidenceAndTestBodiesUnchanged"])
        for changed in (selected.replace(b'attachEvidence("authoring-final-state")', b'return'),
                        selected.replace(b"timeout: 30", b"timeout: 3"), selected + b"\n"):
            with self.assertRaisesRegex(ValueError, "beyond MainActor async teardown"):
                current.validate_compiler_authoring_scope(original, changed)

    def test_workspace_directories_are_captured_before_build_and_files_remain_forbidden(self):
        destination = self.root / "workspace-directory-control"
        before = current.prepare_ui_copy(SOURCE, BASE, self.ui_commit, destination,
                                          self.generator, self.shared.inventory)
        generated = Path(before["generatedProject"])
        for name in current.XCODE_WORKSPACE_DIRECTORIES:
            self.assertEqual(before["generatedProjectInventory"][name],
                             {"kind": "directory", "mode": 0o700})
        after = current.capture_ui_copy(SOURCE, BASE, self.ui_commit, destination, self.shared.inventory)
        self.assertEqual(before["generatedProjectInventory"], after["generatedProjectInventory"])
        left, right = self.root / "workspace-before.json", self.root / "workspace-after.json"
        current.write(left, before)
        current.write(right, after)
        row = dict(sourceBefore=pin(left), sourceAfter=pin(right))
        current.validate_ui_copy(row, SOURCE, BASE, self.ui_commit, self.root / "workspace-replay",
                                 self.generator, self.shared.inventory)
        (generated / current.XCODE_WORKSPACE_DIRECTORIES[-1] / "new-input.json").write_text("{}")
        with self.assertRaisesRegex(ValueError, "differs from exact Git copy"):
            current.validate_ui_copy(row, SOURCE, BASE, self.ui_commit,
                                     self.root / "workspace-reject-replay", self.generator, self.shared.inventory)

    def test_original_fixture_environment_requires_real_distinct_ids_and_opposite_language(self):
        # Synthetic function contract control, never written as a native fixture.
        value = dict(spaceId="control-space", pinkhaObjectId="one", noteObjectId="two", pageObjectId="three")
        original = self.helpers["run_wave15_acceptance"]
        result = original.fixture_environment("editor", value, "he", "en")
        self.assertEqual(result["PINKHA_ACCEPTANCE_PINKHA_ID"], "one")
        for fixture, language in [(dict(value, pageObjectId="one"), "en"), (value, "he")]:
            with self.assertRaises(ValueError):
                original.fixture_environment("editor", fixture, "he", language)
        actual = original.validate_device_language(
            plistlib.dumps({"AppleLanguages": ["en"], "AppleLocale": "en_US"}), "he"
        )
        self.assertEqual(actual["device_language"], "en")
        self.assertEqual(self.helpers["t5_native_ui_r08"].actual_setting("dark\n", "dark", "control"), "dark")

    def test_original_enumeration_and_result_selector_reject_reduced_or_skipped_execution(self):
        selection = [current.UI + "/PinkhaStage1AcceptanceUITests/" + current.EDITOR_METHODS[-1]]
        row = {"identifier": selection[0].split("/", 1)[1]}
        enumeration = {"errors": [], "values": [{"enabledTests": [row], "disabledTests": []}]}
        self.host["exact_enumeration"](enumeration, selection)
        for modified in (
            {"errors": [], "values": [{"enabledTests": [], "disabledTests": []}]},
            {"errors": [], "values": [{"enabledTests": [row], "disabledTests": [row]}]},
        ):
            with self.assertRaises(ValueError):
                self.host["exact_enumeration"](modified, selection)
        tree = {"nodeType": "Test Case", "nodeIdentifier": row["identifier"], "result": "Skipped"}
        self.assertEqual(self.helpers["run_ui27"].method_results(tree), {row["identifier"]: "Skipped"})
        summary = dict(totalTestCount=1, passedTests=0, failedTests=0, skippedTests=1)
        with self.assertRaises(ValueError):
            self.helpers["t5_native_ui_evidence"].validate_selection(
                summary, self.helpers["run_ui27"].method_results(tree), [row["identifier"]], "unit-control"
            )

    def test_actual_dependency_inventory_rejects_changed_sdk_or_heart(self):
        with tempfile.TemporaryDirectory(prefix="pinkha-v3-input-controls-") as tmp:
            root = Path(tmp).resolve()
            sdk_root = root / "Dependencies/Hanlin"
            sdk_root.mkdir(parents=True)
            subprocess.run(["git", "init", "-q", str(sdk_root)], check=True)
            (sdk_root / "Package.swift").write_text("// unit control only; never built\n")
            subprocess.run(["git", "-C", str(sdk_root), "add", "."], check=True)
            subprocess.run(["git", "-C", str(sdk_root), "-c", "user.name=Unit Control",
                            "-c", "user.email=unit-control.invalid@example.invalid",
                            "commit", "-qm", "isolated SDK inventory control"], check=True)
            revision = current.git(sdk_root, "rev-parse", "HEAD").decode().strip()
            contract_file = root / "Tools/Hanlin/application-source.json"
            current.write(contract_file, {"repository": "unit-control-no-network", "revision": revision})
            original = self.helpers["hanlin_application_source"]
            sdk = original.installed_inventory(sdk_root)
            marker = sdk_root / ".hanlin-sdk/pinkha-application-source.json"
            current.write(marker, {
                "schema": "pinkha-hanlin-original-application-source-v2",
                "repository": "unit-control-no-network", "revision": revision,
                "contractSHA256": current.digest(contract_file), "inventory": sdk,
                "originalInstallation": {"unitControlOnly": True},
                "originalNativeInstallation": {"unitControlOnly": True},
            })
            native_file = root / "Dependencies/Middleware/Lib.xcframework/control/Lib"
            native_file.parent.mkdir(parents=True)
            native_file.write_bytes(b"unit-control-bytes; not a native library")
            heart = current.heart_input_inventory(root)
            receipt = root / "heart-copy.json"
            current.write(receipt, {
                "at": 1, "source": str(root), "donor": "unit-control-no-product",
                "files": [{"path": str(native_file.relative_to(root)), **heart["control/Lib"]}],
            })
            deps = {}
            for kind, snapshot, origin in (("sdk", sdk, marker), ("heart", heart, receipt)):
                before, after = root / (kind + "-before.json"), root / (kind + "-after.json")
                current.write(before, snapshot)
                current.write(after, snapshot)
                deps[kind] = {"before": pin(before), "after": pin(after), "receipt": pin(origin)}
            proof = current.validate_dependency_files({"dependencies": deps}, root, self.helpers)
            self.assertEqual(proof["heart"]["entries"], 1)
            native_file.write_bytes(b"different control bytes")
            with self.assertRaises(ValueError):
                current.validate_dependency_files({"dependencies": deps}, root, self.helpers)
            native_file.write_bytes(b"unit-control-bytes; not a native library")
            (sdk_root / "Untracked.swift").write_text("// new input not in original capture\n")
            with self.assertRaises(ValueError):
                current.validate_dependency_files({"dependencies": deps}, root, self.helpers)


    def test_original_product_path_rejects_unreviewed_macros(self):
        common = self.shared.bind_descriptor.__globals__["common"]
        products = self.root / "products"
        products.mkdir()
        (products / "App.app").mkdir()
        self.assertEqual(common.product_path("__TESTROOT__/App.app", products), products / "App.app")
        for path in ("__TESTROOT__/../App.app", "__TESTROOT__//App.app", "/unit/foreign.app"):
            with self.assertRaises(ValueError):
                common.product_path(path, products)


if __name__ == "__main__":
    unittest.main(verbosity=2)
