#!/usr/bin/env python3
"""Join the six original Application checkout-stage copies without live-path aliases.

This pure input proof is intended for the existing hosted product receiver. It
does not admit an App, SDK, companion, build, test or resolved dependency graph.
The existing receiver owns whole artifact custody and supplies read_original;
this module never opens or rewrites a historical producer path.
"""
from __future__ import annotations

import hashlib
import json
from pathlib import PurePosixPath
import re

STAGES = ("after-resolve", "after-app", "after-ui")
RECORD_LIMIT = 64 * 1024 ** 2
APP_STATUS = "PASS_HOSTED_ORIGINAL_APPLICATION_AND_COMPLETE_UI_BUILD_NOT_ACCEPTANCE"
APP_CALLER_SHA256 = "e11d86e69b302acbe798190ae9437e9cdf3aeaaa4721681ed1898673c0d9d6b8"
APP_HELPER_SHA256 = "f005662be106c377b2c28df25854b45469fb52226b04b4ea9339d905c315cf74"
LOCK_PATH = "Anytype.xcodeproj/project.xcworkspace/xcshareddata/swiftpm/Package.resolved"


def require(value, message):
    if not value:
        raise ValueError(message)


def original_path(value):
    require(isinstance(value, str) and value and "\\" not in value,
            "Literal original POSIX path required")
    path = PurePosixPath(value)
    require(path.is_absolute() and path.as_posix() == value
            and all(part not in ("", ".", "..") for part in value.split("/")[1:]),
            "Noncanonical original producer path")
    return value


def reference(value):
    require(isinstance(value, dict) and set(value) == {"path", "bytes", "sha256"}
            and type(value["bytes"]) is int and 0 <= value["bytes"] <= RECORD_LIMIT
            and isinstance(value["sha256"], str)
            and re.fullmatch(r"[0-9a-f]{64}", value["sha256"]),
            "Closed bounded whole original reference required")
    original_path(value["path"])
    return value


def admit_application_stage_copies(receipt, app, read_original):
    """Read only exact copied-original refs from the authenticated custody map.

    Repeated live workspace paths may have different stage-specific bytes. They
    remain metadata in the original proofs and never become global aliases.
    """
    require(isinstance(receipt, dict) and receipt.get("status") == APP_STATUS
            and receipt.get("sourceMode") == "application-v1"
            and receipt.get("controllerSHA256") == APP_CALLER_SHA256
            and receipt.get("legacy1025ScopeClaimed") is False
            and receipt.get("historicalMain56Claimed") is False
            and receipt.get("testsExecuted") == 0 and receipt.get("runtimeAcceptance") is False,
            "Exact full Application producer origin required")
    require(receipt["sourceCommit"] == app["source"]["commit"]
            and receipt["sourceTree"] == app["source"]["tree"]
            and app["sourceMode"] == "application-v1"
            and app["builderSource"]["sha256"] == APP_CALLER_SHA256
            and app["applicationInputsSource"]["sha256"] == APP_HELPER_SHA256,
            "Current Application source/helper contract differs")
    evidence = original_path(app["originalEvidenceRoot"])
    source = original_path(app["originalSourceRoot"])
    run_root = original_path(app["originalRunRoot"])
    require(evidence == run_root + "/evidence",
            "Exact original Application evidence root required")

    reads = []

    def body(value, expected_path=None):
        pin = reference(value)
        if expected_path is not None:
            require(pin["path"] == expected_path, "Unexpected original stage-copy path")
        raw = read_original(pin)
        require(isinstance(raw, bytes) and len(raw) == pin["bytes"]
                and hashlib.sha256(raw).hexdigest() == pin["sha256"],
                "Authenticated copied-original body differs")
        reads.append(pin)
        return raw

    resolution = json.loads(body(receipt["applicationResolution"],
                                 evidence + "/application-resolution.json"))
    require(resolution.get("schema") == "pinkha-hosted-genuine-application-resolution-v1"
            and resolution.get("status") ==
                "PASS_GENUINE_FULL_APPLICATION_RESOLUTION_AND_UNCHANGED_COMPILER_INPUTS"
            and resolution.get("historicalMain56Claimed") is False
            and resolution.get("genuineResolverInvocations") == 1
            and resolution.get("compiledWithAuthoredSeedClaimed") is False
            and set(resolution["checkoutProofs"]) == set(STAGES),
            "Full Application compiler-stage resolution originals required")
    genuine_lock = body(resolution["generatedLock"],
                        evidence + "/application-originals/genuine-application-lock.json")
    require(hashlib.sha256(genuine_lock).hexdigest() == receipt["lockSHA256"],
            "The copied lock is not the actual compiled resolver output")
    role_rows = (
        ("workspaceState", "workspaceStateOriginal", ".workspace-state.original.json",
         run_root + "/app-derived/SourcePackages/workspace-state.json"),
        ("actualResolvedLock", "actualResolvedLockOriginal", ".resolved-lock.original.json",
         source + "/" + LOCK_PATH),
    )
    copies, selected = set(), []
    for stage in STAGES:
        proof_ref = resolution["checkoutProofs"][stage]
        proof = json.loads(body(proof_ref, evidence + "/application-checkouts-" + stage + ".json"))
        require(proof.get("stage") == stage, "Checkout-stage label differs")
        for live_key, copy_key, suffix, live_path in role_rows:
            live, copied = reference(proof[live_key]), reference(proof[copy_key])
            expected_copy = evidence + "/application-originals/" + stage + suffix
            require(live["path"] == live_path and copied["path"] == expected_copy
                    and copied["path"] != live["path"] and copied["path"] not in copies
                    and copied["bytes"] == live["bytes"]
                    and copied["sha256"] == live["sha256"],
                    "Stage copy is not the exact distinct original live-input body")
            raw = body(copied, expected_copy)
            if live_key == "actualResolvedLock":
                require(raw == genuine_lock,
                        "A compiler-stage lock differs from the genuine full resolver output")
            else:
                require(isinstance(json.loads(raw), dict),
                        "Whole original workspace-state object is absent")
            copies.add(copied["path"])
            selected.append({"stage": stage, "originField": live_key, "copiedField": copy_key,
                             "liveOrigin": live, "retainedOriginal": copied})
    require(len(copies) == len(selected) == 6, "Exactly six distinct original stage copies required")
    return {
        "schema": "pinkha-hosted-application-stage-copy-join-v1",
        "status": "PASS_SIX_COPIED_ORIGINALS_ONLY",
        "sourceCommit": receipt["sourceCommit"], "sourceTree": receipt["sourceTree"],
        "producerCallerSHA256": APP_CALLER_SHA256, "producerHelperSHA256": APP_HELPER_SHA256,
        "stages": list(STAGES), "copies": selected, "readReferences": reads,
        "liveProducerPathsOpened": False, "globalPathAliasesCreated": False,
        "originalProofJSONRewritten": False, "dependencyGraphApproved": False,
        "fullProductAdmissionPerformed": False, "runtimeAcceptance": False,
    }
