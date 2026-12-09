# Original Quick Capture: sheet-wide discovery lifetime

## Source delivery status

This change implements the original coordinator's ownership of periodic draft discovery. It remains **SOURCE_ONLY**. Swift grammar/typecheck, App-host XCTest execution, mounted SwiftUI, iPhone/iPad, SDK/offline/data acceptance and TestFlight have **NOT_RUN** for this delivery.

The fixed integrated parent is `7c868ad69e23304f6116c1df867c4f9b095c7fc4`, tree `9ab0356c8f55a176740ac26b4e2828eef2187875`. That parent already contains the original confirmation, Clear ACK/reopen, corrected Send, live subscription and Clear busy deliveries. The isolated branch is `codex/chatgpt-next-native-quickcapture-discovery-lifetime-e2a8983c-20261209`. Publication uses normal commits without force.

Two source files change:

- `Anytype/Sources/PresentationLayer/Flows/QuickCapture/QuickCaptureCoordinatorViewModel.swift`
- New `AnytypeTests/Services/QuickCaptureDiscoveryLifetimeTests.swift`

The original View, Service, Draft, Storage, providers, App/SDK graph, native producers, PBX project, scheme and test plan remain unchanged. All 11 earlier complete QuickCapture fixture files and their 265 declarations are retained.

## Behavior addressed

The original View already starts an asynchronous no-argument `discoverDrafts()` consumer. Its loop checks only its caller's Task cancellation. The coordinator previously held no identity or handle for that periodic work.

A public-callback schedule can therefore hold the original discovery RPC, dismiss the coordinator, then return a complete or partial snapshot to a caller that has not yet been cancelled. The old loop can update indicators after dismissal and search again after its three-second delay. Current positive Send acknowledgement likewise relied on the separate View task being cancelled later.

These are source-reachable schedules. This delivery does not claim that they were reproduced in a mounted SwiftUI session.

## Implementation

The original no-argument entry admits a transient sheet-wide operation synchronously. It stores the actual task in a dictionary keyed by operation identity and awaits that captured task through a cancellation handler. Cancelling an older caller cancels only its own captured observer.

A superseding caller retires the previous active identity and signals cancellation to retained tasks. Every unfinished handle remains owned until its task actually completes. The task's defer removes only its own handle; an obsolete completion cannot clear the successor's active identity.

The existing discovery loop checks current operation identity, cancellation and the sheet's dismissed/published state before each service dispatch, after each service await and before another polling delay. The original snapshot behavior remains:

- A complete snapshot replaces the discovered indicator set.
- An incomplete snapshot unions its positive findings with existing indicators.
- The original current nonempty unpublished draft indicator is preserved.
- An ordinary discovery failure preserves indicators and existing error UI.
- Cancellation terminates the observer.
- The polling delay remains exactly `Task.sleep(for: .seconds(3))`.

Current positive Send acknowledgement retires discovery before the original created-object callback. A stale, replaced or dismissed Send result still cannot publish into the current sheet or retire its active discovery. The existing positive-ACK-after-late-cancellation behavior remains intact.

Dismissal retires discovery, snapshots every unfinished discovery handle and awaits actual completion alongside the already owned Clear, Send and document subscription work. The original cleanup eligibility decision is still captured before dismissal and busy retirement.

## Sheet lifetime and draft generations

Discovery surveys all spaces for the open sheet. It is independent of the current draft's object, space and generation.

No discovery retirement or restart is added to `beginDraftOperation`, `resetDraftState`, `setupDraft`, `onAppear`, public opening, moving, Clear admission/reopen or document subscription refresh. This matters because the original space-selection flow begins an operation and then calls open/move helpers that advance the draft generation again. A generic generation-retirement hook would cancel an operation during its own normal internal sequence.

The new fixture explicitly covers a public replacement, the same original document reopened under another generation, Clear acknowledgement/reset/reopen, empty-draft space selection and a typed-draft move that returns the original conservative failure. It does not fabricate a successful native move.

