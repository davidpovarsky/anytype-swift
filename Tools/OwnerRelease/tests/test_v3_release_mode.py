#!/usr/bin/env python3
"""Portable source controls, not App/Archive/Apple execution evidence.

All original modules are loaded with their whole pinned SHA. Temporary Git
fixtures exercise complete source custody locally and are never activation
requests or replacement product receipts.
"""
from __future__ import annotations

import argparse
import ast
import copy
import hashlib
import importlib.util
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import types
import unittest

sys.dont_write_bytecode = True
TOOLS = Path(__file__).resolve().parents[1]
ORIGINAL_SOURCE = Path(__file__).resolve().parents[3]
FAILED_APPLE_PROOF = None


def load(path, name):
    module = types.ModuleType(name)
    module.__file__ = str(path)
    exec(compile(path.read_bytes(), str(path), "exec"), module.__dict__)
    return module


def git(source, *argv):
    return subprocess.check_output(["git", "-C", str(source), *argv], timeout=30)


def commit_fixture(source):
    git(source, "add", ".")
    git(source, "-c", "user.name=Pinkha source-custody test",
        "-c", "user.email=source-test@example.invalid", "commit", "-qm", "Local test fixture")


class LocalSnapshotExecution:
    """Only local Git reads; no Apple command, owner lock or native process."""
    def __init__(self, source, root):
        self.source, self.root = source, root
        root.mkdir()
        self.budget = types.SimpleNamespace(pulse=lambda: None)

    def run(self, argv, label, seconds=60):
        if str(argv[0]) != "git":
            raise AssertionError("Non-Git command in source-only snapshot test")
        output = subprocess.check_output(list(map(str, argv)), timeout=30)
        path = self.root / (label + ".log")
        with path.open("xb") as stream:
            stream.write(output)
        return path, {"testHarness": "LOCAL_GIT_ONLY"}

    def text(self, argv, label, seconds=60):
        path, _ = self.run(argv, label, seconds)
        return path.read_text().strip()


