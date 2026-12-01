# Native source binding — contract preview 2

Status: source written, not yet Swift-compiled or enabled for consumers. The provider is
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

Native source peer R2: PASS at b0a31e1d7fe4f6fd9b40e770aaf96e97e48a9261.
Authenticated original mobile HTTP/common admission R2: PASS at
a21ad090193aa32c6ecfab18adc533a721575073 with `-tags=mobile`.
Raw failures and exact source/log hashes are retained in the shared Google evidence.

Pending: Swift original-Go wire vectors and owner/route checks; source-aware
durable queue restoration; source asset prospective history-budget/peer gate;
coherent original-renderer mount; immutable Apple native source build and real
SDK runtime round trip; PRO-01/PRO-03 consumer integration and three-app acceptance.
No release merge or real-user migration is authorized by this preview.
