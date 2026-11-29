#!/usr/bin/env python3
"""Run the fixed current Anytype package cohort on the existing Xcode 27 host.

This uses the original package manifests, original SwiftPM commands and event
reader, and the complete immutable 73bb process owner. No App, simulator,
native HTTP, W1 engine cohort, or previously accepted Hanlin test is run here.
"""
from __future__ import annotations
import argparse
import hashlib
import importlib.util
import io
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
from types import SimpleNamespace
import xml.etree.ElementTree as ET
import zipfile

sys.dont_write_bytecode = True
CONTROL = Path(__file__).resolve().parent
DEVELOPER = "/Applications/Xcode_27.app/Contents/Developer"
GIB, MIB = 1024**3, 1024**2
POLICY = {"phaseSeconds": 6600, "minimumFreeBytes": 2 * GIB,
          "concurrentReserveBytes": 512 * MIB, "ownedGrowthBytes": 24 * GIB,
          "evidenceBytes": 256 * MIB, "logBytes": 64 * MIB,
          "maximumCommands": 48, "sampleEntries": 250000,
          "sampleSeconds": 10, "resolveSeconds": 300}
OWNER_SHA = "73bb6a4f6dde58faa723c38fddd322b6a6ff356fbbee44ecdeb949a77d358e1a"


def require(value, message):
    if not value:
        raise ValueError(message)


def unique(pairs):
    result = {}
    for key, value in pairs:
        require(key not in result, "duplicate JSON key: " + key)
        result[key] = value
    return result


def decode(value):
    return json.loads(value, object_pairs_hook=unique,
                      parse_constant=lambda _: (_ for _ in ()).throw(ValueError("nonfinite JSON")))


def digest(value):
    return hashlib.sha256(value).hexdigest()


def git_blob(value):
    return hashlib.sha1(b"blob " + str(len(value)).encode() + b"\0" + value).hexdigest()


def whole(path, limit=64 * MIB):
    path = Path(path)
    descriptor = os.open(path, os.O_RDONLY | os.O_NOFOLLOW)
    try:
        before = os.fstat(descriptor)
        require(stat.S_ISREG(before.st_mode) and before.st_size <= limit,
                "bounded original regular file required: " + str(path))
        chunks, total = [], 0
        while True:
            part = os.read(descriptor, min(MIB, limit + 1 - total))
            if not part:
                break
            chunks.append(part)
            total += len(part)
            require(total <= limit, "original file exceeded its byte bound")
        after = os.fstat(descriptor)
        fields = ("st_dev", "st_ino", "st_mode", "st_uid", "st_gid",
                  "st_nlink", "st_size", "st_mtime_ns", "st_ctime_ns")
        require(all(getattr(before, k) == getattr(after, k) for k in fields),
                "original file changed while reading: " + str(path))
        value = b"".join(chunks)
        require(len(value) == before.st_size, "short original read")
        return value
    finally:
        os.close(descriptor)


def write(path, value):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True, mode=0o700)
    data = value if isinstance(value, bytes) else (
        json.dumps(value, indent=2, sort_keys=True, allow_nan=False) + "\n").encode()
    with path.open("xb") as stream:
        os.fchmod(stream.fileno(), 0o600)
        stream.write(data)
        stream.flush()
        os.fsync(stream.fileno())
    require(whole(path, max(len(data), 1)) == data, "exclusive output readback differs")
    return {"path": str(path), "bytes": len(data), "sha256": digest(data)}


def load_module(name, path, sha256):
    value = whole(path)
    require(digest(value) == sha256, "original helper differs: " + str(path))
    spec = importlib.util.spec_from_file_location(name, path)
    require(spec is not None and spec.loader is not None, "original module unavailable")
    module = importlib.util.module_from_spec(spec)
    sys.modules[name] = module
    spec.loader.exec_module(module)
    return module


def allocated(paths):
    seen, entries, total, started = set(), 0, 0, time.monotonic()
    stack = list(paths)
    while stack:
        path = stack.pop()
        if not path.exists() and not path.is_symlink():
            continue
        info = path.lstat()
        key = (info.st_dev, info.st_ino)
        if key in seen:
            continue
        seen.add(key)
        entries += 1
        require(entries <= POLICY["sampleEntries"]
                and time.monotonic() - started <= POLICY["sampleSeconds"],
                "bounded owned allocation sample exceeded its declaration")
        total += info.st_blocks * 512
        if stat.S_ISDIR(info.st_mode):
            with os.scandir(path) as iterator:
                stack.extend(Path(row.path) for row in iterator)
        else:
            require(stat.S_ISREG(info.st_mode) or stat.S_ISLNK(info.st_mode),
                    "unsupported object in owned output")
    return total


class Budget:
    def __init__(self, evidence, work, sdk):
        self.evidence, self.work, self.sdk = evidence, work, sdk
        self.started = time.monotonic()
        self.next_sample = 0.0
        self.minimum_free = shutil.disk_usage(evidence.parent).free
        self.peak_owned = 0
        self.peak_evidence = 0
        self.samples = []
        require(self.minimum_free >= POLICY["minimumFreeBytes"] +
                POLICY["concurrentReserveBytes"] + POLICY["ownedGrowthBytes"],
                "fresh package admission lacks the declared live floor, reserve and growth")
        require(not evidence.exists() and not work.exists() and not sdk.exists(),
                "fresh evidence, scratch and original SDK destination must be absent")

    def check(self, path):
        usage = shutil.disk_usage(path)
        free = usage.free
        self.minimum_free = min(self.minimum_free, free)
        require(free >= POLICY["minimumFreeBytes"] + POLICY["concurrentReserveBytes"],
                "current package live floor or concurrent reserve exhausted")
        require(time.monotonic() - self.started < POLICY["phaseSeconds"],
                "fixed package phase deadline exceeded")
        if time.monotonic() >= self.next_sample:
            own = allocated([self.evidence, self.work, self.sdk])
            evidence = allocated([self.evidence])
            self.peak_owned = max(self.peak_owned, own)
            self.peak_evidence = max(self.peak_evidence, evidence)
            require(own <= POLICY["ownedGrowthBytes"], "owned package allocation exceeded")
            require(evidence <= POLICY["evidenceBytes"], "complete evidence allocation exceeded")
            for path in self.evidence.glob("commands/*/original.log"):
                require(path.lstat().st_size <= POLICY["logBytes"], "original command log exceeded")
            self.samples.append({"elapsedSeconds": time.monotonic() - self.started,
                                 "freeBytes": free, "ownedAllocatedBytes": own,
                                 "evidenceAllocatedBytes": evidence})
            self.next_sample = time.monotonic() + 5
        return usage


