# Original-owner Torah compound bridge — source candidate

This checkpoint is source only. It has not been compiled or run. It does not
activate the structural editor or qualify a native runtime. The native DATA
input is `c75b58a713b20f6fd215c96134c99fe52efee7ba` (required inline capture
declaration after direction DATA `1e82060cc5b69ddc04d714799ec23d4beda95b9b`
and initial `e02da733fab7757b9800f2884cf003ada174e049`) on the original native source
`2d52239d1e6fce1a76c3eaee5cfd4ec283f8bffb`. Those native declarations do not
yet establish an implemented or qualified service. This Swift source starts
from `7af892605d412cdd12d34e4a440ae080e93eee3c`.

## Consumed service boundary

`AnyDocumentPresentation.init` supplies a read-only
`AnyHostTorahQuoteAssociationReader` to the existing
`AnyTorahAssociationRepository` when the original managed control channel and
the existing personal-navigation account/run binding are present. It passes
the same repository through `AnySessionTorahAssociationRepository` to the
original Torah editor service. The original initializer signatures and the
canonical-only repository initializer remain intact.

The new public `listTaggedAssociations(objectId:spaceId:)` on that SAME session
adapter returns `AnyTorahAssociationListing`. Its entries distinguish:

- `canonicalBundleV1`: an unchanged original `TorahStoredAssociationRecord`.
- `documentStructuralQuoteV1`: an original signed compound effect, current
  whole-group outcome, final native birth ID, exact captured source bytes and
  source digest. An original Pinkha codec display payload is optional and
  stays alongside that native proof.

No compound becomes an untagged canonical record, even when its Pinkha display
payload decodes. The original export/import type and canonical record/op32
formats are unchanged. Structural operation IDs retain their separate op64
domain. A quote-only reference has no annotation UUID; existing Annotation
Exchange UUIDs, namespaces, aliases, CloudKit bytes and complete opaque envelope
bytes are preserved when supplied.

The existing `listAssociationRecords` method now consumes the complete tagged
read when this bridge is installed. It returns original canonical records only
when no compound carrier exists in the selected document. Any compound,
including a losing or inactive historical candidate, causes a typed refusal.
It cannot disappear because a legacy array cannot represent it. PRO-03 must
intake the additive tagged method and retain its proof before activating a
consumer UI. No PRO-03, Inspector, reader or Maktabah files are changed here.

## Native read authority and completeness

All calls borrow the existing application session, captured native
account/network/run binding and cancellation/generation fences. No engine,
writer Store, journal or index is opened for association reads.

The original authenticated `GET managed-documents/{objectID}` class observation
selects the path. It derives the class from the stored native root and signed
source bootstrap and rechecks the current reader before delivery. An explicit
false class retains the original canonical path; false is not an assertion
that every other native class is encrypted. A managed class requires the
existing exact `managedDocumentEditorMode` capability and observation. Only
explicit native `legacy` mode permits canonical-only listing. Structural mode
requires complete `torah-quote/read`; missing routes, partial history, unknown
epochs, unsupported capabilities, corruption and transport errors all refuse.
No error or 404 is interpreted as an empty compound list.

The five exact POST roles under the original bound structural route are:
`torah-quote/capture`, `prepare`, `commit`, `status`, and `read`. The original
outer response envelope and account/run headers remain required. Read uses
empty `EpochCID` only for native read-only discovery of the verified active
epoch. It never calls writer-only discovery to obtain a reader epoch.

The original structural block/canonical/style parser has one closed internal
additional grammar: `pinkha-torah-quote-insertion-v1`. Its default remains
strict original v2. Canonical anyenc bytes are not parsed or recreated by a new
Swift codec. Every effect is joined to the same complete original Editor
outcome; a currently active target must be the original native birth for that
effect's CID. Later legitimate text edits do not rewrite the historical quote
bytes or become evidence that the old operation committed.

Canonical claims still use the original complete collision closure and pure
canonical fold. Structural reachability comes from the original current
Editor, not an untouched legacy row. The two observations retain separate
native document frontier and canonical readiness/projection domains. This is
not a cross-tree atomic snapshot. An unsupported original source format stays
visible as a tagged unsupported entry with all original bytes; it is never
silently discarded or projected as a different locator format.

## Original source and direction DATA

The source-capture contract is `pinkha-torah-source-capture-v1`. Its three closed
insertion encodings preserve original serialized bytes:

- `pinkhaSourceQuotePayload` uses the existing Pinkha source payload codec.
- `otzariaTextLocator` retains the original persisted locator representation.
- `otzariaActionTextRef` retains the distinct original action representation,
  including its optional catalog/data revision fields.

Provider revision bytes, source-anchor bytes, source snapshot hashes and rich
editor revisions remain separate domains. Native signing proves the captured
bytes belonged to the compound; it does not attest an external corpus revision
or register an annotation alias. The original provider/scene owner must still
validate source currentness, focus and selection before dispatch.

The source capture has the native 64 KiB aggregate bound, and quote text has a
separate 64 KiB bound. There is no truncation. `SourceCaptureBytes` is retained
as emitted by native and hashed directly; Swift does not re-encode Go JSON to
invent a source digest. Nil versus empty original byte vectors is preserved.

