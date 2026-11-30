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
import signal
import stat
import struct
import zlib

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


CURRENT_TRANSITION_CAPSULE_PIN = {"gitBlob":"c34d8aab3ec458de3afcfb86c93d55fba1221d57","bytes":125470,"sha256":"51c9b7f46f2cfc55f76fcec398de314108c91ca2a377788317f414f5b1e6b328"}
CURRENT_TRANSITION_ORIGINAL_PINS = {"original-observer-tool.json":{"gitBlob":"473ed2768940f78c6a2d313762a267e9761ad784","bytes":23821,"sha256":"9ddd5132e1f4f2c973aac2b74804cc1fea77f6e086740e2f88ce7806a008a720"},"current-observer-packet.json":{"gitBlob":"f93955ef22c9ff8c8064e02b5ea7ac49ff0d9bbd","bytes":51713,"sha256":"6dd3264f1827417810ff68dbdb20fee3a5dcdbdb2cdbe864dc1ad4c91557e3cd"},"root-current-observation-qualification.json":{"gitBlob":"a33cbcec4bf1854175920c47654ea783a14b4ebd","bytes":3688,"sha256":"7df14f639a7e4a439b120084eb9c6fad2daebbab11ac43a669500c04e8035eaa"},"original-fixed50-tool.json":{"gitBlob":"9c58111ec23f545b70a77895e1ad0a57f40e3d7c","bytes":27913,"sha256":"23f296d53bf9cede93a870ff5608437eba5a7448fb33f65c32981ffde7cb59f4"},"fixed50-qualification.json":{"gitBlob":"9f7f02a1fa8fb7e60831a908c593621c7b81a361","bytes":4346,"sha256":"4985eb2d33963b6a86011fe04f40e351521fc1222a4280a1a592817dd81a197e"}}
CURRENT_TRANSITION_RESULT_PINS = {"worker":{"gitBlob":"55f10dc668b9300f833b5c73b6ef36f19d350de3","bytes":162883,"sha256":"235dd075dd0abb359cfea1eaf2480628e9eb3ff56d105c85c073d9c2ae3012a7"},"observer":{"gitBlob":"6efe43d3766432818696b09322bde64ef20d9379","bytes":98667,"sha256":"4d5190da926f3d9425dfc82a34de0f6d2abb8db43eff40250d161a4e1844f7f7"},"bootstrap":{"gitBlob":"f74b6e5c3f37929dbd0b795e59aafe2332bbcd81","bytes":5447,"sha256":"71531a44ab61f20960e08ae9a8773c22461a6cf888dfdfb49add477e20ea1b6a"},"packet":{"gitBlob":"f93955ef22c9ff8c8064e02b5ea7ac49ff0d9bbd","bytes":51713,"sha256":"6dd3264f1827417810ff68dbdb20fee3a5dcdbdb2cdbe864dc1ad4c91557e3cd"},"rootSourcePeer":{"gitBlob":"622885e34e82c1579ecda29fb2f1dcf967567c8f","bytes":5912,"sha256":"6b90cbbfa2e5630143c39897222bc89434be0188e05d18285af278b632e34767"},"outerStdout":{"gitBlob":"56c50c745378853f8ac8472cc996a1252eeb9946","bytes":23277,"sha256":"c7fa4de919f122142cde8f9e7ada92685dde8842b477660a9cc91a5b0d8afbd8"},"parentRecord":{"gitBlob":"b89494bba7e5e5e7b461a5a054e1940448ba0ad5","bytes":76278,"sha256":"8c0e803fb3a5129dfc4877bde0a28eebf10cc42f07cbf925984c995b329ceb45"},"childStdout":{"gitBlob":"eec42451cc7ba71f5f0bb4f0b1b2adab51b44bc8","bytes":54530,"sha256":"921138c8f49bd6c8002c3c5c610617a8c94d1010d5b4f2a06cffebeaa352b4f3"},"bootstrapStdout":{"gitBlob":"eeb01b9fee8157ce5d491530bb10ae8f17cce477","bytes":693,"sha256":"ba2f883eb32753ff092f248a9962e356419d3b6b2a8fdb574b369272420a43e6"},"childStderr":{"gitBlob":"e69de29bb2d1d6434b8b29ae775ad8c2e48c5391","bytes":0,"sha256":"e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855"},"fixed50Stdout":{"gitBlob":"4a76bbcc206a070139861f260e437710b6c60995","bytes":24863,"sha256":"f74f5227f8c4c31b6337ce031947668ef8081f974d750b052f67c40aacb181de"}}
CURRENT_TRANSITION_CHANGES = {"namespaces":[{"path":"/etc","indices":[8,9,10],"values":["2049","38","16877","0","0","132","12288","24","1795956272870669761","1795955311563043295","1795955311563043295"]},{"path":"/mnt","indices":[8],"values":["2049","1668","16877","0","0","3","4096","8","1795958765418413264","1795381952609938289","1795381952609938289"]},{"path":"/usr/lib","indices":[8],"values":["2049","4177","16877","0","0","88","4096","8","1795959236536204806","1795587855035194678","1795587855035194678"]},{"path":"/usr/lib/aarch64-linux-gnu","indices":[8],"values":["2049","4852","16877","0","0","61","69632","144","1795959236535204800","1795761490787918986","1795761490787918986"]}],"symlinks":[{"path":"/usr/lib/aarch64-linux-gnu/libisl.so.23","indices":[8],"values":["2049","102269","41471","0","0","1","16","0","1795961075918079713","1727872850000000000","1795391110372926177"]},{"path":"/usr/lib/aarch64-linux-gnu/libmpc.so.3","indices":[8],"values":["2049","102275","41471","0","0","1","15","0","1795961338342630564","1727872851000000000","1795391110466926732"]},{"path":"/usr/lib/aarch64-linux-gnu/libresolv.so","indices":[8],"values":["2049","102258","41471","0","0","1","14","0","1795961338342630564","1793899106000000000","1795391110165924956"]}],"files":[{"path":"/usr/lib/aarch64-linux-gnu/libpthread.a","indices":[8],"values":["2049","102242","33188","0","0","1","8","8","1795959236624205326","1793899106000000000","1795391110165924956"]}]}
CURRENT_TRANSITION_INPUT_BYTES = 50828

