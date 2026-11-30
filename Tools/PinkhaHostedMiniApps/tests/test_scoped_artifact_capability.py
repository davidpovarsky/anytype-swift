"""Six new pure transport boundaries; no real capability, artifact or network."""
import sys
sys.dont_write_bytecode = True
import copy
from datetime import datetime, timezone
import hashlib
import importlib.util
import os
from pathlib import Path
import traceback
import unittest
import urllib.parse
from unittest import mock

CONTROL_ROOT = Path(os.environ["PINKHA_TRANSPORT_SOURCE_ROOT"]).resolve(strict=True)
PINS = {
    "hosted_context": "93068fb2e2fac5cc4556908c5e96e8210278c5c1113c85c814b791d74dfcaa98",
    "hosted_inputs": "c86e45c353e35ade0d6b028b24c416df64e7497a15ec327b2e07e7ae1789dc0d",
}
for name, expected in PINS.items():
    path = CONTROL_ROOT / (name + ".py")
    raw = path.read_bytes()
    if hashlib.sha256(raw).hexdigest() != expected:
        raise ValueError("Exact new transport test input differs")
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    sys.modules[name] = module
    spec.loader.exec_module(module)
INPUTS = sys.modules["hosted_inputs"]
NOW = 2000000000.0


def fixture(seconds=3600, permissions="r", resource="b", host=None):
    """Synthetic metadata only; the signature cannot authorize any request."""
    host = host or INPUTS.FILE_CAPABILITY_HOST
    expiry = datetime.fromtimestamp(NOW + seconds, timezone.utc).isoformat().replace("+00:00", "Z")
    query = urllib.parse.urlencode({"se": expiry, "sp": permissions, "sv": "2025-01-05",
                                   "sr": resource, "sig": "SYNTHETIC-NONCREDENTIAL-SIGNATURE"})
    path = "/offline-fixture/companion.zip"
    secret = "https://" + host + path + "?" + query
    artifact = {"repository": "davidpovarsky/hanlin-ai", "artifactId": 7, "runID": "11", "attempt": 1,
                "sourceCommit": "a" * 40, "bytes": 2, "sha256": "b" * 64}
    value = {"schema": "pinkha-single-artifact-file-capability-v1",
        "provider": "GITHUB_CONNECTOR_ARTIFACT_FILE_REFERENCE", "host": INPUTS.FILE_CAPABILITY_HOST,
        "fileId": "file-offline-fixture", "fileName": "companion.fixture.zip", "mimeType": "application/zip",
        "urlSHA256": INPUTS.sha(secret.encode()), "pathSHA256": INPUTS.sha(path.encode()),
        "expiresAt": expiry, "capturedUnix": NOW - 5, "artifact": artifact}
    transport = {"mode": INPUTS.FILE_CAPABILITY_MODE,
        "credentialAuthority": "ROOT_QUALIFIED_ONE_ARTIFACT_FILE_CAPABILITY",
        "credentialEnvironmentSlot": INPUTS.FILE_CAPABILITY_SECRET,
        "credentialDeploymentAuthorized": True, "sameRepositoryTokenFallbackAllowed": False,
        "workflowBinding": {"repository": "davidpovarsky/anytype-swift",
            "workflowPath": ".github/workflows/pinkha-current-miniapps.yml",
            "environmentSlot": INPUTS.FILE_CAPABILITY_SECRET, "secretName": INPUTS.FILE_CAPABILITY_SECRET,
            "publicWorkflowInputAllowed": False}, "capability": value,
        "credentialSourceReference": {"schema": "pinkha-authenticated-artifact-file-reference-v1",
            "tool": "github.download_workflow_artifact", "repository": artifact["repository"], "artifact_id": 7,
            "file_uri": {"file_id": value["fileId"], "file_name": value["fileName"],
                "mime_type": value["mimeType"], "download_url_sha256": value["urlSHA256"]},
            "originalResponse": {"bytes": 256, "sha256": "c" * 64}, "capturedUnix": NOW - 5}}
    origin = {"repository": artifact["repository"], "artifactID": "7", "runID": "11", "attempt": 1}
    row = {"origin": origin, "runBody": {"id": 11, "head_sha": artifact["sourceCommit"],
        "run_attempt": 1, "status": "completed", "conclusion": "success"},
        "metadataBody": {"id": 7, "workflow_run": {"id": 11, "head_sha": artifact["sourceCommit"]},
            "expired": False, "size_in_bytes": 2, "digest": "sha256:" + artifact["sha256"], "name": "app-split-11"},
        "download": {"url": "https://api.github.com/repos/davidpovarsky/hanlin-ai/actions/artifacts/7/zip",
            "bytes": 2, "sha256": artifact["sha256"]}, "name": "app-split-11"}
    request = {"companionTransport": transport, "resources": {"inputSeconds": 1800, "controllerReserveSeconds": 300},
        "inputs": {"artifacts": {"companionEvidence": row}},
        "productContract": {"companion": {"source": {"commit": artifact["sourceCommit"]}}}}
    return request, secret


