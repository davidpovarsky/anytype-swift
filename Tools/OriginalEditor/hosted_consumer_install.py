"""Bound one real simulator install while preserving failure evidence.

Run 46288845411 built and strictly verified the 757,786,701-byte consumer,
but its only install exceeded 300 seconds without emitting diagnostics.
A single 600-second command gives the large signed app a bounded install
window. This helper does not retry, rebuild, modify, or qualify the app.
The callers retain their exact container, language, nonce and resource gates.
"""
import json
from pathlib import Path
import re
import shutil
import time


INSTALL_TIMEOUT_SECONDS = 600


def write(path, value):
    path.write_text(json.dumps(value, indent=2, sort_keys=True) + "\n")


def install_signed_consumer(root, evidence, app, udid, command):
    root, evidence, app = Path(root), Path(evidence), Path(app)
    if not re.fullmatch(r"[A-Fa-f0-9-]{36}", udid):
        raise RuntimeError("Malformed simulator identifier")
    if app.name != "OriginalEditorConsumer.app" or not app.is_dir() or app.is_symlink():
        raise RuntimeError("The exact retained signed consumer is required")
    files = [p for p in app.rglob("*") if p.is_file()]
    if any(p.is_symlink() for p in app.rglob("*")):
        raise RuntimeError("Signed consumer contains an aliased path")
    value = {
        "schema": "otzaria.hosted-consumer-install/1",
        "status": "STARTED",
        "runtime_qualified": False,
        "automatic_retry": False,
        "attempts": 1,
        "udid": udid,
        "consumer_files": len(files),
        "consumer_bytes": sum(p.stat().st_size for p in files),
        "install_timeout_seconds": INSTALL_TIMEOUT_SECONDS,
        "started_unix": time.time(),
        "free_bytes_before": shutil.disk_usage(root).free,
        "failure_diagnostics": [],
    }
    receipt = evidence / "consumer-install.json"
    write(receipt, value)
    try:
        command(["xcrun", "simctl", "install", udid, str(app)],
                root, evidence, "install-external-consumer", INSTALL_TIMEOUT_SECONDS)
    except InterruptedError:
        raise
    except Exception as failure:
        value.update(status="FAIL", error_type=type(failure).__name__, error=str(failure))
        # Capture only the requested simulator. Diagnostic failures must never
        # replace the actual install failure or grant runtime qualification.
        diagnostic_commands = [
            ("install-failure-device-state", ["xcrun", "simctl", "list", "devices", "-j"], 15),
            ("install-failure-services", ["xcrun", "simctl", "spawn", udid,
                                          "launchctl", "print", "system"], 15),
            ("install-failure-mobileinstallation", ["xcrun", "simctl", "spawn", udid,
                "log", "show", "--style", "json", "--last", "10m", "--predicate",
                'process == "installd" OR subsystem == "com.apple.MobileInstallation"'], 30),
        ]
        for label, argv, seconds in diagnostic_commands:
            item = {"label": label, "timeout_seconds": seconds}
            try:
                command(argv, root, evidence, label, seconds)
                item["status"] = "CAPTURED"
            except InterruptedError:
                raise
            except Exception as diagnostic_failure:
                item.update(status="CAPTURE_FAILED", error_type=type(diagnostic_failure).__name__,
                            error=str(diagnostic_failure))
            value["failure_diagnostics"].append(item)
        try:
            value.update(finished_unix=time.time(), free_bytes_after=shutil.disk_usage(root).free)
            write(receipt, value)
        except InterruptedError:
            raise
        except BaseException:
            pass
        raise
    value.update(status="INSTALL_COMMAND_PASS_RUNTIME_NOT_QUALIFIED",
                 finished_unix=time.time(), free_bytes_after=shutil.disk_usage(root).free)
    write(receipt, value)
    return value


BOOT_TIMEOUT_SECONDS = 60
BOOT_STATUS_TIMEOUT_SECONDS = 600


def boot_owned_consumer_simulator(root, evidence, udid, command, *,
                                  status_label="boot-status"):
    """Observe one actual cold boot; command success is not SDK qualification."""
    root, evidence = Path(root), Path(evidence)
    if not re.fullmatch(r"[A-Fa-f0-9-]{36}", udid):
        raise RuntimeError("Malformed simulator identifier")
    if status_label not in {"boot-status", "owned-simulator-bootstatus"}:
        raise RuntimeError("Unknown original boot-status evidence label")
    value = {
        "schema": "otzaria.hosted-consumer-boot/1",
        "status": "STARTED",
        "runtime_qualified": False,
        "automatic_retry": False,
        "attempts": 1,
        "udid": udid,
        "boot_timeout_seconds": BOOT_TIMEOUT_SECONDS,
        "boot_status_timeout_seconds": BOOT_STATUS_TIMEOUT_SECONDS,
        "started_unix": time.time(),
        "free_bytes_before": shutil.disk_usage(root).free,
        "failure_diagnostics": [],
        "phase": "BOOT_COMMAND",
    }
    receipt = evidence / "consumer-boot.json"
    write(receipt, value)
    try:
        command(["xcrun", "simctl", "boot", udid],
                root, evidence, "boot-owned-simulator", BOOT_TIMEOUT_SECONDS)
        value.update(phase="BOOT_STATUS", boot_command_finished_unix=time.time())
        write(receipt, value)
        command(["xcrun", "simctl", "bootstatus", udid, "-b"],
                root, evidence, status_label, BOOT_STATUS_TIMEOUT_SECONDS)
    except InterruptedError:
        raise
    except Exception as failure:
        value.update(status="FAIL", error_type=type(failure).__name__, error=str(failure))
        # One finite diagnostic pass preserves the original failure. It never
        # boots, erases, shuts down or otherwise modifies another simulator.
        diagnostic_commands = [
            ("boot-failure-device-state", ["xcrun", "simctl", "list", "devices", "-j"], 15),
            ("boot-failure-services", ["xcrun", "simctl", "spawn", udid,
                                       "launchctl", "print", "system"], 15),
            ("boot-failure-host-events", ["log", "show", "--style", "json",
                "--last", "10m", "--predicate",
                '(subsystem BEGINSWITH "com.apple.CoreSimulator") AND '
                'eventMessage CONTAINS "' + udid + '"'], 30),
        ]
        for label, argv, seconds in diagnostic_commands:
            item = {"label": label, "timeout_seconds": seconds}
            try:
                command(argv, root, evidence, label, seconds)
                item["status"] = "CAPTURED"
            except InterruptedError:
                raise
            except Exception as diagnostic_failure:
                item.update(status="CAPTURE_FAILED", error_type=type(diagnostic_failure).__name__,
                            error=str(diagnostic_failure))
            value["failure_diagnostics"].append(item)
        try:
            value.update(finished_unix=time.time(), free_bytes_after=shutil.disk_usage(root).free)
            write(receipt, value)
        except InterruptedError:
            raise
        except BaseException:
            pass
        raise
    value.update(status="BOOT_COMMAND_PASS_RUNTIME_NOT_QUALIFIED", phase="BOOT_STATUS_COMPLETE",
                 finished_unix=time.time(), free_bytes_after=shutil.disk_usage(root).free)
    write(receipt, value)
    return value
