"""Read-only finite-phase resource accounting. Never releases owner/UI/device/workspace obligations."""
import hashlib
import json
import os
from pathlib import Path

LEGACY_PHASES = json.loads("{\"/Users/m1/.local/state/mac-storage/leases/cherri-next-inspector-observed-import-4343abda-native02.json\":{\"sha256\":\"18b85f22d78282b2ce461cc100f9095909b463c3b657edc317fc89a2dc7fcf97\",\"pids\":[62102]},\"/Users/m1/.local/state/mac-storage/leases/inspector-4343abda-mac1-import-child-01.json\":{\"sha256\":\"9f991917e928a48b91b182f0f3c7dfd3f8d22442c0e217df08b88fd0ac42af8a\",\"pids\":[39295,39308]},\"/Users/m1/.local/state/mac-storage/leases/inspector-4343abda-mac1-import-01.json\":{\"sha256\":\"8dc6498fdc1a541efc597e30a19c73b485f156e3cb5a0ff13bc264dbd31a6b01\",\"pids\":[18863,18872]},\"/Users/m1/.local/state/mac-storage/leases/cherri-next-inspector-observed-import-4343abda-native03.json\":{\"sha256\":\"93369e574b1c23ed0cee430e1eb154ca80b7fe8cc1a0fe12253d54f95f824374\",\"pids\":[68670]},\"/Users/m1/.local/state/mac-storage/leases/cherri-next-function-device-baseline01-4343abda.json\":{\"sha256\":\"410facbf5609abbe7dc42fe064cbd493d34e82fffe5300f9c8f874239ab06415\",\"pids\":[25495]},\"/Users/m1/.local/state/mac-storage/leases/cherri-next-inspector-observed-import-4343abda-native01.json\":{\"sha256\":\"d006a8ec568573303f30e0d85fcbb3a6cc3c954dcfda11af3aefc927c7b6b245\",\"pids\":[60687]}}")
PROOF_FILES = {
    "root-cold-r4-receipt.json": "5e74175d5a92828b1b988b3cc2b7d06807564d0d457ab43d10fc930c434a6415",
    "legacy-primary.json": "e7bf5b30044e114eae4efb441f86daa0adecd12a3ee721030c661b9f405e4448",
    "legacy-native03-current-closure.json": "736b12c745016f95dfab3ec91c0d23b5861fd6a53a745a2a668fbf5db3e7ed02",
}

def validate_proofs(directory):
    """Bind accepted original R4 plus original 0/0/1-invocation and reaped-child evidence."""
    directory = Path(directory)
    records = {}
    metadata = []
    for name, expected in PROOF_FILES.items():
        path = directory / name
        raw = path.read_bytes()
        actual = hashlib.sha256(raw).hexdigest()
        if actual != expected:
            raise ValueError({"changedLegacyPrimaryProof": str(path), "actual": actual})
        records[name] = json.loads(raw)
        metadata.append({"path": str(path), "bytes": len(raw), "sha256": actual})
    original = records["root-cold-r4-receipt.json"]
    if original.get("status") != "ALL_PUT_GET_VERIFIED" or original.get("allActualChildrenClosed") is not True:
        raise ValueError("Original accepted R4 custody is not closed")
    bound = {row["path"]: row for row in original["terminalFailedPhaseObservations"]}
    if set(bound) != set(LEGACY_PHASES):
        raise ValueError("Original six legacy phase bindings changed")
    for path, expected in LEGACY_PHASES.items():
        row = bound[path]
        checks = row["checks"]
        if (row["sha256"] != expected["sha256"] or row.get("phaseTerminal") is not True
            or [check["processId"] for check in checks] != expected["pids"]
            or not all(check["pid"] == check["group"] == "ESRCH" for check in checks)):
            raise ValueError({"originalLegacyBindingMismatch": path})
    return metadata

def observe_recorded_identity(number):
    """Observation only: never assumes an absent/reused numeric PID proves owner release."""
    row = {"recordedNumericID": number}
    for label, function in (("pid", os.kill), ("sameNumericGroup", os.killpg)):
        try:
            function(number, 0)
            row[label] = "PRESENT"
        except ProcessLookupError:
            row[label] = "ESRCH"
        except PermissionError:
            row[label] = "EPERM"
        except OSError as error:
            row[label] = "ERROR:" + str(error.errno)
    return row

def classify_resource_phase(record, path, raw_sha256, *, execution_evidence=None,
                            observer=observe_recorded_identity):
    """Completed finite phase or retained obligation; business status is never a lifecycle fallback."""
    state = record.get("state")
    state = state.strip().lower() if isinstance(state, str) else None
    closure = record.get("closure_state")
    closure = closure.strip().lower() if isinstance(closure, str) else closure
    common = {"ownerAndUIObligationsReleased": False,
              "businessStatus": record.get("status"), "rawState": record.get("state")}
    if execution_evidence is not None:
        return {**common, "terminal": False, "reason": "CONCRETE_SAME_PHASE_EXECUTION",
                "executionEvidence": execution_evidence}
    if record.get("closure_pending", False) or closure in ("pending", "unverified"):
        return {**common, "terminal": False, "reason": "EXPLICIT_PROCESS_CLOSURE_UNRESOLVED"}
    if state == "finished":
        return {**common, "terminal": True, "reason": "EXPLICIT_FINISHED_FINITE_PHASE"}
    expected = LEGACY_PHASES.get(str(path))
    if expected is None:
        return {**common, "terminal": False, "reason": "MISSING_UNKNOWN_OR_NONTERMINAL_STATE"}
    if raw_sha256 != expected["sha256"]:
        return {**common, "terminal": False, "reason": "EXACT_LEGACY_RECORD_CHANGED"}
    # Hash binds the exact original failed outcome, completed marker, owner,
    # declared numeric PID/child and optional original receipt. No general
    # status=failed, age, no-PID or historical-device exception is introduced.
    declared = [record[key] for key in ("pid", "child_pid")
                if type(record.get(key)) is int and record[key] > 0]
    if declared != expected["pids"] or not (record.get("finished") or record.get("completedUTC")):
        return {**common, "terminal": False, "reason": "LEGACY_COMPLETION_BINDING_MISMATCH"}
    checks = [observer(number) for number in declared]
    closed = all(check["pid"] == check["sameNumericGroup"] == "ESRCH" for check in checks)
    return {**common, "terminal": closed,
            "reason": "EXACT_PRIOR_CLOSED_FAILED_FINITE_PHASE" if closed else "LEGACY_IDENTITY_NOT_CLOSED",
            "freshDiagnostics": checks, "priorProofSHA256": PROOF_FILES["root-cold-r4-receipt.json"],
            "originalPrimarySHA256": PROOF_FILES["legacy-primary.json"],
            "originalReapedChildProofSHA256": PROOF_FILES["legacy-native03-current-closure.json"],
            "scope": "Same numeric groups were checked in original R4; no undocumented PGID, UI or device release is inferred."}
