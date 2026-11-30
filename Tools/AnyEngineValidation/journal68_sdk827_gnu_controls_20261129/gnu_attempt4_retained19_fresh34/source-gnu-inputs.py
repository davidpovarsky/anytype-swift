"""Finite public input admission for one declared GNU dependency observation.

Import is side-effect free. The owning controller supplies a finite checkpoint.
This module does not execute programs, list system/include directories, write
files, infer compiler acceptance, or authorize any future runtime.
"""
import base64
import hashlib
import json
import os
import posixpath
import re
import stat
import struct

SYSTEM_ROOTS = ("/usr/bin", "/bin", "/usr/lib", "/lib", "/lib64", "/usr/include")
SYSTEM_FILES = ("/etc/ld.so.cache",)
GCC_PROGRAM_ROOT = "/usr/libexec/gcc/aarch64-linux-gnu/13"
GCC_PROGRAM_PATHS = {role: GCC_PROGRAM_ROOT + "/" + role
                     for role in ("cc1", "as", "collect2", "ld")}
GCC_METADATA_PATHS = {
    "gcc-lto-wrapper-metadata": GCC_PROGRAM_ROOT + "/lto-wrapper",
    "gcc-link-plugin-metadata": GCC_PROGRAM_ROOT + "/liblto_plugin.so"
}
PACKAGE_ROOTS = ("/mnt/development/toolchains/go1.27.4/go/src/net",
                 "/mnt/development/toolchains/go1.27.4/go/src/runtime/cgo")
LIMITS = {
    "symlinkHops": 8, "components": 32, "pathBytes": 4096,
    "namespaces": 1024, "logicalPaths": 4096, "tools": 64, "toolBytes": 67108864,
    "allToolBytes": 201326592, "headers": 1024, "headerBytes": 1048576,
    "allHeaderBytes": 16777216, "linkMetadataFiles": 64,
    "allLinkMetadataBytes": 16777216, "allReadBytes": 234881024,
    "elfProgramHeaders": 128, "elfDynamicTags": 4096,
    "elfStringTableBytes": 1048576, "elfNeededNames": 128,
    "elfInterpreterBytes": 4096, "commandOutputBytes": 131072
}
SOURCE_COUNT, SOURCE_BYTES = 23, 44029
DIR_FLAGS = os.O_PATH | os.O_DIRECTORY | os.O_NOFOLLOW | os.O_CLOEXEC
LEAF_FLAGS = os.O_RDONLY | os.O_NOFOLLOW | os.O_NOATIME | os.O_CLOEXEC | os.O_NONBLOCK
TOOL_ROLES = {"driver", "cc1", "as", "collect2", "ld", "interpreter",
              "resolved-library", "policy-library", "python"}
CATEGORIES = {"source": "source", "header": "header", "link-metadata": "link"}
CATEGORIES.update({role: "tool" for role in TOOL_ROLES})
CATEGORIES.update({role: "link" for role in GCC_METADATA_PATHS})

def require(value, message):
    if not value:
        raise RuntimeError("GNU finite inputs: " + message)

def canonical(value):
    return json.dumps(value, sort_keys=True, separators=(",", ":"),
                      ensure_ascii=True, allow_nan=False).encode("ascii")

def full11(s):
    return [str(s.st_dev), str(s.st_ino), str(s.st_mode), str(s.st_uid),
            str(s.st_gid), str(s.st_nlink), str(s.st_size), str(s.st_blocks),
            str(s.st_atime_ns), str(s.st_mtime_ns), str(s.st_ctime_ns)]

def metadata_shape(value):
    require(type(value) is list and len(value) == 11
            and all(type(v) is str and v.isdecimal() and v == str(int(v)) and len(v) <= 30
                    for v in value), "complete canonical decimal full11 identity")
    require(int(value[1]) > 0 and int(value[5]) >= 1, "positive physical inode/link count")
    return value

def sha_shape(value):
    require(type(value) is str and re.fullmatch("[0-9a-f]{64}", value), "complete SHA256")
    return value

def normalized(path):
    require(type(path) is str and path.startswith("/") and not path.startswith("//")
            and "\x00" not in path and "\\" not in path
            and all(ord(c) >= 32 and ord(c) != 127 for c in path)
            and len(os.fsencode(path)) <= LIMITS["pathBytes"], "closed absolute public path")
    value = posixpath.normpath(path)
    require(value.startswith("/") and not value.startswith("//"), "one absolute lexical root")
    require(len(value.split("/")) - 1 <= LIMITS["components"], "bounded path components")
    return value

def beneath(path, root):
    return path == root or path.startswith(root + "/")

def system_path(path):
    return (path in SYSTEM_FILES or any(beneath(path, root) for root in SYSTEM_ROOTS)
            or path == GCC_PROGRAM_ROOT or path in GCC_PROGRAM_PATHS.values()
            or path in GCC_METADATA_PATHS.values())

def source_path(path):
    return any(beneath(path, root) for root in PACKAGE_ROOTS)

def path_allowed(path):
    return system_path(path) or source_path(path)

def require_pin(value):
    require(type(value) is dict and {"path", "bytes", "sha256", "metadata11"} <= set(value),
            "complete fixed input pin")
    require(normalized(value["path"]) == value["path"] and type(value["bytes"]) is int
            and value["bytes"] >= 0, "exact input path/byte pin")
    sha_shape(value["sha256"])
    metadata_shape(value["metadata11"])
    require(int(value["metadata11"][6]) == value["bytes"], "pin size/full11 join")