class Owner:
    def __init__(self, module, evidence, root, work, budget):
        self.module, self.budget = module, budget
        self.commands = module.Commands(evidence / "commands", root)
        self.commands.environment.update(DEVELOPER_DIR=DEVELOPER,
            PYTHONDONTWRITEBYTECODE="1", TMPDIR=str(work / "tmp"),
            CLANG_MODULE_CACHE_PATH=str(work / "module-cache"),
            SWIFTPM_MODULECACHE_OVERRIDE=str(work / "module-cache"))
        # Only this imported helper's disk sampler is adapted. Its full class,
        # process lifecycle, positive ESRCH and owned-child cleanup stay exact.
        module.shutil = SimpleNamespace(disk_usage=budget.check)
        self.rows, self.count = [], 0

    def run(self, argv, label, seconds=120):
        self.count += 1
        require(self.count <= POLICY["maximumCommands"], "fixed command bound exceeded")
        self.budget.check(self.commands.root)
        remaining = POLICY["phaseSeconds"] - (time.monotonic() - self.budget.started)
        require(remaining > 30, "phase has no bounded child cleanup allowance")
        result_path = self.commands.root / label / "result.json"
        try:
            log, outcome = self.commands.run(argv, label, timeout=min(seconds, remaining - 25))
        finally:
            if result_path.is_file():
                original = whole(result_path)
                result = decode(original)
                self.rows.append({"label": label, "argv": list(map(str, argv)),
                                  "result": {"path": str(result_path), "sha256": digest(original)},
                                  "log": {"path": str(result_path.parent / "original.log"),
                                          "bytes": result["logBytes"], "sha256": result["logSHA256"]},
                                  "exitCode": result["exitCode"], "pgid": result.get("pgid"),
                                  "status": result["status"],
                                  "group": result["ownedGroupObservationStatus"]})
        self.budget.check(self.commands.root)
        return whole(log, POLICY["logBytes"])

    def closure(self):
        unresolved = []
        for group in self.commands.groups:
            if group in self.commands.absent_groups:
                continue
            observed = self.commands._observe_exited_group(group)
            if observed["status"] == "ABSENT_ESRCH":
                self.commands.absent_groups.add(group)
            else:
                unresolved.append({"pgid": group, **observed})
        return {"groups": self.commands.groups,
                "positivelyAbsent": sorted(self.commands.absent_groups),
                "unresolved": unresolved,
                "allKnownGroupsClosed": not unresolved and
                    set(self.commands.groups) <= self.commands.absent_groups}


def verify_sdk(root, spec):
    sdk = root / "Dependencies/Hanlin"
    expected = {row["path"]: row for row in spec["sdk"]["files"]}
    found, hashes = set(), {}
    for path in sorted(sdk.rglob("*")):
        require(not path.is_symlink(), "SDK snapshot contains a symlink")
        if path.is_dir():
            continue
        relative = path.relative_to(sdk).as_posix()
        if relative == ".pinkha-source.json":
            continue
        require(relative in expected and relative not in found, "unexpected SDK snapshot leaf")
        value = whole(path)
        row = expected[relative]
        require(len(value) == row["bytes"] and git_blob(value) == row["gitBlob"],
                "actual SDK original bytes differ: " + relative)
        found.add(relative)
        hashes[relative] = digest(value)
    require(found == set(expected) and len(found) == 1025, "whole 1025 SDK inputs missing")
    marker = whole(sdk / ".pinkha-source.json")
    data = decode(marker)
    require(data == {"revision": spec["sdk"]["commit"], "files": hashes},
            "original importer marker differs from the actual complete snapshot")
    return {"revision": data["revision"], "files": len(found),
            "logicalBytes": sum(row["bytes"] for row in expected.values()),
            "markerSHA256": digest(marker), "fileSHA256": hashes}


def tracked_guard(root, owner, label, allowed_locks, before=False):
    value = owner.run(["git", "diff", "--name-only", "-z", "HEAD", "--"],
                      label, 30)
    changed = set(filter(None, value.decode().split("\0")))
    require(changed <= (set() if before else set(allowed_locks)),
            "unreviewed tracked source changed: " + repr(sorted(changed)))
    return sorted(changed)


def source_admission(root, owner, spec, expected_sha):
    require(re.fullmatch("[0-9a-f]{40}", expected_sha or ""), "exact source commit required")
    require(os.environ.get("GITHUB_SHA") == expected_sha
            and os.environ.get("GITHUB_REPOSITORY") == spec["repository"]
            and os.environ.get("GITHUB_REF") == "refs/heads/" + spec["branch"]
            and os.environ.get("GITHUB_EVENT_NAME") == "workflow_dispatch",
            "actual hosted caller identity differs")
    for key in ("GITHUB_RUN_ID", "GITHUB_RUN_ATTEMPT"):
        require(re.fullmatch("[1-9][0-9]*", os.environ.get(key, "")), "actual hosted run identity missing")
    require(owner.run(["git", "rev-parse", "HEAD"], "source-head", 30).decode().strip()
            == expected_sha, "actual source HEAD differs")
    owner.run(["git", "merge-base", "--is-ancestor", spec["baseCommit"], expected_sha],
              "source-ancestry", 30)
    expected_trees = dict(spec["moduleTrees"])
    reuse_trees = spec.get("reuseMini13", {}).get("sourceTrees", {})
    require(not set(reuse_trees) & set(expected_trees), "overlapping reuse source-tree keys")
    expected_trees.update(reuse_trees)
    paths = sorted(expected_trees)
    actual = owner.run(["git", "rev-parse", *[expected_sha + ":" + p for p in paths]],
                       "source-module-trees", 30).decode().splitlines()
    require(actual == [expected_trees[p] for p in paths],
            "actual whole module tree differs from the reviewed composition")
    for path, row in spec["controlInputs"].items():
        value = whole(root / path)
        require(len(value) == row["bytes"] and digest(value) == row["sha256"],
                "reviewed source helper differs: " + path)
    for row in spec["selectedTestSources"]:
        value = whole(root / row["path"])
        require(len(value) == row["bytes"] and digest(value) == row["sha256"]
                and git_blob(value) == row["gitBlob"], "selected test source changed")
    actual_trees = dict(zip(paths, actual))
    return {"commit": expected_sha,
            "moduleTrees": {path: actual_trees[path] for path in spec["moduleTrees"]},
            "reuseSourceTrees": {path: actual_trees[path] for path in reuse_trees},
            "baseCommit": spec["baseCommit"], "testSources": spec["selectedTestSources"]}


def swift_args(root, work, package):
    return ["--package-path", str(root / "Modules" / package),
            "--scratch-path", str(work / "scratch" / package),
            "--cache-path", str(work / "cache"), "--config-path", str(work / "config"),
            "--security-path", str(work / "security")]


def pins(value):
    record = decode(value)
    require(record.get("version") in {2, 3} and isinstance(record.get("pins"), list),
            "unsupported original SwiftPM lock")
    result = {}
    for row in record["pins"]:
        key = row.get("identity")
        require(isinstance(key, str) and key not in result and row.get("kind") == "remoteSourceControl",
                "duplicate or unsupported SwiftPM pin")
        require(re.fullmatch("[0-9a-f]{40}", row.get("state", {}).get("revision", "")),
                "full resolved revision required")
        result[key] = row
    return result


