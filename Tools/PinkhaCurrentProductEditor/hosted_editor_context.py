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
WORKFLOW = ".github/workflows/pinkha-current-product-editor.yml"
PREFIX = "Tools/PinkhaCurrentProductEditor"
DEVELOPER = "/Applications/Xcode_27.app/Contents/Developer"
APPLICATION_TOOLCHAIN = {'developerDir': '/Applications/Xcode_27.2.app/Contents/Developer', 'xcodeVersion': 'Xcode 27.2\nBuild version 27B52', 'swiftVersion': 'swift-driver version: 1.168.6 Apple Swift version 6.4.2 (swiftlang-6.4.2.1.9 clang-2100.4.1.1)\nTarget: arm64-apple-macosx27.0.0\n', 'swiftCompilerVersion': 'swift-driver version: 1.168.6 Apple Swift version 6.4.2 (swiftlang-6.4.2.1.9 clang-2100.4.1.1)\nTarget: arm64-apple-macosx27.0.0\n', 'sdkSelector': 'iphonesimulator'}
STAT = ("st_dev", "st_ino", "st_mode", "st_uid", "st_gid", "st_nlink", "st_size", "st_mtime_ns", "st_ctime_ns")
PROTECTED = "2F225B23-3149-4384-906F-8865483CBE41"
APPLICATION_CONTROLS = {'Tools/PinkhaHostedMiniApps/application_product_admission.py': {'bytes': 61434, 'sha256': '3cadd42d641da7aff1d4fd714a69f9f9da93d7d9a997bc50e1b5018124e1f4aa', 'gitBlob': '9612e8076847075914d1ba6332e3f8afff5680b0'}, 'Tools/PinkhaHostedMiniApps/application_stage_custody.py': {'bytes': 7366, 'sha256': 'ccbe7947e1361590693f242a3d2b9fed5ba0e77b589f153bdb3502389591b7aa', 'gitBlob': 'db690e00c67ff5a4275223c3de84f25710710cfd'}}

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

def environment(*, defer_developer=False):
    require(type(defer_developer) is bool, "Explicit compiler-selection phase required")
    require(platform.system() == "Darwin" and platform.machine() == "arm64"
            and sys.version_info[:2] == (3, 12), "Actual hosted Darwin arm64 Python3.12 required")
    require(os.environ.get("GITHUB_ACTIONS") == "true" and os.environ.get("RUNNER_OS") == "macOS"
            and os.environ.get("RUNNER_ARCH") == "ARM64"
            and os.environ.get("GITHUB_REPOSITORY") == REPOSITORY
            and os.environ.get("GITHUB_EVENT_NAME") == "push" and os.environ.get("GITHUB_REF") == BRANCH,
            "Only the existing authenticated repository hosted push route is admitted")
    require(os.environ.get("GITHUB_WORKFLOW_REF") == REPOSITORY + "/" + WORKFLOW + "@" + BRANCH,
            "Exact isolated hosted workflow identity required")
    for name in ("GITHUB_RUN_ID", "GITHUB_RUN_ATTEMPT"):
        require(re.fullmatch(r"[1-9][0-9]*", os.environ.get(name, "")), "Actual hosted run identity required")
    require(re.fullmatch(r"[0-9a-f]{40}", os.environ.get("GITHUB_SHA", "")), "Actual workflow source SHA required")
    job = os.environ.get("GITHUB_JOB")
    require(job in ("editor_en", "editor_he"), "Fixed original editor job role required")
    uid, gid = os.getuid(), os.getgid()
    require(uid == os.geteuid() and gid == os.getegid() and uid > 0, "Actual non-root hosted account required")
    home = physical(Path(pwd.getpwuid(uid).pw_dir), True)
    require(home == physical(Path.home(), True) and home.stat().st_uid == uid, "Actual hosted home differs")
    workspace = physical(Path(os.environ["GITHUB_WORKSPACE"]), True)
    temporary = physical(Path(os.environ["RUNNER_TEMP"]), True)
    require(workspace.stat().st_uid == temporary.stat().st_uid == uid, "Current hosted roots have another owner")
    developer = None if defer_developer else physical(Path(DEVELOPER), True)
    return {"schema": "pinkha-current-product-editor-hosted-context-v1",
            "executionEnvironment": "GitHub-Actions-owned-current-product",
            "repository": REPOSITORY, "workflowPath": WORKFLOW,
            "workflowSourceCommit": os.environ["GITHUB_SHA"],
            "runID": os.environ["GITHUB_RUN_ID"], "runAttempt": os.environ["GITHUB_RUN_ATTEMPT"],
            "job": job, "runnerName": os.environ.get("RUNNER_NAME"),
            "runnerUID": uid, "runnerGID": gid, "home": str(home), "workspace": str(workspace),
            "runnerTemp": str(temporary), "developerDir": None if developer is None else str(developer),
            "architecture": platform.machine(), "platform": platform.system(),
            "pythonExecutable": str(Path(sys.executable).resolve()), "pythonVersion": sys.version}

