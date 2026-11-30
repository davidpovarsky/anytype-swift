"""Explicit hosted context and bounded custody for a separate Native UI compiler.

The admitted Application artifacts remain original input products.  This module
does not provide a simulator, package resolver, native builder or App compiler.
"""
from __future__ import annotations

import argparse
import hashlib
import importlib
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

sys.dont_write_bytecode = True
REPOSITORY = "davidpovarsky/anytype-swift"
PREFIX = "Tools/PinkhaHostedNativeUI"
COMMON = "Tools/PinkhaDualEngineRuntime/hosted_application_components"
WORKFLOW = ".github/workflows/pinkha-current-native-ui-build.yml"
DEVELOPER = "/Applications/Xcode_27.2.app/Contents/Developer"
APPLICATION_TOOLCHAIN = {'developerDir': '/Applications/Xcode_27.2.app/Contents/Developer', 'xcodeVersion': 'Xcode 27.2\nBuild version 27B52', 'swiftVersion': 'swift-driver version: 1.168.6 Apple Swift version 6.4.2 (swiftlang-6.4.2.1.9 clang-2100.4.1.1)\nTarget: arm64-apple-macosx27.0.0\n', 'swiftCompilerVersion': 'swift-driver version: 1.168.6 Apple Swift version 6.4.2 (swiftlang-6.4.2.1.9 clang-2100.4.1.1)\nTarget: arm64-apple-macosx27.0.0\n', 'sdkSelector': 'iphonesimulator'}
GIB, MIB = 1024**3, 1024**2
OWN_CONTROLS = {PREFIX + "/" + name for name in
                ("run.py", "native_ui_context.py", "native_ui_build.py", "native_ui_build_contract.json")}
POLICY = {"inputSeconds": 1800, "phaseSeconds": 4200, "cleanupSeconds": 300, "providerSeconds": 5100,
          "compilerSeconds": 1200, "maximumDirectCommands": 256,
          "liveFloorBytes": 2*GIB, "compilerGrowthBytes": 512*MIB,
          "concurrentReserveBytes": 512*MIB, "memoryAdmissionBytes": 512*MIB,
          "memoryLiveBytes": 256*MIB, "maximumOwnedEntries": 400000}


def require(value, reason):
    if not value:
        raise ValueError(reason)


def identity(raw):
    return {"bytes": len(raw), "sha256": hashlib.sha256(raw).hexdigest(),
            "gitBlob": hashlib.sha1(b"blob " + str(len(raw)).encode() + b"\0" + raw).hexdigest()}


def relative(value):
    require(isinstance(value, str) and value and "\\" not in value and "\0" not in value,
            "A literal repository-relative path is required")
    path = PurePosixPath(value)
    require(not path.is_absolute() and str(path) == value and not set(path.parts) & {".", ".."},
            "Relative path alias or escape refused")
    return value


def physical(value, directory=False):
    path = Path(value)
    require(path.is_absolute() and str(path) == os.path.normpath(str(path)), "Canonical absolute path required")
    require(path.resolve(strict=True) == path and not path.is_symlink(), "Physical source/root required")
    require(path.is_dir() if directory else path.is_file(), "Expected physical type absent: " + str(path))
    return path


def read(path, pin, maximum=4*MIB):
    path = physical(path)
    before = path.stat()
    require(0 <= before.st_size <= maximum and before.st_size == pin["bytes"], "Bounded exact source length required")
    raw = path.read_bytes()
    after = path.stat()
    keys = ("st_dev", "st_ino", "st_uid", "st_gid", "st_mode", "st_nlink", "st_size", "st_mtime_ns", "st_ctime_ns")
    require(all(getattr(before, key) == getattr(after, key) for key in keys), "Source metadata changed during read")
    actual = identity(raw)
    require(all(actual[key] == pin[key] for key in actual if key in pin), "Whole source identity differs: " + str(path))
    return raw


