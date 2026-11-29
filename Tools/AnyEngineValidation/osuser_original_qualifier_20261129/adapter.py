"""Concrete serial os/user f9 adapter for the isolated Native56 owner.

This module does not instantiate GNU5, stage sources, change runtime floors,
or count native test events. The same physical owner supplies its already
admitted resources, one existing input reader, exact source-loaded modules,
and the separate source-pinned received-original qualifier. The latter's
unbound pin is a blocking source-composition prerequisite, never an acceptance
dictionary or optional callback. No action occurs on import.
"""
import copy
import hashlib
import json
import math
import os
from pathlib import Path
import signal
import stat
import time

SOURCE_PINS = {"resources":{"gitBlob":"c5f88072cf574f593e9792d1b80c13fca3f1a09a","bytes":54097,"sha256":"5867b4b5b46303075b8e1731f6448fc6f995a85253402074554fafb9fd5ad8d4"},"inputs":{"gitBlob":"0ebfbe55efef2c82a0c057bf955dc0b4895f4047","bytes":36783,"sha256":"7a9103ecf224a886dd27210461b0b7eca1dbda6b8a1e10ed791be00805b4f099"},"collector":{"gitBlob":"6e56d8a4824b84cb8947411c0e11b9009b629ee2","bytes":10378,"sha256":"6d36bc2e8b917adcfbc3dde8e6f33767b2eec3670fd14206e3d66969000a8cfe"},"f9":{"gitBlob":"e2155f395e5839ba0f8ed41e1057b9a228415f2c","bytes":9527,"sha256":"f9de18c0fdc879ff916ba34e9afa0da9d6b91444eebfa1e5a8d6a50d3523ca56"},"feeder":{"gitBlob":"71326fa243acd53e4dd8da0581ccc97291874156","bytes":120867,"sha256":"d900323c1a914c3a26c661f225e66b8f1b3febfbbeb96698a0243209f62dfa00"},"packet":{"gitBlob":"ef82f7002839ca84a3e958e465fb3037b477e702","bytes":37630,"sha256":"78c07f0b298d47396016087a48c14299f90d62171bdea36d55e0ac76457be6a5"},"policy":{"gitBlob":"f85bdf2f1166488a48a21e61bf50193a51ee87fe","bytes":36759,"sha256":"771781166fa9a4be787043f5452f0fdb76db373211e6eb521c76fefb28bf590a"}}
QUALIFIER_PIN = {"gitBlob":"a62b8e6d726ff193f3126d0ed428e5043ddf6044","bytes":50550,"sha256":"f49d95e580464caa580e5046af8b2f307ffa124c42036b8992bfc25dda029f1f"}  # Bind the separately reviewed actual source, then preserve the exact delta.
EXPECTED_ENVIRONMENT = {"PATH":"/mnt/development/toolchains/go1.27.4/go/bin:/usr/bin:/bin","HOME":"/root","GOPATH":"/root/go","LANG":"C.UTF-8","LC_ALL":"C.UTF-8","TZ":"UTC","GOROOT":"/mnt/development/toolchains/go1.27.4/go","GOOS":"linux","GOARCH":"arm64","GOENV":"off","GOTOOLCHAIN":"local","GOPROXY":"off","GOSUMDB":"off","GOWORK":"off","GOFLAGS":"-mod=readonly","GOCACHE":"/mnt/development/projects/caches/pinkha-w1-t2-go-cache-20261127","GOMODCACHE":"/root/go/pkg/mod","TMPDIR":"/mnt/development/projects/evidence/pinkha-w1-structural-native56-20261129-runtime1/fixtures","GOTMPDIR":"/mnt/development/projects/evidence/pinkha-w1-structural-native56-20261129-runtime1/temporary","CGO_ENABLED":"1","GOMAXPROCS":"2","GOMEMLIMIT":"1GiB","CC":"/usr/bin/aarch64-linux-gnu-gcc-13","CXX":"/usr/bin/aarch64-linux-gnu-g++-13","PINKHA_FRESH_FILES_FIXTURE_ROOT":"/mnt/development/projects/evidence/pinkha-w1-structural-native56-20261129-runtime1/fixtures"}
OUTPUT = Path("/mnt/development/projects/evidence/pinkha-w1-structural-native56-20261129-runtime1")
FEEDER = Path("/mnt/development/projects/evidence/pinkha-w1-structural-native56-20261129-preparation1/native56_osuser_feeder.py")
CWD = "/mnt/development/toolchains/go1.27.4/go/src/os/user"
CC = "/usr/bin/aarch64-linux-gnu-gcc-13"
NAMESPACES = ("net", "user", "mnt", "pid", "ipc", "uts", "cgroup")
ACTION_IDS = ("cgo_lookup_cgo.go-default", "cgo_lookup_cgo.go-unoptimized",
              "cgo_lookup_cgo.go-wrapper-headers", "getgrouplist_unix.go-default",
              "getgrouplist_unix.go-unoptimized", "getgrouplist_unix.go-wrapper-headers",
              "osuser-common-export-headers")
