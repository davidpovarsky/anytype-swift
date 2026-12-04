# Any authority projection for the original EditorPage renderer

This directory adapts the current repository's original `BaseDocumentProtocol`,
`BlockInformation`, `MiddlewareString` and `TextServiceProtocol` to the existing
Unified Documents SDK. It is an in-memory rendering projection over the same
native Any document. It does not construct a Go engine, Heart session, native
account, storage owner, journal or second document.

## Combined rich text and managed assets

`AnyManagedCompleteOriginalEditorMount.openRichAssets` is an additive ordinary
entry for one original EditorPage with both existing feature routes. It keeps
the same `AnyNativeManagedWorkspace`, reference, document lifetime, write owner,
Store and protected journal. Existing `open`, `openRich` and `openAssets` keep
their previous policies and acceptance profiles.

```swift
let mount = try await AnyManagedCompleteOriginalEditorMount.openRichAssets(
    workspace: originalWorkspace, reference: currentReference,
    epochCID: currentNativeEpoch, host: originalHost, displayTitle: title,
    assetPolicy: .readOnly,
    onAssetEvent: observeAssetOperation,
    onSaved: observeVerifiedDocumentSave,
    onChange: observeDocumentMode,
    onAssetChange: observeRetainedAssetState
)
```

The epoch must come from a genuine current native read. This entry borrows the
ordinary Store and retains its original general writer gates. It never borrows
the historical 7fa DEBUG fixture. Rich mutation and asset append/reference
mutation each require their own existing SDK capability checks; one qualified
feature cannot authorize another. `assetPolicy` defaults to `.readOnly` even
when rich text is writable. Conversely, an asset writer does not make an
unqualified rich row editable. Merely rendering a supported row supplies no
mutation authority.

Both typed read roles run in the same Store borrow. Their original
`requireSameWindow` checks must agree on the entire retained editor snapshot,
including opaque original fields, rather than only epoch, projection digest or
frontier. A race refuses; it does not merge snapshots or retry. The shared
production join also preserves exact owner generation, engine start, network,
complete capability declaration and the single original pending-operation
slot. On a rich or asset-reference result, both typed reads must match the
original current snapshot that verified that native record before installation
and operation-specific saved delivery. The corrected post-publication lifetime,
attempt and invalidation fence remains shared by all save paths.

The existing rich projection supplies only supported text rows, with the same
strict display/source mapping and refusal boundaries. The separate asset side
table selects the original file/image/QuickLook views without inventing Heart
file IDs or rewriting canonical content. Delete and move use the exact current
single asset row when selected; other rows use the existing captured rich
command route, which must independently accept or refuse them. Checkbox and
alignment reach that captured route before the legacy Heart-only refusal.
Unknown, mixed or unsupported selections do not fall through to Heart mutation.
Rich body/command captures refuse any retained asset draft, and asset captures
refuse body/rich drafts. No gesture replaces another kind's immutable input.

Append remains an explicit byte-storage operation and never emits `onSaved`.
Reference insertion is a separate action with its own capture and actual native
receipt. Rich Return/Backspace, forced direction, heading 5/6, code mutation,
unsupported source/display mappings and multiselection decomposition remain
refused. The same media cancellation, private preview and owner-drain behavior
applies; no new upload store, renderer, engine, queue or automatic recovery is
introduced.

Two additional source unit methods exercise the actual combined join and
projection: `testCombinedProjectionKeepsRichTextAndAssetIdentityInOneWindow`
and `testCombinedJoinRefusesDifferentFullWindowOwnerAndCapabilityData`.
They preserve rich text and typed asset IDs/canonical bytes and reject differing
opaque editor fields even with equal epoch/frontier/digest, changed owner
generation, absent journal inspection and differing capability data. All
mutation flags stay false in their explicitly synthetic decoder input. The
eight earlier asset/lifetime tests remain unchanged. All ten methods are
**NOT_RUN** in this source-authoring lane; they are not native save or UI
acceptance evidence.

Actual combined editing still requires the exact forthcoming native
assets+A+C source/artifact/profile, its independently qualified ordinary writer
selection, authenticated managed account/Space/current-writer ACL and matching
SDK admission. The proposed native policy
`pinkha-managed-experimental-structural-writer-v1` is separate from historical
runtime qualification flags; this UI does not reinterpret it or bypass any
existing check. The old rich-only artifact does not supply these prerequisites.
Actual native combined UIKit acceptance remains **NOT_RUN**. This source also
does not implement the still-required original Heart table topology bridge or
a nonterminal draft checkpoint/export-and-restore protocol.

## Explicit managed-asset original-view mode

