"""Bounded observations around unchanged original SDK controllers.

This module grants no source, binary, resource, native or release acceptance.
It uses the controller's original process, argv, imports, signals and exit.
Only safe metadata produced by that real execution is retained. No log body,
environment or complete command argument is copied into diagnostics.
"""
from pathlib import Path
import argparse
import hashlib
import itertools
import json
import os
import re
import runpy
import shutil
import stat
import subprocess
import sys
import threading
import time


INTERVAL = 30.0
MAX_ENTRIES = 512
MAX_RECORDS = 48
MAX_JSON_BYTES = 262144
MAX_EVENT_BYTES = 8 * 1024 * 1024
SAFE_NAME = re.compile(r"^[A-Za-z0-9_.-]{1,180}$")
SAFE_VALUE = re.compile(r"^[A-Za-z0-9_.:+ /()-]{0,180}$")
PHASE_FIELDS = ("phase", "status", "source_sha", "run_id", "run_attempt",
                "configuration", "platform", "started_unix", "finished_unix",
                "full_sdk_accepted", "release_device_accepted",
                "release_simulator_accepted", "editor_ui_accepted")
COMMAND_FIELDS = ("started_at", "finished_at", "started_unix", "finished_unix",
                  "timeout_seconds", "returncode", "timed_out", "capacity_refusal")


def live_output(value):
    # A never-joined daemon must not hold Python's buffered stdout lock during
    # interpreter shutdown. Do not change the shared descriptor's flags.
    raw = ("SDK_OBSERVATION " + json.dumps(value, sort_keys=True, ensure_ascii=True) + "\n").encode()
    try:
        descriptor = sys.stdout.fileno()
        while raw:
            count = os.write(descriptor, raw)
            if count <= 0:
                break
            raw = raw[count:]
    except (OSError, ValueError, AttributeError):
        pass


def safe_fields(value, fields):
    result = {}
    if not isinstance(value, dict):
        return result
    for key in fields:
        item = value.get(key)
        if item is None or isinstance(item, (bool, int, float)):
            if key in value:
                result[key] = item
        elif isinstance(item, str) and SAFE_VALUE.fullmatch(item):
            result[key] = item
    return result


def read_record(path):
    """Only bounded, regular, unaliased JSON; a partial write is unknown."""
    try:
        if path.is_symlink() or not stat.S_ISREG(path.stat().st_mode):
            return {"observation": "not_regular"}, None
        if path.stat().st_size > MAX_JSON_BYTES:
            return {"observation": "over_size_limit"}, None
        with path.open("rb") as stream:
            raw = stream.read(MAX_JSON_BYTES + 1)
        if len(raw) > MAX_JSON_BYTES:
            return {"observation": "over_size_limit"}, None
        value = json.loads(raw)
        return {"bytes": len(raw), "sha256": hashlib.sha256(raw).hexdigest()}, value
    except FileNotFoundError:
        return {"observation": "absent"}, None
    except (ValueError, OSError):
        return {"observation": "unreadable_or_partial"}, None


def descendant_processes(pid):
    """Read PID/PPID/executable only. Credentials do not enter this child."""
    if pid is None:
        return {"observation": "controller_process_not_observed_in_snapshot_step"}
    try:
        completed = subprocess.run(
            ["/bin/ps", "-axo", "pid=,ppid=,comm="], capture_output=True,
            text=True, timeout=2,
            env={"PATH": "/usr/bin:/bin:/usr/sbin:/sbin", "LC_ALL": "C"})
        if completed.returncode:
            return {"observation": "ps_failed", "returncode": completed.returncode}
        rows = []
        for line in completed.stdout.splitlines()[:8192]:
            parts = line.strip().split(None, 2)
            if len(parts) != 3 or not parts[0].isdigit() or not parts[1].isdigit():
                continue
            name = Path(parts[2]).name
            if not SAFE_NAME.fullmatch(name):
                name = "non_ascii_executable_name"
            rows.append({"pid": int(parts[0]), "ppid": int(parts[1]), "executable": name})
        selected, parents = [], {pid}
        for _ in range(12):
            found = [row for row in rows if row["ppid"] in parents and row["pid"] not in parents]
            if not found:
                break
            selected.extend(found)
            parents.update(row["pid"] for row in found)
            if len(selected) >= MAX_RECORDS:
                break
        return {"controller_pid": pid, "descendants": selected[:MAX_RECORDS],
                "truncated": len(selected) > MAX_RECORDS,
                "controller_present_in_process_table": any(row["pid"] == pid for row in rows)}
    except (OSError, subprocess.TimeoutExpired):
        return {"observation": "ps_unavailable_or_timed_out"}


