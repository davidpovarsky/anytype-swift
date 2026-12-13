#!/usr/bin/env python3
"""Explicit a8fed focus23/39 profile using unchanged original validators.

The historical focus22/34 module is read, pinned and preserved. Its validator
functions run in this profile's private namespace with the current source map.
No historical file or process-global import binding is modified.
"""
from __future__ import annotations

import ast
import builtins
from enum import Enum
import hashlib
import json
from pathlib import Path
import re
import sys
import types

sys.dont_write_bytecode = True
APP = "a8fed5eafe7cf4095d087ed4ef913debdba51c3f"
UI = "c34cde781f0d0d548450fb801d646d6d2bfc7c94"
API_SHA = "b7c415ecc61179f45837444db31e3e8eba6e309e134deb3b3488738a39a40c88"
MAP_SHA = "0cec114c52de26e7852d438311dc9b83332530caef904cab45883edbd6b39581"
SOURCE_TRANSITION_SHA = "902582278d2f10a1901cd14a66ce1bad8829ac891ef1ab73f9691313313b7d18"
HOST_PATH = "Tools/CurrentAppleValidation/combined_heart_semantics/build14/combined_host_acceptance_current.py"
HOST_SHA = "d6c3e0f9109f548216ab7e8a9986f77cb7839b6279bc27c8648da8cb0259bd3b"
PREFIX = "Tools/PinkhaV3FocusAcceptance/"
DOC_PREFIX = "docs/validation/20261213-v3-current-focus/"


def require(value, message):
    if not value:
        raise ValueError(message)


def sha(raw):
    return hashlib.sha256(raw).hexdigest()


def load_scope():
    raw = Path(__file__).with_name("SOURCE_MAP.json").read_bytes()
    require(sha(raw) == MAP_SHA, "Exact versioned current focus source map required")
    scope = json.loads(raw)
    require(scope.get("schema") == "pinkha-v3-current-focus-source-v1"
            and scope.get("appSource") == APP and scope.get("methodCount") == 23
            and scope.get("caseCount") == 39 and len(scope["methods"]) == 23
            and sum(row["case_count"] for row in scope["methods"].values()) == 39,
            "Explicit current23-method/39-case scope required")
    return scope


def load_api(path):
    require(path.is_absolute() and path.resolve() == path and path.is_file(),
            "Unaliased original current API required")
    raw = path.read_bytes()
    require(sha(raw) == API_SHA, "Exact c34cde current API required")
    api = types.ModuleType("pinkha_focus_original_c34cde_api")
    api.__file__ = str(path)
    exec(compile(raw, str(path), "exec"), api.__dict__)
    api.require_current_python()
    return api


def load_source_transition(api):
    path = Path(__file__).resolve().with_name("sdk_source_transition.py")
    raw = api.raw(path)
    require(sha(raw) == SOURCE_TRANSITION_SHA,
            "Exact reviewed a8fed SDK source-transition module required")
    module = types.ModuleType("pinkha_focus_a8fed_sdk_transition")
    module.__file__ = str(path)
    exec(compile(raw, str(path), "exec"), module.__dict__)
    return module


def declarations(raw, names, namespace, label):
    nodes = [node for node in ast.parse(raw).body
             if isinstance(node, (ast.FunctionDef, ast.ClassDef)) and node.name in names]
    require(len(nodes) == len(names) and {node.name for node in nodes} == set(names),
            "Exact original validation declarations required: " + label)
    exec(compile(ast.Module(body=nodes, type_ignores=[]), label, "exec"), namespace)
    return namespace


def create_profile(scope, read):
    """`read` supplies exact immutable original bytes; no native execution."""
    rows = {row["path"]: row for row in [*scope["originalAPIs"], scope["historicalProfile"]]}
    recorded = {}
    def original(path):
        raw = read(path)
        require(len(raw) == rows[path]["bytes"] and sha(raw) == rows[path]["sha256"],
                "Original focus validator source differs: " + path)
        recorded[path] = {"bytes": len(raw), "sha256": sha(raw)}
        return raw
    core_path = "Tools/Hanlin/wave15_core_profile.py"
    core = types.ModuleType("pinkha_v3_focus_original_core")
    core.__file__ = core_path
    exec(compile(original(core_path), core_path, "exec"), core.__dict__)
    host_ns = declarations(original("Tools/Hanlin/run_host_tests.py"),
                           ["HostTestProfile", "require", "test_cases", "validate_results"],
                           {"Enum": Enum, "re": re}, "original-focus-result-functions")
    host = types.SimpleNamespace(**{name: host_ns[name] for name in
                                   ("require", "test_cases", "validate_results")})
    enum_ns = declarations(original("Tools/PinkhaSimulatorGate/shared_editor_existing_build.py"),
                           ["enumerated_identifiers"], {"host": host},
                           "original-focus-enumeration-function")
    old_raw = original(scope["historicalProfile"]["path"])
    old_values = {}
    for node in ast.parse(old_raw).body:
        if isinstance(node, ast.Assign) and len(node.targets) == 1 and isinstance(node.targets[0], ast.Name):
            name = node.targets[0].id
            if name in {"METHODS", "METHOD_COUNT", "CASE_COUNT", "SOURCE_SHA256", "SUITE"}:
                old_values[name] = ast.literal_eval(node.value)
    require(old_values["METHOD_COUNT"] == len(old_values["METHODS"]) == 22
            and old_values["CASE_COUNT"] == 34
            and old_values["SOURCE_SHA256"] == scope["historicalSource"]["sha256"]
            and old_values["SUITE"] == scope["suite"], "Historical22/34 contract differs")
    require(all(scope["methods"].get(name) == row for name, row in old_values["METHODS"].items())
            and set(scope["methods"]) - set(old_values["METHODS"]) == {"keyboardBindingDoesNotSurviveRetiredInput"},
            "Original method/argument declarations were omitted or changed")
    profile = types.ModuleType("pinkha_v3_current_focus23_a8fed")
    profile.__file__ = __file__
    profile.__dict__.update(
        core=core, host=host, existing=types.SimpleNamespace(enumerated_identifiers=enum_ns["enumerated_identifiers"]),
        SUITE=scope["suite"], SOURCE_SHA256=scope["source"]["sha256"],
        METHOD_COUNT=scope["methodCount"], CASE_COUNT=scope["caseCount"], METHODS=scope["methods"],
    )
    declarations(old_raw, ["validate_results", "validate_enumeration"], profile.__dict__,
                 "original-focus-validators-selected-current23")
    profile.original_sources = recorded
    return profile


