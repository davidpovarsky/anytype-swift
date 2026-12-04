"""Explicit Sentinel-local provenance for the ORIGINAL properties-set lane.

An observed, completed admission-parent job creates a local session. The actual
execution job is reconciled only after it finishes. Neither identity is a CI run.
This module does not qualify a different Kit, Heart, SDK, App or native fixture.
"""
import argparse
from dataclasses import dataclass
from datetime import datetime
import hashlib
import json
import os
from pathlib import Path
import platform
import re
import subprocess
import sys
from uuid import uuid4

KIND = "sentinel-local-v1"
ADMISSION = "pinkha-properties-local-admission-v1"
PENDING = "LANE_PASS_LOCAL_TERMINAL_PENDING"
TERMINAL_PREFIX = "PINKHA_PROPERTIES_LOCAL_TERMINAL_V1 "
LOCAL_ENV = "PINKHA_TYPE_PRESERVATION_LOCAL_ORIGIN_BASE64"
GITHUB_KEYS = ("GITHUB_RUN_ID", "GITHUB_RUN_ATTEMPT", "GITHUB_SHA", "GITHUB_REF", "GITHUB_ACTIONS", "GITHUB_ENV")
INPUTS = (
    "Tools/PinkhaSimulatorGate/local_properties_origin.py",
    "Tools/PinkhaSimulatorGate/preflight.py",
    "Tools/PinkhaSimulatorGate/run_wave15_acceptance.py",
    "Tools/PinkhaSimulatorGate/run_ui27.py",
    "Tools/PinkhaSimulatorGate/current_properties_products.py",
    "Tools/PinkhaSimulatorGate/type_preservation.py",
    "AnyTypeTests/Pinkha/TorahNativeDerivedProductIntegrationTests.swift",
    "Anytype/Sources/Pinkha/Diagnostics/PinkhaTypePreservationLaunchProof.swift",
)


def require(ok, message):
    if not ok:
        raise ValueError(message)


def digest(raw):
    return hashlib.sha256(raw).hexdigest()


def decode(raw):
    def unique(pairs):
        result = {}
        for key, value in pairs:
            require(key not in result, "Duplicate local-provenance JSON key")
            result[key] = value
        return result
    def invalid_constant(_):
        raise ValueError("Non-JSON local-provenance constant")
    return json.loads(raw, object_pairs_hook=unique, parse_constant=invalid_constant)


def read(path, limit=262144):
    require(path.is_file() and not path.is_symlink() and path.resolve(strict=True) == path.absolute(),
            "Missing or redirected original local receipt")
    with path.open("rb") as stream:
        raw = stream.read(limit + 1)
    require(0 < len(raw) <= limit, "Local receipt is empty or exceeds its bound")
    return raw


def canonical(value):
    return json.dumps(value, sort_keys=True, separators=(",", ":")).encode("utf-8")


def valid_origin(value):
    require(isinstance(value, dict) and set(value) == {"kind", "sessionID", "parentJobID", "hostID", "admissionSHA256"},
            "Unknown local-origin schema")
    require(all(isinstance(item, str) for item in value.values()), "Local-origin fields must be strings")
    require(value["kind"] == KIND and re.fullmatch(r"[0-9a-f]{32}", value.get("sessionID", ""))
            and re.fullmatch(r"job_[0-9a-f]{12}", value.get("parentJobID", ""))
            and re.fullmatch(r"host_[0-9a-f]{16}", value.get("hostID", ""))
            and re.fullmatch(r"[0-9a-f]{64}", value.get("admissionSHA256", "")), "Malformed local-origin identity")
    return value


def job_record(raw, expected_job, expected_host):
    value = decode(raw)
    require(isinstance(value, dict) and value.get("ok") is True and isinstance(value.get("job"), dict),
            "Original Sentinel notification is required")
    job = value["job"]
    require(isinstance(expected_job, str) and isinstance(expected_host, str)
            and re.fullmatch(r"job_[0-9a-f]{12}", expected_job)
            and re.fullmatch(r"host_[0-9a-f]{16}", expected_host or "")
            and job.get("id") == expected_job and job.get("host") == expected_host
            and job.get("type") == "job_result" and job.get("tool") == "script_run"
            and job.get("source") == "script_run@" + expected_host,
            "Observed Sentinel job/host/source differs")
    require(job.get("status") == "succeeded" and type(job.get("exit_code")) is int and job["exit_code"] == 0
            and job.get("output_truncated") is False and "error" in job and job["error"] is None
            and isinstance(job.get("output"), str), "Sentinel job did not finish completely and successfully")
    for key in ("started_at", "finished_at"):
        require(isinstance(job.get(key), str), "Missing observed Sentinel job time")
        stamp = datetime.fromisoformat(job[key])
        require(stamp.tzinfo is not None, "Sentinel job time must retain its timezone")
    require(datetime.fromisoformat(job["finished_at"]) >= datetime.fromisoformat(job["started_at"]),
            "Sentinel job times are reversed")
    return job


