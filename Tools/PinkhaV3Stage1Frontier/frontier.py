#!/usr/bin/env python3
"""Current a8fed Stage1 frontier; original sources and acceptance predicates stay whole.

This version supplies executable paths for sixteen remaining methods. The complete
50-method census also records the other paths, without treating an unavailable
adapter, setup method, or diagnostic as a successful product acceptance.
"""
from __future__ import annotations

import ast
import builtins
import copy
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
TRANSITION_SHA = "902582278d2f10a1901cd14a66ce1bad8829ac891ef1ab73f9691313313b7d18"
MAP_SHA = "ccfb857a98419642f1469b0507a97843a15dd23a8457bb5def4e35a134b3d5ca"
PREFIX = "Tools/PinkhaV3Stage1Frontier/"
DOC_PREFIX = "docs/validation/20261213-v3-stage1-frontier/"
WAVE = "Tools/PinkhaSimulatorGate/run_wave15_acceptance.py"
UI27 = "Tools/PinkhaSimulatorGate/run_ui27.py"
STARTUP = "Tools/CurrentAppleValidation/combined_heart_semantics/wave2/torah_ui_profile.py"
TORAH = "Tools/CurrentAppleValidation/combined_heart_semantics/wave2/torah_ui_consumer.py"
CORE_LANES = ("editor-remainder", "authoring", "quote-drop", "properties",
              "canonical-properties", "properties-set", "footnote-navigation")


def require(value, reason):
    if not value:
        raise ValueError(reason)


def sha(value):
    return hashlib.sha256(value).hexdigest()


def declarations(raw, names, namespace, label):
    nodes = [node for node in ast.parse(raw).body
             if isinstance(node, (ast.FunctionDef, ast.ClassDef)) and node.name in names]
    require(len(nodes) == len(names) and {node.name for node in nodes} == set(names),
            "Exact original declarations required: " + label)
    exec(compile(ast.Module(body=nodes, type_ignores=[]), label, "exec"), namespace)


def load_api(path):
    require(path.is_absolute() and path.resolve() == path and path.is_file(),
            "Unaliased original current API required")
    raw = path.read_bytes()
    require(sha(raw) == API_SHA, "Exact UIc34 controller required")
    module = types.ModuleType("pinkha_stage1_frontier_original_c34")
    module.__file__ = str(path)
    exec(compile(raw, str(path), "exec"), module.__dict__)
    module.require_current_python()
    return module


def load_scope():
    path = Path(__file__).with_name("SOURCE_MAP.json")
    raw = path.read_bytes()
    require(sha(raw) == MAP_SHA, "Exact versioned Stage1 source map required")
    value = json.loads(raw)
    require(value.get("schema") == "pinkha-v3-current-stage1-frontier-source-v2"
            and value.get("appSource") == APP and value.get("uiSource") == UI
            and value.get("declarationCount") == 50 and value.get("remainingCount") == 46
            and value.get("executableRemainingCount") == 16
            and tuple(value.get("executableLanes", {})) == CORE_LANES,
            "Complete current50/remaining46/executable16 scope required")
    methods = [m["class"] + "/" + m["method"] for row in value["inputs"] for m in row["methods"]]
    require(len(value["inputs"]) == 15 and len(methods) == len(set(methods)) == 50,
            "Current Stage1 declaration census changed")
    selected = [method for row in value["executableLanes"].values() for method in row["selectors"]]
    require(len(selected) == len(set(selected)) == 16 and set(selected) <= set(methods)
            and set(selected).isdisjoint(value["firstFour"]),
            "Executable remaining selection overlaps or omits its reviewed methods")
    require(set(methods) == set(value["routes"]) and len(value["firstFour"]) == 4,
            "Every current method requires its explicit route")
    return value


def select(scope, lane):
    require(lane in CORE_LANES, "This current adapter does not execute that lane")
    row = copy.deepcopy(scope["executableLanes"][lane])
    require(row["selectors"] and len(row["selectors"]) == len(set(row["selectors"])),
            "Empty or duplicate exact lane selection")
    return row


