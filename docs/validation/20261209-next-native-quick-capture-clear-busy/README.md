# Original Quick Capture: Clear busy ownership and complete task drain

This change lets the original coordinator open a replacement draft without keeping that draft locked until an earlier Clear RPC finishes. The coordinator continues to own every unfinished Clear operation and waits for all of them during dismissal.

This delivery is source qualification. Swift grammar/typecheck, original App compilation, fixture discovery/execution, mounted UI and device acceptance have not run in this source-only scope.

## Source baseline and exact scope

The fixed integrated base is c1eacdbafb14f21b61e3696b0eb0776a2ae5941a, tree 584b121df49cd60d2a4bd1d005393a03cd522f15. It already includes the corrected Send source and the original subscription delivery 9b12215dfdbacaa007d476b1520ff28a6de65ac9.

The production change is confined to:

- Anytype/Sources/PresentationLayer/Flows/QuickCapture/QuickCaptureCoordinatorViewModel.swift

The new fixture is:

- AnytypeTests/Services/QuickCaptureClearBusyLifetimeTests.swift

The original View, Service, Draft, Storage, document/space/account providers, SDK/native producers, project, scheme, test plan and ten existing Quick Capture fixture bodies are unchanged.

## Original behavior and corrected ownership

An admitted Clear sets the shared busy flag and then awaits the original deletion or fresh lookup. A public draft replacement cancels that operation and advances the coordinator generation. The original openDraft, setupDraft and resetDraftState do not clear the busy flag. The replacement therefore remains busy until the old Clear finishes.

That is the source-reachable baseline defect. A newer Send/Clear/space action is not claimed to have run in the frozen baseline while that lock remained set. Retiring the old lease permits those continuations, so completion qualification and ownership of all unfinished operations are repaired in the same change.

The coordinator now retains Clear tasks in a dictionary keyed by operation identity. The current Clear also records the generation of its busy lease. Admission remains synchronous and consumes the same immutable confirmation before scheduling work.

Before a new draft generation begins, the coordinator releases only the still-current Clear-owned busy lease, retires its active identity and cancels every retained Clear task. Cancellation does not remove an unfinished task from the dictionary. Each task removes only its own handle when it actually completes.

A Clear completion may release busy state only while its operation identity and stored/current generation still own that state. This prevents an old ACK, error or fresh-lookup completion from unlocking a newer Send, Clear, space inspection or published sheet. Busy ownership deliberately uses operation identity and generation: the same successful Clear operation can reopen a new document instance before it releases its own lease.

## Original acknowledgement and cleanup contracts

The original service and all of its cancellation, pointer, deletion and data-preservation contracts remain unchanged.

A positively acknowledged current Clear still stops displaying the deleted draft, even when cancellation arrives late. Its separately fallible fresh lookup and original Retry placeholder remain intact. A failed or cancelled operation without a positive ACK preserves the existing editor. Retired operations do not reset or reopen the current editor, publish a stale error, or replay a deletion.

Dismissal retains the original cleanup decision captured before busy retirement. It then cancels and awaits every unfinished Clear task, alongside the existing Send and subscription tasks. Retiring a busy lease cannot turn a busy dismissal into automatic empty-draft cleanup.

Cancellation remains cooperative. An already admitted original RPC may still acknowledge work; this consumer change does not roll it back, create service atomicity, or impose a bounded cleanup deadline. Reopening the same object identity cannot revoke an already admitted deletion. The original native service and object lifecycle remain responsible for their actual acknowledgement and data semantics.

## New fixture coverage

The canonical lower AnytypeTests fixture adds 30 XCTest method declarations. Six complete shared scenario helpers support the parameter variants without duplicating their asynchronous schedules. All method and scenario-helper bodies are available in the fixture; the source review records their hashes and delegation.

The scenarios exercise the actual public coordinator callbacks and controlled completions at the original QuickCaptureServiceProtocol boundary:

- Replacement while an older deletion or post-ACK fresh lookup remains pending, including reused object IDs and document instance.
- Late old Clear ACK/error against a genuinely newer busy Send, reviewed Clear and original space inspection, and against the newer already-published sheet.
- Late old fresh-lookup success/error without unlocking, replacing or showing Retry over a newer Clear.
- Dismissal with two unfinished Clears in both completion orders and ACK/error variants, three unfinished Clears, and an older pending fresh lookup.
- Completion before dismissal, proving that finishing one operation does not forget another unfinished handle.
- Successful current Clear reopening a different document and correctly releasing its own lease.
- Current failure, late-cancel positive ACK, original Retry, once-only direct admission, cancellation before owned entry and rejection after dismissal.
- An empty draft whose busy dismissal must retain the original pre-retirement decision against automatic cleanup.

The fixture supplies original participant-space metadata before opening drafts, uses the existing MockBaseDocument and original model/permission initializers, and resolves original hosted App analytics/type singletons before local Factory overrides. It does not reconfigure those globals or fabricate native ownership. There are no direct assignments to the coordinator's private generation/operation identities, busy state or published state.

A bounded 30 ms observation window gives runnable completion continuations time to run while a selected original RPC is explicitly held. It is a test observation aid; it is not a production deadline or a performance assertion. Fixture teardown resumes all controlled original continuations and awaits their actual callers before restoring the Factory scope.

The ten prior fixture bodies retain 235 declarations: 134 XCTest and 101 Swift Testing. With the new 30, the source inventory contains 265 declarations. These are declarations, not executed or passing case counts. Existing historical native component evidence is neither replaced nor reused as acceptance for these new App fixtures.

## Source verification and target membership

Nine complete exact coordinator replacements reconstruct the candidate and restore the full original coordinator when inverted. The source review also compares the original Send, subscription, space-selection, appearance, discovery, open/setup/reset and Clear ACK/reopen regions, and rehashes all 41 protected bodies.

The new fixture belongs under the original synchronized AnytypeTests root and original AnytypeTests target. The distinct existing AnyTypeTests root remains unchanged. Full fixed-base project, scheme, plan and both test trees are inspected; the new filename is absent from the original root and its membership exceptions. No project, plan, target or existing path is rewritten.

The fixed-base canonical tree is 861f152093a11c6b86486fa8bf3dc0edd74aa78d with 56 recursive entries. The distinct upper tree is a18fa30d4934f9390475f0d02a61ff0750452dea with 202 entries. Their complete subtree hashes are reconstructed. This is source membership qualification; native test discovery remains NOT_RUN.

The companion publication record identifies the actual product commit and immutable full-body readback. Normal isolated commits preserve the original source history; no force push is used.

## Remaining acceptance and separate work

Original App compile/typecheck, the 30 new fixture executions, existing fixture regression execution, mounted SwiftUI, iPhone/iPad, offline/relaunch, live SDK/data and distribution acceptance remain open.

The original space-conflict, onSelectSpace/onAppear busy ownership and periodic discoverDrafts cancellation are separate follow-ups. In particular, the nested space-selection open/move flow must be handled without cancelling its own child. Those production bodies are unchanged here.

All original producer and historical ownership is preserved. This source delivery does not close IDEA08 or any broader product acceptance.
