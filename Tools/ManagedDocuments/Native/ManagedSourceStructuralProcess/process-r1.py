#!/usr/bin/env python3
"""One original Linux SDK clean-OS-process acceptance; immutable input custody."""
import datetime
import hashlib
import json
import os
from pathlib import Path
import re
import shutil
import stat
import subprocess
import sys
import time

ROOT = Path("/mnt/development/projects/pro02-native-process-reopen-20261202")
EVIDENCE = Path("/mnt/development/projects/evidence/pro02-native-process-reopen-20261202")
PIN = "bfb57f2ae41cef0fd7a90bc373d1d8168a79add1"
BASE = "5807ad5d23e7c842bb4c92e58dbee44f4823f2d7"
SELECTOR = "TestUnifiedManagedSourceStructuralProcessReopen"
GO = "/home/ubuntu/go/pkg/mod/golang.org/toolchain@v0.0.1-go1.27.4.linux-amd64/bin/go"
TEST_PATH = "any/internal/server/unified_managed_source_structural_process_test.go"
TEST_HASH = "0bd3e79d726b53fbb68e6ec968c1a71c46b9e588a6ab6ce058dde52f87aa8109"
GUIDE_PATH = "Tools/ManagedDocuments/Native/ManagedSourceStructuralProcess/README.md"
GUIDE_HASH = "111c6800f62b56574c4c8c12c24c45c5e6fc56df46863e2ebc4c28681e38640a"
SUM_HASH = "400d10fbc5ead0bcd55d9450c791aa3ad6c79415b7aee7fabb501ad0f90587c1"


def now():
    return datetime.datetime.now(datetime.timezone.utc).isoformat()


def sha(data):
    return hashlib.sha256(data).hexdigest()


def git(*args, binary=False):
    data = subprocess.check_output(["git", "-C", str(ROOT), *args])
    return data if binary else data.decode()


def write_json(path, value, exclusive=False):
    with path.open("x" if exclusive else "w", encoding="utf-8") as handle:
        json.dump(value, handle, indent=2, ensure_ascii=True)
        handle.write("\n")
        handle.flush()
        os.fsync(handle.fileno())


def workspace_manifest():
    tree = git("ls-tree", "-rz", "--full-tree", PIN, "--",
               "any", "heart", "sync", "go.work", "go.work.sum", binary=True)
    records = []
    for entry in tree.split(b"\0"):
        if not entry:
            continue
        metadata, relative = entry.split(b"\t", 1)
        mode, kind, oid = metadata.decode().split()
        if kind != "blob":
            raise RuntimeError("non-blob in original workspace closure")
        name = relative.decode()
        path = ROOT / name
        info = path.lstat()
        if mode == "120000":
            if not stat.S_ISLNK(info.st_mode):
                raise RuntimeError("original symlink mode mismatch: " + name)
            data = os.readlink(path).encode()
        else:
            if not stat.S_ISREG(info.st_mode):
                raise RuntimeError("original regular-file mode mismatch: " + name)
            if bool(info.st_mode & 0o111) != (mode == "100755"):
                raise RuntimeError("original executable mode mismatch: " + name)
            data = path.read_bytes()
        actual_blob = hashlib.sha1(b"blob " + str(len(data)).encode() + b"\0" + data).hexdigest()
        if actual_blob != oid:
            raise RuntimeError("workspace bytes differ from frozen Git input: " + name)
        records.append({"path": name, "gitMode": mode, "gitBlob": oid,
                        "bytes": len(data), "sha256": sha(data)})
    return {"contract": "pro02-original-workspace-input-v1",
            "source": PIN, "tree": git("rev-parse", PIN + "^{tree}").strip(),
            "files": records, "fileCount": len(records),
            "totalBytes": sum(value["bytes"] for value in records)}


