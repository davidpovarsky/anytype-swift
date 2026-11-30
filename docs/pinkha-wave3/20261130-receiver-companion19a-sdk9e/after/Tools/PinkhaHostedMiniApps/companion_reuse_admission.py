#!/usr/bin/env python3
"""Explicit original-five reuse for a genuinely built paired companion.

This module reads original evidence only. It cannot run tests, resolve packages,
build or publish. Later paired UI failure remains the literal original failure.
"""
from __future__ import annotations
import hashlib
import json
from pathlib import PurePosixPath
import re
import types

MIB = 1024 ** 2
STATUS = "REUSED_VERIFIED_UNMODIFIED_FIVE_PASS"
READER = (22859, "ee9bf340684fff239faee4802160a9d2363c699b40b5534c519d5ce9ab71ee4d", "361b0f5caf289226248332a438096500d02d33c8")
CONTROLLER = (153911, "a6abe65d6e2a65c61deb998aa090a0e8558ae064d891d3180a7e836e118c0183", "eadeaec40d2cb23f772896ed3cae910ddda4cb34")
KEYS = ("bytes", "sha256", "gitBlob", "mode")


def require(ok, message):
    if not ok:
        raise ValueError(message)


def digest(raw):
    return hashlib.sha256(raw).hexdigest()


def git_blob(raw):
    return hashlib.sha1(b"blob " + str(len(raw)).encode() + b"\0" + raw).hexdigest()


def module(custody, reference, expected, name):
    raw = custody.read(reference, 2 * MIB)
    require((len(raw), digest(raw), git_blob(raw)) == expected, "Exact original reuse-validator source differs")
    result = types.ModuleType(name)
    result.__file__ = str(custody.local(reference))
    exec(compile(raw, result.__file__, "exec"), result.__dict__)
    return result