def seed_resolution_lock(root, evidence, package, original, spec):
    # This is an authenticated original input, never a claimed resolver output.
    seed_row = spec["resolution"]["seed"]
    source = whole(root / seed_row["path"])
    require(len(source) == seed_row["bytes"] and digest(source) == seed_row["sha256"]
            and git_blob(source) == seed_row["gitBlob"], "authentic Main56 seed differs")
    require(len(pins(source)) == 56, "authentic Main56 pin count differs")
    target = root / "Modules" / package / "Package.resolved"
    require(whole(target) == original, "original cohort lock changed before seed")
    before = target.lstat()
    fields = ("st_dev", "st_ino", "st_mode", "st_uid", "st_gid",
              "st_nlink", "st_size", "st_mtime_ns", "st_ctime_ns")
    require(stat.S_ISREG(before.st_mode) and before.st_nlink == 1,
            "private regular cohort lock required")
    preserved = write(evidence / "locks" / "seed-input" / (package + ".Package.resolved"), source)
    descriptor = os.open(target, os.O_WRONLY | os.O_NOFOLLOW)
    try:
        opened = os.fstat(descriptor)
        require(all(getattr(before, k) == getattr(opened, k) for k in fields)
                and all(getattr(before, k) == getattr(target.lstat(), k) for k in fields),
                "cohort lock identity changed before exact seed copy")
        os.ftruncate(descriptor, 0)
        remaining = memoryview(source)
        while remaining:
            count = os.write(descriptor, remaining)
            require(count > 0, "short authentic seed write")
            remaining = remaining[count:]
        os.fsync(descriptor)
        copied = os.fstat(descriptor)
        require(all(getattr(before, k) == getattr(copied, k) for k in
                    ("st_dev", "st_ino", "st_mode", "st_uid", "st_gid", "st_nlink")),
                "cohort seed copy changed original file identity or permissions")
    finally:
        os.close(descriptor)
    require(whole(target) == source, "whole authentic seed readback differs")
    return preserved


def qualify_resolution(root, work, package, spec, graph_raw, lock_raw):
    actual = pins(lock_raw)
    approved = spec["dependencyPins"]
    for identity, row in actual.items():
        require(identity in approved, "unreviewed resolved dependency: " + identity)
        pin = approved[identity]
        require(row["state"]["revision"] == pin["state"]["revision"]
                and row["location"] in pin["locations"],
                "resolved original revision/location differs: " + identity)
        for key in ("version", "branch"):
            if key in row["state"]:
                require(row["state"][key] == pin["state"].get(key),
                        "resolved version/branch differs: " + identity)
    mandatory = set(spec["cohorts"][package]["mandatoryDependencyIdentities"])
    require(mandatory <= set(actual), "original package dependency missing from resolved lock")
    graph = decode(graph_raw)
    remotes, nodes = {}, []
    def walk(node):
        require(isinstance(node, dict) and isinstance(node.get("dependencies"), list),
                "actual original dependency graph malformed")
        name, url = node.get("identity"), node.get("url")
        path = Path(node.get("path", ""))
        require(path.is_absolute(), "actual resolved package path missing")
        nodes.append({"identity": name, "url": url, "path": str(path), "version": node.get("version")})
        if isinstance(url, str) and url.startswith("https://"):
            require(name in actual and url in approved[name]["locations"],
                    "actual dependency graph is not joined to its current resolved lock")
            require(path.resolve().is_relative_to((work / "scratch" / package).resolve()),
                    "remote package escaped its owned original SwiftPM checkout")
            remotes[name] = url
        else:
            require(path.resolve().is_relative_to(root), "local package escaped current source")
        for child in node["dependencies"]:
            walk(child)
    walk(graph)
    require(set(remotes) == set(actual), "lock and actual full dependency graph disagree")
    state_path = work / "scratch" / package / "workspace-state.json"
    state_raw = whole(state_path, 8 * MIB)
    state = decode(state_raw)
    rows = state.get("object", {}).get("dependencies")
    require(isinstance(rows, list), "actual SwiftPM checkout state missing")
    observed = {}
    for row in rows:
        reference, checkout = row.get("packageRef", {}), row.get("state", {})
        identity = reference.get("identity")
        if checkout.get("name") == "sourceControlCheckout":
            value = checkout.get("checkoutState", {})
            require(identity in actual and value.get("revision") == actual[identity]["state"]["revision"],
                    "actual checked-out revision differs from resolved original")
            require(identity not in observed, "duplicate checkout state")
            observed[identity] = value
    require(set(observed) == set(actual), "actual source-control checkout closure differs")
    return {"pins": actual, "graphSHA256": digest(graph_raw), "nodes": nodes,
            "workspaceStateSHA256": digest(state_raw), "checkoutStates": observed}, state_raw


def qualify_xctest(xunit, log, cohort):
    # Derived only from the repository's original operation-read XML + terminal
    # checks. The exact two Host suites are represented without filtering away
    # any case or foreign-suite record.
    expected = {(row["suite"], name) for row in cohort["suites"] for name in row["methods"]}
    tree = ET.fromstring(xunit)
    require(not any(list(tree.iter(tag)) for tag in ("failure", "error", "skipped")),
            "an actual XCTest method failed, errored or skipped")
    cases = []
    for case in tree.iter("testcase"):
        classname, name = case.get("classname", ""), case.get("name", "")
        prefix = cohort["testTarget"] + "."
        suite = classname[len(prefix):] if classname.startswith(prefix) else classname
        if name.startswith(classname + "."):
            name = name[len(classname) + 1:]
        require((suite, name) in expected, "unselected XCTest method executed")
        cases.append((suite, name))
    require(len(cases) == len(expected) and set(cases) == expected,
            "missing or duplicate original XCTest XML case")
    pattern = (r"^\s*Test Case '(?:-\[)?(?:" + re.escape(cohort["testTarget"]) +
               r"\.)?([A-Za-z0-9_]+)[. /](test\w+)\]?' (passed|failed|skipped)(?:\s|$)")
    terminals = re.findall(pattern, log, re.MULTILINE)
    require(len(terminals) == len(expected)
            and {(suite, name) for suite, name, _ in terminals} == expected
            and all(status == "passed" for _, _, status in terminals),
            "original XCTest terminals do not prove the exact clean set")
    return [{"suite": suite, "method": name, "status": "passed"} for suite, name in sorted(expected)]


