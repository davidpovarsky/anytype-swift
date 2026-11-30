#!/usr/bin/python3
"""Current native56 Cgo/source/generated-file callback; no action on import.

This component borrows the one existing GNU5 observation, the one completed
os/user adapter, the public reader and the closed-WORK physical reader. It
starts no process, opens no path itself and creates no second input budget.
The aggregate owner must load every fixed dependency byte-exact and propagate
all failed current/final audits. Ordinary released cache reuse stays explicit.
"""
import copy
import hashlib
import json
import math
from collections.abc import Mapping
from pathlib import PurePosixPath
import re
import time

DECLARATIONS = json.loads("{\"schema\":\"pinkha-native56-current-cgo-declarations-v1\",\"sourcePins\":{\"modelReader\":{\"gitBlob\":\"bbfd6168f044d865e7150718ee08b86d91f118f2\",\"bytes\":58639,\"sha256\":\"272a5a237ca99a22d3812f46b5dfdb51c7a00f02b5098d94934b776e1d458ca3\"},\"ownedFiles\":{\"gitBlob\":\"d181c0d15b1514f1bb84629ac520f0793bfd3f3b\",\"bytes\":28317,\"sha256\":\"b13dcde93686e0244f3fd795ce85c9ef6fcbe47bdca62a3ed6e451bf6725eb0c\"},\"GNU5Consumer\":{\"gitBlob\":\"668dd3c9423042b995710378c418afc0d50c9395\",\"bytes\":54139,\"sha256\":\"4583aec5479a51d5f5409931b7f1d0fe3856786af99d2aade1d109a623ceffee\"},\"osUserAdapter\":{\"gitBlob\":\"ada5f981222c5da5ff46ab5aaf6ebb512ea306c8\",\"bytes\":26531,\"sha256\":\"01db6b5869ec2a066d10e208390a60920ff6d7341d92f4d4536ecf645194784d\"},\"osUserInputs\":{\"gitBlob\":\"ad5c57069b06b7a4ebf419b11a3af1aba040011a\",\"bytes\":40147,\"sha256\":\"e336b806717c4d088bdc92dd49fa18df1090de0b5b36e5b6ef2ca6b30b38002b\"},\"ledger\":{\"gitBlob\":\"5898454b195e54d1a73135677de641c4704c1a61\",\"bytes\":33604,\"sha256\":\"9ad5add0c8db650dcd1a592740f154b45bc5c00a086577f17f29d14f31756edb\"},\"sharedPacket\":{\"gitBlob\":\"3ae427536cdb2de7d72bde27047cfb2973c958e3\",\"bytes\":152926,\"sha256\":\"263075f5f9cadeda041751ed0e7253f87f3d818f12149feeb81e7195566d88b1\"},\"osUserPacket\":{\"gitBlob\":\"ef82f7002839ca84a3e958e465fb3037b477e702\",\"bytes\":37630,\"sha256\":\"78c07f0b298d47396016087a48c14299f90d62171bdea36d55e0ac76457be6a5\"},\"publicInputs\":{\"gitBlob\":\"68958fc92225f3a15a65c68042abbff8ae6c601e\",\"bytes\":60503,\"sha256\":\"ceeadaccff68bcde7d6ceeab1808a21046ffb9f0c45948de2e2f211e19e54567\"}},\"definingGo\":{\"exec\":{\"gitBlob\":\"a1647e56a4a681919fa8acf37dea1bce56371c6b\",\"bytes\":116116,\"sha256\":\"2fb323edc6a7643afd74aa757b01e528f6da4857de5984e8e1e66c461b29b534\"},\"action\":{\"gitBlob\":\"8b3897e215ed57ab303b040a786bc3945c80b505\",\"bytes\":42515,\"sha256\":\"7e264948cdf181f50560cbb21c95b2c526611923ea2e11d859a60f0962e786ec\"},\"gcc\":{\"gitBlob\":\"b8b8d6baec65543f239ccacf88d4ec8919a80ebb\",\"bytes\":100926,\"sha256\":\"ddb5b7cd1679b327e45968fe163315811fefddd3e5f748b980f1e874e876bb24\"},\"out\":{\"gitBlob\":\"17900c7159bc962328b9162df44a95d148b3af6a\",\"bytes\":64142,\"sha256\":\"28d13fe56f2bf5449d51b59f276f4458d83b8abe33df64ce0cbf3b4669c51eb4\"},\"shell\":{\"gitBlob\":\"ffb8f27271d4633d5bcca76923fd0da904cd6ff8\",\"bytes\":20256,\"sha256\":\"ffc69d476c2cde44a64c26693b2c9aeb42830ac2777f9f538ef268c86d57be2f\"}},\"modelPins\":{\"SDK\":{\"gitBlob\":\"9d39182c66687a629baf228cfde286bf0add8127\",\"bytes\":4295395,\"sha256\":\"f58ec8f60581811a13b3be3d85e6040bfad5bdfb8628dfa1f6373d9810085d9a\"},\"ANY\":{\"gitBlob\":\"48e106c99ed2c9d13a6ee8e4d04142e2277aa026\",\"bytes\":6478977,\"sha256\":\"07f6137630a4e2f0187a7226c3dcecd5573ad63904fb5055398d1bd6d494117e\"}},\"commandOrder\":[\"sdk-object34\",\"sdk-crdt13\",\"any-editor6\",\"any-migrationnative3\"],\"expectedCgo\":{\"net\":{\"id\":\"net\",\"name\":\"net\",\"dir\":\"/mnt/development/toolchains/go1.27.4/go/src/net\",\"files\":{\"CgoFiles\":[\"/mnt/development/toolchains/go1.27.4/go/src/net/cgo_linux.go\",\"/mnt/development/toolchains/go1.27.4/go/src/net/cgo_resnew.go\",\"/mnt/development/toolchains/go1.27.4/go/src/net/cgo_socknew.go\",\"/mnt/development/toolchains/go1.27.4/go/src/net/cgo_unix_cgo.go\",\"/mnt/development/toolchains/go1.27.4/go/src/net/cgo_unix_cgo_res.go\"],\"CFiles\":[],\"CXXFiles\":[],\"MFiles\":[],\"HFiles\":[],\"FFiles\":[],\"SFiles\":[],\"SwigFiles\":[],\"SwigCXXFiles\":[],\"SysoFiles\":[],\"EmbedFiles\":[]},\"cgoFlags\":{\"CgoCFLAGS\":[\"-fno-stack-protector\"],\"CgoCPPFLAGS\":[],\"CgoCXXFLAGS\":[],\"CgoFFLAGS\":[],\"CgoLDFLAGS\":[\"-lresolv\"],\"CgoPkgConfig\":[]}},\"os/user\":{\"id\":\"os/user\",\"name\":\"user\",\"dir\":\"/mnt/development/toolchains/go1.27.4/go/src/os/user\",\"files\":{\"CgoFiles\":[\"/mnt/development/toolchains/go1.27.4/go/src/os/user/cgo_lookup_cgo.go\",\"/mnt/development/toolchains/go1.27.4/go/src/os/user/getgrouplist_unix.go\"],\"CFiles\":[],\"CXXFiles\":[],\"MFiles\":[],\"HFiles\":[],\"FFiles\":[],\"SFiles\":[],\"SwigFiles\":[],\"SwigCXXFiles\":[],\"SysoFiles\":[],\"EmbedFiles\":[]},\"cgoFlags\":{\"CgoCFLAGS\":[\"-fno-stack-protector\"],\"CgoCPPFLAGS\":[],\"CgoCXXFLAGS\":[],\"CgoFFLAGS\":[],\"CgoLDFLAGS\":[],\"CgoPkgConfig\":[]}},\"runtime/cgo\":{\"id\":\"runtime/cgo\",\"name\":\"cgo\",\"dir\":\"/mnt/development/toolchains/go1.27.4/go/src/runtime/cgo\",\"files\":{\"CgoFiles\":[\"/mnt/development/toolchains/go1.27.4/go/src/runtime/cgo/cgo.go\"],\"CFiles\":[\"/mnt/development/toolchains/go1.27.4/go/src/runtime/cgo/gcc_clearenv.c\",\"/mnt/development/toolchains/go1.27.4/go/src/runtime/cgo/gcc_context.c\",\"/mnt/development/toolchains/go1.27.4/go/src/runtime/cgo/gcc_fatalf.c\",\"/mnt/development/toolchains/go1.27.4/go/src/runtime/cgo/gcc_libinit_unix.c\",\"/mnt/development/toolchains/go1.27.4/go/src/runtime/cgo/gcc_mmap.c\",\"/mnt/development/toolchains/go1.27.4/go/src/runtime/cgo/gcc_setenv.c\",\"/mnt/development/toolchains/go1.27.4/go/src/runtime/cgo/gcc_sigaction.c\",\"/mnt/development/toolchains/go1.27.4/go/src/runtime/cgo/gcc_traceback.c\",\"/mnt/development/toolchains/go1.27.4/go/src/runtime/cgo/gcc_unix.c\",\"/mnt/development/toolchains/go1.27.4/go/src/runtime/cgo/gcc_util.c\",\"/mnt/development/toolchains/go1.27.4/go/src/runtime/cgo/linux_syscall.c\",\"/mnt/development/toolchains/go1.27.4/go/src/runtime/cgo/pthread_unix.c\"],\"CXXFiles\":[],\"MFiles\":[],\"HFiles\":[\"/mnt/development/toolchains/go1.27.4/go/src/runtime/cgo/abi_arm64.h\",\"/mnt/development/toolchains/go1.27.4/go/src/runtime/cgo/abi_ppc64x.h\",\"/mnt/development/toolchains/go1.27.4/go/src/runtime/cgo/libcgo.h\",\"/mnt/development/toolchains/go1.27.4/go/src/runtime/cgo/libcgo_unix.h\"],\"FFiles\":[],\"SFiles\":[\"/mnt/development/toolchains/go1.27.4/go/src/runtime/cgo/asm_arm64.s\",\"/mnt/development/toolchains/go1.27.4/go/src/runtime/cgo/gcc_arm64.S\"],\"SwigFiles\":[],\"SwigCXXFiles\":[],\"SysoFiles\":[],\"EmbedFiles\":[]},\"cgoFlags\":{\"CgoCFLAGS\":[\"-Wall\",\"-Werror\",\"-fno-stack-protector\",\"-Wdeclaration-after-statement\",\"-std=gnu90\"],\"CgoCPPFLAGS\":[],\"CgoCXXFLAGS\":[],\"CgoFFLAGS\":[],\"CgoLDFLAGS\":[\"-lpthread\"],\"CgoPkgConfig\":[]}}},\"environment\":{\"PATH\":\"/mnt/development/toolchains/go1.27.4/go/bin:/usr/bin:/bin\",\"HOME\":\"/root\",\"GOPATH\":\"/root/go\",\"LANG\":\"C.UTF-8\",\"LC_ALL\":\"C.UTF-8\",\"TZ\":\"UTC\",\"GOROOT\":\"/mnt/development/toolchains/go1.27.4/go\",\"GOOS\":\"linux\",\"GOARCH\":\"arm64\",\"GOENV\":\"off\",\"GOTOOLCHAIN\":\"local\",\"GOPROXY\":\"off\",\"GOSUMDB\":\"off\",\"GOWORK\":\"off\",\"GOFLAGS\":\"-mod=readonly\",\"GOCACHE\":\"/mnt/development/projects/caches/pinkha-w1-t2-go-cache-20261127\",\"GOMODCACHE\":\"/root/go/pkg/mod\",\"TMPDIR\":\"/mnt/development/projects/evidence/pinkha-w1-structural-native56-20261129-runtime1/fixtures\",\"GOTMPDIR\":\"/mnt/development/projects/evidence/pinkha-w1-structural-native56-20261129-runtime1/temporary\",\"CGO_ENABLED\":\"1\",\"GOMAXPROCS\":\"2\",\"GOMEMLIMIT\":\"1GiB\",\"CC\":\"/usr/bin/aarch64-linux-gnu-gcc-13\",\"CXX\":\"/usr/bin/aarch64-linux-gnu-g++-13\",\"PINKHA_FRESH_FILES_FIXTURE_ROOT\":\"/mnt/development/projects/evidence/pinkha-w1-structural-native56-20261129-runtime1/fixtures\"}}")
GOROOT = "/mnt/development/toolchains/go1.27.4/go"
CC = "/usr/bin/aarch64-linux-gnu-gcc-13"
CGO = GOROOT + "/pkg/tool/linux_arm64/cgo"
OUTPUT = "/mnt/development/projects/evidence/pinkha-w1-structural-native56-20261129-runtime1"
GO_MARKER = "// Code generated by cmd/cgo; DO NOT EDIT.\n\n"
C_MARKER = "/* Code generated by cmd/cgo; DO NOT EDIT. */\n\n"
MAX_GENERATED = 2097152
MAX_GENERATED_FILES = 128
MAX_COMMAND_ROWS = 4096
MAX_PROOF_ROWS = 1024
MAX_REPORT = 1048576
FILE_FIELDS = {
    "cgoFiles": "CgoFiles", "cFiles": "CFiles", "cxxFiles": "CXXFiles",
    "mFiles": "MFiles", "hFiles": "HFiles", "sFiles": "SFiles",
    "fFiles": "FFiles", "swigFiles": "SwigFiles", "swigCXXFiles": "SwigCXXFiles",
    "sysoFiles": "SysoFiles", "embedFiles": "EmbedFiles",
}


