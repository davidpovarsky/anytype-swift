# UnifiedDocumentsSDK 0.1.6

A Swift package over the existing Any/Anytype native engine, consumed by Notebook,
Pinkha and Otzaria. It creates no document database, account, runtime or UI.

- Product/module: `UnifiedDocumentsSDK`.
- Platforms: iOS 18+, macOS 14+; Swift 6.
- Attach the host's existing `AnyManagedWorkspaceService` and existing stable
  workspace mapping.
- Share the already-open `AnyStructuralIntentJournal` with the native editor
  when attaching the offline queue.
- Treat managed content and assets as server readable. Account, TLS, signatures,
  ACL, current native run admission and existing OS protection stay active.
- Package version is `UnifiedDocumentsContract.version == "0.1.6"`. Pin the
  delivered experimental Git commit; release merging belongs to PRO-03.

See [CONTRACT.md](CONTRACT.md) for guarantees and [INTEGRATION.md](INTEGRATION.md)
for Notebook/Otzaria mapping.

## Read-only document pickers

A picker can depend on the nested [UnifiedDocumentCatalog](UnifiedDocumentCatalog)
Swift package alone. Add that directory as a local package and import
`UnifiedDocumentCatalog`. Pin the same source revision in the host and picker.
The [standalone picker example](Tests/UnifiedDocumentsSDKTests/CatalogConsumer.swift)
lists active documents, displays legacy rows without enabling selection and
returns the original typed reference and continuation cursor.

The host still links `UnifiedDocumentsSDK` and injects its existing
`ManagedDocumentsAdapter` as the picker's `UnifiedDocumentListing`. The adapter
forwards to the existing active query and returns its original page unchanged.
Retain filters byte-for-byte across pages. Only a nil cursor ends pagination.
Listing alone grants no content access.

For a Notebook-style read, inject the same adapter as `UnifiedDocumentReading`.
Call `read(selection)`, let the user choose from `snapshot.editableBlockIDs`, then
call `editorProjection(in: snapshot, blockID: selectedID)` on that adapter.
Keep the typed reference, revision and opaque state together. The adapter uses
its original owner checks and returns its existing snapshot and projection.
Reopen the reference after changing owners.

The standalone package also provides `UnifiedEditableBlocks.ordered`, the same
ordered traversal the native snapshot uses. Supply key paths into the original
blocks to retain their types and values. This traversal only selects blocks.
It cannot authenticate a reference, load storage or authorize a write.

To check the picker without resolving Pinkha, run these commands from this directory.

```sh
scratch=$(mktemp -d)
swift test --package-path UnifiedDocumentCatalog --scratch-path "$scratch"
bin=$(swift build --package-path UnifiedDocumentCatalog --scratch-path "$scratch" --show-bin-path)
swiftc -swift-version 6 -emit-module -module-name CatalogConsumer -I "$bin" -I "$bin/Modules" \
  Tests/UnifiedDocumentsSDKTests/CatalogConsumer.swift -o "$scratch/CatalogConsumer.swiftmodule"
```

With the complete original host dependencies, run `swift test --filter DocumentCatalog`
to exercise the same picker through the real adapter and the existing test backend.

## Text-only saves from a standalone consumer

A host can inject its existing adapter as `UnifiedDocumentTextEditing` for a
consumer that needs to submit text edits. A reader or listing requires no
write methods. The [consumer example](Tests/UnifiedDocumentsSDKTests/CatalogConsumer.swift)
compiles with only the catalog package.

1. Keep the original typed projection, or restore its exact opaque bytes with
   `editorProjection(opaqueState:)` and match the document, block and revision
   to the user's selection.
2. Use `UnifiedTextEditInput.accepts(_:operationID:)` for local input feedback.
   Only the host can prepare and dispatch the edit. Call
   `prepareTextEdit(from:source:operationID:)` with the original projection and
   a stable operation UUID. Retain that same edit for the operation.
3. Call `apply(_:)` once. If the outcome is uncertain, pass the retained edit
   to `reconcileTextEdit(_:)` where supported. Leave unsupported or unresolved
   writes pending for the owner. Never silently replay or refresh the revision.
4. Preserve the original acknowledgement and its strength. The optional
   current snapshot may contain a later edit. Historical acceptance alone
   cannot confirm the current text or peer convergence.

The host retains the native store, current permissions, conflict checks and
offline journal. Title changes and combined saves remain separate.

## Attach and read

```swift
import UnifiedDocumentsSDK

let documents = try ManagedDocumentsAdapter(
    service: existingManagedWorkspaceService,
    workspaceID: existingStableWorkspaceID
)
let reference = try await documents.resolve(nativeObjectID: selectedNativeObjectID)
let snapshot = try await documents.read(reference)
let capabilities = try await documents.capabilities()
```

The logical UUID is verified against the signed native creation root every read.
A legacy object without that root remains visible in listings with
`identityMigrationRequired`; the SDK never fabricates a UUID for it.

## Edit one explicit native projection

