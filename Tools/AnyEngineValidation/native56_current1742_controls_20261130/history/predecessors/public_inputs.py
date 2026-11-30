"""Finite native56 public inputs; source-only implementation, no entry point.

Exactly one borrowed-root reader for the pinned public input manifest. It does
not start processes, write files, discover names, or construct a GNU consumer.
Retained evidence is parsed from exact original UTF-8 with Python integer
semantics. The aggregate owns all resource gates and runtime acceptance.
"""
import copy
import fcntl
import hashlib
import json
import math
import os
import posixpath
import signal
import stat
import time

CONTRACT_PIN = {"gitBlob":"30945ee7279022cc099fb190fda5630b50f6a530","bytes":14821,"sha256":"e6c378ffa3c4616d5f52489798e51cc22c3bd0112d030ef740ed54a988c13c6c"}
MANIFEST_PIN = {"gitBlob":"eeb50818e9e1365062e141a595630370cc54dd75","bytes":2232149,"sha256":"c7ea36b944c7d61480941d43682f86febff07334e3ce4313ecd8b9d6c4abc5a2"}
CAPSULE_PIN = {"gitBlob":"c73e6df109016feb36308aba87b7f3a06f7ccb5a","bytes":1531070,"sha256":"cddcffcdb4186a791a54a2f69a2c64affc6a888aa67a59c90591e071d787f004"}
ORIGINAL_PINS = {"tool":{"gitBlob":"142d3e8f99968dbc3386b228fb97f2de5c3ce09e","bytes":2456,"sha256":"72e07a80fb9216f5e9dda0ee3a4674fe529691cc176e08a06c5ef364a8e53acb"},"stdout":{"gitBlob":"84f7000d4cf98390fa8240b7be4c81f43ae97a28","bytes":1793,"sha256":"cc9ea51fa703203054b19fdced8ba3fbaabc85a00a87d0293691c67c6df01cab"},"primary":{"gitBlob":"ef39327a781edde80eaef52a87cad83d35c053fc","bytes":1434344,"sha256":"161a2e8a0647633d214dc8f8800b0c23aea1a74aabece62fa0ec53edec011bc1"},"terminal":{"gitBlob":"12492c0cb6e8753cdb9097bd2e5b1ab7d6d37d84","bytes":1957,"sha256":"0a960587adf1327342de6b732fec41c7363204031cd70030228e6de61ea0ee7a"},"qualification":{"gitBlob":"826107dfad88876b4787105c70adc599b08f1075","bytes":10365,"sha256":"82109d494fab78830fc0d2fdcf39680b13ea7c8e840d58cf7262b76651b38adf"}}
ORIGINAL_KEYS = {"tool":["cleanup","command","cwd","duration","interpreter","ok","output","returncode","sudo"],"stdout":["allExpectedSourceBytesExact","allFinalInputMetadataExact","allProvenanceControlsFinalFull11Exact","allRetainedArtifactsExact","cacheMutation","changedMetadataRehashedInputs","childrenStarted","compilerInvocations","created","directCompilationFiles","freshWholeHashInputs","futureTestGrant","knownInputs","observedInputs","outputRoot","outputRootIdentity","ownedAllocationBytes","payloadBytesRead","primary","provenanceControlBytesRead","resourcesAfterFinalReceipts","retainedBytePinInputs","retainedBytePinsRevalidatedBytes","schema","seconds","sourceCompositionFiles","status","supportingHeaderFiles","terminalCandidate","testMethodsExecuted","uniqueSourceFiles"],"primary":["allExpectedSourceBytesExact","allFinalInputMetadataExact","allInputMetadataExactBeforeAndAfterAdmission","cacheMutation","childrenStarted","closure","compilerInvocations","deltaAdmission","directCompilationFiles","futureTestGrant","goToolFiles","headerDirectory","hermeticResolverIOClaim","identityFields","includeClosure","inputs","knownInputs","metadataBasis","moduleMetadataFiles","noOutsideClosureExpansion","observedInputCount","optionalAbsences","parentOwnerIdentities","payloadBytesRead","preservedProposal","producerSource","proposal","resourcesBefore","resourcesBeforeRetention","retainedByteEvidence","roots","schema","sdkStagedModeAuthority","secondsBeforeRetention","sourceBundle","sourceCompositionFiles","sourceMap","status","supportingHeaderFiles","testMethodsExecuted","transitiveHeaderAuthority","uniqueSourceFiles"],"terminal":["allFinalInputMetadataExact","changedMetadataRehashedInputs","compilerInvocations","freshWholeHashInputs","observedInputs","ownedAllocationBytesBeforeTerminal","payloadBytesRead","primary","provenanceControlBytesRead","provenanceControls","resourcesBeforeTerminal","retainedBytePinInputs","retainedBytePinsRevalidatedBytes","schema","status","testMethodsExecuted"],"qualification":["actual","counts","joins","originalStdout","originalTool","packet","refreshes","resources","schema","scope","source","sourceContract","sourcePeer","status","transport"]}
MANIFEST_FIXED = json.loads("{\"schema\":\"pinkha-native56-public-input-manifest-v1\",\"status\":\"SOURCE_ONLY_FIXED_INPUT_SET_NO_RUNTIME_GRANT\",\"modelManifest\":{\"gitBlob\":\"b72a4765f2a699eb474b544030becc7841a1be09\",\"bytes\":23221,\"sha256\":\"12efcb725e52cc12b82120c355e909fcc7bcb8da14db34d7b7e2fc4bd213fbc3\"},\"modelPins\":{\"SDK\":{\"gitBlob\":\"d8a7ef37e08b446ede5ba8fca8869176a39ab022\",\"bytes\":4305992,\"sha256\":\"308579d30c5a58265af8430e0bef4fa7b115c8efac91ea799b4c765620d5876e\"},\"ANY\":{\"gitBlob\":\"52e907037d00b86916b339eaee6929fd47d6cf5e\",\"bytes\":6385075,\"sha256\":\"c67c40297a046638989c04e637cb5b2f4c92b3f664a3dce4a09a522391aacab3\"}},\"modelConstructionQualification\":{\"gitBlob\":\"31f7a5b6ba239fcbc0efcbb58b45900c2ffc8f30\",\"bytes\":19417,\"sha256\":\"d2fb0e3fdc94af997d0ed1203fe218b7078ead11d00026b8d8e4f482bfe3d266\"},\"metadataQualification\":{\"gitBlob\":\"d2dd2848d5fdbb835bac7bfca182eb35f7fdcd7d\",\"bytes\":340750,\"sha256\":\"f33cb4a65f69a7c69dde615df5c11c75c092cd3c25d146c29df4b62a2c5da81b\"},\"retainedCaptureCapsule\":{\"gitBlob\":\"c73e6df109016feb36308aba87b7f3a06f7ccb5a\",\"bytes\":1531070,\"sha256\":\"cddcffcdb4186a791a54a2f69a2c64affc6a888aa67a59c90591e071d787f004\"},\"retainedCaptureQualification\":{\"gitBlob\":\"826107dfad88876b4787105c70adc599b08f1075\",\"bytes\":10365,\"sha256\":\"82109d494fab78830fc0d2fdcf39680b13ea7c8e840d58cf7262b76651b38adf\"},\"roots\":{\"root\":\"/\",\"goroot\":\"/mnt/development/toolchains/go1.27.4/go\",\"module\":\"/root/go/pkg/mod\"},\"retainedRootOwners\":{\"root\":[\"2049\",\"2\",\"16877\",\"0\",\"0\"],\"goroot\":[\"2064\",\"4718596\",\"17917\",\"1001\",\"1002\"],\"module\":[\"2049\",\"529231\",\"16877\",\"0\",\"0\"]},\"counts\":{\"uniqueRows\":4691,\"directRows\":4554,\"externalModuleRows\":124,\"goTools\":6,\"assemblySupportRows\":5,\"standardModuleRows\":2,\"knownRetainedRows\":1312,\"newByteAdmissionRows\":3379,\"excludedProjectDirectRows\":562,\"byRoot\":{\"goroot\":1448,\"module\":3243}},\"ordering\":\"ASCII absolute path ascending; all declared paths are ASCII, normalized and unique\",\"sourcePartition\":{\"completeDirectUnion\":5116,\"externalDirect\":4554,\"projectDirectExcluded\":562,\"projectRowsOwner\":\"existing 1724-file source stage plus Native56OwnedBuildFiles\",\"newAssemblyProofRequired\":true,\"oldAssemblyProof\":{\"sources\":60,\"visited\":67,\"edges\":66},\"currentDeclaredAssemblySources\":74,\"currentDirectHeaders\":10,\"currentIncludeClosureClaim\":false},\"fixedKinds\":{\"directSource\":\"Both exact module-context sourceFiles sets, union by canonical physical path with contexts/metadataFields retained\",\"effectiveGoMod\":\"Both exact module-context modules lists; use Replace.GoMod when Replace exists, otherwise GoMod; only declared module-root paths\",\"goTool\":\"Exact bin/go plus pkg/tool/linux_arm64/{asm,compile,link,vet,cgo}\",\"assemblySupport\":\"Exact five installed pkg/include headers named below; no generated go_asm.h admission\",\"standardModule\":\"Exact GOROOT/src/go.mod and go.sum\"},\"noDiscoveryOrPathExpansion\":true,\"noCacheFixtureProjectGNURead\":true,\"noSyntheticCurrentIdentity\":true}")
ROOTS = {"root":"/","goroot":"/mnt/development/toolchains/go1.27.4/go","module":"/root/go/pkg/mod"}
ROOT_OWNERS = {"root":["2049","2","16877","0","0"],"goroot":["2064","4718596","17917","1001","1002"],"module":["2049","529231","16877","0","0"]}
IDENTITY_FIELDS = ("dev", "ino", "mode", "uid", "gid", "nlink", "size", "blocks",
                   "atime_ns", "mtime_ns", "ctime_ns")