def need(value, message):
    if not value:
        raise RuntimeError("native56 current Cgo inputs: " + message)


def whole_pin(raw):
    need(type(raw) is bytes, "one complete original byte body")
    return {"gitBlob": hashlib.sha1(b"blob " + str(len(raw)).encode("ascii") +
                                    b"\0" + raw).hexdigest(),
            "bytes": len(raw), "sha256": hashlib.sha256(raw).hexdigest()}


def plain(value, depth=0):
    need(depth <= 20, "finite owned JSON depth")
    if value is None or type(value) in (bool, int):
        return value
    if type(value) is float:
        need(math.isfinite(value), "finite original duration or observation number")
        return value
    if type(value) is str:
        need(len(value.encode("utf-8")) <= MAX_GENERATED, "bounded JSON string")
        return value
    if isinstance(value, Mapping):
        need(len(value) <= 10000 and all(type(key) is str for key in value),
             "bounded literal JSON mapping")
        return {key: plain(item, depth + 1) for key, item in value.items()}
    need(isinstance(value, (list, tuple)) and len(value) <= 10000,
         "bounded literal JSON sequence")
    return [plain(item, depth + 1) for item in value]


def canonical_hash(value):
    return hashlib.sha256(json.dumps(plain(value), sort_keys=True,
        separators=(",", ":"), ensure_ascii=True).encode("ascii")).hexdigest()


def unique(pairs):
    result = {}
    for key, item in pairs:
        need(key not in result, "unique received packet key")
        result[key] = item
    return result


def packet(raw, expected):
    need(type(raw) is bytes and whole_pin(raw) == expected,
         "whole exact independently source-reviewed packet")
    return json.loads(raw.decode("utf-8", "strict"), object_pairs_hook=unique,
        parse_constant=lambda value: (_ for _ in ()).throw(
            RuntimeError("nonfinite packet " + value)))


