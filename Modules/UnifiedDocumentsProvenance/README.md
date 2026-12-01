# UnifiedDocumentsProvenance 0.1.0

Optional immutable provenance carrier over the original managed asset service.
The package depends on UnifiedDocumentsSDK 0.1.2 and original PinkhaAnyHost/
PinkhaAnyEngine local packages. It imports no editor UI or native runtime and
constructs no engine, account, session, index or persistence store.

## API and authority

    let carrier = try UnifiedAnnotationEnvelopeCarrier(
        service: originalManagedService, workspaceID: existingWorkspaceID,
        authority: originalAnnotationExchangeAuthority)
    let intent = try await carrier.prepareAttachment(
        to: originalUnifiedSnapshot, namespace: originalEnvelopeNamespace,
        annotationUUID: originalAnnotationUUID, originalEnvelope: untouchedEnvelope,
        operationID: originalLedgerOperationID, serverReadableConsent: consent)
    let immutable = try await carrier.attachOrReconcileOriginal(intent)
    let untouched = try await carrier.readOriginalEnvelope(immutable)

The mandatory authority implements UnifiedAnnotationCarrierAuthority using
the original Otzaria TorahAnnotationEnvelopeCodec, AnnotationExchangeLedger,
source witness, revision, destination account/Space and current consent.

admitAndRetainOriginalIntent must validate the original parser identity and
durably retain **all of intent.canonicalIntentBytes()** before returning.
recheckOriginalSourceAndConsent repeats current original source/consent checks
after exact native readback. Both return a non-Codable
UnifiedAnnotationParserWitness bound to namespace, annotation UUID, schema
version, original envelope digest and full intent digest. There is no permissive
default and a mismatched witness cannot dispatch a native write.

These callback values are trusted host results, not cryptographic proof or
authority imported from the envelope. The application must not manufacture them
from an imported hash or DTO. The public witness initializer exists so the
original app-internal parser/ledger can implement the public protocol.

prepareAttachment is read-only structural preparation, not a local source
witness. Unsupported original envelope versions cannot be labeled as admitted
source identity without the original parser; their bytes can still be retained
through the existing generic asset API without semantic claims.

## One native document, immutable bytes

The existing AnyManagedWorkspaceService.attachManagedAsset writes the original
envelope bytes to the same native document under its original CAS, caller-owned
operation UUID and protected asset journal. The original
ManagedDocumentsAdapter.readAsset authenticates the scope and checks the
native asset; the carrier additionally compares every returned byte.

A new explicit revision creates a new immutable asset. It does not update an
independent source index or choose a latest-by-name/time head. Every returned
carrier has authorityState equal to unselectedImmutableCarrier. The original
Annotation Exchange ledger must decide and persist the selected revision under
its own current source/revision/consent checks. Existing richBody inside an old
envelope is a historical payload, never a replacement for current shared native
editor blocks.

A carrier does not create canonicalRef mappings, activate a source, restore a
word selection, acknowledge a remote peer, delete old revisions or perform an
atomic document-body/source transaction. Native paragraph/title edits remain
separate operations. The SDK's original read-only/native event boundaries remain
unchanged.

## CAS, lost ACK and unadopted assets

Re-entry uses the identical complete intent, including original native CAS and
operation UUID. The borrowed original asset journal selects first dispatch or
native reconciliation. An attempted operation absent from native storage remains
unresolved. This package never changes the CAS, chooses a replacement operation
UUID, infers success from current bytes or creates another queue.

The original native asset contract captures the current authenticated runtime
binding through the borrowed service. It retains the original asset CAS and
journal identity across a new owner; it does not reuse an obsolete control token.

If source/consent admission fails after native readback,
sourceAuthorityRejected(carrier) retains the verified **unselected** handle.
The caller can review or reconcile the original ledger without activating or
deleting the asset. Any other uncertain storage outcome retains the original
intent for review; a lost ledger/journal cannot be reconstructed by selecting
the last listed asset.

The payload is bounded by the actual advertised asset limit and the original
4 MiB native maximum. Explicit server-readable content consent is required.
Only temporary selected bytes are written to a new private directory/file with
0700/0600 permissions before the original native asset reader consumes them.
No token, recovery phrase or key is serialized by this package.

## Verification boundary

All 6 focused component tests passed at source
94483ba958aab003724a68d997f48e89f4dd3759; iOS18 arm64-simulator library compilation
also passed with unchanged forced dependency pins. See EVIDENCE.md.
The tests use a transport/authority fixture for exact bytes,
mismatched parser witnesses, scope/capability/consent refusal, old-CAS lost-ACK
reconciliation, post-readback source revocation and changed readback. They do
not claim that PRO03's real parser/ledger callback is wired.

The unchanged original managed asset service was exercised by genuine SDK
hosted R12 on runtime d5279d963e2ae43d554956981fd7e484e19bdfe4, including a valid
PDF, exact bytes and reopening. The carrier adds no native route or binary, so
that accepted asset transport evidence is reused. PRO03 still owns actual
Annotation Exchange callback qualification and three-editor source roundtrips.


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