def current_contract(scope, profile, raw):
    require(len(raw) == scope["source"]["bytes"] and sha(raw) == scope["source"]["sha256"],
            "Exact a8fed current focus test source required")
    require(profile.core.inspect_declarations(raw.decode("utf-8")) == scope["methods"],
            "Current focus declaration or literal case changed")
    identifiers = sorted(scope["target"] + "/" + scope["suite"] + "/" + name + "("
                         + "".join(item["name"] + ":" for item in row["parameters"]) + ")"
                         for name, row in scope["methods"].items())
    require(identifiers == scope["compiledIdentifiers"] and len(set(identifiers)) == 23,
            "Current compiled selector inventory differs")
    return {
        "kind": "focus-lifecycle", "profile": scope["profile"], "profileSchema": scope["schema"],
        "source_path": scope["source"]["path"], "source_sha256": scope["source"]["sha256"],
        "sourceCommit": APP, "sourceMapSHA256": MAP_SHA,
        "methods": sorted(scope["suite"] + "/" + name for name in scope["methods"]),
        "compiled_identifiers": identifiers, "expected_methods": 23, "declared_cases": 39,
        "historicalContractUnchanged": True,
    }


def bind_original_focus_hooks(hooks, raw, selected_profile):
    """Select a versioned module only inside two unchanged original functions.

    This leaves sys.modules and the real historical module untouched. The
    original selector and host-validation dispatch still run their own complete
    predicates and the original stage/descriptor/inverse/result lifecycle.
    """
    require(sha(raw) == HOST_SHA, "Original current host consumer source changed")
    original_import = builtins.__import__
    def selected_import(name, globals=None, locals=None, fromlist=(), level=0):
        if name == "focus_lifecycle_profile" and level == 0:
            return selected_profile
        return original_import(name, globals, locals, fromlist, level)
    namespace = dict(hooks)
    namespace["__builtins__"] = dict(vars(builtins), __import__=selected_import)
    declarations(raw, ["invocation_selectors", "host_validation_module"], namespace,
                 "original-host-functions-explicit-current-focus-binding")
    for name in ("invocation_selectors", "host_validation_module"):
        hooks[name] = namespace[name]
    return {"originalHostSHA256": HOST_SHA, "selectedProfile": selected_profile.__name__,
            "sourceMapSHA256": MAP_SHA, "globalImportsChanged": False,
            "originalFunctionsChanged": False, "originalStageChanged": False}


def verify_tools(api, source, tool_commit):
    require(isinstance(tool_commit, str) and re.fullmatch(r"[0-9a-f]{40}", tool_commit),
            "Immutable current focus tool commit required")
    api.git(source, "merge-base", "--is-ancestor", APP, tool_commit)
    changed = api.git(source, "diff", "--name-only", APP, tool_commit).decode().splitlines()
    require(changed and all(path.startswith((PREFIX, DOC_PREFIX)) for path in changed),
            "Current focus tool source changed another scope")
    for name in ("current_focus.py", "run_focus.py", "SOURCE_MAP.json", "sdk_source_transition.py"):
        raw = api.raw(Path(__file__).with_name(name))
        require(raw == api.git(source, "show", tool_commit + ":" + PREFIX + name),
                "Running current focus file differs from its committed source: " + name)
    require(api.raw(Path(api.__file__)) == api.git(source, "show", UI + ":Tools/PinkhaV3UIAcceptance/current_ui.py"),
            "Current product-admission API differs from c34cde")
    return {"toolCommit": tool_commit, "changedPaths": changed, "sourceMapSHA256": MAP_SHA}
