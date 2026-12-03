# Unified Documents SDK — contract 0.1.6

Owner: PRO-02. Consumers: Notebook (PRO-01), Pinkha/Anytype and Otzaria (PRO-03).
Base: anytype-swift c94c5db54b8582e91c681d555d23ba899fbb2921.

This package is a native service adapter. The existing Any/Anytype native store,
signed history, ACL, current-writer admission, runtime and session remain authoritative.
It does not create a document database, Go engine, account, session or credential.

## Current 0.1.6 surface and qualification

`UnifiedDocumentsContract.version` is `"0.1.6"`; the document reference schema
remains version 1. `Package.swift` retains the same package/product/module and
three local dependencies listed below. It declares no separate package version.
The Base commit above records the original contract foundation. The code baseline
for this documentation update is `5a499a0e653172cad326719190f6037acc604c06`.

### Structural assets added in 0.1.5

The independent `nativeStructuralAssetReadCapabilities`,
`nativeStructuralAssetAppendCapabilities` and
`nativeStructuralAssetReferenceCapabilities` describe three distinct services.
`readNativeStructuralAssetReferences(_:epochCID:)` borrows the existing workspace
owner and bound client, checks the signed reference, current account/run/ACL and
supplied genuine epoch, and joins the original complete window. It requires the
exact native read contract/service and can be used with mutation flags false.
It creates neither a writable Store nor a structural journal. Content retrieval
continues through `readAsset(_:in:)` and the original native content checks.

`withNativeStructuralAssets` borrows the original document Store and protected
journal under the existing writer gates. An asset append and a block reference
are separate operations with separate IDs, native records and acknowledgements.
A stored append alone is not a saved reference. The already-read file bytes,
immutable input and pending phase are retained in the same protected chain.
Explicit prepare resume first attempts status, then replays the same retained
input and bytes; a native error never becomes proof that no reservation exists.

The original journal's 1 MiB row, 32 MiB total and 64-observation bounds remain.
Reservation accounting includes its own metadata and every complete serialized
row needed for the operation. The original 4 MiB asset upload bound does not
promise that every such upload fits the journal. Capacity refusal preserves the
local draft; uncertain reservations do not expire with elapsed time. Unexpected
oversized acknowledgements preserve pending input and the original poison and
uncertainty behavior. See [STRUCTURAL-ASSETS-V1.md](STRUCTURAL-ASSETS-V1.md).
The historical Assets section below describes the earlier attachment route;
these separately versioned structural operations do not change that route.

### Table source and relation values added in 0.1.6

`withNativeTableSource(_:journal:_:)` binds
`pinkha-complete-table-source-v1`: exact raw-source replacement of one existing
original ANY Markdown table block. The original native parser, complete window,
whole captured row guard and future fold remain authoritative. This surface does
not expose Heart table cells or row/column topology.

`withNativeRelationValues(_:journal:_:)` binds
`pinkha-structural-relation-value-v1`: replacement of one current synced relation
property's ordered value array. The original property definition, owner locks,
current signed admission and explicit application policy remain authoritative.
The operation does not edit definitions, verify target liveness or provide an
atomic cross-object transaction. A native-confirmed dynamic definition may retain
its actual `Items=null`; Swift does not invent Items or a caller authority flag.

The independent `readNativeStructuralWindow(_:epochCID:)`,
`readNativeStructuralProperties(_:policy:catalog:)` and
`readNativeStructuralPropertyCatalog(_:policy:)` use the original readers and
workspace owner with all writer flags false. They retain complete snapshots,
including opaque and orphan values, and repeat current lifetime/account/run/ACL
checks before delivery. A genuine epoch or explicit property policy is supplied
by the caller where required.

Both mutation families use the same bound transport, Store and protected journal.
Explicit resume keeps the original operation, proposal, CAS and first native
record. A retained signed acknowledgement is separate from current readback.
`readRelationValue(operationID:policy:)` can complete provisional verification
only from the exact current native snapshot and selected ordered values. A
changed value, revoked policy or unavailable read preserves a prior signed ACK;
it does not erase the historical commit. See
[TABLES-RELATIONS-V1.md](TABLES-RELATIONS-V1.md).

### Validation record and remaining gates

On 2026-12-03, the exact 5a499 code baseline passed 20 selected Host methods on
Mac1 and the two original external-consumer methods on Mac2, each once with no
failures or skips. The Host cohort includes the affected asset, table/relation
and account/run route tests. The external cohort used an empty fixture
environment. The 551 source bodies and the original distinct Host/SDK dependency
graphs were checked. The original failed 5c795 compile and the Mac1 SDK capacity
abort before external methods remain retained evidence.

The complete Mac1 phase packet was independently read. Mac2 originals remain on
Mac2; its approved compact checker summary reports exact method and postflight
source/lock/graph checks. The evidence references are:

- Host review: `/mnt/development/projects/evidence/pro02-table-relations-sdk-try-scope-20261203/foundation-components-mac1-independent-review-r2/review.json`, SHA-256 `db27161c4e230d92d298e8f78a8ef7138b2f910155562ea428511c6aaba67259`.
- External compact review: `/mnt/development/projects/evidence/pro02-sdk016-external-mac2-20261203/compact-independent-review-r1/review.json`, SHA-256 `ac773f66349108b0597a55f96d84b192309c9f1f709292dfc72b3c175ed131db`.

These are focused Foundation results. They do not qualify a combined native
asset/table/relation artifact, the pending final native relation Store cohort,
original UIKit interaction, a coherent six-module consumer integration, consumer
repinning or three-application acceptance. All production mutation qualification
and activation flags in this baseline remain false. A source checkpoint is not
an activation, release or migration grant. PRO-03 retains final integration and
release ownership.

The versioned sections and design documents below retain their original source
handoff context, including historical NOT_RUN statements. Their current focused
Foundation result is recorded above; the native, UI and final acceptance limits
remain separate.

## Typed complete reads in 0.1.4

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
native engine and application session remain shared. Rich admission requires both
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
