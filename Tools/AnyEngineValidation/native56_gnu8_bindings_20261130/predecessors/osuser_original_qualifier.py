"""Pure qualification of seven exact retained os/user dependency observations.

The concrete owner supplies genuine original f9/request/mapping/log bodies and
its exact current-input observations. This module performs no host access,
process creation, signal operation, environment access or live PID inspection.
The source-pinned owner must join these originals to the actual f9 return object,
keep one successful GNU5 before/after pair, and complete its final input audits.
New header bytes first read after a reporting probe are never retroactive proof
of consumed bytes. No generated-C, compiler, native-test or release acceptance
is granted by this qualifier.
"""
import hashlib
import ipaddress
import json
import math
import posixpath
import re

CWD = "/mnt/development/toolchains/go1.27.4/go/src/os/user"
CC = "/usr/bin/aarch64-linux-gnu-gcc-13"
FEEDER = "/mnt/development/projects/evidence/pinkha-w1-structural-native56-20261129-preparation1/native56_osuser_feeder.py"
OUTPUT = "/mnt/development/projects/evidence/pinkha-w1-structural-native56-20261129-runtime1"
LIBRARY = "/usr/lib/aarch64-linux-gnu/libseccomp.so.2.5.5"
LIBRARY_SHA256 = "3d128123b494ca9e88f3c237b0912397145af1754e86ea99f460af6857441f19"
HEADER_ROOTS = ("/usr/include", "/usr/lib/gcc/aarch64-linux-gnu/13",
                "/usr/libexec/gcc/aarch64-linux-gnu/13")
PINS = json.loads("{\"packet\":{\"gitBlob\":\"ef82f7002839ca84a3e958e465fb3037b477e702\",\"bytes\":37630,\"sha256\":\"78c07f0b298d47396016087a48c14299f90d62171bdea36d55e0ac76457be6a5\"},\"feeder\":{\"gitBlob\":\"71326fa243acd53e4dd8da0581ccc97291874156\",\"bytes\":120867,\"sha256\":\"d900323c1a914c3a26c661f225e66b8f1b3febfbbeb96698a0243209f62dfa00\"},\"policy\":{\"gitBlob\":\"f85bdf2f1166488a48a21e61bf50193a51ee87fe\",\"bytes\":36759,\"sha256\":\"771781166fa9a4be787043f5452f0fdb76db373211e6eb521c76fefb28bf590a\"},\"f9\":{\"gitBlob\":\"e2155f395e5839ba0f8ed41e1057b9a228415f2c\",\"bytes\":9527,\"sha256\":\"f9de18c0fdc879ff916ba34e9afa0da9d6b91444eebfa1e5a8d6a50d3523ca56\"},\"inputs\":{\"gitBlob\":\"0ebfbe55efef2c82a0c057bf955dc0b4895f4047\",\"bytes\":36783,\"sha256\":\"7a9103ecf224a886dd27210461b0b7eca1dbda6b8a1e10ed791be00805b4f099\"},\"consumer\":{\"gitBlob\":\"668dd3c9423042b995710378c418afc0d50c9395\",\"bytes\":54139,\"sha256\":\"4583aec5479a51d5f5409931b7f1d0fe3856786af99d2aade1d109a623ceffee\"},\"collector\":{\"gitBlob\":\"6e56d8a4824b84cb8947411c0e11b9009b629ee2\",\"bytes\":10378,\"sha256\":\"6d36bc2e8b917adcfbc3dde8e6f33767b2eec3670fd14206e3d66969000a8cfe\"}}")
ACTION_IDS = json.loads("[\"cgo_lookup_cgo.go-default\",\"cgo_lookup_cgo.go-unoptimized\",\"cgo_lookup_cgo.go-wrapper-headers\",\"getgrouplist_unix.go-default\",\"getgrouplist_unix.go-unoptimized\",\"getgrouplist_unix.go-wrapper-headers\",\"osuser-common-export-headers\"]")
ACTION_SHA256 = json.loads("[\"83f7d0cd8e261fdd3892bf7c332dc3ee213e45b445bfad3028b775a7e8d7c077\",\"46b9c35313daa4d61881ca1aee6bd1f692ba02b3373f9bf0e01676d7ef58b565\",\"9cf551a1ae974dcf3f14422ee61227bb83f2068338499820c539cf907da6908f\",\"5c5f2f53dc3132f3e022dc00064c02c823a0fdcc6b01499a97e4a330dd3de647\",\"ebff5ac2519a84dc82dcca6d5d3f0e5516e700b97ea09ffd12ec712b88b63e3c\",\"ffd0e96503bf2e7410d1b72f6c493a43b307f8af715d8b32bff78b791c4d533e\",\"1aa5b072bc82283f46c60ffd27e2d44363a2fc491cc53df48c884420d607d93a\"]")
EXPECTED_ENVIRONMENT = json.loads("{\"PATH\":\"/mnt/development/toolchains/go1.27.4/go/bin:/usr/bin:/bin\",\"HOME\":\"/root\",\"GOPATH\":\"/root/go\",\"LANG\":\"C.UTF-8\",\"LC_ALL\":\"C.UTF-8\",\"TZ\":\"UTC\",\"GOROOT\":\"/mnt/development/toolchains/go1.27.4/go\",\"GOOS\":\"linux\",\"GOARCH\":\"arm64\",\"GOENV\":\"off\",\"GOTOOLCHAIN\":\"local\",\"GOPROXY\":\"off\",\"GOSUMDB\":\"off\",\"GOWORK\":\"off\",\"GOFLAGS\":\"-mod=readonly\",\"GOCACHE\":\"/mnt/development/projects/caches/pinkha-w1-t2-go-cache-20261127\",\"GOMODCACHE\":\"/root/go/pkg/mod\",\"TMPDIR\":\"/mnt/development/projects/evidence/pinkha-w1-structural-native56-20261129-runtime1/fixtures\",\"GOTMPDIR\":\"/mnt/development/projects/evidence/pinkha-w1-structural-native56-20261129-runtime1/temporary\",\"CGO_ENABLED\":\"1\",\"GOMAXPROCS\":\"2\",\"GOMEMLIMIT\":\"1GiB\",\"CC\":\"/usr/bin/aarch64-linux-gnu-gcc-13\",\"CXX\":\"/usr/bin/aarch64-linux-gnu-g++-13\",\"PINKHA_FRESH_FILES_FIXTURE_ROOT\":\"/mnt/development/projects/evidence/pinkha-w1-structural-native56-20261129-runtime1/fixtures\"}")
SOURCE_ROWS = json.loads("[{\"path\":\"/mnt/development/toolchains/go1.27.4/go/src/os/user/cgo_lookup_cgo.go\",\"pin\":{\"gitBlob\":\"4f78dcad23dbd9ff547a1e759a34c771e8a1b59b\",\"bytes\":3526,\"sha256\":\"9ed2800b5271dcaa260b4d335dc0b65c45c3ac7a3dc359ce69126f660a19035f\"},\"metadata11\":[\"2064\",\"4729586\",\"33188\",\"1001\",\"1002\",\"1\",\"3526\",\"8\",\"1795915070726389306\",\"1793651780000000000\",\"1795390907741457233\"]},{\"path\":\"/mnt/development/toolchains/go1.27.4/go/src/os/user/getgrouplist_unix.go\",\"pin\":{\"gitBlob\":\"9b033b89815e31f9226a6715b6a75efbcd7c175f\",\"bytes\":601,\"sha256\":\"c3270991ecea12944ee46ce9633f7df85b7181dcd1e0bf1a7f2213c877e8f674\"},\"metadata11\":[\"2064\",\"4729592\",\"33188\",\"1001\",\"1002\",\"1\",\"601\",\"8\",\"1795915070732389343\",\"1793651780000000000\",\"1795390907742501560\"]}]")
ORIGINAL_CWD_METADATA11 = json.loads("[\"2064\",\"4729584\",\"17917\",\"1001\",\"1002\",\"2\",\"4096\",\"8\",\"1795875970482739333\",\"1793651780000000000\",\"1795390909129735871\"]")
MAPPING_KEYS = json.loads("[\"schema\",\"status\",\"actionID\",\"actionIndex\",\"packetPin\",\"policyPin\",\"feederPin\",\"requestPin\",\"requestMetadata11\",\"feederMetadata11\",\"originalF9Argv\",\"gccArgv\",\"observedPythonExecutable\",\"observedSysArgv\",\"originalF9ArgvRequiresParentRawJoin\",\"cwd\",\"cwdMetadata11\",\"environment\",\"stdinPin\",\"stdinSeals\",\"stdinOffset\",\"stdinIsAnonymousSealedMemory\",\"pid\",\"parentPID\",\"pgid\",\"sid\",\"driverFromRequiredParentPin\",\"driverFull11BeforeExec\",\"policyLibrary\",\"outputOwner5\",\"beforeNamespaces\",\"afterNamespaces\",\"onlyNetworkNamespaceChanged\",\"inheritedDescriptors\",\"networkBeforeControls\",\"networkAfterControls\",\"capabilityNumbersDropped\",\"securebits\",\"restrictedStatus\",\"positiveLoopbackControls\",\"negativeControls\",\"syscallRuleCount\",\"syscallRulesSHA256\",\"deniedSyscalls\",\"namespaceCloneBitsDenied\",\"samePIDFdExec\",\"additionalChildrenCreatedByFeeder\",\"setupSecondsBeforeReceipt\",\"childLimits\",\"combinedOriginalLogLimitBytes\",\"execCountAtReceipt\",\"runtimeAcceptance\",\"generatedCOrHeaderAcceptance\"]")