RETAINED_CAPSULE_PIN = {"gitBlob":"56eca29b0cacbbfb490ca477eaa597439211d696","bytes":205280,"sha256":"baf551078c91df350acc807e89dbc641334725c8976fee33b81106213731c263"}
RETAINED_ORIGINAL_PINS = {"original-runtime-dispatch.json":{"gitBlob":"0f478a7e8204e6153ab9b72583533425a20c62bc","bytes":751,"sha256":"90b17236626e18a9f8e56f36ce8ea0765d89ee6e92a1ab774e5544a8a6364c22"},"original-runtime-job.json":{"gitBlob":"12225be3e72fbc0782a01ef57513b60c6fee1019","bytes":3431,"sha256":"c26b95cafa45afbb2fba8c2982f285dbfc965ca323771a6f6974298899306eb8"},"original-runtime-stdout.json":{"gitBlob":"d0d0cb99396fbb4465dca48bfc5e26001b195d1a","bytes":2772,"sha256":"6af75503a131e2d8a2b35520f35dd3a9865f2178829fb4b64d30b05f6a15985e"},"request.json":{"gitBlob":"00b8602e1aed3067b4f424912464bb824077a307","bytes":3211,"sha256":"a08e0b6068c372dc3c5d5eba02d6d2827d7832140aaaeacb5ba87ac3c5412c9d"},"started.json":{"gitBlob":"211bb09756c8f160fc535c8484cd77bf5efb3202","bytes":1686,"sha256":"a78bb2e32ec0a66931582b7fd0adbb00439f3faa307375999dd3794b3d1df0a5"},"result.json":{"gitBlob":"455e7cef9588f58d9d284b02a24bfe1ec07b00c2","bytes":1982,"sha256":"bb55cf7a2dff1a04bcba562b7e89930587b25e519166bc250bf0836ca732c689"},"supervisor-original.log":{"gitBlob":"e0f8f82c2e4ff369427a39518b8d50293693b496","bytes":1647,"sha256":"b4597b4341bda9305fcd02b6e673069dbcf65e67ca19953e9b1889201849d16a"},"boundary-ready.json":{"gitBlob":"4dbef62f4d24b0a638246b7135915b2abbcd9abd","bytes":12754,"sha256":"69df47a5843b9619c07bee7761a3816265f5f41fb11cc2c7098f05a4a85f5a29"},"gnu-observation.json":{"gitBlob":"4c883632e3f5f1a51e10faad59a94ef7f3f6257d","bytes":124711,"sha256":"43fa4ab45a1687461175c3b69932a8ef676c1b79561e70362499df1d0153d1d6"},"root-actual-failure-qualification.json":{"gitBlob":"e87ddc51118582490b676eb864cbc2657f3b401b","bytes":32513,"sha256":"e6100d497669046dca979143de45ee6a5529a8e5b8caaad5d188bd4278a343c8"}}
RETAINED_PACKET_PIN = {"bytes":152926,"sha256":"263075f5f9cadeda041751ed0e7253f87f3d818f12149feeb81e7195566d88b1","gitBlob":"3ae427536cdb2de7d72bde27047cfb2973c958e3"}
RETAINED_LEDGER_SHA256 = "c1b754bed2df0febcbe3710fd677809966b9cc5d141fe9a15b33988a51f9d7db"
RETAINED_OUTPUT = "/var/lib/pinkha-c-journal68-gnu-seam-20261129-attempt3"
RETAINED_PREP = "/var/lib/pinkha-c-journal68-gnu-seam-20261129-preparation3"
RETAINED_INPUT_BYTES = 62996828
RETAINED_OUTPUT_BYTES = 8941

def exact_raw_pin(raw, pin):
    require(type(raw) is bytes and len(raw) == pin["bytes"]
            and hashlib.sha256(raw).hexdigest() == pin["sha256"]
            and hashlib.sha1(b"blob " + str(len(raw)).encode("ascii") + b"\0" + raw).hexdigest()
                == pin["gitBlob"], "whole exact immutable original bytes/SHA256/Git")


