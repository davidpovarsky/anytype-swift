# Torah atomic quote insertion — proposal 0.1.0

**Status: proposed contract, unavailable.** This packet changes documentation
only. No native capability, SDK method, payload parser, source identity or
consumer is enabled by it.

Owner: PRO-02. Coordination: G3 / PRO-03 and the original Torah provider owner.
Requested dependency: G3 task `1221057425238990`, native quote insertion plus
association with a durable correlated receipt. This proposal records the
implementation boundary found in the original engines.

## Decision and existing boundary

The smallest feasible extension is a **typed compound effect in one original
document structural group**: quote insertion and a document-local association
intent share one original signed native change and one original prepared
journal reservation. Both effects must enter or leave the current projection
together under the original group reducer.

That is a distinct association authority and needs an explicit consumer
contract. It must not pretend to be a record already committed to the
canonical Torah bundle. If the product requires the existing canonical bundle
to remain the sole association authority for this operation, a genuine
cross-tree commit/visibility protocol is required. No such original primitive
was found in the inspected paths. Neither calling two services consecutively
nor retaining a compensating rollback makes the existing two writes atomic.

The source findings are pinned in [source-inputs.json](source-inputs.json).
Reference labels below resolve to its exact commit, path, bytes and SHA-256.

| Original facility | Current behavior and implication |
| --- | --- |
| `AnyNativeBlockCreator` [S01] | Original block creation and journal recovery; no combined selection/revision-checked Torah transaction. |
| `AnyTorahAssociationRepository.prepare/commit` [S02] | A separate original association append, after insertion in the current consumer flow. |
| Native claims module [N01–N04] | Dataset `pinkha_torah_claims_v1`, canonical bundle `pinkha/torah-native/v1`; `GuardRootSeed` restricts its carrier to the original derived bundle root. Target checks inspect legacy editor rows. |
| Native local guards [N06] | Hold dependency trees for read validation until the writing tree finishes; the exposed dependency view has no cross-tree write authority. |
| Structural group and journal [N08–N10] | One destination document tree, exact prepared envelope, first-intent reservation, current native guards and whole-group outcomes. Existing `Bindings` bind structural markers to targets; they are not Torah claim records. |
| Native births [N07] | New block IDs derive from the actual signed change CID and birth ordinal. A complete existing claim containing that final ID cannot be included before signing without a versioned deferred-target rule. |

Existing bundle grammar, root guard, operation collision scope and
observed-removal behavior remain unchanged. The first implementation must not
dual-write a shadow v1 claim into the bundle to disguise a document-local
effect.

## Proposed public boundary

Proposed contract identifier: `pinkha-torah-quote-insertion-v1`.
These names are design targets, not callable APIs:

```text
PrepareTorahQuoteInsertion(exactIntent) -> preparedReceipt
CommitTorahQuoteInsertion(exactOriginalIntent) -> historicalReceipt + currentOutcome
TorahQuoteInsertionStatus(exactOriginalIntent) -> historicalReceipt? + currentOutcome
ReadTorahQuoteInsertion(documentReference, originalOperationID) -> verifiedEffect?
```

The implementation must reuse the original structural preparation, signed
append, private journal and reducer. The new typed compound grammar needs an
explicit version/negotiation rule; it must not silently reinterpret accepted
structural-v2 payloads. Public callers never supply signed raw envelopes,
authority booleans, native CIDs or an alternative journal.

| Intent component | Required meaning |
| --- | --- |
| Destination | Complete existing account/network/workspace/Space/logical/native reference, current borrowed owner generation/run, original journal binding and document identity class. |
| Native baseline | Exact original epoch/seed, native frontier and projection revision, target block/native canonical hash, and native selection precondition. No local AddSeq/ApplySeq is a cross-peer CAS token. |
| Scene and selection | The original host write owner captures scene/document identity and selection generation synchronously before enqueue. It revalidates before dispatch and drains admitted work on retirement. Go validates native selection/baseline; it cannot attest UIKit focus. |
| Quote | Exact UTF-8 quote bytes, exact source range and scalar boundaries. The original literal/inline codec must preserve quote semantics, including Hebrew, combining marks and punctuation. Unsupported formatting is refused before reservation. |
| Association | An explicitly tagged original Torah or Annotation Exchange source witness with its original IDs/revision and opaque bytes. The source witness is not replaced by a newly invented canonical reference. |
| Operation | Original structural journal operation identifier and complete intent fingerprint. A claim operation ID or annotation UUID retains its existing grammar/domain; an explicit receipt correlation does not replace either identity. |

