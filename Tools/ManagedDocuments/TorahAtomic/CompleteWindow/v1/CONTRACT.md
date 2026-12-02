# Complete-window ordinary editor admission v1

Status: **SOURCE_ONLY / NOT_COMPILED / NOT_RUN**. This document describes the additive native candidate, not an enabled SDK, UI or runtime capability.

## Source and purpose

This successor starts from frozen Torah native fixture source `d97506d0fa73cdd5df7a9a47325663f1104d57bd`, with the separately reviewed production correction `409d7d4cf0d44fb7a0e905385a446cbf523f759b` and test-only closure `91ea7607c35983cc97919385579858cdd053b534` as exact ancestors. The frozen native gate and its receipts are unchanged. The adjacent source manifest identifies this candidate's owned bodies and original inputs.

The original strict v2 preparation/read route cannot admit a document frontier containing a signed Torah compound. This candidate adds an explicit admission route for bounded ordinary editing against the complete quote-aware window. It uses the original structural Group payload, original journal, signed native tree and reducer. It does not reinterpret compound history as an incomplete v2 projection.

## Closed protocol identities

| Layer | Exact value | Meaning |
| --- | --- | --- |
| New public outer Contract | `pinkha-structural-editor-complete-window-v1` | Explicit complete-window admission selection |
| New private journal Contract | `pinkha-structural-editor-complete-window-journal-v1` | Immutable admission bound to the first reservation |
| Inner public Input.Contract | Original `pinkha-structural-editor-service-v2` | Existing Group input DTO |
| Journal Grammar and signed Group DataVersion | Original `pinkha-structural-editor-v2` | Original v2 candidate bytes and decoder |
| Complete current read Contract/Grammar | Existing `pinkha-torah-quote-insertion-v1` | Complete original Editor plus all quote effects |
| Public historical Record.Contract | Original `pinkha-structural-editor-service-v2` | Small original public signed-record observation |

The nested input is the original `StructuralEditorGroupInput`, including its complete immutable binding, seed, epoch, expected projection, parent frontier and Group. Its public type, wire fields and original encoder are unchanged. The outer contract cannot be silently inferred from that inner v2 grammar.

The private journal's existing fingerprint binds Contract and Grammar together with the original identity, baseline and payload hash. All three admissions use the same original collection and `structural-editor-group-v2/` operation key namespace. A first original-v2, quote or complete-window reservation cannot be adopted, replaced or rebased through another route, even if its operation ID and original v2 payload coincide. Original defaults remain original-v2.

## Public API and HTTP roles

The new optional `space.StructuralEditorCompleteService` has four methods:

- `CaptureStructuralEditorCompletePreparation(ctx, StructuralEditorCompleteCapture)` returns the complete current window, original whole-row guards and original Store binding.
- `PrepareStructuralEditorCompleteGroup(ctx, StructuralEditorCompleteGroupInput)` signs and durably reserves the first original v2 envelope after native admission; it does not append.
- `CommitStructuralEditorCompleteGroup(ctx, theSameInput)` uses the first reserved envelope and original guarded native append.
- `StructuralEditorCompleteGroupStatus(ctx, theSameInput)` reconciles that original reservation without calling capture or prepare, making a fresh intent, or refreshing its CAS baseline.

Go's original JSON field spelling is preserved. `StructuralEditorCompleteCapture` contains `Contract`, `ObjectID`, `EpochCID`, `OperationID` and `RowIDs`. Its result contains `Contract`, `Binding`, `Window`, `Guards`, `GuardLogicalBytes`, `CurrentStoreWriterCheckedAtCapture` and `CurrentWriterLeaseGranted`. `Window` is the existing complete `TorahQuoteAssociationRead`, not a reduced block or effect projection.

The mutation/status request is `{Contract, Input}`. The response is the small `{Contract, Record}` wrapper. Record IDs, raw/payload hashes, native parents, original state and observed-record flags remain the original native receipt; no complete Editor or source-carrier body enters the protected acknowledgement journal. The private native receipt retains its admission provenance for the mapper; a caller-constructed public DTO supplies no such proof or lease. The internal Object receipt uses `pinkha-structural-editor-prepared-record-v2`; the unchanged `spaceimpl.structuralEditorGroupOut` validates that internal receipt and maps its public `Record.Contract` to `pinkha-structural-editor-service-v2`. The complete wrapper does not alter that original public mapping.