def qualify_original_mini13(root, evidence, spec, receipt, sdk_before, original_reader):
    """Reuse only the retained a14 queue cohort after current input joins."""
    binding = spec["reuseMini13"]
    require(binding.get("enabled") is True and binding.get("package") == "PinkhaAnyHanlin",
            "only the reviewed original Mini13 continuation is supported")
    archive = whole(root / binding["archive"]["path"], MIB)
    require(len(archive) == binding["archive"]["bytes"]
            and digest(archive) == binding["archive"]["sha256"]
            and git_blob(archive) == binding["archive"]["gitBlob"],
            "whole original a14 archive differs")
    with zipfile.ZipFile(io.BytesIO(archive)) as zipped:
        rows = zipped.infolist()
        require(len(rows) == 187 and len({row.filename for row in rows}) == 187
                and sum(row.file_size for row in rows) == 2622489
                and all(not row.is_dir() and not row.flag_bits & 1
                        and not Path(row.filename).is_absolute()
                        and ".." not in Path(row.filename).parts
                        and row.file_size <= 4 * MIB for row in rows),
                "original a14 member inventory differs")
        members = {row.filename: zipped.read(row) for row in rows}
    # ZipFile.read checks every original CRC; the complete ZIP remains unchanged.
    original = decode(members["receipt.original.json"])
    require(original["sourceCommit"] == binding["sourceCommit"]
            and original["runID"] == binding["runID"]
            and original["runAttempt"] == "1"
            and original["status"] == "FAIL" and original["actualMethods"] == 13
            and original["expectedMethods"] == 22,
            "original failed aggregate or completed cohort identity differs")
    closure = original["ownerClosure"]
    require(closure["allKnownGroupsClosed"] is True and not closure["unresolved"]
            and len(closure["groups"]) == len(set(closure["groups"])) == 33
            and set(closure["groups"]) == set(closure["positivelyAbsent"]),
            "original owned groups lack positive recorded closure")
    # Historical groups are never probed again; these are their original records.
    require(original["toolchain"] == receipt["toolchain"],
            "actual compiler/runtime differs from the original Mini13 run")
    require(decode(members["sdk-before.json"]) == sdk_before,
            "whole current 1025-file imported SDK differs from original Mini13")
    for path in binding["wholeModuleTrees"]:
        require(original["source"]["moduleTrees"][path]
                == binding["wholeModuleTrees"][path]
                == receipt["source"]["moduleTrees"][path],
                "original Mini13 module differs: " + path)
    require(original["source"]["moduleTrees"]["Modules/PinkhaAnyHost"]
            == binding["originalHostTree"]
            and receipt["source"]["reuseSourceTrees"] == binding["sourceTrees"],
            "Host dependency production source differs")
    original_inputs = decode(members["inputs.original.json"])
    require(original_inputs["controlInputs"]["Modules/PinkhaAnyHost/Package.swift"]
            == spec["controlInputs"]["Modules/PinkhaAnyHost/Package.swift"],
            "Host package target membership differs")
    cohort = spec["cohorts"]["PinkhaAnyHanlin"]
    require(original_inputs["cohorts"]["PinkhaAnyHanlin"] == cohort
            and original_inputs["selectedTestSources"] == spec["selectedTestSources"]
            and original_inputs["dependencyPins"] == spec["dependencyPins"]
            and original_inputs["resolution"] == spec["resolution"],
            "original selections, package constraints or authentic lock rules differ")
    current = receipt["dependencyResolution"]["PinkhaAnyHanlin"]
    prior = original["dependencyResolution"]["PinkhaAnyHanlin"]
    for key in ("pins", "checkoutStates"):
        require(prior["qualified"][key] == current["qualified"][key],
                "original Mini13 actual dependency " + key + " differs")
    require(pins(members["locks/resolved/PinkhaAnyHanlin.Package.resolved"])
            == current["qualified"]["pins"], "retained actual resolved pins differ")
    started = decode(members["commands/pinkhaanyhanlin-selected-tests/started.json"])
    old_root, old_work = started["cwd"], original["work"]
    def graph_identity(value, checkout_root, work_root):
        if isinstance(value, dict):
            return {key: graph_identity(item, checkout_root, work_root)
                    for key, item in value.items()}
        if isinstance(value, list):
            return [graph_identity(item, checkout_root, work_root) for item in value]
        if isinstance(value, str):
            for prefix, marker in ((checkout_root + "/Modules/", "$ROOT/Modules/"),
                                   (checkout_root + "/Dependencies/Hanlin/", "$ROOT/Dependencies/Hanlin/"),
                                   (work_root + "/scratch/PinkhaAnyHanlin/checkouts/",
                                    "$WORK/scratch/PinkhaAnyHanlin/checkouts/")):
                if value.startswith(prefix):
                    return marker + value[len(prefix):]
        return value
    old_graph = decode(members["commands/pinkhaanyhanlin-graph/original.log"])
    new_graph = decode(whole(evidence / "commands/pinkhaanyhanlin-graph/original.log"))
    require(graph_identity(old_graph, old_root, old_work)
            == graph_identity(new_graph, str(root), receipt["work"]),
            "complete current Mini13 dependency graph differs beyond owned absolute roots")
    result = decode(members["commands/pinkhaanyhanlin-selected-tests/result.json"])
    tested = decode(members["commands/pinkhaanyhanlin-tested-source/result.json"])
    for command in (result, tested):
        require(command["status"] == "PASS_COMMAND" and command["exitCode"] == 0
                and command["ownedGroupObservationStatus"] == "ABSENT_ESRCH"
                and command["ownedGroupPresentAfterExit"] is False
                and not command["termination"] and not command["cleanupErrors"],
                "original selected tests/source check did not close successfully")
    source_changes = set(filter(None, members[
        "commands/pinkhaanyhanlin-tested-source/original.log"].decode().split("\0")))
    require(source_changes <= {"Modules/" + name + "/Package.resolved"
                               for name in spec["cohorts"]},
            "original tested shipping source changed")
    original_log = members["commands/pinkhaanyhanlin-selected-tests/original.log"]
    require(len(original_log) == result["logBytes"]
            and digest(original_log) == result["logSHA256"],
            "original actual test command log differs")
    directory = evidence / "reused-original-mini13"
    archive_ref = write(directory / "artifact.original.zip", archive)
    log_ref = write(directory / "original.log", original_log)
    event_ref = write(directory / "original-events.jsonl",
                      members["tests/PinkhaAnyHanlin/original-events.jsonl"])
    methods = [original_reader.Method(cohort["testTarget"], suite["suite"], method)
               for suite in cohort["suites"] for method in suite["methods"]]
    cases = original_reader.qualify_stream(Path(event_ref["path"]), methods, Path(log_ref["path"]))
    require(len(cases) == 13 and len(original["cohorts"]) == 1
            and original["cohorts"][0]["status"] == "PASS_EXACT_CURRENT_METHODS"
            and original["cohorts"][0]["cases"] == cases,
            "original method/event cohort differs")
    return {"package": "PinkhaAnyHanlin", "status": "PASS_REUSED_ORIGINAL_MINI13",
            "sourceCommit": original["sourceCommit"], "runID": original["runID"],
            "runAttempt": original["runAttempt"], "originalAggregateStatus": original["status"],
            "newlyExecutedMethods": 0, "reusedMethods": 13, "cases": cases,
            "archive": archive_ref, "events": event_ref, "log": log_ref,
            "currentSourceCommit": receipt["sourceCommit"],
            "currentSourceAndRuntimeJoin": "PASS", "graphRootsNormalizedOnly": True,
            "currentResolvedPins": current["qualified"]["pins"],
            "originalGroupClosure": closure}


