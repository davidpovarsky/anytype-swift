# Managed document creation v2

This explicit native contract creates a managed plaintext page with one initial
paragraph. It uses the current SDK engine, account, Space, editor datasets and
native storage. The ordinary create routes, ordinary encrypted roots and
previous managed roots remain available with their original contracts.

## Authority and recovery scope

The logical UUID is unique within the authenticated account and Space in one
retained SDK database. The private creation ledger is in that existing database.
This is not global uniqueness across devices, independent database copies or
a replaced database. An absent local receipt does not prove another device or
a discarded database never created that UUID. A client with an uncertain prior
submission must not interpret absence as permission to allocate another UUID or
automatically submit again.

The immutable native root carries the contract, logical UUID and input
fingerprint in its signed ChangePayload. Root CID, signature, author, Space,
non-derived managed class and metadata are verified during reconciliation.
Readers can use the separate identity route without changing older document
response shapes. Legacy roots with no logical identity return identity_absent.

The native SDK computes SHA-256 over eight-byte big-endian length-prefixed UTF-8
strings: contract, actual account ID, actual Space ID, canonical logical UUID,
title, initial paragraph. The domain is pinkha-managed-document-creation-v2.
No JSON ordering, Unicode normalization or caller-supplied hash chooses native
identity. Reusing a UUID with different exact bounded input fails before append.

## HTTP surface

All paths are below /v1/pinkha/bound/spaces/:spaceId/managed-documents and require
the existing captured account/run binding and authenticated transport. The
capabilities response advertises managedDocumentCreation = 2 and
managedDocumentLogicalIdentity = 1. Explicit existing-intent resume additionally
requires managedDocumentCreationResume = 1; an earlier v2 snapshot does not grant
that capability.

| Method and suffix | Operation |
| --- | --- |
| POST /creations | Explicit create or same-input recovery of the original native intent |
| GET /creations/:logicalId | Read-only native-history status in this database |
| POST /creations/:logicalId/resume | Explicitly resume an existing native reservation; absence cannot allocate a root |
| GET /:objectId/identity | Read the signed immutable logical identity of an existing v2 root |

The creation body has exactly managedPlaintext, logicalId, title and
initialParagraph. managedPlaintext must be true after explicit user consent to
server-readable document content. logicalId is lowercase canonical UUID text,
nonzero. Title is nonblank and at most 512 UTF-8 bytes; paragraph is at most
65,536 UTF-8 bytes. Both are valid UTF-8 without NUL. Fingerprint, raw signed
bytes, metadata, arbitrary types, flags or admission modes cannot be supplied.

The receipt contains contract, logicalId, fingerprint, objectId,
firstParagraphId when known, and state. IDs are metadata, not authority.
The existing current-writer and captured-reader checks remain required.

| State | Meaning and client behavior |
| --- | --- |
| absent | No root preparation in this local native database; retain uncertainty from any prior submission |
| root-prepared | Exact signed root is durable in the ledger; not found committed in native storage |
| root-stored | Root is verified; bootstrap has not been prepared |
| bootstrap-prepared | Exact signed bootstrap is reserved but not committed |
| bootstrap-stored | Bootstrap is verified; initial paragraph has not been prepared |
| paragraph-prepared | Exact signed first paragraph is reserved but not committed |
| complete | Exact root, bootstrap and initial paragraph are verified |
| complete-modified | Original creation is verified; later data changed. Read current content before editing |
| complete-deleted | Original first paragraph was deleted. Terminal for creation; never recreate it |
| deleted | Native root/object tombstone. Terminal; never revive it |
| obsolete | Original uncommitted envelope can no longer be appended under its original fences |

GET status returns verified state and known IDs. POST returns 201 for complete
or complete-modified as a historical creation acknowledgment. A modified receipt
does not authorize replaying its original input. POST refuses deleted,
complete-deleted and obsolete with 409, preserving state in error details.
Conflicting input returns 409; invalid bounded input returns 400.

## Durable native sequence

A unique ledger insert and full SDK database checkpoint reserve the exact signed
root before StoreCurrentRoot. The root commit holds current signed writer
authority through its actual native storage transaction.

Bootstrap and first-paragraph operations run through existing native object
policy, definition locks and the managed plaintext dataset allowlist. Their
AddContentWithValidator callback checkpoints the actual signed envelope, payload,
parents, dependency heads, timestamp and derived record IDs before storage.
The ordinary managed append guard then rechecks current ACL and holds its lock
through the native AddAll transaction. No migration/raw/prepared admission is
opened to managed documents.

Recovery looks up the saved CID in actual native storage and compares the exact
signed bytes before state-dependent create validation. A stored result whose
acknowledgment was lost is returned without another append. Current projection
state distinguishes later modifications and deletion.

An uncommitted preparation may be resumed only under the same parent/head,
dependency and authority conditions, and only when the normal native builder
reproduces exactly the first reserved signed envelope. New timestamp, signature,
ACL head, parent or encoded payload is refused. An obsolete preparation is never
silently replaced. The first paragraph may enter only from the verified
bootstrap head, so a late recovery cannot insert original content after an
unrelated edit.

Status opens an existing collection only and never reserves or appends native
history. Normal projection catch-up under the native object lock can still
materialize history that was already stored. A local ledger is not a mutable
success receipt: actual native history determines each result.

## Compatibility and qualification boundaries

Existing v1 child-workflow journals and ambiguous v1 requests are not silently
converted into v2 intents. A v2 host must require capability 2, retain its
original logical UUID and distinguish its protected pending metadata by
contract. An older unindexed v1 root has no recoverable v2 logical identity.

Native tests exercise real signed roots, both real stores and the actual
AddContentWithValidator/ACL append boundary, including pre-storage interruption,
post-storage acknowledgment loss, obsolete parents, deletion and authority
changes. A separate authenticated HTTP/native-engine test covers the real SDK
object/type policy, response loss, simultaneous same-ID requests, database
reopen and later-edit preservation. These are distinct from Apple application,
two-device sync, managed identity/recovery backend and complete rich-document
product acceptance.

The explicit resume route checks an existing root reservation under the same
native creation lock before preparing or committing any stage. It opens only an
existing ledger and requires exact UUID/body/fingerprint agreement. Missing local
intent returns 409 intent_absent. A stale prior GET therefore cannot turn resume
into a fresh creation. A racing completed original intent yields its historical
receipt without another append; deleted and obsolete outcomes still refuse.
