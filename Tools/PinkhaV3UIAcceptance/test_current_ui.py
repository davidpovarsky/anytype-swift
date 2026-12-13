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


class CurrentPythonRuntimeTests(unittest.TestCase):
    def test_unsupported_python_is_rejected_before_the_original_command(self):
        class UnenteredCommands:
            def run(self, *args, **kwargs):
                raise AssertionError("Unsupported interpreter must not enter the installer")
        for version in ((3, 9, 6), (3, 10, 16)):
            with self.subTest(version=version), patch.object(current.sys, "version_info", version):
                with self.assertRaisesRegex(ValueError, "Python 3.11 or newer"):
                    current.check_original_sdk(UnenteredCommands(), Path("/unit/not-executed"))

    def test_missing_or_nonworking_file_digest_cannot_enter_the_installer(self):
        class UnenteredCommands:
            def run(self, *args, **kwargs):
                raise AssertionError("Unqualified capability must not enter the installer")
        with patch.object(current.hashlib, "file_digest", None):
            with self.assertRaisesRegex(ValueError, "lacks.*hashlib.file_digest"):
                current.check_original_sdk(UnenteredCommands(), Path("/unit/not-executed"))
        wrong = current.types.SimpleNamespace(hexdigest=lambda: "0" * 64)
        with patch.object(current.hashlib, "file_digest", return_value=wrong):
            with self.assertRaisesRegex(ValueError, "different digest"):
                current.check_original_sdk(UnenteredCommands(), Path("/unit/not-executed"))

    def test_actual_current_interpreter_executes_the_unmodified_check_arguments(self):
        # A temporary argv-observation script is only a portable process control,
        # never an installed SDK, original fixture or product acceptance receipt.
        with tempfile.TemporaryDirectory(prefix="pinkha-python-runtime-control-") as temporary:
            root = Path(temporary).resolve()
            script = root / "Tools/Hanlin/prepare_sdk.py"
            script.parent.mkdir(parents=True)
            original = ("import json,sys\nprint(json.dumps({'argv':sys.argv[1:],"
                        "'executable':sys.executable,'version':list(sys.version_info[:3]),"
                        "'dontWriteBytecode':sys.dont_write_bytecode}))\n").encode()
            script.write_bytes(original)
            class RecordedCommands:
                def run(self, argv, label, timeout):
                    self.argv, self.label, self.timeout = argv, label, timeout
                    result = subprocess.run(argv, capture_output=True, timeout=timeout, check=True)
                    self.observation = json.loads(result.stdout)
                    log = root / "observation.json"
                    log.write_bytes(result.stdout)
                    return log, {"argv": argv, "exitCode": result.returncode, "status": "PASS_COMMAND"}
            commands = RecordedCommands()
            result = current.check_original_sdk(commands, root)
            observed = commands.observation
            self.assertEqual(observed["argv"], ["--mode", "application-v1", "--check"])
            self.assertEqual(observed["executable"], sys.executable)
            self.assertEqual(observed["version"], list(sys.version_info[:3]))
            self.assertTrue(observed["dontWriteBytecode"])
            self.assertEqual(commands.argv[:3], [sys.executable, "-B", str(script)])
            self.assertEqual(commands.label, "original-sdk-check")
            self.assertEqual(commands.timeout, 120)
            self.assertEqual(result["exitCode"], 0)
            self.assertEqual(result["pythonRuntime"]["controllerPID"], os.getpid())
            self.assertEqual(result["pythonRuntime"]["resolvedExecutable"], str(Path(sys.executable).resolve()))
            self.assertEqual(result["pythonRuntime"]["versionInfo"], observed["version"])
            self.assertTrue(result["pythonRuntime"]["hashlibFileDigest"])
            self.assertEqual(script.read_bytes(), original)