SMALL_CAP, LOG_CAP, ACTION_SECONDS = 32768, 131072, 5


def need(value, message):
    if not value:
        raise RuntimeError("native56 os/user f9 adapter: " + message)


def metadata11(st):
    return [str(value) for value in (
        st.st_dev, st.st_ino, st.st_mode, st.st_uid, st.st_gid, st.st_nlink,
        st.st_size, st.st_blocks, st.st_atime_ns, st.st_mtime_ns, st.st_ctime_ns)]


def pin(raw):
    need(type(raw) is bytes, "complete original byte body")
    return {"gitBlob": hashlib.sha1(b"blob " + str(len(raw)).encode("ascii") +
                                   b"\0" + raw).hexdigest(),
            "bytes": len(raw), "sha256": hashlib.sha256(raw).hexdigest()}


def unique(pairs):
    value = {}
    for key, item in pairs:
        need(key not in value, "unique original JSON keys")
        value[key] = item
    return value


def parse_original(raw, maximum):
    need(type(raw) is bytes and 0 < len(raw) <= maximum, "bounded whole original JSON")
    return json.loads(raw.decode("utf-8", "strict"), object_pairs_hook=unique,
                      parse_constant=lambda value: (_ for _ in ()).throw(
                          RuntimeError("nonfinite original JSON: " + value)))


def normal(row):
    return (type(row) is dict and row.get("exitCode") == 0 and
            row.get("stopReason") is None and row.get("processGroupAbsent") is True and
            row.get("forcedCleanup") is False and row.get("signals") == [] and
            row.get("cleanupErrors") == [] and not row.get("originalError") and
            not row.get("retentionError") and
            row.get("unreapedLeaderDuringGroupCleanup") is True)


