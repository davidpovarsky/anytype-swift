"""New offline hosted-controller boundaries; no App, simulator, network or child command.

These synthetic archive/context fixtures exercise only the new receiver and
adapters. They are not a substitute for the original editor4 or mounted Mini8.
All files stay under the explicit owned PINKHA_HOSTED_EDITOR_TEST_ROOT.
"""
from __future__ import annotations
import copy
import hashlib
import importlib.util
import io
import json
import os
from pathlib import Path
import stat
import sys
import tarfile
import tempfile
import time
from types import SimpleNamespace
import unittest
from unittest.mock import patch
import zipfile

sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(HERE))
import hosted_editor_context as C
import hosted_editor_inputs as I
import hosted_editor_runtime as R
import hosted_editor_startup as S

def pinned_owner():
    path = HERE / "basis/owned73bb.original.py"
    body = path.read_bytes()
    if len(body) != 63344 or C.sha(body) != "73bb6a4f6dde58faa723c38fddd322b6a6ff356fbbee44ecdeb949a77d358e1a":
        raise ValueError("The complete original owner is required")
    spec = importlib.util.spec_from_file_location("hosted_boundary_original73bb", path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module

class HostedEditorBoundaries(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.owner = pinned_owner()
        cls.parent = Path(os.environ["PINKHA_HOSTED_EDITOR_TEST_ROOT"])
        if not cls.parent.is_absolute() or cls.parent.resolve(strict=True) != cls.parent or not cls.parent.is_dir():
            raise ValueError("An existing explicit owned test directory is required")

    def setUp(self):
        self.temp = tempfile.TemporaryDirectory(prefix="hosted-boundary-", dir=self.parent)
        self.root = Path(self.temp.name)
        self.pulses = []
        I.configure(self.root, self.pulses.append, time.monotonic() + 60)
        (self.root / "evidence").mkdir()
        self.addCleanup(self.temp.cleanup)

    def product_fixture(self, *, corrupt=False, escape=False):
        archive = self.root / "products.tar.gz"
        members, inventories = [], {}
        with tarfile.open(archive, "w:gz", format=tarfile.PAX_FORMAT) as bundle:
            for role in ("app-derived", "ui-derived"):
                prefix = role + "/Build/Products"
                rows = []
                entries = [(prefix, "directory", b"", "", 0o755),
                           (prefix + "/payload.bin", "file", b"original", "", 0o644),
                           (prefix + "/duplicate.bin", "hardlink", b"", prefix + "/payload.bin", 0o644)]
                if escape and role == "app-derived":
                    entries.append((prefix + "/escape", "symlink", b"", "../../../../outside", 0o777))
                for name, kind, body, link, mode in entries:
                    item = tarfile.TarInfo(name)
                    item.mode, item.linkname = mode, link
                    item.type = {"directory": tarfile.DIRTYPE, "file": tarfile.REGTYPE,
                                 "hardlink": tarfile.LNKTYPE, "symlink": tarfile.SYMTYPE}[kind]
                    item.size = len(body) if kind == "file" else 0
                    members.append({"name": name, "kind": kind, "bytes": item.size, "mode": mode,
                                    "linkname": link, "paxHeaders": {}})
                    emitted = b"modified" if corrupt and role == "app-derived" and kind == "file" else body
                    bundle.addfile(item, io.BytesIO(emitted) if kind == "file" else None)
                    if name == prefix:
                        continue
                    relative = name[len(prefix) + 1:]
                    if kind == "symlink":
                        rows.append({"path": relative, "kind": kind, "mode": mode, "target": link})
                    else:
                        rows.append({"path": relative, "kind": "file", "mode": mode, "bytes": 8,
                                     "sha256": C.sha(b"original")})
                inventories[role] = {"entries": rows}
        return archive, {"members": members, "rootModes": {r: 0o755 for r in inventories}}, inventories

    def test_complete_tar_preserves_whole_files_modes_and_original_inventory(self):
        archive, spec, inventory = self.product_fixture()
        products = I.tar_products(archive, spec, self.root / "materialized", inventory, self.owner)
        self.assertEqual(set(products), {"app-derived", "ui-derived"})
        for role, root in products.items():
            expected = {r["path"]: {k: v for k, v in r.items() if k != "path"}
                        for r in inventory[role]["entries"]}
            self.assertEqual(self.owner.inventory(root), expected)
            self.assertEqual(stat.S_IMODE(root.stat().st_mode), 0o755)
            self.assertEqual((root / "payload.bin").stat().st_ino, (root / "duplicate.bin").stat().st_ino)
        self.assertTrue(self.pulses)

    def test_tar_case_alias_refuses_before_destination_creation(self):
        archive, spec, inventory = self.product_fixture()
        row = copy.deepcopy(spec["members"][1])
        row["name"] = row["name"].upper()
        spec["members"].append(row)
        destination = self.root / "refused"
        with self.assertRaisesRegex(ValueError, "path or case alias"):
            I.tar_products(archive, spec, destination, inventory, self.owner)
        self.assertFalse(destination.exists())

    def test_tar_changed_payload_cannot_reach_product_admission(self):
        archive, spec, inventory = self.product_fixture(corrupt=True)
        with self.assertRaisesRegex(ValueError, "Whole product bytes differ"):
            I.tar_products(archive, spec, self.root / "refused", inventory, self.owner)

    def test_tar_escaping_symlink_never_creates_external_target(self):
        archive, spec, inventory = self.product_fixture(escape=True)
        destination = self.root / "refused"
        with self.assertRaisesRegex(ValueError, "escaped its product family"):
            I.tar_products(archive, spec, destination, inventory, self.owner)
        self.assertFalse(os.path.lexists(destination / "app-derived/Build/Products/escape"))
        self.assertFalse(os.path.lexists(self.root / "outside"))

    def test_zip_complete_index_refuses_omission_and_wrong_crc(self):
        archive = self.root / "evidence.zip"
        with zipfile.ZipFile(archive, "w") as bundle:
            info = zipfile.ZipInfo("actual/original.json")
            info.external_attr = (stat.S_IFREG | 0o600) << 16
            bundle.writestr(info, b'{"original":true}\n')
        reference = {"bytes": archive.stat().st_size, "sha256": C.sha(archive.read_bytes())}
        with zipfile.ZipFile(archive) as bundle:
            info = bundle.getinfo("actual/original.json")
            rows = [{"path": info.filename, "bytes": info.file_size, "CRC": info.CRC,
                     "mode": info.external_attr >> 16, "sha256": C.sha(bundle.read(info))}]
        opened, index = I.archive_index(archive, reference, rows, "appEvidence")
        opened.close()
        self.assertEqual(set(index), {"actual/original.json"})
        with self.assertRaisesRegex(ValueError, "Complete finite original ZIP index"):
            I.archive_index(archive, reference, [], "appEvidence")
        altered = copy.deepcopy(rows)
        altered[0]["CRC"] ^= 1
        with self.assertRaisesRegex(ValueError, "size/CRC/pin"):
            I.archive_index(archive, reference, altered, "appEvidence")

    def test_startup_owner_requires_whole_hash_and_same_run(self):
        owner = {"schema": "pinkha-current-product-editor-hosted-context-v1",
                 "executionEnvironment": "GitHub-Actions-owned-current-product",
                 "repository": "davidpovarsky/anytype-swift",
                 "workflowPath": ".github/workflows/pinkha-current-product-editor.yml",
                 "runID": "12", "runAttempt": "1", "job": "editor_en",
                 "platform": "Darwin", "architecture": "arm64", "runnerUID": 501, "runnerGID": 20,
                 "workflowSourceCommit": "a" * 40}
        admission = {"hostedOwner": owner, "hostedOwnerSHA256":
                     C.sha(json.dumps(owner, sort_keys=True, separators=(",", ":")).encode())}
        binding = {"runID": "12", "runAttempt": "1"}
        self.assertTrue(S._hosted_current_owner(admission, binding))
        with self.assertRaisesRegex(ValueError, "authenticated hosted editor owner"):
            S._hosted_current_owner(admission, {**binding, "runID": "13"})
        changed = copy.deepcopy(admission)
        changed["hostedOwner"]["runnerUID"] += 1
        with self.assertRaisesRegex(ValueError, "authenticated hosted editor owner"):
            S._hosted_current_owner(changed, binding)

    def test_new_command_adapter_refuses_compiler_and_foreign_device(self):
        adapter = object.__new__(R.HostedCommands)
        adapter.source = self.root
        adapter.selection = {"ownedName": "owned", "deviceType": "type", "runtime": "runtime"}
        adapter.created = {}
        adapter.initial_devices = {C.PROTECTED.lower()}
        for argv in (["xcodebuild", "build"], ["xcrun", "simctl", "shutdown", C.PROTECTED],
                     ["xcrun", "simctl", "delete", "all"]):
            with self.assertRaises(ValueError):
                adapter._allowed(argv, "offline-negative")
        adapter._allowed(["git", "-C", str(self.root), "rev-parse", "HEAD"], "source-only")

    def test_new_budget_preserves_full_timeout_and_128_command_ceiling(self):
        now = time.monotonic()
        base = SimpleNamespace(policy={"maximumCommandsPerJob": 128, "memoryLiveBytes": 256 * C.MIB},
            deadline=now + 100, cleanup_deadline=now + 700, pulse=lambda *_: None)
        budget = R.HostedBudget(base, {})
        budget.last_memory = now
        with self.assertRaisesRegex(ValueError, "Full original timeout"):
            budget.admit_command("fixture", "too-long", 120, False)
        self.assertEqual(budget.direct, 0)
        budget.admit_command("fixture", "full60", 60, False)
        self.assertEqual(budget.command_rows, [{"namespace": "fixture", "label": "full60",
                                               "timeout": 60, "cleanup": False}])
        budget.direct = 128
        with self.assertRaisesRegex(ValueError, "command ceiling"):
            budget.admit_command("fixture", "one-too-many", 1, False)

    def test_request_rejects_missing_control_before_loading_any_control(self):
        request = json.loads((HERE / "requests/current-editor.inactive.json").read_text())
        request["appSource"] = {"commit": "a" * 40, "tree": "b" * 40}
        request["controlFiles"].pop("basis/owned73bb.original.py")
        location = self.root / C.PREFIX / "requests/current-editor.json"
        location.parent.mkdir(parents=True)
        location.write_text(json.dumps(request))
        with self.assertRaisesRegex(ValueError, "Every exact executing control"):
            C.request_input(location, self.root, require_ready=False)

    def test_previous_window_accepts_exact_closure_and_refuses_other_source(self):
        request = {"continuationRequired": True, "rootWindow": "root-fixture-001", "family": "iphone",
                   "appSource": {"commit": "a" * 40, "tree": "b" * 40}}
        body = {"schema": "pinkha-current-product-editor-hosted-continuation-v1",
                "status": "PASS_ORIGINAL_EDITOR_TWO_CELLS_VISUAL_PENDING", "runID": "12", "runAttempt": "1",
                "workflowSourceCommit": "c" * 40, "job": "editor_en", "rootWindow": request["rootWindow"],
                "family": "iphone", "language": "en", "appSource": request["appSource"],
                "allKnownGroupsClosed": True, "commands": 100, "activeAndCleanupSeconds": 1000,
                "cellIDs": ["iphone-en-light", "iphone-en-dark"],
                "qualifiedPreparations": 2, "qualifiedUIMethods": 8}
        archive = self.root / "prior.zip"
        def emit(value):
            with zipfile.ZipFile(archive, "w") as bundle:
                bundle.writestr("continuation.json", json.dumps(value).encode())
        emit(body)
        metadata = {"size_in_bytes": archive.stat().st_size}
        env = {"GITHUB_RUN_ID": "12", "GITHUB_RUN_ATTEMPT": "1", "GITHUB_SHA": "c" * 40}
        with patch.dict(os.environ, env), \
             patch.object(I, "preceding_artifact_metadata", return_value=(metadata, {"fixture": True})), \
             patch.object(I, "download_artifact", return_value=archive):
            accepted, _ = I.previous_window(request, "1", "d" * 64)
            self.assertEqual(accepted, body)
            altered = copy.deepcopy(body)
            altered["appSource"]["commit"] = "e" * 40
            emit(altered)
            with self.assertRaisesRegex(ValueError, "prior two-cell original owner closure"):
                I.previous_window(request, "1", "d" * 64)

    def test_original_loader_retains_consumer_declarations_without_starting_children(self):
        import inspect
        import subprocess
        from hosted_editor_originals import Originals, HOST_PATH
        fixture = json.loads((HERE / "tests/original-python-controls.json").read_text())
        source = self.root / "original-source"
        source.mkdir()
        for name, row in fixture["files"].items():
            data = row["body"].encode()
            self.assertEqual((len(data), C.sha(data), C.git_blob(data)),
                             (row["bytes"], row["sha256"], row["gitBlob"]))
            path = source / C.relative(name)
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_bytes(data)
        originals = Originals(source, HERE)
        try:
            with patch.object(subprocess, "Popen", side_effect=AssertionError("No source fixture may start a child")):
                originals.install()
                originals.install_runtime(SimpleNamespace(is_open=True, cwd=self.root), {})
                names = {"__init__", "command", "container", "installed", "create", "appearance",
                         "stage", "read_private", "preserve", "wave"}
                actual = {name for name, value in vars(originals.host.Consumer).items() if callable(value)}
                self.assertEqual(actual, names)
                whole = fixture["files"][HOST_PATH]["body"]
                for name in names:
                    method = getattr(originals.host.Consumer, name)
                    self.assertEqual(method.__code__.co_filename, str(source / HOST_PATH))
                    self.assertIn(inspect.getsource(method), whole)
                originals.unchanged()
        finally:
            owned = dict(originals.modules)
            originals.close()
            self.assertTrue(all(sys.modules.get(name) is not module for name, module in owned.items()))

if __name__ == "__main__":
    unittest.main(verbosity=2)