def absolute(path):
    need(type(path) is str and 0 < len(path.encode("utf-8")) <= 4096 and
         path.startswith("/") and "\\" not in path and
         all(ord(char) >= 32 and ord(char) != 127 for char in path) and
         str(PurePosixPath(path)) == path and ".." not in PurePosixPath(path).parts,
         "closed canonical absolute path")
    return path


def generated(path, work):
    absolute(path)
    need(re.fullmatch(re.escape(work) + r"/b[0-9]{3}/[^/]+", path) is not None,
         "one exact registered WORK action leaf")
    return path


def source_path(value, cwd):
    need(type(value) is str and value and "\\" not in value and
         ".." not in PurePosixPath(value).parts,
         "literal original source argument")
    if value.startswith("/"):
        return absolute(value)
    basename = value[2:] if value.startswith("./") else value
    need(basename not in ("", ".", "..") and "/" not in basename,
         "only the source-defined current-directory or bare-basename spelling")
    return absolute(cwd + "/" + basename)


def one_option(args, flag):
    need(args.count(flag) == 1 and args.index(flag) + 1 < len(args),
         "one original " + flag + " option")
    return args[args.index(flag) + 1]


def literal_includes(text):
    # A finite correspondence check, not a C preprocessor or a hermetic I/O claim.
    rows = []
    for line in text.splitlines():
        if re.match(r"^\s*#\s*include\b", line):
            match = re.fullmatch(r'\s*#\s*include\s*([<"][^>"\r\n]+[>"])\s*(?://[^\r\n]*)?', line)
            need(match is not None and len(match.group(1)) <= 4096,
                 "only a literal bounded generated include")
            rows.append(match.group(1))
    return rows


