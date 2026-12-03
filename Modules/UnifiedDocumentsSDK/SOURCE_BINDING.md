# Native source binding — contract preview 2

Status: typed Swift source and new owner/route/queue cases are qualified. Native
source-v1 peers, authenticated HTTP and assets are qualified on the original
Google runtime. The new Apple source-v1 artifact/runtime gate and consuming
applications remain pending; the earlier d527 Apple artifact has no source-v1
capabilities. The provider is
`pinkha-managed-source-document-v1`; serialized caller operations use
`pinkha-managed-source-operation/v1`. Existing UnifiedDocumentsSDK 0.1.2 acceptance
remains scoped to its published code and receipts.

## One source, one original native identity

The original native engine binds actual account/network/Space plus exact
provider/workspace/sourceNamespace/sourceID. Original source IDs must come from
the original importer. Case and Unicode normalization are never applied. Content
hash, operation ID, process generation and acknowledgement strength are excluded
from document identity.

Source-v1 has a deterministic unsigned root followed by an original signed
bootstrap. The root alone is insufficient authority. The native verifier checks
that bootstrap, original signature and historical/current ACL. Creation-v2
retains its separate existing signed-root verifier and creation workflow.

The source key workspaceID must match the shared SDK workspace used to open the
document in every consuming app. The actual network comes from the borrowed
native account/run binding, not a display name or document-supplied authority.

## Public Host API

The existing `AnyManagedWorkspaceService` exposes:

- `prepareManagedSource(_:serverReadableConsent:)` → immutable
  `AnyManagedSourceOperation`.
- `commitManagedSource(_:serverReadableConsent:retainOutcome:)`.
- `recoverManagedSource(_:serverReadableConsent:retainOutcome:)`.
- `resolveManagedSource(_:)`.
- `inspectManagedSource(objectID:workspaceID:)`.

The source input carries the original key, opaque operation ID, full original
batch payload hash, per-source hash, bounded title/paragraph and optional exact
previous native reference. A previous reference includes logical/root/projection
IDs and the original opaque source DAG revision. This revision is not the
editor's CAS version.

Retain `operation.serialized()` in the caller's ORIGINAL journal before dispatch.
Restore it with `AnyManagedSourceOperation(restoring:)`; restoring never generates
another operation ID, native owner or fresh CAS. The original native source
journal remains responsible for original input/prepared envelope durability.

The mandatory `retainOutcome` callback records the authenticated historical
outcome in that same consumer journal before returning. It runs after bound
native response verification and pure exact-input decoding, before the owner's
final awaited lifetime check. A later cancellation/revocation is not proof that
nothing committed. Preserve the operation and reconcile it under the same actual
account/network/Space.

Every transport operation borrows the existing AnyApplicationSession and its
registration/revoke/drain. No Swift content database, engine, credential or
parallel intention journal is created. Source operations fail closed unless
both native source-binding and common-identity-admission capabilities are present.

## Distinct outcomes

| Result | Meaning |
| --- | --- |
| committed / signedLocalCommit | Actual original signed change ID and exact immutable input fingerprint |
| unchanged / durableLocalReadback | Durable local adoption; original evidence CID, no invented change ID |
| resolved | Current importer projection reference; no operation ACK |
| inspected | Verified logical identity after genuine structural edits; no operation ACK |
| conflict / unknown / obsolete / unsupported | Refusal or unresolved outcome; retain original input |

A local adoption is not a remote ACK. A missing local adoption receipt on another
peer is not upgraded from matching text. Recovery is read-only: it never creates,
reserves, adopts, appends or resumes a partial operation. Full-batch ACK remains
the original importer's responsibility after every original item and attachment
has matching evidence.

## Common document admission and preservation

The shared identity decoder accepts only the explicitly tagged creation-v2 or
native-inspected source-v1 envelope. Native source identity is independent of the
continued existence/editability of its initial paragraph. Removing that paragraph
in a genuine editor preserves document identity; importer overwrite remains
refused. Generic read/list/text/history reuse the original bound handlers and
preserve all unmentioned native fields.

Initial source commit admits a bounded title and one existing native paragraph
projection. Unsupported rich import content and attachments cannot be silently
dropped or flattened. Existing source assets are a separately qualified native
extension; global creation-v2 asset capability is not an Apple Notes batch ACK.

## Evidence and remaining gates

The exact candidate packet is
[SourceV1Candidate](../../Tools/ManagedDocuments/UnifiedSourceBinding/SourceV1Candidate/README.md).
Its manifest keeps source commits, raw logs, result hashes and the boundary of
each execution cohort. The earlier preview is preserved beside it. The selected
native successor is061dde6aa875bd275e1f45ce0763bee6de0d59b1; apply the
[Host discovery correction](../../Tools/ManagedDocuments/UnifiedSourceBinding/HostDiscoveryCorrection/README.md)
when consuming the earlier packet. Actual HTTP discovery now covers both the
public Host global route and the bound workspace, with original authentication.

| Gate | Result and exact scope |
| --- | --- |
| Deterministic source peers | PASS: two original databases, offline identical/divergent identity, signed historical recovery, original CAS and local adoption. |
| Authenticated source HTTP/common admission | PASS: original embedded mobile gateway, source identity in common read/list/text/history routes, no auth policy changes. |
| Native assets and HTTP assets | PASS: original 4MiB attach/read, replay, no duplicate, explicit consent, foreign-account rejection and prospective capacity refusal. |
| Oversized offline asset union | PASS: original P2P reconnect and cold receiver reopen, complete verified identity/asset reads, full-proof writes fail closed. |
| Swift original-Go wire/route/owner/queue | PASS: eight new cases on the original source with the actual manifest-resolved lock. |
| Exact opaque workspace identity | PASS: one new external-import case; UTF-8 identity bytes are not normalized. |
| Awaited observation ownership | PASS: one new drain/cancellation case and its sole affected prior watch case; no unrelated replay. |

The shared SDK observer now offers an awaited operation whose reads and change
callbacks stay within the borrowed owner lifetime. The existing stream interface
remains available. Renderer lifetime owners must cancel and drain observation
before releasing the borrowed session.

The native candidate advertises managedSourceBinding, managedSourceIdentityAdmission,
managedSourceAssets and managedSourceOverflowReads at version 1. Discovery is on
the actual bound native session, never inferred from a Swift package version.
Overflow support means complete bounded signed streaming identity/asset proof
after a typed history-capacity refusal; it supplies no current editing projection
or synthetic ACK and does not permit writes beyond the full-proof budget.

Remaining: coherent current-original-renderer compile/mount and rich operation
providers; immutable Apple source-v1 native build and real SDK runtime round trip;
original consumer journal integration; signed account sharing and physical device
gates; PRO-01/PRO-03 consumer integration and three-application acceptance.
The source preview performs no release merge or real-user migration.