def put(path, raw):
    require(isinstance(raw, bytes), "Original bytes required")
    path = Path(path)
    require(path.parent.resolve(strict=True) == path.parent, "Physical owned parent required")
    fd = os.open(path, os.O_WRONLY | os.O_CREAT | os.O_EXCL | os.O_NOFOLLOW, 0o600)
    with os.fdopen(fd, "wb") as stream:
        require(stream.write(raw) == len(raw), "Whole exclusive write required")
        stream.flush()
        os.fsync(stream.fileno())
    require(path.read_bytes() == raw, "Whole written original differs")
    return {"path": str(path), **{key: value for key, value in identity(raw).items() if key != "gitBlob"}}


def write(path, value):
    return put(path, (json.dumps(value, indent=2, sort_keys=True, allow_nan=False) + "\n").encode())


def environment():
    require(platform.system() == "Darwin" and platform.machine() == "arm64" and sys.version_info[:2] == (3, 12),
            "Actual hosted Darwin arm64 Python3.12 required")
    required = {"GITHUB_ACTIONS": "true", "RUNNER_OS": "macOS", "RUNNER_ARCH": "ARM64",
                "GITHUB_REPOSITORY": REPOSITORY, "GITHUB_EVENT_NAME": "workflow_dispatch", "GITHUB_JOB": "native-ui"}
    require(all(os.environ.get(key) == value for key, value in required.items()), "Exact separate hosted compiler route required")
    ref = os.environ.get("GITHUB_REF", "")
    require(ref.startswith("refs/heads/") and re.fullmatch(r"refs/heads/[A-Za-z0-9._/-]+", ref)
            and ".." not in ref and not ref.endswith("/"), "Actual selected branch ref required")
    require(os.environ.get("GITHUB_WORKFLOW_REF") == REPOSITORY + "/" + WORKFLOW + "@" + ref,
            "Actual workflow source reference differs")
    require(re.fullmatch(r"[0-9a-f]{40}", os.environ.get("GITHUB_SHA", "")), "Immutable workflow source required")
    for key in ("GITHUB_RUN_ID", "GITHUB_RUN_ATTEMPT"):
        require(re.fullmatch(r"[1-9][0-9]*", os.environ.get(key, "")), "Actual hosted run identity required")
    uid, gid = os.getuid(), os.getgid()
    require(uid == os.geteuid() and gid == os.getegid() and uid > 0, "Actual non-root hosted owner required")
    home = physical(pwd.getpwuid(uid).pw_dir, True)
    workspace = physical(os.environ["GITHUB_WORKSPACE"], True)
    temporary = physical(os.environ["RUNNER_TEMP"], True)
    require(home == physical(Path.home(), True) and all(path.stat().st_uid == uid for path in (home, workspace, temporary)),
            "Actual hosted owner directory identities differ")
    developer = physical(DEVELOPER, True)
    require(os.environ.get("DEVELOPER_DIR") == str(developer), "Parent Xcode selection must be exact before execution")
    return {"repository": REPOSITORY, "workflowPath": WORKFLOW, "workflowSourceCommit": os.environ["GITHUB_SHA"],
            "workflowRef": ref, "runID": os.environ["GITHUB_RUN_ID"], "runAttempt": os.environ["GITHUB_RUN_ATTEMPT"],
            "job": "native-ui", "runnerName": os.environ.get("RUNNER_NAME"), "runnerUID": uid, "runnerGID": gid,
            "home": str(home), "workspace": str(workspace), "runnerTemp": str(temporary),
            "developerDir": str(developer), "pythonExecutable": str(Path(sys.executable).resolve())}


