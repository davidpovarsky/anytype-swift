#!/usr/bin/env python3
"""Source-only one-hop transport; original R7 Darwin consumer owns the test.

Private protocol, private I/O, artifact verifier and native owner are external,
immutable inputs. This file never starts a native service or a compiler.
"""
import argparse
from datetime import datetime, timedelta, timezone
import hashlib
import json
import os
from pathlib import Path
import re
import shlex
import signal
import stat
import subprocess
import sys
import threading
import time
from urllib.parse import urlsplit

CONTRACT = "pinkha-complete-direct-mac-relay-v1"
ADMISSION = "pinkha-complete-direct-mac-relay-admission-v1"
SWIFT = "6843cf2a012940d9048c97e52dbc99b5640eb812"
NATIVE = "884f17a5450f3d2a384a9572fafb6a0f2a36ad61"
PROTOCOL = "pinkha-native-complete-status-drain-http-v1"
DARWIN_PIN = (42333, "6d86c308fb0791162622afe08d9386c4c42a9bbc29e9d58e451b84fa07d21136")
PRIVATE_PIN = (15715, "9ff044fc5f47817e396271961042c89f8328c472f04b7aea39a62685657a5cf1")
GUARD_PIN = (25482, "a82b4be9d0a9f7d696f39d5ec93bcd6e84bff644b81bb64dbad073b83f38198f")
MAX_BODY = 1 << 20
MAX_META = 128 << 10
MAX_RECEIPT = 8 << 20
OWNER_DRAIN = 125
TRANSPORT_TAIL = 50
RECEIPT_TAIL = 5
SSH_OPTIONS = ("-T", "-oBatchMode=yes", "-oStrictHostKeyChecking=yes",
               "-oUpdateHostKeys=no", "-oExitOnForwardFailure=yes",
               "-oConnectTimeout=10", "-oConnectionAttempts=1",
               "-oServerAliveInterval=5", "-oServerAliveCountMax=2",
               "-oControlMaster=no", "-oControlPersist=no", "-oForkAfterAuthentication=no",
               "-oStdinNull=no", "-S", "none", "-oForwardAgent=no", "-oForwardX11=no",
               "-oPermitLocalCommand=no")
HELPER_LOADER = ("import hashlib,os,stat,sys;"
                 "p=sys.argv[1];s=os.lstat(p);assert s.st_size==int(sys.argv[2]);b=open(p,'rb').read();"
                 "assert stat.S_ISREG(s.st_mode) and not stat.S_ISLNK(s.st_mode);"
                 "assert s.st_uid==os.geteuid() and s.st_mode&18==0;"
                 "assert len(b)==int(sys.argv[2]) and hashlib.sha256(b).hexdigest()==sys.argv[3];"
                 "sys.argv=[p]+sys.argv[4:];exec(compile(b,p,'exec'),{'__name__':'__main__','__file__':p})")

# Exact required fields from the R2 path-only child of the immutable 6a18 native writer; no native input is invented.
NATIVE_LAUNCH_EXPECTED = {'contract': 'pro02-original-complete-paired-native-runtime-input-v1',
 'sourceCommit': '884f17a5450f3d2a384a9572fafb6a0f2a36ad61',
 'sourceTree': 'cb655344b0a203014767439f1902adb6562920cf',
 'runnerSHA256': '6578f6fd9d24fe7cc91fe4475d66530b476c6fb26b508d22f036d4ad7abb2b21',
 'nativeSelector': 'TestStructuralCompleteStatusRealSwiftHTTPBridge',
 'compiledPins': {'binary': '3b2e2f70dff36260144715c64d50dab1bdfd4f16df105a7a821d87903e2acddc',
                  'binaryBytes': 104662032,
                  'compileInput': 'cbb676f0dc339305c2ddd946718cb0b16f128e923c550ba88b4eac282ea91db0',
                  'compileResult': 'd7d967bd33d28bfe7631a850005d30e420e4b7bb0b53b89fbac7903054016c41',
                  'rootCompileReview': '6d607ff506e220e254514b39c1cf13ac54cfb8339bdad3be8eeda8823256df12',
                  'sourceAfterCompile': '2c718a2273e75f552da91e0126785bfce9fe6c8643153085e75afa0b75f1dae4'},
 'command': ['/mnt/development/projects/evidence/pro02-structural-complete-status-drain-http-20261202/compile-r2/server-complete-status-drain.test',
             '-test.v',
             '-test.run=^TestStructuralCompleteStatusRealSwiftHTTPBridge$',
             '-test.count=1',
             '-test.timeout=15m'],
 'cwd': '/mnt/development/projects/pro02-complete-http-prefix-native-20261202/any',
 'privateRoles': {'evidenceRoot': '/mnt/development/projects/evidence/pro02-structural-complete-status-drain-http-20261202/native-runtime-r2-private/native',
                  'handshake': '/mnt/development/projects/evidence/pro02-structural-complete-status-drain-http-20261202/native-runtime-r2-private/bridge/native-handshake.json',
                  'swiftResult': '/mnt/development/projects/evidence/pro02-structural-complete-status-drain-http-20261202/native-runtime-r2-private/bridge/swift-result.json'},
 'deadlineLimits': {'absoluteMaximumSeconds': 1200,
                    'finalReserveSeconds': 125,
                    'goTestTimeoutSeconds': 900,
                    'nativeContextSeconds': 360,
                    'ownedKillDrainSeconds': 10,
                    'ownedTermDrainSeconds': 20,
                    'responseHoldSeconds': 45,
                    'wrapperWaitSeconds': 940},
 'runtimeDispatchAuthorized': True,
 'testInvocationsAuthorized': 1,
 'recompileAuthorized': False,
 'serviceMutationAuthorized': False,
 'realUserData': False,
 'automaticRetry': False}