def qualify_original_host_engine8(root, evidence, spec, receipt, sdk_before):
    """Reuse the actual 6f Host7/Engine1 after fresh current dependency admission."""
    binding = spec["reuseHostEngine8"]
    packages = ("PinkhaAnyHost", "PinkhaAnyEngine")
    require(binding.get("enabled") is True and binding.get("packages") == list(packages)
            and receipt.get("reusedMethods") == 13,
            "the exact original Mini13 join must precede Host7/Engine1 reuse")
    archive = whole(root / binding["archive"]["path"], MIB)
    require(len(archive) == binding["archive"]["bytes"]
            and digest(archive) == binding["archive"]["sha256"]
            and git_blob(archive) == binding["archive"]["gitBlob"],
            "whole original 6f archive differs")
    with zipfile.ZipFile(io.BytesIO(archive)) as zipped:
        rows = zipped.infolist()
        require(len(rows) == len({row.filename for row in rows}) == 199
                and sum(row.file_size for row in rows) == 4404871
                and all(not row.is_dir() and not row.flag_bits & 1
                        and not Path(row.filename).is_absolute()
                        and ".." not in Path(row.filename).parts
                        and "\\" not in row.filename and row.file_size <= 4 * MIB
                        for row in rows), "original 6f member inventory differs")
        members = {row.filename: zipped.read(row) for row in rows}
    # Every member CRC is checked; only original immutable bytes are retained.
    original = decode(members["receipt.original.json"])
    require(original["sourceCommit"] == binding["sourceCommit"]
            and original["runID"] == binding["runID"] and original["runAttempt"] == "1"
            and original["status"] == "FAIL" and original["actualMethods"] == 8
            and original["reusedMethods"] == 13 and original["expectedMethods"] == 22
            and original["error"] == {"type": "ValueError",
                                      "message": "pinkhaanyui-selected-tests failed: 1"},
            "original failed aggregate or completed cohort identity differs")
    closure = original["ownerClosure"]
    require(closure["allKnownGroupsClosed"] is True and not closure["unresolved"]
            and len(closure["groups"]) == len(set(closure["groups"])) == 35
            and set(closure["groups"]) == set(closure["positivelyAbsent"])
            and not original["preservationErrors"],
            "original 6f groups or preservation lack positive recorded closure")
    def member_ref(ref):
        prefix = original["evidence"] + "/"
        require(ref["path"].startswith(prefix), "original evidence reference escaped its root")
        name = ref["path"][len(prefix):]
        require(name in members and ".." not in Path(name).parts, "original reference missing")
        value = members[name]
        require(digest(value) == ref["sha256"]
                and ("bytes" not in ref or len(value) == ref["bytes"]),
                "original whole reference differs: " + name)
        return value
    commands = {row["label"]: row for row in original["commands"]}
    require(len(commands) == len(original["commands"]) == 35, "original command census differs")
    recorded_groups = set()
    for label, row in commands.items():
        result = decode(member_ref(row["result"]))
        started = decode(members["commands/" + label + "/started.json"])
        exited = decode(member_ref(result["processExitReceipt"]))
        log = member_ref(row["log"])
        require(result["ownedGroupObservationStatus"] == row["group"] == "ABSENT_ESRCH"
                and result["ownedGroupPresentAfterExit"] is False
                and not result["termination"] and not result["cleanupErrors"]
                and result["pgid"] == started["pgid"] == exited["pgid"] == row["pgid"]
                and result["exitCode"] == exited["exitCode"] == row["exitCode"]
                and result["status"] == row["status"]
                and result["argv"] == started["argv"] == exited["argv"] == row["argv"]
                and len(log) == result["logBytes"] and digest(log) == result["logSHA256"],
                "an original command has incomplete custody/closure: " + label)
        require((row["exitCode"] == 1 and row["status"] == "FAIL_COMMAND")
                if label == "pinkhaanyui-selected-tests"
                else (row["exitCode"] == 0 and row["status"] == "PASS_COMMAND"),
                "original command outcome differs: " + label)
        recorded_groups.add(row["pgid"])
    require(recorded_groups == set(closure["groups"]), "original group census differs")
    # These are historical closure records, never probes of reused process IDs.
    require(original["toolchain"] == receipt["toolchain"],
            "actual compiler/runtime differs from original Host7/Engine1")
    require(decode(members["sdk-before.json"]) == sdk_before,
            "whole current 1025-file imported SDK differs from original 6f")
    original_inputs = decode(members["inputs.original.json"])
    require(digest(members["inputs.original.json"]) == binding["originalInputs"]["sha256"]
            and len(members["inputs.original.json"]) == binding["originalInputs"]["bytes"]
            and git_blob(members["inputs.original.json"]) == binding["originalInputs"]["gitBlob"]
            and original["inputSHA256"] == binding["originalInputs"]["sha256"],
            "original input table differs")
    for field in ("controlInputs", "selectedTestSources", "dependencyPins", "resolution", "cohorts"):
        require(original_inputs[field] == spec[field],
                "original current source/control/selection contract differs: " + field)
    require(original["source"]["testSources"] == spec["selectedTestSources"],
            "original selected test bodies differ")
    for path, row in original["originalControlInputs"].items():
        value = members["original-controls/" + path]
        require(len(value) == row["bytes"] and digest(value) == row["sha256"],
                "original retained control differs: " + path)
    original_caller = members["original-controls/Tools/CurrentAnySwiftAcceptance/run_current_swift.py"]
    require(len(original_caller) == binding["originalCaller"]["bytes"]
            and digest(original_caller) == binding["originalCaller"]["sha256"]
            and git_blob(original_caller) == binding["originalCaller"]["gitBlob"],
            "original 6f caller differs")
    old_mini, current_mini = original["reusedMini13"], receipt["reusedMini13"]
    for key in ("status", "sourceCommit", "runID", "runAttempt", "originalAggregateStatus",
                "newlyExecutedMethods", "reusedMethods", "cases", "currentSourceAndRuntimeJoin",
                "currentResolvedPins", "graphRootsNormalizedOnly", "originalGroupClosure"):
        require(old_mini[key] == current_mini[key], "original a14/6f Mini13 join differs: " + key)
    require(old_mini["currentSourceCommit"] == original["sourceCommit"]
            and current_mini["currentSourceCommit"] == receipt["sourceCommit"],
            "original/current Mini13 source admission differs")
    for key in ("archive", "events", "log"):
        value = member_ref(old_mini[key])
        require(len(value) == current_mini[key]["bytes"]
                and digest(value) == current_mini[key]["sha256"],
                "original Mini13 whole evidence differs: " + key)
    for path, tree in binding["wholeModuleTrees"].items():
        require(original["source"]["moduleTrees"][path] == tree
                == receipt["source"]["moduleTrees"][path],
                "original Host/Engine dependency module differs: " + path)
    directory = evidence / "reused-original-host-engine8"
    archive_ref = write(directory / "artifact.original.zip", archive)
    original_receipt_ref = write(directory / "receipt.original.json", members["receipt.original.json"])
    original_inputs_ref = write(directory / "inputs.original.json", members["inputs.original.json"])
    original_cohorts = {row["package"]: row for row in original["cohorts"]}
    require(len(original["cohorts"]) == 2 and set(original_cohorts) == set(packages),
            "original passed cohort census differs")
    reused, local_modules = [], set()
    for name in packages:
        label, cohort = name.lower(), spec["cohorts"][name]
        require(cohort["library"] == "xctest", "original Host/Engine test library differs")
        prior = original["dependencyResolution"][name]
        current = receipt["dependencyResolution"][name]
        for key in ("pins", "checkoutStates"):
            require(prior["qualified"][key] == current["qualified"][key],
                    "original " + name + " actual dependency " + key + " differs")
        old_lock = members["locks/resolved/" + name + ".Package.resolved"]
        require(pins(old_lock) == current["qualified"]["pins"]
                and old_lock == members["locks/after/" + name + ".Package.resolved"],
                "original resolved/tested lock differs: " + name)
        started = decode(members["commands/" + label + "-selected-tests/started.json"])
        old_root, old_work = started["cwd"], original["work"]
        def graph_identity(value, checkout_root, work_root):
            if isinstance(value, dict):
                return {key: graph_identity(item, checkout_root, work_root)
                        for key, item in value.items()}
            if isinstance(value, list):
                return [graph_identity(item, checkout_root, work_root) for item in value]
            if isinstance(value, str):
                for prefix, marker in (
                        (checkout_root + "/Modules/", "$ROOT/Modules/"),
                        (checkout_root + "/Dependencies/Hanlin/", "$ROOT/Dependencies/Hanlin/"),
                        (work_root + "/scratch/" + name + "/checkouts/",
                         "$WORK/scratch/" + name + "/checkouts/")):
                    if value.startswith(prefix):
                        return marker + value[len(prefix):]
            return value
        old_graph = decode(members["commands/" + label + "-graph/original.log"])
        new_graph = decode(whole(evidence / ("commands/" + label + "-graph/original.log")))
        require(graph_identity(old_graph, old_root, old_work)
                == graph_identity(new_graph, str(root), receipt["work"]),
                "complete current dependency graph differs beyond owned roots: " + name)
        for node in prior["qualified"]["nodes"]:
            prefix = old_root + "/Modules/"
            if node["path"].startswith(prefix):
                relative = node["path"][len(prefix):]
                require("/" not in relative and "Modules/" + relative in binding["wholeModuleTrees"],
                        "unbound local source in original Host/Engine graph")
                local_modules.add("Modules/" + relative)
        for suffix in ("selected-tests", "tested-source"):
            require(commands[label + "-" + suffix]["status"] == "PASS_COMMAND"
                    and commands[label + "-" + suffix]["exitCode"] == 0,
                    "original test/source check did not pass: " + name)
        changes = set(filter(None, members[
            "commands/" + label + "-tested-source/original.log"].decode().split("\0")))
        require(changes <= {"Modules/" + package + "/Package.resolved"
                            for package in spec["cohorts"]}, "original tested source changed")
        log = members["commands/" + label + "-selected-tests/original.log"]
        xunit = members["tests/" + name + "/original-xunit.xml"]
        cases = qualify_xctest(xunit, log.decode(), cohort)
        require(len(cases) == cohort["expectedMethods"]
                and original_cohorts[name]["status"] == "PASS_EXACT_CURRENT_METHODS"
                and original_cohorts[name]["cases"] == cases
                and digest(xunit) == original_cohorts[name]["evidence"]["sha256"],
                "original exact XCTest cases/terminals differ: " + name)
        reused.append({"package": name, "status": "PASS_REUSED_ORIGINAL_CURRENT_METHODS",
                       "reusedMethods": len(cases), "newlyExecutedMethods": 0, "cases": cases,
                       "log": write(directory / name / "original.log", log),
                       "xunit": write(directory / name / "original-xunit.xml", xunit),
                       "currentResolvedPins": current["qualified"]["pins"]})
    require(local_modules == set(binding["wholeModuleTrees"])
            and sum(row["reusedMethods"] for row in reused) == 8,
            "original exact local dependency scope or eight-method count differs")
    return {"status": "PASS_REUSED_ORIGINAL_HOST7_ENGINE1", "reusedMethods": 8,
            "newlyExecutedMethods": 0, "cohorts": reused, "archive": archive_ref,
            "receipt": original_receipt_ref, "inputs": original_inputs_ref,
            "sourceCommit": original["sourceCommit"], "runID": original["runID"],
            "runAttempt": original["runAttempt"], "originalAggregateStatus": original["status"],
            "originalGroupClosure": closure, "currentSourceCommit": receipt["sourceCommit"],
            "currentSourceAndRuntimeJoin": "PASS", "graphRootsNormalizedOnly": True}