def verify_tools(api, source, commit):
    require(re.fullmatch(r"[0-9a-f]{40}", commit or "") is not None,
            "Explicit immutable frontier tool commit required")
    api.git(source, "merge-base", "--is-ancestor", APP, commit)
    changed = api.git(source, "diff", "--name-only", APP, commit).decode().splitlines()
    require(changed and all(p.startswith((PREFIX, DOC_PREFIX)) for p in changed),
            "Frontier tool source changed an App, fixture, UI or historical gate")
    rows = {}
    for name in ("frontier.py", "run_frontier.py", "SOURCE_MAP.json", "sdk_source_transition.py"):
        path = Path(__file__).with_name(name)
        value = api.raw(path)
        require(value == api.git(source, "show", commit + ":" + PREFIX + name),
                "Frontier executable differs from its immutable source: " + name)
        rows[name] = {"bytes": len(value), "sha256": sha(value)}
    require(rows["sdk_source_transition.py"]["sha256"] == TRANSITION_SHA,
            "Reviewed a8fed SDK transition helper changed")
    return {"commit": commit, "files": rows, "productSourceChanged": False}


def load_transition(api):
    path = Path(__file__).with_name("sdk_source_transition.py")
    raw = api.raw(path)
    require(sha(raw) == TRANSITION_SHA, "Exact current SDK transition helper required")
    module = types.ModuleType("pinkha_stage1_frontier_a8fed_transition")
    module.__file__ = str(path)
    exec(compile(raw, str(path), "exec"), module.__dict__)
    return module


def verify_sources(api, source, scope):
    pairing = api.validate_ui_pairing(source, APP, source, UI)
    actual = api.git(source, "ls-tree", "-r", UI, "PinkhaStage1Acceptance").decode().splitlines()
    tree = {}
    for line in actual:
        info, path = line.split("\t", 1)
        mode, kind, blob = info.split()
        require(kind == "blob", "Stage1 inputs must be whole Git blobs")
        tree[path] = (mode, blob)
    require(set(tree) == {row["path"] for row in scope["inputs"]},
            "Current whole Stage1 input set changed")
    for row in scope["inputs"]:
        raw = api.git(source, "show", UI + ":" + row["path"])
        require(tree[row["path"]] == (row["mode"], row["blob"])
                and len(raw) == row["bytes"] and sha(raw) == row["sha256"],
                "Current Stage1 bytes/modes/blob differ: " + row["path"])
    return {"pairing": pairing, "inputs": scope["inputs"], "methodDeclarations": 50,
            "runtimeAccepted": False}


def original_reader(api, source, scope, output):
    pins = {row["path"]: row for row in scope["originalAPIs"]}
    recorded = {}
    def read(path):
        require(path in pins, "Unreviewed original frontier helper")
        raw = api.git(source, "show", APP + ":" + path)
        pin = pins[path]
        require(len(raw) == pin["bytes"] and sha(raw) == pin["sha256"],
                "Original frontier helper differs: " + path)
        api.write_bytes(output / path, raw)
        recorded[path] = {"bytes": len(raw), "sha256": sha(raw)}
        return raw
    return read, recorded


def original_wave(read):
    """Exact fixture/console/selector declarations, with their original constants."""
    ui27 = ast.parse(read(UI27))
    smoke = [n for n in ui27.body if isinstance(n, ast.Assign)
             and any(isinstance(t, ast.Name) and t.id == "SMOKE" for t in n.targets)]
    require(len(smoke) == 1, "Original Inspector method constant required")
    ui_ns = {}
    exec(compile(ast.Module(body=smoke, type_ignores=[]), "original-ui27-smoke", "exec"), ui_ns)
    import plistlib
    ns = dict(Path=Path, json=json, hashlib=hashlib, re=re, plistlib=plistlib,
              shared=types.SimpleNamespace(SMOKE=ui_ns["SMOKE"]),
              HANLIN_LANES=frozenset(("hanlin-native", "hanlin-selection")))
    raw = read(WAVE)
    assignments = [n for n in ast.parse(raw).body if isinstance(n, ast.Assign)
                   and any(isinstance(t, ast.Name) and t.id == "LANES" for t in n.targets)]
    require(len(assignments) == 1, "Original Wave15 lane declarations required")
    exec(compile(ast.Module(body=assignments, type_ignores=[]), "original-wave15-lanes", "exec"), ns)
    declarations(raw, ["require", "nonempty", "preparation_environment", "fixture_environment",
                       "validate_source_header_cases", "validate_type_switch_fixture",
                       "property_environment", "validate_device_language", "source_methods"],
                 ns, "original-wave15-frontier-functions")
    return types.SimpleNamespace(**{k: v for k, v in ns.items() if not k.startswith("__")})


