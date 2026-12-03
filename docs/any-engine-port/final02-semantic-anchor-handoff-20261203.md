# PINKHA-FINAL-02 — shared semantic-anchor and structural-editor handoff

Source baseline: `dfed8b31e11e0358d8199032fb2fc2fc14a541ac`.
UI correction: `d2cb5c59da8e5f6fc1f174d505b6b6fc7ad3e5eb`.
Conversation: `conv-f931f7eba54641b19f21fe164692c345`.
Owner: PINKHA-FINAL-02 structural/anchor worker, `agent-23d3abb4ad17425299209273e08e5e9e`.
This document identifies the existing shared contract for FINAL-01/03/04 and OTZ-FINAL-04. It does not introduce a second anchor format or certify runtime acceptance.

## One durable identity

Use `PinkhaSemanticTextAnchor` from `Modules/PinkhaKit/Sources/PinkhaKit/Editor/PinkhaSemanticTextAnchor.swift`. Version 1 contains the exact UTF-8 Space ID, exact UTF-8 object ID, and UUID. Its canonical native link is:

`pinkha-anchor://v1/<base64url-space>/<base64url-object>/<lowercase-uuid>`

Only the canonical ASCII serialization is accepted. An unknown version, foreign Space/object, malformed/reserved URL, or ambiguous occurrence is an explicit refusal. Never fall back to a block link, quote search, old block ID, or saved offset. The public equality/hash implementation preserves exact identity bytes.

Persist source associations with `TorahSemanticAnchorAssociation` in `Modules/PinkhaKit/Sources/PinkhaKit/Torah/TorahSemanticAnchorAssociation.swift`: `customMetadata["pinkha.semanticTextAnchor"]` contains `{version: 1, marker: <canonical marker>}`. Its storage location is the enclosing object (`blockId == nil`); the association item keeps its independent ID. Do not derive a different association identity for each resolved fragment.

## Capture and resolve through native content

Selection `NSRange` values are transient UTF-16 capture data. Capture requires valid complete grapheme boundaries and no overlapping ordinary link or existing anchor. Ordinary composition/edit ranges are scalar-safe UTF-16; Hebrew combining marks may be edited independently without normalization. `PinkhaSemanticText` is not Codable and carries no durable offset store.

Heart uses `AnytypeHeartSemanticAnchorService` and `PinkhaHeartSemanticAnchorClient.page154()`. The marker remains in the original native protobuf link mark, with the whole native text and original mark collection retained. `PinkhaSemanticAnchorSelectionCoordinator` owns the real original `TextViewWithPlaceholder` selection, input owner, current model, lease, confirmation and delivery. Cancel does not mutate; Create uses the native source/owner-checked operation.

Any/Anytwo uses `AnySemanticAnchorCapture`, `AnySemanticAnchorDocument` and the existing `AnyInlineMarkdown` codec. `prepare` checks the actual read generation, engine start, native version, exact text/native row and current Space/object. Native conditional writes and readback remain authoritative. Initial capture acknowledgment requires exactly one fragment at the actual captured block; later resolution may legitimately span fresh physical block IDs.

FINAL-03/04 and TorahInspector consumers use `TorahSemanticAnchorResolutionHandler` from `Modules/PinkhaTorahPresentation/Sources/PinkhaTorahPresentation/TorahSemanticAnchorResolution.swift`. Each invocation must obtain a complete current authorized native document. The shared resolver returns `resolved([Fragment])`, `missing`, or `ambiguous`; each fragment is a transient current block ID/range/text tuple. Multiple fragments are accepted only in adjacent native document order, with the preceding fragment reaching its block end and the following fragment beginning at zero. Unsupported or unreachable copies cannot be discarded to fabricate uniqueness.

## Structural edits and atomic save boundary

The existing consumer is already in the baseline; do not recreate it:

- `Modules/PinkhaAnyHost/Sources/PinkhaAnyHost/AnyStructuralEditorContract.swift`
- `Modules/PinkhaAnyHost/Sources/PinkhaAnyHost/AnyStructuralDocumentStore.swift`
- `Modules/PinkhaAnyHost/Sources/PinkhaAnyHost/AnyStructuralIntentJournal.swift`
- `Modules/PinkhaAnyUI/Sources/PinkhaAnyUI/AnyStructuralEditorPresentation.swift`
- `Modules/PinkhaAnyUI/Sources/PinkhaAnyUI/AnyStructuralNativeEditor.swift`

The actual endpoint base is `/v1/pinkha/bound/spaces/{spaceID}/objects/{objectID}/structural`. Consumer discovery requires all original contract identifiers plus native `runtimeQualified == true` and `keyboardActivated == true`. These gates remain unchanged by FINAL-02. A source DTO, successful compiler, or mocked HTTP response does not qualify them.

