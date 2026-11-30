#!/usr/bin/env python3
"""Author source-review metadata from frozen whole files; never import candidates."""
from pathlib import Path
import hashlib
import json

ROOT = Path(__file__).resolve().parent


def pin(path):
    raw = (ROOT / path).read_bytes()
    return {"path": path, "bytes": len(raw), "sha256": hashlib.sha256(raw).hexdigest(),
            "gitBlob": hashlib.sha1(b"blob " + str(len(raw)).encode() + b"\0" + raw).hexdigest()}


def write(name, body):
    (ROOT / name).write_text(json.dumps(body, ensure_ascii=False, indent=2) + "\n")


def main():
    static = json.loads((ROOT / "static-qualification.json").read_text())
    changes = json.loads((ROOT / "changed-declarations.json").read_text())
    profiles = []
    for path in sorted((ROOT / "after/Tools/PinkhaHostedMiniApps/profiles").glob("*.application-v1.ready-false.json")):
        value = json.loads(path.read_text())
        assert value["ready"] is False and value["productContract"]["ready"] is False
        profiles.append({"source": pin(path.relative_to(ROOT).as_posix()), "profile": value["profile"],
            "methods": value["productContract"]["methods"], "resources": value["resources"],
            "appSource": value["appSource"], "artifactReferencesBound": False,
            "applicationSDK": value["productContract"]["sdk"]["applicationRevision"],
            "physicalControlCount": len(value["controlFiles"])})
    source_contract = pin("original-producer/application-source.31e2.original.json")
    write("current-source-followup.json", {
        "schema": "pinkha-application-receiver-exact-source-followup-v1",
        "sourceBasis": "d717abdddce3f5e05b04d305d57a1934d99eb2a4",
        "rootReportedCurrentCommit": "402bec6cc773626bce0769fd584b5bcbcee2070b",
        "rootReportedCurrentTree": "2fd26427f32fe9ba1d59bcfe2b9d73c9005e9d94",
        "rootReportedDelta": "Three operational JSON followers plus 61 normal evidence paths; full producer and journey source bodies unchanged",
        "independentWholePrimaryRead": {"repository": "davidpovarsky/anytype-swift",
            "repositoryPath": "Tools/Hanlin/application-source.json", "identity": source_contract},
        "actualApplicationSourceContractMustMatchBoundSpecification": True,
        "preparedProfileApplicationRevision": "31e2b2e15ed7498cf9555235290abed8d5cb616f",
        "thinCompatibilityFollower": pin("original-companion/source-compatibility-installer-follower.original.json"),
        "producerCaller": pin("original-producer/build_application.py"),
        "producerHelper": pin("original-producer/application_inputs.py"),
        "currentJourneyPrimaryRows": static["currentJourneyPrimaryRows"],
        "journeyRowsIndependentlyReadAt": "d717abdddce3f5e05b04d305d57a1934d99eb2a4",
        "laterJourneyEqualityAuthority": "ROOT_REPORTED_NONOVERLAPPING_PUBLICATION; not another complete tree retrieval",
        "existingPreparedSourceInversesRegeneratedForParentAdvance": False,
        "actualApplicationGraph": None, "actualApplicationProduct": None,
        "actualCompanionProduct": None, "sourceOrProductAcceptanceFromContractReady": False})
    write("semantic-review.json", {
        "schema": "pinkha-hosted-application-receiver-author-semantic-review-v1",
        "status": "SOURCE_IMPLEMENTATION_COMPLETE_STATIC_PROOFS_CLOSED_RUNTIME_NOT_RUN",
        "reviewKind": "AUTHOR_SOURCE_REVIEW; Root retains independent publication and execution decision",
        "baselinePreparedIndexGit": "66525b0c9e49d3df1a28b63d2b3e3ac69e757633",
        "selectedOperationalPaths": 15, "wholeModifiedPairs": 9, "addedFiles": 6,
        "actualStaticResult": pin("static-qualification.json"),
        "actualSelectorDerivationResult": pin("companion-selection.complete-derivation.json"),
        "wholeSourceInverse": pin("whole-source-data-inverse.json"),
        "changedDeclarations": pin("changed-declarations.json"),
        "originalWholeDeclarationsPreserved": [
            {"path": row["path"], "count": len(row["unchangedWholeDeclarations"]),
             "modified": row["changed"], "added": row["added"]}
            for row in changes["files"]],
        "semantics": {
            "legacy": "Explicit packages-v1 and current-five paths retained; legacy profile changes are identity followers only",
            "application": "Full producer7106/helperd82f; five literal original-owned installer/check records plus unchanged outer command checks",
            "stageCustody": "Six distinct physical copied originals; live paths are equality metadata only; unique-member rules remain whole",
            "graph": "Actual complete approved remote/local graph, genuine full resolver, complete clean checkout commands and all three stage proofs mandatory",
            "source": "Actual compiled source witnesses and all29 module roots; only genuine resolved-lock source delta; full effective snapshots equal",
            "nativeAndCompiler": "Original current native/generated Swift, bridge follower, full compiler/FileLists and Products/descriptor/signature/ABI gates unchanged",
            "companion": "Exact 39a controls and 031b-to-bd26 one-boolean source binding; all original source histories retained",
            "focusedFive": "Original003c run46390710577, wholeZIP/57members/384source/sixpins/runtime/closure; current tests0 and focused resolver0",
            "pairedFailure": "Actual Mini build/export required; later paired UI failure stays literal and cannot be promoted",
            "compatibility": "Exact664373 plus77e; actual18 Application rows, actual16 paired rows and two explicitly primary-source-only rows",
            "sourceMembership": "Actual selected installation sourcePaths and full inventory are mandatory; static13/82 membership alone cannot admit a product",
            "transport": "No cross-repository credential or actual companion download is inferred; existing fallback preserved",
            "journeys": "Original8 mounted, separate5 Heart file/isolation and separate2 Any file/account; fresh independent fixture state, unchanged original timeouts",
            "authentication": "Any cold callback remains pending through genuine manual saved-account/Space reopening; no early ACK or automatic account selection"},
        "knownLimits": [
            "Actual Application full graph and successful App/UI products are unbound",
            "Actual companion artifact and physical original-member inventory are unbound",
            "Current source/runtime/toolchain/29-module and compiler custody must be bound from those actual products",
            "Cross-repository Actions-read transport has no established credential authority",
            "Real product/simulator/result allocations and execution window are unbound",
            "New admission functions have not been imported or functionally executed; existing prior pure-test receipts do not cover these changed definitions",
            "The static compatibility proof grants neither globalSDK/ABI equality nor localLLM/AgentSession/runtime acceptance"],
        "candidateImports": 0, "functionalTests": 0, "originalJourneysExecuted": 0,
        "hostActions": 0, "artifactDownloads": 0, "builds": 0, "refsChanged": 0,
        "profiles": profiles})
    write("activation-prerequisites.json", {
        "schema": "pinkha-hosted-application-receiver-activation-prerequisites-v1",
        "ready": False, "activationOwner": "Root", "sourceProposalOnly": True,
        "sourceContractObserved": source_contract,
        "requiredBeforeActivation": [
            {"gate": "Qualified full Application App and UI products", "bound": False,
             "authority": "Exact7106/d82f full producer, never resolution-only workflow"},
            {"gate": "Actual complete remote/local graph and generated lock", "bound": False,
             "authority": "Actual specification, original full Xcode resolver and three six-copy stage joins"},
            {"gate": "Exact current compiled checkout,29modules,64native10UI and whole source witnesses", "bound": False},
            {"gate": "Genuine companion build/export and all original artifact members", "bound": False,
             "authority": "Exact39a/bd26, original exporter and reused003c focused receipt; ownerSDK custody only"},
            {"gate": "Actual18/16/2 source compatibility joins", "bound": False,
             "authority": "Exact664373/77e and complete physical product receipts; d99 static membership is supplemental"},
            {"gate": "Authorized cross-repository Actions-read transport", "bound": False,
             "sameRepositoryTokenFallbackAllowed": False, "nativeURLRepurposingAllowed": False},
            {"gate": "Actual installed toolchain/runtime and allocation measurements", "bound": False,
             "limitsMayBeLoweredToFit": False},
            {"gate": "Exact explicit fresh-device journey profile and execution window", "bound": False,
             "mountedEightScopeUnchanged": True, "freshFileIsolationIsSeparate": True}],
        "runtimeProfileDefinitions": profiles,
        "originalScalewayFallbackPreserved": True,
        "newProductRuntimeOrExternalOtzariaCredit": False})
    print(json.dumps({"metadata": [pin(name) for name in
          ("current-source-followup.json", "semantic-review.json", "activation-prerequisites.json")]}))


if __name__ == "__main__":
    main()