MAX_MANIFEST, MAX_CAPSULE, MAX_CONTROL = 4194304, 2097152, 6291456
MAX_FILES, MAX_FDS, MAX_OPS = 4691, 8, 2000000
MAX_PATH, MAX_DEPTH, MAX_CHUNK = 4096, 32, 131072
MAX_ORDINARY, MAX_TOOL, MAX_PAYLOAD, MAX_RETURN = 8388608, 134217728, 536870912, 8388608
OWNED_SIGNALS = {signal.SIGALRM, signal.SIGTERM, signal.SIGINT}
FILE_SCHEMA = "pinkha-native56-public-input-file-v1"
REUSED = "RETAINED_SUCCESSFUL_CAPTURE_CURRENT_FULL11_EXACT"
REHASHED = "FRESH_WHOLE_HASH_MATCHES_RETAINED_BYTES"
NEW = "FRESH_WHOLE_HASH_NEW_DECLARED_INPUT"
TOOL_PATHS = frozenset((ROOTS["goroot"] + "/bin/go",) + tuple(
    ROOTS["goroot"] + "/pkg/tool/linux_arm64/" + name
    for name in ("asm", "compile", "link", "vet", "cgo")))
SUPPORT_PATHS = frozenset(ROOTS["goroot"] + "/pkg/include/" + name for name in
    ("asm_amd64.h", "asm_ppc64x.h", "asm_riscv64.h", "funcdata.h", "textflag.h"))
STANDARD_PATHS = frozenset(ROOTS["goroot"] + "/src/" + name
                           for name in ("go.mod", "go.sum"))


def need(value, message):
    if not value:
        raise RuntimeError("native56 public inputs: " + message)


def metadata11(st):
    return [str(value) for value in (
        st.st_dev, st.st_ino, st.st_mode, st.st_uid, st.st_gid, st.st_nlink,
        st.st_size, st.st_blocks, st.st_atime_ns, st.st_mtime_ns, st.st_ctime_ns)]


def identity(value):
    need(type(value) is list and len(value) == 11 and all(
        type(item) is str and item.isascii() and item.isdecimal() and
        item == str(int(item)) and len(item) <= 30 for item in value),
        "canonical actual full11 strings")
    return list(value)


def pin(raw):
    need(type(raw) is bytes, "whole raw bytes")
    return {"gitBlob": hashlib.sha1(b"blob " + str(len(raw)).encode("ascii") +
                                   b"\0" + raw).hexdigest(),
            "bytes": len(raw), "sha256": hashlib.sha256(raw).hexdigest()}


def _hex(value, length):
    return (type(value) is str and len(value) == length and
            all(c in "0123456789abcdef" for c in value))


def _pin_shape(value):
    need(type(value) is dict and set(value) == {"gitBlob", "bytes", "sha256"} and
         type(value["bytes"]) is int and value["bytes"] >= 0 and
         _hex(value["gitBlob"], 40) and _hex(value["sha256"], 64),
         "closed whole immutable control pin")
    return value


def _pairs(pairs):
    result = {}
    for key, value in pairs:
        need(key not in result, "no duplicate JSON object keys")
        result[key] = value
    return result


def _finite_float(text):
    value = float(text)
    need(math.isfinite(value), "finite JSON scalar")
    return value


def _invalid_constant(text):
    raise RuntimeError("native56 public inputs: non-finite JSON constant")


def _json(raw):
    need(type(raw) is bytes, "exact encoded JSON bytes")
    return json.loads(raw.decode("utf-8", "strict"), object_pairs_hook=_pairs,
                      parse_int=int, parse_float=_finite_float,
                      parse_constant=_invalid_constant)


def _numeric_identity(value):
    need(type(value) is list and len(value) == 11 and
         all(type(n) is int and n >= 0 for n in value),
         "original integer full11; no floats or numeric reconstruction")
    return identity([str(n) for n in value])


def _owner(value):
    need(type(value) is list and len(value) == 5 and all(
         type(n) is str and n.isascii() and n.isdecimal() and
         len(n) <= 30 and str(int(n)) == n for n in value),
         "canonical five-field physical owner")
    return tuple(value)


def _absolute(path):
    need(type(path) is str and path.isascii() and
         0 < len(path) <= MAX_PATH and path.startswith("/") and
         not path.startswith("//") and posixpath.normpath(path) == path and
         all(ord(c) >= 32 and ord(c) != 127 for c in path) and
         "\\" not in path and len(path.split("/")) - 1 <= MAX_DEPTH,
         "bounded exact canonical ASCII absolute path")
    return path


def _raw_pin(raw, expected, maximum):
    _pin_shape(expected)
    need(type(raw) is bytes and len(raw) <= maximum and pin(raw) == expected,
         "exact complete pinned received control bytes")
    return _json(raw)


