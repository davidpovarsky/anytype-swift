"""Received-original GNU6 serialization regression; no GNU or host-input work."""
import sys
sys.dont_write_bytecode = True
import ast
import base64
import hashlib
import json
import resource
import signal
import struct
import time
import zlib

CONFIG_TEXT = r'''__CONFIG_TEXT__'''
BUNDLE_TEXT = r'''__BUNDLE_TEXT__'''

START = time.monotonic()
DEADLINE = START + 15.0
INITIAL_LIFETIME_RSS_KIB = resource.getrusage(resource.RUSAGE_SELF).ru_maxrss
ROWS = []
ACTIVE = "initialization"
LIMIT_ROWS = []
RESTORATION_ERRORS = []
OLD_HANDLER = None
OLD_TIMER = None
TIMER_INSTALLED = False

def need(value, message):
    if not value:
        raise RuntimeError("GNU6 received regression: " + message)

def checkpoint():
    need(time.monotonic() < DEADLINE, "fixed fifteen-second deadline")

def deadline_signal(signum, frame):
    raise RuntimeError("GNU6 received regression: fixed fifteen-second deadline")

def canonical(value):
    return json.dumps(value, sort_keys=True, separators=(",", ":"),
                      ensure_ascii=True, allow_nan=False).encode("ascii")

def pin(raw):
    return {"gitBlob": hashlib.sha1(b"blob " + str(len(raw)).encode("ascii") + b"\0" + raw).hexdigest(),
            "bytes": len(raw), "sha256": hashlib.sha256(raw).hexdigest()}

def exact(raw, expected, label):
    need(type(raw) is bytes and set(expected) == {"gitBlob", "bytes", "sha256"},
         label + " closed received pin")
    need(pin(raw) == expected, label + " exact bytes/SHA256/Git")

def unique_object(pairs):
    result = {}
    for key, value in pairs:
        need(key not in result, "duplicate harness JSON field")
        result[key] = value
    return result

def reject_constant(value):
    raise RuntimeError("GNU6 received regression: non-finite harness JSON value")

def harness_json(raw):
    return json.loads(raw, object_pairs_hook=unique_object, parse_constant=reject_constant)

def finite_min(value, ceiling):
    return ceiling if value == resource.RLIM_INFINITY else min(value, ceiling)

def apply_limits():
    specs = [
        ("CPU", resource.RLIMIT_CPU, 10, 12),
        ("AS", resource.RLIMIT_AS, 268435456, 268435456),
        ("FSIZE", resource.RLIMIT_FSIZE, 0, 0),
        ("CORE", resource.RLIMIT_CORE, 0, 0),
        ("NOFILE", resource.RLIMIT_NOFILE, 32, 32),
    ]
    for name, key, soft_ceiling, hard_ceiling in specs:
        checkpoint()
        before = resource.getrlimit(key)
        hard = finite_min(before[1], hard_ceiling)
        soft = min(finite_min(before[0], soft_ceiling), hard)
        target = (soft, hard)
        resource.setrlimit(key, target)
        actual = resource.getrlimit(key)
        need(actual == target, "exact non-raising " + name + " limits")
        LIMIT_ROWS.append({"name": name, "before": list(before), "applied": list(actual)})
    # Existing tighter soft or hard limits are retained. There is no fresh-process
    # CPU/RSS claim and no reset of cumulative resource counters.

def install_deadline():
    global OLD_HANDLER, OLD_TIMER, TIMER_INSTALLED
    OLD_HANDLER = signal.getsignal(signal.SIGALRM)
    OLD_TIMER = signal.getitimer(signal.ITIMER_REAL)
    need(OLD_TIMER == (0.0, 0.0), "no borrowed alarm is replaced")
    signal.signal(signal.SIGALRM, deadline_signal)
    TIMER_INSTALLED = True
    signal.setitimer(signal.ITIMER_REAL, max(0.000001, DEADLINE - time.monotonic()))

