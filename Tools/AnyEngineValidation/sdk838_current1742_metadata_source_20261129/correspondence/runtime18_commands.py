"""Native-call adapter over the complete unchanged original 73bb Commands owner."""
from __future__ import annotations
import copy
import hashlib
import importlib.util
import json
import os
from pathlib import Path
import re
import time

OWNER_SHA = "73bb6a4f6dde58faa723c38fddd322b6a6ff356fbbee44ecdeb949a77d358e1a"

def require(ok, reason):
    if not ok:
        raise RuntimeError(reason)

def error(exc):
    return {"type": type(exc).__name__, "message": str(exc)}

def digest(path):
    with Path(path).open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()

def exclusive_json(path, value):
    data = (json.dumps(value, sort_keys=True, indent=2) + "\n").encode()
    fd = os.open(path, os.O_WRONLY | os.O_CREAT | os.O_EXCL | os.O_NOFOLLOW, 0o600)
    with os.fdopen(fd, "wb") as stream:
        stream.write(data)
        stream.flush()
        os.fsync(stream.fileno())

class NativeCommands:
    def __init__(self, evidence, root, receipt, developer_dir):
        self.evidence, self.root, self.receipt = Path(evidence), Path(root), receipt
        require(developer_dir == "/Applications/Xcode_27.app/Contents/Developer",
                "exact_original_hosted_xcode27_developer_directory")
        self.developer_dir = developer_dir
        self.current = None
        self.latest = None
        self.blocked = False
        self.resource_budget = None
        self.resource_original_shutil = None
        owner_path = Path(__file__).with_name("owned73bb.py")
        require(owner_path.resolve() == owner_path and digest(owner_path) == OWNER_SHA,
                "exact_original73bb_owner_required")
        spec = importlib.util.spec_from_file_location("runtime18_isolated_original73bb", owner_path)
        self.module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(self.module)
        self.original_write = self.module.write
        self.module.write = self.capture_write
        self.owner = self.module.Commands(self.evidence / "owned-commands", self.root)
        self.receipt.update(firstFailure=None, secondaryErrors=[],
                            allKnownGroupsClosed=True, commandCustodyBlocked=False,
                            originalCommandOwnerSHA256=OWNER_SHA)

    def attach_resources(self, budget):
        require(self.resource_budget is None and not self.owner.groups,
                "fresh_resource_budget_before_any_child_required")
        budget.install_file_limit()
        self.resource_budget = budget
        self.resource_original_shutil = self.module.shutil
        self.module.shutil = budget.poll_proxy(self.resource_original_shutil)

    def release_resources(self):
        if self.resource_budget is not None:
            self.module.shutil = self.resource_original_shutil
            self.resource_budget.close()
            self.resource_budget = None

    def latch(self, value):
        if self.receipt["firstFailure"] is None:
            self.receipt["firstFailure"] = copy.deepcopy(value)

    def capture_write(self, path, value):
        path = Path(path)
        approved = (self.current is not None and path.parent == self.current
                    and path.name in ("started.json", "interruption.json", "process-exit.json", "result.json"))
        if approved:
            self.latest = copy.deepcopy(value)
            prior = value.get("interruption") or value.get("spawnError")
            if prior is not None:
                self.latch(prior)
            elif value.get("cleanupErrors"):
                self.latch({"type": "OriginalOwnedCleanupFailure",
                            "message": json.dumps(value["cleanupErrors"], sort_keys=True)})
            elif value.get("commandStatus") == "FAIL_COMMAND":
                self.latch({"type": "OriginalNativeCommandFailure",
                            "message": "exitCode=" + str(value.get("exitCode")),
                            "argv": value.get("argv"), "exitCode": value.get("exitCode")})
            elif path.name == "result.json" and value.get("ownedGroupObservationStatus") != "ABSENT_ESRCH":
                self.latch({"type": "OriginalOwnedGroupUnresolved",
                            "message": str(value.get("ownedGroupObservationStatus"))})
        try:
            return self.original_write(path, value)
        except BaseException as exc:
            if approved:
                if self.receipt["firstFailure"] is None:
                    self.latch(error(exc))
                else:
                    self.receipt["secondaryErrors"].append({"phase": "original-exclusive-write", **error(exc)})
            raise

    def run(self, argv, name, cwd=None, environment=None, timeout=3600):
        require(self.resource_budget is not None and not self.blocked and self.receipt["firstFailure"] is None
                and self.receipt["allKnownGroupsClosed"], "native_no_new_command_barrier")
        require(re.fullmatch("[a-z0-9-]+", name) is not None, "fixed_original_native_command_name")
        require(not (self.evidence / (name + ".log")).exists()
                and not (self.evidence / (name + ".command.json")).exists(), "command_replay_forbidden")
        require(type(timeout) in (int, float) and 0 < timeout <= 3600,
                "original_bounded_native_command_ceiling")
        self.owner.cwd = Path(cwd) if cwd is not None else self.root
        self.owner.environment = dict(environment) if environment is not None else dict(os.environ)
        self.owner.environment["DEVELOPER_DIR"] = self.developer_dir
        self.owner.environment.setdefault("PATH", "/opt/homebrew/bin:/usr/local/bin:/usr/bin:/usr/sbin:/sbin")
        item = {"name": name, "argv": list(map(str, argv)), "cwd": str(self.owner.cwd),
                "timeoutSeconds": timeout, "started": time.time(), "status": "FAIL"}
        self.receipt["commands"].append(item)
        self.current = self.owner.root / name
        self.latest = None
        self.receipt.update(allKnownGroupsClosed=False, commandCustodyBlocked=True)
        try:
            self.resource_budget.begin_command(self.current / "original.log")
            # Armed before the unchanged owner starts; never extends its timeout.
            self.resource_budget.owned_command_deadline = time.monotonic() + timeout
            try:
                log, outcome = self.owner.run(item["argv"], name, timeout=timeout, checked=True, capacity=True)
            finally:
                self.resource_budget.owned_command_deadline = None
            require(outcome["status"] == "PASS_COMMAND"
                    and outcome["ownedGroupObservationStatus"] == "ABSENT_ESRCH"
                    and outcome["exitCode"] == 0, "actual_original_command_not_successful")
            item.update(pid=outcome["pid"], pgid=outcome["pgid"],
                        exitCode=outcome["exitCode"], elapsedSeconds=outcome["finishedAt"] - outcome["startedAt"],
                        minimumFreeBytes=outcome["minimumFreeBytes"], logSHA256=outcome["logSHA256"],
                        ownedGroupObservationStatus=outcome["ownedGroupObservationStatus"],
                        ownedGroupPresentAfterExit=False, status="PASS_EXIT_0",
                        originalOwnerResult=outcome)
            legacy_log = self.evidence / (name + ".log")
            fd = os.open(legacy_log, os.O_WRONLY | os.O_CREAT | os.O_EXCL | os.O_NOFOLLOW, 0o600)
            with log.open("rb") as incoming, os.fdopen(fd, "wb") as outgoing:
                while True:
                    data = incoming.read(1024**2)
                    if not data:
                        break
                    outgoing.write(data)
                outgoing.flush()
                os.fsync(outgoing.fileno())
            require(digest(legacy_log) == outcome["logSHA256"], "original_native_log_copy_changed")
            exclusive_json(self.evidence / (name + ".command.json"), item)
            self.resource_budget.check(force=True)
            return legacy_log
        except BaseException as exc:
            if self.latest is not None:
                item["lastOriginalOwnerOutcome"] = copy.deepcopy(self.latest)
            self.latch(error(exc))
            if self.receipt["firstFailure"] != error(exc):
                self.receipt["secondaryErrors"].append({"phase": "native-command-caller", **error(exc)})
            self.blocked = True
            self.owner.cancelled = True
            raise
        finally:
            closed = all(group in self.owner.absent_groups for group in self.owner.groups)
            self.receipt["allKnownGroupsClosed"] = closed
            self.receipt["commandCustodyBlocked"] = not closed
            self.receipt["ownedGroups"] = list(self.owner.groups)
            self.receipt["positivelyAbsentGroups"] = sorted(self.owner.absent_groups)
            if not closed:
                self.blocked = True
                self.owner.cancelled = True
            self.current = None
