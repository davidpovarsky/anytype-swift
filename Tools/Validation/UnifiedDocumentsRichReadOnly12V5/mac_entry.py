"""Real Mac context for the original RichReadOnly12 component.

This is an unbound source candidate, not a Mac admission or source stager.
The original component, five source verifiers and two runtime helpers remain.
"""
import fcntl
import hashlib
import json
import os
from pathlib import Path
import platform
import re
import shutil
import signal
import stat
import sys
import time
import traceback

import component_process_core as core
import run_rich_readonly12_mac as component

SOURCE = "abcf24b403747a389e76bd86c957f9a19c33fc75"
ORIGINAL_CONTROL = "f988149c523168442acfe8d7ea389fd6be235814"
ROOT = Path("/Users/m1/builds/pinkha-noam-v5-ud-postmerge24-abcf-56df3cb9")
CONTROL = "Tools/Validation/UnifiedDocumentsRichReadOnly12V5"
HERE = Path(__file__).resolve().parent
STATE = Path("/Users/m1/.local/state/mac-storage")
GIB = 1024 ** 3


def controls():
    checkout = HERE.parents[2]
    assert checkout == ROOT / "checkout"
    assert checkout.resolve(strict=True) == checkout and not checkout.is_symlink()
    assert HERE == checkout / CONTROL
    index = json.loads((HERE / "CONTROL-INDEX.json").read_text())
    assert index["source"] == SOURCE and index["originControl"] == ORIGINAL_CONTROL
    for row in index["files"]:
        relative = Path(row["path"])
        assert not relative.is_absolute() and ".." not in relative.parts
        assert str(relative).startswith(CONTROL + "/")
        path = checkout / relative
        assert path.resolve(strict=True) == path and not path.is_symlink() and path.is_file()
        assert core.digest(path) == row["sha256"] and path.stat().st_size == row["bytes"]
        assert stat.S_IMODE(path.stat().st_mode) == row["mode"]
    return checkout, index


def environment():
    assert sys.platform == "darwin" and platform.machine() == "arm64" and os.getuid() == 501
    assert ROOT.resolve(strict=True) == ROOT and not ROOT.is_symlink()
    assert ROOT.stat().st_uid == 501 and (ROOT / ".storage-pin").is_file()
    for name in ("source", "checkout"):
        path = ROOT / name
        assert path.is_dir() and path.resolve(strict=True) == path and not path.is_symlink()
        assert path.stat().st_uid == 501
    config_path = ROOT / "native-config.json"
    assert config_path.is_file() and not config_path.is_symlink()
    config = json.loads(config_path.read_text())
    assert config["binding_state"] == "ROOT_REVIEWED_READY_FOR_SINGLE_MAC_ENTRY"
    assert config["source"] == SOURCE and config["root"] == str(ROOT)
    assert config["phase"] == "rich-readonly-postmerge24" and config["attempt"] == "attempt01"
    assert config["authorization"] and config["coordination"] and config["source_control_review"]
    assert Path(config["python"]).resolve(strict=True) == Path(sys.executable).resolve(strict=True)
    assert platform.node() == config["hostname"]
    assert re.fullmatch(r"[0-9a-f]{40}", config["control"])
    checkout, index = controls()
    sha = core.query(["/usr/bin/git", "--no-optional-locks", "-C", str(checkout), "rev-parse", "HEAD"])
    assert sha == config["control"]
    assert not core.query(["/usr/bin/git", "--no-optional-locks", "-C", str(checkout), "status", "--porcelain"])
    assert core.query(["/usr/bin/git", "-C", str(checkout), "merge-base", SOURCE, sha]) == SOURCE
    changed = core.query(["/usr/bin/git", "-C", str(checkout), "diff", "--name-only", SOURCE, sha]).splitlines()
    assert changed and all(path.startswith(CONTROL + "/") for path in changed)
    assert core.digest(ROOT / "SOURCE-MANIFEST.json") == component.MANIFEST_SHA
    # Real external admission evidence is immutable and separate from this source candidate.
    for key in ("source_control_review", "peer_forecast_receipt", "source_stage_receipt", "original_route_receipt"):
        row = config[key]
        relative = Path(row["path"])
        assert not relative.is_absolute() and ".." not in relative.parts
        path = ROOT / relative
        assert path.resolve(strict=True) == path and path.is_file() and not path.is_symlink()
        assert core.digest(path) == row["sha256"]
    return checkout, ROOT, sha, index, config_path, config


