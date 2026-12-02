# Finite replay-cohort source gate plan

Status: **SOURCE_ONLY / NOT_COMPILED / NOT_RUN**. Root owns review, coherent
source composition, actual resource admission and dispatch. No command in
this file is an execution receipt or an authorization to start a process.

## Repair selection: 21 top-level methods

There are **five new methods, two previously failing methods, and fourteen
directly affected existing methods**. The budget method is selected only at
its one failing aggregate subcase. The operation-closure method runs both its
unchanged-intent and changed-intent subcases because the replay dependency
changed. Existing methods and helpers are not rewritten to pass this repair.

### Original sync storage — three methods

Package `sync/commonspace/object/tree/objecttree`:

| Kind | Exact method | Required observation |
| --- | --- | --- |
| New | `TestGetAfterAddSeqRequiresSuccessfulIteratorCompletion` | Real native DB/query/iterator with injected step failure after one real row, close failure after EOF, exact callback precedence, and normal early stop. The wrapper delegates all real storage/filter/order/close operations. |
| Affected | `TestAddSeq_GetAfterAddSeq` | Original filter, actual shared AddAll sequence and iteration behavior remain. |
| Affected | `TestAddSeq_GetAfterAddSeq_Empty` | Genuine successful empty EOF remains successful. |

Use the original sync module and only `./commonspace/object/tree/objecttree`:

```text
^(TestGetAfterAddSeqRequiresSuccessfulIteratorCompletion|TestAddSeq_GetAfterAddSeq|TestAddSeq_GetAfterAddSeq_Empty)$
```

### Original SDK CRDT — four methods

Package `any/.runtime-artifacts/sdk-source/internal/crdt`:

| Kind | Exact method | Required observation |
| --- | --- | --- |
| New | `TestNativeReplayCohortCompletionKeepsStrictMembershipAndAtomicMetadata` | Exact ordered membership, no premature/nested/substituted completion, held durable floor, actual private-head mismatch refusal, protected counter bound, real metadata-after-write rollback and exact completion retry. Standalone acknowledged trigger remains stale. |
| Affected R2 pass | `TestEditorReplayProjectionCannotAdoptReadAheadCachePosition` | Original read-ahead cache is not replay authority; actual persisted position and cold reopening. |
| Affected R2 pass | `TestEditorReplayProjectionRollsBackCellsHeadAndOrdinaryMetadata` | Existing real dirty-write and moved-position rollback. |
| Affected R2 pass | `TestEditorReplayProjectionRequiresActualNextPositionAndClosedTrigger` | Original standalone CAS, next-position, complete trigger and ambient-transaction refusals remain strict. |

Use SDK package `./internal/crdt`:

```text
^(TestNativeReplayCohortCompletionKeepsStrictMembershipAndAtomicMetadata|TestEditorReplayProjectionCannotAdoptReadAheadCachePosition|TestEditorReplayProjectionRollsBackCellsHeadAndOrdinaryMetadata|TestEditorReplayProjectionRequiresActualNextPositionAndClosedTrigger)$
```

### Original SDK Object — thirteen methods, then one budget subcase

Package `any/.runtime-artifacts/sdk-source/internal/object`:

| Kind | Exact method | Required observation |
| --- | --- | --- |
| New | `TestNativeReplayCohortsKeepProtectedSiblingsAndReversedInsertion` | Actual signed sibling CIDs, lower native OrderId arriving later in separate native insertions, and original shared AddAll. One birth plus retained duplicate, exact native bytes, completed durable floor, same projection DB reopen and no new append. |
| New | `TestNativeReplayCohortsKeepEncryptedCausalBatchAndReadiness` | Genuine original encrypted parent/child submitted child-first in one AddAll, native parent-first order, original read-key/ciphertext witness, held floor and refused current reads during callbacks, final ready notification, exact authorized text and same-DB reopen. |
| New | `TestNativeReplayCohortsRetainIncompleteFloorAcrossNativeReopen` | Real first ordinary apply then apply failure; actual native ordinary/protected cursor failures after one row; same persisted old floor and omitted-sibling recovery. Empty cursor failure notification cannot recurse. |
| Prior failure | `TestTorahQuoteNativeOperationClosureHasOneBirth` | Both actual unchanged/changed-intent candidates retain full original outcomes/source/effects, with exact signed order and cold replay. |
| Affected | `TestReplay_AppliesWithCursorClosed` | Original cursor is closed before any apply. |
| Affected | `TestReplay_EndedContextStopsCursor` | Pre-ended context applies nothing and retains a gap. |
| Affected | `TestReplay_CursorErrorAppliesBufferedChanges` | Buffered ordinary rows still apply when the cursor fails. |
| Affected | `TestReplay_ApplyErrorOutranksCursorError` | Original error precedence. |
| Affected | `TestLocalWrite_CatchUpDispatchOutlivesRequestCtx` | Last committed catch-up dispatch survives request cancellation without a false gap. |
| Affected | `TestStructuralActivationReplayColdReaderBeforeBinding` | Actual activation replay before Object.tree binding, using original private verified history. |
| Affected | `TestStructuralActivationReplayHotObservationHasNoEditorEvent` | Original activation observation stays immutable and creates no ordinary editor event. |
| Affected R2 pass | `TestStructuralEditorGroupPreparedFirstEnvelopeMatchesActualReplay` | Existing signed prepared envelope and actual protected replay still agree. |
| Affected | `TestReplay_PlaintextSkipsForeignDataset` | Original plaintext class allowlist and tolerant foreign-dataset skip remain. |

