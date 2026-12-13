#!/usr/bin/env python3
"""Bind current Ownership16 sources and validate actual original Apple cases.

This does not build, create a simulator or qualify the full native producer.
Original generic validators are extracted unchanged from pinned App sources.
The named Ownership16 scope is new; historical profiles are never rewritten.
"""
from pathlib import Path
import argparse
import ast
from datetime import datetime, timezone
import hashlib
import json
import os
import re
import stat
import subprocess
import sys
import types

sys.dont_write_bytecode = True
APP_SOURCE = "e1f2ad9c880860df873379aac8c264428bffcc95"
MAP_SHA256 = "1294debf6a9396d067d321721c6b8d1bd644bc8fafad593e6a1b4bb59dab2495"
PREFIX = "Tools/PinkhaV3OwnershipAcceptance/"
DOC_PREFIX = "docs/validation/20261213-v3-ownership16/"
PROFILE = "ownership16-current"
RESULT_READER = "Tools/AnyEnginePort/verify_native_test_execution.py"
ENUM_READER = "Tools/AnyEnginePort/native_ui_transition_contract.py"


def require(condition, message):
    if not condition:
        raise RuntimeError(message)


def sha(data):
    return hashlib.sha256(data).hexdigest()


def regular(path, maximum=32 * 1024**2):
    path = Path(path)
    info = path.lstat()
    require(stat.S_ISREG(info.st_mode) and info.st_size <= maximum,
            "bounded regular input required: " + str(path))
    return path.read_bytes()


def pinned(path, digest):
    require(isinstance(digest, str) and re.fullmatch(r"[0-9a-f]{64}", digest),
            "explicit SHA256 input pin required")
    value = regular(path)
    require(sha(value) == digest, "immutable input changed: " + str(path))
    return value


def git(source, *args):
    return subprocess.check_output(
        ["git", "-C", str(source), *args], timeout=30,
        env=dict(os.environ, GIT_NO_LAZY_FETCH="1", GIT_TERMINAL_PROMPT="0"))


def load_map():
    value = json.loads(pinned(Path(__file__).with_name("SOURCE_MAP.json"), MAP_SHA256))
    require(value["appSource"] == APP_SOURCE and value["packageFileCount"] == len(value["files"]) == 117
            and len(value["methods"]) == len(set(value["methods"])) == 16,
            "explicit original package and sixteen-method scope required")
    return value


def tracked(source, *paths):
    rows = {}
    for item in git(source, "ls-tree", "-rz", APP_SOURCE, "--", *paths).split(b"\0"):
        if not item:
            continue
        metadata, raw_name = item.split(b"\t", 1)
        mode, kind, blob = metadata.decode().split(" ")
        name = raw_name.decode()
        require(kind == "blob" and mode in {"100644", "100755"}
                and name not in rows and not Path(name).is_absolute()
                and all(part not in {"", ".", ".."} for part in name.split("/")),
                "unexpected package/contract tree entry")
        rows[name] = {"mode": mode, "gitBlob": blob}
    return rows