All five additive roles are POST under the existing bound base `/v1/pinkha/bound/spaces/{spaceId}/objects/{objectId}/structural`:

| Suffix | Input | Effect |
| --- | --- | --- |
| `complete/capture` | `StructuralEditorCompleteCapture` | Current native capture and guards; no operation reservation |
| `complete/keyboard` | `{Contract, Request: original StructuralKeyboardRequest}` | Original keyboard proposal from a complete captured window; no append |
| `complete/prepare` | `{Contract, Input: original StructuralEditorGroupInput}` | Original first-envelope reservation |
| `complete/commit` | Exactly the same immutable input | Original guarded append or exact historical reconciliation |
| `complete/status` | Exactly the same immutable input | Read/reconcile of the original reservation |

The outer structural HTTP envelope, strict decoder, original 1 MiB request/16 MiB response bounds and actual account/run/Space/Object admission remain. Unknown contracts or mismatched bound identity refuse. Capability fields and all runtime/activation/keyboard qualification flags are unchanged. No Swift route or public activation is enabled by this source candidate.

## Current native authority and operation scope

Only the existing verified managed creation-v2 and source-v1 authorities are eligible. The new route does not admit encrypted or ordinary non-managed roots. It uses the same actual Store owner, current signed ACL, complete source/bootstrap proof, journal binding and native Object as the original path. Source-origin account/network/Space identity and historical signer requirements remain intact.

The initial shapes are deliberately finite:

| Requested effect | Native requirements |
| --- | --- |
| Paragraph body edit | One present text-cell write, one whole-row guard, original plain-text eligibility |
| Quote body edit | Same shape; actual effect birth/origin/ID remains; every unrelated cell and all historical quote/source effect data preserved |
| Paragraph Return | One text-cell write and one birth, one whole-row guard; original position allocator; birth copies every original non-metadata field except text/position |
| Paragraph boundary backspace | One text-cell write and one consume, two whole-row guards; actual adjacent rooted paragraph siblings; same parent; no consumed children; every unrelated field compatible |

Original inline parsing supplies eligibility: no observed formatting, source markers or marks; raw and display text agree. Byte and encoded-value limits remain the original limits. The original keyboard helper handles UTF-16 scalar boundaries, visible draft text, selection removal, text concatenation, focus and original allocation. Native preflight independently checks the resulting shape, current rooted rows, whole-row fields and quote ownership, so calling prepare directly cannot evade these restrictions.

Quote ownership comes from the complete verified effect's actual final birth ID and original row `OriginID`/`BirthCID`, including original lineage. A row's type string alone cannot erase that ownership. Native preparation refuses quote split, consume, inverse, type replacement or a quote body mutation combined with births/consumption. It also refuses moves, unsupported group shapes, restore births, semantic-binding targets, marked inputs and structural changes outside the initial paragraph forms. No association clone, retarget, inverse or migration is inferred.

For an admitted quote body edit, the original `ID`, `OriginID`, `BirthCID`, lifecycle `StateWriter`, active/deleted state, captured source bytes/digests, original quote bytes/direction and current whole-group effect outcomes are preserved. Only that same row's text cell and its original cell writer may change. `StateWriter` tracks lifecycle; an ordinary text write does not replace it. Unknown canonical content stays in the original cell/materializer path.

## Complete proof and shared worker

Capture and preparation retain the entire bounded signed causal window and all quote operation variants, including duplicates, losing variants and operation collisions. They use the existing complete fold, materializer, batch and digest. Before any quote exists, the new capture must yield the same original projection digest and blocks as the old v2 read; after a quote, old v2 capture/read/preparation still refuse the compound frontier.

The only new DATA fold entry accepts one explicit unpositioned original v2 candidate inside the complete quote-aware fold. It requires exact current native parents, empty local VersionId and zero AddSeq. No fabricated order, add sequence, caller checkpoint, alternate reducer, serializer, hash, index or projection store is introduced.