class Native56CurrentCgo:
    """Use the concrete objects once across the four original native commands.

    The public reader's independently pinned implementation is loaded by the
    aggregate owner; each returned row is checked against its closed API here.
    No callback can manufacture a GNU success or an os/user process receipt.
    """

    def __init__(self, model_set, public_inputs, owned_files, gnu, osuser, ledger,
                 shared_packet_raw, osuser_packet_raw, environment,
                 loaded_source_pins, deadline, checkpoint):
        need(type(loaded_source_pins) is dict and
             loaded_source_pins == DECLARATIONS["sourcePins"],
             "exact already-loaded fixed source dependencies")
        need(type(environment) is dict and environment == DECLARATIONS["environment"],
             "closed actual environment, never inherited ambient compiler settings")
        need(callable(checkpoint) and type(deadline) in (int, float) and
             math.isfinite(deadline) and time.monotonic() < deadline,
             "existing owner absolute deadline")
        need(all(callable(getattr(public_inputs, name, None)) for name in
                 ("read", "file", "tool", "audit", "summary")) and
             all(callable(getattr(owned_files, name, None)) for name in
                 ("read_generated", "keep_generated", "artifact", "verify_work", "audit_retained")) and
             callable(model_set.command_view) and callable(ledger.native_cgo_compiler_prefix),
             "concrete current model/public/closed-WORK/source grammar APIs")
        need(owned_files.deadline == osuser.deadline == deadline and
             owned_files.checkpoint is osuser.checkpoint is checkpoint and
             osuser.inputs.gnu is gnu and osuser.inputs.deadline == deadline and
             osuser.inputs.checkpoint is checkpoint,
             "same original owner, checkpoint and single GNU object")
        self.models, self.public, self.owned = model_set, public_inputs, owned_files
        self.gnu, self.osuser, self.ledger = gnu, osuser, ledger
        self.environment, self.deadline = dict(environment), deadline
        self.checkpoint = checkpoint
        self.shared = packet(shared_packet_raw, DECLARATIONS["sourcePins"]["sharedPacket"])
        self.os_packet = packet(osuser_packet_raw, DECLARATIONS["sourcePins"]["osUserPacket"])
        need(self.gnu.packet == self.shared,
             "shared successful original observation is for the same exact packet")
        self.failed, self.prepared, self.completed = False, False, []
        self.source_rows, self.source_bodies, self.preambles = {}, {}, {}
        self.generated_rows, self.reports = {}, {}
        self.gnu_identity = None
        self.osuser_identity = None
        self.source_declarations = {}
        self.tick()

    def tick(self):
        need(not self.failed and time.monotonic() < self.deadline,
             "unfailed original absolute owner deadline")
        need(self.checkpoint() is None, "owner checkpoint returns None or raises")

    def gnu_state(self, final=False):
        self.tick()
        summary = self.gnu.summary()
        active = (summary.get("completedPairs") == 0 and
                  summary.get("awaitingAfter") is True and self.gnu.needs_after is True)
        complete = (summary.get("completedPairs") == 1 and
                    summary.get("awaitingAfter") is False and self.gnu.needs_after is False)
        need(type(final) is bool and (active or (final and complete)) and
             summary.get("failed") is False and
             summary.get("controlReadLimitBytes") == 67108864 and
             type(summary.get("controlReadBytes")) is int and
             0 <= summary["controlReadBytes"] <= 67108864,
             "one current GNU5 pair and its one cumulative 64 MiB control budget")
        identity = {"consumer": DECLARATIONS["sourcePins"]["GNU5Consumer"],
                    "qualifiedOriginalSHA256": canonical_hash(self.gnu.qualified_original),
                    "inputPinsSHA256": canonical_hash(self.gnu.input_pins),
                    "inputLedgerSHA256": canonical_hash(self.gnu.input_ledger)}
        if self.gnu_identity is None:
            self.gnu_identity = copy.deepcopy(identity)
        need(identity == self.gnu_identity, "same original GNU job, controls and byte ledger")
        return {**identity, "completedPairs": summary["completedPairs"],
                "awaitingAfter": summary["awaitingAfter"],
                "controlReadBytes": summary["controlReadBytes"],
                "controlReadLimitBytes": 67108864}

    def osuser_state(self, final=False):
        self.tick()
        value = self.osuser.summary()
        need(value.get("completedObservations") == 7 and
             value.get("collectionComplete") is True and value.get("failed") is False and
             value.get("activeObservation") is None and
             value.get("sharedGNU5InstancesCreated") == 0 and
             value.get("sharedGNU5PairsStartedOrClosed") == 0 and
             value.get("sharedGNU5ControlBudgetResets") == 0 and
             value.get("nativeTestEventsCounted") == 0 and
             value.get("mappingAloneIsExecutionProof") is False and
             value.get("kernelExecTraceClaim") is False,
             "seven independently qualified original f9 observations, no invented execution proof")
        identity = canonical_hash({"records": value["records"],
                                   "rows": value["ownedOriginalF9Rows"]})
        if self.osuser_identity is None:
            self.osuser_identity = identity
        need(identity == self.osuser_identity, "same complete seven original observations")
        current = self.osuser.audit_retained()
        need(current.get("schema") == "pinkha-native56-osuser-owner-retention-recheck-v1" and
             current["currentInputs"]["completedObservations"] == 7 and
             current["currentInputs"]["pendingUnadmittedHeaders"] == 0,
             "same current raw originals, sources and first-admitted headers")
        self.gnu_state(final=final)
        return {"adapter": DECLARATIONS["sourcePins"]["osUserAdapter"],
                "qualifiedSevenSHA256": identity, "retention": plain(current),
                "newHeadersFirstAdmittedAfterProbe": True,
                "retroactiveProbeConsumedByteClaim": False}

    def package_views(self, command):
        need(command in DECLARATIONS["commandOrder"], "one original native command")
        context = "SDK" if command.startswith("sdk-") else "ANY"
        pin = DECLARATIONS["modelPins"][context]
        view = self.models.command_view(command, pin)
        expected_names = ["net", "runtime/cgo"]
        if command in ("sdk-object34", "any-migrationnative3"):
            expected_names.insert(1, "os/user")
        actual = {name: view["packages"][name] for name in expected_names}
        need(sorted(name for name, row in view["packages"].items()
                    if row["files"]["CgoFiles"]) == expected_names,
             "exact actual module-context Cgo membership")
        for name, row in actual.items():
            expected = DECLARATIONS["expectedCgo"][name]
            need(row["id"] == name and row["baseImportPath"] == name and
                 row["forTest"] is None and row["standard"] is True and
                 row["name"] == expected["name"] and row["dir"] == expected["dir"] and
                 plain(row["cgoFlags"]) == expected["cgoFlags"] and
                 all(list(row["files"][field]) == paths
                     for field, paths in expected["files"].items()),
                 "current complete standard Cgo file/flag record matches its exact declaration")
        return view, actual, expected_names

    def prepare(self):
        try:
            need(not self.prepared and not self.completed, "one initial Cgo source preparation")
            self.gnu_state()
            osuser = self.osuser_state()
            need(self.shared["selectedSourceCounts"] == {
                 "total": 23, "bytes": 44029, "cgoGo": 6, "c": 12, "header": 4, "gnuAssembly": 1},
                 "exact shared net/runtime source projection")
            rows = []
            for source in self.shared["selectedSources"]:
                rows.append({"path": source["path"],
                             "pin": {k: source[k] for k in ("gitBlob", "bytes", "sha256")},
                             "authority": "EXACT_SHARED_GNU_PACKET_SOURCE"})
            for source in self.os_packet["preambles"]:
                rows.append({"path": source["path"], "pin": dict(source["source"]),
                             "authority": "EXACT_ROOT907F_OSUSER_SOURCE"})
            need(len(rows) == 25 and len({row["path"] for row in rows}) == 25 and
                 sum(row["pin"]["bytes"] for row in rows) == 48156,
                 "only original shared23 plus distinct os/user2 whole sources")
            for row in rows:
                self.tick()
                raw, observed = self.public.read(row["path"], max(1, row["pin"]["bytes"]))
                need(whole_pin(raw) == row["pin"] and
                     observed.get("schema") == "pinkha-native56-public-input-file-v1" and
                     observed["path"] == row["path"] and
                     observed["bytes"] == row["pin"]["bytes"] and
                     observed["sha256"] == row["pin"]["sha256"] and
                     observed["gitBlob"] in (None, row["pin"]["gitBlob"]),
                     "actual current whole original source bytes through one public reader")
                self.source_declarations[row["path"]] = copy.deepcopy(row)
                self.source_rows[row["path"]] = plain(observed)
                self.source_bodies[row["path"]] = raw
            for row in self.shared["preambleDerivation"]["preambles"] + self.os_packet["preambles"]:
                path = row["path"]
                raw = self.source_bodies[path]
                lo, hi = row["commentByteRange"]
                comment = row["literalComment"].encode("utf-8")
                need(raw[lo:hi] == comment and whole_pin(comment) == row["comment"],
                     "exact original import-C comment slice")
                cleaned = "\n".join("" if re.match(r"^\s*#cgo\s", line) else line
                                    for line in row["literalComment"].split("\n"))
                need(cleaned == row["cleanedPreamble"] and
                     whole_pin(cleaned.encode("utf-8")) == row["cleaned"],
                     "source-defined directive blanking, no changed source preamble")
                self.preambles[path] = cleaned
            need(len(self.preambles) == 8, "exact six shared and two os/user preambles")
            for name, constant in self.shared["constants"].items():
                need(constant == self.os_packet["constants"][name] and
                     whole_pin(constant["text"].encode("utf-8")) ==
                     {key: constant[key] for key in ("gitBlob", "bytes", "sha256")},
                     "same independently derived actual Go generator constants")
            for command in DECLARATIONS["commandOrder"]:
                self.package_views(command)
            self.prepared = True
            self.tick()
            return {"schema": "pinkha-native56-current-cgo-preparation-v1",
                    "sourceCount": 25, "sourceBytes": 48156,
                    "sourceRows": copy.deepcopy(self.source_rows),
                    "gnu": self.gnu_state(), "osUser": osuser,
                    "actualGeneratedInputsRead": 0, "children": 0,
                    "compilerOrNativeAcceptance": False}
        except BaseException:
            self.failed = True
            raise

    def recheck_sources(self):
        need(self.prepared, "complete original source preparation")
        rows = []
        for path, old in self.source_rows.items():
            self.tick()
            current = self.public.file(path)
            need(current == old, "same current whole-admitted Cgo source row")
            rows.append(plain(current))
        return rows

    def current_gnu(self, final=False):
        before = self.gnu_state(final=final)
        # Explicitly reuse this exact source-pinned consumer method. It audits
        # metadata only, advances no pair and creates no new Reader or budget.
        observed = self.gnu._audit_inputs()
        after = self.gnu_state(final=final)
        need(observed.get("complete") is True and
             observed.get("publicInputPayloadBytesRehashed") == 0 and
             observed.get("children") == observed.get("writes") == observed.get("oldPIDProbes") == 0 and
             before == after, "complete current GNU metadata, without a pair or budget reset")
        return {"identity": after, "metadata": plain(observed)}

    def generated_body(self, path, work, proofs):
        generated(path, work)
        self.tick()
        need(type(proofs) is list and len(proofs) <= MAX_PROOF_ROWS,
             "same bounded original audit proof list")
        need(path in self.generated_rows or len(self.generated_rows) < MAX_GENERATED_FILES,
             "prospective finite Cgo generated-file count across four commands")
        raw, observed = self.owned.read_generated(path, MAX_GENERATED)
        need(type(raw) is bytes and len(raw) <= MAX_GENERATED and
             observed["path"] == path and whole_pin(raw) ==
             {k: observed[k] for k in ("gitBlob", "bytes", "sha256")},
             "whole actual generated body and current closed-WORK physical owner")
        old = self.generated_rows.get(path)
        need(old is None or old == observed, "same original generated bytes and full11")
        retained = self.owned.keep_generated(path, raw, observed)
        need(retained.get("preservedOriginalOwnedWork") is True and
             all(retained.get(k) == observed[k] for k in
                 ("path", "gitBlob", "bytes", "sha256", "metadata11")),
             "retain the genuine generated body in place")
        existing = [row for row in proofs if row["original"]["path"] == path]
        need(len(existing) <= 1, "unique existing original proof")
        if existing:
            need(existing[0]["original"] == observed and existing[0]["retained"] == retained,
                 "same existing audit proof, not a replaced observation")
        else:
            need(len(proofs) < MAX_PROOF_ROWS, "prospective original proof count")
            proofs.append({"original": plain(observed), "retained": plain(retained)})
        self.generated_rows[path] = plain(observed)
        return raw

    def bind_family(self, families, objdir, package, work):
        need(re.fullmatch(re.escape(work) + r"/b[0-9]{3}", objdir) is not None and
             package in DECLARATIONS["expectedCgo"], "one exact Cgo WORK family")
        previous = families.get(objdir)
        if previous is None:
            need(len(families) < 3 and
                 not any(row["package"] == package for row in families.values()),
                 "at most one action family per current standard Cgo package")
            families[objdir] = {"package": package, "generated": None,
                               "dynamic": None, "compiled": [], "link": None,
                               "goCompile": None}
        else:
            need(previous["package"] == package, "one package owns a complete Cgo action directory")
        return families[objdir]

    def model_context(self, model):
        need(type(model) is dict and model.get("schema") ==
             "pinkha-native56-command-build-view-v1", "actual bound audit command model")
        command = model["command"]
        view, packages, names = self.package_views(command)
        role = "SDK" if command.startswith("sdk-") else "ANY"
        need(model["moduleContext"] == role and
             model["model"] == DECLARATIONS["modelPins"][role] and
             model["packageIdentitySHA256"] == view["packageIdentitySHA256"] and
             model["cgo"] == names and
             len(model["packages"]) == len(view["packages"]) and
             {row["id"] for row in model["packages"]} == set(view["packages"]),
             "same complete command-specific package identities, never another MVS context")
        converted = {row["id"]: row for row in model["packages"]}
        need(all(not row["sysoFiles"] for row in converted.values()),
             "actual current command graph has no transitive system object")
        for name in names:
            row, original = converted[name], packages[name]
            need(row["baseImportPath"] == name and row["dir"] == original["dir"] and
                 row["name"] == original["name"] and row["forTest"] is None and
                 row["standard"] is True and
                 row["metadataSHA256"] == original["metadata"]["canonicalDescriptionSHA256"] and
                 row["cgoFlags"] == plain(original["cgoFlags"]) and
                 row["goFiles"] == list(original["files"]["GoFiles"]) and
                 all(row[out] == list(original["files"][field])
                     for out, field in FILE_FIELDS.items()),
                 "actual converted Cgo package preserves every source and flag declaration")
        module_cwd = OUTPUT + ("/source/.runtime-artifacts/sdk-source" if role == "SDK" else "/source")
        return command, converted, names, module_cwd

    def command_rows(self, observation, cgo_rows, gnu_rows):
        need(type(observation) is dict and set(observation) == {
             "compiledPackages", "reportedCommands", "internalLinkProbeDiagnostics"},
             "explicit same-audit compiler and original link-diagnostic context")
        commands = observation["reportedCommands"]
        need(type(commands) is list and len(commands) <= MAX_COMMAND_ROWS and
             type(cgo_rows) is list and len(cgo_rows) <= 6 and
             type(gnu_rows) is list and len(gnu_rows) <= 96 and
             type(observation["compiledPackages"]) is list and
             len(observation["compiledPackages"]) <= 1000 and
             type(observation["internalLinkProbeDiagnostics"]) is list and
             len(observation["internalLinkProbeDiagnostics"]) <= 3,
             "prospective finite original command, compile and diagnostic rows")
        used = set()
        for row in cgo_rows + gnu_rows:
            need(type(row) is dict and
                 set(row) in ({"argv", "cwd", "environment"},
                              {"argv", "cwd", "environment", "backgroundProbe"}) and
                 type(row["argv"]) is list and 1 <= len(row["argv"]) <= 256 and
                 all(type(arg) is str and len(arg) <= 8192 for arg in row["argv"]),
                 "closed original command shape")
            matches = [index for index, candidate in enumerate(commands) if candidate == row]
            need(len(matches) == 1 and matches[0] not in used,
                 "each actual Cgo/GNU row retains one unique original trace coordinate")
            used.add(matches[0])
        diagnostics = {}
        for row in observation["internalLinkProbeDiagnostics"]:
            need(type(row) is dict and set(row) == {
                 "traceLineIndex", "output", "reportedCommandIndex", "status", "diagnosticOnly"} and
                 type(row["reportedCommandIndex"]) is int and
                 0 <= row["reportedCommandIndex"] < len(commands) and
                 type(row["traceLineIndex"]) is int and row["traceLineIndex"] >= 0 and
                 row["diagnosticOnly"] is True and row["status"] in ("succeeded", "failed") and
                 type(row["output"]) is str and len(row["output"]) <= 8192 and
                 row["reportedCommandIndex"] not in diagnostics,
                 "one exact original internal-link diagnostic coordinate")
            diagnostics[row["reportedCommandIndex"]] = row
        return commands, diagnostics

    def parse_cgo(self, row, model, families, work, module_cwd):
        args, cwd = row["argv"], row["cwd"]
        need(args[0] == CGO and "backgroundProbe" not in row,
             "only the exact public cgo executable")
        if "-objdir" in args:
            objarg = one_option(args, "-objdir")
            need(objarg.endswith("/") and not objarg.endswith("//"),
                 "original runCgo action directory keeps its one trailing separator")
            objdir = objarg[:-1]
            package = one_option(args, "-importpath")
            need(package in model, "current declared Cgo package")
            expected = DECLARATIONS["expectedCgo"][package]
            need(cwd == expected["dir"] and row["environment"] == ["TERM=dumb", "CGO_LDFLAGS="],
                 "actual source-defined Cgo package cwd and explicit cleared ldflag environment")
            ldflags = ["-O2", "-g"] + expected["cgoFlags"]["CgoLDFLAGS"]
            prefix = [CGO, "-objdir", objarg, "-importpath", package]
            if package == "runtime/cgo":
                prefix += ["-import_runtime_cgo=false", "-import_syscall=false"]
            prefix += ["-ldflags=" + " ".join(json.dumps(value, ensure_ascii=True) for value in ldflags),
                       "--", "-I", objarg, "-O2", "-g"]
            prefix += expected["cgoFlags"]["CgoCFLAGS"]
            need(args[:len(prefix)] == prefix and
                 [source_path(value, cwd) for value in args[len(prefix):]] ==
                 expected["files"]["CgoFiles"],
                 "whole observed runCgo flags and ordered current public Go inputs")
            family = self.bind_family(families, objdir, package, work)
            need(family["generated"] is None, "one original generator invocation per action family")
            family["generated"] = plain(row)
            return
        need("-dynpackage" in args and cwd == module_cwd and
             row["environment"] == ["TERM=dumb"], "only the original dynamic-import Cgo route")
        name = one_option(args, "-dynpackage")
        choices = [key for key in model if key in DECLARATIONS["expectedCgo"] and
                   DECLARATIONS["expectedCgo"][key]["name"] == name]
        need(len(choices) == 1, "one current dynamic-import package name")
        package = choices[0]
        dynobj = generated(one_option(args, "-dynimport"), work)
        objdir = str(PurePosixPath(dynobj).parent)
        expected = [CGO, "-dynpackage", name, "-dynimport", objdir + "/_cgo_.o",
                    "-dynout", objdir + "/_cgo_import.go"]
        if package == "runtime/cgo":
            expected += ["-dynlinker"]
        need(args == expected, "whole source-defined dynamic-import command")
        family = self.bind_family(families, objdir, package, work)
        need(family["dynamic"] is None, "one original dynamic-import invocation")
        family["dynamic"] = plain(row)

    def object_inputs(self, package, objdir):
        declaration = DECLARATIONS["expectedCgo"][package]
        files = declaration["files"]
        inputs = [objdir + "/_cgo_export.c"]
        inputs += [objdir + "/" + PurePosixPath(path).stem + ".cgo2.c"
                   for path in files["CgoFiles"]]
        inputs += [path for path in files["SFiles"]
                   if package != "runtime/cgo" or PurePosixPath(path).name.startswith("gcc_")]
        inputs += files["CFiles"]
        need(len(inputs) == len(set(inputs)) and 1 <= len(inputs) <= 32,
             "source-defined finite ordered cgoAction C/assembly input sequence")
        return {objdir + "/_x%03d.o" % (index + 1): path
                for index, path in enumerate(inputs)}

    def compiler_prefix(self, args, stop, cwd, command, names, work):
        prefix = list(args[:stop])
        need(len(prefix) >= 3, "complete original compilerCmd prefix")
        if prefix[2] == ".":
            need(cwd in [DECLARATIONS["expectedCgo"][name]["dir"] for name in names],
                 "only ShowCmd's actual package-directory abbreviation")
            prefix[2] = cwd
        shape = {"command": command, "CC": CC, "GOROOT": GOROOT,
                 "packageDirectories": tuple(DECLARATIONS["expectedCgo"][name]["dir"] for name in names),
                 "sourceDerivedRepresentationOnly": True}
        self.ledger.native_cgo_compiler_prefix(
            [value.replace(work, "$WORK") for value in prefix], shape, work)
        packages = [name for name in names
                    if prefix[2] == DECLARATIONS["expectedCgo"][name]["dir"]]
        need(len(packages) == 1, "compiler prefix owns one exact current Cgo package")
        return packages[0]

    def parse_gnu(self, row, command, names, families, work, module_cwd, commands, diagnostics):
        if "backgroundProbe" in row:
            # The already-qualified ledger binds its original coordinate and
            # closed argv. It deliberately does not turn '|| true' into success.
            need(row["argv"][0] == CC and row["environment"] == [] and row["cwd"] == work,
                 "unchanged source-grounded global probe representation")
            return {"kind": "retained-background-probe", "row": plain(row),
                    "individualProbeExitStatusKnown": False}
        args, cwd = row["argv"], row["cwd"]
        need(args[0] == CC and row["environment"] == ["TERM=dumb"] and
             args.count("-o") == 1, "only the exact original GCC driver and environment")
        out = generated(one_option(args, "-o"), work)
        objdir = str(PurePosixPath(out).parent)
        at = args.index("-o")
        if "-c" in args:
            need(args.count("-c") == 1 and args[at:] == ["-o", out, "-c", args[-1]] and
                 "/" not in args[-1] and args[-1] not in ("", ".", ".."),
                 "the actual ccompile final output/input flags and bare basename")
            include_at = [index for index, value in enumerate(args[:at]) if value == "-I"]
            need(len(include_at) == 2 and include_at[0] == 1,
                 "compilerCmd package include and the one original generated include")
            start = include_at[1]
            package = self.compiler_prefix(args, start, cwd, command, names, work)
            declaration = DECLARATIONS["expectedCgo"][package]
            baseflags = ["-I", objdir + "/", "-O2", "-g"] + declaration["cgoFlags"]["CgoCFLAGS"]
            flags = args[start:at]
            need(flags[:len(baseflags)] == baseflags,
                 "whole original Cgo CPP/C flags and generated include directory")
            tail = flags[len(baseflags):]
            if tail and tail[0] in (
                    "-ffile-prefix-map=" + GOROOT + "=/_/GOROOT",
                    "-fdebug-prefix-map=" + GOROOT + "=/_/GOROOT"):
                tail = tail[1:]
            if tail and re.fullmatch(r"-frandom-seed=[A-Za-z0-9_-]{1,128}", tail[0]):
                tail = tail[1:]
            need(not tail, "only original optional debug-map/action-seed flags after current CFLAGS")
            inputs = self.object_inputs(package, objdir)
            expected_input = (objdir + "/_cgo_main.c" if out == objdir + "/_cgo_main.o"
                              else inputs.get(out))
            need(expected_input is not None and
                 cwd == str(PurePosixPath(expected_input).parent) and
                 args[-1] == PurePosixPath(expected_input).name,
                 "actual original output index, source basename and source-owning cwd")
            family = self.bind_family(families, objdir, package, work)
            need(not any(value["output"] == out for value in family["compiled"]),
                 "one successful original compile representation per Cgo object")
            family["compiled"].append({"output": out, "input": expected_input, "row": plain(row)})
            return {"kind": "compile", "package": package, "input": expected_input,
                    "output": out, "observedFlags": list(flags)}
        package = self.compiler_prefix(args, at, cwd, command, names, work)
        need(cwd == module_cwd and out == objdir + "/_cgo_.o",
             "only gccld's original module-root cwd and exact dynimport intermediate")
        inputs = self.object_inputs(package, objdir)
        expected = [objdir + "/_cgo_main.o"] + list(inputs)
        suffix = ["-O2", "-g"] + DECLARATIONS["expectedCgo"][package]["cgoFlags"]["CgoLDFLAGS"]
        need(args[at:] == ["-o", out] + expected + suffix,
             "whole ordered main/collect-cgo objects and original link flags")
        positions = [index for index, candidate in enumerate(commands) if candidate == row]
        need(len(positions) == 1 and positions[0] in diagnostics,
             "the actual gccld row has its retained original completion annotation")
        diagnostic = diagnostics[positions[0]]
        family = self.bind_family(families, objdir, package, work)
        need(family["link"] is None, "one original internal-link probe")
        family["link"] = {"row": plain(row), "diagnostic": plain(diagnostic),
                          "objects": expected, "output": out}
        return {"kind": "internal-link-probe", "package": package, "output": out,
                "diagnostic": plain(diagnostic), "objects": expected}

    def validate_generated(self, path, package, work, proofs):
        raw = self.generated_body(path, work, proofs)
        need(b"\0" not in raw, "actual Cgo text has no NUL byte")
        text = raw.decode("utf-8", "strict")
        leaf = PurePosixPath(path).name
        declaration = DECLARATIONS["expectedCgo"][package]
        constants = {name: value["text"] for name, value in self.shared["constants"].items()}
        package_preambles = {source: self.preambles[source]
                             for source in declaration["files"]["CgoFiles"]}
        known_includes = set()
        for body in list(package_preambles.values()) + list(constants.values()):
            known_includes.update(literal_includes(body))
        result = {"path": path, "pin": whole_pin(raw), "package": package,
                  "sourceGenerator": DECLARATIONS["definingGo"]["out"],
                  "wholeSemanticRegenerationClaim": False}
        if leaf.endswith(".cgo1.go"):
            source = next((value for value in package_preambles
                           if PurePosixPath(value).stem + ".cgo1.go" == leaf), None)
            need(source is not None and
                 text.startswith(GO_MARKER + "//line " + source + ":1:1\n") and
                 re.search(r"(?m)^package[ \t]+" + re.escape(declaration["name"]) +
                           r"(?:[ \t]*(?://[^\r\n]*)?)?$", text) is not None,
                 "genuine first Cgo Go output retains its exact original source coordinate and package")
            result.update(kind="cgo-go-rewrite", originalSource=source,
                          originalSourcePin=self.source_declarations[source]["pin"])
        elif leaf.endswith(".cgo2.c"):
            source = next((value for value in package_preambles
                           if PurePosixPath(value).stem + ".cgo2.c" == leaf), None)
            need(source is not None and
                 text.startswith(constants["builtinProlog"] + "\n") and
                 text.count(constants["gccProlog"]) == 1 and
                 text.count(package_preambles[source]) == 1 and
                 set(literal_includes(text)) <= known_includes,
                 "actual second Cgo output joins the whole source preamble and generator prolog")
            result.update(kind="cgo-c-wrapper", originalSource=source,
                          originalSourcePin=self.source_declarations[source]["pin"],
                          preambleSHA256=hashlib.sha256(package_preambles[source].encode("utf-8")).hexdigest(),
                          literalIncludes=literal_includes(text),
                          preprocessorOrTransitiveHeaderTraceClaim=False)
        elif leaf == "_cgo_gotypes.go":
            ldflags = ["-O2", "-g"] + declaration["cgoFlags"]["CgoLDFLAGS"]
            prefix = "".join("//go:cgo_ldflag " + json.dumps(flag) + "\n" for flag in ldflags)
            prefix += GO_MARKER + "package " + declaration["name"] + "\n\n"
            prefix += 'import "unsafe"\n\n'
            if package != "runtime/cgo":
                prefix += 'import "syscall"\n\n'
                prefix += 'import _cgopackage "runtime/cgo"\n\n'
                prefix += 'type _ _cgopackage.Incomplete\n'
                prefix += 'var _ syscall.Errno\n'
            prefix += "func _Cgo_ptr(ptr unsafe.Pointer) unsafe.Pointer { return ptr }\n\n"
            observed_flags = [line for line in text.splitlines() if line.startswith("//go:cgo_ldflag ")]
            need(text.startswith(prefix) and observed_flags ==
                 ["//go:cgo_ldflag " + json.dumps(flag) for flag in ldflags],
                 "actual generated Go type header preserves package, imports and all original link flags")
            result.update(kind="cgo-go-types", observedLinkFlags=ldflags,
                          ABIEquivalenceClaim=False)
        elif leaf == "_cgo_export.c":
            prefix = C_MARKER + '#include <stdlib.h>\n#include "_cgo_export.h"\n\n'
            need(text.startswith(prefix) and
                 literal_includes(text) == ["<stdlib.h>", '"_cgo_export.h"'],
                 "actual C export output has the original fixed header dependencies")
            result.update(kind="cgo-c-exports", literalIncludes=literal_includes(text))
        elif leaf == "_cgo_export.h":
            prefix = C_MARKER + "/* package " + package + " */\n\n"
            prefix += constants["builtinExportProlog"] + "\n"
            prolog = constants["gccExportHeaderProlog"].replace("GOINTBITS", "64")
            need(text.startswith(prefix) and text.count(prolog) == 1 and
                 text.endswith(constants["gccExportHeaderEpilog"]) and
                 set(literal_includes(text)) <= known_includes,
                 "actual export header retains fixed 64-bit generator prolog and literal source include set")
            result.update(kind="cgo-export-header", goIntBits=64,
                          literalIncludes=literal_includes(text),
                          preprocessorOrTransitiveHeaderTraceClaim=False)
        elif leaf == "_cgo_main.c":
            prefix = "#include <stddef.h>\n"
            prefix += "int main(int argc __attribute__((unused)), char **argv __attribute__((unused))) { return 0; }\n"
            if package == "runtime/cgo":
                prefix += "void crosscall2(void(*fn)(void*), void *a, int c, size_t ctxt);\n"
                prefix += "size_t _cgo_wait_runtime_init_done(void);\n"
                prefix += "void _cgo_release_context(size_t);\n"
            else:
                prefix += "void crosscall2(void(*fn)(void*) __attribute__((unused)), void *a __attribute__((unused)), int c __attribute__((unused)), size_t ctxt __attribute__((unused))) { }\n"
                prefix += "size_t _cgo_wait_runtime_init_done(void) { return 0; }\n"
                prefix += "void _cgo_release_context(size_t ctxt __attribute__((unused))) { }\n"
                prefix += "char* _cgo_topofstack(void) { return (char*)0; }\n"
            prefix += "void _cgo_allocate(void *a __attribute__((unused)), int c __attribute__((unused))) { }\n"
            prefix += "void _cgo_panic(void *a __attribute__((unused)), int c __attribute__((unused))) { }\n"
            prefix += "void _cgo_reginit(void) { }\n"
            need(text.startswith(prefix) and literal_includes(text) == ["<stddef.h>"],
                 "actual internal-link main body retains the source-defined runtime branch")
            result.update(kind="cgo-internal-link-main", runtimeCgoBranch=package == "runtime/cgo")
        elif leaf == "_cgo_import.go":
            lines = text.splitlines()
            need(text.endswith("\n") and lines and lines[0] == "package " + declaration["name"] and
                 len(lines) <= 4096, "actual ELF dynamic-import package and bounded original lines")
            dynamic, symbols = [], []
            interpreters = {row["elf"]["interpreter"] for row in self.gnu.files.values()
                            if type(row.get("elf")) is dict and row["elf"].get("interpreter")}
            for line in lines[1:]:
                if line.startswith("//go:cgo_dynamic_linker "):
                    quoted = line[len("//go:cgo_dynamic_linker "):]
                    value = json.loads(quoted)
                    need(type(value) is str and package == "runtime/cgo" and not dynamic and
                         value in interpreters and json.dumps(value) == quoted,
                         "the actual dynamic linker is already in the qualified GNU ELF ledger")
                    dynamic.append(value)
                else:
                    match = re.fullmatch(r'//go:cgo_import_dynamic ([^\s"\\\x00-\x1f\x7f]{1,1024}) ([^\s"\\\x00-\x1f\x7f]{1,1024}) ("(?:[^"\\\x00-\x1f\x7f]|\\.)*")', line)
                    need(match is not None, "only a source-defined original ELF import directive")
                    library = json.loads(match.group(3))
                    need(type(library) is str and len(library) <= 4096 and
                         "/" not in library and "\\" not in library and
                         json.dumps(library) == match.group(3),
                         "bounded original ELF library name, not a newly authorized input path")
                    symbols.append({"local": match.group(1), "remote": match.group(2),
                                    "library": library})
            result.update(kind="cgo-elf-dynamic-imports", dynamicLinker=dynamic, imports=symbols,
                          additionalLibraryAdmissionClaim=False)
        elif leaf == "dynimportfail":
            need(raw == b"", "source-defined empty fallback token after a failed internal-link probe")
            result.update(kind="cgo-internal-link-fallback-token")
        else:
            raise RuntimeError("native56 current Cgo inputs: undeclared generated text leaf")
        return result

    def qualify_family(self, package, objdir, family, work, proofs):
        declaration = DECLARATIONS["expectedCgo"][package]
        ordered_objects = self.object_inputs(package, objdir)
        go_leaves = ["_cgo_gotypes.go"] + [
            PurePosixPath(source).stem + ".cgo1.go" for source in declaration["files"]["CgoFiles"]]
        files = set()
        if family["generated"] is not None:
            files.update([objdir + "/" + leaf for leaf in
                          ("_cgo_main.c", "_cgo_export.c", "_cgo_export.h") + tuple(go_leaves)])
            files.update(objdir + "/" + PurePosixPath(source).stem + ".cgo2.c"
                         for source in declaration["files"]["CgoFiles"])
        for compiled in family["compiled"]:
            if compiled["input"].startswith(work + "/"):
                files.add(compiled["input"])
                if compiled["input"] == objdir + "/_cgo_export.c":
                    files.add(objdir + "/_cgo_export.h")
        compiled_go = family["goCompile"]
        if compiled_go is not None:
            required = {objdir + "/" + leaf for leaf in go_leaves}
            actual = set(compiled_go["generatedFiles"])
            need(required <= actual <= required | {objdir + "/_cgo_import.go"} and
                 len(actual) == len(compiled_go["generatedFiles"]),
                 "exact actual generated Go source family, including a source-defined optional import file")
            files.update(actual)
        link = family["link"]
        if link is not None:
            main = [row for row in family["compiled"] if row["output"] == objdir + "/_cgo_main.o"]
            need(len(main) == 1, "the observed internal-link probe has its actual generated-main compile")
            if link["diagnostic"]["status"] == "succeeded":
                need(family["dynamic"] is not None,
                     "successful original probe is followed by the actual dynamic-import command")
                files.add(objdir + "/_cgo_import.go")
                if compiled_go is not None:
                    need(objdir + "/_cgo_import.go" in compiled_go["generatedFiles"],
                         "the successful dynamic import is an actual Go compiler input")
            else:
                need(family["dynamic"] is None and
                     (compiled_go is None or objdir + "/_cgo_import.go" not in compiled_go["generatedFiles"]),
                     "failed original probe uses the existing external-link fallback, not invented imports")
                files.add(objdir + "/dynimportfail")
        else:
            need(family["dynamic"] is None and
                 not any(row["output"] == objdir + "/_cgo_main.o" for row in family["compiled"]),
                 "dynamic-import/main-compile rows are never detached from their original link probe")
        proof_rows = [self.validate_generated(path, package, work, proofs) for path in sorted(files)]
        object_rows = []
        observed_outputs = {row["output"] for row in family["compiled"]}
        if link is not None:
            observed_outputs.update(link["objects"])
            if link["diagnostic"]["status"] == "succeeded":
                observed_outputs.add(link["output"])
        for path in sorted(observed_outputs):
            self.tick()
            row = self.owned.artifact(path, work)
            need(type(row) is dict and row.get("path") == path,
                 "every observed or linked Cgo object stays in the original owned artifact ledger")
            object_rows.append(plain(row))
        represented = {row["output"] for row in family["compiled"]}
        no_fresh_generation = family["generated"] is None
        return {"package": package, "actionDirectory": objdir,
                "observedGenerator": family["generated"],
                "observedDynamicImport": family["dynamic"],
                "observedGNUCompiles": family["compiled"],
                "observedGoCompile": compiled_go, "observedInternalLinkProbe": link,
                "sourceDefinedObjectOrder": list(ordered_objects),
                "objectInputsWithoutPrintedCompile": [
                    path for path in ordered_objects if link is not None and path not in represented],
                "normalReleasedCacheReuseRemainsRequired": True,
                "noFreshGenerationCommandObserved": no_fresh_generation,
                "noIndividualUnprintedCompileExecutionClaim": True,
                "wholeGeneratedInputs": proof_rows, "ownedObjects": object_rows,
                "entireGeneratedABIReproductionClaim": False}

    def __call__(self, model, work, cgo_rows, gnu_rows, gnu_files, proofs, observation):
        try:
            self.tick()
            need(self.prepared and len(self.completed) < 4,
                 "complete prepared sources followed by four serial original command audits")
            command, converted, names, module_cwd = self.model_context(model)
            need(command == DECLARATIONS["commandOrder"][len(self.completed)],
                 "original four-command order without repeat or skipped context")
            need(type(work) is str and re.fullmatch(re.escape(OUTPUT) +
                 r"/temporary/go-build[0-9]+", work), "one original registered closed WORK")
            self.owned.verify_work(work)
            before = self.current_gnu()
            current_sources = self.recheck_sources()
            osuser = self.osuser_state()
            need(type(gnu_files) is list and len(gnu_files) <= 256 and
                 len({row["path"] for row in gnu_files}) == len(gnu_files) and
                 {row["path"]: plain(row) for row in gnu_files} == self.gnu.files,
                 "actual auditor GNU rows are the complete original successful observation ledger")
            commands, diagnostics = self.command_rows(observation, cgo_rows, gnu_rows)
            families = {}
            for row in cgo_rows:
                self.tick()
                self.parse_cgo(row, converted, families, work, module_cwd)
            for row in observation["compiledPackages"]:
                need(type(row) is dict and set(row) ==
                     {"id", "publicFiles", "generatedFiles", "output"},
                     "actual compiled-package result shape")
                if row["id"] not in names:
                    continue
                need(row["publicFiles"] == converted[row["id"]]["goFiles"] and
                     row["generatedFiles"] and len(row["generatedFiles"]) <= 8 and
                     len({str(PurePosixPath(path).parent) for path in row["generatedFiles"]}) == 1,
                     "the actual Go compile retains the same complete ordinary and generated sources")
                objdir = str(PurePosixPath(row["generatedFiles"][0]).parent)
                family = self.bind_family(families, objdir, row["id"], work)
                need(family["goCompile"] is None and
                     str(PurePosixPath(generated(row["output"], work)).parent) == objdir,
                     "one actual Go compiler output in the same Cgo family")
                family["goCompile"] = plain(row)
            gnu = []
            for row in gnu_rows:
                self.tick()
                gnu.append(self.parse_gnu(row, command, names, families, work, module_cwd,
                                          commands, diagnostics))
            used_diagnostics = {value["diagnostic"]["reportedCommandIndex"]
                                for value in gnu if value["kind"] == "internal-link-probe"}
            need(used_diagnostics == set(diagnostics),
                 "every retained internal-link annotation belongs to the exact original GNU actor")
            results = [self.qualify_family(row["package"], path, row, work, proofs)
                       for path, row in sorted(families.items())]
            self.owned.verify_work(work)
            after = self.current_gnu()
            need(before["identity"] == after["identity"], "same current GNU authority across the audit")
            self.recheck_sources()
            result = {"schema": "pinkha-native56-current-cgo-proof-v1",
                      "command": command, "model": plain(model["model"]), "packages": list(names),
                      "packageIdentitySHA256": model["packageIdentitySHA256"],
                      "originalSuccessfulSharedGNUJobQualified": True,
                      "currentGNUInputBytesQualified": True,
                      "exactModelSourceAndFlagsQualified": True,
                      "actualGeneratedInputsQualified": True,
                      "separateOsUserDeltaQualified": True,
                      "wholeCurrentSourceRows": current_sources,
                      "sharedGNUCurrentBefore": before, "sharedGNUCurrentAfter": after,
                      "separateOsUserSevenOriginals": osuser, "observedGNU": gnu,
                      "families": results, "packagesWithoutObservedCgoActions": [
                          name for name in names if not any(row["package"] == name for row in results)],
                      "normalReleasedBuildCacheHitsAllowed": True,
                      "completeFreshCompileCoverageClaim": False,
                      "generatedQualificationMeansAllObservedInputs": True,
                      "kernelExecTraceClaim": False, "hermeticPreprocessorIOClaim": False,
                      "retroactiveProbeHeaderConsumedByteClaim": False,
                      "standaloneRuntimeAcceptance": False}
            need(len(json.dumps(result, sort_keys=True, separators=(",", ":"),
                                ensure_ascii=True).encode("ascii")) <= MAX_REPORT,
                 "bounded complete actual Cgo report before installation")
            self.tick()
            self.reports[command] = copy.deepcopy(result)
            self.completed.append(command)
            return copy.deepcopy(result)
        except BaseException:
            self.failed = True
            raise

    def audit_retained(self):
        try:
            self.tick()
            need(self.prepared and self.completed == DECLARATIONS["commandOrder"],
                 "all four real command audits precede final retained qualification")
            current_sources = self.recheck_sources()
            current = self.current_gnu(final=True)
            osuser = self.osuser_state(final=True)
            owned = self.owned.audit_retained()
            self.tick()
            return {"schema": "pinkha-native56-current-cgo-retention-v1",
                    "completedCommands": list(self.completed), "currentSources": current_sources,
                    "currentGNU": current, "currentOsUser": osuser,
                    "originalGeneratedAndObjectRetention": plain(owned),
                    "oneFinalGNUPairStillMandatory": self.gnu.needs_after,
                    "standaloneRuntimeAcceptance": False}
        except BaseException:
            self.failed = True
            raise

    def summary(self):
        return {"schema": "pinkha-native56-current-cgo-callback-summary-v1",
                "prepared": self.prepared, "failed": self.failed,
                "completedCommands": list(self.completed),
                "sourceRows": len(self.source_rows), "generatedFiles": len(self.generated_rows),
                "reportPins": {command: {"bytes": len(json.dumps(value, sort_keys=True,
                    separators=(",", ":"), ensure_ascii=True).encode("ascii")),
                    "sha256": canonical_hash(value)} for command, value in self.reports.items()},
                "GNU5ObjectsCreated": 0, "GNU5PairsStartedOrClosed": 0,
                "GNU5ControlBudgetResets": 0, "children": 0, "writes": 0,
                "standaloneRuntimeAcceptance": False}