class DependencyProducerBindingTests(unittest.TestCase):
    @staticmethod
    def control():
        # In-memory contract controls, never actual SDK/Heart or producer receipts.
        proof = {"sdk": {"beforeSHA256": "1" * 64, "afterSHA256": "2" * 64,
                         "originalReceiptSHA256": "5" * 64},
                 "heart": {"beforeSHA256": "3" * 64, "afterSHA256": "4" * 64}}
        result = {"sdkInventoryMatched": True, "heartInventoryMatched": True,
                  "sdk-inventory-before.jsonSHA256": "1" * 64,
                  "sdk-inventory-after.jsonSHA256": "2" * 64,
                  "heart-inventory-before.jsonSHA256": "3" * 64,
                  "heart-inventory-after.jsonSHA256": "4" * 64,
                  "sdkMarkerSHA256": "5" * 64}
        return proof, result

    def test_binds_all_four_captures_and_marker_without_rewriting_the_proof(self):
        proof, result = self.control()
        before = copy.deepcopy(proof)
        binding = current.bind_dependency_producer(proof, result)
        self.assertEqual(binding["inventorySHA256"], {
            key: value for key, value in result.items() if key.endswith(".jsonSHA256")})
        self.assertEqual(binding["sdkMarkerSHA256"], result["sdkMarkerSHA256"])
        self.assertTrue(binding["sdkInventoryMatched"])
        self.assertTrue(binding["heartInventoryMatched"])
        self.assertEqual(proof, before)

    def test_producer_dependency_failure_cannot_be_replaced_by_current_matching_files(self):
        for key in ("sdkInventoryMatched", "heartInventoryMatched"):
            for replacement in (False, None, 1):
                with self.subTest(key=key, replacement=replacement):
                    proof, result = self.control()
                    result[key] = replacement
                    with self.assertRaisesRegex(ValueError, "did not retain unchanged"):
                        current.bind_dependency_producer(proof, result)
        proof, result = self.control()
        result["dependencyInventoryError"] = "original capture failed"
        with self.assertRaisesRegex(ValueError, "did not retain unchanged"):
            current.bind_dependency_producer(proof, result)

    def test_missing_or_rebound_original_capture_and_marker_are_rejected(self):
        _, original = self.control()
        for key in (key for key in original if key.endswith("SHA256")):
            for missing in (False, True):
                with self.subTest(key=key, missing=missing):
                    proof, result = self.control()
                    if missing:
                        del result[key]
                    else:
                        result[key] = "f" * 64
                    with self.assertRaises(ValueError):
                        current.bind_dependency_producer(proof, result)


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