def authoring_startup(original, raw, wave):
    """Versioned authoring selection of the exact original startup predicates.

    The historical module's map and functions are never edited. The same function
    bodies run in a private namespace with one explicit original Authoring lane.
    Swift still independently verifies its allowed lane and all observed hashes.
    """
    require("authoring" not in original.STARTUP_LANES,
            "Historical startup profile unexpectedly changed")
    spec = wave.LANES["authoring"]
    require(spec["preparation"] == "SimulatorAcceptancePreparationTests/prepareRealUIFixture"
            and spec["fixture"] == "pinkha-simulator-ui27-fixture.json"
            and spec["suite"] == "PinkhaAuthoringAcceptanceUITests"
            and len(spec["methods"]) == 6, "Exact original Authoring6 lane required")
    ns = dict(original.__dict__)
    ns.update(__name__="pinkha_stage1_frontier_authoring_startup",
              STARTUP_LANES={**copy.deepcopy(original.STARTUP_LANES), "authoring": copy.deepcopy(spec)})
    declarations(raw, ["validate_startup_environment", "startup_environment"], ns,
                 "unchanged-startup-predicates-current-authoring")
    return types.SimpleNamespace(startup_environment=ns["startup_environment"],
                                 validate_startup_environment=ns["validate_startup_environment"],
                                 STARTUP_LANES=ns["STARTUP_LANES"])


def original_preservation(read):
    """Load the unchanged three-file preservation closure in private modules."""
    paths = {name: "Tools/PinkhaSimulatorGate/" + name + ".py"
             for name in ("destination_artifacts", "local_properties_origin", "type_preservation")}
    modules = {}
    def original_import(name, globals=None, locals=None, fromlist=(), level=0):
        if level == 0 and name in paths:
            return load(name)
        return builtins.__import__(name, globals, locals, fromlist, level)
    def load(name):
        if name in modules:
            return modules[name]
        private_name = "pinkha_stage1_frontier_original_" + name
        module = types.ModuleType(private_name)
        module.__file__ = paths[name]
        module.__dict__["__builtins__"] = dict(vars(builtins), __import__=original_import)
        modules[name] = module
        sys.modules[private_name] = module
        exec(compile(read(paths[name]), paths[name], "exec"), module.__dict__)
        return module
    return load("type_preservation")


def canonical_environment(read, api):
    namespace = {"require": api.require}
    declarations(read(TORAH), ["_canonical_environment"], namespace,
                 "original-canonical-preparation-console-binding")
    return namespace["_canonical_environment"]


def validate_lane(scope, lane, wave):
    selected = select(scope, lane)
    original_lane = selected["startupLane"]
    spec = wave.LANES[original_lane]
    require(selected["preparation"] == spec["preparation"]
            and selected["fixture"] == spec["fixture"]
            and selected["preparationEnvironment"] == spec["preparation_environment"],
            "Current lane replaced its original preparation or fixture")
    if lane == "footnote-navigation":
        require(selected["selectors"] == [
            "PinkhaAuthoringAcceptanceUITests/testFootnoteNavigatorBodyReferenceCloseAndColdRelaunch"]
                and selected.get("newOriginalSelectorSource") == APP,
                "Exact new original Footnote selector requires its current App source")
    elif lane != "editor-remainder":
        require(selected["selectors"] == [spec["suite"] + "/" + n for n in spec["methods"]],
                "Current lane silently omitted an original selected method")
    else:
        require(selected["selectors"] == [
            "PinkhaStage1AcceptanceUITests/testMiddleSplitMergeUndoRedoAndColdReopen",
            "PinkhaStage1AcceptanceUITests/testPartialRangeReplacementUndoRedoAndColdReopen"],
            "Exact two remaining current editor methods required")
    return selected
