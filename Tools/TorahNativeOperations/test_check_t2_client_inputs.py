"""Synthetic public receipts only. No account, network, native process or container."""
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

import check_t2_client_inputs as inputs


class InputTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name).resolve()
        self.runtime = self.root / "native-work/client-runtime/native.test"
        self.runtime.parent.mkdir(parents=True)
        self.runtime.write_bytes(b"fixture only")
        self.runtime.chmod(0o755)
        self.receipt = self.root / "evidence/native-clients-build.json"
        self.receipt.parent.mkdir()
        digest = inputs.native.digest(self.runtime)
        self.env = dict(EXPECTED_APP_SHA="a"*40, GITHUB_RUN_ID="12", GITHUB_RUN_ATTEMPT="2",
                        T2_NATIVE_SCENARIO="offline", T2_NATIVE_CRASH_AFTER_COMMIT="false",
                        T2_NATIVE_OBSERVED_REMOVE_AFTER_REOPEN="false",
                        T2_NATIVE_CONCURRENT_REPLACE_AFTER_REOPEN="true")
        self.build = dict(protocol=inputs.native.PROTOCOL, stage="build", status="PASS_NATIVE_BUILD_AND_BASELINE_ONLY",
                          app_sha="a"*40, fixture_sha256="b"*64, run_id="12", run_attempt="2",
                          scenario="offline", two_native_clients="NOT_RUN", crash_after_commit_requested=False,
                          observed_remove_after_reopen_requested=False, concurrent_replace_after_reopen_requested=True,
                          baseline=dict(status=inputs.native.account.PASS, native_client_fixture_sha256="b"*64,
                                        identities={"new": {"binary_sha256": digest}}),
                          runtime=dict(relative_path="client-runtime/native.test", sha256=digest, uploaded=False))

    def verify(self):
        self.receipt.write_text(json.dumps(self.build))
        with patch.object(inputs.subprocess, "check_output", return_value="a"*40), \
             patch.object(inputs.native, "source_inputs", return_value=({"fixture_sha256": "b"*64}, {})):
            return inputs.check(self.root, self.env)

    def test_public_identity_only(self):
        self.assertEqual(self.verify()["status"], "INPUT_BYTES_MATCH_ONLY")

    def test_foreign_build(self):
        for key, wrong in dict(app_sha="d"*40, run_id="13", run_attempt="1", scenario="bootstrap",
                               fixture_sha256="c"*64, crash_after_commit_requested=0,
                               concurrent_replace_after_reopen_requested=False, status="FAIL").items():
            with self.subTest(key=key), patch.dict(self.build, {key: wrong}), self.assertRaises(ValueError):
                self.verify()

    def test_wrong_baseline(self):
        self.build["baseline"]["identities"]["new"]["binary_sha256"] = "0"*64
        with self.assertRaises(ValueError):
            self.verify()

    def test_changed_runtime(self):
        self.runtime.write_bytes(b"changed")
        with self.assertRaises(ValueError):
            self.verify()

    def test_attempt_used(self):
        (self.receipt.parent / "native-clients-clients.json").touch()
        with self.assertRaises(ValueError):
            self.verify()

    def test_ambiguous_tail(self):
        self.env["T2_NATIVE_CRASH_AFTER_COMMIT"] = "true"
        self.build["crash_after_commit_requested"] = True
        with self.assertRaises(ValueError):
            self.verify()

    def test_missing_identity(self):
        del self.env["GITHUB_RUN_ID"]
        with self.assertRaises(KeyError):
            self.verify()
