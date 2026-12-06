"""Small metadata and native clone controls; no SDK compiler or qualification."""
import copy
import importlib.util
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import application_release_package_cache as cache


class QualifiedPackageCacheTests(unittest.TestCase):
    def setUp(self):
        self.policy = cache.read_policy()
        self.before = {
            "head_sha": self.policy["source_sha"],
            "run_id": self.policy["debug_owner"],
            "execution_identity": {"run_id": self.policy["debug_owner"]},
            "assistant_dependency_source": {"hanlin_source": self.policy["hanlin_source"],
                                            "application_sdk": {"mode": "application-v1"}},
        }
        self.qualification = copy.deepcopy(self.policy["qualification_fields"])
        self.lock = {"pins": list(copy.deepcopy(self.policy["pins"]).values())}
        self.state = copy.deepcopy(self.policy["workspace_state"])

    def admit(self):
        return cache.validate_metadata(self.policy, self.before, self.qualification, self.lock, self.state)

    def test_exact_original_metadata_is_cache_only(self):
        value = self.admit()
        self.assertEqual((value["pin_count"], value["artifact_count"]), (79, 47))
        self.assertFalse(value["grants_product_acceptance"])

    def test_other_source_rejected(self):
        self.before["head_sha"] = "0" * 40
        with self.assertRaisesRegex(RuntimeError, "different source"): self.admit()

    def test_other_original_owner_rejected(self):
        self.before["execution_identity"]["run_id"] = "local-other"
        with self.assertRaisesRegex(RuntimeError, "different source"): self.admit()

    def test_other_sdk_cohort_rejected(self):
        self.before["assistant_dependency_source"]["hanlin_source"] = "0" * 40
        with self.assertRaisesRegex(RuntimeError, "different source"): self.admit()

    def test_incomplete_qualification_rejected(self):
        self.qualification["phase"] = "FRAMEWORK_BUILD"
        with self.assertRaisesRegex(RuntimeError, "qualified Debug"): self.admit()

    def test_failed_qualification_rejected(self):
        self.qualification["status"] = "FAIL"
        with self.assertRaisesRegex(RuntimeError, "qualified Debug"): self.admit()

    def test_missing_pin_rejected(self):
        self.lock["pins"].pop()
        with self.assertRaisesRegex(RuntimeError, "lock changed"): self.admit()

    def test_changed_pin_rejected(self):
        self.lock["pins"][0]["state"]["revision"] = "0" * 40
        with self.assertRaisesRegex(RuntimeError, "lock changed"): self.admit()

    def test_changed_checkout_rejected(self):
        row = next(x for x in self.state["object"]["dependencies"] if x["state"]["name"] == "sourceControlCheckout")
        row["state"]["checkoutState"]["revision"] = "0" * 40
        with self.assertRaisesRegex(RuntimeError, "revision differs"): self.admit()

    def test_checkout_escape_rejected(self):
        row = next(x for x in self.state["object"]["dependencies"] if x["state"]["name"] == "sourceControlCheckout")
        row["subpath"] = "../outside"
        with self.assertRaisesRegex(RuntimeError, "escapes"): self.admit()

    def test_unreviewed_local_artifact_rejected(self):
        row = next(x for x in self.state["object"]["artifacts"] if x["source"] == {"type": "local"})
        row["path"] = "/tmp/unknown-native.xcframework"
        with self.assertRaisesRegex(RuntimeError, "workspace metadata differs"): self.admit()

    def test_artifact_omission_rejected(self):
        self.state["object"]["artifacts"].pop()
        with self.assertRaisesRegex(RuntimeError, "workspace metadata differs"): self.admit()

    def test_explicit_cache_flag_is_supported(self):
        run = subprocess.run([sys.executable, "-B", str(HERE / "run_release.py"), "--help"],
                             stdout=subprocess.PIPE, stderr=subprocess.PIPE, check=False)
        self.assertEqual(run.returncode, 0, run.stderr.decode())
        self.assertIn("--package-cache-seed", run.stdout.decode())

    def test_path_alias_rejected(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp).resolve()
            actual = root / "actual"; actual.write_bytes(b"owned source")
            alias = root / "alias"; alias.symlink_to(actual)
            with self.assertRaisesRegex(RuntimeError, "aliased"):
                cache.exact_path(alias, directory=False)

    def test_native_clone_is_private_and_exact(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp).resolve()
            source, target = root / "source", root / "clone"
            source.write_bytes(b"owned clone fixture" * 100)
            source.chmod(0o640)
            cache.clone_file(source, target)
            self.assertEqual(source.read_bytes(), target.read_bytes())
            self.assertEqual(source.stat().st_mode, target.stat().st_mode)
            self.assertNotEqual(source.stat().st_ino, target.stat().st_ino)
            target.write_bytes(b"private new bytes")
            self.assertEqual(source.read_bytes(), b"owned clone fixture" * 100)

    def test_clone_refuses_existing_target_without_writing(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp).resolve()
            source, target = root / "source", root / "target"
            source.write_bytes(b"donor")
            target.write_bytes(b"existing custody")
            before = (target.read_bytes(), target.stat().st_ino, target.stat().st_mtime_ns)
            with self.assertRaisesRegex(RuntimeError, "Unsafe"):
                cache.clone_file(source, target)
            self.assertEqual(before, (target.read_bytes(), target.stat().st_ino, target.stat().st_mtime_ns))

    def test_clone_refuses_dangling_alias(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp).resolve()
            source, target = root / "source", root / "alias"
            source.write_bytes(b"donor")
            target.symlink_to(root / "absent")
            with self.assertRaisesRegex(RuntimeError, "Unsafe"):
                cache.clone_file(source, target)
            self.assertTrue(target.is_symlink())


    def test_exact_local_mapping_retains_fifteen_original_hanlin_inputs(self):
        from application_relocate_package_cache import original_application_local_artifact
        root = Path(self.policy["source_root"])
        seed = root / self.policy["seed_relative_path"]
        derived = root / "build/test-never-created/producer-derived"
        results = {}
        for name, row in self.policy["local_artifacts"].items():
            source, target = original_application_local_artifact(root, seed, derived, copy.deepcopy(row))
            results[name] = (source, target)
            if name == "llama":
                self.assertTrue(source.is_relative_to(seed / "SourcePackages/checkouts"))
                self.assertTrue(target.is_relative_to(derived / "SourcePackages/checkouts"))
            else:
                self.assertEqual(source, target)
                self.assertTrue(source.is_relative_to(root / "Dependencies"))
        self.assertEqual(len(results), 17)
        self.assertEqual(sum(a.is_relative_to(root / "Dependencies/Hanlin") for a, b in results.values()), 15)

    def test_local_artifact_alias_metadata_is_rejected(self):
        from application_relocate_package_cache import original_application_local_artifact
        root = Path(self.policy["source_root"])
        row = copy.deepcopy(self.policy["local_artifacts"]["llama"])
        row["path"] = str(root / "build/unowned/llama.xcframework")
        with self.assertRaisesRegex(RuntimeError, "Unreviewed"):
            original_application_local_artifact(root, root / self.policy["seed_relative_path"],
                root / "build/test-never-created/producer-derived", row)


if __name__ == "__main__":
    unittest.main()
