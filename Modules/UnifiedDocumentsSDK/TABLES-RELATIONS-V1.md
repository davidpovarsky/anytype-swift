# SDK 0.1.6: native table source and one relation value

This additive API revision binds two separate native contracts to the existing
account/run-bound client, workspace owner, StructuralDocumentStore and protected
StructuralIntentJournal. It creates no second native engine, document owner,
upload store, journal, property database or background retry queue. Production
mutation capability activation remains false. Source compilation and the new
Swift tests are **NOT_RUN** at this source handoff.

## Original native contracts

| Surface | Exact native contract | Scope |
| --- | --- | --- |
| A: table | `pinkha-complete-table-source-v1` | Replace the exact raw source of one existing original ANY Markdown table block. |
| C: relation | `pinkha-structural-relation-value-v1` | Replace the ordered value array of one current synced native relation property. |
| Window read | Existing `pinkha-torah-quote-insertion-v1` | Original `AnyTorahQuoteRead`, complete canonical block bytes and native read fences. |
| Property read | Existing `pinkha-torah-native-v1` / `canonical-editor-module-v1` | Original property/catalog reader, current native target proof, explicit application policy, unknown/orphan preservation. |

A is bound to native `48a9dc700e6357ef9629ac4c1d7b146d0660772b`, whose
original Store cases passed separately. It is a table **source** editor. It does
not expose Heart table cells, row/column topology or a Swift Markdown parser.
The compiled original ANY validator remains authoritative for the native source
form, protected rows/ancestors/markers, full future fold and all encoded limits.

C production is bound to the immutable native R3 snapshot
`29ccf630546b3219b1ffe8d4f4ffdc25c07282800d2f218d7e761f6097e05d9b`:
the public DTO is `32a76fb39575fce578bf0b970be4f337bd9e42d877bfd32a9e7707962d03cc6d`
and original record mapper is
`1c070427479d6d4ebb4bc84799d690030b424b4aae7a2bea7ddd3a7533747373`.
The final native Store qualification/commit is a separate prerequisite; this
Swift source does not infer it from the frozen production bytes or partial test
results. The versioned dynamic-Items addendum is
`f9ec52f6b29372399721fc633d630b57ce3170fec49499f0f8d896dd873b1a5c`.

That addendum permits an actual `Items=null` only when the original locked
native definition resolver proves a same-Space undeleted dynamic owner. A
registered nil or present non-string Items remains refused. Swift retains the
actual definition bytes and null comparison; it neither synthesizes Items nor
accepts a caller Boolean as a definition or write authority. The original
compiled descriptor still validates strings, native references and cardinality.

## Public entry points and independent reads

`ManagedDocumentsAdapter.readNativeStructuralWindow(_:epochCID:)` uses the
original `torah-quote/read` route and `AnyTorahQuoteRead` decoder. A caller must
supply a genuine nonempty epoch comparison, not an invented empty discovery
token. `readNativeStructuralProperties(_:policy:catalog:)` and
`readNativeStructuralPropertyCatalog(_:policy:)` use the existing
`AnyNativePropertyStore`; policy is a required explicit argument.

These methods first resolve the existing signed document reference and borrow
`service.documents.owner`. They check the captured account, Space, owner
generation, native engine run and managed-object permission before and after
the read. Revocation or cancellation prevents final delivery. They do not open
a writable StructuralDocumentStore or structural journal. The two read
capability views are independent of all A/C/general mutation activation flags.
The original property reader retains its target, type/collection, current
record and definition fences. Its snapshot's `canWrite` field does not activate
the new C mutation contract.

`withNativeTableSource(_:journal:_:)` and
`withNativeRelationValues(_:journal:_:)` are separate writable borrows. They
require the existing structural editor mode, exact native service declarations,
their own runtime-qualified/activated pair, and the existing general runtime
and keyboard activation gates. Each actual native phase checks current service,
capability, account/run and authorization again. A previously returned
capability or captured proposal grants no future lease.

## Immutable input and original dispatch

The eight new routes are POST only:

```
/v1/pinkha/bound/spaces/{space}/objects/{object}/structural/complete-table/{capture,prepare,commit,status}
/v1/pinkha/bound/spaces/{space}/objects/{object}/structural/relation-value/{capture,prepare,commit,status}
```

No new read route, arbitrary suffix, HTTP method or definition-editing route is
admitted. All existing route decisions and the original account/run request and
response ACK checks are preserved.

A's public operation contains the exact block ID, captured raw source and raw
replacement. Native capture returns the original v2 Group: one whole captured
row guard and one text write, with no birth, consume, move or inverse. Swift
validates the closed wrapper and exact immutable joins, retains all opaque guard
bytes, and passes the Group unchanged to the original shared group dispatcher.
It does not derive anyenc values, native positions or row versions.

C contains `OwnerID`, `PropertyID` and the complete ordered `Values` array.
Duplicates remain in order, and `[]` means an empty value, never an unset.
Native capture supplies the exact row digest, owner kind, full definition
canonical bytes/hash, original ordered definition heads, and original optional
value bytes. The request contains **no Group**. The original native worker signs
the original objects dataset/version. Its public receipt has relation-v1
grammar and `NativeRecordIDs == [objectID]`; it does not claim editor births or
complete-window admission.

