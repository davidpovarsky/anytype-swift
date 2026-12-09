# Original Quick Capture: Send completion and coordinator lifetime

## Status and source

**SOURCE_ONLY. The App build, all 26 new cases, earlier regression declarations on this source, rendered sheet behavior, native commit/pointer behavior, devices and TestFlight are NOT_RUN.**

Product commit: `bce6b25d489d1fb32d5d300c2550f14a22ce52a1`.

Exact current integrated parent: `e9871d219fa77e70d40f2b3bce3b0b1ec1f289ba`, tree `93ee59d1145ca0384edc5e17510ec2c09e2a3033`. This preserves the independently consumed Clear implementation and all other source already present in that parent.

| Product file | Git blob | Bytes |
| --- | --- | ---: |
| `Anytype/Sources/PresentationLayer/Flows/QuickCapture/QuickCaptureCoordinatorViewModel.swift` | `3dee8d0f19b7d140519d25b933668d432dca43fc` | 39,348 |
| `AnytypeTests/Services/QuickCaptureSendLifetimeTests.swift` | `3d1cb9e95679f128da72d34b97e6ee73bbc44e01` | 37,199 |

The product is a normal single-parent commit changing these two leaves. Its normal documentation successor adds only this directory. No force update is used. The original View remains blob `0815c52e38c5bab7dd21f2b3a08faf48fb855274`.

## Original behavior retained

The original Send entry already copied object/space identifiers and display metadata before scheduling its task. The original `QuickCaptureService.commitDraft` validates the original draft, checks cancellation before mutation, updates its draft/hidden flags together, and clears the stored pointer after a positive original ACK even when cancellation arrived during the admitted mutation. Original optional type-use bookkeeping remains in the service.

This continuation changes the **consumer lifetime**. Previously, the untracked coordinator task could publish an error, mark the coordinator published, call `onCreated`, or dismiss after its source or coordinator had been retired. The original SpaceHub callback closes its current sheet; the coordinator therefore needs to qualify which source owns a late completion.

No service, pointer store, document provider, editor, original callback signature or native owner is replaced.

## Send flow

The original `onTapSend() -> Void` API remains. It checks the existing eligibility and interaction state, plus exact agreement between the original document, editor and selected space. It then captures the original identifiers as UTF-8 identity, document instance and existing display/analytics metadata.

Admission retires retained dialog reviews through the existing generation mechanism, assigns one owned operation ID and sets processing synchronously. The original UI continues to call the same Void entry directly. No outer task interval or new test API is added.

| Completion boundary | Result |
| --- | --- |
| Before the original commit call | Require the same current source, document instance, generation and operation, with no task cancellation. |
| Ordinary unacknowledged failure for the current source | Keep the original draft and show the existing error. Release only this operation's busy state. |
| Cancellation or retired-source failure | Do not publish a stale toast, banner or dismissal callback. |
| Positive ACK for the current source | Preserve success even after late cancellation. Mark published, then run the original recency, analytics, haptic, banner callback and dismissal sequence once. |
| Positive ACK after source replacement or coordinator dismissal | Preserve the original service ACK and pointer semantics; suppress the retired consumer's success/error callback and UI publication. Never recommit. |
| Coordinator dismissal | Retire the generation, cancel the tracked Send task and await its original completion alongside already owned Clear/conflict and cleanup work. |

The published state is set before the original callback so a reentrant Send cannot publish twice. Successful publication preserves the original busy/dismiss behavior. Failed or retired attempts release a busy flag only while their operation ID remains its owner.

The source snapshot is local consumer state, not a new document identity, storage model, permission provider or SDK owner.

## Preservation evidence

Six exact edits reconstruct the complete original VM when inverted. Eight full coordinator regions remain byte-identical:

- Complete original Clear review/admission/ACK/reopen flow.
- Original space selection and conflict-confirmation flow.
- Subscription entry, content subscription and sync subscription.
- Original Retry entry, public draft-open entry and draft setup.

The two shared lifetime helpers change only to retire/cancel/drain the new owned Send task, with the existing cleanup decision still captured before drainage.

Twenty protected original bodies were read in full at the immutable product commit and compared with the integrated parent. These include the frozen View, three original service/helper/storage files, eight earlier Quick Capture fixture files, original PBX/scheme/plan, and original analytics/App launch sources.

All earlier assertions remain intact:

