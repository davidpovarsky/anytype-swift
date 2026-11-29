"""Focused process, cancellation and disclosure controls; no native acceptance."""
from pathlib import Path
import argparse
import hashlib
import importlib.util
import json
import os
import platform
import selectors
import signal
import subprocess
import sys
import tempfile
import time
import unittest
from unittest import mock


MODULE_PATH = Path(__file__).resolve().parents[1] / "hosted_sdk_observer.py"
spec = importlib.util.spec_from_file_location("sdk_observer_under_test", MODULE_PATH)
observer_module = importlib.util.module_from_spec(spec)
spec.loader.exec_module(observer_module)


class ObserverControls(unittest.TestCase):
    def setUp(self):
        self.temporary = tempfile.TemporaryDirectory()
        self.root = Path(self.temporary.name).resolve()
        self.original_argv = sys.argv
        self.original_path = list(sys.path)

    def tearDown(self):
        self.assertIs(sys.argv, self.original_argv)
        self.assertEqual(sys.path, self.original_path)
        self.temporary.cleanup()

    def make_controller(self, body):
        directory = self.root / "controllers"
        directory.mkdir(exist_ok=True)
        path = directory / "original.py"
        path.write_text(body, encoding="utf-8")
        return path

    def test_actual_metadata_is_bounded_and_excludes_log_argv_and_environment(self):
        control = self.root / "build/hosted-sdk-controller"
        evidence = self.root / "build/hosted-sdk-evidence"
        control.mkdir(parents=True); evidence.mkdir()
        marker = "SYNTHETIC_CONTROL_SECRET_DO_NOT_RETAIN"
        (control / "RESULT.json").write_text(json.dumps({"phase": "ORIGINAL_FULL_FRAMEWORK_AND_EXTERNAL_CONSUMER",
            "GH_TOKEN": marker, "error": marker, "full_sdk_accepted": False}))
        (evidence / "execution.json").write_text(json.dumps({"phase": "ACTUAL_EXTERNAL_RESOURCE_RUNTIME"}))
        (control / "outer.command.json").write_text(json.dumps({"argv": [marker], "returncode": 0,
            "timeout_seconds": 7800, "error": marker}))
        (control / "outer.stdout.log").write_text(marker)
        os.utime(control / "outer.stdout.log", (1, 1))
        (evidence / "boot-status.stdout.log").write_text(marker)
        (evidence / "boot-status.stderr.log").write_text(marker)
        (evidence / "FINAL.json").write_text("{" + "x" * (observer_module.MAX_JSON_BYTES + 1))
        observed = observer_module.Observer(self.root, "debug")
        with mock.patch.dict(os.environ, {"GH_TOKEN": marker}):
            observed.snapshot("control")
        raw = (observed.output / "LATEST.json").read_text()
        events = (observed.output / "EVENTS.jsonl").read_text()
        self.assertNotIn(marker, raw + events)
        value = json.loads(raw)
        self.assertFalse(value["grants_qualification"])
        self.assertFalse(value["command_arguments_captured"])
        self.assertTrue(any(row["recorded_fields"].get("phase") == "ACTUAL_EXTERNAL_RESOURCE_RUNTIME"
                            for row in value["phases"] if "recorded_fields" in row))
        self.assertTrue(any(row.get("observation") == "over_size_limit" for row in value["phases"]))
        self.assertTrue(value["file_metadata"][0]["path"].startswith("hosted-sdk-evidence/"))
        self.assertGreater(value["observed_disk_free_bytes"], 0)
        self.assertEqual(value["command_records"][0]["recorded_fields"]["timeout_seconds"], 7800)

    def test_partial_or_missing_phase_remains_unknown(self):
        evidence = self.root / "build/hosted-sdk-evidence"
        evidence.mkdir(parents=True)
        (evidence / "execution.json").write_text('{"phase":')
        observed = observer_module.Observer(self.root, "debug")
        observed.snapshot("partial_control")
        value = json.loads((observed.output / "LATEST.json").read_text())
        row = next(row for row in value["phases"] if row.get("path", "").endswith("execution.json"))
        self.assertEqual(row["observation"], "unreadable_or_partial")
        self.assertEqual(row["recorded_fields"], {})

    def test_process_observer_scrubs_credentials_and_never_requests_arguments(self):
        pid = os.getpid()
        completed = subprocess.CompletedProcess([], 0,
            stdout=str(pid) + " 1 /usr/bin/python3\n" + str(pid + 1) + " " + str(pid) + " /usr/bin/simctl\n",
            stderr="")
        with mock.patch.dict(os.environ, {"GH_TOKEN": "SYNTHETIC_TOKEN", "GITHUB_TOKEN": "SYNTHETIC_TOKEN"}), \
             mock.patch.object(observer_module.subprocess, "run", return_value=completed) as run:
            value = observer_module.descendant_processes(pid)
        args, kwargs = run.call_args
        self.assertEqual(args[0], ["/bin/ps", "-axo", "pid=,ppid=,comm="])
        self.assertEqual(kwargs["env"], {"PATH": "/usr/bin:/bin:/usr/sbin:/sbin", "LC_ALL": "C"})
        self.assertEqual(kwargs["timeout"], 2)
        self.assertEqual(value["descendants"][0]["executable"], "simctl")

    def test_same_process_original_argv_import_path_and_systemexit(self):
        report = self.root / "controller-result.json"
        controller = self.make_controller("import json,os,sys\nfrom pathlib import Path\nimport sibling\n"
            + "Path(" + repr(str(report)) + ").write_text(json.dumps({'pid':os.getpid(),'argv':sys.argv,"
            + "'file':__file__,'name':__name__,'sibling':sibling.VALUE}))\nraise SystemExit(7)\n")
        (controller.parent / "sibling.py").write_text("VALUE = 'original-controller-import'\n")
        observed = observer_module.Observer(self.root, "debug", os.getpid())
        with self.assertRaises(SystemExit) as raised:
            observer_module.observed_controller(controller, ["--platform", "iphonesimulator"], observed)
        self.assertEqual(raised.exception.code, 7)
        value = json.loads(report.read_text())
        self.assertEqual(value, {"pid": os.getpid(), "argv": [str(controller), "--platform", "iphonesimulator"],
            "file": str(controller), "name": "__main__", "sibling": "original-controller-import"})
        self.assertTrue(observed.stop.is_set())

    def test_diagnostic_start_and_finish_failure_do_not_replace_original_exit(self):
        controller = self.make_controller("raise SystemExit(19)\n")
        observed = observer_module.Observer(self.root, "debug", os.getpid())
        with mock.patch.object(observed, "event", side_effect=OSError("synthetic disk failure")), \
             mock.patch.object(observed, "write", side_effect=OSError("synthetic disk failure")), \
             mock.patch.object(observer_module.threading.Thread, "start", side_effect=RuntimeError("unavailable")):
            with self.assertRaises(SystemExit) as raised:
                observer_module.observed_controller(controller, [], observed)
        self.assertEqual(raised.exception.code, 19)

    def launch(self, controller, wrapped):
        if wrapped:
            program = ("import importlib.util,os\nfrom pathlib import Path\n"
                + "s=importlib.util.spec_from_file_location('observer'," + repr(str(MODULE_PATH)) + ")\n"
                + "m=importlib.util.module_from_spec(s);s.loader.exec_module(m)\n"
                + "o=m.Observer(Path(" + repr(str(self.root)) + "),'debug',os.getpid())\n"
                + "m.observed_controller(Path(" + repr(str(controller)) + "),[],o)\n")
            arguments = [sys.executable, "-c", program]
        else:
            arguments = [sys.executable, str(controller)]
        return subprocess.Popen(arguments, stdout=subprocess.PIPE, stderr=subprocess.PIPE,
            env={"PATH": os.environ.get("PATH", "/usr/bin:/bin"), "PYTHONDONTWRITEBYTECODE": "1"})

    def wait_ready(self, process):
        deadline = time.monotonic() + 5
        with selectors.DefaultSelector() as selector:
            selector.register(process.stdout, selectors.EVENT_READ)
            pending = b""
            while time.monotonic() < deadline:
                for key, _ in selector.select(max(0.0, deadline - time.monotonic())):
                    block = os.read(key.fd, 16384)
                    if not block:
                        self.fail("control exited before READY")
                    pending += block
                    if b"READY\n" in pending:
                        return
        self.fail("control did not reach READY")

    @unittest.skipUnless(os.name == "posix", "signal equivalence requires POSIX")
    def test_sigint_and_sigterm_match_unwrapped_original(self):
        for mode, sig in [("default", signal.SIGINT), ("default", signal.SIGTERM), ("handled", signal.SIGTERM)]:
            body = "import os,signal,time\n"
            if mode == "handled":
                body += "def stop(signum, frame):\n raise SystemExit(23)\nsignal.signal(signal.SIGTERM,stop)\n"
            body += "os.write(1,b'READY\\n')\ntime.sleep(30)\n"
            controller = self.make_controller(body)
            codes = []
            for wrapped in (False, True):
                process = self.launch(controller, wrapped)
                try:
                    self.wait_ready(process)
                    process.send_signal(sig)
                    stdout, stderr = process.communicate(timeout=5)
                    self.assertNotIn(b"Fatal Python error", stderr)
                    codes.append(process.returncode)
                finally:
                    if process.poll() is None:
                        process.kill(); process.communicate(timeout=5)
            self.assertEqual(codes[0], codes[1], (mode, sig, codes))
            self.assertNotEqual(codes[0], 0)

    def test_rapid_exit_preserves_original_codes_without_daemon_stdout_abort(self):
        for index in range(8):
            code = 0 if index % 2 == 0 else 7
            controller = self.make_controller("raise SystemExit(" + str(code) + ")\n")
            process = self.launch(controller, True)
            try:
                try:
                    stdout, stderr = process.communicate(timeout=5)
                except subprocess.TimeoutExpired as error:
                    self.fail("rapid exit deadline: poll=" + repr(process.poll())
                        + " partial_stdout=" + repr(error.stdout) + " partial_stderr=" + repr(error.stderr))
                self.assertEqual(process.returncode, code, stderr.decode(errors="replace"))
                self.assertNotIn(b"Fatal Python error", stderr)
            finally:
                if process.poll() is None:
                    process.kill(); process.communicate(timeout=5)


def main():
    parser = argparse.ArgumentParser(__doc__)
    parser.add_argument("--evidence", type=Path, required=True)
    args = parser.parse_args()
    suite = unittest.defaultTestLoader.loadTestsFromTestCase(ObserverControls)
    result = unittest.TextTestRunner(verbosity=2).run(suite)
    receipt = {"status": "PASS" if result.wasSuccessful() else "FAIL", "tests_run": result.testsRun,
        "failures": len(result.failures), "errors": len(result.errors), "skipped": len(result.skipped),
        "module_sha256": hashlib.sha256(MODULE_PATH.read_bytes()).hexdigest(),
        "controls_sha256": hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
        "platform": platform.platform(), "python": sys.version,
        "scope": "OBSERVER_PROCESS_SIGNAL_DISCLOSURE_CONTROLS_ONLY",
        "native_sdk_qualification_granted": False}
    args.evidence.parent.mkdir(parents=True, exist_ok=True)
    args.evidence.write_text(json.dumps(receipt, indent=2) + "\n")
    print(json.dumps(receipt, sort_keys=True))
    return 0 if result.wasSuccessful() else 1


if __name__ == "__main__":
    raise SystemExit(main())