def _original_artifact(row, expected_pin, stdout_row):
    need(type(row) is dict and set(row) ==
         {"gitBlob", "bytes", "sha256", "path", "identity11"},
         "closed qualified original artifact")
    need({k: row[k] for k in ("gitBlob", "bytes", "sha256")} == expected_pin,
         "qualified original artifact whole pin")
    need(type(stdout_row) is dict and set(stdout_row) ==
         {"bytes", "identity", "path", "sha256"},
         "closed original stdout artifact")
    need(row["path"] == stdout_row["path"] and
         row["bytes"] == stdout_row["bytes"] and
         row["sha256"] == stdout_row["sha256"] and
         identity(row["identity11"]) == _numeric_identity(stdout_row["identity"]),
         "original artifact path/full11/bytes/hash join")
    need(int(row["identity11"][6]) == row["bytes"],
         "original artifact full size")


def qualify_retained(capsule_raw, checkpoint):
    """Qualify only the five fixed old originals, never a new runtime."""
    checkpoint()
    capsule = _raw_pin(capsule_raw, CAPSULE_PIN, MAX_CAPSULE)
    need(type(capsule) is dict and set(capsule) == {
        "schema", "status", "identityEncoding", "originals",
        "noFutureNativeOrGNUAdmission", "noRetainedPayloadDuplication"},
        "closed retained capsule")
    need(capsule["schema"] ==
         "pinkha-native56-public-input-retained-capture-capsule-v1" and
         capsule["status"] ==
         "EXACT_ORIGINAL_SUCCESSFUL_CAUSAL827_CAPTURE_REUSE_BASIS_ONLY" and
         capsule["noFutureNativeOrGNUAdmission"] is True and
         capsule["noRetainedPayloadDuplication"] is True and
         type(capsule["originals"]) is dict and
         set(capsule["originals"]) == set(ORIGINAL_PINS),
         "only the fixed successful capture custody")
    parsed, originals = {}, {}
    for role in ("tool", "stdout", "primary", "terminal", "qualification"):
        checkpoint()
        row = capsule["originals"][role]
        need(type(row) is dict and set(row) ==
             {"gitBlob", "bytes", "sha256", "utf8"} and
             type(row["utf8"]) is str, "closed exact raw-original capsule row")
        expected = ORIGINAL_PINS[role]
        need({k: row[k] for k in expected} == expected,
             "fixed original role pin")
        raw = row["utf8"].encode("utf-8", "strict")
        obj = _raw_pin(raw, expected, MAX_CAPSULE)
        need(type(obj) is dict and set(obj) == set(ORIGINAL_KEYS[role]),
             "closed exact original schema keys")
        parsed[role], originals[role] = obj, raw
    tool, out, primary, terminal, qual = (
        parsed[k] for k in ("tool", "stdout", "primary", "terminal", "qualification"))
    need(tool["ok"] is True and type(tool["returncode"]) is int and
         tool["returncode"] == 0 and tool["interpreter"] == "python3" and
         tool["sudo"] is False and tool["cleanup"] is True and
         tool["cwd"] == "/mnt/development/projects" and
         type(tool["output"]) is str and
         tool["output"].encode("utf-8", "strict") == originals["stdout"],
         "genuine successful provider and exact original stdout")
    need(qual["schema"] == "pinkha-causal6-sdk827-delta-capture-root-qualification-v1" and
         qual["status"] == "QUALIFIED_ORIGINAL_SUCCESSFUL_CAPTURE_AND_COMPLETE_ORIGINAL_ARTIFACTS" and
         qual["originalTool"] == ORIGINAL_PINS["tool"] and
         qual["originalStdout"] == ORIGINAL_PINS["stdout"],
         "Root qualification of the same fixed original")
    actual = qual["actual"]
    need(actual["returncode"] == 0 and actual["isolatedPythonFlagClaim"] is False and
         actual["originalProviderCommand"] == tool["command"] and
         actual["durationSeconds"] == tool["duration"],
         "actual runpy provider lineage, not an invented isolated invocation")
    command = tool["command"]
    source = primary["producerSource"]
    need(type(command) is list and len(command) == 10 and
         command[:3] == ["python3", "-c",
             "import runpy, sys; sys.argv = sys.argv[1:]; runpy.run_path(sys.argv[0], run_name='__main__')"] and
         command[3] == source["path"] and command[4:] == [
             "--source-bytes", str(source["bytes"]), "--source-sha256",
             source["sha256"], "--source-git-blob", source["gitBlob"]] and
         {k: source[k] for k in ("gitBlob", "bytes", "sha256")} == qual["source"],
         "exact original provider argv/source binding")
    need(out["schema"] == "pinkha-causal6-sdk827-delta-source-tool-capture-qualified-stdout-v1" and
         out["status"] == "PASS_READONLY_CAUSAL6_SDK827_DELTA_CAPTURE_NO_COMPILER" and
         primary["schema"] == "pinkha-causal6-sdk827-delta-source-tool-byte-capture-v1" and
         primary["status"] == "PROVISIONAL_REQUIRES_ORIGINAL_SUCCESSFUL_JOB_AND_FINAL_STDOUT" and
         terminal["schema"] == "pinkha-causal6-sdk827-delta-source-tool-capture-terminal-v1" and
         terminal["status"] == "CANDIDATE_REQUIRES_ORIGINAL_SUCCESSFUL_JOB_AND_QUALIFIED_STDOUT",
         "final original success with provisional artifact labels preserved")
    for name in ("allExpectedSourceBytesExact", "allFinalInputMetadataExact",
                 "allProvenanceControlsFinalFull11Exact", "allRetainedArtifactsExact"):
        need(out[name] is True, "original final source/control/input flags")
    for name in ("allExpectedSourceBytesExact", "allFinalInputMetadataExact",
                 "allInputMetadataExactBeforeAndAfterAdmission", "noOutsideClosureExpansion"):
        need(primary[name] is True, "original complete primary flags")
    need(terminal["allFinalInputMetadataExact"] is True and
         all(type(v) is bool and v for v in qual["joins"].values()),
         "all exact original qualification joins")
    for item in (out, primary):
        need(item["cacheMutation"] is False and item["futureTestGrant"] is False and
             all(type(item[k]) is int and item[k] == 0 for k in
                 ("childrenStarted", "compilerInvocations", "testMethodsExecuted")),
             "zero original compiler/tests/children and no cache mutation or future grant")
    need(terminal["compilerInvocations"] == terminal["testMethodsExecuted"] == 0 and
         qual["scope"] == {
             "compilerInvocations": 0, "testMethodsExecuted": 0, "childrenStarted": 0,
             "sourceOrCacheMutation": False, "futureRuntimeAdmission": False,
             "wholeNativeAcceptance": False, "cloudOrAccountAction": False},
         "original read-only scope")
    for name in ("allOriginalChunksNontruncatedExitZero",
                 "completeGzipCRCISIZEEOFAndRawSHA256Git",
                 "allRootAndLeafFull11Continuous", "zeroTargetWrites", "zeroChildren"):
        need(qual["transport"][name] is True, "original artifact custody transport")
    _original_artifact(actual["primary"], ORIGINAL_PINS["primary"], out["primary"])
    _original_artifact(actual["terminal"], ORIGINAL_PINS["terminal"], out["terminalCandidate"])
    need(terminal["primary"] == out["primary"] and
         out["outputRoot"] == actual["outputRoot"] and
         _numeric_identity(out["outputRootIdentity"]) == identity(actual["rootBirthIdentity11"]) and
         actual["rootOwner"] == actual["rootBirthIdentity11"][:5] and
         out["ownedAllocationBytes"] == actual["ownedAllocationBytes"] == 1445888 and
         out["created"] == ["source-inputs.json", "terminal-candidate.json"],
         "original output owner and both artifact identities")
    expected_counts = {
        "known": 2132, "observed": 2141, "direct": 1330, "sourceComposition": 827,
        "SDKBytes": 7738111, "sourceFiles": 2114, "tools": 5, "moduleMetadata": 12,
        "fresh": 829, "reused": 1312, "changedMetadataRehashed": 2,
        "freshPayloadBytes": 7741799, "retainedBytePinBytes": 77050084,
        "aggregateBytes": 84791883, "controlBytes": 1606245}
    need(qual["counts"] == expected_counts and
         primary["identityFields"] == list(IDENTITY_FIELDS),
         "exact original counts and full11 field meanings")
    common_counts = {
        "knownInputs": 2132, "directCompilationFiles": 1330,
        "sourceCompositionFiles": 827, "uniqueSourceFiles": 2114,
        "supportingHeaderFiles": 1, "payloadBytesRead": 7741799}
    need(all(primary[k] == v and out[k] == v for k, v in common_counts.items()) and
         primary["observedInputCount"] == out["observedInputs"] == terminal["observedInputs"] == 2141 and
         primary["goToolFiles"] == 5 and primary["moduleMetadataFiles"] == 12,
         "whole primary/stdout/terminal count join")
    delta = primary["deltaAdmission"]
    for key, value in (("retainedBytePinInputs", 1312), ("freshWholeHashInputs", 829),
                       ("changedMetadataRehashedInputs", 2),
                       ("retainedBytePinsRevalidatedBytes", 77050084),
                       ("provenanceControlBytesRead", 1606245)):
        need(delta[key] == out[key] == terminal[key] == value,
             "same original delta classification and control accounting")
    need(delta["freshPayloadBytesRead"] == 7741799 and
         delta["aggregateAdmittedInputBytes"] == 84791883 and
         delta["allNewSDKFilesFreshWholeHashes"] is True and
         delta["currentFull11IncludesAtime"] is True and
         delta["historicalStage10AtimeIsNotReusedByteAuthority"] is True and
         delta["provenanceControls"] == terminal["provenanceControls"],
         "original byte authority and exact provenance controls")
    rows = primary["inputs"]
    need(type(rows) is list and len(rows) == 2141, "all original input rows")
    old, role_counts, aggregate = {}, {}, 0
    for row in rows:
        checkpoint()
        need(type(row) is dict, "original input object")
        path = _absolute(row["path"])
        need(path not in old and type(row["bytes"]) is int and
             row["bytes"] >= 0 and _hex(row["sha256"], 64),
             "unique complete original actual input byte pin")
        if row["expectedBytes"] is None:
            need(row["expectedSHA256"] is None and row["expectedMode"] is None and
                 row["role"] in ("fixed-optional-support", "assembler-support-header") and
                 row["byteAdmission"] == "RETAINED_BYTE_PIN_CURRENT_FULL11_EXACT",
                 "preserved original optional/support expectation nulls")
        else:
            need(type(row["expectedBytes"]) is int and
                 row["bytes"] == row["expectedBytes"] and
                 row["sha256"] == row["expectedSHA256"] and
                 type(row["expectedMode"]) is int and 0 <= row["expectedMode"] <= 0o7777,
                 "original declared expected byte/mode pin")
        meta = _numeric_identity(row["identity"])
        need(stat.S_ISREG(int(meta[2])) and int(meta[5]) == 1 and
             int(meta[6]) == row["bytes"] and
             (row["expectedMode"] is None or
              stat.S_IMODE(int(meta[2])) == row["expectedMode"]),
             "original regular single-link full11 and declared mode authority")
        old[path] = {"metadata11": tuple(meta), "bytes": row["bytes"],
                     "sha256": row["sha256"], "expectedMode": row["expectedMode"]}
        role_counts[row["role"]] = role_counts.get(row["role"], 0) + 1
        aggregate += row["bytes"]
    need(role_counts == {"go-tool": 5, "goroot": 948, "assembler-transitive-header": 1,
         "module-metadata": 12, "module": 339, "sdk-composition": 827,
         "fixed-optional-support": 4, "assembler-support-header": 5} and
         aggregate == 84791883, "original complete path partition and byte sum")
    need(primary["includeClosure"]["assemblySources"] == 60 and
         primary["includeClosure"]["visitedFiles"] == 67 and
         len(primary["includeClosure"]["edges"]) == 66,
         "preserved historical include proof only; no current74 claim")
    checkpoint()
    return {"rows": old, "ancestorOwners": primary["parentOwnerIdentities"],
            "roots": primary["roots"], "primaryPin": dict(ORIGINAL_PINS["primary"]),
            "qualificationPin": dict(ORIGINAL_PINS["qualification"])}