def repository_selection(custody, cfg, binding):
    """Reuse the exact producer's pure source join; do not run its preparation."""
    import types
    approved_raw = custody.read(cfg["approvedCompositionSpecification"], 2 * MIB)
    require(len(approved_raw) == 1509229
            and digest(approved_raw) == "d06d589145eb82ce6365ed04a0fb4d654f99dec83aca8df339722d0c6689f267"
            and git_blob(approved_raw) == "5476de6318efcba9ac05be82e2819e3165809373",
            "Exact reviewed fixture-source and six-pin specification required")
    approved = json.loads(approved_raw)
    require(cfg["source"] == {"commit": "19a2914573ae281f2cb41510abd78e4543d63734",
                "tree": "3b9d810aa94619e679911d0cf54eee212a8d1ec5"}
            and binding["source"]["commit"] == cfg["source"]["commit"]
            and binding["source"]["tree"] == cfg["source"]["tree"]
            and binding["source"]["parent"] == "4f1be30b4ee52e1d7836eea87464cf082382a4bf",
            "The diagnostic continuation is the exact reviewed direct4f sibling, not a descendant waiver")
    executed_ref = cfg["executedCompositionSpecification"]
    executed_raw = custody.read(executed_ref, 2 * MIB)
    inactive = b'  "ready": false,\n'
    active = b'  "ready": true,\n'
    require(len(executed_raw) == 1509228
            and digest(executed_raw) == "afa230da11b2d66ac1ca27a720ff7eba01146a2c7e8225ef3c9e479213c5997e"
            and git_blob(executed_raw) == "9d8e1c56f712136cb626d5de8293782f52eb106f"
            and approved_raw.count(inactive) == 1
            and executed_raw == approved_raw.replace(inactive, active, 1)
            and executed_ref["sourceCommit"] == binding["source"]["commit"] == cfg["source"]["commit"],
            "Actual activated specification is not the exact reviewed one-boolean successor")
    executed_spec = {"bytes": len(executed_raw), "sha256": digest(executed_raw),
        "gitBlob": git_blob(executed_raw), "mode": "100644"}
    reference = cfg["preparationSourceHelper"]
    helper_raw = custody.read(reference, MIB)
    require(len(helper_raw) == 76042
            and digest(helper_raw) == "60c43d0165228b71a93809f0a9d0904a31d5f8951f61ee4336c53c3fbe5902c9"
            and git_blob(helper_raw) == "80614bbe5ec2f03caef946360f2ce96468f5b8dc",
            "The whole original producer source-join helper differs")
    module = types.ModuleType("qualified_hanlin_family_source_join")
    module.__file__ = str(custody.local(reference))
    # Execute the authenticated bytes, not a second mutable filesystem read.
    # This name does not enter the original helper's __main__ runtime route.
    exec(compile(helper_raw, module.__file__, "exec"), module.__dict__)
    repository_join = module.fixture_source_selection(approved)
    module.join_companion_preparation_source(binding["source"],
        approved["preparationEvidenceReuse"]["source"], approved,
        cfg["source"]["commit"])
    correction = approved["preparationEvidenceReuse"]["fixtureStartupCorrection"]
    family = approved["preparationEvidenceReuse"]["fixtureFamilyCorrection"]
    fixture = {**correction["fixture"], "after": family["fixture"]["after"]}
    historical_refs = {}
    historical_records = {}
    for name in ("restoreReceipt", "lifetimeReceipt", "lifetimeLog", "regressionLog"):
        record = correction["originals"][name]
        raw = record["body"].encode("utf-8")
        require(len(raw) == record["bytes"] and digest(raw) == record["sha256"]
                and git_blob(raw) == record["gitBlob"],
                "An original 63bc result body differs: " + name)
        historical_refs[name] = {key: record[key] for key in ("bytes", "sha256", "gitBlob")}
        if name.endswith("Receipt"):
            historical_records[name] = json.loads(raw)
    restore, failed = historical_records["restoreReceipt"], historical_records["lifetimeReceipt"]
    require(correction["origin"]["sourceCommit"] == "63bc8aa918cae7bf3ec0b6d2e6a868564afe39e5"
            and correction["origin"]["overall"] == correction["origin"]["lifetime"] == "FAIL"
            and correction["origin"]["paired"] == "NOT_RUN"
            and restore["status"] == "PASS_CURRENT_PREPARATION_REUSE"
            and restore["allKnownGroupsClosed"] is True and len(restore["commands"]) == 54
            and failed["status"] == "FAIL" and failed["allKnownGroupsClosed"] is True
            and correction["preservation"]["actualFiveStarts"] == 5
            and correction["preservation"]["actualFiveFailures"] == 5
            and correction["preservation"]["actualFivePasses"] == 0
            and correction["preservation"]["companionBuilt"] is False
            and correction["regressions"]["tests"] == len(correction["regressions"]["methods"]) == 4
            and correction["regressions"]["status"] == "ORIGINAL_63BC_EXECUTED_PASS_CURRENT_REUSE_ONLY",
            "Historical restoration, failed lifetime and absent product must stay distinct")
    history = {"origin": correction["origin"], "originals": historical_refs,
        "restoreCommands": 54, "originalRegressionPasses": 4,
        "originalFourRegressionStatus": correction["regressions"]["status"],
        "lifetimeStarts": 5, "lifetimeFailures": 5, "lifetimePasses": 0,
        "pairedBuilt": False, "historicalFailedRunPromoted": False,
        "currentAcceptanceDerivedFromHistoricalFailure": False}
    # Preserve aa992's one pass and four failures as a separate source-bound
    # historical observation. Its queued pass does not count toward the changed
    # systemLarge fixture. The actual current focused receipt is required below.
    outcomes = family["actualOutcomes"]
    require(family["origin"]["sourceCommit"] == "aa992d9685af97c45ab15891eed3f6ea3d17293a"
            and family["origin"]["sourceTree"] == "de81f1ca3f00653607129fdce34175b1f85f4275"
            and family["origin"]["overall"] == family["origin"]["lifetime"] == "FAIL"
            and family["origin"]["paired"] == "NOT_RUN"
            and outcomes["restoreCommands"] == 54 and outcomes["restoreAllKnownGroupsClosed"] is True
            and outcomes["lifetimeCommands"] == 3 and outcomes["lifetimeAllKnownGroupsClosed"] is True
            and outcomes["methodsStarted"] == 5 and outcomes["methodsPassed"] == 1
            and outcomes["methodsFailed"] == 4 and outcomes["issues"] == 7
            and outcomes["passedMethod"] == "scriptWidgetCancellationRejectsQueuedPreparationBeforeSideEffects"
            and outcomes["queuedPassReusedForSuccessor"] is False
            and outcomes["necessaryCurrentMethods"] == 5
            and outcomes["companionBuilt"] is False
            and repository_join["previousSelected"] == {**family["fixture"]["before"], "mode": fixture["mode"]}
            and repository_join["compiledFamily"] == family["fixture"]["compiledFamily"] == "systemLarge",
            "Historical family-fixture outcomes cannot become current acceptance")
    history["familyPredecessor"] = {
        "origin": family["origin"], "actualOutcomes": outcomes,
        "originals": family["originals"],
        "referenceAuthority": "EXACT_WHOLE_REVIEWED_COMPOSITION_SPECIFICATION",
        "originalArtifactReadAgain": False, "queuedPassReused": False,
        "currentAcceptanceDerivedFromHistoricalFailure": False}
    continuation = approved["companionContinuation"]
    require(continuation["original4fResult"]["status"] == "FAIL"
            and continuation["original4fResult"]["currentCredit"] is False
            and continuation["source"] == binding["source"]["companionPredecessor"],
            "Failed4f and the later unmodified-five execution must retain separate origins")
    history["companionPredecessor"] = {"source": continuation["source"],
        "originalOutcome": continuation["original4fResult"],
        "currentAcceptanceDerivedFromHistoricalFailure": False}
    diagnostic = approved["preparationEvidenceReuse"]["pairedProcessDiagnosticCorrection"]
    prior = diagnostic["originalFailure"]
    require(diagnostic["status"] == "EXACT_DIAGNOSTIC_SOURCE_BOUND_RUNTIME_PENDING"
            and prior["sourceCommit"] == "39a9301028d07a2fcc5f9d9d496d482501e985c3"
            and prior["sourceTree"] == "afceb1e338de5d6d79254fe3641c034d5a6a36d5"
            and prior["runID"] == "46410584428" and prior["overall"] == "FAIL"
            and prior["pairedWitnessedClosure"] is False and prior["product"] is None
            and diagnostic["globalProcessListingClaimed"] is False
            and diagnostic["unknownPIDSignalOrOwnershipAllowed"] is False,
            "The earlier diagnostic failure and unclosed observation cannot become product or closure credit")
    history["processDiagnosticPredecessor"] = {"originalFailure": prior,
        "selectedDiagnosticSource": diagnostic["runner"],
        "historicalFailurePromoted": False, "priorClosureClaimed": False,
        "newProductOrRuntimeAcceptanceConferred": False}
    return approved, repository_join, fixture, history, executed_spec


