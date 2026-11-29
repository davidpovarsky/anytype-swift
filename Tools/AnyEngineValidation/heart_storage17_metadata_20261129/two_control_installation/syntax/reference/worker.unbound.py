#!/usr/bin/python3
"""Bounded received-source syntax analysis only.

BUNDLE is deliberately unbound. The owner must bind exact received UTF-8 source
bytes and pins before one separately authorized invocation. Supplied source is
passed only to ast.parse: it is never executed, imported, or compiled to bytecode.
No target path, subprocess, network, package manager, or project lookup exists.
"""
import sys
import time

STARTED = time.monotonic()
sys.dont_write_bytecode = True

import ast
import base64
import binascii
import hashlib
import json
import re
import resource
import signal
import warnings

BUNDLE = None
MAX_SOURCES = 16
MAX_SOURCE_BYTES = 650 * 1024
MAX_BUNDLE_BYTES = 900 * 1024
MAX_OUTPUT_BYTES = 24 * 1024
MAX_ERROR_MESSAGE_JSON_BYTES = 512
MAX_PARSE_WARNINGS = 1024
MAIN_SECONDS = 8
ABSOLUTE_SECONDS = 10
CPU_SECONDS = 8
ADDRESS_SPACE_BYTES = 256 * 1024 * 1024
deadline = STARTED + MAIN_SECONDS
phase = "received-bundle-admission"

report = {
    "schema": "pinkha-received-python-syntax-observation-v1",
    "status": "FAIL_RECEIVED_SOURCE_ANALYSIS",
    "bundle": None,
    "sourceCount": 0,
    "verifiedSourceCount": 0,
    "verifiedSourceBytes": 0,
    "parsedSourceCount": 0,
    "syntaxErrorCount": 0,
    "parseWarningCount": 0,
    "results": [],
    "suppliedCodeExecuted": False,
    "suppliedCodeImported": False,
    "bytecodeCompilationRequested": False,
    "childProcessesRequested": 0,
    "networkRequested": False,
    "targetFileReadsOrWritesRequested": False,
    "installationOrBehavioralAcceptance": False,
}


class AnalysisRefusal(RuntimeError):
    pass


def need(value, message):
    if not value:
        raise AnalysisRefusal(message)


def checkpoint():
    need(time.monotonic() < deadline, "fixed analysis phase deadline")


def interrupted(number, _frame):
    raise AnalysisRefusal("analysis interrupted by signal " + str(number))


def exact_pin(raw):
    need(type(raw) is bytes, "exact original bytes")
    return {
        "bytes": len(raw),
        "sha256": hashlib.sha256(raw).hexdigest(),
        "gitBlob": hashlib.sha1(
            b"blob " + str(len(raw)).encode("ascii") + b"\0" + raw
        ).hexdigest(),
    }


def unique_object(pairs):
    result = {}
    for key, value in pairs:
        need(key not in result, "unique received JSON object keys")
        result[key] = value
    return result


def reject_constant(_value):
    raise AnalysisRefusal("finite received JSON constants only")