The separate `AnyManagedCompleteOriginalEditorMount.openAssets` entry uses the
existing EditorPage and original file, image and QuickLook views. Its input is
the caller's actual `AnyNativeManagedWorkspace`, exact `UnifiedDocumentReference`
and genuine native `epochCID`. Its default policy is `.readOnly`. The existing
`open` and `openRich` entries and their native acceptance profiles are unchanged.

```swift
let mount = try await AnyManagedCompleteOriginalEditorMount.openAssets(
    workspace: originalWorkspace, reference: currentReference,
    epochCID: currentNativeEpoch, host: originalHost, displayTitle: title,
    policy: .readOnly,
    onAssetEvent: observeAssetOperation,
    onSaved: observeVerifiedReferenceSave,
    onChange: observeRetainedAssetState
)
```

The asset-reference side table is joined to the complete native window by its
original decoder. A supported row retains its exact block ID, native asset
witness, canonical content and presentation (`file`, `image` or `pdf`). The
original `BlockInformation` remains an unsupported carrier for those bytes;
the view-model builder selects the original media view through the separate
typed row. No native asset ID is put into a Heart `targetObjectId`, FilesV2
identity, document cache, Markdown image or replacement renderer. Other rows
remain visible/read-only through the existing complete projection.

Content reads use `ManagedDocumentsAdapter.readAsset(_:in:)` and the existing
managed-document content reader, account/run binding and reader ACL. They run
through the same original document owner, recheck current reference/generation
and exact row identity, and verify the native size and SHA256 before delivery.
At most two bounded content reads can be in flight. Image decoding produces only
a display thumbnail of at most 2,048 pixels; the native bytes are unchanged.

QuickLook receives at most one verified private presentation copy per mount at
a time, bounded by the original 4 MiB content limit. Its basename is random;
only a bounded system MIME-derived extension is used. Native names are titles,
never paths. The directory is private, the file uses complete protection, and
editing is disabled. Retirement cancels view/read tasks, hides the preview,
drains original work and dismisses its actual controller. Cleanup removes only
the owned unchanged regular-file identity and an empty private directory.
Changed or unknown files are retained and prevent another preview copy in that
mount. There is no recursive cleanup or removal of the original selected file.

### Separate byte append and document reference

`.originalNativeCapabilities` is a UI policy selection, not permission. It uses
the ordinary SDK Store entry and independently discovered native append and
reference capabilities, with the original writer, protected journal, capacity,
sequence, account, ACL and lifetime checks. False or missing qualification never
falls back to a Heart service or a native acceptance exception.

`appendAsset(fileURL:name:mime:consent:)` reads a selected regular file once with
the existing bounded source reader. The exact source bytes, metadata, base and
operation ID are retained before I/O. The original document picker is available
only for a qualified append, with its existing single-file import semantics;
camera/transcoded media and unsupported actions refuse. An append has no
placeholder/reference insertion and **never emits `onSaved`**. Its actual
`storedUnreferenced` event requires the original retained append input, native
record and verified original content readback. An uncertain append stays pending.

`insertAssetReference(record:presentation:relativeTo:placement:)` is a later explicit
action with a fresh actual anchor. `moveAssetReference` and
`removeAssetReference` capture a single current native leaf. The original
selection/move/delete routes use the same captured submission; unsupported or
multi-block actions refuse before entering a mutating owner operation. Native
identity, position, binding, protected lineage and nonfinal-leaf rules still
decide admissibility. The UI never invents a birth ID or expands one gesture
into several native Groups.

A reference `onSaved` needs the exact retained capture/proposal, positive native
record, matching current outcome and full typed current window, plus
operation-specific insertion/move/removal readback and the original owner's
postflight. `verifiedProvisional` alone is insufficient. The public retained
state exposes the original pending asset input and latest append/reference
observations. `recoverAsset(operationID:action:)` explicitly selects
status, prepare resumption or commit for that same retained operation; it never
reopens the source URL, captures a new ID or retries automatically. Existing
failed-write protection is not reset. A cold reopened reference receipt remains
history and cannot impersonate a lost in-memory UI draft or generate its save
callback. Read-only mode does not borrow a writable Store to inspect the journal;
`assetJournalInspected == false` states that limit explicitly.

### Asset verification and remaining native prerequisite

`ManagedAnyCompleteAssetEditorTests` adds six focused component selectors for
the original file/image view models, image revocation, actual original owner
read/drain, immutable selection, original QuickLook cleanup, and exact
scope/window/generation joins. Synthetic presentation DTOs are labelled as unit
DATA, with every mutation capability false. These tests are **NOT RUN** in the
source authoring lane. No mocked Store, ACK or capability is counted as native
asset acceptance.