class Observer:
    def __init__(self, root, kind, controller_pid=None):
        self.root = Path(root).resolve()
        if kind not in ("debug", "iphoneos", "iphonesimulator"):
            raise ValueError("unsupported_observation_kind")
        prefix = "hosted-sdk" if kind == "debug" else "hosted-release-" + kind
        self.directories = [self.root / "build" / (prefix + suffix)
                            for suffix in ("-controller", "-evidence")]
        self.output = self.root / "build" / ("sdk-observability-" + kind)
        self.output.mkdir(parents=True, exist_ok=True)
        if self.output.is_symlink() or self.output.resolve() != self.output:
            raise ValueError("aliased_observation_directory")
        self.kind = kind
        self.controller_pid = controller_pid
        self.started = time.monotonic()
        self.stop = threading.Event()

    def write(self, name, value):
        raw = (json.dumps(value, sort_keys=True, ensure_ascii=True) + "\n").encode()
        temporary = self.output / (name + ".tmp")
        with temporary.open("wb") as stream:
            stream.write(raw)
        os.replace(temporary, self.output / name)

    def event(self, value):
        raw = json.dumps(value, sort_keys=True, ensure_ascii=True) + "\n"
        target = self.output / "EVENTS.jsonl"
        if not target.exists() or target.stat().st_size + len(raw) <= MAX_EVENT_BYTES:
            with target.open("a", encoding="utf-8") as stream:
                stream.write(raw)
        live_output(value)

    def snapshot(self, reason):
        phases, metadata, commands, limits = [], [], [], []
        for directory in self.directories:
            if directory.is_symlink() or not directory.is_dir() or directory.resolve() != directory:
                phases.append({"directory": directory.name, "observation": "absent_or_aliased"})
                continue
            for name in ("RESULT.json", "execution.json", "FINAL.json"):
                proof, value = read_record(directory / name)
                phases.append({"path": directory.name + "/" + name,
                               **proof, "recorded_fields": safe_fields(value, PHASE_FIELDS)})
            with os.scandir(directory) as stream:
                entries = list(itertools.islice(stream, MAX_ENTRIES + 1))
            if len(entries) > MAX_ENTRIES:
                limits.append({"directory": directory.name, "entry_limit": MAX_ENTRIES})
            candidates = []
            for entry in entries[:MAX_ENTRIES]:
                if not SAFE_NAME.fullmatch(entry.name) or entry.is_symlink():
                    continue
                if not (entry.name.endswith(".command.json") or entry.name.endswith(".stdout.log")
                        or entry.name.endswith(".stderr.log")):
                    continue
                if not entry.is_file(follow_symlinks=False):
                    continue
                info = entry.stat(follow_symlinks=False)
                candidates.append((info.st_mtime, entry.name, info.st_size))
            for modified, name, size in sorted(candidates, reverse=True)[:MAX_RECORDS]:
                item = {"path": directory.name + "/" + name, "bytes": size,
                        "modified_unix": modified}
                metadata.append(item)
                if name.endswith(".command.json"):
                    proof, value = read_record(directory / name)
                    # The original argv may contain privileged transport details.
                    # No argv, error text, private access value, or log body is retained.
                    commands.append({"path": item["path"], **proof,
                                     "recorded_fields": safe_fields(value, COMMAND_FIELDS)})
        metadata.sort(key=lambda item: item["modified_unix"], reverse=True)
        value = {"schema": "otzaria.original-sdk-observability/1", "kind": self.kind,
                 "reason": reason, "observed_unix": time.time(),
                 "observer_elapsed_seconds": time.monotonic() - self.started,
                 "observed_disk_free_bytes": shutil.disk_usage(self.root).free,
                 "phases": phases, "command_records": commands, "file_metadata": metadata,
                 "processes": descendant_processes(self.controller_pid), "discovery_limits": limits,
                 "grants_qualification": False, "log_contents_captured": False,
                 "environment_captured": False, "command_arguments_captured": False}
        self.write("LATEST.json", value)
        if not (self.output / "FIRST.json").exists():
            self.write("FIRST.json", value)
        self.event({"kind": self.kind, "event": reason, "observed_unix": value["observed_unix"],
                    "observer_elapsed_seconds": value["observer_elapsed_seconds"],
                    "observed_disk_free_bytes": value["observed_disk_free_bytes"],
                    "actual_phase_fields": [{"path": row["path"], **row["recorded_fields"]}
                                            for row in phases if row.get("recorded_fields")],
                    "recent_log_metadata": metadata[:8], "processes": value["processes"],
                    "grants_qualification": False})

    def run(self):
        while not self.stop.is_set():
            try:
                self.snapshot("periodic_actual_observation")
            except Exception as error:
                # Diagnostics never convert an original producer result. Do not
                # expose exception strings, paths or potential credential values.
                try:
                    self.event({"event": "observation_failed", "error_class": type(error).__name__,
                                "observed_unix": time.time(), "grants_qualification": False})
                except Exception:
                    pass
            self.stop.wait(INTERVAL)


