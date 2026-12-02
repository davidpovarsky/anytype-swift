# PRO-02 original owner handoff

Source intake: Pinkha **7779cdddcf058e0d6a4aef54c76f790589a03424**.
Actual router implementation: **f54d14379f73dc9bc55041b50fa9d105df7825f1**.
This records observed source boundaries. It is not a runtime acceptance receipt.

## Canonical Hanlin application materialization

The actual existing application materializer is
`Tools/Hanlin/application_source.py`, with the tracked
`Tools/Hanlin/application-source.json`. It delegates to the unchanged original
Hanlin installer and preserves the sole destination `Dependencies/Hanlin`.

At the Pinkha source above, this original contract pins
**9e35545895e5da16fc7f8e961ee6d42cc75e2140**, lists thirteen application products,
and requires **20 input entries: 19 package manifests + application_products.json**.
The corresponding Python validator explicitly enforces those counts.

PRO-02's published isolated Hanlin source is
**f74bf45fc848674b0c647d832364959ed4bff66f**, tree
**ffbd37039e31b9d6ddc2e7d3caf67c5472363fc1**.
Its actual canonical generator receipt contains **21 input entries:
20 package manifests + application_products.json**, 125 targets, 613 application
Swift source files and zero remaining local package edges. It exports the
`HanlinTorahTools` product from the same root `HanlinSDK`.

Changing only the revision is insufficient. The old contract would reject the
additional manifest, lacks the required `HanlinTorahTools` product, and pins
other original source/bootstrap hashes that differ. In particular its required
`HanlinApplicationHostModel.swift` exists in the P1 application integration
but is absent from the isolated P2 source. P2 is not a replacement for that work.

### Exact isolated P2 source inventory

| Original path at f74 | Bytes | SHA-256 or state |
| --- | ---: | --- |
| `Package.swift` | 95974 | `e65b29b9713a5dc193ba7c2dee765e7a06f252aae7304cb753aed7c993b6c2bd` |
| `docs/agent-sdk/unified-package-manifest.json` | 4220 | `4695a32356f58f6ed9940d8aabc6bef0a125657fdcaf731b6267cb050f9847d4` |
| `Scripts/SDK/generate_manifest.py` | 22018 | `73d329c5c15e31b8ada48cb941a022cfc1f9979e0af527e585a6130a9048bdff` |
| `Scripts/SDK/install.py` | 20736 | `a3d48015fe40ac67c3e375fbfdf0404cd77c83ae17fdb6e01f975d5c868b4463` |
| `Scripts/SDK/native_artifacts.py` | 50426 | `7aff0e079a3aa88bf68ff25323adae910fb15e43494754b4cf66caf412774334` |
| `Packages/HanlinAgentSDK/Sources/HanlinAgentCore/HanlinAgentSession.swift` | 51868 | `4432b78a014f44b24a988c2a91ab03cc3cf1042076ab3b10123b484b756700f0` |
| `AI_HLY/Downstream/SDK/HanlinApplicationHostModel.swift` | Absent | Original P1 host implementation must be retained by the coordinated merge. |

The missing P1 host file is an explicit merge dependency, not an instruction to
remove the source guard. The installer itself remains byte-identical to the
current original contract; the native artifact helper and AgentSession differ
and require their actual owners' coordinated source review.

### Manifest input changes relative to the current app contract

| Original path | Difference | SHA-256 at f74 |
| --- | --- | --- |
| `Packages/HanlinAppExtensionsSDK/Package.swift` | Changed from existing app contract | `80a359d58e32f583f7423cf96e9cc00b8e0870ab9d9b241f241ae1e6c0fa410a` |
| `Packages/HanlinPlatform/Package.swift` | Changed from existing app contract | `b9a0f78cdd43aab5af95e5fb2923fad23b6876e94c71b714e5493a394d002b82` |
| `Packages/HanlinPresentationSDK/Package.swift` | Changed from existing app contract | `db133b158e2ae3e3bae6502c9050eb0ed7fc62ecdc36a822433b8de5d05cea98` |
| `Packages/HanlinTorahTools/Package.swift` | New package manifest | `68ece5098dd877a8b7159f25583a3baa9807bc5ff7435b407cde89f37cf3eb7d` |
| `Packages/HanlinWidgetSDK/Package.swift` | Changed from existing app contract | `e904096c9681b865223482549521137854e5da1c9a69cb0e7100760a592f1658` |
| `Scripts/SDK/application_products.json` | Changed from existing app contract | `07eebc7047243bce4953ebac936863d3b570b5d843e97e34472941d21f042933` |

PRO-03 must combine the original P1/P3 work and this P2 contribution, run the
original generator on that coherent source, then update the SAME application
contract's revision, complete input/hash set, source/bootstrap evidence, product
list and **21/20** cardinality guards. The merged source may have additional
owner changes; its generated receipt is authoritative, not a mechanical copy
of this isolated source table.

