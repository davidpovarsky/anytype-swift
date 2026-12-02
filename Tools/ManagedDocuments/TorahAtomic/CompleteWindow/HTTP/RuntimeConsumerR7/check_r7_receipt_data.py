#!/usr/bin/env python3
"""Focused source/DATA checks; no controller import, runtime or root qualification.

Only the named pure AST definitions are evaluated. Main, imports, filesystem
verification and process/forward/drain functions from the controllers never run.
All mutated payloads below are deliberately invalid synthetic DATA.
"""
import argparse
import ast
import copy
import hashlib
import json
from pathlib import Path


def digest(raw):
    return hashlib.sha256(raw).hexdigest()


def selected(path):
    raw = path.read_bytes()
    text = raw.decode()
    lines = text.splitlines(keepends=True)
    tree = ast.parse(text, filename=str(path))
    names = {"Refused", "require", "sha", "verify_exact_r7_processes", "require_exact_r7_root"}
    definitions = [n for n in tree.body if isinstance(n, (ast.FunctionDef, ast.ClassDef)) and n.name in names]
    constants = [n for n in tree.body if isinstance(n, ast.Assign) and
                 any(isinstance(t, ast.Name) and t.id == "R7_SERIALIZATION_EXCEPTION" for t in n.targets)]
    assert {n.name for n in definitions} == names and len(constants) == 1
    literal = ast.literal_eval(constants[0].value)
    common = {n.name: "".join(lines[n.lineno - 1:n.end_lineno]) for n in definitions}
    return raw, definitions, constants[0], literal, common


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--source-dir", type=Path, required=True)
    parser.add_argument("--actual-data-dir", type=Path, required=True)
    args = parser.parse_args()
    darwin = selected(args.source_dir / "run_precompiled_darwin.py")
    windows = selected(args.source_dir / "relay_windows.py")
    assert darwin[3:] == windows[3:]
    # This namespace has no OS, subprocess, importlib, network or controller module.
    namespace = {"json": json, "hashlib": hashlib}
    module = ast.Module(body=[darwin[2], *darwin[1]], type_ignores=[])
    exec(compile(ast.fix_missing_locations(module), "<selected-pure-r7-DATA>", "exec"), namespace)
    verify = namespace["verify_exact_r7_processes"]
    root_verify = namespace["require_exact_r7_root"]
    refused = namespace["Refused"]
    filenames = ("result.json", "host-precompile-process.json", "host-precompile-bin-path-process.json")
    original = [(args.actual_data_dir / n).read_bytes() for n in filenames]
    final, build, metadata = verify(*original)
    assert final["state"] == "FAIL_RETAINED_NO_RETRY"
    cases = []

    def encode(value):
        return (json.dumps(value, sort_keys=True, indent=2, allow_nan=False) + "\n").encode()

    def reject(name, values):
        try:
            verify(*values)
        except refused as error:
            cases.append({"case": name, "kind": "SYNTHETIC_INVALID_DATA", "result": "REFUSED",
                          "reason": str(error)})
        else:
            raise AssertionError("changed R7 DATA was admitted: " + name)

    reject("exact-final-byte-hash-drift", [original[0] + b"\n", *original[1:]])
    value = copy.deepcopy(final)
    value["processReceiptErrors"].append({"type": "RuntimeError", "message": "original-process-receipt-changed"})
    reject("third-serialization-error", [encode(value), *original[1:]])
    value = copy.deepcopy(final)
    value["processReceiptErrors"][0]["message"] = "synthetic-different-error"
    reject("different-error-code", [encode(value), *original[1:]])
    value = copy.deepcopy(final)
    value["resourcesAfter"]["ownedDiskBudget"]["state"] = "VIOLATION"
    reject("final-resource-refusal", [encode(value), *original[1:]])
    value, changed = copy.deepcopy(final), copy.deepcopy(build)
    changed["ownedGroupGone"] = False
    value["build"] = changed
    reject("synchronized-build-process-drift", [encode(value), encode(changed), original[2]])
    changed = copy.deepcopy(metadata)
    changed["executionErrors"] = [{"stage": "synthetic", "type": "SyntheticData", "message": "not original"}]
    reject("metadata-process-drift", [original[0], original[1], encode(changed)])
    value = copy.deepcopy(final)
    value["failure"] = {"type": "SyntheticData", "message": "not the serialization defect"}
    reject("additional-failure-field", [encode(value), *original[1:]])
    value = copy.deepcopy(final)
    value["runnerSHA256"] = "0" * 64
    reject("different-precompile-controller", [encode(value), *original[1:]])
    template = json.loads((args.source_dir / "root-compile-qualification.PROPOSED.template.json").read_bytes())
    artifact = json.loads((args.actual_data_dir / "runtime-artifact.json").read_bytes())
    try:
        root_verify(template, artifact, final["artifactManifest"])
    except refused as error:
        cases.append({"case": "unadmitted-root-template", "kind": "ACTUAL_SOURCE_TEMPLATE",
                      "result": "REFUSED", "reason": str(error)})
    else:
        raise AssertionError("source template granted root qualification")
    assert len(cases) == 9
    assert [(args.actual_data_dir / n).read_bytes() for n in filenames] == original
    result = {"contract": "pinkha-r7-consumer-pure-data-check-v1", "state": "PASS_SOURCE_AND_DATA_ONLY",
              "controllerModulesImported": 0, "runtimeInvocations": 0, "compilerInvocations": 0,
              "successfulRootQualificationsFabricated": 0, "originalFinalStatePreserved": final["state"],
              "actualReceiptDataJoined": True, "identicalPureDefinitions": sorted(darwin[4]),
              "identicalExceptionConstant": True,
              "sourceHashes": {"run_precompiled_darwin.py": digest(darwin[0]),
                               "relay_windows.py": digest(windows[0])},
              "actualInputHashes": {n: digest(b) for n, b in zip(filenames, original)},
              "syntheticNegativeCount": 8, "unadmittedTemplateNegativeCount": 1, "cases": cases}
    print(json.dumps(result, indent=2, sort_keys=True))


if __name__ == "__main__":
    main()
