"""Root-bound, inactive-by-default Application component context.

No legacy same-job receipt, profile metadata, source pin or owner is modified.
All product and allocation observations are mandatory before activation.
"""
from __future__ import annotations
import ast
import copy
import ctypes
import hashlib
import json
import os
from pathlib import Path, PurePosixPath
import platform
import pwd
import re
import stat
import sys
import types

MIB, GIB = 1024**2, 1024**3
FLOOR, RESERVE = 2 * GIB, 128 * MIB
REPOSITORY = "davidpovarsky/anytype-swift"
PREFIX = "Tools/PinkhaDualEngineRuntime/hosted_application_account_runtime"
WORKFLOW = ".github/workflows/pinkha-current-application-account-runtime.yml"
BRANCH = "refs/heads/codex/chatgpt-wave15-final-20261125"
DEVELOPER = "/Applications/Xcode_27.2.app/Contents/Developer"
APPLICATION_TOOLCHAIN = {'developerDir': '/Applications/Xcode_27.2.app/Contents/Developer', 'xcodeVersion': 'Xcode 27.2\nBuild version 27B52', 'swiftVersion': 'swift-driver version: 1.168.6 Apple Swift version 6.4.2 (swiftlang-6.4.2.1.9 clang-2100.4.1.1)\nTarget: arm64-apple-macosx27.0.0\n', 'swiftCompilerVersion': 'swift-driver version: 1.168.6 Apple Swift version 6.4.2 (swiftlang-6.4.2.1.9 clang-2100.4.1.1)\nTarget: arm64-apple-macosx27.0.0\n', 'sdkSelector': 'iphonesimulator'}
PROTECTED = "2F225B23-3149-4384-906F-8865483CBE41"
NATIVE_UI_READER = "Tools/PinkhaDualEngineRuntime/hosted_native23/current_application_receipts.py"
MANIFEST_SHA = "5b2dc52a8fc2c34917d64f52532eb573b8c284ce8b43aac752c550057a986a1a"
APPLICATION_CONTROLS = {'Tools/PinkhaHostedMiniApps/application_product_admission.py': {'bytes': 61434, 'sha256': '3cadd42d641da7aff1d4fd714a69f9f9da93d7d9a997bc50e1b5018124e1f4aa', 'gitBlob': '9612e8076847075914d1ba6332e3f8afff5680b0'}, 'Tools/PinkhaHostedMiniApps/application_stage_custody.py': {'bytes': 7366, 'sha256': 'ccbe7947e1361590693f242a3d2b9fed5ba0e77b589f153bdb3502389591b7aa', 'gitBlob': 'db690e00c67ff5a4275223c3de84f25710710cfd'}}


def require(value, reason):
    if not value:
        raise ValueError(reason)

def sha(body):
    return hashlib.sha256(body).hexdigest()

def git_blob(body):
    return hashlib.sha1(b"blob " + str(len(body)).encode() + b"\0" + body).hexdigest()

def decode(body):
    def pairs(rows):
        result = {}
        for key, value in rows:
            require(key not in result, "Duplicate original JSON key")
            result[key] = value
        return result
    def bad(value):
        raise ValueError("Nonfinite JSON value: " + value)
    return json.loads(body, object_pairs_hook=pairs, parse_constant=bad)

def relative(value):
    require(isinstance(value, str) and value and "\\" not in value and "\0" not in value,
            "Literal POSIX relative path required")
    path = PurePosixPath(value)
    require(not path.is_absolute() and path.as_posix() == value
            and all(part not in ("", ".", "..") for part in path.parts), "Noncanonical relative path")
    return value

def physical(value, directory=False):
    path = Path(value)
    require(path.is_absolute() and path.resolve(strict=True) == path and not path.is_symlink(),
            "Physical absolute input required")
    require(path.is_dir() if directory else path.is_file(), "Physical input type differs")
    return path

def stable(path, pin, pulse=lambda _: None, maximum=32*MIB, keep=True):
    path = physical(path)
    before = path.stat()
    require(stat.S_ISREG(before.st_mode) and before.st_nlink == 1
            and type(pin["bytes"]) is int and 0 <= pin["bytes"] <= maximum
            and before.st_size == pin["bytes"]
            and re.fullmatch(r"[0-9a-f]{64}", pin["sha256"]), "Whole bounded regular file required")
    h, chunks, size = hashlib.sha256(), [], 0
    with path.open("rb") as stream:
        require(os.fstat(stream.fileno()) == before, "Input changed before read")
        for block in iter(lambda: stream.read(MIB), b""):
            pulse("whole-original-read")
            size += len(block); require(size <= pin["bytes"], "Input grew during read")
            h.update(block)
            if keep: chunks.append(block)
    after = path.stat()
    fields = ("st_dev", "st_ino", "st_mode", "st_uid", "st_gid", "st_nlink", "st_size", "st_mtime_ns", "st_ctime_ns")
    require(all(getattr(before, key) == getattr(after, key) for key in fields)
            and size == pin["bytes"] and h.hexdigest() == pin["sha256"], "Whole original changed")
    return b"".join(chunks) if keep else None