def verify_source(source, scope):
    require(source.is_absolute() and source.resolve() == source,
            "unaliased absolute App source required")
    require(git(source, "rev-parse", "HEAD").decode().strip() == APP_SOURCE
            and not git(source, "status", "--porcelain", "--untracked-files=no").strip(),
            "original App checkout must remain clean at the exact source")
    require(git(source, "rev-parse", APP_SOURCE + ":" + scope["packageRoot"]).decode().strip()
            == scope["packageTree"], "original Hanlin package tree differs")
    package = tracked(source, scope["packageRoot"])
    expected = {row["path"]: row for row in scope["files"]}
    require(len(expected) == len(package) == 117 and set(expected) == set(package),
            "complete original Hanlin package inventory required")
    contracts = {row["path"]: row for row in scope["originalContracts"]}
    require(not set(expected).intersection(contracts), "duplicate source contract")
    actual_contracts = tracked(source, *contracts)
    require(set(actual_contracts) == set(contracts), "original source contract missing")
    rows = []
    for name, row in sorted({**expected, **contracts}.items()):
        original = (package if name in package else actual_contracts)[name]
        require(original["gitBlob"] == row["gitBlob"]
                and original["mode"] == row.get("mode", original["mode"]),
                "source map differs from immutable Git tree: " + name)
        path = source / name
        require(path.parent.resolve().is_relative_to(source), "source parent escaped")
        raw = regular(path)
        mode = "100755" if path.stat().st_mode & 0o111 else "100644"
        blob = hashlib.sha1(b"blob " + str(len(raw)).encode() + b"\0" + raw).hexdigest()
        require(mode == original["mode"] and blob == original["gitBlob"]
                and len(raw) == row["bytes"] and sha(raw) == row["sha256"],
                "original source bytes or mode changed: " + name)
        rows.append({"path": name, "mode": mode, "gitBlob": blob,
                     "bytes": len(raw), "sha256": sha(raw)})
    test_source = regular(source / scope["testSource"]).decode()
    require("#if canImport(UIKit)" in test_source
            and re.findall(r"\bfunc\s+(test\w+)\s*\(", test_source) == scope["methods"],
            "original UIKit-conditional ownership methods changed")
    return {"source": APP_SOURCE, "packageTree": scope["packageTree"],
            "packageFiles": len(package), "originalContracts": len(contracts),
            "entries": rows, "testMethods": scope["methods"]}


def verify_tool_source(source, tool_commit):
    require(isinstance(tool_commit, str) and re.fullmatch(r"[0-9a-f]{40}", tool_commit),
            "full immutable tool source required")
    git(source, "merge-base", "--is-ancestor", APP_SOURCE, tool_commit)
    changed = git(source, "diff", "--name-only", APP_SOURCE, tool_commit).decode().splitlines()
    require(changed and all(name.startswith((PREFIX, DOC_PREFIX)) for name in changed),
            "ownership verifier branch changed another source scope")
    for name in ("verify_ownership.py", "SOURCE_MAP.json"):
        require(regular(Path(__file__).with_name(name)) == git(source, "show", tool_commit + ":" + PREFIX + name),
                "running verifier differs from its committed source: " + name)
    return {"toolSource": tool_commit, "changedPaths": changed,
            "sourceMapSHA256": MAP_SHA256, "verifierSHA256": sha(regular(Path(__file__)))}


def declarations(raw, names, namespace, label):
    nodes = [node for node in ast.parse(raw).body
             if isinstance(node, (ast.FunctionDef, ast.ClassDef)) and node.name in names]
    require(len(nodes) == len(names) and {node.name for node in nodes} == set(names),
            "missing original declaration: " + label)
    exec(compile(ast.Module(body=nodes, type_ignores=[]), label, "exec"), namespace)
    return namespace


def original_apis(scope, read):
    contracts = {row["path"]: row for row in scope["originalContracts"]}
    def original(name):
        value = read(name)
        require(len(value) == contracts[name]["bytes"] and sha(value) == contracts[name]["sha256"],
                "original validation helper changed: " + name)
        return value.decode()
    result = declarations(original(RESULT_READER),
        ["require", "expected_methods", "test_cases", "validate"],
        dict(re=re, PROFILES={PROFILE: {scope["testClass"]: list(scope["methods"])}},
             EXACT_PROFILES=frozenset({PROFILE})), "original-ownership-result-declarations")
    enumeration = declarations(original(ENUM_READER), ["require", "host", "enumerated_identifiers"],
        {}, "original-compiled-enumeration-declarations")
    return types.SimpleNamespace(validate=result["validate"],
                                 enumeration=enumeration["enumerated_identifiers"])


