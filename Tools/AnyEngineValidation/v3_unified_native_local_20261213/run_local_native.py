"""Finite local envelope for the original unified native producer.

The accepted component process observer and exact-identity return helper are
reused unchanged. The inner original73bb command owner remains responsible for
each compiler invocation; this outer owner adds an aggregate RSS/NEW ceiling,
the original mac-storage workspace lock, and current peer reservations.
"""
from __future__ import annotations
import argparse
import fcntl
import hashlib
import importlib.util
import json
import os
from pathlib import Path
import platform
import signal
import sys
import time
import traceback

AGENT = "agent-bc10560256ee437394aa77e792b6e09a"
CONVERSATION = "conv-49d39a71127443fc99200a3cd6820598"
RUN = "chat-20bca8bc593841bfb2c54901c79e8fc3"
GIB = 1024**3


def digest(path):
    with Path(path).open("rb") as handle:
        return hashlib.file_digest(handle, "sha256").hexdigest()


def require(value, why):
    if not value:
        raise ValueError(why)


def load(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--config", type=Path, required=True)
    parser.add_argument("--config-sha", required=True)
    args = parser.parse_args()
    require(sys.flags.isolated == 1 and sys.version_info[:2] == (3,12)
            and platform.system() == "Darwin" and platform.machine() == "arm64", "actual_local_Apple_Python312")
    require(args.config.resolve() == args.config and not args.config.is_symlink()
            and digest(args.config) == args.config_sha, "whole_explicit_local_configuration")
    config = json.loads(args.config.read_bytes())
    root = Path(config["root"])
    packet = root/"packet"
    require(Path(__file__).resolve() == packet/"run_local_native.py"
            and digest(__file__) == config["envelopeSHA256"]
            and digest(packet/"local_native_job.py") == config["workerSHA256"], "published_local_callers")
    job = load("local_native_worker_support", packet/"local_native_job.py")
    require(job.validate_config(config) == root and args.config == root/"CONFIG.json", "owned_configuration_path")
    require(platform.node() == config["hostname"] and os.getuid() == config["ownerUID"]
            and os.getgid() == config["ownerGID"], "observed_original_host_owner")
    require((root/".storage-pin").is_file() and not (root/".storage-pin").is_symlink(), "active_workspace_preservation")
    publication, _ = job.validate_packet(packet, config)
    require(digest(packet/"component_process_core.py") == job.CORE_SHA
            and digest(packet/"owned_return.py") == job.RETURN_SHA, "unchanged_accepted_envelope_helpers")
    core = load("local_native_component_process_core", packet/"component_process_core.py")
    owned_return = load("local_native_owned_return", packet/"owned_return.py")
    out = root/"evidence"/"sequence01"
    out.mkdir(mode=0o700, parents=True, exist_ok=False)
    receipt = {"schema":"pinkha-unified-native-local-result-v1", "started_at":core.utc(),
               "producerSourceCommit":config["producerSourceCommit"], "nativeSourceCommit":job.NATIVE_COMMIT,
               "executionKind":"owned-local-apple-host", "GitHubRunClaimed":False,
               "controller_pid":os.getpid(), "controller_sha256":digest(__file__),
               "config_sha256":args.config_sha, "config":config, "steps":[],
               "peak_rss_bytes":0, "peak_allocated_bytes":0, "peak_logical_bytes":0,
               "entered":False, "native_build_pass":False, "application_acceptance":False,
               "runtime_invocation_acceptance":False, "LAN_acceptance":False, "signing_actions":0}
    runtime = lock = lease_path = lease = None
    failures = []
    handlers = {}
    try:
        plan = json.loads(core.query(["/Users/m1/.local/bin/mac-storage", "plan", "--workspace", str(root),
                                     "--project", "Pinkha", "--profile", "unified-native-"+config["runId"]]))
        core.atomic(out/"storage-plan.json", plan)
        state = Path("/Users/m1/.local/state/mac-storage")
        lock = (state/"locks"/plan["workspace_lock_key"]).open("a")
        fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        lease_path = state/"leases"/(plan["job_key"]+".json")
        require(not lease_path.exists() and not (root/"native-run").exists(), "new_original_storage_scope")
        require(job.validate_packet(packet, config)[0] == publication, "packet_under_workspace_lock")
        host = core.capacity()
        baseline = core.allocated(root)
        receipt.update(admission=host, baseline_usage=baseline)
        require(host["pressure_level"] == 1, "no_memory_pressure_at_entry")
        require(host["disk_free_bytes"] >= 24*GIB + 156862117 + 64*1024**2 + 512*1024**2
                and host["disk_free_bytes"] >= config["disk_reserve_bytes"] + config["peer_new_bytes"] + config["own_new_bytes"],
                "original24GiB_floor_and_all_current_NEW_forecasts")
        require(host["memory_available_estimate_bytes"] >= config["ram_reserve_bytes"]
                + config["peer_ram_bytes"] + config["own_peak_ram_bytes"], "current_full_RAM_cofit")
        census = core.processes()
        core.atomic(out/"entry-process-census.json", census)
        require(not any(str(root) in row["command"] and row["pid"] != os.getpid()
                        for row in census.values()), "no_other_live_user_of_owned_workspace")
        env = dict(os.environ)
        for key in list(env):
            if key.startswith(("GITHUB_", "GIT_CONFIG_", "PINKHA_")) or key in (
                "GH_TOKEN", "RUNNER_TEMP", "RUNNER_WORKSPACE", "GIT_DIR", "GIT_WORK_TREE", "GIT_INDEX_FILE",
                "GIT_OBJECT_DIRECTORY", "GIT_ALTERNATE_OBJECT_DIRECTORIES", "GIT_CONFIG", "GIT_COMMON_DIR",
                "GIT_NAMESPACE", "GIT_REPLACE_REF_BASE", "TOOLCHAINS", "SDKROOT", "PYTHONPATH", "PYTHONHOME"):
                env.pop(key, None)
        env.update(DEVELOPER_DIR=job.DEVELOPER, GIT_CONFIG_SYSTEM="/dev/null", GIT_CONFIG_GLOBAL="/dev/null",
                   GIT_TERMINAL_PROMPT="0", GIT_NO_REPLACE_OBJECTS="1", GIT_OPTIONAL_LOCKS="0",
                   TERM="dumb", NO_COLOR="1", CLICOLOR="0")
        lease = {**plan, "state":"running", "pid":os.getpid(), "started":core.utc(),
                 "agent_id":AGENT, "conversation_id":CONVERSATION, "run":RUN,
                 "estimate_incremental_bytes":config["own_new_bytes"],
                 "estimate_incremental_memory_bytes":config["own_peak_ram_bytes"], "ephemeral":False,
                 "configuration_sha256":args.config_sha, "producer_source_commit":config["producerSourceCommit"]}
        with lease_path.open("x") as handle:
            json.dump(lease, handle)
        receipt.update(entered=True, lease_path=str(lease_path))
        runtime = {"phase":"unified-native-local-five-original-phases", "work":root, "out":out,
                   "receipt":receipt, "config":config, "children":[], "identities":{},
                   "lease":lease, "lease_path":lease_path, "environment":env,
                   "work_deadline":time.monotonic()+config["work_seconds"],
                   "disk_ceiling_bytes":max(baseline["allocated_bytes"], baseline["logical_bytes"])+config["own_new_bytes"]}
        core.RUNTIME = runtime
        owned_return.install(core)
        def interrupted(number, frame):
            raise InterruptedError("local_native_signal_" + str(number))
        for number in (signal.SIGTERM, signal.SIGINT):
            handlers[number] = signal.signal(number, interrupted)
        core.atomic(out/"ADMISSION.json", receipt)
        command = [sys.executable, "-I", "-B", str(packet/"local_native_job.py"),
                   "--config", str(args.config), "--config-sha", args.config_sha, "--lease", str(lease_path)]
        code = core.execute(command, "original-native-sequence", out/"native-sequence.log",
                            config["work_seconds"], runtime)
        require(code == 0, "original_native_sequence_exit_zero")
        product_path = root/"native-run/job-receipt.json"
        product = json.loads(product_path.read_bytes())
        require(product["status"] == "PASS_LOCAL_TWO_ARM_NATIVE_SEQUENCE_NOT_APP_ACCEPTANCE"
                and product["executionKind"] == "owned-local-apple-host"
                and product["allKnownGroupsClosed"] is True
                and product["configurationSHA256"] == args.config_sha
                and product["producerSourceCommit"] == config["producerSourceCommit"]
                and [row["phase"] for row in product["completedPhases"]] == list(job.PHASES),
                "actual_complete_original_five_phase_product")
        for row in product["completedPhases"]:
            p = Path(row["closure"]["path"])
            require(p == root/"native-run/phases"/row["phase"]/"phase-closure.json"
                    and p.stat().st_size == row["closure"]["bytes"] and digest(p) == row["closure"]["sha256"],
                    "whole_same_run_original_phase_closure")
        receipt["product"] = {"path":str(product_path), "bytes":product_path.stat().st_size,
                              "sha256":digest(product_path), "value":product}
        receipt["sequence_complete"] = True
    except BaseException as exc:
        receipt["error"] = {"type":type(exc).__name__, "message":str(exc), "traceback":traceback.format_exc()}
    finally:
        def attempt(label, operation):
            try:
                return operation()
            except BaseException as exc:
                failures.append({"label":label, "type":type(exc).__name__, "message":str(exc)})
                return None
        if runtime is not None:
            receipt["final_owned_closure"] = [attempt("return " + str(child.pid), lambda child=child: core.stop_owned(child))
                                                for child in runtime["children"]]
            receipt["owned_identities"] = runtime["identities"]
            receipt["physical_return"] = all(row and row.get("verified") for row in receipt["final_owned_closure"])
        else:
            receipt["physical_return"] = True
        receipt["packet_unchanged"] = attempt("packet after", lambda: job.validate_packet(packet, config)[0] == publication)
        receipt["controls_unchanged"] = attempt("configuration after", lambda: digest(args.config) == args.config_sha
            and digest(__file__) == config["envelopeSHA256"] and digest(packet/"local_native_job.py") == config["workerSHA256"])
        receipt["final_usage"] = attempt("usage after", lambda: core.allocated(root))
        receipt["capacity_after"] = attempt("capacity after", core.capacity)
        if runtime is not None and receipt["final_usage"]:
            receipt["disk_within_cap"] = max(receipt["final_usage"]["allocated_bytes"], receipt["final_usage"]["logical_bytes"]) <= runtime["disk_ceiling_bytes"]
        if lease is not None:
            lease.update(state="finished" if receipt["physical_return"] and not failures else "closure_pending",
                         finished=core.utc(), physical_return=receipt["physical_return"])
            attempt("lease final", lambda: core.atomic(lease_path, lease))
            receipt["lease_sha256"] = attempt("lease readback", lambda: digest(lease_path))
        if lock is not None:
            attempt("workspace unlock", lock.close)
        for number, handler in handlers.items():
            signal.signal(number, handler)
        receipt["finalizer_errors"] = failures
        receipt["native_build_pass"] = bool(receipt.get("sequence_complete") and not receipt.get("error")
            and not failures and receipt["physical_return"] and receipt["packet_unchanged"]
            and receipt["controls_unchanged"] and receipt.get("disk_within_cap"))
        receipt["finished_at"] = core.utc()
        core.atomic(out/"RESULT.json", receipt)
        print(json.dumps({"native_build_pass":receipt["native_build_pass"], "entered":receipt["entered"],
                          "physical_return":receipt["physical_return"], "result":str(out/"RESULT.json")}), flush=True)
    return 0 if receipt["native_build_pass"] else 1


if __name__ == "__main__":
    sys.exit(main())