def qualify_current_transition(raw, retained):
    """Qualify exact received current evidence; preserve the original19 and old full11."""
    exact_raw_pin(raw, CURRENT_TRANSITION_CAPSULE_PIN)
    capsule = json.loads(raw)
    require(set(capsule) == {"schema", "status", "originalGNURetainedCapsule", "originals"}
            and capsule["schema"] == "pinkha-journal68-gnu-current-transition-capsule-v1"
            and capsule["status"] ==
                "SEALED_ACTUAL_CURRENT_OBSERVATION_WITH_SEPARATE_ORIGINAL_IDENTITIES_NOT_GNU_OR_TEST_ACCEPTANCE"
            and capsule["originalGNURetainedCapsule"] == RETAINED_CAPSULE_PIN
            and set(capsule["originals"]) == set(CURRENT_TRANSITION_ORIGINAL_PINS),
            "one separately pinned complete current-observation capsule")
    bodies, originals = {}, {}
    for name, pin in CURRENT_TRANSITION_ORIGINAL_PINS.items():
        member = capsule["originals"][name]
        require(set(member) == {"gitBlob", "bytes", "sha256", "utf8"}
                and all(member[k] == v for k, v in pin.items())
                and type(member["utf8"]) is str, "exact current raw original member")
        body = member["utf8"].encode("utf-8")
        exact_raw_pin(body, pin)
        bodies[name], originals[name] = body, json.loads(body)
    pins = CURRENT_TRANSITION_RESULT_PINS
    tool = originals["original-observer-tool.json"]
    require(tool["ok"] is True and tool["returncode"] == 0
            and tool["interpreter"] == "python3" and tool["cleanup"] is True
            and 0 <= tool["duration"] <= 40 and type(tool["output"]) is str,
            "actual complete successful original observer tool, never a failed predecessor")
    wire = tool["output"].encode("utf-8")
    exact_raw_pin(wire, pins["outerStdout"])
    frame = json.loads(wire)
    require(set(frame) == {"body", "rawBytes", "rawSHA256", "gzipBytes"}
            and type(frame["body"]) is str and len(wire) <= 98304
            and type(frame["rawBytes"]) is int and 0 < frame["rawBytes"] <= 196608
            and type(frame["gzipBytes"]) is int and 0 < frame["gzipBytes"] <= 98304,
            "bounded complete original worker transport")
    compressed = base64.b64decode(frame["body"], validate=True)
    require(len(compressed) == frame["gzipBytes"], "exact original gzip bytes")
    inflater = zlib.decompressobj(31)
    parent_raw = inflater.decompress(compressed, 196609)
    require(inflater.eof and not inflater.unused_data and not inflater.unconsumed_tail
            and len(parent_raw) <= 196608, "one bounded complete gzip member")
    parent_raw += inflater.flush(196609 - len(parent_raw))
    require(len(parent_raw) == frame["rawBytes"]
            and hashlib.sha256(parent_raw).hexdigest() == frame["rawSHA256"]
            and len(compressed) >= 18
            and struct.unpack("<II", compressed[-8:]) ==
                (zlib.crc32(parent_raw) & 0xffffffff, len(parent_raw)),
            "original gzip CRC, ISIZE, exact raw length and SHA256")
    exact_raw_pin(parent_raw, pins["parentRecord"])
    parent = json.loads(parent_raw)
    require(parent_raw == canonical(parent)
            and parent["schema"] == "pinkha-gnu-transition-exact-observer-worker-launch-v1"
            and parent["status"] ==
                "EXACT_CHILD_OBSERVATION_COMPLETE_NOT_GNU_REUSE_OR_RUNTIME_ACCEPTANCE"
            and parent["sourcePin"] == pins["observer"]
            and parent["bootstrapPin"] == pins["bootstrap"]
            and parent["packetPin"] == pins["packet"]
            and parent["topology"] == "ONE_NEW_FORK_EXEC_WORKER_NOT_SAME_PID_EXEC"
            and parent["forkCount"] == 1 and parent["stdinBytesWritten"] == pins["observer"]["bytes"],
            "genuine exact isolated new-worker source, ingress and packet")
    require(all(parent[k] is True for k in ("childObservationQualified", "directReaped",
                "normalDirectCompletion", "groupAbsentAfterReap", "allOwnedDescriptorsClosed",
                "retainedOriginalFramesComplete"))
            and all(parent[k] is False for k in ("forcedCleanup", "counterAssignedOrReset",
                "observerSourceModified", "runtimeAcceptance", "GNUReuseQualification"))
            and parent["cleanupSignals"] == parent["cleanupErrors"] == []
            and parent["workerExitCode"] == parent["workerWaitStatus"] == 0
            and parent["GNUActions"] == parent["targetWrites"] == parent["originalNineteenReplayed"] == 0
            and parent["pipeEOF"] == {"bootstrap":True, "stderr":True, "stdout":True},
            "original normal wait4, all original EOF and positive absence; no GNU replay")
    identity = parent["workerIdentity"]
    require(identity == {"pid":533372, "ppid":533371, "pgid":533372,
                         "sid":533372, "startTicks":"748959683"}
            and parent["parentPID"] == identity["ppid"]
            and parent["workerPID"] == identity["pid"]
            and parent["workerRusage"]["maxRSSBytes"] == 17461248 <= 67108864
            and parent["workerRusage"]["maxRSSKiB"] * 1024 == 17461248
            and parent["parentFinalSelfMaxRSSBytes"] <= 134217728
            and parent["workerLimits"] == {
                "addressSpaceBytes":134217728, "coreBytes":0, "cpuSeconds":[3,4],
                "descriptors":32, "fileSizeBytes":0, "observerSeconds":20,
                "sampledLifetimeRSSBytes":67108864, "sourceIngressSeconds":5,
                "wholeWorkerSeconds":25}
            and parent["parentLimits"] == {
                "addressSpaceBytes":268435456, "coreBytes":0, "cpuSeconds":[6,8],
                "descriptors":32, "fileSizeBytes":0, "outerToolSeconds":40,
                "sampledLifetimeRSSBytes":134217728, "totalSeconds":35, "workSeconds":27}
            and 0 <= parent["seconds"] <= 35,
            "independent historical parent/child limits and actual lifetime counters")
    streams = {}
    require(set(parent["originalStreams"]) == {"stdout", "stderr", "bootstrap"},
            "all three original worker pipes retained")
    for name, key in (("stdout","childStdout"), ("stderr","childStderr"),
                      ("bootstrap","bootstrapStdout")):
        row = parent["originalStreams"][name]
        require(set(row) == {"base64", "bytes", "sha256"}, "closed original stream")
        data = base64.b64decode(row["base64"], validate=True)
        exact_raw_pin(data, pins[key])
        require(row["bytes"] == len(data) and row["sha256"] == pins[key]["sha256"],
                "independent complete original stream pin")
        streams[name] = data
    require(streams["stderr"] == b"", "successful original child has empty stderr")
    bootstrap, child = json.loads(streams["bootstrap"]), json.loads(streams["stdout"])
    require(streams["bootstrap"] == canonical(bootstrap)+b"\n"
            and streams["stdout"] == canonical(child)+b"\n"
            and bootstrap["schema"] == "pinkha-gnu-transition-new-worker-bootstrap-v1"
            and bootstrap["sourcePin"] == pins["observer"]
            and bootstrap["sourceBytesRead"] == pins["observer"]["bytes"]
            and bootstrap["pid"] == bootstrap["pgid"] == bootstrap["sid"] == identity["pid"]
            and bootstrap["parentPID"] == identity["ppid"]
            and bootstrap["isolated"] == bootstrap["noSite"] == 1
            and bootstrap["dontWriteBytecode"] is True and bootstrap["optimize"] == 0
            and bootstrap["cwd"] == "/" and bootstrap["originalObserverUnmodified"] is True
            and bootstrap["counterAssignedOrReset"] is False
            and bootstrap["realInitialSelfMaxRSSBytes"] ==
                parent["bootstrapInitialSelfMaxRSSBytes"] <= 67108864
            and bootstrap["realPreObserverSelfMaxRSSBytes"] ==
                parent["bootstrapPreObserverSelfMaxRSSBytes"] <= 67108864,
            "exact bootstrap identity/source and actual unmodified child counter")
    packet = originals["current-observer-packet.json"]
    require(packet["schema"] == "pinkha-gnu4-exact-configuration-transition-observer-packet-v5"
            and child["schema"] == "pinkha-gnu4-exact-configuration-transition-observation-v5"
            and child["status"] == parent["observerStatus"] ==
                "FIXED_CURRENT_TRANSITION_OBSERVED_NOT_REUSE_OR_RUNTIME_ACCEPTANCE"
            and child["packetPin"] == pins["packet"]
            and child["originalObservationPin"] == packet["originalObservationPin"] ==
                RETAINED_ORIGINAL_PINS["gnu-observation.json"]
            and child["originalLedgerSHA256"] == packet["originalLedgerSHA256"] ==
                RETAINED_LEDGER_SHA256,
            "exact current packet separately joins the unmodified original ledger")
    require(child["completedPasses"] == 2 and child["operations"] == 8193 <= 20000
            and child["payloadBytesRead"] == 50820 and child["payloadReadRequestedBytes"] == 50821
            and child["peakOwnedFDs"] <= 32 and 0 <= child["seconds"] <= 20
            and child["cleanupErrors"] == []
            and all(child[k] is True for k in ("allOwnedDescriptorsClosed",
                "all50FilesFull11Exact", "all49OtherFilesOriginalFull11Exact",
                "all16SymlinkTargetsAndFull11Exact", "all13OtherSymlinksOriginalFull11Exact",
                "all19OtherNamespacesFull11Exact", "all77AliasesExact",
                "originalExpectedRowsUnmodified", "futureOwnerMustRecheckAllCurrentFull11AndPreloadAbsence"))
            and all(child[k] is False for k in ("configurationInventoryComplete",
                "historicalChangedFileUnchangedClaim", "historicalChangedSymlinkUnchangedClaim",
                "historicalMntUnchangedClaim", "historicalPreloadAbsenceClaim",
                "payloadContentExported", "reuseQualification", "runtimeAcceptance"))
            and all(child[k] == 0 for k in ("children", "targetWrites",
                "directoryNamesEnumerated", "xattrReads")),
            "the complete bounded current observation grants no historical or runtime assertion")
    root = originals["root-current-observation-qualification.json"]
    require(root["schema"] == "pinkha-w1-root-current-gnu-observation-qualification-v1"
            and root["status"] ==
                "ACTUAL_EXACT_CURRENT_OBSERVATION_QUALIFIED_NOT_GNU_REUSE_OR_BEHAVIOR_ACCEPTANCE"
            and root["sourceReview"] == pins["rootSourcePeer"]
            and all(v is True for v in root["independentJoins"].values())
            and root["actual"]["returncode"] == root["actual"]["childExitCode"] == 0
            and root["actual"]["childIdentity"] == identity
            and root["actual"]["childRealMaxRSSBytes"] == parent["workerRusage"]["maxRSSBytes"]
            and root["actual"]["metadataPasses"] == 2
            and root["scope"]["all19PriorGNUActionsPreserved"] is True
            and root["scope"]["originalNineteenReplayed"] == 0
            and root["scope"]["configurationInventoryComplete"] is False,
            "separate original Root qualification, without converting observation to execution")
    for name, key in (("C-file-worker-actual-tool-raw",None),
                      ("C-file-worker-actual-stdout-raw","outerStdout"),
                      ("C-file-worker-actual-record-raw","parentRecord"),
                      ("C-file-worker-actual-child-stdout-raw","childStdout"),
                      ("C-file-worker-actual-child-stderr-raw","childStderr"),
                      ("C-file-worker-actual-child-bootstrap-raw","bootstrapStdout")):
        expected = (CURRENT_TRANSITION_ORIGINAL_PINS["original-observer-tool.json"]
                    if key is None else pins[key])
        require(root["originals"][name] == expected, "Root joins each exact raw original")
    old = retained["observation"]["inputLedger"]
    require(hashlib.sha256(canonical(old)).hexdigest() == RETAINED_LEDGER_SHA256,
            "original retained ledger remains literal and unmodified")
    current = {"schema":"pinkha-journal68-gnu-exact-current-ledger-projection-v1",
               "files":[], "namespaces":[], "symlinks":[],
               "logicalAliases":json.loads(canonical(old["logicalAliases"]))}
    require(packet["logicalAliases"] == old["logicalAliases"]
            and set(child["currentRows"]) == {"files", "namespaces", "symlinks", "logicalAliases"},
            "all original logical mappings stay unchanged")
    for kind, count in (("files",50), ("namespaces",23), ("symlinks",16)):
        previous = {v["path"]:v for v in old[kind]}
        actual = {v["path"]:v for v in child["currentRows"][kind]}
        require(len(previous) == len(actual) == len(packet[kind]) == count
                and [v["path"] for v in packet[kind]] == sorted(previous)
                and set(actual) == set(previous), "exact complete original/current path sets")
        wanted_changes = {v["path"]:v for v in CURRENT_TRANSITION_CHANGES[kind]}
        seen_changes = set()
        for row in packet[kind]:
            path, prior = row["path"], previous[row["path"]]
            before = row["originalMetadata11"] if kind == "namespaces" else row["metadata11"]
            after = metadata_shape(row["currentExpectedMetadata11"])
            require(before == prior["metadata11"]
                    and row["changedIndices"] == [i for i in range(11) if before[i] != after[i]],
                    "every original/current full11 field and declared transition retained")
            if row["changedIndices"]:
                required = wanted_changes.get(path)
                require(required is not None and row["changedIndices"] == required["indices"]
                        and after == required["values"], "only the exact separately observed current values")
                seen_changes.add(path)
            else:
                require(after == before, "every other current full11 remains original-exact")
            projection = json.loads(canonical(prior))
            projection["metadata11"] = list(after)
            if kind == "files":
                require(all(row[k] == prior[k] for k in ("bytes", "sha256", "roles"))
                        and actual[path] == {"path":path, "bytes":prior["bytes"],
                            "metadata11":after, "retainedWholeByteSHA256":prior["sha256"],
                            "payloadRehashedThisObservation":path == "/etc/ld.so.cache"},
                        "all50 exact retained bytes and actual current file identities")
                projection["retainedOriginalMetadata11"] = list(before)
                projection["currentMetadataObservationPin"] = dict(pins["childStdout"])
            elif kind == "symlinks":
                require(row["targetBase64"] == prior["targetBase64"]
                        and actual[path] == projection, "all16 exact current raw symlink targets")
            else:
                require(actual[path] == projection, "all23 exact current namespace observations")
            current[kind].append(projection)
        require(seen_changes == set(wanted_changes), "all and only explicit current transitions")
    filemap = {v["path"]:v for v in current["files"]}
    nsmap = {v["path"]:v["metadata11"] for v in current["namespaces"]}
    require(len(child["currentRows"]["logicalAliases"]) == 77, "all77 actual aliases")
    for original, actual in zip(old["logicalAliases"], child["currentRows"]["logicalAliases"]):
        physical = original["physicalPath"]
        metadata = filemap[physical]["metadata11"] if physical in filemap else nsmap[physical]
        require(actual == dict(original, metadata11=metadata, currentRawTargetsAndFull11Exact=True),
                "each original alias resolves to its complete separately observed current physical identity")
    cache = child["cacheRead"]
    require(cache == {"path":"/etc/ld.so.cache", "bytes":50820,
            "sha256":filemap["/etc/ld.so.cache"]["sha256"],
            "metadata11":filemap["/etc/ld.so.cache"]["metadata11"],
            "wholeBytesHashed":True, "EOFObserved":True,
            "beforeOpenAfterFull11Exact":True, "finalPassFull11Exact":True,
            "payloadContentExported":False}, "fresh complete exact loader-cache byte witness")
    require(child["preloadObservations"] == [
        {"path":"/etc/ld.so.preload", "pass":i, "state":"ABSENT",
         "parentFull11":nsmap["/etc"], "payloadBytesRead":0,
         "symlinkFollowed":False, "historicalAbsenceClaim":False} for i in (1,2)],
        "new preload absence is proved only at the two genuine current passes")
    fixed_tool = originals["original-fixed50-tool.json"]
    require(fixed_tool["ok"] is True and fixed_tool["returncode"] == 0
            and 0 <= fixed_tool["duration"] <= 15 and type(fixed_tool["output"]) is str,
            "separate successful original changed-file diagnostic")
    fixed_raw = fixed_tool["output"].encode("utf-8")
    exact_raw_pin(fixed_raw, pins["fixed50Stdout"])
    fixed, fixed_q = json.loads(fixed_raw), originals["fixed50-qualification.json"]
    require(fixed["schema"] == "pinkha-gnu4-fixed50-current-file-diagnostic-v1"
            and fixed["status"] == "FIXED50_CURRENT_METADATA_CHANGED_HASHES_OBSERVED_NO_REUSE_GRANT"
            and fixed["completeMetadataFirstPass"] is True and fixed["completeMetadataFinalPass"] is True
            and fixed["allOwnedDescriptorsClosed"] is True and fixed["structuralRefusals"] == []
            and fixed["cleanupErrors"] == [] and fixed["expectedFiles"] == len(fixed["rows"]) == 50
            and fixed["changedFileCount"] == fixed["wholeFilesRehashed"] == 1
            and fixed["payloadBytesRead"] == 8 and fixed["payloadRequestedBytes"] == 9
            and fixed["unchangedPayloadBytesRead"] == fixed["children"] == fixed["targetWrites"] == 0
            and all(v is True for v in fixed_q["independentJoins"].values())
            and fixed_q["originalTool"] == CURRENT_TRANSITION_ORIGINAL_PINS["original-fixed50-tool.json"]
            and fixed_q["originalStdout"] == pins["fixed50Stdout"],
            "one8-byte actual rehash, never50 repeated payload reads")
    changed_path = "/usr/lib/aarch64-linux-gnu/libpthread.a"
    changed = next(v for v in fixed["rows"] if v["path"] == changed_path)
    witness = {"beforeOpenAfterNamedFinalFull11Equal":True, "bytes":8,
               "sha256":filemap[changed_path]["sha256"], "wholeOriginalHashEqual":True}
    require(changed["changedIndices"] == [8]
            and changed["currentMetadata11"] == filemap[changed_path]["metadata11"]
            and changed["freshWholeHash"] == witness
            and changed["allOriginalNonAtimeFieldsExact"] is True
            and changed["initialBeforeOpenNamedFinalFull11Equal"] is True
            and changed["finalFull11Equal"] is True
            and fixed_q["exactChangedRow"]["freshWholeHash"] == witness
            and packet["currentFileDiagnosticPin"] == child["currentFileDiagnosticPin"] ==
                pins["fixed50Stdout"]
            and packet["currentFileDiagnosticQualificationPin"] ==
                child["currentFileDiagnosticQualificationPin"] ==
                CURRENT_TRANSITION_ORIGINAL_PINS["fixed50-qualification.json"],
            "the explicit file atime successor has its separate exact whole-byte witness")
    require(hashlib.sha256(canonical(old)).hexdigest() == RETAINED_LEDGER_SHA256,
            "no current projection ever rewrites original evidence")
    summary = {"schema":"pinkha-journal68-gnu-current-transition-qualification-v1",
        "capsule":dict(CURRENT_TRANSITION_CAPSULE_PIN),
        "rootQualification":dict(CURRENT_TRANSITION_ORIGINAL_PINS["root-current-observation-qualification.json"]),
        "observerOriginalTool":dict(CURRENT_TRANSITION_ORIGINAL_PINS["original-observer-tool.json"]),
        "observerChildStdout":dict(pins["childStdout"]), "observerPacket":dict(pins["packet"]),
        "fixed50OriginalTool":dict(CURRENT_TRANSITION_ORIGINAL_PINS["original-fixed50-tool.json"]),
        "fixed50Stdout":dict(pins["fixed50Stdout"]),
        "currentLedgerSHA256":hashlib.sha256(canonical(current)).hexdigest(),
        "originalLedgerSHA256":RETAINED_LEDGER_SHA256,
        "files":50, "namespaces":23, "symlinks":16, "logicalAliases":77,
        "namespaceTransitions":child["namespaceTransitions"],
        "symlinkTransitions":child["symlinkTransitions"], "fileTransitions":child["fileTransitions"],
        "freshObservedCacheBytes":50820, "separateObservedChangedFileBytes":8,
        "retainedTransitionPayloadBytes":CURRENT_TRANSITION_INPUT_BYTES,
        "newObservedPreloadAbsencePasses":2, "historicalPreloadAbsenceClaim":False,
        "configurationInventoryComplete":False, "causeAttributed":False,
        "originalRowsAndOriginalNineteenUnmodified":True,
        "requiresCurrentFull11AndPreloadAbsenceBeforeAndAfter":True,
        "currentObservationIsNotGNUOrRuntimeAcceptance":True}
    return {"summary":json.loads(canonical(summary)), "currentLedger":current}