class ScopedArtifactCapabilityBoundaries(unittest.TestCase):
    def setUp(self):
        self.clock = mock.patch.object(INPUTS.time, "time", return_value=NOW)
        self.clock.start()
        self.addCleanup(self.clock.stop)
        self.network = mock.patch.object(INPUTS.urllib.request, "build_opener",
                                         side_effect=AssertionError("Pure boundary cannot perform network"))
        self.network.start()
        self.addCleanup(self.network.stop)

    def testExactPrivateFileCapabilityKeepsOriginAcceptanceSeparate(self):
        request, secret = fixture()
        with mock.patch.dict(os.environ, {INPUTS.FILE_CAPABILITY_SECRET: secret}, clear=True):
            proof = INPUTS.transport_admission(request, require_secret=True)
        self.assertEqual(proof["artifact"], request["companionTransport"]["capability"]["artifact"])
        self.assertFalse(proof["originAcceptanceConferred"])
        self.assertFalse(proof["credentialRetained"])
        self.assertNotIn(secret, repr(proof))

    def testWriteContainerOrDifferentHostCapabilitiesAreRefused(self):
        for options in ({"permissions": "rw"}, {"resource": "c"}, {"host": "api.github.com"}):
            with self.subTest(options=options):
                request, secret = fixture(**options)
                with mock.patch.dict(os.environ, {INPUTS.FILE_CAPABILITY_SECRET: secret}, clear=True):
                    with self.assertRaises(ValueError):
                        INPUTS.transport_admission(request, require_secret=True)

    def testExpiryMustCoverTheWholeOriginalInputAndReserveWindow(self):
        request, secret = fixture(seconds=2099)
        with mock.patch.dict(os.environ, {INPUTS.FILE_CAPABILITY_SECRET: secret}, clear=True):
            with self.assertRaises(ValueError):
                INPUTS.transport_admission(request, require_secret=True)
        request, secret = fixture(seconds=86401)
        with mock.patch.dict(os.environ, {INPUTS.FILE_CAPABILITY_SECRET: secret}, clear=True):
            with self.assertRaises(ValueError):
                INPUTS.transport_admission(request, require_secret=True)

    def testCapabilityCannotReplaceTheOriginalArtifactSourceBinding(self):
        request, secret = fixture()
        request["productContract"]["companion"]["source"]["commit"] = "d" * 40
        with mock.patch.dict(os.environ, {INPUTS.FILE_CAPABILITY_SECRET: secret}, clear=True):
            with self.assertRaises(ValueError):
                INPUTS.transport_admission(request, require_secret=True)

    def testPrivateFailureDoesNotExposeTheURLOrUseARepositoryTokenFallback(self):
        request, secret = fixture()
        with mock.patch.dict(os.environ, {"GH_TOKEN": "synthetic-unusable-repository-token"}, clear=True):
            with self.assertRaises(ValueError):
                INPUTS.transport_admission(request, require_secret=True)
        with mock.patch.dict(os.environ, {INPUTS.FILE_CAPABILITY_SECRET: secret + "\n"}, clear=True):
            try:
                INPUTS.transport_admission(request, require_secret=True)
            except ValueError as error:
                rendered = "".join(traceback.format_exception(error))
                self.assertNotIn(secret, rendered)
                self.assertNotIn("SYNTHETIC-NONCREDENTIAL-SIGNATURE", rendered)
            else:
                self.fail("Whitespace-altered capability must refuse")

    def testOriginalActionsRouteStillRequiresItsOwnQualifiedAuthority(self):
        request = {"companionTransport": {"credentialAuthority": "ROOT_QUALIFIED_EXISTING_HANLIN_READ_ROUTE",
                                          "credentialSourceReference": {"offline": True}}}
        with mock.patch.dict(os.environ, {}, clear=True):
            with self.assertRaises(ValueError):
                INPUTS.transport_admission(request, require_secret=True)
        with mock.patch.dict(os.environ, {"PINKHA_COMPANION_ACTIONS_READ_TOKEN": "synthetic-token"}, clear=True):
            self.assertEqual(INPUTS.transport_admission(request, require_secret=True),
                             {"mode": "actions-token-v1", "existingOriginalActionsRoute": True})


if __name__ == "__main__":
    unittest.main()
