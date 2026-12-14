# Unified Documents SDK — contract 0.1.4

Owner: PRO-02. Consumers: Notebook (PRO-01), Pinkha/Anytype and Otzaria (PRO-03).
Base: anytype-swift c94c5db54b8582e91c681d555d23ba899fbb2921.

This package is a native service adapter. The existing Any/Anytype native store,
signed history, ACL, current-writer admission, runtime and session remain authoritative.
It does not create a document database, Go engine, account, session or credential.

## Typed complete reads in 0.1.4

The additive `readNativeRichDocument(_:epochCID:)` reads through the already
selected original owner without a writable Store or structural journal. It
requires the separate read capability, signed document identity, current
managed-object read permission and native account/run throughout delivery.
The typed `requireSameWindow(AnyStructuralRichReadObservation)` overload also
compares the original complete style rows when staging an export.

`nativeRichReadCapabilities(_:)` discovers the separate original native
`pinkha-structural-editor-complete-rich-read-v1` service. `Store.readRich()` returns
the unchanged complete quote-aware window plus `pinkha-structural-rich-style-v1`
styles, exactly joined by block order, native ID, type and canonical hash.
The original complete reader and paragraph-style grammar remain unchanged.
Unsupported styles are unavailable as a whole; their canonical bytes are retained.
No default style, block identity or display/raw offset is invented.

After a rich commit/status, a host calls `readRich` in the same original owner
scope and `requireSameWindow(observation.current)` before evaluating exact
operation-specific readback. A raced read must retain the original receipt and
unresolved state, without a saved callback. This check alone does not prove remote
delivery or replace native signed outcome verification. The protected journal,
native engine and application session remain shared. Writable rich admission requires both
the explicit read declaration and the independently qualified write capabilities.

The separate DEBUG rich fixture SPI is compiled only with the explicit rich
acceptance option and exact rich native artifact selector. It permits original
read and the five closed rich operations; the original keyboard/bootstrap SPI
stays separate. All production native qualification/activation flags remain false
pending actual Apple/original UI acceptance. See `Contracts/complete-rich-read-v1.json`.

## Additive original rich operations in 0.1.3

`nativeRichCapabilities(_:)` discovers the explicit
`pinkha-structural-editor-complete-rich-v1` interface.
`withNativeRichDocument(_:journal:_:)` borrows the existing scoped native Store
and the caller's existing protected journal after signed identity, structural
mode and current capability admission. The Store exposes `prepareRich`,
`commitRich`, `richStatus` and retained rich-input inspection. No new engine,
session, store or outbox is constructed. Existing 0.1.2 methods and reference
schema 1 retain their behavior. See [RICH-EDITOR-CONTRACT.md](RICH-EDITOR-CONTRACT.md)
for the five closed operations, exact raw-source UTF-16 coordinates, limitations
and separate runtime qualification. Current native rich activation remains false.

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

Acknowledgements distinguish historical creation, signed historical mutation, native accepted (current state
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

Payload contract identifiers and source-anchor namespaces are opaque identity.
Their equality compares the original UTF-8 bytes without Unicode or case
normalization, including after Codable round trips. Payload schema versions and
bytes, the annotation UUID, and envelope/locator identities remain part of
equality. The optional proven canonical-reference text retains its existing
String value semantics; it does not replace the original source identity.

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
Fresh attachment insertion through this existing route refuses a document that
already has structural controls. Structural attachment editing is not advertised
by rich-v1; it requires a later original native operation.

## Offline and change events

`ManagedDocumentsOfflineQueue` uses the existing protected
AnyStructuralIntentJournal through `AnyManagedDocumentOutbox`, retaining complete
operation input and original snapshot before dispatch. It is an operation journal,
not a second document store. One unresolved operation per document is enforced.
Reconnect only dispatches never-attempted entries under a newly validated matching
account/Space. Attempted/unknown entries are retained for authoritative reconciliation.
No authorization token or credential is serialized. The original non-secret
CAS run timestamp is retained inside the first native mutation request for exact
reconciliation after restart. The encoded intention bound is 384 KiB; larger
requests fail explicitly rather than dropping fields.

Local SDK change notifications are scoped observations for active-editor refresh.
They do not imply server-wide push or peer delivery. Optional event providers must
declare origin, reference, revision and observed acknowledgement strength.
Native live-event support is advertised only when a real provider is attached.

## Native lifecycle, query, history and events

Native capability `unifiedManagedMutations: 1` enables versioned operation UUIDs,
signed-history reconciliation, field-specific metadata/title/tags and native bin
trash/restore. Metadata captures the full original property `_ver` and positive
`_applySeq`; it never uses a newly read token to overwrite a stale intent.
The current receipt contract is `unified-managed-mutation-v1`. Reconcile sends the
original input with `reconcileOnly: true`; missing evidence stays unresolved.

Native workspace query covers title/description, exact tags and active/trash/all
states. Continuations bind exact query bytes and current account/workspace/Space
owner generation. Signed history and historical projections remain opaque native
data, with their historical versions separate from live editor CAS.

The native properties and text datasets are separate mutation operations. An
atomic title+source save is not advertised. Consumers must expose partial outcomes
or save explicit fields separately; see INTEGRATION.md.

`localChanges()` publishes only adapter observations. `watch(references:)`
(the Swift call is `watch(_:pollingInterval:)`) is bounded opt-in original-native
polling: max eight references, 250 ms–60 s interval, cancellation and failure on
old owner/ACL. It has its own `nativePollingEvents` capability. A real attached
event provider alone enables `nativeChangeEvents`. Neither mechanism fabricates
remote-peer ACK or sync completion. Observation revision is only a refresh token.

## Capability discovery

`capabilities()` exposes implemented/observed native operations and limits.
Existing engine versions retain text PATCH/creation behavior. Native extensions
are selected only when advertised and confirmed by the bound capability endpoint.
Assets require the actual `managedDocumentAssets: 1` bit; older unadvertised
binaries are not inferred to support it. The attached queue's own
`capabilities(using:)` adds `durableOfflineQueue`.

Unsupported structural object rewrites remain explicit. There is no full-text
body search, full rich AsciiDoc conversion, or automatic legacy uncertain-PATCH
replay. These limits do not claim full three-application acceptance.

## Required new acceptance

Only new SDK boundaries are rerun here: signed logical identity/scoping,
unknown-field and exact Unicode preservation, conditional patch/readback,
conflict/uncertain receipt separation, provider capability reporting,
journal restart/replay and revoke/foreign-owner refusal.
The accepted 49 Notebook tests and prior native/network/assets receipts remain
source-bound and are not rerun without changed relevant inputs.
PRO-03 owns final mounted three-application acceptance and all release integration.
