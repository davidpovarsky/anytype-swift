"""Explicit hosted current-product owner; no compiler, source writes or Mac impersonation."""
from __future__ import annotations
import ctypes
import hashlib
import json
import os
from pathlib import Path, PurePosixPath
import platform
import pwd
import re
import shutil
import stat
import sys
import time

MIB = 1024 ** 2
GIB = 1024 ** 3
FLOOR = 2 * GIB
RESERVE = 128 * MIB
REPOSITORY = "davidpovarsky/anytype-swift"
BRANCH = "refs/heads/codex/chatgpt-wave15-final-20261125"
WORKFLOW = ".github/workflows/pinkha-current-miniapps.yml"
PREFIX = "Tools/PinkhaHostedMiniApps"
STAT = ("st_dev", "st_ino", "st_mode", "st_uid", "st_gid", "st_nlink", "st_size", "st_mtime_ns", "st_ctime_ns")
PROTECTED = "2F225B23-3149-4384-906F-8865483CBE41"

def require(value, message):
    if not value:
        raise ValueError(message)

def decode(body):
    def unique(items):
        result = {}
        for key, value in items:
            require(key not in result, "Repeated JSON key")
            result[key] = value
        return result
    return json.loads(body, object_pairs_hook=unique,
                      parse_constant=lambda x: (_ for _ in ()).throw(ValueError("Nonfinite JSON number")))

def sha(body):
    return hashlib.sha256(body).hexdigest()

def git_blob(body):
    return hashlib.sha1(b"blob " + str(len(body)).encode() + b"\0" + body).hexdigest()

def relative(value):
    require(isinstance(value, str) and value and "\\" not in value and "\0" not in value,
            "Literal relative path required")
    p = PurePosixPath(value)
    require(not p.is_absolute() and p.as_posix() == value and
            all(x not in ("", ".", "..") for x in value.split("/")), "Unsafe relative path")
    return value

def physical(path, directory=False):
    path = Path(path)
    require(path.is_absolute() and path.resolve(strict=True) == path and not path.is_symlink(),
            "Physical absolute path required")
    m = path.lstat()
    require(stat.S_ISDIR(m.st_mode) if directory else stat.S_ISREG(m.st_mode), "Unexpected physical type")
    return path

def stable(path, reference, pulse=lambda _: None, maximum=32 * MIB, keep=True):
    path = physical(path)
    require(type(reference["bytes"]) is int and 0 <= reference["bytes"] <= maximum
            and re.fullmatch(r"[0-9a-f]{64}", reference["sha256"]), "Exact bounded whole reference required")
    fd = os.open(path, os.O_RDONLY | os.O_NOFOLLOW)
    chunks, h, count = [], hashlib.sha256(), 0
    try:
        before = os.fstat(fd)
        require(before.st_size == reference["bytes"], "Whole input length differs")
        while True:
            pulse("whole-input:" + path.name)
            part = os.read(fd, MIB)
            if not part:
                break
            count += len(part)
            require(count <= reference["bytes"], "Whole input grew")
            h.update(part)
            if keep:
                chunks.append(part)
        after, named = os.fstat(fd), path.lstat()
        require(all(getattr(before, k) == getattr(after, k) == getattr(named, k) for k in STAT),
                "Whole input metadata changed")
        require(count == reference["bytes"] and h.hexdigest() == reference["sha256"], "Whole input identity differs")
        return b"".join(chunks) if keep else None
    finally:
        os.close(fd)

def put(path, body, pulse=lambda _: None, mode=0o600):
    path = Path(path)
    require(isinstance(body, bytes) and path.is_absolute(), "Literal owned output required")
    path.parent.mkdir(parents=True, exist_ok=True, mode=0o700)
    physical(path.parent, True)
    require(not os.path.lexists(path), "Create-only evidence output required")
    pulse("write:" + path.name)
    fd = os.open(path, os.O_WRONLY | os.O_CREAT | os.O_EXCL | os.O_NOFOLLOW, 0o600)
    with os.fdopen(fd, "wb") as stream:
        view = memoryview(body)
        while view:
            pulse("write:" + path.name)
            n = stream.write(view[:MIB])
            require(n > 0, "Complete evidence write required")
            view = view[n:]
        stream.flush()
        os.fchmod(stream.fileno(), mode)
        os.fsync(stream.fileno())
    ref = {"path": str(path), "bytes": len(body), "sha256": sha(body)}
    stable(path, ref, pulse, max(len(body), 1), keep=False)
    return ref