NATIVE_INPUT_PATH = '/mnt/development/projects/evidence/pro02-structural-complete-status-drain-http-20261202/native-runtime-r2/input.json'
NATIVE_GATE_PATH = '/mnt/development/projects/evidence/pro02-structural-complete-status-drain-http-20261202/native-runtime-r2-input/shared-gate-input.json'


class Refused(Exception):
    pass


def require(ok, code):
    if not ok:
        raise Refused(code)


def sha(raw):
    return hashlib.sha256(raw).hexdigest()


def json_value(raw):
    def pairs(items):
        result = {}
        for key, value in items:
            require(key not in result, "duplicate-json-key")
            result[key] = value
        return result
    return json.loads(raw, object_pairs_hook=pairs,
                      parse_constant=lambda _: (_ for _ in ()).throw(Refused("nonfinite-json")))


def read_pin(row, maximum=MAX_META, owner=None, private_control=False):
    require(type(row) is dict and set(row) == {"path", "bytes", "sha256"} and
            type(row["bytes"]) is int and 0 < row["bytes"] <= maximum and
            re.fullmatch(r"[0-9a-f]{64}", row["sha256"] or "") is not None, "closed-file-pin")
    path = Path(row["path"])
    require(path.is_absolute() and path.resolve() == path, "canonical-file-pin")
    fd = os.open(path, os.O_RDONLY | os.O_NOFOLLOW | os.O_CLOEXEC)
    try:
        before = os.fstat(fd)
        require(stat.S_ISREG(before.st_mode) and before.st_size == row["bytes"] and
                (owner is None or before.st_uid == owner) and
                (not private_control or before.st_nlink == 1 and before.st_mode & 0o022 == 0),
                "owned-pinned-regular-file")
        with os.fdopen(os.dup(fd), "rb") as stream:
            raw = stream.read(maximum + 1)
        after = os.fstat(fd)
        require((before.st_dev, before.st_ino, before.st_size, before.st_mtime_ns,
                 before.st_ctime_ns, before.st_nlink) ==
                (after.st_dev, after.st_ino, after.st_size, after.st_mtime_ns,
                 after.st_ctime_ns, after.st_nlink) and
                len(raw) == row["bytes"] and sha(raw) == row["sha256"], "pinned-file-changed")
        return raw
    finally:
        os.close(fd)


def load_frozen(row, expected, name):
    raw = read_pin(row, owner=501, private_control=True)
    require((len(raw), sha(raw)) == expected, "frozen-source-pin")
    namespace = {"__name__": name, "__file__": row["path"]}
    # Admitted runtime only. Neither frozen module's main/producer is called.
    exec(compile(raw, row["path"], "exec"), namespace)
    return type("FrozenDefinitions", (), namespace)


def copy_pin(raw, pin):
    require(type(raw) is bytes and 0 < len(raw) <= MAX_BODY and
            len(raw) == pin["bytes"] and sha(raw) == pin["sha256"], "private-binary-copy-integrity")
    return raw


def forward_argv(ssh, port):
    require(type(port) is int and 1024 < port <= 65535, "original-native-port-required")
    return [ssh, *SSH_OPTIONS, "-N", "-n",
            "-L127.0.0.1:%d:127.0.0.1:%d" % (port, port), "development-server"]


def alias_metadata(raw, expected):
    values = {}
    for line in raw.decode("utf-8", "strict").splitlines():
        key, _, value = line.partition(" ")
        values.setdefault(key.lower(), []).append(value.strip())
    for key in ("localforward", "remoteforward", "dynamicforward", "proxycommand",
                "proxyjump", "localcommand", "remotecommand", "setenv"):
        require(all(v in ("", "none") for v in values.get(key, [])),
                "inherited-forward-command-or-environment-refused")
    require(values.get("clearallforwardings", ["no"])[0] in ("no", "false") and
            values.get("sessiontype", ["default"])[0] == "default", "effective-session-policy")
    visible = {}
    for key in ("hostname", "user", "port", "hostkeyalias", "stricthostkeychecking",
                "batchmode", "controlmaster", "controlpersist"):
        rows = values.get(key, ["none"])
        require(len(rows) == 1, "ambiguous-effective-alias")
        visible[key] = rows[0]
    require(visible == expected and visible["hostname"] == "100.90.102.126" and
            visible["user"] == "d_povarsky" and visible["hostkeyalias"] == "100.90.102.126",
            "existing-direct-alias-metadata-changed")
    return {"alias": "development-server", "metadataSHA256": sha(json.dumps(visible, sort_keys=True).encode()),
            "noInheritedForwardsOrCommands": True, "strictHostKeys": True}


def listener_rows(raw, code):
    require(code in (0, 1), "listener-observation-failed")
    result, current = [], None
    for line in raw.decode("utf-8", "strict").splitlines():
        if not line:
            continue
        key, value = line[0], line[1:]
        if key == "p":
            current = {"pid": int(value)}
        elif current is not None and key == "c":
            current["command"] = value
        elif current is not None and key == "u":
            current["uid"] = int(value)
        elif current is not None and key == "n":
            result.append(dict(current, address=value))
    require(len(result) <= 4 and (code != 1 or not result), "listener-output-shape")
    return result


