# Consumer integration — 0.1.1

Owner: PRO-02. Notebook consumer: PRO-01. Otzaria/editor routing and final product
acceptance: PRO-03. No consumer-owned files are modified by this package.

## NotebookEditorStorage mapping

The proposed PRO-01 `@MainActor NotebookEditorStorage` interface maps to the
following public API. A consumer's main actor owns view state; the adapter is
Sendable and borrows the already-running native service.

| Notebook field or operation | Unified SDK mapping |
| --- | --- |
| `documentID` | Persist the complete Codable `UnifiedDocumentReference`: schema, account/workspace/Space, signed logical UUID and native object ID. |
| `logicalID` | `reference.logicalID`; never a block ID, tab ID or newly allocated editor identity. |
| `load(documentID:)` | `read(reference)`, then `editorProjection(in:blockID:)` for the chosen existing native block. |
| `projectionID` | The actual `AnyEditorBlock.id`, unchanged across editors. Unknown subtrees are unavailable for text editing. |
| `revision` | Projection `revision` is the native editor CAS token. Preserve `opaqueState` alongside it; editor CAS alone is insufficient for metadata. |
| `title` | Native `any.name`, read without a second title store. |
| `source` | The selected native block's exact text, not full-document Markdown rendering. |
| `syntax` | Native source projection: `markdown`; a code block is `plain-text`. AsciiDoc source can be retained without conversion; full rich AsciiDoc parsing is not advertised. |
| `assetBaseURL` | No public base URL. Use `assets(in:)` / `readAsset(_:in:)` through the same owner, then the host's scoped derived asset cache if required by its renderer. |
| `opaqueState: Data` | `UnifiedEditorProjection.opaqueState`; preserves full owner-delivered identity/object/blocks/Markdown responses plus original run/generation and CAS. Keep these bytes unchanged. |
| source-only `save(changes:basedOn:)` | Rehydrate via `editorProjection(opaqueState:)`, `prepareTextEdit(from:source:operationID:)`, then `apply` or durable queue `enqueue`. |
| title-only save | `prepareTitleEdit(from:title:operationID:)`, then `apply`; uses original native property `_ver` and `_applySeq`. |
| `create(request:)` | `create(UnifiedDocumentCreationIntent(logicalID:title:initialParagraph:))`. Persist the same UUID across retries; use recovery/resume rather than a new UUID. |
| activation after session replacement | Reload through the new adapter. Old projection owner generation cannot prepare a fresh write; captured offline intentions may reconnect only through the queue's explicit validation path. |
| active view refresh | `localChanges()`, opt-in `watch([reference])`, or attached native event provider. Refresh without writing the observation back. |

The public projection helper rejects modified reference/block/revision metadata
and rejects a different owner generation. Its raw state is frozen precondition
data, never authority or a credential.

### Saving title and source together

The native API currently writes properties and editor blocks as separate signed
operations/datasets. The SDK does **not** advertise an atomic title+source mutation.

A provider must either submit explicit title-only/source-only saves or expose a
staged result that can represent a committed first step and conflicted/unresolved
second step. It must not report full success after partial completion, silently
refresh a stale CAS, or hide a later concurrent writer. Preserve each original
operation UUID and request for reconciliation. A combined native atomic contract
requires a separately versioned extension and native acceptance evidence.

### Acknowledgement interpretation

- `historicalCreation`: original creation identity confirmed; current contents
  may have changed since creation.
- `historicalMutation`: the original UUID/input was observed in native signed
  history. Its current block may already differ. `nativeVersionID` is the
  historical change ID; it must not become a current editor CAS token.
- `nativeAccepted`: legacy native PATCH receipt retained; current readback is
  unverified.
- `nativeReadbackVerified`: exact legacy edit readback, or a read-only observation
  whose `operationID` is nil. A read-only event does not ACK a pending operation.
- `remotePeerObserved`: reserved for an authenticated real peer provider; the
  managed adapter never emits it.

After a successful new native text operation, `currentSnapshot`, when present,
is a fresh current read and can include another writer's later change. Display
that reality; do not assume it still equals the historical mutation's input.

## Otzaria and Annotation Exchange

Keep Otzaria's stable `ckRecordId` / annotation UUID. Do not use its SQLite
`Annotation.id` as cross-device identity. Pass the existing namespace,
TorahAnnotationEnvelope and source-locator bytes through
`UnifiedTorahSourceAnchor` / `UnifiedOpaquePayload`.

The source envelope retains bkId/contentId, original range/rangeDiacritics,
context, page, part, tags, backendLocator and TextLocator. The original
Annotation Exchange ledger still owns rich revisions/outbox/echo suppression;
the document SDK is not a replacement annotation ledger. Preserve the existing
UUID↔native object/block association.

`provenCanonicalReference` is optional. Populate it only using an existing
proven mapping; there is no guessed legacy-line/Sefaria conversion. Document
classification and annotation classification remain separate.

## Hanlin MiniApps and original native editor

Carry the original Hanlin contract identifier, schema version and opaque bytes.
Do not reduce MiniApps to previews. The core package does not depend on a full
Hanlin UI or full Pinkha application. The host chooses its existing native
editor integration for block structure, toolbar, selection, tables, relations
and unsupported components, using the same runtime/session.

