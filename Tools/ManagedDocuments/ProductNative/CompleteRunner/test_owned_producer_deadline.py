#!/usr/bin/env python3
"""Changed-risk synthetic DATA; all processes, signals and OS probes are mocked."""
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


class Clock:
    def __init__(self, now=100.0):
        self.now = now

    def monotonic(self):
        return self.now

    def sleep(self, seconds):
        self.now += seconds


class DeadlineGuardTests(unittest.TestCase):
    def tracker_fixture(self, clock, deadline, descendants=0, parent_reaped=False):
        started = datetime.datetime.now(datetime.timezone.utc)
        stamp = time.strftime("%a %b %d %H:%M:%S %Y", time.localtime(started.timestamp()))
        child = SimpleNamespace(pid=81001, returncode=0 if parent_reaped else None)
        child.poll = lambda: child.returncode
        def row(pid, parent, group):
            return {"pid": pid, "ppid": parent, "pgid": group, "uid": 501,
                    "start": stamp, "state": "S", "basename": "synthetic-test-data"}
        rows = {81001: row(81001, 1, 81001)}
        rows.update({81002 + i: row(81002 + i, 81001, 81002 + i) for i in range(descendants)})
        with mock.patch.object(guard.os, "getpgid", return_value=81001), \
             mock.patch.object(guard.time, "monotonic", clock.monotonic):
            tracker = guard.OwnedBuildProcesses(child, started.isoformat(), deadline)
        with mock.patch.object(guard, "process_snapshot", return_value=rows), \
             mock.patch.object(guard.time, "monotonic", clock.monotonic):
            tracker.observe()
        return tracker, rows

    @staticmethod
    def ps_text(rows):
        return "\n".join(f"{r['pid']} {r['ppid']} {r['pgid']} {r['uid']} {r['start']} {r['state']} {r['basename']}"
                         for r in rows.values()) + "\n"

    def test_many_detached_snapshots_share_one_absolute_drain_budget(self):
        clock = Clock()
        tracker, rows = self.tracker_fixture(clock, 103.0, descendants=200, parent_reaped=True)
        rows.pop(81001)
        for row in rows.values():
            row["ppid"] = 1
        calls = []
        def ps(argv, **kwargs):
            timeout = kwargs["timeout"]
            calls.append((clock.now, timeout))
            if timeout < 1.25:
                clock.now += timeout
                raise subprocess.TimeoutExpired("synthetic-ps", timeout)
            clock.now += 1.25
            return SimpleNamespace(returncode=0, stdout=self.ps_text(rows))
        with mock.patch.object(guard.time, "monotonic", clock.monotonic), \
             mock.patch.object(guard.time, "sleep", clock.sleep), \
             mock.patch.object(guard.subprocess, "run", side_effect=ps), \
             mock.patch.object(guard.os, "kill") as kill, \
             mock.patch.object(guard.os, "killpg") as killpg:
            result = tracker.drain()
        self.assertEqual(calls, [(100.0, 3.0), (101.25, 1.75), (102.5, 0.5)])
        self.assertEqual(clock.now, 103.0)
        self.assertFalse(result["ownedGroupAndObservedDescendantsGone"])
        self.assertTrue(result["remainingIdentityUnresolved"])
        self.assertTrue(result["deadlineExpired"])
        self.assertFalse(result["resourceHandbackEligible"])
        self.assertEqual(len(result["known"]), 201)
        self.assertTrue(result["observations"])
        self.assertEqual(result["errors"][0]["type"], "TimeoutExpired")
        kill.assert_not_called()
        killpg.assert_not_called()

    def test_term_and_kill_passes_cannot_extend_the_thirty_second_window(self):
        clock = Clock()
        tracker, rows = self.tracker_fixture(clock, 200.0)
        signals = []
        def ps(argv, **kwargs):
            self.assertGreater(kwargs["timeout"], 0)
            return SimpleNamespace(returncode=0, stdout=self.ps_text(rows))
        with mock.patch.object(guard.time, "monotonic", clock.monotonic), \
             mock.patch.object(guard.time, "sleep", clock.sleep), \
             mock.patch.object(guard.subprocess, "run", side_effect=ps), \
             mock.patch.object(guard.os, "killpg", side_effect=lambda pid, sig: signals.append((clock.now, pid, sig))), \
             mock.patch.object(guard.os, "kill") as kill:
            result = tracker.drain()
        self.assertLessEqual(clock.now, 130.0)
        self.assertEqual([x[2] for x in signals], [signal.SIGTERM, signal.SIGKILL])
        self.assertTrue(all(x[0] < 130.0 for x in signals))
        self.assertFalse(result["ownedGroupAndObservedDescendantsGone"])
        self.assertTrue(result["remainingIdentityUnresolved"])
        self.assertFalse(result["resourceHandbackEligible"])
        self.assertEqual(result["absoluteDeadlineMonotonic"], 130.0)
        kill.assert_not_called()

    def test_expired_du_prevents_all_later_post_drain_subprocesses(self):
        clock = Clock(200.0)
        tracker, _ = self.tracker_fixture(clock, 203.0)
        reservation = {"deadlineUTC": (datetime.datetime.now(datetime.timezone.utc) + datetime.timedelta(hours=1)).isoformat(),
                       "incrementalDiskBytes": 5 << 30, "systemMarginBytes": 10 << 30,
                       "remainingPeerGrowthBytes": 4 << 30}
        budget = guard.OwnedDiskBudget(reservation, Path("/owned/output"),
                    [Path("/owned/output")], [Path("/owned/output")], absolute_deadline=203.0)
        def du(argv, **kwargs):
            self.assertEqual(kwargs["timeout"], 3.0)
            clock.now += kwargs["timeout"]
            raise subprocess.TimeoutExpired("synthetic-du", kwargs["timeout"])
        with mock.patch.object(guard.time, "monotonic", clock.monotonic), \
             mock.patch.object(Path, "resolve", lambda p: p), \
             mock.patch.object(Path, "is_dir", return_value=True), \
             mock.patch.object(Path, "stat", return_value=SimpleNamespace(st_uid=501)), \
             mock.patch.object(guard.subprocess, "check_output", side_effect=du), \
             mock.patch.object(guard.subprocess, "run") as later:
            result = guard.resources(budget, tracker, "synthetic-post-drain", 4 << 30, 203.0)
        later.assert_not_called()
        self.assertEqual(clock.now, 203.0)
        self.assertEqual(result["ownedDiskBudget"]["state"], "MEASUREMENT_UNAVAILABLE")
        self.assertEqual(result["ownedDiskBudget"]["measurementError"]["type"], "TimeoutExpired")
        self.assertEqual(result["memory"]["error"], "OwnedDeadlineExpired")
        self.assertFalse(result["observationComplete"])
        self.assertTrue(result["deadlineExpired"])
        with self.assertRaisesRegex(RuntimeError, "resource-observation-incomplete"):
            guard.require_resources(result)

    def test_verifier_roles_share_deadline_and_never_count_as_producer(self):
        clock = Clock()
        deadlines = []
        class Tracker:
            known = {}
            origins = {}
            observations = []
            actions = []
            def __init__(self, child, started, deadline):
                self.pgid = child.pid
                deadlines.append(deadline)
            def observe(self, deadline=None):
                return {}, []
            def drain(self):
                return {"ownedGroupAndObservedDescendantsGone": True, "remaining": [], "actions": []}
        valid = {"ownedDiskBudget": {"state": "WITHIN_ADMITTED_BOUNDS"},
                 "memory": {"exit": 0}, "swap": {"exit": 0},
                 "ownedRSSBytes": 0, "maximumOwnedRSSBytes": 4 << 30,
                 "observationComplete": True, "deadlineExpired": False}
        children = [SimpleNamespace(pid=82001 + i, returncode=0, poll=lambda: 0) for i in range(3)]
        result = {"producerInvocations": 0, "verificationInvocations": 0, "ownedDrainKnown": True}
        with tempfile.TemporaryDirectory() as d, \
             mock.patch.object(guard.time, "monotonic", clock.monotonic), \
             mock.patch.object(guard.signal, "signal", return_value=signal.SIG_DFL), \
             mock.patch.object(guard, "resources", return_value=valid), \
             mock.patch.object(guard, "OwnedBuildProcesses", Tracker), \
             mock.patch.object(guard.subprocess, "Popen", side_effect=children) as popen:
            processes = []
            for role in ("before-source", "producer", "postflight"):
                process, _, _ = guard.wait_owned_producer(
                    ["synthetic-no-command", role], Path(d), {}, Path(d) / (role + ".log"),
                    result, SimpleNamespace(deadline=time.time() + 400), 60, 4 << 30,
                    lambda: None, lambda value: None, role=role, absolute_deadline=500.0,
                    work_reserve_seconds=45 if role == "postflight" else 125)
                processes.append(process)
            clock.now = 470.0
            refused, _, _ = guard.wait_owned_producer(
                ["synthetic-no-command", "late"], Path(d), {}, Path(d) / "late.log",
                result, SimpleNamespace(deadline=time.time() + 400), 60, 4 << 30,
                lambda: None, lambda value: None, role="postflight", absolute_deadline=500.0,
                work_reserve_seconds=45)
        self.assertEqual(popen.call_count, 3)
        self.assertEqual(deadlines, [485.0, 485.0, 485.0])
        self.assertEqual(result["producerInvocations"], 1)
        self.assertEqual(result["verificationInvocations"], 2)
        self.assertEqual(result["producerPID"], 82002)
        self.assertTrue(all(x["absoluteDeadlineMonotonic"] == 500.0 for x in processes))
        self.assertIsNone(refused["pid"])
        self.assertIn("deadline-exhausted-before-producer", refused["errors"][0]["message"])
        self.assertFalse(refused["resourceHandbackEligible"])


if __name__ == "__main__":
    unittest.main()