def source_identity(app):
    app = app.resolve(strict=True)
    def git(*args):
        return subprocess.check_output(["git", "-C", str(app), *args], text=True).strip()
    subprocess.run(["git", "-C", str(app), "diff", "--quiet", "HEAD", "--"], check=True)
    for name in INPUTS:
        require(git("hash-object", str(app / name)) == git("rev-parse", "HEAD:" + name),
                "Local controller input is not the committed source")
    return dict(sourceSHA=git("rev-parse", "HEAD"), sourceTreeSHA=git("rev-parse", "HEAD^{tree}"),
                sourceBranch=git("branch", "--show-current"), appPath=str(app),
                controllerInputs={name: digest((app / name).read_bytes()) for name in INPUTS})


def toolchain_identity():
    require(platform.system() == "Darwin" and platform.machine() == "arm64", "Actual Apple silicon host required")
    def output(*args):
        return subprocess.check_output(args, text=True, timeout=30).strip()
    return dict(developerDirectory=output("xcode-select", "-p") if not os.environ.get("DEVELOPER_DIR") else os.environ["DEVELOPER_DIR"],
                xcode=output("xcodebuild", "-version"), swift=output("xcrun", "swift", "--version"),
                simulatorSDK=output("xcrun", "--sdk", "iphonesimulator", "--show-sdk-path"),
                simulatorSDKVersion=output("xcrun", "--sdk", "iphonesimulator", "--show-sdk-version"))


def no_github(environment):
    require(not any(key in environment for key in GITHUB_KEYS), "Mixed GitHub and Sentinel-local execution provenance")
    require(not any(key in environment for key in (LOCAL_ENV, "PINKHA_TYPE_PRESERVATION_RUN_ID",
            "PINKHA_TYPE_PRESERVATION_RUN_ATTEMPT")), "Inherited native origin cannot become a local controller identity")


def github_identity(environment):
    require(LOCAL_ENV not in environment, "Mixed native local and GitHub execution provenance")
    for key in ("GITHUB_RUN_ID", "GITHUB_RUN_ATTEMPT"):
        require(re.fullmatch(r"[1-9][0-9]*", environment.get(key, "")), "Missing actual GitHub run identity")
    require(re.fullmatch(r"[0-9a-f]{40}", environment.get("GITHUB_SHA", "")), "Missing actual GitHub source identity")
    return dict(source_sha=environment["GITHUB_SHA"], run_id=environment["GITHUB_RUN_ID"],
                run_attempt=environment["GITHUB_RUN_ATTEMPT"])


def admission_manifest(app, evidence):
    no_github(os.environ)
    require(not evidence.exists(), "Local session evidence already exists")
    return dict(protocol=ADMISSION, lane="properties-set", sessionID=uuid4().hex,
                evidenceRoot=str(evidence.resolve()), source=source_identity(app), toolchain=toolchain_identity())


@dataclass(frozen=True)
class LocalExecution:
    origin: dict
    manifest: dict
    parent_finished_at: str

    def verify(self, app, evidence):
        no_github(os.environ)
        require(self.manifest["source"] == source_identity(app), "Local source/tree/controller bytes changed")
        require(self.manifest["toolchain"] == toolchain_identity(), "Local admitted Apple toolchain changed")
        require(self.manifest["evidenceRoot"] == str(evidence.resolve()), "Local session evidence root differs")

    def simulator_name(self, device):
        return "Pinkha-UI27-local-" + self.origin["sessionID"] + "-" + device


def load_admission(path, expected_sha, parent_job_id, host_id):
    raw = read(path)
    require(re.fullmatch(r"[0-9a-f]{64}", expected_sha or "") and digest(raw) == expected_sha,
            "Observed admission receipt bytes changed")
    job = job_record(raw, parent_job_id, host_id)
    manifest = decode(job["output"])
    require(isinstance(manifest, dict) and set(manifest) == {"protocol", "lane", "sessionID", "evidenceRoot", "source", "toolchain"}
            and manifest["protocol"] == ADMISSION and manifest["lane"] == "properties-set",
            "Not an original properties-set admission parent")
    require(isinstance(manifest["source"], dict) and isinstance(manifest["toolchain"], dict)
            and isinstance(manifest["evidenceRoot"], str) and Path(manifest["evidenceRoot"]).is_absolute(),
            "Missing local source/toolchain/evidence binding")
    origin = valid_origin(dict(kind=KIND, sessionID=manifest["sessionID"], parentJobID=parent_job_id,
                               hostID=host_id, admissionSHA256=expected_sha))
    return LocalExecution(origin, manifest, job["finished_at"])