CURRENT_REFRESH_CAPSULE_PIN = {"gitBlob":"ff0d597ce5009d4f0b20c46ba5b856295301dbcd","bytes":187990,"sha256":"b2ae60578f635ed087333ea5c3ee68daf511d8796054e4c36b9b9c758b47a263"}
CURRENT_REFRESH_ORIGINAL_PINS = {"namespace23-provider.json":{"gitBlob":"afe72e42a6120d2057ab82274d5d87dd86a213c5","bytes":12443,"sha256":"4877984436e8079b6ee339900541f1ab30acddc3979303055876c7583152b193"},"filelink66-provider.json":{"gitBlob":"d7e8a26db9078d75326814f30947320ba28d0b4e","bytes":5300,"sha256":"7a28e4f66e2a8fe37395dc87e0827d619faa16708ece5262b6570db06692f3f6"},"changed8-provider.json":{"gitBlob":"603f2e5e28cd756af68919bf7967975d53490633","bytes":3882,"sha256":"b02d77c31c226a1d9600965e43fa85f06de262d1bcf0c50f7ccee88e2760e299"},"namespace23-root-qualification.json":{"gitBlob":"413b5ff34c1cac164d7dce47bbcdf16b1043d16c","bytes":16719,"sha256":"eefe37e064d942e57fb8a2fd7a6dd11dd2803b4aef34c70772f3e106e17afcde"},"filelink66-root-qualification.json":{"gitBlob":"2d96dd3da2cc438776866d53fb71f08ccc4986f2","bytes":10164,"sha256":"7e3c18c7145d11586099c07f7cf6f66659469738a25676af0c0a91f7b9defb6e"},"changed8-root-qualification.json":{"gitBlob":"fb130458ce29f6627ee0ae11958a9aa8b846a917","bytes":5505,"sha256":"f430c0388375cf62a20082152f1605ca21f52309b50b21558cefe321b8c7a982"}}
CURRENT_REFRESH_RESULT_PINS = {"namespace23":{"gitBlob":"3b3de9c189904b1ee32820534a4a4928147dbec2","bytes":10520,"sha256":"1a02fe42e64cde93509e2b5e60b5e0f2c500330b21408f40009326704ccf6281"},"filelink66Wire":{"gitBlob":"604490636880e395d3be5aaa1c3ceb11cddbc654","bytes":4904,"sha256":"caf8dad582fe213f5751995e2d8a162e07cbc90f92a466a926d0124660de0464"},"filelink66":{"gitBlob":"b12895e4f7f90b441b023ac893a824e22ff62b4f","bytes":29942,"sha256":"268168b4a7e353ba414e507b72413d0ba4b6928cfc443ceae33de4f0fae4ba5d"},"changed8Wire":{"gitBlob":"73a97ad0fd61506239013ca70865ff2e8be8f822","bytes":3480,"sha256":"2a81d11dd858a25c9e7b8672f840a553fcda2289bf04837c1bfe88ad2d32453a"},"changed8":{"gitBlob":"499973e051368a0986bc8c4596543616c8656bb2","bytes":18485,"sha256":"ea3a5af13e2f545078396a4b896c532e8da8bb26d2602c0abf30e2fd1eaa11f9"}}
CURRENT_REFRESH_PROJECTION_PINS = {"namespace23":{"bytes":7505,"gitBlob":"5a68200411054d7d5958525d8e9770e424d15f3e","sha256":"c659e25f94a3854ac84f2f7543cc1f6d80137ed8926116b38df056f399487334"},"filelink66":{"bytes":23468,"gitBlob":"3a1e2cf603b3abf502d6f2abbef2bc81dca823f4","sha256":"723b507ddb5a009ff054dd94ec1bb4b744780a4d2fd18fcaef7592182826f3af"},"changed8":{"gitBlob":"b11b1eaf2f850f81e95c822d06137655784ca88e","bytes":8530,"sha256":"7839f0892f0d616dc80dd5f971f19ad35649936cab6cae65eb349bb044ba44c2"}}
CURRENT_REFRESH_CHANGES = {"namespaces":[{"path":"/mnt/development","indices":[8],"values":["2064","2","17917","1001","1002","20","4096","8","1795971443566254763","1795776906848091757","1795776906848091757"]},{"path":"/mnt/development/toolchains","indices":[8],"values":["2064","4718593","17917","1001","1002","4","4096","8","1795971446320270994","1795391244183714286","1795391244183714286"]},{"path":"/mnt/development/toolchains/go1.27.4","indices":[8],"values":["2064","4718595","17917","1001","1002","3","4096","8","1795971446323271012","1795390904753709904","1795390909220736411"]},{"path":"/mnt/development/toolchains/go1.27.4/go","indices":[8],"values":["2064","4718596","17917","1001","1002","10","4096","8","1795971446324271017","1793651780000000000","1795390909220736411"]},{"path":"/mnt/development/toolchains/go1.27.4/go/src","indices":[8],"values":["2064","4718725","17917","1001","1002","58","4096","8","1795971446330271053","1793651780000000000","1795390909218736399"]},{"path":"/mnt/development/toolchains/go1.27.4/go/src/net","indices":[8],"values":["2064","4728887","17917","1001","1002","11","12288","24","1795971446593272603","1793651780000000000","1795390909132735889"]},{"path":"/mnt/development/toolchains/go1.27.4/go/src/runtime","indices":[8],"values":["2064","4729733","17917","1001","1002","14","28672","64","1795971446619272756","1793651780000000000","1795390909128735865"]},{"path":"/mnt/development/toolchains/go1.27.4/go/src/runtime/cgo","indices":[8],"values":["2064","4729787","17917","1001","1002","2","4096","8","1795971446651272945","1793651780000000000","1795390909128735865"]}],"files":[{"path":"/usr/bin/aarch64-linux-gnu-ld.bfd","indices":[8],"values":["2049","27339","33261","0","0","1","1710520","3352","1795973490697168121","1795561426000000000","1795761442344644166"]},{"path":"/usr/lib/aarch64-linux-gnu/libbfd-2.42-system.so","indices":[8],"values":["2049","27650","33188","0","0","1","1648264","3232","1795973490701168144","1795561426000000000","1795761442497645034"]},{"path":"/usr/lib/aarch64-linux-gnu/libctf.so.0.0.0","indices":[8],"values":["2049","27306","33188","0","0","1","265360","520","1795973490711168203","1795561426000000000","1795761441794641048"]},{"path":"/usr/lib/aarch64-linux-gnu/libsframe.so.1.0.0","indices":[8],"values":["2049","29799","33188","0","0","1","67752","136","1795973490736168349","1795561426000000000","1795761442808646797"]}],"symlinks":[{"path":"/usr/bin/aarch64-linux-gnu-ld","indices":[8],"values":["2049","27640","41471","0","0","1","24","0","1795973490664167928","1795561426000000000","1795761442347644183"]},{"path":"/usr/bin/ld","indices":[8],"values":["2049","28933","41471","0","0","1","20","0","1795973490664167928","1795561426000000000","1795761442597645601"]},{"path":"/usr/lib/aarch64-linux-gnu/libctf.so.0","indices":[8],"values":["2049","27307","41471","0","0","1","15","0","1795973490710168197","1795561426000000000","1795761441794641048"]},{"path":"/usr/lib/aarch64-linux-gnu/libsframe.so.1","indices":[8],"values":["2049","29800","41471","0","0","1","18","0","1795973490716500634","1795561426000000000","1795761442808646797"]}]}
CURRENT_REFRESH_FILE_BYTES = 3691896
CURRENT_REFRESH_TARGET_BYTES = 77
CURRENT_REFRESH_INPUT_BYTES = CURRENT_REFRESH_FILE_BYTES + CURRENT_REFRESH_TARGET_BYTES

def refresh_original_result(original, wire_pin, decoded_pin=None):
    """Read one exact received original provider; perform no host action."""
    require(set(original) == {"ok", "interpreter", "sudo", "cwd", "cleanup",
                "command", "output", "duration", "returncode"}
            and original["ok"] is True and original["returncode"] == 0
            and original["interpreter"] == "python3" and original["sudo"] is False
            and original["cleanup"] is True and original["cwd"] == "/mnt/development/projects"
            and type(original["output"]) is str and 0 <= original["duration"] <= 15
            and original["command"][:3] == ["python3", "-c",
                "import runpy, sys; sys.argv = sys.argv[1:]; runpy.run_path(sys.argv[0], run_name='__main__')"]
            and len(original["command"]) == 4,
            "one genuine successful synchronous provider, without invented timeout fields")
    wire = original["output"].encode("utf-8")
    exact_raw_pin(wire, wire_pin)
    if decoded_pin is None:
        require(len(wire) <= 32768, "fixed namespace diagnostic output bound")
        result = json.loads(wire)
        require(wire == canonical(result), "exact namespace original canonical JSON without LF")
        return result
    require(len(wire) <= 32769, "original complete bounded compressed frame")
    frame = json.loads(wire)
    require(set(frame) == {"body", "rawBytes", "rawSHA256", "gzipBytes"}
            and type(frame["body"]) is str
            and type(frame["rawBytes"]) is int and 0 < frame["rawBytes"] <= 65536
            and type(frame["gzipBytes"]) is int and 18 <= frame["gzipBytes"] <= 32768,
            "four-key closed gzip frame under unchanged original caps")
    compressed = base64.b64decode(frame["body"], validate=True)
    require(len(compressed) == frame["gzipBytes"]
            and base64.b64encode(compressed).decode("ascii") == frame["body"]
            and compressed[:10] == bytes((31,139,8,0,0,0,0,0,2,255)),
            "whole canonical gzip encoding with fixed original header")
    decoder = zlib.decompressobj(31)
    raw = decoder.decompress(compressed, 65537)
    require(decoder.eof and not decoder.unused_data and not decoder.unconsumed_tail
            and len(raw) <= 65536, "one bounded complete gzip member")
    raw += decoder.flush(65537-len(raw))
    require(len(raw) == frame["rawBytes"]
            and hashlib.sha256(raw).hexdigest() == frame["rawSHA256"]
            and struct.unpack("<II", compressed[-8:]) ==
                (zlib.crc32(raw) & 0xffffffff, len(raw)),
            "whole decoded byte count, SHA, gzip CRC and ISIZE")
    exact_raw_pin(raw, decoded_pin)
    result = json.loads(raw)
    require(raw == canonical(result), "exact decoded original canonical JSON without LF")
    return result