def validate_manifest(manifest_raw, retained, checkpoint):
    checkpoint()
    manifest = _raw_pin(manifest_raw, MANIFEST_PIN, MAX_MANIFEST)
    need(type(manifest) is dict and set(manifest) ==
         set(MANIFEST_FIXED) | {"rows", "knownAncestorOwners"},
         "closed fixed public manifest keys")
    need({k: manifest[k] for k in MANIFEST_FIXED} == MANIFEST_FIXED,
         "exact immutable manifest declarations, roots, scope and limits")
    rows = manifest["rows"]
    need(type(rows) is list and len(rows) == MAX_FILES, "exact 4691 declared paths")
    order, entries, directories = [], {}, {"/"}
    kinds, roots, reused = {}, {}, 0
    for row in rows:
        checkpoint()
        need(type(row) is dict and set(row) == {
             "path", "root", "relativePath", "kinds", "contexts", "metadataFields",
             "retainedPath", "retainedBytePin"}, "closed declared file row")
        path = _absolute(row["path"])
        root = row["root"]
        need(root in ("goroot", "module") and type(row["relativePath"]) is str and
             path == ROOTS[root] + "/" + row["relativePath"] and
             path.startswith(ROOTS[root] + "/") and path not in entries,
             "only one canonical public-root file, no project or GNU scope")
        need(type(row["kinds"]) is list and len(row["kinds"]) == 1 and
             row["kinds"][0] in {"direct-source", "effective-go-mod", "go-tool",
                                 "assembly-support", "standard-module"},
             "one exact declared input kind")
        kind = row["kinds"][0]
        for key, allowed in (("contexts", {"ANY", "SDK"}),
                             ("metadataFields", {"GoFiles", "CgoFiles", "CFiles",
                                                  "HFiles", "SFiles", "EmbedFiles"})):
            value = row[key]
            need(type(value) is list and all(type(x) is str and x in allowed for x in value) and
                 value == sorted(set(value)), "closed ordered context/metadata membership")
        if kind == "direct-source":
            need(row["contexts"] and row["metadataFields"], "actual direct source contexts")
        elif kind == "effective-go-mod":
            need(root == "module" and row["contexts"] and row["metadataFields"] == [],
                 "effective module metadata in its exact declared module root")
        else:
            need(root == "goroot" and row["contexts"] == row["metadataFields"] == [],
                 "fixed tool/support/standard-module declarations")
        need((kind == "go-tool") == (path in TOOL_PATHS) and
             (kind == "assembly-support") == (path in SUPPORT_PATHS) and
             (kind == "standard-module") == (path in STANDARD_PATHS),
             "exact six tools, five support headers and two standard module files")
        old = retained["rows"].get(path)
        if row["retainedPath"] is None:
            need(row["retainedBytePin"] is None, "new path has no invented old byte witness")
        else:
            need(row["retainedPath"] == path and old is not None and
                 type(row["retainedBytePin"]) is dict and
                 row["retainedBytePin"] == {"bytes": old["bytes"], "sha256": old["sha256"]},
                 "declared retained byte pin equals the exact original primary row")
            reused += 1
        entries[path] = row
        order.append(path)
        kinds[kind] = kinds.get(kind, 0) + 1
        roots[root] = roots.get(root, 0) + 1
        current = posixpath.dirname(path)
        while True:
            directories.add(current)
            if current == "/":
                break
            current = posixpath.dirname(current)
    need(order == sorted(order) and kinds == {
        "direct-source": 4554, "effective-go-mod": 124, "go-tool": 6,
        "assembly-support": 5, "standard-module": 2} and
        roots == {"goroot": 1448, "module": 3243} and reused == 1312,
        "exact whole manifest membership and retained/new partition")
    known = manifest["knownAncestorOwners"]
    need(type(known) is dict and len(known) == 276 and len(directories) == 1435,
         "finite exact declared ancestor set; no enumeration")
    owners = {}
    for path, value in known.items():
        checkpoint()
        _absolute(path)
        need(path in directories, "only a declared file's literal ancestor")
        owner = _owner(value)
        raw = retained["ancestorOwners"].get(path)
        need(type(raw) is list and len(raw) == 5 and
             all(type(v) is int and v >= 0 for v in raw) and
             tuple(str(v) for v in raw) == owner,
             "known owner joins exact original physical namespace")
        owners[path] = owner
    for root, path in ROOTS.items():
        need(path in owners and list(owners[path]) == ROOT_OWNERS[root],
             "fixed root retains its exact original first-five identity")
        if root != "root":
            need(retained["roots"][root]["path"] == path and
                 _numeric_identity(retained["roots"][root]["identity"])[:5] == ROOT_OWNERS[root],
                 "original root row and manifest owner join")
    checkpoint()
    return tuple(order), entries, frozenset(directories), owners