A source witness may prove exact captured bytes without proving that an
external corpus is still current. Where the original provider exposes a
revision, preserve and validate it through that provider's existing contract.
A capture hash from Annotation Exchange is not a fabricated corpus revision.
An absent source-currentness primitive must be reported explicitly.

### Native admission and target resolution

Native preparation must independently check the original document class,
actual native account/network/Space, complete creation-v2 or source-v1 proof,
current writer ACL and every original structural fence. Source-origin identity
must not become the current requester or a UI namespace.

The compound payload contains a bounded deferred target referring to an
original birth ordinal (or an already-existing exact native target). Only the
original signed group supplies the final block ID. A native parser and reducer
must resolve it after verifying that same change, then publish the association
with the quote as one group outcome. A caller-supplied final block ID, a UUID
substitute or an unverified DTO cannot establish the target.

Original claim encoding and field validation should be reused. If a lower SDK
layer needs them, perform a narrow mechanical extraction with compatibility
tests and an unchanged original facade; do not create a parallel parser or
accept a caller-provided validation callback. The deferred-target form is a
new, explicit grammar because the old complete claim requires the final block
ID already to match its payload.

## Association authority and preservation

The proposed document-local effect needs its own carrier discriminator and
proof. A native read API must return its original operation identity, actual
change CID, final native block ID, exact source payload and current whole-group
outcome. The existing association repository then needs an explicit adapter
that consumes this proof from the same owner. An unused DTO would not complete
the feature.

For the bounded first version, association edits/removal remain unsupported
unless their typed compound rules are implemented and qualified. Insertion
must define operation collision scope and duplicate handling; it must not
inherit the canonical bundle's Space-wide collision or observed-removal
semantics merely by reusing a field name. No automatic migration or alias
between the two carriers is implied.

| Existing Otzaria value | Preservation rule |
| --- | --- |
| Annotation identity [A01–A03] | Keep original registered UUID/CloudKit identity or original registered legacy alias and namespace, including `otzaria.annotation.backfill.v1`. Never mint a replacement UUID for the same annotation. |
| Source anchor [A04] | Preserve exact `bkId`, `contentId`, page/part, backend locator, ranges, context bytes and any existing diacritized range. |
| `TextLocator` [A05] | Preserve backend, workKey and original `legacyLine` or `canonicalRef` variant. No invented canonicalRef for a legacy line. |
| Provider revision [A06] | Preserve the original revision; the existing adapter deliberately refuses a conversion that would discard it. |
| Annotation envelope [A02–A03] | Retain original bytes, unknown keys, rich body/version and metadata. Original SQLite text bytes, integer strings and floating-point bit patterns are not JSON-number normalization opportunities. |

Native canonical content, unknown block fields and original ordering remain
opaque and intact except for the explicitly admitted field changes. Payload
size limits remain native limits: an oversized source envelope is an explicit
unsupported/capacity result, never a truncated association or flattened note.

### Version transition and existing data

The first candidate is new compound insertion only. Existing canonical bundle
claims are read through their original authority and are not rewritten,
deleted or mirrored by enabling this capability. An older editor must retain
the complete signed compound payload and present it read-only/unsupported
when it cannot preserve its semantics.

Moving an existing association between carriers requires a separately
versioned, explicitly selected migration: preserve original claim/envelope
bytes and native provenance, define one active authority, prove target
readback before activation, and define a reversible return path without
minting new annotation/source identities. The existing Annotation Exchange
ledger may coordinate a proven transition; it cannot make two native writes
atomic. No such migration is implemented or advertised by proposal 0.1.0.