def observed_controller(controller, arguments, observer):
    controller = Path(controller).resolve()
    original_argv, original_path = sys.argv, list(sys.path)
    sys.argv = [str(controller), *arguments]
    sys.path[0] = str(controller.parent)
    outcome = {"event": "controller_exit", "observed_unix": None,
               "grants_qualification": False}
    thread = threading.Thread(target=observer.run, name="sdk-readonly-observer", daemon=True)
    try:
        try:
            observer.event({"event": "controller_start", "controller": controller.name,
                            "controller_sha256": hashlib.sha256(controller.read_bytes()).hexdigest(),
                            "controller_pid": os.getpid(), "observed_unix": time.time(),
                            "grants_qualification": False})
        except Exception:
            pass
        try:
            thread.start()
        except RuntimeError:
            # An unavailable diagnostics thread cannot change the controller's
            # original process, result, signal handling or admission predicates.
            pass
        # Same main process, same signal dispositions and original script argv.
        # runpy also supplies the controller's original __file__ and __main__.
        runpy.run_path(str(controller), run_name="__main__")
        outcome["exit_kind"] = "normal_return"
    except SystemExit as error:
        outcome["exit_kind"] = "SystemExit"
        outcome["original_exit_code"] = error.code if isinstance(error.code, (int, type(None))) else "non_integer"
        raise
    except BaseException as error:
        outcome["exit_kind"] = type(error).__name__
        raise
    finally:
        observer.stop.set()
        # Never join/drain the daemon or launch a diagnostics subprocess here.
        # Original signal/timeout cleanup and SystemExit remain authoritative.
        outcome["observed_unix"] = time.time()
        try:
            observer.write("CONTROLLER_EXIT.json", outcome)
            live_output(outcome)
        except Exception:
            pass
        sys.argv, sys.path = original_argv, original_path


def main():
    parser = argparse.ArgumentParser(__doc__)
    parser.add_argument("--kind", required=True, choices=("debug", "iphoneos", "iphonesimulator"))
    parser.add_argument("--snapshot-only", action="store_true")
    args = parser.parse_args()
    root = Path(__file__).resolve().parents[2]
    observer = Observer(root, args.kind, None if args.snapshot_only else os.getpid())
    if args.snapshot_only:
        observer.snapshot("always_step_actual_observation")
        return
    name = "hosted_sdk_job.py" if args.kind == "debug" else "hosted_release_job.py"
    arguments = [] if args.kind == "debug" else ["--platform", args.kind]
    observed_controller(Path(__file__).with_name(name), arguments, observer)


if __name__ == "__main__":
    main()