Use SDK package `./internal/object` with one exact anchored alternation of
these thirteen method names. No other Object method is selected in that phase.

Then run only this original failing subcase in the same package:

```text
^TestTorahQuoteNativeSemanticPrefixAndCapacityRefusals$/^aggregate-causal-prefix-budget-includes-prospective-candidate$
```

The test retains its four-minute context. Its unchanged siblings already ran
in R2 and are not requested again for the fixture-only input change. No
timeout increase, fake history, journal bypass or production cap change is
part of this plan.

## Source, execution and retention contract

Use the original four-module `go.work`, all ten unchanged module/workspace
locks, existing Ubuntu caches and exact Go 1.27.4:

```text
/home/ubuntu/go/pkg/mod/golang.org/toolchain@v0.0.1-go1.27.4.linux-amd64/bin/go
SHA-256 de0ae3e082ce7599eae4fb69fa2ef1e43b8f31ffd3fce62cdf81930aa9005050
```

Keep `GOTOOLCHAIN=local`, `GOPROXY=off`, `GOSUMDB` enabled,
`GOMAXPROCS=2`, `GOMEMLIMIT=2GiB`, `-mod=readonly`, `-p=2`, `-race`,
`-count=1`, and finite existing `-timeout=8m`/900-second outer phase bounds.
Root may group compatible packages without widening the method set. Freeze
the actual final source/runner/input, derive its real required source closure,
and retain pre/post source plus lock equality. Keep original owned-session
identity/drain and stop-on-first-failure behavior. Every nested FAIL or SKIP
must be recorded and refuse qualification; a top-level PASS is insufficient
if any child skipped. No new controller family is needed.

Retain all exact raw logs privately, complete input/source/result/process
receipts, compiler failures and any public export partials. The fixture's
normal Go temporary-directory cleanup is unchanged and must be reported
truthfully. No artifact or result from R1/R2 is overwritten or relabeled.

## Preserved prior evidence and separately pending downstream gates

The two migrationintent methods and commitguard method that passed on d975
retain their original source/input receipts. This correction changes neither
their production workers nor their fixtures. R2's two source-stream methods
and inline mapper method retain their actual passes on 91ea; their stream,
signature, asset divergence and inline parsing implementation bodies are
unchanged. These are historical scoped receipts, not newly executed success
on this common-replay successor. The direct changed replay assertions above
are selected; broad unchanged journal, transport, network, asset and migration
cohorts are not requested.

The following three original methods remain **unexecuted** because R2 stopped
in phase 01. Root will compose their exact inputs with the reviewed repair and
any separately reviewed complete-window source before choosing downstream
execution, avoiding duplicate unchanged runs:

- SDK root: `TestTorahQuoteNativeSourceReaderDowngradeAndRevocation` and its
  genuine seven-role public DTO export.
- ANY `internal/pinkha/migrationnative`:
  `TestTorahQuoteActualANYStorePreparedReopenAndCompoundRead`.
- ANY `internal/editor`: `TestAllocateRun_Monotonic`.

Those three are not included in the 21-method repair count. Any future vector
export still requires an absent private root, exact final sourceCommit,
actual gateInputSHA256 and the original one-element selection. A corpus or
Swift qualification cannot be inferred from this source packet. HTTP626/800
and prior network/Apple receipts stay attached to their exact qualified
inputs; they do not qualify this repair, the complete-window successor, or a
new product artifact. All runtime/keyboard activation flags remain unchanged.