def qualify_retained_prefix(raw, packet_raw):
    """Read only received immutable originals; never relabel the failed owner."""
    exact_raw_pin(raw, RETAINED_CAPSULE_PIN)
    exact_raw_pin(packet_raw, RETAINED_PACKET_PIN)
    capsule = json.loads(raw)
    require(set(capsule) == {"schema", "status", "originalJobId", "originalOutputRoot",
                             "originalPreparationRoot", "originals"}
            and capsule["schema"] == "pinkha-journal68-gnu-retained-attempt3-capsule-v1"
            and capsule["status"] ==
                "SEALED_ORIGINAL_FAILURE_WITH_19_CLOSED_SUCCESSFUL_ACTIONS_NOT_AGGREGATE_ACCEPTANCE"
            and capsule["originalJobId"] == "job_dcccb60fd76d"
            and capsule["originalOutputRoot"] == RETAINED_OUTPUT
            and capsule["originalPreparationRoot"] == RETAINED_PREP
            and set(capsule["originals"]) == set(RETAINED_ORIGINAL_PINS),
            "one closed independently pinned original-failure capsule")
    originals, bodies = {}, {}
    for name, pin in RETAINED_ORIGINAL_PINS.items():
        item = capsule["originals"][name]
        require(set(item) == {"gitBlob", "bytes", "sha256", "utf8"}
                and all(item[k] == pin[k] for k in pin) and type(item["utf8"]) is str,
                "closed original member and independent whole pin")
        body = item["utf8"].encode("utf-8")
        exact_raw_pin(body, pin)
        bodies[name] = body
        originals[name] = json.loads(body)
    packet = json.loads(packet_raw)
    envelope = originals["original-runtime-job.json"]
    job = envelope["job"]
    require(envelope["ok"] is True and job["id"] == "job_dcccb60fd76d"
            and job["tool"] == "script_run" and job["host"] == "host_299cf75f6b338ecd"
            and job["status"] == "failed" and job["exit_code"] == 1
            and job["timeout_s"] == 90 and job["error"] is None
            and job["output_truncated"] is False
            and 0 <= job["duration_s"] <= 90,
            "the original failed, complete, non-timeout Sentinel job remains failed")
    dispatch = originals["original-runtime-dispatch.json"]
    require(dispatch["ok"] is True and dispatch["job_id"] == job["id"]
            and dispatch["tool"] == job["tool"] and dispatch["host"] == job["host"],
            "original dispatch and original job identity join")
    owner = originals["original-runtime-stdout.json"]
    require(job["output"].encode("utf-8") ==
                bodies["original-runtime-stdout.json"]
            and owner["schema"] == "pinkha-journal68-gnu-owner-failure-v1"
            and owner["status"] == "FAIL" and owner["originalJobQualification"] is False
            and owner["terminalCandidate"] is None and owner["observation"] is None,
            "exact original failure stdout is not a successful owner receipt")
    result, started = originals["result.json"], originals["started.json"]
    require(owner["originalF9Rows"] == [result]
            and result["pid"] == result["pgid"] == started["pid"] == 77450
            and result["argv"] == started["argv"] and result["cwd"] == started["cwd"] == "/var/lib"
            and result["exitCode"] == 1 and result["forcedCleanup"] is False
            and result["processGroupAbsent"] is True and result["signals"] == []
            and result["cleanupErrors"] == [] and result["stopReason"] is None
            and result["unreapedLeaderDuringGroupCleanup"] is True
            and 0 <= result["absenceObservedAtSeconds"] <= result["seconds"] <= 75
            and result["logSHA256"] == RETAINED_ORIGINAL_PINS["supervisor-original.log"]["sha256"],
            "original normal f9 closure and whole supervisor log join")
    terminal = originals["supervisor-original.log"]
    value = originals["gnu-observation.json"]
    ready, request = originals["boundary-ready.json"], originals["request.json"]
    require(bodies["supervisor-original.log"] == canonical(terminal) + b"\n"
            and bodies["gnu-observation.json"] == canonical(value) + b"\n"
            and terminal["schema"] == "pinkha-journal68-gnu-supervisor-terminal-v1"
            and terminal["status"] == "FAIL_UNQUALIFIED_GNU_OBSERVATION"
            and terminal["qualifiedSupervisorOnly"] is False
            and terminal["allExplicitFDsClosed"] is True
            and set(terminal["finalChecks"]) == {
                "inputAudit", "noResidualGroupMembers", "postWriteInputAudit", "postWriteResources",
                "postWriteSources", "samePolicy", "sourceControls", "temporaryEmpty"}
            and all(v is True for v in terminal["finalChecks"].values())
            and terminal["rawBytes"] == RETAINED_ORIGINAL_PINS["gnu-observation.json"]["bytes"]
            and terminal["rawSHA256"] == RETAINED_ORIGINAL_PINS["gnu-observation.json"]["sha256"],
            "whole provisional observation plus separate successful final audit, no status rewrite")
    wanted_error = {"message":
        "GNU finite inputs: only a matching explicit GCC program result, never a header/library or directory",
        "stage": "fixed-GNU-actions", "type": "RuntimeError"}
    require(value["completed"] is False and value["error"] == terminal["error"] == wanted_error
            and value["finalErrors"] == [] and value["childLaunchEffectUncertainCount"] == 0
            and value["allDirectChildrenReaped"] is True
            and value["commandSummary"] is None
            and value["inputReferencePaths"] == [],
            "the exact later parser refusal leaves no unresolved child or failed final audit")
    policy = value["policy"]
    request_pin = {"path": RETAINED_OUTPUT + "/request.json",
                   "bytes": RETAINED_ORIGINAL_PINS["request.json"]["bytes"],
                   "sha256": RETAINED_ORIGINAL_PINS["request.json"]["sha256"]}
    require(ready["schema"] == "pinkha-journal68-gnu-boundary-ready-v1"
            and ready["status"] == "POLICY_ARMED_BEFORE_GNU_NOT_ACTION_OR_JOB_ACCEPTANCE"
            and all(ready["request"][k] == v for k, v in request_pin.items())
            and ready["policy"] == policy
            and policy["sourceControls"] == value["sourceControls"]
            and policy["sourceControls"] == [ready["request"], *request["sources"].values()]
            and policy["leader"] == {"pid":77450, "ppid":77449, "pgid":77450,
                                      "sid":77450, "startTicks":747976068}
            and policy["parentProcess"] == request["parentProcess"]
            and policy["syscallRuleCount"] == 50
            and policy["syscallRulesSHA256"] ==
                "252544bde5cb70f0d11ae322100896c84a112bced086c627c4851cabe65b048c"
            and len(policy["negativeControls"]) == 15
            and all(v["passed"] is True for v in policy["negativeControls"])
            and all(int(policy["restrictedStatus"][k], 16) == 0 for k in
                    ("CapInh", "CapPrm", "CapEff", "CapBnd", "CapAmb"))
            and policy["restrictedStatus"]["NoNewPrivs"] == "1"
            and policy["networkBefore"]["stableTopology"] ==
                policy["networkAfter"]["stableTopology"],
            "exact source/request/READY and original denied-network boundary")
    require(value["boundaryReady"] == terminal["boundaryReady"]
            and value["boundaryReady"]["path"] == RETAINED_OUTPUT + "/boundary-ready.json"
            and value["boundaryReady"]["bytes"] == RETAINED_ORIGINAL_PINS["boundary-ready.json"]["bytes"]
            and value["boundaryReady"]["sha256"] == RETAINED_ORIGINAL_PINS["boundary-ready.json"]["sha256"],
            "the original complete READY bytes join both final producers")
    ledger = value["inputLedger"]
    require(ledger["schema"] == "pinkha-journal68-gnu-finite-public-inputs-v2"
            and ledger["limits"] == LIMITS and ledger["unadmittedLeaves"] == []
            and hashlib.sha256(canonical(ledger)).hexdigest() == RETAINED_LEDGER_SHA256
            and (len(ledger["files"]), len(ledger["namespaces"]), len(ledger["symlinks"]),
                 len(ledger["logicalAliases"])) == (50, 23, 16, 77)
            and ledger["actualPayloadAndELFRangeBytesRead"] == RETAINED_INPUT_BYTES,
            "one complete source-qualified original byte ledger, including all raw full11 strings")
    files = {v["path"]: v for v in ledger["files"]}
    require(len(files) == 50, "unique retained physical file witnesses")
    for source in packet["selectedSources"]:
        require(source["path"] in files and all(files[source["path"]][k] == source[k]
                for k in ("bytes", "sha256", "metadata11")),
                "all23 exact original selected source byte and metadata witnesses")
    rows = value["attempts"]
    expected_labels = [v["label"] for v in packet["metadataCommands"][:13]] + [
        "loader-list-driver", "loader-list-cc1", "loader-list-as",
        "loader-list-collect2", "loader-list-ld", "dry-run-net"]
    require(type(rows) is list and len(rows) == 19
            and [v["label"] for v in rows] == expected_labels
            and [v["kind"] for v in rows] ==
                ["gcc-metadata"] * 13 + ["target-bound-loader-list"] * 5 + ["gcc-metadata"]
            and terminal["actualAttempts"] == terminal["actualDirectChildren"] ==
                value["actualDirectChildrenWithHandles"] == 19,
            "exact original thirteen driver queries, five loader lists and one dry-run output")
    total = 0
    for index, row in enumerate(rows):
        require(row["sequence"] == index and row["exitCode"] == 0
                and row["launchStarted"] is True and row["launchReturnedHandle"] is True
                and row["directReaped"] is True and row["normalDirectCompletion"] is True
                and row["forcedCleanup"] is False and row["cleanupSignals"] == []
                and row["cleanupErrors"] == [] and row["pipeEOF"] == {"stdout":True, "stderr":True}
                and row["retainedOriginalOutputComplete"] is True
                and row["stdinWrittenBytes"] == row["stdin"]["bytes"]
                and 0 <= row["elapsedSeconds"] <= 5,
                "all19 original child success, EOF, byte, deadline and direct-reap obligations")
        child = row["processIdentity"]
        require(child["pid"] == row["pid"] and child["ppid"] == child["pgid"] ==
                    child["sid"] == 77450 and child["startTicks"] > 0,
                "original child identity belongs only to the original unreplayed group")
        executable = row["executable"]
        require(executable["path"] in files and all(files[executable["path"]][k] == executable[k]
                for k in ("bytes", "sha256", "metadata11")),
                "every actual original executable belongs to the complete final byte ledger")
        for stream in ("stdout", "stderr"):
            output = row[stream]
            payload = base64.b64decode(output["base64"], validate=True)
            require(len(payload) == output["bytes"] <= LIMITS["commandOutputBytes"]
                    and hashlib.sha256(payload).hexdigest() == output["sha256"],
                    "whole reversible original action stdout/stderr")
            total += len(payload)
        if index < 13 or index == 18:
            spec = packet["metadataCommands"][13 if index == 18 else index]
            require(all(row[k] == spec[k] for k in ("label", "argv", "cwd", "stdin")),
                    "exact retained fixed command vector, without executing it")
        else:
            parsed = row["parsed"]
            target, loader = parsed["target"], parsed["loader"]
            role = ("driver", "cc1", "as", "collect2", "ld")[index - 13]
            require(parsed["targetRole"] == role and target["path"] in files
                    and loader["path"] in files and row["executable"] == loader
                    and row["argv"] == [files[target["path"]]["elf"]["interpreter"],
                                        "--list", target["path"]]
                    and row["cwd"] == "/var/lib"
                    and all(files[target["path"]][k] == target[k]
                            for k in ("bytes", "sha256", "metadata11")),
                    "five retained genuine loader resolutions each bind their actual target")
        require(("parsed" in row) == (index != 18),
                "only the final dry-run byte stream awaits corrected parsing")
    require(total == value["actualOriginalActionOutputBytes"] ==
                terminal["originalOutputBytes"] == RETAINED_OUTPUT_BYTES
            and value["observedDirectChildIdentities"] == [v["processIdentity"] for v in rows],
            "exact original aggregate output and complete child identity ledger")
    qualification = originals["root-actual-failure-qualification.json"]
    require(all(v is True for v in qualification["checks"].values())
            and qualification["noCompilerObjectOrGoTestAcceptance"] is True,
            "independently retained complete original qualification, without an acceptance grant")
    summary = {"schema":"pinkha-journal68-gnu-retained-prefix-qualification-v1",
        "capsule":dict(RETAINED_CAPSULE_PIN), "originalJobId":job["id"],
        "originalJobStatus":"failed", "originalExitCode":1,
        "retainedSuccessfulActions":19, "retainedDriverQueries":13,
        "retainedLoaderLists":5, "retainedDryRunOutputs":1,
        "retainedOutputBytes":total, "retainedInputReadBytes":RETAINED_INPUT_BYTES,
        "originalGroupClosedNormally":True, "originalFinalChecks":terminal["finalChecks"],
        "originalAggregateQualified":False, "requiresCurrentFull11BeforeAndAfter":True,
        "retainedJobAndRowsUnmodified":True, "originals":RETAINED_ORIGINAL_PINS}
    return {"summary":json.loads(canonical(summary)),
            "observation":json.loads(canonical(value)), "packet":packet}