def refresh_observation_limits(value, passes, operations, peak):
    """Qualify observed bounds and closure, not future runtime permission."""
    require(value["completedPasses"] == passes
            and value["peakOwnedDescriptors"] == peak
            and value["allOwnedDescriptorsClosed"] is True
            and value["descriptorCustody"] == {"allClosed":True, "closeErrors":[],
                "ownedDescriptors":0, "ownedScanners":0, "uncertainDescriptors":[],
                "uncertainScannerClose":False}
            and value["alarmRestorationErrors"] == []
            and 0 <= value["seconds"] < 10
            and value["originalExpectedMetadataUnmodified"] is True
            and value["runtimeOrReuseAcceptance"] is False
            and value["causeAttributed"] is False
            and all(value[k] == 0 for k in ("GNUCommands", "children",
                "directoryNamesEnumerated", "networkOperations", "originalNineteenReplayed",
                "targetWrites", "xattrReads")),
            "original complete bounds, no uncertain custody and zero GNU/target actions")
    operation_key = "namedOpenStatReadOperations" if passes == 3 else "namedOpenStatOperations"
    require(value[operation_key] == operations <= 8192, "exact finite observed operations")
    ceilings = {"AS":(67108864,67108864), "CPU":(2,3), "NOFILE":(32,32),
                "FSIZE":(0,0), "CORE":(0,0)}
    rows = value["appliedResourceLimits"]
    require(type(rows) is list and len(rows) == len(ceilings)
            and [r["name"] for r in rows] == list(ceilings),
            "all five original non-raising resource limit readbacks")
    for row in rows:
        require(set(row) == {"name", "before", "requested", "applied",
                             "softCeiling", "hardCeiling"}
                and row["softCeiling"] == ceilings[row["name"]][0]
                and row["hardCeiling"] == ceilings[row["name"]][1],
                "exact original limit declaration")
        before = row["before"]
        require(type(before) is list and len(before) == 2
                and all(type(v) is str and (v == "-1" or
                    v.isdecimal() and v == str(int(v))) for v in before),
                "canonical finite or infinite inherited limits")
        wanted = [str(c if v == "-1" else min(int(v), c))
                  for v,c in zip(before,ceilings[row["name"]])]
        require(row["requested"] == row["applied"] == wanted
                and int(wanted[0]) <= int(wanted[1]),
                "actual strict inherited minima, never a raised limit")


def qualify_current_refresh(raw, retained):
    """Join explicit later metadata/changed bytes without rewriting either old qualifier."""
    exact_raw_pin(raw, CURRENT_REFRESH_CAPSULE_PIN)
    capsule = json.loads(raw)
    require(set(capsule) == {"schema", "status", "priorTransition", "originals"}
            and capsule["schema"] == "pinkha-journal68-gnu-current-refresh-capsule-v1"
            and capsule["status"] ==
                "SEALED_ORIGINAL_23_66_CHANGED8_CURRENT_OBSERVATIONS_NOT_RUNTIME_ACCEPTANCE"
            and type(capsule["priorTransition"]) is dict
            and set(capsule["originals"]) == set(CURRENT_REFRESH_ORIGINAL_PINS),
            "separate exact current-refresh capsule with preserved prior authority")
    prior_raw = json.dumps(capsule["priorTransition"], separators=(",", ":"),
                           ensure_ascii=True, allow_nan=False).encode("ascii") + b"\n"
    exact_raw_pin(prior_raw, CURRENT_TRANSITION_CAPSULE_PIN)
    prior = qualify_current_transition(prior_raw, retained)
    previous = prior["currentLedger"]
    prior_hash = hashlib.sha256(canonical(previous)).hexdigest()
    require(prior_hash == prior["summary"]["currentLedgerSHA256"],
            "unmodified prior qualifier and complete previous current projection")
    originals = {}
    for name,pin in CURRENT_REFRESH_ORIGINAL_PINS.items():
        member = capsule["originals"][name]
        require(set(member) == {"gitBlob", "bytes", "sha256", "utf8"}
                and all(member[k] == v for k,v in pin.items())
                and type(member["utf8"]) is str, "whole pinned original refresh member")
        member_raw = member["utf8"].encode("utf-8")
        exact_raw_pin(member_raw,pin)
        originals[name] = json.loads(member_raw)
    pins = CURRENT_REFRESH_RESULT_PINS
    ns = refresh_original_result(originals["namespace23-provider.json"], pins["namespace23"])
    leaves = refresh_original_result(originals["filelink66-provider.json"],
                                     pins["filelink66Wire"], pins["filelink66"])
    witness = refresh_original_result(originals["changed8-provider.json"],
                                      pins["changed8Wire"], pins["changed8"])
    require(ns["schema"] == "pinkha-gnu6-current23-namespace-diagnostic-v1"
            and ns["status"] == "EXACT23_METADATA_OBSERVED_NO_REUSE_GRANT"
            and ns["expectedProjectionPin"] == CURRENT_REFRESH_PROJECTION_PINS["namespace23"]
            and ns["changedNamespaceCount"] == 8 and ns["payloadBytesRead"] == 0,
            "genuine two-pass exact23 metadata observation")
    refresh_observation_limits(ns,2,1236,9)
    require(leaves["schema"] == "pinkha-gnu6-current66-file-link-diagnostic-v1"
            and leaves["status"] == "EXACT66_METADATA_OBSERVED_NO_REUSE_GRANT"
            and leaves["expectedProjectionPin"] == CURRENT_REFRESH_PROJECTION_PINS["filelink66"]
            and leaves["completeResultRetained"] is True
            and leaves["changedFileCount"] == leaves["changedSymlinkCount"] == 4
            and leaves["payloadBytesRead"] == leaves["readlinkOperations"] == 0,
            "genuine two-pass exact66 metadata, not a target/content witness")
    refresh_observation_limits(leaves,2,5184,10)
    require(witness["schema"] == "pinkha-gnu7-fixed-changed-filelink8-byte-witness-v1"
            and witness["status"] == "EXACT_CHANGED4_FILES4_TARGETS_VERIFIED_NO_GNU_REUSE_GRANT"
            and witness["expectedProjectionPin"] == CURRENT_REFRESH_PROJECTION_PINS["changed8"]
            and witness["completeResultRetained"] is True
            and witness["payloadBytesRead"] == CURRENT_REFRESH_FILE_BYTES
            and witness["payloadRequestedBytes"] == CURRENT_REFRESH_FILE_BYTES+4
            and witness["targetBytesRead"] == CURRENT_REFRESH_TARGET_BYTES
            and witness["readCalls"] == 64 and witness["readlinkOperations"] == 4
            and witness["unchangedPayloadBytesRead"] == 0,
            "only the four changed whole files and four exact raw link targets")
    refresh_observation_limits(witness,3,782,6)
    current = json.loads(canonical(previous))
    current["schema"] = "pinkha-journal68-gnu-exact-refreshed-ledger-projection-v1"
    seen, changed_rows = {}, {}
    for kind,count,diagnostic in (("namespaces",23,ns["rows"]),
                                  ("files",50,[r for r in leaves["rows"] if r["kind"] == "file"]),
                                  ("symlinks",16,[r for r in leaves["rows"] if r["kind"] == "symlink"])):
        oldmap = {r["path"]:r for r in previous[kind]}
        require(len(oldmap) == len(diagnostic) == count
                and [r["path"] for r in diagnostic] == sorted(oldmap),
                "all and only the fixed complete prior/current paths")
        wanted = {r["path"]:r for r in CURRENT_REFRESH_CHANGES[kind]}
        seen[kind], changed_rows[kind] = set(), []
        result = []
        for row in diagnostic:
            keys = {"path", "originalFull11", "currentFull11", "changedIndices",
                    "currentDiscoveryOpenFinalExact", "secondPassFull11Exact"}
            if kind != "namespaces":
                keys.add("kind")
            require(set(row) == keys
                    and row["currentDiscoveryOpenFinalExact"] is True
                    and row["secondPassFull11Exact"] is True,
                    "complete exact before/open/name/final and second-pass witness")
            old = oldmap[row["path"]]
            before, after = metadata_shape(row["originalFull11"]), metadata_shape(row["currentFull11"])
            changes = [i for i in range(11) if before[i] != after[i]]
            require(before == old["metadata11"] and row["changedIndices"] == changes,
                    "full prior identity and exact measured current difference")
            if changes:
                fixed = wanted.get(row["path"])
                require(fixed is not None and changes == fixed["indices"] == [8]
                        and after == fixed["values"],
                        "only the explicitly observed path-specific atime value")
                seen[kind].add(row["path"])
                changed_rows[kind].append(json.loads(canonical(row)))
            else:
                require(after == before, "all other eleven fields remain exact")
            projected = json.loads(canonical(old))
            projected["metadata11"] = list(after)
            if kind == "files":
                require(row["kind"] == "file" and stat.S_ISREG(int(after[2])),
                        "same physical regular-file type")
                projected["currentMetadataObservationPin"] = dict(pins["filelink66"])
            elif kind == "symlinks":
                require(row["kind"] == "symlink" and stat.S_ISLNK(int(after[2])),
                        "same physical symlink inode type")
            else:
                require(stat.S_ISDIR(int(after[2])), "same physical namespace type")
            result.append(projected)
        require(seen[kind] == set(wanted), "all and only the pinned finite refresh changes")
        current[kind] = result
    require(len(leaves["rows"]) == 66
            and [r["path"] for r in leaves["rows"]] ==
                [r["path"] for r in current["files"]]+[r["path"] for r in current["symlinks"]],
            "complete unique sorted-file-then-sorted-link union")
    oldfiles = {r["path"]:r for r in previous["files"]}
    oldlinks = {r["path"]:r for r in previous["symlinks"]}
    newfiles = {r["path"]:r for r in current["files"]}
    newlinks = {r["path"]:r for r in current["symlinks"]}
    newns = {r["path"]:r["metadata11"] for r in current["namespaces"]}
    expected_witness_paths = sorted(seen["files"]) + sorted(seen["symlinks"])
    require([r["path"] for r in witness["rows"]] == expected_witness_paths,
            "exactly the eight changed leaves have separate current byte/target witnesses")
    hashes, targets = [], []
    for row in witness["rows"]:
        require(set(row) == {"path", "kind", "originalFull11", "currentFull11",
                "initialFull11Exact", "finalFull11Exact", "freshWholeHash", "freshTarget"}
                and row["initialFull11Exact"] is True and row["finalFull11Exact"] is True,
                "complete changed-leaf observation and final exact current identity")
        path = row["path"]
        if path in seen["files"]:
            before, after = oldfiles[path], newfiles[path]
            value = row["freshWholeHash"]
            require(row["kind"] == "file" and row["freshTarget"] is None
                    and value == {"path":path, "bytes":before["bytes"], "sha256":before["sha256"],
                        "beforeFull11":after["metadata11"], "openedFull11":after["metadata11"],
                        "namedFull11":after["metadata11"], "afterFull11":after["metadata11"],
                        "namedAfterFull11":after["metadata11"], "requestedNoAtime":True,
                        "observedNoAtime":True, "wholeOriginalBytesAndHashExact":True,
                        "allCurrentFull11Exact":True},
                    "whole fixed original file bytes and all current NOATIME identities")
            hashes.append(value)
        else:
            before, after = oldlinks[path], newlinks[path]
            target = base64.b64decode(before["targetBase64"],validate=True)
            value = row["freshTarget"]
            require(row["kind"] == "symlink" and row["freshWholeHash"] is None
                    and value == {"path":path, "targetBase64":before["targetBase64"],
                        "targetBytes":len(target), "targetSHA256":hashlib.sha256(target).hexdigest(),
                        "beforeFull11":after["metadata11"], "afterFull11":after["metadata11"],
                        "namedAfterFull11":after["metadata11"], "wholeOriginalTargetExact":True,
                        "allCurrentFull11Exact":True},
                    "whole fixed original raw target and exact current symlink identity")
            targets.append(value)
        require(row["originalFull11"] == before["metadata11"]
                and row["currentFull11"] == after["metadata11"],
                "byte/target observations bind the same old-to-current transition")
    require(witness["wholeHashObservations"] == hashes and len(hashes) == 4
            and sum(r["bytes"] for r in hashes) == CURRENT_REFRESH_FILE_BYTES
            and witness["linkTargetObservations"] == targets and len(targets) == 4
            and sum(r["targetBytes"] for r in targets) == CURRENT_REFRESH_TARGET_BYTES
            and witness["ancestorRows"] == [{"path":p, "currentFull11":newns[p]}
                for p in ("/","/usr","/usr/bin","/usr/lib","/usr/lib/aarch64-linux-gnu")],
            "all changed content observations and the five current physical ancestors")
    nsq = originals["namespace23-root-qualification.json"]
    leafq = originals["filelink66-root-qualification.json"]
    witnessq = originals["changed8-root-qualification.json"]
    require(nsq["schema"] == "pinkha-gnu6-current23-original-diagnostic-root-qualification-v1"
            and nsq["status"] == "EXACT23_TWO_PASS_METADATA_OBSERVED_NOT_REUSE_ACCEPTANCE"
            and nsq["originalProvider"] == CURRENT_REFRESH_ORIGINAL_PINS["namespace23-provider.json"]
            and nsq["completeOriginalStdout"] == pins["namespace23"]
            and nsq["allCurrentRows"] == current["namespaces"]
            and nsq["exactChangedRows"] == changed_rows["namespaces"]
            and nsq["appliedResourceLimits"] == ns["appliedResourceLimits"]
            and nsq["alarmRestorationErrors"] == [],
            "Root's distinct namespace original and complete current projection join")
    require(leafq["schema"] == "pinkha-gnu6-current66-root-original-qualification-v1"
            and leafq["status"] == "QUALIFIED_CURRENT_METADATA_ONLY"
            and leafq["projection"] == CURRENT_REFRESH_PROJECTION_PINS["filelink66"]
            and leafq["allOriginalExpectedMetadataJoins"] is True
            and leafq["runtimeOrReuseAcceptance"] is False
            and leafq["changedRows"] == changed_rows["files"]+changed_rows["symlinks"]
            and leafq["originals"] == [
                dict(CURRENT_REFRESH_ORIGINAL_PINS["filelink66-provider.json"],name="provider.original.json"),
                dict(pins["filelink66Wire"],name="stdout.original.json"),
                dict(pins["filelink66"],name="decoded.original.json")],
            "Root's separate complete66 metadata original, without a content assertion")
    require(witnessq["schema"] == "pinkha-gnu7-changed-four-file-four-link-root-actual-qualification-v1"
            and witnessq["status"] == "EXACT_CURRENT_CHANGED_BYTES_AND_TARGETS_VERIFIED_NO_RUNTIME_REUSE_GRANT"
            and witnessq["packet"] == CURRENT_REFRESH_PROJECTION_PINS["changed8"]
            and witnessq["originals"] == [
                dict(CURRENT_REFRESH_ORIGINAL_PINS["changed8-provider.json"],name="witness-provider-original.json"),
                dict(pins["changed8Wire"],name="witness-stdout-frame-original.json"),
                dict(pins["changed8"],name="witness-decoded-original.json")]
            and witnessq["observed"]["payloadBytesRead"] == CURRENT_REFRESH_FILE_BYTES
            and witnessq["observed"]["targetBytesRead"] == CURRENT_REFRESH_TARGET_BYTES
            and witnessq["observed"]["descriptorCustody"] == witness["descriptorCustody"]
            and witnessq["observed"]["appliedResourceLimits"] == witness["appliedResourceLimits"]
            and witnessq["scope"]["runtimeOrReuseAcceptance"] is False,
            "Root's separate successful changed-byte originals and exact current custody")
    require(current["logicalAliases"] == previous["logicalAliases"]
            and len(current["logicalAliases"]) == 77
            and hashlib.sha256(canonical(previous)).hexdigest() == prior_hash,
            "all77 mappings and complete previous current ledger remain unmodified")
    summary = {"schema":"pinkha-journal68-gnu-current-refresh-qualification-v1",
        "capsule":dict(CURRENT_REFRESH_CAPSULE_PIN),
        "priorTransitionCapsule":dict(CURRENT_TRANSITION_CAPSULE_PIN),
        "priorTransitionQualification":json.loads(canonical(prior["summary"])),
        "priorCurrentLedgerSHA256":prior_hash,
        "currentLedgerSHA256":hashlib.sha256(canonical(current)).hexdigest(),
        "originalMembers":json.loads(canonical(CURRENT_REFRESH_ORIGINAL_PINS)),
        "resultPins":json.loads(canonical(CURRENT_REFRESH_RESULT_PINS)),
        "files":50, "namespaces":23, "symlinks":16, "logicalAliases":77,
        "namespaceTransitions":changed_rows["namespaces"],
        "fileTransitions":changed_rows["files"], "symlinkTransitions":changed_rows["symlinks"],
        "retainedRefreshFileBytes":CURRENT_REFRESH_FILE_BYTES,
        "retainedRefreshTargetBytes":CURRENT_REFRESH_TARGET_BYTES,
        "retainedRefreshPayloadBytes":CURRENT_REFRESH_INPUT_BYTES,
        "priorQualifiersAndOriginal19Unmodified":True,
        "unchangedPayloadsAndTargetsNotRead":True, "historicalRowsRewritten":False,
        "causeAttributed":False, "configurationInventoryComplete":False,
        "requiresFreshAllCurrentFull11AliasAndPreloadChecks":True,
        "currentObservationIsNotGNUOrRuntimeAcceptance":True}
    return {"summary":json.loads(canonical(summary)), "priorTransition":prior,
            "currentLedger":current}

