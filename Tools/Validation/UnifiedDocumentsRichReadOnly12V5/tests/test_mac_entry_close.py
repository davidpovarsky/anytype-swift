"""Isolated public close() behavior tests; no native or physical-return evidence.

Only OS observations and unrelated environment/source proof are replaced. The
actual imported close function, result serialization and global-ps parser run.
Each synthetic result lives in a temporary directory and is removed on exit.
"""
import contextlib
import hashlib
import io
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

CONTROL = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(CONTROL))
import mac_entry as entry

OBSERVED = []


class CloseNamespaceTests(unittest.TestCase):
    def close_fixture(self, frames, *, known_alive=False):
        with tempfile.TemporaryDirectory(prefix="ud-close-fixture-") as temporary:
            root = Path(temporary) / "workspace"
            root.mkdir()
            config_path = root / "native-config.json"
            config_path.write_text('{"fixtureOnly": true}\n')
            original_path = root / "evidence/attempt01/RESULT.json"
            original_path.parent.mkdir(parents=True)
            controller = {
                "pid": 40001, "ppid": 1, "pgid": 40001,
                "rss_bytes": 0, "birth": "Mon Dec 14 22:17:54 2026",
                "command": "/usr/bin/python3 " + str(root / "checkout/mac_entry.py") + " run",
            }
            worker = dict(controller, pid=40002, pgid=40002,
                          command="/usr/bin/swift test --package-path " + str(root / "source/Modules/PinkhaAnyHost"))
            (root / "ENTRY.json").write_text(json.dumps({
                "source": entry.SOURCE, "control": "a" * 40,
                "configSHA256": entry.core.digest(config_path), "controller": controller,
            }))
            original_path.write_text(json.dumps({
                "fixtureOnly": True, "source": entry.SOURCE, "finished_at": "fixture-return",
                "physical_return": True, "component_pass": False,
                "owned_identities": {"40002": {"seen": {"40002": worker}, "retired": True}},
            }))
            (root / "SOURCE-MANIFEST.json").write_text("{}")
            observer = {
                "pid": os.getpid(), "ppid": 1, "pgid": os.getpgrp(),
                "rss_bytes": 0, "birth": "fixture observer",
                "command": "/usr/bin/python3 fixture-observer",
            }
            observed_commands = []
            frame_iter = iter(frames)

            def global_query(command, timeout=10):
                self.assertEqual(command, [
                    "/bin/ps", "-axo", "pid=,ppid=,pgid=,rss=,lstart=,args=",
                ])
                self.assertEqual(timeout, 10)
                observed_commands.append(command)
                value = next(frame_iter)
                if isinstance(value, BaseException):
                    raise value
                return value.replace("<ROOT>", str(root))

            def targeted_snapshot(pgid, seen):
                if os.getpid() in seen:
                    return {os.getpid(): observer}
                return {40001: controller} if known_alive else {}

            with contextlib.ExitStack() as stack:
                stack.enter_context(patch.object(entry, "environment",
                    return_value=(root / "checkout", root, "a" * 40, {}, config_path, {})))
                stack.enter_context(patch.object(entry, "controls", return_value=(root / "checkout", {})))
                stack.enter_context(patch.object(entry.component, "source_check",
                    return_value={"fixtureOnly": True}))
                stack.enter_context(patch.object(entry.core, "owned_snapshot", side_effect=targeted_snapshot))
                stack.enter_context(patch.object(entry.core, "query", side_effect=global_query))
                stack.enter_context(patch.object(entry, "group_exists", return_value=False))
                stack.enter_context(patch.object(entry.time, "sleep", return_value=None))
                stack.enter_context(patch.object(subprocess, "Popen",
                    side_effect=AssertionError("Real process creation is forbidden in this fixture")))
                stack.enter_context(patch.object(os, "killpg",
                    side_effect=AssertionError("Process signaling is forbidden in this fixture")))
                with contextlib.redirect_stdout(io.StringIO()):
                    code = entry.close()
            result = json.loads((root / "INDEPENDENT-RETURN.json").read_text())
            self.assertEqual(result["signals"], [])
            self.assertFalse(result["nativeActions"])
            OBSERVED.append({
                "test": self.id().split(".")[-1], "exitCode": code,
                "physicalReturn": result["physicalReturn"],
                "globalCensusCalls": len(observed_commands),
                "error": result.get("error"),
                "fixtureOnly": True, "noNativeOrRealProcesses": True,
            })
            return code, result

    @staticmethod
    def orphan(command=None):
        return ("54949 1 54949 470336 Mon Dec 14 22:18:30 2026 "
                + (command or "/Xcode/Toolchains/usr/bin/swift-frontend -frontend -c "
                   "<ROOT>/source/Modules/PinkhaAnyHost/Owner.swift") + "\n")

    def assert_rejected(self, result):
        code, receipt = result
        self.assertEqual(code, 1)
        self.assertFalse(receipt["physicalReturn"])
        self.assertIsNone(receipt["ownedFutureRAMBytes"])
        self.assertIsNone(receipt["ownedFutureNewBytes"])

    def test_unseen_orphan_with_new_process_group_prevents_return(self):
        self.assert_rejected(self.close_fixture([self.orphan(), self.orphan()]))

    def test_orphan_first_visible_in_second_observation_prevents_return(self):
        self.assert_rejected(self.close_fixture(["", self.orphan()]))

    def test_global_census_timeout_is_unknown_and_prevents_return(self):
        self.assert_rejected(self.close_fixture([
            subprocess.TimeoutExpired(["/bin/ps"], timeout=10),
        ]))

    def test_failed_global_census_prevents_return(self):
        self.assert_rejected(self.close_fixture([
            subprocess.CalledProcessError(1, ["/bin/ps"], stderr="fixture census failure"),
        ]))

    def test_empty_namespace_returns_resources(self):
        code, receipt = self.close_fixture(["", ""])
        self.assertEqual(code, 0)
        self.assertTrue(receipt["physicalReturn"])
        self.assertEqual(receipt["ownedFutureRAMBytes"], 0)
        self.assertEqual(receipt["ownedFutureNewBytes"], 0)

    def test_similarly_named_foreign_workspace_does_not_block_return(self):
        foreign = self.orphan("/Xcode/usr/bin/swift-frontend -c <ROOT>-peer/source/Other.swift")
        code, receipt = self.close_fixture([foreign, foreign])
        self.assertEqual(code, 0)
        self.assertTrue(receipt["physicalReturn"])

    def test_non_native_observer_inside_namespace_does_not_block_return(self):
        reader = self.orphan("/usr/bin/python3 <ROOT>/checkout/mac_entry.py close")
        code, receipt = self.close_fixture([reader, reader])
        self.assertEqual(code, 0)
        self.assertTrue(receipt["physicalReturn"])

    def test_previously_known_identity_still_prevents_return(self):
        self.assert_rejected(self.close_fixture(["", ""], known_alive=True))


if __name__ == "__main__":
    suite = unittest.defaultTestLoader.loadTestsFromTestCase(CloseNamespaceTests)
    result = unittest.TextTestRunner(verbosity=2).run(suite)
    report = {
        "kind": "ISOLATED_CONTROLLER_UNIT_TEST_ONLY_NOT_NATIVE_EVIDENCE",
        "controller": str(Path(entry.__file__).resolve()),
        "controllerSHA256": hashlib.sha256(Path(entry.__file__).read_bytes()).hexdigest(),
        "fixtureSHA256": hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
        "testsRun": result.testsRun, "failures": len(result.failures),
        "errors": len(result.errors), "observations": OBSERVED,
    }
    print(json.dumps(report, ensure_ascii=False, indent=2))
    sys.exit(0 if result.wasSuccessful() else 1)
