# Any authority projection for the original EditorPage renderer

This directory adapts the current repository's original `BaseDocumentProtocol`,
`BlockInformation`, `MiddlewareString` and `TextServiceProtocol` to the existing
Unified Documents SDK. It is an in-memory rendering projection over the same
native Any document. It does not construct a Go engine, Heart session, native
account, storage owner, journal or second document.

## Source closure and integration

The new files are based on `fab3f66c778a72e8c3a5264ecc7b899468c02859`. They require
the additive current-source injection/local-event interfaces from
`061cb828708b08cc5d0ea3db7ba1c841cf747994`. The factory and target integration
belong to the original renderer owner. Historical `AnytypeOriginalEditor`
framework/Lib binaries are not substituted for this source closure.

All five new Swift sources and the nine focused component tests require the
explicit `PINKHA_MANAGED_ORIGINAL_EDITOR` build condition. The experimental
target must import the real UnifiedDocumentsSDK, PinkhaAnyHost and PinkhaAnyEngine
products. A default build with this condition absent does **not** compile or
qualify the managed renderer. Tests use an explicit `@testable import Anytype`.

Factory setup uses these internal seams:

```swift
let operations = try ManagedAnyEditorOperations(
    ownerGeneration: actualOwnerGeneration,
    engineStartedAt: actualOwnerStart,
    read: readThroughBorrowedOwner,
    save: captureAndSaveThroughBorrowedOwner,
    reconcile: reconcileOriginalIntentThroughBorrowedOwner,
    validate: validateBorrowedOwner
)
let document = try ManagedAnyDocument(reference: actualLogicalReference,
                                      operations: operations)
let text = ManagedAnyTextService(document: document)
let local = ManagedAnyLocalEvents(document: document)
// Inject document, text, localEvents: local, and localTextDrafts: local into the
// original current-source prepared renderer's complete dependency bundle.
```

Each operation closure re-enters the actual managed workspace operation scope.
The read closure returns the native snapshot for the exact logical reference.
The save and reconciliation closures have this signature:

```swift
@Sendable (UnifiedDocumentSnapshot, String, String, UUID) async throws
    -> UnifiedEditResult
// Arguments: original full base, native block ID, exact native inline source,
// and the original operation UUID. These are not a new document identity.
```

The factory must supply `localTextDrafts`. Its synchronous `textWillEnqueue`
callback runs before the original handler queues behind a predecessor write.
This is necessary to protect a later display draft from an earlier native ACK.
The existing Heart route's default callback remains nil and keeps its event
ordering. Managed `.setText`, style/loading/reload and other optimistic events
never enter Heart's global event bus or trigger a native refresh. A separately
authenticated change observation may call `receiveLocalRefresh(contextID:)`;
that method refuses to replace pending or undispatched input.

## Save, uncertainty and owner retirement

The production save callback must capture the full intention into the existing
owner-cached structural journal/outbox before any mutating request. It must use
`ManagedDocumentsOfflineQueue.drain(operationID:using:)`, introduced by
`fc23328172ab601eac0f2ce838c980044d1a46bf`, so this mount cannot dispatch another
document's queued intention. The broad queue API remains for explicit workspace
reconnect orchestration.

The model keeps the original base/UUID/block/source immutable during an admitted
operation. It exposes `pendingTextEdit`, `lastAcknowledgement`,
`undispatchedTextDrafts` and `retainedSnapshot` for explicit host recovery. Newer
never-dispatched UI values are separate from the native request and keep their
original base. A later ACK may update the retained native snapshot, but does not
publish a general model replacement over those values or rebase them silently.

`reconcilePendingTextEdit(operationID:)` is an explicit read-only status action.
The factory's reconciliation callback must call typed `reconcileTextEdit` with
the exact original input, or reconcile an already-attempted original outbox
request. It must never apply a captured intention, replace CAS, or retry a missing
operation. A targeted queue drain is read-only only after the selected entry is
already `attempted`; a `captured` entry must not be drained by this callback.
The model accepts only a historical mutation ACK for reconciliation, then makes
a separate scoped current read before clearing the pending UI intention.
Matching current text cannot acknowledge a lost operation.

