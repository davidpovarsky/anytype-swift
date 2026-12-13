"""Isolated GitHub binding for Lilach's original component controller.

No shared Mac state, simulator, service, producer, package or test-body edits.
The two process/return helpers remain byte-identical to the original handoff.
"""
import fcntl
import hashlib
import json
import os
from pathlib import Path
import shutil
import signal
import stat
import sys
import time
import traceback

import component_process_core as core
import run_rich_readonly12 as component

TRIGGER = "refs/heads/validate/notebook-rich-readonly12-daniel-20261213"
REPOSITORY = "davidpovarsky/anytype-swift"
SOURCE = "74af11991e595e39188e835d03ab8c62fec77bf7"
HERE = Path(__file__).resolve().parent
GIB = 1024 ** 3


def controls():
    checkout = Path(os.environ["GITHUB_WORKSPACE"]).resolve()
    assert HERE == checkout / "Tools/Validation/NotebookRichReadOnly12"
    index = json.loads((HERE / "CONTROL-INDEX.json").read_text())
    for row in index["files"]:
        path = checkout / row["path"]
        assert not path.is_symlink() and path.is_file()
        assert core.digest(path) == row["sha256"] and path.stat().st_size == row["bytes"]
        assert stat.S_IMODE(path.stat().st_mode) == row["mode"]
    return checkout, index


def environment():
    assert os.environ.get("GITHUB_ACTIONS") == "true"
    assert os.environ.get("GITHUB_EVENT_NAME") == "push"
    assert os.environ.get("GITHUB_REPOSITORY") == REPOSITORY
    assert os.environ.get("GITHUB_REF") == TRIGGER
    assert os.environ.get("GITHUB_RUN_ATTEMPT") == "1"
    assert os.environ.get("RUNNER_OS") == "macOS" and os.environ.get("RUNNER_ARCH") == "ARM64"
    run = os.environ["GITHUB_RUN_ID"]
    assert run.isdigit()
    checkout, index = controls()
    sha = core.query(["/usr/bin/git", "-C", str(checkout), "rev-parse", "HEAD"])
    assert sha == os.environ["GITHUB_SHA"]
    event = json.loads(Path(os.environ["GITHUB_EVENT_PATH"]).read_text())
    assert event["ref"] == TRIGGER and event["after"] == sha
    assert event["before"] == "0" * 40 and event["created"] is True and event.get("forced") is False
    assert event["repository"]["full_name"] == REPOSITORY and event["repository"]["private"] is False
    assert core.query(["/usr/bin/git", "-C", str(checkout), "merge-base", SOURCE, sha]) == SOURCE
    temporary = Path(os.environ["RUNNER_TEMP"]).resolve()
    root = temporary / ("notebook-rich-readonly12-74af11991e59-" + run + "-1")
    assert root.parent == temporary and root.resolve() == root
    return checkout, root, sha, index


def prepare(checkout, root, sha, index):
    assert not root.exists(), "a run namespace must be fresh; no repeat dispatch"
    root.mkdir(mode=0o700)
    manifest_path = HERE / "SOURCE-MANIFEST.json"
    manifest = json.loads(manifest_path.read_text())
    assert manifest["source"] == SOURCE and core.digest(manifest_path) == component.MANIFEST_SHA
    source = root / "source"
    source.mkdir(mode=0o700)
    for row in manifest["files"]:
        relative = Path(row["path"])
        assert not relative.is_absolute() and ".." not in relative.parts
        original = checkout / relative
        assert component.file_record(original) == {k: row[k] for k in ("bytes", "sha256", "mode", "blob")}
        tracked = core.query(["/usr/bin/git", "-C", str(checkout), "ls-files", "--stage", "--", row["path"]])
        assert tracked == row["mode"] + " " + row["blob"] + " 0\t" + row["path"]
        destination = source / relative
        destination.parent.mkdir(parents=True, mode=0o700, exist_ok=True)
        shutil.copyfile(original, destination)
        destination.chmod(0o755 if row["mode"] == "100755" else 0o644)
    shutil.copyfile(manifest_path, root / "SOURCE-MANIFEST.json")
    shutil.copytree(HERE, root / "controls")
    workflow = checkout / ".github/workflows/notebook-rich-readonly12.yml"
    shutil.copyfile(workflow, root / "controls/notebook-rich-readonly12.yml")
    core.atomic(root / ".storage-pin", {"owner": component.AGENT, "conversation": component.CONVERSATION,
        "source": SOURCE, "control": sha, "scope": "original rich-read-only twelve", "noCleanup": True})
    own = core.processes()[os.getpid()]
    entry = {"at": core.utc(), "source": SOURCE, "control": sha, "controller": own,
        "root": str(root), "runID": os.environ["GITHUB_RUN_ID"], "attempt": 1,
        "sourceInventory": component.source_check(root, manifest),
        "controllerSHA256": core.digest(HERE / "run_rich_readonly12.py"),
        "coreSHA256": core.digest(HERE / "component_process_core.py"),
        "returnSHA256": core.digest(HERE / "owned_return.py"),
        "controlIndexSHA256": core.digest(HERE / "CONTROL-INDEX.json"),
        "forecastRAMBytes": 2 * GIB, "forecastNewBytes": 3 * GIB,
        "workSeconds": 900, "workflowMinutes": 30,
        "scope": "original Apple SwiftPM client/decoder/admission, not native engine/HTTP/UI"}
    core.atomic(root / "ENTRY.json", entry)
    config = {"source": SOURCE, "phase": "rich-readonly-12", "attempt": "attempt01",
        "root": str(root), "hostname": core.query(["/bin/hostname"]),
        "disk_reserve_bytes": int(1.5 * GIB), "ram_reserve_bytes": int(1.5 * GIB),
        "peer_forecasts": [], "peer_ram_bytes": 0, "peer_new_bytes": 0,
        "authorization": "Notebook V3 owner + Gilad task: exact frozen74af Host9 and SDK3 only.",
        "coordination": "Fresh isolated GitHub job. No shared Mac entry or claimed foreign return.",
        "start_by_epoch": time.time() + 120,
        "own_peak_ram_bytes": 2 * GIB, "own_new_bytes": 3 * GIB, "work_seconds": 900,
        "toolchain": {
            "swift-version": "Apple Swift version 6.4 (swiftlang-6.4.0.34.1 clang-2100.3.34.1)\nTarget: arm64-apple-macosx27.0.0",
            "xcode-version": "Xcode 27.0\nBuild version 27A266a"}}
    core.atomic(root / "native-config.json", config)
    return root / "native-config.json"


