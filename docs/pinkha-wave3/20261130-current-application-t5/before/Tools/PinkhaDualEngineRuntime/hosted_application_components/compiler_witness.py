"""Selected original sources in actual retained Application compiler inputs.

The complete 64/10 compiler gate runs before this reader. Original hosted
absolute paths remain provenance; no samefile claim is made across hosts.
"""
from __future__ import annotations
import copy
import hashlib
from pathlib import Path
import shlex
from context import require, physical, stable, sha, git_blob, relative, MIB

def verify(current, fixture, expected_sources, source_commit, native_proof, pulse):
    fixture = physical(fixture, True)
    receipt, custody = current["receipt"], current["custody"]
    require(source_commit == receipt["sourceCommit"] == current["before"]["commit"]
            and native_proof == receipt["compilerInputRetention"]["native"]
            and current["proof"]["compilerInputs"]["native"]["target"] == "AnytypeTests"
            and current["proof"]["compilerInputs"]["native"]["requiredSources"] == 64,
            "Actual admitted complete Application native compiler origin is mandatory")
    proof = custody.json(native_proof)
    require(proof["schema"] == "pinkha-hosted-actual-compiler-input-originals-v1"
            and proof["status"] == "RETAINED_ACTUAL_COMPILER_INPUTS_NOT_TEST_EXECUTION"
            and proof["sourceCommit"] == source_commit and proof["target"] == "AnytypeTests"
            and proof["testsExecuted"] == 0, "Untranslated actual Application compiler receipt required")
    rows = proof["requiredSources"]
    require(len(rows) == 64 and len({r["repositoryPath"] for r in rows}) == 64,
            "Complete unique actual native compiler membership differs")
    selected = {}
    for name, expected in expected_sources.items():
        relative(name)
        matches = [r for r in rows if r["repositoryPath"] == name]
        require(len(matches) == 1, "Selected source missing or duplicated in genuine compiler membership: " + name)
        row = matches[0]
        require(row["sha256"] == expected and row["compiledPath"] == proof["compiledRoot"] + "/" + name
                and current["effective"]["files"][name] == {k: row[k] for k in ("bytes", "sha256")},
                "Selected source differs from actual effective compiler source")
        raw = stable(fixture / name, row, pulse, 2*MIB)
        require(sha(raw) == expected, "The independent fixture is not the original compiled selected source")
        selected[name] = copy.deepcopy(row)
    require(selected, "A finite nonempty exact selected source set is required")
    witnesses = []
    for item in proof["actualCompilerFileLists"]:
        require("anytypetests.build" in [p.casefold() for p in Path(item["originalPath"]).parts],
                "Actual native compiler FileList must belong to AnytypeTests")
        raw = custody.read(item["retained"], 4*MIB)
        require(len(raw) == item["bytes"] and sha(raw) == item["sha256"], "Original retained FileList changed")
        paths = []
        for line in raw.decode().splitlines():
            if line.strip():
                words = shlex.split(line)
                require(len(words) == 1, "Ambiguous compiler FileList entry")
                paths.append(words[0])
        for row in selected.values():
            require(sum(p.casefold() == row["compiledPath"].casefold() for p in paths) == 1,
                    "Selected actual compiler input missing or repeated in FileList")
        require(item["compilerInvocations"] and all(x["moduleName"] == "AnytypeTests" for x in item["compilerInvocations"]),
                "The already-admitted original compiler invocation is missing")
        witnesses.append({"retainedFileList": item["retained"], "originalPath": item["originalPath"],
                          "compilerInvocations": copy.deepcopy(item["compilerInvocations"]),
                          "wholeCompilerLog": proof["buildLog"]})
    require(witnesses, "At least one authentic target compiler witness is required")
    return {"schema": "pinkha-current-application-selected-compiler-witness-v1", "source_commit": source_commit,
        "source_hashes": dict(expected_sources), "native_compilation_proof": copy.deepcopy(native_proof),
        "actual_native_compiler_witnesses": witnesses, "selectedOriginalRows": selected,
        "completeCompilerAdmission": current["proof"]["compilerInputs"],
        "producerPathsRemainOriginal": True, "crossHostSamefileClaimed": False,
        "sourceReceiptRewritten": False, "tests_executed": 0,
        "witness_validator_sha256": sha(Path(__file__).read_bytes())}