Each operation has one caller-chosen immutable operation ID, epoch, captured
projection/frontier and original object identity. The proposal's original
StoreID/account/Space/object/operation binding is retained unchanged. Unknown
fields in the underlying canonical block or original property snapshot remain
owned by native storage; a typed API does not normalize or drop them.

## Recovery and ACK semantics

`prepareTableSource` and `prepareRelationValue` first reserve the immutable local
capture in the existing protected chain, then obtain and retain one genuine
read-only native proposal. Every prepare attempt uses status first. The named
`resumeTableSourcePrepare(operationID:)` and
`resumeRelationValuePrepare(operationID:)` express explicit caller intent to
replay that exact retained proposal after status. No error kind/message becomes
proof of native absence. There is no automatic recapture, CAS refresh, new ID,
background loop or commit after an unknown preparation.

The original native Prepare loads the same journal key before signing. Exact
replay returns the first retained record; only native's internal absent-row case
can create a first candidate after all current fences. Corrupt/colliding
contracts, changed input, changed StoreID, revoked scope or stale original CAS
fail closed. Prepare is not an append. Commit is a separate explicit method and
requires the verified first native record returned by status.

The original bound sender synchronously retains a received response in the
same protected journal before any awaited delivery/lifetime check. All retained
record observations must keep the first signed identity: ChangeID, raw/payload
digests, original binding, epoch/seed, projection, parents and record IDs.
A later native error or unavailable current read cannot erase a prior positive
ACK. Uncertainty and unconsumed retention credit never expire by wall time.

A becomes `verified-provisional` only after the genuine current complete read
has the original native applied-provisionally outcome and exact table source,
with a matching currently observed native receipt. A signed record alone is
not an accepted current table projection.

C's `commitRelationValue` reports signed record presence separately from value
verification and keeps the local intent pending. To verify it, the caller uses
`readRelationValue(operationID:policy:)` with the actual application policy.
It brackets the original property reader with original complete-window reads
and checks the immutable object/Space/epoch/seed and owner/run. It compares only
the operation's selected ordered value, while returning the **complete**
original snapshot, catalog, definitions, raw unknown/orphan fields and current
permission fields.

An inaccessible/hidden/unsupported current row or failed read preserves the
signed ACK and leaves the intent unresolved. A different current value can be
recorded as a current-read conflict; it does not mean the historical append
vanished. A previously retained terminal readback remains immutable. Later
reads can report a different current value without rewriting that historical
proof or claiming it is currently verified.

## Finite full-row journal accounting

The physical chain and original limits are unchanged: 1 MiB per serialized
record, 32 MiB total, 4096 records, and at most 64 observations per entry.
Ordinary entries omit `tableRelationRetention`. All old ordinary/asset JSON
encodings and the existing asset plan algorithms are unchanged.

Only the two closed A/C journal kinds receive the additive optional retention
plan. It uses the same finite row-credit shape in the original chain. The
global accounting sums outstanding asset and A/C promises. Another operation
cannot spend unresolved credit. A phase spends its own reserved row rather
than counting that credit twice; no timer releases it.

Before local reservation, native mutation dispatch and proposal binding, the
planner measures the actual full request/proposal/plan and repeated serialized
rows. Successful ACK forecasts use the closed native receipt and existing
identity/digest/frontier bounds, never an arbitrary guessed reply length.
Forecast objects are local size measurements only and are never persisted as
native evidence. A genuine read-only capture that is too large to bind is
refused before Prepare while retaining the original local capture and ID.

C readback is a separate read-only action. The actual complete snapshot,
catalog/definitions, rows and explicit policy are measured together with the
original ACK and full terminal row. They are atomically retained only if the
same row/global budget fits. There is no silently truncated snapshot or
fabricated reduced proof. A predictable capacity refusal keeps the prior
pending entry and signed ACK available; actual I/O failure or an unexpected
oversized ACK preserves the original journal poisoning/uncertainty behavior.

## Source and validation scope

This revision changes thirteen approved Foundation/SDK leaves only. It does not
modify Anytype, consumers, original property readers/policy, native Go, package
graphs/locks, runtime artifacts, the original protected metadata-file class,
or production native capability flags. All eleven methods in the 0.1.5 Host
cohort remain byte-exact. The existing public external-consumer test changes
only its expected version literal from 0.1.5 to 0.1.6; a separate uninvoked
ordinary-import compile witness covers the additive public methods.

New focused tests are source-only and **NOT_RUN**. They cover closed A/C
wire/opaque bytes, independent public reads with all mutation flags false,
native account/run route fences, exact cold prepare replay, retained first ACK,
explicit current property readback and policy, full-row capacity refusal,
shared chain credits, and unexpected oversized-response poisoning. Their HTTP
fixtures supply synthetic transport data and make no native acceptance claim.

No table-cell editor, relation target-liveness proof, reverse-link write,
definition edit, type/membership mutation, unset operation, cross-object atomic
transaction or generic schema-editing capability is added. Native artifacts,
Apple compilation, original UI acceptance and consuming-application acceptance
remain separately qualified work.