def pread_exact(fd, count, offset, size, tick, charge, reserve):
    require(type(count) is int and type(offset) is int and 0 <= count <= 1048576
            and 0 <= offset <= size and count <= size - offset, "finite ELF byte range")
    result = bytearray()
    while len(result) < count:
        tick()
        requested = min(65536, count - len(result))
        reserve(requested)
        data = os.pread(fd, requested, offset + len(result))
        require(data and len(data) <= count - len(result), "complete ELF range")
        charge(len(data))
        result.extend(data)
    return bytes(result)

def elf_metadata(fd, size, tick, charge, reserve):
    head = pread_exact(fd, 64, 0, size, tick, charge, reserve)
    h = struct.unpack("<16sHHIQQQIHHHHHH", head)
    require(h[0][:7] == b"\x7fELF\x02\x01\x01" and h[1] in (2, 3)
            and h[2] == 183 and h[3] == 1 and h[8] == 64 and h[9] == 56
            and 0 < h[10] <= LIMITS["elfProgramHeaders"], "bounded ELF64 little-endian AArch64")
    table = pread_exact(fd, h[10] * 56, h[5], size, tick, charge, reserve)
    segments = [struct.unpack("<IIQQQQQQ", table[i:i + 56]) for i in range(0, len(table), 56)]
    for row in segments:
        require(row[2] <= size and row[5] <= size - row[2], "program header within ELF bytes")
    interpreter = None
    loads, dynamics = [], []
    for row in segments:
        if row[0] == 1:
            loads.append(row)
        elif row[0] == 2:
            dynamics.append(row)
        elif row[0] == 3:
            require(interpreter is None and 1 < row[5] <= LIMITS["elfInterpreterBytes"],
                    "one finite PT_INTERP")
            raw = pread_exact(fd, row[5], row[2], size, tick, charge, reserve)
            require(raw.endswith(b"\x00") and b"\x00" not in raw[:-1], "complete interpreter string")
            interpreter = normalized(raw[:-1].decode("utf-8", "strict"))
            require(system_path(interpreter), "PT_INTERP stays in closed public system namespaces")
    require(len(dynamics) <= 1, "one finite PT_DYNAMIC")
    needed, strings, string_table = [], {}, None
    if dynamics:
        dynamic = dynamics[0]
        require(dynamic[5] % 16 == 0 and dynamic[5] // 16 <= LIMITS["elfDynamicTags"],
                "bounded dynamic tag table")
        raw = pread_exact(fd, dynamic[5], dynamic[2], size, tick, charge, reserve)
        tags, ended = {}, False
        for i in range(0, len(raw), 16):
            tag, val = struct.unpack("<qQ", raw[i:i + 16])
            if tag == 0:
                ended = True
                break
            if tag == 1:
                needed.append(val)
                require(len(needed) <= LIMITS["elfNeededNames"], "bounded DT_NEEDED names")
            elif tag in (5, 10, 14, 15, 29):
                require(tag not in tags, "unique dynamic string selector")
                tags[tag] = val
        require(ended, "complete dynamic terminator")
        if needed or any(tag in tags for tag in (14, 15, 29)):
            require(5 in tags and 10 in tags and 0 < tags[10] <= size,
                    "complete positive dynamic string selectors within the whole ELF")
            candidates = [row[2] + tags[5] - row[3] for row in loads
                          if row[3] <= tags[5] and tags[5] - row[3] <= row[5]
                          and tags[10] <= row[5] - (tags[5] - row[3])]
            require(len(candidates) == 1, "unambiguous complete file-backed string table")
            string_table = {"fileOffset": candidates[0], "declaredBytes": tags[10],
                            "addressedRangeBytes": 0, "addressedRanges": 0}
            # The full declared extent is validated above. Only explicitly
            # referenced strings are read; unreferenced symbol names are opaque.
            # The original 1 MiB allowance limits all actual string range reads,
            # not the size of a wholly file-backed table that is never copied.
            def string_at(offset):
                require(type(offset) is int and 0 <= offset < tags[10],
                        "dynamic string offset within the complete declared table")
                count = min(4097, tags[10] - offset)
                require(string_table["addressedRangeBytes"] + count <= LIMITS["elfStringTableBytes"],
                        "aggregate addressed dynamic-string allowance before any read")
                raw_string = pread_exact(fd, count, candidates[0] + offset, size,
                                         tick, charge, reserve)
                string_table["addressedRangeBytes"] += len(raw_string)
                string_table["addressedRanges"] += 1
                end = raw_string.find(b"\x00")
                require(end >= 0, "terminated dynamic string within4097 original bytes")
                return raw_string[:end].decode("utf-8", "strict")
            needed = [string_at(offset) for offset in needed]
            for tag, label in ((14, "soname"), (15, "rpath"), (29, "runpath")):
                if tag in tags:
                    strings[label] = string_at(tags[tag])
    return {"class": 64, "endianness": "little", "machine": 183, "type": h[1],
            "programHeaders": h[10], "interpreter": interpreter,
            "neededNames": needed, "declaredDynamicStrings": strings,
            "dynamicStringTable": string_table,
            "dynamicStringsAreNotFilesystemDiscovery": True}

