# W1 structural engine: W3 consumer contract and current evidence

The current W1 composition contains **827 SDK files plus 897 ANY files: 1,724 files, 18,515,062 source bytes**. The exact optional engine interfaces and their Store/Object implementations are present in this source endpoint. Native56 and journal68 behavior remains unrun; interface presence is not an activation decision. W2 owns the real editor/UI adapter, and W3 owns final application adoption.

The complete immutable matrix, source byte/SHA pins, exact four command regexes and required runtime joins are in Git blob **eca3b76cbe7cde946889a4f48d6699314484f050** (29110 bytes, SHA256 3f8e78c93b7213b7f779ae5152059ef22b1219d2f86bd7b9706b1beefe49e978). No active map or W3 final/SDK894 source was changed or represented as byte-equal.

## Existing consumer boundaries

| Boundary | Existing interface and actual owner | Meaning of a returned result |
| --- | --- | --- |
| Current projection and edit source | `space.StructuralEditorService`: `ReadStructuralEditor`, `ReadStructuralEditorSource`; actual objectService → Store Get/ColdRestore → locked Object | An owned observation of an independently verified signed current frontier. `CurrentSignedFrontierVerified`, `WholeGroupSemanticsVerified` and `AtomicallyPublished` describe that observation; `Provisional=true` and `CurrentWriterLeaseGranted=false` remain. |
| Current writer and durable preparation | `CaptureStructuralEditorPreparation`; epoch and group Prepare/Commit/Status methods through the actual Store generation and private journal | Capture checks the current Store writer without reserving an operation. Prepare never appends. Commit can append only the first durably reserved complete envelope. Status preserves the corrected durability barrier. |
| Historical ACL and sync | Native history capture, epoch verification and protected replay; current local writer checks remain on write admission | Historical author/ACL-at-change is distinct from the replaying account. A reader needs no originating signer or private journal, while signed scope, dataset, CID, header/body/version/epoch and deletion checks still apply. |
| Semantic anchors and binding lifecycle | Returned Blocks/Bindings/Lineage plus the existing canonical marker and v2 group grammar | Preserve exact space/object marker ownership and the defined UTF16/contiguous-boundary interpretation. A valid empty document can contain unavailable bindings; unavailable, retired and malformed are distinct states. Permanent native deletion cannot be undone into a resurrected row. |
| Exact Undo/Redo | Separate optional `space.StructuralEditorInverseService`: `ReadStructuralEditorInverse`, `CaptureStructuralEditorInversePreparation` | The engine derives the proposal from the actual applied signed receipt retained in the authenticated current window. The caller supplies a target native ChangeID, not a receipt as authority. Old guards/writers stay exact. Capture reserves nothing and grants no lease or candidate acceptance. |

The explicit contract string is **`pinkha-structural-editor-service-v2`**. The existing ordinary ObjectService and editor APIs are unchanged.

## Required consumer handling

1. Discover the optional interface and require the explicit contract. Application activation still needs W3's separate integration and runtime acceptance.
2. Treat a verified read as an observation of its returned frontier, not a progress token or a writer lease. Stored projection bytes and local counters do not establish current history.
3. Keep one stable operation identity and the complete captured input through Prepare, Commit and Status. An uncertain error can accompany a receipt; retain both and reconcile that same input. Do not create a replacement operation merely because the append reply was uncertain.
4. Treat `NativeRecordObserved`, `prepared`, `outcome-pending` or `stored-awaiting-current-read` according to their exact receipt semantics. Record presence does not make `ProjectionQualified`, a writer lease or global conflict finality true. Obtain an independent current read.
5. For Undo/Redo, submit the engine-built preparation input unchanged to the existing GROUP methods. Intervening edits, consumed receipts and permanent deletions may make its exact old guards refuse; do not rewrite those guards to current values.

Keep the typed public boundaries: `ErrStructuralEditorProtocol`, `ErrStructuralEditorUnavailable`, `StructuralEditorConflict` (which unwraps `ErrStructuralEditorRejected`) and `ErrStructuralEditorInverseUnavailable`, together with the propagated native error chain. No plaintext envelope or key is needed in diagnostics.

Read authority remains independent of the originating local account, but writes bind the actual Store generation, account, space, object, stable operation identity, epoch, seed, projection and parents. The new lifecycle-only local numeric domain is bounded through inclusive `min(2^53, Go MaxInt)`; these counters are never replicated ordering or authorization.

Protected replay is atomic for the protected group. A public cold replay may legitimately apply earlier ordinary rows before a later protected row refuses. No whole-history rollback is promised.

## Current exact production sources

| Layer | File within SDK | Whole Git blob |
| --- | --- | --- |
| Public contract | `space/structural_editor.go` | `7a5477d5a125ec210867bffd86a69830bc4fccf1` |
| Public inverse | `space/structural_editor_inverse.go` | `38ed38c3b80a351f3f6ba05320b0ab48340eb49d` |
| Actual service bridge | `internal/spaceimpl/structural_editor.go` | `46aa2f4214a1a6afe8a224ba660f522b8cfe0111` |
| Actual inverse bridge | `internal/spaceimpl/structural_editor_inverse.go` | `4ef1e7b730b2b5a38bc74d7d9a8fd9a285cb9055` |
| Store read/write boundary | `internal/spaceobjects/structural_editor.go` | `5dbb21c37952c2a53d698d4837babf20731c19c6` |
| Store inverse boundary | `internal/spaceobjects/structural_editor_inverse.go` | `585b49760e579837ee4da442e81fbdc483714629` |
| Current signed projection | `internal/object/structural_editor_projection.go` | `95f5a79d374a8f203cbd79712eed7adb34384f0d` |
| Protected replay | `internal/object/structural_editor_replay.go` | `00a67412ccf250fc50c0ba27553728403fe3d076` |
| Owned whole edit source | `internal/object/structural_editor_group_source.go` | `9d0d842b1349151aa9c1b94201c6e7bf449d8d7d` |
| Engine-built inverse | `internal/object/structural_editor_inverse.go` | `12bace18f203cefd62d767160bea54eea1691dcf` |
| Signed epoch verification | `internal/object/structural_editor_epoch.go` | `69b03145f15b2b62f16d401ba95b4863eec7c0f2` |
| Marker/UTF16 rules | `internal/object/structural_editor_inline.go` | `5bf9aff9a8e63ccb17d17650d5fcdd206a249c03` |

