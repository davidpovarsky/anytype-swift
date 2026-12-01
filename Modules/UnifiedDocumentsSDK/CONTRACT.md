# Unified Documents SDK — contract 0.1.0

Owner: PRO-02. Consumers: Notebook (PRO-01), Pinkha/Anytype and Otzaria (PRO-03).
Base: anytype-swift c94c5db54b8582e91c681d555d23ba899fbb2921.

This package is a native service adapter. The existing Any/Anytype native store,
signed history, ACL, current-writer admission, runtime and session remain authoritative.
It does not create a document database, Go engine, account, session or credential.

## Package and ownership

Swift package/product/module: `Modules/UnifiedDocumentsSDK` / `UnifiedDocumentsSDK`.
Swift 6; iOS 18+ and macOS 14+. Dependencies are the existing PinkhaAnyHost,
PinkhaAnyEngine and PinkhaAnyIntegration packages. No full Pinkha UI or binary runtime.
Hosts attach an existing `AnyManagedWorkspaceService` to
`ManagedDocumentsAdapter(service:workspaceID:)`.
The host supplies its stable workspace mapping; the SDK does not invent a workspace
UUID or equate workspaces belonging to different accounts or Spaces.
The adapter borrows the existing service and never closes its runtime/session.

## Identity and reads

`UnifiedDocumentScope`: accountID, workspaceID, spaceID.
`UnifiedDocumentReference`: schemaVersion, scope, logicalID (UUID), nativeObjectID.
The signed managed v2 native root is the authority for the logical ID. A caller's
reference is a comparison input, never authentication. A native object lacking
that identity requires explicit migration; it does not acquire a guessed ID.

`resolve(nativeObjectID:)` reads that signed identity through the captured account run.
`read(_:)` returns `UnifiedDocumentSnapshot` containing the reference, native CAS
version, native block snapshot, original owner-returned JSON bytes and complete
native object metadata. Reads bracket object metadata and block queries with native
version reads. Generation/run values belong to the current owner, not persisted credentials.

Native response bytes are retained exactly as delivered by the existing owner.
The owner currently decodes/re-encodes AnyJSON; these bytes are not asserted to be
the original HTTP wire spelling. No edit serializes or replaces unknown native JSON.
All unsupported blocks, styles, metadata, relations and opaque data stay in native storage.

## Writes, conflicts and acknowledgement

`create(_:)` takes `UnifiedDocumentCreationIntent` with one stable logical UUID,
title and initial paragraph. The original native creation journal and native
creation protocol v2 provide replay/status/resume. The same intent must keep the same UUID.

`prepareTextEdit(in:blockID:text:operationID:)` creates an immutable field-specific
intent. `apply(_:)` writes only the existing supported block's text with the captured
native version/run. Native rejection is a conflict; there is no unconditional retry.
Unknown blocks/subtrees are read/preserve only; there is no whole-document Markdown rewrite.

Acknowledgements distinguish historical creation, native accepted (current state
unverified), native accepted plus exact current readback, and explicit remote-peer
observation. A successful local call or matching text is never remote convergence.
A lost reply is unresolved until the original operation has authoritative evidence.
A current matching value alone does not prove that this writer's operation committed.

## Formats and payloads

Native blocks and Markdown are native read projections. Text-bearing existing
paragraph/heading/list/checklist/quote/code/table fields may be edited where the
current native contract supports them. A single-paragraph AsciiDoc source is
preserved as exact source text; this does not assert rich AsciiDoc block conversion.

`UnifiedOpaquePayload` carries a contract identifier, schema version and exact bytes.
Hanlin MiniApps payloads retain their original Hanlin contract and bytes.
Otzaria carries its existing TorahAnnotationEnvelope and source locator bytes.
Neither payload is converted into lossy plain text or silently rewritten.

`UnifiedTorahSourceAnchor` refers to namespace + annotationUUID (ckRecordId),
and original backendLocator/TextLocator/annotation envelope payloads.
SQLite Annotation.id is not a cross-device identity. bkId/contentId, range and
rangeDiacritics, page/part/context remain in the original typed envelope.
canonicalRef is optional and only supplied by a proven existing mapping; no
legacyLine-to-Sefaria inference is performed. Native semantic marker IDs and
UTF-16 capture ranges remain distinct from this source locator.
Annotation versus document classification is preserved; opening another editor
does not promote a note to a document.

## Assets

`assets(in:after:)`, `attachAsset(to:...)`, `readAsset(_:in:)` delegate to
AnyManagedWorkspaceService. Existing account/Space/object/run, consent, CAS,
journal, hash and length checks remain active. Current size bound: 4 MiB.
PDF/image/file MIME is retained; no binary asset is converted into text.

## Offline and change events

`UnifiedDocumentOfflineQueue` uses the existing protected
AnyStructuralIntentJournal through `AnyManagedDocumentOutbox`, retaining complete
operation input and original snapshot before dispatch. It is an operation journal,
not a second document store. One unresolved operation per document is enforced.
Reconnect only dispatches never-attempted entries under a newly validated matching
account/Space. Attempted/unknown entries are retained for authoritative reconciliation.
No run token or authorization secret is serialized.

Local SDK change notifications are scoped observations for active-editor refresh.
They do not imply server-wide push or peer delivery. Optional event providers must
declare origin, reference, revision and observed acknowledgement strength.
Native live-event support is advertised only when a real provider is attached.

## Capabilities and planned lifecycle

`capabilities()` returns the exact implemented operation/format support and limits.
The first adapter supports resolve/read/list/create/creation status+explicit resume,
existing text-field CAS edits, opaque preservation and managed assets.
Delete/restore/history/search/tag editing/structural rich editing and automatic
uncertain-write reconciliation remain explicitly unsupported until their native
providers are supplied. Unsupported calls throw typed errors before side effects.
These are interim gaps, not completion of the three-application acceptance task.

The core protocol includes separate lifecycle/query/history and event boundaries.
PRO-02's native owner is adding the real managed lifecycle endpoints separately.
PRO-01 and PRO-03 consume versioned SDK commits; no consumer files are modified here.

## Required new acceptance

Only new SDK boundaries are rerun here: signed logical identity/scoping,
unknown-field and exact Unicode preservation, conditional patch/readback,
conflict/uncertain receipt separation, provider capability reporting,
journal restart/replay and revoke/foreign-owner refusal.
The accepted 49 Notebook tests and prior native/network/assets receipts remain
source-bound and are not rerun without changed relevant inputs.
PRO-03 owns final mounted three-application acceptance and all release integration.