DENIED_SYSCALLS = list( (
    'setns', 'unshare', 'mount', 'umount2', 'move_mount', 'open_tree',
    'fsopen', 'fsconfig', 'fsmount', 'fspick', 'mount_setattr',
    'ptrace', 'process_vm_readv', 'process_vm_writev', 'pidfd_getfd',
    'open_by_handle_at', 'bpf', 'io_uring_setup', 'io_uring_enter',
    'io_uring_register', 'capset', 'setsid', 'setpgid',
)) + ["socketpair"]

def require(value, message):
    if not value:
        raise RuntimeError("os/user dependency delta: " + message)

def pin(raw):
    require(type(raw) is bytes, "original bytes required")
    return {"gitBlob":hashlib.sha1(b"blob " + str(len(raw)).encode("ascii") + b"\0" + raw).hexdigest(),
            "bytes":len(raw), "sha256":hashlib.sha256(raw).hexdigest()}

def unique(pairs):
    result = {}
    for key, value in pairs:
        require(key not in result, "duplicate JSON key")
        result[key] = value
    return result

def nonfinite(value):
    raise RuntimeError("os/user dependency delta: nonfinite JSON value " + value)

def parse_dependency_log(raw, action):
    """Parse the single original combined f9 log; diagnostics cannot be hidden."""
    require(type(raw) is bytes and 0 < len(raw) <= 131072,
            "bounded nonempty original combined output")
    require(type(action) is dict and action.get("cwd") == CWD
            and action.get("target") in {"pinkha_osuser_gnu_%02d" % i for i in range(7)},
            "fixed os/user dependency context")
    target = action["target"]
    text = raw.decode("utf-8", "strict")
    require("\x00" not in text and "\r" not in text, "ordinary complete dependency text")
    text = text.replace("\\\n", "").strip()
    require("\n" not in text and text.startswith(target + ":"),
            "one complete exact-target dependency rule, no diagnostics")
    rhs = text[len(target)+1:]
    tokens, current, cursor = [], [], 0
    while cursor < len(rhs):
        char = rhs[cursor]
        if char in " \t":
            if current:
                tokens.append("".join(current))
                current = []
                require(len(tokens) <= 1025, "finite dependency token count")
            cursor += 1
        elif char == "\\":
            require(cursor+1 < len(rhs) and rhs[cursor+1] in " \t#:$\\",
                    "complete bounded make escape")
            current.append(rhs[cursor+1])
            cursor += 2
        elif char == "$":
            require(cursor+1 < len(rhs) and rhs[cursor+1] == "$",
                    "no make variable expansion")
            current.append("$")
            cursor += 2
        else:
            require(char not in ":#" and 32 <= ord(char) != 127,
                    "no second rule, comment or control")
            current.append(char)
            cursor += 1
        require(len(current) <= 4096, "finite dependency path token")
    if current:
        tokens.append("".join(current))
    require(len(tokens) <= 1025, "finite complete dependency rule")
    paths, markers = [], []
    for token in tokens:
        if token in ("-", "<stdin>"):
            markers.append(token)
            require(len(markers) <= 1, "at most one stdin marker")
            continue
        require("\\" not in token and "\x00" not in token
                and not token.startswith("//")
                and len(token.encode("utf-8")) <= 4096, "ordinary bounded dependency path")
        path = posixpath.normpath(token if token.startswith("/") else posixpath.join(CWD, token))
        require(path.startswith("/") and not path.startswith("//")
                and len(path.split("/"))-1 <= 32
                and any(path.startswith(root + "/") for root in HEADER_ROOTS),
                "only reported headers inside exact public include roots")
        if path not in paths:
            paths.append(path)
    require(0 < len(paths) <= 1024, "nonempty finite reported system header closure")
    return {"target":target, "cwd":CWD, "paths":paths, "stdinMarkers":markers,
            "combinedOriginalLog":pin(raw), "reportedDependenciesOnly":True,
            "retroactiveConsumedByteClaim":False}