def require_owned_listener(rows, port, pid, identity, current_identity):
    require(len(rows) == 1 and rows[0] == {"pid": pid, "command": "ssh", "uid": 501,
            "address": "127.0.0.1:%d" % port} and identity == current_identity and
            identity[0] == pid and identity[1] == 501, "local-forward-owner-or-loopback-mismatch")


class Window:
    def __init__(self, deadline_utc, native_deadline_utc, clock=time.monotonic, wall=time.time):
        self.clock = clock
        now, wall_now = clock(), wall()
        end = datetime.fromisoformat(deadline_utc).timestamp()
        native = datetime.fromisoformat(native_deadline_utc).timestamp()
        require(wall_now < end <= native <= wall_now + 360, "one-effective-native-window-required")
        self.end = now + end - wall_now

    def remaining(self, reserve=0):
        left = self.end - reserve - self.clock()
        require(left > 0, "effective-native-deadline-exhausted")
        return left

    def until(self, maximum, reserve=0):
        return self.clock() + min(maximum, self.remaining(reserve))

    def admit_runtime(self, duration):
        require(type(duration) is int and 0 < duration <= 180 and
                self.remaining() >= duration + OWNER_DRAIN + TRANSPORT_TAIL,
                "insufficient-native-window-for-runtime-and-drain")


class Pipe:
    def __init__(self, stream, limit):
        self.data, self.total = bytearray(), 0
        self.digest, self.overflow, self.failed = hashlib.sha256(), False, False
        def consume():
            try:
                while True:
                    part = stream.read(65536)
                    if not part:
                        break
                    self.total += len(part)
                    self.digest.update(part)
                    if len(self.data) + len(part) <= limit:
                        self.data.extend(part)
                    else:
                        self.overflow = True
            except BaseException:
                self.failed = True
        self.thread = threading.Thread(target=consume, daemon=True)
        self.thread.start()

    def finish(self, window):
        self.thread.join(min(5, window.remaining(RECEIPT_TAIL)))
        require(not self.thread.is_alive() and not self.failed and not self.overflow,
                "owned-pipe-drain-or-bound")


class OwnedChild:
    """One known new session; identity/drain semantics come from frozen534."""
    def __init__(self, owner, argv, label, body=None, lease=False, maximum=MAX_META,
                 reserve=TRANSPORT_TAIL):
        owner.check_cancelled()
        owner.window.remaining(reserve)
        require(not (body is not None and lease) and (body is None or len(body) <= MAX_BODY),
                "distinct-bounded-binary-or-lease-stdin")
        self.owner, self.label, self.tracker = owner, label, None
        self.recorded, self.timed_out, self.writer_failed = False, False, False
        self.writer, self.out, self.err, self.drain_result = None, None, None, None
        self.argv_sha = sha(json.dumps(argv, separators=(",", ":")).encode())
        self.started = datetime.now(timezone.utc).isoformat()
        self.p = subprocess.Popen(argv, stdin=subprocess.PIPE if lease or body is not None else subprocess.DEVNULL,
                                  stdout=subprocess.PIPE, stderr=subprocess.PIPE,
                                  start_new_session=True, close_fds=True)
        owner.children.append(self)  # Constructor failure remains owned and visible.
        if lease:
            owner.runtime = self
        elif label == "google-local-forward":
            owner.forward = self
        try:
            self.tracker = owner.guard.OwnedBuildProcesses(self.p, self.started,
                                                          deadline=owner.window.end - RECEIPT_TAIL)
            self.out, self.err = Pipe(self.p.stdout, maximum), Pipe(self.p.stderr, 64 << 10)
            self.tracker.observe(deadline=owner.window.until(5, reserve))
            if body is not None:
                def send():
                    try:
                        self.p.stdin.write(body)
                        self.p.stdin.flush()
                    except BaseException:
                        self.writer_failed = True
                    finally:
                        self.p.stdin.close()
                self.writer = threading.Thread(target=send, daemon=True)
                self.writer.start()
        except BaseException:
            if lease:
                owner.drain_runtime()
            else:
                self.stop()
            raise

    def alive(self):
        return self.p.poll() is None

    def close_lease(self):
        if self.writer is None and self.p.stdin is not None and not self.p.stdin.closed:
            self.p.stdin.close()

    def finish(self, deadline, expect_success=True, check_cancel=True):
        while self.alive() and self.owner.window.clock() < deadline:
            if check_cancel:
                self.owner.check_cancelled()
            require(not self.out.overflow and not self.err.overflow, "owned-pipe-bound")
            self.tracker.observe(deadline=deadline)
            time.sleep(min(0.1, max(0, deadline - self.owner.window.clock())))
        if self.alive():
            self.timed_out = True
            self.stop()
        else:
            self.drain_result = self.tracker.drain()
        if self.writer:
            self.writer.join(min(5, self.owner.window.remaining(RECEIPT_TAIL)))
            require(not self.writer.is_alive() and not self.writer_failed, "binary-input-delivery")
        self.out.finish(self.owner.window)
        self.err.finish(self.owner.window)
        self.record()
        require(self.drain_result["resourceHandbackEligible"], "owned-child-drain-unconfirmed")
        if expect_success:
            require(self.p.returncode == 0 and not self.timed_out and not self.drain_result["actions"],
                    "owned-command-failed")
        return bytes(self.out.data)

    def stop(self):
        self.close_lease()
        if self.tracker is not None:
            self.drain_result = self.tracker.drain()
        else:
            self.drain_result = {"resourceHandbackEligible": False,
                                 "remainingIdentityUnresolved": True,
                                 "knownPID": self.p.pid, "reason": "initial-identity-unobserved"}
        self.p.poll()
        for stream in (self.out, self.err):
            if stream is not None:
                try:
                    stream.finish(self.owner.window)
                except BaseException:
                    self.drain_result["resourceHandbackEligible"] = False
        if self.writer:
            try:
                self.writer.join(min(5, self.owner.window.remaining(RECEIPT_TAIL)))
                if self.writer.is_alive():
                    self.drain_result["resourceHandbackEligible"] = False
            except BaseException:
                self.drain_result["resourceHandbackEligible"] = False
        self.record()

    def record(self):
        if self.recorded:
            return
        self.recorded = True
        row = {"label": self.label, "pid": self.p.pid, "argvSHA256": self.argv_sha,
               "exitCode": self.p.returncode, "timedOut": self.timed_out,
               "writerFailed": self.writer_failed, "ownership": self.drain_result}
        for name, pipe in (("stdout", self.out), ("stderr", self.err)):
            if pipe is not None:
                row[name] = {"bytes": pipe.total, "sha256": pipe.digest.hexdigest()}
        self.owner.processes.append(row)