ADDITIONAL_REFRESH_CAPSULE_PIN = {"gitBlob":"4d10ca447cd11da9a78801a406de9db1c8621ac8","bytes":152191,"sha256":"059d91ff44566a29512915bb4305905475a544d4bbda8a033424b8626bad062e"}
ADDITIONAL_REFRESH_PRIOR_GZIP_PIN = {"bytes":62706,"sha256":"5d5b3a12509b519ec6f1c8713abfa7bee0639bd41a05f35d9bafb71387156417","gitBlob":"8ebdd87145f22e392e355152f1817d71720ded94"}
ADDITIONAL_REFRESH_ORIGINAL_PINS = {"namespace23-provider.json":{"gitBlob":"c080bccdcce392f1031a09728da6f42a3a49ad09","bytes":12443,"sha256":"6b3767a729b088ab62e0d9344fce000e98956fb41765e38e1f23920d443d0b46"},"filelink66-provider.json":{"gitBlob":"8e8d17239a3b0868407faba3a1f99586cfb2f2db","bytes":5396,"sha256":"4befe0ec1e320a8ce2227fa5be68e5cb91debc5f47acda8ebfb01146789cad5b"},"changed13-provider.json":{"gitBlob":"d677eb0981f83dac484255fe1d5dd33d67236f59","bytes":5110,"sha256":"98832b11c64b89ff3e3e43867e468272e1d587d7716d17dcd817861c4fcf2775"},"namespace23-root-qualification.json":{"gitBlob":"acc1bf2c6cba7f5e5b1c15cd64b612595efbcdcf","bytes":12452,"sha256":"a8cfb7ad02d786ec87cb6ef2e2b2ba940c5c4a973d526d6b24c3688905bf09af"},"filelink66-root-qualification.json":{"gitBlob":"35b09a5eaae3e47632e39d4d9c5a5b64d92770b4","bytes":8415,"sha256":"c3b4be263806f415236a3c678d1dd2257b61d6eb3db83b3b0b2ba7672556fe3c"},"changed13-root-qualification.json":{"gitBlob":"3a32e58709f080483fc3fc905c54f5df1c811ba7","bytes":15557,"sha256":"4ba8431e53b566263152574b6595caf555ff0eab6c6eaf10a1119e6d4b1700b8"}}
ADDITIONAL_REFRESH_RESULT_PINS = {"namespace23":{"gitBlob":"03948d5f1457c9c8fe3497d5bd25550ed792a616","bytes":10512,"sha256":"cb80ccc91b70d904b2b800238ed8d0650d7f7cab77048357921c67edee481eb0"},"filelink66Wire":{"gitBlob":"d85ea9353c7c488500a4a78a4ad95168b5ed266a","bytes":4992,"sha256":"c2b3cdcbb4d9ca11d8d0fea03fc8cf053b02e5487b1e40b945fe335f6d3f5914"},"filelink66":{"gitBlob":"67eb269af75fee24ba09d31f3b6a0f7443c0d413","bytes":29946,"sha256":"9ad76b4b19891a9aefdb09595f356026e61536f47c44382fc95bfbd9d3a3eef9"},"changed13Wire":{"gitBlob":"a8d97ef17e6c9c36885ee05fcb6b65bc0a8b77e2","bytes":4708,"sha256":"dad548a82bd137400375f92cf0d76f4ce24e810c07e0623a7f388c36e3c2a0f9"},"changed13":{"gitBlob":"3d242b4203ce374c4d697cff1fc2d29f435b3038","bytes":30314,"sha256":"63b58c8f7124e156e1afed002b498494608f9cc482077b80e0afdffa28c3ac49"}}
ADDITIONAL_REFRESH_PROJECTION_PINS = {"namespace23":{"gitBlob":"3832566423b46798914c59c5e5034cdea204c6da","bytes":7934,"sha256":"1faf500d8577e8c2512c8ad1ac337c96a5da4be1b9c09efb5112026605000e7e"},"filelink66":{"gitBlob":"120abe4f28e442c473e12eccb7d58125c3b81920","bytes":24543,"sha256":"efd85a83cf2cdd3c11895041eaccdeb0991785f35f5d1a0f243ab5daefd13b4b"},"changed13":{"gitBlob":"7d143da05466dc2a2cf1a02038de13cc12af8553","bytes":13109,"sha256":"ddd8636175748e1b71e894f0bc3dfcdd42fcb3d9f5e73dcffb01fc9dc62eb2b5"}}
ADDITIONAL_REFRESH_CHANGES = {"namespaces":[],"files":[{"path":"/usr/bin/aarch64-linux-gnu-as","indices":[8],"values":["2049","27328","33261","0","0","1","464304","912","1795990780556007853","1795561426000000000","1795761442343644161"]},{"path":"/usr/bin/python3.12","indices":[8],"values":["2049","8118","33261","0","0","1","7845048","15328","1795990999451293676","1788171506000000000","1789108964073667889"]},{"path":"/usr/lib/aarch64-linux-gnu/libisl.so.23.3.0","indices":[8],"values":["2049","102267","33188","0","0","1","2104984","4112","1795990780388006866","1727872850000000000","1795391110372926177"]},{"path":"/usr/lib/aarch64-linux-gnu/libmpc.so.3.3.1","indices":[8],"values":["2049","102274","33188","0","0","1","134232","264","1795990780394006901","1727872851000000000","1795391110466926732"]},{"path":"/usr/lib/aarch64-linux-gnu/libopcodes-2.42-system.so","indices":[8],"values":["2049","27653","33188","0","0","1","1381392","2712","1795990780561007882","1795561426000000000","1795761442497645034"]},{"path":"/usr/lib/aarch64-linux-gnu/libseccomp.so.2.5.5","indices":[8],"values":["2049","5157","33188","0","0","1","133296","264","1795990624669092276","1723170801000000000","1787399920938170025"]},{"path":"/usr/lib/aarch64-linux-gnu/libzstd.so.1.5.5","indices":[8],"values":["2049","4882","33188","0","0","1","657432","1288","1795989885364744326","1723170802000000000","1787399920898168656"]},{"path":"/usr/libexec/gcc/aarch64-linux-gnu/13/cc1","indices":[8],"values":["2049","533225","33261","0","0","1","26761448","52280","1795990780379006813","1766091591000000000","1795391110832928891"]},{"path":"/usr/libexec/gcc/aarch64-linux-gnu/13/collect2","indices":[8],"values":["2049","533343","33261","0","0","1","331800","656","1795990781571013815","1766091591000000000","1795391112788940428"]}],"symlinks":[{"path":"/bin","indices":[8],"values":["2049","12","41471","0","0","1","7","0","1795989864082619060","1713791283000000000","1787399920529156026"]},{"path":"/lib","indices":[8],"values":["2049","1665","41471","0","0","1","7","0","1795989802797258286","1713791283000000000","1787399920624159277"]},{"path":"/usr/bin/as","indices":[8],"values":["2049","27693","41471","0","0","1","20","0","1795990780555007847","1795561426000000000","1795761442597645601"]},{"path":"/usr/lib/aarch64-linux-gnu/libzstd.so.1","indices":[8],"values":["2049","4888","41471","0","0","1","16","0","1795989885364744326","1723170802000000000","1787399920899168690"]}]}
ADDITIONAL_REFRESH_FILE_BYTES = 39813936
ADDITIONAL_REFRESH_TARGET_BYTES = 50
ADDITIONAL_REFRESH_INPUT_BYTES = 39813986
ADDITIONAL_REFRESH_ANCESTORS = ["/","/usr","/usr/bin","/usr/lib","/usr/lib/aarch64-linux-gnu","/usr/libexec","/usr/libexec/gcc","/usr/libexec/gcc/aarch64-linux-gnu","/usr/libexec/gcc/aarch64-linux-gnu/13"]
ADDITIONAL_REFRESH_PRIOR_LEDGER_SHA256 = "1c53c44ac9d0fce241c3dec49e44244bef4e8a312fb59d8ee33375171a17744a"
ADDITIONAL_REFRESH_LEDGER_SHA256 = "d347ce6e7d5642fda418acaeb1fa59afaa8288b9fd55bb797d9e22cb553928f2"


