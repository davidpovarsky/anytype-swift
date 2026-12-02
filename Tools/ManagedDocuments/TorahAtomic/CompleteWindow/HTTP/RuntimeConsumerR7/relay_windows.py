#!/usr/bin/env python3
"""SOURCE-ONLY candidate: existing Windows SSH aliases; same-port two-hop relay.

No native launcher or compiler. The native owner and precompile owner are external.
Private bodies stay in bounded binary pipes/RAM; this module never prints them.
"""
import argparse
import ctypes
from ctypes import wintypes
from datetime import datetime, timezone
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

CONTRACT = "pinkha-complete-two-hop-relay-v1"
NATIVE = "884f17a5450f3d2a384a9572fafb6a0f2a36ad61"
SWIFT = "6843cf2a012940d9048c97e52dbc99b5640eb812"
MAX_BODY = 1 << 20
MAX_META = 128 << 10
PROTOCOL = "pinkha-native-complete-status-drain-http-v1"


R7_SERIALIZATION_EXCEPTION = {'contract': 'pinkha-complete-r7-receipt-serialization-exception-v1',
 'precompileController': {'bytes': 82977,
                          'sha256': 'c4d8aab626e040ffd4b35c21fc65677b9fb781bf0f842a5314280c1c44a49c23'},
 'retainedFinalResult': {'bytes': 54365,
                         'sha256': 'a834af402fd49af83b16ede8981b6c102ed12fa8a653b08322a8faf5b8350c09'},
 'retainedFinalState': 'FAIL_RETAINED_NO_RETRY',
 'exactErrors': [{'type': 'RuntimeError', 'message': 'original-process-receipt-changed'},
                 {'type': 'RuntimeError', 'message': 'original-process-receipt-changed'}],
 'canonicalProcessJSON': {'encoding': 'UTF-8 json.dumps ensure_ascii=False sort_keys=True compact '
                                      'separators allow_nan=False then LF',
                          'buildSHA256': '8f0c032d4f1a424d3d32bf092179c1aff8b2228f794357ba092d0aef89c1fb51',
                          'binPathSHA256': '3121d19cc8863262de43d147c57ebc8813e0af98636577f8810da9cbeee0b866'},
 'rootIntake': {'path': '/mnt/development/projects/evidence/pro02-structural-complete-status-drain-http-20261202/swift-precompile-actual-r7-root-intake-r1/root-intake.json',
                'bytes': 8816,
                'sha256': 'e336dda92084690a7e288e3c8af29b4240e0c8c689adb4b5f9a5986bc3cbba06'},
 'independentReview': {'path': '/mnt/development/projects/evidence/pro02-structural-complete-status-drain-http-20261202/swift-precompile-actual-r7-contracts-audit-review-r1/review.json',
                       'bytes': 23647,
                       'sha256': '7dc009936eadfb0b17f915c45b15d7f4c7eb20dcfe74ef8fc706d01db70c28d0'},
 'rootLiveRead': {'path': '/mnt/development/projects/evidence/pro02-structural-complete-status-drain-http-20261202/swift-precompile-actual-r7-root-live-read-r1/live-read.json',
                  'bytes': 4858,
                  'sha256': '25f4175bbb883047b0aeaee74bcb6937ff6b0012f29d74bb038e884d2772e83b'}}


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
        for k, v in items:
            require(k not in result, "duplicate-json-key")
            result[k] = v
        return result
    return json.loads(raw, object_pairs_hook=pairs,
                      parse_constant=lambda _: (_ for _ in ()).throw(Refused("json-nonfinite")))


def read_pin(row, maximum=64 << 20):
    require(set(row) == {"path", "bytes", "sha256"} and
            type(row["bytes"]) is int and 0 < row["bytes"] <= maximum and
            re.fullmatch(r"[0-9a-f]{64}", row["sha256"]) is not None, "closed-file-pin")
    p = Path(row["path"])
    require(p.is_absolute() and p.resolve() == p and not p.is_symlink() and p.is_file(),
            "canonical-pinned-file")
    raw = p.read_bytes()
    require(len(raw) == row["bytes"] and sha(raw) == row["sha256"], "pinned-file-changed")
    return raw


def publish(path, value):
    raw = (json.dumps(value, sort_keys=True, indent=2) + "\n").encode()
    require(len(raw) <= 4 << 20, "public-receipt-bound")
    with path.open("xb") as f:
        f.write(raw)
        f.flush()
        os.fsync(f.fileno())


class Pipe:
    def __init__(self, stream, limit):
        self.data = bytearray()
        self.total = 0
        self.digest = hashlib.sha256()
        self.overflow = False
        self.failed = False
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

    def finish(self):
        self.thread.join(5)
        require(not self.thread.is_alive() and not self.failed and not self.overflow,
                "owned-pipe-drain-or-bound")


