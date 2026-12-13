#!/usr/bin/env python3
"""Actual loopback/TLS timing controls, never Apple or mounted-UI acceptance."""
from pathlib import Path
import hashlib
import http.client
import importlib.util
import json
import os
import shutil
import socket
import ssl
import struct
import subprocess
import sys
import tempfile
import threading
import time
import unittest
import urllib.parse
import uuid

import activity_fixture as activity

ORIGINAL_ROOT = Path(os.environ[activity.ORIGINAL_ENV]).resolve()
original, namespace, source_root = activity.load_original(ORIGINAL_ROOT)
fixtures_path = ORIGINAL_ROOT / "test_fixture.py"
assert hashlib.sha256(fixtures_path.read_bytes()).hexdigest() == "a05c46c41fee04e0e50d410c2325683860c5b6737624e67be5fbedd8ecf63650"
spec = importlib.util.spec_from_file_location("original_hanlin_activity_test_inputs", fixtures_path)
inputs = importlib.util.module_from_spec(spec)
spec.loader.exec_module(inputs)
ActivityServer = activity.activity_types(original, source_root)


class ActivityFixtureControls(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.private = tempfile.TemporaryDirectory(prefix="pinkha-activity-control-private-")
        cls.safe = tempfile.TemporaryDirectory(prefix="pinkha-activity-control-safe-")
        root = Path(cls.private.name)
        os.chmod(root, 0o700)
        ca, fingerprint = original.generate_identity(root, shutil.which("openssl"))
        cls.base = {"schemaVersion": 1, "contract": original.CONTRACT,
                    "privateDirectory": str(root), "rootCAPath": str(ca), "rootCAFingerprintSHA256": fingerprint,
                    "serverCertificatePath": str(root / "server-cert.pem"), "serverKeyPath": str(root / "server-key.pem"),
                    "modelKey": "fixture-" + "a" * 40, "controlToken": "control-" + "b" * 40,
                    "maxAgeSeconds": 60, "safeResultPath": str(Path(cls.safe.name) / "provider.json")}

    @classmethod
    def tearDownClass(cls):
        cls.private.cleanup(); cls.safe.cleanup()

    def setUp(self):
        self.config = dict(self.base, runID=str(uuid.uuid4()))
        self.server = ActivityServer(self.config, Path(self.private.name) / original.CONFIG_NAME)
        self.thread = threading.Thread(target=self.server.serve_forever, kwargs={"poll_interval": 0.02})
        self.thread.start()
        self.context = ssl.create_default_context(cafile=self.config["rootCAPath"])
        self.connections = []
        self.http("POST", "/__fixture/scenario", inputs.SCENARIO, self.config["controlToken"], expected=201)

    def tearDown(self):
        for connection in self.connections:
            connection.close()
        self.server.stopping.set()
        self.server.shutdown(); self.server.server_close()
        self.thread.join(timeout=5)
        self.assertFalse(self.thread.is_alive())

    def connection(self, context=None):
        value = http.client.HTTPSConnection("127.0.0.1", self.server.server_port, timeout=4,
                                            context=context or self.context)
        self.connections.append(value)
        return value

    def http(self, method, route, data=None, token=None, expected=200):
        value = self.connection()
        headers = {}
        if token is not None: headers["Authorization"] = "Bearer " + token
        body = None
        if data is not None:
            body = original.canonical(data); headers["Content-Type"] = "application/json"
        value.request(method, route, body, headers)
        response = value.getresponse(); payload = response.read()
        self.assertEqual(response.status, expected)
        self.assertEqual(response.getheader("Content-Length"), str(len(payload)))
        self.assertIsNone(response.getheader("Transfer-Encoding"))
        value.close()
        return original.strict_json(payload)

    def arm(self, mode):
        return self.http("POST", "/__fixture/activity/arm", {"phase": 1, "mode": mode}, self.config["controlToken"])

    def start_stream(self):
        connection = self.connection()
        connection.request("POST", "/v1/chat/completions", original.canonical(inputs.rounds()[0]), {
            "Content-Type": "application/json", "Authorization": "Bearer " + self.config["modelKey"]})
        response = connection.getresponse()
        self.assertEqual(response.status, 200)
        first = response.readline() + response.readline()
        self.assertTrue(first.startswith(b"data: ") and first.endswith(b"\n\n"))
        self.wait_state("held")
        return connection, response, first

    def wait_state(self, state, timeout=4):
        end = time.monotonic() + timeout
        while time.monotonic() < end:
            result = self.server.activity.summary()
            if result["state"] == state:
                return result
            time.sleep(0.01)
        self.fail("bounded activity state was not observed: " + state)

    def test_original_function_code_and_actual_entrypoint_binding(self):
        for name, function in original.__dict__.items():
            if callable(function) and hasattr(function, "__code__") and function.__module__ == original.__name__:
                self.assertIs(namespace[name].__code__, function.__code__)
        self.assertEqual(namespace["__file__"], str(Path(activity.__file__).resolve()))
        self.assertEqual(self.server.RequestHandlerClass.__mro__[1], original.Handler)
        self.assertIsInstance(self.server, original.FixtureServer)

    def test_actual_held_sse_release_preserves_all_six_original_rounds_and_bytes(self):
        self.arm("completion")
        connection, response, first = self.start_stream()
        held = self.http("GET", "/__fixture/activity/status", token=self.config["controlToken"])
        self.assertEqual((held["originalPhase"], held["originalResponsesDelivered"]), (1, 0))
        self.assertEqual(held["forwardedEvents"], 1)
        self.assertFalse(held["originalComplete"])
        self.http("POST", "/__fixture/activity/release", {}, self.config["controlToken"])
        body = first + response.read()
        expected = b"".join(inputs.text_chunks(inputs.MARKERS[0], identifier="chatcmpl-pinkha-denied"))
        self.assertEqual(body, expected)
        self.wait_state("forwarded")
        for request in inputs.rounds()[1:]:
            connection.request("POST", "/v1/chat/completions", original.canonical(request), {
                "Content-Type": "application/json", "Authorization": "Bearer " + self.config["modelKey"]})
            next_response = connection.getresponse(); data = next_response.read()
            self.assertEqual(next_response.status, 200)
            self.assertTrue(data.endswith(b"data: [DONE]\n\n"))
        state = self.server.protocol_state.summary()
        self.assertTrue(state["complete"])
        self.assertEqual((state["phase"], state["providerRequests"], state["responsesDelivered"]), (6, 6, 6))
        self.assertTrue(all(state["checks"].values()))
        activity_state = self.server.activity.summary()
        self.assertEqual(activity_state["forwardedBodySHA256"], hashlib.sha256(expected).hexdigest())
        self.assertEqual(activity_state["forwardedEvents"], 3)
        self.assertIsNone(activity_state["failure"])

    def test_real_client_disconnect_is_distinct_from_original_completion(self):
        self.arm("cancel")
        connection, response, _ = self.start_stream()
        # Close the actual model TLS connection; there is no control route that
        # can fabricate the transport observation.
        connection.sock.shutdown(socket.SHUT_RDWR)
        response.close(); connection.close()
        state = self.wait_state("client-closed")
        end = time.monotonic() + 4
        while not self.server.activity.summary()["handlerReturned"] and time.monotonic() < end:
            time.sleep(0.01)
        state = self.server.activity.summary()
        self.assertTrue(state["handlerReturned"])
        self.assertEqual((state["originalPhase"], state["originalProviderRequests"], state["originalResponsesDelivered"]), (1, 1, 0))
        self.assertEqual(state["originalFailureCode"], "response_delivery_failed")
        self.assertFalse(state["originalComplete"])
        self.assertEqual(state["forwardedEvents"], 1)
        self.assertIsNone(state["failure"])

    def test_original_model_key_cannot_arm_or_read_activity_control(self):
        result = self.http("POST", "/__fixture/activity/arm", {"phase": 1, "mode": "completion"},
                           self.config["modelKey"], expected=401)
        self.assertEqual(result["error"]["code"], "request_authentication")
        self.assertEqual(self.server.activity.summary()["state"], "idle")
        self.assertFalse(self.server.protocol_state.summary()["complete"])

    def test_actual_tcp_reset_is_observed_as_peer_cancellation(self):
        self.arm("cancel")
        connection, response, _ = self.start_stream()
        connection.sock.setsockopt(socket.SOL_SOCKET, socket.SO_LINGER, struct.pack("ii", 1, 0))
        response.close(); connection.close()
        state = self.wait_state("client-closed")
        self.assertEqual(state["forwardedEvents"], 1)
        self.assertEqual(state["originalResponsesDelivered"], 0)
        self.assertFalse(state["originalComplete"])
        self.assertIsNone(state["failure"])

    def test_completion_scope_rejects_actual_peer_disconnect(self):
        self.arm("completion")
        connection, response, _ = self.start_stream()
        connection.sock.shutdown(socket.SHUT_RDWR)
        response.close(); connection.close()
        state = self.wait_state("failed")
        self.assertEqual(state["failure"], "activity_unexpected_disconnect")
        self.assertFalse(state["originalComplete"])

    def test_owned_cleanup_cannot_qualify_as_ui_cancellation(self):
        self.arm("cancel")
        connection, response, _ = self.start_stream()
        self.server.stopping.set()
        connection.sock.shutdown(socket.SHUT_RDWR)
        response.close(); connection.close()
        state = self.wait_state("failed")
        self.assertEqual(state["failure"], "activity_server_stopped_while_held")
        self.assertFalse(state["originalComplete"])

    def test_release_before_held_is_rejected_and_cannot_start_stream(self):
        self.arm("completion")
        result = self.http("POST", "/__fixture/activity/release", {}, self.config["controlToken"], expected=409)
        self.assertEqual(result["error"]["code"], "activity_release_pending")
        self.assertFalse(self.server.activity.release_requested.is_set())

    def test_arm_cannot_reset_an_existing_scope(self):
        self.arm("completion")
        result = self.http("POST", "/__fixture/activity/arm", {"phase": 1, "mode": "cancel"},
                           self.config["controlToken"], expected=409)
        self.assertEqual(result["error"]["code"], "activity_arm_once")
        self.assertEqual(self.server.activity.summary()["mode"], "completion")

    def test_cancel_scope_has_no_release_override(self):
        self.arm("cancel")
        connection, response, _ = self.start_stream()
        result = self.http("POST", "/__fixture/activity/release", {}, self.config["controlToken"], expected=409)
        self.assertEqual(result["error"]["code"], "activity_release_pending")
        self.assertFalse(self.server.activity.release_requested.is_set())
        connection.sock.shutdown(socket.SHUT_RDWR); response.close(); connection.close()

    def test_expired_hold_fails_closed_without_releasing_response(self):
        self.arm("completion")
        connection, response, _ = self.start_stream()
        # Exercise the same production deadline branch with an already-expired
        # monotonic boundary. This is a fixture control, not a 30-second UI run.
        self.server.activity.deadline = time.monotonic() - 1
        state = self.wait_state("failed")
        self.assertEqual(state["failure"], "activity_hold_deadline")
        self.assertFalse(self.server.activity.release_requested.is_set())
        self.assertFalse(state["originalComplete"])
        response.close(); connection.close()

    def test_default_tls_trust_is_not_bypassed_by_activity_layer(self):
        connection = self.connection(ssl.create_default_context())
        with self.assertRaises(ssl.SSLCertVerificationError):
            connection.request("GET", "/__fixture/ready")


class ActivityOwnedCLIControls(unittest.TestCase):
    def test_actual_cli_verifiers_keep_completion_and_cancel_contracts_distinct(self):
        for mode in ("completion", "cancel"):
            with self.subTest(mode=mode), tempfile.TemporaryDirectory(prefix="pinkha-activity-cli-verify-") as parent:
                root = Path(parent); private = root / "private"; safe = root / "provider.json"
                command = [sys.executable, "-B", str(Path(activity.__file__).resolve())]
                env = dict(os.environ, **{activity.ORIGINAL_ENV: str(ORIGINAL_ROOT)})
                child_config = private / original.CONFIG_NAME
                started = subprocess.run(command + ["start", "--private-dir", str(private), "--safe-result", str(safe),
                                                     "--max-age-seconds", "60"], env=env, capture_output=True, timeout=30)
                self.assertEqual(started.returncode, 0, "owned fixture start failed; no private output attached")
                connection = response = None
                try:
                    config = original.load_config(child_config)
                    status, _ = original.control_request(config, "/scenario", method="POST", body=inputs.SCENARIO)
                    self.assertEqual(status, 201)
                    status, _ = original.control_request(config, "/activity/arm", method="POST", body={"phase": 1, "mode": mode})
                    self.assertEqual(status, 200)
                    url = urllib.parse.urlsplit(config["testRunnerEnvironment"][original.PREFIX + "URL"])
                    context = ssl.create_default_context(cafile=config["rootCAPath"])
                    connection = http.client.HTTPSConnection(url.hostname, url.port, timeout=4, context=context)
                    headers = {"Authorization": "Bearer " + config["modelKey"], "Content-Type": "application/json"}
                    connection.request("POST", "/v1/chat/completions", original.canonical(inputs.rounds()[0]), headers)
                    response = connection.getresponse()
                    self.assertEqual(response.status, 200)
                    first = response.readline() + response.readline()
                    self.assertTrue(first.startswith(b"data: "))
                    if mode == "completion":
                        status, _ = original.control_request(config, "/activity/release", method="POST", body={})
                        self.assertEqual(status, 200)
                        expected = b"".join(inputs.text_chunks(inputs.MARKERS[0], identifier="chatcmpl-pinkha-denied"))
                        self.assertEqual(first + response.read(), expected)
                        for body in inputs.rounds()[1:]:
                            connection.request("POST", "/v1/chat/completions", original.canonical(body), headers)
                            response = connection.getresponse()
                            self.assertEqual(response.status, 200)
                            self.assertTrue(response.read().endswith(b"data: [DONE]\n\n"))
                    else:
                        connection.sock.shutdown(socket.SHUT_RDWR)
                        response.close(); connection.close()
                    deadline = time.monotonic() + 4
                    while time.monotonic() < deadline:
                        status, observed = original.control_request(config, "/activity/status")
                        if observed["handlerReturned"]: break
                        time.sleep(0.01)
                    self.assertEqual(status, 200)
                    self.assertTrue(observed["handlerReturned"])
                    output = root / "accepted-activity.json"
                    verified = subprocess.run(command + ["verify-activity-" + mode, "--private-config", str(child_config),
                                                          "--safe-result", str(output)], env=env, capture_output=True, timeout=15)
                    self.assertEqual(verified.returncode, 0, "separate activity verifier failed; no private output attached")
                    value = original.strict_json(output.read_bytes())
                    raw = original.strict_json(output.with_suffix(".original.json").read_bytes())
                    self.assertEqual(value["mode"], mode)
                    if mode == "completion":
                        self.assertTrue(raw["complete"])
                        self.assertEqual((raw["phase"], raw["responsesDelivered"]), (6, 6))
                    else:
                        self.assertFalse(raw["complete"])
                        self.assertEqual(raw["failureCode"], "response_delivery_failed")
                        denied = subprocess.run(command + ["verify", "--private-config", str(child_config),
                                                            "--safe-result", str(root / "original-incomplete.json")],
                                                env=env, capture_output=True, timeout=15)
                        self.assertNotEqual(denied.returncode, 0)
                        self.assertFalse(original.strict_json((root / "original-incomplete.json").read_bytes())["complete"])
                finally:
                    if response: response.close()
                    if connection: connection.close()
                    stopped = subprocess.run(command + ["stop", "--private-config", str(child_config)],
                                             env=env, capture_output=True, timeout=25)
                    self.assertEqual(stopped.returncode, 0, "owned stop failed; no private output attached")
                self.assertTrue((private / "stopped.json").is_file())

    def test_actual_original_spawn_receipt_and_stop_use_new_entrypoint_identity(self):
        with tempfile.TemporaryDirectory(prefix="pinkha-activity-cli-") as parent:
            root = Path(parent); private = root / "private"; safe = root / "provider.json"
            command = [sys.executable, "-B", str(Path(activity.__file__).resolve())]
            env = dict(os.environ, **{activity.ORIGINAL_ENV: str(ORIGINAL_ROOT)})
            child_config = private / original.CONFIG_NAME
            result = subprocess.run(command + ["start", "--private-dir", str(private), "--safe-result", str(safe),
                                               "--max-age-seconds", "60"], env=env, capture_output=True, timeout=30)
            self.assertEqual(result.returncode, 0, "original owned start failed; private output not attached")
            try:
                receipt = original.strict_json((private / "child-process.json").read_bytes(), 4096)
                self.assertEqual(receipt["entrypointPath"], str(Path(activity.__file__).resolve()))
                self.assertEqual(receipt["entrypointSHA256"], hashlib.sha256(Path(activity.__file__).read_bytes()).hexdigest())
                config = original.load_config(child_config)
                self.assertEqual(receipt["pid"], config["pid"])
                self.assertTrue(original.process_identity(config["pid"])["running"])
            finally:
                stopped = subprocess.run(command + ["stop", "--private-config", str(child_config)],
                                         env=env, capture_output=True, timeout=25)
                self.assertEqual(stopped.returncode, 0, "owned stop/closure failed; private output not attached")
            self.assertTrue((private / "stopped.json").is_file())
            status = original.strict_json(safe.read_bytes())
            self.assertTrue(status["stopped"])
            self.assertFalse(status["complete"])


if __name__ == "__main__":
    unittest.main(verbosity=2)
