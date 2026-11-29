import hashlib
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from hosted_consumer_install import install_signed_consumer

UDID = "9D4C363A-0DEA-4E41-AB05-7500A470060B"


class ConsumerInstallTests(unittest.TestCase):
    def setUp(self):
        self.temporary = tempfile.TemporaryDirectory()
        self.addCleanup(self.temporary.cleanup)
        self.root = Path(self.temporary.name)
        self.evidence = self.root / "evidence"
        self.evidence.mkdir()
        self.app = self.root / "OriginalEditorConsumer.app"
        self.app.mkdir()
        (self.app / "OriginalEditorConsumer").write_bytes(b"original bytes")
        self.calls = []

    def command(self, argv, root, evidence, name, timeout):
        self.calls.append((argv, name, timeout))
        return ""

    def receipt(self):
        return json.loads((self.evidence / "consumer-install.json").read_text())

    def test_single_bounded_success_does_not_grant_runtime_qualification(self):
        before = (self.app / "OriginalEditorConsumer").read_bytes()
        value = install_signed_consumer(self.root, self.evidence, self.app, UDID, self.command)
        self.assertEqual(len(self.calls), 1)
        self.assertEqual(self.calls[0], (["xcrun", "simctl", "install", UDID, str(self.app)],
                                        "install-external-consumer", 600))
        self.assertEqual(value["status"], "INSTALL_COMMAND_PASS_RUNTIME_NOT_QUALIFIED")
        self.assertFalse(value["runtime_qualified"])
        self.assertFalse(value["automatic_retry"])
        self.assertEqual(value["consumer_bytes"], len(before))
        self.assertEqual((self.app / "OriginalEditorConsumer").read_bytes(), before)
        self.assertFalse((self.app / "QUALIFICATION.json").exists())

    def test_timeout_is_preserved_when_every_diagnostic_also_fails(self):
        failure = subprocess.TimeoutExpired(["xcrun", "simctl", "install"], 600)
        def command(argv, root, evidence, name, timeout):
            self.calls.append((argv, name, timeout))
            if name == "install-external-consumer":
                raise failure
            raise RuntimeError("diagnostic unavailable")
        with self.assertRaises(subprocess.TimeoutExpired) as caught:
            install_signed_consumer(self.root, self.evidence, self.app, UDID, command)
        self.assertIs(caught.exception, failure)
        self.assertEqual(sum(name == "install-external-consumer" for _, name, _ in self.calls), 1)
        self.assertEqual(self.receipt()["status"], "FAIL")
        self.assertFalse(self.receipt()["runtime_qualified"])
        self.assertEqual(len(self.receipt()["failure_diagnostics"]), 3)
        self.assertTrue(all(row["status"] == "CAPTURE_FAILED"
                            for row in self.receipt()["failure_diagnostics"]))
        self.assertLessEqual(sum(seconds for _, name, seconds in self.calls
                                 if name != "install-external-consumer"), 60)

    def test_nonzero_install_stays_failed_even_when_diagnostics_pass(self):
        failure = subprocess.CalledProcessError(1, ["xcrun", "simctl", "install"])
        def command(argv, root, evidence, name, timeout):
            self.calls.append((argv, name, timeout))
            if name == "install-external-consumer":
                raise failure
            return ""
        with self.assertRaises(subprocess.CalledProcessError) as caught:
            install_signed_consumer(self.root, self.evidence, self.app, UDID, command)
        self.assertIs(caught.exception, failure)
        self.assertEqual(self.receipt()["status"], "FAIL")
        self.assertEqual(self.receipt()["attempts"], 1)

    def test_control_interrupt_does_not_start_diagnostic_work(self):
        def command(*args):
            raise KeyboardInterrupt()
        with self.assertRaises(KeyboardInterrupt):
            install_signed_consumer(self.root, self.evidence, self.app, UDID, command)
        self.assertEqual(self.receipt()["status"], "STARTED")
        self.assertFalse(self.receipt()["runtime_qualified"])

    def test_wrong_simulator_identifier_is_rejected_before_command(self):
        with self.assertRaises(RuntimeError):
            install_signed_consumer(self.root, self.evidence, self.app, "booted", self.command)
        self.assertEqual(self.calls, [])

    def test_all_hosted_adapters_still_invert_to_unchanged_original_controls(self):
        root = Path(__file__).resolve().parents[3]
        manifest = json.loads((root / "Tools/OriginalEditor/HostedSDK/CONTROL_ADAPTATION.json").read_text())
        self.assertFalse(manifest["original_validation_removals"])
        self.assertFalse(manifest["native_product_changes"])
        for name, entry in manifest["files"].items():
            # Git checkout may apply CRLF on Windows; the producer always uses LF.
            raw = (root / name).read_bytes().replace(b"\r\n", b"\n")
            self.assertEqual(hashlib.sha256(raw).hexdigest(), entry["adapted_sha256"], name)
            inverse = raw.decode()
            for edit in reversed(entry["edits"]):
                self.assertEqual(inverse.count(edit["after"]), 1, name)
                inverse = inverse.replace(edit["after"], edit["before"], 1)
            original = subprocess.check_output(["git", "-C", str(root), "show",
                                                manifest["original_base"] + ":" + entry["original_path"]])
            self.assertEqual(hashlib.sha256(original).hexdigest(), entry["original_sha256"], name)
            self.assertEqual(inverse.encode(), original, name)
            self.assertEqual((root / entry["original_path"]).read_bytes().replace(b"\r\n", b"\n"), original, name)


if __name__ == "__main__":
    unittest.main()
