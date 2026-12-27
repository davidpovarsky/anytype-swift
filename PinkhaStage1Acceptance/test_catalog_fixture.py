"""Protocol and loopback-only checks for the catalog adapter."""
from contextlib import closing
import copy
import http.client
import ssl
import unittest
import uuid

from catalog_fixture import (CatalogProtocol, NATIVE_CATALOG_MODE, SAVE_SCHEMA, SAVE_TOOL,
                             SCENARIO, catalog_server, fixture)
from protocol import CREATE_TOOL, MARKERS, PROMPTS, FixtureError, Protocol, canonical, text_chunks
from test_fixture import call, request, tools, user


def native_catalog_request() -> dict:
    value = request([user(PROMPTS[0])], read=False)
    value["tools"].append({"type": "function", "function": {
        "name": SAVE_TOOL, "parameters": copy.deepcopy(SAVE_SCHEMA), "strict": False,
    }})
    value.update(max_tokens=4096, stream_options={"include_usage": True}, tool_choice="auto")
    return value


class NativeCatalogFirstRound(unittest.TestCase):
    def prepared(self, protocol=CatalogProtocol):
        state = protocol(str(uuid.uuid4()))
        state.register(canonical(SCENARIO))
        return state

    def test_requires_completed_sse_delivery_and_preserves_default(self):
        value = native_catalog_request()
        historical = self.prepared(Protocol)
        with self.assertRaisesRegex(FixtureError, "tool_alias"):
            historical.accept(canonical(value))
        self.assertNotIn("mode", historical.summary())

        state = self.prepared()
        phase, chunks = state.accept(canonical(value))
        self.assertEqual(phase, 0)
        self.assertEqual(chunks, text_chunks(MARKERS[0], identifier="chatcmpl-pinkha-denied"))
        self.assertFalse(state.summary()["complete"])
        state.response_delivered(phase)
        status = state.summary()
        self.assertEqual(status["mode"], NATIVE_CATALOG_MODE)
        self.assertTrue(status["complete"])
        self.assertEqual((status["phase"], status["providerRequests"], status["responsesDelivered"]), (1, 1, 1))
        self.assertFalse(status["registeredObjectCompared"])
        self.assertFalse(status["registeredSpaceCompared"])
        self.assertEqual(status["requestMetadata"][0]["toolCallCount"], 0)
        self.assertEqual(status["requestMetadata"][0]["toolResultCount"], 0)
        self.assertFalse(state.issued)
        self.assertFalse(state.result_hashes)
        with self.assertRaisesRegex(FixtureError, "provider_round_overflow"):
            state.accept(canonical(value))
        self.assertFalse(state.summary()["complete"])

    def test_catalog_requires_exact_native_tools_and_no_read(self):
        wrong_alias = native_catalog_request()
        wrong_alias["tools"][1] = tools(read=True)[1]
        wrong_schema = native_catalog_request()
        wrong_schema["tools"][1]["function"]["parameters"]["properties"]["markdown"]["maxLength"] -= 1
        missing_save = native_catalog_request()
        missing_save["tools"].pop()
        extra_field = native_catalog_request()
        extra_field["tools"][1]["function"]["guarantee"] = "write"
        for value, code in ((wrong_alias, "tool_alias"), (wrong_schema, "tool_schema"),
                            (missing_save, "save_tool_unavailable"), (extra_field, "tool_function_fields")):
            with self.subTest(code=code), self.assertRaisesRegex(FixtureError, code):
                self.prepared().accept(canonical(value))

    def test_rejects_extra_wire_fields_execution_choice_and_historical_messages(self):
        unknown = native_catalog_request()
        unknown["unverified_option"] = True
        forced = native_catalog_request()
        forced["tool_choice"] = {"type": "function", "function": {"name": SAVE_TOOL}}
        history = native_catalog_request()
        history["messages"].insert(0, {"role": "assistant", "content": "Earlier reply"})
        trace = native_catalog_request()
        trace["messages"].insert(0, call("invented", CREATE_TOOL, {"title": "Unused"}))
        canary = native_catalog_request()
        canary["messages"].insert(0, {"role": "system", "content": SCENARIO["selectedText"]})
        for value, code in ((unknown, "native_catalog_request_fields"), (forced, "native_catalog_tool_choice"),
                            (history, "unexpected_native_catalog_history"),
                            (trace, "unexpected_native_catalog_history"),
                            (canary, "source_disclosed_before_read_result")):
            with self.subTest(code=code), self.assertRaisesRegex(FixtureError, code):
                self.prepared().accept(canonical(value))


class NativeCatalogHTTPSControls(unittest.TestCase):
    def test_actual_https_first_round_delivers_marker_and_safe_counters(self):
        with catalog_server() as (server, _):
            config = server.config
            context = ssl.create_default_context(cafile=config["rootCAPath"])
            with closing(http.client.HTTPSConnection("127.0.0.1", server.server_port, timeout=5, context=context)) as client:
                client.request("POST", "/v1/chat/completions", canonical(native_catalog_request()),
                               {"Authorization": "Bearer " + config["modelKey"], "Content-Type": "application/json"})
                response = client.getresponse()
                self.assertEqual((response.status, response.getheader("Content-Type")),
                                 (200, "text/event-stream; charset=utf-8"))
                self.assertEqual(response.read(), b"".join(text_chunks(MARKERS[0], identifier="chatcmpl-pinkha-denied")))
            with server.provider_lock:
                status, result = fixture.control_request(config, "/status")
            self.assertEqual(status, 200)
            self.assertTrue(result["complete"])
            self.assertEqual(result["mode"], NATIVE_CATALOG_MODE)
            self.assertEqual((result["providerRequests"], result["responsesDelivered"]), (1, 1))
            self.assertTrue(all(result["checks"].values()))
            for field in ("selectedText", "unselectedText"):
                self.assertNotIn(SCENARIO[field].encode(), canonical(result))
