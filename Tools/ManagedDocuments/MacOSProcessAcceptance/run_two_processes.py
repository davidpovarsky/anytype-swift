#!/usr/bin/env python3
"""Run the already compiled original native probe in two distinct OS processes.

Build/signing/artifact provenance belongs to the sole Apple runner. This driver
does not build, sign, change entitlements, unlock Keychain or alter host settings.
"""
import argparse
import datetime
import hashlib
import json
import os
from pathlib import Path
import signal
import subprocess
import time
import uuid

def digest(path):
    h = hashlib.sha256()
    with path.open("rb") as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b""):
            h.update(block)
    return h.hexdigest()

def atomic_json(path, value):
    temporary = path.with_name(path.name + ".writing")
    with temporary.open("x", encoding="utf-8") as stream:
        os.chmod(temporary, 0o600)
        json.dump(value, stream, ensure_ascii=False, indent=2)
        stream.write("\n")
        stream.flush()
        os.fsync(stream.fileno())
    temporary.replace(path)
    descriptor = os.open(path.parent, os.O_RDONLY)
    try:
        os.fsync(descriptor)
    finally:
        os.close(descriptor)

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--executable", type=Path, required=True)
    parser.add_argument("--executable-sha256", required=True)
    parser.add_argument("--runner-input", type=Path, required=True)
    parser.add_argument("--runner-input-sha256", required=True)
    parser.add_argument("--root", type=Path, required=True)
    parser.add_argument("--phase-timeout", type=int, default=240)
    args = parser.parse_args()
    executable = args.executable.resolve(strict=True)
    runner_input = args.runner_input.resolve(strict=True)
    requested_root = args.root.absolute()
    root = args.root.resolve()
    if root != requested_root or root.parent != Path("/Users/m1/validation"):
        raise SystemExit("Use a fresh direct child of the owned /Users/m1/validation directory.")
    if not root.name.startswith("pro02-process-"):
        raise SystemExit("The run root must contain its process-test UUID.")
    run_id = str(uuid.UUID(root.name[len("pro02-process-"):]))
    output = root.with_name(root.name + ".runner")
    if root.exists() or output.exists() or not 1 <= args.phase_timeout <= 600:
        raise SystemExit("The run/evidence directories must be fresh and the phase timeout bounded.")
    if digest(executable) != args.executable_sha256 or digest(runner_input) != args.runner_input_sha256:
        raise SystemExit("Executable or exact runner-input hash mismatch.")
    if runner_input.stat().st_size > 16_384:
        raise SystemExit("Runner input exceeds its bound.")
    expected = json.loads(runner_input.read_text())
    output.mkdir(mode=0o700)
    result = {
        "schema": "pro02.original-native-two-process-runner/1",
        "status": "FAIL",
        "startedAtUTC": datetime.datetime.now(datetime.timezone.utc).isoformat(),
        "runID": run_id,
        "runnerSHA256": digest(Path(__file__).resolve()),
        "executableSHA256": args.executable_sha256,
        "runnerInputSHA256": args.runner_input_sha256,
        "nativeSourceCommit": expected["nativeSourceCommit"],
        "nativeLibrarySHA256": expected["nativeLibrarySHA256"],
        "swiftSourceCommit": expected["swiftSourceCommit"],
        "root": str(root),
        "phaseTimeoutSeconds": args.phase_timeout,
        "phases": [],
        "threeApplicationAccepted": False,
        "remoteIdentityReplicationAccepted": False,
        "physicalDeviceAccepted": False,
    }
    try:
        first_pid = None
        first_proof = None
        immutable_inputs = {}
        for phase in ("create", "reopen"):
            if digest(executable) != args.executable_sha256 or digest(runner_input) != args.runner_input_sha256:
                raise RuntimeError("Pinned executable/input changed between processes.")
            if phase == "reopen":
                for name, expected_hash in immutable_inputs.items():
                    if digest(root / name) != expected_hash:
                        raise RuntimeError("Original nonsecret continuity input changed before reopen.")
            log = output / (phase + ".log")
            record = {"phase": phase, "startedAtUTC": datetime.datetime.now(datetime.timezone.utc).isoformat()}
            result["phases"].append(record)
            started = time.monotonic()
            with log.open("x") as stream:
                process = subprocess.Popen(
                    [str(executable), phase, str(root), str(runner_input)],
                    stdout=stream, stderr=subprocess.STDOUT, start_new_session=True)
                record["pid"] = process.pid
                try:
                    returncode = process.wait(timeout=args.phase_timeout)
                except subprocess.TimeoutExpired:
                    record["timedOut"] = True
                    # Only this freshly created, recorded child process group.
                    os.killpg(process.pid, signal.SIGTERM)
                    try:
                        process.wait(timeout=5)
                    except subprocess.TimeoutExpired:
                        os.killpg(process.pid, signal.SIGKILL)
                        process.wait(timeout=5)
                    raise RuntimeError("Owned phase exceeded its bounded timeout.")
                finally:
                    record["exitCode"] = process.poll()
                    record["durationSeconds"] = time.monotonic() - started
                    record["finishedAtUTC"] = datetime.datetime.now(datetime.timezone.utc).isoformat()
                    stream.flush()
                    os.fsync(stream.fileno())
            record["logSHA256"] = digest(log)
            if returncode != 0:
                raise RuntimeError("Original native phase returned failure; preserve its exact evidence.")
            proof_path = root / (phase + "-result.json")
            if proof_path.stat().st_size > 65_536:
                raise RuntimeError("Phase proof exceeds its bound.")
            proof = json.loads(proof_path.read_text())
            record["resultSHA256"] = digest(proof_path)
            if (proof.get("status") != "PASS" or proof.get("phase") != phase or
                    proof.get("pid") != process.pid or proof.get("runID") != run_id or
                    proof.get("originalOwnerStopped") is not True):
                raise RuntimeError("Native proof does not match the actual executed process.")
            for field in ("nativeSourceCommit", "nativeLibrarySHA256", "swiftSourceCommit"):
                if proof.get(field) != expected[field]:
                    raise RuntimeError("Native phase provenance differs from the exact runner input.")
            if proof.get("runnerInputSHA256") != args.runner_input_sha256:
                raise RuntimeError("Native phase input hash mismatch.")
            if phase == "create":
                first_pid = process.pid
                first_proof = proof
                for name in ("continuity.json", "source-operation.json", "original-outcome.json"):
                    immutable_inputs[name] = digest(root / name)
                result["firstProcessWaitedAndReapedBeforeSecondSpawn"] = True
                result["originalContinuityInputs"] = immutable_inputs
            else:
                if (process.pid == first_pid or proof.get("firstPID") != first_pid or
                        proof.get("firstInvocation") != first_proof.get("invocation") or
                        proof.get("invocation") == first_proof.get("invocation")):
                    raise RuntimeError("The reopen boundary did not prove two separate processes.")
                for field in ("accountID", "logicalID", "nativeObjectID", "sourceOperationSHA256"):
                    if proof.get(field) != first_proof.get(field):
                        raise RuntimeError("Original account/document/operation continuity differs.")
                if not proof.get("syntheticRecoveryTombstoned") or not proof.get("syntheticNativeCleanupComplete"):
                    raise RuntimeError("Exact synthetic cleanup did not complete.")
        result["status"] = "PASS"
    except Exception as error:
        result["failureType"] = type(error).__name__
        result["failure"] = str(error)
    finally:
        result["finishedAtUTC"] = datetime.datetime.now(datetime.timezone.utc).isoformat()
        atomic_json(output / "RESULT.json", result)
    print(json.dumps({"status": result["status"], "receipt": str(output / "RESULT.json"),
                      "receiptSHA256": digest(output / "RESULT.json")}))
    raise SystemExit(0 if result["status"] == "PASS" else 1)

if __name__ == "__main__":
    main()