class OwnedChild:
    """Retain the original CPython Windows process handle, never reopen by PID."""
    def __init__(self, args, label, records, input_bytes=None, lease=False, maximum=MAX_META):
        require(os.name == "nt" and sys.implementation.name == "cpython", "windows-cpython-required")
        require(not (input_bytes is not None and lease), "distinct-binary-or-lease-stdin")
        self.label, self.records = label, records
        self.actions = []
        self.timed_out = False
        self.writer_failed = False
        require(input_bytes is None or len(input_bytes) <= MAX_BODY, "binary-input-bound")
        self.p = subprocess.Popen(args, stdin=subprocess.PIPE if lease or input_bytes is not None
                                  else subprocess.DEVNULL, stdout=subprocess.PIPE, stderr=subprocess.PIPE,
                                  creationflags=subprocess.CREATE_NEW_PROCESS_GROUP, close_fds=True)
        self.out = Pipe(self.p.stdout, maximum)
        self.err = Pipe(self.p.stderr, 64 << 10)
        try:
            self.handle = wintypes.HANDLE(int(self.p._handle))
            kernel = ctypes.WinDLL("kernel32", use_last_error=True)
            kernel.GetProcessId.argtypes = [wintypes.HANDLE]
            kernel.GetProcessId.restype = wintypes.DWORD
            kernel.GetProcessTimes.argtypes = [wintypes.HANDLE, ctypes.POINTER(wintypes.FILETIME),
                                              ctypes.POINTER(wintypes.FILETIME),
                                              ctypes.POINTER(wintypes.FILETIME),
                                              ctypes.POINTER(wintypes.FILETIME)]
            kernel.GetProcessTimes.restype = wintypes.BOOL
            kernel.QueryFullProcessImageNameW.argtypes = [wintypes.HANDLE, wintypes.DWORD,
                                                        wintypes.LPWSTR, ctypes.POINTER(wintypes.DWORD)]
            kernel.QueryFullProcessImageNameW.restype = wintypes.BOOL
            require(kernel.GetProcessId(self.handle) == self.p.pid, "retained-handle-pid")
            times = [wintypes.FILETIME() for _ in range(4)]
            require(kernel.GetProcessTimes(self.handle, *(ctypes.byref(x) for x in times)),
                    "retained-handle-creation-time")
            buf, size = ctypes.create_unicode_buffer(32768), wintypes.DWORD(32768)
            require(kernel.QueryFullProcessImageNameW(self.handle, 0, buf, ctypes.byref(size)),
                    "retained-handle-executable")
            require(Path(buf.value).resolve() == Path(args[0]).resolve(), "owned-image-mismatch")
            self.identity = {"pid": self.p.pid,
                             "creationFileTime": (times[0].dwHighDateTime << 32) | times[0].dwLowDateTime,
                             "executableSHA256": sha(Path(buf.value).read_bytes())}
        except BaseException:
            # Constructor failure still owns and drains the just-created child.
            self.p.kill()
            self.p.wait(timeout=10)
            self.out.finish()
            self.err.finish()
            records.append({"label": label, "pid": self.p.pid, "state": "IDENTITY_REFUSED_DRAINED",
                            "exitCode": self.p.returncode, "reaped": True})
            raise
        self.recorded = False
        if input_bytes is not None:
            require(len(input_bytes) <= MAX_BODY, "binary-input-bound")
            def send():
                try:
                    self.p.stdin.write(input_bytes)
                    self.p.stdin.flush()
                except BaseException:
                    self.writer_failed = True
                finally:
                    self.p.stdin.close()
            self.writer = threading.Thread(target=send, daemon=True)
            self.writer.start()
        else:
            self.writer = None

    def alive(self):
        return self.p.poll() is None

    def close_lease(self):
        if self.p.stdin is not None and not self.p.stdin.closed and self.writer is None:
            self.p.stdin.close()  # Remote shim sees EOF and drains its own original group.

    def finish(self, timeout, expect_success=True):
        deadline = time.monotonic() + max(0, timeout)
        while self.alive() and time.monotonic() < deadline:
            if self.out.overflow or self.err.overflow:
                break
            time.sleep(0.1)
        if self.alive():
            self.timed_out = True
            self.stop(lease_grace=0)
        if self.writer:
            self.writer.join(5)
            require(not self.writer.is_alive() and not self.writer_failed, "binary-input-delivery")
        self.out.finish()
        self.err.finish()
        self.record()
        if expect_success:
            require(self.p.returncode == 0 and not self.timed_out and not self.actions,
                    "owned-command-failed")
        return bytes(self.out.data)

    def stop(self, lease_grace=0):
        self.close_lease()
        until = time.monotonic() + lease_grace
        while self.alive() and time.monotonic() < until:
            time.sleep(0.1)
        if self.alive():
            try:
                self.p.send_signal(signal.CTRL_BREAK_EVENT)
                self.actions.append("owned-CTRL_BREAK")
                self.p.wait(timeout=5)
            except subprocess.TimeoutExpired:
                pass
            except OSError:
                self.actions.append("owned-CTRL_BREAK-unavailable")
        if self.alive():
            # CPython uses the retained original process handle; never taskkill by name/PID.
            self.p.kill()
            self.actions.append("owned-handle-TerminateProcess")
            self.p.wait(timeout=10)
        self.p.wait(timeout=1)
        self.out.finish()
        self.err.finish()
        self.record()
        require(not self.alive(), "owned-process-not-reaped")

    def record(self):
        if self.recorded:
            return
        self.recorded = True
        self.records.append({"label": self.label, **self.identity, "exitCode": self.p.returncode,
                             "timedOut": self.timed_out, "actions": list(self.actions),
                             "reaped": self.p.returncode is not None,
                             "stdoutBytes": self.out.total, "stdoutSHA256": self.out.digest.hexdigest(),
                             "stderrBytes": self.err.total, "stderrSHA256": self.err.digest.hexdigest()})