def pinned_body(row, maximum, expected_keys):
    checkpoint()
    need(type(row) is dict and set(row) == expected_keys,
         "closed exact received body record")
    need(type(row["bytes"]) is int and 0 <= row["bytes"] <= maximum,
         "fixed received byte bound")
    need(type(row["sha256"]) is str
         and re.fullmatch(r"[0-9a-f]{64}", row["sha256"]) is not None
         and type(row["gitBlob"]) is str
         and re.fullmatch(r"[0-9a-f]{40}", row["gitBlob"]) is not None,
         "complete lowercase SHA256 and Git blob pins")
    encoded = row["base64"]
    need(type(encoded) is str
         and len(encoded) == 4 * ((row["bytes"] + 2) // 3),
         "exact bounded base64 length")
    try:
        raw = base64.b64decode(encoded.encode("ascii", "strict"), validate=True)
    except (UnicodeEncodeError, binascii.Error, ValueError):
        raise AnalysisRefusal("strict received canonical base64") from None
    need(base64.b64encode(raw).decode("ascii") == encoded,
         "canonical received base64")
    observed = exact_pin(raw)
    need(observed == {key: row[key] for key in ("bytes", "sha256", "gitBlob")},
         "whole received bytes SHA256 and Git identity")
    checkpoint()
    return raw, observed


def receive_sources():
    need(BUNDLE is not None, "source bundle remains explicitly unbound")
    raw, bundle_pin = pinned_body(
        BUNDLE, MAX_BUNDLE_BYTES, {"bytes", "sha256", "gitBlob", "base64"}
    )
    report["bundle"] = bundle_pin
    try:
        bundle = json.loads(
            raw.decode("utf-8", "strict"),
            object_pairs_hook=unique_object,
            parse_constant=reject_constant,
        )
    except (UnicodeDecodeError, json.JSONDecodeError):
        raise AnalysisRefusal("complete strict UTF-8 JSON bundle") from None
    need(type(bundle) is dict and set(bundle) == {"schema", "sources"}
         and bundle["schema"] == "pinkha-received-python-sources-v1",
         "closed fixed received bundle schema")
    rows = bundle["sources"]
    need(type(rows) is list and 1 <= len(rows) <= MAX_SOURCES,
         "one through sixteen received sources")
    report["sourceCount"] = len(rows)
    declared_total = 0
    for row in rows:
        need(type(row) is dict
             and set(row) == {"name", "bytes", "sha256", "gitBlob", "base64"},
             "closed named source record")
        need(type(row["bytes"]) is int and 0 <= row["bytes"] <= MAX_SOURCE_BYTES,
             "finite declared individual source bytes")
        declared_total += row["bytes"]
        need(declared_total <= MAX_SOURCE_BYTES, "650 KiB aggregate source bound")
    names, verified = set(), []
    for row in rows:
        checkpoint()
        name = row["name"]
        need(type(name) is str
             and re.fullmatch(r"[A-Za-z][A-Za-z0-9_.-]{0,95}", name) is not None
             and name not in names, "unique bounded logical source name")
        names.add(name)
        source_raw, observed = pinned_body(
            row, MAX_SOURCE_BYTES,
            {"name", "bytes", "sha256", "gitBlob", "base64"},
        )
        try:
            text = source_raw.decode("utf-8", "strict")
        except UnicodeDecodeError:
            raise AnalysisRefusal("each received source must be strict UTF-8") from None
        need(text.encode("utf-8", "strict") == source_raw,
             "unchanged exact UTF-8 source bytes")
        verified.append({"name": name, "pin": observed, "text": text})
        report["verifiedSourceCount"] += 1
        report["verifiedSourceBytes"] += len(source_raw)
    need(report["verifiedSourceBytes"] == declared_total
         and len(verified) == len(rows), "complete admitted received source set")
    return verified


def count_parse_warning(_message, _category, _filename, _lineno, file=None, line=None):
    checkpoint()
    report["parseWarningCount"] += 1
    need(report["parseWarningCount"] <= MAX_PARSE_WARNINGS,
         "bounded parser warning count")


def syntax_error(error):
    message = str(error.msg)
    prefix = message[:MAX_ERROR_MESSAGE_JSON_BYTES]
    while len(json.dumps(prefix, ensure_ascii=True).encode("ascii")) > MAX_ERROR_MESSAGE_JSON_BYTES:
        prefix = prefix[:len(prefix) // 2]
    raw_message = message.encode("utf-8", "backslashreplace")
    fields = {}
    for name in ("lineno", "offset", "end_lineno", "end_offset"):
        value = getattr(error, name, None)
        need(value is None or type(value) is int, "actual parser position type")
        fields[name] = value
    return {
        "type": type(error).__name__,
        "message": prefix,
        "messageTruncated": prefix != message,
        "messageUTF8Bytes": len(raw_message),
        "messageSHA256": hashlib.sha256(raw_message).hexdigest(),
        "positions": fields,
    }


def tighten_limit(kind, ceiling):
    before = resource.getrlimit(kind)
    soft = ceiling if before[0] == resource.RLIM_INFINITY else min(before[0], ceiling)
    hard = ceiling if before[1] == resource.RLIM_INFINITY else min(before[1], ceiling)
    applied = (min(soft, hard), hard)
    resource.setrlimit(kind, applied)
    need(resource.getrlimit(kind) == applied, "exact tightened process limit")
    return {"before": list(before), "applied": list(applied)}


def usage():
    observed = resource.getrusage(resource.RUSAGE_SELF)
    return {
        "processLifetimeMaxRSSNative": observed.ru_maxrss,
        "processLifetimeUserCPUSeconds": observed.ru_utime,
        "processLifetimeSystemCPUSeconds": observed.ru_stime,
        "maxRSSUnits": "KiB on Linux; native getrusage units otherwise",
        "maxRSSScope": (
            "Process-lifetime high-water observation, which may include inherited "
            "or earlier provider activity; not a fresh-worker or incremental peak."
        ),
    }


try:
    report["processUsageBefore"] = usage()
    report["parser"] = {
        "pythonVersion": sys.version,
        "implementation": sys.implementation.name,
        "platform": sys.platform,
        "mode": "exec",
        "api": "ast.parse",
        "typeComments": False,
        "featureVersion": None,
        "warningPolicy": "Count up to1024; no warning source text emitted.",
    }
    signal.signal(signal.SIGALRM, interrupted)
    signal.signal(signal.SIGTERM, interrupted)
    signal.signal(signal.SIGINT, interrupted)
    signal.pthread_sigmask(
        signal.SIG_UNBLOCK, {signal.SIGALRM, signal.SIGTERM, signal.SIGINT}
    )
    need(time.monotonic() < STARTED + ABSOLUTE_SECONDS, "fixed absolute analysis deadline")
    signal.setitimer(signal.ITIMER_REAL, STARTED + ABSOLUTE_SECONDS - time.monotonic())
    need(report["processUsageBefore"]["processLifetimeUserCPUSeconds"]
         + report["processUsageBefore"]["processLifetimeSystemCPUSeconds"] < CPU_SECONDS,
         "remaining fixed process-lifetime CPU allowance")
    report["limits"] = {
        "mainSeconds": MAIN_SECONDS,
        "absoluteSeconds": ABSOLUTE_SECONDS,
        "cpuProcessLifetimeCeilingSeconds": CPU_SECONDS,
        "addressSpaceCeilingBytes": ADDRESS_SPACE_BYTES,
        "maximumSources": MAX_SOURCES,
        "maximumAggregateSourceBytes": MAX_SOURCE_BYTES,
        "maximumBundleBytes": MAX_BUNDLE_BYTES,
        "maximumOutputBytes": MAX_OUTPUT_BYTES,
        "maximumParseWarnings": MAX_PARSE_WARNINGS,
        "cpu": tighten_limit(resource.RLIMIT_CPU, CPU_SECONDS),
        "addressSpace": tighten_limit(resource.RLIMIT_AS, ADDRESS_SPACE_BYTES),
        "core": tighten_limit(resource.RLIMIT_CORE, 0),
    }
    sources = receive_sources()
    phase = "sequential-ast-parse-only"
    for source in sources:
        checkpoint()
        row = {"name": source["name"], "pin": source["pin"], "status": None}
        warning_before = report["parseWarningCount"]
        try:
            with warnings.catch_warnings():
                warnings.simplefilter("always")
                warnings.showwarning = count_parse_warning
                tree = ast.parse(
                    source["text"], filename="<received:" + source["name"] + ">", mode="exec"
                )
                del tree
            row["status"] = "SYNTAX_OK"
        except SyntaxError as error:
            row["status"] = "SYNTAX_ERROR"
            row["error"] = syntax_error(error)
            report["syntaxErrorCount"] += 1
        row["parseWarningCount"] = report["parseWarningCount"] - warning_before
        report["results"].append(row)
        report["parsedSourceCount"] += 1
        checkpoint()
    need(report["parsedSourceCount"] == report["sourceCount"],
         "every admitted source parsed exactly once")
    report["status"] = ("PASS_RECEIVED_SOURCE_SYNTAX_ONLY"
                        if report["syntaxErrorCount"] == 0 else "FAIL_RECEIVED_SOURCE_SYNTAX")
except BaseException as error:
    report["status"] = "FAIL_RECEIVED_SOURCE_ANALYSIS"
    report["failure"] = {
        "phase": phase,
        "type": type(error).__name__,
        "reason": (str(error)[:512] if type(error) is AnalysisRefusal
                   else "received-source analysis interrupted or refused"),
    }
finally:
    deadline = STARTED + ABSOLUTE_SECONDS
    report["elapsedSeconds"] = time.monotonic() - STARTED
    report["processUsageAfter"] = usage()
    checkpoint()
    encoded = (json.dumps(report, sort_keys=True, ensure_ascii=True) + "\n").encode("ascii")
    need(len(encoded) <= MAX_OUTPUT_BYTES, "bounded syntax-only report")
    sys.stdout.write(encoded.decode("ascii"))
    sys.stdout.flush()
    checkpoint()

if report["status"] != "PASS_RECEIVED_SOURCE_SYNTAX_ONLY":
    raise SystemExit(1)