| Fixture group | Source declarations | Preserved identity |
| --- | ---: | --- |
| Six original Quick Capture fixtures | 113: 12 XCTest + 101 Swift Testing | All six full blobs unchanged |
| Space conflict confirmation | 24 | `67458350c413f754e9752e949a30329640bd67ac` |
| Clear lifetime | 28 | `e84799dd06b8285c722629afcb73852d3fcd315f` |
| New Send lifetime | 26 | `3d1cb9e95679f128da72d34b97e6ee73bbc44e01` |

These are **declaration counts**, not executed test-case totals. The earlier Swift Testing group includes parameterized declarations.

## The 26 new component cases

The fixture instantiates the original coordinator, uses the repository's existing `MockBaseDocument`, and controls completion at the unchanged original service/document protocols.

It covers exact Hebrew/decomposed Unicode source bytes, once-only admission, legacy Void behavior, reentrant success callbacks, pre-cancelled callers, source disagreement before service entry, ordinary/cancelled failure, explicit retry, positive ACK after cancellation, replacement, same-ID/same-document generation retirement, and dismissal drainage. It also preserves original display metadata and its original unloaded-details fallback, and checks that Send retires a hidden original Clear review.

The original Void entry exposes no task handle. The fixture tracks the task's inherited local lifetime. For the late-cancellation case, the controlled service records a positive ACK and uses `withUnsafeCurrentTask` only within its synchronous return scope to cancel that owned calling task. The borrowed task is never stored or carried across an await. This models the consumer's completion boundary; it does not establish native cancellation or persistence behavior.

The immediate-dismiss case accepts either legal actor scheduling order: the RPC may already have entered, or it may be retired before entry. It requires drainage and no late publication in both orders, without claiming that one ordering was forced.

The fixture observes the real original `onCreated` callback. It does not fabricate a SwiftUI `DismissAction` or claim that an actual displayed replacement sheet was exercised.

## Original global configuration

The original AppDelegate, AppConfigurator and AnalyticsConfigurator were read in full at the integrated parent. The original App owns analytics initialization and disables it when its API key is absent. The existing ObjectDetails/type-provider lookup and original deleted-type fallback were also read in full.

The fixture resolves existing App singleton dependencies **before** its local Factory registrations. It does not replace the type provider, change analytics handlers or enablement, alter feature flags, or add prepared-renderer conditionals. Original configuration and global lifecycle remain unchanged. Actual hosted-App execution is still required.

Only the fixture's existing service/document/participant/recency protocol boundaries use local test objects. It cancels and drains owned attempts, resumes all controlled continuations and restores Factory after those owners finish. Five-second fixture waits are test failure deadlines, not product RPC timeouts.

## Original test target

The new file is placed directly in the canonical lower-case `AnytypeTests/Services` folder synchronized by original target `03C5C53F22DFD90C00DD91DE`. The project, scheme and test plan remain unchanged at blobs `88772019`, `9196de62` and `e13d96dd`.

Complete fixed-ref subtree reads show:

- Canonical `AnytypeTests`: 53 entries before, 54 after; only this new file is added.
- Original distinct `AnyTypeTests`: 200 entries, tree `d284e129f94029bc194f5481f3edd496e1a37163`, unchanged.
- No ASCII case-folded file-path collision between these complete trees.

This proves source placement in the original synchronized group. Actual Xcode discovery and execution remain NOT_RUN. No original fixture was moved and no plan filter or target exception was changed.

## Performed verification and remaining acceptance

Source verification included all six complete forward/inverse operations, exact byte comparisons for the eight preserved coordinator regions, full immutable source/protected-body readback, normal ancestry and exact two-leaf product delta, complete current target-tree metadata, all new method names, and whitespace checks.

See `source-review-r1.json` for hashes and the 26 method names. See `publication-readback-r1.json` for the immutable published source and target-tree receipt.

No Swift parse/typecheck, App build, XCTest/Swift Testing execution, simulator/device operation, native data mutation or TestFlight action was performed for this delivery. Existing test bodies and product acceptance stay open.

A positive original ACK is not a rollback/cancellation guarantee. The consumer adds no native atomicity, compare-and-swap, forced RPC cancellation or bounded completion time. Dismissal must still await an admitted original operation.

The original `createdObjectOwner`/source-binding producer gap remains held by its original owners. The existing banner remains its original data-only contract. Original content/sync subscriptions are deliberately byte-identical and require their separately coordinated lifetime continuation. Earlier dialog outside-tap behavior and complete device/offline/SDK acceptance are not established by this Send change.