class CurrentReleaseSourceControls(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.entry = load(TOOLS / "run_v3_owner_release.py", "v3_test_entry")
        cls.mode = load(TOOLS / "v3_release_mode.py", "v3_test_mode")
        cls.original = cls.entry.original_module(ORIGINAL_SOURCE / "Tools/OwnerRelease/run_owner_release.py")
        cls.original.K = cls.original.module(ORIGINAL_SOURCE / "Tools/OwnerRelease/release_contracts.py",
            cls.mode.CONTRACTS_SHA, "v3_test_original_contracts")
        cls.K = cls.original.K
        cls.application = cls.original.module(ORIGINAL_SOURCE / "Tools/OwnerRelease/release_application_inputs.py",
            cls.mode.APPLICATION_SHA, "v3_test_original_application")
        cls.helper = cls.original.module(ORIGINAL_SOURCE / "Tools/PinkhaHostedAcceptance/application_inputs.py",
            cls.mode.HELPER_SHA, "v3_test_original_graph")
        cls.post = cls.original.module(ORIGINAL_SOURCE / "Tools/OwnerRelease/asc_internal_delivery.py",
            cls.original.POST_UPLOAD_SHA, "v3_test_original_asc")
        cls.template = json.loads((TOOLS / "request.v3.inactive.json").read_bytes())

    def fixture(self, directory, links=None):
        source = Path(directory) / "source"
        source.mkdir()
        subprocess.run(["git", "init", "-q", str(source)], check=True, timeout=30)
        for index in range(1001):
            (source / (str(index) + ".txt")).write_bytes((str(index) + "\n").encode())
        (source / "0.txt").chmod(0o755)
        for name, target in (links or {}).items():
            (source / name).symlink_to(target)
        commit_fixture(source)
        request = {"source": {"commit": git(source, "rev-parse", "HEAD").decode().strip(),
            "tree": git(source, "rev-parse", "HEAD^{tree}").decode().strip(), "fileCount": 1001 + len(links or {})},
            "limits": {"maxFileBytes": 1024**2}}
        return source, request

    def test_complete_original_phase_body_is_preserved(self):
        source = Path(self.original.__file__).read_text()
        node = next(row for row in ast.parse(source).body
                    if isinstance(row, ast.FunctionDef) and row.name == "run_phase")
        body = ast.get_source_segment(source, node)
        admission, preflight, settings = (lambda *args: None for _ in range(3))
        phase, proof = self.mode.project_original_phase(self.original, admission, preflight, settings)
        expected = body.replace('sourceMode="application-v1"', 'sourceMode="application-v3"')
        self.assertEqual(proof["originalSHA256"], hashlib.sha256(body.encode()).hexdigest())
        self.assertEqual(proof["selectedSHA256"], hashlib.sha256(expected.encode()).hexdigest())
        self.assertEqual(proof["onlySourceChange"], {"before": 'sourceMode="application-v1"',
                                                   "after": 'sourceMode="application-v3"'})
        for name in ("archive_command", "verify_bundle", "qualify_prior", "asc_command", "complete_internal_delivery",
                     "source_input_maps", "binding"):
            self.assertIs(phase.__globals__[name], getattr(self.original, name))
        self.assertIs(phase.__globals__["admission"], admission)
        self.assertIs(phase.__globals__["preflight"], preflight)
        self.assertIs(phase.__globals__["build_settings"], settings)

    def test_all_new_semantics_are_in_original_archive_and_asc_binding(self):
        baseline = copy.deepcopy(self.template)
        initial = self.original.binding(baseline)
        self.assertEqual(initial, self.post.release_binding(baseline))
        for field in self.mode.CONTEXT_FIELDS:
            changed = copy.deepcopy(baseline)
            changed[field] = {"source_control_test_change": changed[field]}
            changed["qualifiedProducts"]["v3Context"] = self.mode.context(changed)
            self.assertNotEqual(self.original.binding(changed), initial, field)
            self.assertEqual(self.original.binding(changed), self.post.release_binding(changed), field)

    def test_context_mirror_cannot_omit_a_current_semantic_field(self):
        # Only readiness is out of scope for this pure context unit; the next
        # test invokes the complete real ready_request through the actual CLI.
        shape_only = types.SimpleNamespace(K=types.SimpleNamespace(ready_request=lambda request: request),
            bound_native_environment=self.original.bound_native_environment,
            POST_UPLOAD_SHA=self.original.POST_UPLOAD_SHA, OWNER_SHA=self.original.OWNER_SHA)
        request = copy.deepcopy(self.template)
        request["v3MemoryLimits"] = {"minimumHostFreeRAMBytes": 1024**3, "maximumOwnedProcessRSSBytes": 1024**3}
        request["qualifiedProducts"]["v3Context"] = self.mode.context(request)
        self.mode.validate_request(shape_only, self.application, request)
        for field in self.mode.CONTEXT_FIELDS:
            changed = copy.deepcopy(request)
            del changed["qualifiedProducts"]["v3Context"][field]
            with self.assertRaisesRegex(ValueError, "every current V3 semantic input"):
                self.mode.validate_request(shape_only, self.application, changed)

    def test_actual_memory_budget_is_bound_across_phases(self):
        shape_only = types.SimpleNamespace(K=types.SimpleNamespace(ready_request=lambda request: request),
            bound_native_environment=self.original.bound_native_environment,
            POST_UPLOAD_SHA=self.original.POST_UPLOAD_SHA, OWNER_SHA=self.original.OWNER_SHA)
        request = copy.deepcopy(self.template)
        request["v3MemoryLimits"] = {"minimumHostFreeRAMBytes": 1024**3, "maximumOwnedProcessRSSBytes": 3 * 1024**3}
        request["qualifiedProducts"]["v3Context"] = self.mode.context(request)
        self.mode.validate_request(shape_only, self.application, request)
        baseline = self.original.binding(request)
        for key in request["v3MemoryLimits"]:
            changed = copy.deepcopy(request)
            changed["v3MemoryLimits"][key] += 1
            with self.assertRaisesRegex(ValueError, "every current V3 semantic input"):
                self.mode.validate_request(shape_only, self.application, changed)
            changed["qualifiedProducts"]["v3Context"] = self.mode.context(changed)
            self.mode.validate_request(shape_only, self.application, changed)
            self.assertNotEqual(self.original.binding(changed), baseline)
            self.assertEqual(self.original.binding(changed), self.post.release_binding(changed))

    def test_inactive_actual_cli_refuses_before_output_or_children(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            request = copy.deepcopy(self.template)
            request["outputRoot"] = str(root / "pinkha-owner-release-must-not-exist")
            raw = (json.dumps(request) + "\n").encode()
            path = root / "request.json"
            path.write_bytes(raw)
            result = subprocess.run([sys.executable, "-B", str(TOOLS / "run_v3_owner_release.py"),
                "--original-source", str(ORIGINAL_SOURCE), "--request", str(path),
                "--request-sha256", hashlib.sha256(raw).hexdigest()],
                capture_output=True, text=True, timeout=30)
            self.assertNotEqual(result.returncode, 0)
            self.assertIn("Inactive Release proposal", result.stderr)
            self.assertFalse(Path(request["outputRoot"]).exists())
            self.assertEqual(sorted(path.name for path in root.iterdir()), ["request.json"])

    def test_inactive_product_contract_cannot_reach_current_api(self):
        path = TOOLS / "product-inputs.v3.inactive.json"
        request = {"qualifiedProducts": {"contract": self.K.file_ref(path)}}
        with self.assertRaisesRegex(ValueError, "Complete activated current V3 product inputs"):
            self.mode.load_inputs(self.original, ORIGINAL_SOURCE, request)

    def test_failed_local_cms_is_not_qualified(self):
        claim = {"passed": False} if FAILED_APPLE_PROOF is None else json.loads(FAILED_APPLE_PROOF.read_bytes())
        if FAILED_APPLE_PROOF is not None:
            self.assertEqual(hashlib.sha256(FAILED_APPLE_PROOF.read_bytes()).hexdigest(),
                             "c50edbd821762646278c82cecb5710207a55e09c56f85b4efe77e78246f44ed0")
            self.assertIs(claim["passed"], False)
        with self.assertRaisesRegex(ValueError, "absent or failed"):
            self.mode.validate_local_profile_claim(self.K, claim, {}, self.mode.BASE_APP)
        # The original grant semantics, including this actual known mismatch,
        # are preserved. This test does not create a replacement Apple grant.
        self.assertFalse(self.K.permits(False, True))
        self.assertFalse(self.K.permits("*", ["applinks:invite-stage.any.coop", "applinks:invite.any.coop"]))

    def test_current_eighty_pin_graph_uses_original_validator(self):
        raw = (ORIGINAL_SOURCE / self.K.LOCK_PATH).read_bytes()
        self.assertEqual(hashlib.sha256(raw).hexdigest(),
                         "3c30632004f2af9072f76d4cd8b4344a811027e8670cd2b6c500fc2c52d80cc9")
        lock = json.loads(raw)
        self.assertEqual(len(lock["pins"]), 80)
        approved = {row["identity"]: {"locations": [row["location"]], "state": row["state"]}
                    for row in lock["pins"]}
        _, accepted = self.helper.graph_rows(raw, approved)
        self.assertEqual(set(accepted), set(approved))
        for change in ("missing", "duplicate", "revision", "location"):
            value = copy.deepcopy(lock)
            if change == "missing":
                value["pins"].pop()
            elif change == "duplicate":
                value["pins"].append(value["pins"][0])
            elif change == "revision":
                value["pins"][0]["state"]["revision"] = "0" * 40
            else:
                value["pins"][0]["location"] += "/different"
            with self.assertRaises((ValueError, RuntimeError)):
                self.helper.graph_rows(json.dumps(value).encode(), approved)

    def test_managed_package_path_projection_is_exact_and_closed(self):
        root = Path("/fixture/managed/sources/actual-job-key")
        selected = self.mode.ActualAppPackageDirectory(root)
        self.assertEqual(selected / "SourcePackages/workspace-state.json", root / "workspace-state.json")
        self.assertEqual(selected / "SourcePackages/checkouts" / "a2ui", root / "checkouts/a2ui")
        for other in ("SourcePackages", "SourcePackages/../outside", "arbitrary", "SourcePackages/repositories"):
            with self.assertRaisesRegex(ValueError, "Unreviewed original checkout API path"):
                selected / other

    def test_regular_snapshot_is_exactly_the_original_complete_snapshot(self):
        with tempfile.TemporaryDirectory() as directory:
            source, request = self.fixture(directory)
            old = LocalSnapshotExecution(source, Path(directory) / "original")
            new = LocalSnapshotExecution(source, Path(directory) / "current")
            _, expected = self.original.source_snapshot(old, request, "snapshot")
            _, actual = self.mode.source_snapshot(self.original, new, request, "snapshot")
            self.assertEqual(actual, expected)
            self.assertEqual(actual["files"]["0.txt"]["mode"], "100755")

    def test_tracked_links_preserve_git_link_text_without_dereference(self):
        links = {"existing-link": "0.txt", "dangling-link": "missing-inside-source.txt"}
        with tempfile.TemporaryDirectory() as directory:
            source, request = self.fixture(directory, links)
            old = LocalSnapshotExecution(source, Path(directory) / "original")
            with self.assertRaisesRegex(ValueError, "No unmerged/link/submodule"):
                self.original.source_snapshot(old, request, "snapshot")
            new = LocalSnapshotExecution(source, Path(directory) / "current")
            _, actual = self.mode.source_snapshot(self.original, new, request, "snapshot")
            self.assertEqual(actual["count"], 1003)
            for name, text in links.items():
                row = actual["files"][name]
                raw = os.fsencode(text)
                self.assertEqual(row["mode"], "120000")
                self.assertEqual(row["linkTarget"], text)
                self.assertEqual(row["bytes"], len(raw))
                self.assertEqual(row["sha256"], hashlib.sha256(raw).hexdigest())
                self.assertEqual(row["gitBlob"], hashlib.sha1(b"blob " + str(len(raw)).encode() + b"\0" + raw).hexdigest())
            # A tracked-link replacement is a real source drift, not accepted
            # merely because a regular file contains the same link text.
            (source / "existing-link").unlink()
            (source / "existing-link").write_text("0.txt")
            changed = LocalSnapshotExecution(source, Path(directory) / "changed")
            with self.assertRaises(ValueError):
                self.mode.source_snapshot(self.original, changed, request, "snapshot")

    def test_committed_link_cannot_escape_the_source_root(self):
        with tempfile.TemporaryDirectory() as directory:
            source, request = self.fixture(directory, {"escaped-link": "../outside-source"})
            new = LocalSnapshotExecution(source, Path(directory) / "current")
            with self.assertRaisesRegex(ValueError, "escapes its source root"):
                self.mode.source_snapshot(self.original, new, request, "snapshot")


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--original-source", type=Path, default=ORIGINAL_SOURCE)
    parser.add_argument("--failed-apple-proof", type=Path)
    args, remaining = parser.parse_known_args()
    ORIGINAL_SOURCE = args.original_source.resolve(strict=True)
    FAILED_APPLE_PROOF = args.failed_apple_proof
    unittest.main(argv=[sys.argv[0], *remaining])