class Relay:
    def __init__(self, a):
        self.a = a
        self.processes = []
        self.opened = []
        self.closing = False
        self.ssh = a["windows"]["ssh"]["path"]
        self.end = datetime.fromisoformat(a["deadlineUTC"]).timestamp()
        self.native_end = datetime.fromisoformat(a["nativeDeadlineUTC"]).timestamp()
        self.options = ["-T", "-oBatchMode=yes", "-oStrictHostKeyChecking=yes",
                        "-oUpdateHostKeys=no", "-oExitOnForwardFailure=yes",
                        "-oConnectTimeout=10", "-oConnectionAttempts=1",
                        "-oServerAliveInterval=5", "-oServerAliveCountMax=2",
                        "-oControlMaster=no", "-oControlPersist=no", "-oForkAfterAuthentication=no",
                        "-oStdinNull=no", "-S", "none",
                        "-oForwardAgent=no", "-oForwardX11=no", "-oPermitLocalCommand=no"]
        # ClearAllForwardings=yes would also erase our explicit -L/-R. It is never set.
        self.alias_metadata = {}

    def remaining(self, maximum=20):
        remaining = (self.end if self.closing else min(self.end, self.native_end)) - time.time()
        require(remaining > 0, "admitted-deadline-expired")
        return min(maximum, remaining)

    def finite(self, args, label, body=None, maximum=MAX_META, timeout=20):
        child = OwnedChild(args, label, self.processes, input_bytes=body, maximum=maximum)
        try:
            return child.finish(self.remaining(timeout))
        finally:
            if child.alive():
                child.stop()

    def effective_alias(self, alias):
        raw = self.finite([self.ssh, *self.options, "-G", alias], alias + "-effective-config")
        values = {}
        for line in raw.decode("utf-8", "strict").splitlines():
            key, _, value = line.partition(" ")
            values.setdefault(key.lower(), []).append(value.strip())
        for forbidden in ("localforward", "remoteforward", "dynamicforward", "proxycommand",
                          "proxyjump", "localcommand", "remotecommand", "setenv"):
            require(all(v in ("", "none") for v in values.get(forbidden, [])),
                    "inherited-forward-command-or-environment-refused")
        require(values.get("clearallforwardings", ["no"])[0] in ("no", "false"),
                "effective-forward-clearing-refused")
        require(values.get("sessiontype", ["default"])[0] == "default",
                "effective-sessiontype-refused")
        expected = self.a["hosts"][alias]["aliasMetadata"]
        require(expected["user"] == {"development-server": "d_povarsky", "scaleway-mac": "m1"}[alias],
                "original-ssh-login-required")
        require(self.a["hosts"][alias]["python"] == "/usr/bin/python3", "original-host-python-path")
        visible = {}
        for key in ("hostname", "user", "port", "hostkeyalias", "stricthostkeychecking",
                    "batchmode", "controlmaster", "controlpersist"):
            rows = values.get(key, ["none"])
            require(len(rows) == 1, "ambiguous-effective-alias")
            visible[key] = rows[0]
        require(visible == expected, "existing-alias-metadata-changed")
        # Full effective output (which may include identity *paths*) is never persisted.
        result = {"alias": alias, "metadataSHA256": sha(json.dumps(visible, sort_keys=True).encode()),
                  "noInheritedForwardsOrCommands": True, "strictHostKeys": True}
        if alias in self.alias_metadata:
            require(result == self.alias_metadata[alias], "alias-drift-during-attempt")
        self.alias_metadata[alias] = result
        return result

    def remote(self, alias, action, role=None, body=None, pin=None, port=None):
        h = self.a["hosts"][alias]
        helper = h["helper"]
        # Hash and read the exact reviewed helper body before executing it. No secrets in argv.
        loader = ("import hashlib,os,stat,sys;"
                  "p=sys.argv[1];s=os.lstat(p);assert s.st_size==int(sys.argv[2]);b=open(p,'rb').read();"
                  "assert stat.S_ISREG(s.st_mode) and not stat.S_ISLNK(s.st_mode);"
                  "assert s.st_uid==os.geteuid() and s.st_mode&18==0;"
                  "assert len(b)==int(sys.argv[2]) and hashlib.sha256(b).hexdigest()==sys.argv[3];"
                  "sys.argv=[p]+sys.argv[4:];exec(compile(b,p,'exec'),{'__name__':'__main__','__file__':p})")
        command = [h["python"], "-I", "-c", loader, helper["path"],
                   str(helper["bytes"]), helper["sha256"],
                   "--admission", h["admission"]["path"],
                   "--admission-sha256", h["admission"]["sha256"], action]
        if alias == "development-server":
            command = ["sudo", "-n", "-u", "ubuntu", "-H", *command]
        if role:
            command.extend(["--role", role])
        if pin:
            command.extend(["--bytes", str(pin["bytes"]), "--sha256", pin["sha256"]])
        if port is not None:
            command.extend(["--port", str(port)])
        args = [self.ssh, *self.options, alias, shlex.join(command)]
        return self.finite(args, alias + "-" + action + ("-" + role if role else ""),
                           body, MAX_BODY if action == "read" else MAX_META, 20)

    def metadata(self, alias):
        value = json_value(self.remote(alias, "metadata"))
        require(value.get("contract") == "pinkha-complete-two-hop-private-io-v1" and
                value.get("hostAdmissionSHA256") == self.a["hosts"][alias]["admission"]["sha256"],
                "host-private-metadata-mismatch")
        return value

    def windows_listener(self, port):
        # Fixed metadata only, only the requested port is returned. No process arguments.
        command = ("$ErrorActionPreference='Stop';"
                   "$r=@(Get-NetTCPConnection -State Listen |"
                   " Where-Object {$_.LocalPort -eq " + str(port) + "} |"
                   " Select-Object LocalAddress,LocalPort,OwningProcess);"
                   "ConvertTo-Json -InputObject $r -Compress")
        raw = self.finite([self.a["windows"]["powershell"]["path"], "-NoLogo", "-NoProfile",
                           "-NonInteractive", "-Command", command], "windows-port-metadata")
        rows = json_value(raw.decode("utf-8-sig").encode())
        require(isinstance(rows, list) and len(rows) <= 4, "listener-metadata-shape")
        return rows

    def forwarding(self, port):
        require(not self.windows_listener(port), "windows-native-port-already-in-use")
        policy = json_value(self.remote("scaleway-mac", "mac-policy", port=port))
        require(policy.get("policy", {}).get("gatewayports") in ("no", "clientspecified"),
                "remote-loopback-policy-unproved")
        before = json_value(self.remote("scaleway-mac", "mac-listener", port=port))
        require(before.get("listeners") == [], "mac-native-port-already-in-use")
        for alias, option, label in (
                ("development-server", "-L127.0.0.1:%d:127.0.0.1:%d" % (port, port), "google-local-forward"),
                ("scaleway-mac", "-R127.0.0.1:%d:127.0.0.1:%d" % (port, port), "mac-remote-forward")):
            child = OwnedChild([self.ssh, *self.options, "-N", "-n", option, alias],
                               label, self.processes)
            self.opened.append(child)
            # No TCP readiness connection is opened here. It would not attest the native endpoint.
            end = time.monotonic() + self.remaining(10)
            observed = None
            while time.monotonic() < end:
                require(child.alive(), "forward-bind-failed")
                observed = (self.windows_listener(port) if alias == "development-server" else
                            json_value(self.remote(alias, "mac-listener", port=port))["listeners"])
                if observed:
                    break
                time.sleep(0.2)
            require(child.alive() and observed, "owned-forward-listener-not-observed")
            if alias == "development-server":
                require(len(observed) == 1 and observed[0]["LocalAddress"] == "127.0.0.1" and
                        observed[0]["LocalPort"] == port and observed[0]["OwningProcess"] == child.p.pid,
                        "windows-forward-owner-or-address")
            else:
                require(len(observed) == 1 and observed[0]["address"] == "127.0.0.1:%d" % port,
                        "mac-forward-address")
        return {"port": port, "samePort": True, "literalLoopbackOnly": True,
                "policy": policy, "macListener": observed,
                "destinationAcceptance": "only original native/Swift nonce-bound HTTP can establish it"}

    def run_mac(self, handshake_pin):
        d = self.a["darwin"]
        h = self.a["hosts"]["scaleway-mac"]
        shim = d["shim"]
        loader = ("import hashlib,os,stat,sys;"
                  "p=sys.argv[1];b=open(p,'rb').read();s=os.lstat(p);"
                  "assert stat.S_ISREG(s.st_mode) and not stat.S_ISLNK(s.st_mode);"
                  "assert s.st_uid==os.geteuid() and s.st_mode&18==0;"
                  "assert len(b)==int(sys.argv[2]) and hashlib.sha256(b).hexdigest()==sys.argv[3];"
                  "sys.argv=[p]+sys.argv[4:];exec(compile(b,p,'exec'),{'__name__':'__main__','__file__':p})")
        command = [h["python"], "-I", "-c", loader, shim["path"], str(shim["bytes"]), shim["sha256"],
                   "--admission", d["runtimeAdmission"]["path"],
                   "--admission-sha256", d["runtimeAdmission"]["sha256"],
                   "--handshake-sha256", handshake_pin["sha256"],
                   "--native-deadline-utc", self.a["nativeDeadlineUTC"]]
        child = OwnedChild([self.ssh, *self.options, "scaleway-mac", shlex.join(command)],
                           "darwin-precompiled-runtime", self.processes, lease=True)
        self.mac_child = child
        end = time.monotonic() + self.remaining(d["runtimeTimeoutSeconds"])
        try:
            while child.alive() and time.monotonic() < end:
                require(all(x.alive() for x in self.opened), "forward-lost-during-original-runtime")
                time.sleep(0.1)
            if child.alive():
                child.timed_out = True
                # First EOF, so the remote shim can join its ORIGINAL owned group.
                child.stop(lease_grace=min(125, max(0, self.end - time.time())))
            raw = child.finish(0, expect_success=False)
            receipt = json_value(raw)
            require(receipt.get("contract") == "pinkha-complete-darwin-runtime-v1" and
                    receipt.get("sourceCommit") == SWIFT and
                    receipt.get("handshakeSHA256") == handshake_pin["sha256"] and
                    receipt.get("ownedGroupGone") is True, "darwin-original-owner-drain-unproved")
            return receipt, child.p.returncode == 0 and not child.timed_out and not child.actions
        finally:
            if child.alive():
                child.stop(lease_grace=min(125, max(0, self.end - time.time())))

    def stop_all(self, port):
        # The remote original owner is joined before dropping either route.
        errors = []
        self.closing = True
        child = getattr(self, "mac_child", None)
        if child is not None and child.alive():
            try:
                child.stop(lease_grace=min(125, max(0, self.end - time.time())))
            except BaseException:
                errors.append("darwin-owner-drain-unconfirmed")
        for owned in reversed(self.opened):
            try:
                owned.stop()
            except BaseException:
                errors.append("owned-forward-drain-unconfirmed")
        if port is not None and time.time() < self.end:
            try:
                until = time.monotonic() + self.remaining(8)
                absent = False
                while time.monotonic() < until:
                    local = self.windows_listener(port)
                    remote = json_value(self.remote("scaleway-mac", "mac-listener", port=port))["listeners"]
                    if not local and not remote:
                        absent = True
                        break
                    time.sleep(0.2)
                require(absent, "owned-forward-listener-remains")
            except BaseException:
                errors.append("post-drain-listener-absence-unconfirmed")
        elif port is not None:
            errors.append("post-drain-metadata-deadline-unavailable")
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


