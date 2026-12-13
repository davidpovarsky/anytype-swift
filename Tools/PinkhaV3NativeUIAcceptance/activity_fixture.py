#!/usr/bin/env python3
"""Separate bounded real-stream timing scope over the original owned fixture.

The frozen App's fixture/protocol files are read and pinned, never edited. The
original server, TLS, authentication, private configuration, six-round protocol,
child-identity and stop/closure functions are reused. Only this test-owned server
has additional authenticated hold/release routes; the application is unchanged.
"""
from __future__ import annotations

import argparse
import hashlib
import importlib.util
import os
from pathlib import Path
import select
import ssl
import sys
import threading
import time
import types

sys.dont_write_bytecode = True
ORIGINAL_ENV = "PINKHA_ACTIVITY_ORIGINAL_FIXTURE_ROOT"  # provider process only
ORIGINAL_PINS = {
    "fixture.py": "d0ca3d250d2dba3555b8cc65c48d0ffc8d95ae9b015b9da30e094f3bbb1e0d81",
    "protocol.py": "7f43edc55926c177c68e86a515b98cd7ddd0d90d090c43bc3cebf61ecadc6476",
}
ACTIVITY_CONTRACT = "pinkha-owned-real-stream-activity-v1"
HOLD_SECONDS = 30


def load_original(directory: Path):
    directory = directory.resolve(strict=True)
    for name, expected in ORIGINAL_PINS.items():
        path = directory / name
        if path.is_symlink() or hashlib.sha256(path.read_bytes()).hexdigest() != expected:
            raise ValueError("original owned fixture source differs")
    if "protocol" in sys.modules:
        if Path(sys.modules["protocol"].__file__).resolve() != directory / "protocol.py":
            raise ValueError("another protocol module was already loaded")
    sys.path.insert(0, str(directory))
    spec = importlib.util.spec_from_file_location("pinkha_original_activity_fixture", directory / "fixture.py")
    original = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = original
    spec.loader.exec_module(original)
    # Preserve every original function code object. Rebind only module context
    # so child receipts/spawn/stop identify this actual entrypoint and its SHA,
    # not the unmodified fixture.py whose original CLI is not the spawned file.
    namespace = dict(original.__dict__)
    namespace["__file__"] = str(Path(__file__).resolve())
    for name, function in original.__dict__.items():
        if isinstance(function, types.FunctionType) and function.__module__ == original.__name__:
            rebound = types.FunctionType(function.__code__, namespace, function.__name__,
                                         function.__defaults__, function.__closure__)
            rebound.__kwdefaults__ = function.__kwdefaults__
            rebound.__annotations__ = function.__annotations__
            namespace[name] = rebound
    return original, namespace, directory


