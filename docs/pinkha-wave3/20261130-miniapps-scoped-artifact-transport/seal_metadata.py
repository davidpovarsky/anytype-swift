#!/usr/bin/env python3
"""Write source-proposal metadata only; never import candidate controls."""
from pathlib import Path
import hashlib
import json

ROOT = Path(__file__).resolve().parent
PREFIX = "Tools/PinkhaHostedMiniApps/"


def identity(raw):
    return {"bytes": len(raw), "sha256": hashlib.sha256(raw).hexdigest(),
            "gitBlob": hashlib.sha1(b"blob " + str(len(raw)).encode() + b"\0" + raw).hexdigest()}


def emit(name, value):
    raw = (json.dumps(value, ensure_ascii=False, indent=2) + "\n").encode()
    path = ROOT / name
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("xb") as stream:
        stream.write(raw)
    return identity(raw)


context = ROOT.parent / "receiver-application-prepared1/after" / PREFIX / "hosted_context.py"
context_raw = context.read_bytes()
assert identity(context_raw)["gitBlob"] == "8ab7123ccfa98f54357dfbe012b9bc427d8ac2bc"
destination = ROOT / "originals/hosted_context.py"
destination.parent.mkdir(parents=True, exist_ok=True)
with destination.open("xb") as stream:
    stream.write(context_raw)

static = json.loads((ROOT / "static-qualification.json").read_text())
assert static["status"] == "PASS_WHOLE_SOURCE_INVERSES_AND_SYNTAX_RUNTIME_NOT_RUN"
emit("interface-evidence.json", {
    "schema": "pinkha-single-artifact-capability-interface-evidence-v1",
    "status": "SOURCE_INTERFACE_ONLY_NO_CAPABILITY_ACQUIRED",
    "githubPrimaryDocumentation": {
        "url": "https://docs.github.com/en/rest/actions/artifacts?apiVersion=2022-11-28#download-an-artifact",
        "facts": ["The Actions artifact download API requires appropriate Actions read permission.",
                  "Its response redirects to a temporary download URL; the documented redirect URL lifetime is one minute."],
        "limit": "That lifetime is not assigned to the connector's separately hosted file capability. The actual signed se field governs the proposed route."},
    "purposeBuiltConnector": {
        "tool": "github.download_workflow_artifact",
        "requiredArguments": ["repo_full_name", "artifact_id"],
        "optionalArguments": ["file_name"],
        "metadataDescription": "Follows the GitHub artifact redirect and returns a reusable file reference for the ZIP bytes.",
        "invokedForThisProposal": False},
    "retainedSchemaObservationFromSDKCustodian": {
        "responseFields": ["artifact_id", "file_uri.download_url", "file_uri.file_id", "file_uri.mime_type", "file_uri.file_name"],
        "separateExpiryFieldObserved": False,
        "exactHostObserved": "sdmntprnortheu.oaiusercontent.com",
        "queryKeyNamesObserved": ["se", "sp", "sv", "sr", "scid", "skoid", "sktid", "skt", "ske", "sks", "skv", "sig"],
        "queryValuesReadByThisProposal": False,
        "readOnlyBlobScopeObservedAsValues": False,
        "futureRequiredValues": {"sp": "r", "sr": "b"}},
    "libraryBoundary": {
        "skill": "openai-library:library",
        "reference": "skill://plugin_connector_1p_1b8ff8edfc1481918b252c8277e23125/library/references/materialization.md",
        "decision": "No Library transfer is implemented. Its complete transfer object and prescribed helper must not be flattened into a custom URL downloader.",
        "operationsPerformed": 0},
    "existingSecretNamesReportedByRoot": ["NOTIFY_DEVICE_ID", "NOTIFY_DEVICE_TOKEN", "PINKHA_NATIVE_COMPILER_URL", "PINKHA_NATIVE_SOURCE_URL"],
    "existingSecretValuesRead": False,
    "existingSecretsRepurposed": False,
    "newSecretCreated": False,
    "newCapabilityOrArtifactDownload": False
})

