# Structural managed assets — SDK 0.1.5

This additive source contract uses the existing original structural Store,
application session, native prepared journal, protected Swift intent journal,
and bound HTTP transport. Native source `505c5721778d9d5d107ae0a6de6c13533c9240e2`
implements the frozen proposal `b9942461a78ad73bd3a8827ba0a961605aff7b4da041330d35e05b1e10892a8d`.
Its public DTO bodies are `4b1ffcc985c465bb10d69d47ebedb6f2f87d9e6cdd7aae3a17c1a706648d941e`
and `bb7a5585a513326b318e633d55996a041c0ef136a058255b10bb58259b77ba94`.
The Swift parent is the exact rich-route correction
`b4dddb3fea197885007cd41565407c36a63bc3bd` over product `f2d1cb1`.

## Capability and ownership

Read, append and reference have three separate capability views. Typed read
requires its exact read contract and the native `ReferenceServiceAvailable`
declaration: the frozen native interface has no separate read Boolean. Read
does not depend on append availability or mutation activation. Append and
reference require their own contract/service declarations and actual native
runtime qualification and activation. Missing declarations refuse; source
availability is not qualification. The implemented native flags remain false.
Existing complete/rich DEBUG fixtures do not admit this new mutation family.

The read-only `readNativeStructuralAssetReferences(_:epochCID:)` entry borrows
the existing workspace service, owner and native binding directly. It checks
authenticated document identity, current managed-object classification and the
independent read capability without constructing a writer Store or structural
journal. The exact native window must match the requested epoch; current
classification/ACL, caller authorization, account/run and generation fences are
checked before delivery. It requires none of the general or asset mutation
qualification/activation flags.

Writable `withNativeStructuralAssets` still borrows the original scoped owner
and caller-supplied journal, checks structural-required mode and retains the
unchanged Store connection gates. Its calls retain the original busy, revoke,
drain and generation rules. A reference is comparison DATA, never a lease.

## Two distinct durable operations

1. Append stores an original signed `managed-asset-v2` record in
   `managed_document_assets`, using the original first-envelope worker.
2. A later explicit reference operation captures a new genuine complete
   window/frontier and uses its own operation ID and original editor Group.

The asset CID and reference Group CID are different. Append does not create,
acknowledge or qualify an editor reference. There is no cross-dataset atomic
transaction, implicit cleanup or future-reference capacity guarantee. Removal
changes only a reference; it does not delete the original asset.

The nine exact POST routes are under
`/v1/pinkha/bound/spaces/:spaceId/objects/:objectId/structural/complete-rich/assets`:
`capture`, `prepare`, `commit`, `status`, and
`reference/{capture,prepare,commit,status,read}`. Only append prepare carries
binary: one strict standard-base64 `X-Pinkha-Structural-Asset-Input` header
containing the complete Input (at most 65,536 encoded bytes), exact original
raw bytes, `application/octet-stream`, exact content length, and no query.
All other inputs are the frozen complete JSON DTOs. Inactive variants are
explicit nulls. Embedded Asset metadata keeps its six lower-camel keys.

## Durable bytes, recovery and acknowledgement

The file selection is read once with the existing bounded/no-follow reader.
Its already-owned Data is copied into the SAME protected structural journal
as canonical base64 with the immutable capture, size and SHA256. URLs,
credentials and authorization tokens are never persisted. Cold continuation
decodes and rechecks these bytes; it does not reopen a changed path.

The complete native proposal/input is bound once before prepare. Dispatch
intent is retained before HTTP. The full actual bound response is retained
synchronously before the session's next delivery or cancellation await.
Receipt plus error remains receipt plus error. Revocation cannot erase an
already-received ACK or grant further calls.

