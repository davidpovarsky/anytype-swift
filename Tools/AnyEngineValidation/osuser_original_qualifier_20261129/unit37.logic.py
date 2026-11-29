
def require_unit(value, label):
    if not value:
        raise RuntimeError("pure qualifier unit: " + label)

def unit_pin(raw):
    return {"gitBlob":hashlib.sha1(b"blob " + str(len(raw)).encode("ascii") + b"\0" + raw).hexdigest(),
            "bytes":len(raw), "sha256":hashlib.sha256(raw).hexdigest()}

def unit_checkpoint():
    require_unit(time.monotonic() < began + 8, "fixed eight-second work deadline")

def unit_interrupt(number, _frame):
    raise RuntimeError("pure qualifier unit interrupted " + str(number))

def tight(which, bound):
    before = resource.getrlimit(which)
    after = tuple(bound if v == resource.RLIM_INFINITY else min(v, bound) for v in before)
    require_unit(after[0] <= after[1], "preserve inherited resource order")
    resource.setrlimit(which, after)
    require_unit(resource.getrlimit(which) == after, "actual unchanged lower limit")
    return {"before":list(before), "after":list(after)}

def payload(row, maximum):
    require_unit(type(row) is dict and set(row) == {"pin", "base64"}, "closed received unit payload")
    expected = row["pin"]
    require_unit(type(expected) is dict and set(expected) == {"gitBlob", "bytes", "sha256"} and
                 type(expected["bytes"]) is int and 0 < expected["bytes"] <= maximum,
                 "finite received unit payload size")
    text = row["base64"]
    require_unit(type(text) is str and len(text) == 4 * ((expected["bytes"] + 2) // 3),
                 "exact encoded unit payload size")
    raw = base64.b64decode(text.encode("ascii"), validate=True)
    require_unit(base64.b64encode(raw).decode("ascii") == text and unit_pin(raw) == expected,
                 "entire received unit payload bytes/SHA256/Git")
    unit_checkpoint()
    return raw

def original_fixtures(value):
    require_unit(value["schema"] == "pinkha-osuser-pure-unit-synthetic-fixtures-v1" and
                 value["syntheticOnly"] is True and value["hostFilesRead"] == 0 and
                 value["actualGNUObservations"] == 0 and value["nativeTests"] == 0 and
                 type(value["fixtures"]) is list and len(value["fixtures"]) == 7,
                 "explicitly synthetic pure-validator fixtures only")
    rows = copy.deepcopy(value["fixtures"])
    for item in rows:
        for name in ("request", "started", "result", "mapping", "log"):
            body = item["original"][name]
            text = body.pop("rawBase64")
            raw = base64.b64decode(text.encode("ascii"), validate=True)
            require_unit(base64.b64encode(raw).decode("ascii") == text and unit_pin(raw) == body["pin"],
                         "whole fixture envelope identity")
            body["raw"] = raw
    return rows

def rewrite(item, key, value=None, raw=None):
    require_unit((value is None) != (raw is None), "one explicit synthetic rewrite")
    if raw is None:
        raw = (json.dumps(value, separators=(",", ":"), ensure_ascii=True) + "\n").encode("ascii")
    body = item["original"][key]
    body["raw"] = raw
    body["pin"] = unit_pin(raw)
    for field in ("gitBlob", "bytes", "sha256"):
        body["custody"][field] = body["pin"][field]
    for name in ("before", "opened", "after", "named"):
        body["custody"][name][6] = str(len(raw))
        body["custody"][name][7] = str((len(raw) + 511) // 512)

def decode(item, key):
    return json.loads(item["original"][key]["raw"])

def change_mapping(item, mutate):
    value = decode(item, "mapping")
    mutate(value)
    rewrite(item, "mapping", value=value)

def change_result(item, mutate):
    value = decode(item, "result")
    mutate(value)
    rewrite(item, "result", value=value)

def change_log(item, raw):
    rewrite(item, "log", raw=raw)
    change_result(item, lambda row: row.__setitem__("logSHA256", item["original"]["log"]["pin"]["sha256"]))

def positive(name, item):
    unit_checkpoint()
    value = qualify(copy.deepcopy(item["action"]), copy.deepcopy(item["original"]))
    require_unit(type(value) is dict and value["status"] == "QUALIFIED_OWNED_DEPENDENCY_OBSERVATION_ONLY"
                 and value["remainingAuthority"]["runtimeAuthority"] is False and
                 value["remainingAuthority"]["compilerOrTestAcceptance"] is False and
                 value["headerWitnessSummary"]["retroactiveConsumedByteClaim"] is False,
                 "exact limited positive qualifier outcome")
    raw = json.dumps(value, sort_keys=True, separators=(",", ":"), ensure_ascii=True,
                     allow_nan=False).encode("ascii")
    report["cases"].append({"name":name, "expect":"accept-synthetic-only", "status":"PASS",
                            "qualificationPin":unit_pin(raw)})
    report["positiveCasesPassed"] += 1
    unit_checkpoint()

def negative(name, mutate, message):
    unit_checkpoint()
    item = copy.deepcopy(fixtures[0])
    mutate(item)
    try:
        qualify(item["action"], item["original"])
    except Exception as error:
        require_unit(message in str(error), "wrong rejection boundary for " + name)
        report["cases"].append({"name":name, "expect":"reject-synthetic-only", "status":"PASS",
                                "exception":type(error).__name__, "requiredReason":message})
        report["negativeCasesPassed"] += 1
    else:
        raise RuntimeError("pure qualifier accepted tampered unit fixture: " + name)
    unit_checkpoint()

def changed_header(item, key, value):
    item["original"]["inputChecks"]["after"]["headers"]["rows"][0][key] = value

try:
    signal.signal(signal.SIGALRM, unit_interrupt)
    signal.signal(signal.SIGTERM, unit_interrupt)
    signal.signal(signal.SIGINT, unit_interrupt)
    signal.pthread_sigmask(signal.SIG_UNBLOCK, {signal.SIGALRM, signal.SIGTERM, signal.SIGINT})
    signal.setitimer(signal.ITIMER_REAL, max(0.001, began + 10 - time.monotonic()))
    previous_usage = resource.getrusage(resource.RUSAGE_SELF)
    require_unit(previous_usage.ru_utime + previous_usage.ru_stime < 8,
                 "existing process-lifetime CPU already within fixed allowance")
    report["limits"] = {"workSeconds":8, "absoluteSeconds":10, "CPU":tight(resource.RLIMIT_CPU, 8),
                        "AS":tight(resource.RLIMIT_AS, 256 * 1048576),
                        "core":tight(resource.RLIMIT_CORE, 0),
                        "receivedPayloadBytes":393216, "stdoutBytes":24576}
    source = payload(SUBJECT, 65536)
    fixture_raw = payload(FIXTURES, 327680)
    require_unit(len(source) + len(fixture_raw) <= 393216, "aggregate received payload cap")
    report["subject"] = unit_pin(source)
    report["fixtures"] = unit_pin(fixture_raw)
    namespace = {"__name__":"_received_pure_qualifier_unit_subject", "__file__":"<fixed-pure-qualifier>"}
    exec(compile(source.decode("utf-8", "strict"), "<fixed-pure-qualifier>", "exec"), namespace)
    qualify = namespace["qualify_owned_original"]
    fixtures = original_fixtures(json.loads(fixture_raw.decode("utf-8", "strict")))
    report["phase"] = "synthetic-contract-positive-and-tamper-cases"
    for index, item in enumerate(fixtures):
        positive("exact-action-%d-with-two-aliases-one-post-probe-byte-witness" % index, item)
    shared = copy.deepcopy(fixtures[0])
    headers = shared["original"]["inputChecks"]["after"]["headers"]
    headers["payloadBytesReadThisAction"] = headers["totalFreshHeaderPayloadBytesRead"] = 0
    for row in headers["rows"]:
        row["pin"].pop("gitBlob")
        row["byteAuthority"] = "GNU5_SUCCESSFUL_ORIGINAL_BYTE_LEDGER"
        row["firstByteAdmissionAfterActionID"] = None
        row["sharedGNU5BytesQualifiedBeforeOwner"] = True
    positive("existing-GNU-header-authority-no-new-payload-read", shared)
    empty_route = copy.deepcopy(fixtures[0])
    change_mapping(empty_route, lambda row: [
        row[key].__setitem__("ipv4RoutesRaw", "")
        for key in ("networkBeforeControls", "networkAfterControls")])
    positive("exact-empty-IPv4-route-representation", empty_route)
    negative("whole-action-argv-tamper", lambda item: item["action"]["argv"].append("-I/untrusted"),
             "whole immutable action declaration")
    negative("whole-action-provenance-tamper",
             lambda item: item["action"]["provenance"].__setitem__("exactGeneratedCgoOutput", True),
             "whole immutable action declaration")
    negative("raw-log-byte-pin-tamper", lambda item: item["original"]["log"].__setitem__("raw", b"x"),
             "whole original byte hash")
    negative("retained-file-identity-rebound",
             lambda item: item["original"]["mapping"]["custody"]["named"].__setitem__(1, "999999"),
             "complete unchanged before/open/after/name")
    negative("wrong-parent-f9-argv",
             lambda item: item["original"]["originalF9Argv"].__setitem__(0, "/usr/bin/false"),
             "exact full original digest-bearing f9 invocation")
    negative("mismatched-original-pid",
             lambda item: change_result(item, lambda row: row.__setitem__("pid", 7001002)),
             "one actual normally reaped child")
    negative("forced-cleanup-is-not-success",
             lambda item: change_result(item, lambda row: row.__setitem__("forcedCleanup", True)),
             "one actual normally reaped child")
    negative("unproved-group-absence",
             lambda item: change_result(item, lambda row: row.__setitem__("processGroupAbsent", False)),
             "one actual normally reaped child")
    negative("fabricated-startTicks-field",
             lambda item: change_result(item, lambda row: row.__setitem__("startTicks", 123)),
             "entire normal original f9 result")
    negative("mismatched-original-log-digest",
             lambda item: change_result(item, lambda row: row.__setitem__("logSHA256", "0" * 64)),
             "original f9 digest joins complete original combined output")
    negative("no-fresh-child-network-namespace",
             lambda item: change_mapping(item, lambda row: row["afterNamespaces"].__setitem__(
                 "net", row["beforeNamespaces"]["net"])),
             "only the one owned child's network namespace changes")
    negative("capability-retained",
             lambda item: change_mapping(item, lambda row: row["restrictedStatus"].__setitem__("CapEff", "1")),
             "all actual capability sets remain zero")
    negative("negative-network-control-permitted",
             lambda item: change_mapping(item, lambda row: row["negativeControls"][0].__setitem__("errno", 0)),
             "all fourteen exact original negative controls")
    negative("stdin-unsealed",
             lambda item: change_mapping(item, lambda row: row.__setitem__("stdinSeals", 7)),
             "exact immutable anonymous stdin")
    negative("raised-child-fd-limit",
             lambda item: change_mapping(item, lambda row: row["childLimits"]["descriptors"].__setitem__(
                 "after", [65, 65])),
             "limits are lowered exactly, never raised")
    negative("unknown-mapping-field",
             lambda item: change_mapping(item, lambda row: row.__setitem__("inventedAuthority", True)),
             "complete pre-exec mapping")
    negative("boolean-GNU-pair-counter",
             lambda item: item["original"]["inputChecks"]["before"]["gnuPair"].__setitem__(
                 "completedPairs", False),
             "one already-active aggregate-owned GNU pair")
    negative("different-GNU-original-after",
             lambda item: item["original"]["inputChecks"]["after"]["gnuPair"].__setitem__(
                 "qualifiedOriginalSHA256", "e" * 64),
             "same aggregate-owned GNU original/pair")
    negative("retroactive-consumed-byte-claim",
             lambda item: changed_header(item, "retroactiveConsumedByteClaim", True),
             "exact logical order and no retrospective byte claim")
    negative("two-aliases-conflicting-byte-witness",
             lambda item: item["original"]["inputChecks"]["after"]["headers"]["rows"][1]["pin"].__setitem__(
                 "sha256", "f" * 64),
             "aliases share one physical byte witness")
    negative("fresh-header-payload-count-mismatch",
             lambda item: item["original"]["inputChecks"]["after"]["headers"].__setitem__(
                 "payloadBytesReadThisAction", 0),
             "one fresh whole read per newly admitted non-shared physical header")
    negative("source-full11-changed",
             lambda item: item["original"]["inputChecks"]["after"]["controls"]["sources"][0][
                 "metadata11"].__setitem__(9, "1"),
             "complete original Go source metadata")
    negative("control-lineage-rebound",
             lambda item: item["original"]["inputChecks"]["after"]["controls"]["driver"]["lineage"][1].__setitem__(
                 "path", "/wrong"),
             "exact root-to-parent physical lineage")
    negative("dependency-outside-allowed-roots",
             lambda item: change_log(item, (item["action"]["target"] + ": /tmp/private.h\n").encode("ascii")),
             "only reported headers inside exact public include roots")
    negative("diagnostic-hidden-in-combined-log",
             lambda item: change_log(item, item["original"]["log"]["raw"] + b"warning: synthetic diagnostic\n"),
             "one complete exact-target dependency rule")
    negative("duplicate-original-JSON-key",
             lambda item: rewrite(item, "mapping", raw=item["original"]["mapping"]["raw"].rstrip()[:-1] +
                                  b', "schema":"duplicate"}\n'),
             "duplicate JSON key")
    negative("malformed-IPv4-route-header",
             lambda item: change_mapping(item, lambda row: row["networkBeforeControls"].__setitem__(
                 "ipv4RoutesRaw", "Unexpected route heading\n")),
             "whole original IPv4 route header")
    negative("non-loopback-IPv4-destination",
             lambda item: change_mapping(item, lambda row: row["networkBeforeControls"].__setitem__(
                 "ipv4RoutesRaw", row["networkBeforeControls"]["ipv4RoutesRaw"] +
                 "lo\t00000000\t00000000\t0001\t0\t0\t0\t00000000\t0\t0\t0\n")),
             "IPv4 routes are wholly loopback")
    require_unit(report["positiveCasesPassed"] == 9 and report["negativeCasesPassed"] == 28
                 and len(report["cases"]) == 37, "complete fixed nine-positive/twenty-eight-negative set")
    report["status"] = "PASS_PURE_QUALIFIER_SYNTHETIC_UNIT37_ONLY"
except BaseException as error:
    report["status"] = "FAIL_PURE_QUALIFIER_SYNTHETIC_UNIT"
    report["failure"] = {"type":type(error).__name__, "message":str(error)[:1024]}
finally:
    report["elapsedSeconds"] = time.monotonic() - began
    observed = resource.getrusage(resource.RUSAGE_SELF)
    report["processLifetimeUsage"] = {"maxRSSKiB":observed.ru_maxrss,
        "userCPUSeconds":observed.ru_utime, "systemCPUSeconds":observed.ru_stime,
        "scope":"Original process-lifetime high-water; not a fresh-worker or incremental peak."}
    if time.monotonic() >= began + 10:
        report["status"] = "FAIL_PURE_QUALIFIER_SYNTHETIC_UNIT"
        report["deadlineExceeded"] = True
    encoded = (json.dumps(report, sort_keys=True, ensure_ascii=True) + "\n").encode("ascii")
    require_unit(len(encoded) <= 24576, "whole bounded original report")
    sys.stdout.write(encoded.decode("ascii"))
    sys.stdout.flush()

if report["status"] != "PASS_PURE_QUALIFIER_SYNTHETIC_UNIT37_ONLY":
    raise SystemExit(1)