There is intentionally no always-skipped asset native test and no reuse of the
7fa complete-rich fixture. Actual native asset UIKit acceptance is **NOT RUN**.
It first needs a separately qualified Apple artifact for the native assets plus
A/C source, its exact profile/manifest and ordinary authenticated writer
capabilities. `ManagedAnyCompleteNativeAcceptance.swift` and
`ManagedAnyCompleteNativeEditorTests.swift` still bind their historical
keyboard/rich fixtures; their DEBUG Store exceptions do not admit assets.
The future actual test must enter `openAssets` with an already authenticated
workspace, real managed document and observed epoch, then exercise original
selection/append, explicit reference insertion, content preview, move/remove,
same-journal reopen/status and retirement. It must retain original external
terminal, byte/record/current-read evidence and distinguish append from save.
No source profile, test DTO or current 7fa binary supplies those prerequisites.

The required Heart table topology adapter remains separate: A's raw ANY table
source replacement is not a row/column/cell bridge. Original stable IDs,
nonmutating snapshot and same-owner table commands must be established before
host table actions can be enabled; no Markdown flattening is introduced here.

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
# Same-process checkpoint and explicit editor handoff

`AnyManagedCompleteOriginalEditorMount.checkpointDraft()` is a nonterminal,
DATA-only observation. Before changing pause or capture state, it refuses while
any original tracked row/media task remains, including an asset selection that
is still reading before its first capture. It neither cancels nor clears that
task; the caller can explicitly try again after genuine completion and original
cleanup. Even completed tasks awaiting cleanup conservatively refuse. After
this check it pauses new capture and uses the unchanged original
`EditorDocumentWriteOwner.withExclusiveRead(rpcNames: [], retireOnSuccess: false)`.
That owner drains its registered descendants as well as the outer callback.
An original failed write, cancellation, stale lifetime, or observer invalidation
refuses the checkpoint; none is reset or relabeled as success.

The returned `AnyManagedCompleteEditorCheckpoint` has no public initializer or
native methods. It retains the exact internal body/rich/asset captures, original
base and revisions, pending request and retained observations, original title,
mode and asset policy, and the first immutable selected asset bytes. It exposes
read-only reference/retained-state DATA. The transfer is limited to 64 local
body drafts and a conservative 32 MiB sum of retained wire/draft/content bytes;
individual original text, marks, history and 4 MiB asset limits also remain.
Repeated bases are counted again. This is not a portable encoding, durable
backup, native writer token, recovered lease, or completed save.

An active composing capture or marked text in the actual mounted view refuses
before release. The editor is not unmarked, closed, or recreated to manufacture
an IME boundary. Every capture route checks the pause before a native capture
constructor or local revision replacement. The pause does not make the original
owner read-only or cancel an earlier genuine queue task to obtain a checkpoint.

The explicit consumer sequence is:

1. Retain `let checkpoint = try await mount.checkpointDraft()` while the old
   editor remains current. Later input, native result, invalidation, retirement,
   or local pending cleanup makes that checkpoint stale.
2. Call `let handoff = try await mount.releaseForSwitch(checkpoint)`. A fresh
   original barrier and final synchronous version/lifetime checks precede
   presentation revoke. The original lifetime/media/owner drain and workspace
   unregister finish before `handoff.isReleased` becomes true. Native account,
   workspace, document, protected journal and Store are not closed or replaced.
3. Call `openRestoring(workspace:handoff:host:onAssetEvent:onSaved:onChange:onAssetChange:)`
   on the same still-current authenticated workspace. The weak original-object
   identity and full scope/generation/engine-start/network joins prevent a new
   workspace from adopting an old ticket. Mode, title and asset policy are not
   widened. Opening uses the existing ordinary read/capability path and the
   same protected journal; it does not use a native-acceptance fixture.

Only a successful current restore consumes a handoff, exactly once. Concurrent
or repeated consumption refuses. A failed restore retires/drains only its new
presentation and leaves the same immutable handoff ready for explicit recovery.
Cancellation during release does not cancel or infer the original drain:
`checkpoint.releasedHandoff` retains the ticket, and `isReleased` remains false
until the real drain completes. Keep the checkpoint until restoration succeeds.

Restoration performs no dispatch, recapture, new operation-ID creation, CAS
refresh, automatic status/retry, ACK, or saved callback. It requires the current
protected journal pending identity/request to match; a different or missing
pending intent refuses without discarding either record. The latest same-input
journal row is kept alongside the original local capture, preserving its full
retained history. Historical positive observations remain DATA, never a new save.

For an exact current native window, the original current text row receives the
retained visible text/marks as a presentation overlay; native canonical bytes,
IDs, positions and typed reads remain unchanged. The retained local UTF-16
selection uses the same original cursor/pending-focus closure, explicitly as
local selection rather than native focus evidence. Setup remains capture-paused
until it completes. A changed native window retains the input unresolved and
read-only, displays the genuine current native projection, and does not move a
caret or silently rebase the old input. Unsupported/missing text rows refuse
overlay rather than inventing a replacement native row. Exact original captures
and selections remain observable in the retained DATA.