class Inputs:
    """One bounded ledger; only explicit admit/open/audit calls perform reads."""
    def __init__(self, selected_sources, checkpoint):
        require(callable(checkpoint), "finite caller checkpoint")
        require(type(selected_sources) is list and len(selected_sources) == SOURCE_COUNT,
                "the fixed23 current source rows")
        self.checkpoint = checkpoint
        self.sources = {}
        for row in selected_sources:
            require_pin(row)
            require(source_path(row["path"]) and row["path"] not in self.sources,
                    "unique fixed package source")
            self.sources[row["path"]] = json.loads(canonical(row))
        require(sum(row["bytes"] for row in self.sources.values()) == SOURCE_BYTES,
                "exact23-source44,029-byte context")
        self.files, self.namespaces, self.symlinks = {}, {}, {}
        self.aliases = {}
        self.unadmitted_leaves = {}
        self.read_bytes = 0
        self.retained_read_bytes = 0
        self.retained_prefix = None
        self.metadata_only_reuses = 0
        self.elf_metadata_upgrades = 0
        self.category_files = {"source": set(), "tool": set(), "header": set(), "link": set()}
        self.category_bytes = {"source": 0, "tool": 0, "header": 0, "link": 0}
        self.pinned_metadata_baseline = None

    def restore_retained_prefix(self, capsule_raw, packet_raw):
        """Admit exactly one sealed original ledger by current metadata, never replay bytes."""
        self.tick()
        require(not self.files and not self.namespaces and not self.symlinks
                and not self.aliases and not self.unadmitted_leaves
                and self.read_bytes == self.retained_read_bytes == 0
                and self.retained_prefix is None,
                "sealed restore occurs only once into a completely empty ledger")
        retained = qualify_retained_prefix(capsule_raw, packet_raw)
        require({v["path"]:v for v in retained["packet"]["selectedSources"]} == self.sources,
                "restored original source members equal this constructor's exact packet")
        old = retained["observation"]["inputLedger"]
        for row in old["namespaces"]:
            require(set(row) == {"path", "metadata11"}
                    and normalized(row["path"]) == row["path"]
                    and row["path"] not in self.namespaces, "unique retained namespace")
            self.namespaces[row["path"]] = list(metadata_shape(row["metadata11"]))
        for row in old["symlinks"]:
            require(set(row) == {"path", "metadata11", "targetBase64"}
                    and normalized(row["path"]) == row["path"]
                    and row["path"] not in self.symlinks, "unique retained symlink")
            metadata_shape(row["metadata11"])
            base64.b64decode(row["targetBase64"], validate=True)
            self.symlinks[row["path"]] = json.loads(canonical(row))
        for row in old["files"]:
            require_pin(row)
            require(row["path"] not in self.files and path_allowed(row["path"])
                    and row["wholeBytesHashed"] is True
                    and row["beforeOpenAfterFinalFull11Equal"] is True
                    and row["roles"] and len(set(row["roles"])) == len(row["roles"])
                    and row["requestedPaths"] and len(set(row["requestedPaths"])) ==
                        len(row["requestedPaths"]), "complete original ordinary byte witness")
            require(stat.S_ISREG(int(row["metadata11"][2]))
                    and row["bytes"] == int(row["metadata11"][6])
                    and len(base64.b64decode(row["first16BytesBase64"], validate=True)) ==
                        min(16, row["bytes"]), "retained file type/size/first16 identity")
            self.files[row["path"]] = json.loads(canonical(row))
            for role in row["roles"]:
                self._category(role, row["path"], row["bytes"])
                self._register_role(row["path"], role, row["bytes"])
        for row in old["logicalAliases"]:
            require(set(row) == {"path", "physicalPath"}
                    and normalized(row["path"]) == row["path"]
                    and path_allowed(row["path"]) and row["path"] not in self.aliases
                    and row["physicalPath"] in set(self.files) | set(self.namespaces),
                    "unique retained logical-to-admitted physical identity")
            self.aliases[row["path"]] = row["physicalPath"]
        require({k:len(v) for k,v in self.category_files.items()} == old["categoryFiles"]
                and self.category_bytes == old["categoryBytes"],
                "all original physical category allowances are already charged")
        self.read_bytes = self.retained_read_bytes = RETAINED_INPUT_BYTES
        self.retained_prefix = json.loads(canonical(retained["summary"]))
        baseline_aliases = dict(self.aliases)
        current = self.audit()
        require(current == {"files":50, "namespaces":23, "symlinks":16,
                             "unadmittedLeaves":0, "allCurrentNamesAndFull11Equal":True,
                             "payloadBytesReplayed":0}
                and self.aliases == baseline_aliases,
                "all original physical/full11/namespace/link/alias identities freshly join without reads")
        return retained

    def tick(self):
        require(self.checkpoint() is None, "checkpoint returns None")

    def reserve_read(self, requested):
        require(type(requested) is int and 0 <= requested <= 65536,
                "finite prospective input syscall length")
        require(self.read_bytes + requested <= LIMITS["allReadBytes"],
                "complete input/ELF requested-byte allowance before read or EOF probe")

    def charge(self, count):
        require(type(count) is int and count >= 0, "actual nonnegative input bytes")
        self.read_bytes += count
        require(self.read_bytes <= LIMITS["allReadBytes"], "complete finite input/ELF read budget")

    def note_directory(self, path, s):
        require(stat.S_ISDIR(s.st_mode), "ordinary physical namespace")
        value = full11(s)
        old = self.namespaces.get(path)
        if old is None:
            require(len(self.namespaces) < LIMITS["namespaces"], "finite namespace ledger")
            self.namespaces[path] = value
        else:
            require(old == value, "full11 namespace identity unchanged")
        return value

    def note_link(self, path, before, target, after):
        require(full11(before) == full11(after), "symlink full11 unchanged across readlink")
        value = {"path": path, "metadata11": full11(before),
                 "targetBase64": base64.b64encode(os.fsencode(target)).decode("ascii")}
        old = self.symlinks.get(path)
        require(old is None or old == value, "complete explicit symlink identity/text unchanged")
        require(old is not None or len(self.symlinks) < LIMITS["namespaces"], "finite symlink ledger")
        self.symlinks[path] = value

    def note_unadmitted_leaf(self, path, s):
        """Physical metadata observation alone grants no byte or executable admission."""
        require(stat.S_ISREG(s.st_mode), "observed leaf is an ordinary file")
        value = full11(s)
        if path in self.files:
            require(self.files[path]["metadata11"] == value,
                    "already admitted leaf still has the complete recorded identity")
            return
        old = self.unadmitted_leaves.get(path)
        require(old is None or old == value, "observed unadmitted leaf full11 unchanged")
        require(old is not None or len(self.unadmitted_leaves) < LIMITS["logicalPaths"],
                "bounded physically observed unadmitted leaf identities")
        self.unadmitted_leaves[path] = value

    def resolve_open(self, requested, leaf_flags, directory=False):
        """Explicit lexical symlinks only; never realpath or a following open."""
        self.tick()
        requested = normalized(requested)
        require(path_allowed(requested), "only a fixed or explicitly reported public path")
        work, hops = requested, 0
        while True:
            self.tick()
            handles = []
            result = None
            restart = False
            try:
                root = os.open("/", DIR_FLAGS)
                handles.append(root)
                self.note_directory("/", os.fstat(root))
                current, prefix = root, ""
                parts = work.split("/")[1:]
                for i, name in enumerate(parts):
                    self.tick()
                    require(name and name not in (".", ".."), "normalized ordinary path component")
                    absolute = prefix + "/" + name
                    before = os.stat(name, dir_fd=current, follow_symlinks=False)
                    if stat.S_ISLNK(before.st_mode):
                        require(hops < LIMITS["symlinkHops"], "bounded explicit symlink hops")
                        target = os.readlink(name, dir_fd=current)
                        after = os.stat(name, dir_fd=current, follow_symlinks=False)
                        self.note_link(absolute, before, target, after)
                        remaining = parts[i + 1:]
                        resolved = target if target.startswith("/") else posixpath.join(prefix or "/", target)
                        work = normalized(posixpath.join(resolved, *remaining))
                        require(path_allowed(work), "resolved target remains in declared public namespaces")
                        hops += 1
                        restart = True
                        break
                    last = i == len(parts) - 1
                    if not last or directory:
                        require(stat.S_ISDIR(before.st_mode), "physical directory component")
                        fd = os.open(name, DIR_FLAGS, dir_fd=current)
                        handles.append(fd)
                        require(full11(os.fstat(fd)) == full11(before),
                                "namespace discovery/open full11")
                        self.note_directory(absolute, before)
                        if last:
                            result = fd
                            handles.remove(fd)
                            break
                        current, prefix = fd, absolute
                    else:
                        require(stat.S_ISREG(before.st_mode), "ordinary input file, no special/symlink leaf")
                        fd = os.open(name, leaf_flags | os.O_NOFOLLOW | os.O_CLOEXEC, dir_fd=current)
                        result = fd
                        require(full11(os.fstat(fd)) == full11(before),
                                "input discovery/open full11")
                        require(full11(os.stat(name, dir_fd=current, follow_symlinks=False)) == full11(before),
                                "input named leaf still joined")
                if not restart:
                    require(result is not None, "complete physical leaf")
                    require(requested in self.aliases or len(self.aliases) < LIMITS["logicalPaths"],
                            "bounded explicit logical-path ledger")
                    if not directory:
                        self.note_unadmitted_leaf(work, os.fstat(result))
                    self.aliases[requested] = work
                    returned, result = result, None
                    return returned, work
            finally:
                if result is not None:
                    os.close(result)
                for fd in reversed(handles):
                    os.close(fd)

    def _category(self, role, path, size):
        require(role in CATEGORIES, "declared finite input role")
        category = CATEGORIES[role]
        if category == "source":
            require(path in self.sources and size <= 1048576, "fixed selected source only")
        elif category == "tool":
            require(size <= LIMITS["toolBytes"], "one bounded public tool/loader/library")
        elif category == "header":
            require(size <= LIMITS["headerBytes"], "one bounded reported header")
        else:
            require(size <= LIMITS["allLinkMetadataBytes"], "one bounded link metadata file")
        return category

    def _reserve_role(self, physical, role, size):
        require(role in CATEGORIES and type(size) is int and size >= 0, "finite prospective role")
        if role in GCC_METADATA_PATHS:
            require(physical == GCC_METADATA_PATHS[role],
                    "exact physical two-leaf metadata role; no outside alias target")
        if beneath(physical, GCC_PROGRAM_ROOT):
            require(physical == GCC_PROGRAM_PATHS.get(role)
                    or physical == GCC_METADATA_PATHS.get(role),
                    "reported GCC physical leaf has only its matching declared program or metadata role")
        category = CATEGORIES[role]
        is_new = physical not in self.category_files[category]
        prospective_count = len(self.category_files[category]) + int(is_new)
        prospective_bytes = self.category_bytes[category] + (size if is_new else 0)
        cap_count = {"source": SOURCE_COUNT, "tool": LIMITS["tools"],
                     "header": LIMITS["headers"], "link": LIMITS["linkMetadataFiles"]}[category]
        cap_bytes = {"source": SOURCE_BYTES, "tool": LIMITS["allToolBytes"],
                     "header": LIMITS["allHeaderBytes"], "link": LIMITS["allLinkMetadataBytes"]}[category]
        require(prospective_count <= cap_count and prospective_bytes <= cap_bytes,
                "prospective unique physical category count/bytes before any payload or ELF read")

    def _register_role(self, physical, role, size):
        self._reserve_role(physical, role, size)
        category = CATEGORIES[role]
        if physical not in self.category_files[category]:
            self.category_files[category].add(physical)
            self.category_bytes[category] += size
        # Repeat the same complete check after final registration. Repeated
        # logical aliases never consume another unique physical file allowance.
        self._reserve_role(physical, role, size)

    def admit(self, requested, role, expected=None):
        self.tick()
        requested = normalized(requested)
        if role in GCC_METADATA_PATHS:
            require(requested == GCC_METADATA_PATHS[role],
                    "only this exact explicitly printed non-executable GCC metadata leaf")
        if beneath(requested, GCC_PROGRAM_ROOT):
            require(requested == GCC_PROGRAM_PATHS.get(role)
                    or requested == GCC_METADATA_PATHS.get(role),
                    "only a matching explicit GCC program or two-leaf metadata role, never a directory/header")
        if role == "source":
            require(requested in self.sources, "only exact source packet members")
            expected = self.sources[requested]
        elif source_path(requested):
            require(requested in self.sources, "no newly discovered unobserved package source")
            expected = self.sources[requested]
        if expected is not None:
            require_pin(expected)
            require(expected["path"] == requested, "same explicitly expected logical path")
        # Metadata-only reopening is valid only after the actual whole-byte
        # admission already recorded by this ledger, never from an untrusted seed.
        known = self.aliases.get(requested)
        if known in self.files:
            record = self.files[known]
            needs_elf = role in TOOL_ROLES and record["elf"] is None
            fd, physical = self.resolve_open(requested, LEAF_FLAGS if needs_elf else os.O_PATH)
            try:
                require(physical == known and full11(os.fstat(fd)) == record["metadata11"],
                        "admitted full11 unchanged before reuse")
                self._category(role, requested, record["bytes"])
                self._reserve_role(physical, role, record["bytes"])
                if role in TOOL_ROLES:
                    require(system_path(requested)
                            and base64.b64decode(record["first16BytesBase64"], validate=True).startswith(b"\x7fELF"),
                            "only a known public ELF becomes an executable/library role")
                    if needs_elf:
                        record["elf"] = elf_metadata(fd, record["bytes"], self.tick, self.charge, self.reserve_read)
                        self.elf_metadata_upgrades += 1
                    if role in {"driver", "cc1", "as", "collect2", "ld", "interpreter", "python"}:
                        require(int(record["metadata11"][2]) & 0o111, "actual executable mode")
                if expected is not None:
                    require(record["metadata11"] == expected["metadata11"]
                            and record["bytes"] == expected["bytes"] and record["sha256"] == expected["sha256"],
                            "expected source byte/full11 reuse join")
                require(full11(os.fstat(fd)) == record["metadata11"], "same-ledger reuse final full11")
                named, named_physical = self.resolve_open(requested, os.O_PATH)
                try:
                    require(named_physical == physical and full11(os.fstat(named)) == record["metadata11"],
                            "same-ledger reuse final name join")
                finally:
                    os.close(named)
                self._register_role(physical, role, record["bytes"])
                if role not in record["roles"]:
                    record["roles"].append(role)
                    record["roles"].sort()
                if requested not in record["requestedPaths"]:
                    record["requestedPaths"].append(requested)
                    record["requestedPaths"].sort()
                if not needs_elf:
                    self.metadata_only_reuses += 1
                return json.loads(canonical(record))
            finally:
                os.close(fd)
        fd, physical = self.resolve_open(requested, LEAF_FLAGS)
        try:
            before = os.fstat(fd)
            require(stat.S_ISREG(before.st_mode) and before.st_nlink >= 1
                    and before.st_size >= 0 and before.st_blocks >= 0, "ordinary immutable input")
            if expected is None:
                require(before.st_uid == 0 and not(before.st_mode & 0o7022),
                        "root-owned non-setid non-writable public system input")
            else:
                require(full11(before) == expected["metadata11"] and before.st_size == expected["bytes"],
                        "exact retained current source full11/size before bytes")
            self._category(role, requested, before.st_size)
            self._reserve_role(physical, role, before.st_size)
            digest, total, magic = hashlib.sha256(), 0, b""
            while True:
                self.tick()
                requested_bytes = min(65536, before.st_size - total + 1)
                self.reserve_read(requested_bytes)
                data = os.read(fd, requested_bytes)
                if not data:
                    break
                require(total + len(data) <= before.st_size, "exact ordinary input byte ceiling")
                if not magic:
                    magic = data[:16]
                total += len(data)
                self.charge(len(data))
                digest.update(data)
            require(total == before.st_size, "whole public input bytes")
            actual_sha = digest.hexdigest()
            if expected is not None:
                require(actual_sha == expected["sha256"], "whole retained source SHA256")
            elf = None
            if role in TOOL_ROLES:
                require(system_path(requested) and magic.startswith(b"\x7fELF"),
                        "only public AArch64 ELF executable/library role")
                elf = elf_metadata(fd, total, self.tick, self.charge, self.reserve_read)
                if role in {"driver", "cc1", "as", "collect2", "ld", "interpreter", "python"}:
                    require(before.st_mode & 0o111, "actual executable role has execute mode")
            require(full11(os.fstat(fd)) == full11(before), "whole input before/open/after full11 equal")
            named, named_physical = self.resolve_open(requested, os.O_PATH)
            try:
                require(named_physical == physical and full11(os.fstat(named)) == full11(before),
                        "complete named-path final identity")
            finally:
                os.close(named)
            existing = self.files.get(physical)
            record = {"path": physical, "requestedPaths": [requested], "roles": [role],
                      "bytes": total, "sha256": actual_sha, "metadata11": full11(before),
                      "first16BytesBase64": base64.b64encode(magic).decode("ascii"),
                      "elf": elf, "wholeBytesHashed": True,
                      "beforeOpenAfterFinalFull11Equal": True}
            if existing is not None:
                require(existing["bytes"] == total and existing["sha256"] == actual_sha
                        and existing["metadata11"] == full11(before), "same physical input through another explicit alias")
                existing["roles"] = sorted(set(existing["roles"] + [role]))
                existing["requestedPaths"] = sorted(set(existing["requestedPaths"] + [requested]))
                if existing["elf"] is None and elf is not None:
                    existing["elf"] = elf
                record = existing
            else:
                self.files[physical] = record
            self._register_role(physical, role, total)
            # Commit admission only after whole bytes, ELF/role and all current
            # descriptor/name identities have joined. A failed admission leaves
            # its metadata-only observation in the separate unadmitted ledger.
            self.unadmitted_leaves.pop(physical, None)
            return json.loads(canonical(record))
        finally:
            os.close(fd)

    def open_executable(self, record):
        self.tick()
        require(type(record) is dict and record.get("path") in self.files,
                "only this ledger's fully admitted executable path")
        held = self.files[record["path"]]
        require(all(record.get(k) == held[k] for k in ("path", "bytes", "sha256", "metadata11", "elf"))
                and held["elf"] is not None
                and set(held["roles"]) & {"driver", "cc1", "as", "collect2", "ld", "interpreter", "python"},
                "exact held executable byte/identity/ELF binding")
        fd, physical = self.resolve_open(record["path"], LEAF_FLAGS)
        try:
            require(physical == record["path"] and full11(os.fstat(fd)) == record["metadata11"]
                    and os.fstatvfs(fd).f_flag & os.ST_RDONLY,
                    "same whole-admitted executable through final read-only mounted path")
            require(not os.get_inheritable(fd), "retained executable descriptor starts CLOEXEC")
            returned, fd = fd, None
            return returned
        finally:
            if fd is not None:
                os.close(fd)

    def _recorded_directory(self, path):
        require(path in self.namespaces, "only a recorded physical directory")
        handles = []
        try:
            fd = os.open("/", DIR_FLAGS)
            handles.append(fd)
            require(full11(os.fstat(fd)) == self.namespaces["/"], "recorded root full11 exact")
            current = ""
            for name in path.split("/")[1:]:
                if not name:
                    continue
                self.tick()
                current += "/" + name
                require(current in self.namespaces, "recorded physical ancestor chain")
                before = os.stat(name, dir_fd=fd, follow_symlinks=False)
                require(stat.S_ISDIR(before.st_mode) and full11(before) == self.namespaces[current],
                        "recorded directory name/full11")
                child = os.open(name, DIR_FLAGS, dir_fd=fd)
                handles.append(child)
                require(full11(os.fstat(child)) == self.namespaces[current],
                        "recorded directory descriptor/full11")
                fd = child
            handles.remove(fd)
            return fd
        finally:
            for fd in reversed(handles):
                os.close(fd)

    def audit(self):
        self.tick()
        before_files, before_namespaces, before_links = len(self.files), len(self.namespaces), len(self.symlinks)
        before_unadmitted = len(self.unadmitted_leaves)
        for path, record in list(self.files.items()):
            fd, physical = self.resolve_open(path, os.O_PATH)
            try:
                require(physical == path and full11(os.fstat(fd)) == record["metadata11"],
                        "every admitted file final exact full11")
            finally:
                os.close(fd)
        for path, wanted in list(self.unadmitted_leaves.items()):
            require(path not in self.files and path not in self.namespaces,
                    "unadmitted leaf has no file/namespace admission")
            fd, physical = self.resolve_open(path, os.O_PATH)
            try:
                require(physical == path and full11(os.fstat(fd)) == wanted,
                        "every observed unadmitted leaf final exact full11")
            finally:
                os.close(fd)
        for requested, expected in list(self.aliases.items()):
            directory = expected in self.namespaces and expected not in self.files
            if directory:
                wanted = self.namespaces[expected]
            elif expected in self.files:
                wanted = self.files[expected]["metadata11"]
            else:
                require(expected in self.unadmitted_leaves,
                        "every observed alias has an explicit physical metadata owner")
                wanted = self.unadmitted_leaves[expected]
            fd, physical = self.resolve_open(requested, os.O_PATH, directory=directory)
            try:
                require(physical == expected and full11(os.fstat(fd)) == wanted,
                        "all logical alias/current physical bindings unchanged")
            finally:
                os.close(fd)
        # Also audit namespaces and links from an explicitly attempted optional
        # path that was absent; do not pretend only successful files cover them.
        for path in list(self.namespaces):
            fd = self._recorded_directory(path)
            try:
                require(full11(os.fstat(fd)) == self.namespaces[path], "every recorded namespace final full11")
            finally:
                os.close(fd)
        for path, record in list(self.symlinks.items()):
            parent = posixpath.dirname(path)
            name = posixpath.basename(path)
            fd = self._recorded_directory(parent)
            try:
                before = os.stat(name, dir_fd=fd, follow_symlinks=False)
                require(stat.S_ISLNK(before.st_mode) and full11(before) == record["metadata11"],
                        "every explicit link final exact identity")
                target = os.readlink(name, dir_fd=fd)
                require(base64.b64encode(os.fsencode(target)).decode("ascii") == record["targetBase64"]
                        and full11(os.stat(name, dir_fd=fd, follow_symlinks=False)) == record["metadata11"],
                        "every explicit link final raw target/full11")
            finally:
                os.close(fd)
        require((len(self.files), len(self.namespaces), len(self.symlinks), len(self.unadmitted_leaves)) ==
                (before_files, before_namespaces, before_links, before_unadmitted),
                "final audit discovers no new file, namespace, link or unadmitted leaf")
        return {"files": before_files, "namespaces": before_namespaces, "symlinks": before_links,
                "unadmittedLeaves": before_unadmitted,
                "allCurrentNamesAndFull11Equal": True, "payloadBytesReplayed": 0}

    def summary(self):
        return json.loads(canonical({
            "schema": "pinkha-journal68-gnu-finite-public-inputs-v3",
            "files": [self.files[path] for path in sorted(self.files)],
            "unadmittedLeaves": [{"path": path, "metadata11": self.unadmitted_leaves[path],
                                  "wholeByteAdmission": False, "executableAdmission": False}
                                 for path in sorted(self.unadmitted_leaves)],
            "namespaces": [{"path": path, "metadata11": self.namespaces[path]} for path in sorted(self.namespaces)],
            "symlinks": [self.symlinks[path] for path in sorted(self.symlinks)],
            "logicalAliases": [{"path": path, "physicalPath": self.aliases[path]} for path in sorted(self.aliases)],
            "actualPayloadAndELFRangeBytesRead": self.read_bytes,
            "retainedPayloadAndELFRangeBytesRead": self.retained_read_bytes,
            "freshPayloadAndELFRangeBytesRead": self.read_bytes - self.retained_read_bytes,
            "retainedPrefixQualification": self.retained_prefix,
            "metadataOnlySameLedgerReuses": self.metadata_only_reuses,
            "sameLedgerBoundedELFMetadataUpgrades": self.elf_metadata_upgrades,
            "categoryFiles": {key: len(value) for key, value in self.category_files.items()},
            "categoryBytes": self.category_bytes, "limits": LIMITS,
            "futureBuildInputQualification": False, "noPayloadExportBeyondFirst16Bytes": True
        }))

