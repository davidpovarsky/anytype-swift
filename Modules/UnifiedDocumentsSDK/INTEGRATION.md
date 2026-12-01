# Consumer integration — 0.1.2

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

Resolve identity through original AnnotationExchangeIdentity, including explicitly
registered legacy aliases. Preserve its annotation UUID and namespace, never
SQLite Annotation.id. Retain original TorahAnnotationEnvelope/locator bytes through
UnifiedTorahSourceAnchor / UnifiedOpaquePayload. These preserved values alone
do not establish a local source witness or mutate source authority.

The source envelope retains bkId/contentId, original range/rangeDiacritics,
context, page, part, tags, backendLocator and TextLocator. The original
Annotation Exchange ledger still owns rich revisions/outbox/echo suppression;
the document SDK is not a replacement annotation ledger. Preserve the existing
UUID↔native object/block association.

`provenCanonicalReference` is optional. Populate it only using an existing
proven mapping; there is no guessed legacy-line/Sefaria conversion. Document
classification and annotation classification remain separate.

## Hanlin MiniApps and editor integration

Carry the original Hanlin contract identifier, schema version and opaque bytes.
Do not reduce MiniApps to previews. The core package does not depend on a full
Hanlin UI or full Pinkha application.

The tested current PinkhaAnyUI mount uses AnyNativeEditor, a separate renderer
with bounded editing capabilities. The original Anytype EditorPage controller,
rich text and table cells remain in the current application source, but their
managed provider and same-owner mount are not yet integrated. Neither SDK R12
native acceptance nor the current Any-native mount qualifies original toolbar,
selection, tables, files, relations or complete MiniApp editing. Discover each
actual editor capability and retain unsupported content read-only.

The proposed original-renderer path borrows the same Any owner and injects
backend-specific original service adapters; it does not start a Heart account
or a second content store. The exact checked source closure and remaining
adapters are recorded in [ORIGINAL_EDITOR_ADAPTER_PLAN.md](ORIGINAL_EDITOR_ADAPTER_PLAN.md).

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

## Reader roles and cross-peer tokens

Feature discovery is not a membership grant. Qualified d527 ManagedDocumentIdentity
requires CheckManagedCreationWriter. Unified resolve/read/list and reference-bound
assets require that signed proof; reader-only Space members are not qualified even
where an older native body route permits reading. Do not bypass identity or relax
the writer guard.

The same signed historical change can have different native _addSeq values on
different peers. Commit identity uses native change CID plus original intention
fingerprint, not full response JSON equality. Owner-returned JSON/opaque snapshots
are not globally canonical hashes. Do not transfer local editor/property CAS or
_addSeq as a current write token to another peer. Obtain its current precondition
there; preserve old intention CAS only for authenticated historical status.

## Optional original Annotation Exchange carrier

Modules/UnifiedDocumentsProvenance stores immutable exact envelope bytes through
the original managed asset API. It requires a real original parser/ledger callback
and retains namespace, annotation UUID, original CAS and operation ID. Every result
is unselectedImmutableCarrier. Its six component tests and iOS library compile
passed at 94483ba958aab003724a68d997f48e89f4dd3759. PRO-03 must still wire and qualify
the original source authority. No canonicalRef synthesis, source activation,
navigation or complete three-editor source roundtrip is advertised. See that
package's INTEGRATION.md and EVIDENCE.md.