def closed(value, keys, label):
    require(type(value) is dict and set(value) == set(keys),
            label + ": exact object fields")
    return value

def integer(value, minimum, maximum, label):
    require(type(value) is int and minimum <= value <= maximum,
            label + ": bounded original integer")
    return value

def finite(value, label):
    require(type(value) in (int, float) and math.isfinite(value) and value >= 0,
            label + ": nonnegative finite original number")
    return value

def bounded_json(value):
    """Finite plain data only, before canonical hashing or comparison."""
    pending = [(value, 0)]
    count = 0
    while pending:
        item, depth = pending.pop()
        count += 1
        require(count <= 131072 and depth <= 32, "finite JSON item/depth budget")
        if type(item) is dict:
            require(len(item) <= 8192 and all(type(k) is str and len(k) <= 4096 for k in item),
                    "bounded JSON object/string keys")
            pending.extend((v, depth + 1) for v in item.values())
        elif type(item) is list:
            require(len(item) <= 8192, "bounded JSON array")
            pending.extend((v, depth + 1) for v in item)
        elif type(item) is str:
            require(len(item.encode("utf-8", "strict")) <= 131072, "bounded JSON string")
        elif item is None or type(item) is bool:
            pass
        elif type(item) is int:
            require(len(str(abs(item))) <= 30, "bounded original integer digits")
        elif type(item) is float:
            require(math.isfinite(item), "finite original float")
        else:
            raise RuntimeError("os/user qualifier: no non-JSON authority values")

def canonical(value):
    bounded_json(value)
    raw = json.dumps(value, sort_keys=True, separators=(",", ":"),
                     ensure_ascii=True, allow_nan=False).encode("ascii")
    require(len(raw) <= 4 * 1048576, "bounded complete canonical evidence")
    return raw

def same(left, right, label):
    require(canonical(left) == canonical(right), label + ": whole exact data join")

def digest(value, length, label):
    require(type(value) is str and len(value) == length and
            all(c in "0123456789abcdef" for c in value), label + ": canonical digest")
    return value

def byte_pin(value, maximum, git=True):
    closed(value, ("gitBlob", "bytes", "sha256") if git else ("bytes", "sha256"),
           "byte identity")
    integer(value["bytes"], 0, maximum, "byte identity length")
    digest(value["sha256"], 64, "SHA256")
    if git:
        digest(value["gitBlob"], 40, "Git blob")
    return value

def metadata(value):
    require(type(value) is list and len(value) == 11 and
            all(type(v) is str and v.isascii() and v.isdecimal() and
                str(int(v)) == v and len(v) <= 30 for v in value),
            "complete canonical full11 metadata strings")
    return value

def regular_metadata(value, byte_count, private=False):
    metadata(value)
    mode = int(value[2])
    require(mode & 0o170000 == 0o100000 and int(value[5]) == 1 and
            int(value[6]) == byte_count and not (mode & 0o6022),
            "single-link ordinary input and complete size")
    if private:
        require(mode == 0o100600 and value[3:5] == ["0", "0"],
                "exact private root-owned mode0600 retained/control file")

def absolute(value):
    require(type(value) is str and 0 < len(value.encode("utf-8")) <= 4096 and
            value.startswith("/") and not value.startswith("//") and
            posixpath.normpath(value) == value and "\0" not in value and
            "\\" not in value and len(value.split("/")) - 1 <= 32,
            "finite canonical absolute path")
    return value

def header_path(value):
    absolute(value)
    require(any(value.startswith(root + "/") for root in HEADER_ROOTS),
            "explicit public include-root membership")
    return value

def lineage(value, path, directory=False):
    require(type(value) is list and 1 <= len(value) <= 33,
            "complete finite physical directory lineage")
    parts = absolute(path).split("/")[1:]
    expected = ["/"]
    for index in range(len(parts) if directory else len(parts) - 1):
        expected.append("/" + "/".join(parts[:index + 1]))
    require(len(value) == len(expected), "complete direct control directory chain")
    for row, name in zip(value, expected):
        closed(row, ("path", "metadata11"), "lineage row")
        require(row["path"] == name, "exact root-to-parent physical lineage")
        metadata(row["metadata11"])
        require(int(row["metadata11"][2]) & 0o170000 == 0o040000,
                "actual directory in input lineage")

def original_body(item, path, maximum, parse=True):
    closed(item, ("raw", "pin", "custody"), "whole original")
    raw = item["raw"]
    require(type(raw) is bytes and 0 < len(raw) <= maximum, "bounded whole original bytes")
    byte_pin(item["pin"], maximum)
    same(item["pin"], pin(raw), "whole original byte hash")
    custody = closed(item["custody"],
        ("path", "gitBlob", "bytes", "sha256", "before", "opened", "after", "named"),
        "original physical custody")
    require(custody["path"] == path, "one exact original physical path")
    same({k: custody[k] for k in ("gitBlob", "bytes", "sha256")}, item["pin"],
         "separate custody byte identity")
    for key in ("before", "opened", "after", "named"):
        regular_metadata(custody[key], len(raw), private=True)
        same(custody[key], custody["before"], "complete unchanged before/open/after/name")
    if not parse:
        return raw
    result = json.loads(raw.decode("utf-8", "strict"),
                        object_pairs_hook=unique, parse_constant=nonfinite)
    bounded_json(result)
    return result

def gnu_frame(value):
    closed(value, ("consumerPin", "qualifiedOriginalSHA256", "inputPinsSHA256",
                   "completedPairs", "awaitingAfter", "failed",
                   "controlReadBytes", "controlReadLimitBytes"), "existing GNU pair")
    same(value["consumerPin"], PINS["consumer"], "exact source-pinned existing GNU5 consumer")
    digest(value["qualifiedOriginalSHA256"], 64, "successful original canonical hash")
    digest(value["inputPinsSHA256"], 64, "GNU complete input canonical hash")
    require(type(value["completedPairs"]) is int and value["completedPairs"] == 0 and
            value["awaitingAfter"] is True and value["failed"] is False and
            type(value["controlReadLimitBytes"]) is int and
            value["controlReadLimitBytes"] == 64 * 1048576,
            "one already-active aggregate-owned GNU pair and unchanged single budget")
    integer(value["controlReadBytes"], 0, 64 * 1048576, "cumulative GNU control bytes")

