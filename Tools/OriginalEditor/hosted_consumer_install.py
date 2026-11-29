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
            except Exception as diagnostic_failure:
                item.update(status="CAPTURE_FAILED", error_type=type(diagnostic_failure).__name__,
                            error=str(diagnostic_failure))
            value["failure_diagnostics"].append(item)
        try:
            value.update(finished_unix=time.time(), free_bytes_after=shutil.disk_usage(root).free)
            write(receipt, value)
        except BaseException:
            pass
        raise
    value.update(status="INSTALL_COMMAND_PASS_RUNTIME_NOT_QUALIFIED",
                 finished_unix=time.time(), free_bytes_after=shutil.disk_usage(root).free)
    write(receipt, value)
    return value