`retire()` synchronously stops further admission. The parent managed lifetime
must register it on retirement and await `drain()` before releasing its owner.
Admitted writes remain registered until the actual callback completes. A known
receipt is retained even if current-state delivery subsequently fails. `close()`
refuses to silently discard pending or undispatched text. Durable native intent
recovery remains the original journal's responsibility; this in-memory model is
not a replacement durable draft archive.

## Explicit capability boundaries

| Surface | This adapter |
| --- | --- |
| Original renderer/model | Current original EditorPage types through injected providers; factory/mount qualification is separate. |
| Identity | Same logical UUID, native object/block IDs, account/workspace/Space, native owner generation and run. No invented annotation UUID. |
| Inline text | Native original parser; exact source no-op; scalar-safe UTF-16 ranges; bold, italic, strike, code and qualified links; bounded text-field patch only. |
| Existing semantic anchors | Original Pinkha marker identity and range transformation, with exact Space/object scope. No invented Torah locator or Annotation Exchange authority. |
| Text block display | Paragraph, quote, list and checkbox text projection; checkbox/style changes remain unavailable. Heading/code remain original `.unsupported` cells because the original UIKit converter synthesizes intrinsic bold/keyboard font marks and their native-source roundtrip is not yet qualified. |
| Unknown blocks/styles/ancestors | Original `.unsupported` cells; complete native snapshot and opaque responses retained. Children of an unknown ancestor are not edited. |
| Tables, images, files, relations and native objects | Preserved in the native snapshot; this projection does not supply rich mutation or pretend that generic text is equivalent. Native asset/relations APIs remain separate SDK capabilities. |
| Block structure, split/merge, checkbox, icon and style writes | Explicit unsupported errors, with no fallback to original Heart services. |
| Alignment and RTL | Existing original renderer's Hebrew/RTL policy plus qualified native alignment fields. A native forced direction override is retained but is not a newly implemented override of the original renderer's language policy. |
| Metadata/Hanlin | Original native metadata retained. No flattening, regeneration or claim of MiniApps mutation/navigation support. |
| Sync | No invented peer-convergence status or ACK from local events. Native change observations are supplied separately by the owner. |

Only handling and preview modes are admitted. This is not a nonterminal complete
rich-draft export/import API. The factory must hide or explicitly reject
unqualified original actions and must not resolve Heart services during managed
initialization or accessory construction.

## Verification status

Nine new component tests cover exact inline source/semantic identity, surrogate
range rejection and unsupported marks, opaque/ancestor preservation, wrong owner
rejection, intrinsic-font block preservation/refusal, early draft protection across ACK, immutable uncertain input and
read-only reconciliation, absent proof, and retire/drain behavior. Fixtures are
explicitly component data and do not prove native signatures or renderer parity.

At this source handoff these tests are **NOT RUN**: Apple compilation/test
dispatch is held for the single original-renderer build owner. Static source
review and `git diff --check` are recorded separately. Existing SDK/native R12
acceptance remains valid for its unchanged inputs; it does not qualify this new
projection or the genuine original renderer integration.

## Explicit complete rich original-editor mode

`AnyManagedCompleteOriginalEditorMount.openRich` adds an explicit source grammar
selection over the same original EditorPage, workspace, session, protected Store,
journal and worker. `open` retains the complete keyboard mode and its existing
Return/Backspace rules. The original public production capability checks remain
strict. The rich source does not qualify a native runtime or change any of the six
false production declarations.

The rich provider borrows `readRich` from the same Store. Each style observation is
joined by the native decoder to the complete original window's row order, block
ID, type and canonical-content hash. Canonical anyenc is retained, never decoded
or rebuilt by this UI. Unknown style, unsupported type/direction, heading levels
5/6, code-body/language editing and unrepresentable inline mapping remain refused
as a whole. The full native window and opaque payloads remain available in
`retainedState`; unsupported rows remain in the original renderer's read-only
projection. No heading level is collapsed into a different level.

Supported original routes are:

| Original control | Captured native operation | Scope |
| --- | --- | --- |
| UITextView accepted text / IME commit | `set-inline` | One scalar-safe raw-source splice verified against the exact original displayed input and marks |
| Mounted markup accessory | `set-inline` | Bold, italic, strike and inline code through the original preserving Markdown formatter |
| Original style sheet | `set-style` | Paragraph, heading 1–4, bullet/numbered item, checkbox and quote; explicit known-field patches |
| Original checkbox / alignment action | `set-style` | Actual checkbox state or explicit alignment, with all other known style keys preserved |
| Original single-block selection insert | `insert` | Empty paragraph after the actual selected native block; no locally generated block ID |
| Original single-block move | `move` | Same document and native placement; protected lineage, bindings and subtrees refuse |
| Original single-block delete | `remove` | Native nonfinal leaf policy; protected/unknown rows refuse |