def execute(args, spec, receipt):
    root, hanlin = args.root.resolve(), args.hanlin_source.resolve()
    require(root == Path(os.environ.get("GITHUB_WORKSPACE", "")).resolve(),
            "original hosted workspace differs")
    require(platform.system() == "Darwin" and platform.machine() == "arm64",
            "actual Apple ARM64 compiler required")
    require(os.environ.get("DEVELOPER_DIR") == DEVELOPER, "selected Xcode27 developer root differs")
    require(sys.version_info >= (3, 12), "original owner needs native Python3.12")
    for name in ("PINKHA_ANY_NATIVE_ARTIFACT", "PINKHA_STRUCTURAL_HTTP_ACCEPTANCE",
                 "SWIFT_EXEC", "SWIFT_FLAGS", "OTHER_SWIFT_FLAGS", "SDKROOT", "TOOLCHAINS"):
        require(not os.environ.get(name), "unreviewed compiler/native override: " + name)
    run_id, attempt = os.environ.get("GITHUB_RUN_ID", ""), os.environ.get("GITHUB_RUN_ATTEMPT", "")
    require(re.fullmatch("[1-9][0-9]*", run_id) and re.fullmatch("[1-9][0-9]*", attempt),
            "actual workflow identity required")
    evidence = root / "build" / ("current-any-swift-" + run_id + "-" + attempt)
    work = Path(os.environ["RUNNER_TEMP"]).resolve() / ("pinkha-current-any-swift-" + run_id + "-" + attempt)
    require(hanlin == root / "build/any-current-hanlin-source" and hanlin.is_dir()
            and evidence.parent.is_dir(), "fixed original checkout/evidence parent missing")
    free = shutil.disk_usage(evidence.parent).free
    print(json.dumps({"phase": "FRESH_ADMISSION", "freeBytes": free,
                      "requiredBytes": POLICY["minimumFreeBytes"] +
                          POLICY["concurrentReserveBytes"] + POLICY["ownedGrowthBytes"],
                      "evidence": str(evidence), "work": str(work)}), flush=True)
    budget = Budget(evidence, work, root / "Dependencies/Hanlin")
    evidence.mkdir(mode=0o700)
    work.mkdir(mode=0o700)
    for child in ("tmp", "cache", "config", "security", "scratch", "module-cache"):
        (work / child).mkdir(mode=0o700)
    owner_module = load_module("current_any_original_owner", CONTROL / "owned73bb.py", OWNER_SHA)
    require(owner_module.FLOOR == POLICY["minimumFreeBytes"], "original owner floor differs")
    owner = Owner(owner_module, evidence, root, work, budget)
    receipt.update(evidence=str(evidence), work=str(work), runID=run_id, runAttempt=attempt,
                   sourceCommit=args.source_sha, actualMethods=0, phase="SOURCE_ADMISSION")
    def cancelled(signum, frame):
        owner.commands.cancelled = True
        raise KeyboardInterrupt("owned workflow signal " + str(signum))
    old_handlers = {s: signal.signal(s, cancelled) for s in (signal.SIGINT, signal.SIGTERM)}
    locks, resolved = {}, {}
    try:
        receipt["source"] = source_admission(root, owner, spec, args.source_sha)
        write(evidence / "inputs.original.json", whole(CONTROL / "inputs.json", 4 * MIB))
        original_controls = dict(spec["controlInputs"])
        for path in ("Tools/CurrentAnySwiftAcceptance/run_current_swift.py",
                     "Tools/CurrentAnySwiftAcceptance/owned73bb.py"):
            value = whole(root / path)
            original_controls[path] = {"bytes": len(value), "sha256": digest(value)}
        for path, row in original_controls.items():
            write(evidence / "original-controls" / path, whole(root / path))
        for row in spec["selectedTestSources"]:
            write(evidence / "original-tests" / row["path"], whole(root / row["path"]))
        receipt["originalControlInputs"] = original_controls
        lock_paths = ["Modules/" + name + "/Package.resolved" for name in spec["cohorts"]]
        tracked_guard(root, owner, "source-before", lock_paths, before=True)
        require(not owner.run(["git", "ls-files", "--others", "--exclude-standard", "-z", "--", "Modules"],
                              "untracked-module-source-before", 30),
                "untracked module source would enter original package compilation")
        for name in spec["cohorts"]:
            value = whole(root / "Modules" / name / "Package.resolved")
            locks[name] = value
            write(evidence / "locks" / "before" / (name + ".Package.resolved"), value)
        xcode = owner.run(["xcodebuild", "-version"], "xcode-version", 30).decode().strip()
        swift = owner.run(["swift", "--version"], "swift-version", 30).decode().strip()
        macos = owner.run(["sw_vers", "-productVersion"], "macos-version", 30).decode().strip()
        executable = owner.run(["xcrun", "--find", "swift"], "swift-executable", 30).decode().strip()
        require(re.fullmatch(r"Xcode 27(?:\.\d+)*\nBuild version [A-Za-z0-9]+", xcode),
                "actual original Xcode27 required")
        require(re.search(r"Apple Swift version 6\.4(?:[.\s])", swift),
                "actual reviewed Swift6.4 event/compiler contract required")
        require(int(macos.split(".")[0]) >= 26 and executable.startswith(DEVELOPER + "/"),
                "actual macOS platform or installed compiler path differs")
        for verb in ("package", "test"):
            help_text = owner.run(["swift", verb, "--help"], "swift-" + verb + "-help", 30).decode()
            require(all(flag in help_text for flag in
                        ("--scratch-path", "--cache-path", "--config-path", "--security-path")),
                    "installed original SwiftPM does not expose bounded path routing")
            if verb == "package":
                require("--disable-experimental-prebuilts" in help_text,
                        "installed SwiftPM lacks the reviewed complete source-graph mode")
        receipt["toolchain"] = {"xcode": xcode, "swift": swift, "macOS": macos,
                                "swiftExecutable": executable, "developerDir": DEVELOPER}
        original_reader = load_module("current_any_original_testing",
            root / "Tools/RelatedReadAuthority/run_packages.py",
            spec["controlInputs"]["Tools/RelatedReadAuthority/run_packages.py"]["sha256"])
        actual = owner.run(["git", "-C", str(hanlin), "rev-parse", "HEAD", "HEAD^{tree}"],
                           "hanlin-source-identity", 30).decode().splitlines()
        require(actual == [spec["sdk"]["commit"], spec["sdk"]["tree"]],
                "actual original Hanlin source differs")
        owner.run([sys.executable, "-B", str(root / "Tools/Hanlin/prepare_sdk.py"),
                   "--source", str(hanlin)], "original-sdk-materialize", 240)
        owner.run([sys.executable, "-B", str(root / "Tools/Hanlin/prepare_sdk.py"), "--check"],
                  "original-sdk-before-check", 30)
        sdk_before = verify_sdk(root, spec)
        receipt["sdkBefore"] = write(evidence / "sdk-before.json", sdk_before)
        receipt["dependencyResolution"] = {}
        for name, cohort in spec["cohorts"].items():
            label = name.lower()
            common = swift_args(root, work, name)
            observation = [*common, "--disable-experimental-prebuilts"]
            receipt["dependencyResolution"][name] = {
                "seedInput": seed_resolution_lock(root, evidence, name, locks[name], spec)}
            resolution_started = time.monotonic()
            owner.run(["swift", "package", *observation, "resolve"], label + "-resolve",
                      POLICY["resolveSeconds"])
            generated = whole(root / "Modules" / name / "Package.resolved")
            receipt["dependencyResolution"][name]["seedResolvedOriginal"] = write(
                evidence / "locks" / "seed-resolved" / (name + ".Package.resolved"), generated)
            asn1 = spec["dependencyPins"]["swift-asn1"]["state"]
            require(asn1 == {"revision": "917b472dbe53ba699cbb0495f9a95a084bc6364d",
                             "version": "1.7.4"}, "reviewed original ASN1 binding differs")
            remaining = POLICY["resolveSeconds"] - (time.monotonic() - resolution_started)
            require(remaining > 0, "original aggregate cohort resolution deadline exhausted")
            owner.run(["swift", "package", *observation, "resolve", "swift-asn1",
                       "--version", asn1["version"]], label + "-resolve-approved-asn1", remaining)
            require(time.monotonic() - resolution_started <= POLICY["resolveSeconds"],
                    "original aggregate cohort resolution deadline exceeded")
            lock = whole(root / "Modules" / name / "Package.resolved")
            resolved[name] = lock
            receipt["dependencyResolution"][name]["originalLock"] = write(
                evidence / "locks" / "resolved" / (name + ".Package.resolved"), lock)
            graph = owner.run(["swift", "package", *observation, "--force-resolved-versions",
                               "show-dependencies", "--format", "json"], label + "-graph", 60)
            qualified, state = qualify_resolution(root, work, name, spec, graph, lock)
            write(evidence / "dependencies" / (name + ".workspace-state.json"), state)
            receipt["dependencyResolution"][name]["qualified"] = qualified
            tracked_guard(root, owner, label + "-resolved-source", lock_paths)
        receipt["phase"] = "EXACT_CURRENT_PACKAGE_TESTS"
        receipt["cohorts"] = []
        receipt["reusedMethods"] = 0
        if spec.get("reuseMini13"):
            receipt["reusedMini13"] = qualify_original_mini13(
                root, evidence, spec, receipt, sdk_before, original_reader)
            receipt["reusedMethods"] = 13
        if spec.get("reuseHostEngine8"):
            receipt["reusedHostEngine8"] = qualify_original_host_engine8(
                root, evidence, spec, receipt, sdk_before)
            receipt["reusedMethods"] += 8
        receipt["qualifiedMethods"] = receipt["reusedMethods"]
        for name, cohort in spec["cohorts"].items():
            if name == "PinkhaAnyHanlin" and receipt.get("reusedMini13", {}).get("reusedMethods") == 13:
                continue
            if name in ("PinkhaAnyHost", "PinkhaAnyEngine") and receipt.get(
                    "reusedHostEngine8", {}).get("reusedMethods") == 8:
                continue
            label = name.lower()
            directory = evidence / "tests" / name
            directory.mkdir(parents=True, mode=0o700)
            expected = [(s["suite"], method) for s in cohort["suites"] for method in s["methods"]]
            # Swift Testing IDs retain the parameterless signature and may
            # append /sourceLocation; XCTest identifiers end at the method name.
            suffix = r"\(\)(?:/|$)" if cohort["library"] == "swift-testing" else "$"
            selected = "|".join("^" + re.escape(cohort["testTarget"] + "." + suite + "/" + method) + suffix
                                for suite, method in expected)
            common = swift_args(root, work, name)
            argv = ["swift", "test", "--verbose", *common, "--jobs", "2",
                    "--force-resolved-versions"]
            if cohort["library"] == "swift-testing":
                events = directory / "original-events.jsonl"
                argv += ["--disable-xctest", "--enable-swift-testing", "--no-parallel",
                         "--filter", selected, "--event-stream-output-path", str(events),
                         "--event-stream-version", "0"]
            else:
                xunit = directory / "original-xunit.xml"
                argv += ["--enable-xctest", "--disable-swift-testing", "--parallel",
                         "--num-workers", "1", "--filter", selected, "--xunit-output", str(xunit)]
            log = owner.run(argv, label + "-selected-tests", cohort["timeoutSeconds"])
            log_path = evidence / "commands" / (label + "-selected-tests") / "original.log"
            if cohort["library"] == "swift-testing":
                methods = [original_reader.Method(cohort["testTarget"], suite, method)
                           for suite, method in expected]
                cases = original_reader.qualify_stream(events, methods, log_path)
                terminal = {"path": str(events), "sha256": digest(whole(events))}
            else:
                cases = qualify_xctest(whole(xunit), log.decode(), cohort)
                terminal = {"path": str(xunit), "sha256": digest(whole(xunit))}
            require(len(cases) == cohort["expectedMethods"], "exact current method count differs")
            require(whole(root / "Modules" / name / "Package.resolved") == resolved[name],
                    "test compiler changed its actually resolved lock")
            tracked_guard(root, owner, label + "-tested-source", lock_paths)
            require(verify_sdk(root, spec) == sdk_before, "actual imported SDK changed during compilation")
            receipt["cohorts"].append({"package": name, "cases": cases, "evidence": terminal,
                                       "status": "PASS_EXACT_CURRENT_METHODS"})
            receipt["actualMethods"] += len(cases)
            receipt["qualifiedMethods"] = receipt["actualMethods"] + receipt["reusedMethods"]
        receipt["qualifiedMethods"] = receipt["actualMethods"] + receipt["reusedMethods"]
        expected_fresh = {0: 22, 13: 9, 21: 1}.get(receipt["reusedMethods"])
        require(expected_fresh is not None, "unreviewed original reuse count")
        require(receipt["actualMethods"] == expected_fresh and receipt["qualifiedMethods"] == 22,
                "fixed 22 methods lack exact fresh/reused coverage")
        require(not owner.run(["git", "ls-files", "--others", "--exclude-standard", "-z", "--", "Modules"],
                              "untracked-module-source-after", 30),
                "untracked module source appeared during original compilation")
        owner.run([sys.executable, "-B", str(root / "Tools/Hanlin/prepare_sdk.py"), "--check"],
                  "original-sdk-after-check", 30)
        sdk_after = verify_sdk(root, spec)
        require(sdk_after == sdk_before, "terminal actual SDK source differs")
        receipt["sdkAfter"] = write(evidence / "sdk-after.json", sdk_after)
        receipt.update(status=("PASS_CURRENT_ANY_SWIFT_PACKAGES_1_PLUS_ORIGINAL_HOST_ENGINE8_AND_MINI13"
                               if receipt["reusedMethods"] == 21 else
                               "PASS_CURRENT_ANY_SWIFT_PACKAGES_9_PLUS_ORIGINAL_MINI13"
                               if receipt["reusedMethods"] else "PASS_CURRENT_ANY_SWIFT_PACKAGES_22"),
                       phase="COMPLETE")
    except BaseException as exc:
        receipt.update(status="FAIL", error={"type": type(exc).__name__, "message": str(exc)})
        raise
    finally:
        receipt["commands"] = owner.rows
        receipt["ownerClosure"] = owner.closure()
        receipt["preservationErrors"] = []
        for name in locks:
            path = root / "Modules" / name / "Package.resolved"
            try:
                if path.is_file():
                    write(evidence / "locks" / "after" / (name + ".Package.resolved"), whole(path))
            except BaseException as exc:
                receipt["preservationErrors"].append(
                    {"path": str(path), "type": type(exc).__name__, "message": str(exc)})
        if receipt["preservationErrors"]:
            receipt["status"] = "FAIL_ORIGINAL_PRESERVATION"
        receipt["resource"] = {"policy": POLICY, "minimumFreeBytes": budget.minimum_free,
                               "peakOwnedAllocatedBytes": budget.peak_owned,
                               "peakEvidenceAllocatedBytes": budget.peak_evidence,
                               "samples": budget.samples}
        if not receipt["ownerClosure"]["allKnownGroupsClosed"]:
            receipt["status"] = "FAIL_UNRESOLVED_OWNED_GROUPS"
        write(evidence / "receipt.original.json", receipt)
        for signum, handler in old_handlers.items():
            signal.signal(signum, handler)
        print(json.dumps({"status": receipt["status"], "actualMethods": receipt["actualMethods"],
                          "reusedMethods": receipt.get("reusedMethods", 0),
                          "qualifiedMethods": receipt.get("qualifiedMethods", 0),
                          "receipt": str(evidence / "receipt.original.json"),
                          "allKnownGroupsClosed": receipt["ownerClosure"]["allKnownGroupsClosed"]}), flush=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, required=True)
    parser.add_argument("--hanlin-source", type=Path, required=True)
    parser.add_argument("--source-sha", required=True)
    args = parser.parse_args()
    spec = decode(whole(CONTROL / "inputs.json", 4 * MIB))
    receipt = {"schema": "pinkha-current-any-swift-22-v1", "status": "FAIL",
               "inputSHA256": digest(whole(CONTROL / "inputs.json", 4 * MIB)),
               "expectedMethods": 22, "uiKitMethodsExecuted": 0,
               "nativeHTTPExecuted": False, "w1EngineCohortsReplayed": False,
               "hanlinAcceptedCohortsReplayed": False,
               "mountedMiniAppDrainAcceptance": "NOT_RUN",
               "nativeArtifactOrAppAcceptance": "NOT_RUN"}
    execute(args, spec, receipt)
    expected = ("PASS_CURRENT_ANY_SWIFT_PACKAGES_1_PLUS_ORIGINAL_HOST_ENGINE8_AND_MINI13"
                if spec.get("reuseHostEngine8") else
                "PASS_CURRENT_ANY_SWIFT_PACKAGES_9_PLUS_ORIGINAL_MINI13"
                if spec.get("reuseMini13") else "PASS_CURRENT_ANY_SWIFT_PACKAGES_22")
    require(receipt["status"] == expected, "original phase did not pass")


if __name__ == "__main__":
    main()