def actual_windows_user():
    require(os.name == "nt", "windows-platform-required")
    advapi = ctypes.WinDLL("advapi32", use_last_error=True)
    advapi.GetUserNameW.argtypes = [wintypes.LPWSTR, ctypes.POINTER(wintypes.DWORD)]
    advapi.GetUserNameW.restype = wintypes.BOOL
    value, count = ctypes.create_unicode_buffer(1024), wintypes.DWORD(1024)
    require(advapi.GetUserNameW(value, ctypes.byref(count)), "actual-windows-user-unavailable")
    return value.value


def verify_exact_r7_processes(final_raw, build_raw, metadata_raw):
    """Validate only the immutable R7 serialized DATA; this grants no authority."""
    for raw, count, digest in (
        (final_raw, 54365, "a834af402fd49af83b16ede8981b6c102ed12fa8a653b08322a8faf5b8350c09"),
        (build_raw, 24705, "35d0656ba217e1a22d6e25107afa4add1b29a5c8abe4a74d89020c1bf88f7530"),
        (metadata_raw, 6874, "ae2251acbe95858c7ad003560c1511c61d2edf28a6eb78bc7da9f788440dd61c"),
    ):
        require(type(raw) is bytes and len(raw) == count and sha(raw) == digest,
                "exact-r7-serialized-receipt-required")
    final, build, metadata = (json.loads(raw) for raw in (final_raw, build_raw, metadata_raw))
    require(final["state"] == "FAIL_RETAINED_NO_RETRY" and
            final["runnerSHA256"] == "c4d8aab626e040ffd4b35c21fc65677b9fb781bf0f842a5314280c1c44a49c23" and
            final["sourceCommit"] == "6843cf2a012940d9048c97e52dbc99b5640eb812" and
            final["processReceiptErrors"] == [
                {"type": "RuntimeError", "message": "original-process-receipt-changed"},
                {"type": "RuntimeError", "message": "original-process-receipt-changed"}] and
            not any(k in final for k in ("failure", "finalObservationError",
                                          "stateBeforeFinalObservationRefusal")),
            "only-exact-r7-retained-serialization-failure")
    require(final["build"] == build and final["binPath"] == metadata,
            "complete-original-process-json-equality-required")
    for process, digest in (
        (build, "8f0c032d4f1a424d3d32bf092179c1aff8b2228f794357ba092d0aef89c1fb51"),
        (metadata, "3121d19cc8863262de43d147c57ebc8813e0af98636577f8810da9cbeee0b866"),
    ):
        canonical = (json.dumps(process, ensure_ascii=False, sort_keys=True,
                                separators=(",", ":"), allow_nan=False) + "\n").encode()
        require(sha(canonical) == digest, "complete-r7-process-canonical-digest")
        require(process["exitCode"] == 0 and process["ownedGroupGone"] is True and
                process["timedOut"] is False and not process["termination"] and
                process["executionError"] is None and not process["executionErrors"] and
                process["resources"], "exact-r7-process-or-drain-refused")
    require(final["buildCommands"] == final["binPathCommands"] == 1 and
            final["resolverInvocations"] == final["testProcessInvocations"] ==
            final["nativeRuntimeInvocations"] == 0 and
            all(final[k] is False for k in ("runtimeQualified", "keyboardActivated",
                                            "uiAcceptance", "protectedIdentityAccepted")),
            "exact-r7-compile-only-accounting-required")
    return final, build, metadata