def additional_refresh_prior_bytes(member):
    """Decode only the exact old installer member; never normalize its original raw bytes."""
    require(type(member) is dict and set(member) ==
                {"encoding","rawPin","gzipBytes","gzipSHA256","gzipBase64"}
            and member["encoding"] == "gzip-base64-fixed"
            and member["rawPin"] == CURRENT_REFRESH_CAPSULE_PIN
            and member["gzipBytes"] == ADDITIONAL_REFRESH_PRIOR_GZIP_PIN["bytes"]
            and member["gzipSHA256"] == ADDITIONAL_REFRESH_PRIOR_GZIP_PIN["sha256"]
            and type(member["gzipBase64"]) is str
            and len(member["gzipBase64"]) == 4*((member["gzipBytes"]+2)//3)
            and 18 <= member["gzipBytes"] <= CURRENT_REFRESH_CAPSULE_PIN["bytes"] <= 262144,
            "closed fixed compressed prior-capsule member under unchanged raw individual cap")
    packed = base64.b64decode(member["gzipBase64"],validate=True)
    exact_raw_pin(packed,ADDITIONAL_REFRESH_PRIOR_GZIP_PIN)
    require(base64.b64encode(packed).decode("ascii") == member["gzipBase64"]
            and packed[:10] == bytes((31,139,8,0,0,0,0,0,0,255)),
            "exact old installer compressed bytes and canonical fixed gzip representation")
    maximum = CURRENT_REFRESH_CAPSULE_PIN["bytes"]
    decoder = zlib.decompressobj(31)
    raw = decoder.decompress(packed,maximum+1)
    require(decoder.eof and not decoder.unused_data and not decoder.unconsumed_tail
            and len(raw) <= maximum, "one complete bounded prior-capsule gzip member")
    raw += decoder.flush(maximum+1-len(raw))
    require(len(raw) == maximum
            and struct.unpack("<II",packed[-8:]) == (zlib.crc32(raw)&0xffffffff,len(raw)),
            "old prior capsule exact gzip CRC/ISIZE and whole decompressed bytes")
    exact_raw_pin(raw,CURRENT_REFRESH_CAPSULE_PIN)
    return raw


def qualify_additional_refresh(raw, retained):
    """Retain the whole prior refresh and add only the genuine thirteen-leaf successor."""
    exact_raw_pin(raw, ADDITIONAL_REFRESH_CAPSULE_PIN)
    require(len(raw) <= 262144, "unchanged individual raw capsule limit")
    capsule = json.loads(raw)
    require(raw == canonical(capsule) + b"\n"
            and set(capsule) == {"schema", "status", "priorRefresh", "originals"}
            and capsule["schema"] == "pinkha-journal68-gnu-additional-refresh-capsule-v1"
            and capsule["status"] ==
                "SEALED_ORIGINAL_23_66_CHANGED13_ADDITIONAL_OBSERVATIONS_NOT_RUNTIME_ACCEPTANCE"
            and set(capsule["originals"]) == set(ADDITIONAL_REFRESH_ORIGINAL_PINS),
            "separate exact additional capsule, without relabeling the old changed-eight record")
    prior_raw = additional_refresh_prior_bytes(capsule["priorRefresh"])
    prior = qualify_current_refresh(prior_raw, retained)
    previous = prior["currentLedger"]
    prior_hash = hashlib.sha256(canonical(previous)).hexdigest()
    require(prior_hash == prior["summary"]["currentLedgerSHA256"]
            and prior_hash == ADDITIONAL_REFRESH_PRIOR_LEDGER_SHA256,
            "whole prior ff0d qualifier and complete prior refreshed projection stay exact")
    originals = {}
    for name,pin in ADDITIONAL_REFRESH_ORIGINAL_PINS.items():
        member = capsule["originals"][name]
        require(set(member) == {"gitBlob", "bytes", "sha256", "utf8"}
                and all(member[k] == v for k,v in pin.items())
                and type(member["utf8"]) is str, "whole pinned original refresh member")
        member_raw = member["utf8"].encode("utf-8")
        exact_raw_pin(member_raw,pin)
        originals[name] = json.loads(member_raw)
    pins = ADDITIONAL_REFRESH_RESULT_PINS
    ns = refresh_original_result(originals["namespace23-provider.json"], pins["namespace23"])
    leaves = refresh_original_result(originals["filelink66-provider.json"],
                                     pins["filelink66Wire"], pins["filelink66"])
    witness = refresh_original_result(originals["changed13-provider.json"],
                                      pins["changed13Wire"], pins["changed13"])
    require(ns["schema"] == "pinkha-gnu7-current23-namespace-diagnostic-v1"
            and ns["status"] == "EXACT23_METADATA_OBSERVED_NO_REUSE_GRANT"
            and ns["expectedProjectionPin"] == ADDITIONAL_REFRESH_PROJECTION_PINS["namespace23"]
            and ns["changedNamespaceCount"] == 0 and ns["payloadBytesRead"] == 0,
            "genuine two-pass exact23 metadata observation")
    refresh_observation_limits(ns,2,1236,9)
    require(leaves["schema"] == "pinkha-gnu7-current66-file-link-diagnostic-v1"
            and leaves["status"] == "EXACT66_METADATA_OBSERVED_NO_REUSE_GRANT"
            and leaves["expectedProjectionPin"] == ADDITIONAL_REFRESH_PROJECTION_PINS["filelink66"]
            and leaves["completeResultRetained"] is True
            and leaves["changedFileCount"] == 9 and leaves["changedSymlinkCount"] == 4
            and leaves["payloadBytesRead"] == leaves["readlinkOperations"] == 0,
            "genuine two-pass exact66 metadata, not a target/content witness")
    refresh_observation_limits(leaves,2,5184,10)
    require(witness["schema"] == "pinkha-gnu7-fixed-changed-filelink13-byte-witness-v1"
            and witness["status"] == "EXACT_CHANGED9_FILES4_TARGETS_VERIFIED_NO_GNU_REUSE_GRANT"
            and witness["expectedProjectionPin"] == ADDITIONAL_REFRESH_PROJECTION_PINS["changed13"]
            and witness["completeResultRetained"] is True
            and witness["payloadBytesRead"] == ADDITIONAL_REFRESH_FILE_BYTES
            and witness["payloadRequestedBytes"] == ADDITIONAL_REFRESH_FILE_BYTES+9
            and witness["targetBytesRead"] == ADDITIONAL_REFRESH_TARGET_BYTES
            and witness["readCalls"] == 624 and witness["readlinkOperations"] == 4
            and witness["unchangedPayloadBytesRead"] == 0,
            "only the nine changed whole files and four exact raw link targets")
    refresh_observation_limits(witness,3,1796,8)
    current = json.loads(canonical(previous))
    current["schema"] = "pinkha-journal68-gnu-exact-additional-refreshed-ledger-projection-v1"
    seen, changed_rows = {}, {}
    for kind,count,diagnostic in (("namespaces",23,ns["rows"]),
                                  ("files",50,[r for r in leaves["rows"] if r["kind"] == "file"]),
                                  ("symlinks",16,[r for r in leaves["rows"] if r["kind"] == "symlink"])):
        oldmap = {r["path"]:r for r in previous[kind]}
        require(len(oldmap) == len(diagnostic) == count
                and [r["path"] for r in diagnostic] == sorted(oldmap),
                "all and only the fixed complete prior/current paths")
        wanted = {r["path"]:r for r in ADDITIONAL_REFRESH_CHANGES[kind]}
        seen[kind], changed_rows[kind] = set(), []
        result = []
        for row in diagnostic:
            keys = {"path", "originalFull11", "currentFull11", "changedIndices",
                    "currentDiscoveryOpenFinalExact", "secondPassFull11Exact"}
            if kind != "namespaces":
                keys.add("kind")
            require(set(row) == keys
                    and row["currentDiscoveryOpenFinalExact"] is True
                    and row["secondPassFull11Exact"] is True,
                    "complete exact before/open/name/final and second-pass witness")
            old = oldmap[row["path"]]
            before, after = metadata_shape(row["originalFull11"]), metadata_shape(row["currentFull11"])
            changes = [i for i in range(11) if before[i] != after[i]]
            require(before == old["metadata11"] and row["changedIndices"] == changes,
                    "full prior identity and exact measured current difference")
            if changes:
                fixed = wanted.get(row["path"])
                require(fixed is not None and changes == fixed["indices"] == [8]
                        and after == fixed["values"],
                        "only the explicitly observed path-specific atime value")
                seen[kind].add(row["path"])
                changed_rows[kind].append(json.loads(canonical(row)))
            else:
                require(after == before, "all other eleven fields remain exact")
            projected = json.loads(canonical(old))
            projected["metadata11"] = list(after)
            if kind == "files":
                require(row["kind"] == "file" and stat.S_ISREG(int(after[2])),
                        "same physical regular-file type")
                projected["currentMetadataObservationPin"] = dict(pins["filelink66"])
            elif kind == "symlinks":
                require(row["kind"] == "symlink" and stat.S_ISLNK(int(after[2])),
                        "same physical symlink inode type")
            else:
                require(stat.S_ISDIR(int(after[2])), "same physical namespace type")
            result.append(projected)
        require(seen[kind] == set(wanted), "all and only the pinned finite refresh changes")
        current[kind] = result
    require(len(leaves["rows"]) == 66
            and [r["path"] for r in leaves["rows"]] ==
                [r["path"] for r in current["files"]]+[r["path"] for r in current["symlinks"]],
            "complete unique sorted-file-then-sorted-link union")
    oldfiles = {r["path"]:r for r in previous["files"]}
    oldlinks = {r["path"]:r for r in previous["symlinks"]}
    newfiles = {r["path"]:r for r in current["files"]}
    newlinks = {r["path"]:r for r in current["symlinks"]}
    newns = {r["path"]:r["metadata11"] for r in current["namespaces"]}
    expected_witness_paths = sorted(seen["files"]) + sorted(seen["symlinks"])
    require([r["path"] for r in witness["rows"]] == expected_witness_paths,
            "exactly the thirteen changed leaves have separate current byte/target witnesses")
    hashes, targets = [], []
    for row in witness["rows"]:
        require(set(row) == {"path", "kind", "originalFull11", "currentFull11",
                "initialFull11Exact", "finalFull11Exact", "freshWholeHash", "freshTarget"}
                and row["initialFull11Exact"] is True and row["finalFull11Exact"] is True,
                "complete changed-leaf observation and final exact current identity")
        path = row["path"]
        if path in seen["files"]:
            before, after = oldfiles[path], newfiles[path]
            value = row["freshWholeHash"]
            require(row["kind"] == "file" and row["freshTarget"] is None
                    and value == {"path":path, "bytes":before["bytes"], "sha256":before["sha256"],
                        "beforeFull11":after["metadata11"], "openedFull11":after["metadata11"],
                        "namedFull11":after["metadata11"], "afterFull11":after["metadata11"],
                        "namedAfterFull11":after["metadata11"], "requestedNoAtime":True,
                        "observedNoAtime":True, "wholeOriginalBytesAndHashExact":True,
                        "allCurrentFull11Exact":True},
                    "whole fixed original file bytes and all current NOATIME identities")
            hashes.append(value)
        else:
            before, after = oldlinks[path], newlinks[path]
            target = base64.b64decode(before["targetBase64"],validate=True)
            value = row["freshTarget"]
            require(row["kind"] == "symlink" and row["freshWholeHash"] is None
                    and value == {"path":path, "targetBase64":before["targetBase64"],
                        "targetBytes":len(target), "targetSHA256":hashlib.sha256(target).hexdigest(),
                        "beforeFull11":after["metadata11"], "afterFull11":after["metadata11"],
                        "namedAfterFull11":after["metadata11"], "wholeOriginalTargetExact":True,
                        "allCurrentFull11Exact":True},
                    "whole fixed original raw target and exact current symlink identity")
            targets.append(value)
        require(row["originalFull11"] == before["metadata11"]
                and row["currentFull11"] == after["metadata11"],
                "byte/target observations bind the same old-to-current transition")
    require(witness["wholeHashObservations"] == hashes and len(hashes) == 9
            and sum(r["bytes"] for r in hashes) == ADDITIONAL_REFRESH_FILE_BYTES
            and witness["linkTargetObservations"] == targets and len(targets) == 4
            and sum(r["targetBytes"] for r in targets) == ADDITIONAL_REFRESH_TARGET_BYTES
            and witness["ancestorRows"] == [{"path":p, "currentFull11":newns[p]}
                for p in ADDITIONAL_REFRESH_ANCESTORS],
            "all changed content observations and the nine current physical ancestors")
    nsq = originals["namespace23-root-qualification.json"]
    leafq = originals["filelink66-root-qualification.json"]
    witnessq = originals["changed13-root-qualification.json"]
    require(nsq["schema"] == "pinkha-gnu7-current23-original-diagnostic-root-qualification-v1"
            and nsq["status"] ==
                "EXACT23_TWO_PASS_METADATA_OBSERVED_NO_CHANGES_NO_REUSE_ACCEPTANCE"
            and nsq["projection"] == ADDITIONAL_REFRESH_PROJECTION_PINS["namespace23"]
            and nsq["originalProvider"] == ADDITIONAL_REFRESH_ORIGINAL_PINS["namespace23-provider.json"]
            and nsq["completeOriginalReturnedOutput"] == pins["namespace23"]
            and nsq["allCurrentRows"] == current["namespaces"]
            and nsq["exactChangedRows"] == changed_rows["namespaces"] == []
            and nsq["appliedResourceLimits"] == ns["appliedResourceLimits"]
            and nsq["actualScope"] == {
                "rows":23, "completedPasses":2, "namedOpenStatOperations":1236,
                "peakOwnedFDs":9, "allOwnedDescriptorsClosed":True,
                "uncertainDescriptors":0, "uncertainScanners":0, "closeErrors":[],
                "alarmRestorationErrors":[], "seconds":ns["seconds"],
                "changedNamespaceCount":0, "all23Full11MatchPriorQualifiedBaseline":True,
                "baselineOriginal":CURRENT_REFRESH_RESULT_PINS["namespace23"],
                "baselineRootQualification":CURRENT_REFRESH_ORIGINAL_PINS["namespace23-root-qualification.json"],
                "originalExpectedMetadataUnmodified":True, "causeAttributed":False},
            "Root's distinct successful23 original and all unchanged namespace identities join")
    require(leafq["schema"] == "pinkha-root-gnu7-current66-one-actual-metadata-qualification-v1"
            and leafq["status"] ==
                "PASS_TWO_STABLE_METADATA_PASSES_NINE_FILES_FOUR_LINKS_ATIME_ONLY_NOT_BYTE_OR_REUSE_ACCEPTANCE"
            and leafq["projection"] == ADDITIONAL_REFRESH_PROJECTION_PINS["filelink66"]
            and leafq["originals"] == {
                "provider":ADDITIONAL_REFRESH_ORIGINAL_PINS["filelink66-provider.json"],
                "stdout":pins["filelink66Wire"]}
            and leafq["completeDecodedOriginal"] == pins["filelink66"]
            and leafq["actual"] == {
                "paths":66, "files":50, "symlinks":16, "passes":2, "operations":5184,
                "peakOwnedFDs":10, "elapsedSeconds":leaves["seconds"],
                "custody":leaves["descriptorCustody"],
                "alarmRestorationErrors":[], "resourceLimits":leaves["appliedResourceLimits"]}
            and leafq["comparison"] == {
                "changedFiles":9, "changedSymlinks":4, "unchangedFiles":41,
                "unchangedSymlinks":12,
                "changedPaths":[{"path":r["path"], "kind":r["kind"],
                    "changedIndices":[8], "previousAtime":r["originalFull11"][8],
                    "currentAtime":r["currentFull11"][8], "bytes":int(r["currentFull11"][6])}
                    for r in changed_rows["files"]+changed_rows["symlinks"]],
                "allOtherTenFieldsExact":True, "normalization":False}
            and leafq["scope"]["priorFailureStillFailed"] is True
            and leafq["scope"]["byteIdentityNotYetRequalified"] is True
            and leafq["scope"]["noCauseAttribution"] is True,
            "Root's separate complete66 metadata record preserves its original metadata-only scope")
    leaf_projection = []
    for row in witness["rows"]:
        value = {"path":row["path"], "kind":row["kind"], "metadata11":row["currentFull11"]}
        if row["kind"] == "file":
            value.update({k:row["freshWholeHash"][k] for k in ("bytes","sha256")})
        else:
            value.update({k:row["freshTarget"][k]
                          for k in ("targetBase64","targetBytes","targetSHA256")})
        leaf_projection.append(value)
    require(witnessq["schema"] == "pinkha-gnu7-changed9-file4-link-original-root-qualification-v1"
            and witnessq["status"] ==
                "PASS_EXACT13_CHANGED_INPUT_WHOLE_BYTES_TARGETS_FULL11_NO_GNU_RUNTIME_ACCEPTANCE"
            and witnessq["packet"] == ADDITIONAL_REFRESH_PROJECTION_PINS["changed13"]
            and witnessq["originals"] == {
                "provider":ADDITIONAL_REFRESH_ORIGINAL_PINS["changed13-provider.json"],
                "stdout":pins["changed13Wire"], "decoded":pins["changed13"]}
            and witnessq["actual"] == {
                "rows":13, "files":9, "symlinks":4, "ancestorRows":9,
                "completedPasses":3, "payloadBytesRead":ADDITIONAL_REFRESH_FILE_BYTES,
                "payloadRequestedBytes":ADDITIONAL_REFRESH_FILE_BYTES+9,
                "readCalls":624, "readlinks":4, "targetBytes":ADDITIONAL_REFRESH_TARGET_BYTES,
                "operations":1796, "peakOwnedFDs":8, "allOwnedDescriptorsClosed":True,
                "uncertainDescriptors":0, "uncertainScanners":0, "closeErrors":[],
                "alarmRestorationErrors":[], "seconds":witness["seconds"],
                "all13InitialAndFinalFull11Exact":True,
                "allFileBeforeOpenedNamedAfterFull11Exact":True,
                "allLinkBeforeAfterNamedFull11Exact":True,
                "allNineAncestorFull11Exact":True, "completeResultRetained":True}
            and witnessq["currentLeafRows"] == leaf_projection
            and witnessq["currentAncestors"] == [
                {"path":p,"metadata11":newns[p]} for p in ADDITIONAL_REFRESH_ANCESTORS]
            and witnessq["appliedResourceLimits"] == witness["appliedResourceLimits"]
            and witnessq["sourceState"] == {
                "current66":pins["filelink66"],
                "current66RootQualification":ADDITIONAL_REFRESH_ORIGINAL_PINS["filelink66-root-qualification.json"],
                "current23":pins["namespace23"],
                "current23RootQualification":ADDITIONAL_REFRESH_ORIGINAL_PINS["namespace23-root-qualification.json"],
                "originalByteTargetLedger":CURRENT_TRANSITION_RESULT_PINS["childStdout"]}
            and witnessq["prospectiveGNUAccounting"] == {
                "priorChargedBytes":RETAINED_INPUT_BYTES+CURRENT_TRANSITION_INPUT_BYTES+CURRENT_REFRESH_INPUT_BYTES,
                "additionalBytes":ADDITIONAL_REFRESH_INPUT_BYTES,
                "proposedChargedBytes":RETAINED_INPUT_BYTES+CURRENT_TRANSITION_INPUT_BYTES+
                    CURRENT_REFRESH_INPUT_BYTES+ADDITIONAL_REFRESH_INPUT_BYTES,
                "unchangedCumulativeLimit":LIMITS["allReadBytes"], "committedByThisWitness":False}
            and witnessq["rss"] == {
                "beforeKiB":witness["providerProcessLifetimeMaxRSSKiBBefore"],
                "afterKiB":witness["providerProcessLifetimeMaxRSSKiBAfter"],
                "scope":witness["rssCounterScope"], "noFreshWorkerPeakClaim":True},
            "Root's separate13 whole-byte/target observations, lineage, resources and charges join")
    current_hash = hashlib.sha256(canonical(current)).hexdigest()
    require(current["logicalAliases"] == previous["logicalAliases"]
            and len(current["logicalAliases"]) == 77
            and hashlib.sha256(canonical(previous)).hexdigest() == prior_hash
            and current_hash == ADDITIONAL_REFRESH_LEDGER_SHA256,
            "all77 mappings, the complete old refresh and exact new projection remain explicit")
    summary = {"schema":"pinkha-journal68-gnu-additional-refresh-qualification-v1",
        "capsule":dict(ADDITIONAL_REFRESH_CAPSULE_PIN),
        "priorRefreshCapsule":dict(CURRENT_REFRESH_CAPSULE_PIN),
        "priorRefreshGzip":dict(ADDITIONAL_REFRESH_PRIOR_GZIP_PIN),
        "priorRefreshQualification":json.loads(canonical(prior["summary"])),
        "priorRefreshedLedgerSHA256":prior_hash, "currentLedgerSHA256":current_hash,
        "originalMembers":json.loads(canonical(ADDITIONAL_REFRESH_ORIGINAL_PINS)),
        "resultPins":json.loads(canonical(ADDITIONAL_REFRESH_RESULT_PINS)),
        "files":50, "namespaces":23, "symlinks":16, "logicalAliases":77,
        "namespaceTransitions":changed_rows["namespaces"],
        "fileTransitions":changed_rows["files"], "symlinkTransitions":changed_rows["symlinks"],
        "retainedAdditionalRefreshFileBytes":ADDITIONAL_REFRESH_FILE_BYTES,
        "retainedAdditionalRefreshTargetBytes":ADDITIONAL_REFRESH_TARGET_BYTES,
        "retainedAdditionalRefreshPayloadBytes":ADDITIONAL_REFRESH_INPUT_BYTES,
        "chargedBeforeFreshReads":RETAINED_INPUT_BYTES+CURRENT_TRANSITION_INPUT_BYTES+
            CURRENT_REFRESH_INPUT_BYTES+ADDITIONAL_REFRESH_INPUT_BYTES,
        "priorQualifiersAndOriginal19Unmodified":True,
        "priorRefreshWholeBytesRetained":True, "oldRefreshNotRelabeled":True,
        "unchangedPayloadsAndTargetsNotRead":True, "historicalRowsRewritten":False,
        "causeAttributed":False, "configurationInventoryComplete":False,
        "requiresFreshAllCurrentFull11AliasAndPreloadChecks":True,
        "currentObservationIsNotGNUOrRuntimeAcceptance":True}
    return {"summary":json.loads(canonical(summary)), "priorRefresh":prior,
            "currentLedger":current}

def current_retained_claim(original, retained):
    """Project only received historical byte pins onto the explicit current full11."""
    oldfiles = {v["path"]:v for v in retained["observation"]["inputLedger"]["files"]}
    current = {v["path"]:v for v in retained["currentLedger"]["files"]}
    def project(value):
        if type(value) is list:
            return [project(v) for v in value]
        if type(value) is not dict:
            return value
        result = {k:project(v) for k,v in value.items()}
        if {"path", "bytes", "sha256", "metadata11"} <= set(value):
            path = value["path"]
            require(path in oldfiles and all(value[k] == oldfiles[path][k]
                    for k in ("bytes", "sha256", "metadata11")),
                    "historical parsed file pin is an exact member of the sealed original ledger")
            result["metadata11"] = list(current[path]["metadata11"])
        return result
    return project(original)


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
        self.transition_read_bytes = 0
        self.current_transition = None
        self.refresh_read_bytes = 0
        self.current_refresh = None
        self.additional_refresh_read_bytes = 0
        self.additional_refresh = None
        self.preload_checks = 0
        self.metadata_only_reuses = 0
        self.elf_metadata_upgrades = 0
        self.category_files = {"source": set(), "tool": set(), "header": set(), "link": set()}
        self.category_bytes = {"source": 0, "tool": 0, "header": 0, "link": 0}
        self.pinned_metadata_baseline = None

    def restore_retained_prefix(self, capsule_raw, packet_raw, transition_raw):
        """Keep original evidence separate; seed only the exact qualified current projection."""
        self.tick()
        require(not self.files and not self.namespaces and not self.symlinks
                and not self.aliases and not self.unadmitted_leaves
                and self.read_bytes == self.retained_read_bytes == self.transition_read_bytes == self.refresh_read_bytes == self.additional_refresh_read_bytes == 0
                and self.retained_prefix is None and self.current_transition is None
                and self.current_refresh is None and self.additional_refresh is None
                and self.preload_checks == 0,
                "sealed restore occurs only once into a completely empty ledger")
        retained = qualify_retained_prefix(capsule_raw, packet_raw)
        require({v["path"]:v for v in retained["packet"]["selectedSources"]} == self.sources,
                "restored original source members equal this constructor's exact packet")
        old = retained["observation"]["inputLedger"]
        additional = qualify_additional_refresh(transition_raw, retained)
        refresh = additional["priorRefresh"]
        retained["currentTransition"] = refresh["priorTransition"]["summary"]
        retained["priorCurrentLedger"] = refresh["priorTransition"]["currentLedger"]
        retained["currentRefresh"] = refresh["summary"]
        retained["priorRefreshedLedger"] = refresh["currentLedger"]
        retained["additionalRefresh"] = additional["summary"]
        retained["currentLedger"] = additional["currentLedger"]
        restored = retained["currentLedger"]
        for row in restored["namespaces"]:
            require(set(row) == {"path", "metadata11"}
                    and normalized(row["path"]) == row["path"]
                    and row["path"] not in self.namespaces, "unique retained namespace")
            self.namespaces[row["path"]] = list(metadata_shape(row["metadata11"]))
        for row in restored["symlinks"]:
            require(set(row) == {"path", "metadata11", "targetBase64"}
                    and normalized(row["path"]) == row["path"]
                    and row["path"] not in self.symlinks, "unique retained symlink")
            metadata_shape(row["metadata11"])
            base64.b64decode(row["targetBase64"], validate=True)
            self.symlinks[row["path"]] = json.loads(canonical(row))
        for row in restored["files"]:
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
        for row in restored["logicalAliases"]:
            require(set(row) == {"path", "physicalPath"}
                    and normalized(row["path"]) == row["path"]
                    and path_allowed(row["path"]) and row["path"] not in self.aliases
                    and row["physicalPath"] in set(self.files) | set(self.namespaces),
                    "unique retained logical-to-admitted physical identity")
            self.aliases[row["path"]] = row["physicalPath"]
        require({k:len(v) for k,v in self.category_files.items()} == old["categoryFiles"]
                and self.category_bytes == old["categoryBytes"],
                "all original physical category allowances are already charged")
        self.retained_read_bytes = RETAINED_INPUT_BYTES
        self.transition_read_bytes = CURRENT_TRANSITION_INPUT_BYTES
        self.refresh_read_bytes = CURRENT_REFRESH_INPUT_BYTES
        self.additional_refresh_read_bytes = ADDITIONAL_REFRESH_INPUT_BYTES
        self.read_bytes = (self.retained_read_bytes + self.transition_read_bytes +
                           self.refresh_read_bytes + self.additional_refresh_read_bytes)
        require(self.read_bytes <= LIMITS["allReadBytes"], "unchanged cumulative input cap")
        self.retained_prefix = json.loads(canonical(retained["summary"]))
        self.current_transition = json.loads(canonical(retained["currentTransition"]))
        self.current_refresh = json.loads(canonical(retained["currentRefresh"]))
        self.additional_refresh = json.loads(canonical(retained["additionalRefresh"]))
        baseline_aliases = dict(self.aliases)
        current = self.audit()
        require(current == {"files":50, "namespaces":23, "symlinks":16,
                             "unadmittedLeaves":0, "allCurrentNamesAndFull11Equal":True,
                             "payloadBytesReplayed":0}
                and self.aliases == baseline_aliases,
                "all exact current physical/full11/namespace/link/alias identities freshly join without reads")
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

    def _resolver_acquire(self, handles, path, flags, dir_fd=None):
        """Register the empty ownership record before the only open syscall."""
        require(len(handles) < LIMITS["components"] + 1,
                "bounded resolver root and component descriptors")
        entry = [None, False, False]  # descriptor, uncertain close, transferred
        handles.append(entry)
        previous = signal.pthread_sigmask(
            signal.SIG_BLOCK, (signal.SIGALRM, signal.SIGTERM, signal.SIGINT))
        try:
            entry[0] = os.open(path, flags, dir_fd=dir_fd)
            return entry[0]
        finally:
            signal.pthread_sigmask(signal.SIG_SETMASK, previous)

    def _resolver_cleanup(self, handles, keep=None):
        """Close independent certain handles once; never retry an uncertain FD."""
        first_error = None
        for entry in reversed(handles):
            fd = entry[0]
            if fd is None or (keep is not None and fd == keep):
                continue
            if entry[1]:
                if first_error is None:
                    first_error = RuntimeError("uncertain resolver descriptor is not retried")
                continue
            try:
                previous = signal.pthread_sigmask(
                    signal.SIG_BLOCK, (signal.SIGALRM, signal.SIGTERM, signal.SIGINT))
                try:
                    entry[1] = True
                    os.close(fd)
                    entry[0] = None
                    entry[2] = False
                finally:
                    signal.pthread_sigmask(signal.SIG_SETMASK, previous)
            except BaseException as error:
                self._resolver_failed = True
                if first_error is None:
                    first_error = error
        if first_error is not None:
            self._resolver_failed = True
            failure = RuntimeError("GNU finite inputs: failed resolver cleanup; "
                                   "descriptor/uncertain/transferred records " + repr(handles))
            failure.gnu_resolver_custody = handles
            raise failure from first_error

    def resolve_open(self, requested, leaf_flags, directory=False):
        """Explicit lexical symlinks only; never realpath or a following open."""
        self.tick()
        require(not getattr(self, "_resolver_failed", False),
                "no new resolver scope after failed descriptor cleanup")
        requested = normalized(requested)
        require(path_allowed(requested), "only a fixed or explicitly reported public path")
        work, hops = requested, 0
        while True:
            self.tick()
            handles = []
            self._resolver_handles = handles
            result = None
            restart = False
            try:
                root = self._resolver_acquire(handles, "/", DIR_FLAGS)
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
                        fd = self._resolver_acquire(handles, name, DIR_FLAGS, dir_fd=current)
                        require(full11(os.fstat(fd)) == full11(before),
                                "namespace discovery/open full11")
                        self.note_directory(absolute, before)
                        if last:
                            result = fd
                            break
                        current, prefix = fd, absolute
                    else:
                        require(stat.S_ISREG(before.st_mode), "ordinary input file, no special/symlink leaf")
                        fd = self._resolver_acquire(
                            handles, name, leaf_flags | os.O_NOFOLLOW | os.O_CLOEXEC, dir_fd=current)
                        result = fd
                        require(full11(os.fstat(fd)) == full11(before),
                                "input discovery/open full11")
                        require(full11(os.stat(name, dir_fd=current, follow_symlinks=False)) == full11(before),
                                "input named leaf still joined")
                if restart:
                    self._resolver_cleanup(handles)
                    continue
                require(result is not None, "complete physical leaf")
                require(requested in self.aliases or len(self.aliases) < LIMITS["logicalPaths"],
                        "bounded explicit logical-path ledger")
                if not directory:
                    self.note_unadmitted_leaf(work, os.fstat(result))
                self.aliases[requested] = work
                answer = (result, work)
                self._resolver_cleanup(handles, keep=result)
                for entry in handles:
                    if entry[0] == result:
                        entry[2] = True
                        return answer
                raise RuntimeError("GNU finite inputs: resolver result has no ownership record")
            except BaseException:
                # A failed return/ancestor close still owns the result here.
                self._resolver_cleanup(handles)
                raise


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
        require(not getattr(self, "_resolver_failed", False),
                "no new resolver scope after failed descriptor cleanup")
        require(path in self.namespaces, "only a recorded physical directory")
        handles = []
        self._resolver_handles = handles
        try:
            fd = self._resolver_acquire(handles, "/", DIR_FLAGS)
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
                child = self._resolver_acquire(handles, name, DIR_FLAGS, dir_fd=fd)
                require(full11(os.fstat(child)) == self.namespaces[current],
                        "recorded directory descriptor/full11")
                fd = child
            self._resolver_cleanup(handles, keep=fd)
            for entry in handles:
                if entry[0] == fd:
                    entry[2] = True
                    return fd
            raise RuntimeError("GNU finite inputs: recorded result has no ownership record")
        except BaseException:
            self._resolver_cleanup(handles)
            raise


    def audit_preload_control(self):
        """One new current absence control; no historical configuration-inventory claim."""
        self.tick()
        require(self.current_transition is not None and "/etc" in self.namespaces,
                "preload control requires the exact qualified current transition")
        fd = self._recorded_directory("/etc")
        try:
            require(full11(os.fstat(fd)) == self.namespaces["/etc"],
                    "current preload parent full11 before the absent name")
            try:
                os.stat("ld.so.preload", dir_fd=fd, follow_symlinks=False)
            except FileNotFoundError:
                pass
            else:
                raise RuntimeError("GNU finite inputs: current /etc/ld.so.preload must remain absent")
            require(full11(os.fstat(fd)) == self.namespaces["/etc"],
                    "current preload parent full11 after the absent name")
            check = self._recorded_directory("/etc")
            try:
                require(full11(os.fstat(check)) == self.namespaces["/etc"],
                        "current preload parent final named full11")
            finally:
                os.close(check)
            self.tick()
            self.preload_checks += 1
        finally:
            os.close(fd)
        return {"path":"/etc/ld.so.preload", "state":"ABSENT",
                "parentFull11":list(self.namespaces["/etc"]),
                "completedCurrentChecks":self.preload_checks,
                "payloadBytesRead":0, "symlinkFollowed":False,
                "historicalAbsenceClaim":False, "configurationInventoryComplete":False}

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
        if self.current_transition is not None:
            self.audit_preload_control()
        return {"files": before_files, "namespaces": before_namespaces, "symlinks": before_links,
                "unadmittedLeaves": before_unadmitted,
                "allCurrentNamesAndFull11Equal": True, "payloadBytesReplayed": 0}

    def summary(self):
        return json.loads(canonical({
            "schema": "pinkha-journal68-gnu-finite-public-inputs-v6",
            "files": [self.files[path] for path in sorted(self.files)],
            "unadmittedLeaves": [{"path": path, "metadata11": self.unadmitted_leaves[path],
                                  "wholeByteAdmission": False, "executableAdmission": False}
                                 for path in sorted(self.unadmitted_leaves)],
            "namespaces": [{"path": path, "metadata11": self.namespaces[path]} for path in sorted(self.namespaces)],
            "symlinks": [self.symlinks[path] for path in sorted(self.symlinks)],
            "logicalAliases": [{"path": path, "physicalPath": self.aliases[path]} for path in sorted(self.aliases)],
            "actualPayloadAndELFRangeBytesRead": self.read_bytes,
            "retainedPayloadAndELFRangeBytesRead": self.retained_read_bytes,
            "retainedTransitionPayloadBytes": self.transition_read_bytes,
            "retainedRefreshPayloadBytes": self.refresh_read_bytes,
            "retainedAdditionalRefreshPayloadBytes": self.additional_refresh_read_bytes,
            "freshPayloadAndELFRangeBytesRead": self.read_bytes - self.retained_read_bytes - self.transition_read_bytes - self.refresh_read_bytes - self.additional_refresh_read_bytes,
            "retainedPrefixQualification": self.retained_prefix,
            "currentTransitionQualification": self.current_transition,
            "currentRefreshQualification": self.current_refresh,
            "additionalRefreshQualification": self.additional_refresh,
            "currentPreloadControl": None if self.current_transition is None else {
                "path":"/etc/ld.so.preload",
                "state":None if self.preload_checks == 0 else "ABSENT_AT_COMPLETED_CHECKS",
                "parentFull11":list(self.namespaces["/etc"]),
                "completedCurrentChecks":self.preload_checks, "payloadBytesRead":0,
                "symlinkFollowed":False, "historicalAbsenceClaim":False,
                "configurationInventoryComplete":False},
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
