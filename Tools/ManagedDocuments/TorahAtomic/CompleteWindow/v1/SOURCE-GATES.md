# Complete-window finite source controls

Status: **SOURCE_ONLY / NOT_COMPILED / NOT_RUN**. This is a proposed finite selection for root review. No runner, compiler, test, service or Apple process was launched by this source lane.

## Exact source lineage and retained attempts

The source branch is `experiment/pro02-structural-complete-window-native-20261202`, in `/mnt/development/projects/pro02-structural-complete-window-native-20261202`. It starts at frozen `d97506d0fa73cdd5df7a9a47325663f1104d57bd`, then incorporates exact reviewed `409d7d4cf0d44fb7a0e905385a446cbf523f759b` and `91ea7607c35983cc97919385579858cdd053b534` before this additive source.

The original d975 native-r1 attempt (`job_23c4837bdd07`) failed in phase 01 at compilation. Exactly three selected methods passed; no method emitted FAIL/SKIP; later phases did not execute and no public corpus was produced. Retained result SHA: `3233f60d81ae9f1579c21fa230747ecde549a4fe44a77657b546bac474f8d1e4`. Raw phase-log SHA: `5815ee415d82e1ece8effe38d701d7411db9442938aaee2ee6fb203b3045cbb7`.

409d corrects only the existing seed-cell owner path. 91ea supplies explicitly reconstructed test-only CRDT helpers and its finite successor plan. Those helpers are not byte-identical recovered source. Neither commit is itself compiler/runtime acceptance. Root/native_editor own the separate native-r2 runner; this source must not alter or be substituted into that frozen input.

## Three new methods

| Package / new file | Exact selector | Concrete coverage |
| --- | --- | --- |
| SDK `internal/migrationintent/structural_editor_complete_test.go` | `TestStructuralEditorCompleteJournalAdmissionSurvivesReopen` | Real original private DB, shared operation namespace, first reservation, both directions of old/new route refusal, quote-route refusal, exact close/reopen and immutable input collision |
| SDK `internal/object/structural_editor_complete_test.go` | `TestStructuralEditorCompleteNativeQuoteGuardsAndFutureBounds` | Actual signed managed root/ACL/tree/journal; direct factory-bypass attempts for quote type/split/consume/inverse; no reservation/append on refusal; prospective count and cancellation; complete retained signed collision variants during an ordinary edit |
| ANY `internal/pinkha/migrationnative/structural_editor_complete_store_test.go` | `TestStructuralEditorCompleteActualANYStoreEditingAfterQuote` | Actual original SDK/Store for creation-v2 and source-v1; pre-quote digest parity; quote insertion; paragraph edit/Return/backspace and same-ID quote body edit; complete unknown-field/effect preservation; prepared owner reopen; exact status/replay without a new head; old-route refusal |

The journal test's opaque fixture payload is deliberately only journal DATA. The Object fixture uses real signatures/ACL/storage but detached projection fixture plumbing, and labels its signed remote-input ingestion as a component test rather than P2P delivery. The ANY Store method supplies the actual public service/keyboard path. Owner close/reopen within a Go test is not an OS-process or crash restart.

## Five directly affected original methods

| Package | Exact selector | Why this candidate changes its input path |
| --- | --- | --- |
| SDK `internal/migrationintent` | `TestStructuralEditorGroupJournalOperationNamespaceAndForeignStore` | The original closed format validator admits one new pair in the same operation namespace; the old namespace/foreign-store checks must remain |
| SDK `internal/object` | `TestStructuralEditorGroupSourceOwnsEveryCellAndNeedsNoLocalWriter` | Original capture and the new complete capture share the locked guard extraction; the old reader path must not inherit the new writer/managed admission |
| SDK `internal/object` | `TestStructuralEditorGroupPreparedFirstEnvelopeMatchesActualReplay` | The same original prepared worker and receipt mapper now dispatch by the exact closed pair |
| SDK `internal/structural` | `TestTorahQuoteMixedWindowOneBatchAndLegacyRefusal` | The quote-aware fold receives one closed prepared ordinary-v2 candidate entry; strict old v2 refusal and the original one-batch output must remain |
| ANY `internal/pinkha/migrationnative` | `TestStructuralKeyboardActualANYStoreReturnBackspaceAndColdIntent` | The original keyboard calculations were extracted into one helper shared by the explicit full-window adapter |

These eight methods are a proposal, not a release or command execution. Do not repeat the unrelated source/asset/ACL/network/Apple cohorts. The existing d975/91ea gate receipts retain their exact source attribution; changed paths above require their own future evidence.

## Proposed package grouping

SDK module `any/.runtime-artifacts/sdk-source`, packages `./internal/migrationintent ./internal/object ./internal/structural`, exactly six methods:

```text
^(TestStructuralEditorCompleteJournalAdmissionSurvivesReopen|TestStructuralEditorCompleteNativeQuoteGuardsAndFutureBounds|TestStructuralEditorGroupJournalOperationNamespaceAndForeignStore|TestStructuralEditorGroupSourceOwnsEveryCellAndNeedsNoLocalWriter|TestStructuralEditorGroupPreparedFirstEnvelopeMatchesActualReplay|TestTorahQuoteMixedWindowOneBatchAndLegacyRefusal)$
```

ANY module `any`, package `./internal/pinkha/migrationnative`, `mobile` tag, exactly two methods:

```text
^(TestStructuralEditorCompleteActualANYStoreEditingAfterQuote|TestStructuralKeyboardActualANYStoreReturnBackspaceAndColdIntent)$
```

Before any future dispatch, root must approve the exact committed input and finite runner. Preserve original Go 1.27.4, the root four-module `go.work` (sync/heart/any/embedded SDK), readonly/offline module configuration, race checks, original cache, bounded parallelism and before/after source/lock hashes. This sparse source-authoring checkout is not a proven full compilation closure. Materialize missing original tracked modules from the same committed tree before a runner claims a full closure; do not create replacement modules or change locks.

All source controls, original test sources and lock hashes are recorded in `source-inputs.json`. Public complete-window DTOs, protocol identities and restrictions are in `CONTRACT.md`. There is no generated binding, exported corpus, active capability, runtime profile or publication from this source handoff.