class ManagedProducerTests(unittest.TestCase):
    """Synthetic schema controls only; these files are never App receipts."""

    def setUp(self):
        self.temp = tempfile.TemporaryDirectory(prefix="pinkha-managed-unit-only-")
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name).resolve()
        self.code = self.root / "unit-wrapper-source.py"
        self.snapshot = self.root / "unit-wrapper-snapshot.py"
        body = b"# synthetic source for unit controls; not mac-storage; never executed\n"
        self.code.write_bytes(body)
        self.snapshot.write_bytes(body)
        self.leases, self.cache = self.root / "leases", self.root / "cache"
        constants = patch.multiple(current, MANAGED_SOURCE=str(self.code), MANAGED_SOURCE_BYTES=len(body),
                                   MANAGED_SOURCE_SHA256=current.sha(body), MANAGED_LEASES=self.leases,
                                   MANAGED_CACHE=self.cache)
        constants.start()
        self.addCleanup(constants.stop)
        self.lease_file, self.capture_file = self.root / "lease-control.json", self.root / "child-control.json"

    def state(self):
        process, result = build_control()
        arguments = list(process["command"][1:])
        position = arguments.index("-derivedDataPath")
        del arguments[position:position + 2]
        command = ["/opt/homebrew/bin/mac-storage", "build", "--workspace", "/unit", "--project", "Pinkha",
                   "--profile", "unit-control", "--need-gib", "1", "--margin-gib", "2", "--", *arguments]
        process.update(command=command, started=1000.0, estimateNewGiB=1, maximumNewGiB=1,
                       osMarginGiB=2, peerReservedGiB=0, maximumOwnedRSSGiB=0.5, secondsLimit=300)
        result.update(finished=1003.0, actualXcodebuildCaptured=True,
                      ownedCompilerReturnComplete=True, ownedCompilerObservations=[[], []])
        job, package = "a" * 24, "b" * 24
        lease = dict(workspace="/unit", project="Pinkha", profile="unit-control", job_key=job, package_key=package,
                     derived=str(self.cache / "derived" / job), sources=str(self.cache / "sources" / job),
                     packages=str(self.cache / "packages" / package), state="running", ephemeral=False,
                     pid=100, child_pid=101, started="1970-01-01T00:16:41+00:00",
                     estimate_incremental_bytes=1024**3, before_bytes=8 * 1024**3)
        developer = "/Applications/Xcode_27.2.app/Contents/Developer"
        child = dict(schema="pinkha-v3-managed-xcodebuild-identity-v1", pid=101, ppid=100, pgid=100,
                     wrapperPID=100, wrapperCommand=command, method="Darwin sysctl KERN_PROCARGS2",
                     started="Thu Jan 1 00:16:41 1970", capturedAt=1002.0, developerDirectory=developer,
                     executable=developer + "/usr/bin/xcodebuild",
                     wrapperSource=dict(path=str(self.code), snapshot=str(self.snapshot),
                                        bytes=self.code.stat().st_size, sha256=current.digest(self.code)),
                     leasePath=str(self.leases / (job + ".json")), leaseSnapshot=str(self.lease_file))
        self.expand(process, child, lease)
        return process, result, child, lease

    @staticmethod
    def expand(process, child, lease):
        child["wrapperCommand"] = copy.deepcopy(process["command"])
        child["argv"] = [child["executable"], *process["command"][process["command"].index("--") + 1:],
                         "-derivedDataPath", lease["derived"], "-clonedSourcePackagesDirPath", lease["sources"],
                         "-packageCachePath", lease["packages"]]

    def bind(self, process, result, child, lease):
        self.lease_file.write_text(json.dumps(lease))
        child["leaseSHA256"] = current.digest(self.lease_file)
        self.capture_file.write_text(json.dumps(child))
        process["actualXcodebuild"] = pin(self.capture_file)
        result["actualXcodebuild"] = {key: process["actualXcodebuild"][key] for key in ("path", "sha256")}

    def test_original_wrapper_and_kernel_child_remain_distinct_identities(self):
        process, result, child, lease = self.state()
        self.bind(process, result, child, lease)
        retained = copy.deepcopy(process)
        observed = current.validate_terminal_build(process, result, commit=BASE, kind="app")
        self.assertEqual(process, retained)
        self.assertEqual(observed["argv"], child["argv"])
        self.assertEqual(observed["derivedData"], lease["derived"])
        proof = observed["managedProducer"]
        self.assertEqual((proof["wrapperPID"], proof["childPID"], proof["childPPID"], proof["childPGID"]), (100, 101, 100, 100))
        self.assertFalse(proof["wrapperIdentityRewritten"])

    def test_rejects_foreign_child_or_unobserved_capture_and_terminal_binding(self):
        changes = [("pid", 100), ("ppid", 999), ("pgid", 999), ("wrapperPID", True),
                   ("started", ""), ("capturedAt", 999.0), ("capturedAt", 1004.0),
                   ("method", "inferred from wrapper argv"), ("executable", "/usr/bin/xcodebuild")]
        for key, value in changes:
            with self.subTest(key=key, value=value):
                process, result, child, lease = self.state()
                child[key] = value
                self.bind(process, result, child, lease)
                with self.assertRaises(ValueError):
                    current.validate_terminal_build(process, result, commit=BASE, kind="app")
        for key, value in [("actualXcodebuildCaptured", False), ("ownedCompilerReturnComplete", False),
                           ("ownedCompilerObservations", [[101], []]), ("actualXcodebuild", {})]:
            process, result, child, lease = self.state()
            self.bind(process, result, child, lease)
            result[key] = value
            with self.assertRaises(ValueError):
                current.validate_terminal_build(process, result, commit=BASE, kind="app")

    def test_rejects_rebound_lease_owner_workspace_caches_or_lifetime(self):
        for key, value in [("state", "finished"), ("ephemeral", True), ("pid", 200), ("child_pid", 300),
                           ("workspace", "/other"), ("profile", "other"), ("job_key", "c" * 24),
                           ("derived", "/foreign/derived"), ("sources", "/foreign/sources"),
                           ("packages", "/foreign/packages"), ("estimate_incremental_bytes", 2 * 1024**3),
                           ("before_bytes", 1), ("started", "1970-01-01T00:16:43+00:00")]:
            with self.subTest(key=key):
                process, result, child, lease = self.state()
                lease[key] = value
                self.bind(process, result, child, lease)
                with self.assertRaises(ValueError):
                    current.validate_terminal_build(process, result, commit=BASE, kind="app")

    def test_kernel_argv_and_original_compile_flags_cannot_be_relaxed(self):
        for old, new in [("Debug-Anytype", "Release-Anytype"), ("CODE_SIGNING_ALLOWED=YES", "CODE_SIGNING_ALLOWED=NO"),
                         ("-D DEBUG ", "-D UNRELATED "), ("-disableAutomaticPackageResolution", "-resolvePackageDependencies")]:
            with self.subTest(old=old):
                process, result, child, lease = self.state()
                process["command"] = [value.replace(old, new) for value in process["command"]]
                self.expand(process, child, lease)
                self.bind(process, result, child, lease)
                with self.assertRaises(ValueError):
                    current.validate_terminal_build(process, result, commit=BASE, kind="app")
        process, result, child, lease = self.state()
        child["argv"].append("INVENTED_SETTING=YES")
        self.bind(process, result, child, lease)
        with self.assertRaisesRegex(ValueError, "wrapper expansion"):
            current.validate_terminal_build(process, result, commit=BASE, kind="app")

    def test_rejects_unreviewed_wrapper_bytes_or_changed_running_lease_snapshot(self):
        process, result, child, lease = self.state()
        self.bind(process, result, child, lease)
        self.lease_file.write_text('{}')
        with self.assertRaisesRegex(ValueError, "lease snapshot changed"):
            current.validate_terminal_build(process, result, commit=BASE, kind="app")
        self.bind(process, result, child, lease)
        self.snapshot.write_bytes(b"changed synthetic wrapper")
        with self.assertRaises(ValueError):
            current.validate_terminal_build(process, result, commit=BASE, kind="app")
        self.snapshot.write_bytes(self.code.read_bytes())
        child["wrapperSource"]["sha256"] = "0" * 64
        self.bind(process, result, child, lease)
        with self.assertRaisesRegex(ValueError, "unreviewed original mac-storage source"):
            current.validate_terminal_build(process, result, commit=BASE, kind="app")

    def test_rejects_cache_injection_and_unbound_resource_estimates(self):
        for key, value in [("maximumNewGiB", 2), ("peerReservedGiB", 1), ("maximumOwnedRSSGiB", 0), ("secondsLimit", False)]:
            process, result, child, lease = self.state()
            process[key] = value
            self.bind(process, result, child, lease)
            with self.assertRaises(ValueError):
                current.validate_terminal_build(process, result, commit=BASE, kind="app")
        process, result, child, lease = self.state()
        process["command"].append("-derivedDataPath=/foreign")
        self.expand(process, child, lease)
        self.bind(process, result, child, lease)
        with self.assertRaisesRegex(ValueError, "wrapper must own cache"):
            current.validate_terminal_build(process, result, commit=BASE, kind="app")

    def test_direct_ui_path_cannot_borrow_managed_evidence(self):
        process, result, child, lease = self.state()
        self.bind(process, result, child, lease)
        with self.assertRaisesRegex(ValueError, "App only"):
            current.validate_terminal_build(process, result, commit=BASE, kind="ui")
        process["command"] = build_control("ui")[0]["command"]
        with self.assertRaisesRegex(ValueError, "direct producer cannot borrow"):
            current.validate_terminal_build(process, result, commit=BASE, kind="ui")

    def test_observed_child_toolchain_must_equal_precaptured_environment(self):
        process, result, child, lease = self.state()
        self.bind(process, result, child, lease)
        producer, environment = self.root / "unit-producer.py", self.root / "unit-environment.json"
        producer.write_text("# synthetic producer control, never executed\n")
        developer = child["developerDirectory"]
        payload = dict(schema="pinkha-v3-build-environment-v1", source=BASE, capturedAt=999.0,
                       capturePhase="BEFORE_POPEN", values={"DEVELOPER_DIR": developer,
                       "PINKHA_ANY_NATIVE_ARTIFACT": "verified-unified-v1", "PINKHA_NATIVE_T2_AUTHORIZED_READ_V1": "1"},
                       ancillaryValues={"PATH": "/usr/bin", "PYTHONDONTWRITEBYTECODE": "1"})
        environment.write_text(json.dumps(payload))
        process.update(producerCodeSHA256=current.digest(producer), environmentSHA256=current.digest(environment))
        current.validate_build_provenance({"producerCode": pin(producer), "environment": pin(environment)}, process, BASE, developer)
        wrong = "/Applications/Xcode.app/Contents/Developer"
        payload["values"]["DEVELOPER_DIR"] = wrong
        environment.write_text(json.dumps(payload))
        process["environmentSHA256"] = current.digest(environment)
        with self.assertRaisesRegex(ValueError, "another producer Developer"):
            current.validate_build_provenance({"producerCode": pin(producer), "environment": pin(environment)}, process, BASE, wrong)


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
