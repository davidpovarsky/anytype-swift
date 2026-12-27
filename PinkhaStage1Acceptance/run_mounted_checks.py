"""Run one mounted check with PINKHA_SIMULATOR_UI_DISPOSABLE=1 and a shutdown
Page154Mounted-<nonce> simulator. The picker only verifies fixture startup and
zero model requests. The single HTTPS turn is exercised separately in Python.
"""
import argparse
from contextlib import contextmanager
import json
import os
from pathlib import Path
import plistlib
import subprocess
import sys
import tempfile
import uuid

TOOLS = Path(__file__).resolve().parents[1] / "Tools"
sys.path[:0] = [str(Path(__file__).resolve().parent), str(TOOLS / "AnyEnginePort"),
                str(TOOLS / "PinkhaSemanticAnchorWire/apple_mounted")]
import mounted_contract as mounted
import ui_build
from verify_native_test_execution import test_cases as actual_cases
from catalog_fixture import MODEL, catalog_server
from protocol import strict_json

require = mounted.require
AUTHORIZATION = "PINKHA_SIMULATOR_UI_DISPOSABLE"
SELECTORS = {
    "picker": "HanlinCatalogModelPickerAcceptanceUITests/testOriginalCatalogModelPickerSelectsAndDismissesFiftyTimes",
    "passage": "SemanticAnchorPage154MountedUITests/testRecoveryAddSourceDismissalThenCopyPassageLink",
}


def command_json(*command):
    output = subprocess.run(command, capture_output=True, check=True, timeout=60)
    return strict_json(output.stdout, 8 * 1024**2)


def check_device(udid, nonce, state):
    devices = command_json("xcrun", "simctl", "list", "devices", "--json")["devices"]
    name = "Page154Mounted-" + nonce
    matches = [(runtime, row) for runtime, rows in devices.items() for row in rows
               if row.get("udid", "").upper() == udid or row.get("name") == name]
    require(len(matches) == 1, "Expected one simulator for this run")
    runtime, device = matches[0]
    require(runtime.startswith("com.apple.CoreSimulator.SimRuntime.iOS-")
            and device.get("udid", "").upper() == udid and device.get("name") == name
            and device.get("isAvailable") is True and device.get("state") == state,
            "Simulator ownership, availability or state differs")


@contextmanager
def boot_owned(udid, nonce):
    check_device(udid, nonce, "Shutdown")
    subprocess.run(["xcrun", "simctl", "boot", udid], check=True, timeout=60)
    try:
        subprocess.run(["xcrun", "simctl", "bootstatus", udid, "-b"], check=True, timeout=120)
        check_device(udid, nonce, "Booted")
        yield
    finally:
        subprocess.run(["xcrun", "simctl", "shutdown", udid], check=True, timeout=60)


def check_descriptor(path):
    require(path.suffix == ".xctestrun" and path.is_file() and not path.is_symlink(),
            "Expected an original Stage 1 test descriptor")
    info = ui_build.descriptor_summary(path, path.parent)
    data = plistlib.loads(path.read_bytes())
    if info["format_version"] == 1:
        target = data[ui_build.BLUEPRINT]
    else:
        config = data["TestConfigurations"][0]
        require(config.get("IsEnabled", True) is True, "Disabled test configuration")
        target = config["TestTargets"][0]
    require(target.get("IsEnabled", True) is True and not target.get("OnlyTestIdentifiers")
            and not target.get("SkipTestIdentifiers"), "Expected an unfiltered UI target")
    for group in ("EnvironmentVariables", "TestingEnvironmentVariables", "UITargetAppEnvironmentVariables"):
        require(not any(key.startswith(("PINKHA_", "TEST_RUNNER_PINKHA_")) for key in target.get(group, {})),
                "Stale mounted test environment")