def activity_types(original, source_root):
    require, Error = original.require, original.FixtureError

    class HeldStream:
        def __init__(self, server):
            self.server = server
            self.lock = threading.Lock()
            self.state = "idle"
            self.mode = None
            self.deadline = None
            self.held_at = None
            self.finished_at = None
            self.release_requested = threading.Event()
            self.first_event_sha256 = None
            self.forwarded_events = 0
            self.forwarded_bytes = 0
            self.body_digest = hashlib.sha256()
            self.handler_returned = False
            self.failure = None

        def summary(self):
            protocol = self.server.protocol_state.summary()
            with self.lock:
                return {
                    "schema": 1, "contract": ACTIVITY_CONTRACT, "runID": self.server.config["runID"],
                    "state": self.state, "mode": self.mode, "holdLimitSeconds": HOLD_SECONDS,
                    "heldAtMonotonic": self.held_at, "finishedAtMonotonic": self.finished_at,
                    "firstEventSHA256": self.first_event_sha256,
                    "forwardedEvents": self.forwarded_events, "forwardedBytes": self.forwarded_bytes,
                    "forwardedBodySHA256": self.body_digest.hexdigest(),
                    "handlerReturned": self.handler_returned, "failure": self.failure,
                    "originalPhase": protocol["phase"], "originalProviderRequests": protocol["providerRequests"],
                    "originalResponsesDelivered": protocol["responsesDelivered"],
                    "originalComplete": protocol["complete"], "originalState": protocol["state"],
                    "originalFailureCode": protocol["failureCode"],
                    "secretMaterialRecorded": False, "applicationFlags": [],
                }

        def persist(self):
            original.atomic_json(Path(self.server.config["safeResultPath"]).with_suffix(".activity.json"), self.summary())

        def arm(self, data):
            value = original.strict_json(data, 4096)
            require(isinstance(value, dict) and set(value) == {"phase", "mode"}
                    and type(value["phase"]) is int and value["phase"] == 1
                    and value["mode"] in ("completion", "cancel"), "activity_arm_contract")
            require(self.server.provider_lock.acquire(timeout=1), "activity_arm_provider_busy", 409)
            try:
                protocol = self.server.protocol_state.summary()
                require(protocol["phase"] == protocol["providerRequests"] == protocol["responsesDelivered"] == 0
                        and protocol["state"] == "running"
                        and protocol["checks"].get("scenario_registered_once") is True,
                        "activity_arm_original_scope", 409)
                with self.lock:
                    require(self.state == "idle", "activity_arm_once", 409)
                    self.mode = value["mode"]
                    self.state = "armed"
            finally:
                self.server.provider_lock.release()
            self.persist()
            return self.summary()

        def release(self, data):
            require(original.strict_json(data, 4096) == {}, "activity_release_body")
            with self.lock:
                require(self.mode == "completion" and self.state == "held"
                        and self.deadline is not None and time.monotonic() < self.deadline,
                        "activity_release_pending", 409)
                self.state = "released"
                self.finished_at = time.monotonic()
                self.release_requested.set()
            self.persist()
            return self.summary()

        def observe_event(self, data, handler):
            protocol = self.server.protocol_state.summary()
            if protocol["phase"] != 1:
                return
            with self.lock:
                first = self.forwarded_events == 0
                if first:
                    require(self.state == "armed", "activity_stream_requires_arm", 409)
                self.forwarded_events += 1
                self.forwarded_bytes += len(data)
                self.body_digest.update(data)
                if not first:
                    return
                self.first_event_sha256 = hashlib.sha256(data).hexdigest()
                self.held_at = time.monotonic()
                self.deadline = self.held_at + HOLD_SECONDS
                self.state = "held"
            # This is reached only after an original valid model request, HTTP
            # 200 headers and the first original SSE event were actually flushed.
            self.persist()
            while not self.release_requested.wait(timeout=0.05):
                if self.server.stopping.is_set():
                    self.fail("activity_server_stopped_while_held")
                    raise OSError("owned activity scope stopped")
                if time.monotonic() >= self.deadline:
                    self.fail("activity_hold_deadline")
                    raise OSError("owned activity hold deadline")
                readable, _, _ = select.select([handler.connection], [], [], 0)
                if readable:
                    # No model request body remains. A closed real HTTP/1.1 TLS
                    # connection is the transport witness for UI cancellation.
                    try:
                        data = handler.connection.recv(1)
                    except (ConnectionResetError, ConnectionAbortedError,
                            ssl.SSLEOFError, ssl.SSLZeroReturnError):
                        # URLSession cancellation may send TLS close_notify,
                        # EOF or a TCP reset. Each is an actual peer close;
                        # unrelated read errors and timeouts remain failures.
                        data = b""
                    if self.server.stopping.is_set():
                        self.fail("activity_server_stopped_while_held")
                        raise OSError("owned activity scope stopped")
                    if data:
                        self.fail("activity_unexpected_client_input")
                        raise OSError("unexpected held-stream input")
                    with self.lock:
                        if self.mode == "cancel":
                            self.state = "client-closed"
                            self.finished_at = time.monotonic()
                        else:
                            self.state = "failed"
                            self.failure = "activity_unexpected_disconnect"
                    self.persist()
                    raise OSError("held model connection closed")
            # A release is irreversible and can only be issued once before the
            # finite hold deadline. No original response byte is replaced.

        def returned(self):
            protocol = self.server.protocol_state.summary()
            if self.held_at is None:
                return
            with self.lock:
                self.handler_returned = True
                if self.mode == "completion" and self.state == "released":
                    if protocol["responsesDelivered"] >= 1 and self.forwarded_events == 3:
                        self.state = "forwarded"
                    else:
                        self.state, self.failure = "failed", "activity_original_response_incomplete"
            self.persist()

        def fail(self, code):
            with self.lock:
                self.state, self.failure = "failed", code
                self.finished_at = time.monotonic()
            self.persist()

    class Writer:
        def __init__(self, original_writer, handler):
            self.original_writer, self.handler = original_writer, handler

        def write(self, value):
            written = self.original_writer.write(value)
            if value.startswith(b"data: "):
                self.original_writer.flush()
                self.handler.server.activity.observe_event(value, self.handler)
            return written

        def __getattr__(self, name):
            return getattr(self.original_writer, name)

    class ActivityHandler(original.Handler):
        def do_GET(self):
            if self.path != "/__fixture/activity/status":
                return super().do_GET()
            try:
                self._base()
                require(self.headers.get("Content-Length") in (None, "0"), "get_with_body")
                self._authorized(self.server.config["controlToken"])
                self._json(200, self.server.activity.summary())
            except Error as error:
                self._failure(error)

        def do_POST(self):
            if self.path in ("/__fixture/activity/arm", "/__fixture/activity/release"):
                try:
                    self._base()
                    self._authorized(self.server.config["controlToken"])
                    data = self._body(4096)
                    value = self.server.activity.arm(data) if self.path.endswith("/arm") else self.server.activity.release(data)
                    self._json(200, value)
                except Error as error:
                    self._failure(error)
                return
            if self.path != "/v1/chat/completions":
                return super().do_POST()
            writer = self.wfile
            self.wfile = Writer(writer, self)
            try:
                # The original auth/body/serialization/protocol/write/response
                # accounting and failure path execute without source changes.
                super().do_POST()
            finally:
                self.wfile = writer
                self.server.activity.returned()

    class ActivityServer(original.FixtureServer):
        def __init__(self, config, config_path):
            super().__init__(config, config_path)
            self.activity = HeldStream(self)
            # Original server initialization has bound the owned TLS listener;
            # request handling has not started yet. No module class is patched.
            self.RequestHandlerClass = ActivityHandler
            original.atomic_json(config_path.parent / "activity-original-source.json", {
                "schema": 1, "originalRoot": str(source_root), "originalFiles": ORIGINAL_PINS,
                "entrypoint": str(Path(__file__).resolve()),
                "entrypointSHA256": hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
                "originalFunctionCodeUnchanged": True,
                "contextBindings": ["__file__: actual entrypoint for spawn/receipt/stop", "FixtureServer: bounded timing subclass"],
                "originalProtocolChanged": False, "originalHandlerChanged": False,
            }, private=True)

    return ActivityServer


