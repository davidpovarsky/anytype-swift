# Original Quick Capture live observation lifetime

This source change keeps the original Quick Capture editor, document providers, storage and service APIs. It gives the coordinator ownership of the two existing live observers so that content and sync status belong to the current draft throughout replacement, actions and dismissal.

## Resulting behavior

The coordinator freezes an observation request when it creates an observable request key. The request includes the original document instance, exact UTF-8 object and space identity, the editor and selected-space relationship, and the coordinator generation. The View captures that key once and uses the same captured value for its task and the original consumer entry. A queued old View task cannot attach itself to a newer draft.

The original no-argument subscribeOnDraft() entry remains available. The View uses the new key-qualified overload. The editor retains its existing .id(editorData.objectId); an observation restart does not deliberately remount the original editor.

Each admitted observer owns a content/status pair. The content consumer still uses document.syncPublisher.values. The status consumer still uses document.subscibeFor(update: [.syncStatus]).values, and constructs the original SyncStatusData using the original account network identifier. Opened-state initial emissions and conservative draft indicators stay with the existing document behavior.

A pair is current only while its request, document identity, operation identity and generation remain valid. Every admitted unfinished pair remains retained until actual completion. Caller cancellation captures its own task handle. A predecessor cannot cancel a successor through a mutable current-task slot. When either child finishes or rejects its source, the structured group cancels and drains the sibling before the owned pair completes.

The current source gets a new observation request when an original draft operation advances generation and when original setup finishes. Observation remains eligible while an action is busy: a pending or failed Send, Clear, move or open can leave the same editor visible. Reset, acknowledged publication and coordinator dismissal retire the request. onDismiss cancels and awaits every still-owned observer along with the original action drains.

The positive Send acknowledgement remains authoritative even after late task cancellation. The only insertion into the existing Send publication sequence retires observation immediately after hasPublished becomes true, before the original created callback. The corrected Send busy lease and retained-handle implementation are preserved.

## Source baseline and scope

The fixed integrated baseline is 3eac84405ea606fd954d73f16019ec344b9777e3, tree ef7b13a3d3d7bfb1c8190fcb88b2917b5fc276fe. It already contains the corrected Send source 453019a70eeca20362660a20b1670760f1b50288.

Product paths:

- Anytype/Sources/PresentationLayer/Flows/QuickCapture/QuickCaptureCoordinatorViewModel.swift
- Anytype/Sources/PresentationLayer/Flows/QuickCapture/QuickCaptureCoordinatorView.swift
- AnytypeTests/Services/QuickCaptureSubscriptionLifetimeTests.swift

The implementation consists of thirteen exact coordinator edits and two exact View edits. The source review records their complete forward and inverse replacements. Removing only these declared replacements reproduces the complete original coordinator and View bodies.

The original service, draft/storage helpers, document/account/space providers, original shared mock, project, scheme, test plan and earlier fixtures retain their original bodies. The separate periodic discoverDrafts loop and the existing Clear/space busy-lifetime follow-ups remain outside this change.

## Fixture coverage

The new canonical lower AnytypeTests fixture contains 34 XCTest method declarations. The nine existing Quick Capture fixture bodies retain 201 declarations: the original six contain 12 XCTest and 101 Swift Testing declarations, and the earlier confirmation, Clear and corrected Send fixtures contain 24, 28 and 36 XCTest declarations respectively. These are source declaration counts, not counts of executed or passing runtime cases.

The new cases cover:

- Original opened initial emissions, an unopened document, later opening, live content and sync status, nil status and the original network identifier.
- Different objects, same-ID replacement instances, different spaces, exact Unicode bytes, current editor/space mismatch and queued old View keys.
- Replaced callers, cancellation before emission or entry, content-first/status-first completion, sibling drain and dismissal of admitted pairs.
- Continued observation while original Send/Clear/open/space/move actions are pending or fail.
- Original positive publication after late cancellation, retirement before the created callback, acknowledged Clear reopen, failed reopen and original Retry.
- Hidden/rejected confirmation, a reused original document with a new generation, and source mismatch at a live publication boundary.

The fixture subclasses the existing MockBaseDocument privately and controls only its original publisher APIs. It reproduces the original opened-state initial emissions. Original Combine subscription, demand, completion and cancellation events provide gates before assertions, avoiding an assumption that a subscription alone means an initial value has already been consumed. It supplies original participant-space metadata before setup and uses the actual public protobuf conversion to create an isolated AccountData fixture value. No private coordinator generation, request key, busy or publication state is assigned.

The tests use controlled acknowledgements at the unchanged service protocol and actual original coordinator callbacks. They do not establish native service durability, permission, atomicity or forced cancellation.

## Validation boundary

Completed source checks include full-body hashes, fifteen exact forward/inverse edits, protected original body equality, meaningful fixture declaration inventory, whitespace checks and original canonical test-target metadata. Immutable publication receipts record complete Git file/tree/ref readback after publication.

Swift grammar parsing, type checking, original App compilation, native test discovery and execution, mounted SwiftUI task behavior, iPhone/iPad interaction, SDK/data/offline acceptance and TestFlight are NOT_RUN for this change. Test-source membership does not replace native discovery or execution.

The observation key is transient consumer identity. It supplies no account, document, native SDK or created-object write authority. Cancellation remains cooperative; owned dismissal waits for actual observer completion without a new bounded completion promise. The existing service acknowledgement, source/data ownership and original product acceptance gates remain intact.
