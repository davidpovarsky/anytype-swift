#!/usr/bin/env python3
"""Run five new fixture-source admission checks with the unchanged original owner."""
import os
import sys
PYTHON = "/opt/homebrew/opt/python@3.12/bin/python3.12"
if sys.version_info[:2] != (3, 12):
    os.execv(PYTHON, [PYTHON, "-B", __file__])
sys.dont_write_bytecode = True
import ast
import base64
import fcntl
import hashlib
import importlib.util
import json
from pathlib import Path, PurePosixPath
import resource
import signal
import stat
import time
import traceback

ROOT = Path("/Users/m1/builds/pinkha-hanlin-63bc-fixture-admission-qualification-20261130-1")
FLOOR = 2 * 1024 ** 3
RESERVE = 128 * 1024 ** 2
OWNED = 16 * 1024 ** 2
CONTROL_ALLOWANCE = 4 * 1024 ** 2  # two bounded provider/control copies, charged within OWNED
ADMISSION = FLOOR + RESERVE + OWNED
START = time.monotonic()
LOCKS = (
    Path("/Users/m1/caches/hanlin-two-wave-native-app.lock"),
    Path("/Users/m1/caches/.scaleway-cache-maintenance.lock"),
)
FIELDS = ("st_dev", "st_ino", "st_mode", "st_uid", "st_gid", "st_nlink",
          "st_size", "st_mtime_ns", "st_ctime_ns")

def require(value, reason):
    if not value:
        raise ValueError(reason)

def digest(raw):
    return hashlib.sha256(raw).hexdigest()

def free():
    info = os.statvfs("/System/Volumes/Data")
    return info.f_bavail * info.f_frsize

def metadata(path):
    row = path.lstat()
    return {key: getattr(row, key) for key in FIELDS}

def relative(value):
    require(isinstance(value, str) and value and "\\" not in value and "\0" not in value,
            "literal relative input required")
    path = PurePosixPath(value)
    require(not path.is_absolute() and path.as_posix() == value
            and all(x not in ("", ".", "..") for x in value.split("/")),
            "noncanonical input")
    return value

def owned_bytes():
    if not ROOT.exists():
        return 0
    total = 0
    for directory, folders, files in os.walk(ROOT, followlinks=False):
        for name in folders + files:
            path = Path(directory) / name
            info = path.lstat()
            require(not stat.S_ISLNK(info.st_mode)
                    and (stat.S_ISREG(info.st_mode) or stat.S_ISDIR(info.st_mode)),
                    "unexpected owned entry")
            total += info.st_blocks * 512
    return total

def pulse(stage, staging=False):
    require(time.monotonic() - START < (45 if staging else 120),
            "bounded source fixture phase expired: " + stage)
    require(free() >= FLOOR + RESERVE, "source fixture live reserve exhausted")
    require(owned_bytes() + CONTROL_ALLOWANCE <= OWNED, "source fixture owned allocation exceeded")

def put(path, raw):
    path.parent.mkdir(parents=True, exist_ok=True, mode=0o700)
    require(path.parent.resolve(strict=True) == path.parent and ROOT in path.parents,
            "write escaped fresh fixture root")
    fd = os.open(path, os.O_WRONLY | os.O_CREAT | os.O_EXCL | os.O_NOFOLLOW, 0o600)
    with os.fdopen(fd, "wb") as stream:
        require(stream.write(raw) == len(raw), "whole source write required")
        stream.flush()
        os.fsync(stream.fileno())
    require(path.read_bytes() == raw, "source fixture whole readback differs")
    return {"path": str(path), "bytes": len(raw), "sha256": digest(raw)}

def put_json(path, value):
    return put(path, (json.dumps(value, indent=2, sort_keys=True) + "\n").encode())

def read_inputs(plan):
    result = {}
    for row in plan["inputs"]:
        path = ROOT / "source" / relative(row["path"])
        before = metadata(path)
        raw = path.read_bytes()
        after = metadata(path)
        require(before == after and stat.S_ISREG(after["st_mode"])
                and len(raw) == row["bytes"] and digest(raw) == row["sha256"],
                "whole original input changed: " + row["path"])
        require(hashlib.sha1(b"blob " + str(len(raw)).encode() + b"\0" + raw).hexdigest()
                == row["gitBlob"], "original Git input differs")
        result[row["path"]] = {"bytes": len(raw), "sha256": digest(raw),
                              "gitBlob": row["gitBlob"], "metadata": after}
    return result

