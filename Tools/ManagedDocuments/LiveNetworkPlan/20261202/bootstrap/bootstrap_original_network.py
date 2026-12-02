#!/usr/bin/env python3
"""Source-only original-service bootstrap; execution requires separate review.

No imports start a service, create a key, modify a database or write a file.
The two mutating stages are explicit, one-shot, and refuse prior failed state.
"""
from __future__ import annotations

import argparse
import base64
import datetime
import fcntl
import hashlib
import importlib.util
import json
import os
import pathlib
import pwd
import re
import secrets
import shutil
import signal
import stat
import subprocess
import sys
import time

HERE = pathlib.Path(__file__).resolve().parent
ROOT = pathlib.Path("/mnt/development/projects/pro02-managed-network-live-runtime-20261202")
BUILD = pathlib.Path("/mnt/development/projects/pro02-managed-network-services-20261202")
PLAN_HOME = pathlib.Path("/mnt/development/projects/pro02-managed-network-infra-plan-20261202/Tools/ManagedDocuments/LiveNetworkPlan/20261202")
PRIVATE = ROOT / "private"
EVIDENCE = ROOT / "evidence"
STATE = ROOT / "state.json"
INPUTS = HERE / "source-inputs.json"
DAEMON_ORDER = ("coordinator", "consensus", "tree-1", "tree-2", "tree-3")
STOP_ORDER = ("tree-3", "tree-2", "tree-1", "consensus", "coordinator", "mongo")
ROLE_PORTS = {
    "tree-1": {"tcp": (4430, 18401, 19401), "udp": (5430,)},
    "tree-2": {"tcp": (4431, 18402, 19402), "udp": (5431,)},
    "tree-3": {"tcp": (4432, 18403, 19403), "udp": (5432,)},
    "coordinator": {"tcp": (4830, 19404), "udp": (5830,)},
    "consensus": {"tcp": (4530, 19405), "udp": (5530,)},
    "mongo": {"tcp": (27017,), "udp": ()},
}
ENV_NAMES = (
    "PINKHA_MANAGED_ACL_CLIENT_CONFIG",
    "PINKHA_MANAGED_ACL_CLIENT_CONFIG_SHA256",
    "PINKHA_MANAGED_ACL_DEPLOYMENT_RECEIPT",
    "PINKHA_MANAGED_ACL_DEPLOYMENT_RECEIPT_SHA256",
    "PINKHA_MANAGED_ACL_EVIDENCE_DIR",
)
# Constant public stage labels from the reviewed helper. Unknown JSON fields,
# stages, duplicate keys and arbitrary error messages are never persisted.
PROBE_FAILURE_STAGES = frozenset({
    "credential-scope", "fresh-confapply-receipt", "helper-invocation",
    "json-shape", "json-trailing", "mongo-abort",
    "mongo-abort-readback", "mongo-admin-auth", "mongo-admin-connect",
    "mongo-admin-primary", "mongo-cancelled", "mongo-change-stream-decode",
    "mongo-change-stream-next", "mongo-change-stream-open", "mongo-change-stream-timeout",
    "mongo-change-stream-write", "mongo-cross-db-read-not-denied", "mongo-cross-db-write-not-denied",
    "mongo-exact-committed-readback", "mongo-first-admin", "mongo-fresh-connect",
    "mongo-fresh-replica-init", "mongo-majority-commit", "mongo-negative-connect",
    "mongo-primary-timeout", "mongo-probe-auth", "mongo-probe-collection",
    "mongo-probe-session", "mongo-rs-scope", "mongo-rs-status",
    "mongo-scoped-user", "mongo-service-auth", "mongo-unauth-read-not-denied",
    "mongo-unauth-write-not-denied", "mongo-user-roles", "mongo-user-scope",
    "mongo-user-scope-read", "network-serialize", "new-private-output",
    "original-component-panic", "original-coordinator-served-rpc", "original-generated-role",
    "original-generator-contract", "original-loopback-ring", "original-network-identity",
    "original-peer-identity-mismatch", "original-peer-key-decode", "original-read-client-close",
    "original-read-client-start", "original-ring-shape", "original-service-config-contract",
    "original-signing-key-decode", "original-yaml-shape", "private-file-bound",
    "private-file-identity", "private-file-owner", "private-open",
    "private-output-directory", "private-output-owner", "private-output-path",
    "private-output-root", "private-output-sync", "private-output-write",
    "private-path", "probe-duplicates-service", "probe-original-authority",
    "served-confapply-assignment-mismatch", "served-original-yaml", "served-ring-mismatch",
    "stdin-bound", "unclassified", "unknown-action", "yaml-trailing",
})


class Refused(Exception):
    pass


def require(value, code):
    if not value:
        raise Refused(code)


def utc():
    return datetime.datetime.now(datetime.timezone.utc).isoformat()