def run():
    checkout, root, sha, index, config_path, config = environment()
    assert time.time() < config["start_by_epoch"]
    cache = ROOT / "private-cache"
    if cache.exists():
        assert cache.resolve(strict=True) == cache and cache.stat().st_uid == 501
        assert not any(path.is_symlink() for path in cache.rglob("*")), "Unqualified pre-entry cache alias"
    route = json.loads((ROOT / config["original_route_receipt"]["path"]).read_text())
    assert route["originalRepository"] == "davidpovarsky/anytype-swift"
    assert route["originalControl"] == ORIGINAL_CONTROL and route["originalRunCount"] == 0
    assert route["originalObserverReturned"] is True
    assert route["carrierRunID"] == 49178616699 and route["carrierStatus"] == "completed"
    assert route["carrierPhysicalReturn"] is True and route["carrierNativeTests"] == 0
    assert 0 <= time.time() - route["readAtEpoch"] <= 90, "Fresh original-route observation is required"
    assert not (root / "ENTRY.json").exists() and not (root / "COORDINATOR-RESULT.json").exists()
    manifest = json.loads((root / "SOURCE-MANIFEST.json").read_text())
    before = component.source_check(root, manifest)
    rows = core.owned_snapshot(os.getpgrp(), {os.getpid(): {}})
    own = rows.get(os.getpid())
    assert own is not None and own["pid"] == os.getpid() and own["pgid"] == os.getpgrp()
    entry = {"at": core.utc(), "source": SOURCE, "control": sha, "controller": own,
        "root": str(root), "sourceInventory": before, "controllerSHA256": core.digest(component.__file__),
        "coreSHA256": core.digest(core.__file__), "returnSHA256": core.digest(HERE / "owned_return.py"),
        "entryBindingSHA256": core.digest(__file__), "controlIndexSHA256": core.digest(HERE / "CONTROL-INDEX.json"),
        "configSHA256": core.digest(config_path), "forecastRAMBytes": config["own_peak_ram_bytes"],
        "forecastNewBytes": config["own_new_bytes"], "workSeconds": config["work_seconds"],
        "originalControl": ORIGINAL_CONTROL, "environment": "real named Darwin host, UID501",
        "scope": "original Apple SwiftPM client/decoder/admission, not native engine/HTTP/UI"}
    core.atomic(root / "ENTRY.json", entry)
    result = {"source": SOURCE, "control": sha, "startedAt": core.utc(), "status": "FAILED"}
    code = 1
    previous_argv = sys.argv
    try:
        signal.signal(signal.SIGTERM, cancel)
        signal.signal(signal.SIGINT, cancel)
        sys.argv = [str(HERE / "run_rich_readonly12_mac.py"), str(config_path)]
        code = component.main()
        result.update(status="CONTROLLER_RETURNED", exitCode=code)
    except BaseException as error:
        result.update(error=repr(error), traceback=traceback.format_exc())
    finally:
        sys.argv = previous_argv
        result["finishedAt"] = core.utc()
        core.atomic(root / "COORDINATOR-RESULT.json", result)
    return code


def group_exists(pgid):
    try:
        os.killpg(pgid, 0)
        return True
    except ProcessLookupError:
        return False


