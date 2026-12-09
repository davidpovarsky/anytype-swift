# Original Quick Capture: reviewed clear and acknowledged reopen

## Status and source

**SOURCE_ONLY. App compilation, the new 28 cases, all earlier cases on this source, rendered UIKit/SwiftUI behavior, native storage and device acceptance are NOT_RUN.**

Product source commit: `991512e2876fa59e9bd0bba784bc209b34cfc044`.

Exact integrated parent: `0e4d4ba9f4ee41bdf20a18c1cdcb298cf027971d` (tree `d0d6b2177af0a7141d2b87b993a9b3593a18da5d`).
The product commit is one normal child, with three changed leaves. Its documentation successor adds only this validation directory. No branch history was rewritten.

| Product source | Git blob | Bytes |
| --- | --- | ---: |
| `Anytype/Sources/PresentationLayer/Flows/QuickCapture/QuickCaptureCoordinatorViewModel.swift` | `38d397f61f5601e20f41009c0f3b12e9f5a1580b` | 36,374 |
| `Anytype/Sources/PresentationLayer/Flows/QuickCapture/QuickCaptureCoordinatorView.swift` | `0815c52e38c5bab7dd21f2b3a08faf48fb855274` | 8,900 |
| `AnytypeTests/Services/QuickCaptureDraftActionLifetimeTests.swift` | `e84799dd06b8285c722629afcb73852d3fcd315f` | 39,046 |

## Original product gap

The original service already captures its object and space arguments when entered and checks cancellation around its existing validation and before deletion. The previous coordinator improvement protects Space conflict confirmation. This continuation addresses the separate **Clear Draft** consumer.

The original Clear dialog stored a Boolean. Its no-argument action selected the coordinator's current document and space, and its scheduled task evaluated the document's object ID before entering the service. A retained action could therefore outlive the source the person reviewed. After a successful original clear, the coordinator also reset its editor and called the public open entry without qualifying replacement or dismissal. A cancelled or failed reopening could leave an empty loading surface after the deletion had already been acknowledged.

This change retains the original editor, service, storage, document provider, participants, callbacks, retry UI and no-argument entry point. It adds source ownership at those coordinator boundaries.

## Resulting behavior

| Boundary | Original consumer behavior in this change |
| --- | --- |
| Show Clear review | Capture the exact object/space UTF-8 bytes, document instance, draft generation and a new review ID. Keep that immutable review in the existing dialog's `presenting` value. |
| Select destructive action | Validate the captured source and current review synchronously, consume it, claim one operation ID and set the existing processing state before creating a task. A duplicate or retained action cannot enter twice. |
| Service admission | Recheck current generation/document/source and cancellation before invoking the unchanged original `clearDraft(objectId:spaceId:)`. |
| No successful ACK | Keep the current editor. A current ordinary failure uses the original clear-failure toast. Cancellation and retired-source failures do not publish a stale toast. This is not a claim that an unacknowledged RPC was rolled back. |
| Positive ACK, current source | Stop displaying the acknowledged deleted draft. A late cancellation does not turn the ACK into a failure. |
| Reopen after ACK | Within the same admitted generation, await the original source cleanup task, call the original `obtainDraft(spaceId:)`, and use the existing `setupDraft`. Do not call the public open entry from inside this operation: that entry retires the currently admitted generation. |
| Reopen fails or is cancelled | Leave the editor empty with the existing `draftLoadFailed` retry state. The original Retry button calls the unchanged `onAppear` path to obtain/open a draft; it never replays Clear. |
| Source replacement or dismissal | Requalify after each suspension before changing editor/retry/toast state or starting the next service step. A retired source cannot reset or reopen its replacement. |
| Coordinator dismissal | Retire the generation and review, cancel the owned task, and await it alongside the already owned conflict operation and original cleanup work. |

The original `onConfirmClearDraft()` API remains a Void-returning synchronous entry. A pending dialog retains its earlier captured source; a caller without a dialog captures the current source at entry. The review overload returns the owned task so component cases can observe its actual completion. The UI uses the review overload directly, without adding an outer task interval.

The original `isProcessing` flag remains owned by the admitted operation until it completes. The completion clears that flag only while its own operation ID is still the tracked owner. This patch does not redefine the processing ownership of Send, selection, subscriptions, or other original coordinator work.

## What was preserved

The complete original bodies of Send, subscription entry, content subscription, sync subscription, Retry entry, public open entry and draft setup compare byte-for-byte with the integrated parent.

The original service, draft helper and storage remain unchanged:

- `QuickCaptureService.swift`: `2f8738d8856c579f5656dfadacf34cc9250651fe`.
- `QuickCaptureDraft.swift`: `b6f925f868ac1e2bb2de7b00de70baba6db2a3dd`.
- `QuickCaptureDraftStorage.swift`: `06556689551e3e63f0c038dfbbbc99e85e19d99a`.

