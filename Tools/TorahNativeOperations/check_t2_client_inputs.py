"""Read-only check inside the trusted T2 workflow workspace, before clients.

Run with python3 -B control/Tools/TorahNativeOperations/check_t2_client_inputs.py.
Only inspect the fixed public build receipt and exported runtime. No Docker,
account stores, private client files, or app acceptance are involved.
"""
import json
import os
from pathlib import Path
import re
import subprocess

import run_native_clients as native


def check(workspace, env):
    control = workspace / "control"
    sha = env["EXPECTED_APP_SHA"]
    run, attempt = env["GITHUB_RUN_ID"], env["GITHUB_RUN_ATTEMPT"]
    if not (re.fullmatch("[0-9a-f]{40}", sha)
            and all(re.fullmatch("[1-9][0-9]*", v) for v in (run, attempt))):
        raise ValueError("identity")
    actual = subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=control, text=True).strip()
    if actual != sha:
        raise ValueError("checkout")
    fixture = native.source_inputs(control)[0]["fixture_sha256"]
    scenario = env["T2_NATIVE_SCENARIO"]
    flags = {}
    for name in ("crash_after_commit", "observed_remove_after_reopen", "concurrent_replace_after_reopen"):
        flags[name + "_requested"] = {"true": True, "false": False}[env["T2_NATIVE_" + name.upper()]]
    if scenario not in ("offline", "bootstrap") or sum(flags.values()) > int(scenario == "offline"):
        raise ValueError("scenario")
    evidence = workspace / "evidence"
    if (evidence / "native-clients-clients.json").exists():
        raise ValueError("attempt already used")
    receipt = evidence / "native-clients-build.json"
    runtime = workspace / "native-work/client-runtime/native.test"
    for path in (receipt, runtime):
        if not path.is_file() or path.resolve() != path:
            raise ValueError("missing or redirected inputs")
    build = json.loads(receipt.read_bytes())
    expected = dict(protocol=native.PROTOCOL, stage="build", status="PASS_NATIVE_BUILD_AND_BASELINE_ONLY",
                    run_id=run, run_attempt=attempt, app_sha=sha, fixture_sha256=fixture,
                    scenario=scenario, two_native_clients="NOT_RUN", **flags)
    if any(type(build[k]) is not type(v) or build[k] != v for k, v in expected.items()):
        raise ValueError("build identity")
    baseline = build["baseline"]
    if baseline["status"] != native.account.PASS or baseline["native_client_fixture_sha256"] != fixture:
        raise ValueError("account baseline")
    digest = native.digest(runtime)
    if (not os.access(runtime, os.X_OK) or runtime.stat().st_size == 0
            or build["runtime"] != dict(relative_path="client-runtime/native.test", sha256=digest, uploaded=False)
            or baseline["identities"]["new"]["binary_sha256"] != digest):
        raise ValueError("runtime")
    return dict(status="INPUT_BYTES_MATCH_ONLY", app_sha=sha, fixture_sha256=fixture,
                run_id=run, run_attempt=attempt, binary_sha256=digest, scenario=scenario, **flags)


if __name__ == "__main__":
    try:
        result = check(Path(__file__).resolve().parents[3], os.environ)
    except Exception:
        # Never echo untrusted receipt values or paths.
        result = {"status": "BLOCKED_UNVERIFIED_INPUTS"}
    print(json.dumps(dict(result, two_native_clients="NOT_RUN", two_app_clients="NOT_RUN",
                          full_t2_acceptance="NOT_RUN", app_capability="OFF")))
    raise SystemExit(int(result["status"] != "INPUT_BYTES_MATCH_ONLY"))