Unknown status is pending. The frozen native wire has no typed absent state;
a generic native/journal error is never interpreted as absence. An explicit
retained-prepare continuation first attempts status, retaining its result,
then may replay only the original Input and bytes (reference: original
Operation and Group). This is caller-requested idempotent prepare, not an
automatic retry or absence inference. Original native Prepare loads and
verifies the shared key before signing; only native internal ErrNotFound may
admit a first candidate against the unchanged current CAS/owner/bounds.
Prepare never appends a signed native record. Existing prepared/stored/obsolete
records are authoritative and cannot be downgraded or replaced. Corrupt rows,
collisions, StoreID changes, revocation and stale inputs fail closed.

Commit requires a verified first native record and status reconciliation,
using the same immutable operation. No recapture, fresh CAS, re-signing,
background loop or new operation ID is a recovery mechanism.

## Original journal bounds and reserved headroom

The journal still has a 1 MiB row limit, 32 MiB total logical limit, 4,096
record ceiling and 64 observations per entry. Every transition serializes
the complete entry again, including upload base64. The exact JSON encoder,
escaping, plan metadata, full request/proposal/response and all repeated rows
must be charged. The native 4 MiB upload limit is only an outer bound; it does
not promise that every upload fits this Swift journal or native 1 MiB causal
envelope/payload and 8 MiB history bounds.

An optional asset-only retention plan is part of the existing protected entry
and hash chain. Ordinary entries omit it and preserve their original encoding.
Before reserve and before mutating dispatch, the original lock atomically
accounts the actual entry and a finite next-phase plan derived from closed
wire/input bounds. Byte and record reservations include the plan itself and
each full reserialized row. Other entries cannot consume unresolved reserved
headroom. An entry consumes its own reservation without counting it twice.
Cold load recovers the plan from the original chain. Time never expires or
releases an uncertain reservation; no new file, queue or upload store exists.

Predictable capacity refusal occurs before append/dispatch and does not
poison an otherwise untouched journal. Actual I/O failures and unexpected
oversized/malformed ACKs retain pending input and existing poison/uncertainty
semantics; bytes and receipts are never truncated. The observation ceiling
does not promise an unlimited number of status polls: each explicit next
phase must have protected space before dispatch.

## Typed reference reads and content retrieval

The original AnyTorahQuoteRead validates Window. References must have exactly
the same count/order, block ID, type and content hash. Native-supported rows
contain a closed asset witness verified from the same locked signed history;
unsupported rows remain false/null, preserving all canonical bytes. Supported
does not mean the whole block is editable, has default text/style, or grants
future access. Swift does not decode anyenc or discard unknown fields.

Later content retrieval uses existing `readAsset(_:in:)`, the original captured
Space asset reader and its
current ACL, identity, size and digest checks. It does not use a witness as
authority or reinterpret an asset ID as a Heart/FilesV2 identifier.

## Validation boundary

This SDK change and its new focused tests are source-only until root executes
them on the original Apple lane. Go Store results do not qualify Swift, UIKit,
three-app acceptance, production activation, tables, relations or large-asset
offload. Consumer applications and native production flags are unchanged.


### Exact reservation stages

Local retention writes only the original capture and owned bytes. It reserves
three complete local rows, measured with the serialized plan itself. A native
capture is read-only: when its genuine proposal arrives, binding replans using
the exact Group/Input and up to four bounded successful native receipt rows,
with ten complete row slots including the binding write. The remaining nine
slots cover status, explicit prepare, the required pre-commit status, commit
(dispatch marker plus ACK for each), and the terminal transition. Each phase
spends existing sufficient credit first; only an insufficient next-phase promise
requires a new preflight/replan before dispatch. All unconsumed credit is retained. No synthetic Group or receipt is ever written as actual evidence.

Closed successful receipt forecasting uses actual immutable inputs/metadata,
native vectors, and the original 1024-byte identity/digest/Boolean/number bounds.
All prior actual error and response bytes are included exactly in each future
full row. A response outside the closed expected bounds, an unexpectedly large
error envelope, or an actual I/O failure does not become a fabricated receipt:
the old pending input survives and the original poison/uncertainty path applies.
The 1 MiB row, 32 MiB chain, 4096 record and 64 observation limits are unchanged.
A read-only proposal too large to bind leaves the local capture/bytes pending;
it cannot start native prepare.