def request_input(path, controls, observed):
    path, controls = physical(path), physical(controls, True)
    require(path == controls / PREFIX / "requests/current-native-ui.json", "One literal reviewed compiler request required")
    raw = path.read_bytes()
    require(0 < len(raw) <= 16*MIB, "Finite complete input request required")
    value = json.loads(raw)
    require(value["schema"] == "pinkha-hosted-current-native-ui-compiler-request-v1" and value["ready"] is True,
            "Root-bound current products and source activation are required")
    require(re.fullmatch(r"[A-Za-z0-9-]{12,160}", value["rootWindow"] or "")
            and value["controlRef"] == observed["workflowRef"], "One exact Root execution window/ref required")
    require(all(re.fullmatch(r"[0-9a-f]{40}", value["appSource"][key] or "") for key in ("commit", "tree")),
            "Genuine successful Application source is unbound")
    require(value.get("toolchain") == APPLICATION_TOOLCHAIN, "Explicit current 27.2 NativeUI compiler toolchain required")
    require(value["testsExecuted"] == 0 and value["applicationBuilds"] == 0 and value["nativeLibraryBuilds"] == 0
            and value["compilerInvocations"] == 1 and value["runtimeAdmission"] is False,
            "The only build is the original two-source UI runner")
    require({key: value["resources"][key] for key in POLICY} == POLICY, "Original compiler and new outer owner bounds changed")
    require(set(value["controlFiles"]) == OWN_CONTROLS, "Complete four-file compiler control closure required")
    for name, pin in value["controlFiles"].items():
        read(controls / relative(name), pin)
    workflow = value["workflow"]
    require(workflow["repositoryPath"] == WORKFLOW, "One explicit separate workflow required")
    read(controls / WORKFLOW, workflow)
    common_manifest = value["commonSourceManifest"]
    require(common_manifest["repositoryPath"] == COMMON + "/original_sources.json", "Exact common manifest path required")
    specification = json.loads(read(controls / common_manifest["repositoryPath"], common_manifest))
    require(set(value["commonControlFiles"]) == set(specification["executingControls"]),
            "Complete frozen shared materialization/admission source closure required")
    require(all(name.startswith(COMMON + "/") for name in value["commonControlFiles"]), "Foreign common executing control refused")
    for name, pin in {**value["commonControlFiles"], **specification["sources"]}.items():
        read(controls / relative(name), pin)
    contract = value["productContract"]
    require(contract["schema"] == "pinkha-current-application-component-product-input-v1"
            and contract["ready"] is True and contract["profile"] == "native-ui-compiler-input"
            and contract["componentScope"] == {"lanes": [], "laneScope": {}, "methods": 0, "cases": 0}
            and contract["componentSourceWitnesses"] == {} and contract["companion"] is None
            and contract["execution"] == {"builds": 0, "sourceMutation": False,
                "callbackDrivenAccountSelection": False, "companionInvocations": 0}, "Explicit product-only admission purpose required")
    return value, raw, specification


def load_common(controls, specification):
    directory = physical(controls / COMMON, True)
    require(not any(name in sys.modules for name in ("context", "materialize", "application_admission")),
            "A previous imported module occupies the common admission namespace")
    sys.path.insert(0, str(directory))
    context = importlib.import_module("context")
    materialize = importlib.import_module("materialize")
    admission = importlib.import_module("application_admission")
    require(context.manifest(controls) == specification, "Frozen common manifest changed at import")
    return context, materialize, admission


def allocation_envelope(request):
    policy, facts = request["resources"], request["allocationEvidence"]
    require(isinstance(facts, dict), "Actual original artifact/product allocation must be bound")
    basis = policy["allocationBasis"]
    keys = {"originalPackedArtifacts", "originalExpandedMembers", "completeApplicationProducts",
            "sourceAndControlCap", "receiptAndTransportCap", "nativeUICompilerAndArchiveCap"}
    require(set(basis) == keys and all(type(basis[key]) is int and basis[key] >= 0 for key in keys), "Exact bounded allocation operands required")
    artifacts = request["inputs"]["artifacts"]
    require(set(artifacts) == {"appEvidence", "appProducts"}
            and facts["artifactIdentities"] == {key: row["download"] for key, row in artifacts.items()},
            "Actual whole artifact identities must be the allocation authority")
    require(basis["originalPackedArtifacts"] >= sum(row["download"]["bytes"] for row in artifacts.values())
            and basis["originalExpandedMembers"] >= sum(member.get("bytes", 0) for row in artifacts.values() for member in row["members"]),
            "Every whole original packed and expanded member must fit")
    require(facts["completeProductCopies"] == 1 and facts["retainedOwnedSimulatorCount"] == 0
            and type(facts["observedCompleteProductsAllocatedBytes"]) is int and facts["observedCompleteProductsAllocatedBytes"] > 0
            and isinstance(facts["productAllocationOriginal"], dict)
            and basis["completeApplicationProducts"] >= facts["observedCompleteProductsAllocatedBytes"],
            "One complete original Application product copy is required; no runtime device or clone")
    require(basis["sourceAndControlCap"] >= GIB and basis["receiptAndTransportCap"] >= 64*MIB
            and basis["nativeUICompilerAndArchiveCap"] == policy["compilerGrowthBytes"] == 512*MIB,
            "Original512MiB compiler allowance includes the separate native UI product archive")
    require(sum(basis.values()) == policy["maximumOwnedBytes"], "Exact complete numeric allowance required")
    return sum(basis.values())


