import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from hosted_consumer_install import boot_owned_consumer_simulator

UDID = "3E72A069-44F0-443D-BD71-9F77C016825F"


class ConsumerBootTests(unittest.TestCase):
    def setUp(self):
        self.temporary = tempfile.TemporaryDirectory()
        self.addCleanup(self.temporary.cleanup)
        self.root = Path(self.temporary.name)
        self.evidence = self.root / "evidence"
        self.evidence.mkdir()
        self.calls = []

    def command(self, argv, root, evidence, name, timeout):
        self.calls.append((argv, name, timeout))
        return ""

    def receipt(self):
        return json.loads((self.evidence / "consumer-boot.json").read_text())

    def test_one_actual_boot_and_bounded_ready_wait_grant_no_runtime_qualification(self):
        value = boot_owned_consumer_simulator(self.root, self.evidence, UDID, self.command)
        self.assertEqual(self.calls, [
            (["xcrun", "simctl", "boot", UDID], "boot-owned-simulator", 60),
            (["xcrun", "simctl", "bootstatus", UDID, "-b"], "boot-status", 600)])
        self.assertEqual(value["status"], "BOOT_COMMAND_PASS_RUNTIME_NOT_QUALIFIED")
        self.assertFalse(value["runtime_qualified"])
        self.assertFalse(value["automatic_retry"])
        self.assertEqual(value["attempts"], 1)
        self.assertFalse((self.evidence / "QUALIFICATION.json").exists())

    def test_original_release_evidence_label_is_preserved(self):
        boot_owned_consumer_simulator(self.root, self.evidence, UDID, self.command,
                                      status_label="owned-simulator-bootstatus")
        self.assertEqual(self.calls[-1][1], "owned-simulator-bootstatus")

    def test_ready_timeout_is_preserved_if_all_diagnostics_fail(self):
        failure = subprocess.TimeoutExpired(["xcrun", "simctl", "bootstatus"], 600)
        def command(argv, root, evidence, name, timeout):
            self.calls.append((argv, name, timeout))
            if name == "boot-owned-simulator":
                return ""
            if name == "boot-status":
                raise failure
            raise RuntimeError("diagnostic unavailable")
        with self.assertRaises(subprocess.TimeoutExpired) as caught:
            boot_owned_consumer_simulator(self.root, self.evidence, UDID, command)
        self.assertIs(caught.exception, failure)
        self.assertEqual(sum(name == "boot-owned-simulator" for _, name, _ in self.calls), 1)
        self.assertEqual(sum(name == "boot-status" for _, name, _ in self.calls), 1)
        self.assertEqual(self.receipt()["phase"], "BOOT_STATUS")
        self.assertEqual(self.receipt()["status"], "FAIL")
        self.assertFalse(self.receipt()["runtime_qualified"])
        self.assertEqual(len(self.receipt()["failure_diagnostics"]), 3)
        self.assertTrue(all(row["status"] == "CAPTURE_FAILED"
                            for row in self.receipt()["failure_diagnostics"]))
        self.assertLessEqual(sum(seconds for _, name, seconds in self.calls
                                 if name.startswith("boot-failure-")), 60)

    def test_failed_boot_never_waits_for_ready_or_retries(self):
        failure = subprocess.CalledProcessError(1, ["xcrun", "simctl", "boot", UDID])
        def command(argv, root, evidence, name, timeout):
            self.calls.append((argv, name, timeout))
            if name == "boot-owned-simulator":
                raise failure
            return ""
        with self.assertRaises(subprocess.CalledProcessError) as caught:
            boot_owned_consumer_simulator(self.root, self.evidence, UDID, command)
        self.assertIs(caught.exception, failure)
        self.assertEqual(self.receipt()["phase"], "BOOT_COMMAND")
        self.assertEqual(self.receipt()["status"], "FAIL")
        self.assertFalse(any(name == "boot-status" for _, name, _ in self.calls))
        self.assertEqual(sum(name == "boot-owned-simulator" for _, name, _ in self.calls), 1)

    def test_control_interrupt_starts_no_diagnostic_work(self):
        def command(argv, root, evidence, name, timeout):
            self.calls.append((argv, name, timeout))
            raise KeyboardInterrupt()
        with self.assertRaises(KeyboardInterrupt):
            boot_owned_consumer_simulator(self.root, self.evidence, UDID, command)
        self.assertEqual(len(self.calls), 1)
        self.assertEqual(self.receipt()["status"], "STARTED")

    def test_wrong_identifier_or_label_is_rejected_before_commands(self):
        for identifier, label in [("booted", "boot-status"), (UDID, "unowned")]:
            with self.assertRaises(RuntimeError):
                boot_owned_consumer_simulator(self.root, self.evidence, identifier,
                                              self.command, status_label=label)
        self.assertEqual(self.calls, [])


if __name__ == "__main__":
    unittest.main()