def support(current, fixture, expected, historical, pulse):
    """Explicit current compiled implementation, separate from old support pins."""
    require(isinstance(expected, dict) and set(expected) == set(historical),
            "Every named historical supporting implementation requires an explicit current binding")
    custody, receipt = current["custody"], current["receipt"]
    result = {}
    state = current["applicationState"]
    stages = {"installed": state["materialization"]["installed"], **state["materialization"]["checks"]}
    for name, pin in expected.items():
        relative(name)
        if name == "Dependencies/Hanlin/Packages/HanlinPresentationSDK/Package.swift":
            require(pin == {"origin": "current-application-generated-root-package",
                            "installedRelativePath": "Package.swift", "selectedProduct": "HanlinPresentationSDK"},
                    "Only the named historical package role may use the genuine generated unified package")
            observations = {}
            first = None
            for stage, record in stages.items():
                installed = custody.json(record["originals"]["installation"], 64*MIB)
                metadata = custody.json(record["originals"]["metadata"], 64*MIB)
                marker = custody.json(record["originals"]["marker"], 64*MIB)
                physical_rows = custody.json(record["physicalSource"], 64*MIB)
                package = custody.read(record["originals"]["package"], 4*MIB)
                item = physical_rows["inventory"]["Package.swift"]
                require(pin["selectedProduct"] in installed["products"] == metadata["selectedProducts"]
                        == state["sourceContract"]["products"] and item["kind"] == "file"
                        and item["bytes"] == len(package) and item["sha256"] == sha(package)
                        == installed["generatedSHA256"]["Package.swift"]
                        == marker["generated"]["Package.swift"]["sha256"],
                        "Whole genuine generated root package/selected product differs")
                require(first is None or first == package, "Generated compiled root package changed across stages")
                first = package
                observations[stage] = {"packageOriginal": record["originals"]["package"],
                    "installationOriginal": record["originals"]["installation"],
                    "metadataOriginal": record["originals"]["metadata"], "physicalOriginal": record["physicalSource"],
                    "generatedGitBlob": git_blob(package), "inventoryRow": copy.deepcopy(item)}
            result[name] = {**pin, "stages": observations, "historicalNestedManifestCompiled": False,
                "genuineUnifiedManifestCompiled": True, "fullGraphAdmission": current["proof"]["applicationResolution"]}
            continue
        require(isinstance(pin, dict) and set(pin) == {"bytes", "sha256", "gitBlob", "mode", "origin"}
                and pin["mode"] in ("100644", "100755"), "Whole Root-qualified current support identity is unbound")
        if name.startswith("Dependencies/Hanlin/"):
            require(pin["origin"] == "current-application-installed-sdk", "Exact current SDK support origin required")
            sdk_path = name.removeprefix("Dependencies/Hanlin/")
            observations = {}
            for stage, record in stages.items():
                physical_rows = custody.json(record["physicalSource"], 64*MIB)
                installed = custody.json(record["originals"]["installation"], 64*MIB)
                require(any(sdk_path == r or sdk_path.startswith(r.rstrip("/") + "/")
                            for r in installed["sourcePaths"]), "Current selected13 installation omits the support source")
                tracked, item = physical_rows["trackedSourceJoin"][sdk_path], physical_rows["inventory"][sdk_path]
                require(item["kind"] == "file" and all(tracked[k] == item[k] == pin[k] for k in ("bytes", "sha256"))
                        and tracked["gitBefore"]["gitBlob"] == tracked["physicalGitBlob"] == pin["gitBlob"]
                        and tracked["gitBefore"]["mode"] == pin["mode"]
                        and tracked["mode"] == item["mode"] == int(pin["mode"][-3:], 8),
                        "Actual current installed/check-stage support source differs")
                observations[stage] = {"physicalOriginal": record["physicalSource"],
                    "installationOriginal": record["originals"]["installation"], "row": copy.deepcopy(tracked)}
            result[name] = {"origin": pin["origin"], "sdkRevision": receipt["sdkRevision"], "stages": observations}
        else:
            require(pin["origin"] == "current-compiled-source"
                    and current["effective"]["files"][name] == {k: pin[k] for k in ("bytes", "sha256")},
                    "Supporting implementation is not an actual effective compiler input")
            raw = stable(Path(fixture) / name, pin, pulse, 4*MIB)
            require(git_blob(raw) == pin["gitBlob"], "Whole current support Git identity differs")
            result[name] = {"origin": pin["origin"], "sourceCommit": receipt["sourceCommit"], "identity": copy.deepcopy(pin)}
    return {"schema": "pinkha-current-application-component-support-v1", "historicalSupportPins": copy.deepcopy(historical),
            "currentSupport": result, "historicalSupportEqualityClaimed": False,
            "legacyReceiptAdapted": False, "testsExecuted": 0}