All twelve whole bodies were joined to the current winning rows of copy plan `3f03cc41b10ce1dfeb4a9193bafe016cb217a357`. Combined map: `b7fd27ae1e4dc17371d609f35ab0e26a17aa4492`; SDK map: `99c640567edea4134e0bea3eae2460353eb1e9b1`. The matrix also pins the journal, prepared producer, exact numeric transaction, native history, fold, materializer, v2 grammar, seed adapter and real ANY clone dependencies.

## Seven cohorts: exact 130-event accounting

| Cohort | Parents | Children | Events | Current evidence |
| --- | ---: | ---: | ---: | --- |
| Causal window | 6 | 0 | 6 | Separately qualified delayed audit of the original six observed passes |
| Group journal | 8 | 60 | 68 | NOT_RUN |
| Native epoch/groups | 13 | 14 | 27 | NOT_RUN |
| Exact local numeric transaction | 5 | 8 | 13 | NOT_RUN |
| Actual ANY editor clone | 1 | 5 | 6 | NOT_RUN |
| Object inverse | 2 | 5 | 7 | NOT_RUN |
| ANY inverse lifecycle | 3 | 0 | 3 | NOT_RUN |

The six causal events are supported by final qualification **`4063070ec91b4568658fd0c8eb63c9bf23a98a77`**, with all 28 joins true, normally retained at **`1634182dbaa0495498deba563bea2d2a807fdaf3`**. Separate job `job_a856097191fd` succeeded in 35.26 seconds with zero new Go/test execution. The original component job and first delayed audit remain failed. Its delayed present hashes are not invented original completion-time hashes, and it supplies no Cgo/native capacity grant.

Native56 metadata qualification **`d2dd2848d5fdbb835bac7bfca182eb35f7fdcd7d`** closes 943 records: six SDK test variants, one SDK space record and 936 ANY records. It ran zero test methods. Its normal carrier is **`61c71e0139dc6c2e0e5dbb022c6f1ed48e2cfb98`** on `codex/chatgpt-wave15-w1-native56-metadata-source-20261129`.

Independent model derivation **`31f7a5b6ba239fcbc0efcbb58b45900c2ffc8f30`** closes exact input and 42-part model reconstruction, not compiler acceptance. Actual syntax evidence remains syntax-only.

## Native56 owner and harness status

The frozen sequence **`adfe8ba1984ef808b0875f880386a898b40d51b7`** contains the unchanged exact selection regexes and four serial commands:

| Command | Module context | Selected package | Events |
| --- | --- | --- | ---: |
| sdk-object34 | SDK | `github.com/anyproto/any-sync-sdk/internal/object` | 15 parents + 19 children |
| sdk-crdt13 | SDK | `github.com/anyproto/any-sync-sdk/internal/crdt` | 5 parents + 8 children |
| any-editor6 | ANY | `github.com/anyproto/any/internal/editor` | 1 parent + 5 children |
| any-migrationnative3 | ANY | `github.com/anyproto/any/internal/pinkha/migrationnative` | 3 parents |

Logical flags remain `test -json -x -work -count=1 -p 2 -parallel=1 -timeout=420s -run <exact frozen regex> <package>`. This is not a standalone authorized command: `FROZEN_BINDINGS=None` deliberately blocks execution.

The unchanged policy requires ROOT 2 GiB plus 32 MiB admission reserve; DEV 512 MiB plus 1,152 MiB reserve; 640 MiB owned output and 512 MiB shared-cache growth caps; 3 GiB memory admission; 900-second main plus 90-second finalization within a 1,050-second outer bound; 450 seconds per owned command; two Go workers and GOMEMLIMIT 1 GiB. A current passing resource admission is still required.

Root's source/resource component peer **`8a526e070a0151d2fb42ff8f1f6e4ea32c846e07`** covers source copier `2b7653df4b5721aee2151969b1f8e276d591b650` and corrected resource owner `3717aad6bcafe9331c93e00b7a8a3c7f9529ebb8`. The aggregate owner must still join model/sequence consumers, exact current input bytes, actual GNU/tool closure, module-specific shared-cache/Cgo build evidence, required release evidence, all original process outcomes and final receipts. It must forbid f9 during STAGING, require source_stage_completed and phase OWNED, and recheck current absolute path anchors before every launch.

Shared net/runtime Cgo input and flag equality is recorded for reuse after actual GNU success; os/user adds exactly two source files, whose actual capture is qualified by **`907f3efadbe88ae7e38bcc081642d959ad4bfa1f`**. Their preambles do not independently qualify generated headers or tool behavior. The pure-Go fresh-cache causal191 audit cannot be promoted to this native56 module-specific Cgo/shared-cache acceptance.

The next owner work stays within these frozen interfaces and original limits. No W2 keyboard, split or merge UI facade is introduced.