def load_bundle(config):
    raw = BUNDLE_TEXT.encode("ascii")
    need(len(raw) <= config["maximumBundleBytes"], "received bundle byte ceiling")
    exact(raw, config["bundle"], "bundle")
    obj = harness_json(raw)
    need(set(obj) == {"schema", "files"}
         and obj["schema"] == "pinkha-gnu6-received-original-regression-inputs-v1",
         "closed received bundle schema")
    need(type(obj["files"]) is list and len(obj["files"]) == 6
         and len(config["records"]) == 6, "exact six received records")
    records = {}
    aggregate = 0
    for member, wanted in zip(obj["files"], config["records"]):
        checkpoint()
        need(set(member) == {"role", "pin", "base64"} and member["role"] == wanted["role"]
             and member["pin"] == wanted["pin"] and member["role"] not in records,
             "ordered unique received record")
        need(type(member["base64"]) is str
             and len(member["base64"]) == ((wanted["pin"]["bytes"] + 2) // 3) * 4,
             "exact canonical encoded length")
        payload = base64.b64decode(member["base64"], validate=True)
        need(base64.b64encode(payload).decode("ascii") == member["base64"],
             "canonical received base64")
        exact(payload, wanted["pin"], member["role"])
        payload.decode("utf-8", "strict")
        aggregate += len(payload)
        need(aggregate <= config["maximumAggregateBytes"], "received aggregate ceiling")
        records[member["role"]] = payload
    need(aggregate == config["aggregateBytes"] == 740006, "exact received aggregate")
    return records

PURE_BUILTINS = {
    "all": all, "any": any, "bytes": bytes, "dict": dict, "enumerate": enumerate,
    "int": int, "len": len, "list": list, "next": next, "range": range,
    "RuntimeError": RuntimeError, "set": set, "sorted": sorted, "str": str, "tuple": tuple,
    "type": type, "zip": zip,
}

def load_core(raw, role, config):
    checkpoint()
    need(role in ("original-core", "corrected-core")
         and len(raw) <= config["maximumCoreBytes"], "closed complete core subject")
    spec = config["definitions"][role]
    text = raw.decode("utf-8", "strict")
    lines = text.splitlines(keepends=True)
    tree = ast.parse(text, filename="<received-" + role + ">", mode="exec")
    functions = {}
    literals = {}
    for node in tree.body:
        if isinstance(node, ast.FunctionDef) and node.name in spec["functions"]:
            need(node.name not in functions, "unique selected complete definition")
            functions[node.name] = node
        elif isinstance(node, ast.Assign) and len(node.targets) == 1:
            target = node.targets[0]
            if isinstance(target, ast.Name) and target.id in spec["globals"]:
                need(target.id not in literals, "unique selected literal global")
                literals[target.id] = node
    need(set(functions) == set(spec["functions"]) and len(functions) == 6
         and set(literals) == set(spec["globals"]) and len(literals) == 14,
         "closed six-definition/fourteen-literal dependency set")
    namespace = {"__name__": "received_gnu6_core", "__builtins__": PURE_BUILTINS,
                 "base64": base64, "hashlib": hashlib, "json": json,
                 "struct": struct, "zlib": zlib}
    for name, node in literals.items():
        checkpoint()
        wanted = spec["globals"][name]
        need(node.lineno == wanted["start"] and node.end_lineno == wanted["end"],
             "complete literal source span")
        segment = "".join(lines[node.lineno - 1:node.end_lineno]).encode("utf-8")
        exact(segment, wanted["pin"], role + " global " + name)
        namespace[name] = ast.literal_eval(node.value)
    selected = []
    for name, wanted in spec["functions"].items():
        checkpoint()
        node = functions[name]
        args = node.args
        all_args = [*args.posonlyargs, *args.args, *args.kwonlyargs]
        if args.vararg is not None:
            all_args.append(args.vararg)
        if args.kwarg is not None:
            all_args.append(args.kwarg)
        need(node.lineno == wanted["start"] and node.end_lineno == wanted["end"]
             and node.decorator_list == [] and node.returns is None
             and not getattr(node, "type_params", []) and node.type_comment is None
             and args.defaults == [] and all(value is None for value in args.kw_defaults)
             and all(arg.annotation is None and arg.type_comment is None for arg in all_args),
             "unevaluated exact complete definition without decorator/default/annotation effects")
        segment = "".join(lines[node.lineno - 1:node.end_lineno]).encode("utf-8")
        exact(segment, wanted["pin"], role + " function " + name)
        selected.append(node)
    module = ast.Module(body=selected, type_ignores=[])
    # Only these six complete, individually pinned function definitions are
    # installed. No original imports, top-level assignments, class, Inputs
    # constructor, main, file reader, process launcher, or module initializer runs.
    exec(compile(module, "<received-selected-" + role + ">", "exec"), namespace, namespace)
    need(set(namespace) == {"__name__", "__builtins__", "base64", "hashlib", "json",
                           "struct", "zlib"} | set(spec["functions"]) | set(spec["globals"]),
         "closed pure callback namespace")
    return namespace

def returned(name, function):
    global ACTIVE
    ACTIVE = name
    checkpoint()
    result = function()
    checkpoint()
    ROWS.append({"name": name, "outcome": "EXPECTED_RETURN"})
    return result

def refused(name, function, message):
    global ACTIVE
    ACTIVE = name
    checkpoint()
    try:
        function()
    except RuntimeError as exc:
        need(str(exc) == message, name + " exact refusal stage/message")
    else:
        raise RuntimeError("GNU6 received regression: " + name + " unexpectedly returned")
    checkpoint()
    ROWS.append({"name": name, "outcome": "EXPECTED_REFUSAL", "error": message})

def assert_retained(value):
    summary = value["summary"]
    need(set(value) == {"summary", "observation", "packet"}
         and summary["originalJobStatus"] == "failed" and summary["originalExitCode"] == 1
         and summary["retainedSuccessfulActions"] == 19
         and summary["retainedDriverQueries"] == 13 and summary["retainedLoaderLists"] == 5
         and summary["retainedDryRunOutputs"] == 1 and summary["retainedOutputBytes"] == 8941
         and summary["originalAggregateQualified"] is False
         and summary["requiresCurrentFull11BeforeAndAfter"] is True
         and summary["retainedJobAndRowsUnmodified"] is True,
         "original failed owner and retained nineteen remain separately scoped")

def serialization_observations(records, current):
    prefix = json.loads(records["retained-capsule"])
    parent_raw = records["original-parent"]
    parent = json.loads(parent_raw)
    current["exact_raw_pin"](parent_raw, current["CURRENT_TRANSITION_RESULT_PINS"]["parentRecord"])
    streams = {}
    for name, key in (("bootstrap", "bootstrapStdout"), ("stdout", "childStdout")):
        row = parent["originalStreams"][name]
        need(type(row["base64"]) is str and len(row["base64"]) <= 98304,
             "bounded already-qualified original stream")
        data = base64.b64decode(row["base64"], validate=True)
        current["exact_raw_pin"](data, current["CURRENT_TRANSITION_RESULT_PINS"][key])
        streams[name] = data
    rows = [
        ("retained-terminal", prefix["originals"]["supervisor-original.log"]["utf8"].encode("utf-8"), True),
        ("retained-observation", prefix["originals"]["gnu-observation.json"]["utf8"].encode("utf-8"), True),
        ("current-parent", parent_raw, False),
        ("current-bootstrap", streams["bootstrap"], True),
        ("current-child-stdout", streams["stdout"], True),
    ]
    result = []
    for name, raw, wants_lf in rows:
        checkpoint()
        representation = current["canonical"](json.loads(raw)) + (b"\n" if wants_lf else b"")
        need(raw == representation and raw.endswith(b"\n") is wants_lf,
             "exact original serialization " + name)
        result.append({"name": name, "pin": pin(raw), "oneFinalLF": wants_lf,
                       "exactCoreCanonicalRepresentation": True})
    return result

def perform():
    global ACTIVE
    need(sys.platform == "linux", "resource-counter units are Linux KiB")
    config = harness_json(CONFIG_TEXT)
    need(config["schema"] == "pinkha-gnu6-received-original-regression-config-v1"
         and config["limits"] == {"wallSeconds": 15, "outerToolSeconds": 25,
             "cpuSoftSeconds": 10, "cpuHardSeconds": 12, "addressSpaceBytes": 268435456,
             "fileSizeBytes": 0, "coreBytes": 0, "descriptors": 32, "outputBytes": 16384},
         "fixed analysis-only numerical policy")
    apply_limits()
    install_deadline()
    records = load_bundle(config)
    old_raw, new_raw = records["original-core"], records["corrected-core"]
    rule = config["coreRule"]
    before, after = rule["before"].encode("ascii"), rule["after"].encode("ascii")
    need(rule["count"] == 1 and old_raw.count(before) == new_raw.count(after) == 1
         and old_raw.replace(before, after) == new_raw
         and new_raw.replace(after, before) == old_raw,
         "complete one-literal core forward and inverse")
    previous = load_core(old_raw, "original-core", config)
    current = load_core(new_raw, "corrected-core", config)
    names = config["caseNames"]
    packet, retained_raw, transition_raw = (records["packet"], records["retained-capsule"],
                                          records["current-capsule"])
    old_retained = returned(names[0], lambda: previous["qualify_retained_prefix"](retained_raw, packet))
    assert_retained(old_retained)
    old_before = current["canonical"](old_retained)
    refused(names[1], lambda: previous["qualify_current_transition"](transition_raw, old_retained),
            config["historicalRefusal"])
    need(current["canonical"](old_retained) == old_before, "historical refusal preserves original context")
    retained = returned(names[2], lambda: current["qualify_retained_prefix"](retained_raw, packet))
    assert_retained(retained)
    need(current["canonical"](retained) == old_before, "whole retained return unchanged")
    transition = returned(names[3], lambda: current["qualify_current_transition"](transition_raw, retained))
    need(current["canonical"](retained) == old_before, "complete current qualification preserves retained context")
    summary = transition["summary"]
    need(set(transition) == {"summary", "currentLedger"}
         and (summary["files"], summary["namespaces"], summary["symlinks"], summary["logicalAliases"])
             == (50, 23, 16, 77)
         and summary["retainedTransitionPayloadBytes"] == 50828
         and summary["originalRowsAndOriginalNineteenUnmodified"] is True
         and summary["requiresCurrentFull11AndPreloadAbsenceBeforeAndAfter"] is True
         and summary["currentObservationIsNotGNUOrRuntimeAcceptance"] is True
         and summary["configurationInventoryComplete"] is False
         and summary["historicalPreloadAbsenceClaim"] is False
         and summary["causeAttributed"] is False,
         "complete exact current return retains every acceptance limitation")
    need(retained_raw.endswith(b"\n") and packet.endswith(b"\n")
         and transition_raw.endswith(b"\n") and not records["original-parent"].endswith(b"\n"),
         "genuine fixture mutation preconditions")
    refused(names[4], lambda: current["qualify_retained_prefix"](retained_raw[:-1], packet),
            config["immutableRefusal"])
    refused(names[5], lambda: current["qualify_retained_prefix"](retained_raw, packet + b"\n"),
            config["immutableRefusal"])
    refused(names[6], lambda: current["qualify_current_transition"](transition_raw + b"\n", retained),
            config["immutableRefusal"])
    refused(names[7], lambda: current["exact_raw_pin"](records["original-parent"] + b"\n",
                    current["CURRENT_TRANSITION_RESULT_PINS"]["parentRecord"]),
            config["immutableRefusal"])
    need(current["canonical"](retained) == old_before, "all tamper refusals preserve original context")
    representations = serialization_observations(records, current)
    need([row["name"] for row in ROWS] == names and len(ROWS) == 8
         and sum(row["outcome"] == "EXPECTED_RETURN" for row in ROWS) == 3
         and sum(row["outcome"] == "EXPECTED_REFUSAL" for row in ROWS) == 5,
         "all eight bounded cases completed exactly")
    checkpoint()
    ACTIVE = "complete"
    return {
        "schema": "pinkha-gnu6-received-original-regression-result-v1",
        "status": "PASS_PURE_RECEIVED_ORIGINAL_REGRESSION_NOT_GNU_ACCEPTANCE",
        "records": config["records"], "bundle": config["bundle"],
        "receivedRecords": 6, "receivedBytes": 740006,
        "selectedFunctionsPerCore": 6, "literalGlobalsPerCore": 14,
        "wholeOneLiteralForwardInverseExact": True,
        "caseCount": 8, "expectedReturns": 3, "expectedRefusals": 5, "cases": ROWS,
        "exactOriginalSerializations": representations,
        "retainedSummary": {
            "originalJobId": retained["summary"]["originalJobId"],
            "originalJobStatus": "failed", "originalExitCode": 1,
            "retainedSuccessfulActions": 19, "retainedOutputBytes": 8941,
            "originalAggregateQualified": False, "retainedRowsUnmodified": True,
        },
        "currentSummary": {
            "files": 50, "namespaces": 23, "symlinks": 16, "logicalAliases": 77,
            "currentLedgerSHA256": summary["currentLedgerSHA256"],
            "retainedTransitionPayloadBytes": 50828,
            "requiresCurrentFull11AndPreloadAbsenceBeforeAndAfter": True,
            "configurationInventoryComplete": False,
            "currentObservationIsNotGNUOrRuntimeAcceptance": True,
        },
        "activity": {
            "GNUCommands": 0, "GoCommands": 0, "testEvents": 0, "children": 0,
            "targetInputReads": 0, "targetWrites": 0, "networkOperations": 0,
            "originalNineteenReplayed": 0, "originalCoreModuleImported": False,
            "originalTopLevelCodeExecuted": False, "selectedPureFunctionsExecuted": True,
            "originalJobsRelabeled": False, "runtimeAcceptance": False,
        },
    }

result = None
exit_code = 1
try:
    result = perform()
    exit_code = 0
except BaseException as exc:
    result = {
        "schema": "pinkha-gnu6-received-original-regression-result-v1",
        "status": "FAIL_PURE_RECEIVED_ORIGINAL_REGRESSION",
        "phase": ACTIVE, "error": {"type": type(exc).__name__, "message": str(exc)[:800]},
        "completedCases": ROWS,
        "runtimeAcceptance": False,
    }
finally:
    if TIMER_INSTALLED:
        try:
            signal.setitimer(signal.ITIMER_REAL, 0.0)
        except BaseException as exc:
            RESTORATION_ERRORS.append("cancel alarm: " + type(exc).__name__)
        try:
            signal.signal(signal.SIGALRM, OLD_HANDLER)
        except BaseException as exc:
            RESTORATION_ERRORS.append("restore handler: " + type(exc).__name__)

if RESTORATION_ERRORS:
    exit_code = 1
    result["status"] = "FAIL_PURE_RECEIVED_ORIGINAL_REGRESSION"
result["alarmRestorationErrors"] = RESTORATION_ERRORS
result["appliedLimits"] = LIMIT_ROWS
result["elapsedSeconds"] = time.monotonic() - START
result["providerProcessLifetimeMaxRSSKiBBefore"] = INITIAL_LIFETIME_RSS_KIB
result["providerProcessLifetimeMaxRSSKiBAfter"] = resource.getrusage(resource.RUSAGE_SELF).ru_maxrss
result["rssCounterScope"] = "Inherited process-lifetime high-water mark; not a fresh-worker peak and never reset."
result["pythonFlags"] = {
    "isolated": sys.flags.isolated, "noSite": sys.flags.no_site,
    "dontWriteBytecode": sys.dont_write_bytecode, "optimize": sys.flags.optimize,
}
if result["elapsedSeconds"] >= 15.0:
    exit_code = 1
    result["status"] = "FAIL_PURE_RECEIVED_ORIGINAL_REGRESSION"
    result["deadlineExceeded"] = True
wire = canonical(result) + b"\n"
if len(wire) > 16384:
    exit_code = 1
    wire = canonical({
        "schema": "pinkha-gnu6-received-original-regression-result-v1",
        "status": "FAIL_PURE_RECEIVED_ORIGINAL_REGRESSION",
        "error": "bounded original result exceeded16KiB; no partial PASS",
        "originalResultBytes": len(wire), "runtimeAcceptance": False,
    }) + b"\n"
sys.stdout.write(wire.decode("ascii"))
sys.stdout.flush()
raise SystemExit(exit_code)
