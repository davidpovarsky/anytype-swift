#!/usr/bin/python3
"""Compile received new preparation source as text; never execute target code."""
import sys
sys.dont_write_bytecode = True
import ast
import base64
import hashlib
import json
import os
import re
import resource
import signal
import time
import warnings

START = time.monotonic()
CASES = None
WORK_SECONDS = 15
MAX_CASES, MAX_ONE, MAX_TOTAL = 8, 262144, 1048576
MAX_NODES_ONE, MAX_NODES_TOTAL = 100000, 250000
MAX_RSS, MAX_STDOUT = 134217728, 16384
RESULTS, LIMITS = [], []
TOTAL_BYTES = TOTAL_NODES = 0
PHASE = "initial"
STOP = (signal.SIGALRM, signal.SIGTERM, signal.SIGINT)

def need(ok, message):
    if not ok:
        raise RuntimeError(message)

def check():
    need(time.monotonic() - START < WORK_SECONDS, "absolute new-source syntax deadline")
    need(resource.getrusage(resource.RUSAGE_SELF).ru_maxrss * 1024 <= MAX_RSS,
         "bounded new-source syntax RSS")

def interrupt(number, frame):
    raise TimeoutError("new-source syntax signal " + str(number))

def pin(raw):
    return {"gitBlob": hashlib.sha1(b"blob " + str(len(raw)).encode("ascii") + b"\0" + raw).hexdigest(),
            "bytes": len(raw), "sha256": hashlib.sha256(raw).hexdigest()}

def set_limits():
    for name, kind, soft_cap, hard_cap in (
        ("AS", resource.RLIMIT_AS, 268435456, 268435456),
        ("CPU", resource.RLIMIT_CPU, 10, 12),
        ("NOFILE", resource.RLIMIT_NOFILE, 32, 32),
        ("FSIZE", resource.RLIMIT_FSIZE, 0, 0),
        ("CORE", resource.RLIMIT_CORE, 0, 0)):
        before = resource.getrlimit(kind)
        hard = hard_cap if before[1] == resource.RLIM_INFINITY else min(before[1], hard_cap)
        soft = min(soft_cap, hard) if before[0] == resource.RLIM_INFINITY else min(before[0], soft_cap, hard)
        row = {"name": name, "before": [str(v) for v in before],
               "requested": [str(soft), str(hard)], "applied": None}
        LIMITS.append(row)
        resource.setrlimit(kind, (soft, hard))
        applied = resource.getrlimit(kind)
        row["applied"] = [str(v) for v in applied]
        need(applied == (soft, hard), "exact inherited non-raising syntax limit")

def compile_one(row):
    global TOTAL_BYTES, TOTAL_NODES, PHASE
    check()
    need(type(row) is dict and set(row) == {"case", "source", "base64"},
         "closed received-source row")
    case = row["case"]
    need(type(case) is str and re.fullmatch("[a-z0-9_-]{1,48}", case), "fixed syntax case label")
    PHASE = case
    expected = row["source"]
    need(type(expected) is dict and set(expected) == {"gitBlob", "bytes", "sha256"} and
         type(expected["bytes"]) is int and 0 < expected["bytes"] <= MAX_ONE and
         type(expected["gitBlob"]) is str and re.fullmatch("[0-9a-f]{40}", expected["gitBlob"]) and
         type(expected["sha256"]) is str and re.fullmatch("[0-9a-f]{64}", expected["sha256"]),
         "whole bounded received-source pin")
    need(TOTAL_BYTES + expected["bytes"] <= MAX_TOTAL and type(row["base64"]) is str and
         len(row["base64"]) == 4 * ((expected["bytes"] + 2) // 3),
         "prospective source and canonical transport bounds")
    raw = base64.b64decode(row["base64"], validate=True)
    need(pin(raw) == expected and base64.b64encode(raw).decode("ascii") == row["base64"],
         "whole exact original received source, without transformation")
    TOTAL_BYTES += len(raw)
    filename = case + "@" + expected["gitBlob"] + ".py"
    check()
    with warnings.catch_warnings():
        warnings.simplefilter("error")
        tree = ast.parse(raw, filename=filename, mode="exec")
    count = 0
    for node in ast.walk(tree):
        count += 1
        need(count <= MAX_NODES_ONE and TOTAL_NODES + count <= MAX_NODES_TOTAL,
             "bounded current and cumulative AST nodes")
        if count % 128 == 0:
            check()
    TOTAL_NODES += count
    check()
    with warnings.catch_warnings():
        warnings.simplefilter("error")
        code = compile(tree, filename, "exec", dont_inherit=True, optimize=0)
    need(code.co_name == "<module>" and code.co_filename == filename,
         "complete Python module compilation only")
    definitions = [node.name for node in tree.body
                   if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef))]
    need(len(definitions) <= 128, "bounded descriptive top-level definition list")
    result = {"case": case, "source": expected, "ASTNodes": count,
              "topLevelDefinitions": definitions, "moduleBytecodeBytes": len(code.co_code),
              "syntaxCompiled": True, "targetCodeExecuted": False}
    del code, tree, raw
    check()
    return result

