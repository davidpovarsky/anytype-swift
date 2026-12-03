# PRO-02 provenance carrier handoff — additive 0.1.0

Status: source94483ba958aab003724a68d997f48e89f4dd3759 passed all 6 new focused
component tests and iOS18 arm64-simulator library compilation. SDK0.1.2 genuine
hosted R12 passed on native d527. This does not claim semantic navigation,
current-source authority, live Annotation Exchange wiring or three-app acceptance.
See EVIDENCE.md for immutable source, logs and the retained first fixture failure.

## Package and exact public API

New optional path/product/module: Modules/UnifiedDocumentsProvenance.
Dependencies: existing UnifiedDocumentsSDK, PinkhaAnyHost, PinkhaAnyEngine.
No full Pinkha UI, native binary, new engine, new session or new database.

- UnifiedAnnotationEnvelopeCarrier.init(service:workspaceID:authority:)
- prepareAttachment(to:namespace:annotationUUID:originalEnvelope:operationID:serverReadableConsent:)
  async throws -> UnifiedAnnotationCarrierIntent
- attachOrReconcileOriginal(_ intent:) async throws -> UnifiedImmutableAnnotationCarrier
- readOriginalEnvelope(_ carrier:) async throws -> UnifiedOpaquePayload

The immutable Codable intent keeps the original UnifiedDocumentReference,
original native CAS, operation UUID, original namespace/annotation UUID, exact
original envelope Data/contract/version and explicit server-readable consent.
Reconciliation keeps that entire intent; it never chooses a new UUID/CAS.

The original managed asset API stores the exact original envelope bytes as an
immutable asset of the same native document. Each explicit provenance revision
has its original caller-owned operation UUID. The carrier returns the original
AnyManagedAssetReference plus the exact readback digest. Its authorityState is
unselectedImmutableCarrier: it does not select a current source or create a
second index. Updates preserve prior immutable carriers and require the existing
host ledger to decide and persist the active revision under its own CAS.

## Mandatory original provider/ledger callback

public protocol UnifiedAnnotationCarrierAuthority: Sendable {
    func admitAndRetainOriginalIntent(_ intent: UnifiedAnnotationCarrierIntent)
        async throws -> UnifiedAnnotationParserWitness
    func recheckOriginalSourceAndConsent(_ intent: UnifiedAnnotationCarrierIntent)
        async throws -> UnifiedAnnotationParserWitness
}

Both callbacks are required; there is no permissive default. The first must:

1. Decode through the ORIGINAL TorahAnnotationEnvelopeCodec. Require supported
   identity and compare namespace, annotationUUID and version with the exact
   original envelope bytes. Do not reconstruct the envelope from its projection.
2. Use the ORIGINAL AnnotationExchangeLedger captureSource/currentVersion,
   expected source witness/revision, destination account/Space and live consent.
   The imported envelope or its digest is not a local source witness.
3. Durably retain the complete unchanged intent in the existing owned ledger/
   outbox boundary before returning. The original asset journal retains identity/
   fingerprints, not all source bytes/CAS needed to reconstruct a lost intent.
4. Return a non-Codable parser witness containing original namespace/UUID/schema
   and SHA-256 of the exact envelope and canonical full intent. The carrier checks
   all fields, so a witness for another payload/scope/operation is rejected.

The second callback repeats original source/consent checks after exact native
readback. Failure must leave the asset unselected; the carrier may exist as an
unadopted immutable revision. It never silently becomes current-source authority.

PRO03 supplies these callbacks using app-internal original types. PRO02 does not
edit the Annotation Exchange ledger or mint a replacement local witness.

## Original source mapping

At Maktabah 8c07d5ba6cb4a36e8c8c0ed0d056c41b10e5fcc0:

