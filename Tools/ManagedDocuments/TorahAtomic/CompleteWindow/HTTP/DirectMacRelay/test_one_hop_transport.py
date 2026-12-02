#!/usr/bin/env python3
"""Five new-route DATA/mocks only. Never import a controller/donor or start a child."""
import argparse
import ast
from datetime import datetime, timezone
import hashlib
import io
import json
from pathlib import Path
import re
import threading
import types
import unittest

NAMES = (
    "test_one_forward_uses_same_port_and_closed_strict_alias",
    "test_listener_requires_exact_pid_uid_start_and_loopback",
    "test_private_copy_preserves_binary_and_refuses_short_or_overflow",
    "test_cleanup_joins_runtime_before_short_children_and_forward",
    "test_expiry_retains_unresolved_ownership_without_budget_reset",
)


class Clock:
    def __init__(self):
        self.now = 0.0
    def monotonic(self):
        return self.now
    def sleep(self, amount):
        self.now += max(0, amount)


def definitions(path, clock):
    raw = path.read_bytes()
    tree = ast.parse(raw, filename=str(path))
    names = {"Refused", "require", "sha", "copy_pin", "forward_argv", "alias_metadata",
             "listener_rows", "require_owned_listener", "Window", "Pipe", "Relay"}
    constants = {"MAX_BODY", "MAX_META", "OWNER_DRAIN", "TRANSPORT_TAIL", "RECEIPT_TAIL", "SSH_OPTIONS"}
    nodes = []
    for node in tree.body:
        if isinstance(node, (ast.FunctionDef, ast.ClassDef)) and node.name in names:
            nodes.append(node)
        elif isinstance(node, ast.Assign) and any(isinstance(t, ast.Name) and t.id in constants
                                                 for t in node.targets):
            nodes.append(node)
    require_names = {n.name for n in nodes if isinstance(n, (ast.FunctionDef, ast.ClassDef))}
    assert require_names == names
    namespace = {"datetime": datetime, "hashlib": hashlib, "json": json, "re": re,
                 "threading": threading,
                 "time": types.SimpleNamespace(monotonic=clock.monotonic, sleep=clock.sleep,
                                                time=lambda: 1_800_000_000.0)}
    # Only these explicitly selected new definitions, with synthetic boundaries.
    # No imports/main/Popen/guard loader or frozen verifier is evaluated.
    exec(compile(ast.Module(body=nodes, type_ignores=[]), str(path), "exec"), namespace)
    return namespace, raw