def write(path, value, pulse=lambda _: None):
    return put(path, (json.dumps(value, indent=2, sort_keys=True, allow_nan=False) + "\n").encode(), pulse)

def mac_memory():
    require(sys.platform == "darwin" and os.uname().machine == "arm64", "Actual hosted Apple silicon required")
    lib = ctypes.CDLL("/usr/lib/libSystem.B.dylib")
    lib.mach_host_self.restype = ctypes.c_uint32
    lib.host_page_size.argtypes = [ctypes.c_uint32, ctypes.POINTER(ctypes.c_uint32)]
    lib.host_page_size.restype = ctypes.c_int
    lib.host_statistics.argtypes = [ctypes.c_uint32, ctypes.c_int, ctypes.POINTER(ctypes.c_uint32), ctypes.POINTER(ctypes.c_uint32)]
    lib.host_statistics.restype = ctypes.c_int
    host = lib.mach_host_self()
    page, data, count = ctypes.c_uint32(), (ctypes.c_uint32 * 15)(), ctypes.c_uint32(15)
    require(lib.host_page_size(host, ctypes.byref(page)) == 0 and page.value in (4096, 16384), "Original Mach page size")
    require(lib.host_statistics(host, 2, data, ctypes.byref(count)) == 0 and count.value >= 12, "Original Mach VM counters")
    free, inactive = int(data[0]) * page.value, int(data[2]) * page.value
    return {"availableBytes": free + inactive, "freeBytes": free, "inactiveBytes": inactive,
            "pageBytes": page.value, "flavor": 2, "counterCount": count.value,
            "method": "Mach HOST_VM_INFO free_count plus inactive_count; no purgeable double count"}

def environment(developer_directory):
    require(platform.system() == "Darwin" and platform.machine() == "arm64"
            and sys.version_info[:2] == (3, 12), "Actual hosted Darwin arm64 Python3.12 required")
    require(os.environ.get("GITHUB_ACTIONS") == "true" and os.environ.get("RUNNER_OS") == "macOS"
            and os.environ.get("RUNNER_ARCH") == "ARM64"
            and os.environ.get("GITHUB_REPOSITORY") == REPOSITORY
            and os.environ.get("GITHUB_EVENT_NAME") == "push" and os.environ.get("GITHUB_REF") == BRANCH,
            "Only the exact repository-owned hosted request push is admitted")
    require(os.environ.get("GITHUB_WORKFLOW_REF") == REPOSITORY + "/" + WORKFLOW + "@" + BRANCH,
            "Exact new hosted MiniApps workflow identity required")
    for name in ("GITHUB_RUN_ID", "GITHUB_RUN_ATTEMPT"):
        require(re.fullmatch(r"[1-9][0-9]*", os.environ.get(name, "")), "Actual hosted run identity required")
    require(re.fullmatch(r"[0-9a-f]{40}", os.environ.get("GITHUB_SHA", "")), "Actual workflow source SHA required")
    require(os.environ.get("GITHUB_JOB") == "miniapps", "One selected complete journey per hosted job")
    uid, gid = os.getuid(), os.getgid()
    require(uid == os.geteuid() and gid == os.getegid() and uid > 0, "Actual non-root hosted account required")
    home = physical(Path(pwd.getpwuid(uid).pw_dir), True)
    require(home == physical(Path.home(), True) and home.stat().st_uid == uid, "Actual hosted home differs")
    workspace = physical(Path(os.environ["GITHUB_WORKSPACE"]), True)
    temporary = physical(Path(os.environ["RUNNER_TEMP"]), True)
    require(workspace.stat().st_uid == temporary.stat().st_uid == uid, "Current hosted roots have another owner")
    require(isinstance(developer_directory, str) and developer_directory.startswith("/Applications/Xcode")
            and developer_directory.endswith(".app/Contents/Developer"), "Qualified exact installed Xcode path is unbound")
    developer = physical(Path(developer_directory), True)
    require(os.environ.get("DEVELOPER_DIR") == str(developer), "The exact admitted developer path must be selected")
    return {"schema": "pinkha-hosted-miniapps-context-v1",
            "executionEnvironment": "GitHub-Actions-owned-current-miniapps",
            "repository": REPOSITORY, "workflowPath": WORKFLOW,
            "workflowSourceCommit": os.environ["GITHUB_SHA"],
            "runID": os.environ["GITHUB_RUN_ID"], "runAttempt": os.environ["GITHUB_RUN_ATTEMPT"],
            "job": "miniapps", "runnerName": os.environ.get("RUNNER_NAME"),
            "runnerUID": uid, "runnerGID": gid, "home": str(home), "workspace": str(workspace),
            "runnerTemp": str(temporary), "developerDir": str(developer),
            "architecture": platform.machine(), "platform": platform.system(),
            "pythonExecutable": str(Path(sys.executable).resolve()), "pythonVersion": sys.version,
            "scalewayIdentityOrLocksClaimed": False}