def cancel(signum, frame):
    raise KeyboardInterrupt("CI cancellation signal " + str(signum))


def run():
    checkout, root, sha, index = environment()
    result = {"source": SOURCE, "control": sha, "startedAt": core.utc(), "status": "FAILED"}
    code = 1
    try:
        config = prepare(checkout, root, sha, index)
        signal.signal(signal.SIGTERM, cancel)
        signal.signal(signal.SIGINT, cancel)
        sys.argv = [str(HERE / "run_rich_readonly12.py"), str(config)]
        code = component.main()
        result.update(status="CONTROLLER_RETURNED", exitCode=code)
    except BaseException as error:
        result.update(error=repr(error), traceback=traceback.format_exc())
    finally:
        result["finishedAt"] = core.utc()
        if root.is_dir():
            core.atomic(root / "COORDINATOR-RESULT.json", result)
    return code


def retain_public_compile(root, original):
    witness = original.get("public_api_compile")
    if not witness:
        return None
    retained = root / "public-api-compile"
    retained.mkdir(mode=0o700)
    rows = []
    for key in ("object", "filelist"):
        source = Path(witness[key])
        assert source.resolve(strict=True).is_relative_to(root / "private-cache/scratch")
        assert not source.is_symlink() and core.digest(source) == witness[key + "_sha256"]
        assert source.stat().st_size <= 16 * 1024**2, "finite public compile retention"
        target = retained / source.name
        shutil.copyfile(source, target)
        assert core.digest(source) == core.digest(target) == witness[key + "_sha256"]
        rows.append({"original": str(source), "retained": str(target),
            "bytes": target.stat().st_size, "sha256": core.digest(target)})
    return rows


def close():
    checkout, root, sha, index = environment()
    assert root.is_dir(), "no new work is started by close"
    output = {"source": SOURCE, "control": sha, "at": core.utc(),
        "physicalReturn": False, "nativeActions": False, "signals": [],
        "ownedFutureRAMBytes": None, "ownedFutureNewBytes": None}
    try:
        entry = json.loads((root / "ENTRY.json").read_text())
        assert entry["control"] == sha and entry["source"] == SOURCE
        original = json.loads((root / "evidence/attempt01/RESULT.json").read_text())
        assert original["source"] == SOURCE
        exact = {int(pid): value["seen"] for pid, value in original.get("owned_identities", {}).items()}
        identities = {entry["controller"]["pid"]: entry["controller"]}
        groups = set(exact)
        for seen in exact.values():
            for pid, row in seen.items():
                identities[int(pid)] = row
                groups.add(row["pgid"])
        observations = []
        for _ in range(2):
            current = core.processes()
            exact_alive = [row for pid, row in current.items()
                if pid in identities and row["birth"] == identities[pid]["birth"]]
            group_alive = [row for row in current.values() if row["pgid"] in groups]
            observations.append({"at": core.utc(), "exactAlive": exact_alive, "groupAlive": group_alive})
            time.sleep(0.2)
        output["observations"] = observations
        assert all(not x["exactAlive"] and not x["groupAlive"] for x in observations)
        assert original["physical_return"]
        lease_path = Path(original["lease_path"]) if original.get("lease_path") else None
        if lease_path:
            assert lease_path.resolve(strict=True).is_relative_to(root / "owned-state/leases")
            lease = json.loads(lease_path.read_text())
            assert lease["state"] == "finished" and lease["physical_return"] is True
            output["leaseSHA256"] = core.digest(lease_path)
        plan_path = root / "evidence/attempt01/storage-plan.json"
        if plan_path.exists():
            plan = json.loads(plan_path.read_text())
            with (root / "owned-state/locks" / plan["workspace_lock_key"]).open("a") as lock:
                fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
                output["workspaceLockFree"] = True
        manifest = json.loads((root / "SOURCE-MANIFEST.json").read_text())
        output["sourceAfter"] = component.source_check(root, manifest)
        controls()
        output["publicCompileRetention"] = retain_public_compile(root, original)
        output.update(physicalReturn=True, ownedFutureRAMBytes=0, ownedFutureNewBytes=0,
            originalComponentPass=original["component_pass"],
            originalResultSHA256=core.digest(root / "evidence/attempt01/RESULT.json"))
    except BaseException as error:
        output.update(error=repr(error), traceback=traceback.format_exc())
    output["finishedAt"] = core.utc()
    core.atomic(root / "INDEPENDENT-RETURN.json", output)
    print(json.dumps(output, ensure_ascii=False))
    return 0 if output["physicalReturn"] else 1


if __name__ == "__main__":
    assert sys.argv[1:] in (["run"], ["close"])
    sys.exit(run() if sys.argv[1] == "run" else close())