class TransportTests(unittest.TestCase):
    source = None

    def setUp(self):
        self.clock = Clock()
        self.d, _ = definitions(self.source, self.clock)
        wall = 1_800_000_000.0
        utc = datetime.fromtimestamp(wall + 360, timezone.utc).isoformat()
        self.window = self.d["Window"](utc, utc, clock=self.clock.monotonic, wall=lambda: wall)

    def test_one_forward_uses_same_port_and_closed_strict_alias(self):
        argv = self.d["forward_argv"]("/usr/bin/ssh", 45678)
        self.assertEqual([a for a in argv if a.startswith("-L")], ["-L127.0.0.1:45678:127.0.0.1:45678"])
        self.assertFalse(any(a.startswith("-R") for a in argv))
        self.assertEqual(argv[-1], "development-server")
        self.assertIn("-oStrictHostKeyChecking=yes", argv)
        self.assertIn("-oExitOnForwardFailure=yes", argv)
        for bad in (0, 1024, 65536, True, "45678"):
            with self.assertRaises(self.d["Refused"]):
                self.d["forward_argv"]("/usr/bin/ssh", bad)
        expected = {"hostname": "100.90.102.126", "user": "d_povarsky", "port": "22",
                    "hostkeyalias": "100.90.102.126", "stricthostkeychecking": "true",
                    "batchmode": "yes", "controlmaster": "false", "controlpersist": "no"}
        body = "".join(k + " " + v + "\n" for k, v in expected.items()).encode()
        self.assertTrue(self.d["alias_metadata"](body, expected)["strictHostKeys"])
        for extra in (b"proxycommand unsafe\n", b"localforward 1234\n", b"user other\n"):
            with self.assertRaises(self.d["Refused"]):
                self.d["alias_metadata"](body + extra, expected)
        self.window.admit_runtime(180)
        self.clock.now = 6
        with self.assertRaises(self.d["Refused"]):
            self.window.admit_runtime(180)  # 354 < 180 + 125 + 50.

    def test_listener_requires_exact_pid_uid_start_and_loopback(self):
        raw = b"p12345\ncssh\nu501\nn127.0.0.1:45678\n"
        rows = self.d["listener_rows"](raw, 0)
        identity = (12345, 501, "synthetic-start-A")
        self.d["require_owned_listener"](rows, 45678, 12345, identity, identity)
        for changed in (
            [dict(rows[0], pid=54321)], [dict(rows[0], uid=0)],
            [dict(rows[0], address="*:45678")], [dict(rows[0], command="sshd")],
            rows + rows,
        ):
            with self.assertRaises(self.d["Refused"]):
                self.d["require_owned_listener"](changed, 45678, 12345, identity, identity)
        with self.assertRaises(self.d["Refused"]):
            self.d["require_owned_listener"](rows, 45678, 12345, identity,
                                              (12345, 501, "synthetic-reused-PID"))
        self.assertEqual(self.d["listener_rows"](b"", 1), [])
        with self.assertRaises(self.d["Refused"]):
            self.d["listener_rows"](raw, 1)

    def test_private_copy_preserves_binary_and_refuses_short_or_overflow(self):
        raw = b"\x00\xff\n\rDATA-only-no-handshake\x00" * 17
        pin = {"bytes": len(raw), "sha256": hashlib.sha256(raw).hexdigest()}
        self.assertIs(self.d["copy_pin"](raw, pin), raw)
        for damaged in (raw[:-1], raw + b"x", bytes([raw[0] ^ 1]) + raw[1:]):
            with self.assertRaises(self.d["Refused"]):
                self.d["copy_pin"](damaged, pin)
        pipe = self.d["Pipe"](io.BytesIO(raw), len(raw))
        pipe.finish(self.window)
        self.assertEqual(bytes(pipe.data), raw)
        self.assertEqual(pipe.digest.hexdigest(), pin["sha256"])
        overflow = self.d["Pipe"](io.BytesIO(raw), len(raw) - 1)
        with self.assertRaises(self.d["Refused"]):
            overflow.finish(self.window)

    def fake_relay(self, unresolved=False):
        events = []
        window = self.window
        class Child:
            def __init__(self, label):
                self.label, self.recorded, self.drain_result = label, False, None
                self.lease_closed, self.observed = False, 0
                self.tracker = types.SimpleNamespace(observe=self.observe)
            def observe(self, deadline):
                self.observed += 1
                events.append((self.label, "observe", deadline))
                if window.clock() >= deadline:
                    raise RuntimeError("mock-deadline")
            def close_lease(self):
                self.lease_closed = True
                events.append((self.label, "lease-closed"))
            def alive(self):
                return not self.recorded and (unresolved or self.label != "runtime" or self.observed < 2)
            def finish(self, deadline, expect_success=False, check_cancel=False):
                events.append((self.label, "finished"))
                self.recorded = True
                self.drain_result = {"resourceHandbackEligible": True}
                return b""
            def stop(self):
                events.append((self.label, "stop", window.end))
                self.recorded = True
                self.drain_result = {"resourceHandbackEligible": not unresolved,
                                     "remainingIdentityUnresolved": unresolved}
        relay = self.d["Relay"]({}, None, window)
        relay.runtime, relay.forward = Child("runtime"), Child("forward")
        short = Child("short")
        relay.children = [relay.forward, short, relay.runtime]
        def listeners(port, reserve):
            window.remaining(reserve)
            events.append(("listener", "absent", port))
            return []
        relay.listeners = listeners
        return relay, events

    def test_cleanup_joins_runtime_before_short_children_and_forward(self):
        relay, events = self.fake_relay()
        original_end = self.window.end
        self.assertEqual(relay.stop_all(45678), [])
        labels = [(e[0], e[1]) for e in events]
        self.assertLess(labels.index(("runtime", "lease-closed")), labels.index(("runtime", "finished")))
        self.assertLess(labels.index(("runtime", "finished")), labels.index(("short", "stop")))
        self.assertLess(labels.index(("short", "stop")), labels.index(("forward", "stop")))
        self.assertEqual(labels[-1], ("listener", "absent"))
        self.assertEqual(self.window.end, original_end)

    def test_expiry_retains_unresolved_ownership_without_budget_reset(self):
        relay, events = self.fake_relay(unresolved=True)
        self.clock.now = self.window.end
        original_end = self.window.end
        errors = relay.stop_all(45678)
        self.assertIn("owned-transport-drain-unconfirmed", errors)
        self.assertIn("original-runtime-process-custody-unconfirmed", errors)
        self.assertIn("post-drain-listener-absence-unconfirmed", errors)
        self.assertTrue(all(c.drain_result["remainingIdentityUnresolved"] for c in relay.children))
        self.assertEqual(self.window.end, original_end)
        self.assertFalse(any(e[:2] == ("listener", "absent") for e in events))
        self.assertFalse(any("signal" in str(e) for e in events))


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--source", type=Path, required=True)
    p.add_argument("--output", type=Path, required=True)
    args = p.parse_args()
    assert not args.output.exists()
    before = args.source.read_bytes()
    TransportTests.source = args.source
    suite = unittest.TestSuite(TransportTests(n) for n in NAMES)
    log = io.StringIO()
    actual = unittest.TextTestRunner(stream=log, verbosity=2).run(suite)
    assert args.source.read_bytes() == before
    result = {"contract": "pinkha-direct-mac-relay-new-risk-mocks-v1",
              "state": "PASS_PURE_DATA_AND_MOCKS_ONLY" if actual.wasSuccessful() else "FAIL_RETAINED",
              "sourceSHA256": hashlib.sha256(before).hexdigest(), "selectors": list(NAMES),
              "methodCount": actual.testsRun, "failureCount": len(actual.failures),
              "errorCount": len(actual.errors), "skipCount": len(actual.skipped),
              "controllerModuleImports": 0, "frozenDonorImports": 0,
              "subprocesses": 0, "sshInvocations": 0, "macActions": 0,
              "actualRuntimeQualified": False, "log": log.getvalue(),
              "scope": "Only selected new-route definitions with synthetic DATA/mocks; no private authority."}
    with args.output.open("x") as stream:
        json.dump(result, stream, indent=2, sort_keys=True)
        stream.write("\n")
    print(json.dumps(result, sort_keys=True))
    return 0 if actual.wasSuccessful() and actual.testsRun == 5 and not actual.skipped else 1


if __name__ == "__main__":
    raise SystemExit(main())