def check_result(bundle, udid, method):
    require(bundle.is_dir() and not bundle.is_symlink(), "Missing result bundle")
    summary, tree = (command_json("xcrun", "xcresulttool", "get", "test-results", kind,
                                  "--path", str(bundle), "--format", "json") for kind in ("summary", "tests"))
    counts = dict(totalTestCount=1, passedTests=1, failedTests=0, skippedTests=0)
    require(summary.get("result") == "Passed" and all(type(summary.get(k)) is int and summary[k] == v
            for k, v in counts.items()), "Expected exactly one passed test without skips or failures")
    destinations = summary.get("devicesAndConfigurations", [])
    require(len(destinations) == 1, "Expected one result destination")
    device = destinations[0]["device"]
    require(device.get("deviceId", "").upper() == udid and device.get("platform") == "iOS Simulator",
            "Test ran on a different device")
    cases = actual_cases(tree)
    require(len(cases) == 1, "Expected one actual test case")
    # A retry may be nested under a single successful case in the result tree.
    pending = [tree]
    runs = 0
    while pending:
        node = pending.pop()
        if isinstance(node, list):
            pending.extend(node)
        elif isinstance(node, dict):
            pending.extend(node.values())
            if node.get("nodeType") in ("Repetition", "Test Case Run"):
                runs += 1
                require(runs == 1 and node.get("result") == "Passed", "Repeated or failed test run")
    identifier, result = next(iter(cases.items()))
    require(identifier.removeprefix(ui_build.BLUEPRINT + "/").removesuffix("()") == method
            and result == "Passed", "Wrong or nonpassing test case")


def run_test(args, udid, values, authorization):
    method = SELECTORS[args.check]
    env = {k: v for k, v in os.environ.items() if not k.startswith(("TEST_RUNNER_", "PINKHA_"))}
    env["TEST_RUNNER_" + AUTHORIZATION] = authorization
    env.update({"TEST_RUNNER_PINKHA_" + key: value for key, value in values.items()})
    with tempfile.TemporaryDirectory() as tmp:
        bundle = Path(tmp) / "mounted.xcresult"
        subprocess.run(["xcodebuild", "test-without-building", "-xctestrun", args.xctestrun,
                        "-destination", "platform=iOS Simulator,id=" + udid, "-parallel-testing-enabled", "NO",
                        "-only-testing:" + ui_build.BLUEPRINT + "/" + method, "-test-iterations", "1",
                        "-resultBundlePath", str(bundle)], env=env, check=True)
        check_result(bundle, udid, method)


def pasteboard(device, data):
    subprocess.run(["xcrun", "simctl", "pbcopy", device], input=data, check=True, timeout=15)


@contextmanager
def catalog_provider(device):
    with catalog_server() as (server, endpoint):
        try:
            pasteboard(device, server.config["modelKey"].encode("ascii"))
            yield endpoint
        finally:
            pasteboard(device, b"")
    # After handlers drain, the scenario registration must be the only HTTP request.
    status = server.protocol_state.summary()
    require(server.request_count == 1 and status["providerRequests"] == 0
            and not status["failureCode"] and not status["rejections"]
            and server.first_authentication_rejection is None, "Unexpected model request")


def run(args):
    authorization = os.environ.get(AUTHORIZATION)
    require(authorization == "1", "Explicit disposable simulator authorization required")
    page = mounted.read(args.fixture, 65_536)
    binding = {key: page[key] for key in ("sourceSHA", "runID", "runAttempt", "nonce")}
    mounted.fixture(page, binding)
    check_descriptor(args.xctestrun)
    udid = str(args.disposable_simulator).upper()
    with boot_owned(udid, binding["nonce"]):
        if args.check == "passage":
            values = {"SEMANTIC_MOUNTED_" + key: binding[field] for key, field in (
                ("SOURCE_SHA", "sourceSHA"), ("RUN_ID", "runID"), ("RUN_ATTEMPT", "runAttempt"), ("NONCE", "nonce"))}
            values.update(SEMANTIC_MOUNTED_TESTING="1", SEMANTIC_MOUNTED_FIXTURE_JSON=json.dumps(
                page, ensure_ascii=False, separators=(",", ":")))
            run_test(args, udid, values, authorization)
            return

        suffix = uuid.uuid4().hex[:12]
        catalog = {"spaceID": page["spaceID"], "objectID": page["objectID"], "providerModelID": MODEL,
                   "providerName": "Fixture " + suffix, "labels": ["Alpha " + suffix, "Beta " + suffix]}
        with catalog_provider(udid) as endpoint:
            run_test(args, udid, {"HANLIN_CATALOG_UI_TESTING": "1", "HANLIN_FIXTURE_URL": endpoint,
                                  "HANLIN_FIXTURE_PASTEBOARD_PREPARED": "1",
                                  "HANLIN_CATALOG_FIXTURE_JSON": json.dumps(catalog)}, authorization)
        print("Picker passed. HTTPS fixture started with zero model requests. No native round was tested.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("check", choices=SELECTORS)
    parser.add_argument("--disposable-simulator", type=uuid.UUID, required=True)
    parser.add_argument("--xctestrun", type=Path, required=True, help="unfiltered Stage 1 UI test descriptor")
    parser.add_argument("--fixture", type=Path, required=True, help="fresh mounted page fixture JSON")
    run(parser.parse_args())