def main():
    EVIDENCE.mkdir(parents=True, exist_ok=True)
    lock = EVIDENCE / "process-r1.lock"
    with lock.open("x") as handle:
        handle.write(json.dumps({"runnerPID": os.getpid(), "started": now(), "source": PIN}) + "\n")
        handle.flush()
        os.fsync(handle.fileno())
    started = now()
    clock = time.monotonic()
    state_path = EVIDENCE / "process-r1.state.json"
    result_path = EVIDENCE / "process-r1.result.json"
    log_path = EVIDENCE / "process-r1.log"
    write_json(state_path, {"state": "preflight", "source": PIN,
                           "runnerPID": os.getpid(), "started": started})
    result = {"contract": "pro02-native-process-acceptance-v1", "source": PIN,
              "baseline": BASE, "selector": SELECTOR, "started": started,
              "scope": "Linux original native SDK, three sequential clean OS-process exits",
              "crashRecoveryAccepted": False, "protectedMacKeychainAccepted": False,
              "threeApplicationAcceptance": False, "deviceSyncAcceptance": False,
              "productionSourceChanged": False, "testStarted": False,
              "runnerPID": os.getpid(), "accepted": False}
    try:
        if os.getuid() != 1000:
            raise RuntimeError("runner requires existing Ubuntu source owner")
        if git("rev-parse", "HEAD").strip() != PIN or git("status", "--porcelain=v1", "--untracked-files=all"):
            raise RuntimeError("frozen checkout HEAD/tracked state changed")
        subprocess.run(["git", "-C", str(ROOT), "merge-base", "--is-ancestor", BASE, PIN], check=True)
        if sorted(git("diff", "--name-only", BASE, PIN).splitlines()) != sorted([TEST_PATH, GUIDE_PATH]):
            raise RuntimeError("test successor contains unexpected product delta")
        if sha((ROOT / TEST_PATH).read_bytes()) != TEST_HASH:
            raise RuntimeError("new selector input hash mismatch")
        if sha((ROOT / GUIDE_PATH).read_bytes()) != GUIDE_HASH:
            raise RuntimeError("new guide input hash mismatch")
        if sha((ROOT / "go.work.sum").read_bytes()) != SUM_HASH:
            raise RuntimeError("original workspace lock hash mismatch")
        manifest = workspace_manifest()
        manifest_path = EVIDENCE / "process-r1.workspace-manifest.json"
        write_json(manifest_path, manifest, exclusive=True)
        command = [GO, "test", "-tags", "mobile", "-p", "2", "-count=1",
                   "-timeout", "8m", "-run", "^" + SELECTOR + "$", "-v", "./internal/server"]
        env = os.environ.copy()
        env.update({"GOTOOLCHAIN": "local", "GOPATH": "/home/ubuntu/go",
                    "GOMODCACHE": "/home/ubuntu/go/pkg/mod",
                    "GOCACHE": "/home/ubuntu/.cache/go-build", "GOMAXPROCS": "2",
                    "GOWORK": str(ROOT / "go.work")})
        env.pop("PINKHA_MANAGED_PROCESS_REOPEN_CHILD", None)
        inputs = {"source": PIN, "tree": manifest["tree"], "baseline": BASE,
                  "testSHA256": TEST_HASH, "guideSHA256": GUIDE_HASH,
                  "goWorkSumSHA256": SUM_HASH, "command": command,
                  "cwd": str(ROOT / "any"),
                  "environment": {key: env[key] for key in (
                      "GOTOOLCHAIN", "GOPATH", "GOMODCACHE", "GOCACHE", "GOMAXPROCS", "GOWORK")},
                  "workspaceManifestSHA256": sha(manifest_path.read_bytes()),
                  "workspaceFiles": manifest["fileCount"],
                  "runnerSHA256": sha(Path(__file__).read_bytes()),
                  "selectedMethods": [SELECTOR], "testChildProcesses": 3}
        write_json(EVIDENCE / "process-r1.input.json", inputs, exclusive=True)
        with log_path.open("xb") as log:
            process = subprocess.Popen(command, cwd=ROOT / "any", env=env,
                                       stdout=log, stderr=subprocess.STDOUT)
            result["testStarted"] = True
            result["goPID"] = process.pid
            write_json(state_path, {"state": "running", "source": PIN,
                                   "runnerPID": os.getpid(), "goPID": process.pid,
                                   "started": started, "command": command})
            exit_code = process.wait()
            log.flush()
            os.fsync(log.fileno())
        result["goExitCode"] = exit_code
        output = log_path.read_bytes()
        result["logSHA256"] = sha(output)
        result["logBytes"] = len(output)
        text = output.decode("utf-8", errors="replace")
        phases = []
        pattern = (r"phase=(\d+) pid=(\d+) exit=(-?\d+) sdkClosed=(true|false) "
                   r"stdoutBytes=(\d+) stderrBytes=(\d+) stdoutSHA256=([0-9a-f]{64}) "
                   r"stderrSHA256=([0-9a-f]{64}) publicReceiptSHA256=([0-9a-f]{64})")
        for match in re.finditer(pattern, text):
            values = match.groups()
            phases.append({"phase": int(values[0]), "pid": int(values[1]),
                           "exit": int(values[2]), "sdkClosed": values[3] == "true",
                           "stdoutBytes": int(values[4]), "stderrBytes": int(values[5]),
                           "stdoutSHA256": values[6], "stderrSHA256": values[7],
                           "publicReceiptSHA256": values[8]})
        result["actualChildExits"] = phases
        result["parentTestPassed"] = ("--- PASS: " + SELECTOR + " (") in text
        result["threeCleanProcessReceipt"] = "three-clean-os-exits=true" in text
        final = re.search(
            r"three-clean-os-exits=true parentPID=(\d+) originalGroupInputSHA256=([0-9a-f]{64}) "
            r"nativeChangeID=(\S+) nativeRawSHA256=([0-9a-f]{64}) currentProjectionSHA256=([0-9a-f]{64})",
            text)
        if final:
            result["finalPublicReceipt"] = {
                "parentPID": int(final[1]), "originalGroupInputSHA256": final[2],
                "nativeChangeID": final[3], "nativeRawSHA256": final[4],
                "currentProjectionSHA256": final[5]}
        for retained in re.findall(r"retained public receipt and original native database: (/tmp/pro02-managed-process-[^\s]+)", text):
            path = Path(retained)
            result.setdefault("retainedNativeDirectories", []).append(str(path))
            public_path = path / "public-process-receipts.json"
            if public_path.is_file() and public_path.stat().st_size <= 8 << 20:
                destination = EVIDENCE / ("process-r1.retained-" + path.name + ".public.json")
                shutil.copyfile(public_path, destination)
                result.setdefault("retainedPublicReceipts", []).append({
                    "path": str(destination), "sha256": sha(destination.read_bytes())})
        after = workspace_manifest()
        result["workspaceUnchanged"] = after == manifest
        result["headUnchanged"] = git("rev-parse", "HEAD").strip() == PIN
        result["workingTreeClean"] = not git("status", "--porcelain=v1", "--untracked-files=all")
        result["goWorkSumAfterSHA256"] = sha((ROOT / "go.work.sum").read_bytes())
        result["accepted"] = (exit_code == 0 and result["parentTestPassed"] and
                              result["threeCleanProcessReceipt"] and
                              [p["phase"] for p in phases] == [1, 2, 3] and
                              len({p["pid"] for p in phases}) == 3 and
                              all(p["exit"] == 0 and p["sdkClosed"] for p in phases) and
                              result["workspaceUnchanged"] and result["headUnchanged"] and
                              result["workingTreeClean"] and result["goWorkSumAfterSHA256"] == SUM_HASH)
    except Exception as exc:
        # This controller handles source/OS metadata only, never child stdin.
        # Keep a bounded diagnostic; child raw diagnostics are withheld by test.
        result["controllerFailure"] = type(exc).__name__ + ": " + str(exc)[:1000]
    finally:
        result["ended"] = now()
        result["wallSeconds"] = round(time.monotonic() - clock, 3)
        write_json(result_path, result, exclusive=True)
        write_json(state_path, {"state": "terminal", "source": PIN,
                               "accepted": result["accepted"], "ended": result["ended"],
                               "resultSHA256": sha(result_path.read_bytes()),
                               "resultPath": str(result_path)})
        print(json.dumps({"accepted": result["accepted"], "resultPath": str(result_path),
                          "resultSHA256": sha(result_path.read_bytes()),
                          "goExitCode": result.get("goExitCode"),
                          "testStarted": result["testStarted"]}), flush=True)
    return 0 if result["accepted"] else 1


if __name__ == "__main__":
    sys.exit(main())