def allocated(roots, uid, maximum_entries):
    count, total = 0, 0
    for root in roots:
        if not root.exists():
            continue
        pending = [root]
        while pending:
            path = pending.pop()
            meta = path.lstat()
            count += 1
            require(count <= maximum_entries and meta.st_uid == uid, "Bounded owned path census required")
            total += meta.st_blocks * 512
            if stat.S_ISDIR(meta.st_mode):
                with os.scandir(path) as children:
                    pending.extend(Path(child.path) for child in children)
            else:
                require(stat.S_ISREG(meta.st_mode) or stat.S_ISLNK(meta.st_mode), "Special owned output type refused")
    return {"allocatedBytes": total, "entries": count}


class Budget:
    def __init__(self, root, controls, fixture, request, observed, common):
        self.root, self.controls, self.fixture = root, controls, fixture
        self.request, self.observed, self.common = request, observed, common
        self.started = time.monotonic()
        self.deadline = self.started + POLICY["phaseSeconds"]
        self.cleanup_deadline = self.deadline + POLICY["cleanupSeconds"]
        self.cleanup = False
        self.minimum = self.minimum_memory = None
        self.maximum_allocated = self.maximum_native_allocated = self.observations = 0
        self.last = 0.0

    def pulse(self, label, force=False):
        now = time.monotonic()
        require(now < (self.cleanup_deadline if self.cleanup else self.deadline), "Owned deadline: " + label)
        if not force and now - self.last < 0.5:
            return
        free = shutil.disk_usage(self.root.parent).free
        memory = self.common.mac_memory()["availableBytes"]
        own = allocated((self.root, self.controls, self.fixture), self.observed["runnerUID"], POLICY["maximumOwnedEntries"])
        native = allocated((self.root / "native-ui",), self.observed["runnerUID"], POLICY["maximumOwnedEntries"])
        self.minimum = free if self.minimum is None else min(free, self.minimum)
        self.minimum_memory = memory if self.minimum_memory is None else min(memory, self.minimum_memory)
        self.maximum_allocated = max(own["allocatedBytes"], self.maximum_allocated)
        self.maximum_native_allocated = max(native["allocatedBytes"], self.maximum_native_allocated)
        self.observations += 1
        self.last = now
        require(free >= POLICY["liveFloorBytes"] and memory >= POLICY["memoryLiveBytes"], "Original live disk/memory floor: " + label)
        require(own["allocatedBytes"] <= self.request["resources"]["maximumOwnedBytes"], "Whole admitted owned allocation exceeded")
        require(native["allocatedBytes"] <= POLICY["compilerGrowthBytes"], "Original512MiB compiler+archive allocation exceeded")

    def finish(self):
        self.cleanup = True
        self.cleanup_deadline = min(self.cleanup_deadline, time.monotonic() + POLICY["cleanupSeconds"])

    def proof(self):
        return {"minimumFreeBytes": self.minimum, "minimumMemoryAvailableBytes": self.minimum_memory,
                "maximumOwnedAllocatedBytes": self.maximum_allocated, "maximumNativeUIAllocatedBytes": self.maximum_native_allocated,
                "resourceObservations": self.observations, "elapsedSeconds": time.monotonic() - self.started,
                "policy": POLICY, "maximumOwnedBytes": self.request["resources"]["maximumOwnedBytes"]}