```swift
let projection = try documents.editorProjection(in: snapshot, blockID: selectedNativeBlockID)
let edit = try documents.prepareTextEdit(
    from: projection, source: updatedSource, operationID: UUID()
)
let result = try await documents.apply(edit)
```

The write patches only the original block's `text`. It carries the native editor
CAS, logical identity and current run. Unknown objects, fields, relations, styles
and subtrees remain in native storage. The projection's `opaqueState` retains
the complete original observation, including native metadata CAS.

Use `prepareMetadataEdit`, `prepareDeletion` and `prepareRestoration` for
native properties and bin lifecycle. Their CAS is the original complete native
`_ver` plus `_applySeq`. A historical signed receipt is distinct from current
readback and remote convergence.

## Offline and reconnect

```swift
let queue = try ManagedDocumentsOfflineQueue(
    scope: documents.scope, journal: existingStructuralIntentJournal
)
try await queue.enqueue(edit)
// Later: the host supplies its current owner, same account/workspace/Space.
let outcomes = try await queue.drain(using: currentDocumentsAdapter)
```

The original protected journal retains the complete immutable draft and base
snapshot before dispatch. It supports one unresolved operation per document
across the managed and structural editors. Complete encoded intentions are
bounded at 384 KiB by the original journal's per-record limit; oversized requests
fail explicitly.

A never-attempted intention may use the reconnected owner only after the native
base snapshot still matches. Once dispatch is possible, the original native
request and CAS remain fixed. A matching current string is never an ACK.
New native `unifiedManagedMutations == 1` operations can reconcile through signed
history using `reconcileOnly`; legacy PATCH operations stay unresolved if their
reply was lost. A conflict retains the original raw snapshot for explicit host rebase.

## Observe active documents

```swift
let changes = try documents.watch([reference]) // native reads, every two seconds
for try await change in changes {
    // A refresh observation. Reload the document; do not write it back as an echo.
    // observationRevision also changes for metadata-only changes.
}
```

This bounded opt-in polling observes the original native store, including changes
that its sync engine has received. It is advertised as `nativePollingEvents`,
not server push or peer ACK. It admits at most eight documents and intervals of
250 ms–60 s, buffers 32 observations, and ends on scope/run/ACL/network failure.
The host reacquires its session and starts a new stream after reconnect.
`localChanges()` exposes adapter-local commit/readback events.
`changes()` uses an explicitly attached real native event provider.

## Native extensions and limits

When advertised by the native runtime, the adapter supports:

- Stable creation/status/resume and existing text-field edits.
- Metadata/title/tags, native bin deletion/restore.
- Native title/description search and exact tag filtering, including trash.
- Bounded signed history and historical object/block projections.
- Original managed file/image/PDF assets, up to 4 MiB.
- Signed-history reconciliation for original operation UUIDs.

There is no generic rich-object rewrite, hidden format flattening, full-text
body index, public unauthenticated asset URL, or remote-peer ACK synthesized by
this package. The original native editor handles structural rich editing.
Hanlin and Annotation Exchange payloads remain under their original contracts.

## Verification

The package has focused protocol/adapter tests and actual Darwin protected-journal
reopen tests. Their fixture nature is explicit in the test source.
Native engine, HTTP/network peers and full mounted application acceptance remain
separate evidence. See `EVIDENCE.md` for the exact validated source and commands.


## Structural managed assets (0.1.5, source integration)

`nativeStructuralAssetReadCapabilities`, `nativeStructuralAssetAppendCapabilities`,
and `nativeStructuralAssetReferenceCapabilities` expose independent native
contracts. `readNativeStructuralAssetReferences(_:epochCID:)` uses the existing
workspace owner directly and remains available with all mutation flags false
when the exact native read service is available. It constructs no writer Store
or structural journal. Existing `readAsset(_:in:)` retrieves content through the
original native ACL, size and digest checks. `withNativeStructuralAssets` borrows the original document Store and
protected journal. The Store can retain a bounded local file selection, explicitly
prepare/resume/commit its native asset append, read typed references, and perform a
separate reference operation. No capability or Apple/runtime qualification is
activated by this source API. The retained request and bytes survive uncertainty;
status never becomes an inferred absent operation and explicit prepare resume
never recaptures the document or changes an operation ID.

See [STRUCTURAL-ASSETS-V1.md](STRUCTURAL-ASSETS-V1.md) for the nine closed routes,
independent ACKs, original-journal capacity reservation, source/ACL boundaries,
and the supported-reference versus whole-block-editability distinction. The new
focused tests require their own actual execution; this source is not that result.
# SDK 0.1.6 additive table and relation APIs

The source-only 0.1.6 additions bind one original ANY table-source replacement
and one current synced relation-property value to the existing native owner,
Store, protected journal and bound HTTP client. Independent window/property
reads use the original public workspace owner with mutation activation false.
Write capabilities remain dynamically gated; this source revision enables no
production native flag. See [TABLES-RELATIONS-V1.md](TABLES-RELATIONS-V1.md) for
the exact public APIs, native wire identities, immutable replay, signed-ACK vs
current-value semantics, retained full-row accounting and unrun test scope.