def request_input(path, controls_root, require_ready=True):
    controls_root = physical(controls_root, True)
    path = physical(path)
    require(path == controls_root / PREFIX / "requests/current-miniapps.json", "Exact isolated request path required")
    body = path.read_bytes()
    require(len(body) <= 32 * MIB, "Finite complete three-artifact request required")
    value = decode(body)
    require(value["schema"] == "pinkha-hosted-miniapps-request-v1", "Unknown hosted MiniApps request")
    if require_ready:
        require(value["ready"] is True and isinstance(value["rootWindow"], str)
                and re.fullmatch(r"[A-Za-z0-9-]{12,160}", value["rootWindow"]), "Root-reviewed active window required")
    require(value["profile"] in ("mounted-eight", "heart-files-and-isolation", "any-files-and-account-isolation")
            and value["builds"] == value["packageResolution"] == value["nativeGeneration"] == 0,
            "Only one exact original prebuilt journey is admitted")
    policy = value["resources"]
    require(policy["liveFloorBytes"] == FLOOR and policy["concurrentReserveBytes"] == RESERVE
            and policy["phaseSeconds"] == 19800 and policy["cleanupSeconds"] == 600
            and policy["maximumDirectCommands"] == 256
            and policy["memoryAdmissionBytes"] == 512 * MIB and policy["memoryLiveBytes"] == 256 * MIB
            and policy["inputSeconds"] == 1800 and policy["controllerReserveSeconds"] == 300,
            "Explicit hosted window preserves original floors, child timeouts and command ceiling")
    require(policy["executionWindowGranted"] is True
            and isinstance(policy["actualProductAndSimulatorAllocationBound"],dict),
            "Root-qualified actual whole-product and runtime allocation evidence is unbound")
    require(value["productContract"]["resources"] == policy and value["productContract"]["ready"] is True,
            "One original owner budget and ready current product contract required")
    source = value["appSource"]
    require(re.fullmatch(r"[0-9a-f]{40}", source["commit"] or "")
            and re.fullmatch(r"[0-9a-f]{40}", source["tree"] or "")
            and source == value["productContract"]["app"]["source"], "Actual successful App source is unbound")
    require(value["nativeManifestSHA256"] == "49d16088d17372efa88a26c6415013e65fdc6dd8932331bf42c606fa81d73b35",
            "Current native source identity differs")
    require(value["productContract"]["fixtureCheckout"]["requiredCommit"] == source["commit"],
            "Fixture checkout must be the exact compiled App source")
    require(value["runtime"] == value["productContract"]["runtime"]
            and value["runtime"]["identifier"] == "com.apple.CoreSimulator.SimRuntime.iOS-27-0"
            and value["runtime"]["version"] == "27.0" and value["runtime"]["architecture"] == "arm64"
            and value["runtime"]["family"] == "ipad"
            and value["runtime"]["deviceType"] == "com.apple.CoreSimulator.SimDeviceType.iPad-Pro-13-inch-M5-12GB"
            and re.fullmatch(r"[A-Za-z0-9]+", value["runtime"]["build"] or ""),
            "Actual current original iPad runtime/build identity is unbound")
    require(value["toolchain"]["runnerLabel"] == "xcode-27"
            and re.fullmatch(r"Xcode 27\.[0-9]+\nBuild version [A-Za-z0-9]+", value["toolchain"]["xcode"] or "")
            and isinstance(value["toolchain"]["swift"], str) and "Swift version 6.4" in value["toolchain"]["swift"],
            "Whole actual current App toolchain strings are required")
    source_mode = value["productContract"]["app"].get("sourceMode", "packages-v1")
    reuse_mode = value["productContract"]["companion"].get("lifetimeAcceptanceMode", "current-five-v1")
    require(source_mode in ("packages-v1", "application-v1")
            and value.get("sourceMode", "packages-v1") == source_mode
            and reuse_mode in ("current-five-v1", "reused-unmodified-five-v1"),
            "Explicit original Application/packages and focused receipt modes required")
    if source_mode == "application-v1":
        app = value["productContract"]["app"]
        require(reuse_mode == "reused-unmodified-five-v1"
                and isinstance(app.get("application"), dict)
                and isinstance(app["application"].get("inputSpecification"), dict)
                and isinstance(app["application"].get("sourceContract"), dict)
                and isinstance(app["application"].get("sourceWitnesses"), dict)
                and isinstance(value["productContract"].get("sourceCompatibilityProof"), dict)
                and isinstance(value["productContract"].get("compatibilityPrimarySources"), dict)
                and len(value["productContract"]["compatibilityPrimarySources"]) == 2
                and all(isinstance(row, dict) for row in value["productContract"]["compatibilityPrimarySources"].values())
                and (value["productContract"]["sdk"]["applicationRevision"] !=
                     "31e2b2e15ed7498cf9555235290abed8d5cb616f" or
                     isinstance(value["productContract"].get("sourceCompatibilityInstallerFollower"), dict)),
                "Full actual Application graph/source and explicit companion compatibility are unbound")
    rows = value["controlFiles"]
    required_controls = {
        PREFIX + "/run_hosted_miniapps.py", PREFIX + "/hosted_context.py",
        PREFIX + "/hosted_inputs.py", PREFIX + "/hosted_runtime.py",
        PREFIX + "/run_hosted_mounted.py", PREFIX + "/run_hosted_files.py",
        PREFIX + "/current_mounted_admission.py", PREFIX + "/current_file_isolation_admission.py",
        PREFIX + "/current_file_isolation_selection.py", PREFIX + "/current_file_isolation_results.py",
        PREFIX + "/data/sdk-physical-map.original.json",
        "Tools/CurrentAnySwiftAcceptance/owned73bb.py",
        "Tools/AnyEngineValidation/w3_native_apple_device_continuation_20261129/mac/runtime_identity.py",
        "Tools/MiniApps/receipt_admission.py", "Tools/MiniApps/run_receipt_acceptance.py",
        "Tools/MiniApps/acceptance_profile.py", "Tools/AnyEnginePort/native_ui_transition_contract.py",
        "Tools/MiniApps/selection.py", "Tools/MiniApps/simulator_entitlements.py",
        "Tools/MiniApps/consumer_runtime_boundary.py", "Tools/MiniApps/file_acceptance.py",
        "Tools/MiniApps/isolation_acceptance.py",
    }
    extra = {}
    if source_mode == "application-v1":
        extra.update(application=PREFIX + "/application_product_admission.py",
                     applicationStageCustody=PREFIX + "/application_stage_custody.py")
    if reuse_mode == "reused-unmodified-five-v1":
        extra["reusedFive"] = PREFIX + "/companion_reuse_admission.py"
    source_admissions = value["productContract"]["controls"].get("sourceAdmissions", {})
    require(set(source_admissions) == set(extra)
            and all(source_admissions[key]["repositoryPath"] == path for key, path in extra.items()),
            "Exact new transitive admission sources must be explicit")
    required_controls.update(extra.values())
    require(isinstance(rows, dict) and set(rows) == required_controls,
            "Every exact hosted control and original transitive source is required")
    observed = {}
    for relative_name, row in rows.items():
        relative(relative_name)
        candidate = controls_root / relative_name
        data = stable(candidate, row, maximum=2 * MIB)
        require(git_blob(data) == row["gitBlob"], "Primary executing source Git identity differs")
        observed[relative_name] = dict(row)
    return value, body, observed
def safe_environment():
    removed = []
    for name in list(os.environ):
        if (name in ("GH_TOKEN", "GITHUB_TOKEN", "ACTIONS_RUNTIME_TOKEN", "ACTIONS_ID_TOKEN_REQUEST_TOKEN")
                or name.endswith(("_TOKEN", "_PASSWORD", "_SECRET"))):
            removed.append(name)
            os.environ.pop(name, None)
    return sorted(removed)