def perform():
    global PHASE
    need(sys.platform == "linux" and os.uname().machine == "aarch64" and
         os.uname().nodename == "torah-social" and os.geteuid() == 0,
         "original Oracle syntax-validation host")
    need(sys.flags.optimize == 0 and sys.dont_write_bytecode, "unoptimized no-bytecode source worker")
    need(type(CASES) is list and 1 <= len(CASES) <= MAX_CASES, "finite new-source packet")
    names = [row.get("case") if type(row) is dict else None for row in CASES]
    need(len(names) == len(set(names)), "no duplicate source validation case")
    for row in CASES:
        RESULTS.append(compile_one(row))
    PHASE = "complete received-source syntax"
    check()
    return {"schema": "pinkha-w1-new-preparation-source-syntax-v1",
            "status": "PASS_PYTHON_SOURCE_COMPILATION_ONLY",
            "results": RESULTS, "sourceBytes": TOTAL_BYTES, "ASTNodes": TOTAL_NODES,
            "pythonCompileCalls": len(RESULTS), "resourceLimits": LIMITS,
            "interpreter": {"version": sys.version, "implementation": sys.implementation.name,
                "isolated": sys.flags.isolated, "noSite": sys.flags.no_site,
                "optimize": sys.flags.optimize, "dontWriteBytecode": sys.dont_write_bytecode},
            "targetModulesImported": 0, "targetCodeExecuted": 0, "targetFilesystemReads": 0,
            "targetFilesystemWrites": 0, "childProcesses": 0, "nativeCompilerInvocations": 0,
            "nativeTestEvents": 0, "runtimeAcceptance": False,
            "seconds": time.monotonic() - START,
            "processLifetimeMaxRSSBytes": resource.getrusage(resource.RUSAGE_SELF).ru_maxrss * 1024}

def emit(value, positive):
    encoded = json.dumps(value, sort_keys=True, separators=(",", ":"),
                         ensure_ascii=True, allow_nan=False).encode("ascii") + b"\n"
    need(len(encoded) <= MAX_STDOUT, "whole bounded syntax terminal")
    if positive:
        check()
    sys.stdout.buffer.write(encoded)
    sys.stdout.buffer.flush()
    if positive:
        check()

def main():
    handlers = {}
    timer_owned = False
    exit_code = 1
    try:
        need(signal.getitimer(signal.ITIMER_REAL) == (0.0, 0.0),
             "no borrowed active real timer")
        for number in STOP:
            handlers[number] = signal.getsignal(number)
            signal.signal(number, interrupt)
        signal.setitimer(signal.ITIMER_REAL, max(.001, START + WORK_SECONDS - time.monotonic()))
        timer_owned = True
        set_limits()
        result = perform()
        emit(result, True)
        exit_code = 0
    except BaseException as error:
        failure = {"schema": "pinkha-w1-new-preparation-source-syntax-v1",
                   "status": "FAIL_SOURCE_SYNTAX_UNQUALIFIED", "phase": PHASE,
                   "error": {"type": type(error).__name__, "message": str(error)[:2048]},
                   "completedResults": RESULTS, "resourceLimits": LIMITS,
                   "runtimeAcceptance": False}
        try:
            emit(failure, False)
        except BaseException:
            pass
    finally:
        if timer_owned:
            try:
                signal.setitimer(signal.ITIMER_REAL, 0)
            except BaseException:
                exit_code = 1
        for number, handler in handlers.items():
            try:
                signal.signal(number, handler)
            except BaseException:
                exit_code = 1
    return exit_code

if __name__ == "__main__":
    raise SystemExit(main())
