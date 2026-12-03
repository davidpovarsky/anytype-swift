#!/usr/bin/env python3
"""One selected native style DATA cohort; preserves all input/result evidence."""
import datetime
import hashlib
import json
import os
import pathlib
import shutil
import subprocess
import time

ROOT = pathlib.Path("/mnt/development/projects/pro02-structural-style-native-20261201")
EVIDENCE = pathlib.Path("/mnt/development/projects/evidence/pro02-structural-style-native-20261201/style-r2")
PIN = "fe19b86dadaa3c5f118476a82b88affcd486b4cb"
BASE = "088f1f67c064cd0218b6490150ad098628f802ce"
GO = pathlib.Path("/home/ubuntu/go/pkg/mod/golang.org/toolchain@v0.0.1-go1.27.4.linux-amd64/bin/go")
CWD = ROOT / "any/.runtime-artifacts/sdk-source"
SELECTORS = [
    "TestStructuralParagraphStyleDisplayProjectionBoundsAndCorruption",
    "TestStructuralParagraphStyleReadUsesCurrentNativeContent",
    "TestStructuralParagraphStylePublicWireOwnsObjectAndNull",
]
COMMAND = [str(GO), "test", "./internal/object", "./internal/spaceimpl", "-run",
           "^(" + "|".join(SELECTORS) + ")$", "-count=1", "-v", "-timeout=5m", "-p=2"]
ENVIRONMENT = {
    "GOTOOLCHAIN": "local", "GOPATH": "/home/ubuntu/go",
    "GOMODCACHE": "/home/ubuntu/go/pkg/mod", "GOCACHE": "/home/ubuntu/.cache/go-build",
    "GOMAXPROCS": "2",
}


def stamp():
    return datetime.datetime.now(datetime.timezone.utc).isoformat()


def sha(raw):
    return hashlib.sha256(raw).hexdigest()


def write_json(path, value):
    raw = (json.dumps(value, ensure_ascii=True, indent=2, sort_keys=True) + "\n").encode()
    with path.open("xb") as stream:
        stream.write(raw)
        stream.flush()
        os.fsync(stream.fileno())
    return sha(raw)


def git(*args):
    return subprocess.check_output(["git", "-C", str(ROOT), *args], text=True).strip()


def source_manifest():
    tree = subprocess.check_output(["git", "-C", str(ROOT), "ls-tree", "-r", "-z", PIN,
                                    "--", "any", "heart", "sync", "go.work", "go.work.sum"])
    files = []
    for entry in tree.split(b"\0"):
        if not entry:
            continue
        metadata, name = entry.split(b"\t", 1)
        mode, kind, blob = metadata.decode().split()
        if kind != "blob":
            raise RuntimeError("unexpected original module tree entry")
        relative = name.decode("utf-8")
        path = ROOT / relative
        raw = os.readlink(path).encode() if mode == "120000" else path.read_bytes()
        original_blob = hashlib.sha1(b"blob " + str(len(raw)).encode() + b"\0" + raw).hexdigest()
        if original_blob != blob:
            raise RuntimeError("materialized tracked source differs: " + relative)
        files.append({"path": relative, "mode": mode, "gitBlob": blob,
                      "bytes": len(raw), "sha256": sha(raw)})
    return {"schema": "pro02-native-style-original-source-manifest-v1",
            "sourceCommit": PIN, "sourceTree": git("rev-parse", PIN + "^{tree}"),
            "files": files, "totalBytes": sum(row["bytes"] for row in files)}