def sha(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for b in iter(lambda: f.read(1024 * 1024), b""):
            h.update(b)
    return h.hexdigest()


def body_sha(body):
    return hashlib.sha256(body).hexdigest()


def read_json(path, maximum=2 * 1024 * 1024):
    b = pathlib.Path(path).read_bytes()
    require(len(b) <= maximum, "json-bound")
    return json.loads(b)


def private_path(path, directory=False):
    path = pathlib.Path(path)
    require(path.is_absolute() and path == pathlib.Path(os.path.normpath(path)), "private-path")
    require(path == ROOT or ROOT in path.parents, "private-path-root")
    for p in (path, *path.parents):
        st = p.lstat()
        require(not stat.S_ISLNK(st.st_mode), "private-symlink")
        require(st.st_uid == os.getuid() and st.st_mode & 0o077 == 0, "private-owner-mode")
        if p == path:
            require(stat.S_ISDIR(st.st_mode) if directory else stat.S_ISREG(st.st_mode), "private-kind")
        if p == ROOT:
            break
    return path


def write_json(path, value, replace=False):
    path = pathlib.Path(path)
    private_path(path.parent, directory=True)
    data = (json.dumps(value, ensure_ascii=True, sort_keys=True, indent=2) + "\n").encode()
    if replace:
        tmp = path.with_name(path.name + ".next")
        require(not tmp.exists(), "retained-partial-output")
        target = tmp
    else:
        target = path
    fd = os.open(target, os.O_CREAT | os.O_EXCL | os.O_WRONLY | os.O_NOFOLLOW, 0o600)
    with os.fdopen(fd, "wb") as f:
        f.write(data)
        f.flush()
        os.fsync(f.fileno())
    if replace:
        os.replace(target, path)
    parent = os.open(path.parent, os.O_DIRECTORY)
    try:
        os.fsync(parent)
    finally:
        os.close(parent)


def state_read():
    private_path(STATE)
    return read_json(STATE)


def state_write(state, **updates):
    old = state_read()
    old.update(updates, state=state, updatedUTC=utc())
    write_json(STATE, old, replace=True)
    return old


def clean_env():
    # No credentials, policy selection, global config, proxy, profiler, or
    # replacement HOME is inherited or introduced.
    return {"PATH": "/usr/bin:/bin", "LANG": "C.UTF-8", "TZ": "UTC", "GOMAXPROCS": "2"}


def user_preflight():
    require(os.geteuid() != 0 and pwd.getpwuid(os.geteuid()).pw_name == "ubuntu", "requires-existing-ubuntu")
    require(sys.platform == "linux", "requires-original-linux-host")
    require(hasattr(os, "pidfd_open") and hasattr(signal, "pidfd_send_signal"), "requires-owned-pidfd-stop")
    require(ROOT.parent.is_dir() and not ROOT.parent.is_symlink(), "runtime-parent-missing")
    require(os.access(ROOT.parent, os.W_OK | os.X_OK), "runtime-parent-not-writable")
    for p in ROOT.parents:
        require(not p.is_symlink(), "runtime-ancestor-symlink")
        require(p.stat().st_mode & 0o002 == 0, "runtime-ancestor-world-writable")


def memory_available():
    values = dict(line.split(":", 1) for line in pathlib.Path("/proc/meminfo").read_text().splitlines())
    return int(values["MemAvailable"].strip().split()[0]) * 1024


def socket_rows():
    out = []
    for protocol in ("tcp", "tcp6", "udp", "udp6"):
        for line in pathlib.Path("/proc/net", protocol).read_text().splitlines()[1:]:
            cols = line.split()
            address, hex_port = cols[1].split(":")
            # TCP needs LISTEN. UDP has no TCP-like LISTEN state; configured
            # fixed server ports are joined to process-owned inodes below.
            if protocol.startswith("tcp") and cols[3] != "0A":
                continue
            out.append({"protocol": protocol, "address": address, "port": int(hex_port, 16), "inode": cols[9]})
    return out


def intended_ports_free(except_roles=()):
    expected = {p for r, ps in ROLE_PORTS.items() if r not in except_roles for ports in ps.values() for p in ports}
    require(not any(r["port"] in expected for r in socket_rows()), "intended-port-already-owned")


def executable_check(path, expected_sha, size=None):
    p = pathlib.Path(path)
    st = p.lstat()
    require(stat.S_ISREG(st.st_mode) and not p.is_symlink(), "executable-kind")
    require(st.st_uid == os.getuid() and not st.st_mode & 0o022 and st.st_mode & 0o100, "executable-owner-mode")
    require(size is None or st.st_size == size, "executable-size")
    require(sha(p) == expected_sha, "executable-digest")
    with p.open("rb") as f:
        header = f.read(64)
    require(header[:6] == b"\x7fELF\x02\x01" and int.from_bytes(header[18:20], "little") == 62, "executable-platform")


def source_product_executable_check(path, expected_sha, size):
    # Read-only intake of the four exact original producer outputs. Their
    # original group-write bit is inaccessible through the private parent;
    # it is never accepted on the later runtime/helper executable path.
    p = pathlib.Path(path)
    require(p.parent == BUILD / "bin" and p.name in {
        "any-sync-node", "any-sync-coordinator", "any-sync-confapply", "any-sync-consensus",
    }, "source-product-path")
    st = p.lstat()
    require(stat.S_ISREG(st.st_mode) and not p.is_symlink(), "source-product-kind")
    require(st.st_uid == os.getuid() and not st.st_mode & 0o002 and st.st_mode & 0o100,
            "source-product-owner-mode")
    if st.st_mode & 0o020:
        parent = p.parent.lstat()
        require(stat.S_ISDIR(parent.st_mode) and not p.parent.is_symlink()
                and parent.st_uid == st.st_uid and not parent.st_mode & 0o077,
                "source-product-private-parent")
    require(st.st_size == size, "source-product-size")
    require(sha(p) == expected_sha, "source-product-digest")
    with p.open("rb") as f:
        header = f.read(64)
    require(header[:6] == b"\x7fELF\x02\x01" and int.from_bytes(header[18:20], "little") == 62,
            "source-product-platform")


def load_producer(inputs):
    producer = PLAN_HOME / "prepare_original_services.py"
    require(sha(producer) == inputs["producerSHA256"], "producer-source-drift")
    require(sha(PLAN_HOME / "runtime-plan.json") == inputs["planSHA256"], "original-plan-drift")
    require(sha(PLAN_HOME / "source-witnesses.json") == inputs["witnessSHA256"], "original-witness-drift")
    spec = importlib.util.spec_from_file_location("pro02_reviewed_original_producer", producer)
    module = importlib.util.module_from_spec(spec)
    old_bytecode = sys.dont_write_bytecode
    try:
        sys.dont_write_bytecode = True
        spec.loader.exec_module(module)
    finally:
        sys.dont_write_bytecode = old_bytecode
    return module


def source_and_binaries(inputs):
    result_path = BUILD / "evidence/result-build-online.json"
    require(sha(result_path) == inputs["buildReceiptSHA256"], "binary-receipt-drift")
    receipt = read_json(result_path)
    require(receipt["status"] == "ORIGINAL_SERVICES_BUILD_PASS_NOT_RUNTIME_ACCEPTED", "binary-build-not-qualified")
    require(receipt["sourceBefore"] == receipt["sourceAfter"], "producer-source-changed")
    require(receipt["daemonInvocations"] == receipt["keyGenerationInvocations"] == receipt["bootstrapInvocations"] == 0, "producer-scope")
    producer = load_producer(inputs)
    require(sha(producer.GO) == inputs["goSHA256"], "original-toolchain-drift")
    current = producer.source_state()  # Original read-only body/mode+16-lock verifier.
    require(current == receipt["sourceAfter"], "source-closure-drift")
    require(sha(producer.WORK) == receipt["workspaceSHA256"], "workspace-drift")
    require(sha(str(producer.WORK) + ".sum") == receipt["workspaceSumSHA256"], "workspace-sum-drift")
    for product in receipt["products"]:
        expected = inputs["binaries"][product["role"]]
        require(product["binarySHA256"] == expected["sha256"] and product["binaryBytes"] == expected["bytes"], "product-manifest")
        source_product_executable_check(product["binary"], expected["sha256"], expected["bytes"])
        for evidence in ("build", "versionM", "ldd"):
            r = product[evidence]
            require(r["exitCode"] == 0 and sha(r["log"]) == r["logSHA256"], "original-product-evidence")
        require(product["workspaceSHA256"] == receipt["workspaceSHA256"], "product-module-graph")
    require({p["role"] for p in receipt["products"]} == {"node", "coordinator", "confapply", "consensus"}, "product-membership")
    for role in ("mongo", "mongosh", "anyconf"):
        r = read_json(BUILD / "evidence" / ("archive-" + role + ".json"))
        expected = inputs["binaries"][role]
        require(r["binarySHA256"] == expected["sha256"] and r["archiveSHA256"] == inputs["archives"][role], "archive-manifest")
        require(sha(r["archive"]) == r["archiveSHA256"], "archive-body")
        require(sha(r["ldd"]["log"]) == r["ldd"]["logSHA256"], "archive-runtime-dependency-log")
        ldd = pathlib.Path(r["ldd"]["log"]).read_text()
        require(len(ldd) <= 65536 and "not found" not in ldd and
                (r["ldd"]["exitCode"] == 0 or r["ldd"]["exitCode"] == 1 and
                 ("not a dynamic executable" in ldd or "statically linked" in ldd)), "archive-runtime-dependencies")
        executable_check(r["binary"], expected["sha256"], expected["bytes"])
    return receipt, current


def helper_check(args, inputs, receipt):
    require(args.probe and args.probe_receipt and args.probe_receipt_sha256, "separate-reviewed-helper-build-required")
    require(re.fullmatch("[0-9a-f]{64}", args.probe_receipt_sha256), "helper-receipt-hash")
    require(sha(args.probe_receipt) == args.probe_receipt_sha256, "helper-receipt-body")
    r = read_json(args.probe_receipt)
    require(r["contract"] == "pinkha-live-bootstrap-helper-build-v1" and r["state"] == "built_not_runtime_qualified", "helper-build-contract")
    require(r["sourceSHA256"] == sha(HERE / "bootstrap_probe.go"), "helper-source")
    require(r["workspaceSHA256"] == receipt["workspaceSHA256"] and r["workspaceSumSHA256"] == receipt["workspaceSumSHA256"], "helper-workspace")
    require(r["originalSourceState"] == receipt["sourceAfter"], "helper-original-source-state")
    require(r["goBinarySHA256"] == inputs["goSHA256"] and r["buildExitCode"] == 0, "helper-compiler")
    require(r["binary"] == str(pathlib.Path(args.probe).resolve()), "helper-binary-path")
    executable_check(args.probe, r["binarySHA256"], r["binaryBytes"])
    for key in ("buildLog", "versionM", "ldd"):
        item = r[key]
        require(sha(item["path"]) == item["sha256"], "helper-evidence-body")
        require(item["exitCode"] == 0 or key == "ldd" and item["exitCode"] == 1, "helper-evidence-exit")
    ldd = pathlib.Path(r["ldd"]["path"]).read_text()
    require(len(ldd) <= 65536 and "not found" not in ldd and
            (r["ldd"]["exitCode"] == 0 or "not a dynamic executable" in ldd or "statically linked" in ldd),
            "helper-runtime-dependencies")
    return r


def preflight(args, needs_helper=True):
    user_preflight()
    inputs = read_json(INPUTS)
    receipt, closure = source_and_binaries(inputs)
    helper = helper_check(args, inputs, receipt) if needs_helper else None
    require(shutil.disk_usage(ROOT.parent).free >= 6 * 1024**3, "disk-budget")
    require(memory_available() >= 4 * 1024**3, "memory-budget")
    return inputs, receipt, closure, helper


def probe_failure_envelope(output):
    if not output or len(output) > 4096:
        return None

    def unique_object(pairs):
        keys = [key for key, _ in pairs]
        if len(keys) != len(set(keys)):
            raise ValueError("duplicate-helper-field")
        return dict(pairs)

    try:
        value = json.loads(output.decode("utf-8"), object_pairs_hook=unique_object)
    except (UnicodeError, ValueError):
        return None
    if not isinstance(value, dict):
        return None
    fields = {"contract", "state", "stage"}
    if set(value) not in (fields, fields | {"nativeCode"}):
        return None
    stage = value.get("stage")
    if (value.get("contract") != "pinkha-bootstrap-probe-result-v1"
            or value.get("state") != "failed" or not isinstance(stage, str)
            or stage not in PROBE_FAILURE_STAGES):
        return None
    result = {"contract": "pinkha-bootstrap-probe-result-v1", "state": "failed", "stage": stage}
    if "nativeCode" in value:
        code = value["nativeCode"]
        if type(code) is not int or not -(2**31) <= code < 2**31:
            return None
        result["nativeCode"] = code
    elif stage != "original-component-panic":
        return None
    return result


def command_result(name, argv, *, cwd=ROOT, stdin=None, timeout=60, helper_failure=False):
    # Captured bytes remain only in this process. No arbitrary output or error
    # message is logged, including private URI errors from original binaries.
    p = subprocess.Popen(argv, cwd=cwd, env=clean_env(), stdin=subprocess.PIPE if stdin is not None else subprocess.DEVNULL,
                         stdout=subprocess.PIPE, stderr=subprocess.PIPE)
    started = utc()
    timed_out = False
    try:
        out, err = p.communicate(stdin, timeout=timeout)
    except subprocess.TimeoutExpired:
        timed_out = True
        # This PID is our exact still-live child, not a process-name match.
        p.terminate()
        try:
            out, err = p.communicate(timeout=10)
        except subprocess.TimeoutExpired:
            write_json(EVIDENCE / (name + "-timeout.json"), {"state": "child_termination_pending", "pid": p.pid,
                       "startedUTC": started, "timedOut": True, "timeoutSeconds": timeout, "terminationGraceSeconds": 10})
            raise Refused("owned-command-timeout-retained")
    require(len(out) <= 2 * 1024**2 and len(err) <= 2 * 1024**2, "command-output-bound")
    record = {"name": name, "pid": p.pid, "exitCode": p.returncode, "startedUTC": started, "finishedUTC": utc(),
              "stdoutSHA256": body_sha(out), "stdoutBytes": len(out), "stderrSHA256": body_sha(err), "stderrBytes": len(err),
              "rawOutputPersisted": False, "timedOut": timed_out, "timeoutSeconds": timeout}
    public_failure = None
    if helper_failure and (timed_out or p.returncode != 0):
        public_failure = probe_failure_envelope(out)
        record["helperFailureEnvelope"] = "retained" if public_failure is not None else "invalid_or_absent"
    write_json(EVIDENCE / (name + ".json"), record)
    if public_failure is not None:
        write_json(EVIDENCE / (name + "-public.json"), public_failure)
    # A child may handle our SIGTERM and exit zero. Its original operation still
    # exceeded the deadline and must never authorize a later bootstrap stage.
    require(not timed_out, "owned-command-timeout-retained")
    require(p.returncode == 0, "original-command-failed-" + name)
    return out


def probe(action, **fields):
    s = state_read()
    h = s["helper"]
    executable_check(ROOT / "bin/bootstrap-probe", h["binarySHA256"], h["binaryBytes"])
    result = command_result(action, [str(ROOT / "bin/bootstrap-probe")],
                            stdin=json.dumps({"action": action, **fields}).encode(), timeout=150, helper_failure=True)
    parsed = json.loads(result)
    require(parsed.get("contract") == "pinkha-bootstrap-probe-result-v1" and parsed.get("state") != "failed", "native-probe-refused")
    write_json(EVIDENCE / (action + "-public.json"), parsed)
    return parsed


def proc_identity(pid):
    proc = pathlib.Path("/proc", str(pid))
    raw = (proc / "stat").read_text()
    rest = raw[raw.rfind(")") + 2:].split()
    require(rest[0] != "Z", "owned-process-exited")
    return {"processID": pid, "processStartTicks": int(rest[19]), "uid": proc.stat().st_uid,
            "executable": os.readlink(proc / "exe"), "executableSHA256": sha(proc / "exe")}


def role_paths(role):
    s = state_read()
    key = "node" if role.startswith("tree-") else role
    item = s["inputs"]["binaries"][key]
    binary = ROOT / "bin" / item["runtimeName"]
    config = PRIVATE / ("mongo/mongod.yml" if role == "mongo" else "config/" + role + ".yml")
    return binary, config, item


def capture_private_inputs():
    expected = [*(f"generated/account{i}.yml" for i in range(5)),
                "generated/network-origin.yml", "generated/network-authority.yml", "generated/nodes.yml",
                *(f"config/{role}.yml" for role in DAEMON_ORDER), "config/network.yml",
                "mongo/credentials.json", "mongo/member.key", "mongo/mongod.yml"]
    return {name: {"sha256": sha(private_path(PRIVATE / name)), "mode": stat.S_IMODE((PRIVATE / name).stat().st_mode),
                   "bytes": (PRIVATE / name).stat().st_size} for name in expected}


def verify_private_inputs():
    s = state_read()
    require(capture_private_inputs() == s["privateInputs"], "private-inputs-drift")


def owned_process(role):
    record_path = PRIVATE / "processes" / (role + ".json")
    private_path(record_path)
    r = read_json(record_path)
    current = proc_identity(r["processID"])
    require(all(current[k] == r[k] for k in current), "owned-process-identity-changed")
    binary, config, expected = role_paths(role)
    require(current["uid"] == os.getuid() and current["executable"] == str(binary), "owned-process-owner")
    require(current["executableSHA256"] == expected["sha256"] and sha(config) == r["configSHA256"], "owned-process-input-drift")
    argv = pathlib.Path("/proc", str(r["processID"]), "cmdline").read_bytes().split(b"\0")
    expected_argv = [str(binary).encode(), b"--config" if role == "mongo" else b"-c", str(config).encode(), b""]
    require(argv == expected_argv, "owned-process-command-changed")
    return r


def process_sockets(pid):
    inodes = set()
    for f in pathlib.Path("/proc", str(pid), "fd").iterdir():
        try:
            target = os.readlink(f)
        except FileNotFoundError:
            continue
        if target.startswith("socket:["):
            inodes.add(target[8:-1])
    return [r for r in socket_rows() if r["inode"] in inodes]


def require_role_ports(role):
    r = owned_process(role)
    owned = process_sockets(r["processID"])
    expected = ROLE_PORTS[role]
    for protocol, ports in expected.items():
        for port in ports:
            matches = [s for s in owned if s["protocol"] == protocol and s["port"] == port]
            require(len(matches) == 1 and matches[0]["address"] == "0100007F", "configured-listener-not-exact-loopback")
    # Original QUIC outgoing dials may own ephemeral UDP sockets. They are
    # recorded, never mislabeled as configured public listeners. No extra TCP
    # LISTEN endpoint or unexpected fixed topology UDP port is admitted.
    require(not any(s["protocol"].startswith("tcp") and (s["protocol"] != "tcp" or s["port"] not in expected["tcp"] or s["address"] != "0100007F") for s in owned),
            "unexpected-tcp-listener")
    all_fixed_udp = {p for ps in ROLE_PORTS.values() for p in ps["udp"]}
    require(not any(s["protocol"].startswith("udp") and s["port"] in all_fixed_udp and (s["protocol"] != "udp" or s["port"] not in expected["udp"] or s["address"] != "0100007F") for s in owned),
            "unexpected-fixed-udp-listener")
    return r


def daemon(role):
    require(role in ROLE_PORTS, "unknown-daemon")
    user_preflight()
    private_path(ROOT, directory=True)
    launch = PRIVATE / "processes" / (role + ".launch.json")
    private_path(launch)
    intent = read_json(launch)
    require(intent["controllerSHA256"] == sha(__file__), "daemon-controller-drift")
    binary, config, expected = role_paths(role)
    executable_check(binary, expected["sha256"], expected["bytes"])
    require(sha(config) == intent["configSHA256"], "daemon-config-drift")
    consumed = launch.with_name(role + ".launch-consumed.json")
    require(not consumed.exists(), "daemon-launch-already-consumed")
    os.rename(launch, consumed)
    argv = [str(binary), "--config" if role == "mongo" else "-c", str(config)]
    p = subprocess.Popen(argv, cwd=ROOT, env=clean_env(), stdin=subprocess.DEVNULL, stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
    try:
        record = proc_identity(p.pid)
        record.update(role=role, configSHA256=sha(config), startedUTC=utc(), wrapperPID=os.getpid(), controllerSHA256=sha(__file__))
        write_json(PRIVATE / "processes" / (role + ".json"), record)
        log = EVIDENCE / (role + ".sanitized.jsonl")
        with log.open("x", encoding="utf-8") as f:
            count = 0
            # Only allowlisted message labels are retained. Original raw
            # diagnostics cannot leak encoded passwords, keys or private YAML.
            allowed = {"app started", "goodbye!", "quic listener started", "quic listener stopped",
                       "yamux listener started", "yamux listener stopped", "can't start app", "close error",
                       "Waiting for connections", "Shutting down"}
            for raw in iter(lambda: p.stdout.readline(65537), b""):
                count += len(raw)
                if len(raw) > 65536 or count > 64 * 1024**2:
                    entry = {"utc": utc(), "event": "original-output-retention-bound", "bytes": len(raw), "sha256": body_sha(raw)}
                else:
                    try:
                        value = json.loads(raw)
                        message = value.get("msg", value.get("message", ""))
                    except (ValueError, AttributeError):
                        # The coordinator has no Log field and retains the
                        # original development console encoder. Match a whole
                        # tab-separated message, never retain its other fields.
                        plain = re.sub(rb"\x1b\[[0-9;]*m", b"", raw).decode("utf-8", "replace")
                        fields = [x.strip() for x in plain.split("\t")]
                        message = "app started" if "INFO" in fields and "app started" in fields else ""
                    entry = {"utc": utc(), "message": message if message in allowed else "redacted-original-diagnostic",
                             "bytes": len(raw), "sha256": body_sha(raw)}
                    if message == "app started" and not (EVIDENCE / (role + ".started.json")).exists():
                        write_json(EVIDENCE / (role + ".started.json"), {"processID": p.pid, "processStartTicks": record["processStartTicks"], "utc": utc()})
                if count <= 64 * 1024**2:
                    f.write(json.dumps(entry, sort_keys=True) + "\n")
                    f.flush()
            exit_code = p.wait()
        write_json(EVIDENCE / (role + ".exit.json"), {"processID": p.pid, "processStartTicks": record["processStartTicks"], "exitCode": exit_code,
                   "finishedUTC": utc(), "logSHA256": sha(log), "rawDiagnosticsPersisted": False})
        return exit_code
    finally:
        # Never terminate an unrelated PID or silently delete this runtime.
        if p.stdout is not None:
            p.stdout.close()


def start_role(role):
    verify_private_inputs()
    binary, config, expected = role_paths(role)
    executable_check(binary, expected["sha256"], expected["bytes"])
    private_path(config)
    write_json(PRIVATE / "processes" / (role + ".launch.json"), {"role": role, "configSHA256": sha(config), "controllerSHA256": sha(__file__), "createdUTC": utc()})
    wrapper = subprocess.Popen([sys.executable, str(HERE / "bootstrap_original_network.py"), "_daemon", "--role", role],
                               stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
                               cwd=ROOT, env=clean_env(), start_new_session=True)
    write_json(EVIDENCE / (role + ".wrapper.json"), {"pid": wrapper.pid, "role": role, "startedUTC": utc()})
    until = time.monotonic() + 75
    while time.monotonic() < until:
        require(wrapper.poll() is None, "owned-wrapper-exited-" + role)
        try:
            r = require_role_ports(role)
            if role == "mongo" or (EVIDENCE / (role + ".started.json")).is_file():
                return r
        except (Refused, FileNotFoundError, ProcessLookupError):
            pass
        time.sleep(0.2)
    raise Refused("owned-daemon-readiness-timeout-" + role)


def prepare(args, checked):
    inputs, receipt, closure, helper = checked
    require(not ROOT.exists(), "runtime-already-exists-no-replay")
    intended_ports_free()
    ROOT.mkdir(mode=0o700)
    for name in ("private", "private/generated", "private/config", "private/mongo", "private/processes", "bin", "data", "data/mongo",
                 "data/readiness", "data/readiness/network", "evidence", "evidence/native-acl"):
        (ROOT / name).mkdir(mode=0o700)
    for role in DAEMON_ORDER:
        for suffix in ("", "/network"):
            (ROOT / "data" / (role + suffix)).mkdir(mode=0o700)
        if role.startswith("tree-"):
            for leaf in ("legacy", "any-store"):
                (ROOT / "data" / role / leaf).mkdir(mode=0o700)
    write_json(STATE, {"contract": "pinkha-original-network-bootstrap-state-v1", "state": "preparing", "createdUTC": utc(),
                      "controllerSHA256": sha(__file__), "inputsSHA256": sha(INPUTS), "inputs": inputs, "helper": helper,
                      "serviceBuildReceiptSHA256": inputs["buildReceiptSHA256"], "sourceState": closure,
                      "workspaceSHA256": receipt["workspaceSHA256"], "workspaceSumSHA256": receipt["workspaceSumSHA256"]})
    for key, item in inputs["binaries"].items():
        src = BUILD / item["relativePath"]
        dest = ROOT / "bin" / item["runtimeName"]
        with src.open("rb") as r, dest.open("xb") as w:
            shutil.copyfileobj(r, w, 1024 * 1024)
            w.flush()
            os.fsync(w.fileno())
        dest.chmod(0o700)
        executable_check(dest, item["sha256"], item["bytes"])
    dest = ROOT / "bin/bootstrap-probe"
    with open(args.probe, "rb") as r, dest.open("xb") as w:
        shutil.copyfileobj(r, w, 1024 * 1024)
        w.flush()
        os.fsync(w.fileno())
    dest.chmod(0o700)
    executable_check(dest, helper["binarySHA256"], helper["binaryBytes"])
    users = [{"name": "pro02_bootstrap", "database": "admin"},
             {"name": "pro02_coordinator", "database": "pro02_managed_coordinator"},
             {"name": "pro02_consensus", "database": "pro02_managed_consensus"},
             {"name": "pro02_probe", "database": "pro02_managed_bootstrap_probe"}]
    for user in users:
        user["password"] = secrets.token_urlsafe(48)
    write_json(PRIVATE / "mongo/credentials.json", {"contract": "pinkha-private-mongo-bootstrap-v1", "users": users})
    keyfile = PRIVATE / "mongo/member.key"
    fd = os.open(keyfile, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o400)
    with os.fdopen(fd, "wb") as f:
        f.write(base64.b64encode(secrets.token_bytes(96)) + b"\n")
        f.flush()
        os.fsync(f.fileno())
    mongo_conf = {
        "storage": {"dbPath": str(ROOT / "data/mongo"), "wiredTiger": {"engineConfig": {"cacheSizeGB": 0.5}}},
        "net": {"bindIp": "127.0.0.1", "port": 27017, "unixDomainSocket": {"enabled": False}},
        "replication": {"replSetName": "pro02_managed_rs"},
        "security": {"authorization": "enabled", "keyFile": str(keyfile)},
        "processManagement": {"fork": False},
    }
    # JSON is accepted YAML; no custom Mongo parser or secret expansion.
    write_json(PRIVATE / "mongo/mongod.yml", mongo_conf)
    anyconf = str(ROOT / "bin/anyconf")
    generated = PRIVATE / "generated"
    command_result("anyconf-create-network", [anyconf, "create-network", "--output", "network-origin.yml",
                   "--account", "network-authority.yml", "--address", "127.0.0.1:4830"], cwd=generated)
    argv = [anyconf, "generate-nodes"]
    for kind in ("tree", "tree", "tree", "coordinator", "consensus"):
        argv += ["--t", kind]
    for port in (4430, 4431, 4432, 4830, 4530):
        argv += ["--addresses", "127.0.0.1:" + str(port)]
    command_result("anyconf-generate-nodes", argv, cwd=generated)
    expected_generated = {"network-origin.yml", "network-authority.yml", "nodes.yml", *(f"account{i}.yml" for i in range(5))}
    require({p.name for p in generated.iterdir()} == expected_generated, "original-generator-membership")
    for name in expected_generated:
        p = generated / name
        require(p.is_file() and not p.is_symlink() and p.stat().st_uid == os.getuid(), "original-generated-file")
        p.chmod(0o600)  # Only these new files; original ModePerm otherwise leaves owner execute.
    config_result = probe("prepare-configs")
    state_write("mongo_starting", configuration=config_result, privateInputs=capture_private_inputs())
    start_role("mongo")
    mongo_result = probe("mongo-bootstrap")
    require(mongo_result["state"] == "authenticated_mongo_ready", "mongo-readiness-contract")
    require(source_and_binaries(inputs)[1] == closure, "source-changed-during-prepare")
    state_write("mongo_ready_services_not_started", mongoReadiness=mongo_result)
    write_json(EVIDENCE / "stage1.json", {"state": "authenticated_mongo_ready_services_not_started", "finishedUTC": utc(),
               "mongo": owned_process("mongo"), "readiness": mongo_result, "serviceStarts": 0, "dataRetained": True})


def fixture_deployment_projection(custody):
    """Project complete retained custody into the closed original fixture v1.

    The fixture deliberately rejects unknown fields. Full custody belongs in
    its own sidecar; this pure projection neither mutates input nor consults
    services. The legacy full receipt is accepted only in its exact known shape
    so an existing deployment can be exported without replaying either stage.
    """
    fields = (
        "contract", "state", "clientConfigSHA256", "configurationID",
        "networkID", "epoch", "nativeSourceCommit", "sharedSyncSourceCommit",
        "sharedSyncTree", "nodeSourceCommit", "coordinatorCommit",
        "consensusCommit", "nodes", "mongoReadiness",
    )
    extra = {
        "createdUTC", "mongoProcess", "serviceBuildReceiptSHA256",
        "controllerSHA256", "helperBinarySHA256", "managedTreePolicy",
        "productDefaultPolicy", "sdkP2PRequirements", "runtimeBoundary",
        "liveACLAcceptance", "threeApplicationAcceptance",
    }
    node_fields = (
        "peerID", "role", "addresses", "processID", "processStartTicks",
        "executableSHA256",
    )
    require(isinstance(custody, dict) and set(custody) == set(fields) | extra,
            "deployment-custody-fields")
    require(custody["contract"] in (
        "pinkha-original-network-deployment-custody-v1",
        "pinkha-managed-live-acl-deployment-v1",
    ), "deployment-custody-contract")
    require(custody["state"] == "ready_for_acceptance",
            "deployment-custody-state")
    require(isinstance(custody["nodes"], list) and len(custody["nodes"]) == 5,
            "deployment-custody-nodes")
    nodes = []
    for node in custody["nodes"]:
        require(isinstance(node, dict) and set(node) == set(node_fields) | {
            "configSHA256", "uid",
        }, "deployment-custody-node-fields")
        nodes.append({key: node[key] for key in node_fields})
    result = {key: custody[key] for key in fields}
    result["contract"] = "pinkha-managed-live-acl-deployment-v1"
    result["nodes"] = nodes
    return result


def services(args, checked):
    inputs, receipt, closure, helper = checked
    s = state_read()
    require(s["state"] == "mongo_ready_services_not_started", "stage1-required-no-auto-retry")
    require(s["inputsSHA256"] == sha(INPUTS) and s["controllerSHA256"] == sha(__file__), "bootstrap-source-changed")
    require(s["sourceState"] == closure and s["helper"] == helper, "stage-source-closure-changed")
    verify_private_inputs()
    require_role_ports("mongo")
    intended_ports_free(except_roles=("mongo",))
    state_write("starting_original_services")
    probe("mongo-readiness")
    output = command_result("original-confapply-enable", [str(ROOT / "bin/any-sync-confapply"), "-c",
                            str(PRIVATE / "config/coordinator.yml"), "-n", str(PRIVATE / "config/network.yml"), "-e"], timeout=120)
    matches = re.findall(rb"(?m)^id: ([0-9a-f]{24}) epoch: ([0-9]+)\r?$", output)
    require(len(matches) == 1 and int(matches[0][1]) == 1, "fresh-confapply-assignment")
    assigned_id, epoch = matches[0][0].decode("ascii"), int(matches[0][1])
    write_json(EVIDENCE / "confapply-assignment.json", {"configurationID": assigned_id, "epoch": epoch, "enabled": True, "force": False})
    for role in DAEMON_ORDER:
        start_role(role)
    # One real, original authenticated coordinator read; no generated config
    # is relabeled as a served result and no test/mock NodeConf is used.
    served = probe("read-served-network", configurationID=assigned_id, epoch=epoch)
    require(served["state"] == "actual_coordinator_configuration_read", "served-config-contract")
    processes = {role: require_role_ports(role) for role in DAEMON_ORDER}
    nodes = []
    for role, node in zip(("tree-1", "tree-2", "tree-3", "coordinator", "consensus"), served["nodes"]):
        require(node["role"] == ("tree" if role.startswith("tree-") else role), "served-role-join")
        p = processes[role]
        nodes.append({**node, "processID": p["processID"], "processStartTicks": p["processStartTicks"],
                      "executableSHA256": p["executableSHA256"], "configSHA256": p["configSHA256"], "uid": p["uid"]})
    require(source_and_binaries(inputs)[1] == closure, "source-changed-during-services")
    verify_private_inputs()
    deployment = {
        "contract": "pinkha-original-network-deployment-custody-v1", "state": "ready_for_acceptance",
        "createdUTC": utc(), "clientConfigSHA256": served["clientConfigSHA256"],
        "configurationID": served["configurationID"], "networkID": served["networkID"], "epoch": served["epoch"],
        "nativeSourceCommit": inputs["nativeSourceCommit"], "sharedSyncSourceCommit": inputs["nativeSourceCommit"],
        "sharedSyncTree": inputs["sharedSyncTree"], "nodeSourceCommit": inputs["nodeSourceCommit"],
        "coordinatorCommit": inputs["coordinatorCommit"], "consensusCommit": inputs["consensusCommit"],
        "nodes": nodes, "mongoReadiness": s["mongoReadiness"],
        "mongoProcess": require_role_ports("mongo"), "serviceBuildReceiptSHA256": inputs["buildReceiptSHA256"],
        "controllerSHA256": sha(__file__), "helperBinarySHA256": helper["binarySHA256"],
        "managedTreePolicy": "pinkha-managed-read-acl-v1", "productDefaultPolicy": "",
        "sdkP2PRequirements": {"enabled": False, "localDiscovery": False, "globalEnabled": False},
        "runtimeBoundary": "synthetic_original_services_ready_only",
        "liveACLAcceptance": False, "threeApplicationAcceptance": False,
    }
    write_json(EVIDENCE / "deployment-custody.json", deployment)
    write_json(EVIDENCE / "deployment.json", fixture_deployment_projection(deployment))
    env = dict(zip(ENV_NAMES, (str(EVIDENCE / "client.yml"), sha(EVIDENCE / "client.yml"),
                              str(EVIDENCE / "deployment.json"), sha(EVIDENCE / "deployment.json"),
                              str(EVIDENCE / "native-acl"))))
    write_json(EVIDENCE / "fixture-inputs.json", {"contract": "pinkha-managed-live-acl-inputs-v1", "environment": env, "fixtureNotExecuted": True})
    state_write("ready_for_acceptance", deploymentSHA256=sha(EVIDENCE / "deployment.json"))


def status():
    user_preflight()
    s = state_read()
    processes = {}
    for role in STOP_ORDER:
        if (PRIVATE / "processes" / (role + ".json")).is_file():
            try:
                processes[role] = {"state": "exact_owned_live", **owned_process(role)}
            except (Refused, OSError):
                processes[role] = {"state": "not_verified_live"}
    current_ready = s["state"] == "ready_for_acceptance" and set(processes) == set(STOP_ORDER) and all(
        p["state"] == "exact_owned_live" for p in processes.values())
    return {"state": s["state"], "readyForAcceptanceNow": current_ready, "processes": processes, "dataRetained": True}


def stop():
    user_preflight()
    s = state_read()
    result = []
    for role in STOP_ORDER:
        if not (PRIVATE / "processes" / (role + ".json")).exists():
            continue
        try:
            r = owned_process(role)  # Exact uid/start/exe/config/cmdline before signal.
        except FileNotFoundError:
            result.append({"role": role, "state": "already_exited_no_signal"})
            continue
        except Refused as exc:
            if str(exc) != "owned-process-exited":
                raise
            result.append({"role": role, "state": "already_exited_no_signal"})
            continue
        # pidfd binds the signal to this actual Linux process; no PID reuse race.
        fd = os.pidfd_open(r["processID"], 0)
        try:
            require(owned_process(role) == r, "process-changed-before-owned-stop")
            signal.pidfd_send_signal(fd, signal.SIGTERM)
            until = time.monotonic() + 45
            while time.monotonic() < until:
                try:
                    current = proc_identity(r["processID"])
                    if current["processStartTicks"] != r["processStartTicks"]:
                        break
                except (OSError, Refused):
                    break
                time.sleep(0.2)
            else:
                raise Refused("owned-stop-timeout-retained-" + role)
        finally:
            os.close(fd)
        result.append({"role": role, "processID": r["processID"], "processStartTicks": r["processStartTicks"], "signal": "SIGTERM"})
    write_json(EVIDENCE / ("stop-" + str(os.getpid()) + ".json"), {"state": "owned_processes_stopped", "processes": result,
               "priorState": s["state"], "finishedUTC": utc(), "deletionPerformed": False})
    state_write("stopped_data_retained")


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("action", choices=("audit", "prepare", "services", "status", "stop", "_daemon"))
    parser.add_argument("--probe")
    parser.add_argument("--probe-receipt")
    parser.add_argument("--probe-receipt-sha256")
    parser.add_argument("--role", choices=tuple(ROLE_PORTS))
    args = parser.parse_args()
    os.umask(0o077)
    if args.action == "_daemon":
        return daemon(args.role)
    if args.action == "audit":
        inputs, result, closure, _ = preflight(args, needs_helper=False)
        print(json.dumps({"state": "original_binary_source_audit_only", "buildReceiptSHA256": inputs["buildReceiptSHA256"],
                          "sourceUnchanged": closure == result["sourceAfter"], "servicesStarted": 0, "keysGenerated": 0}))
        return 0
    if args.action == "status":
        print(json.dumps(status(), sort_keys=True))
        return 0
    user_preflight()
    checked = preflight(args) if args.action in ("prepare", "services") else None
    # Lock lives in an existing Ubuntu-owned runtime parent. It does not mutate
    # another service and is retained as custody; flock, not stale PID deletion.
    lock_path = ROOT.parent / ".pro02-managed-network-live-20261202.lock"
    fd = os.open(lock_path, os.O_CREAT | os.O_RDWR | os.O_NOFOLLOW, 0o600)
    try:
        st = os.fstat(fd)
        require(st.st_uid == os.getuid() and st.st_mode & 0o077 == 0, "controller-lock-owner")
        fcntl.flock(fd, fcntl.LOCK_EX | fcntl.LOCK_NB)
        try:
            if args.action == "prepare": prepare(args, checked)
            elif args.action == "services": services(args, checked)
            else: stop()
            print(json.dumps({"state": state_read()["state"], "evidence": str(EVIDENCE)}))
            return 0
        except Exception as exc:
            # Never stringify an arbitrary native/config exception.
            code = str(exc) if isinstance(exc, Refused) else type(exc).__name__
            failure = {"state": "failed_retained", "action": args.action, "code": code, "utc": utc(),
                       "controllerPID": os.getpid(), "deletionPerformed": False, "automaticRetry": False}
            if EVIDENCE.is_dir():
                write_json(EVIDENCE / ("failure-" + args.action + "-" + str(os.getpid()) + ".json"), failure)
                if STATE.exists():
                    state_write("failed_retained", failedAction=args.action, failureCode=code)
            print(json.dumps(failure), file=sys.stderr)
            return 1
    finally:
        os.close(fd)


if __name__ == "__main__":
    raise SystemExit(main())
