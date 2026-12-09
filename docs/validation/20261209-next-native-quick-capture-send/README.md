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

## R2: replacement busy ownership and all admitted Send handles

R1 was withheld from standalone Root intake after independent source review.
Its full source, 26 test method bodies, publication receipts and normal history
remain retained. This R2 section qualifies and supersedes R1's completion
boundary; no R1 or R2 App/native execution is claimed.

### Corrected description of the R1 source behavior

The original `openDraft`, `setupDraft` and `resetDraftState`
do not release `isProcessing`. The immediately reachable R1 source
defect is therefore a successfully replaced editor remaining busy until the
old Send RPC completes. Root's initial review described an already-admitted
newer Clear/Send while that old RPC was pending and assumed reset released the
busy flag. That exact sequence was neither executed nor established as
reachable in frozen R1. This qualification is preserved rather than silently
treating that assumption as runtime evidence.

Correct replacement retirement lets the new source admit real actions. R2
also closes the associated old-completion and latest-handle hazards at that
newly available boundary. The new fixtures use original callbacks throughout;
none assigns `model.isProcessing`.

### Source change

The existing `beginDraftOperation` hook retires only the active
Send-owned busy state before advancing generation. It checks the active Send
operation and its recorded generation, leaves a published coordinator's
original terminal behavior intact, and cancels every owned unfinished Send.
It does not make `openDraft` a new busy operation or modify the
original Clear/space bodies.

Every admitted Send now keeps its own task handle in the coordinator until
that Send consumer finishes. Retirement cancels those handles without
discarding them. Dismissal snapshots, cancels and awaits all still-owned
Send handles alongside the existing cleanup/space/Clear drains. It still
cannot force an original RPC to cancel or promise a bounded completion time.

A Send completion removes only its own handle. Shared busy-state release
requires the same active operation, the same active Send generation, and the
same current coordinator generation. Thus a retired completion cannot
release a successor Clear or Send's flag. The full original source witness
and current-generation checks for error/success publication remain unchanged.
A positively acknowledged current Send still publishes once after late
cancellation; a retired or dismissed Send does not publish into the current
sheet.

The original no-argument Void entry, positive service acknowledgement,
recency, analytics, haptic and callback sequence remain in place. The original
cleanup decision is still captured before retirement or draining.
Service/storage/helper/provider/SDK/space-owner contracts, the View, and
subscriptions remain unchanged.

### Ten additive source test methods

The complete 26-method R1 prefix is byte-identical. Ten additional original
App-target methods cover:

- Immediate replacement availability while the old RPC is still pending.
- An old Send ACK and an old Send error while a real newer Clear is busy.
  The Clear is invoked through its existing review and confirmation APIs;
  its actual controlled ACK/reopen or error completes the newer operation.
- Two pending Sends drained in both completion orders with ACK/error outcomes.
- Three pending Sends retained through out-of-order completion.
- An old ACK/error while a real current Send is busy, including current
  positive acknowledgement after late cancellation and no duplicate commit.

The fixture's existing service boundary can control Clear only when a new
case explicitly enables it. Its old unexpected-Clear assertion remains the
default. All controlled waiters, including Clear, are retired and all owned
test attempts are drained before the original Factory stack is restored.
The production service and all six original fixtures remain untouched.
There are now 36 Send method declarations; this is not an executed-case count.

### Evidence and remaining acceptance

`source-review-r2.json` records all 13 exact R2 forward/inverse
edits, the cumulative VM inverse to the original integrated source, all
eight preserved coordinator regions, the 26-method prefix and ten new method
names. The original 113 + conflict 24 + Clear 28 declarations remain exact.

Source whitespace inspection produced no diagnostics. App compilation,
Xcode discovery, the new 36 Send methods, the retained original/earlier tests,
actual SwiftUI dismissal, original RPC/storage/device behavior, SDK and
TestFlight remain **NOT_RUN**. No local token is native atomicity or an
object-owner authorization. Subscription lifetime work remains a separate
read-only proposal until a distinct source assignment.