def close():
    checkout, root, sha, index, config_path, config = environment()
    assert not (root / "RETURN-ENTRY.json").exists() and not (root / "INDEPENDENT-RETURN.json").exists()
    reader = core.owned_snapshot(os.getpgrp(), {os.getpid(): {}}).get(os.getpid())
    assert reader is not None and reader["pid"] == os.getpid() and reader["pgid"] == os.getpgrp()
    core.atomic(root / "RETURN-ENTRY.json", {"at": core.utc(), "identity": reader,
        "source": SOURCE, "control": sha, "exit": "EXTERNAL_CALLER_MUST_OBSERVE"})
    output = {"source": SOURCE, "control": sha, "at": core.utc(),
        "physicalReturn": False, "nativeActions": False, "signals": [],
        "ownedFutureRAMBytes": None, "ownedFutureNewBytes": None,
        "returnReaderIdentity": reader, "returnReaderExit": "EXTERNAL_CALLER_MUST_OBSERVE"}
    try:
        entry = json.loads((root / "ENTRY.json").read_text())
        assert entry["control"] == sha and entry["source"] == SOURCE
        assert entry["configSHA256"] == core.digest(config_path)
        original = json.loads((root / "evidence/attempt01/RESULT.json").read_text())
        assert original["source"] == SOURCE and original.get("finished_at")
        exact = {int(pid): value["seen"] for pid, value in original.get("owned_identities", {}).items()}
        identities = {entry["controller"]["pid"]: entry["controller"]}
        groups = set(exact)
        for seen in exact.values():
            for pid, row in seen.items():
                identities[int(pid)] = row
                groups.add(row["pgid"])
        assert all(isinstance(pgid, int) and pgid > 1 for pgid in groups)
        observations = []
        native_tool = re.compile(
            r"(?:^|[/\s])(?:swift|swiftc|swift-frontend|swift-driver|swift-test|swift-package|"
            r"swift-build-tool|clang|clang\+\+|xcodebuild|xctest|ld|ld-classic|libtool)(?:\s|$)")
        for _ in range(2):
            # Same original targeted helper, with all known births including moved groups.
            # killpg(0) independently refuses any surviving known group, even an unseen descendant.
            selector = min(groups) if groups else entry["controller"]["pid"]
            current = core.owned_snapshot(selector, identities)
            exact_alive = [row for pid, row in current.items()
                if pid in identities and row["birth"] == identities[pid]["birth"]]
            group_alive = [pgid for pgid in sorted(groups) if group_exists(pgid)]
            # A compiler can leave its first group before the monitor ever sees it.
            # The original full census must succeed; UNKNOWN cannot prove return.
            namespace_alive = [row for row in core.processes().values()
                if str(root) + "/" in row["command"] and native_tool.search(row["command"])]
            observations.append({"at": core.utc(), "exactAlive": exact_alive, "groupAlive": group_alive,
                "nativeNamespaceAlive": namespace_alive,
                "knownPIDs": sorted(identities), "knownGroups": sorted(groups)})
            time.sleep(0.2)
        output["observations"] = observations
        assert all(not x["exactAlive"] and not x["groupAlive"] and not x["nativeNamespaceAlive"]
                   for x in observations)
        assert original["physical_return"]
        plan_path = root / "evidence/attempt01/storage-plan.json"
        plan = json.loads(plan_path.read_text()) if plan_path.exists() else None
        lease_path = Path(original["lease_path"]) if original.get("lease_path") else None
        if lease_path:
            assert plan is not None and plan["workspace"] == str(root)
            assert lease_path == STATE / "leases" / (plan["job_key"] + ".json")
            assert lease_path.resolve(strict=True) == lease_path and not lease_path.is_symlink()
            lease = json.loads(lease_path.read_text())
            assert lease["state"] == "finished" and lease["physical_return"] is True
            assert lease["pid"] == entry["controller"]["pid"] and lease["agent_id"] == component.AGENT
            assert lease["conversation_id"] == component.CONVERSATION and lease["run"] == component.RUN
            output["leaseSHA256"] = core.digest(lease_path)
        if plan is not None:
            assert plan["workspace"] == str(root)
            key = plan["workspace_lock_key"]
            assert Path(key).name == key and key.endswith(".lock")
            path = STATE / "locks" / key
            assert path.is_file() and not path.is_symlink()
            with path.open("r+") as lock:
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


def cancel(signum, frame):
    raise KeyboardInterrupt("CI cancellation signal " + str(signum))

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

if __name__ == "__main__":
    assert sys.argv[1:] in (["run"], ["close"])
    sys.exit(run() if sys.argv[1] == "run" else close())
