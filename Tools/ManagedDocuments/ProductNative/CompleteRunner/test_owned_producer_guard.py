#!/usr/bin/env python3
"""Synthetic controller DATA only: no real PID, signal, producer or Apple authority."""
from pathlib import Path
from types import SimpleNamespace
from unittest import mock
import datetime
import signal
import subprocess
import tempfile
import time
import unittest
import owned_producer_guard as guard


class GuardLogicTests(unittest.TestCase):
    def fixture(self):
        started = datetime.datetime.now(datetime.timezone.utc)
        stamp = time.strftime("%a %b %d %H:%M:%S %Y", time.localtime(started.timestamp()))
        child = SimpleNamespace(pid=71001, returncode=None, poll=lambda: None)
        def row(pid, parent, group):
            return {"pid": pid, "ppid": parent, "pgid": group, "uid": 501,
                    "start": stamp, "state": "S", "basename": "synthetic-test-data"}
        with mock.patch.object(guard.os, "getpgid", return_value=child.pid):
            tracker = guard.OwnedBuildProcesses(child, started.isoformat())
        return tracker, row

    def test_retains_observed_nested_session_after_parent_exit(self):
        tracker, row = self.fixture()
        first = {71001: row(71001, 1, 71001), 71002: row(71002, 71001, 71002),
                 71999: row(71999, 1, 71999)}
        later = {71002: row(71002, 1, 71002), 71999: row(71999, 1, 71999)}
        with mock.patch.object(guard, "process_snapshot", side_effect=[first, later]):
            tracker.observe()
            _, live = tracker.observe()
        self.assertEqual([x["pid"] for x in live], [71002])
        self.assertEqual(set(tracker.known), {71001, 71002})
        self.assertEqual(tracker.origins[71002]["proof"], "observed-parent-chain")
        self.assertNotIn(71999, tracker.known)

    def test_refuses_reused_leader_identity_before_signal(self):
        tracker, row = self.fixture()
        original = {71001: row(71001, 1, 71001)}
        changed_start = time.strftime("%a %b %d %H:%M:%S %Y", time.localtime(time.time() + 2))
        changed = {71001: {**row(71001, 1, 71001), "start": changed_start}}
        with mock.patch.object(guard, "process_snapshot", side_effect=[original, changed]), \
             mock.patch.object(guard.os, "killpg") as kill:
            tracker.observe()
            with self.assertRaisesRegex(RuntimeError, "identity-changed"):
                tracker.signal_live(signal.SIGTERM, "TERM")
            kill.assert_not_called()

    def test_detached_pid_reuse_does_not_receive_signal(self):
        tracker, row = self.fixture()
        original = {71001: row(71001, 1, 71001), 71002: row(71002, 71001, 71002)}
        later = {71002: row(71002, 1, 71002)}
        reused_start = time.strftime("%a %b %d %H:%M:%S %Y", time.localtime(time.time() + 2))
        reused = {71002: {**row(71002, 1, 71002), "start": reused_start}}
        with mock.patch.object(guard, "process_snapshot", side_effect=[original, later, reused]), \
             mock.patch.object(guard.os, "kill") as kill, mock.patch.object(guard.os, "killpg") as groups:
            tracker.observe()
            tracker.signal_live(signal.SIGTERM, "TERM")
            kill.assert_not_called()
            groups.assert_not_called()

    def test_full_new_path_charge_dedup_and_measurement_failure(self):
        roots = [Path("/owned/root"), Path("/owned/root/source"), Path("/owned/input"),
                 Path("/owned/output"), Path("/owned/cache")]
        reservation = {"deadlineUTC": (datetime.datetime.now(datetime.timezone.utc) + datetime.timedelta(hours=1)).isoformat(),
            "incrementalDiskBytes": 5 << 30, "systemMarginBytes": 10 << 30,
            "remainingPeerGrowthBytes": 4 << 30}
        budget = guard.OwnedDiskBudget(reservation, roots[3], roots, [roots[0], roots[2], roots[3]])
        output = "100\t/owned/root\n5\t/owned/input\n2\t/owned/output\n300\t/owned/cache\n"
        with mock.patch.object(Path, "resolve", lambda p: p), \
             mock.patch.object(Path, "is_dir", return_value=True), \
             mock.patch.object(Path, "stat", return_value=SimpleNamespace(st_uid=501)), \
             mock.patch.object(guard.subprocess, "check_output", side_effect=[
                 output, subprocess.TimeoutExpired("synthetic-du", 12)]), \
             mock.patch.object(guard.shutil, "disk_usage", return_value=SimpleNamespace(free=20 << 30)):
            first = budget.observe("synthetic-first")
            failed = budget.observe("synthetic-measurement-failure")
        self.assertEqual(first["ownedGrowthBytes"], 107 * 1024)
        self.assertNotIn("/owned/root/source", first["allocatedBytesByPath"])
        self.assertEqual(first["baselineAllocatedBytesByPath"]["/owned/cache"], 300 * 1024)
        self.assertEqual(failed["state"], "MEASUREMENT_UNAVAILABLE")
        self.assertEqual(failed["measurementError"]["type"], "TimeoutExpired")

    def test_repeated_cancellation_joins_drain_and_preserves_postflight_error(self):
        handlers = {}
        stop = {"signal": None}
        calls = []
        class Child:
            pid = 71001
            returncode = None
            def poll(self):
                handlers[signal.SIGTERM](signal.SIGTERM, None)
                return self.returncode
        child = Child()
        class Tracker:
            pgid = child.pid
            known = {}
            origins = {}
            observations = []
            actions = []
            def __init__(self, *args):
                pass
            def observe(self):
                return {}, []
            def drain(self):
                calls.append("drain-entered")
                handlers[signal.SIGALRM](signal.SIGALRM, None)
                child.returncode = -signal.SIGTERM
                calls.append("drain-completed")
                return {"ownedGroupAndObservedDescendantsGone": True, "remaining": [], "actions": []}
        valid = {"ownedDiskBudget": {"state": "WITHIN_ADMITTED_BOUNDS"},
                 "memory": {"exit": 0}, "swap": {"exit": 0},
                 "ownedRSSBytes": 0, "maximumOwnedRSSBytes": 4 << 30}
        def register(sig, handler):
            previous = handlers.get(sig, signal.SIG_DFL)
            handlers[sig] = handler
            return previous
        with tempfile.TemporaryDirectory() as d, \
             mock.patch.object(guard.signal, "signal", side_effect=register), \
             mock.patch.object(guard.signal, "alarm") as alarm, \
             mock.patch.object(guard, "resources", side_effect=[
                 valid, RuntimeError("synthetic-postflight-measurement")]), \
             mock.patch.object(guard, "OwnedBuildProcesses", Tracker), \
             mock.patch.object(guard.subprocess, "Popen", return_value=child):
            result = {}
            process, returned, _ = guard.wait_owned_producer(
                ["synthetic-no-command"], Path(d), {}, Path(d) / "log",
                result, SimpleNamespace(deadline=time.time() + 300), 60, 4 << 30,
                lambda: None, lambda value: None, stop=stop)
        self.assertEqual(calls, ["drain-entered", "drain-completed"])
        self.assertIs(returned, stop)
        self.assertEqual(stop["signal"], signal.SIGTERM)
        self.assertTrue(process["drain"]["ownedGroupAndObservedDescendantsGone"])
        self.assertEqual([e["stage"] for e in process["errors"]], ["owned-producer", "post-drain-observation"])
        alarm.assert_called_once_with(0)


if __name__ == "__main__":
    unittest.main()