def control_file(row, path, authority, maximum, git=True, private=False):
    closed(row, ("path", "pin", "metadata11", "lineage", "authority"), "current control")
    require(row["path"] == path and row["authority"] == authority, "exact control authority")
    byte_pin(row["pin"], maximum, git=git)
    regular_metadata(row["metadata11"], row["pin"]["bytes"], private=private)
    lineage(row["lineage"], path)

def controls(value):
    closed(value, ("driver", "library", "feeder", "cwd", "sources"), "current controls")
    control_file(value["driver"], CC, "GNU5_SUCCESSFUL_ORIGINAL_BYTE_LEDGER",
                 128 * 1048576, git=False)
    control_file(value["library"], LIBRARY, "EXACT_POLICY_HASH_CURRENT_WHOLE_READ",
                 8 * 1048576)
    require(value["library"]["pin"]["sha256"] == LIBRARY_SHA256,
            "actual policy library's exact original hash")
    control_file(value["feeder"], FEEDER, "EXACT_INSTALLED_FEEDER_CURRENT_WHOLE_READ",
                 262144, private=True)
    same(value["feeder"]["pin"], PINS["feeder"], "whole installed feeder source")
    cwd = closed(value["cwd"], ("path", "metadata11", "lineage", "authority"), "current cwd")
    require(cwd["path"] == CWD and cwd["authority"] == "ROOT907F_ORIGINAL_CWD_FULL11",
            "exact original public source cwd")
    same(metadata(cwd["metadata11"]), ORIGINAL_CWD_METADATA11, "original current cwd full11")
    lineage(cwd["lineage"], CWD, directory=True)
    same(cwd["lineage"][-1]["metadata11"], cwd["metadata11"], "cwd leaf in full chain")
    require(type(value["sources"]) is list and len(value["sources"]) == 2,
            "only the two exact Go source authorities")
    for row, expected in zip(value["sources"], SOURCE_ROWS):
        control_file(row, expected["path"], "ROOT907F_EXACT_ORIGINAL_SOURCE", 8192)
        same(row["pin"], expected["pin"], "complete original Go source pin")
        same(row["metadata11"], expected["metadata11"], "complete original Go source metadata")
        same(row["lineage"], cwd["lineage"], "source uses actual original cwd chain")

def header_frame(value, phase, index):
    closed(value, ("schema", "phase", "reportedPaths", "rows", "firstPhysicalAdmissionsThisAction",
        "totalUniquePhysicalHeaders", "totalLogicalHeaderPaths", "payloadBytesReadThisAction",
        "totalFreshHeaderPayloadBytesRead", "freshHeaderReadLimitBytes", "metadataAudit",
        "newHeadersFirstWholeReadOnlyAfterReportingProbe", "retroactiveConsumedByteClaim"),
        "reported-header frame")
    require(value["schema"] == "pinkha-native56-osuser-reported-headers-v1" and
            value["phase"] == phase and value["newHeadersFirstWholeReadOnlyAfterReportingProbe"] is True
            and value["retroactiveConsumedByteClaim"] is False and
            type(value["freshHeaderReadLimitBytes"]) is int and
            value["freshHeaderReadLimitBytes"] == 16 * 1048576,
            "honest post-probe-only new-byte authority and unchanged cap")
    for key in ("totalUniquePhysicalHeaders", "totalLogicalHeaderPaths"):
        integer(value[key], 0, 1024, key)
    for key in ("payloadBytesReadThisAction", "totalFreshHeaderPayloadBytesRead"):
        integer(value[key], 0, 16 * 1048576, key)
    require(value["totalUniquePhysicalHeaders"] <= value["totalLogicalHeaderPaths"],
            "each physical header has at least one logical alias")
    for key in ("reportedPaths", "rows", "firstPhysicalAdmissionsThisAction"):
        require(type(value[key]) is list and len(value[key]) <= 1024, "finite header arrays")
    for key in ("reportedPaths", "firstPhysicalAdmissionsThisAction"):
        for path in value[key]:
            header_path(path)
        require(len(set(value[key])) == len(value[key]), "unique ordered reported/admitted names")
    audit = closed(value["metadataAudit"],
        ("logicalPaths", "physicalHeaders", "allCurrentMetadataRechecked", "payloadBytesReread"),
        "current header metadata audit")
    same(audit, {"logicalPaths":value["totalLogicalHeaderPaths"],
                 "physicalHeaders":value["totalUniquePhysicalHeaders"],
                 "allCurrentMetadataRechecked":True, "payloadBytesReread":0},
         "complete current header-set metadata recheck")
    if phase == "before":
        require(value["reportedPaths"] == value["rows"] ==
                value["firstPhysicalAdmissionsThisAction"] == [] and
                value["payloadBytesReadThisAction"] == 0,
                "no fresh dependency claim before the reporting probe")
        if index == 0:
            require(value["totalUniquePhysicalHeaders"] == value["totalLogicalHeaderPaths"] ==
                    value["totalFreshHeaderPayloadBytesRead"] == 0,
                    "first action begins with no os/user header admissions")
        return
    require(0 < len(value["rows"]) == len(value["reportedPaths"]),
            "one complete row for every reported logical header")
    physical_rows = {}
    for path, row in zip(value["reportedPaths"], value["rows"]):
        closed(row, ("logicalPath", "physicalPath", "pin", "metadata11", "byteAuthority",
            "firstByteAdmissionAfterActionID", "logicalAliasFirstObservedAfterActionID",
            "sharedGNU5BytesQualifiedBeforeOwner", "retroactiveConsumedByteClaim"),
            "one reported header witness")
        require(row["logicalPath"] == path and row["retroactiveConsumedByteClaim"] is False,
                "exact logical order and no retrospective byte claim")
        header_path(row["physicalPath"])
        require(row["logicalAliasFirstObservedAfterActionID"] in ACTION_IDS[:index + 1],
                "alias first observation occurs no later than this action")
        shared = row["sharedGNU5BytesQualifiedBeforeOwner"]
        require(type(shared) is bool, "literal shared GNU authority flag")
        byte_pin(row["pin"], 1048576, git=not shared)
        regular_metadata(row["metadata11"], row["pin"]["bytes"])
        if shared:
            require(row["byteAuthority"] == "GNU5_SUCCESSFUL_ORIGINAL_BYTE_LEDGER" and
                    row["firstByteAdmissionAfterActionID"] is None,
                    "existing GNU bytes retain only their actual prior ledger authority")
        else:
            require(row["byteAuthority"] == "FIRST_WHOLE_ADMISSION_AFTER_REPORTING_PROBE" and
                    row["firstByteAdmissionAfterActionID"] in ACTION_IDS[:index + 1],
                    "new whole bytes first admitted after their actual reporting probe")
        identity = {k: row[k] for k in ("physicalPath", "pin", "metadata11", "byteAuthority",
                    "firstByteAdmissionAfterActionID", "sharedGNU5BytesQualifiedBeforeOwner")}
        if row["physicalPath"] in physical_rows:
            same(identity, physical_rows[row["physicalPath"]], "aliases share one physical byte witness")
        else:
            physical_rows[row["physicalPath"]] = identity
    added = value["firstPhysicalAdmissionsThisAction"]
    require(all(path in physical_rows for path in added) and
            [path for path in physical_rows if path in added] == added,
            "first physical admissions are unique reported witnesses in their original order")
    fresh = {path: row for path, row in physical_rows.items()
             if not row["sharedGNU5BytesQualifiedBeforeOwner"] and
             row["firstByteAdmissionAfterActionID"] == ACTION_IDS[index]}
    require(all(path in added for path in fresh) and
            all(physical_rows[path]["sharedGNU5BytesQualifiedBeforeOwner"] or path in fresh
                for path in added), "new physical identities preserve exact first-byte timing")
    require(sum(row["pin"]["bytes"] for row in fresh.values()) == value["payloadBytesReadThisAction"],
            "one fresh whole read per newly admitted non-shared physical header")