## Original service boundary

The original `QuickCaptureService.discoverDrafts` already captures participant IDs, pages through the existing cross-space search and checks cancellation before and immediately after every search await. It publishes complete/incomplete discovery storage only after those checks.

This consumer change propagates the coordinator's lifetime into that existing contract. It does not add a transaction, make service cache changes atomic, revoke previously admitted native work, change data ownership or introduce a new discovery provider.

The original `QuickCaptureDraftDiscovery` model and indexed name/description/snippet filter remain unchanged. Its existing treatment of blank indexed details and attachment-only drafts remains the original producer's contract.

## New original-target fixture

There are **40 new XCTest declarations**, all **NOT_RUN**. They exercise the actual original coordinator callbacks with controlled completions at the existing service-protocol boundary.

| Area | Source cases |
| --- | --- |
| Entry | Already cancelled, dismissed, published and explicitly queued after dismissal |
| Snapshot semantics | Complete replacement, partial union, empty partial/complete snapshots, current nonempty draft and original indexed fields |
| Opening independence | Held discovery does not delay local lookup; discovered spaces do not choose the opening space |
| Failure and pacing | Ordinary failures, original CancellationError, cancellation during a held RPC or polling sleep, actual unchanged three-second delay after success and error |
| Supersession | Old complete/partial/error results, obsolete caller cancellation and current observer preservation |
| Dismissal | One, two and three unfinished observers; both completion orders; repeated dismissal |
| Publication | Cancellation observed inside the actual created callback, current late-cancel ACK, all unfinished observers, old replaced ACK and current failure |
| Internal actions | Valid opening, same-document reopen, Clear reset/reopen, Clear failure and nested original space-selection/move generations |

A lock-backed cancellation witness observes signalling independently of whether a held original protocol call finishes. It permits the created callback to record that retirement already happened before the callback. This is a test observer of Task cancellation, not a native producer or new permission model.

The fixtures use the original models, `MockBaseDocument`, original participant metadata and Factory scope. Original hosted type and analytics singletons are resolved before scoped registrations; no test-global singleton replacement is introduced. They do not assign private coordinator identities/generations, `isProcessing`, `hasPublished` or indicator state.

All fixture-controlled continuations are resumed and all callers are awaited before the Factory scope is restored. The 30 ms negative observation window gives runnable continuations time to complete while an RPC is explicitly held. It is not a production timeout or performance claim. One interval case observes the genuine three-second polling delay with a monotonic clock; no production clock or polling interval is replaced.

The cumulative source inventory is **305 declarations: 204 XCTest and 101 Swift Testing**. Counts describe complete retained/new declarations, not executed tests.

## Original target membership

The canonical target uses the lower-case path `AnytypeTests` through its original `PBXFileSystemSynchronizedRootGroup`. The new fixture is inside that group and outside its membership exceptions. The unchanged original scheme refers to the unchanged test plan containing that target.

The distinct upper path `AnyTypeTests` remains unchanged, including all six original QuickCapture fixtures. Complete fixed-ref metadata for both paths is included in the source qualification. The current base's canonical subtree includes newer unrelated test deliveries; none are overwritten.

This proves source membership only. Actual Xcode test discovery and execution are **NOT_RUN**.

## Source evidence and remaining acceptance

The source review records all six complete forward/inverse edits, full hashes for the 42 protected original bodies, unchanged coordinator regions, all prior fixture bodies, every new method and shared scenario helper, original service-call inventory and complete target metadata. The publication readback records actual immutable Git tree/path/body verification.

Cancellation and drain remain cooperative. Dismissal can wait for an original RPC that has not finished after cancellation; no forced timeout is introduced. This delivery does not establish outside-tap semantics, service atomicity, whole-App acceptance or complete IDEA08 acceptance.

Space-conflict, selection and onAppear busy lifetime are separate remaining original consumer scopes. Native conditional move/delete, original published-object ownership and other producer requirements remain owned by their original authors. Source delivery does not release them or mark the product complete.
