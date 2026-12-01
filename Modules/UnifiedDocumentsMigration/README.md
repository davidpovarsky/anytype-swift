# Unified Documents managed migration v1

This additive package prepares one supported original native document in the
explicit managed route. It borrows the original account/Space owner, native
creators, native assets and protected structural intention journal. It owns no
engine, document database, account secret or active-authority ledger.

## Public host boundary

Use `OriginalNativeParagraphMigrationSource(client:session:store:workspaceID:networkID:)`
with the selected original `AnyApplicationSession` and its existing
`AnyEditorDocumentStore`. Supply the existing source logical UUID, including
Otzaria's authoritative Annotation Exchange identity when applicable, through
`UnifiedMigrationSourceReference`. The package never allocates that UUID.

Create `UnifiedManagedMigrationCoordinator` with the same original
`AnyManagedWorkspaceService`, an `AnyManagedMigrationJournal` view of the host's
already-open `AnyStructuralIntentJournal`, and an implementation of
`UnifiedManagedMigrationAuthority`. The host must pass the same journal object
to structural editing, offline operations and migration; do not reopen another
instance for each feature.

The authority protocol is a required production integration seam. Before
returning from `requireSourceAuthorityAndStagingHold(for:)`, PRO03's original
ledger must retain the stable migration/logical identity, exact plan/consent,
source revision and current source authority, and ensure that every consumer
treats the candidate managed root as staging. This hold exists before native
creation, so discovery cannot activate a second editable authority. Recheck
the same reservation/owner on retries. The package provides no default
permissive authority implementation and never writes Annotation Exchange.

**Production activation is blocked until shared authority enforcement exists.**
The current original managed query/list surfaces and Pinkha mount/write paths
do not automatically read an Otzaria-only staging ledger. Merely recording a
row in that ledger cannot satisfy this protocol. PRO03 must coordinate a real
shared authority read/filter and current write gate across Notebook, Otzaria
and Pinkha (including the PRO02 query/mount seams) before a production provider
may authorize preparation. A pending target must remain excluded from normal
active-document discovery and editing in every host, including after restart.
No production provider is included in this package. The native test's provider
is confined to its disposable isolated fixture; it is not an application
configuration or an authority-acceptance result.

1. Collect explicit consent to server-readable content, server-readable source
   preservation metadata and source retention for the exact document.
2. Call `capturePlan`. It performs bounded original-owner reads and refuses
   unsupported content before protected journal reservation or managed writes.
   Persist the immutable plan in the existing host ledger.
3. Call `prepare`. The required authority callback runs before writes; native
   creation uses the existing source logical UUID. The original asset CAS is
   retained before attachment and never replaced by a new current version on
   retry. Exact native source, target and backup-byte readback precedes the
   local preparation receipt.
4. On an uncertain response, re-enter with the same plan. Native creation and
   asset journals own dispatch and reconciliation. Use
   `resumeOriginalCreation: true` only to resume the original native-reported
   partial creation; it does not permit a fresh root.
5. Immediately before cutover, call `revalidatePreparation` and have PRO03
   perform the original ledger's own revision/authority CAS. The receipt is
   point-in-time local readback, not a distributed transaction or permission to
   activate a target.
6. `prepareRollback` returns a read-only candidate only while the source,
   target and backup still match the prepared cut. PRO03 owns the actual
   ledger CAS back to the retained source. Later target edits require explicit
   reconciliation or a supported reverse migration; they are never discarded.

No receipt claims remote convergence or global cross-device UUID uniqueness.
The original managed creation journal is local to its original account/Space
owner. Source binding and active authority across hosts remain explicit native
ledger integration gates.

## Supported and refused content

| Surface | v1 behavior |
| --- | --- |
| Account/Space | Source and target use the same existing account, workspace mapping and Space; native ACL/run checks remain active |
| Source | Original encrypted builtin `page`; exactly the canonical `editor_blocks` dataset |
| Body | One unstyled root paragraph, preserving its exact inline Markdown bytes; Hebrew is retained |
| Title | Exact nonblank UTF-8 title up to 512 bytes |
| Native history | Complete uncoalesced list, at most 200 changes, no continuation/truncation; every change belongs to `objects` or `editor_blocks` |
| Earlier type changes | Foreign historical datasets are refused, even when the current type has become a plain page |
| Metadata/structure | Unknown object/block fields, extra ordinary properties, collections, styles, multiple blocks, tables, native links, images and source files are refused before writes |
| Preservation capsule | Full owner-delivered object/block model, source IDs/version, rendering, type/dataset definitions and bounded history metadata, at most 160 KiB |
| Managed backup | The capsule is an original managed asset, named by the stable migration UUID, and read back byte-for-byte |
| Restore | Return authority to the intact original source after fresh checks and PRO03 ledger CAS; no reconstruction of arbitrary graphs |
| Original source history | Retained in the source; history metadata in the capsule is evidence, not recreated native change history |
| Account/device restore | Not provided by this content capsule; managed identity recovery has its separate protected provider contract |

The capture brackets object, blocks/rendering, history, file absence and type
definitions with repeated original reads. The package fails closed when the
bounded history or graph admission is unavailable. It does not describe
unsupported data as a successful plain-text conversion.

The capsule contains the original transport's decoded/re-encoded native model.
It does not claim original network JSON spelling, a signed whole-Space archive,
account recovery, ACL/history replay or remote backup custody. The original
source is retained precisely because those are separate native capabilities.

## Existing original capabilities retained

The original `AnyHeartNativePreservationArchive` remains the byte-preserving,
bounded captured/recovered archive. Original `AnyDestinationMigrationExecutor`
and `AnyDestinationMigrationVerifier` still govern their existing prepared
migration contracts. The current native prepared-object/change implementation
sets encryption to true; this sidecar does not relabel it as managed or alter
that policy.

The `/v1/local/export` and `/v1/local/import` APIs are local collection
facilities and do not restore native document trees. This package does not use
them as a document/account backup.

## Evidence and remaining acceptance

The new eight focused component tests passed on Scaleway Mac, Swift 6.4, code
`5f4f10977bafb82d56c673bb8df11d5349f4d1e0`, with the original protected journal
filesystem and explicit injected protocol failures. They cover unsupported
graphs and missing consent, authority denial, exact Unicode bytes, immutable
CAS across journal reopen after a lost asset reply, prepared readback,
changed-target refusal, corrupt backup and immutable journal scope. These
protocol fixtures are not a native runtime or a production authority ledger.

`AnyManagedMigrationNativeTests.testOriginalEncryptedSourceManagedPreparationAndRollbackEligibility`
is the separate real original-engine gate: encrypted source, managed root and
backup, owner restart, retained source and refusal after a real target edit.
Its sole runner is the original hosted native lane. Do not infer its result
from component tests.

PRO03 still owns actual three-app staging/cutover/rollback, the authoritative
Annotation Exchange/Notebook mapping, independent device/revocation checks and
release acceptance. No real user data is migrated by loading this package.