class Relay:
    def __init__(self, admission, guard, window):
        self.a, self.guard, self.window = admission, guard, window
        self.children, self.processes = [], []
        self.forward = self.runtime = None
        self.closing, self.cancelled = False, False
        self.cancel_signal = None
        self.alias = None

    def check_cancelled(self):
        if self.cancelled and not self.closing:
            raise Refused("one-shot-cancellation-marked")

    def finite(self, argv, label, body=None, maximum=MAX_META, timeout=20,
               allowed=(0,), reserve=TRANSPORT_TAIL):
        deadline = self.window.until(timeout, reserve)
        child = OwnedChild(self, argv, label, body=body, maximum=maximum, reserve=reserve)
        try:
            raw = child.finish(deadline, expect_success=False)
            require(child.p.returncode in allowed and not child.timed_out and
                    not child.drain_result["actions"], "owned-short-command-failed")
            return child.p.returncode, raw
        finally:
            if not child.recorded:
                child.stop()

    def effective_alias(self):
        _, raw = self.finite([self.a["mac"]["ssh"]["path"], *SSH_OPTIONS, "-G", "development-server"],
                             "google-effective-config")
        current = alias_metadata(raw, self.a["google"]["aliasMetadata"])
        require(self.alias is None or self.alias == current, "alias-drift-during-attempt")
        self.alias = current
        return current

    def helper(self, host, action, role=None, body=None, pin=None):
        require(host in ("google", "mac") and action in ("metadata", "read", "put"),
                "fixed-original-private-action")
        h = self.a[host]
        helper, admission = h["helper"], h["hostAdmission"]
        python = "/usr/bin/python3" if host == "google" else self.a["mac"]["python"]["path"]
        command = [python, "-I", "-c", HELPER_LOADER, helper["path"], str(helper["bytes"]),
                   helper["sha256"], "--admission", admission["path"],
                   "--admission-sha256", admission["sha256"], action]
        if role is not None:
            require(role in ("handshake", "swiftResult"), "fixed-original-private-role")
            command.extend(["--role", role])
        if pin is not None:
            require(type(pin["bytes"]) is int and 0 < pin["bytes"] <= MAX_BODY and
                    re.fullmatch(r"[0-9a-f]{64}", pin["sha256"]) is not None, "private-role-pin")
            command.extend(["--bytes", str(pin["bytes"]), "--sha256", pin["sha256"]])
        if body is not None:
            copy_pin(body, pin)
        if host == "google":
            command = [self.a["mac"]["ssh"]["path"], *SSH_OPTIONS, "development-server",
                       shlex.join(["sudo", "-n", "-u", "ubuntu", "-H", *command])]
        _, raw = self.finite(command, host + "-" + action + ("-" + role if role else ""),
                             body=body, maximum=MAX_BODY if action == "read" else MAX_META)
        return raw

    def metadata(self, host):
        value = json_value(self.helper(host, "metadata"))
        require(value.get("contract") == "pinkha-complete-two-hop-private-io-v1" and
                value.get("hostAdmissionSHA256") == self.a[host]["hostAdmission"]["sha256"] and
                value.get("host") == ("darwin" if host == "mac" else "google") and
                value.get("uid") == (501 if host == "mac" else 1000), "original-host-metadata")
        return value

    def listeners(self, port, reserve=TRANSPORT_TAIL):
        code, body = self.finite(["/usr/sbin/lsof", "-n", "-P", "-a", "-iTCP:%d" % port,
                                 "-sTCP:LISTEN", "-Fpcun"], "exact-mac-port-metadata",
                                timeout=5, allowed=(0, 1), reserve=reserve)
        return listener_rows(body, code)

    def forwarding(self, port):
        require(not self.listeners(port), "mac-native-port-already-in-use")
        self.forward = OwnedChild(self, forward_argv(self.a["mac"]["ssh"]["path"], port),
                                  "google-local-forward")
        deadline = self.window.until(10, OWNER_DRAIN + TRANSPORT_TAIL)
        observed = None
        while self.window.clock() < deadline:
            self.check_cancelled()
            require(self.forward.alive(), "forward-bind-failed")
            rows = self.listeners(port)
            if rows:
                actual, live = self.forward.tracker.observe(deadline=deadline)
                known = self.forward.tracker.known.get(self.forward.p.pid)
                require(known is not None and self.forward.p.pid in actual, "forward-identity-unobserved")
                require_owned_listener(rows, port, self.forward.p.pid,
                    self.guard.process_identity(known), self.guard.process_identity(actual[self.forward.p.pid]))
                observed = rows
                break
            time.sleep(min(0.2, max(0, deadline - self.window.clock())))
        require(self.forward.alive() and observed, "owned-local-forward-not-observed")
        return {"port": port, "samePort": True, "literalLoopbackOnly": True,
                "listener": observed, "forwardPID": self.forward.p.pid,
                "destinationAcceptance": "Only original nonce-bound native/Swift HTTP can establish it."}

    def drain_runtime(self):
        child = self.runtime
        if child is None or child.recorded:
            return
        child.close_lease()
        # One fixed end: owner grace never consumes the transport tail or resets
        # either the original native window or any other child's deadline.
        until = min(self.window.end - TRANSPORT_TAIL, self.window.clock() + OWNER_DRAIN)
        while child.alive() and self.window.clock() < until:
            try:
                if child.tracker is not None:
                    child.tracker.observe(deadline=until)
            except BaseException:
                break
            time.sleep(min(0.1, max(0, until - self.window.clock())))
        if child.alive():
            child.stop()
        else:
            try:
                child.finish(until, expect_success=False, check_cancel=False)
            finally:
                if not child.recorded:
                    child.stop()

    def run_runtime(self, handshake_pin):
        d = self.a["darwin"]
        self.window.admit_runtime(d["runtimeTimeoutSeconds"])
        shim = d["shim"]
        command = [self.a["mac"]["python"]["path"], "-I", "-c", HELPER_LOADER,
                   shim["path"], str(shim["bytes"]), shim["sha256"],
                   "--admission", d["runtimeAdmission"]["path"],
                   "--admission-sha256", d["runtimeAdmission"]["sha256"],
                   "--handshake-sha256", handshake_pin["sha256"],
                   "--native-deadline-utc", self.a["nativeDeadlineUTC"]]
        self.runtime = OwnedChild(self, command, "original-r7-darwin-runtime", lease=True)
        end = self.window.until(d["runtimeTimeoutSeconds"], OWNER_DRAIN + TRANSPORT_TAIL)
        try:
            while self.runtime.alive() and self.window.clock() < end:
                self.check_cancelled()
                require(self.forward.alive(), "forward-lost-during-original-runtime")
                self.runtime.tracker.observe(deadline=end)
                time.sleep(min(0.1, max(0, end - self.window.clock())))
            if self.runtime.alive():
                self.runtime.timed_out = True
                raise Refused("original-runtime-window-expired")
            raw = self.runtime.finish(end, expect_success=False)
            receipt = json_value(raw)
            require(receipt.get("contract") == "pinkha-complete-darwin-runtime-v1" and
                    receipt.get("sourceCommit") == SWIFT and
                    receipt.get("handshakeSHA256") == handshake_pin["sha256"] and
                    receipt.get("ownedGroupGone") is True, "darwin-original-owner-drain-unproved")
            return receipt, self.runtime.p.returncode == 0
        finally:
            if not self.runtime.recorded:
                self.drain_runtime()

    def stop_all(self, port):
        errors = []
        self.closing = True
        try:
            self.drain_runtime()
        except BaseException:
            errors.append("original-darwin-owner-drain-unconfirmed")
        # Short private/metadata children are drained before the only forward.
        ordered = [x for x in reversed(self.children) if x is not self.runtime and x is not self.forward]
        if self.forward is not None:
            ordered.append(self.forward)
        for child in ordered:
            try:
                if not child.recorded:
                    child.stop()
                if not child.drain_result or not child.drain_result.get("resourceHandbackEligible"):
                    errors.append("owned-transport-drain-unconfirmed")
            except BaseException:
                errors.append("owned-transport-drain-unconfirmed")
        if self.runtime is not None and (not self.runtime.drain_result or
                not self.runtime.drain_result.get("resourceHandbackEligible")):
            errors.append("original-runtime-process-custody-unconfirmed")
        if port is not None:
            try:
                require(not self.listeners(port, reserve=RECEIPT_TAIL), "forward-listener-remains")
            except BaseException:
                errors.append("post-drain-listener-absence-unconfirmed")
        return errors