def put(path, body, pulse=lambda _: None, mode=0o600):
    path = Path(path)
    require(path.is_absolute() and not os.path.lexists(path), "Create-only retained original required")
    path.parent.mkdir(parents=True, exist_ok=True, mode=0o700)
    require(path.parent.resolve() == path.parent, "Retained parent alias refused")
    pulse("retained-original-write")
    fd = os.open(path, os.O_WRONLY | os.O_CREAT | os.O_EXCL | os.O_NOFOLLOW, mode)
    with os.fdopen(fd, "wb") as stream:
        require(stream.write(body) == len(body), "Complete retained original write required")
        stream.flush(); os.fsync(stream.fileno())
    result = {"path": str(path), "bytes": len(body), "sha256": sha(body)}
    stable(path, result, pulse, max(len(body), 1), keep=False)
    return result

def write(path, value, pulse=lambda _: None):
    return put(path, (json.dumps(value, indent=2, sort_keys=True) + "\n").encode(), pulse)

def manifest(controls):
    import context as common_context
    path = physical(Path(controls) / PREFIX / "source-contract.json")
    raw = stable(path, {"bytes": 31778, "sha256": MANIFEST_SHA}, maximum=2*MIB)
    value = decode(raw)
    require(value["schema"] == "pinkha-current-application-account-source-contract-v1"
            and value["ready"] is False and value["currentProductRefs"] is None
            and value["legacyPathsModified"] is False and value["commonPathsModified"] is False
            and value["runtimeTestsExecuted"] == 0, "Exact inactive Account source proposal required")
    parent = common_context.manifest(controls)
    parent_path = Path(controls) / common_context.PREFIX / "original_sources.json"
    parent_raw = stable(parent_path, value["parentCommonManifest"], maximum=4*MIB)
    require(git_blob(parent_raw) == value["parentCommonManifest"]["gitBlob"]
            and decode(parent_raw) == parent, "Exact whole Common parent manifest required")
    require(set(value["commonControlFiles"]) == set(parent["executingControls"]),
            "Complete unmodified Common executing closure required")
    for name, pin in value["commonControlFiles"].items():
        body = stable(Path(controls) / relative(name), pin, maximum=4*MIB)
        require(git_blob(body) == pin["gitBlob"], "Whole Common control changed: " + name)
    result = copy.deepcopy(parent)
    require("account-runtime" not in result["profiles"], "Existing Common profile cannot be replaced")
    additions = {**value["originalAccountProfileFiles"], **value["newRuntimeSource"]}
    require(not set(additions).intersection(result["sources"]), "Original source cannot be replaced")
    result["sources"].update(additions)
    result["profiles"]["account-runtime"] = value["scope"]
    result["executingControls"] = [*parent["executingControls"], *value["accountControlFiles"]]
    require(len(result["executingControls"]) == len(set(result["executingControls"])),
            "Duplicate original/current control path")
    result["accountTestSourceLineage"] = value["accountTestSourceLineage"]
    result["accountSourceContract"] = value
    return result

def checked_source(controls, name, specification, pulse=lambda _: None):
    pin = specification["sources"][relative(name)]
    body = stable(Path(controls) / name, pin, pulse, 4*MIB)
    require(git_blob(body) == pin["gitBlob"], "Original source Git body differs: " + name)
    return body

def source_module(controls, name, specification, role, pulse=lambda _: None, replacements=None, bindings=None):
    """Private declared adapter namespace; original file/module is never mutated."""
    raw = checked_source(controls, name, specification, pulse)
    require(role not in sys.modules, "An earlier module owns the private adapter name")
    module = types.ModuleType(role)
    module.__file__ = str(Path(controls) / name)
    module.__dict__.update(bindings or {})
    tree = ast.parse(raw, filename=module.__file__)
    changed = set(replacements or {})
    found = {n.name for n in tree.body if isinstance(n, (ast.FunctionDef, ast.ClassDef))}
    require(changed <= found, "Only named original declaration replacements are permitted")
    nodes = [n for n in tree.body if not (isinstance(n, (ast.FunctionDef, ast.ClassDef)) and n.name in changed)
             and not (isinstance(n, ast.If) and isinstance(n.test, ast.Compare)
                      and isinstance(n.test.left, ast.Name) and n.test.left.id == "__name__")]
    sys.modules[role] = module
    try:
        exec(compile(ast.fix_missing_locations(ast.Module(body=nodes, type_ignores=[])), module.__file__, "exec"), module.__dict__)
        module.__dict__.update(replacements or {})
    except BaseException:
        del sys.modules[role]
        raise
    return module

