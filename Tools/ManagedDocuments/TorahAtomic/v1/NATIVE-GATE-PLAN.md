# Proposed native quote qualification — not dispatched

This is a bounded **SOURCE-ONLY gate plan**, not a test receipt. New fixture
methods below are to be authored and reviewed against the coherent source
pin before the first compiler/test invocation. No current method is relabeled
as testing the new native quote service.

## New methods

1. `TestTorahQuoteActualANYStorePreparedReopenAndCompoundRead`
   in `any/internal/pinkha/migrationnative/torah_quote_store_test.go`.
   Reuse the original actual ANY Store, source/creation fixtures, seed/epoch
   services and protected first-operation journal. Cover creation-v2 and
   source-v1, original before/after-last placement, explicit three directions,
   exact host-origin escaped literal quote, opaque existing canonical cells
   and bounded immutable asset. Prepare, close/reopen the real Store, recover
   and commit the same prepared operation without recapture. Require two
   native record IDs, exactly one rooted quote/effect, same full original
   source bytes, no repeated native head on exact status/retry, and old v2
   read/generic write refusal after the new carrier. Local receipt and current
   whole-group outcome remain separate assertions.

2. `TestTorahQuoteNativeSemanticPrefixAndCapacityRefusals`
   in SDK `internal/object/torah_quote_native_test.go`.
   Reuse original signed native fixture/tree/codec. Exercise exact visible
   mismatch, formatted/marker input, wrong original style/direction, changed
   selection or neighbor/parent guard, orphan carrier, generic header, source
   scope, cancelled work and aggregate prefix-work exhaustion. Include a
   genuinely signed losing variant with malformed native semantic join: it
   must still refuse full proof. Refusals precede private reservation/new
   native append; no fabricated order/AddSeq or relaxed native limits.

3. `TestTorahQuoteNativeOperationClosureHasOneBirth`
   in the same new Object fixture file.
   Use original signed envelopes with distinct actual CIDs and the same
   immutable operation, then changed-intent variants delivered through the
   original native tree route. Check complete operation closure and deterministic
   whole-group outcomes, no loser/duplicate birth, exact source payload,
   original rooted projection and cold replay. This is a signed native
   component gate; it does not claim an OS process or two-device network gate.

4. `TestTorahQuoteNativeSourceReaderDowngradeAndRevocation`
   in SDK `internal/object/torah_quote_reader_test.go`.
   Reuse original full signed source bootstrap, actual bound native Store
   scope and signed ACL builders. A source-origin writer creates/commits a
   quote; the original ACL then downgrades that same account to Reader.
   Prove new complete quote read and constructor/cold replay succeed, while
   prepare/payload/final append still refuse as actual insufficient write
   permission. Signed removal must deny read. Include ACL-head movement during
   read and no recursive-lock deadlock. Do not fabricate another source owner,
   permission context, current boolean or stored snapshot.

## Separate new bound HTTP / original association observation method

`TestTorahQuoteHTTPOriginalClaimsAndReadObservation` in
`any/internal/server/handlers_pinkha_torah_quote_test.go` should use the original
`structuralHTTPNativeFixture`, real source/seed/epoch/quote services and bound
authentication. It must prove strict unknown-contract/path/binding rejection,
exact capture/prepare/commit/status/read responses, small ACK retention and
post-compound original canonical object-claims GET + document-target proof.
Original target+bundle SSE must invalidate for a target-only compound and for
a canonical-only claims append, preserving the separate observation identities.
Reader downgrade/revocation needs actual signed ACL, not a mocked read flag.
This method is separately staged if its fixture work would expand the first
component gate; it is mandatory before claiming the consumed association bridge.

## Directly affected original controls

| Package | Exact selector | Why its input changed |
| --- | --- | --- |
| SDK `internal/migrationintent` | `TestStructuralEditorGroupJournalFirstEnvelopeAndColdRead` | Shared original format-selected journal worker must retain old first-envelope/durability behavior. |
| SDK `internal/migrationintent` | `TestStructuralEditorGroupJournalImmutableCollisions` | Same original operation namespace must still reject changed old intent and not adopt the new grammar. |
| SDK `internal/crdt` | `TestEditorReplayProjectionRollsBackCellsHeadAndOrdinaryMetadata` | Shared original replay transaction now has two closed entry formats; rollback remains whole. |
| SDK `internal/crdt` | `TestEditorReplayProjectionRequiresActualNextPositionAndClosedTrigger` | Old entry must retain its strict trigger and original progress/ambient-transaction refusal. |
| SDK `internal/object` | `TestStructuralEditorGroupPreparedFirstEnvelopeMatchesActualReplay` | Original prepared worker now chooses a closed grammar; old signed first-envelope/readback behavior is directly affected. |
| SDK `internal/object` | `TestStructuralNativeEditorInlineMatchesOwnedSwiftCases` | Private format-observation bit must leave original displayed bytes/marks/editability unchanged. |
| SDK `internal/commitguard` | `TestManagedSourceStructuralGuardRechecksFinalACLFrontierAndStoredPair` | Shared source proof gains an explicit read entry; existing final writer/ACL/frontier/pair checks must remain strict. |
| Any `internal/editor` | `TestAllocateRun_Monotonic` | Original allocator implementation moved mechanically; old public function delegates to it. |

The already-executed four pure DATA tests are not rerun merely because new
wrappers exist. Their original `1e82060` receipt remains separate. Unchanged
old source, network, asset, migration, 37/49-method, Apple and renderer cohorts
are reused with their exact input qualifications; none supplies new quote
acceptance credit.

## Execution controls to freeze after fixture review

Use the original native four-module root `go.work`, Go 1.27.4, existing Ubuntu
module/race caches, `GOMAXPROCS=2`, `-mod=readonly`, `-p=2`, `-count=1`, `-race`
and exact anchored selectors. The Any process uses its original `mobile` tag.
No dependency/lock or capability change is allowed to make the gate pass.
Freeze the exact clean source, full tracked closure, all module/workspace
locks, toolchain, selected methods, capacities and runner before a sole durable
background dispatch. Preserve first failure, actual log/result/PID/exit and
before/after source closure; obtain root release before dispatch.

The final exact selectors and input receipt may change only for a concrete
fixture/API finding reviewed before execution. This document is not permission
to run a broad package suite or an unchanged cohort.