def input_frames(value, action, parsed):
    closed(value, ("before", "after"), "before and after current inputs")
    index = action["index"]
    for phase in ("before", "after"):
        frame = closed(value[phase],
            ("schema", "phase", "actionID", "actionIndex", "gnuPair", "controls", "headers"),
            "current input frame")
        require(frame["schema"] == "pinkha-native56-osuser-current-input-check-v1" and
                frame["phase"] == phase and frame["actionID"] == action["actionId"] and
                type(frame["actionIndex"]) is int and frame["actionIndex"] == index,
                "actual frame belongs to this exact fixed action")
        gnu_frame(frame["gnuPair"])
        controls(frame["controls"])
        header_frame(frame["headers"], phase, index)
    before, after = value["before"], value["after"]
    same(before["controls"], after["controls"], "all exact control bytes and current lineages before/after")
    for key in ("consumerPin", "qualifiedOriginalSHA256", "inputPinsSHA256",
                "completedPairs", "awaitingAfter", "failed", "controlReadLimitBytes"):
        same(before["gnuPair"][key], after["gnuPair"][key], "same aggregate-owned GNU original/pair")
    require(after["gnuPair"]["controlReadBytes"] >= before["gnuPair"]["controlReadBytes"],
            "same cumulative GNU reader budget never resets")
    hb, ha = before["headers"], after["headers"]
    same(ha["reportedPaths"], parsed["paths"], "actual whole original dependency rule")
    require(ha["totalUniquePhysicalHeaders"] - hb["totalUniquePhysicalHeaders"] ==
            len(ha["firstPhysicalAdmissionsThisAction"]) and
            ha["totalLogicalHeaderPaths"] - hb["totalLogicalHeaderPaths"] ==
            sum(row["logicalAliasFirstObservedAfterActionID"] == action["actionId"]
                for row in ha["rows"]) and
            ha["totalFreshHeaderPayloadBytesRead"] - hb["totalFreshHeaderPayloadBytesRead"] ==
            ha["payloadBytesReadThisAction"],
            "monotonic physical/logical/whole-payload cumulative counters")
    return before["controls"]

def namespaces(value):
    closed(value, ("net", "user", "mnt", "pid", "ipc", "uts", "cgroup"),
           "seven actual namespace identities")
    for pair in value.values():
        require(type(pair) is list and len(pair) == 2, "namespace dev/inode pair")
        for item in pair:
            integer(item, 1, 2**64 - 1, "actual namespace identity")

def topology(value):
    closed(value, ("interfaces", "flags", "ipv4RoutesRaw", "ipv6RoutesRaw",
                   "ipv6Addresses", "stableTopology"), "complete original network observation")
    same(value["interfaces"], [[1, "lo"]], "exact one loopback device")
    flags = integer(value["flags"], 0, 65535, "loopback flags")
    require(flags & 1 and flags & 8, "only loopback is up")
    for key in ("ipv4RoutesRaw", "ipv6RoutesRaw", "ipv6Addresses"):
        require(type(value[key]) is str and len(value[key].encode("utf-8")) <= 32768,
                "bounded original route/address text")
    v4lines = value["ipv4RoutesRaw"].splitlines()
    require(value["ipv4RoutesRaw"] == "" or
            (v4lines and v4lines[0].split() ==
             ["Iface", "Destination", "Gateway", "Flags", "RefCnt", "Use",
              "Metric", "Mask", "MTU", "Window", "IRTT"]),
            "whole original IPv4 route header or exact empty representation")
    stable_v4, stable_v6 = [], []
    for line in v4lines[1:]:
        fields = line.split()
        require(len(fields) == 11 and fields[0] == "lo" and int(fields[2], 16) == 0,
                "no non-loopback IPv4 route or gateway")
        destination = ipaddress.IPv4Address(int(fields[1], 16).to_bytes(4, "little"))
        mask = ipaddress.IPv4Address(int(fields[7], 16).to_bytes(4, "little"))
        route = ipaddress.IPv4Network((str(destination), str(mask)), strict=False)
        require(route.subnet_of(ipaddress.IPv4Network("127.0.0.0/8")),
                "IPv4 routes are wholly loopback")
        stable_v4.append([fields[i] for i in (0, 1, 2, 3, 6, 7, 8, 9, 10)])
    for line in value["ipv6RoutesRaw"].splitlines():
        fields = line.split()
        require(len(fields) == 10 and fields[9] == "lo" and
                int(fields[2], 16) == int(fields[3], 16) == int(fields[4], 16) == 0,
                "no IPv6 source-specific route or gateway")
        destination, prefix, route_flags = int(fields[0], 16), int(fields[1], 16), int(fields[8], 16)
        require((destination == 1 and prefix == 128) or
                (destination == 0 and prefix == 0 and route_flags & 0x200),
                "only IPv6 loopback or original unreachable sentinel")
        stable_v6.append([fields[i] for i in (0, 1, 2, 3, 4, 5, 8, 9)])
    for line in value["ipv6Addresses"].splitlines():
        fields = line.split()
        require(len(fields) == 6 and int(fields[0], 16) == 1 and
                fields[5] == "lo" and int(fields[2], 16) == 128,
                "only IPv6 loopback address")
    same(value["stableTopology"],
         {"ipv4":sorted(stable_v4), "ipv6":sorted(stable_v6),
          "ipv6Addresses":sorted(value["ipv6Addresses"].splitlines())},
         "stable topology re-derived from complete original text")