An editor that cannot edit a block preserves it and displays a read-only
projection or an editor-capability prompt. A projection ID is never a new
document ID. The original native store is the only content authority.

## Query, history and asset cursors

Default active listing delegates to the existing service's account/run-bound
cursor. Extended search/tag/trash listing wraps the native last-scanned ID with
the exact filter bytes, account/workspace/Space and owner generation. Empty
intermediate pages with a continuation are valid.

History uses original native revision IDs. Native ChangeMeta has exported JSON
keys (`Version`, `Author`, `Dataset`, etc.); the full payload remains opaque.
`historicalProjection` returns original object/block history, never current CAS.
Assets retain their native object binding, digest, MIME, byte size and consent.
Do not expose a private native asset through a public URL.

## Integration gates outside this package

PRO-03 owns mounted create/read/edit across all three apps, actual native runtime
version selection, Hebrew/RTL UI, native editor selection, physical-device and
full macOS/iOS execution, release approvals, and reversible migration acceptance.
Native engine/HTTP/network test evidence is coordinated by the PRO-02 root.
The SDK fixture tests do not qualify those separate product gates.

## Explicit managed attachment recovery

After `attachAsset(to:operationID:fileURL:name:mime:serverReadableConsent:)`
has an uncertain outcome, retain its original snapshot, operation UUID, file
bytes, name, MIME and consent. Call the additive, explicitly selected API:

```swift
let originalReceipt = try await adapter.reconcileAssetAttachment(
    to: originalSnapshot,
    operationID: originalOperationID,
    fileURL: originalSelectedFile,
    name: originalName,
    mime: originalMIME,
    serverReadableConsent: true
)
```

This is an API on `ManagedDocumentsAdapter`, matching its existing attachment
entry. It does not change `UnifiedDocumentsStore`, introduce a native capability
bit, or add a second attachment journal. The original Host service and native
workspace facade expose `reconcileManagedAssetAttachment` with the corresponding
object ID, original `ifVersion`, mutation UUID and selection arguments. The
facade keeps that operation inside the existing presentation cancellation slot.
Consumers must adopt the producer commit containing these APIs; an older SDK
pin cannot be inferred to provide them.

The original protected `fileAttachment` journal owns the operation. The original
domain/key and fingerprint still bind the account/Space, operation UUID, object,
version, exact filename bytes, MIME, byte count and content SHA-256. The selected
file is read through the original bounded, non-symlink source reader. A changed
selection under the same UUID is a conflict, including a refreshed version.
Consent must still be present before the file is opened.

If the journal has no identical operation, the method returns `nil` without
reserving an intention or sending any attachment request. Nil is not permission
to retry with a new UUID. An existing intention sends the original request with
`reconcileOnly: true`; an absent or unresolved native receipt remains an error.
There is no fallback to fresh dispatch. A returned receipt has passed the
original file ID/metadata binding and download size/digest verification.

The document may have a newer editor version, because status does not write the
current document. The original snapshot must still match the selected account,
workspace, Space, owner generation, native run and signed logical identity.
Revoked or replaced owners are rejected; this entry does not authorize replay
across an owner replacement. The original `attachAsset` method continues to
require its current snapshot CAS for a fresh attachment. Consumers explicitly
choose recovery after an uncertain outcome and must not treat historical asset
status as an acknowledgement of a new editor write or remote peer convergence.

Focused acceptance is separated: Host tests use the actual protected journal,
file source and application lease with controlled transport replies; SDK tests
cover the adapter's stale-version and current-owner boundaries. The public API
compile fixture proves external visibility only. Native storage/HTTP, mounted
Notebook behavior and whole-application acceptance require their original
runtime fixtures and are not established by those focused tests.

## 0.1.1 external text recovery

After `apply(edit)` becomes uncertain, retain that exact `UnifiedTextEdit` and call
`reconcileTextEdit(edit)`. The adapter shares its original native request builder
between first dispatch and status. It retains the original UUID/reference/block/text/CAS/run,
sets only `reconcileOnly`, and never retries an absent write. Native absence stays
`unresolvedWrite(operationID)`; unsupported runtimes refuse before mutation.
A historical ACK and optional fresh currentSnapshot remain separate; a later
writer is visible in that snapshot. PRO-01's proposed acceptance policy (exact
operation/reference, current source/title and usable changed native revision) is
consistent with this contract. Public constructors support external consumer
fixtures; production adapter identity/owner/CAS checks are still required.


## 0.1.2 exact native route admission

The first genuine 0.1.1 hosted run (R11) compiled and discovered the SDK method
but returned unresolvedWrite. Inspection found that the original Swift bound
route predicate omitted the new POST object/mutations and POST
object/history/query|view endpoints. Global capability reads were admitted,
while the first mutation could be refused before native dispatch.

0.1.2 adds only those exact routes/methods to the same captured-account/run
predicate. It preserves every component, scope, authorization and header check.
No generic modify/unbound route, fallback write, CAS refresh or unresolved-write
suppression is added. The standalone route tests exercise both acceptance and
rejection. Genuine hosted acceptance remains separately owned and recorded.