class Queries:
    def __init__(self, owner, root, cwd, budget, observed):
        self.original = owner.Commands(root, cwd)
        self.budget, self.observed = budget, observed
        allowed = {"HOME", "USER", "LOGNAME", "TMPDIR", "LANG", "LC_ALL", "PATH", "SHELL", "SDKROOT"}
        self.original.environment = {key: value for key, value in os.environ.items() if key in allowed}
        self.original.environment.update(DEVELOPER_DIR=observed["developerDir"], PYTHONDONTWRITEBYTECODE="1",
            GIT_TERMINAL_PROMPT="0", GIT_NO_LAZY_FETCH="1", PATH="/opt/homebrew/bin:/usr/local/bin:/usr/bin:/bin:/usr/sbin:/sbin")
        self.rows = []

    def closed(self):
        require(set(self.original.groups) <= self.original.absent_groups, "Original read-only query ownership unresolved")

    def run(self, argv, label, timeout=30):
        self.closed()
        self.budget.pulse(label, True)
        require(len(self.rows) < POLICY["maximumDirectCommands"] and 0 < timeout <= 120, "Finite read-only command bound required")
        try:
            log, result = self.original.run(argv, label, timeout)
        except BaseException:
            self.original.cancelled = True
            raise
        self.rows.append(result)
        self.closed()
        self.budget.pulse(label + "-closed", True)
        return log, result


def git_identity(path, commit, tree, queries, label):
    rows = {}
    for key, argv, expected in (("commit", ["rev-parse", "HEAD"], commit),
                                ("tree", ["rev-parse", "HEAD^{tree}"], tree),
                                ("status", ["status", "--porcelain=v1", "--untracked-files=all"], "")):
        log, command = queries.run(["git", "--no-replace-objects", "-C", str(path), *argv], label + "-" + key)
        actual = Path(log).read_text().strip()
        require((actual == expected) if expected is not None else
                (key == "tree" and re.fullmatch(r"[0-9a-f]{40}", actual)),
                "Exact clean " + label + " " + key + " differs")
        rows[key] = actual
    return rows


def controls_state(request, controls, specification):
    pins = {**request["controlFiles"], **request["commonControlFiles"], **specification["sources"],
            request["commonSourceManifest"]["repositoryPath"]: request["commonSourceManifest"],
            WORKFLOW: request["workflow"]}
    compiler_contract = json.loads(read(controls / PREFIX / "native_ui_build_contract.json",
        request["controlFiles"][PREFIX + "/native_ui_build_contract.json"]))
    witnesses = {row["path"]: row for row in compiler_contract["sourceReview"]["physicalCurrentSourceWitnesses"]}
    added = {compiler_contract[role]["path"]: witnesses[compiler_contract[role]["path"]]
             for role in ("originalLifecycle", "originalSupervisor")}
    roles = request["productContract"]["controls"]
    for row in (roles["owner"], roles["runtime"], *roles["sourceAdmissions"].values()):
        name = relative(row["repositoryPath"])
        added[name] = row
    for name, pin in added.items():
        if name in pins:
            require(all(pins[name][key] == pin[key] for key in ("bytes", "sha256")),
                    "The same executed control has conflicting original identities")
        pins[name] = pin
    request_name = PREFIX + "/requests/current-native-ui.json"
    request_raw = physical(controls / request_name).read_bytes()
    require(len(request_raw) <= 16*MIB, "Complete bounded activation request required")
    pins[request_name] = identity(request_raw)
    result = {}
    for name, pin in sorted(pins.items()):
        path = controls / relative(name)
        raw = read(path, pin, 16*MIB if name == request_name else 4*MIB)
        meta = path.stat()
        result[name] = {**identity(raw), "mode": stat.S_IMODE(meta.st_mode),
                        "metadata": {key: str(getattr(meta, key)) for key in
                            ("st_dev", "st_ino", "st_uid", "st_gid", "st_nlink", "st_size", "st_mtime_ns", "st_ctime_ns")}}
    return result