def child_limits(value):
    closed(value, ("cpu", "addressSpace", "descriptors", "fileSize", "core"),
           "exact child resource classes")
    for key, limits in {"cpu":(4, 5), "addressSpace":(512 * 1048576, 512 * 1048576),
                        "descriptors":(64, 64), "fileSize":(131072, 131072),
                        "core":(0, 0)}.items():
        row = closed(value[key], ("before", "after"), "original resource limit transition")
        require(type(row["before"]) is list and len(row["before"]) == 2 and
                type(row["after"]) is list and len(row["after"]) == 2,
                "actual soft/hard limit pairs")
        for item in row["before"]:
            integer(item, -1, 2**64 - 1, "inherited resource limit")
        expected = [bound if old == -1 else min(bound, old)
                    for old, bound in zip(row["before"], limits)]
        same(row["after"], expected, "limits are lowered exactly, never raised")
        require(0 <= expected[0] <= expected[1] and
                (expected[0] > 0 or limits[0] == 0),
                "unchanged positive admission and zero core allowance")

def driver_library(row, expected, library=False):
    closed(row, ("path", "bytes", "sha256", "identity", "atimeNSBeforeLoad",
                "atimeNSAfterLoad") if library else
                ("path", "bytes", "sha256", "identity", "atimeNSBeforeLoad"),
                "actual feeder tool descriptor witness")
    require(row["path"] == expected["path"], "exact descriptor tool path")
    same({"bytes":row["bytes"], "sha256":row["sha256"]},
         {k:expected["pin"][k] for k in ("bytes", "sha256")},
         "whole actual tool bytes match original current input witness")
    full = expected["metadata11"]
    wanted = [int(full[i]) for i in (0, 1, 2, 3, 4, 5, 6, 9, 10)]
    same(row["identity"], wanted, "actual descriptor data identity maps to exact full11")
    require(type(row["atimeNSBeforeLoad"]) is int and
            row["atimeNSBeforeLoad"] == int(full[8]),
            "actual before-load atime from the same original full11")
    if library:
        require(type(row["atimeNSAfterLoad"]) is int and
                row["atimeNSAfterLoad"] == int(full[8]),
                "exact library atime retained through load and current after audit")

def mapping_checks(mapping, request, original, action, current, result):
    closed(mapping, MAPPING_KEYS, "complete pre-exec mapping")
    require(mapping["schema"] == "pinkha-native56-osuser-fixed-exec-v1" and
            mapping["status"] == "PRE_EXEC_ONLY_REQUIRES_ORIGINAL_F9_AND_FINAL_CURRENT_INPUTS"
            and mapping["actionID"] == action["actionId"] and
            type(mapping["actionIndex"]) is int and mapping["actionIndex"] == action["index"],
            "exact original fixed-action mapping")
    for key in ("packetPin", "policyPin", "feederPin"):
        same(mapping[key], request[key], "same source-pinned request/mapping")
    same(mapping["requestPin"], original["request"]["pin"], "actual original request byte identity")
    same(metadata(mapping["requestMetadata11"]), original["request"]["custody"]["before"],
         "same original request full11 through feeder and final read")
    same(metadata(mapping["feederMetadata11"]), current["feeder"]["metadata11"],
         "same installed exact feeder full11")
    for key, wanted in (
        ("originalF9Argv", original["originalF9Argv"]), ("gccArgv", action["argv"]),
        ("cwd", CWD), ("cwdMetadata11", current["cwd"]["metadata11"]),
        ("environment", EXPECTED_ENVIRONMENT), ("stdinPin", action["stdin"]),
        ("outputOwner5", request["outputOwner5"])):
        same(mapping[key], wanted, "exact mapped " + key)
    absolute(mapping["observedPythonExecutable"])
    same(mapping["observedSysArgv"], original["originalF9Argv"][3:],
         "actual observed feeder argv joins complete original f9 argv")
    require(mapping["originalF9ArgvRequiresParentRawJoin"] is True and
            mapping["stdinIsAnonymousSealedMemory"] is True and
            type(mapping["stdinSeals"]) is int and mapping["stdinSeals"] == 15 and
            type(mapping["stdinOffset"]) is int and mapping["stdinOffset"] == 0,
            "exact immutable anonymous stdin, fully rewound")
    for key in ("pid", "pgid", "sid"):
        integer(mapping[key], 1, 2**31 - 1, "actual original feeder " + key)
        require(mapping[key] == result["pid"], "same f9-owned leader, process group and session")
    integer(mapping["parentPID"], 1, 2**31 - 1, "actual feeder parent")
    require(mapping["parentPID"] == request["callerPID"] and
            mapping["parentPID"] != mapping["pid"], "exact request owner is actual feeder parent")
    driver_library(mapping["driverFromRequiredParentPin"], current["driver"])
    driver_library(mapping["policyLibrary"], current["library"], library=True)
    same(metadata(mapping["driverFull11BeforeExec"]), current["driver"]["metadata11"],
         "whole original driver full11 immediately before exec")
    namespaces(mapping["beforeNamespaces"])
    namespaces(mapping["afterNamespaces"])
    same(mapping["beforeNamespaces"], request["callerNamespaces"], "actual caller namespace inheritance")
    require(mapping["onlyNetworkNamespaceChanged"] is True and
            mapping["afterNamespaces"]["net"] != mapping["beforeNamespaces"]["net"] and
            all(mapping["afterNamespaces"][name] == mapping["beforeNamespaces"][name]
                for name in mapping["beforeNamespaces"] if name != "net"),
            "only the one owned child's network namespace changes")
    inherited = closed(mapping["inheritedDescriptors"],
        ("observedDescriptorCount", "closedAboveStderr", "remaining",
         "noInheritedNetworkOrNamespaceDescriptors"), "actual inherited descriptors")
    integer(inherited["observedDescriptorCount"], 3, 64, "observed descriptor count")
    integer(inherited["closedAboveStderr"], 0, 61, "closed inherited extra descriptors")
    require(inherited["closedAboveStderr"] == inherited["observedDescriptorCount"] - 3 and
            inherited["noInheritedNetworkOrNamespaceDescriptors"] is True and
            type(inherited["remaining"]) is list and len(inherited["remaining"]) == 3,
            "only three original standard descriptors remain")
    for fd, row in enumerate(inherited["remaining"]):
        closed(row, ("fd", "mode", "target"), "actual inherited standard descriptor")
        require(type(row["fd"]) is int and row["fd"] == fd, "exact stdio order")
        integer(row["mode"], 0, 65535, "actual stdio mode")
        if fd == 0:
            require(row["mode"] & 0o170000 == 0o020000 and row["target"] == "/dev/null",
                    "original f9 stdin before sealed-memory replacement")
        else:
            require(row["target"] == original["log"]["custody"]["path"] and
                    row["mode"] == int(original["log"]["custody"]["before"][2]),
                    "stdout and stderr map to this exact original combined log")
    for key in ("networkBeforeControls", "networkAfterControls"):
        topology(mapping[key])
    for key in ("interfaces", "flags", "stableTopology"):
        same(mapping["networkBeforeControls"][key], mapping["networkAfterControls"][key],
             "unchanged constrained topology through actual policy controls")
    caps = mapping["capabilityNumbersDropped"]
    require(type(caps) is list and 1 <= len(caps) <= 64,
            "complete bounded supported capability enumeration")
    same(caps, list(range(len(caps))), "contiguous actual supported capabilities all dropped")
    require(type(mapping["securebits"]) is int and mapping["securebits"] == 239,
            "irreversible original securebits policy")
    status = closed(mapping["restrictedStatus"],
        ("CapInh", "CapPrm", "CapEff", "CapBnd", "CapAmb", "NoNewPrivs", "Seccomp",
         "Seccomp_filters"), "actual restricted process status")
    for key in ("CapInh", "CapPrm", "CapEff", "CapBnd", "CapAmb"):
        require(type(status[key]) is str and 0 < len(status[key]) <= 64 and
                all(c in "0123456789abcdefABCDEF" for c in status[key]) and
                int(status[key], 16) == 0, "all actual capability sets remain zero")
    require(status["NoNewPrivs"] == "1" and status["Seccomp"] == "2" and
            status["Seccomp_filters"] == str(request["callerSeccompFilters"] + 1),
            "one genuinely armed inherited filter and no privilege gain")
    same(mapping["positiveLoopbackControls"],
         [{"family":2, "tcpRoundTrip":True, "udpReceived":True},
          {"family":10, "tcpRoundTrip":True, "udpReceived":True}],
         "actual IPv4 and IPv6 loopback transport controls")
    negative_names = [
        ("non-loopback-tcp-2", 101), ("non-loopback-udp-2", 101),
        ("non-loopback-tcp-10", 101), ("non-loopback-udp-10", 101),
        ("socket-unix", 1), ("socket-packet", 1), ("socket-vsock", 1),
        ("socket-raw-ipv4", 1), ("socketpair-invalid-result-pointer", 1),
        ("setns-invalid-fd", 1), ("unshare-zero", 1),
        ("clone3-invalid-arguments", 38), ("io_uring_setup-invalid-arguments", 1),
        ("pidfd_getfd-invalid-arguments", 1)]
    same(mapping["negativeControls"],
         [{"control":name, "errno":number, "passed":True} for name, number in negative_names],
         "all fourteen exact original negative controls")
    require(type(mapping["syscallRuleCount"]) is int and mapping["syscallRuleCount"] == 109 and
            mapping["syscallRulesSHA256"] ==
            "fd40bf0af597b39519f87243ca03767475e873e608354bb8058bd67a65c8b4a3",
            "whole fixed syscall-rule identity")
    same(mapping["deniedSyscalls"], DENIED_SYSCALLS, "unchanged syscall deny vector")
    same(mapping["namespaceCloneBitsDenied"],
         [128, 131072, 33554432, 67108864, 134217728, 268435456, 536870912, 1073741824],
         "unchanged namespace clone restrictions")
    require(mapping["samePIDFdExec"] is True and
            type(mapping["additionalChildrenCreatedByFeeder"]) is int and
            mapping["additionalChildrenCreatedByFeeder"] == 0 and
            type(mapping["combinedOriginalLogLimitBytes"]) is int and
            mapping["combinedOriginalLogLimitBytes"] == 131072 and
            type(mapping["execCountAtReceipt"]) is int and mapping["execCountAtReceipt"] == 0 and
            mapping["runtimeAcceptance"] is False and
            mapping["generatedCOrHeaderAcceptance"] is False,
            "pre-exec-only mapping retains its exact limited authority")
    require(finite(mapping["setupSecondsBeforeReceipt"], "actual feeder setup duration") <= 5,
            "original five-second setup deadline")
    child_limits(mapping["childLimits"])