The original prepared worker still owns:

1. Complete immutable input encoding before journal/cache I/O, actual tree lock and current writer admission.
2. Exact current epoch/seed/frontier/projection and whole-row guards.
3. First original signed envelope, original journal transaction and durability barrier.
4. Whole-candidate preflight both before reservation and after joining any already-reserved first envelope.
5. Original current writer/frontier/controller-position fences and original prepared-context/final AddAll checks.
6. Exact stored-byte reconciliation and the original partial/outcome-pending receipt semantics.

The complete mode selects its journal pair and current-window preflight; it does not fork the signing, append, recovery or status implementation. Every prepare/commit/status still uses the original current-writer checks. The original current-reader quote listing remains separate.

An unappended status may repeat native proof and whole-state preflight against the retained original input; it cannot reserve, append or refresh its expected parents. A stored historical receipt is independent of a successful current projection. `NativeRecordObserved` means the exact record was observed locally, not that it is currently applied, remotely replicated, globally final or a new writer lease. Current outcomes remain available only through complete quote read.

## Resource and cancellation bounds

All existing native history, seed, structural group, field, raw/plain/codec/digest and journal bounds remain. The public wrapper accepts only the original fixed default budgets; lower limits are available only to the original Object component controls. The original future-history helper charges the actual candidate together with the entire current prefix before reservation and again before append. The source-specific final count/raw and ACL/storage guard remains authoritative.

Complete quote input verification reuses the existing aggregate causal-prefix limits: at most `1 << 20` ancestor visits and `64 << 20` charged logical bytes across every signed carrier, including losing variants. The candidate is included in the prospective window. The ordinary prepared complete fold is separately bounded by the original event/parent/group/value limits. Cancellation is checked during source proof, prefix walks, original materializer callbacks and before/after candidate fold. Exhaustion or cancellation refuses admission; neither condition yields a truncated window or an empty effect list.

## Acceptance boundary

Three new control methods and five directly affected original controls are proposed in `SOURCE-GATES.md`. They have not been compiled or executed at this source handoff. The parent d975 attempt failed at compilation and produced no public corpus; its three passing methods retain only their original scope. Reviewed repairs are explicit ancestors, not retroactive acceptance of that attempt. Bound HTTP delivery, complete-window Swift/UI intake, concurrent peer editing, process/crash recovery and production activation require separate actual evidence.

## Capability discovery successor

This additive source revision has exact parent `4344bafc1e4637d42a5ef60dcf0d53fa7d374dab`. That reviewed source, its manifest `e8ec6cfd891f653b8157a0a49e54ca7cd384edd79cde454556e9d169bf79ed17`, and its unexecuted gate plan remain retained at the parent. This revision adds only six capability response fields and corrects the public receipt documentation above; it does not change native Group preparation, replay, journal, ACL, status or append code.

| Additive field | Source value |
|---|---|
| `completeWindowContract` | `pinkha-structural-editor-complete-window-v1` |
| `completeWindowGroupGrammar` | `pinkha-structural-editor-v2` |
| `completeWindowReadGrammar` | `pinkha-torah-quote-insertion-v1` |
| `completeWindowServiceAvailable` | Whether the actual native object service implements `StructuralEditorCompleteService` |
| `completeWindowRuntimeQualified` | `false` |
| `completeWindowActivated` | `false` |

Source service availability is separate from runtime qualification and activation. Clients must require these exact contracts and typed flags; old v2/Torah capability fields, a missing route, or a transport error do not establish complete-window availability. Complete current reads separately require the original Torah quote read service. Existing capability fields and values remain unchanged. The original public Store connection still requires its runtime and keyboard activation gates; complete mutations additionally require their explicit qualification/activation. Native complete status remains current-writer gated even though it does not append. Current-reader access uses the separate complete quote read.

Only source/diff checks are included here. This revision has no compiler, method, HTTP, Swift, UI, process, peer or activation acceptance. The current native replay/budget diagnoses and any repair lineage remain separate; this capability revision does not relabel their outcomes. The future complete-window gate must capture actual public capabilities and complete proposal/receipt/read DTOs rather than treating the old seven-role quote corpus as complete-route evidence.