`level`, `ordered`, `number`, `checked`, `pinkhaTextAlignment` and
`pinkhaAlignmentWasExplicit` can be displayed and changed only through these
closed routes. `pinkhaWritingDirection` is supported for absent/natural direction;
forced direction is refused, not guessed. `lang` is retained in native DATA but
has no captured original code-row mutation route in this tranche. A missing
native style key is not materialized into a native default by reading. Choosing
a new numbered-list style explicitly requests ordinal 1; an existing ordinal is
preserved. There is no automatic sibling renumbering.

The UI captures before launching its existing row queue or block-action Task.
Commands cannot replace a pending body/IME draft; concurrent rows and multiselect
mutations refuse instead of splitting into multiple native operations. Ordinary
text stays in the original coalescing row queue. A command in that row uses its
original mandatory segment. The original owner is acquired only at dispatch;
all tasks remain in its existing drain. Neither failed-write protection nor
attempt-token cleanup ownership is weakened. Rich-mode Return/Backspace is
explicitly refused; the separate complete keyboard mode retains its previously
reviewed captured grammar. Refused gestures are not automatically replayed.

A rich saved callback requires the actual retained request/proposal, verified
native signed record, original binding, successful current outcome, and a new
typed read matching the Store's exact current editor snapshot. An operation-
specific readback verifies the raw inline splice, exact style patch, native
relative placement, signed birth ID or consumed row, plus unchanged opaque rows.
Transport completion, local preview and `verifiedProvisional` alone cannot save.
A reopened pending operation keeps its immutable input/status; it cannot invent
a lost UIKit capture or deliver a historical receipt as a new UI save. Native
rich focus identifies a block but supplies no caret offset; this route never
invents a UTF-16 focus or native block/position identifier.

The explicit rich DEBUG fixture uses the distinct Host rich SPI, the same actual
fresh synthetic application and protected owner, and requires false declarations.
Common bootstrap and complete-keyboard SPI scopes stay separate. Source identity:

- Native source: `7fa218901fd30d56931903bb315c35dce34517b5`.
- Manifest: `1c6acffd0185350a20be86e2d1c0991fc976336b70ec074899fd47623e40e1d7`.
- Profile file SHA256: `ef29d0c74faec4d3b95cdf4bbc207461a593627a5e84943d53898447a87839c6`.
- Selector: `verified-unified-managed-complete-rich-v1`.
- Swift read/SPI prerequisite: `5d33d91bbcb96db434b09e1f0ad304a641a4ce65`.

The new selectors are source only, **NOT_RUN**:

- `ManagedAnyCompleteEditorTests.testRichDisplaySourceCapturePreservesRawUTF16AndRefusesAmbiguity`.
- `ManagedAnyCompleteNativeEditorTests.testActualOriginalCompleteRichCommandsAndProtectedOwnerReopen`.

The native selector uses real UIKit input plus actual mounted original view-model
and UIKit control/delegate actions, native records/readback and protected owner
reopen. It does not claim hit-tested SwiftUI button taps. Its DEBUG witness holds
only weak references registered by the existing view-model owners, validates the
current mount/document/owner generation on read, and expires on retirement. It
has no constructor for a replacement model, native client, Store, receipt or
mutation authority. No Apple artifact, original UI execution, process-crash,
remote-convergence or production-activation acceptance is supplied by this source.

The additional `ManagedAnyInlineCodec.equivalent` helper is read-only: it calls
the codec's original strict per-UTF-16 mark validators and compares their maps.
It permits different dictionary/set enumeration order, while retaining every
original captured mark and refusing unknown fields/types or invalid ranges. All
original codec parser, writer and reconstruction bodies remain unchanged; the
rich writer never calls the reconstruction method. Ambient heading font bold
is not stripped or equated with raw Markdown. Where the original displayed mark
semantics cannot be mapped exactly, accepted-body capture reports the explicit
`bodyRequiresExactUnambiguousSourceMapping` refusal before replacing the retained
revision or allocating a native intent. This is a source limitation, not a saved
heading-body claim.