def parse_dependency_output(raw, target, cwd):
    require(type(raw) is bytes and len(raw) <= LIMITS["commandOutputBytes"],
            "bounded original dependency stdout")
    require(type(target) is str and re.fullmatch("pinkha_journal68_gnu_[0-9]{2}", target),
            "fixed packet make target")
    require(cwd in PACKAGE_ROOTS, "fixed package dependency context")
    text = raw.decode("utf-8", "strict")
    require("\x00" not in text and "\r" not in text, "ordinary complete dependency text")
    text = text.replace("\\\n", "").strip()
    require("\n" not in text and text.startswith(target + ":"), "one complete exact-target rule")
    rhs = text[len(target) + 1:]
    tokens, current, i = [], [], 0
    while i < len(rhs):
        c = rhs[i]
        if c in " \t":
            if current:
                tokens.append("".join(current))
                current = []
                require(len(tokens) <= LIMITS["headers"] + 1, "finite dependency token count")
            i += 1
        elif c == "\\":
            require(i + 1 < len(rhs) and rhs[i + 1] in " \t#:$\\", "complete bounded make escape")
            current.append(rhs[i + 1])
            i += 2
        elif c == "$":
            require(i + 1 < len(rhs) and rhs[i + 1] == "$", "no make variable or shell expansion")
            current.append("$")
            i += 2
        else:
            require(c not in ":#" and 32 <= ord(c) != 127, "no second rule, comment or control")
            current.append(c)
            i += 1
        require(len(current) <= LIMITS["pathBytes"], "finite dependency path token")
    if current:
        tokens.append("".join(current))
    require(len(tokens) <= LIMITS["headers"] + 1, "finite complete dependency rule")
    paths, stdin_markers = [], []
    for token in tokens:
        if token in ("-", "<stdin>"):
            stdin_markers.append(token)
            continue
        path = normalized(token if token.startswith("/") else posixpath.join(cwd, token))
        require(path_allowed(path), "only explicit reported public/package headers")
        if path not in paths:
            paths.append(path)
    return {"target": target, "cwd": cwd, "paths": paths, "stdinMarkers": stdin_markers,
            "completeOriginalBytes": len(raw), "originalSHA256": hashlib.sha256(raw).hexdigest(),
            "reportedDependenciesOnly": True, "retroactiveReadByteClaim": False}