def bind_product_environment(context, request):
    """Choose only the authenticated product mode before any owned child starts."""
    require(context["developerDir"] is None, "Compiler selection may be bound only once")
    mode = request["productContract"]["app"].get("sourceMode", "packages-v1")
    require(mode in ("packages-v1", "application-v1")
            and request.get("sourceMode", "packages-v1") == mode,
            "Top-level and product compiler source modes differ")
    if mode == "application-v1":
        require(request.get("consumerToolchain") == APPLICATION_TOOLCHAIN,
                "The exact reviewed Application 27.2 compiler input is required")
        developer = physical(Path(APPLICATION_TOOLCHAIN["developerDir"]), True)
    else:
        require("consumerToolchain" not in request,
                "The original packages-v1 compiler selection cannot be replaced")
        developer = physical(Path(DEVELOPER), True)
    return {**context, "developerDir": str(developer), "sourceMode": mode}

def application_control_rows(request):
    mode = request["productContract"]["app"].get("sourceMode", "packages-v1")
    require(mode in ("packages-v1", "application-v1"), "Explicit editor product source mode required")
    expected = APPLICATION_CONTROLS if mode == "application-v1" else {}
    rows = request.get("applicationControlFiles", {})
    require(rows == expected, "Exact separate Application admission source closure required")
    admissions = request["productContract"]["controls"].get("sourceAdmissions", {})
    keys = {"application", "applicationStageCustody"} if mode == "application-v1" else set()
    require(set(admissions) == keys, "Only the source-mode-specific editor admission controls are permitted")
    role_paths = {"application": "Tools/PinkhaHostedMiniApps/application_product_admission.py",
                  "applicationStageCustody": "Tools/PinkhaHostedMiniApps/application_stage_custody.py"}
    for key, row in admissions.items():
        path = role_paths[key]
        require(row["path"] is None and row["repository"] == REPOSITORY
                and row["repositoryPath"] == path
                and {k: row[k] for k in ("bytes", "sha256", "gitBlob")} == expected[path],
                "Application control identity or unbound physical path differs")
    return rows

def request_input(path, controls_root, require_ready=True):
    controls_root = physical(controls_root, True)
    path = physical(path)
    require(path == controls_root / PREFIX / "requests/current-editor.json", "Exact isolated request path required")
    body = path.read_bytes()
    require(len(body) <= 16 * MIB, "Finite complete request required")
    value = decode(body)
    require(value["schema"] == "pinkha-hosted-current-product-editor-request-v1", "Unknown hosted editor request")
    if require_ready:
        require(value["ready"] is True and isinstance(value["rootWindow"], str)
                and re.fullmatch(r"[A-Za-z0-9-]{12,160}", value["rootWindow"]), "Root-reviewed active window required")
    require(value["family"] in ("iphone", "ipad") and value["languages"] == ["en", "he"]
            and value["appearances"] == ["light", "dark"]
            and value["builds"] == value["packageResolution"] == value["nativeGeneration"] == 0,
            "Only the original prebuilt four-cell family window is admitted")
    policy = value["resources"]
    require(policy["liveFloorBytes"] == FLOOR and policy["concurrentReserveBytes"] == RESERVE
            and policy["phaseSeconds"] == 14400 and policy["cleanupSeconds"] == 600
            and policy["maximumDirectCommands"] == 256 and policy["maximumCommandsPerJob"] == 128
            and policy["maximumWindowActiveAndCleanupSeconds"] == 30000
            and policy["memoryAdmissionBytes"] == 512 * MIB and policy["memoryLiveBytes"] == 256 * MIB,
            "Explicit original bounded hosted resource profile differs")
    source = value["appSource"]
    require(re.fullmatch(r"[0-9a-f]{40}", source["commit"] or "")
            and re.fullmatch(r"[0-9a-f]{40}", source["tree"] or ""), "Actual successful App source is unbound")
    require(value["nativeManifestSHA256"] == "49d16088d17372efa88a26c6415013e65fdc6dd8932331bf42c606fa81d73b35",
            "Current native source identity differs")
    rows = value["controlFiles"]
    required_controls = {
        "run_hosted_current_editor.py", "hosted_editor_context.py", "hosted_editor_inputs.py",
        "hosted_editor_runtime.py", "hosted_editor_originals.py", "hosted_editor_profile.py",
        "hosted_editor_startup.py", "current_editor_admission.py", "original_sources.json",
        "external_sources.json", "basis/mounted_runner.original.py", "basis/warm_run.original.py",
        "basis/owned73bb.original.py", "basis/preflight.original.py", "basis/runtime_identity.original.py",
        "data/sdk-physical-map.original.json",
    }
    require(isinstance(rows, dict) and set(rows) == required_controls,
            "Every exact executing control, original loader basis and SDK source map is required")
    observed = {}
    for relative_name, row in rows.items():
        relative(relative_name)
        candidate = controls_root / PREFIX / relative_name
        data = stable(candidate, row, maximum=2 * MIB)
        require(git_blob(data) == row["gitBlob"], "Primary executing source Git identity differs")
        observed[relative_name] = dict(row)
    for repository_path, row in application_control_rows(value).items():
        candidate = controls_root / relative(repository_path)
        data = stable(candidate, row, maximum=2 * MIB)
        require(git_blob(data) == row["gitBlob"], "Whole shared Application admission Git identity differs")
        observed[repository_path] = dict(row)
    return value, body, observed

def safe_environment():
    removed = []
    for name in list(os.environ):
        if (name in ("GH_TOKEN", "GITHUB_TOKEN", "ACTIONS_RUNTIME_TOKEN", "ACTIONS_ID_TOKEN_REQUEST_TOKEN")
                or name.endswith(("_TOKEN", "_PASSWORD", "_SECRET"))):
            removed.append(name)
            os.environ.pop(name, None)
    return sorted(removed)