def validate_handshake(raw, a):
    h = json_value(raw)
    require(set(h) == {"protocol", "nonce", "baseURL", "controlPath", "accountID", "networkID",
                       "spaceID", "objectID", "epochCID", "operationID", "controlToken",
                       "nativeSourceCommit", "gateInputSHA256", "request", "proposal"},
            "closed-original-handshake")
    require(h["protocol"] == PROTOCOL and h["nativeSourceCommit"] == NATIVE and
            h["gateInputSHA256"] == a["nativeGateInputSHA256"] and
            re.fullmatch(r"[0-9a-f]{32}", h["nonce"]) is not None and
            re.fullmatch(r"[0-9a-f]{64}", h["controlToken"]) is not None, "native-handshake-provenance")
    u = urlsplit(h["baseURL"])
    require(u.scheme == "http" and u.hostname == "127.0.0.1" and u.username is None and
            u.password is None and not u.query and not u.fragment and u.path in ("", "/") and
            u.port is not None and 1024 < u.port <= 65535, "unchanged-literal-native-endpoint")
    require(h["controlPath"] == "/__pinkha_complete_drain/" + h["nonce"], "native-control-path")
    return h, u.port


def verify_native_launch(start_raw, input_raw, admission):
    """Join genuine pinned local copies; this never observes or starts a native context."""
    start, actual = json_value(start_raw), json_value(input_raw)
    require(type(start) is dict and set(start) == {
        "pid", "uid", "state", "ppid", "processGroup", "sessionID", "startTicks",
        "startedUTC", "input", "binarySHA256", "nativeDeadlineUTC", "nativeDeadlineKind",
        "nativeContextStartObserved", "nativeContextSeconds"}, "closed-original-native-start")
    for name in ("pid", "ppid", "startTicks"):
        require(type(start[name]) is int and start[name] > 0, "original-native-process-identity")
    require(type(start["uid"]) is int and start["uid"] == 1000 and
            type(start["processGroup"]) is int and start["processGroup"] == start["pid"] and
            type(start["sessionID"]) is int and start["sessionID"] == start["pid"] and
            type(start["state"]) is str and re.fullmatch(r"[A-Za-z]", start["state"]) is not None,
            "original-native-process-identity")
    require(start["nativeDeadlineKind"] == "conservative-process-launch-bound" and
            start["nativeContextStartObserved"] is False and
            type(start["nativeContextSeconds"]) is int and start["nativeContextSeconds"] == 360,
            "original-native-launch-bound-required")
    copied = admission["nativeInput"]
    require(type(start["input"]) is dict and set(start["input"]) == {"path", "bytes", "sha256"} and
            start["input"]["path"] == NATIVE_INPUT_PATH and
            type(start["input"]["bytes"]) is int and
            start["input"]["bytes"] == copied["bytes"] == len(input_raw) and
            start["input"]["sha256"] == copied["sha256"] == sha(input_raw),
            "original-native-input-copy-join")
    require(type(actual) is dict and all(type(actual.get(name)) is type(value) and
            actual[name] == value for name, value in NATIVE_LAUNCH_EXPECTED.items()),
            "original-native-input-provenance")
    for group in ("compiledPins", "deadlineLimits"):
        require(all(type(actual[group][name]) is type(value) for name, value in
                NATIVE_LAUNCH_EXPECTED[group].items()), "original-native-input-field-types")
    require({"sourceBefore", "processes", "sameSelectorGuard", "privateInputFenceBefore",
             "resourcesBefore"} <= set(actual), "actual-native-preflight-input-required")
    pins = NATIVE_LAUNCH_EXPECTED["compiledPins"]
    binary = admission["nativeBinary"]
    require(type(binary) is dict and set(binary) == {"path", "bytes", "sha256"} and
            type(binary["bytes"]) is int and binary == {
                "path": NATIVE_LAUNCH_EXPECTED["command"][0],
                "bytes": pins["binaryBytes"], "sha256": pins["binary"]} and
            start["binarySHA256"] == pins["binary"] and
            admission["nativeCompileQualification"]["sha256"] == pins["rootCompileReview"],
            "same-qualified-native-binary-and-compile")
    gate = actual.get("gateInput")
    require(type(gate) is dict and set(gate) == {"path", "bytes", "sha256"} and
            gate["path"] == NATIVE_GATE_PATH and type(gate["bytes"]) is int and
            0 < gate["bytes"] <= MAX_META and
            gate["sha256"] == admission["nativeGateInputSHA256"] and
            type(actual.get("environment")) is dict and
            actual["environment"].get("PINKHA_STRUCTURAL_COMPLETE_SWIFT_GATE_INPUT_SHA256") == gate["sha256"],
            "same-original-native-shared-gate")

    def utc(value):
        require(type(value) is str and len(value) <= 64, "native-launch-utc-required")
        try:
            parsed = datetime.fromisoformat(value)
        except ValueError:
            raise Refused("native-launch-utc-required") from None
        require(parsed.tzinfo is not None and parsed.utcoffset() == timedelta(0),
                "native-launch-utc-required")
        return parsed

    launched = utc(start["startedUTC"])
    native_end = utc(start["nativeDeadlineUTC"])
    effective_end = utc(admission["deadlineUTC"])
    require(native_end == launched + timedelta(seconds=360) and
            admission["nativeDeadlineUTC"] == start["nativeDeadlineUTC"] and
            effective_end <= native_end, "same-original-native-launch-deadline")