## Durability, uncertainty and replication

Preparation owns the exact serialized intent and first signed candidate in
the original durable journal. It does not publish a quote or association.
Commit appends that exact original candidate only after current native fences.
A changed intent under the same operation is a collision; changing CAS or
minting a new operation is not automatic recovery.

| Observation | Permitted claim |
| --- | --- |
| Durable original prepared reservation | Ready for the original commit path; neither effect has been applied. |
| Verified signed native change durably stored locally | Historical local commit for the correlated compound intent; no remote durability or final convergence ACK. |
| Current native whole-group outcome | The quote and association are currently accepted together, or both rejected/conflicted; includes the observed exact native frontier. |
| Lost response / unavailable original proof | Unresolved. Status is read-only and must not reprepare, refresh CAS or append. |
| Peer receipt / cold reopen | Verify the same native CID, intent and source bytes; independently read the current outcome. A historical receipt cannot overwrite a newer projection. |

Concurrent offline groups may have different historical local receipts while
the original reducer selects a current outcome. A losing quote birth must
not leave a live association and a losing association must not leave its quote.
This is a required new replicated invariant, not a property established by
the existing ordinary group tests.

## Required implementation ownership

| Owner | Narrow original-engine scope before enablement |
| --- | --- |
| PRO-02 native core | Additive typed compound grammar/parser/reducer and prepared-journal integration near `internal/structural`, `internal/object/structural_editor_group_*`, `internal/crdt`, `internal/migrationintent`; actual original capture/UTF-16/position helpers in `any/internal/editor/structural_keyboard.go`. No second storage engine. |
| PRO-02 claims/native adapter | Original `any/internal/pinkha/claims` / `derived` validation reuse, explicit document-local read adapter, bound HTTP/native capability and exact receipt mapping. Canonical bundle v1 guard stays strict. |
| Source-proof owner | Coordinate typed source envelope recognition, complete full/stream proof, pending/current-state rules and capacity fences. New grammar is never admitted by a generic dataset allowlist. |
| PRO-02 Host/SDK | Same borrowed application/workspace, original structural journal, original write-owner lifetime, typed prepare/commit/read-only status, opaque payload preservation. No extra Go runtime. |
| G3 / PRO-03 / original provider owner | Agree the association authority, supply original source witness and scene/selection contract, then consume the versioned native proof. No consumer may synthesize the transaction from two old writes. |

Scope must be agreed before production implementation: document-local carrier
versus a larger canonical-bundle cross-tree protocol. The proposed local
carrier does not remove that decision.

## Required new acceptance before advertising the capability

- One original native transaction inserts exact quote semantics and its
  association, yields one correlated signed proof and survives an actual
  owner/process reopen with the original journal.
- Stale scene/selection, bad UTF-16 boundaries, changed native baseline,
  wrong scope, retired owner and revoked current writer fail at their proper
  admission boundary; no partial quote or association.
- Exact retries recover the original envelope/CID; changed input collides;
  unknown acknowledgement never triggers blind replay.
- An actual newly born block resolves from the original CID/ordinal.
  Exact source IDs, unknown payload fields, native canonical bytes and Hebrew
  content survive readback. Both original source identity classes stay distinct.
- Two original peers concurrently edit offline, reconnect and agree on complete
  group outcomes without duplicate births or orphan associations. Historical
  local receipt and current outcome remain distinguishable.
- Capacity checks precede new append; unsupported source formats/fields remain
  preserved or explicitly refused. Run only affected original encrypted-path
  controls and relevant original parser/journal controls.
- The actual original editor and all consuming hosts use the negotiated
  contract and refresh from its native events/readback. Product acceptance
  remains with PRO-03.

No test, native build, runtime/profile selection or application acceptance was
performed for this documentation packet. Existing native, network, editor and
Annotation Exchange receipts retain their original scopes.