class Native56OsUserAdapter:
    """One admitted physical owner; seven exact observations, no test commands.

    loaded_source_pins must be the same owner's actual complete control
    readback map for these concrete objects/modules. The separately frozen
    qualifier pin must be rebound in source before this constructor can pass.
    checkpoint is the owner's no-reset guard and returns exactly None.
    dependency_processes is that owner's distinct initially empty f9 ledger.
    """

    def __init__(self, resources, inputs, collector, f9, qualify_owned_original,
                 packet_raw, environment, loaded_source_pins, checkpoint,
                 dependency_processes):
        need(type(QUALIFIER_PIN) is dict and set(QUALIFIER_PIN) ==
             {"gitBlob", "bytes", "sha256"}, "mandatory concrete original-qualifier source pin")
        expected = {**SOURCE_PINS, "qualifier": QUALIFIER_PIN}
        need(type(loaded_source_pins) is dict and loaded_source_pins == expected and
             type(environment) is dict and environment == EXPECTED_ENVIRONMENT,
             "actual exact loaded sources and closed literal environment, never os.environ")
        need(callable(checkpoint) and callable(qualify_owned_original) and
             callable(collector.load_packet) and callable(collector.parse_dependency_log) and
             callable(collector.observe_seven) and callable(collector.qualify_source_bodies) and
             callable(f9.run),
             "concrete source-pinned modules and two-argument received-original qualifier")
        need(type(dependency_processes) is list and dependency_processes == [] and
             resources.phase == "OWNED" and resources.source_stage_completed is True and
             resources.output_fd is not None and resources.active_osuser is None and
             resources.osuser_actions == [] and inputs.root_fd == resources.roots["root"] and
             inputs.checkpoint is checkpoint and inputs.deadline == resources.main_deadline,
             "same source-complete owner, borrowed root/deadline and separate empty seven-row lane")
        need(type(packet_raw) is bytes and pin(packet_raw) == SOURCE_PINS["packet"],
             "whole exact seven-action packet")
        packet = collector.load_packet(packet_raw)
        need([action["actionId"] for action in packet["actions"]] == list(ACTION_IDS),
             "exact immutable seven-action order")
        state = inputs.summary()
        need(state.get("prepared") is True and state.get("completedObservations") == 0 and
             state.get("activeObservation") is None and state.get("failed") is False and
             state.get("closed") is False and state.get("unadmittedLeaves") == {},
             "one already-prepared concrete current-input reader")
        self.resources, self.inputs = resources, inputs
        self.collector, self.f9, self.qualifier = collector, f9, qualify_owned_original
        self.packet_raw, self.packet = packet_raw, packet
        self.environment, self.loaded_source_pins = dict(environment), copy.deepcopy(expected)
        self.checkpoint, self.processes = checkpoint, dependency_processes
        self.deadline, self.completed, self.active = resources.main_deadline, 0, None
        self.failed, self.collection_started, self.collection_complete = False, False, False
        self.records, self.originals = [], []
        self.input_source_join = None
        self.check()
        self.anchor_output()
        self.no_parent_alarm()

    def check(self, *, final=False):
        need(type(final) is bool and not self.failed and time.monotonic() < self.deadline and
             self.resources.phase in (("OWNED", "FINALIZING") if final else ("OWNED",)) and
             self.resources.source_stage_completed is True and
             self.resources.main_deadline == self.deadline and
             self.inputs.deadline == self.deadline,
             "same admitted source-complete owner and original main deadline")
        need(self.checkpoint() is None, "actual no-reset owner checkpoint")
        self.resources.guard()

    def no_parent_alarm(self):
        # f9 owns TERM/INT atomically around Popen. This owner must not install
        # an independent raising ALRM handler across that inherited boundary.
        need(signal.getitimer(signal.ITIMER_REAL) == (0.0, 0.0) and
             signal.getsignal(signal.SIGALRM) in (signal.SIG_DFL, signal.SIG_IGN),
             "no parent raising ALRM or additional timer across original f9 ownership")

    def anchor_output(self):
        """Join the full named path to the existing held private output FD."""
        self.resources.check_roots()
        root = self.resources.roots["root"]
        root_now = metadata11(os.fstat(root))
        need(root_now[:5] == self.resources.original_roots["root"][:5],
             "same actual physical root before a path-based f9 operation")
        parent, own, current = root, False, "/"
        lineage = [{"path": "/", "metadata11": root_now}]
        try:
            for component in OUTPUT.parts[1:]:
                self.resources.check_roots()
                before = os.stat(component, dir_fd=parent, follow_symlinks=False)
                need(stat.S_ISDIR(before.st_mode), "no alias in current f9 output ancestry")
                fd = self.resources.acquire(lambda component=component:
                    os.open(component, os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW |
                            os.O_NOATIME | os.O_CLOEXEC, dir_fd=parent))
                try:
                    opened = os.fstat(fd)
                    named = os.stat(component, dir_fd=parent, follow_symlinks=False)
                    need(metadata11(before) == metadata11(opened) == metadata11(named),
                         "same actual output ancestor before/open/named full11")
                    current = current.rstrip("/") + "/" + component
                    lineage.append({"path": current, "metadata11": metadata11(opened)})
                except BaseException:
                    self.resources.close_fd(fd)
                    raise
                if own:
                    self.resources.close_fd(parent)
                parent, own = fd, True
            need(metadata11(os.fstat(parent))[:5] ==
                 metadata11(os.fstat(self.resources.output_fd))[:5] ==
                 self.resources.output_identity[:5] and
                 metadata11(os.stat(OUTPUT.name, dir_fd=self.resources.roots["parent"],
                                    follow_symlinks=False))[:5] ==
                 self.resources.output_identity[:5],
                 "actual absolute output path is the same retained owner, with mutable directory times")
            return lineage
        finally:
            if own:
                self.resources.close_fd(parent)

    def parent_snapshot(self):
        """Only current self status and seven current namespace identities."""
        self.check()
        pid = os.getpid()
        def namespaces():
            result = {}
            for name in NAMESPACES:
                self.check()
                st = os.stat("/proc/%d/ns/%s" % (pid, name))
                need(st.st_dev > 0 and st.st_ino > 0, "positive current self namespace")
                result[name] = [st.st_dev, st.st_ino]
            return result
        first = namespaces()
        fd = self.resources.acquire(lambda: os.open(
            "/proc/%d/status" % pid, os.O_RDONLY | os.O_NOFOLLOW | os.O_CLOEXEC))
        try:
            need(stat.S_ISREG(os.fstat(fd).st_mode), "current self status only")
            raw = bytearray()
            while True:
                self.check()
                request = min(8192, 65537 - len(raw))
                need(request > 0, "bounded self status request")
                part = os.read(fd, request)
                if not part:
                    break
                raw.extend(part)
                need(len(raw) <= 65536, "bounded complete current self status")
        finally:
            self.resources.close_fd(fd)
        rows = [line.split(b":", 1)[1].strip() for line in bytes(raw).splitlines()
                if line.startswith(b"Seccomp_filters:")]
        need(len(rows) == 1 and rows[0].isascii() and rows[0].isdigit() and
             str(int(rows[0])).encode("ascii") == rows[0] and
             0 <= int(rows[0]) <= 64, "one actual canonical inherited filter count")
        need(os.getpid() == pid and namespaces() == first,
             "same current parent and namespace identities through the self-only observation")
        return {"callerPID": pid, "callerNamespaces": first,
                "callerSeccompFilters": int(rows[0])}

    def request_value(self, action, before, parent):
        controls = before["controls"]
        need(before["phase"] == "before" and before["actionID"] == action["actionId"] and
             before["actionIndex"] == action["index"] and
             controls["feeder"]["pin"] == SOURCE_PINS["feeder"] and
             controls["cwd"]["path"] == CWD, "exact concrete before frame supplies the request")
        def control(name):
            row = controls[name]
            return {"path": row["path"], "bytes": row["pin"]["bytes"],
                    "sha256": row["pin"]["sha256"], "metadata11": list(row["metadata11"])}
        self.anchor_output()
        return {"schema": "pinkha-native56-osuser-fixed-exec-request-v1",
                "actionID": action["actionId"], "packetPin": dict(SOURCE_PINS["packet"]),
                "feederPin": dict(SOURCE_PINS["feeder"]), "policyPin": dict(SOURCE_PINS["policy"]),
                "f9ArgvPrefix": ["/usr/bin/python3", "-I", "-B", str(FEEDER),
                                 "--action", action["actionId"]],
                "gccArgv": list(action["argv"]), "stdinPin": dict(action["stdin"]),
                "cwd": CWD, "cwdMetadata11": list(controls["cwd"]["metadata11"]),
                "environment": dict(self.environment),
                "driver": control("driver"), "library": control("library"),
                "outputOwner5": list(self.resources.output_identity[:5]), **copy.deepcopy(parent)}

    def observe_dependency(self, action_id, argv, stdin_raw, output_limit, timeout):
        try:
            return self._observe_dependency(action_id, argv, stdin_raw, output_limit, timeout)
        except BaseException:
            self.failed = True
            raise

    def _observe_dependency(self, action_id, argv, stdin_raw, output_limit, timeout):
        self.check()
        need(self.completed < 7 and self.active is None and
             type(action_id) is str and action_id == ACTION_IDS[self.completed],
             "one next action in the immutable serial sequence")
        action = self.packet["actions"][self.completed]
        need(type(argv) is list and argv == action["argv"] and
             type(stdin_raw) is bytes and pin(stdin_raw) == action["stdin"] and
             stdin_raw == action["stdinUTF8"].encode("utf-8") and
             type(output_limit) is int and output_limit == LOG_CAP and
             type(timeout) is int and timeout == ACTION_SECONDS,
             "complete frozen GCC argv/stdin and unchanged action/output limits")
        need(self.deadline - time.monotonic() >= ACTION_SECONDS,
             "whole action must fit the original remaining main deadline")
        index = self.completed
        need(len(self.processes) == index and len(self.resources.osuser_actions) == index,
             "no hidden observation or reused f9 process ledger")
        reserved = self.resources.begin_osuser_action(index)
        folder = OUTPUT / ("osuser-observation-%d" % index)
        need(reserved["folder"] == str(folder), "exact newly reserved physical observation lane")
        self.active = index
        before = self.inputs.before(action_id)
        parent = self.parent_snapshot()
        request = self.request_value(action, before, parent)
        retained_request = self.resources.write_osuser_request(index, request)
        request_pin = {key: retained_request["physical"][key]
                       for key in ("gitBlob", "bytes", "sha256")}
        need(0 < request_pin["bytes"] <= SMALL_CAP,
             "actual retained request pin precedes digest-bearing original argv")
        original_argv = ["/usr/bin/python3", "-I", "-B", str(FEEDER),
                         "--action", action_id, "--request-bytes", str(request_pin["bytes"]),
                         "--request-sha256", request_pin["sha256"],
                         "--request-git", request_pin["gitBlob"]]
        self.no_parent_alarm()
        self.anchor_output()
        self.check()
        began = time.monotonic()
        action_deadline = began + ACTION_SECONDS

        def observe():
            try:
                self.check()
                self.no_parent_alarm()
                self.anchor_output()
                # f9 creates this directory before its first observe callback,
                # which is before log open and Popen. Preserve that actual owner
                # now; every later receipt read joins it through the resources.
                directory = self.resources.open_directory(
                    self.resources.output_fd, folder.name, remember=True)
                try:
                    need(metadata11(os.fstat(directory))[:5] ==
                         self.resources.directories[folder.name][:5],
                         "same actually created observation directory before and after the child")
                finally:
                    self.resources.close_fd(directory)
                if time.monotonic() >= min(action_deadline, self.deadline):
                    return "exact os/user action timeout"
                return None
            except BaseException as error:
                return ("os/user current-owner guard: " + type(error).__name__ + ": " +
                        str(error))[:2048]

        def persist(path, value):
            path = Path(path)
            need(path.parent == folder and path.name in ("started.json", "result.json"),
                 "only actual original f9 start/result for this reserved observation")
            return self.resources.persist_osuser(path, value)

        def digest(path):
            need(Path(path) == folder / "original.log", "only this original combined f9 log")
            raw, _ = self.resources.read_osuser_log(path)
            need(type(raw) is bytes and len(raw) <= LOG_CAP,
                 "whole bounded original dependency output")
            return hashlib.sha256(raw).hexdigest()

        prior_count = len(self.processes)
        log_path, process_row = self.f9.run(
            folder, original_argv, CWD, dict(self.environment), ACTION_SECONDS,
            observe, persist, digest, self.processes)
        need(len(self.processes) == prior_count + 1 == index + 1 and
             self.processes[-1] is process_row and normal(process_row) and
             process_row.get("argv") == original_argv and
             process_row.get("cwd") == CWD and Path(log_path) == folder / "original.log",
             "same actual original f9 returned row and normally closed process group")
        self.anchor_output()
        self.check()
        originals = self.resources.read_osuser_originals(index)
        need(set(originals) == {"request", "mapping", "started", "result", "log"},
             "all five whole original bodies")
        for name, item in originals.items():
            need(type(item) is dict and set(item) == {"raw", "pin", "custody"} and
                 pin(item["raw"]) == item["pin"], "whole original canonical three-field pin")
        stored_request = parse_original(originals["request"]["raw"], SMALL_CAP)
        started = parse_original(originals["started"]["raw"], SMALL_CAP)
        result = parse_original(originals["result"]["raw"], SMALL_CAP)
        need(stored_request == request and originals["request"]["pin"] == request_pin and
             result == process_row and type(started) is dict and
             started.get("pid") == process_row.get("pid") == process_row.get("pgid") and
             started.get("argv") == original_argv and started.get("cwd") == CWD and
             originals["log"]["pin"]["sha256"] == process_row.get("logSHA256"),
             "actual returned row independently equals retained originals; no synthetic timestamps/PIDs")
        parsed = self.collector.parse_dependency_log(originals["log"]["raw"], action)
        after = self.inputs.after(action_id, parsed["paths"])
        original = {"schema": "pinkha-native56-osuser-owned-original-v1",
                    "actionID": action_id, "argv": list(action["argv"]), "cwd": CWD,
                    "packetPin": dict(SOURCE_PINS["packet"]),
                    "feederPin": dict(SOURCE_PINS["feeder"]),
                    "f9Pin": dict(SOURCE_PINS["f9"]),
                    "originalF9Argv": list(original_argv), **originals,
                    "inputChecks": {"before": before, "after": after},
                    "runtimeAuthority": False}
        qualification = self.qualifier(copy.deepcopy(action), copy.deepcopy(original))
        need(type(qualification) is dict, "plain JSON returned by the exact received-original qualifier")
        retained = self.resources.retain_osuser_evidence(index, process_row, qualification)
        self.records.append({"actionID": action_id, "index": index,
            "originalPins": {name: dict(item["pin"]) for name, item in originals.items()},
            "qualification": dict(retained["physical"]),
            "dependencyRule": copy.deepcopy(parsed),
            "nativeTestEventsCounted": 0, "runtimeAcceptance": False})
        self.originals.append(original)
        self.completed += 1
        self.active = None
        self.check()
        return copy.deepcopy(original)

    def collect(self):
        try:
            need(not self.collection_started and self.completed == 0 and
                 self.active is None, "one exact collection, no retry or replay")
            self.collection_started = True
            self.check()
            self.input_source_join = self.collector.qualify_source_bodies(
                self.packet_raw, self.inputs.source_bodies())
            collected = self.collector.observe_seven(self.packet_raw, self.observe_dependency)
            need(self.completed == len(self.processes) == len(self.records) == 7 and
                 len(collected["actions"]) == 7 and all(normal(row) for row in self.processes) and
                 collected["compilerOrTestAcceptance"] is False,
                 "exact seven observations with original f9 groups, no native test credit")
            for index, item in enumerate(collected["actions"]):
                need(item["original"] == self.originals[index] and
                     item["dependencyRule"] == self.records[index]["dependencyRule"],
                     "collector re-derives each exact original combined dependency rule")
            self.inputs.audit()
            self.resources.audit_osuser_retained()
            self.check()
            self.collection_complete = True
            return {"schema": "pinkha-native56-osuser-owned-seven-observations-v1",
                    "sourcePreambles": copy.deepcopy(self.input_source_join),
                    "observations": copy.deepcopy(self.records),
                    "combinedOutputBytes": collected["combinedOutputBytes"],
                    "allSevenOriginalF9RowsNormal": True,
                    "sameSharedGNU5PairRemainsOwnerControlled": True,
                    "originalsRetainedInTheirPhysicalLanes": True,
                    "noRetroactiveConsumedByteClaim": True,
                    "generatedCOrHeaderAcceptance": False,
                    "nativeTestEventsCounted": 0, "runtimeAcceptance": False}
        except BaseException:
            self.failed = True
            raise

    def audit_retained(self):
        need(not self.failed and self.collection_complete and self.completed == 7 and
             self.active is None, "final original/current input checks after the actual seven")
        self.check(final=True)
        inputs = self.inputs.audit()
        originals = self.resources.audit_osuser_retained()
        self.anchor_output()
        self.check(final=True)
        return {"schema": "pinkha-native56-osuser-owner-retention-recheck-v1",
                "currentInputs": inputs, "originals": originals,
                "runtimeAcceptance": False}

    def summary(self):
        return {"schema": "pinkha-native56-osuser-f9-adapter-summary-v1",
                "completedObservations": self.completed, "activeObservation": self.active,
                "failed": self.failed, "collectionStarted": self.collection_started,
                "collectionComplete": self.collection_complete,
                "records": copy.deepcopy(self.records),
                "ownedOriginalF9Rows": copy.deepcopy(self.processes),
                "sharedGNU5InstancesCreated": 0, "sharedGNU5PairsStartedOrClosed": 0,
                "sharedGNU5ControlBudgetResets": 0, "nativeTestEventsCounted": 0,
                "mappingAloneIsExecutionProof": False, "kernelExecTraceClaim": False,
                "runtimeAcceptance": False}