def main(payload):
    require(sys.version_info[:2] == (3, 12) and os.getuid() == 501 and os.getgid() == 20
            and sys.platform == "darwin" and os.uname().machine == "arm64",
            "original Darwin arm64 Mac user and exact Python3.12 required")
    plan = payload["plan"]
    require(plan["root"] == str(ROOT) and plan["inputCount"] == 8
            and plan["inputBytes"] == 1782026 and plan["expectedCount"] == 5,
            "exact frozen finite test plan required")
    require(plan["resource"]["freshAdmissionBytes"] == ADMISSION
            and plan["resource"]["liveFloorBytes"] == FLOOR
            and plan["resource"]["ownedAllocationCapBytes"] == OWNED
            and plan["resource"]["concurrentReserveBytes"] == RESERVE
            and plan["resource"]["providerControlAllowanceBytes"] == CONTROL_ALLOWANCE
            and plan["resource"]["maximumBoundSentinelContentBytes"] == 2 * 1024 ** 2
            and plan["resource"]["stagingMaximumSeconds"] == 45
            and plan["resource"]["phaseMaximumSeconds"] == 120
            and plan["resource"]["childMaximumSeconds"] == plan["command"]["timeoutSeconds"] == 60,
            "reviewed fixture resource profile differs")
    require(ROOT.parent.resolve(strict=True) == ROOT.parent and not os.path.lexists(ROOT),
            "fresh physical source fixture namespace required")
    observed = free()
    print(json.dumps({"phase": "BEFORE_MKDIR", "freeBytes": observed,
                      "admissionBytes": ADMISSION, "root": str(ROOT)}), flush=True)
    require(observed >= ADMISSION, "fresh unchanged2GiB plus reserve admission refused")
    held = []
    receipt = {"schema": "pinkha-no-dns-fixture-five-source-actual-v1", "status": "FAIL",
               "inputCount": 8, "inputBytes": 1782026, "testsRequested": 5,
               "testsExecuted": 0, "compilerCommands": 0, "nativeCommands": 0,
               "acceptedMethodsReplayed": 0, "startedAt": time.time(),
               "freeBytesBefore": observed, "admissionBytes": ADMISSION,
               "resourceProfile": plan["resource"], "errors": []}
    owner = None
    created = False
    first = None
    before = None
    try:
        for path in LOCKS:
            fd = os.open(path, os.O_RDWR | os.O_NOFOLLOW)
            original = os.fstat(fd)
            require(stat.S_ISREG(original.st_mode) and original.st_size == 0
                    and original.st_uid == 501 and original.st_gid == 20,
                    "existing original lock identity required")
            try:
                fcntl.flock(fd, fcntl.LOCK_EX | fcntl.LOCK_NB)
            except BaseException:
                os.close(fd)
                raise
            held.append((fd, path, {key: getattr(original, key) for key in FIELDS}))
        ROOT.mkdir(mode=0o700)
        created = True
        (ROOT / "source").mkdir(mode=0o700)
        (ROOT / "fixtures").mkdir(mode=0o700)
        (ROOT / "output").mkdir(mode=0o700)
        control_raw = Path(__file__).read_bytes()
        require(len(control_raw) <= 2 * 1024 ** 2,
                "complete bound provider control exceeds its2MiB transport ceiling")
        receipt["providerSourceBytes"] = len(control_raw)
        receipt["providerSourceAllocatedBytes"] = Path(__file__).stat().st_blocks * 512
        require(receipt["providerSourceAllocatedBytes"] <= CONTROL_ALLOWANCE,
                "provider source allocation exceeds its charged allowance")
        receipt["executedControl"] = put(ROOT / "executed-control.original.py", control_raw)
        put_json(ROOT / "plan.original.json", plan)
        put_json(ROOT / "authorization.original.json", payload["authorization"])
        names = [row["path"] for row in plan["inputs"]]
        require(len(names) == len(set(names)) == len({x.casefold() for x in names}) == 8
                and set(payload["bodies"]) == set(names), "finite input membership differs")
        for row in plan["inputs"]:
            pulse("stage:" + row["path"], staging=True)
            text_body = payload["bodies"][row["path"]]
            require(isinstance(text_body, str), "whole UTF8 source string required")
            body = text_body.encode("utf-8")
            require(len(body) == row["bytes"] and digest(body) == row["sha256"],
                    "source transfer body differs")
            put(ROOT / "source" / relative(row["path"]), body)
        before = read_inputs(plan)
        put_json(ROOT / "source-before.json", before)
        parsed = []
        for name in plan["syntaxOnlySources"]:
            raw = (ROOT / "source" / name).read_bytes()
            ast.parse(raw, filename=name)
            parsed.append({"path": name, "bytes": len(raw), "sha256": digest(raw),
                           "result": "PASS_REAL_AST_PARSE"})
        require(len(parsed) == 3, "exact three Python syntax observations required")
        put_json(ROOT / "syntax.original.json", parsed)
        pulse("before-owner")
        original_owner = ROOT / "source/controls/owned73bb.py"
        require(digest(original_owner.read_bytes())
                == "73bb6a4f6dde58faa723c38fddd322b6a6ff356fbbee44ecdeb949a77d358e1a",
                "whole original owner differs")
        specification = importlib.util.spec_from_file_location("original73bb_fixture_owner", original_owner)
        core = importlib.util.module_from_spec(specification)
        specification.loader.exec_module(core)
        require(core.FLOOR == FLOOR, "original owner floor changed")
        require(plan["command"]["cwd"] == "source/inputs"
                and plan["inputEnvironment"] == {
                    "HANLIN_FIXTURE_VALIDATION_INPUT": "source/inputs",
                    "HANLIN_FIXTURE_VALIDATION_OUTPUT": "output"},
                "exact test module cwd and private input/output roles required")
        owner = core.Commands(ROOT / "commands", ROOT / "source/inputs")
        owner.environment.update(TMPDIR=str(ROOT / "fixtures"), PYTHONDONTWRITEBYTECODE="1",
                                 PYTHONPATH="",
                                 HANLIN_FIXTURE_VALIDATION_INPUT=str(ROOT / "source/inputs"),
                                 HANLIN_FIXTURE_VALIDATION_OUTPUT=str(ROOT / "output"))
        # A stricter per-file fixture/log bound, never a resource-floor substitution.
        resource.setrlimit(resource.RLIMIT_FSIZE, (2 * 1024 ** 2, 2 * 1024 ** 2))
        selected = plan["selectedTests"]
        prefix = "test_fixture_continuation.FixtureContinuationAdmissionTests."
        argv = [PYTHON, "-B", "-m", "unittest", "-v"] + [prefix + name for name in selected]
        require(argv == plan["command"]["argv"] and len(selected) == len(set(selected)) == 5,
                "only the five exact NEW source regressions may run")
        def interrupted(number, _frame):
            raise RuntimeError("owned source fixture interrupted by signal " + str(number))
        signal.signal(signal.SIGTERM, interrupted)
        signal.signal(signal.SIGINT, interrupted)
        def reserved_tick(_number, _frame):
            pulse("owned-test-live")
        signal.signal(signal.SIGALRM, reserved_tick)
        signal.setitimer(signal.ITIMER_REAL, 0.25, 0.25)
        log, terminal = owner.run(argv, "new-fixture-admission-five", 60)
        signal.setitimer(signal.ITIMER_REAL, 0)
        text = log.read_text()
        import re
        counts = re.findall(r"^Ran ([0-9]+) tests? in [0-9.]+s$", text, re.M)
        receipt["testsExecuted"] = int(counts[0]) if len(counts) == 1 else None
        passed = []
        for name in selected:
            matches = [line for line in text.splitlines()
                       if line.startswith(name + " (") and line.endswith(" ... ok")]
            require(len(matches) == 1, "exact original unittest method did not pass: " + name)
            passed.append(name)
        require(counts == ["5"] and re.search(r"^OK$", text, re.M)
                and terminal["status"] == "PASS_COMMAND" and terminal["exitCode"] == 0
                and terminal["ownedGroupObservationStatus"] == "ABSENT_ESRCH"
                and terminal["cleanupErrors"] == [],
                "five exact new unittest passes and positive closure required")
        receipt.update(status="PASS_FIVE_FIXTURE_ADMISSION_SOURCE_REGRESSIONS_NOT_PRODUCT_ACCEPTANCE",
                       passedMethods=passed, syntax=parsed,
                       command={"path": str(ROOT / "commands/new-fixture-admission-five/result.json"),
                                "sha256": digest((ROOT / "commands/new-fixture-admission-five/result.json").read_bytes())},
                       originalLog={"path": str(log), "bytes": log.stat().st_size,
                                    "sha256": digest(log.read_bytes())},
                       builderFloorWasUnchanged=True)
    except BaseException as exc:
        first = exc
        receipt["errors"].append({"type": type(exc).__name__, "reason": str(exc),
                                  "traceback": traceback.format_exc()})
    finally:
        signal.setitimer(signal.ITIMER_REAL, 0)
        if created:
            try:
                after = read_inputs(plan)
                put_json(ROOT / "source-after.json", after)
                require(after == before, "source inputs changed during the original tests")
                receipt["wholeInputsUnchanged"] = True
                pulse("final-readback")
            except BaseException as exc:
                receipt["errors"].append({"phase": "whole-input-readback",
                                          "type": type(exc).__name__, "reason": str(exc)})
        if owner is not None:
            receipt["ownedGroups"] = list(owner.groups)
            receipt["positivelyAbsentGroups"] = sorted(owner.absent_groups)
            if set(owner.groups) != owner.absent_groups:
                receipt["errors"].append({"phase": "owned-group-closure",
                                          "reason": "original owned group closure incomplete"})
        closures = []
        for fd, path, original in reversed(held):
            try:
                require({key: getattr(os.fstat(fd), key) for key in FIELDS} == original,
                        "existing lock metadata changed")
                fcntl.flock(fd, fcntl.LOCK_UN)
                closures.append({"path": str(path), "before": original,
                                 "after": metadata(path), "status": "RELEASED_UNCHANGED"})
            except BaseException as exc:
                receipt["errors"].append({"phase": "lock-release", "reason": str(exc)})
            finally:
                os.close(fd)
        receipt["locks"] = closures
        receipt["freeBytesAfter"] = free()
        receipt["ownedAllocatedBytes"] = owned_bytes()
        receipt["providerControlAllowanceBytes"] = CONTROL_ALLOWANCE
        receipt["totalOwnedChargedBytes"] = receipt["ownedAllocatedBytes"] + CONTROL_ALLOWANCE
        receipt["finishedAt"] = time.time()
        if receipt["errors"]:
            receipt["status"] = "FAIL"
        if created:
            reference = put_json(ROOT / "receipt.original.json", receipt)
            print(json.dumps({"status": receipt["status"], "receipt": reference,
                              "testsExecuted": receipt["testsExecuted"],
                              "errors": receipt["errors"],
                              "freeBytesAfter": receipt["freeBytesAfter"],
                              "ownedAllocatedBytes": receipt["ownedAllocatedBytes"]}), flush=True)
        else:
            print(json.dumps(receipt), flush=True)
    if first is not None or receipt["status"] != "PASS_FIVE_FIXTURE_ADMISSION_SOURCE_REGRESSIONS_NOT_PRODUCT_ACCEPTANCE":
        raise SystemExit(1)

if __name__ == "__main__":
    transport = r"""__HANLIN_PAYLOAD_UTF8__"""
    transport_raw = transport.encode("utf-8")
    require(len(transport_raw) == __HANLIN_PAYLOAD_BYTES__
            and digest(transport_raw) == "__HANLIN_PAYLOAD_SHA256__",
            "whole frozen UTF8 source payload differs")
    main(json.loads(transport))