def parse_loader_output(raw):
    require(type(raw) is bytes and len(raw) <= LIMITS["commandOutputBytes"],
            "bounded original interpreter --list stdout")
    text = raw.decode("utf-8", "strict")
    require("\x00" not in text and "not found" not in text.lower(), "complete successful loader resolution")
    rows, paths = [], []
    for line in text.splitlines():
        require(len(rows) < 128 and len(line) <= 8192, "finite loader rows")
        value = line.strip()
        if not value:
            continue
        vdso = re.fullmatch(r"(linux-vdso\.so(?:\.[0-9]+)*) \((0x[0-9a-fA-F]+)\)", value)
        if vdso:
            rows.append({"kind": "kernel-vdso-non-file", "name": vdso.group(1), "address": vdso.group(2)})
            continue
        resolved = re.fullmatch(r"([A-Za-z0-9_.+\-]+) => (/[^()\r\n]+) \((0x[0-9a-fA-F]+)\)", value)
        direct = re.fullmatch(r"(/[^()\r\n]+) \((0x[0-9a-fA-F]+)\)", value)
        require(resolved is not None or direct is not None, "recognized complete loader file row")
        literal_path = resolved.group(2) if resolved else direct.group(1)
        require(literal_path == literal_path.strip() and not any(c.isspace() for c in literal_path),
                "unambiguous complete loader path")
        path = normalized(literal_path)
        require(system_path(path), "reported startup library remains in closed system namespaces")
        row = {"kind": "resolved-file", "path": path,
               "address": resolved.group(3) if resolved else direct.group(2)}
        if resolved:
            row["name"] = resolved.group(1)
        rows.append(row)
        if path not in paths:
            paths.append(path)
    require(rows, "nonempty dynamic loader list")
    return {"rows": rows, "paths": paths, "originalBytes": len(raw),
            "originalSHA256": hashlib.sha256(raw).hexdigest(),
            "startupResolutionOnly": True, "arbitraryDlopenClosureClaim": False}