def path_ref(custody, path):
    row = custody.entries.get(path)
    require(row is not None, "A required literal original evidence path is not retained")
    return {"path": path, "bytes": row["bytes"], "sha256": row["sha256"]}


def focused_acceptance(custody, cfg, binding, sdk, approved, before, after, focused):
    reader = module(custody, cfg["unmodifiedFiveReaderSource"], READER, "qualified_original_unmodified_five")
    controller = module(custody, cfg["compositionControllerSource"], CONTROLLER,
                        "qualified_original_composition_result_parser")
    selected = reader.configuration(approved)
    value = focused["lifetime"]
    require(focused["status"] == value["status"] == STATUS
            and focused["phase"] == "lifetime-reuse" and focused["failure"] is None
            and focused["allKnownGroupsClosed"] is True
            and focused["originalPerOwnerCallCap"] == 80
            and focused["maximumDirectOwnerCalls"] == 7
            and value["source"] == binding["source"]
            and value["origin"] == selected["origin"] == sdk["focusedAcceptanceOrigin"]
            and value["testsExecutedHere"] == sdk["focusedTestsExecutedHere"] == 0
            and value["focusedResolverExecutedHere"] is sdk["focusedResolverExecutedHere"] is False
            and value["compiledProductsReused"] is False and value["automaticTestFallback"] is False
            and value["currentAppOrCompanionAcceptance"] == "NOT_RUN"
            and value["packageLockAfter"] == sdk["genuineFocusedLock"]
            and value["acceptedOriginalResolvedLock"] == sdk["originalFocusedResolvedLock"],
            "Literal original-five reuse cannot become a fresh test, resolver or product pass")
    origin = value["custody"]
    expected = {row["path"]: row for row in selected["members"]}
    require(origin["originalMembers"] == 57 and origin["expandedBytes"] == 5210418
            and origin["allOriginalMemberCRCAndSHA256"] is True
            and origin["extractedTestsOrProductsExecuted"] is False
            and set(origin["files"]) == set(expected), "Complete accepted original custody is required")
    require(origin["archive"]["bytes"] == selected["artifact"]["bytes"]
            and origin["archive"]["sha256"] == selected["artifact"]["sha256"],
            "Whole accepted original five-method ZIP identity differs")
    custody.read(origin["archive"], selected["artifact"]["bytes"], keep=False)
    retained_paths = set()
    for name, pin in expected.items():
        actual = origin["files"][name]
        require(PurePosixPath(actual["path"]).name == name
                and actual["path"] not in retained_paths
                and actual["bytes"] == pin["bytes"] and actual["sha256"] == pin["sha256"]
                and actual["zipCRC32"] == pin["crc32"], "Whole original member identity differs")
        retained_paths.add(actual["path"])
        custody.read(actual, selected["limits"]["perMemberBytes"])
    def read(name):
        require(name in expected and PurePosixPath(name).name == name, "Unbound original five-method member")
        return custody.read(origin["files"][name], selected["limits"]["perMemberBytes"])
    original, snapshot, results = reader.verify_originals(approved, selected, read, controller.lifetime_results)
    require(value["originalReceipt"] == origin["files"]["receipt.original.json"] or
            {k: value["originalReceipt"][k] for k in ("path", "bytes", "sha256")} ==
            {k: origin["files"]["receipt.original.json"][k] for k in ("path", "bytes", "sha256")},
            "The reused original receipt is not the authenticated complete member")
    require(value["tests"] == results and custody.read(sdk["genuineFocusedLock"]) ==
            custody.read(value["acceptedOriginalResolvedLock"]) == reader.reference(read, original["resolvedLock"]),
            "The exact original methods/whole focused lock differ")
    current = custody.json(value["sourceAfter"], 32 * MIB)
    source_join = reader.join_source(approved, snapshot, current)
    require(value["sourceJoin"] == source_join and current["head"] == binding["source"]["commit"],
            "The retained exercised384/current source join differs")
    for actual in (before, after):
        joined = reader.join_source(approved, snapshot, actual)
        require(joined == source_join, "The paired compiler changed an actually exercised Platform input")
    preparation = custody.json(focused["preparationOriginal"], 16 * MIB)
    require(preparation["status"] == "PASS_CURRENT_PREPARATION_REUSE"
            and preparation["allKnownGroupsClosed"] is True
            and preparation["startedUnix"] == focused["startedUnix"]
            and preparation["prepared"]["source"] == binding["source"],
            "Actual current preparation and focused reuse must share the original owner clock/source")
    commands = focused["commands"]
    api = "repos/davidpovarsky/hanlin-ai/actions/"
    expected_argv = {
        "run": ["gh", "api", api + "runs/46390710577"],
        "jobs": ["gh", "api", api + "runs/46390710577/jobs?filter=all&per_page=100"],
        "artifact": ["gh", "api", api + "artifacts/15364151203"],
        "zip": ["gh", "api", api + "artifacts/15364151203/zip"],
        "macos": ["/usr/bin/sw_vers"], "xcode": ["xcodebuild", "-version"],
        "source": ["git", "ls-tree", "-r", "-z", "HEAD", "--", *controller.PACKAGE_ROOTS,
                   *(row["path"] for row in approved["outsideSourceRows"]), *sorted(controller.ROUTE_PATHS)],
    }
    require(len(commands) == focused["directOwnerCalls"] == focused["totalDirectOwnerCalls"] == 7,
            "Exactly the six original metadata/runtime reads and one complete source-tree read are required")
    actual_commands = {}
    for role, argv in expected_argv.items():
        matches = [row for row in commands if row["argv"] == argv]
        require(len(matches) == 1, "An original reuse admission command is missing or repeated")
        row = matches[0]
        reader.closure(row)
        require(row["cwd"] == cfg["originalSourceRoot"]
                and row["timeoutSeconds"] == (120 if role == "zip" else 30 if role in ("macos", "xcode", "source") else 60)
                and row["log"] == row["original"]["path"], "Original admission argv/path/timeout differs")
        custody.read(row["original"], 2 * MIB)
        if role == "zip":
            require(row["original"] == origin["archive"], "The single original ZIP read changed identity")
            custody.read(row["stderr"], 65536)
        actual_commands[role] = row
    for role, key in (("run", "originalRun"), ("jobs", "originalJobs"), ("artifact", "originalArtifact")):
        require(actual_commands[role]["original"] == value[key], "Literal original metadata reference differs")
    run, jobs, artifact = (custody.json(value[key], MIB) for key in ("originalRun", "originalJobs", "originalArtifact"))
    selected_jobs = [row for row in jobs["jobs"] if row["id"] == reader.JOB]
    require(run["id"] == int(reader.RUN) and run["run_attempt"] == 1 and run["head_sha"] == reader.SOURCE
            and run["workflow_id"] == 419196373 and run["status"] == "completed" and run["conclusion"] == "success"
            and jobs["total_count"] == len(jobs["jobs"]) and len(selected_jobs) == 1
            and selected_jobs[0]["run_id"] == int(reader.RUN) and selected_jobs[0]["head_sha"] == reader.SOURCE
            and selected_jobs[0]["status"] == "completed" and selected_jobs[0]["conclusion"] == "success"
            and artifact["id"] == selected["artifact"]["id"] and artifact["name"] == selected["artifact"]["name"]
            and artifact["size_in_bytes"] == selected["artifact"]["bytes"] and artifact["expired"] is False
            and artifact["digest"] == "sha256:" + selected["artifact"]["sha256"]
            and artifact["workflow_run"]["id"] == int(reader.RUN)
            and artifact["workflow_run"]["head_sha"] == reader.SOURCE,
            "Original accepted run/job/artifact metadata does not match its literal origin")
    prepared = preparation["prepared"]
    context = custody.json(prepared["currentAdoptionContext"], 16 * MIB)
    runtime_join = reader.join_runtime(original, read, custody.read(context["swiftVersion"]),
        custody.read(actual_commands["macos"]["original"]), custody.read(actual_commands["xcode"]["original"]),
        custody.json(prepared["systemCompilerObservation"]))
    require(runtime_join == value["runtimeJoin"], "Actual current runtime and original unmodified-five runtime differ")
    paired_root = str(PurePosixPath(cfg["originalPairedEvidence"]).parent)
    adoption_ref = path_ref(custody, paired_root + "/composition-preparation-reuse-admission.json")
    adoption = custody.json(adoption_ref, 16 * MIB)
    diagnostic = approved["preparationEvidenceReuse"]["pairedProcessDiagnosticCorrection"]["runner"]
    census = adoption["sourceCensus"]
    require({key: prepared["currentPreparationAdmission"][key] for key in ("path", "bytes", "sha256")} == adoption_ref
            and adoption["schemaVersion"] == 1 and adoption["status"] == "REUSED_VERIFIED_CURRENT_PREPARATION"
            and adoption["currentSource"] == binding["source"]
            and str(adoption["currentRunID"]) == str(binding["runID"])
            and str(adoption["currentRunAttempt"]) == str(binding["runAttempt"])
            and adoption["currentContext"] == prepared["currentAdoptionContext"]
            and adoption["automaticTestFallback"] is False
            and adoption["completedAcceptanceReplayed"] is False
            and census["processDiagnosticDifference"] == diagnostic
            and census["reviewedControlPaths"] == sorted(approved["preparationEvidenceReuse"]["continuationSourcePaths"])
            and len(census["reviewedControlPaths"]) == 10
            and diagnostic["path"] not in census["reviewedControlPaths"]
            and census["testFixtureDifference"]["path"] != diagnostic["path"],
            "Actual preparation census must retain the separate exact diagnostic and fixture differences")
    for observed in (before, after):
        require({key: observed["rows"][diagnostic["path"]][key] for key in KEYS}
                == {**diagnostic["after"], "mode": diagnostic["mode"]},
                "The paired compiler did not use the exactly selected diagnostic runner source")
    phase_ref = path_ref(custody, paired_root + "/composition-paired.receipt.json")
    phase = custody.json(phase_ref, 16 * MIB)
    require(phase["status"] in ("PASS_ORIGINAL_CURRENT_CROSS_PRODUCT_RUNNER", "FAIL")
            and phase["phase"] == "paired" and phase["allKnownGroupsClosed"] is True
            and phase["witnessedDescendantsClosed"] is True
            and phase["startedUnix"] == focused["startedUnix"]
            and phase["preparationOriginal"] == focused["preparationOriginal"]
            and phase["lifetimeOriginal"] == sdk["focusedReceipt"],
            "Paired failure/status and actual preparation/reuse lineage must remain literal")
    argv = ["xcodebuild", "-resolvePackageDependencies", "-project", "AI_HLY.xcodeproj",
            "-scheme", "HanlinMiniApps", "-clonedSourcePackagesDirPath", cfg["originalSourceRoot"] + "/build/SourcePackages"]
    resolvers = [row for row in phase["commands"] if row["argv"] == argv]
    require(len(resolvers) == 1 and resolvers[0]["timeoutSeconds"] == 1200,
            "One genuine complete current Xcode resolve remains required")
    reader.closure(resolvers[0])
    custody.read(resolvers[0]["original"], 64 * MIB, keep=False)
    full_graph = reader.join_full_dependency_graph(approved, custody.read(binding["resolvedLock"], 2 * MIB))
    return {"status": STATUS, "origin": selected["origin"], "originalResult": results,
        "completeOriginalMembers": 57, "exercisedSourceJoin": source_join, "runtimeJoin": runtime_join,
        "genuineCompanionGraphJoin": full_graph, "focusedTestsExecutedHere": 0,
        "focusedResolverExecutedHere": False, "genuineFullXcodeResolverInvocations": 1,
        "pairedPhaseReceipt": phase_ref, "pairedPhaseStatus": phase["status"],
        "preparationSourceAdmission": adoption_ref, "processDiagnosticDifference": diagnostic,
        "globalProcessListingClaimed": False, "historicalDiagnosticFailurePromoted": False,
        "pairedFailureReclassified": False, "originalFocusedResolvedLock": sdk["originalFocusedResolvedLock"],
        "sourceCompatibilityOrProductAcceptanceConferredByFiveTests": False}