def application_control_rows(request):
    require(request["productContract"]["app"].get("sourceMode") == "application-v1"
            and request.get("applicationControlFiles") == APPLICATION_CONTROLS,
            "Exact separate current Application admission closure required")
    rows = request["productContract"]["controls"]["sourceAdmissions"]
    roles = {"application": "Tools/PinkhaHostedMiniApps/application_product_admission.py",
             "applicationStageCustody": "Tools/PinkhaHostedMiniApps/application_stage_custody.py"}
    require(set(rows) == set(roles), "Complete six-stage-copy admission controls required")
    for role, path in roles.items():
        pin = rows[role]
        require(pin["path"] is None and pin["repository"] == REPOSITORY and pin["repositoryPath"] == path
                and {k: pin[k] for k in ("bytes", "sha256", "gitBlob")} == APPLICATION_CONTROLS[path],
                "Current source admission is unbound or different")
    return APPLICATION_CONTROLS

def request_input(path, controls, *, ready=True):
    controls = physical(controls, True); path = physical(path)
    require(path.parent == controls / PREFIX / "requests" and path.name == "current-account.json",
            "Exact separately reviewed component request path required")
    raw = path.read_bytes(); require(len(raw) <= 16*MIB, "Bounded full request required")
    value = decode(raw); spec = manifest(controls)
    require(value["schema"] == "pinkha-hosted-application-account-runtime-request-v1"
            and value["cohort"] == "account-runtime" and value["cohort"] in spec["profiles"], "Explicit finite component cohort required")
    require(value.get("toolchain") == APPLICATION_TOOLCHAIN, "Explicit current 27.2 Application consumer toolchain required")
    scope = spec["profiles"][value["cohort"]]
    require(value["scope"] == {k: scope[k] for k in ("lanes", "laneScope", "methods", "cases", "selectedTarget",
            "deviceFamily", "appLanguage", "appearance", "currentNativeUIRequired")}, "Original component scope differs")
    require(value["builds"] == value["packageResolution"] == value["nativeGeneration"] == 0
            and value["companion"] is None and value["receiptMode"] == "application-v1",
            "Only current prebuilt Application components are admitted")
    policy = value["resources"]
    require(policy["liveFloorBytes"] == FLOOR and policy["concurrentReserveBytes"] == RESERVE
            and policy["phaseSeconds"] == 14400 and policy["cleanupSeconds"] == 600
            and policy["maximumDirectCommands"] == 256 and policy["maximumCommandsPerJob"] == 256
            and policy["memoryAdmissionBytes"] == 512*MIB and policy["memoryLiveBytes"] == 256*MIB
            and policy["inputSeconds"] == 1800, "Original bounded owner/resource predicates differ")
    if ready:
        require(value["ready"] is True and re.fullmatch(r"[A-Za-z0-9-]{12,160}", value["rootWindow"] or ""),
                "Root-reviewed active window is required")
        require(all(re.fullmatch(r"[0-9a-f]{40}", value["appSource"][k] or "") for k in ("commit", "tree")),
                "Actual successful App source identity is unbound")
        require(type(policy["maximumOwnedBytes"]) is int and policy["maximumOwnedBytes"] > 0
                and isinstance(value["allocationEvidence"], dict), "Qualified actual allocation binding is mandatory")
        require(isinstance(value["currentSupport"], dict), "Current implementation source bindings are mandatory")
        if scope["currentNativeUIRequired"]:
            require(isinstance(value["currentNativeUI"], dict) and isinstance(value["nativeUIReader"], dict)
                    and isinstance(value["nativeUIInputs"], dict),
                    "Distinct current Native UI product and fixed-reader source admission are mandatory")
        else:
            require(value["currentNativeUI"] is None and value["nativeUIReader"] is None and value["nativeUIInputs"] is None,
                    "Core13 does not claim Native UI admission")
    else:
        require(value["ready"] is False, "Source inspection accepts only inactive request")
    require(value["currentSupport"] == spec["accountSourceContract"]["currentSupport"]
            and value["productContract"]["componentSourceWitnesses"] == scope["requiredTestSources"]
            and value["processContract"] == spec["accountSourceContract"]["processContract"]
            and value["requiredEnvironment"] == spec["accountSourceContract"]["requiredEnvironment"],
            "Exact original Account support, selectors and120/180/600 bounds required")
    application_control_rows(value)
    rows = value["controlFiles"]
    require(isinstance(rows, dict) and set(rows) == set(spec["executingControls"]), "Closed common runtime control set required")
    for name, pin in rows.items():
        body = stable(controls / relative(name), pin, maximum=4*MIB)
        require(git_blob(body) == pin["gitBlob"], "Executing whole control body differs")
    for name in spec["sources"]:
        checked_source(controls, name, spec)
    return value, raw, spec