The historical `Tools/Hanlin/source.json` four-package profile remains pinned
to 2aeabcff4035ae1c2b2171a884e977faea7005c5. It is not repurposed to represent
the complete application. No competing package graph or materializer was added.
The parent owns source qualification; no P1 full-application SDK/native gate
was repeated for this intake.

## Existing native quote insertion and the missing atomic operation

The current `installReadOnlyTorah` contribution exposes read, search and cite.
The following original APIs were inspected before deciding whether a quote
mutation could truthfully be attached.

| Existing original owner and path | Actual callable behavior | Why this is not yet the required quote mutation |
| --- | --- | --- |
| `Modules/PinkhaTorahPresentation/Sources/PinkhaTorahPresentation/TorahEditorSession.swift` | `installInsertionHandler(_ handler: (TorahSourceTransfer, String?) async throws -> String)`; public Inspector insertion action returns Void. | The handler returns a block ID. It accepts neither the captured native revision nor an operation/receipt identity. |
| `Anytype/Sources/PresentationLayer/TextEditor/EditorPage/EditorPageViewModel.swift` | Private `insertTorahSource(_:targetBlockId:)` uses the original `blockActionService.add` or `blockService.addFirstBlock`. The quote body is the provider text. | This is the actual editor path, but it does not return an atomic conditional insertion plus association receipt. PRO-02 did not modify this upstream-owned implementation. |
| The same original `TorahEditorSession.insert` implementation | After native block insertion, independently calls `associations.addAssociation`; explicitly reports `partialInsertion` and uncertain state if metadata fails. | Two original operations can partially succeed. Existing text is deliberately not deleted as rollback. |
| `Modules/PinkhaAnyHost/Sources/PinkhaAnyHost/AnyNativeBlockCreator.swift` | `ensureBlock(_:authorize:onNativeConfirmed:)` uses the real existing protected creation journal and original native block ID. | `AnyNativeBlockCreationIntent` and its native body have no expected document version/selection check or source-association operation. Durable block creation alone does not establish `atomicRevisionMutation`. |
| `Modules/PinkhaAnyHost/Sources/PinkhaAnyHost/AnyEditorDocumentStore.swift` | `prepareTextEdit(_:blockID:inlineMarkdown:)` and `apply(_:lease:authorize:)` perform real conditional edits to one existing block and return `AnyBlockEditReceipt`. | It edits existing text, with no atomic quote block creation and source-association insertion. Its optional current readback is correctly distinguished from native acceptance. |
| `Modules/UnifiedDocumentsSDK/Sources/UnifiedDocumentsSDK/ManagedDocumentsAdapter.swift` | `prepareTextEdit(in:blockID:text:operationID:)` and `apply(_:) -> UnifiedEditResult` use original managed identity, owner, CAS and native acknowledgements. | Current capabilities explicitly describe one existing block. They do not advertise `structuralEditing` or a combined Torah association mutation. |
| `Modules/UnifiedDocumentsSDK/Sources/UnifiedDocumentsSDK/ManagedDocumentsNativeExtensions.swift` | Existing actions are properties/trash/restore; the text operation is separately defined by the original adapter. | No supported atomic insert-and-associate action is exposed here. |
| `Modules/PinkhaAnyIntegration/Sources/PinkhaAnyIntegration/AnyTorahAssociationRepository.swift` | Existing `prepareMutation` / `commitPrepared` authorize and retain the original association operation. | Committing the relationship separately does not make the preceding editor mutation atomic. |

### Concrete request to original UD-G3 / native editor owner

Task: **1221057425238990**. The missing callable must use the original native
editor and operation journal, accept the captured expected document revision
and native selection, carry the exact resolved Torah source/edition/profile/
generation association with the freshly verified quote text, and produce one
correlated durable native receipt for that operation. Original native consent,
account/Space/scene ownership and cancellation/reconciliation remain final
authority. A thrown/unknown post-dispatch outcome must remain uncertain.

The requested adapter is not a new permission, transaction, document identity,
relation store or write engine. Once the original owner supplies that executable
operation, the existing `HanlinTorahNativeQuoteInsertion` callback can attach it
to the same catalog/executor. Until then a Void UI action, a draft edit, two
separate successful calls, or a fabricated revision cannot be reported as a
confirmed atomic quote write.

## Validation status

- Source readback and exact original path/hash intake: performed.
- Router `git diff --check`: passed before f54.
- Eight focused original-router tests: authored; parent owns the single Native run.
- Native quote mutation or actual user data writes for this intake: not performed.
- Full app materialization, original P1 model/store/native gates and physical
  device acceptance: not claimed by these source findings.