- Source/ChavrusaText/Annotations/Exchange/TorahAnnotationEnvelope.swift
- Source/ChavrusaText/Annotations/Exchange/AnnotationExchangeIdentity.swift
- Source/ChavrusaText/Annotations/Exchange/AnnotationExchangeLedger.swift
- Source/ChavrusaText/Annotations/UnifiedDocuments/OtzariaSourceAnchorBridge.swift
- Source/ChavrusaText/Annotations/UnifiedDocuments/OtzariaSourceAnchorNavigation.swift

Use the original AnnotationExchangeIdentity UUID resolution, including explicitly
registered legacy aliases; SQLite Annotation.id is never shared identity.
Retain original typed SQLite source cells: bkId/contentId, startIndex/length,
startIndexDiac/lengthDiac, exact context UTF-8, page/part/tags/unknown columns and
raw backendLocator TextLocator bytes. Never synthesize a canonicalRef or first
line. The original snapshotSHA256 is an annotation-row witness, not a current
provider text/catalog revision. Unsupported future envelope versions remain
opaque; without an admitted original parser witness this carrier cannot claim
their source identity. Generic original asset preservation remains available.

Original source navigation requires OtzariaSourceAnchorBridge.match against a
fresh admitted ActionSourceTextSegment and the original native rights path.
The existing V2 URL reaches section/segment; it does not encode the selected
word range. The original reader must restore the validated UTF-16 selection.

## Recovery and orphan constraints

The borrowed original AnyManagedWorkspaceService.attachManagedAsset uses the
existing protected creation journal and idempotent native asset lane.
After an uncertain attempt, only the identical retained intent is acceptable.
A missing native receipt remains unresolved; no current-text/byte equality or
new operation ID authorizes a replay. A lost original ledger/journal cannot be
repaired by guessing a filename or selecting the last listed asset.

The attachment is historical immutable storage. No latest-by-name/time selection,
automatic ledger ACK, source activation, remote-peer convergence, deletion of
old carriers or navigation authorization is performed. PRO03 must define the
existing ledger's explicit current-carrier selection/revocation integration.

## Existing original relation and Hanlin boundaries

Native graph reads: AnyNativeComputedRelationStore.read(binding:objectID:lease:)
uses AnyNativeObjectLinks.links/backlinks and complete native scope checks.
It cannot mutate a computed relation or turn backlinks into a writable property.

Canonical Torah writes: AnyTorahAssociationRepository.prepareMutation/commitPrepared
with AnyGuardedTorahOperationStore and AnyHTTPTorahTargetAccess; the full original
AnyTorahPreparedMutation freezes predecessors/payload. The existing host session
owns commit-time authorization. A host may supply an ORIGINAL provider item/
canonical reference; this carrier never invents that mapping from Otzaria IDs.

Hanlin: optional products PinkhaHanlinCore and PinkhaAnyHanlin in
Modules/PinkhaAnyHanlin. AnyHanlinHost(native:documents:owner:conversationID:creation:)
borrows the original session, router, invocation IDs, consent, presentation owner
and protected write journals. The package currently targets iOS 27/macOS 26;
UnifiedDocumentsSDK targets iOS 18/macOS 14, so it must remain optional.
Preserved opaque Hanlin bytes do not advertise managed MiniApps execution.


## Current permission and peer-token boundaries

Runtime capability bits describe native features, not a current user's write
or read grant. The accepted d527 managed logical-identity primitive requires
CheckManagedCreationWriter. UnifiedDocumentsSDK 0.1.2 resolve/read/list and
reference-bound asset paths require that identity proof. Reader-only Space
members are therefore not qualified for the unified adapter even where older
native body routes can read. No fallback identity, writer-guard relaxation or
reader-only acceptance is claimed.

Native historical receipt JSON and opaque snapshots are owner-local observations.
Native _addSeq can differ across peers for the same signed change. Stable commit
proof uses the native change CID plus original intent fingerprint, not full
receipt JSON equality. Never transfer a local editor/property CAS or _addSeq as
a current write token on another peer. Exact native asset/envelope content SHA
still binds actual byte content; a carrier's intent digest binds one immutable
original plan and is not a global current-document snapshot hash.