`QuoteDirection` is required on the capture, signed Compound and effect. It
uses the original `natural`, `leftToRight`, `rightToLeft` spellings. The original
gesture maps transfer `rtl` / `ltr` / otherwise to those values before capture.
Direction is not inferred from an opaque source payload. Native capture keeps
the original quote style. Capture's required `QuoteInlineUTF8` is produced only
by the original `AnyInlineMarkdown.escapeLiteral` and must also fit the original
64 KiB raw-text bound; escaping can therefore refuse a larger visible request.
Native uses its original inline parser to prove exact visible text and absence
of formatting marks. The original Group birth retains those inline bytes;
Compound adds no duplicate inline field. This Host does not construct a
birth Group, choose a physical ID or implement a parallel inline parser.

## Prepare, commit and recovery

`AnyStructuralDocumentStore` adds `prepareTorahQuoteInsertion`,
`commitTorahQuoteInsertion`, `torahQuoteInsertionStatus`,
`retainedTorahQuoteInput`, and `readTorahQuoteInsertions` on its existing owner.
The original busy/drain/cancellation mechanism and original protected
`AnyStructuralIntentJournal` remain the sole caller-intent storage.

The capture constructor retains comparisons from the original complete read, visible UTF-16
selection, explicit direction, source bytes, quote bytes, original op64 and
new-block placement. Placement is before an explicit native target or after
the last visible block. It is not an inline replacement or caret split.
Native recaptures and verifies all original guards and allocation independently.

Mutation capability is checked before reserving an intent. The original
structural qualification/activation gates and new quote gates must all be
true. Declaring a service interface or installing this source does not change
those flags. The capture request is then durable, and the exact returned
Binding+Compound is bound immutably before native prepare. Capture cannot
append; its full response is not duplicated into every journal entry. The
complete original input is retained once, under the original 1 MiB per-record,
32 MiB aggregate journal limits. Inputs that cannot fit are refused before
prepare; those limits are not widened.

Prepare, commit and status use the SAME original bound input. Resume never
generates a new operation, refreshes a CAS, reselects an epoch or allocates a
new target. The final block is obtained only from the original native record
IDs: birth ordinal zero is `NativeRecordIDs[1]`. A signed reservation before
append has an ID but is not an observed native record or a successful edit.

Received bound prepare/commit/status responses are synchronously retained
before the original session's later lifetime await. Native may return a
historical receipt together with an unavailable current read or an effect
error. The public result preserves both. `NativeRecordObserved` establishes
the historical record observation; a current `ready` summary separately
requires the exact whole-group outcome and signed frontier. Conflict remains
representable. No local receipt is a remote-replication or final-global ACK.

A terminal journal entry is immutable. Later status reads use its exact input
without appending to or rewriting that terminal entry. The retained native
observations remain accessible through `retainedTorahQuoteInput`. The old
keyboard/inverse resume methods explicitly refuse a quote entry rather than
reinterpret it as an original v2 Group.

## Deliberate limits of this first bridge

The original UI structural-deactivation check is unchanged. New typed read
capability is distinct from qualification: `torahQuoteContract` and
`torahQuoteGrammar` must match, `torahQuoteServiceAvailable` must report the
actual interface, and the native candidate keeps `torahQuoteRuntimeQualified`
and `torahQuoteActivated` false. Older managed profiles lacking the exact mode
or quote service refuse the explicitly installed new bridge; they do not get
an unbound/legacy fallback.

Legacy mutation APIs refuse a compound-bearing document before canonical
append and again at their existing authorization callback. They cannot update,
remove or shadow the new carrier. A typed compound mutation/removal contract
is a separate future operation, not a conversion into a canonical claim.

Existing canonical watch APIs are retained only for the original immutable
non-managed class when this optional reader is installed. A managed canonical
watch alone cannot observe a new compound frontier. It therefore refuses,
even after an empty current read. A joined current listing stream remains a
required product gate, using original canonical events plus original
structural/mode invalidation, the same generation and cancel-and-await owner.
Snapshot-only support is not complete live UI support.

## Required focused acceptance before activation

No tests have run for this source checkpoint. The first review should cover
the exact native direction DATA pin, public symbol/dependency scope, immutable
journal input/ACK ordering, and the consumed tagged/legacy refusal paths.

After source review, proposed narrow gates are:

1. Exact new Engine route admission and DATA decoding against ORIGINAL native
   serialized fixtures: all three direction spellings, opaque UTF-8/byte
   capture, annotation absence, source/quote bounds, unsupported source display,
   invalid scope/grammar/hash/complete-closure refusal.
2. Original native/HTTP quote preparation, commit and status plus Host journal
   replay/cold reopen: same operation/input/CID/final block, effect+error ACK
   retention, a later edit preserving historical bytes, final-ACL refusal, and
   no recapture or echo. This requires a separately reviewed real-native
   acceptance entry; production false qualification flags are not overridden.
3. One original native canonical bundle plus compound document consumed through
   the actual session adapter: complete tagged entries, unchanged canonical
   records, losing/unsupported variants retained, legacy list/update/remove
   refusal before append, and current birth reachability from the original
   structural read.
4. Ordinary-import compile of the public source/listing/prepared-operation
   surfaces. Apple execution remains with the sole Apple owner; no duplicate
   owner, mock authority or broad unchanged baseline replay is proposed.

The native implementation, signed guarded activation, complete live refresh,
consumer tagged intake and real original UI journey remain separate pending
gates. This checkpoint claims none of them.