def qualify_owned_original(action, original):
    """Join one real owned observation; no process, filesystem or live PID access."""
    require(type(action) is dict and type(action.get("index")) is int and
            0 <= action["index"] < 7, "one exact action index")
    index = action["index"]
    require(hashlib.sha256(canonical(action)).hexdigest() == ACTION_SHA256[index] and
            action["actionId"] == ACTION_IDS[index], "whole immutable action declaration")
    same(pin(action["stdinUTF8"].encode("utf-8")), action["stdin"], "entire fixed public stdin")
    closed(original, ("schema", "actionID", "argv", "cwd", "packetPin", "feederPin", "f9Pin",
        "originalF9Argv", "request", "started", "result", "mapping", "log",
        "inputChecks", "runtimeAuthority"), "complete original owner envelope")
    require(original["schema"] == "pinkha-native56-osuser-owned-original-v1" and
            original["actionID"] == action["actionId"] and original["cwd"] == CWD and
            original["runtimeAuthority"] is False, "exact observation with no runtime authority")
    same(original["argv"], action["argv"], "separate exact GCC action vector")
    for field, source in (("packetPin", "packet"), ("feederPin", "feeder"), ("f9Pin", "f9")):
        same(original[field], PINS[source], "whole source-pinned original declaration")
    folder = OUTPUT + "/osuser-observation-%d" % index
    names = {"request":OUTPUT + "/osuser-request-%d.json" % index,
             "mapping":OUTPUT + "/osuser-exec-%d.json" % index,
             "started":folder + "/started.json", "result":folder + "/result.json",
             "log":folder + "/original.log"}
    decoded = {}
    file_ids = []
    for key, path in names.items():
        decoded[key] = original_body(original[key], path, 131072 if key == "log" else 32768,
                                     parse=key != "log")
        file_ids.append(tuple(original[key]["custody"]["before"][:2]))
    require(len(set(file_ids)) == 5, "five distinct single-link original artifacts")
    request, started, result, mapping = (decoded[k] for k in ("request", "started", "result", "mapping"))
    rp = original["request"]["pin"]
    argv = ["/usr/bin/python3", "-I", "-B", FEEDER, "--action", action["actionId"],
            "--request-bytes", str(rp["bytes"]), "--request-sha256", rp["sha256"],
            "--request-git", rp["gitBlob"]]
    same(original["originalF9Argv"], argv, "exact full original digest-bearing f9 invocation")
    closed(request, ("schema", "actionID", "packetPin", "feederPin", "policyPin",
        "f9ArgvPrefix", "gccArgv", "stdinPin", "cwd", "cwdMetadata11", "environment",
        "driver", "library", "outputOwner5", "callerPID", "callerNamespaces",
        "callerSeccompFilters"), "exact original fixed-exec request")
    require(request["schema"] == "pinkha-native56-osuser-fixed-exec-request-v1" and
            request["actionID"] == action["actionId"] and request["cwd"] == CWD,
            "actual retained request belongs to this action")
    for key, wanted in (("packetPin", PINS["packet"]), ("feederPin", PINS["feeder"]),
                        ("policyPin", PINS["policy"]), ("f9ArgvPrefix", argv[:6]),
                        ("gccArgv", action["argv"]), ("stdinPin", action["stdin"]),
                        ("environment", EXPECTED_ENVIRONMENT)):
        same(request[key], wanted, "complete exact request " + key)
    integer(request["callerPID"], 1, 2**31 - 1, "actual requesting parent")
    integer(request["callerSeccompFilters"], 0, 64, "actual inherited filter count")
    namespaces(request["callerNamespaces"])
    owner = request["outputOwner5"]
    require(type(owner) is list and len(owner) == 5 and
            all(type(v) is str and v.isascii() and v.isdecimal() and
                str(int(v)) == v and len(v) <= 30 for v in owner),
            "actual canonical five-field output owner")
    require(int(owner[0]) > 0 and int(owner[1]) > 0 and owner[2:] == ["16832", "0", "0"] and
            all(original[key]["custody"]["before"][0] == owner[0] for key in names),
            "all original files belong to the actual private output device")
    closed(started, ("pid", "argv", "cwd", "at"), "entire original f9 start envelope")
    closed(result, ("argv", "cwd", "exitCode", "stopReason", "processGroupAbsent",
        "forcedCleanup", "signals", "cleanupErrors", "unreapedLeaderDuringGroupCleanup",
        "pid", "pgid", "absenceObservedAtSeconds", "seconds", "logSHA256"),
        "entire normal original f9 result")
    for row in (started, result):
        same(row["argv"], argv, "complete original f9 argv")
        require(row["cwd"] == CWD, "original cwd")
        integer(row["pid"], 1, 2**31 - 1, "original child identity")
    integer(result["pgid"], 1, 2**31 - 1, "original owned process group")
    require(started["pid"] == result["pid"] == result["pgid"] and
            type(result["exitCode"]) is int and result["exitCode"] == 0 and
            result["stopReason"] is None and result["processGroupAbsent"] is True and
            result["forcedCleanup"] is False and result["signals"] == [] and
            result["cleanupErrors"] == [] and result["unreapedLeaderDuringGroupCleanup"] is True,
            "one actual normally reaped child and positively absent group with no cleanup failure")
    require(finite(started["at"], "original wall-clock start") > 0 and
            finite(result["absenceObservedAtSeconds"], "original absence observation") <=
            finite(result["seconds"], "original full f9 lifetime"),
            "original timing fields retained without invented start ticks")
    require(result["logSHA256"] == original["log"]["pin"]["sha256"],
            "original f9 digest joins complete original combined output")
    parsed = parse_dependency_log(decoded["log"], action)
    current = input_frames(original["inputChecks"], action, parsed)
    same(metadata(request["cwdMetadata11"]), current["cwd"]["metadata11"],
         "same actual before/current CWD")
    for key in ("driver", "library"):
        row = closed(request[key], ("path", "bytes", "sha256", "metadata11"), "requested tool")
        same(row, {"path":current[key]["path"], "bytes":current[key]["pin"]["bytes"],
                   "sha256":current[key]["pin"]["sha256"],
                   "metadata11":current[key]["metadata11"]},
             "actual request binds the complete currently admitted tool")
    mapping_checks(mapping, request, original, action, current, result)
    frames = original["inputChecks"]
    report = {
        "schema":"pinkha-native56-osuser-owned-original-qualification-v1",
        "status":"QUALIFIED_OWNED_DEPENDENCY_OBSERVATION_ONLY",
        "actionID":action["actionId"], "actionIndex":index,
        "actionCanonicalSHA256":ACTION_SHA256[index],
        "sourcePins":PINS,
        "originals":{key:{"pin":original[key]["pin"], "custody":original[key]["custody"]}
                     for key in names},
        "originalF9Argv":argv, "gccArgv":action["argv"], "cwd":CWD,
        "originalStarted":started, "originalResult":result,
        "samePIDPreExecMappingJoined":True, "kernelExecTrace":False,
        "executionInterpretation":"Normal zero-exit f9 plus the exact feeder's sole successful fd-exec path and matching dependency output substantiate this observation. The mapping itself was written before exec and is not a kernel exec trace.",
        "currentInputFramePins":{phase:pin(canonical(frames[phase])) for phase in ("before", "after")},
        "currentControls":current,
        "gnuPairBefore":frames["before"]["gnuPair"],
        "gnuPairAfter":frames["after"]["gnuPair"],
        "dependencyRule":parsed,
        "headerWitnessSummary":{
            "reportedLogicalHeaders":len(parsed["paths"]),
            "totalLogicalHeaderPaths":frames["after"]["headers"]["totalLogicalHeaderPaths"],
            "totalUniquePhysicalHeaders":frames["after"]["headers"]["totalUniquePhysicalHeaders"],
            "payloadBytesReadThisAction":frames["after"]["headers"]["payloadBytesReadThisAction"],
            "totalFreshHeaderPayloadBytesRead":frames["after"]["headers"]["totalFreshHeaderPayloadBytesRead"],
            "freshHeaderReadLimitBytes":16777216,
            "newHeadersFirstWholeReadOnlyAfterReportingProbe":True,
            "retroactiveConsumedByteClaim":False},
        "actualPolicyControls":{"positive":2, "negative":14, "syscallRules":109,
            "onlyNetworkNamespaceChanged":True, "capabilitySetsZero":True,
            "childLimits":mapping["childLimits"]},
        "timeBoundary":"The unchanged original f9 run receives timeout=5 and the feeder has its original five-second setup timer. Original normal absence/reap timing is retained; no invented seconds<=5 replacement is used.",
        "remainingAuthority":{
            "sameConcreteAggregateAndSuccessfulGNU5OriginalRequired":True,
            "oneAggregatePairMustStillClose":True,
            "allSevenFinalOriginalAndInputAuditsRequired":True,
            "generatedCOrHeaderBodyAcceptance":False,
            "compilerOrTestAcceptance":False,
            "native56Events":0, "runtimeAuthority":False}}
    raw = canonical(report)
    require(len(raw) <= 1048576, "whole plain qualification fits the original separate lane")
    return json.loads(raw.decode("ascii"))