emit("activation-contract.json", {
    "schema": "pinkha-hosted-single-artifact-capability-activation-v1",
    "ready": False,
    "owner": "Root",
    "selectedSourceProposalOnly": True,
    "receiverHandoff": "3e55725207ce7db9d36d54a3f305960f97ad90c8",
    "byteTransportMode": "scoped-connector-artifact-file-v1",
    "newSecret": {"name": "PINKHA_MINIAPPS_COMPANION_FILE_SECRET", "created": False,
        "purpose": "Only the exact signed read capability for one qualified Hanlin companion evidence ZIP.",
        "location": "A dedicated Actions secret on davidpovarsky/anytype-swift, passed only to the run step.",
        "publicInputOrRepositoryValueAllowed": False},
    "requiredFutureBindings": [
        "A genuine successful full Application App/UI producer with all original source/native/SDK/graph/module/copy/command/descriptor/product gates.",
        "A genuine built and exported companion, including its literal aggregate outcome and exact named control/runner/source lineage. A later UI failure must remain a failure.",
        "The complete original artifact metadata and run bodies, exact artifact ID/run/attempt/source/name/bytes/SHA and every ZIP member identity.",
        "One authenticated connector artifact-file response for that already-qualified artifact; retain its raw credential-bearing response privately and bind its exact bytes/SHA publicly.",
        "An actual single-blob read-only URL on the exact observed host. Bind its URL hash, object path hash, file ID/name/type, captured time and literal signed expiry.",
        "Root-approved creation of the new dedicated secret after an actual product exists, and a reviewed request with credentialDeploymentAuthorized=true.",
        "A live URL with at least the unchanged 1800-second input phase plus 300-second reserve remaining when both inspection and run admission occur.",
        "Exact named Application source followers and companion diagnostic source followers, if Root adopts them. This proposal grants no generic descendant admission."
    ],
    "actualAppProduct": None, "actualCompanionProduct": None, "actualGraph": None,
    "actualFileCapability": None, "actualDedicatedSecret": None,
    "exactHost": "sdmntprnortheu.oaiusercontent.com",
    "explicitLocalPolicy": {"maximumIssuedLifetimeSeconds": 86400, "minimumRemainingAtJobAdmissionSeconds": 2100,
        "maximumSingleDownloadSeconds": 900, "socketSeconds": 30, "chunkBytes": 1048576,
        "redirectsAllowed": False, "proxyUseAllowed": False, "authorizationHeaderUsed": False,
        "automaticRetryAllowed": False},
    "policyNotProviderGuarantee": "The 86400-second upper bound is a new refusal policy. No actual capability lifetime or available queue window is claimed.",
    "originalRoutesPreserved": ["actions-token-v1", "Original Scaleway route when its existing capacity and authority gates pass"],
    "separateLibraryRoute": "Not implemented; would require the prescribed complete-transfer helper and a separately reviewed binding.",
    "sourceFollowupsPending": {
        "application": "The sealed receiver remains exactly 31e2. Root may select a native_artifacts.py-only successor; its exact commit/tree and proof remain unbound here.",
        "companion": "The sealed receiver remains exactly 39a/active-bd26. The proposed diagnostic-only direct-4f sibling requires a separately reviewed named control/spec/runner/processDiagnosticDifference follower."
    }
})

