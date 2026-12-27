"""Single-round HTTPS adapter for the retained six-round fixture."""
from contextlib import contextmanager
from pathlib import Path
import secrets
import shutil
import sys
import tempfile
import threading
import uuid
from typing import Any

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "Tools/AnyEngineValidation/HanlinProviderFixture"))
import fixture
from protocol import (CREATE_SCHEMA, CREATE_TOOL, MODEL, SCHEMA_DIALECT, Protocol,
                      bounded_string, canonical, require)
from test_fixture import SCENARIO

SAVE_TOOL = "anytype_save_message"
NATIVE_CATALOG_MODE = "native-catalog-first-round"
SAVE_SCHEMA = {
    "$schema": SCHEMA_DIALECT,
    "type": "object",
    "properties": {
        "title": {"type": "string", "minLength": 1, "maxLength": 512},
        "markdown": {"type": "string", "minLength": 1, "maxLength": 65536},
    },
    "required": ["title", "markdown"], "additionalProperties": False,
}
NATIVE_CATALOG_CHECKS = (
    "scenario_registered_once", "denied_read_catalog_omits_read_tool",
    "denied_read_has_no_source_text", "native_create_and_save_exact_schemas",
    "single_provider_response_without_tool_execution",
)


class CatalogProtocol(Protocol):
    def __init__(self, run_id: str):
        super().__init__(run_id)
        self.checks = dict.fromkeys(NATIVE_CATALOG_CHECKS, False)

    def summary(self) -> dict:
        with self.lock:
            result = super().summary()
            result.update(mode=NATIVE_CATALOG_MODE, registeredObjectCompared=False, registeredSpaceCompared=False)
            if self.phase == self.delivered == 1 and self.failed is None and all(self.checks.values()):
                result.update(complete=True, state="complete")
            return result

    def response_delivered(self, phase: int) -> None:
        with self.lock:
            super().response_delivered(phase)
            self.checks["single_provider_response_without_tool_execution"] = True

    def _validate_native_catalog_request(self, request: dict[str, Any], messages: list[dict]) -> None:
        # Hanlin's pinned OpenAI-compatible adapter adds usage streaming and
        # forwards these generation settings for a plain, tool-enabled model.
        required = {"model", "stream", "tools", "messages"}
        optional = {"max_tokens", "temperature", "top_p", "stream_options", "tool_choice"}
        require(required <= request.keys() and request.keys() <= required | optional,
                "native_catalog_request_fields")
        if "max_tokens" in request:
            require(type(request["max_tokens"]) is int and 1 <= request["max_tokens"] <= 1_048_576,
                    "native_catalog_max_tokens")
        for key, maximum in (("temperature", 2), ("top_p", 1)):
            if key in request:
                require(type(request[key]) in (int, float) and 0 <= request[key] <= maximum,
                        "native_catalog_generation_setting")
        if "stream_options" in request:
            require(canonical(request["stream_options"]) == canonical({"include_usage": True}),
                    "native_catalog_stream_options")
        if "tool_choice" in request:
            require(request["tool_choice"] == "auto", "native_catalog_tool_choice")
        require(all(message.get("role") in ("system", "developer") for message in messages[:-1]),
                "unexpected_native_catalog_history")
        for message in messages:
            require(set(message) == {"role", "content"}, "native_catalog_message_fields")
            content = message["content"]
            require(isinstance(content, str) or (message["role"] == "user" and isinstance(content, list)
                    and bool(content) and all(isinstance(part, dict) and set(part) == {"type", "text"}
                    and part["type"] == "text" and isinstance(part["text"], str) for part in content)),
                    "native_catalog_text_only")

    def _validate_tools(self, request: dict[str, Any]) -> None:
        require(self.phase == 0, "provider_round_overflow", 409)
        self._validate_native_catalog_request(request, request["messages"])
        tools = request.get("tools", [])
        require(isinstance(tools, list) and len(tools) <= 2, "tool_catalog_size")
        schemas = {}
        expected = {CREATE_TOOL: CREATE_SCHEMA, SAVE_TOOL: SAVE_SCHEMA}
        for tool in tools:
            require(isinstance(tool, dict) and set(tool) == {"type", "function"}
                    and tool["type"] == "function" and isinstance(tool["function"], dict), "tool_descriptor")
            function = tool["function"]
            require(set(function) <= {"name", "description", "parameters", "strict"}, "tool_function_fields")
            if "description" in function:
                bounded_string(function["description"], 8192, "native_catalog_tool_description")
            name = function.get("name")
            require(isinstance(name, str) and name in expected and name not in schemas, "tool_alias")
            schema = function.get("parameters")
            require(canonical(schema) == canonical(expected[name]), "tool_schema")
            if "strict" in function:
                require(function["strict"] is False, "unexpected_provider_strict_mode")
            schemas[name] = schema
        require(CREATE_TOOL in schemas, "creation_tool_unavailable")
        require(SAVE_TOOL in schemas, "save_tool_unavailable")
        self.checks["native_create_and_save_exact_schemas"] = True


@contextmanager
def catalog_server():
    openssl = shutil.which("openssl")
    require(openssl is not None, "openssl_unavailable")
    with tempfile.TemporaryDirectory() as tmp:
        directory = Path(tmp)
        root, fingerprint = fixture.generate_identity(directory, openssl)
        config = {
            "runID": str(uuid.uuid4()), "rootCAPath": str(root), "rootCAFingerprintSHA256": fingerprint,
            "serverCertificatePath": str(directory / "server-cert.pem"),
            "serverKeyPath": str(directory / "server-key.pem"),
            "modelKey": secrets.token_urlsafe(32), "controlToken": secrets.token_urlsafe(32),
            "safeResultPath": str(directory / "status.json"),
        }
        with fixture.FixtureServer(config, directory / fixture.CONFIG_NAME) as server:
            server.protocol_state = CatalogProtocol(config["runID"])
            origin = f"https://127.0.0.1:{server.server_port}"
            config["testRunnerEnvironment"] = {fixture.PREFIX + "CONTROL_URL": origin + "/__fixture"}
            thread = threading.Thread(target=server.serve_forever, kwargs={"poll_interval": 0.05})
            thread.start()
            try:
                status, registration = fixture.control_request(config, "/scenario", method="POST", body=SCENARIO)
                require(status == 201 and registration.get("mode") == NATIVE_CATALOG_MODE
                        and registration["checks"]["scenario_registered_once"], "catalog_registration")
                yield server, origin + "/v1"
            finally:
                server.shutdown()
                thread.join()