All six earlier Quick Capture fixture bodies remain unchanged, with 113 source declarations: 12 XCTest methods and 101 Swift Testing annotations. Two original Swift Testing declarations are parameterized; 113 is not an executed test-case count.

The preceding `QuickCaptureSpaceConflictConfirmationTests.swift` remains blob `67458350c413f754e9752e949a30329640bd67ac`, with all 24 XCTest declarations preserved. Its production review flow is retained; shared generation retirement and dismissal now also retire/drain the new Clear operation.

No native producer, SDK, storage, document provider, SpaceHub callback, Xcode project, scheme, or test plan was changed.

## The new 28 component declarations

The new fixture instantiates the real original coordinator. Controlled completions are placed at its unchanged service and document protocols, using the repository's existing `MockBaseDocument`, real `ObjectDetails`, `SpaceView` and participant permissions.

Coverage includes:

- Exact Hebrew/decomposed Unicode source bytes; document identity and generation, including reuse of the same object IDs and document instance.
- Synchronous once-only admission, explicit/stale Cancel, retained-review rejection and the existing no-argument API.
- The presentation binding closing before or after a selected action.
- Cancellation before admission, before service entry, during the clear RPC and during reopening.
- Failure without a positive clear ACK, positive ACK after cancellation, failed/cancelled reopen and the original `onAppear` Retry path.
- Replacement while Clear or reopen is pending.
- Dismissal awaiting an admitted clear or reopen, without publishing their late result.

A finite participant snapshot, empty recency fixture and unavailable suggestion fixture allow the **original retry entry** to run without starting account storage or model prewarm work. These are test boundaries, not product providers. Clear and obtain continuations deliberately permit completion after task cancellation to exercise the already-admitted-RPC interval. They do not simulate the native engine or prove its behavior.

The fixture tracks every owned attempt, retires its controlled continuations and drains them before restoring the existing Factory registrations. Waits have a five-second test deadline. That is a fixture failure bound, not a product RPC timeout.

## Original target membership

The new file is under the exact canonical path `AnytypeTests/Services/QuickCaptureDraftActionLifetimeTests.swift`. The original PBX synchronized root is `AnytypeTests` (lowercase t), group `3D0DC0E12DFC9BC000E555FD`, attached to target `03C5C53F22DFD90C00DD91DE`. Its existing exceptions do not exclude this fixture.

The unchanged Anytype scheme selects `AnytypeTests/AnytypeTests.xctestplan`, whose original AnytypeTests entry has no selected/skipped-test filter. Current metadata was read in full; this is **source membership**, not Xcode discovery or runtime execution.

The repository also has the distinct original `AnyTypeTests` directory. Its tree stayed unchanged at `d284e129f94029bc194f5481f3edd496e1a37163`. No original fixture was moved. Complete current upper/lower subtree reads show no ASCII case-folded file-path collisions. The lower tree grew from 48 to 49 entries solely by adding this fixture.

The original App source reexports Factory and the original test target has the Factory product. The new fixture follows the existing original import convention; no speculative import or dependency change was made.

## Verification performed

The source review recorded:

- Nine exact forward edits and inverse reconstruction of both entire baseline production files.
- Complete fixed-ref readback of all three new product bodies and thirteen protected original bodies.
- Matching Git blob hashes and full UTF-8 bytes for the published source.
- A one-commit forward comparison with exactly the three expected product leaves.
- Complete current project, scheme, plan and test subtrees for source membership.
- Original fixture declarations and every new XCTest method name.
- No whitespace diagnostics in the changed production hunks or new fixture.

See `source-review-r1.json` for hashes, preservation records and all 28 new method names. See `publication-readback-r1.json` for the immutable product readback and target-tree receipt.

No Swift parse/typecheck, App build, XCTest/Swift Testing invocation, simulator/device run, native data mutation or TestFlight operation was performed for this source delivery.

## Acceptance limits and next source work

A consumer review token does not provide an atomic native deletion, revision compare-and-swap, guaranteed remote cancellation, or rollback. The original service remains the authority for ACK and persistence. Dismissal awaits its task's completion and does not establish a bounded RPC finish time.

SwiftUI sets the presentation binding false for a selected dialog action as well as dismissal. The binding therefore hides the presentation; explicit Cancel, a new draft operation or coordinator dismissal retires the review. **Outside-tap cancellation semantics on iPad are not established by this change.** A same-source hidden review may remain valid until one of those retirement events. Rendered acceptance is still required.

Send and content/sync subscription lifetime boundaries remain separate original-source work. They were deliberately preserved here for separately coordinated ownership and acceptance. Product acceptance, all nine study/writing ideas, original SDK/native data ownership and device validation remain open.