emit("semantic-review.json", {
    "schema": "pinkha-hosted-scoped-transport-source-review-v1",
    "status": "SOURCE_COMPLETE_INACTIVE_RUNTIME_NOT_RUN",
    "operationalChanges": {"modified": 8, "added": 5, "activeWorkflowChanges": 0,
        "sourceMethodsChanged": ["hosted_inputs.download_artifact", "run_hosted_miniapps.inspect", "run_hosted_miniapps.run"],
        "newHelpers": ["capability_time", "capability_public", "capability_secret", "transport_admission", "download_capability_artifact"]},
    "reviews": [
        "The two-line companion branch occurs only after the original role/length/digest/repository/artifact/API-origin checks.",
        "The original Actions branch is byte-identical after removing those two added lines. No same-repository token is used for the new capability route.",
        "Exact authenticated origin and product admission remain independent of a valid byte capability. Original run/metadata bodies are retained and compared after materialization.",
        "The URL exists only in a dedicated private environment slot and downloader locals. Public request/receipt fields contain hashes, expiry, file identity and sanitized original-response metadata.",
        "Closed-schema URL validation pins HTTPS, exact host, exact URL and object-path fingerprints, no credentials/fragment/port, no traversal, read-only blob scope, actual signed expiry and bounded lifetime.",
        "One direct GET disables proxy use and redirects, sends no Authorization header, writes create-only with O_NOFOLLOW, enforces original byte/time/disk bounds and validates the whole original archive digest.",
        "Private admission/transfer exceptions are replaced with a constant message plus exception type and optional numeric HTTP status. Suppressed exception context is not printed into the outer original traceback.",
        "The private environment slot is removed before the transfer and in its finally path. Original safe_environment also excludes secret-suffixed variables; native journey children are created after artifact materialization.",
        "The complete ZIP/tar/member/path/case/source/custody/materializer/product checks, original child owner, account/ACK/CAS/cold-return methods, timeouts and cleanup are unchanged.",
        "Six existing profiles change only the whole identities of two controls. Three new Application capability profiles preserve complete methods/resources/data and remain ready=false with all actual references null.",
        "The separate inactive workflow template adds only the dedicated step-secret binding and explanatory comments. The original template is preserved whole and no registration or dispatch occurred."
    ],
    "verification": {"wholeModifiedPairs": static["wholeModifiedPairs"], "exactAdditions": static["exactAdditions"],
        "splices": static["splices"], "templateDerivationSplices": static["templateDerivationSplices"],
        "actualAST": 3, "candidateImports": 0, "newTestsAuthored": 6, "newTestsExecuted": 0},
    "remainingRisks": [
        "No current successful companion/App product is bound; transport cannot confer product acceptance.",
        "No actual capability scope values or expiry have been read by this lane. A returned scope/host/expiry that fails the strict schema refuses without fallback.",
        "Queue time may exhaust the capability lifetime; both inspection and run recheck, and transfer checks actual expiry. There is no automatic refresh or retry.",
        "The credential-bearing raw connector response is retained outside the public repository under Root custody; runtime receives only its qualified sanitized fingerprint.",
        "The six newly authored validation methods remain NOT_RUN. They do not exercise an actual HTTP transfer, archive, simulator, App or companion."
    ]
})

test_path = ROOT / "after" / PREFIX / "tests/test_scoped_artifact_capability.py"
inputs_path = ROOT / "after" / PREFIX / "hosted_inputs.py"
emit("validation-plan.json", {
    "schema": "pinkha-scoped-transport-six-new-pure-boundaries-v1", "ready": False,
    "status": "PREPARED_NOT_RUN", "owner": "Root", "methods": static["newPureTestMethods"],
    "exactSourceInputs": [
        {"path": PREFIX + "hosted_context.py", **identity(context_raw)},
        {"path": PREFIX + "hosted_inputs.py", **identity(inputs_path.read_bytes())},
        {"path": PREFIX + "tests/test_scoped_artifact_capability.py", **identity(test_path.read_bytes())}],
    "executionShape": "One finite same-process unittest execution with exact source hashes, no subprocess/fork/network permitted by owner audit hook.",
    "environment": {"PINKHA_TRANSPORT_SOURCE_ROOT": "An exact isolated source directory containing the two pinned input bodies", "PYTHONDONTWRITEBYTECODE": "1"},
    "entry": ["python3", "-B", "test_scoped_artifact_capability.py", "-v"],
    "proposedBounds": {"wallSeconds": 30, "cpuSeconds": 20, "addressSpaceBytes": 268435456,
        "fileBytes": 8388608, "openFiles": 64, "ownedBytes": 16777216},
    "prohibitions": ["No real capability or repository token", "No artifact download", "No network or child process", "No Darwin/Swift/simulator command", "No earlier accepted case replay"],
    "requiredOriginals": ["Exact owner/controller", "Whole source-before and after", "Full six-method stdout/stderr", "Literal result and any refusal", "Actual resource/closure receipt"],
    "existingASTIsSeparate": True, "realTransferOrProductAcceptanceClaimed": False
})