`AnyStructuralKeyboardInput` captures exact displayed draft bytes, UTF-16 selection, block/previous block identity and source hashes, signed projection, native frontier and local draft revision before dispatch. `AnyStructuralDocumentStore` owns the real current account/run binding and operation session. Keyboard capture produces one prepared signed group; the journal retains the first full request and complete captured input before Prepare/Commit. Pending responses reuse that exact input and operation identity. The consumer never composes separate POST/PATCH/delete calls into a simulated atomic edit.

Pending, conflict and verified provisional results remain distinct. Only a fresh native signed whole-group read, exact text readback and actual native birth IDs may clear matching drafts or return focus. Untouched/newer drafts survive. Undo/Redo derives an inverse from the retained native applied receipt; no local-only inverse can certify an uncertain save.

## Remaining gates and ownership

| Boundary | Current source fact | Owner / required result |
| --- | --- | --- |
| Original Heart editor | Existing upstream `KeyboardActionHandler` uses `setAndSplit`/`merge`; native Page154 adapter exists | FINAL-02 runs mounted original-editor acceptance with shared producer supplied by FINAL-01 |
| Any structural consumer | Source exists and refuses unqualified native capability | FINAL-01 supplies genuine qualified native service/HTTP results; FINAL-02 accepts mounted UI |
| Rich marked structural content | `supportsPlainKeyboard` requires empty marks and exact raw/display text; existing child surface is not full original-editor parity | Preserve markup and complete original controls before accepting this product gate; never enable rich editing by removing guards |
| Clipboard identity | Native copy/paste must not clone the reserved semantic-marker identity | FINAL-01 owns native clipboard correction and affected native proof; FINAL-02 must use that original route, not a UI sanitizer |
| Semantic source/Inspector | One marker and one association metadata format already exist | FINAL-03/04 and OTZ-FINAL-04 consume the shared resolution handler and current permissions |
| Physical iPad | No physical-device execution in this worker | NOT_RUN until real device evidence |

Existing component receipts are retained; this worker did not rerun or reclassify them. Full Page154/mounted selection, before/inside/after editing, split/merge, clipboard, Undo, refresh and cold reopen remain subject to their original product gates.

## Focus and Unicode correction shipped as source

The three-file correction in `d2cb5c59` rejects broken UTF-16 replacement or resulting selection before NSString mutation/retained IME proposal. It reuses `AnyNativeFocusCoordinator` in the existing structural child, replacing synchronous responder acquisition from render/layout with one deferred handoff fenced by model, epoch/projection, writer/content and exact source. User input, leaving the view and recovery cancel stale focus. No new editor, native data format, capability flag or storage operation is introduced.

Required actual UIKit selectors for the structural worker's isolated Mac2 run (the root owns full original-app/UI4 execution):

- `AnyNativeMarkedTextTests` — five affected retained methods plus two new cases:
  - `testMarkedProposalRejectsHalfSurrogateRangesBeforeRetainingADraft`
  - `testMarkedEmojiRejectsInvalidRelativeSelectionBeforeUIKitMutation`
- `AnyStructuralUIKitBoundaryTests` — three existing affected boundary methods.

The existing focus coordinator implementation is unchanged. Its original source-bound component receipts may be reused; execution of these selectors and full mounted product acceptance must be recorded separately. At publication of this handoff they are NOT_RUN for the new source.

## Original Heart selection entry point for authoring hooks

The existing `PinkhaSemanticAnchorSelectionCoordinator.bind(_ textView: TextViewWithPlaceholder)` installs `textView.pinkhaSemanticAnchorAction`, a current-range closure `(NSRange) -> UIMenuElement?`, and `textView.pinkhaSemanticAnchorOpenURL`, a `(URL) -> Void` closure. It derives the current block and input owner from the exact containing `TextBlockContentView.pinkhaSemanticAnchorContext`, reads `textView.textStorage.string`, and captures the live `selectedRange`. The coordinator keeps both preparation and mutation private so consumers cannot bypass the current-model, input-owner, lease, permission and confirmation checks. Its service boundary is `prepareVisibleSelection(anchor:blockID:visibleText:selection:lease:) async throws -> PinkhaHeartSemanticAnchorPending`, followed only after explicit confirmation by `apply(_ pending:) async throws -> PinkhaHeartSemanticAnchorVerifiedCapture`. Source navigation delegates to `model.torahSession?.presentSemanticAnchorSources(anchor)`. A new authoring sidebar should reuse these closures/session paths; it must not call the native write directly with a stale range.