def qualify_cases(apis, scope, summary, tree, enumeration, udid):
    require(isinstance(udid, str) and re.fullmatch(r"[0-9A-Fa-f]{8}(?:-[0-9A-Fa-f]{4}){3}-[0-9A-Fa-f]{12}", udid),
            "actual original owned simulator UUID required")
    plan, enabled, disabled = apis.enumeration(enumeration)
    expected = {scope["target"] + "/" + scope["testClass"] + "/" + name + "()" for name in scope["methods"]}
    require(enabled == expected and not expected.intersection(disabled),
            "compiled selection must contain all and only original Ownership16")
    qualified = apis.validate(summary, tree, PROFILE, udid)
    device = qualified["device"]
    require(all(device.get(key) == value for key, value in scope["runtime"].items()),
            "actual original simulator runtime/platform differs")
    allowed_cases = expected | {name.split("/", 1)[1] for name in expected}
    require(set(qualified["actualCases"]).issubset(allowed_cases),
            "actual test nodes contain an unexpected target or identifier")
    return {**qualified, "compiledTestPlan": plan, "compiledEnabled": sorted(enabled),
            "compiledDisabled": sorted(disabled), "profile": PROFILE,
            "originalResultReader": RESULT_READER, "originalEnumerationReader": ENUM_READER}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source-root", type=Path, required=True)
    parser.add_argument("--tool-commit", required=True)
    parser.add_argument("--source-only", action="store_true")
    for name in ("summary", "tests", "enumeration"):
        parser.add_argument("--" + name, type=Path)
        parser.add_argument("--" + name + "-sha256")
    parser.add_argument("--udid")
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    require(args.output.is_absolute() and args.output.parent.resolve() == args.output.parent
            and args.output.parent.is_dir() and not args.output.exists(),
            "fresh absolute result path in an existing unaliased evidence directory required")
    result = {"schema": "pinkha-original-ownership16-cases-v1", "status": "FAIL",
              "at": datetime.now(timezone.utc).isoformat(), "fullAcceptance": False,
              "completeNativeAcceptance": False, "nativeCommandIssued": False,
              "scope": "original UIKit ownership methods; source and named cases only",
              "requiredExternalEvidence": ["actual successful original producer and compiler command",
                  "all transitive resolved inputs and SDK/Heart/native artifacts",
                  "compiled product identity and original owned simulator provenance",
                  "resource admission and observed owned process/device closure"]}
    try:
        scope = load_map()
        result["toolBinding"] = verify_tool_source(args.source_root, args.tool_commit)
        result["sourceBefore"] = verify_source(args.source_root, scope)
        apis = original_apis(scope, lambda name: regular(args.source_root / name))
        if args.source_only:
            require(args.udid is None and all(getattr(args, name) is None and getattr(args, name + "_sha256") is None
                    for name in ("summary", "tests", "enumeration")),
                    "source-only mode cannot consume native result inputs")
            result["status"] = "PASS_SOURCE_BINDING_ONLY"
        else:
            require(all(getattr(args, name) is not None and getattr(args, name + "_sha256") is not None
                        for name in ("summary", "tests", "enumeration")),
                    "all actual result inputs and explicit hashes are required")
            inputs = {}
            result["inputPins"] = {}
            for name in ("summary", "tests", "enumeration"):
                path, digest = getattr(args, name), getattr(args, name + "_sha256")
                value = pinned(path, digest)
                inputs[name] = json.loads(value)
                result["inputPins"][name] = {"path": str(path), "bytes": len(value), "sha256": sha(value)}
            result["namedCases"] = qualify_cases(apis, scope, inputs["summary"], inputs["tests"],
                                                   inputs["enumeration"], args.udid)
            for row in result["inputPins"].values():
                pinned(Path(row["path"]), row["sha256"])
            result["status"] = "PASS_ORIGINAL_OWNERSHIP16_CASES"
        result["sourceAfter"] = verify_source(args.source_root, scope)
        require(result["sourceBefore"] == result["sourceAfter"], "original sources changed during validation")
        require(result["toolBinding"] == verify_tool_source(args.source_root, args.tool_commit),
                "running verifier changed during validation")
    except Exception as error:
        result["status"] = "FAIL"
        result["failure"] = {"kind": type(error).__name__, "description": str(error)}
    with args.output.open("xb") as stream:
        stream.write((json.dumps(result, indent=2) + "\n").encode())
    print(json.dumps({"status": result["status"], "output": str(args.output),
                      "sha256": sha(regular(args.output)), "completeNativeAcceptance": False}))
    return 0 if result["status"].startswith("PASS_") else 1


if __name__ == "__main__":
    raise SystemExit(main())