def load(path, expected):
    require(sys.platform == "darwin" and os.getuid() == os.geteuid() == 501,
            "normal-original-mac-owner-required")
    raw = read_pin({"path": path, "bytes": Path(path).lstat().st_size, "sha256": expected},
                   owner=501, private_control=True)
    a = json_value(raw)
    require(set(a) == {"contract", "state", "selfSHA256", "deadlineUTC", "nativeDeadlineUTC",
                       "nativeGateInputSHA256", "ownerCoordinationReceipt", "mac", "google",
                       "darwin", "guard", "nativeCompileQualification", "nativeBinary",
                       "nativeStart", "nativeInput"} and
            a["contract"] == ADMISSION and a["state"] == "ADMITTED_RUNTIME_ONCE",
            "closed-root-one-hop-admission")
    verify_native_launch(read_pin(a["nativeStart"], owner=501, private_control=True),
                         read_pin(a["nativeInput"], owner=501, private_control=True), a)
    window = Window(a["deadlineUTC"], a["nativeDeadlineUTC"])
    require(sha(Path(__file__).read_bytes()) == a["selfSHA256"], "relay-source-changed")
    require(set(a["mac"]) == {"python", "ssh", "helper", "hostAdmission", "evidenceDirectory"} and
            set(a["google"]) == {"helper", "hostAdmission", "aliasMetadata"} and
            set(a["darwin"]) == {"shim", "runtimeAdmission", "runtimeTimeoutSeconds"},
            "closed-original-host-roles")
    require(re.fullmatch(r"[0-9a-f]{64}", a["nativeGateInputSHA256"]) is not None, "native-input-pin")
    read_pin(a["ownerCoordinationReceipt"], owner=501, private_control=True)
    for name in ("python", "ssh"):
        read_pin(a["mac"][name], 512 << 20)
        require(Path(a["mac"][name]["path"]).stat().st_mode & 0o022 == 0, "protected-system-executable")
        window.remaining(OWNER_DRAIN + TRANSPORT_TAIL)
    require(Path(sys.executable).resolve() == Path(a["mac"]["python"]["path"]).resolve() and
            Path(a["mac"]["ssh"]["path"]).resolve() == Path("/usr/bin/ssh").resolve(),
            "original-mac-python-and-ssh-required")
    for host in ("google", "mac"):
        hp = a[host]["helper"]
        require(type(hp) is dict and set(hp) == {"path", "bytes", "sha256"} and
                (hp["bytes"], hp["sha256"]) == PRIVATE_PIN, "unchanged-private-helper-required")
    read_pin(a["mac"]["helper"], owner=501, private_control=True)
    runtime = json_value(read_pin(a["darwin"]["runtimeAdmission"], owner=501, private_control=True))
    d = load_frozen(a["darwin"]["shim"], DARWIN_PIN, "frozen_r7_darwin_transport_prerequisites")
    guard = load_frozen(a["guard"], GUARD_PIN, "frozen_534_owned_processes")
    require(runtime["state"] == "ADMITTED_RUNTIME_ONCE" and runtime["sourceCommit"] == SWIFT and
            runtime["nativeSourceCommit"] == NATIVE and
            runtime["selfSHA256"] == DARWIN_PIN[1] and
            runtime["nativeGateInputSHA256"] == a["nativeGateInputSHA256"] and
            runtime["reservation"]["deadlineUTC"] == a["deadlineUTC"] and
            runtime["runtimeTimeoutSeconds"] == a["darwin"]["runtimeTimeoutSeconds"],
            "same-original-darwin-runtime-admission")
    mac_host = json_value(read_pin(a["mac"]["hostAdmission"], owner=501, private_control=True))
    require(mac_host["contract"] == "pinkha-complete-two-hop-host-admission-v1" and
            mac_host["state"] == "ADMITTED_RUNTIME_ONCE" and mac_host["host"] == "darwin" and
            mac_host["uid"] == 501 and mac_host["nativeSourceCommit"] == NATIVE and
            mac_host["gateInputSHA256"] == a["nativeGateInputSHA256"] and
            mac_host["deadlineUTC"] == a["deadlineUTC"] and
            mac_host["privateRoot"] == runtime["privateRoot"] and
            mac_host["roles"] == {"handshake": runtime["handshakePath"],
                                   "swiftResult": runtime["swiftResultPath"]},
            "same-original-mac-private-role-paths")
    # Frozen R7 pure gates, before forwarding. The unchanged Darwin child later
    # owns its original lock and performs all full live artifact/custody checks.
    artifact = json_value(d.pin(runtime["artifactManifest"]))
    require(artifact["state"] == "COMPILED_ONLY_REQUIRES_SEPARATE_ROOT_QUALIFICATION" and
            artifact["sourceCommit"] == SWIFT and artifact["rootCompileQualification"] is None,
            "original-compiled-artifact-state")
    root = json_value(d.pin(runtime["rootCompileQualification"]))
    d.require_exact_r7_root(root, artifact, runtime["artifactManifest"])
    final, build, metadata = d.verify_exact_r7_processes(d.pin(root["actualFinalResult"]),
        d.pin(artifact["compileResult"]), d.pin(artifact["binPathResult"]))
    require(final["sourceTree"] == artifact["sourceTree"] and
            final["artifactManifest"] == runtime["artifactManifest"] and
            final["admissionSHA256"] == artifact["producerInput"]["sha256"] and
            final["sourceManifestSHA256"] == artifact["sourceManifestSHA256"] and
            final["sourceArchiveSHA256"] == artifact["sourceArchiveSHA256"] and
            final["resourcesAfter"]["ownedDiskBudget"]["state"] == "WITHIN_ADMITTED_BOUNDS",
            "original-r7-custody-and-resource-join")
    native = json_value(read_pin(a["nativeCompileQualification"], owner=501, private_control=True))
    binary = a["nativeBinary"]
    require(type(binary) is dict and set(binary) == {"path", "bytes", "sha256"} and
            native["state"] == "QUALIFIED_COMPILE_ONLY_NOT_EXECUTED" and
            native["sourceCommit"] == NATIVE and
            all(native["binary"].get(k) == binary[k] for k in ("path", "bytes", "sha256")),
            "actual-cumulative-native-compile-prerequisite")
    window.admit_runtime(a["darwin"]["runtimeTimeoutSeconds"])
    return a, sha(raw), guard, window