def add_arguments(parser):
    parser.add_argument("--local-admission", type=Path)
    parser.add_argument("--local-admission-sha256")
    parser.add_argument("--local-parent-job-id")
    parser.add_argument("--local-host-id")


def from_arguments(args, app, evidence):
    values = [getattr(args, name, None) for name in
              ("local_admission", "local_admission_sha256", "local_parent_job_id", "local_host_id")]
    if all(value is None for value in values):
        require(LOCAL_ENV not in os.environ, "Local native provenance leaked into a GitHub execution")
        return None
    require(all(value is not None for value in values), "Incomplete local execution admission")
    require(app is not None, "Local admission requires the actual App checkout")
    result = load_admission(*values)
    result.verify(app, evidence)
    return result


def marker_for_bytes(raw):
    execution = decode(raw)
    return TERMINAL_PREFIX + canonical(dict(protocol=KIND, origin=valid_origin(execution["local_origin"]),
        sourceSHA=execution["source_sha"], executionSHA256=digest(raw), status=execution["status"])).decode()


def terminal_marker(execution_path):
    return marker_for_bytes(read(execution_path, 1048576))


def reconcile(execution_path, terminal_path, terminal_sha, execution_job_id, admission):
    raw = read(terminal_path)
    require(digest(raw) == terminal_sha, "Observed terminal receipt bytes changed")
    job = job_record(raw, execution_job_id, admission.origin["hostID"])
    require(execution_job_id != admission.origin["parentJobID"]
            and datetime.fromisoformat(job["started_at"]) >= datetime.fromisoformat(admission.parent_finished_at),
            "Admission parent is not a distinct completed predecessor")
    execution_raw = read(execution_path, 1048576)
    execution = decode(execution_raw)
    markers = [line for line in job["output"].splitlines() if line.startswith(TERMINAL_PREFIX)]
    require(len(markers) == 1 and markers[0] == marker_for_bytes(execution_raw),
            "Missing, repeated, conflicting or changed actual terminal marker")
    require(execution.get("status") == PENDING and execution.get("phase") == "COMPLETE"
            and execution.get("local_origin") == admission.origin and execution.get("selection", {}).get("lane") == "properties-set"
            and execution.get("source_sha") == admission.manifest["source"]["sourceSHA"]
            and "run_id" in execution and execution["run_id"] is None
            and "run_attempt" in execution and execution["run_attempt"] is None
            and execution.get("full_matrix_accepted") is False and execution.get("release_accepted") is False,
            "Only the unchanged completed original local lane may be reconciled")
    stamps = []
    for key in ("started_at", "finished_at"):
        require(isinstance(execution.get(key), str), "Missing actual local execution time")
        stamp = datetime.fromisoformat(execution[key])
        require(stamp.tzinfo is not None, "Execution time must retain its timezone")
        stamps.append(stamp)
    require(datetime.fromisoformat(job["started_at"]) <= stamps[0] <= stamps[1]
            <= datetime.fromisoformat(job["finished_at"]), "Execution was not contained in the observed Sentinel job")
    require(execution_path.parent.resolve() == Path(admission.manifest["evidenceRoot"]), "Terminal evidence root differs")
    return dict(status="LANE_PASS_ACCEPTANCE_REVIEW_PENDING", origin=admission.origin,
                executionJobID=execution_job_id, terminalReceiptSHA256=terminal_sha,
                executionSHA256=digest(execution_raw), sourceSHA=execution["source_sha"],
                full_matrix_accepted=False, release_accepted=False)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument("--create-admission", action="store_true")
    mode.add_argument("--reconcile", action="store_true")
    parser.add_argument("--app", type=Path)
    parser.add_argument("--evidence", type=Path, required=True)
    parser.add_argument("--terminal-receipt", type=Path)
    parser.add_argument("--terminal-receipt-sha256")
    parser.add_argument("--execution-job-id")
    add_arguments(parser)
    args = parser.parse_args()
    if args.create_admission:
        require(args.app is not None, "Actual App checkout required")
        print(json.dumps(admission_manifest(args.app, args.evidence), sort_keys=True))
    else:
        admission = from_arguments(args, args.app, args.evidence)
        require(admission is not None and args.terminal_receipt is not None and args.execution_job_id is not None,
                "Original admission and observed terminal receipt required")
        result = reconcile(args.evidence / "execution.json", args.terminal_receipt,
                           args.terminal_receipt_sha256, args.execution_job_id, admission)
        with (args.evidence / "local-terminal-reconciliation.json").open("x") as stream:
            stream.write(json.dumps(result, indent=2, sort_keys=True) + "\n")
        print(json.dumps(result, sort_keys=True))


if __name__ == "__main__":
    main()