def safe_environment():
    removed = []
    for name in list(os.environ):
        if (name in ("GH_TOKEN", "GITHUB_TOKEN", "ACTIONS_RUNTIME_TOKEN", "ACTIONS_ID_TOKEN_REQUEST_TOKEN")
                or name.endswith(("_TOKEN", "_PASSWORD", "_SECRET"))):
            removed.append(name)
            os.environ.pop(name, None)
    return sorted(removed)

def native_ui_reader(request, controls, pulse):
    """One fixed Root-owned admission implementation, never an arbitrary plugin."""
    require(request["scope"]["currentNativeUIRequired"] is True, "Distinct NativeUI is outside Core13 scope")
    row = request["nativeUIReader"]
    require(isinstance(row, dict) and row.get("repositoryPath") == NATIVE_UI_READER
            and row.get("repository") == REPOSITORY and row.get("mode") == "100644"
            and re.fullmatch(r"[0-9a-f]{40}", row.get("gitBlob", "")),
            "Exact Root-selected fixed current NativeUI reader is still unbound")
    selected = {"sources": {NATIVE_UI_READER: row}}
    return source_module(controls, NATIVE_UI_READER, selected,
                         "component_current_native_ui_original_receipts", pulse)

def environment():
    require(platform.system() == "Darwin" and platform.machine() == "arm64"
            and sys.version_info[:2] == (3, 12), "Actual hosted Darwin arm64 Python3.12 required")
    require(os.environ.get("GITHUB_ACTIONS") == "true" and os.environ.get("RUNNER_OS") == "macOS"
            and os.environ.get("RUNNER_ARCH") == "ARM64" and os.environ.get("GITHUB_REPOSITORY") == REPOSITORY
            and os.environ.get("GITHUB_EVENT_NAME") == "push" and os.environ.get("GITHUB_REF") == BRANCH
            and os.environ.get("GITHUB_JOB") == "account-runtime", "Exact Root-owned hosted component route required")
    require(os.environ.get("GITHUB_WORKFLOW_REF") == REPOSITORY + "/" + WORKFLOW + "@" + BRANCH,
            "Exact explicit hosted workflow source required")
    for key in ("GITHUB_RUN_ID", "GITHUB_RUN_ATTEMPT"):
        require(re.fullmatch(r"[1-9][0-9]*", os.environ.get(key, "")), "Actual hosted run identity is missing")
    require(re.fullmatch(r"[0-9a-f]{40}", os.environ.get("GITHUB_SHA", "")), "Actual immutable workflow source required")
    uid, gid = os.getuid(), os.getgid()
    require(uid == os.geteuid() and gid == os.getegid() and uid > 0, "Actual non-root hosted user required")
    home = physical(Path(pwd.getpwuid(uid).pw_dir), True)
    workspace = physical(Path(os.environ["GITHUB_WORKSPACE"]), True)
    temporary = physical(Path(os.environ["RUNNER_TEMP"]), True)
    require(home == physical(Path.home(), True) and all(p.stat().st_uid == uid for p in (home, workspace, temporary)),
            "Actual hosted owner/root identity differs")
    developer = physical(DEVELOPER, True)
    require(os.environ.get("DEVELOPER_DIR") == DEVELOPER, "Parent must select the exact 27.2 developer directory")
    return {"repository": REPOSITORY, "workflowPath": WORKFLOW, "workflowSourceCommit": os.environ["GITHUB_SHA"],
            "runID": os.environ["GITHUB_RUN_ID"], "runAttempt": os.environ["GITHUB_RUN_ATTEMPT"],
            "job": "account-runtime", "runnerName": os.environ.get("RUNNER_NAME"), "runnerUID": uid, "runnerGID": gid,
            "home": str(home), "workspace": str(workspace), "runnerTemp": str(temporary),
            "developerDir": str(developer), "pythonExecutable": str(Path(sys.executable).resolve())}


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