def _plain(value):
    if type(value) is dict:
        return {k: _plain(v) for k, v in value.items()}
    if type(value) in (list, tuple):
        return [_plain(v) for v in value]
    need(value is None or type(value) in (str, int, bool, float),
         "owned plain JSON evidence value")
    return value


class Native56PublicInputs:
    """Serial reader over the exact fixed manifest and three borrowed roots.

    Directory first-five identities are fixed for this owner. Directory full11
    snapshots must agree within each observation, while separate observations
    may record new directory times. Admitted file full11 never changes.
    """

    def __init__(self, root_fds, root_identities, manifest_raw,
                 retained_capsule_raw, deadline, checkpoint):
        self._opened = {}
        self._unregistered = None
        self._failed, self._closed, self._busy = False, False, False
        self._error, self._close_errors = None, []
        self._operations, self._payload_bytes, self._read_requests = 0, 0, 0
        self._files, self._pending = {}, None
        self._new_count = self._reuse_count = self._rehash_count = 0
        self._whole_read_calls = self._metadata_observations = 0
        self._complete_audits = self._partial_audits = 0
        self._admission_started = self._admitted_all = False
        self._namespace_owners, self._namespace_snapshots = {}, {}
        self._root_fds, self._root_birth = {}, {}
        self._order, self._declarations = (), {}
        self._allowed_directories = frozenset()
        self._old = {}
        try:
            need(callable(checkpoint) and type(deadline) in (int, float) and
                 math.isfinite(deadline) and time.monotonic() < deadline,
                 "existing absolute owner deadline and checkpoint")
            self._deadline, self._checkpoint = deadline, checkpoint
            self._tick()
            need(type(root_fds) is dict and type(root_identities) is dict and
                 set(root_fds) == set(root_identities) == set(ROOTS) and
                 all(type(fd) is int and fd >= 3 for fd in root_fds.values()) and
                 len(set(root_fds.values())) == 3,
                 "exactly three distinct actual borrowed root descriptors")
            self._root_fds = dict(root_fds)
            self._root_birth = {k: tuple(identity(root_identities[k])) for k in ROOTS}
            need(type(manifest_raw) is bytes and type(retained_capsule_raw) is bytes and
                 len(manifest_raw) <= MAX_MANIFEST and
                 len(retained_capsule_raw) <= MAX_CAPSULE and
                 len(manifest_raw) + len(retained_capsule_raw) <= MAX_CONTROL,
                 "prospective fixed received-control budget")
            retained = qualify_retained(retained_capsule_raw, self._tick)
            order, entries, directories, owners = validate_manifest(
                manifest_raw, retained, self._tick)
            self._order, self._declarations = order, entries
            self._allowed_directories = directories
            self._namespace_owners = dict(owners)
            self._old = {path: retained["rows"][path] for path in order
                         if entries[path]["retainedPath"] is not None}
            for key in ROOTS:
                fd = self._root_fds[key]
                meta = self._fstat(fd)
                self._tick()
                flags = fcntl.fcntl(fd, fcntl.F_GETFL)
                self._tick()
                inheritable = os.get_inheritable(fd)
                need(meta == self._root_birth[key] and
                     meta[:5] == tuple(ROOT_OWNERS[key]) and
                     stat.S_ISDIR(int(meta[2])) and
                     (flags & os.O_ACCMODE) == os.O_RDONLY and
                     flags & os.O_NOATIME and flags & os.O_DIRECTORY and
                     not inheritable, "actual readonly/noatime noninheritable borrowed root")
            for key, path in ROOTS.items():
                first = self._walk(path, key, directory=True, label="root-first")
                need(first["metadata11"] == self._root_birth[key],
                     "supplied root full11 equals its anchored named path")
                final = self._walk(path, key, directory=True, label="root-final")
                need(first["metadata11"] == final["metadata11"] and
                     first["lineage"] == final["lineage"] and
                     self._fstat(self._root_fds[key]) == first["metadata11"],
                     "root before/open/named/final full11 and real ancestry")
                self._finish_roots(first)
                self._finish_roots(final)
                self._release_walk(first)
                self._release_walk(final)
            need(not self._opened, "constructor owns no residual descriptors")
            self._tick()
        except BaseException as exc:
            self._latch(exc)
            raise

    def _tick(self):
        need(not self._closed and not self._failed and
             time.monotonic() < self._deadline,
             "same live reader and unchanged original main deadline")
        self._operations += 1
        need(self._operations <= MAX_OPS and
             len(self._opened) + (self._unregistered is not None) <= MAX_FDS,
             "finite cumulative public operations and descriptors")
        need(self._checkpoint() is None, "same aggregate resource/phase checkpoint")
        need(not self._closed and not self._failed and time.monotonic() < self._deadline,
             "same live reader and original deadline after the aggregate checkpoint")

    def _fstat(self, fd):
        self._tick()
        return tuple(metadata11(os.fstat(fd)))

    def _stat(self, name, parent=None):
        self._tick()
        if parent is None:
            need(name == "/", "only the fixed absolute root has no parent descriptor")
            result = os.stat("/", follow_symlinks=False)
        else:
            need(type(name) is str and name not in ("", ".", "..") and
                 "/" not in name and "\0" not in name,
                 "one already-declared literal child component")
            result = os.stat(name, dir_fd=parent, follow_symlinks=False)
        return tuple(metadata11(result))

    def _acquire(self, name, flags, parent, path, leaf):
        self._tick()
        need(self._unregistered is None and len(self._opened) < MAX_FDS,
             "prospective eight-owned-descriptor ceiling and empty emergency slot")
        # Allocate the complete custody record before opening. If dictionary
        # registration fails, this existing slot still names the acquired FD.
        entry = {"path": path, "leaf": leaf, "fd": None, "uncertainClose": False}
        previous = signal.pthread_sigmask(signal.SIG_BLOCK, OWNED_SIGNALS)
        try:
            self._unregistered = entry
            try:
                fd = os.open(name, flags | os.O_CLOEXEC, dir_fd=parent)
            except BaseException:
                self._unregistered = None
                raise
            entry["fd"] = fd
            try:
                self._opened[fd] = entry
            except BaseException:
                # Never strand a successful open because registration failed.
                # Mark before closing; a raising close is never attempted again.
                entry["uncertainClose"] = True
                try:
                    os.close(fd)
                except BaseException as exc:
                    self._failed = True
                    if len(self._close_errors) < MAX_FDS:
                        self._close_errors.append(
                            "registration cleanup: " + type(exc).__name__ + ": " + str(exc)[:256])
                else:
                    self._unregistered = None
                raise
            self._unregistered = None
            os.set_inheritable(fd, False)
        finally:
            signal.pthread_sigmask(signal.SIG_SETMASK, previous)
        return fd

    def _release(self, fd):
        need(fd not in self._root_fds.values(), "never close a borrowed root")
        previous = signal.pthread_sigmask(signal.SIG_BLOCK, OWNED_SIGNALS)
        try:
            if fd in self._opened:
                entry = self._opened[fd]
                need(not entry["uncertainClose"],
                     "never repeat an uncertain close of a possibly reused numeric FD")
                entry["uncertainClose"] = True
                try:
                    os.close(fd)
                except BaseException as exc:
                    self._failed = True
                    if len(self._close_errors) < MAX_FDS:
                        self._close_errors.append(
                            "owned close: " + type(exc).__name__ + ": " + str(exc)[:256])
                    raise
                else:
                    del self._opened[fd]
        finally:
            signal.pthread_sigmask(signal.SIG_SETMASK, previous)

    def _cleanup(self):
        # Cleanup is bounded by eight custody records. The emergency slot can
        # remain only after an uncertain registration-failure close; retain it.
        # No cleanup action renews a failed resource/deadline allowance.
        for fd in tuple(self._opened):
            if self._opened[fd]["uncertainClose"]:
                continue
            try:
                self._release(fd)
            except BaseException as exc:
                # _release itself records a close failure. Other refusal or
                # signal errors remain fatal without falsely removing custody.
                if (not self._opened.get(fd, {}).get("uncertainClose", False) and
                        len(self._close_errors) < MAX_FDS):
                    self._close_errors.append(type(exc).__name__ + ": " + str(exc)[:256])

    def _latch(self, exc):
        self._failed = True
        if self._error is None:
            self._error = type(exc).__name__ + ": " + str(exc)[:384]
        self._cleanup()

    def _namespace(self, path, meta):
        need(path in self._allowed_directories and stat.S_ISDIR(int(meta[2])),
             "only a fixed literal ancestor and physical directory")
        expected = self._namespace_owners.get(path)
        if expected is None:
            key = next((k for k in ("goroot", "module")
                        if path.startswith(ROOTS[k] + "/")), None)
            need(key is not None and meta[3:5] == tuple(ROOT_OWNERS[key][3:5]),
                 "new descendant directory anchored to its fixed public owner")
            self._namespace_owners[path] = meta[:5]
        else:
            need(meta[:5] == expected, "unchanged physical directory first-five owner")
        previous = self._namespace_snapshots.get(path)
        if previous == meta:
            return previous
        # This fresh full snapshot is an observation, not a leaf or historical
        # timestamp waiver. The two walks of one observation must still match.
        self._namespace_snapshots[path] = meta
        return meta

    def _borrowed_meta(self, key):
        meta = self._fstat(self._root_fds[key])
        need(stat.S_ISDIR(int(meta[2])) and meta[:5] == tuple(ROOT_OWNERS[key]),
             "same borrowed root physical owner")
        return meta

    def _walk(self, path, root_key, *, directory=False, label="leaf"):
        _absolute(path)
        need(root_key in ROOTS and
             (path == ROOTS[root_key] if directory else
              path in self._declarations and self._declarations[path]["root"] == root_key),
             "only a fixed declared file or one of the three fixed roots")
        fd, owned, current = self._root_fds["root"], False, "/"
        root_meta = self._borrowed_meta("root")
        need(self._stat("/") == root_meta, "named slash and actual root descriptor")
        root_meta = self._namespace("/", root_meta)
        lineage, borrowed = [("/", root_meta)], ["root"]
        if path == "/":
            return {"fd": fd, "owned": False, "directory": True,
                    "metadata11": root_meta, "lineage": tuple(lineage),
                    "borrowed": tuple(borrowed)}
        parts = path[1:].split("/")
        for index, name in enumerate(parts):
            need(self._fstat(fd) == lineage[-1][1],
                 "actual held parent full11 before child access")
            child_path = current.rstrip("/") + "/" + name
            before = self._stat(name, fd)
            is_directory = directory or index != len(parts) - 1
            need(stat.S_ISDIR(int(before[2])) if is_directory else
                 stat.S_ISREG(int(before[2])),
                 "physical no-follow directory or regular leaf")
            if is_directory:
                before = self._namespace(child_path, before)
                flags = os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW | os.O_NOATIME
            else:
                need(root_key in borrowed and
                     any(p == ROOTS[root_key] and m[:5] == tuple(ROOT_OWNERS[root_key])
                         for p, m in lineage),
                     "actual leaf-open lineage traversed its registered borrowed root")
                if self._pending is not None:
                    self._pending[label + "Before"] = list(before)
                    self._pending[label + "Lineage"] = tuple(lineage)
                flags = os.O_RDONLY | os.O_NOFOLLOW | os.O_NOATIME | os.O_NONBLOCK
            next_fd = self._acquire(name, flags, fd, child_path, not is_directory)
            opened = self._fstat(next_fd)
            if not is_directory and self._pending is not None:
                self._pending[label + "Opened"] = list(opened)
            named = self._stat(name, fd)
            need(before == opened == named and self._fstat(fd) == lineage[-1][1],
                 "same physical before/open/named leaf and actual held parent")
            if not is_directory:
                return {"fd": next_fd, "owned": True, "directory": False,
                        "parentFD": fd, "parentOwned": owned, "name": name,
                        "metadata11": before, "lineage": tuple(lineage),
                        "borrowed": tuple(borrowed)}
            next_owned = True
            matching_root = next((k for k, p in ROOTS.items() if p == child_path), None)
            if matching_root is not None:
                actual_root = self._borrowed_meta(matching_root)
                need(actual_root == before, "registered descriptor equals this actual walked root")
                self._release(next_fd)
                next_fd, next_owned = self._root_fds[matching_root], False
                borrowed.append(matching_root)
            lineage.append((child_path, before))
            if owned:
                self._release(fd)
            fd, owned, current = next_fd, next_owned, child_path
        return {"fd": fd, "owned": owned, "directory": True,
                "metadata11": lineage[-1][1], "lineage": tuple(lineage),
                "borrowed": tuple(borrowed)}

    def _release_walk(self, observed):
        if observed["owned"]:
            self._release(observed["fd"])
        if not observed["directory"] and observed["parentOwned"]:
            self._release(observed["parentFD"])

    def _finish_roots(self, observed):
        lineage = dict(observed["lineage"])
        for key in observed["borrowed"]:
            need(self._borrowed_meta(key) == lineage[ROOTS[key]],
                 "registered borrowed root full11 unchanged within this observation")

    def _finish_leaf(self, observed, label, *, roots=True):
        meta = observed["metadata11"]
        after = self._fstat(observed["fd"])
        named = self._stat(observed["name"], observed["parentFD"])
        parent = self._fstat(observed["parentFD"])
        if self._pending is not None:
            self._pending[label + "After"] = list(after)
            self._pending[label + "Named"] = list(named)
        need(meta == after == named and parent == observed["lineage"][-1][1],
             "held after/named full11 and exact parent used by the actual open")
        if roots:
            self._finish_roots(observed)

    def _leaf_rules(self, path, meta):
        row, old = self._declarations[path], self._old.get(path)
        mode, size = int(meta[2]), int(meta[6])
        need(stat.S_ISREG(mode) and int(meta[5]) == 1 and
             meta[3:5] == tuple(ROOT_OWNERS[row["root"]][3:5]) and
             not (stat.S_IMODE(mode) & 0o6002),
             "owned regular single-link public file without set-ID/world-write bits")
        is_tool = row["kinds"] == ["go-tool"]
        need(0 <= size <= (MAX_TOOL if is_tool else MAX_ORDINARY) and
             (not is_tool or bool(stat.S_IMODE(mode) & 0o111)),
             "finite ordinary or executable Go-tool byte class")
        if old is not None:
            need(size == old["bytes"] and
                 (old["expectedMode"] is None or
                  stat.S_IMODE(mode) == old["expectedMode"]),
                 "exact retained byte length and expected mode where originally declared")
        return MAX_TOOL if is_tool else MAX_ORDINARY

    def _read_chunk(self, fd, request, consumed, allowance):
        self._tick()
        need(type(request) is int and 0 < request <= MAX_CHUNK and
             consumed + request <= allowance and
             self._payload_bytes + request <= MAX_PAYLOAD,
             "prospective per-file and lifetime request bounds before os.read")
        block = os.read(fd, request)
        self._payload_bytes += len(block)
        self._read_requests += request
        need(len(block) <= request and self._payload_bytes <= MAX_PAYLOAD,
             "actual returned bytes charged to the unchanged lifetime budget")
        return block

    def _stream(self, fd, size, maximum, collect):
        need(0 <= size <= maximum and self._payload_bytes + size + 1 <= MAX_PAYLOAD,
             "prospective whole file and EOF probe within one public-read budget")
        # Per-file requested-read allowance is the observed size plus one
        # explicit integrity-probe byte. The admitted size/returned body stays
        # within its class ceiling; an extra byte causes refusal. Every request,
        # including this probe, fits the same unchanged 512 MiB cumulative cap.
        allowance = size + 1
        sha = hashlib.sha256()
        git = hashlib.sha1(b"blob " + str(size).encode("ascii") + b"\0")
        result = bytearray() if collect else None
        consumed = 0
        while consumed < size:
            block = self._read_chunk(fd, min(MAX_CHUNK, size - consumed),
                                     consumed, allowance)
            need(block, "complete observed file length before EOF")
            consumed += len(block)
            sha.update(block)
            git.update(block)
            if result is not None:
                result.extend(block)
        tail = self._read_chunk(fd, 1, consumed, allowance)
        need(tail == b"", "no byte beyond the observed exact file size")
        self._tick()
        self._whole_read_calls += 1
        return (bytes(result) if result is not None else None,
                {"bytes": consumed, "sha256": sha.hexdigest(), "gitBlob": git.hexdigest()})

    def _observe(self, path, mode, maximum=None):
        row, old = self._declarations[path], self._old.get(path)
        need(self._pending is None, "one bounded pending observation at a time")
        self._pending = {"path": path, "operation": mode, "phase": "before-open"}
        first = self._walk(path, row["root"], label="first")
        self._pending["phase"] = "opened"
        meta = first["metadata11"]
        ceiling = self._leaf_rules(path, meta)
        raw, whole, admission = None, None, None
        if mode == "admit":
            if old is not None and meta == old["metadata11"]:
                admission = REUSED
            else:
                admission = REHASHED if old is not None else NEW
                raw, whole = self._stream(first["fd"], int(meta[6]), ceiling, False)
                if old is not None:
                    need(whole["bytes"] == old["bytes"] and whole["sha256"] == old["sha256"],
                         "fresh complete bytes match retained authority after any initial full11 change")
        else:
            existing = self._files[path]
            need(meta == existing["metadata11"], "all admitted file full11 fields fixed for this owner")
            if mode == "read":
                need(type(maximum) is int and 0 < maximum <= MAX_RETURN and
                     int(meta[6]) <= maximum and row["kinds"] != ["go-tool"],
                     "one bounded declared non-tool body return")
                raw, whole = self._stream(first["fd"], int(meta[6]), min(ceiling, maximum), True)
                need(whole["bytes"] == existing["bytes"] and
                     whole["sha256"] == existing["sha256"] and
                     (existing["gitBlob"] is None or whole["gitBlob"] == existing["gitBlob"]),
                     "repeated whole current byte read preserves the admitted pin")
            else:
                need(mode in ("file", "tool", "audit"), "closed metadata observation mode")
        self._pending["phase"] = "after-access"
        self._finish_leaf(first, "first", roots=False)
        final = self._walk(path, row["root"], label="final")
        need(final["metadata11"] == meta and final["lineage"] == first["lineage"] and
             final["borrowed"] == first["borrowed"],
             "final no-follow named lineage equals the actual original open lineage")
        self._finish_leaf(final, "final", roots=False)
        self._finish_leaf(first, "heldFinal")
        self._release_walk(final)
        self._release_walk(first)
        self._tick()
        self._metadata_observations += 1
        self._pending["phase"] = "validated-awaiting-admission" if mode == "admit" else "complete"
        observed = {"metadata11": meta, "lineage": first["lineage"]}
        if mode != "admit":
            self._pending = None
        return raw, whole, admission, observed

    def _make_row(self, path, whole, admission, observed):
        declared, old = self._declarations[path], self._old.get(path)
        actual = whole if whole is not None else old
        need(actual is not None, "actual whole hash or exact retained byte authority")
        basis = None if old is None else {
            "primaryPin": dict(ORIGINAL_PINS["primary"]), "path": path,
            "bytes": old["bytes"], "sha256": old["sha256"]}
        return {
            "schema": FILE_SCHEMA, "path": path, "root": declared["root"],
            "relativePath": declared["relativePath"], "kinds": tuple(declared["kinds"]),
            "contexts": tuple(declared["contexts"]),
            "metadataFields": tuple(declared["metadataFields"]),
            "bytes": actual["bytes"], "sha256": actual["sha256"],
            "gitBlob": None if whole is None else whole["gitBlob"],
            "metadata11": observed["metadata11"],
            "lineage": tuple((p, m) for p, m in observed["lineage"]),
            "byteAdmission": admission, "retainedBasis": basis}

    def _row_copy(self, path):
        row = self._files[path]
        result = {k: _plain(v) for k, v in row.items() if k != "lineage"}
        result["lineage"] = [{"path": p, "metadata11": list(m)} for p, m in row["lineage"]]
        return result

    def _begin(self):
        need(not self._busy, "one serial owner operation, no reentrant read")
        self._busy = True
        self._tick()
        need(not self._opened and self._pending is None,
             "previous operation completely closed its descriptors and pending admission")

    def _ready_path(self, path):
        need(self._admitted_all and type(path) is str and path in self._files,
             "only an exact declared path after complete all-file admission")

    def admit_all(self):
        try:
            self._begin()
            need(not self._admission_started and not self._admitted_all and not self._files,
                 "exactly one full manifest admission")
            self._admission_started = True
            for path in self._order:
                _, whole, admission, observed = self._observe(path, "admit")
                self._files[path] = self._make_row(path, whole, admission, observed)
                if admission == REUSED:
                    self._reuse_count += 1
                elif admission == REHASHED:
                    self._rehash_count += 1
                else:
                    need(admission == NEW, "closed byte admission status")
                    self._new_count += 1
                self._pending = None
            need(len(self._files) == MAX_FILES and self._new_count == 3379 and
                 self._reuse_count + self._rehash_count == 1312 and
                 not self._opened and self._pending is None,
                 "all declared files admitted, no selected-subset closure")
            self._tick()
            self._admitted_all = True
            return self.summary()
        except BaseException as exc:
            self._latch(exc)
            raise
        finally:
            self._busy = False

    def read(self, path, maximum):
        try:
            self._begin()
            self._ready_path(path)
            need(type(maximum) is int and 0 < maximum <= MAX_RETURN and
                 self._declarations[path]["kinds"] != ["go-tool"] and
                 self._files[path]["bytes"] <= maximum,
                 "positive bounded source-body request, never a whole tool")
            raw, _, _, _ = self._observe(path, "read", maximum)
            # Preserve the original admission label and its initial lineage.
            # In particular, a retained metadata-only row keeps gitBlob=None;
            # this read does not retroactively rewrite its initial byte proof.
            return raw, self._row_copy(path)
        except BaseException as exc:
            self._latch(exc)
            raise
        finally:
            self._busy = False

    def file(self, path):
        try:
            self._begin()
            self._ready_path(path)
            self._observe(path, "file")
            return self._row_copy(path)
        except BaseException as exc:
            self._latch(exc)
            raise
        finally:
            self._busy = False

    def tool(self, path):
        try:
            self._begin()
            self._ready_path(path)
            need(path in TOOL_PATHS and self._declarations[path]["kinds"] == ["go-tool"],
                 "only one of the exact six declared Go tools")
            self._observe(path, "tool")
            return self._row_copy(path)
        except BaseException as exc:
            self._latch(exc)
            raise
        finally:
            self._busy = False

    def audit(self, paths=None):
        try:
            self._begin()
            need(self._admitted_all, "complete initial admission before lifetime audit")
            complete = paths is None
            if complete:
                selected = self._order
            else:
                need(type(paths) in (list, tuple) and len(paths) <= MAX_FILES and
                     all(type(path) is str and path in self._files for path in paths) and
                     len(set(paths)) == len(paths),
                     "finite unique declared audit subset")
                requested = set(paths)
                selected = tuple(path for path in self._order if path in requested)
                need(tuple(paths) == selected, "explicit subset uses the fixed manifest order")
            for path in selected:
                self._observe(path, "audit")
            self._tick()
            if complete:
                self._complete_audits += 1
            else:
                self._partial_audits += 1
            return {
                "schema": "pinkha-native56-public-input-audit-v1",
                "manifestPin": dict(MANIFEST_PIN), "retainedCapsulePin": dict(CAPSULE_PIN),
                "completeManifest": complete, "auditedPaths": len(selected),
                "sameAdmittedFileFull11": True, "samePhysicalNamespaceOwners": True,
                "payloadBytesRead": 0, "cumulativePayloadBytes": self._payload_bytes,
                "operations": self._operations, "ownedDescriptors": len(self._opened),
                "completeAudits": self._complete_audits, "partialAudits": self._partial_audits}
        except BaseException as exc:
            self._latch(exc)
            raise
        finally:
            self._busy = False

    def summary(self):
        # This snapshot performs no I/O and remains available after failure.
        # It is evidence of this reader's state, never a standalone test grant.
        return {
            "schema": "pinkha-native56-public-input-reader-state-v1",
            "contractPin": dict(CONTRACT_PIN), "manifestPin": dict(MANIFEST_PIN),
            "retainedCapsulePin": dict(CAPSULE_PIN),
            "retainedPrimaryPin": dict(ORIGINAL_PINS["primary"]),
            "retainedQualificationPin": dict(ORIGINAL_PINS["qualification"]),
            "declaredPaths": len(self._order), "admittedPaths": len(self._files),
            "allDeclaredPathsAdmitted": self._admitted_all,
            "newWholeHashInputs": self._new_count, "retainedMetadataOnlyInputs": self._reuse_count,
            "changedRetainedWholeHashInputs": self._rehash_count,
            "cumulativePayloadBytes": self._payload_bytes, "payloadLimitBytes": MAX_PAYLOAD,
            "cumulativeRequestedBytes": self._read_requests,
            "wholeReadCalls": self._whole_read_calls,
            "metadataObservations": self._metadata_observations,
            "completeAudits": self._complete_audits, "partialAudits": self._partial_audits,
            "knownNamespaceOwners": len(self._namespace_owners),
            "observedNamespacePaths": len(self._namespace_snapshots),
            "declaredAncestorPaths": len(self._allowed_directories),
            "operations": self._operations, "operationLimit": MAX_OPS,
            "borrowedDescriptors": len(self._root_fds),
            "ownedDescriptors": len(self._opened) + (self._unregistered is not None),
            "uncertainDescriptorCloses": [
                {"fd": entry["fd"], "path": entry["path"]}
                for entry in tuple(self._opened.values()) +
                (() if self._unregistered is None else (self._unregistered,))
                if entry["uncertainClose"]],
            "allOwnedDescriptorsClosed": (not self._opened and
                self._unregistered is None and not self._close_errors),
            "pendingLeaves": [] if self._pending is None else [_plain(self._pending)],
            "failed": self._failed, "closed": self._closed, "failure": self._error,
            "closeErrors": list(self._close_errors), "runtimeAcceptanceClaim": False}

    def close(self):
        if self._closed:
            return
        try:
            need(not self._busy, "owner closes the reader only outside an active serial operation")
            self._cleanup()
            need(not self._opened and self._unregistered is None and not self._close_errors,
                 "all owned descriptors closed without touching borrowed roots")
        except BaseException as exc:
            self._latch(exc)
            raise
        finally:
            self._closed = (not self._opened and self._unregistered is None and
                            not self._close_errors)