text = """# Inactive scoped companion artifact transport

This proposal extends the sealed Application receiver with one explicit byte-download authority: a read-only, expiring capability for one authenticated connector artifact file. It keeps original artifact/run/source/member/product qualification independent. The original Actions-token path and original Scaleway route remain available under their existing gates.

## Selected source

The operational delta is two Python controls, six control-identity profile followers, three new ready-false Application profiles, one separate inactive workflow template and six new pure test methods. The whole inverse covers eight modified paths and five additions. The original workflow template is preserved.

`hosted_inputs.py` adds a closed public qualification schema and a private URL parser, then selects the new downloader only for the exact companion role. The original downloader's repository, artifact ID, byte count, digest and GitHub API origin checks run first. All complete archive/member/custody and Application/companion validators remain unchanged afterward.

The private URL is supplied only through the new `PINKHA_MINIAPPS_COMPANION_FILE_SECRET` step secret. No secret exists or was created by this proposal. No native URL secret or general token is repurposed. The public request retains hashes, file identity, the actual signed expiry and a sanitized authenticated tool-response fingerprint. It never contains the URL or signature.

## Required future activation

Root must first qualify the actual App/UI and companion products and the complete original artifact inventory. The companion run observed at source 39a failed before building, so it cannot supply this input. Root must separately select any forthcoming named Application or companion control followers; this packet does not accept arbitrary descendants.

For the exact already-qualified companion archive, Root may obtain one authenticated GitHub connector file reference and retain the whole original response privately. Its observed host, URL and path hashes, file ID/name, artifact ID/source/run/attempt/size/hash, actual capture time and literal signed expiry must be bound. Only a read-only single-blob capability on the one observed host is eligible. The future secret deployment and workflow activation are separate Root-owned actions.

Inspection and run both require at least 2,100 seconds of actual remaining capability life, preserving the original 1,800-second input phase plus 300-second reserve. The new 86,400-second issued-lifetime ceiling is a refusal policy, not an observed provider guarantee. Queue expiration refuses without automatic refresh or retry. A transfer uses one direct GET with no proxy, redirect or Authorization header, at most 900 seconds within the original input deadline, and the original disk/size/hash fences.

## Library interface boundary

The implemented provider is the GitHub connector artifact-file reference. The Library skill requires its complete materialization object and prescribed helper; this proposal does not flatten a Library transfer into a custom download. No Library file, sharing, materialization, capability or credential operation was performed.

## Evidence and limits

Three actual AST parses and the complete forward/reverse source/data inverse pass. Six new pure boundary methods are authored but NOT_RUN; the separate plan pins all three inputs and permits only a bounded isolated execution. No HTTP transfer, existing journey, simulator, Swift/native build, secret deployment, workflow registration, dispatch, ref write or product acceptance occurred.

Primary endpoint documentation: https://docs.github.com/en/rest/actions/artifacts?apiVersion=2022-11-28#download-an-artifact . The GitHub API's short redirect lifetime is distinct from the connector file capability's actual signed expiry. Interface facts and activation dependencies are recorded separately in `interface-evidence.json` and `activation-contract.json`.
"""
with (ROOT / "INTERFACE_AND_ACTIVATION.md").open("x") as stream:
    stream.write(text)

names = []
for folder in ("before", "after", "originals"):
    names.extend(p.relative_to(ROOT).as_posix() for p in (ROOT / folder).rglob("*") if p.is_file())
names += ["source-baselines.json", "full-source-inverse.json", "changed-declarations.json",
          "selected-tree-elements.json", "static-qualification.json", "interface-evidence.json",
          "activation-contract.json", "semantic-review.json", "validation-plan.json", "INTERFACE_AND_ACTIVATION.md",
          "qualify_source.py", "compose_transport.py", "new_transport_functions.py.fragment", "seal_metadata.py"]
assert len(names) == len(set(names))
rows = [{"path": name, "mode": "100644", **identity((ROOT / name).read_bytes())} for name in sorted(names)]
index = {"schema": "pinkha-scoped-artifact-transport-source-index-v1", "repository": "davidpovarsky/anytype-swift",
         "receiverHandoffGit": "3e55725207ce7db9d36d54a3f305960f97ad90c8",
         "fileCount": len(rows), "totalBytes": sum(row["bytes"] for row in rows), "rows": rows}
index_pin = emit("source-index.json", index)
print(json.dumps({"status": "SOURCE_PACKET_METADATA_CREATED", "index": index_pin,
                  "payloads": len(rows), "bytes": index["totalBytes"]}))