def main():
    # A second launch cannot enter this cohort or replace its original files.
    EVIDENCE.mkdir(parents=False, exist_ok=False)
    started = stamp()
    started_monotonic = time.monotonic()
    write_json(EVIDENCE / "running.json", {"pid": os.getpid(), "startedAtUTC": started,
                                          "sourceCommit": PIN, "selectedMethods": SELECTORS})
    env = os.environ.copy()
    env.update(ENVIRONMENT)
    result = {"schema": "pro02-native-style-selected-result-v1", "sourceCommit": PIN,
              "selectedMethods": SELECTORS, "testStarted": False, "exitCode": None,
              "error": None, "runtimeQualified": False, "keyboardActivated": False}
    try:
        if git("rev-parse", "HEAD") != PIN or git("status", "--porcelain"):
            raise RuntimeError("expected exact clean style source")
        if "GOWORK" in os.environ:
            raise RuntimeError("unexpected GOWORK override; original root discovery required")
        cache_existed = pathlib.Path(ENVIRONMENT["GOCACHE"]).exists()
        manifest = source_manifest()
        manifest_sha = write_json(EVIDENCE / "source-manifest.json", manifest)
        go_version = subprocess.check_output([str(GO), "version"], cwd=CWD, env=env, text=True).strip()
        go_env = json.loads(subprocess.check_output(
            [str(GO), "env", "-json", "GOWORK", "GOMOD", "GOVERSION", "GOOS", "GOARCH",
             "GOFLAGS", "GOTOOLCHAIN", "GOPATH", "GOMODCACHE", "GOCACHE"],
            cwd=CWD, env=env, text=True))
        if go_env.get("GOWORK") != str(ROOT / "go.work"):
            raise RuntimeError("wrong original Go workspace selected")
        # Reuse the fully retained R1 metadata inspection without repeating the
        # optional go-list command that appended unused go.mod checksums. R1 ran
        # no tests; its exact single-file delta was preserved and restored.
        prior_preparation = EVIDENCE.parent / "style-r1"
        delta_raw = (prior_preparation / "preparation-delta.json").read_bytes()
        delta = json.loads(delta_raw)
        if (delta["sourceCommit"] != PIN or delta["testsDispatched"] is not False
                or delta["changedTrackedPaths"] != ["go.work.sum"]
                or sha((ROOT / "go.work.sum").read_bytes()) != delta["beforeSHA256"]):
            raise RuntimeError("original dependency metadata restoration is not exact")
        module_graph = (prior_preparation / "module-graph.jsonl").read_bytes()
        module_graph_stderr = (prior_preparation / "module-graph.stderr").read_bytes()
        if sha(module_graph) != delta["moduleGraphSHA256"]:
            raise RuntimeError("retained module graph changed")
        (EVIDENCE / "module-graph.jsonl").write_bytes(module_graph)
        (EVIDENCE / "module-graph.stderr").write_bytes(module_graph_stderr)
        if git("status", "--porcelain"):
            raise RuntimeError("original source changed before selected test")
        prior = pathlib.Path("/mnt/development/projects/evidence/pro02-source-structural-peer-20261201/peer-r3/input.json")
        input_data = {
            "schema": "pro02-native-style-selected-input-v1", "sourceCommit": PIN,
            "sourceTree": manifest["sourceTree"], "productionBase": BASE,
            "sourceDelta": git("diff", BASE, PIN, "--name-only").splitlines(),
            "command": COMMAND, "cwd": str(CWD), "selectedMethods": SELECTORS,
            "environment": ENVIRONMENT, "actualGoEnvironment": go_env, "toolchain": go_version,
            "goBinarySHA256": sha(GO.read_bytes()), "sourceManifestSHA256": manifest_sha,
            "moduleGraphSHA256": sha(module_graph), "moduleGraphStderrSHA256": sha(module_graph_stderr),
            "moduleGraphInspection": {"source": str(prior_preparation / "module-graph.jsonl"),
                                      "context": "retained pre-test inspection; no changed module requirements; automatic checksum delta restored",
                                      "preparationDeltaSHA256": sha(delta_raw),
                                      "originalPreparationResultSHA256": sha((prior_preparation / "result.json").read_bytes())},
            "originalWorkspaceSHA256": sha((ROOT / "go.work").read_bytes()),
            "originalWorkspaceSumSHA256": sha((ROOT / "go.work.sum").read_bytes()),
            "qualifiedRecipeInput": {"path": str(prior), "sha256": sha(prior.read_bytes())},
            "cacheExistedBeforePreflight": cache_existed,
            "cachePolicy": "reuse original qualified path; same derivative cache may be recreated if absent",
            "startedAtUTC": started, "freeBytesBefore": shutil.disk_usage(ROOT).free,
            "runnerSHA256": sha(pathlib.Path(__file__).read_bytes()),
            "originalCohortsSelected": False, "runtimeQualified": False, "keyboardActivated": False,
        }
        result["inputSHA256"] = write_json(EVIDENCE / "input.json", input_data)
        result["testStarted"] = True
        with (EVIDENCE / "go-test.log").open("xb") as log:
            executed = subprocess.run(COMMAND, cwd=CWD, env=env, stdout=log,
                                      stderr=subprocess.STDOUT, timeout=1800)
            result["exitCode"] = executed.returncode
        output = (EVIDENCE / "go-test.log").read_text(errors="replace")
        result["logSHA256"] = sha((EVIDENCE / "go-test.log").read_bytes())
        result["verdicts"] = [line for line in output.splitlines()
                              if line.startswith(("=== RUN   Test", "--- PASS: Test", "--- FAIL: Test", "ok  ", "FAIL", "PASS"))]
        result["passedMethods"] = [name for name in SELECTORS if "--- PASS: " + name + " (" in output]
        result["sourceUnchanged"] = git("rev-parse", "HEAD") == PIN and not git("status", "--porcelain")
        after = source_manifest()
        result["fullSourceBytesUnchanged"] = after == manifest
        result["accepted"] = (result["exitCode"] == 0 and result["passedMethods"] == SELECTORS
                              and result["sourceUnchanged"] and result["fullSourceBytesUnchanged"])
    except BaseException as failure:
        result["error"] = type(failure).__name__ + ": " + str(failure)
        result["accepted"] = False
        log = EVIDENCE / "go-test.log"
        if log.exists():
            result["logSHA256"] = sha(log.read_bytes())
    finally:
        result["elapsedSeconds"] = round(time.monotonic() - started_monotonic, 3)
        result["finishedAtUTC"] = stamp()
        result["freeBytesAfter"] = shutil.disk_usage(ROOT).free
        write_json(EVIDENCE / "result.json", result)
    return 0 if result.get("accepted") else 1


if __name__ == "__main__":
    raise SystemExit(main())