def verify_activity(namespace, args, mode):
    # Preserve the original raw result. Completion must independently satisfy
    # the entire original six-round verifier; cancellation is a distinct scope.
    original_args = argparse.Namespace(**vars(args))
    original_args.safe_result = str(Path(args.safe_result).with_suffix(".original.json"))
    namespace["inspect_or_verify"](original_args, verify=mode == "completion")
    config = namespace["load_config"](Path(args.private_config).absolute())
    status, value = namespace["control_request"](config, "/activity/status")
    require = namespace["require"]
    require(status == 200 and value.get("schema") == 1 and value.get("contract") == ACTIVITY_CONTRACT
            and value.get("runID") == config["runID"] and value.get("mode") == mode
            and value.get("holdLimitSeconds") == HOLD_SECONDS and value.get("handlerReturned") is True
            and value.get("failure") is None and value.get("secretMaterialRecorded") is False
            and value.get("applicationFlags") == [], "activity_result_binding")
    require(type(value.get("heldAtMonotonic")) in (int, float)
            and type(value.get("finishedAtMonotonic")) in (int, float)
            and 0 <= value["finishedAtMonotonic"] - value["heldAtMonotonic"] < HOLD_SECONDS,
            "activity_result_deadline")
    if mode == "completion":
        require(value["state"] == "forwarded" and value["originalComplete"] is True
                and value["originalPhase"] == value["originalProviderRequests"] == value["originalResponsesDelivered"] == 6
                and value["forwardedEvents"] == 3, "activity_completion_contract")
    else:
        require(value["state"] == "client-closed" and value["originalComplete"] is False
                and value["originalPhase"] == value["originalProviderRequests"] == value["forwardedEvents"] == 1
                and value["originalResponsesDelivered"] == 0 and value["originalState"] == "failed"
                and value["originalFailureCode"] == "response_delivery_failed", "activity_cancel_contract")
    if args.safe_result:
        namespace["atomic_json"](Path(args.safe_result), value)
    namespace["safe_output"]({"schema": 1, "status": "PASS_ACTIVITY_PROVIDER_SCOPE", "mode": mode,
                              "runID": config["runID"], "nativeUIAccepted": False})


def main():
    try:
        root = Path(os.environ[ORIGINAL_ENV])
        original, namespace, source_root = load_original(root)
        namespace["FixtureServer"] = activity_types(original, source_root)
        if len(sys.argv) > 1 and sys.argv[1] in ("verify-activity-completion", "verify-activity-cancel"):
            parser = argparse.ArgumentParser(description=__doc__)
            parser.add_argument("command", choices=["verify-activity-completion", "verify-activity-cancel"])
            parser.add_argument("--private-config", required=True)
            parser.add_argument("--safe-result", required=True)
            args = parser.parse_args()
            verify_activity(namespace, args, args.command.removeprefix("verify-activity-"))
            return 0
        return namespace["main"]()
    except BaseException:
        # Never expose request bodies, credentials, TLS key paths or arbitrary
        # exception strings. Actual source and sanitized child receipts are kept.
        sys.stderr.write('{"status":"ACTIVITY_FIXTURE_ERROR","privateValuesLogged":false}\n')
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