Eight added source-unit methods cover the real original empty-RPC/child barrier,
cancellation with a retained child, actual lifetime/stale version fences, the
production once-only transfer state, and the production restoration/bounds
helpers with explicitly synthetic DATA. The additional suspended-selection
regression uses the real original asset reader and entry guard, retains its first
bytes across a URL change, and admits a later original owner barrier only after
the actual task result; it is not mounted Document acceptance. All are **NOT_RUN** in this source
handoff. They do not qualify native ACKs or mounted UIKit switching. Actual
editor typing → checkpoint → release/drain → restore acceptance remains required;
asset coverage additionally needs the qualified combined artifact and ordinary
writer path. The old 7fa fixture cannot supply that acceptance. Existing open,
close, native save and a665 post-publication delivery fences are preserved outside
this explicit new path.

## Explicit selected-owner combined route — source only

The additive `openRichAssets` overload accepts the required
`selectedWriterPolicy: .experimentalV1` and a required, fresh
`authorizeSelectedWriter` callback. `.disabled` refuses. All existing overloads
and defaults remain on their ordinary route. The selected overload is limited
to the existing combined rich/assets mount; it does not add a keyboard, table,
relation or Heart writer entry. `assetPolicy` still defaults to `.readOnly`.

Every selected operation uses the original workspace's
`performSelectedEditorOperation(authorize:_:)`. That method borrows the same
service and protected journal and asks the existing native binder for its opaque
owner. The owner stays local to the fully awaited callback. Combined typed reads
use the SDK's existing `withNativeExperimentalStructuralDocument`; rich commands
use `withNativeRichDocument`; append/reference and named asset recovery use
`withNativeStructuralAssets`. These are separate routes into one borrowed Store,
not nested Stores or a retained owner. Reference mutation additionally requires
its own family; append admission cannot authorize it. Content reads and native
change observation retain their original routes.

A read retains only the selected policy as immutable routing DATA. The original
Document compares it with the route selected at construction before installation,
capture revision changes and saved delivery. The shared readiness checks use the
strict public experimental capability decoder, require the exact native policy
and admitted family, and join the complete/rich/asset capability responses by
full original JSON. They require the original relevant qualification/activation
flags to remain false. They do not change those flags, construct an owner or
turn `mutationQualified` true. Missing feature admission keeps that feature
read-only. Existing typed service, whole-window/raw-display, native record,
readback and a665 lifetime/attempt/invalidation fences remain in force.

Before returning from the same selected Store borrow, the provider reads current
capability DATA again and requires exact agreement. A change refuses delivery;
any actual native ACK and immutable request remain in the original protected
journal. There is no automatic replay, recapture, new operation ID or saved event
from a capability marker. An asset append still reports stored/unreferenced
bytes only; its separately captured reference is the document operation.

`selectedWriterPolicy` is a read-only property on the mount, checkpoint and
handoff. A checkpoint derives it from the immutable read already retained within
its bounded DATA payload. It contains no authorization callback, opaque owner,
native contract allowlist or lease. The selected `openRestoring` overload requires
the same explicit policy and a newly supplied callback. That callback completes
before `beginRestore`; it may also be called by the subsequent original native
binder. Missing, failed or cancelled authorization leaves the handoff ready.
The ordinary restore overload refuses a selected handoff before consumption.
Current route/family refusal during restore preserves the ticket and journal;
success still requires the original current owner, same pending intent and
whole-window joins. Family readiness is required for retained local captures;
historical journal rows without a UI capture remain read-only status DATA.
The eight earlier checkpoint tests and every existing test
body remain unchanged.

Six new source-unit methods in `ManagedAnyCompleteAssetEditorTests` cover the
production readiness joins, strict native declarations, independent families,
raw-response drift, refusal of qualification promotion, pre-consumption callback
failure/cancellation, and retention of exact local input when a required family
is removed. Their synthetic DATA cannot supply a native owner, Store or ACK.
All 24 component methods are **NOT_RUN** on this source tranche. Mounted UIKit,
selected native owner and actual asset/rich save acceptance remain pending.

This source is based on checkpoint `a82add49c4f702bf6caf1939512219e048782b3a`
and requires the separately reviewed selected-owner APIs from coherent provider
`b849ee4f42dac6a8c0ff6202f88f8ed46d8bb599`, including the dormant ninth-input
startup chain. It does
not change Modules, a linked profile, ABI conditions, NativeAcceptance, a consumer
or host configuration. The linked experimental profile remains absent and its
separate ABI condition remains disabled. A genuine qualified combined Apple
artifact and explicit owner selection are prerequisites for executing the new
route. The existing `7fa` rich-read artifact/fixture is not asset/policy/Heart
qualification; Linux Heart results supply no Apple or three-app acceptance.