def require_exact_r7_root(root, artifact, artifact_pin):
    """A separate root receipt is mandatory; no FAIL result qualifies itself."""
    require(set(root) == {"contract", "state", "sourceCommit", "artifactManifest",
                          "actualCompileResult", "actualBinPathResult", "actualFinalResult",
                          "receiptSerializationException"} and
            root["contract"] == "pinkha-complete-darwin-compile-root-qualification-v2" and
            root["state"] == "QUALIFIED_EXACT_R7_COMPILE_ONLY_WRAPPER_FAILURE_RETAINED" and
            root["sourceCommit"] == "6843cf2a012940d9048c97e52dbc99b5640eb812" and
            root["artifactManifest"] == artifact_pin and
            root["actualCompileResult"] == artifact["compileResult"] and
            root["actualBinPathResult"] == artifact["binPathResult"] and
            root["actualFinalResult"]["bytes"] == 54365 and
            root["actualFinalResult"]["sha256"] ==
                "a834af402fd49af83b16ede8981b6c102ed12fa8a653b08322a8faf5b8350c09",
            "separate-exact-r7-root-compile-qualification-required")
    require(root["receiptSerializationException"] == R7_SERIALIZATION_EXCEPTION,
            "closed-root-r7-serialization-provenance-required")


def load(path, expected):
    raw = Path(path).read_bytes()
    require(0 < len(raw) <= MAX_META and sha(raw) == expected, "root-admission-pin")
    a = json_value(raw)
    require(set(a) == {"contract", "state", "selfSHA256", "deadlineUTC", "nativeDeadlineUTC",
                       "nativeGateInputSHA256", "ownerCoordinationReceipt", "windows", "hosts",
                       "darwin", "nativeCompileQualification", "nativeBinary"}, "closed-relay-admission")
    require(a["contract"] == "pinkha-complete-two-hop-relay-admission-v1" and
            a["state"] == "ADMITTED_RUNTIME_ONCE", "root-runtime-admission-required")
    require(os.name == "nt" and sys.implementation.name == "cpython" and actual_windows_user() == "DAVID",
            "existing-normal-windows-owner-required")
    require(sha(Path(__file__).read_bytes()) == a["selfSHA256"], "controller-source-changed")
    require(set(a["hosts"]) == {"development-server", "scaleway-mac"}, "existing-aliases-only")
    require(re.fullmatch(r"[0-9a-f]{64}", a["nativeGateInputSHA256"]) is not None, "native-input-hash")
    now = time.time()
    end = datetime.fromisoformat(a["deadlineUTC"]).timestamp()
    native_end = datetime.fromisoformat(a["nativeDeadlineUTC"]).timestamp()
    require(now < native_end <= now + 360 and native_end <= end <= now + 3600,
            "original-native-and-outer-deadlines-required")
    read_pin(a["ownerCoordinationReceipt"], MAX_META)
    for name in ("python", "ssh", "powershell"):
        read_pin(a["windows"][name])
    require(Path(sys.executable).resolve() == Path(a["windows"]["python"]["path"]).resolve(),
            "existing-python-runtime-pin")
    native_raw = read_pin(a["nativeCompileQualification"], MAX_META)
    native = json_value(native_raw)
    binary = a["nativeBinary"]
    require(isinstance(binary, dict) and set(binary) == {"path", "bytes", "sha256"} and
            isinstance(binary["path"], str) and binary["path"].startswith("/") and
            type(binary["bytes"]) is int and binary["bytes"] > 0 and
            re.fullmatch(r"[0-9a-f]{64}", binary["sha256"]) is not None,
            "new-actual-native-binary-pin-required")
    require(native["state"] == "QUALIFIED_COMPILE_ONLY_NOT_EXECUTED" and native["sourceCommit"] == NATIVE and
            all(native["binary"].get(k) == binary[k] for k in ("path", "bytes", "sha256")),
            "actual-cumulative-native-compile-prerequisite")
    d = a["darwin"]
    require(set(d) == {"shim", "runtimeAdmission", "runtimeAdmissionCopy", "runtimeTimeoutSeconds",
                      "artifactManifestCopy", "rootCompileQualificationCopy", "finalPrecompileResultCopy",
                      "compileResultCopy", "binPathResultCopy"},
            "closed-precompiled-darwin-join")
    runtime_raw = read_pin(d["runtimeAdmissionCopy"], MAX_META)
    require(sha(runtime_raw) == d["runtimeAdmission"]["sha256"] and
            len(runtime_raw) == d["runtimeAdmission"]["bytes"], "same-darwin-runtime-admission")
    runtime = json_value(runtime_raw)
    artifact_raw = read_pin(d["artifactManifestCopy"], MAX_META)
    qualifier_raw = read_pin(d["rootCompileQualificationCopy"], MAX_META)
    require(sha(artifact_raw) == runtime["artifactManifest"]["sha256"] and
            len(artifact_raw) == runtime["artifactManifest"]["bytes"] and
            sha(qualifier_raw) == runtime["rootCompileQualification"]["sha256"],
            "precompiled-artifact-and-root-pins")
    artifact, qualifier = json_value(artifact_raw), json_value(qualifier_raw)
    require(runtime["state"] == "ADMITTED_RUNTIME_ONCE" and runtime["sourceCommit"] == SWIFT and
            runtime["nativeSourceCommit"] == NATIVE and
            runtime["nativeGateInputSHA256"] == a["nativeGateInputSHA256"] and
            datetime.fromisoformat(runtime["reservation"]["deadlineUTC"]).timestamp() <= native_end,
            "same-precompiled-runtime-scope")
    require(artifact["state"] == "COMPILED_ONLY_REQUIRES_SEPARATE_ROOT_QUALIFICATION" and
            artifact["sourceCommit"] == SWIFT and artifact["rootCompileQualification"] is None,
            "actual-precompile-required-before-native-window")
    # The frozen R6 ordinary-PASS route remains unchanged. This successor uses
    # only root's exact R7 serialization qualification and retains the FAIL.
    require_exact_r7_root(qualifier, artifact, runtime["artifactManifest"])
    final_raw = read_pin(d["finalPrecompileResultCopy"], 8 << 20)
    require(len(final_raw) == qualifier["actualFinalResult"]["bytes"] and
            sha(final_raw) == qualifier["actualFinalResult"]["sha256"],
            "same-final-overall-precompile-result-required")
    build_raw = read_pin(d["compileResultCopy"], 8 << 20)
    metadata_raw = read_pin(d["binPathResultCopy"], 8 << 20)
    for raw_process, original_pin in ((build_raw, artifact["compileResult"]),
                                      (metadata_raw, artifact["binPathResult"])):
        require(len(raw_process) == original_pin["bytes"] and sha(raw_process) == original_pin["sha256"],
                "same-complete-original-r7-process-copy-required")
    final, build, metadata = verify_exact_r7_processes(final_raw, build_raw, metadata_raw)
    require(final["contract"] == "pinkha-complete-status-swift-precompile-result-v1" and
            final["sourceCommit"] == SWIFT and final["sourceTree"] == artifact["sourceTree"] and
            final["artifactManifest"] == runtime["artifactManifest"] and
            final["admissionSHA256"] == artifact["producerInput"]["sha256"] and
            final["sourceManifestSHA256"] == artifact["sourceManifestSHA256"] and
            final["sourceArchiveSHA256"] == artifact["sourceArchiveSHA256"] and
            final["buildCommands"] == final["binPathCommands"] == 1 and
            final["resolverInvocations"] == final["testProcessInvocations"] ==
            final["nativeRuntimeInvocations"] == 0 and
            all(final[k] is False for k in ("runtimeQualified", "keyboardActivated",
                                            "uiAcceptance", "protectedIdentityAccepted")),
            "final-overall-precompile-not-qualified")
    for process in (build, metadata):
        require(process["exitCode"] == 0 and process["ownedGroupGone"] is True and
                process["timedOut"] is False and not process["termination"] and
                process["executionError"] is None and not process["executionErrors"],
                "final-precompile-process-or-drain-refused")
    require(final["resourcesAfter"]["ownedDiskBudget"]["state"] == "WITHIN_ADMITTED_BOUNDS",
            "final-precompile-resource-refusal")
    require(a["darwin"]["runtimeTimeoutSeconds"] > 0 and a["darwin"]["runtimeTimeoutSeconds"] <= 180,
            "finite-precompiled-runtime-window")
    return a, sha(raw)


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--admission", required=True)
    p.add_argument("--admission-sha256", required=True)
    args = p.parse_args()
    a, input_hash = load(args.admission, args.admission_sha256)
    evidence = Path(a["windows"]["evidenceDirectory"])
    require(evidence.is_absolute() and evidence.parent.resolve() == evidence.parent and
            not evidence.exists(), "fresh-owned-metadata-directory")
    evidence.mkdir()  # Public metadata only; no POSIX-mode claim on Windows.
    relay = Relay(a)
    result = {"contract": CONTRACT, "state": "RUNNING", "admissionSHA256": input_hash,
              "nativeSourceCommit": NATIVE, "swiftSourceCommit": SWIFT,
              "nativeGateInputSHA256": a["nativeGateInputSHA256"],
              "runtimeQualified": False, "keyboardActivated": False, "productionActivation": False,
              "privateBodiesWrittenOnWindows": False, "pairedQualification": False}
    port = None
    try:
        for alias in ("development-server", "scaleway-mac"):
            relay.effective_alias(alias)
        mac_meta = relay.metadata("scaleway-mac")
        require(all(not x["exists"] for x in mac_meta["roles"].values()), "fresh-darwin-private-roles")
        end = time.monotonic() + relay.remaining(45)
        pin = None
        while time.monotonic() < end:
            info = relay.metadata("development-server")["roles"]
            require(not info["swiftResult"]["exists"], "fresh-native-result-required")
            if info["handshake"].get("ready"):
                pin = {k: info["handshake"][k] for k in ("bytes", "sha256")}
                break
            time.sleep(0.2)
        require(pin is not None, "original-native-handshake-not-ready")
        raw = relay.remote("development-server", "read", "handshake", pin=pin)
        require(len(raw) == pin["bytes"] and sha(raw) == pin["sha256"], "binary-handshake-integrity")
        h, port = validate_handshake(raw, a)
        result["handshake"] = pin  # Hash/length only, no private body or control path.
        result["forwarding"] = relay.forwarding(port)
        copied = json_value(relay.remote("scaleway-mac", "put", "handshake", raw, pin))
        require(copied.get("sha256") == pin["sha256"] and copied.get("destinationRehashed") is True,
                "darwin-handshake-byte-custody")
        actual_mac, mac_success = relay.run_mac(pin)
        result["darwin"] = actual_mac
        # Copy a genuine completed or failed Swift result only; never manufacture a failure ACK.
        m = relay.metadata("scaleway-mac")["roles"]["swiftResult"]
        require(m.get("ready"), "original-swift-result-not-published")
        result_pin = {k: m[k] for k in ("bytes", "sha256")}
        swift_raw = relay.remote("scaleway-mac", "read", "swiftResult", pin=result_pin)
        swift = json_value(swift_raw)
        require(swift.get("protocol") == PROTOCOL and swift.get("nonce") == h["nonce"] and
                swift.get("handshakeSHA256") == pin["sha256"] and
                swift.get("nativeSourceCommit") == NATIVE and
                swift.get("gateInputSHA256") == a["nativeGateInputSHA256"] and
                swift.get("productionActivation") is False, "original-swift-result-correlation")
        copied = json_value(relay.remote("development-server", "put", "swiftResult", swift_raw, result_pin))
        require(copied.get("sha256") == result_pin["sha256"], "native-result-byte-custody")
        result["swiftResult"] = result_pin
        require(mac_success and swift.get("completed") is True and
                actual_mac.get("state") == "PASS_PRECOMPILED_SWIFT_ONLY", "actual-swift-gate-failed")
        for alias in ("development-server", "scaleway-mac"):
            relay.effective_alias(alias)
        result["state"] = "RELAY_COMPLETED_AWAITING_NATIVE_OWNER_TERMINAL"
    except BaseException as error:
        result["state"] = "FAILED_RETAINED"
        result["failureType"] = type(error).__name__
        result["failureCode"] = str(error) if isinstance(error, Refused) else "relay-refused"
    finally:
        result["drainErrors"] = relay.stop_all(port)
        if result["drainErrors"]:
            result["state"] = "FAILED_RETAINED"
        result["processes"] = relay.processes
        result["aliases"] = relay.alias_metadata
        result["endedUTC"] = datetime.now(timezone.utc).isoformat()
        result["scope"] = ("Transport/copy evidence only. Root must separately join the actual native "
                           "selector exit, original process drain and public proof; no paired qualification here.")
        publish(evidence / "relay-result.json", result)
    return 0 if result["state"] == "RELAY_COMPLETED_AWAITING_NATIVE_OWNER_TERMINAL" else 1


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except Refused as error:
        sys.stderr.write(json.dumps({"contract": CONTRACT, "state": "REFUSED",
                                     "code": str(error)}) + "\n")
        raise SystemExit(1)
    except Exception:
        sys.stderr.write(json.dumps({"contract": CONTRACT, "state": "REFUSED",
                                     "code": "relay-preflight-refused"}) + "\n")
        raise SystemExit(1)
