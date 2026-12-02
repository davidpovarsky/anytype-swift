# Native compile repair and remaining gate

Status: **SOURCE_ONLY / NOT_COMPILED / NOT_RUN**.

## Retained first attempt

The frozen d975 source and original native-r1 inputs/results remain unchanged.
The one attempt, job_23c4837bdd07, exited 1 in phase 01. Exactly three selected
methods passed; no test FAIL or SKIP marker occurred. Eleven intended methods
did not run. The result SHA is
3233f60d81ae9f1579c21fa230747ecde549a4fe44a77657b546bac474f8d1e4;
the phase log SHA is
5815ee415d82e1ece8effe38d701d7411db9442938aaee2ee6fb203b3045cbb7.

Production correction 409d7d4cf0d44fb7a0e905385a446cbf523f759b separately
changes only the quote prefix-budget row access to epoch.seed.cells.nativeRows.
The original seed owner, admission guard, canonical bytes and charge expression
are retained. Its factual source note is COMPILE-R1-SEED-FIX.md.

## Explicit reconstructed test closure

The aggregate source includes references to editorRefreshOrdinary and
editorRefreshFaultDB in structural_editor_projection_replay_test.go, but no
definitions. Bounded inspection of the frozen embedded tree, its Git history
back to 75d80ae8's restored 49d16088 closure, the retained current1742/aff9be72
closure and the separate current5133 checkout found no original definitions.
The new structural_editor_projection_helpers_test.go is therefore an explicit
test-only reconstruction, **not byte-identical recovered source**.

The setup helper follows the existing real ordinary replay pattern in
structural_projection_test.go and structural_activation_replay_test.go:
projectionChange plus Controller.ApplyChange writes an ordinary row through
the real DB. It then checks the stored text, persisted LoadMeta counters and
Controller progress. It does not seed a fake metadata row or native envelope.

The fault helper embeds the original any-store DB and Collection interfaces.
Collection creation delegates to the real DB, and only the exact existing
editor-lifecycle fixture collection is wrapped. UpsertOne first performs the
real write with the original transaction context. Only a successful head write
invokes the supplied hook. The existing selected rollback control moves its
Controller counter there; the original final position check must reject and
the real transaction must roll back cells, head and ordinary metadata. No
error, successful result, stored body or transaction is fabricated by the
wrapper.

No existing test body, production CRDT method, storage API, module lock,
signing/ACL path or capability is changed by this helper commit.

## Finite successor selection: 12 methods

The original eleven unexecuted methods remain. Add exactly
TestEditorReplayProjectionCannotAdoptReadAheadCachePosition because it directly
exercises the reconstructed ordinary setup, actual row preservation, exact
persisted replay counters and original controller/DB close/reopen. This is one
affected existing control, not a new mirror test. The fault helper is already
covered by TestEditorReplayProjectionRollsBackCellsHeadAndOrdinaryMetadata.

### Phase 01: SDK CRDT and Object — nine methods

- TestEditorReplayProjectionCannotAdoptReadAheadCachePosition
- TestEditorReplayProjectionRollsBackCellsHeadAndOrdinaryMetadata
- TestEditorReplayProjectionRequiresActualNextPositionAndClosedTrigger
- TestTorahQuoteNativeSemanticPrefixAndCapacityRefusals
- TestTorahQuoteNativeOperationClosureHasOneBirth
- TestStructuralEditorGroupPreparedFirstEnvelopeMatchesActualReplay
- TestStructuralNativeEditorInlineMatchesOwnedSwiftCases
- TestManagedSourceReadStreamNativeSignatureScopeAndCompletion
- TestManagedSourceReadStreamDoesNotStopAtFirstAssetMatch

Use the original SDK module with only ./internal/crdt and ./internal/object,
one anchored regex containing exactly those names, and Go timeout 8m.

### Phase 02: SDK public Reader and vector export — one method

- TestTorahQuoteNativeSourceReaderDowngradeAndRevocation

Use SDK package '.', exact anchored selector and Go timeout 6m. The genuine
seven public vector roles and strict sourceCommit/gateInputSHA256/selection
binding remain as declared in NATIVE-GATE-PLAN.md. Root must provide a fresh
export parent/input and absent vector root for the actual successor attempt.
No vectors were produced by the failed R1 phase.

### Phase 03: actual ANY Store and allocator — two methods

- TestTorahQuoteActualANYStorePreparedReopenAndCompoundRead
- TestAllocateRun_Monotonic

Use the original ANY module, ./internal/pinkha/migrationnative and
./internal/editor, mobile tag and Go timeout 8m.

## Reused controls and dispatch boundary

The original two migrationintent journal controls and the commitguard method
passed on d975. Their source and production dependencies are unchanged by the
one Object field-path correction and the new CRDT _test.go helper. The helper
does not enter the imported CRDT production package. Those three methods are
not selected again.

Root alone may freeze and dispatch a reviewed successor runner. Preserve the
original four-module workspace, ten locks, exact Go1.27.4, race, readonly,
p=2, count=1, GOMAXPROCS=2, GOMEMLIMIT=2GiB and offline proxy. Retain the same
finite 900-second outer phase deadlines, exact owned-session drain and
stop-on-first-failure behavior. Derive the new source count from the committed
tree; do not reuse the d975 count or rewrite its input receipt.

Keep all raw logs, exact input/source/process/results and public vector
partials. Original t.TempDir cleanup remains unchanged; temporary component
DBs are not retained after normal cleanup. Within-test owner close/reopen is
not an OS-process restart. The HTTP fifth fixture, live network, Apple/Swift/UI,
full-grammar keyboard editing and production activation remain separate.