def publish(path, value):
    raw = (json.dumps(value, ensure_ascii=False, sort_keys=True) + "\n").encode()
    require(len(raw) <= MAX_RECEIPT, "bounded-public-metadata-receipt")
    fd = os.open(path, os.O_WRONLY | os.O_CREAT | os.O_EXCL | os.O_NOFOLLOW, 0o600)
    with os.fdopen(fd, "wb") as stream:
        stream.write(raw)


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--admission", required=True)
    p.add_argument("--admission-sha256", required=True)
    args = p.parse_args()
    os.umask(0o077)
    sys.dont_write_bytecode = True
    a, input_hash, guard, window = load(args.admission, args.admission_sha256)
    evidence = Path(a["mac"]["evidenceDirectory"])
    require(evidence.is_absolute() and evidence.parent.resolve() == evidence.parent and
            evidence.parent.stat().st_uid == 501 and not evidence.exists() and not evidence.is_symlink(),
            "fresh-owned-transport-evidence")
    evidence.mkdir(mode=0o700)
    relay = Relay(a, guard, window)
    signals = (signal.SIGTERM, signal.SIGINT, signal.SIGHUP, signal.SIGALRM)
    def cancel(number, _frame):
        if relay.cancelled:
            return
        relay.cancelled, relay.cancel_signal = True, number
        signal.setitimer(signal.ITIMER_REAL, 0)
        for sig in signals:
            signal.signal(sig, signal.SIG_IGN)
        # No asynchronous exception can interrupt the donor's drain.
    for sig in signals:
        signal.signal(sig, cancel)
    signal.setitimer(signal.ITIMER_REAL, window.remaining(OWNER_DRAIN + TRANSPORT_TAIL))
    result = {"contract": CONTRACT, "state": "RUNNING", "admissionSHA256": input_hash,
              "nativeSourceCommit": NATIVE, "swiftSourceCommit": SWIFT,
              "nativeGateInputSHA256": a["nativeGateInputSHA256"], "runtimeQualified": False,
              "keyboardActivated": False, "productionActivation": False, "pairedQualification": False,
              "compilerInvocations": 0, "nativeRuntimeInvocations": 0,
              "privateBodiesPersistedByRelay": False}
    port = None
    try:
        relay.effective_alias()
        require(all(not row["exists"] for row in relay.metadata("mac")["roles"].values()),
                "fresh-original-darwin-private-roles")
        until = window.until(45, OWNER_DRAIN + TRANSPORT_TAIL)
        hp = None
        while window.clock() < until:
            relay.check_cancelled()
            roles = relay.metadata("google")["roles"]
            require(not roles["swiftResult"]["exists"], "fresh-original-native-result")
            if roles["handshake"].get("ready"):
                hp = {k: roles["handshake"][k] for k in ("bytes", "sha256")}
                break
            time.sleep(min(0.2, max(0, until - window.clock())))
        require(hp is not None, "original-native-handshake-not-ready")
        raw = copy_pin(relay.helper("google", "read", "handshake", pin=hp), hp)
        handshake, port = validate_handshake(raw, a)
        result["handshake"] = hp
        result["forwarding"] = relay.forwarding(port)
        copied = json_value(relay.helper("mac", "put", "handshake", body=raw, pin=hp))
        require(copied.get("sha256") == hp["sha256"] and copied.get("destinationRehashed") is True,
                "original-darwin-handshake-custody")
        actual, succeeded = relay.run_runtime(hp)
        result["darwin"] = actual
        relay.check_cancelled()
        # The original runtime has now joined; only the transport tail remains.
        # Re-arm to the SAME absolute end, never to a fresh relative allowance.
        signal.setitimer(signal.ITIMER_REAL, window.remaining(TRANSPORT_TAIL))
        item = relay.metadata("mac")["roles"]["swiftResult"]
        require(item.get("ready"), "original-swift-result-not-published")
        rp = {k: item[k] for k in ("bytes", "sha256")}
        body = copy_pin(relay.helper("mac", "read", "swiftResult", pin=rp), rp)
        value = json_value(body)
        require(value.get("protocol") == PROTOCOL and value.get("nonce") == handshake["nonce"] and
                value.get("handshakeSHA256") == hp["sha256"] and value.get("nativeSourceCommit") == NATIVE and
                value.get("gateInputSHA256") == a["nativeGateInputSHA256"] and
                value.get("productionActivation") is False, "original-swift-result-correlation")
        copied = json_value(relay.helper("google", "put", "swiftResult", body=body, pin=rp))
        require(copied.get("sha256") == rp["sha256"], "original-native-result-custody")
        result["swiftResult"] = rp
        require(succeeded and value.get("completed") is True and
                actual.get("state") == "PASS_PRECOMPILED_SWIFT_ONLY", "actual-swift-gate-failed")
        relay.effective_alias()
        relay.check_cancelled()
        result["state"] = "RELAY_COMPLETED_AWAITING_NATIVE_OWNER_TERMINAL"
    except BaseException as error:
        result["state"] = "FAILED_RETAINED"
        result["failureType"] = type(error).__name__
        result["failureCode"] = str(error) if isinstance(error, Refused) else "one-hop-relay-refused"
    finally:
        signal.setitimer(signal.ITIMER_REAL, 0)
        for sig in signals:
            signal.signal(sig, signal.SIG_IGN)
        result["drainErrors"] = relay.stop_all(port)
        result["cancellation"] = {"marked": relay.cancelled, "signal": relay.cancel_signal,
                                  "mechanism": "one-shot-mark-safe-loop-boundary"}
        result["processes"] = relay.processes
        result["alias"] = relay.alias
        result["endedUTC"] = datetime.now(timezone.utc).isoformat()
        result["resourceHandbackEligible"] = not result["drainErrors"]
        if result["drainErrors"] or relay.cancelled or window.clock() >= window.end:
            result["state"] = "FAILED_RETAINED"
            result["resourceHandbackEligible"] = False
        result["scope"] = "Transport only; root must join the separately owned original native terminal."
        publish(evidence / "relay-result.json", result)
    return 0 if result["state"] == "RELAY_COMPLETED_AWAITING_NATIVE_OWNER_TERMINAL" else 1


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except Exception:
        sys.stderr.write(json.dumps({"contract": CONTRACT, "state": "REFUSED",
                                     "code": "direct-relay-preflight-refused"}) + "\n")
        raise SystemExit(1)
